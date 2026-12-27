"""Testes de fumaça: cada etapa da CLI roda no perfil rápido (com pouquíssimas réplicas) em pasta limpa e grava
os arquivos, o manifesto e o log esperados. A execução é a da fixture saida_cli (tests/conftest.py)."""
import json

import pytest

from abssm import cli
from abssm.infra.es import soma_de_verificacao
from abssm.parte3.etapas import ETAPAS

pytestmark = pytest.mark.lento

ARQUIVOS = {
    "simulacao": ["resultados/parte3_simulacao.json", "resultados/parte3_simulacao.csv"],
    "restricoes": ["resultados/parte3_restricoes.json"],
    "figuras": ["resultados/parte3_previsto.json", "figuras/fig_3_poder_mde.pdf", "figuras/fig_3_variancia.pdf",
                "figuras/fig_3_fronteira.pdf", "figuras/fig_3_grafo_conhecido.pdf", "figuras/fig_3_grafo_candidato.pdf",
                "figuras/fig_3_simulacao.pdf", "figuras/fig_3_restricoes.pdf", "tabelas/tab_3_fronteira.tex",
                "tabelas/tab_3_simulacao.tex", "tabelas/tab_3_restricoes_fronteira.tex",
                "tabelas/tab_3_restricoes_cenarios.tex"],
    "tabela-grafo": ["tabelas/tab_3_3_erros_padrao_grafo.tex"],
    "conferencias": ["resultados/parte3_conferencias.json"],
    "resumos": ["resultados/parte3_resumos.json"],
    "fluxogramas": ["figuras/fig_3_1_procedimento.pdf", "figuras/fig_3_5_algoritmo.pdf"],
}


def test_registro_de_etapas_cobre_todas():
    assert [etapa.nome for etapa in ETAPAS] == list(ARQUIVOS)


@pytest.mark.parametrize("etapa", list(ARQUIVOS))
def test_etapa_grava_arquivos_manifesto_e_log(etapa, saida_cli):
    for relativo in ARQUIVOS[etapa]:
        assert (saida_cli / relativo).stat().st_size > 0, relativo
    pasta = saida_cli / "resultados" / "parte3" / etapa
    manifesto = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    assert (manifesto["parte"], manifesto["etapa"], manifesto["perfil"], manifesto["situacao"]) == (
        "parte3", etapa, "rapido", "concluida")
    assert manifesto["comando"].startswith("python -m abssm parte3 ")
    if etapa == "fluxogramas":        # P3-REV-002: a configuração copiada é a que a etapa de fato lê
        assert set(manifesto["configuracao"]) == {"figura_3_1", "figura_3_5"}
        assert "etapa_a" in manifesto["configuracao"]["figura_3_5"]
        assert manifesto["arquivo_de_configuracao"].endswith("parte3_fluxogramas.toml")
    else:
        assert manifesto["configuracao"]["perfis"]["rapido"]["simulacao_replicas"] == 30
        assert manifesto["arquivo_de_configuracao"].endswith("parte3.toml")
    assert manifesto["retomadas"] == 0 and manifesto["inicio_da_primeira_execucao"] == manifesto["inicio"]
    assert manifesto["duracao_acumulada_segundos"] == manifesto["duracao_segundos"]
    registrados = {registro["arquivo"].split("/")[-1]: registro["sha256"] for registro in manifesto["arquivos"]}
    for relativo in ARQUIVOS[etapa]:
        nome = relativo.split("/")[-1]
        assert registrados[nome] == soma_de_verificacao(saida_cli / relativo)
    log = (pasta / "execucao.log").read_text(encoding="utf-8")
    assert "início da etapa" in log and "fim da etapa" in log
    assert "fontTools" not in log


def test_sementes_e_replicas_no_manifesto(saida_cli):
    simulacao = json.loads((saida_cli / "resultados/parte3/simulacao/manifesto.json").read_text(encoding="utf-8"))
    assert simulacao["sementes"] == {"simulacao": 20261207, "dispersao_da_linha_de_base": 7}
    assert simulacao["replicas"] == {"sem_grafo": 30, "hiperparametros_estimados": 3, "com_grafo": 6,
                                     "trajetorias_da_dispersao": 4000}
    restricoes = json.loads((saida_cli / "resultados/parte3/restricoes/manifesto.json").read_text(encoding="utf-8"))
    assert restricoes["sementes"] == {"fronteiras_e_cenarios": 20261208, "hiperparametros_estimados": 20261209}
    assert restricoes["replicas"] == {"por_amostra": 300, "calibracao_com_hiperparametros_estimados": 6,
                                      "verificacao_com_hiperparametros_estimados": 4}


def test_conferencias_e_resumos_gravados(saida_cli):
    conferencias = json.loads((saida_cli / "resultados/parte3_conferencias.json").read_text(encoding="utf-8"))
    assert [item["id"] for item in conferencias["conferencias"] if item["confere"] is False] == []
    resumos = json.loads((saida_cli / "resultados/parte3_resumos.json").read_text(encoding="utf-8"))
    assert {"fronteiras", "maxima_verossimilhanca", "poderes_planejados", "impressos_no_texto",
            "comparavel_com_o_texto"} <= set(resumos)
    assert resumos["comparavel_com_o_texto"] is False          # perfil rápido não se compara com o texto


def test_retomada_reaproveita_cenarios_prontos(saida_cli, config_de_teste, tmp_path):
    """Uma execução interrompida continua do arquivo parcial e termina com o mesmo resultado."""
    completo = json.loads((saida_cli / "resultados/parte3_simulacao.json").read_text(encoding="utf-8"))
    from abssm.parte3.etapas import _assinatura
    from abssm.parte3.parametros import carrega_parametros

    par = carrega_parametros("rapido", config_de_teste)
    resultados = tmp_path / "resultados"
    resultados.mkdir()
    prontos = {nome: completo["cenarios"][nome] for nome in list(completo["cenarios"])[:11]}
    tempo = dict(inicio_da_primeira_execucao="2026-01-02T03:04:05-03:00", segundos_acumulados=5000.0, retomadas=1)
    (resultados / "parte3_simulacao.parcial.json").write_text(
        json.dumps(dict(assinatura=_assinatura(par), cenarios=prontos, tempo=tempo), default=list), encoding="utf-8")
    cli.principal(["parte3", "simulacao", "--perfil", "rapido", "--config", str(config_de_teste), "--resultados",
                   str(resultados), "--processos", "1"])
    retomado = json.loads((resultados / "parte3_simulacao.json").read_text(encoding="utf-8"))
    assert retomado.pop("segundos") > 5000.0             # o tempo do resultado cobre os cenários reaproveitados
    completo.pop("segundos")
    assert retomado == completo
    assert not (resultados / "parte3_simulacao.parcial.json").exists()
    manifesto = json.loads((resultados / "parte3/simulacao/manifesto.json").read_text(encoding="utf-8"))
    assert any("retomada" in observacao for observacao in manifesto["observacoes"])
    # P3-REV-001: o manifesto soma o tempo dos trechos anteriores e guarda o início da primeira chamada
    assert manifesto["inicio_da_primeira_execucao"] == "2026-01-02T03:04:05-03:00"
    assert manifesto["retomadas"] == 2
    assert manifesto["duracao_acumulada_segundos"] == pytest.approx(5000.0 + manifesto["duracao_segundos"], abs=0.01)
    assert manifesto["duracao_segundos"] < 5000.0
    cli.principal(["execucao", "--resultados", str(resultados), "--saida", str(tmp_path / "execucao.md")])
    linha = next(l for l in (tmp_path / "execucao.md").read_text(encoding="utf-8").splitlines()
                 if l.startswith("| parte3 | simulacao |"))
    assert "| 2026-01-02T03:04:05-03:00 |" in linha and "| 1 h 2" in linha       # 5.000 s = 1 h 23 min 20 s
    assert "execução retomada 2 vez(es)" in linha and "cenários reaproveitados" in linha


def test_retomada_das_restricoes_soma_o_tempo(saida_cli, config_de_teste, tmp_path):
    """P3-REV-001: retomada das restrições com todas as tarefas já no arquivo parcial (nada é recalculado)."""
    completo = json.loads((saida_cli / "resultados/parte3_restricoes.json").read_text(encoding="utf-8"))
    from abssm.parte3.etapas import _assinatura
    from abssm.parte3.parametros import carrega_parametros

    par = carrega_parametros("rapido", config_de_teste)
    resultados = tmp_path / "resultados"
    resultados.mkdir()
    tempo = dict(inicio_da_primeira_execucao="2026-01-02T03:04:05-03:00", segundos_acumulados=700.0, retomadas=0)
    (resultados / "parte3_restricoes.parcial.json").write_text(
        json.dumps(dict(assinatura=_assinatura(par), resultado=completo, tempo=tempo), default=list), encoding="utf-8")
    cli.principal(["parte3", "restricoes", "--perfil", "rapido", "--config", str(config_de_teste), "--resultados",
                   str(resultados), "--processos", "1"])
    retomado = json.loads((resultados / "parte3_restricoes.json").read_text(encoding="utf-8"))
    completo.pop("segundos"), retomado.pop("segundos")
    assert retomado == completo
    manifesto = json.loads((resultados / "parte3/restricoes/manifesto.json").read_text(encoding="utf-8"))
    assert (manifesto["retomadas"], manifesto["inicio_da_primeira_execucao"]) == (1, "2026-01-02T03:04:05-03:00")
    assert manifesto["duracao_acumulada_segundos"] == pytest.approx(700.0 + manifesto["duracao_segundos"], abs=0.01)


def test_interrupcao_grava_o_tempo_no_parcial(config_de_teste, tmp_path, monkeypatch):
    """P3-REV-001: etapa interrompida deixa no arquivo parcial o tempo gasto, para a retomada somar."""
    from abssm.parte3 import simulacao

    def interrompida(parametros, mapeia, cenarios_prontos=None, ao_concluir_cenario=None, segundos_anteriores=0.0):
        ao_concluir_cenario("const_H0", dict(m1=dict(taxa=0.05, ep=0.01, reps=30)))
        raise KeyboardInterrupt

    monkeypatch.setattr(simulacao, "executa_simulacao", interrompida)
    resultados = tmp_path / "resultados"
    with pytest.raises(KeyboardInterrupt):
        cli.principal(["parte3", "simulacao", "--perfil", "rapido", "--config", str(config_de_teste), "--resultados",
                       str(resultados), "--processos", "1"])
    parcial = json.loads((resultados / "parte3_simulacao.parcial.json").read_text(encoding="utf-8"))
    manifesto = json.loads((resultados / "parte3/simulacao/manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["situacao"].startswith("erro: KeyboardInterrupt")
    assert parcial["tempo"]["retomadas"] == 0 and parcial["tempo"]["segundos_acumulados"] >= 0.0
    assert parcial["tempo"]["inicio_da_primeira_execucao"] == manifesto["inicio"]
    assert list(parcial["cenarios"]) == ["const_H0"]


def test_config_dos_fluxogramas_pela_linha_de_comando(raiz, tmp_path):
    """P3-REV-002: --config-fluxogramas alcança o arquivo dos textos, e o manifesto copia o arquivo lido."""
    texto = (raiz / "configs" / "parte3_fluxogramas.toml").read_text(encoding="utf-8")
    caminho = tmp_path / "meus_textos.toml"
    caminho.write_text(texto, encoding="utf-8")
    cli.principal(["parte3", "fluxogramas", "--perfil", "rapido", "--config-fluxogramas", str(caminho),
                   "--resultados", str(tmp_path / "r"), "--figuras", str(tmp_path / "f")])
    manifesto = json.loads((tmp_path / "r/parte3/fluxogramas/manifesto.json").read_text(encoding="utf-8"))
    assert manifesto["arquivo_de_configuracao"].endswith("meus_textos.toml")
    assert manifesto["argumentos"]["config_fluxogramas"] == str(caminho)
    assert "figura_3_5" in manifesto["configuracao"] and "perfis" not in manifesto["configuracao"]
    assert (tmp_path / "f/fig_3_5_algoritmo.pdf").stat().st_size > 0


def test_figuras_sem_resultados_tem_mensagem_clara(tmp_path, config_de_teste):
    with pytest.raises(SystemExit) as erro:
        cli.principal(["parte3", "figuras", "--perfil", "rapido", "--config", str(config_de_teste), "--resultados",
                       str(tmp_path / "vazio"), "--figuras", str(tmp_path / "f"), "--tabelas", str(tmp_path / "t")])
    assert erro.value.code not in (0, None)


def test_fluxograma_e_relatorio_de_execucao(saida_cli, tmp_path, capsys):
    cli.principal(["parte3", "fluxograma", "--saida", str(tmp_path / "parte3.md")])
    texto = (tmp_path / "parte3.md").read_text(encoding="utf-8")
    assert "```mermaid" in texto
    for etapa in ARQUIVOS:
        assert f"parte3 {etapa}" in texto
    cli.principal(["execucao", "--resultados", str(saida_cli / "resultados"), "--saida", str(tmp_path / "execucao.md")])
    relatorio = (tmp_path / "execucao.md").read_text(encoding="utf-8")
    assert relatorio.count("| parte3 |") == len(ARQUIVOS)
