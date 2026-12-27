"""Regressão das figuras e tabelas contra legado/parte3/parte3_figuras.py.

Figuras: os mesmos objetos (linhas, textos, áreas, eixos) com os mesmos dados. Tabelas: o mesmo texto.
Os resultados de entrada vêm do código novo com poucas réplicas (já comparado com o antigo nos outros testes).
"""
import copy
import dataclasses
import logging

import matplotlib.pyplot as plt
import numpy as np
import parte3_figuras as legado
import pytest

from abssm.figuras import estilo
from abssm.figuras import parte3 as figuras
from abssm.parte3 import comparacao, tabelas
from abssm.parte3 import restricoes as restricoes_novo


def _descreve(figura):
    """Conteúdo de uma figura: por eixo, linhas, textos, coleções, limites, rótulos e marcas."""
    figura.canvas.draw()
    descricao = [("tamanho", tuple(figura.get_size_inches()))]
    for eixo in figura.axes:
        descricao.append(("limites", eixo.get_xlim() + eixo.get_ylim()))
        descricao.append(("rotulos", (eixo.get_xlabel(), eixo.get_ylabel(), eixo.get_title(loc="left"),
                                      eixo.get_title(loc="center"), eixo.get_xscale(), eixo.get_yscale())))
        descricao.append(("marcas", ([t.get_text() for t in eixo.get_xticklabels()],
                                     [t.get_text() for t in eixo.get_yticklabels()])))
        for linha in eixo.lines:
            descricao.append(("linha", np.asarray(linha.get_xdata(), dtype=float),
                              np.asarray(linha.get_ydata(), dtype=float),
                              (linha.get_color(), linha.get_linestyle(), linha.get_marker(), linha.get_linewidth(),
                               linha.get_markersize(), linha.get_label() if not linha.get_label().startswith("_") else "")))
        for texto in eixo.texts:
            descricao.append(("texto", np.asarray(texto.get_position(), dtype=float), texto.get_text(),
                              texto.get_color(), texto.get_fontsize()))
        for colecao in eixo.collections:
            caminhos = [np.asarray(c.vertices, dtype=float) for c in colecao.get_paths()]
            descricao.append(("colecao", caminhos, np.asarray(colecao.get_facecolor(), dtype=float)))
        for area in eixo.patches:
            descricao.append(("area", np.asarray(area.get_path().vertices, dtype=float),
                              np.asarray(area.get_facecolor(), dtype=float)))
        legenda = eixo.get_legend()
        if legenda is not None:
            descricao.append(("legenda", [t.get_text() for t in legenda.get_texts()], legenda.get_title().get_text()))
    for legenda in figura.legends:
        descricao.append(("legenda_da_figura", [t.get_text() for t in legenda.get_texts()]))
    return descricao


def _compara(novo, antigo):
    assert len(novo) == len(antigo)
    for item_novo, item_antigo in zip(novo, antigo):
        assert item_novo[0] == item_antigo[0]
        for a, b in zip(item_novo[1:], item_antigo[1:], strict=True):
            if isinstance(a, np.ndarray):
                assert a.shape == b.shape and np.allclose(a, b, rtol=1e-10, atol=1e-12, equal_nan=True), item_novo[0]
            elif isinstance(a, list) and a and isinstance(a[0], np.ndarray):
                assert len(a) == len(b)
                for x, y in zip(a, b):
                    assert x.shape == y.shape and np.allclose(x, y, rtol=1e-10, atol=1e-12, equal_nan=True)
            elif isinstance(a, tuple) and a and isinstance(a[0], float):
                assert np.allclose(a, b, rtol=1e-10)
            else:
                assert a == b, item_novo[0]


def _par_de_figuras(nova, antiga):
    try:
        _compara(_descreve(nova), _descreve(antiga))
    finally:
        plt.close(nova)
        plt.close(antiga)


def test_estilo_igual_ao_legado():
    plt.rcdefaults()
    legado.estilo()
    antigo = dict(plt.rcParams)
    plt.rcdefaults()
    estilo.aplica_estilo()
    assert dict(plt.rcParams) == antigo
    assert (estilo.ROXO, estilo.LARANJA, estilo.CINZA, estilo.CINZA_CLARO) == (legado.ROXO, legado.LARANJA,
                                                                              legado.CINZA, legado.CINZA_CLARO)
    assert plt.rcParams["pdf.fonttype"] == 42


def test_figuras_sem_dados_iguais_as_do_legado(par):
    estilo.aplica_estilo()
    _par_de_figuras(figuras.fig_poder_mde(par), legado.fig_poder_mde())
    _par_de_figuras(figuras.fig_grafo_candidato(par), legado.fig_grafo_candidato())


def test_figuras_da_simulacao_iguais_as_do_legado(par_teste, resultado_simulacao):
    estilo.aplica_estilo()
    res = resultado_simulacao
    _par_de_figuras(figuras.fig_variancia(res, par_teste), legado.fig_variancia(copy.deepcopy(res)))
    _par_de_figuras(figuras.fig_grafo_conhecido(res, par_teste), legado.fig_grafo_conhecido(copy.deepcopy(res)))
    _par_de_figuras(figuras.fig_simulacao(res, par_teste), legado.fig_simulacao(copy.deepcopy(res)))
    for aparencia in ("padrao", "computacional"):
        _par_de_figuras(figuras.fig_fronteira(res, par_teste, aparencia),
                        legado.fig_fronteira(copy.deepcopy(res), aparencia))


def test_figura_das_restricoes_igual_a_do_legado(par_teste, resultado_restricoes):
    estilo.aplica_estilo()
    _par_de_figuras(figuras.fig_restricoes(resultado_restricoes, par_teste),
                    legado.fig_restricoes(copy.deepcopy(resultado_restricoes)))


def test_nomes_dos_arquivos_de_figura_sao_os_do_legado(par_teste, resultado_simulacao):
    estilo.aplica_estilo()
    novas = figuras.figuras_da_simulacao(resultado_simulacao, par_teste)
    antigas = legado.todas(copy.deepcopy(resultado_simulacao))
    assert list(novas) == list(antigas)
    for figura in list(novas.values()) + list(antigas.values()):
        plt.close(figura)


def test_previsoes_iguais_as_do_legado(par_teste, resultado_simulacao):
    assert comparacao.previsoes(resultado_simulacao, par_teste) == legado.previsoes(resultado_simulacao)


def test_fronteiras_nao_alteram_o_resultado_lido(par_teste, resultado_simulacao):
    antes = copy.deepcopy(resultado_simulacao)
    constante, variavel = comparacao.fronteiras_com_custo(resultado_simulacao, par_teste.otimizacao.custo_periodo)
    assert resultado_simulacao == antes
    antigas = legado.fronteiras(copy.deepcopy(resultado_simulacao))
    assert (constante, variavel) == antigas


def test_listas_de_linhas_iguais_as_do_legado(par):
    """A lista montada da configuração (duração do exemplo e durações com hiperparâmetros estimados) é CEN_RESTR."""
    assert comparacao.LINHAS_DA_FIGURA == legado.LINHAS
    assert comparacao.cenarios_das_restricoes(par) == legado.CEN_RESTR


def test_cenarios_das_restricoes_seguem_a_configuracao(par):
    """P3-REV-003: mudar a configuração muda as linhas; nenhuma duração fica escrita no código."""
    outro = dataclasses.replace(
        par, otimizacao=dataclasses.replace(par.otimizacao, duracao_do_exemplo=35),
        restricoes=dataclasses.replace(par.restricoes, duracoes_emv=(21, 49)))
    linhas = comparacao.cenarios_das_restricoes(outro)
    assert linhas[0] == ("Efeito constante", ("fronteira", "constante", 35))
    assert linhas[1] == ("Efeito variável", ("fronteira", "variavel", 35))
    assert [chave for _, chave in linhas[3:5]] == [("cenarios", "emv_T21"), ("cenarios", "emv_T49")]
    assert linhas[3][0] == "Hiperparâmetros estimados, $T=21$" and len(linhas) == 8
    nomes_das_tarefas = {tarefa.chave for tarefa in restricoes_novo.tarefas_das_restricoes(outro)}
    assert {chave[1] for _, chave in linhas} <= nomes_das_tarefas


def test_cenario_ausente_e_avisado_no_log(par, caplog):
    """P3-REV-003: cenário esperado que não consta do arquivo é pulado com aviso, não em silêncio."""
    registro = dict(T=28, inicial=[254, 28], aceito=False, passos=[], erro_inicial=[0.05, 0.002], poder_inicial=None)
    arquivo = dict(fronteira=dict(constante=[registro], variavel=[]), cenarios=dict(novidade=dict(registro)))
    with caplog.at_level(logging.WARNING, logger="abssm.parte3.comparacao"):
        presentes = comparacao.resultados_dos_cenarios(arquivo, par)
    assert [rotulo for rotulo, _ in presentes] == ["Efeito constante", "Efeito variável com novidade"]
    avisos = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert len(avisos) == len(comparacao.cenarios_das_restricoes(par)) - 2
    assert any("emv_T42" in aviso for aviso in avisos) and any("grafo_grosso" in aviso for aviso in avisos)
    texto = tabelas.tabela_restricoes_cenarios(arquivo, par)
    assert "Efeito constante" in texto and "Grafo conhecido" not in texto


def test_tabelas_iguais_as_do_legado(par_teste, resultado_simulacao, resultado_restricoes, tmp_path):
    legado.tabelas(copy.deepcopy(resultado_simulacao), str(tmp_path))
    assert tabelas.tabela_fronteira(resultado_simulacao, par_teste) == (tmp_path / "tab_3_fronteira.tex").read_text("utf8")
    assert tabelas.tabela_simulacao(resultado_simulacao, par_teste) == (tmp_path / "tab_3_simulacao.tex").read_text("utf8")
    aceitos = [any(r.get("aceito") for r in resultado_restricoes["fronteira"][nome]) for nome in ("constante", "variavel")]
    if not all(aceitos):
        pytest.skip("com as réplicas de teste alguma fronteira ficou sem desenho aceito; o código antigo não gera a tabela")
    legado.tabelas_restricoes(copy.deepcopy(resultado_restricoes), str(tmp_path))
    assert tabelas.tabela_restricoes_fronteira(resultado_restricoes) == (
        tmp_path / "tab_3_restricoes_fronteira.tex").read_text("utf8")
    assert tabelas.tabela_restricoes_cenarios(resultado_restricoes, par_teste) == (
        tmp_path / "tab_3_restricoes_cenarios.tex").read_text("utf8")
