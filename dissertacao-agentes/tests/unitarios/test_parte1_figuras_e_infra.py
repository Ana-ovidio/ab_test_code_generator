"""Figuras, tabelas, leitura de CSV e configuração da Parte 1."""
import ast
import inspect
import math
import re

import numpy as np
import pytest

from abssm.figuras import parte1 as figuras
from abssm.infra import tabular
from abssm.infra.configuracao import ErroDeConfiguracao
from abssm.parte1 import exemplo_filtro, filtro, tabelas
from abssm.parte1.parametros import carrega_parametros


# ----------------------------------------------------------------------------- figuras
def test_nomes_das_figuras_trazem_o_numero_do_texto():
    nomes = {**figuras.ARQUIVOS_DO_EXEMPLO, **figuras.ARQUIVOS_DA_SIMULACAO}
    assert sorted(nomes) == ["2.2", "2.3", "2.4", "2.5", "2.6", "2.7", "2.8", "2.9"]
    for numero, nome in nomes.items():
        assert nome.startswith(f"fig_{numero.replace('.', '_')}_") and nome.endswith(".pdf")


def _grava_figuras_da_simulacao(diario, pasta, par):
    return figuras.figuras_da_simulacao(diario, pasta, par.gerador.efeito_longo_prazo,
                                        par.gerador.dias_da_semana_com_fator, par.estimacao.periodo_sazonal)


def test_figuras_da_simulacao_gravam_seis_pdf(guardados_parte1, tmp_path, par1):
    gravados = _grava_figuras_da_simulacao(guardados_parte1["diario"], tmp_path, par1)
    assert [caminho.name for caminho in gravados] == list(figuras.ARQUIVOS_DA_SIMULACAO.values())
    for caminho in gravados:
        assert caminho.read_bytes().startswith(b"%PDF") and caminho.stat().st_size > 5000


def test_figura_nao_altera_a_configuracao_global_do_matplotlib(guardados_parte1, tmp_path, par1):
    import matplotlib
    import matplotlib.pyplot as plt

    antes, abertas = dict(matplotlib.rcParams), plt.get_fignums()
    _grava_figuras_da_simulacao(guardados_parte1["diario"], tmp_path, par1)
    assert dict(matplotlib.rcParams) == antes
    assert plt.get_fignums() == abertas                      # as figuras gravadas são fechadas


@pytest.mark.parametrize("n_dias, dias, periodo, esperado", [
    (30, (5, 6, 7), 7, [(4.5, 7.5), (11.5, 14.5), (18.5, 21.5), (25.5, 28.5)]),     # figuras_cap1.py:60
    (14, (6, 7), 7, [(5.5, 7.5), (12.5, 14.5)]),
    (9, (7, 1), 7, [(0.5, 1.5), (6.5, 8.5)]),                                       # domingo e segunda: faixa emendada
    (5, (), 7, [])])
def test_faixas_dos_dias_com_fator(n_dias, dias, periodo, esperado):
    assert figuras.faixas_dos_dias_com_fator(n_dias, dias, periodo) == esperado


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


def test_biblioteca_compilada_fica_fora_do_codigo_versionado(filtro_c, raiz):
    """kf.so não é gravado em src/ nem em legado/ (o código antigo o grava ao lado de sim_cap1.py)."""
    assert not list((raiz / "src").rglob("*.so")) and not list((raiz / "legado" / "parte1").glob("*.so"))


def test_pasta_padrao_da_biblioteca_compilada(raiz, monkeypatch, tmp_path):
    """Padrão: resultados/.compilado no repositório (fora do controle de versão), não a pasta temporária do
    sistema; a variável de ambiente continua valendo (E1-03-03)."""
    monkeypatch.delenv(filtro.VARIAVEL_DA_PASTA_DE_COMPILACAO, raising=False)
    assert filtro._pasta_de_compilacao() == raiz / "resultados" / ".compilado"
    ignorados = (raiz / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "resultados/" in ignorados
    monkeypatch.setenv(filtro.VARIAVEL_DA_PASTA_DE_COMPILACAO, str(tmp_path))
    assert filtro._pasta_de_compilacao() == tmp_path


def test_identificacao_do_nucleo_compilado(filtro_c, par1):
    """Versão do compilador, comando sem caminhos e soma de verificação da biblioteca carregada."""
    from abssm.infra.es import soma_de_verificacao

    nucleo = filtro.identifica_nucleo_compilado(par1.filtro)
    assert nucleo.versao_do_compilador and nucleo.versao_do_compilador != filtro.VERSAO_DESCONHECIDA
    assert nucleo.comando == f"gcc -O3 -march=native -shared -fPIC kf.c -o {nucleo.arquivo} -lm"       # sim:9-10
    assert nucleo.sha256 == soma_de_verificacao(filtro._pasta_de_compilacao() / nucleo.arquivo)


def test_versao_do_compilador_entra_no_nome_da_biblioteca(par1, monkeypatch):
    """Trocar de compilador com o mesmo nome de comando gera outra biblioteca, em vez de reaproveitar a antiga."""
    cfg = par1.filtro
    argumentos = (cfg.compilador, cfg.opcoes_de_compilacao, cfg.bibliotecas)
    monkeypatch.setitem(filtro._versoes_consultadas, cfg.compilador, "compilador A 1.0")
    com_a = filtro._arquivo_da_biblioteca(*argumentos)
    monkeypatch.setitem(filtro._versoes_consultadas, cfg.compilador, "compilador B 2.0")
    assert filtro._arquivo_da_biblioteca(*argumentos) != com_a


def test_compilador_sem_versao_fica_registrado_como_desconhecido():
    assert filtro.versao_do_compilador("compilador_que_nao_existe") == filtro.VERSAO_DESCONHECIDA


def test_tolerancias_fora_da_configuracao_estao_na_lista_de_escolhas(raiz):
    """As constantes de tolerância escritas no código citam um registro que existe e trata delas (P1-VAL-001)."""
    from abssm.parte1 import numeros, parametros

    escolhas = (raiz / "docs" / "escolhas_de_implementacao.md").read_text(encoding="utf-8")
    linhas = {linha.split("|")[1].strip(): linha for linha in escolhas.splitlines() if linha.startswith("| E1-")}
    assert parametros.TOLERANCIA_DE_VALIDACAO_DA_CONFIGURACAO == 1e-12 and "1e-12" in linhas["E1-G-13"]
    assert tabelas.FOLGA_DO_ARREDONDAMENTO == 1e-9 and "1e-9" in linhas["E1-G-14"] and "tab:20" in linhas["E1-G-14"]
    assert numeros.FOLGA_RELATIVA_DA_COMPARACAO == 1e-6 and "1e-6" in linhas["E1-08-11"]
    assert "10⁶" in linhas["E1-02-02"] or "1 000 000" in linhas["E1-02-02"] or "1000000" in linhas["E1-02-02"]
    # P1-VAL-002: as tolerâncias das identidades do exemplo do filtro são as padrão de numpy.allclose, que o
    # código antigo usa sem escrever (legado/parte1/exemplo_kalman.py:299-315), e estão registradas.
    padrao = inspect.signature(np.allclose).parameters
    assert exemplo_filtro.TOLERANCIA_RELATIVA_DAS_IDENTIDADES == padrao["rtol"].default == 1e-5
    assert exemplo_filtro.TOLERANCIA_ABSOLUTA_DAS_IDENTIDADES == padrao["atol"].default == 1e-8
    assert "1e-5" in linhas["E1-02-04"] and "1e-8" in linhas["E1-02-04"] and "ek:299" in linhas["E1-02-04"]


def test_nenhuma_comparacao_do_codigo_da_parte1_usa_tolerancia_padrao_da_biblioteca(raiz):
    """Toda chamada de allclose ou isclose em src/abssm/parte1 escreve rtol e atol (P1-VAL-002)."""
    for arquivo in sorted((raiz / "src" / "abssm" / "parte1").glob("*.py")):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.Call) and getattr(no.func, "attr", "") in ("allclose", "isclose"):
                escritos = {argumento.arg for argumento in no.keywords}
                assert {"rtol", "atol"} <= escritos or {"rel_tol", "abs_tol"} <= escritos, (arquivo.name, no.lineno)


def test_justificativa_da_tolerancia_de_validacao_condiz_com_a_configuracao(par1, raiz):
    """E1-G-13 diz que, com os valores atuais, as duas contas validadas dão exatamente zero (P1-MAT-003)."""
    escolhas = (raiz / "docs" / "escolhas_de_implementacao.md").read_text(encoding="utf-8")
    linha = next(texto for texto in escolhas.splitlines() if texto.startswith("| E1-G-13 |"))
    assert "não são exatamente zero" not in linha and "exatamente zero em ponto flutuante" in linha
    assert sum(par1.gerador.perfil_semanal) == 0.0
    assert par1.otimizacao.phi_inicial + par1.otimizacao.complemento_do_phi_inicial - 1 == 0.0


def test_constantes_dos_cenarios_e_dos_modelos_tem_uma_so_definicao():
    """tabelas e figuras usam os objetos de abssm.parte1.parametros (P1-REV-007)."""
    from abssm.parte1 import parametros

    assert tabelas.CENARIOS is parametros.NOMES_DOS_CENARIOS == ("DC", "DN", "DQ", "EC", "EN", "EQ")
    assert tabelas.CENARIOS_DE_EFEITO_CONSTANTE is parametros.CENARIOS_DE_EFEITO_CONSTANTE == ("DC", "EC")
    assert tabelas.MODELOS_DINAMICOS is figuras.MODELOS_DINAMICOS is parametros.MODELOS_DINAMICOS
    assert tabelas.NOMES_DOS_MODELOS_CONSTANTES is figuras.NOMES_DOS_MODELOS_CONSTANTES
    assert filtro.DIMENSAO_MAXIMA_DO_ESTADO is parametros.DIMENSAO_MAXIMA_DO_ESTADO
    assert (parametros.CENARIOS_DA_BASE_DETERMINISTICA, parametros.CENARIOS_DA_BASE_ESTOCASTICA) == (
        ("DC", "DN", "DQ"), ("EC", "EN", "EQ"))
