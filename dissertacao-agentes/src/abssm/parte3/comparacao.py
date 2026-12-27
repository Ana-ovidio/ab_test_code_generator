"""Poder planejado de cada análise e a lista de linhas das tabelas e figuras da Seção 3.6.

Migrado de legado/parte3/parte3_figuras.py (previsoes, LINHAS, a lista de linhas de tabelas, CEN_RESTR e
fronteiras). As chaves dos arquivos de resultados são as do código antigo.
"""
import logging
from dataclasses import dataclass, replace

import numpy as np

from abssm.nucleo.poder import poder_teste_z
from abssm.parte3.dimensiona import (modelo_do_exemplo, variancia_efeito_constante, variancia_global_com_regioes,
                                     variancia_planejada)

_registro = logging.getLogger(__name__)


def previsoes(resultado, parametros):
    """Poder planejado de cada análise da comparação, pelas fórmulas do capítulo.

    resultado: conteúdo de parte3_simulacao.json (blocos "parametros" e "plano").
    Fórmulas: equação (3.8) com sigma_eps^2 ("const_m3") e com a variância total ("const_m1", equação
    (3.5)); recursão (3.7) com efeito variável ("var_m3"); expressão sem número da Seção 3.4,
    sigma^2/[pi (1-pi) r T], com o efeito atenuado da equação (3.23) (chaves "grafo_" e "viz_").
    Migrada de previsoes (legado/parte3/parte3_figuras.py:205-226).
    """
    par, plano = resultado["parametros"], resultado["plano"]
    desvio_erro, delta, alfa = par["sigma"], par["delta"], par["alfa"]
    fracao, grafo = parametros.modelo.fracao_tratada, parametros.grafo
    total = plano["n_const"] * plano["T"]
    efeito_global, duracao_grafo = par["tau_D"] + par["tau_V"], plano["T_grafo"]
    unidades = par["regioes"] * par["m"]
    regioes_fino, regioes_grosso = unidades // grafo.bloco_fino, unidades // grafo.bloco_grosso
    kappa_fino = plano["kappa_fino"]
    modelo_variavel = replace(modelo_do_exemplo(parametros, "variavel"), desvio_erro=desvio_erro,
                              desvios_base=tuple(par["sig_base"]), phi=par["phi"],
                              desvio_choque_efeito=par["sig_xi"])

    def poder(efeito_padronizado):
        return float(poder_teste_z(efeito_padronizado, alfa))

    def variancia_regioes(regioes, n_periodos):
        return variancia_global_com_regioes(desvio_erro, fracao, regioes, n_periodos)

    return {
        "const_m3": poder(delta / np.sqrt(variancia_efeito_constante(desvio_erro ** 2, fracao, total))),
        "const_m1": poder(delta / np.sqrt(variancia_efeito_constante(desvio_erro ** 2 + par["s2_base"], fracao,
                                                                     total))),
        "var_m3": poder(delta / np.sqrt(variancia_planejada(plano["n_var"], plano["T"], modelo_variavel))),
        "var_nconst": plano["poder_const_em_var"],
        "grafo_m10": poder(efeito_global / np.sqrt(variancia_regioes(par["regioes"], duracao_grafo))),
        "grafo_m5": poder((par["tau_D"] + kappa_fino * par["tau_V"])
                          / np.sqrt(variancia_regioes(regioes_fino, duracao_grafo))),
        "grafo_m20": poder(efeito_global / np.sqrt(variancia_regioes(regioes_grosso, duracao_grafo))),
        "viz_m10": poder(efeito_global / np.sqrt(variancia_regioes(par["regioes"], duracao_grafo))),
        "viz_m5": poder(kappa_fino * efeito_global / np.sqrt(variancia_regioes(regioes_fino, duracao_grafo))),
        "viz_m20": poder(efeito_global / np.sqrt(variancia_regioes(regioes_grosso, duracao_grafo))),
        "viz_m5_rob": poder(kappa_fino * efeito_global
                            / np.sqrt(variancia_regioes(regioes_fino, plano["T_robusto"]))),
    }


def fronteiras_com_custo(resultado, custo_periodo):
    """Fronteiras das fórmulas com o custo J = n T + c_d T (c_u = 1) em cada duração viável.

    O arquivo da simulação guarda as fronteiras com custo por período nulo; o custo com c_d é acrescentado
    aqui (divergência D9). Devolve cópias: o resultado lido não é alterado.
    Migrada de fronteiras (legado/parte3/parte3_figuras.py:100-106).
    """
    saida = []
    for chave in ("fronteira_const", "fronteira_var"):
        linhas = [dict(linha) for linha in resultado["plano"][chave]]
        for linha in linhas:
            if linha["viavel"]:
                linha["custo_dia"] = linha["total"] + custo_periodo * linha["T"]
        saida.append(linhas)
    return saida[0], saida[1]


def custo_e_duracao(linha):
    """Chave de ordenação do ótimo das fórmulas: menor custo e, em empate, menor duração."""
    return (linha["custo_dia"], linha["T"])


def custo_e_duracao_final(registro):
    """Chave de ordenação dos desenhos aceitos de parte3_restricoes.json: menor custo e, em empate, menor duração.

    Migrada da chave de legado/parte3/parte3_figuras.py:376 (usada na Tabela 3.4 e nos resumos de PRG3-07).
    """
    return (registro["custo"], registro["T_final"])


# Figura 3.9: rótulo, (cenário sem efeito, chave), (cenário com efeito, chave), chave da previsão
# (legado/parte3/parte3_figuras.py:229-241)
LINHAS_DA_FIGURA = [
    ("Constante: diferença de médias", ("const_H0", "m1"), ("const_H1", "m1"), "const_m1"),
    ("Constante: espaço de estados", ("const_H0", "m3_const"), ("const_H1", "m3_const"), "const_m3"),
    ("Variável: efeito suposto constante", ("var_flut_H0", "m3_const"), ("var_flut_H1", "m3_const"), None),
    ("Variável: hiperparâmetros conhecidos", ("var_flut_H0", "m3_var"), ("var_flut_H1", "m3_var"), "var_m3"),
    ("Variável: hiperparâmetros estimados", ("var_flut_H0_emv", "m3_var_emv"), ("var_flut_H1_emv", "m3_var_emv"),
     "var_m3"),
    ("Novidade: efeito suposto constante", ("var_novid_H0", "m3_const"), ("var_novid_H1", "m3_const"), None),
    ("Novidade: hiperparâmetros conhecidos", ("var_novid_H0", "m3_var"), ("var_novid_H1", "m3_var"), "var_m3"),
    ("Novidade: hiperparâmetros estimados", ("var_novid_H0_emv", "m3_var_emv"), ("var_novid_H1_emv", "m3_var_emv"),
     "var_m3"),
    ("Grafo conhecido", ("grafo_H0", "global_m10"), ("grafo_H1", "global_m10"), "grafo_m10"),
    ("Grafo candidato mais fino", ("grafo_H0", "global_m5"), ("grafo_H1", "global_m5"), "grafo_m5"),
    ("Grafo candidato mais grosso", ("grafo_H0", "global_m20"), ("grafo_H1", "global_m20"), "grafo_m20"),
]


@dataclass(frozen=True)
class LinhaDaTabela:
    """Linha da Tabela 3.6: desenho em que a taxa foi medida, onde estão as taxas e a previsão."""

    cenario: str
    analise: str
    desenho: str             # "const", "var" ou "grafo": qual n do plano
    duracao: str             # "T", "T_grafo" ou "T_robusto": qual duração do plano
    sem_efeito: tuple | None
    com_efeito: tuple
    previsao: str | None
    hiperparametros_estimados: bool = False


# Tabela 3.6 (legado/parte3/parte3_figuras.py:295-312)
LINHAS_DA_TABELA = [
    LinhaDaTabela("Efeito constante", "diferença de médias", "const", "T", ("const_H0", "m1"), ("const_H1", "m1"),
                  "const_m1"),
    LinhaDaTabela("", "espaço de estados", "const", "T", ("const_H0", "m3_const"), ("const_H1", "m3_const"),
                  "const_m3"),
    LinhaDaTabela("Efeito variável", "efeito suposto constante", "var", "T", ("var_flut_H0", "m3_const"),
                  ("var_flut_H1", "m3_const"), None),
    LinhaDaTabela("", "hiperparâmetros conhecidos", "var", "T", ("var_flut_H0", "m3_var"),
                  ("var_flut_H1", "m3_var"), "var_m3"),
    LinhaDaTabela("", "hiperparâmetros estimados", "var", "T", ("var_flut_H0_emv", "m3_var_emv"),
                  ("var_flut_H1_emv", "m3_var_emv"), "var_m3", hiperparametros_estimados=True),
    LinhaDaTabela("Efeito variável com novidade", "efeito suposto constante", "var", "T",
                  ("var_novid_H0", "m3_const"), ("var_novid_H1", "m3_const"), None),
    LinhaDaTabela("", "hiperparâmetros conhecidos", "var", "T", ("var_novid_H0", "m3_var"),
                  ("var_novid_H1", "m3_var"), "var_m3"),
    LinhaDaTabela("", "hiperparâmetros estimados", "var", "T", ("var_novid_H0_emv", "m3_var_emv"),
                  ("var_novid_H1_emv", "m3_var_emv"), "var_m3", hiperparametros_estimados=True),
    LinhaDaTabela("Efeito variável, amostra do efeito constante", "hiperparâmetros conhecidos", "const", "T", None,
                  ("var_flut_H1_nconst", "m3_var"), "var_nconst"),
    LinhaDaTabela("Grafo, metade do efeito pelos vizinhos", "grafo verdadeiro", "grafo", "T_grafo",
                  ("grafo_H0", "global_m10"), ("grafo_H1", "global_m10"), "grafo_m10"),
    LinhaDaTabela("", "candidato mais fino", "grafo", "T_grafo", ("grafo_H0", "global_m5"),
                  ("grafo_H1", "global_m5"), "grafo_m5"),
    LinhaDaTabela("", "candidato mais grosso", "grafo", "T_grafo", ("grafo_H0", "global_m20"),
                  ("grafo_H1", "global_m20"), "grafo_m20"),
    LinhaDaTabela("Grafo, todo o efeito pelos vizinhos", "grafo verdadeiro", "grafo", "T_grafo", None,
                  ("grafo_H1_viz", "global_m10"), "viz_m10"),
    LinhaDaTabela("", "candidato mais fino", "grafo", "T_grafo", None, ("grafo_H1_viz", "global_m5"), "viz_m5"),
    LinhaDaTabela("", "candidato mais grosso", "grafo", "T_grafo", None, ("grafo_H1_viz", "global_m20"), "viz_m20"),
    LinhaDaTabela("", "candidato mais fino, pior caso", "grafo", "T_robusto", None,
                  ("grafo_H1_viz_rob", "global_m5"), "viz_m5_rob"),
]

def cenarios_das_restricoes(parametros):
    """Linhas da Tabela 3.5 e da Figura 3.8: rótulo e onde está o resultado em parte3_restricoes.json.

    Cada item é (rótulo, ("fronteira", nome, duração)) ou (rótulo, ("cenarios", nome)). A duração das duas
    primeiras linhas é a do exemplo (otimizacao.duracao_do_exemplo) e as linhas com hiperparâmetros estimados
    seguem restricoes.duracoes_emv, com os nomes de cenário gerados em
    abssm.parte3.restricoes.tarefas_das_restricoes. Com os valores de configs/parte3.toml a lista é a
    constante CEN_RESTR do código antigo (legado/parte3/parte3_figuras.py:325-335).
    """
    duracao = parametros.otimizacao.duracao_do_exemplo
    linhas = [("Efeito constante", ("fronteira", "constante", duracao)),
              ("Efeito variável", ("fronteira", "variavel", duracao)),
              ("Efeito variável com novidade", ("cenarios", "novidade"))]
    linhas += [(f"Hiperparâmetros estimados, $T={duracao_emv}$", ("cenarios", f"emv_T{duracao_emv}"))
               for duracao_emv in parametros.restricoes.duracoes_emv]
    linhas += [("Grafo conhecido", ("cenarios", "grafo_conhecido")),
               ("Grafo candidato mais fino, pior caso", ("cenarios", "grafo_fino_pior_caso")),
               ("Grafo candidato mais grosso", ("cenarios", "grafo_grosso"))]
    return linhas


def resultado_do_cenario(restricoes, chave):
    """Registro do cenário em parte3_restricoes.json; None se o cenário não consta do arquivo.

    Migrada de _pega (legado/parte3/parte3_figuras.py:338-341).
    """
    if chave[0] == "fronteira":
        return next((d for d in restricoes["fronteira"].get(chave[1], []) if d["T"] == chave[2]), None)
    return restricoes["cenarios"].get(chave[1])


def resultados_dos_cenarios(restricoes, parametros):
    """Pares (rótulo, registro) dos cenários de cenarios_das_restricoes que constam de parte3_restricoes.json.

    O cenário ausente é pulado, como no código antigo (legado/parte3/parte3_figuras.py:346 e 399), mas a
    ausência é registrada no log como aviso: a Tabela 3.5 e a Figura 3.8 não perdem linhas em silêncio.
    """
    presentes = []
    for rotulo, chave in cenarios_das_restricoes(parametros):
        dados = resultado_do_cenario(restricoes, chave)
        if dados is None:
            _registro.warning("cenário esperado ausente de parte3_restricoes.json: %s %s; a linha '%s' da Tabela 3.5 "
                              "e da Figura 3.8 não será gerada (rode a etapa restricoes com a mesma configuração)",
                              chave[0], chave[1:], rotulo)
            continue
        presentes.append((rotulo, dados))
    return presentes
