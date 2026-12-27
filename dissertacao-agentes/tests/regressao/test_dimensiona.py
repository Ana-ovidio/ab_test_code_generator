"""Regressão do dimensionamento pelas fórmulas contra legado/parte3/parte3_dimensiona.py e contra
kb/valores_referencia_parte3.json (tolerância 1e-8)."""
import json

import numpy as np
import parte3_dimensiona as legado
import pytest

from abssm.nucleo.kalman import covariancia_final
from abssm.nucleo.poder import poder_teste_z, soma_quantis
from abssm.nucleo.sistema import monta_sistema
from abssm.parte3 import dimensiona as novo
from abssm.parte3.sugestor import sugere, texto_da_sugestao

TOLERANCIA = 1e-8
BASE = (0.10, 0.005, 0.05)
DURACOES = [7 * j for j in range(1, 9)]


@pytest.fixture(scope="module")
def referencia(raiz):
    return json.loads((raiz / "kb" / "valores_referencia_parte3.json").read_text(encoding="utf-8"))


def modelo(efeito="constante", alvo="tau", regioes=None, nef=None, pi=0.5, base=BASE, phi=0.0, choque=0.0):
    return novo.ModeloPlanejado(desvio_erro=1.5, desvios_base=base, periodo_sazonal=7, variancia_inicial=1e7,
                                fracao_tratada=pi, efeito=efeito, phi=phi, desvio_choque_efeito=choque, alvo=alvo,
                                n_efetivo_vizinhos=nef, regioes=regioes)


@pytest.mark.parametrize("theta", [0.0, 1.0, 2.8015852181, 4.0])
@pytest.mark.parametrize("crit", [None, 2.1])
def test_poder_igual_ao_legado(theta, crit):
    assert poder_teste_z(theta, 0.05, valor_critico=crit) == legado.poder_z(theta, crit=crit)


@pytest.mark.parametrize("alfa, poder", [(0.05, 0.80), (0.01, 0.90), (0.04, 0.82)])
def test_soma_quantis_igual_ao_legado(alfa, poder):
    assert soma_quantis(alfa, poder) == legado.q_ab(alfa, poder)


@pytest.mark.parametrize("efeito", ["constante", "variavel"])
@pytest.mark.parametrize("grafo", [False, True])
def test_sistema_igual_ao_legado(efeito, grafo):
    antigo = legado.sistema(efeito, grafo=grafo, phi=0.7, sig=BASE, sig_xi=0.04)
    sistema = monta_sistema(efeito, com_grafo=grafo, phi=0.7, desvios_base=BASE, desvio_choque_efeito=0.04,
                            periodo_sazonal=7)
    assert np.array_equal(sistema.transicao, antigo["T"])
    assert np.array_equal(sistema.cov_choques, antigo["Q"])
    assert np.array_equal(sistema.observacao, antigo["C"])
    assert sistema.dimensao == antigo["k"]
    assert set(sistema.alvos) == set(antigo["alvos"])
    for nome, vetor in antigo["alvos"].items():
        assert np.array_equal(sistema.alvos[nome], vetor)


@pytest.mark.parametrize("n, pi, nef", [(254, 0.5, None), (300, 0.3, None), (1000, 0.5, 9.0), (2000, 0.7, 19.0)])
def test_cov_observacoes_e_recursao_iguais_ao_legado(n, pi, nef):
    antiga = legado.H_planejada(n, 1.5, pi, nef)
    nova = novo.cov_observacoes_planejada(n, 1.5, pi, nef)
    assert np.array_equal(nova, antiga)
    sis_antigo = legado.sistema("variavel", grafo=nef is not None, phi=0.7, sig=BASE, sig_xi=0.04)
    sis_novo = monta_sistema("variavel", com_grafo=nef is not None, phi=0.7, desvios_base=BASE,
                             desvio_choque_efeito=0.04, periodo_sazonal=7)
    assert np.array_equal(covariancia_final(sis_novo, nova, 21, 1e7), legado.cov_final(sis_antigo, antiga, 21))
    lista = [antiga * (1 + 0.1 * t) for t in range(21)]
    assert np.array_equal(covariancia_final(sis_novo, lista, 21, 1e7), legado.cov_final(sis_antigo, lista, 21))


@pytest.mark.parametrize("n, n_periodos", [(254, 28), (684, 28), (20, 7), (5000, 56)])
def test_variancia_igual_ao_legado(n, n_periodos):
    assert novo.variancia_planejada(n, n_periodos, modelo()) == legado.variancia(n, n_periodos, 1.5, sig=BASE)
    assert (novo.variancia_planejada(n, n_periodos, modelo("variavel", phi=0.7, choque=0.04))
            == legado.variancia(n, n_periodos, 1.5, efeito="variavel", sig=BASE, phi=0.7, sig_xi=0.04))
    assert (novo.variancia_planejada(n, n_periodos, modelo(pi=0.3))
            == legado.variancia(n, n_periodos, 1.5, pi=0.3, sig=BASE))


@pytest.mark.parametrize("alvo", ["direto", "vizinhanca", "global"])
@pytest.mark.parametrize("n", [1000, 2000])
def test_variancia_com_grafo_igual_ao_legado(alvo, n):
    assert (novo.variancia_planejada(n, 21, modelo(alvo=alvo, regioes=100))
            == legado.variancia(n, 21, 1.5, alvo=alvo, regioes=100, sig=BASE))
    assert (novo.variancia_planejada(n, 21, modelo(alvo=alvo, nef=3.6))
            == legado.variancia(n, 21, 1.5, alvo=alvo, nef=3.6, sig=BASE))


@pytest.mark.parametrize("n_periodos", DURACOES)
@pytest.mark.parametrize("crit, poder", [(None, 0.80), (2.0537, 0.82), (3.16, 0.86)])
def test_n_minimo_igual_ao_legado(n_periodos, crit, poder):
    antigo = legado.n_minimo(n_periodos, 0.10, 20, 5000, 0.05, poder, 2, crit=crit, sigma=1.5, efeito="variavel",
                             sig=BASE, phi=0.7, sig_xi=0.04)
    atual = novo.n_minimo(n_periodos, 0.10, 20, 5000, 0.05, poder, 2, modelo("variavel", phi=0.7, choque=0.04),
                          valor_critico=crit)
    assert atual == antigo


def _dimensiona_novo(delta, n_min, n_max, passo, custo_periodo, fator, modelo_planejado):
    linhas, otimo = novo.dimensiona(delta, DURACOES, n_min, n_max, 0.05, 0.80, passo, 1.0, custo_periodo, fator,
                                    modelo_planejado)
    return [linha.como_registro() for linha in linhas], None if otimo is None else otimo.como_registro()


CASOS = {
    "A_efeito_constante": (dict(delta=0.10, n_min=20, n_max=5000, passo=2, custo_periodo=0.0, fator=1.0),
                           dict(), dict(efeito="constante", sig=BASE)),
    "B_efeito_variavel_custo_dia_200": (dict(delta=0.10, n_min=20, n_max=5000, passo=2, custo_periodo=200.0, fator=1.0),
                                        dict(efeito="variavel", phi=0.7, choque=0.04),
                                        dict(efeito="variavel", sig=BASE, phi=0.7, sig_xi=0.04)),
    "C_grafo_conhecido_100_regioes": (dict(delta=0.20, n_min=200, n_max=5000, passo=100, custo_periodo=0.0, fator=1.0),
                                      dict(alvo="global", regioes=100),
                                      dict(efeito="constante", alvo="global", regioes=100, sig=BASE)),
    "D_grafo_candidato_pior_caso": (dict(delta=0.20, n_min=400, n_max=5000, passo=200, custo_periodo=0.0,
                                         fator=1.0 - 1.0 * (1.0 - 0.44)),
                                    dict(alvo="global", regioes=200),
                                    dict(efeito="constante", alvo="global", regioes=200, sig=BASE)),
}


@pytest.mark.parametrize("caso", sorted(CASOS))
def test_dimensiona_igual_ao_legado_e_a_referencia(caso, referencia):
    argumentos, campos_do_modelo, argumentos_antigos = CASOS[caso]
    linhas, otimo = _dimensiona_novo(modelo_planejado=modelo(**campos_do_modelo), **argumentos)
    linhas_antigas, otimo_antigo = legado.dimensiona(
        argumentos["delta"], 1.5, DURACOES, argumentos["n_min"], argumentos["n_max"], c_d=argumentos["custo_periodo"],
        fator_pior_caso=argumentos["fator"], passo=argumentos["passo"], **argumentos_antigos)
    assert linhas == linhas_antigas          # idêntico ao código antigo, campo a campo
    assert otimo == otimo_antigo
    esperado = referencia["dimensionamento"][caso]
    for linha, linha_ref in zip(linhas + [otimo], esperado["linhas"] + [esperado["otimo"]], strict=True):
        assert set(linha) == set(linha_ref)
        for chave, valor in linha_ref.items():
            if isinstance(valor, float):
                assert linha[chave] == pytest.approx(valor, abs=TOLERANCIA)
            else:
                assert linha[chave] == valor


def test_quantis_dimensoes_e_variancias_de_referencia(referencia):
    quantis, variancias = referencia["quantis"], referencia["variancias"]
    q = soma_quantis(0.05, 0.80)
    assert q == pytest.approx(quantis["q_ab_005_080"], abs=TOLERANCIA)
    assert poder_teste_z(q, 0.05) == pytest.approx(quantis["poder_z_theta_q_ab"], abs=TOLERANCIA)
    assert poder_teste_z(0.0, 0.05) == pytest.approx(quantis["poder_z_theta_0"], abs=TOLERANCIA)
    dimensoes = referencia["dimensao_do_estado"]
    for nome, (efeito, grafo) in {"constante_sem_grafo": ("constante", False), "variavel_sem_grafo": ("variavel", False),
                                  "constante_com_grafo": ("constante", True),
                                  "variavel_com_grafo": ("variavel", True)}.items():
        assert monta_sistema(efeito, grafo, 0.0, BASE, 0.0, 7).dimensao == dimensoes[nome]
    variavel = modelo("variavel", phi=0.7, choque=0.04)
    calculadas = {
        "constante_n254_T28": novo.variancia_planejada(254, 28, modelo()),
        "formula_fechada_4sigma2_sobre_nT": novo.variancia_efeito_constante(1.5 ** 2, 0.5, 254 * 28),
        "variavel_n684_T28": novo.variancia_planejada(684, 28, variavel),
        "variavel_n254_T28": novo.variancia_planejada(254, 28, variavel),
        "piso_efeito_variavel_T28": 0.04 ** 2 / ((28 - 1) * (1 - 0.7) ** 2),
        "grafo_global_n1000_r100_T21": novo.variancia_planejada(1000, 21, modelo(alvo="global", regioes=100)),
        "formula_fechada_4sigma2_sobre_rT": novo.variancia_global_com_regioes(1.5, 0.5, 100, 21),
        "grafo_direto_n1000_r100_T21": novo.variancia_planejada(1000, 21, modelo(alvo="direto", regioes=100)),
    }
    assert set(calculadas) == set(variancias)
    for nome, valor in variancias.items():
        assert calculadas[nome] == pytest.approx(valor, abs=TOLERANCIA)


def test_formas_fechadas_identicas_as_contas_do_legado():
    """4 sigma^2/N e 4 sigma^2/(r T) do código antigo, bit a bit (pi = 1/2)."""
    for total in (7112, 1000.0, 123457):
        assert novo.variancia_efeito_constante(1.5 ** 2, 0.5, total) == 4 * 1.5 ** 2 / total
        assert novo.variancia_efeito_constante(1.5 ** 2 + 1.2033, 0.5, total) == 4 * (1.5 ** 2 + 1.2033) / total
    for regioes in (50, 100, 200):
        for n_periodos in DURACOES:
            assert novo.variancia_global_com_regioes(1.5, 0.5, regioes, n_periodos) == 4 * 1.5 ** 2 / (regioes * n_periodos)


ARGUMENTOS_DO_SUGESTOR = [
    ["--delta", "0.10", "--sigma", "1.5"],
    ["--delta", "0.10", "--sigma", "1.5", "--efeito", "variavel", "--phi", "0.7", "--sig-xi", "0.04", "--custo-dia", "200"],
    ["--delta", "0.20", "--sigma", "1.5", "--regioes", "100", "--alvo", "global"],
    ["--delta", "0.20", "--sigma", "1.5", "--regioes", "200", "--alvo", "global", "--kappa-min", "0.44", "--rho-max", "1.0"],
    ["--delta", "0.01", "--sigma", "1.5", "--semanas-max", "2"],
]


@pytest.mark.parametrize("argumentos", ARGUMENTOS_DO_SUGESTOR)
def test_sugestor_imprime_o_mesmo_que_o_legado(argumentos, capsys, monkeypatch):
    from abssm.cli import principal

    monkeypatch.setattr("sys.argv", ["parte3_dimensiona.py"] + argumentos)
    legado.main()
    antigo = capsys.readouterr().out
    principal(["parte3", "sugere"] + argumentos)
    assert capsys.readouterr().out == antigo


def test_sugestor_funcao(par):
    linhas, otimo = sugere(delta=0.10, desvio_erro=1.5, alfa=0.05, poder=0.80, efeito="constante", phi=0.0,
                           desvio_choque_efeito=0.0, desvios_base=BASE, regioes=None, alvo="tau", kappa_min=1.0,
                           rho_max=0.0, semanas_max=8, n_min=None, n_max=5000, custo_periodo=0.0, fracao_tratada=0.5,
                           periodo_sazonal=7, variancia_inicial=1e7, n_min_sem_regioes=20, passo_sem_regioes=2)
    assert (otimo.n, otimo.n_periodos) == (1010, 7)
    assert "Sugestão: n* = 1010" in texto_da_sugestao(linhas, otimo)
    with pytest.raises(ValueError, match="regioes"):
        sugere(delta=0.2, desvio_erro=1.5, alfa=0.05, poder=0.8, efeito="constante", phi=0.0, desvio_choque_efeito=0.0,
               desvios_base=BASE, regioes=None, alvo="global", kappa_min=1.0, rho_max=0.0, semanas_max=8, n_min=None,
               n_max=5000, custo_periodo=0.0, fracao_tratada=0.5, periodo_sazonal=7, variancia_inicial=1e7,
               n_min_sem_regioes=20, passo_sem_regioes=2)
