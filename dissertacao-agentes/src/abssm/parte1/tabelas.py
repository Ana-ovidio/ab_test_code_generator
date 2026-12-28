"""PRG1-06: medidas de desempenho e corpo em LaTeX das Tabelas 2.6, 2.7 e 2.8; Tabelas 2.2 e 2.3 do exemplo.

Migrado de legado/parte1/tabelas_cap1.py (br, cobertura, tabela_constante, tabela_tau30, tabela_taubar) e de
resumo (legado/parte1/sim_cap1.py:256-272). O programa antigo usa pandas; aqui as mesmas contas são feitas com
NumPy sobre colunas lidas por abssm.infra.tabular.le_csv: média, variância (denominador R - 1) e mediana
ignoram células vazias, como no pandas, e uma comparação com célula vazia conta como falsa.
"""
import math
from dataclasses import dataclass

import numpy as np

from abssm.infra.tabular import filtra
from abssm.parte1.parametros import (CENARIOS_DE_EFEITO_CONSTANTE, MODELOS_COM_LONGO_PRAZO, MODELOS_DINAMICOS,
                                     NOMES_DOS_CENARIOS, NOMES_DOS_MODELOS_CONSTANTES)

# Os seis cenários, na ordem das tabelas (definidos em abssm.parte1.parametros).
CENARIOS = NOMES_DOS_CENARIOS
# Variante de M3 gravada nos CSV e citada só no resumo impresso (legado/parte1/sim_cap1.py:265).
MODELOS_DO_RESUMO = MODELOS_DINAMICOS + ("M3f",)
# Folga somada antes de truncar no arredondamento meio para cima, constante do código antigo
# (legado/parte1/tabelas_cap1.py:20): evita que um valor como 0,0335, representado em ponto flutuante logo
# abaixo do meio, seja arredondado para baixo. Usada nas Tabelas 2.6 a 2.8 e na conferência dos números do
# texto (docs/escolhas_de_implementacao.md, E1-G-14).
FOLGA_DO_ARREDONDAMENTO = 1e-9


@dataclass(frozen=True)
class MedidasTauConstante:
    """Medidas da Tabela 2.6 de um modelo com tau constante em um cenário (ctx:2395-2400)."""

    media: float
    reqm: float
    razao_de_variancias: float
    cobertura: float


@dataclass(frozen=True)
class MedidasUltimoDia:
    """Medidas de tau_30 de um modelo em um cenário (Tabela 2.7; ctx:2396-2398)."""

    vies: float
    reqm: float
    cobertura: float


@dataclass(frozen=True)
class MedidasLongoPrazo:
    """Medidas de tau_bar de um modelo em um cenário (Tabela 2.8; ctx:2400-2401)."""

    erro_absoluto_mediano: float
    proporcao_acima_do_limiar: float
    cobertura: float


@dataclass(frozen=True)
class ResumoEENaNovidade:
    """Espaço de estados com tau constante quando o efeito varia (ctx:2633-2636)."""

    media_da_estimativa: float
    efeito_medio_acumulado: float
    cobertura_de_tau_bar: float


def arredonda_meio_para_cima(valor, casas):
    """Arredonda meio para cima, com a folga do código antigo (legado/parte1/tabelas_cap1.py:18-20)."""
    return math.floor(valor * 10 ** casas + 0.5 + FOLGA_DO_ARREDONDAMENTO) / 10 ** casas


def com_virgula(valor, casas):
    """Número arredondado meio para cima, com vírgula decimal. Migrada de br (tabelas_cap1.py:18-21).

    Medida indefinida (NaN: nenhuma repetição com a estimativa, o que só ocorre com pouquíssimas repetições no
    perfil rápido) é escrita como "n/d", em vez de interromper a etapa.
    """
    if math.isnan(valor):
        return "n/d"
    return f"{arredonda_meio_para_cima(valor, casas):.{casas}f}".replace(".", ",")


def _media(valores):
    """Média que ignora células vazias; NaN (sem aviso) se não há valores."""
    validos = valores[~np.isnan(valores)]
    return float(validos.mean()) if len(validos) else math.nan


def raiz_do_erro_quadratico_medio(erro):
    """REQM (ctx:2397): raiz da média dos erros ao quadrado."""
    return math.sqrt(_media(erro ** 2))


def cobertura(erro, variancia, quantil):
    """Cobertura, em pontos percentuais, do intervalo estimativa +- quantil * raiz(variância) (ctx:2397).

    Migrada de cobertura (legado/parte1/tabelas_cap1.py:24-25). Repetição sem estimativa conta como não
    coberta, como no pandas.
    """
    if len(erro) == 0:
        return math.nan
    with np.errstate(invalid="ignore"):
        return 100 * float((np.abs(erro) <= quantil * np.sqrt(variancia)).mean())


def variancia_empirica(valores):
    """Variância amostral (denominador R - 1) das estimativas, ignorando células vazias (Series.var do pandas)."""
    validos = valores[~np.isnan(valores)]
    return float(validos.var(ddof=1)) if len(validos) > 1 else math.nan


def mediana(valores):
    """Mediana que ignora células vazias; NaN se não há valores."""
    validos = valores[~np.isnan(valores)]
    return float(np.median(validos)) if len(validos) else math.nan


def proporcao_acima(valores, limiar):
    """Proporção, em pontos percentuais, de valores acima do limiar (célula vazia conta como não acima)."""
    if len(valores) == 0:
        return math.nan
    with np.errstate(invalid="ignore"):
        return 100 * float((valores > limiar).mean())


def do_cenario(tabela, cenario, repeticoes=None):
    """Linhas do cenário; com `repeticoes`, só as de rep < repeticoes (as versões dinâmicas; ctx:2395)."""
    mascara = tabela["cenario"] == cenario
    if repeticoes is not None:
        mascara &= tabela["rep"] < repeticoes
    return filtra(tabela, mascara)


def medidas_tau_constante(monte_carlo, cenario, modelo, quantil):
    """Média, REQM, razão entre a média das variâncias estimadas e a variância empírica, e cobertura.

    Medidas da Tabela 2.6 (ctx:2395-2400), com todas as repetições do cenário.
    """
    grupo = do_cenario(monte_carlo, cenario)
    estimativa, variancia = grupo[f"tau_{modelo}"], grupo[f"var_{modelo}"]
    erro = estimativa - grupo["tau30"]
    return MedidasTauConstante(media=_media(estimativa), reqm=raiz_do_erro_quadratico_medio(erro),
                               razao_de_variancias=_media(variancia) / variancia_empirica(estimativa),
                               cobertura=cobertura(erro, variancia, quantil))


def medidas_ultimo_dia(monte_carlo, cenario, modelo, quantil, repeticoes):
    """Viés, REQM e cobertura de tau_30 nas primeiras `repeticoes` repetições (Tabela 2.7; ctx:2396-2398)."""
    grupo = do_cenario(monte_carlo, cenario, repeticoes)
    erro = grupo[f"tau_{modelo}"] - grupo["tau30"]
    return MedidasUltimoDia(vies=_media(erro), reqm=raiz_do_erro_quadratico_medio(erro),
                            cobertura=cobertura(erro, grupo[f"var_{modelo}"], quantil))


def medidas_longo_prazo(monte_carlo, cenario, modelo, cfg, repeticoes):
    """Erro absoluto mediano de tau_bar, proporção de erros acima do limiar e cobertura (Tabela 2.8; ctx:2400-2401).

    cfg: abssm.parte1.parametros.Medidas.
    """
    grupo = do_cenario(monte_carlo, cenario, repeticoes)
    erro = grupo[f"bar_{modelo}"] - cfg.efeito_longo_prazo
    return MedidasLongoPrazo(
        erro_absoluto_mediano=mediana(np.abs(erro)),
        proporcao_acima_do_limiar=proporcao_acima(np.abs(erro), cfg.limiar_do_erro_de_longo_prazo),
        cobertura=cobertura(erro, grupo[f"varbar_{modelo}"], cfg.quantil_do_intervalo))


def tabela_constante(monte_carlo, cfg):
    """Linhas da Tabela 2.6: modelos com tau constante nos cenários de efeito constante.

    Migrada de tabela_constante (legado/parte1/tabelas_cap1.py:28-39).
    """
    linhas = []
    for cenario in CENARIOS_DE_EFEITO_CONSTANTE:
        for posicao, (modelo, nome) in enumerate(NOMES_DOS_MODELOS_CONSTANTES.items()):
            medidas = medidas_tau_constante(monte_carlo, cenario, modelo, cfg.quantil_do_intervalo)
            linhas.append(f"{cenario if posicao == 0 else '  '} & {nome} & {com_virgula(medidas.reqm, 3)} & "
                          f"{com_virgula(medidas.razao_de_variancias, 2)} & "
                          f"{com_virgula(medidas.cobertura, 1)}\\% \\\\")
        if cenario == CENARIOS_DE_EFEITO_CONSTANTE[0]:
            linhas.append("\\addlinespace")
    return linhas


def tabela_ultimo_dia(monte_carlo, cfg, repeticoes):
    """Linhas da Tabela 2.7: REQM e cobertura de tau_30 em M1, M2, M2c e M3.

    Migrada de tabela_tau30 (legado/parte1/tabelas_cap1.py:42-51).
    """
    linhas = []
    for cenario in CENARIOS:
        celulas = []
        for modelo in MODELOS_DINAMICOS:
            medidas = medidas_ultimo_dia(monte_carlo, cenario, modelo, cfg.quantil_do_intervalo, repeticoes)
            celulas.append(f"{com_virgula(medidas.reqm, 3)} ({com_virgula(medidas.cobertura, 1)}\\%)")
        linhas.append(f"{cenario} & " + " & ".join(celulas) + " \\\\")
    return linhas


def tabela_longo_prazo(monte_carlo, cfg, repeticoes):
    """Linhas da Tabela 2.8: erro absoluto mediano de tau_bar, proporção acima de 0,10 e cobertura.

    Migrada de tabela_taubar (legado/parte1/tabelas_cap1.py:54-64).
    """
    linhas = []
    for cenario in CENARIOS:
        celulas = []
        for modelo in MODELOS_COM_LONGO_PRAZO:
            medidas = medidas_longo_prazo(monte_carlo, cenario, modelo, cfg, repeticoes)
            celulas += [com_virgula(medidas.erro_absoluto_mediano, 3),
                        com_virgula(medidas.proporcao_acima_do_limiar, 1) + "\\%",
                        com_virgula(medidas.cobertura, 1) + "\\%"]
        linhas.append(f"{cenario} & " + " & ".join(celulas) + " \\\\")
    return linhas


def linhas_do_resumo(monte_carlo, cfg, repeticoes):
    """Resumo impresso pelo programa antigo ao fim da simulação, uma linha por cenário e modelo.

    Mesmos formatos de resumo (legado/parte1/sim_cap1.py:256-272): nos cenários de efeito constante, média,
    REQM, razão de variâncias e cobertura dos modelos com tau constante; em todos, REQM e cobertura de tau_30
    de M1, M2, M2c, M3 e M3f e, fora M1, as medidas de tau_bar.
    """
    quantil = cfg.quantil_do_intervalo
    linhas = []
    for cenario in dict.fromkeys(monte_carlo["cenario"].tolist()):
        if cenario in CENARIOS_DE_EFEITO_CONSTANTE:
            n_repeticoes = int((monte_carlo["cenario"] == cenario).sum())
            for modelo in NOMES_DOS_MODELOS_CONSTANTES:
                constante = medidas_tau_constante(monte_carlo, cenario, modelo, quantil)
                linhas.append(f"{cenario} {modelo:7s} R={n_repeticoes} media={constante.media:.3f} "
                              f"REQM={constante.reqm:.3f} razao={constante.razao_de_variancias:.2f} "
                              f"cob={constante.cobertura:.1f}")
        for modelo in MODELOS_DO_RESUMO:
            ultimo_dia = medidas_ultimo_dia(monte_carlo, cenario, modelo, quantil, repeticoes)
            texto = f"{cenario} {modelo:4s} t30 REQM={ultimo_dia.reqm:.3f} cob={ultimo_dia.cobertura:.1f}"
            if modelo != "M1":
                longo_prazo = medidas_longo_prazo(monte_carlo, cenario, modelo, cfg, repeticoes)
                texto += (f" | bar med={longo_prazo.erro_absoluto_mediano:.3f} "
                          f">0,10={longo_prazo.proporcao_acima_do_limiar:.1f} cob={longo_prazo.cobertura:.1f}")
            linhas.append(texto)
    return linhas


def resumo_ee_na_novidade(monte_carlo, cfg, cenario, repeticoes):
    """Espaço de estados com tau constante quando o efeito varia (ctx:2633-2636).

    Média da estimativa no último dia, média do efeito acumulada até esse dia e cobertura de tau_bar, nas
    primeiras `repeticoes` repetições do cenário. Migrada do bloco principal (legado/parte1/sim_cap1.py:291-295).
    """
    grupo = do_cenario(monte_carlo, cenario, repeticoes)
    erro = grupo["tau_ee"] - cfg.efeito_longo_prazo
    return ResumoEENaNovidade(media_da_estimativa=_media(grupo["tau_ee"]),
                              efeito_medio_acumulado=_media(grupo["taumed"]),
                              cobertura_de_tau_bar=cobertura(erro, grupo["var_ee"], cfg.quantil_do_intervalo))


def _com_sinal(valor, casas):
    """Vírgula decimal e sinal de menos tipográfico do LaTeX (modo matemático)."""
    texto = f"{abs(valor):.{casas}f}".replace(".", "{,}")
    return f"${'-' if valor < 0 else ''}{texto}$"


def tabela_dados_do_exemplo(nivel, medias):
    """Linhas da Tabela 2.2 (ctx:1817-1824): período, nível, médias do controle e do tratamento e contraste.

    O programa antigo imprime estas colunas (legado/parte1/exemplo_kalman.py:286-288); o formato em LaTeX é
    escolha (docs/escolhas_de_implementacao.md, E1-02-01).
    """
    linhas = []
    for t in range(len(nivel)):
        valores = (nivel[t], medias[t, 0], medias[t, 1], medias[t, 1] - medias[t, 0])
        linhas.append(f"{t + 1} & " + " & ".join(_com_sinal(valor, 2) for valor in valores) + " \\\\")
    return linhas


def tabela_filtro_do_exemplo(trajetoria):
    """Linhas da Tabela 2.3 (ctx:1853-1862): inovações, linhas do ganho, estados filtrados e variâncias.

    Casas decimais como no texto: inovações e ganho com três, nível filtrado com três, efeito e variâncias com
    quatro. No período 1, a inicialização difusa não produz predição: a inovação fica com travessão e a
    variância predita com infinito. O programa antigo imprime estas grandezas
    (legado/parte1/exemplo_kalman.py:303-310); o formato em LaTeX é escolha (E1-02-01).
    """
    linhas = []
    for t in range(len(trajetoria.inovacao)):
        ganho, inovacao = trajetoria.ganho[t], trajetoria.inovacao[t]
        estado, cov_filtrada = trajetoria.estado_filtrado[t], trajetoria.cov_filtrada[t]
        variancia_predita = trajetoria.cov_predita[t][0, 0]
        if np.isinf(variancia_predita):
            inovacoes, predita = "--- & ---", "$\\infty$"
        else:
            inovacoes = f"{_com_sinal(inovacao[0], 3)} & {_com_sinal(inovacao[1], 3)}"
            predita = _com_sinal(variancia_predita, 4)
        linhas.append(
            f"{t + 1} & {inovacoes} & ({_com_sinal(ganho[0, 0], 3)}; {_com_sinal(ganho[0, 1], 3)}) & "
            f"({_com_sinal(ganho[1, 0], 3)}; {_com_sinal(ganho[1, 1], 3)}) & {_com_sinal(estado[0], 3)} & "
            f"{_com_sinal(estado[1], 4)} & {predita} / {_com_sinal(cov_filtrada[0, 0], 4)} & "
            f"{_com_sinal(cov_filtrada[1, 1], 4)} \\\\")
    return linhas
