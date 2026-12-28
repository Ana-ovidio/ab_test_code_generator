"""Comparação da simulação refeita com os resultados guardados do código antigo (legado/parte1/*.csv).

Regra de aceitação adotada até a resposta da autora à lacuna L1-M-002 (fluxo/parte1/inventario.json): as
colunas dos estimadores sem otimização numérica devem coincidir com as guardadas, linha a linha, dentro da
tolerância; as colunas que dependem da máxima verossimilhança (M3 e espaço de estados com tau constante) não
se reproduzem bit a bit fora da máquina original (legado/parte1/README.md:51) e são conferidas pelas medidas
das tabelas, com os limites que o README relata: REQM igual na terceira casa e cobertura até 1,5 ponto.
"""
import math

import numpy as np

from abssm.parte1 import tabelas

# Colunas que não dependem do filtro nem do otimizador (gerador, linear simples, determinístico, M1, M2, M2c).
SEM_OTIMIZACAO_NAS_REPETICOES = (
    "tau30", "taumed", "tau_simples", "var_simples", "tau_det", "var_det", "tau_M1", "var_M1", "tau_M2", "var_M2",
    "bar_M2", "varbar_M2", "tau_M2c", "var_M2c", "bar_M2c", "varbar_M2c")
SEM_OTIMIZACAO = {
    "diario": ("tau_t", "tau_M1", "var_M1", "tau_M2", "var_M2", "tau_M2c", "var_M2c", "tau_simples", "var_simples",
               "tau_det", "var_det", "phi_M2"),
    "repeticoes": SEM_OTIMIZACAO_NAS_REPETICOES, "sensibilidade": SEM_OTIMIZACAO_NAS_REPETICOES, "checagem": ()}
CHAVE_DA_LINHA = {"diario": "dia", "repeticoes": "rep", "sensibilidade": "rep", "checagem": "rep"}


def _indice_das_linhas(tabela, chave):
    return {(cenario, int(valor)): posicao
            for posicao, (cenario, valor) in enumerate(zip(tabela["cenario"].tolist(), tabela[chave].tolist()))}


def compara_bloco(simulado, guardado, bloco, tolerancia):
    """Maior diferença absoluta por coluna entre as linhas comuns (mesmo cenário e mesma repetição ou dia).

    Devolve o número de linhas comuns, a maior diferença de cada coluna (só nas células presentes nos dois
    arquivos), o número de células presentes em só um deles e as colunas sem otimização que passam da
    tolerância.
    """
    chave = CHAVE_DA_LINHA[bloco]
    linhas_simuladas, linhas_guardadas = _indice_das_linhas(simulado, chave), _indice_das_linhas(guardado, chave)
    comuns = sorted(set(linhas_simuladas) & set(linhas_guardadas))
    posicoes_s = np.array([linhas_simuladas[linha] for linha in comuns], dtype=int)
    posicoes_g = np.array([linhas_guardadas[linha] for linha in comuns], dtype=int)
    diferencas, so_em_um = {}, 0
    for coluna in simulado:
        if coluna in ("cenario", chave) or coluna not in guardado:
            continue
        a, b = simulado[coluna][posicoes_s], guardado[coluna][posicoes_g]
        nos_dois = ~np.isnan(a) & ~np.isnan(b)
        so_em_um += int((np.isnan(a) != np.isnan(b)).sum())
        diferencas[coluna] = float(np.abs(a[nos_dois] - b[nos_dois]).max()) if nos_dois.any() else None
    fora = [coluna for coluna in SEM_OTIMIZACAO[bloco]
            if diferencas.get(coluna) is not None and diferencas[coluna] > tolerancia]
    return dict(linhas_comuns=len(comuns), linhas_simuladas=len(linhas_simuladas),
                linhas_guardadas=len(linhas_guardadas), celulas_em_so_um_arquivo=so_em_um,
                maior_diferenca_por_coluna=diferencas, colunas_sem_otimizacao_fora_da_tolerancia=fora)


def compara_medidas(simulado, guardado, par):
    """Medidas das tabelas nas colunas com otimização, simulação refeita contra resultados guardados.

    REQM e cobertura de tau_30 e cobertura de tau_bar de M3 (versões dinâmicas) e REQM e cobertura do espaço
    de estados com tau constante (cenários de efeito constante). Só faz sentido com as repetições completas.
    Devolve a lista de comparações, cada uma com `confere` segundo os limites de legado/parte1/README.md:51.
    """
    medidas, cmp, rep = par.medidas, par.comparacao, par.repeticoes
    comparacoes = []

    def acrescenta(cenario, modelo, medida, valor_simulado, valor_guardado):
        if medida == "reqm":
            confere = (tabelas.com_virgula(valor_simulado, cmp.casas_da_reqm)
                       == tabelas.com_virgula(valor_guardado, cmp.casas_da_reqm))
        else:
            confere = abs(valor_simulado - valor_guardado) <= cmp.tolerancia_da_cobertura
        if math.isnan(valor_simulado) or math.isnan(valor_guardado):
            confere = None
        comparacoes.append(dict(cenario=cenario, modelo=modelo, medida=medida, simulado=valor_simulado,
                                guardado=valor_guardado, confere=confere))

    for cenario in tabelas.CENARIOS:
        argumentos = (cenario, "M3", medidas.quantil_do_intervalo, rep.repeticoes_dinamicas)
        simulada, guardada = (tabelas.medidas_ultimo_dia(tabela, *argumentos) for tabela in (simulado, guardado))
        acrescenta(cenario, "M3", "reqm", simulada.reqm, guardada.reqm)
        acrescenta(cenario, "M3", "cobertura", simulada.cobertura, guardada.cobertura)
        simulada, guardada = (tabelas.medidas_longo_prazo(tabela, cenario, "M3", medidas, rep.repeticoes_dinamicas)
                for tabela in (simulado, guardado))
        acrescenta(cenario, "M3", "cobertura_longo_prazo", simulada.cobertura, guardada.cobertura)
    for cenario in tabelas.CENARIOS_DE_EFEITO_CONSTANTE:
        simulada, guardada = (tabelas.medidas_tau_constante(tabela, cenario, "ee", medidas.quantil_do_intervalo)
                for tabela in (simulado, guardado))
        acrescenta(cenario, "ee", "reqm", simulada.reqm, guardada.reqm)
        acrescenta(cenario, "ee", "cobertura", simulada.cobertura, guardada.cobertura)
    return comparacoes


def compara_com_guardados(simulados, guardados, par):
    """Comparação dos quatro arquivos. simulados, guardados: {bloco: tabela lida por le_csv}.

    As medidas das tabelas só são comparadas no perfil completo (mesmas repetições dos resultados guardados).
    `divergencias` lista o que ficou fora da regra de aceitação.
    """
    blocos = {bloco: compara_bloco(simulados[bloco], guardados[bloco], bloco,
                                   par.comparacao.tolerancia_sem_otimizacao) for bloco in simulados}
    divergencias = [f"{bloco}: coluna {coluna} difere em {dados['maior_diferenca_por_coluna'][coluna]:.3g}"
                    for bloco, dados in blocos.items() for coluna in dados["colunas_sem_otimizacao_fora_da_tolerancia"]]
    medidas = None
    if par.perfil == "completo":
        medidas = compara_medidas(simulados["repeticoes"], guardados["repeticoes"], par)
        divergencias += [f"{m['cenario']} {m['modelo']} {m['medida']}: simulado {m['simulado']:.4f}, guardado "
                         f"{m['guardado']:.4f}" for m in medidas if m["confere"] is False]
    return dict(perfil=par.perfil, tolerancia_sem_otimizacao=par.comparacao.tolerancia_sem_otimizacao,
                blocos=blocos, medidas=medidas, divergencias=divergencias)
