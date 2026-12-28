"""PRG1-04, estudo de simulação da Seção 2.5: acompanhamento diário, repetições, checagem e sensibilidade.

Migrado de legado/parte1/sim_cap1.py (diario, repeticao, checagem_inicios e o bloco principal). Cada tarefa
cria o seu gerador a partir da semente da repetição; o resultado não depende do número de processos nem da
ordem de execução. `ctx:N` é contexto/dissertacao_AnaOvidio.txt:N.
"""
from dataclasses import dataclass

from abssm.parte1 import estimadores
from abssm.parte1.espaco_estados import (configuracao_do_ajuste, espaco_de_estados_reversao_a_media,
                                         espaco_de_estados_tau_constante, filtra_com_parametros, phi_do_logit)
from abssm.parte1.filtro import cria_filtro
from abssm.parte1.gerador import simula_experimento
from abssm.parte1.parametros import CENARIOS

BLOCOS = ("diario", "repeticoes", "checagem", "sensibilidade")

# Colunas dos quatro arquivos, na ordem dos CSV do código antigo (legado/parte1/*.csv, primeira linha).
COLUNAS_DO_DIARIO = (
    "cenario", "dia", "tau_t", "tau_M1", "var_M1", "tau_M2", "var_M2", "tau_M2c", "var_M2c", "tau_M3", "var_M3",
    "tau_simples", "var_simples", "tau_det", "var_det", "tau_ee", "var_ee", "phi_M3", "phi_M2")
COLUNAS_DAS_REPETICOES = (
    "cenario", "rep", "tau30", "taumed", "tau_simples", "var_simples", "tau_det", "var_det", "tau_ee", "var_ee",
    "tau_M1", "var_M1", "tau_M2", "var_M2", "bar_M2", "varbar_M2", "tau_M2c", "var_M2c", "bar_M2c", "varbar_M2c",
    "tau_M3", "var_M3", "bar_M3", "varbar_M3", "phi_M3", "ll_M3", "tau_M3f", "var_M3f", "bar_M3f", "varbar_M3f",
    "phi_M3f", "ll_M3f")
COLUNAS_DA_CHECAGEM = (
    "cenario", "rep", "ll_dp16", "tau_dp16", "var_dp16", "bar_dp16", "ll_dp48", "tau_dp48", "var_dp48", "bar_dp48",
    "ll_log16", "tau_log16", "var_log16", "bar_log16")
COLUNAS = {"diario": COLUNAS_DO_DIARIO, "repeticoes": COLUNAS_DAS_REPETICOES, "checagem": COLUNAS_DA_CHECAGEM,
           "sensibilidade": COLUNAS_DAS_REPETICOES}
# Rótulos das três variantes da checagem (legado/parte1/sim_cap1.py:250): os números 16 e 48 dos nomes das
# colunas são os do perfil completo e ficam nos nomes mesmo que a configuração mude a quantidade de pontos.
VARIANTES_DA_CHECAGEM = (("dp16", "pontos_sorteados_m3", "dp"), ("dp48", "pontos_sorteados_da_checagem", "dp"),
                         ("log16", "pontos_sorteados_m3", "log"))


@dataclass(frozen=True)
class Tarefa:
    """Uma unidade de trabalho do estudo: um cenário inteiro (diário) ou uma repetição de um cenário."""

    bloco: str
    cenario: str
    repeticao: int

    @property
    def chave(self):
        return f"{self.bloco}/{self.cenario}/{self.repeticao}"


def tarefas_do_estudo(par):
    """Tarefas dos quatro blocos, na ordem de execução do código antigo (legado/parte1/sim_cap1.py:278-300).

    Nas repetições, os cenários de efeito constante têm repeticoes_constantes repetições e os demais,
    repeticoes_dinamicas (ctx:2395); a lista é ordenada pela repetição para misturar tarefas longas e curtas.
    """
    rep = par.repeticoes
    tarefas = [Tarefa("diario", cenario, 0) for cenario in CENARIOS]
    repeticoes = [Tarefa("repeticoes", cenario, r) for cenario, (_, forma) in CENARIOS.items()
                  for r in range(rep.repeticoes_constantes if forma == "C" else rep.repeticoes_dinamicas)]
    tarefas += sorted(repeticoes, key=_repeticao_da_tarefa)
    tarefas += [Tarefa("checagem", cenario, r) for cenario in CENARIOS for r in range(rep.repeticoes_da_checagem)]
    tarefas += [Tarefa("sensibilidade", cenario, r) for cenario in CENARIOS
                for r in range(rep.repeticoes_da_sensibilidade)]
    return tarefas


def _repeticao_da_tarefa(tarefa):
    return tarefa.repeticao


def acompanhamento_diario(par, cenario, filtro):
    """Estimativas de todos os modelos a cada dia t, com os dias 1 a t, na primeira repetição do cenário.

    Semente da repetição 0 (ctx:2384). No espaço de estados, a solução do dia anterior é o primeiro ponto de
    partida do dia seguinte e a semente dos pontos sorteados é 30000 + dia (ctx:2375-2381;
    legado/parte1/sim_cap1.py:207, 210). Devolve uma linha (dicionário) por dia.
    Migrada de diario (legado/parte1/sim_cap1.py:197-214).
    """
    base, forma = CENARIOS[cenario]
    ger, est, oti = par.gerador, par.estimacao, par.otimizacao
    realizacao = simula_experimento(par.estudo.semente_base, base, forma, ger)
    celulas, grade = realizacao.celulas, est.grade_phi
    cfg = configuracao_do_ajuste(par, filtro)
    partida_m3, partida_constante = oti.ponto_inicial.copy(), oti.ponto_inicial_tau_constante
    linhas = []
    for dia in range(1, ger.n_dias + 1):
        linha = {"cenario": cenario, "dia": dia, "tau_t": realizacao.efeito[dia - 1]}
        linha["tau_M1"], linha["var_M1"] = estimadores.efeito_por_periodo(celulas, dia)
        for rotulo, centrar in (("M2", False), ("M2c", True)):
            ajuste = estimadores.decaimento_exponencial(celulas, dia, centrar, grade, est.periodo_sazonal)
            linha[f"tau_{rotulo}"], linha[f"var_{rotulo}"] = ajuste.efeito, ajuste.variancia
        semente = par.estudo.semente_dos_pontos_sorteados_no_diario + dia
        m3 = espaco_de_estados_reversao_a_media(celulas, dia, cfg, oti.phis_iniciais_fixos, oti.pontos_sorteados_m3,
                                                partida_m3, semente)
        linha["tau_M3"], linha["var_M3"], partida_m3 = m3.efeito, m3.variancia, m3.parametros
        linha["tau_simples"], linha["var_simples"] = estimadores.linear_simples(celulas, dia)
        linha["tau_det"], linha["var_det"] = estimadores.deterministico(celulas, dia, est.periodo_sazonal)
        linha["tau_ee"], linha["var_ee"], partida_constante = espaco_de_estados_tau_constante(
            celulas, dia, cfg, oti.pontos_sorteados_tau_constante, partida_constante, semente)
        linha["phi_M3"] = phi_do_logit(partida_m3[4])
        linha["phi_M2"] = estimadores.decaimento_exponencial(celulas, dia, False, grade, est.periodo_sazonal).phi
        linhas.append(linha)
    return linhas


def repeticao(par, cenario, r, filtro, periodos_fora_da_verossimilhanca=None):
    """Estimativas do último dia em uma repetição; devolve uma linha (dicionário).

    Semente 5000 + r (ctx:2384). Modelos com tau constante em todas as repetições dos cenários de efeito
    constante e, só o espaço de estados, nas primeiras repeticoes_ee_novidade dos cenários de novidade
    (ctx:2633-2636; o código antigo calcula DN e EN, sim_cap1.py:227-229). Versões dinâmicas nas primeiras
    repeticoes_dinamicas (ctx:2395). Semente dos pontos sorteados: 10000 + r. Grava também M3 só com os
    pontos de partida fixos (colunas M3f).
    periodos_fora_da_verossimilhanca: None usa o valor do estudo (5); a análise de sensibilidade passa 8
    (ctx:2405), o que vale também para a condição de otimizar (legado/parte1/sim_cap1.py:160, 297).
    Migrada de repeticao (legado/parte1/sim_cap1.py:217-242).
    """
    base, forma = CENARIOS[cenario]
    ger, est, oti, rep = par.gerador, par.estimacao, par.otimizacao, par.repeticoes
    realizacao = simula_experimento(par.estudo.semente_base + r, base, forma, ger)
    celulas, dias = realizacao.celulas, ger.n_dias
    cfg = configuracao_do_ajuste(par, filtro, periodos_fora_da_verossimilhanca)
    semente = par.estudo.semente_dos_pontos_sorteados + r
    linha = {"cenario": cenario, "rep": r, "tau30": realizacao.efeito[-1], "taumed": realizacao.efeito.mean()}
    if forma == "C":
        linha["tau_simples"], linha["var_simples"] = estimadores.linear_simples(celulas, dias)
        linha["tau_det"], linha["var_det"] = estimadores.deterministico(celulas, dias, est.periodo_sazonal)
        linha["tau_ee"], linha["var_ee"], _ = espaco_de_estados_tau_constante(
            celulas, dias, cfg, oti.pontos_sorteados_tau_constante, semente=semente)
    elif forma == "N" and r < rep.repeticoes_ee_novidade:
        # efeito variável: o que os modelos com tau constante estimam
        linha["tau_ee"], linha["var_ee"], _ = espaco_de_estados_tau_constante(
            celulas, dias, cfg, oti.pontos_sorteados_tau_constante, semente=semente)
    if r < rep.repeticoes_dinamicas:
        linha["tau_M1"], linha["var_M1"] = estimadores.efeito_por_periodo(celulas, dias)
        for rotulo, centrar in (("M2", False), ("M2c", True)):
            ajuste = estimadores.decaimento_exponencial(celulas, dias, centrar, est.grade_phi, est.periodo_sazonal)
            linha.update({f"tau_{rotulo}": ajuste.efeito, f"var_{rotulo}": ajuste.variancia,
                          f"bar_{rotulo}": ajuste.longo_prazo, f"varbar_{rotulo}": ajuste.variancia_longo_prazo})
        m3 = espaco_de_estados_reversao_a_media(celulas, dias, cfg, oti.phis_iniciais_fixos, oti.pontos_sorteados_m3,
                                                semente=semente)
        linha.update({"tau_M3": m3.efeito, "var_M3": m3.variancia, "bar_M3": m3.longo_prazo,
                      "varbar_M3": m3.variancia_longo_prazo, "phi_M3": phi_do_logit(m3.parametros[4]),
                      "ll_M3": m3.log_verossimilhanca})
        # mesma repetição apenas com os cinco pontos de partida fixos, para medir o ganho dos sorteados
        fixos = m3.parametros_dos_pontos_fixos
        log_verossimilhanca, estado, covariancia = filtra_com_parametros(celulas, dias, fixos, True, cfg)
        efeito, longo_prazo = est.periodo_sazonal + 1, est.periodo_sazonal + 2
        linha.update({"tau_M3f": estado[efeito], "var_M3f": covariancia[efeito, efeito],
                      "bar_M3f": estado[longo_prazo], "varbar_M3f": covariancia[longo_prazo, longo_prazo],
                      "phi_M3f": phi_do_logit(fixos[4]), "ll_M3f": log_verossimilhanca})
    return linha


def checagem_da_otimizacao(par, cenario, r, filtro):
    """M3 com o procedimento do estudo, com mais pontos sorteados e com a busca em log sigma^2 (ctx:2369-2373).

    Devolve uma linha com a log-verossimilhança, tau_30, sua variância e tau_bar de cada variante.
    Migrada de checagem_inicios (legado/parte1/sim_cap1.py:245-253).
    """
    base, forma = CENARIOS[cenario]
    oti = par.otimizacao
    celulas = simula_experimento(par.estudo.semente_base + r, base, forma, par.gerador).celulas
    cfg = configuracao_do_ajuste(par, filtro)
    linha = {"cenario": cenario, "rep": r}
    for rotulo, campo_dos_pontos, escala in VARIANTES_DA_CHECAGEM:
        m3 = espaco_de_estados_reversao_a_media(
            celulas, par.gerador.n_dias, cfg, oti.phis_iniciais_fixos, getattr(oti, campo_dos_pontos),
            oti.ponto_inicial, par.estudo.semente_dos_pontos_sorteados + r, escala)
        linha.update({f"ll_{rotulo}": m3.log_verossimilhanca, f"tau_{rotulo}": m3.efeito,
                      f"var_{rotulo}": m3.variancia, f"bar_{rotulo}": m3.longo_prazo})
    return linha


def executa_tarefa(argumentos):
    """Executa uma tarefa em um processo de trabalho; devolve (chave da tarefa, lista de linhas).

    argumentos: (parâmetros, tarefa). Os números do NumPy são convertidos para float do Python, de modo que as
    linhas possam ser gravadas em JSON (resultado parcial) e em CSV sem perda.
    """
    par, tarefa = argumentos
    filtro = cria_filtro(par.filtro)
    if tarefa.bloco == "diario":
        linhas = acompanhamento_diario(par, tarefa.cenario, filtro)
    elif tarefa.bloco == "repeticoes":
        linhas = [repeticao(par, tarefa.cenario, tarefa.repeticao, filtro)]
    elif tarefa.bloco == "checagem":
        linhas = [checagem_da_otimizacao(par, tarefa.cenario, tarefa.repeticao, filtro)]
    else:
        linhas = [repeticao(par, tarefa.cenario, tarefa.repeticao, filtro,
                            par.filtro.periodos_fora_na_sensibilidade)]
    return tarefa.chave, [_linha_serializavel(linha) for linha in linhas]


def _linha_serializavel(linha):
    return {chave: valor if isinstance(valor, (str, int)) and not isinstance(valor, bool) else float(valor)
            for chave, valor in linha.items()}


def executa_estudo(par, mapeia, prontas=None, ao_concluir_lote=None):
    """Roda as tarefas que faltam e devolve {chave da tarefa: linhas}, com as já prontas incluídas.

    mapeia: abssm.infra.paralelo.Mapeador. prontas: resultado parcial de execução interrompida.
    ao_concluir_lote: função chamada com o dicionário de resultados a cada tarefas_entre_gravacoes tarefas.
    """
    resultados = dict(prontas or {})
    pendentes = [tarefa for tarefa in tarefas_do_estudo(par) if tarefa.chave not in resultados]
    passo = par.estudo.tarefas_entre_gravacoes
    for inicio in range(0, len(pendentes), passo):
        lote = pendentes[inicio:inicio + passo]
        for chave, linhas in mapeia(executa_tarefa, [(par, tarefa) for tarefa in lote], par.estudo.tarefas_por_lote):
            resultados[chave] = linhas
        if ao_concluir_lote is not None:
            ao_concluir_lote(resultados)
    return resultados


def linhas_do_bloco(resultados, par, bloco):
    """Linhas de um bloco na ordem dos CSV do código antigo: por cenário e, dentro dele, por repetição ou dia."""
    linhas = []
    for tarefa in sorted((t for t in tarefas_do_estudo(par) if t.bloco == bloco), key=_cenario_e_repeticao):
        linhas += resultados[tarefa.chave]
    return linhas


def _cenario_e_repeticao(tarefa):
    return (list(CENARIOS).index(tarefa.cenario), tarefa.repeticao)
