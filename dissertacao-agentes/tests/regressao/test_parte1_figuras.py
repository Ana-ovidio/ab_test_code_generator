"""Regressão das figuras da Parte 1 contra legado/parte1 (PRG1-02 e PRG1-05).

Figuras 2.2 e 2.3: as funções antigas fig_series e fig_tau_variancias (legado/parte1/exemplo_kalman.py:173-271)
são chamadas com os mesmos dados, gravando em pasta temporária, e os elementos desenhados são comparados um a
um com os das funções novas.

Figuras 2.4 a 2.9: legado/parte1/figuras_cap1.py importa pandas (ausente do ambiente) e, ao ser importado,
desenha e grava em legado/parte1/figuras/ (linhas 70-76); não pode ser chamado sem alterar legado/. A regressão
é contra os dados e as constantes do programa antigo (docs/escolhas_de_implementacao.md, E1-G-15): as
constantes de aparência e os argumentos das seis chamadas são lidos do arquivo antigo (só as atribuições de
constantes são avaliadas, nada é desenhado) e as séries, do CSV guardado.
"""
import ast

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D

from abssm.figuras import parte1 as figuras
from abssm.parte1 import exemplo_filtro

TOLERANCIA = dict(rtol=1e-12, atol=1e-12, equal_nan=True)    # só para vetores desenhados; os dados são os mesmos


# ----------------------------------------------------------------------------- descrição de uma figura
def _linha(linha):
    return ("linha", np.asarray(linha.get_xdata(), dtype=float), np.asarray(linha.get_ydata(), dtype=float),
            (to_rgba(linha.get_color()), linha.get_linestyle(), linha.get_linewidth(), linha.get_marker(),
             linha.get_markersize(), to_rgba(linha.get_markerfacecolor()), to_rgba(linha.get_markeredgecolor()),
             linha.get_markeredgewidth(), linha.get_zorder(), linha.get_alpha(),
             "" if linha.get_label().startswith("_") else linha.get_label()))


def _colecao(colecao):
    return ("colecao", np.asarray(colecao.get_offsets(), dtype=float),
            [np.asarray(caminho.vertices, dtype=float) for caminho in colecao.get_paths()],
            np.asarray(colecao.get_facecolor(), dtype=float), np.asarray(colecao.get_edgecolor(), dtype=float),
            np.asarray(colecao.get_linewidth(), dtype=float), np.asarray(colecao.get_sizes(), dtype=float),
            (colecao.get_zorder(), colecao.get_alpha(),
             "" if colecao.get_label().startswith("_") else colecao.get_label()))


def _texto(texto):
    return ("texto", np.asarray(texto.get_position(), dtype=float),
            (texto.get_text(), to_rgba(texto.get_color()), texto.get_fontsize(), texto.get_ha(), texto.get_va(),
             texto.get_fontweight()))


def _seta(texto):
    """Anotação com seta (a chave do efeito na Figura 2.2): pontas, estilo e cor."""
    seta = getattr(texto, "arrow_patch", None)          # só as anotações (Annotation) têm seta
    if seta is None:
        return ()
    return (np.asarray([texto.xy, texto.xyann], dtype=float),
            (type(seta.get_arrowstyle()).__name__, to_rgba(seta.get_edgecolor()), seta.get_linewidth(),
             seta.shrinkA, seta.shrinkB))


def _legenda(legenda):
    """Textos, alças (linha, marcador, cor), colunas e posição de uma legenda."""
    alcas = []
    for alca in legenda.legend_handles:
        if isinstance(alca, Line2D):
            alcas.append(_linha(alca)[3][:8])            # sem zorder: a legenda cria a própria alça
        else:
            alcas.append((type(alca).__name__, tuple(np.asarray(alca.get_facecolor(), dtype=float).ravel()),
                          tuple(np.asarray(alca.get_edgecolor(), dtype=float).ravel())))
    ancora = legenda.get_bbox_to_anchor()._bbox.get_points() if legenda.get_bbox_to_anchor() is not None else None
    return ("legenda", np.asarray(ancora, dtype=float),
            ([texto.get_text() for texto in legenda.get_texts()], alcas, legenda._ncols, legenda._loc,
             legenda.get_frame_on(), legenda.columnspacing, legenda.handlelength))


def descreve(figura):
    """O que foi desenhado: por eixo, limites, rótulos, marcas, linhas, pontos, áreas, textos e legendas."""
    figura.canvas.draw()
    descricao = [("tamanho", np.asarray(figura.get_size_inches(), dtype=float))]
    parametros = figura.subplotpars
    descricao.append(("margens", np.asarray([parametros.left, parametros.right, parametros.top, parametros.bottom,
                                             parametros.wspace, parametros.hspace], dtype=float)))
    for eixo in figura.axes:
        descricao.append(("posicao", np.asarray(eixo.get_position().get_points(), dtype=float)))
        descricao.append(("limites", np.asarray(eixo.get_xlim() + eixo.get_ylim(), dtype=float)))
        descricao.append(("rotulos", (eixo.get_xlabel(), eixo.get_ylabel(), eixo.get_title(loc="left"),
                                      eixo.get_title(loc="center"), eixo.get_xscale(), eixo.get_yscale(),
                                      eixo.title.get_fontweight(), eixo._left_title.get_fontweight(),
                                      eixo.get_axisbelow(), eixo.spines["top"].get_visible(),
                                      eixo.spines["right"].get_visible(), to_rgba(eixo.spines["left"].get_edgecolor()),
                                      eixo.spines["left"].get_linewidth())))
        descricao.append(("marcas", np.asarray(eixo.get_xticks(), dtype=float), np.asarray(eixo.get_yticks(), dtype=float),
                          ([t.get_text() for t in eixo.get_xticklabels()], [t.get_text() for t in eixo.get_yticklabels()],
                           [t.get_text() for t in eixo.get_yticklabels(minor=True)], eixo.xaxis.get_gridlines()[0].get_visible(),
                           to_rgba(eixo.xaxis.get_gridlines()[0].get_color()), eixo.xaxis.get_gridlines()[0].get_linewidth(),
                           eixo.xaxis.get_ticklabels()[0].get_fontsize(), eixo.xaxis.label.get_fontsize())))
        descricao += [_linha(linha) for linha in eixo.lines]
        descricao += [_colecao(colecao) for colecao in eixo.collections]
        for area in eixo.patches:                           # faixas verticais (axvspan): retângulos em x de dados
            descricao.append(("area", np.asarray(area.get_path().vertices, dtype=float),
                              np.asarray([area.get_x(), area.get_x() + area.get_width()], dtype=float),
                              (to_rgba(area.get_facecolor()), area.get_linewidth(), area.get_zorder())))
        for texto in eixo.texts:
            descricao.append(_texto(texto) + _seta(texto))
        if eixo.get_legend() is not None:
            descricao.append(_legenda(eixo.get_legend()))
    descricao += [_legenda(legenda) for legenda in figura.legends]
    return descricao


def _iguais(novo, antigo, onde):
    if isinstance(novo, np.ndarray):
        assert novo.shape == antigo.shape and np.allclose(novo, antigo, **TOLERANCIA), onde
    elif isinstance(novo, list) and novo and isinstance(novo[0], np.ndarray):
        assert len(novo) == len(antigo), onde
        for x, y in zip(novo, antigo):
            assert x.shape == y.shape and np.allclose(x, y, **TOLERANCIA), onde
    else:
        assert novo == antigo, onde


def compara(nova, antiga):
    """Os mesmos elementos, na mesma ordem, com os mesmos dados e a mesma aparência."""
    assert [item[0] for item in nova] == [item[0] for item in antiga]
    for posicao, (item_novo, item_antigo) in enumerate(zip(nova, antiga)):
        assert len(item_novo) == len(item_antigo), (posicao, item_novo[0])
        for campo, (a, b) in enumerate(zip(item_novo[1:], item_antigo[1:])):
            _iguais(a, b, (posicao, item_novo[0], campo))


# ----------------------------------------------------------------------------- Figuras 2.2 e 2.3
def _figura_antiga(funcao_antiga, estilo_antigo, argumentos, caminho, monkeypatch):
    """Chama a função antiga (que grava e fecha a figura) e devolve a descrição do que ela desenhou.

    plt.close é trocado só durante a chamada, para a figura continuar aberta; a função antiga grava o PDF e o
    PNG em pasta temporária (legado/ não é tocado). O estilo antigo é aplicado sobre o padrão do Matplotlib,
    como em main() (legado/parte1/exemplo_kalman.py:340), dentro de um contexto que é desfeito ao sair.
    """
    abertas = set(plt.get_fignums())
    with plt.rc_context():
        plt.rcdefaults()
        estilo_antigo()
        with monkeypatch.context() as troca:
            troca.setattr(plt, "close", _nao_fecha)
            funcao_antiga(*argumentos, caminho)
        (numero,) = set(plt.get_fignums()) - abertas
        figura = plt.figure(numero)
        try:
            return descreve(figura)
        finally:
            plt.close(figura)


def _nao_fecha(*_argumentos):
    return None


@pytest.fixture(scope="module")
def exemplo(par1):
    return exemplo_filtro.resultados_do_exemplo(par1.exemplo_filtro)


def _trajetoria_antiga(legado_kalman, medias):
    k = legado_kalman
    return k.filtro(medias, [[k.H_GRUPO, k.H_GRUPO]] * k.T_PER)


def test_figura_2_2_igual_a_do_programa_antigo(par1, exemplo, legado_kalman, tmp_path, monkeypatch):
    antiga = _figura_antiga(legado_kalman.fig_series, legado_kalman.estilo,
                            (exemplo.nivel, exemplo.medias, _trajetoria_antiga(legado_kalman, exemplo.medias)),
                            tmp_path / "antiga_series.pdf", monkeypatch)
    with figuras.contexto_do_exemplo():
        figura = figuras.monta_series_do_exemplo(exemplo.nivel, exemplo.medias, exemplo.trajetoria,
                                                 par1.exemplo_filtro.efeito)
        try:
            nova = descreve(figura)
        finally:
            plt.close(figura)
    compara(nova, antiga)
    assert sum(item[0] == "linha" for item in nova) == 4 and sum(item[0] == "colecao" for item in nova) == 2


def test_figura_2_3_igual_a_do_programa_antigo(par1, exemplo, legado_kalman, tmp_path, monkeypatch):
    cfg = par1.exemplo_filtro
    antiga = _figura_antiga(legado_kalman.fig_tau_variancias, legado_kalman.estilo,
                            (exemplo.medias, _trajetoria_antiga(legado_kalman, exemplo.medias)),
                            tmp_path / "antiga_tau_variancias.pdf", monkeypatch)
    with figuras.contexto_do_exemplo():
        figura = figuras.monta_efeito_e_variancias_do_exemplo(exemplo.medias, exemplo.trajetoria, cfg.efeito,
                                                              cfg.quantil_do_intervalo)
        try:
            nova = descreve(figura)
        finally:
            plt.close(figura)
    compara(nova, antiga)
    assert len([item for item in nova if item[0] == "legenda"]) == 2


def test_figuras_do_exemplo_gravam_pdf_e_fecham(par1, exemplo, tmp_path):
    cfg, abertas = par1.exemplo_filtro, plt.get_fignums()
    series = figuras.fig_series_do_exemplo(exemplo.nivel, exemplo.medias, exemplo.trajetoria, cfg.efeito,
                                           tmp_path / "series.pdf")
    variancias = figuras.fig_efeito_e_variancias_do_exemplo(exemplo.medias, exemplo.trajetoria, cfg.efeito,
                                                            cfg.quantil_do_intervalo, tmp_path / "variancias.pdf")
    for caminho in (series, variancias):
        assert caminho.read_bytes().startswith(b"%PDF") and caminho.stat().st_size > 5000
    assert plt.get_fignums() == abertas


def _so_o_estilo(parametros):
    """Parâmetros de aparência: sem os de escolha do backend, que não são estilo e que rcdefaults não repõe."""
    return {chave: valor for chave, valor in parametros.items() if not chave.startswith("backend")}


def test_estilo_do_exemplo_igual_ao_do_programa_antigo(legado_kalman):
    """ESTILO_DO_EXEMPLO e a paleta são os de estilo() e COR (legado/parte1/exemplo_kalman.py:45-52, 154-162)."""
    assert figuras.COR == legado_kalman.COR
    with plt.rc_context():
        plt.rcdefaults()
        legado_kalman.estilo()
        antigo = _so_o_estilo(plt.rcParams)
    with figuras.contexto_do_exemplo():
        novo = _so_o_estilo(plt.rcParams)
    assert novo == antigo and novo["pdf.fonttype"] == 42


# ----------------------------------------------------------------------------- Figuras 2.4 a 2.9
CONSTANTES_ANTIGAS = ("CINZA", "ESTILO", "NOME", "CONST", "NOMEC", "MARG", "LEG", "M", "C", "T", "B")
ARQUIVO_DE_CADA_NOME_ANTIGO = {
    "sim_constantes_efeito": "2.4", "sim_constantes_variancia": "2.5", "sim_det_efeito": "2.6",
    "sim_est_efeito": "2.7", "sim_det_variancia": "2.8", "sim_est_variancia": "2.9"}
# Literais escritos dentro das funções antigas, que não são constantes de módulo (legado/parte1/figuras_cap1.py).
TAMANHO_ANTIGO = (6.3, 2.7)                                     # fig:30
LIMITES_E_MARCAS_DOS_DIAS = ((0, 31), [1, 8, 15, 22, 29])        # fig:32
GRADE_ANTIGA = ("#E6E6E6", .4)                                  # fig:33
LONGO_PRAZO_ANTIGO = (.25, .7, (0, (1, 1.8)))                   # fig:43
EFEITO_DO_DIA_ANTIGO = (.9, (0, (4, 2)), 1)                     # fig:44 (largura, traço, zorder)
SEXTAS_ANTIGAS, COR_DA_FAIXA_ANTIGA = (5, 12, 19, 26), "#EBEBEB"  # fig:60
LIMITES_E_MARCAS_DA_VARIANCIA = ((5e-4, 4.5e-2), [1e-3, 3e-3, 1e-2, 3e-2])   # fig:62
ROTULOS_DO_EFEITO = (r"Efeito estimado no dia $t$", r"Efeito verdadeiro do dia, $\tau_t$",
                     r"Efeito de longo prazo, $\bar{\tau}$", r"Efeito verdadeiro, $\tau$")       # fig:47-53
ROTULOS_DA_VARIANCIA = (r"Variância estimada no dia $t$", "Sexta-feira a domingo")              # fig:64-66


@pytest.fixture(scope="module")
def antigo_das_figuras(raiz):
    """Constantes, estilo e as seis chamadas de legado/parte1/figuras_cap1.py, lidos sem importar o arquivo.

    Só as atribuições das constantes de CONSTANTES_ANTIGAS são avaliadas (dicionários, listas e a função T dos
    títulos); os argumentos das chamadas a efeito e variancia do fim do arquivo são avaliados com essas
    constantes. Nenhuma função antiga é executada: nada é lido de CSV, desenhado ou gravado.
    """
    arvore = ast.parse((raiz / "legado" / "parte1" / "figuras_cap1.py").read_text(encoding="utf-8"))
    espaco, estilo, chamadas = {}, None, []
    for no in arvore.body:
        if isinstance(no, ast.Assign):
            nomes = [alvo.id for alvo in no.targets if isinstance(alvo, ast.Name)]
            if nomes and set(nomes) <= set(CONSTANTES_ANTIGAS):
                exec(compile(ast.Module([no], []), "figuras_cap1.py", "exec"), espaco)     # só constantes
        elif isinstance(no, ast.Expr) and isinstance(no.value, ast.Call):
            chamada = no.value
            funcao = ast.unparse(chamada.func)
            if funcao == "plt.rcParams.update":
                estilo = ast.literal_eval(chamada.args[0])
            elif funcao in ("efeito", "variancia"):
                argumentos = [eval(compile(ast.Expression(a), "figuras_cap1.py", "eval"), espaco) for a in chamada.args]
                opcoes = {k.arg: ast.literal_eval(k.value) for k in chamada.keywords}
                chamadas.append((funcao, argumentos, opcoes))
    assert set(CONSTANTES_ANTIGAS) <= set(espaco) and estilo is not None and len(chamadas) == 6
    return dict(constantes=espaco, estilo=estilo, chamadas=chamadas)


@pytest.fixture(scope="module")
def figuras_novas(guardados_parte1, par1):
    """Descrição das seis figuras novas montadas com o acompanhamento diário guardado: {número: descrição}."""
    gerador = par1.gerador
    with figuras.contexto_da_simulacao():
        montadas = figuras.monta_figuras_da_simulacao(guardados_parte1["diario"], gerador.efeito_longo_prazo,
                                                      gerador.dias_da_semana_com_fator, par1.estimacao.periodo_sazonal)
        try:
            return {numero: (descreve(figura), figura.get_size_inches().tolist(), len(figura.axes))
                    for numero, figura in montadas.items()}
        finally:
            for figura in montadas.values():
                plt.close(figura)


def test_estilo_e_constantes_da_simulacao_iguais_aos_do_programa_antigo(antigo_das_figuras):
    c = antigo_das_figuras["constantes"]
    assert figuras.ESTILO_DA_SIMULACAO == antigo_das_figuras["estilo"]                           # fig:12-14
    assert (figuras.CINZA, figuras.ESTILO_DOS_DINAMICOS, figuras.NOMES_DOS_DINAMICOS) == (c["CINZA"], c["ESTILO"], c["NOME"])
    assert (figuras.ESTILO_DOS_CONSTANTES, figuras.NOMES_DOS_MODELOS_CONSTANTES) == (c["CONST"], c["NOMEC"])
    assert (figuras.MARGENS, figuras.LEGENDA) == (c["MARG"], c["LEG"])
    assert (list(figuras.MODELOS_DINAMICOS), list(figuras.NOMES_DOS_MODELOS_CONSTANTES)) == (c["M"], c["C"])
    assert figuras.TITULOS_DAS_BASES == c["B"]
    assert (figuras.COR_DA_FAIXA_DE_FIM_DE_SEMANA, figuras.MARCAS_DO_EIXO_DOS_DIAS) == (
        COR_DA_FAIXA_ANTIGA, LIMITES_E_MARCAS_DOS_DIAS[1])
    assert (figuras.LIMITES_DA_VARIANCIA, figuras.MARCAS_DA_VARIANCIA) == LIMITES_E_MARCAS_DA_VARIANCIA


def _linhas_do_eixo(descricao, indice_do_eixo):
    """Itens do eixo de índice dado: a descrição de cada eixo começa no item "posicao"."""
    inicios = [i for i, item in enumerate(descricao) if item[0] == "posicao"]
    fim = inicios[indice_do_eixo + 1] if indice_do_eixo + 1 < len(inicios) else len(descricao)
    return descricao[inicios[indice_do_eixo]:fim]


def _estilo_esperado(estilo):
    """Propriedades de uma linha desenhada com plot(..., **estilo), pela mesma descrição das linhas novas."""
    return _linha(Line2D([], [], **estilo))[3][:9]


def _serie_do_csv(diario, cenario, coluna):
    """Coluna do cenário, em ordem de dia: d[d.cenario == c].sort_values("dia") do programa antigo (fig:42)."""
    mascara = diario["cenario"] == cenario
    ordem = np.argsort(diario["dia"][mascara], kind="stable")
    return diario[coluna][mascara][ordem]


def test_figuras_da_simulacao_iguais_aos_dados_e_constantes_do_codigo_antigo(antigo_das_figuras, figuras_novas,
                                                                              guardados_parte1):
    """Cada uma das seis chamadas de figuras_cap1.py:70-76 tem a figura nova correspondente, com os mesmos
    painéis, títulos, séries (as colunas do CSV guardado), estilos, limites, faixas e legendas."""
    diario = guardados_parte1["diario"]
    dias = np.arange(1, 31)                                                                      # fig:27
    conferidas = []
    for funcao, argumentos, opcoes in antigo_das_figuras["chamadas"]:
        if funcao == "efeito":
            cenarios, titulos, modelos, estilos, nomes, nome, limites = argumentos
            com_efeito_do_dia = opcoes.get("real", True)
        else:
            cenarios, titulos, modelos, estilos, nomes, nome = argumentos
        numero = ARQUIVO_DE_CADA_NOME_ANTIGO[nome]
        assert figuras.ARQUIVOS_DA_SIMULACAO[numero] == f"fig_{numero.replace('.', '_')}_{nome}.pdf"
        descricao, tamanho, n_eixos = figuras_novas[numero]
        assert tuple(tamanho) == TAMANHO_ANTIGO and n_eixos == len(cenarios)
        for indice, (cenario, titulo) in enumerate(zip(cenarios, titulos)):
            eixo = _linhas_do_eixo(descricao, indice)
            limites_do_eixo = next(item for item in eixo if item[0] == "limites")[1]
            rotulos = next(item for item in eixo if item[0] == "rotulos")[1]
            marcas = next(item for item in eixo if item[0] == "marcas")
            linhas = [item for item in eixo if item[0] == "linha"]
            areas = [item for item in eixo if item[0] == "area"]
            assert tuple(limites_do_eixo[:2]) == LIMITES_E_MARCAS_DOS_DIAS[0]
            assert marcas[1].tolist() == LIMITES_E_MARCAS_DOS_DIAS[1]
            assert rotulos[0] == "Dia $t$" and rotulos[2] == titulo
            assert marcas[3][4:6] == (to_rgba(GRADE_ANTIGA[0]), GRADE_ANTIGA[1])
            esperadas = []                                     # (x, y, estilo) na ordem em que o antigo desenha
            if funcao == "efeito":
                valor, largura, traco = LONGO_PRAZO_ANTIGO
                esperadas.append((np.array([0.0, 1.0]), np.array([valor, valor]),
                                  _estilo_esperado(dict(color=antigo_das_figuras["constantes"]["CINZA"], lw=largura,
                                                        ls=traco))))
                if com_efeito_do_dia:
                    largura, traco, zorder = EFEITO_DO_DIA_ANTIGO
                    esperadas.append((dias, _serie_do_csv(diario, cenario, "tau_t"), _estilo_esperado(
                        dict(color=antigo_das_figuras["constantes"]["CINZA"], lw=largura, ls=traco, zorder=zorder))))
                prefixo = "tau_"
                assert tuple(limites_do_eixo[2:]) == tuple(limites)
                assert rotulos[1] == (ROTULOS_DO_EFEITO[0] if indice == 0 else "") and rotulos[5] == "linear"
                assert areas == []
            else:
                prefixo = "var_"
                assert tuple(limites_do_eixo[2:]) == LIMITES_E_MARCAS_DA_VARIANCIA[0]
                assert marcas[2].tolist() == LIMITES_E_MARCAS_DA_VARIANCIA[1]
                if indice == 0:                                # eixo y compartilhado: só o primeiro painel tem rótulos
                    assert marcas[3][1] == ["0,001", "0,003", "0,01", "0,03"] and set(marcas[3][2]) <= {""}
                assert rotulos[1] == (ROTULOS_DA_VARIANCIA[0] if indice == 0 else "") and rotulos[5] == "log"
                assert len(areas) == len(SEXTAS_ANTIGAS)
                for area, sexta in zip(areas, SEXTAS_ANTIGAS):
                    assert area[2].tolist() == [sexta - .5, sexta + 2.5]                        # fig:60
                    assert area[3] == (to_rgba(COR_DA_FAIXA_ANTIGA), 0.0, 0)
            esperadas += [(dias, _serie_do_csv(diario, cenario, prefixo + modelo), _estilo_esperado(estilos[modelo]))
                          for modelo in modelos]
            assert len(linhas) == len(esperadas), (numero, cenario)
            for linha, (x, y, estilo) in zip(linhas, esperadas):
                assert np.array_equal(linha[1], np.asarray(x, dtype=float)), (numero, cenario)
                assert np.array_equal(linha[2], np.asarray(y, dtype=float)), (numero, cenario)
                assert linha[3][:9] == estilo, (numero, cenario)
        # legenda da figura (fig:48-54 e fig:65-66)
        (legenda,) = [item for item in descricao if item[0] == "legenda"]
        textos, alcas = legenda[2][0], legenda[2][1]
        cinza = antigo_das_figuras["constantes"]["CINZA"]
        esperados = [nomes[modelo] for modelo in modelos]
        alcas_esperadas = [_estilo_esperado(estilos[modelo])[:8] for modelo in modelos]
        if funcao == "variancia":
            esperados.append(ROTULOS_DA_VARIANCIA[1])
            assert alcas[-1][0] == "Rectangle" and alcas[-1][1] == to_rgba(COR_DA_FAIXA_ANTIGA)
            alcas = alcas[:-1]
        elif com_efeito_do_dia:
            esperados += list(ROTULOS_DO_EFEITO[1:3])
            alcas_esperadas += [
                _estilo_esperado(dict(color=cinza, lw=EFEITO_DO_DIA_ANTIGO[0], ls=EFEITO_DO_DIA_ANTIGO[1]))[:8],
                _estilo_esperado(dict(color=cinza, lw=LONGO_PRAZO_ANTIGO[1], ls=LONGO_PRAZO_ANTIGO[2]))[:8]]
        else:
            esperados.append(ROTULOS_DO_EFEITO[3])
            alcas_esperadas.append(
                _estilo_esperado(dict(color=cinza, lw=LONGO_PRAZO_ANTIGO[1], ls=LONGO_PRAZO_ANTIGO[2]))[:8])
        assert textos == esperados and alcas == alcas_esperadas, numero
        opcoes_da_legenda = antigo_das_figuras["constantes"]["LEG"]
        assert legenda[2][2] == opcoes_da_legenda["ncol"] and legenda[2][4] is False             # legend.frameon
        assert (legenda[2][5], legenda[2][6]) == (opcoes_da_legenda["columnspacing"], opcoes_da_legenda["handlelength"])
        margens = next(item for item in descricao if item[0] == "margens")[1]
        m = antigo_das_figuras["constantes"]["MARG"]
        assert margens[:5].tolist() == [m["left"], m["right"], m["top"], m["bottom"], m["wspace"]]
        conferidas.append(numero)
    assert sorted(conferidas) == sorted(figuras.ARQUIVOS_DA_SIMULACAO)


def test_linha_do_longo_prazo_segue_a_configuracao(guardados_parte1, par1):
    """O efeito de longo prazo desenhado é o argumento (configuração), não um literal do módulo (P1-REV-002)."""
    with figuras.contexto_da_simulacao():
        figura = figuras.monta_efeito_por_dia(
            guardados_parte1["diario"], ["DC", "EC"], figuras.TITULOS_DAS_BASES, ("simples",),
            figuras.ESTILO_DOS_CONSTANTES, figuras.NOMES_DOS_MODELOS_CONSTANTES, figuras.LIMITES_DOS_CONSTANTES,
            0.4, com_efeito_do_dia=False)
        try:
            assert [list(linha.get_ydata()) for eixo in figura.axes for linha in eixo.lines[:1]] == [[0.4, 0.4]] * 2
        finally:
            plt.close(figura)
    assert par1.gerador.efeito_longo_prazo == par1.medidas.efeito_longo_prazo == LONGO_PRAZO_ANTIGO[0]
