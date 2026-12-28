"""Testes de fumaça da Parte 1: cada etapa da CLI roda em pasta limpa e grava os arquivos, o manifesto e o log.

Duas execuções (fixtures de tests/conftest.py): o perfil rápido, com pouquíssimas repetições e pontos
sorteados, que refaz a simulação; e o perfil completo a partir dos resultados guardados, que não simula.
"""
import json
from pathlib import Path

import pytest

from abssm import cli
from abssm.infra.configuracao import ErroDeConfiguracao
from abssm.infra.es import soma_de_verificacao
from abssm.infra.tabular import le_csv
from abssm.parte1 import estudo
from abssm.parte1.etapas import ARQUIVOS_DA_SIMULACAO, ETAPAS, fluxograma_mermaid

FIGURAS_DO_EXEMPLO = ["figuras/fig_2_2_kalman_exemplo_series.pdf", "figuras/fig_2_3_kalman_exemplo_tau_variancias.pdf"]
ARQUIVOS = {
    "exemplos": ["resultados/parte1/exemplos_numericos.json", "resultados/parte1/exemplos_numericos.txt"],
    "exemplo-filtro": ["resultados/parte1/exemplo_filtro.json", "tabelas/tab_2_2_exemplo_filtro_dados.tex",
                       "tabelas/tab_2_3_exemplo_filtro.tex", *FIGURAS_DO_EXEMPLO],
    "simulacao": [f"resultados/parte1/{nome}" for nome in (*ARQUIVOS_DA_SIMULACAO.values(), "resumo_da_simulacao.txt")],
    "figuras": ["figuras/fig_2_4_sim_constantes_efeito.pdf", "figuras/fig_2_5_sim_constantes_variancia.pdf",
                "figuras/fig_2_6_sim_det_efeito.pdf", "figuras/fig_2_7_sim_est_efeito.pdf",
                "figuras/fig_2_8_sim_det_variancia.pdf", "figuras/fig_2_9_sim_est_variancia.pdf"],
    "tabelas": ["tabelas/tab_2_6_mc_constante.tex", "tabelas/tab_2_7_mc_tau30.tex", "tabelas/tab_2_8_mc_taubar.tex"],
    "numeros": ["resultados/parte1/numeros_do_texto.json", "resultados/parte1/numeros_do_texto.md"],
    "comparacao": ["resultados/parte1/comparacao_com_guardados.json"],
}
SEM_SIMULAR = [etapa for etapa in ARQUIVOS if etapa not in ("simulacao", "comparacao")]


def test_registro_de_etapas_cobre_todas():
    assert [etapa.nome for etapa in ETAPAS] == list(ARQUIVOS)


def _confere_etapa(pasta, etapa, perfil):
    for relativo in ARQUIVOS[etapa]:
        assert (pasta / relativo).stat().st_size > 0, relativo
    pasta_da_etapa = pasta / "resultados" / "parte1" / etapa
    manifesto = json.loads((pasta_da_etapa / "manifesto.json").read_text(encoding="utf-8"))
    assert (manifesto["parte"], manifesto["etapa"], manifesto["perfil"], manifesto["situacao"]) == (
        "parte1", etapa, perfil, "concluida")
    assert manifesto["comando"].startswith("python -m abssm parte1 ")
    assert manifesto["arquivo_de_configuracao"].endswith("parte1.toml")
    assert manifesto["configuracao"]["estudo"]["semente_base"] == 5000
    registrados = {registro["arquivo"].split("/")[-1]: registro["sha256"] for registro in manifesto["arquivos"]}
    for relativo in ARQUIVOS[etapa]:
        assert registrados[relativo.split("/")[-1]] == soma_de_verificacao(pasta / relativo)
    log = (pasta_da_etapa / "execucao.log").read_text(encoding="utf-8")
    assert "início da etapa" in log and "fim da etapa" in log and "fontTools" not in log
    return manifesto


@pytest.mark.lento
@pytest.mark.parametrize("etapa", list(ARQUIVOS))
def test_perfil_rapido_grava_arquivos_manifesto_e_log(etapa, saida_cli_parte1):
    _confere_etapa(saida_cli_parte1, etapa, "rapido")


@pytest.mark.parametrize("etapa", SEM_SIMULAR)
def test_perfil_completo_dos_guardados_grava_arquivos_manifesto_e_log(etapa, saida_guardados_parte1):
    _confere_etapa(saida_guardados_parte1, etapa, "completo")


def test_perfil_completo_sem_simular_nao_roda_a_simulacao(saida_guardados_parte1):
    pasta = saida_guardados_parte1 / "resultados" / "parte1"
    assert not (pasta / "simulacao").exists() and not (pasta / "comparacao").exists()
    assert not (pasta / "monte_carlo.csv").exists()


def test_tabelas_dos_guardados_iguais_as_do_codigo_antigo(saida_guardados_parte1, raiz):
    """Tabelas 2.6 a 2.8: o texto gravado é o de legado/parte1/tabelas (programa tabelas_cap1.py)."""
    for novo, antigo in (("tab_2_6_mc_constante.tex", "mc_constante.tex"), ("tab_2_7_mc_tau30.tex", "mc_tau30.tex"),
                         ("tab_2_8_mc_taubar.tex", "mc_taubar.tex")):
        gravado = (saida_guardados_parte1 / "tabelas" / novo).read_text(encoding="utf-8")
        assert gravado == (raiz / "legado" / "parte1" / "tabelas" / antigo).read_text(encoding="utf-8"), novo


def test_numeros_dos_guardados_conferem_com_o_texto(saida_guardados_parte1):
    dados = json.loads((saida_guardados_parte1 / "resultados/parte1/numeros_do_texto.json").read_text(encoding="utf-8"))
    assert (dados["perfil"], dados["fonte"], dados["divergentes"], len(dados["numeros"])) == ("completo", "guardados", [], 58)
    assert all(registro["confere"] is True for registro in dados["numeros"])
    tabela = (saida_guardados_parte1 / "docs" / "numeros_do_texto_parte1.md").read_text(encoding="utf-8")
    assert tabela.count("\n| N1-") == 58


def test_manifesto_do_exemplo_do_filtro_registra_as_sementes(saida_guardados_parte1):
    caminho = saida_guardados_parte1 / "resultados/parte1/exemplo-filtro/manifesto.json"
    manifesto = json.loads(caminho.read_text(encoding="utf-8"))
    assert manifesto["sementes"] == {"dados_do_exemplo": 53, "tamanhos_variando": 7, "periodos_anteriores": 54}


def test_figuras_e_tabelas_registram_a_fonte_dos_resultados(saida_guardados_parte1, raiz):
    for etapa in ("figuras", "tabelas", "numeros"):
        log = (saida_guardados_parte1 / "resultados/parte1" / etapa / "execucao.log").read_text(encoding="utf-8")
        assert "fonte dos resultados: guardados" in log and "_cap1.csv" in log
        # caminho relativo à raiz do repositório, sem a pasta pessoal de quem roda (P1-REV-001)
        manifesto = json.loads((saida_guardados_parte1 / "resultados/parte1" / etapa / "manifesto.json").read_text(
            encoding="utf-8"))
        fonte = next(texto for texto in manifesto["observacoes"] if texto.startswith("fonte dos resultados"))
        assert "(legado/parte1/" in fonte and str(Path.home()) not in fonte and str(raiz) not in fonte
    numeros = json.loads((saida_guardados_parte1 / "resultados/parte1/numeros_do_texto.json").read_text(encoding="utf-8"))
    assert numeros["entradas"]["repeticoes"] == "legado/parte1/monte_carlo_cap1.csv"
    assert all(not Path(caminho).is_absolute() for caminho in numeros["entradas"].values())


@pytest.mark.lento
def test_simulacao_rapida_grava_os_csv_no_formato_do_codigo_antigo(saida_cli_parte1):
    pasta = saida_cli_parte1 / "resultados" / "parte1"
    for bloco, nome in ARQUIVOS_DA_SIMULACAO.items():
        assert list(le_csv(pasta / nome)) == list(estudo.COLUNAS[bloco])
    diario, repeticoes = le_csv(pasta / "estimativas_diarias.csv"), le_csv(pasta / "monte_carlo.csv")
    assert len(diario["dia"]) == 180 and len(repeticoes["rep"]) == 2 * 2 + 4 * 1
    manifesto = json.loads((pasta / "simulacao" / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["sementes"] == {"repeticao_r": "5000 + r", "pontos_sorteados_nas_repeticoes": "10000 + r",
                                     "pontos_sorteados_no_dia_d": "30000 + d"}
    assert manifesto["replicas"]["tau_constante"] == 2 and manifesto["replicas"]["versoes_dinamicas"] == 1
    assert not (pasta / "simulacao.parcial.json").exists()
    assert "núcleo do filtro: c" in (pasta / "simulacao" / "execucao.log").read_text(encoding="utf-8")
    # o manifesto identifica o que compilou o núcleo em C (P1-REV-004)
    observacoes = "\n".join(manifesto["observacoes"])
    for trecho in ("compilador do filtro em C: ", "comando de compilação: gcc -O3 -march=native -shared -fPIC kf.c -o kf_",
                   "biblioteca carregada: kf_", "sha256 "):
        assert trecho in observacoes, trecho


@pytest.mark.lento
def test_simulacao_rapida_reproduz_as_colunas_sem_otimizacao_dos_guardados(saida_cli_parte1):
    """A etapa comparacao, no perfil rápido, confere as colunas sem otimização nas linhas comuns (tolerância 1e-9)."""
    caminho = saida_cli_parte1 / "resultados/parte1/comparacao_com_guardados.json"
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    assert dados["divergencias"] == []
    assert dados["blocos"]["diario"]["linhas_comuns"] == 180
    assert dados["blocos"]["diario"]["maior_diferenca_por_coluna"]["tau_M2"] < 1e-9


@pytest.mark.lento
def test_numeros_do_perfil_rapido_nao_sao_comparados_com_o_texto(saida_cli_parte1):
    dados = json.loads((saida_cli_parte1 / "resultados/parte1/numeros_do_texto.json").read_text(encoding="utf-8"))
    assert dados["divergentes"] == []
    assert all(registro["confere"] is None for registro in dados["numeros"] if registro["depende_da_simulacao"])
    assert "perfil rápido" in (saida_cli_parte1 / "resultados/parte1/numeros/execucao.log").read_text(encoding="utf-8")


@pytest.mark.lento
def test_simulacao_retomada_da_o_mesmo_resultado(config_de_teste_parte1, saida_cli_parte1, tmp_path, filtro_c, par1):
    """Interrompida depois de algumas tarefas, a simulação retoma do arquivo parcial e grava os mesmos CSV."""
    from abssm.infra import retomada
    from abssm.parte1.parametros import carrega_parametros

    par = carrega_parametros("rapido", config_de_teste_parte1)
    tarefas = estudo.tarefas_do_estudo(par)
    prontas = dict(estudo.executa_tarefa((par, tarefa)) for tarefa in tarefas[6:9])
    pasta = tmp_path / "resultados" / "parte1"
    pasta.mkdir(parents=True)
    (pasta / "simulacao.parcial.json").write_text(json.dumps(
        {"assinatura": retomada.assinatura(par.perfil, par.bruto), "resultados": prontas,
         "tempo": {"inicio_da_primeira_execucao": "2026-01-01T00:00:00-03:00", "segundos_acumulados": 12.5, "retomadas": 0}}),
        encoding="utf-8")
    cli.principal(["parte1", "simulacao", "--perfil", "rapido", "--config", str(config_de_teste_parte1), "--resultados",
                   str(tmp_path / "resultados"), "--figuras", str(tmp_path / "figuras"), "--tabelas",
                   str(tmp_path / "tabelas"), "--processos", "2"])
    for nome in ARQUIVOS_DA_SIMULACAO.values():
        assert (pasta / nome).read_bytes() == (saida_cli_parte1 / "resultados/parte1" / nome).read_bytes(), nome
    manifesto = json.loads((pasta / "simulacao" / "manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["retomadas"] == 1 and manifesto["duracao_acumulada_segundos"] > 12.5
    assert not (pasta / "simulacao.parcial.json").exists()


def test_fonte_guardados_exige_perfil_completo(tmp_path):
    with pytest.raises((ErroDeConfiguracao, SystemExit)):
        cli.principal(["parte1", "tabelas", "--perfil", "rapido", "--fonte", "guardados", "--resultados",
                       str(tmp_path / "r"), "--figuras", str(tmp_path / "f"), "--tabelas", str(tmp_path / "t")])


def test_fluxograma_gerado_da_lista_de_etapas(tmp_path, raiz):
    saida = tmp_path / "parte1.md"
    cli.principal(["parte1", "fluxograma", "--saida", str(saida)])
    texto = saida.read_text(encoding="utf-8")
    assert fluxograma_mermaid() in texto
    for etapa in ETAPAS:
        assert f"python -m abssm parte1 {etapa.nome}" in texto
    assert texto == (raiz / "docs" / "fluxogramas" / "parte1.md").read_text(encoding="utf-8")
