"""Figuras, tabelas, leitura de CSV e configuração da Parte 1."""
import math
import re

import numpy as np
import pytest

from abssm.figuras import parte1 as figuras
from abssm.infra import tabular
from abssm.infra.configuracao import ErroDeConfiguracao
from abssm.parte1 import filtro, tabelas
from abssm.parte1.parametros import carrega_parametros


# ----------------------------------------------------------------------------- figuras
def test_nomes_das_figuras_trazem_o_numero_do_texto():
    nomes = {**figuras.ARQUIVOS_DO_EXEMPLO, **figuras.ARQUIVOS_DA_SIMULACAO}
    assert sorted(nomes) == ["2.2", "2.3", "2.4", "2.5", "2.6", "2.7", "2.8", "2.9"]
    for numero, nome in nomes.items():
        assert nome.startswith(f"fig_{numero.replace('.', '_')}_") and nome.endswith(".pdf")


def test_figuras_da_simulacao_gravam_seis_pdf(guardados_parte1, tmp_path):
    gravados = figuras.figuras_da_simulacao(guardados_parte1["diario"], tmp_path)
    assert [caminho.name for caminho in gravados] == list(figuras.ARQUIVOS_DA_SIMULACAO.values())
    for caminho in gravados:
        assert caminho.read_bytes().startswith(b"%PDF") and caminho.stat().st_size > 5000


def test_figura_nao_altera_a_configuracao_global_do_matplotlib(guardados_parte1, tmp_path):
    import matplotlib

    antes = dict(matplotlib.rcParams)
    figuras.figuras_da_simulacao(guardados_parte1["diario"], tmp_path)
    assert dict(matplotlib.rcParams) == antes


# ----------------------------------------------------------------------------- tabelas e arredondamento
@pytest.mark.parametrize("valor, casas, texto", [
    (0.0325, 3, "0,033"), (0.0335, 3, "0,034"), (94.85, 1, "94,9"), (0.985, 2, "0,99"), (-0.0236, 3, "-0,024"),
    (-0.0235, 3, "-0,023"), (0.5, 0, "1"), (1.5, 0, "2"), (2.5, 0, "3")])
def test_arredondamento_meio_para_cima(valor, casas, texto):
    """Mesma regra do código antigo (legado/parte1/tabelas_cap1.py:18-21): piso de x 10^casas + 0,5 + 1e-9; o
    meio sobe (em número negativo, vai em direção a zero)."""
    assert tabelas.com_virgula(valor, casas) == texto


def test_medida_indefinida_vira_n_d():
    assert tabelas.com_virgula(math.nan, 3) == "n/d"


def test_cobertura_e_razao_de_variancias():
    estimativas, variancias = np.array([0.0, 1.0, 2.0, 3.0]), np.full(4, 0.25)
    assert tabelas.cobertura(estimativas - 1.5, variancias, 1.96) == 50.0              # |erro| <= 0,98 em 2 de 4
    assert tabelas.cobertura(np.array([0.1, math.nan]), np.array([1.0, math.nan]), 1.96) == 50.0   # vazia: não coberta
    assert tabelas.variancia_empirica(estimativas) == pytest.approx(5 / 3)             # divisor R - 1
    assert tabelas.mediana(np.array([3.0, 1.0, 2.0, 10.0])) == 2.5
    assert tabelas.proporcao_acima(np.array([0.05, 0.10, 0.11, 0.2]), 0.10) == 50.0    # estritamente acima


# ----------------------------------------------------------------------------- CSV sem pandas
def test_le_csv_e_texto_csv_ida_e_volta(tmp_path):
    linhas = [{"cenario": "DC", "rep": 0, "tau": 0.1 + 0.2, "falta": math.nan},
              {"cenario": "EN", "rep": 1, "tau": 1e-17, "falta": 2.5}]
    caminho = tmp_path / "x.csv"
    caminho.write_text(tabular.texto_csv(linhas, ["cenario", "rep", "tau", "falta"]), encoding="utf-8")
    lido = tabular.le_csv(caminho)
    assert list(lido) == ["cenario", "rep", "tau", "falta"]
    assert lido["cenario"].tolist() == ["DC", "EN"] and lido["rep"].tolist() == [0, 1]
    assert lido["tau"].tolist() == [0.1 + 0.2, 1e-17]                 # repr: ida e volta sem perda
    assert math.isnan(lido["falta"][0]) and lido["falta"][1] == 2.5
    so_dc = tabular.filtra(lido, lido["cenario"] == "DC")
    assert so_dc["rep"].tolist() == [0]


def test_le_csv_dos_guardados_sem_perda(guardados_parte1, raiz):
    """O primeiro número da primeira linha de dados é lido com todas as casas gravadas."""
    texto = (raiz / "legado" / "parte1" / "monte_carlo_cap1.csv").read_text(encoding="utf-8").splitlines()
    colunas, primeira = texto[0].split(","), texto[1].split(",")
    indice = colunas.index("tau_M1")
    assert repr(float(guardados_parte1["repeticoes"]["tau_M1"][0])) == repr(float(primeira[indice]))
    assert len(guardados_parte1["repeticoes"]["rep"]) == len(texto) - 1 == 4800


# ----------------------------------------------------------------------------- configuração
def _config_alterada(tmp_path, raiz, padrao, novo):
    texto = (raiz / "configs" / "parte1.toml").read_text(encoding="utf-8")
    alterado, trocas = re.subn(padrao, novo, texto, count=1, flags=re.MULTILINE)
    assert trocas == 1, padrao
    caminho = tmp_path / "parte1.toml"
    caminho.write_text(alterado, encoding="utf-8")
    return caminho


def test_cada_valor_da_configuracao_tem_a_linha_de_origem(raiz):
    """Regra 6: todo valor de configs/parte1.toml cita a linha do texto, do código antigo ou a escolha."""
    origem = re.compile(r"(ctx|lm|sim|kf|ek|en|fig|tab):\d+|escolha|L1-M-")
    linhas = [linha.strip() for linha in (raiz / "configs" / "parte1.toml").read_text(encoding="utf-8").splitlines()]
    sem_origem = []
    for indice, linha in enumerate(linhas):
        if "=" not in linha or linha.startswith("#"):
            continue
        comentario = [linha.split("#", 1)[1] if "#" in linha else ""]
        seguinte = indice + 1
        while seguinte < len(linhas) and linhas[seguinte].startswith("#"):      # comentário que continua abaixo
            comentario.append(linhas[seguinte])
            seguinte += 1
        anterior = indice - 1
        while anterior >= 0 and linhas[anterior] and not linhas[anterior].startswith("["):   # bloco acima do valor
            if linhas[anterior].startswith("#"):
                comentario.append(linhas[anterior])
            anterior -= 1
        if not origem.search(" ".join(comentario)):
            sem_origem.append(linha)
    assert sem_origem == []


def test_perfis(par1, raiz):
    rapido = carrega_parametros("rapido", raiz / "configs" / "parte1.toml")
    assert (par1.perfil, par1.repeticoes.fonte_dos_resultados) == ("completo", "guardados")
    assert (rapido.perfil, rapido.repeticoes.fonte_dos_resultados) == ("rapido", "simulacao")
    assert rapido.repeticoes.repeticoes_constantes < par1.repeticoes.repeticoes_constantes
    assert rapido.gerador == par1.gerador and rapido.otimizacao == par1.otimizacao      # só as repetições mudam


@pytest.mark.parametrize("padrao, novo", [
    (r'^nucleo = "c"', 'nucleo = "fortran"'), (r"^variancia_inicial = 1e4", "variancia_inicial = -1.0"),
    (r"^repeticoes_constantes = 2000", "repeticoes_constantes = 100"),
    (r'^fonte_dos_resultados = "guardados"', 'fonte_dos_resultados = "outra"')])
def test_configuracao_invalida_e_recusada(tmp_path, raiz, padrao, novo):
    with pytest.raises(ErroDeConfiguracao):
        carrega_parametros("completo", _config_alterada(tmp_path, raiz, padrao, novo))


def test_perfil_desconhecido_e_recusado(raiz):
    with pytest.raises(ErroDeConfiguracao):
        carrega_parametros("medio", raiz / "configs" / "parte1.toml")


# ----------------------------------------------------------------------------- núcleo do filtro
def test_nucleo_numpy_nao_precisa_de_compilador(par1, tmp_path, raiz):
    par = carrega_parametros("completo", _config_alterada(tmp_path, raiz, r'^nucleo = "c"', 'nucleo = "numpy"'))
    assert filtro.cria_filtro(par.filtro) is filtro.filtra_duas_series


def test_compilador_ausente_da_erro_claro(par1, tmp_path, raiz, monkeypatch):
    par = carrega_parametros("completo", _config_alterada(tmp_path, raiz, r'^compilador = "gcc"',
                                                          'compilador = "compilador_que_nao_existe"'))
    monkeypatch.setenv("ABSSM_PASTA_DE_COMPILACAO", str(tmp_path / "compilado"))
    assert not filtro.compilador_disponivel(par.filtro)
    with pytest.raises(ErroDeConfiguracao, match="numpy"):
        filtro.cria_filtro(par.filtro)


def test_biblioteca_compilada_fica_fora_do_repositorio(filtro_c, raiz):
    """kf.so não é gravado em src/ nem em legado/ (o código antigo o grava ao lado de sim_cap1.py)."""
    assert not list((raiz / "src").rglob("*.so")) and not list((raiz / "legado" / "parte1").glob("*.so"))
