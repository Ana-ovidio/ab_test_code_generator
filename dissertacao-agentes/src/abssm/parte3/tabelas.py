"""Tabelas 3.2 a 3.6 do Capítulo 3, em LaTeX (apenas o ambiente tabular).

Tabelas 3.2, 3.4, 3.5 e 3.6: migradas de legado/parte3/parte3_figuras.py (tabelas e tabelas_restricoes), com
o mesmo texto de saída. Tabela 3.3: inferida do texto (PRG3-05). As funções devolvem o texto; a gravação fica
na CLI.
"""
import logging

import numpy as np

from abssm.parte3.comparacao import (LINHAS_DA_TABELA, custo_e_duracao, custo_e_duracao_final,
                                     fronteiras_com_custo, previsoes, resultados_dos_cenarios)
from abssm.parte3.dimensiona import modelo_do_exemplo, variancia_planejada

_registro = logging.getLogger(__name__)

ALVOS_DA_TABELA_3_3 = ("direto", "vizinhanca", "global")


def com_ponto_de_milhar(valor):
    """Inteiro com ponto de milhar (legado/parte3/parte3_figuras.py:266-267)."""
    return f"{valor:,.0f}".replace(",", ".")


def com_virgula_decimal(valor, casas=3):
    """Número com vírgula decimal em LaTeX (legado/parte3/parte3_figuras.py:270-271)."""
    return f"{valor:.{casas}f}".replace(".", "{,}")


def tabela_fronteira(simulacao, parametros):
    """Tabela 3.2: menor n por duração, total n T e custo J, com asterisco no menor custo de cada caso.

    Migrada de tabelas (legado/parte3/parte3_figuras.py:274-289); arquivo tab_3_fronteira.tex.
    """
    fronteira_constante, fronteira_variavel = fronteiras_com_custo(simulacao, parametros.otimizacao.custo_periodo)
    otimo_constante = min((linha for linha in fronteira_constante if linha["viavel"]), key=custo_e_duracao)
    otimo_variavel = min((linha for linha in fronteira_variavel if linha["viavel"]), key=custo_e_duracao)

    def celulas(linha, otimo):
        if not linha["viavel"]:
            return r"\multicolumn{3}{c}{inviável}"
        return (f"{com_ponto_de_milhar(linha['n'])} & {com_ponto_de_milhar(linha['total'])} & "
                f"{com_ponto_de_milhar(linha['custo_dia'])}{'*' if linha is otimo else ''}")

    texto = [r"\begin{tabular}{@{}r rrr rrr@{}}", r"\toprule",
             r" & \multicolumn{3}{c}{Efeito constante} & \multicolumn{3}{c}{Efeito variável} \\",
             r"\cmidrule(lr){2-4}\cmidrule(l){5-7}",
             r"$T$ & $n^{*}(T)$ & $n^{*}T$ & $J$ & $n^{*}(T)$ & $n^{*}T$ & $J$ \\", r"\midrule"]
    for constante, variavel in zip(fronteira_constante, fronteira_variavel):
        texto.append(f"{constante['T']} & {celulas(constante, otimo_constante)} & "
                     f"{celulas(variavel, otimo_variavel)} \\\\")
    texto += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(texto) + "\n"


def tabela_simulacao(simulacao, parametros):
    """Tabela 3.6: erro tipo I e poder simulados com 1,96, com erro-padrão de Monte Carlo, e poder planejado.

    Migrada de tabelas (legado/parte3/parte3_figuras.py:291-321); arquivo tab_3_simulacao.tex.
    """
    cenarios, previsto, plano = simulacao["cenarios"], previsoes(simulacao, parametros), simulacao["plano"]
    unidades = {"const": plano["n_const"], "var": plano["n_var"],
                "grafo": simulacao["parametros"]["regioes"] * simulacao["parametros"]["m"]}

    def taxa(cenario, chave):
        valor = cenarios[cenario][chave]
        return f"{com_virgula_decimal(valor['taxa'])} ({com_virgula_decimal(valor['ep'])})"

    texto = [r"\begin{tabularx}{\textwidth}{@{}>{\raggedright\arraybackslash}p{36mm}"
             r">{\raggedright\arraybackslash}Xrrccc@{}}", r"\toprule",
             r"Cenário & Análise & $n$ & $T$ & Erro tipo I & Poder & Planejado \\", r"\midrule"]
    for linha in LINHAS_DA_TABELA:
        if linha.cenario and len(texto) > 4:
            texto.append(r"\addlinespace")
        texto.append(
            f"{linha.cenario} & {linha.analise} & {com_ponto_de_milhar(unidades[linha.desenho])} & "
            f"{plano[linha.duracao]} & {taxa(*linha.sem_efeito) if linha.sem_efeito else '--'} & "
            f"{taxa(*linha.com_efeito)} & "
            f"{com_virgula_decimal(previsto[linha.previsao]) if linha.previsao else '--'} \\\\")
    texto += [r"\bottomrule", r"\end{tabularx}"]
    return "\n".join(texto) + "\n"


def _otimo_aceito(fronteira, nome):
    aceitos = [registro for registro in fronteira if registro.get("aceito")]
    if not aceitos:
        # o código antigo interrompe a execução neste caso (parte3_figuras.py:376); aqui a tabela sai sem
        # asterisco e a ocorrência é registrada (pode acontecer no perfil rápido, com poucas réplicas)
        _registro.warning("fronteira %s: nenhum desenho aceito; a tabela sai sem marca de menor custo", nome)
        return None
    return min(aceitos, key=custo_e_duracao_final)


def tabela_restricoes_fronteira(restricoes):
    """Tabela 3.4: desenhos aceitos pelas restrições simuladas, por duração (n(0), c, n e J).

    Migrada de tabelas_restricoes (legado/parte3/parte3_figuras.py:372-387); arquivo
    tab_3_restricoes_fronteira.tex.
    """
    fronteira_constante = restricoes["fronteira"]["constante"]
    fronteira_variavel = restricoes["fronteira"]["variavel"]
    otimo_constante = _otimo_aceito(fronteira_constante, "constante")
    otimo_variavel = _otimo_aceito(fronteira_variavel, "variavel")

    def celulas(registro, otimo):
        if not registro.get("aceito"):
            return r"\multicolumn{4}{c}{inviável}"
        return (f"{com_ponto_de_milhar(registro['inicial'][0])} & {com_virgula_decimal(registro['c'], 2)} & "
                f"{com_ponto_de_milhar(registro['n'])} & {com_ponto_de_milhar(registro['custo'])}"
                f"{'*' if registro is otimo else ''}")

    texto = [r"\begin{tabular}{@{}r rrrr rrrr@{}}", r"\toprule",
             r" & \multicolumn{4}{c}{Efeito constante} & \multicolumn{4}{c}{Efeito variável} \\",
             r"\cmidrule(lr){2-5}\cmidrule(l){6-9}",
             r"$T$ & $n^{(0)}$ & $c$ & $n$ & $J$ & $n^{(0)}$ & $c$ & $n$ & $J$ \\", r"\midrule"]
    for constante, variavel in zip(fronteira_constante, fronteira_variavel):
        texto.append(f"{constante['T']} & {celulas(constante, otimo_constante)} & "
                     f"{celulas(variavel, otimo_variavel)} \\\\")
    texto += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(texto) + "\n"


def tabela_restricoes_cenarios(restricoes, parametros):
    """Tabela 3.5: erro tipo I com 1,96 no desenho das fórmulas e desenho aceito, com os limites de (3.17).

    As linhas são as de comparacao.cenarios_das_restricoes(parametros); cenário ausente do arquivo é pulado
    com aviso no log.
    Migrada de tabelas_restricoes (legado/parte3/parte3_figuras.py:389-408); arquivo
    tab_3_restricoes_cenarios.tex.
    """
    def taxa_e_erro(par):
        return f"{com_virgula_decimal(par[0])} ({com_virgula_decimal(par[1])})"

    texto = [r"\begin{tabularx}{\textwidth}{@{}>{\raggedright\arraybackslash}Xcccccc@{}}", r"\toprule",
             r" & \multicolumn{2}{c}{Fórmulas, valor crítico 1,96} & \multicolumn{4}{c}{Desenho aceito} \\",
             r"\cmidrule(lr){2-3}\cmidrule(l){4-7}",
             r"Cenário & $(n,T)$ & Erro tipo I & $c$ & $(n,T)$ & Erro tipo I & Poder \\", r"\midrule"]
    for rotulo, dados in resultados_dos_cenarios(restricoes, parametros):
        if dados.get("inicial"):
            inicial = f"({com_ponto_de_milhar(dados['inicial'][0])}; {dados['inicial'][1]})"
        else:
            inicial = "--"
        erro_inicial = taxa_e_erro(dados["erro_inicial"]) if "erro_inicial" in dados else "--"
        if dados.get("aceito"):
            final = (f"{com_virgula_decimal(dados['c'], 2)} & ({com_ponto_de_milhar(dados['n'])}; "
                     f"{dados['T_final']}) & {com_virgula_decimal(dados['erro'])} "
                     f"[{com_virgula_decimal(dados['erro_ls'])}] & "
                     f"{com_virgula_decimal(dados['poder'])} [{com_virgula_decimal(dados['poder_li'])}]")
        else:
            critico = com_virgula_decimal(dados["c"], 2) if dados.get("c") else "--"
            final = f"{critico} & " + r"\multicolumn{3}{c}{nenhum desenho aceito}"
        texto.append(f"{rotulo} & {inicial} & {erro_inicial} & {final} \\\\")
    texto += [r"\bottomrule", r"\end{tabularx}"]
    return "\n".join(texto) + "\n"


# ----------------------------------------------------------------------------- Tabela 3.3 (PRG3-05)
def erros_padrao_com_grafo(parametros):
    """Erros-padrão planejados dos efeitos direto, de vizinhança e global, por tamanho de região.

    Implementa a Tabela 3.3: raiz da variância da equação (3.19), isto é, de l'P_{T|T} l pela recursão de
    covariância com a esperança de X'X, com r regiões, T períodos, sigma_eps e pi do exemplo
    (contexto/dissertacao_AnaOvidio.md:4794-4798). O número efetivo de vizinhos é m - 1 (regiões de m
    unidades com pesos iguais, contexto/dissertacao_AnaOvidio.md:4778).
    Devolve uma lista de dicionários: unidades por região, n, vizinhos efetivos e os três erros-padrão.
    """
    regioes, n_periodos = parametros.grafo.regioes, parametros.tabela_grafo.n_periodos
    linhas = []
    for tamanho in parametros.tabela_grafo.tamanhos_de_regiao:
        n = regioes * tamanho
        erros = {}
        for alvo in ALVOS_DA_TABELA_3_3:
            modelo = modelo_do_exemplo(parametros, "constante", alvo=alvo, regioes=regioes)
            erros[alvo] = float(np.sqrt(variancia_planejada(n, n_periodos, modelo)))
        linhas.append(dict(unidades_por_regiao=tamanho, n=n, n_efetivo_vizinhos=tamanho - 1, **erros))
    return linhas


def tabela_erros_padrao_grafo(parametros):
    """Tabela 3.3 em LaTeX: três casas decimais, vírgula decimal e ponto de milhar (formato impresso).

    Arquivo tab_3_3_erros_padrao_grafo.tex (nenhum programa antigo grava esta tabela).
    """
    texto = [r"\begin{tabular}{@{}rrrccc@{}}", r"\toprule",
             r"Unidades por região & $n$ & $\bar{N}^{\mathrm{ef}}$ & Efeito direto & Efeito de vizinhança & "
             r"Efeito global \\", r"\midrule"]
    for linha in erros_padrao_com_grafo(parametros):
        texto.append(f"{linha['unidades_por_regiao']} & {com_ponto_de_milhar(linha['n'])} & "
                     f"{linha['n_efetivo_vizinhos']} & {com_virgula_decimal(linha['direto'])} & "
                     f"{com_virgula_decimal(linha['vizinhanca'])} & {com_virgula_decimal(linha['global'])} \\\\")
    texto += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(texto) + "\n"
