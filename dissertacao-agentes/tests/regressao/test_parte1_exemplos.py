"""Regressão da Parte 1 contra legado/parte1/exemplos_numericos.py e exemplo_kalman.py (PRG1-01 e PRG1-02).

Mesma entrada e mesma semente, mesma saída. Os módulos antigos são importados sem alterar a pasta
(tests/conftest.py); main() de exemplo_kalman.py não é chamada porque grava figuras em legado/.
"""
from dataclasses import asdict, replace
from fractions import Fraction

import numpy as np
import pytest

from abssm.parte1 import exemplo_filtro, exemplos


def _sem_titulos(texto):
    return [linha for linha in texto.splitlines() if linha and not linha.startswith("==")]


def test_texto_dos_exemplos_igual_ao_do_programa_antigo(par1, legado_exemplos, capsys):
    """As linhas impressas são as mesmas; só os títulos mudam (Seções 1.1 e 1.2 viraram 2.1.5 e 2.2.3)."""
    legado_exemplos.motivador()
    legado_exemplos.exemplo_1_1()
    legado_exemplos.exemplo_1_2()
    antigo = capsys.readouterr().out
    novo = exemplos.texto_dos_exemplos(exemplos.exemplo_motivador(par1.exemplo_motivador),
                                       exemplos.exemplo_diferenca_de_medias(par1.exemplos_lineares),
                                       exemplos.exemplo_frisch_waugh_lovell(par1.exemplos_lineares))
    assert _sem_titulos(novo) == _sem_titulos(antigo)
    assert len(_sem_titulos(novo)) == 27


def test_constantes_dos_exemplos_iguais_as_do_programa_antigo(par1, legado_exemplos, legado_kalman):
    assert np.array_equal(par1.exemplos_lineares.erros, legado_exemplos.EPS)
    assert par1.exemplos_lineares.efeito == legado_exemplos.TAU
    cfg, k = par1.exemplo_filtro, legado_kalman
    assert (cfg.semente, cfg.n_periodos, cfg.efeito, cfg.nivel_inicial, cfg.variancia_erro, cfg.unidades_por_grupo,
            cfg.variancia_choque_nivel) == (k.SEMENTE, k.T_PER, k.TAU, k.MU1, k.S2_EPS, k.N_GRUPO, k.S2_ETA)
    assert cfg.variancia_da_media == k.H_GRUPO
    assert np.array_equal(exemplo_filtro.OBSERVACAO, k.C) and np.array_equal(exemplo_filtro.TRANSICAO, k.TT)
    assert np.array_equal(exemplo_filtro.cov_do_choque(cfg.variancia_choque_nivel), k.RQR)


@pytest.mark.parametrize("semente", [None, 54, 7])
def test_dados_do_exemplo_iguais_aos_do_programa_antigo(par1, legado_kalman, semente):
    cfg = par1.exemplo_filtro
    nivel_antigo, medias_antigas = legado_kalman.gerar_dados(cfg.semente if semente is None else semente)
    nivel, medias = exemplo_filtro.gera_dados(cfg, semente)
    assert np.array_equal(nivel, nivel_antigo) and np.array_equal(medias, medias_antigas)


CAMPOS = {"estado_predito": "a_pred", "cov_predita": "P_pred", "inovacao": "v", "cov_inovacao": "F", "ganho": "K",
          "estado_filtrado": "a_filt", "cov_filtrada": "P_filt", "observacao": "C"}


def _compara_trajetorias(nova, antiga):
    for campo, chave in CAMPOS.items():
        assert np.array_equal(getattr(nova, campo), antiga[chave]), campo


@pytest.mark.parametrize("variancia_inicial", [None, 1e4])
def test_filtro_do_exemplo_igual_ao_do_programa_antigo(par1, legado_kalman, variancia_inicial):
    cfg = par1.exemplo_filtro
    _, medias = exemplo_filtro.gera_dados(cfg)
    antiga = legado_kalman.filtro(medias, [[cfg.variancia_da_media] * 2] * cfg.n_periodos, kappa=variancia_inicial)
    nova = exemplo_filtro.filtra_modelo_reduzido(medias, exemplo_filtro.variancias_constantes(cfg),
                                                 cfg.variancia_choque_nivel, variancia_inicial=variancia_inicial)
    _compara_trajetorias(nova, antiga)


def test_periodo_2_em_fracoes_igual_ao_do_programa_antigo(par1, legado_kalman):
    cfg = par1.exemplo_filtro
    _, medias = exemplo_filtro.gera_dados(cfg)
    antigo = legado_kalman.conferir_periodo_2(medias)
    novo = exemplo_filtro.confere_periodo_2(medias, Fraction(1, 20), Fraction(1, 10))
    assert novo.com_as_chaves_do_programa_antigo() == antigo
    assert exemplo_filtro.resultados_do_exemplo(cfg).periodo_2_exato == novo


def test_variancias_da_configuracao_viram_as_fracoes_do_programa_antigo(par1):
    """2,25/45 e 0,10 em ponto flutuante dão 1/20 e 1/10, que o programa antigo escreve direto
    (legado/parte1/exemplo_kalman.py:131 e 135); escolha E1-02-02."""
    assert exemplo_filtro.variancias_em_fracoes(par1.exemplo_filtro) == (Fraction(1, 20), Fraction(1, 10))


def test_contas_de_main_iguais_as_do_programa_antigo(par1, legado_kalman):
    """Ganho com kappa = 1e4, intervalo do último período e as duas demonstrações (exemplo_kalman.py:290-338)."""
    cfg, k = par1.exemplo_filtro, legado_kalman
    r = exemplo_filtro.resultados_do_exemplo(cfg)
    medias = r.medias
    variancias = [[k.H_GRUPO, k.H_GRUPO]] * k.T_PER
    antiga = k.filtro(medias, variancias)
    com_kappa = k.filtro(medias, variancias, kappa=1e4)
    assert np.array_equal(r.ganho_do_periodo_1_com_variancia_finita, com_kappa["K"][0])
    assert np.array_equal(r.estado_do_periodo_1_com_variancia_finita, com_kappa["a_filt"][0])
    assert r.efeito_final == antiga["a_filt"][-1, 1]
    assert r.meia_largura_do_intervalo == 1.96 * np.sqrt(antiga["P_filt"][-1, 1, 1])
    contrastes = medias[:, 1] - medias[:, 0]
    # tamanhos de grupo variando (exemplo_kalman.py:322-330)
    gerador = np.random.default_rng(7)
    tamanhos = gerador.poisson(45, (k.T_PER, 2)).clip(10)
    variancias_variando = k.S2_EPS / tamanhos
    filtro_variando = k.filtro(medias, variancias_variando)
    pesos = 1 / variancias_variando.sum(axis=1)
    assert asdict(r.tamanhos_variando) == dict(
        tamanhos=tamanhos.tolist(), efeito_filtrado=filtro_variando["a_filt"][-1, 1],
        media_simples_dos_contrastes=contrastes.mean(),
        media_ponderada_dos_contrastes=(pesos * contrastes).sum() / pesos.sum())
    # dois períodos anteriores ao teste (exemplo_kalman.py:331-338)
    _, medias_de_outra = k.gerar_dados(k.SEMENTE + 1)
    com_antes = np.vstack([medias_de_outra[:2, [0, 0]] + np.array([[0, 0.03], [0, -0.02]]), medias])
    filtro_com_antes = k.filtro(com_antes, [[k.H_GRUPO, k.H_GRUPO]] * (k.T_PER + 2), kappa=1e8, pre=2)
    assert asdict(r.periodos_anteriores) == dict(
        efeito_filtrado=filtro_com_antes["a_filt"][-1, 1], media_dos_contrastes_no_experimento=contrastes.mean(),
        variancia_do_filtro=filtro_com_antes["P_filt"][-1, 1, 1],
        variancia_sem_periodos_anteriores=2 * k.H_GRUPO / k.T_PER,
        linhas_do_ganho_do_efeito_antes=filtro_com_antes["K"][:2, 1].tolist())


def test_filtro_com_periodos_anteriores_igual_ao_do_programa_antigo(par1, legado_kalman):
    cfg = replace(par1.exemplo_filtro, n_periodos=8)
    _, medias = exemplo_filtro.gera_dados(cfg, 11)
    variancias = np.full((8, 2), cfg.variancia_da_media)
    # None: o programa antigo usa 1e8 (exemplo_kalman.py:92); no código novo o valor é informado, e é o da
    # configuração (variancia_inicial_com_periodos_anteriores)
    assert cfg.variancia_inicial_com_periodos_anteriores == 1e8
    for kappa_antigo, variancia_inicial in ((None, cfg.variancia_inicial_com_periodos_anteriores), (1e6, 1e6)):
        antiga = legado_kalman.filtro(medias, variancias.tolist(), kappa=kappa_antigo, pre=3)
        nova = exemplo_filtro.filtra_modelo_reduzido(medias, variancias, cfg.variancia_choque_nivel,
                                                     variancia_inicial=variancia_inicial, periodos_anteriores=3)
        _compara_trajetorias(nova, antiga)


def test_filtro_com_periodos_anteriores_exige_a_variancia_inicial(par1):
    """Sem padrão escondido: com períodos anteriores, a variância inicial vem de quem chama (configuração)."""
    cfg = par1.exemplo_filtro
    _, medias = exemplo_filtro.gera_dados(cfg)
    with pytest.raises(ValueError, match="variancia_inicial"):
        exemplo_filtro.filtra_modelo_reduzido(medias, exemplo_filtro.variancias_constantes(cfg),
                                              cfg.variancia_choque_nivel, periodos_anteriores=2)
