"""Dimensionamento com as duas restrições verificadas por simulação (Subseção 3.3.1 e Seção 3.6).

Um desenho (n, T, c) só é aceito se, em uma amostra de réplicas independente da calibração, o limite superior
de 95% do erro tipo I simulado não excede alfa e o limite inferior de 95% do poder simulado é de pelo menos o
poder exigido (equação (3.17), problema (3.18)). O valor crítico c é calibrado em réplicas sem efeito; as
fórmulas fornecem o ponto de partida e a atualização de n. Migrado de legado/parte3/parte3_restricoes.py.
"""
import logging
import time
from dataclasses import dataclass
from functools import partial

import numpy as np
from scipy.stats import norm

from abssm.infra.sementes import gerador, sementes_das_replicas, sequencias_filhas
from abssm.nucleo.emv import emv_efeito_variavel_em_lote
from abssm.nucleo.kalman import filtra_lote
from abssm.nucleo.poder import poder_teste_z
from abssm.nucleo.sistema import monta_sistema
from abssm.parte3 import analises, geradores
from abssm.parte3.dimensiona import (atenuacao_de_blocos_encaixados, custo_do_desenho, modelo_do_exemplo, n_minimo,
                                     sistema_planejado, variancia_global_com_regioes, variancia_planejada)

_registro = logging.getLogger(__name__)


@dataclass(frozen=True)
class Cenario:
    """Cenário do algoritmo das restrições.

    tipo: "constante", "variavel" (hiperparâmetros conhecidos), "emv" (hiperparâmetros estimados) ou "grafo".
    desvio_inicial: desvio de novidade (tau_1 - tau_bar) nos cenários sem grafo.
    bloco_candidato: tamanho do bloco do grafo usado na análise (só "grafo").
    sinal: 1 se o efeito global é dividido entre direto e vizinhança; 2 se é todo transmitido pelos vizinhos.
    alfa_calibracao, poder_calibracao: alvos internos alfa_c e 1 - beta_c das etapas b) e c).
    """

    nome: str
    tipo: str
    desvio_inicial: float = 0.0
    bloco_candidato: int | None = None
    sinal: int = 1
    alfa_calibracao: float = 0.0
    poder_calibracao: float = 0.0


def modelo_do_cenario(cenario, parametros):
    """Hipóteses de planejamento do cenário: efeito constante, ou variável com os valores de planejamento."""
    efeito = "variavel" if cenario.tipo in ("variavel", "emv") else "constante"
    return modelo_do_exemplo(parametros, efeito)


# ----------------------------------------------------------------------------- estatísticas Z
def z_com_hiperparametros_estimados(par_serie, parametros):
    """Estima os cinco hiperparâmetros de uma série e devolve (Z do efeito de longo prazo, convergência).

    par_serie: (observacoes (T, 2), covs_observacoes (T, 2, 2)).
    Migrada de emv_z (legado/parte3/parte3_restricoes.py:114-129).
    """
    observacoes, covs = par_serie
    sistema, convergiu = emv_efeito_variavel_em_lote(observacoes, covs, parametros.emv)
    z = analises.estatistica_z_em_lote(sistema, observacoes, covs, "tau", parametros.modelo.variancia_inicial_difusa)
    return float(z[0]), convergiu


def z_do_grafo(semente, n_periodos, candidatos, parametros):
    """Z do efeito global sem efeito e com efeito, para cada bloco candidato, em uma réplica com grafo.

    Devolve matriz (candidatos, 3): sem efeito; efeito dividido entre direto e vizinhança; todo o efeito
    transmitido pelos vizinhos. O efeito é somado às mesmas observações sem efeito (Subseção 3.3.1).
    Migrada de z_grafo (legado/parte3/parte3_restricoes.py:133-159).
    """
    modelo, grafo = parametros.modelo, parametros.grafo
    tratamento, exposicao_verdadeira, metrica_sem_efeito = geradores.gera_unidades_sem_efeito_com_grafo(
        gerador(semente), n_periodos, parametros)
    sinais = (0.0, grafo.efeito_direto * tratamento + grafo.efeito_vizinhanca * exposicao_verdadeira,
              (grafo.efeito_direto + grafo.efeito_vizinhanca) * exposicao_verdadeira)
    sistema = monta_sistema("constante", com_grafo=True, phi=0.0, desvios_base=modelo.desvios_base,
                            desvio_choque_efeito=0.0, periodo_sazonal=modelo.periodo_sazonal)
    alvo = sistema.alvos["global"]
    saida = np.empty((len(candidatos), 3))
    for i, bloco in enumerate(candidatos):
        regressores = analises.matriz_de_regressores(tratamento, geradores.exposicao(tratamento, bloco))
        inversa = analises.inversa_xx(regressores)
        for j, sinal in enumerate(sinais):
            metrica = metrica_sem_efeito + sinal
            coeficientes, covs = analises.regressao_por_periodo_com_inversa(regressores, inversa, metrica)
            estado, cov_estado, _ = filtra_lote(sistema.transicao, sistema.cov_choques, sistema.observacao,
                                                coeficientes, covs, modelo.variancia_inicial_difusa)
            saida[i, j] = (estado[0] @ alvo) / np.sqrt(alvo @ cov_estado[0] @ alvo)
    return saida


def estatisticas_do_cenario(cenario, desenho, n_replicas, semente, parametros, mapeia, so_sem_efeito=False):
    """Estatísticas Z sem efeito e com efeito igual ao MDE, em n_replicas réplicas do desenho (n, T).

    As réplicas com efeito são as mesmas réplicas sem efeito com o efeito somado (Subseção 3.3.1).
    mapeia(funcao, itens, tarefas_por_lote): aplica a função a cada item, em ordem (processos em paralelo).
    so_sem_efeito: com hiperparâmetros estimados, calcula só as réplicas sem efeito (calibração).
    Migrada de Cenario.estat (legado/parte3/parte3_restricoes.py:175-187).
    """
    n, n_periodos = desenho
    config, delta = parametros.restricoes, parametros.teste.delta
    if cenario.tipo == "grafo":
        sementes = sementes_das_replicas(np.random.SeedSequence(semente), n_replicas)
        funcao = partial(z_do_grafo, n_periodos=n_periodos, candidatos=(cenario.bloco_candidato,),
                         parametros=parametros)
        z = np.array(mapeia(funcao, sementes, config.tarefas_por_lote_grafo))
        return z[:, 0, 0], z[:, 0, cenario.sinal]
    observacoes, covs = geradores.gera_lote_sem_grafo(gerador(semente), n_replicas, n, n_periodos,
                                                      cenario.tipo != "constante", cenario.desvio_inicial, parametros)
    if cenario.tipo == "emv":
        funcao = partial(z_com_hiperparametros_estimados, parametros=parametros)

        def z_estimado(series):
            pares = [(series[i], covs[i]) for i in range(n_replicas)]
            return np.array([resultado[0] for resultado in mapeia(funcao, pares, config.tarefas_por_lote_emv)])

        z_sem_efeito = z_estimado(observacoes)
        return z_sem_efeito, (None if so_sem_efeito else z_estimado(geradores.soma_efeito(observacoes, delta)))
    sistema = sistema_planejado(modelo_do_cenario(cenario, parametros), com_grafo=False)
    difusa = parametros.modelo.variancia_inicial_difusa
    return (analises.estatistica_z_em_lote(sistema, observacoes, covs, "tau", difusa),
            analises.estatistica_z_em_lote(sistema, geradores.soma_efeito(observacoes, delta), covs, "tau", difusa))


# ----------------------------------------------------------------------------- fórmulas
def desenho_pelas_formulas(cenario, n_periodos, valor_critico, poder, parametros):
    """Desenho (n, T) pelas expressões analíticas, para o valor crítico e o poder-alvo dados (etapas a e c).

    Sem grafo: menor n que atinge o poder na duração dada (Proposição 3.3.1).
    Com grafo: n é fixo e a busca é na duração; menor duração da grade, a partir de n_periodos, cujo poder,
    com a variância sigma^2/[pi (1-pi) r T] do bloco candidato e o efeito atenuado, atinge o alvo
    (equações (3.22) e (3.25)); o efeito é tau_D + kappa tau_V, ou kappa (tau_D + tau_V) quando todo o efeito
    é transmitido pelos vizinhos (equação (3.23)).
    Devolve None se nenhum desenho atinge o poder.
    Migrada de Cenario.formula (legado/parte3/parte3_restricoes.py:190-200).
    """
    modelo, teste, otim, grafo = parametros.modelo, parametros.teste, parametros.otimizacao, parametros.grafo
    if cenario.tipo == "grafo":
        blocos = grafo.unidades_por_periodo // cenario.bloco_candidato
        kappa = atenuacao_de_blocos_encaixados(cenario.bloco_candidato, grafo.tamanho_regiao)
        if cenario.sinal == 1:
            efeito = grafo.efeito_direto + kappa * grafo.efeito_vizinhanca
        else:
            efeito = kappa * (grafo.efeito_direto + grafo.efeito_vizinhanca)
        for duracao in otim.duracoes:
            variancia = variancia_global_com_regioes(modelo.desvio_erro, modelo.fracao_tratada, blocos, duracao)
            if duracao >= n_periodos and poder_teste_z(efeito / np.sqrt(variancia), teste.alfa,
                                                       valor_critico) >= poder:
                return (grafo.unidades_por_periodo, duracao)
        return None
    n, _ = n_minimo(n_periodos, teste.delta, otim.n_min, otim.n_max, teste.alfa, poder, otim.passo,
                    modelo_do_cenario(cenario, parametros), valor_critico=valor_critico)
    return None if n is None else (n, n_periodos)


def proximo_desenho(cenario, desenho, valor_critico, poder_observado, parametros):
    """Desenho seguinte quando o poder simulado ficou abaixo do exigido (Subseção 3.3.1).

    Com grafo (n fixo): a duração aumenta em uma semana, até a maior duração da grade.
    Sem grafo: o efeito padronizado observado, c + Phi^{-1}(poder observado), corrige o das fórmulas por um
    fator k; o novo n é o menor que atinge o poder-alvo interno com delta * min(k, 1). Se as fórmulas não
    pedem aumento, n é escalado pelo quadrado da razão entre o efeito padronizado exigido e o observado.
    O poder observado é limitado a [limite, 1 - limite] antes de inverter a normal, para que o efeito
    padronizado observado seja finito quando a taxa simulada é 0 ou 1; o limite é
    restricoes.limite_da_taxa_observada de configs/parte3.toml (1e-3 no código antigo, parte3_restricoes.py:211).
    Devolve None se o limite de n ou de T é atingido.
    Migrada de Cenario.proximo (legado/parte3/parte3_restricoes.py:202-220).
    """
    n, n_periodos = desenho
    teste, otim = parametros.teste, parametros.otimizacao
    if cenario.tipo == "grafo":
        semana = parametros.modelo.periodo_sazonal
        return (n, n_periodos + semana) if n_periodos + semana <= otim.duracoes[-1] else None
    modelo = modelo_do_cenario(cenario, parametros)
    limite = parametros.restricoes.limite_da_taxa_observada
    limitado = min(max(poder_observado, limite), 1 - limite)
    efeito_padronizado_observado = valor_critico + norm.ppf(limitado)
    razao = efeito_padronizado_observado * np.sqrt(variancia_planejada(n, n_periodos, modelo)) / teste.delta
    novo_n, _ = n_minimo(n_periodos, teste.delta * min(razao, 1.0), otim.n_min, otim.n_max, teste.alfa,
                         cenario.poder_calibracao, otim.passo, modelo, valor_critico=valor_critico)
    if novo_n is None:
        return None
    if novo_n <= n:                # fórmulas não pedem aumento: escala n pelo quadrado da razão
        fator = ((valor_critico + norm.ppf(cenario.poder_calibracao)) / efeito_padronizado_observado) ** 2
        novo_n = max(n + otim.passo, int(np.ceil(n * fator / otim.passo) * otim.passo))
    return (novo_n, n_periodos) if novo_n <= otim.n_max else None


# ----------------------------------------------------------------------------- restrições
def taxa_de_rejeicao(z, valor_critico):
    """Taxa de rejeição |Z| > c e o seu erro-padrão de Monte Carlo, sqrt(p (1 - p)/R).

    Migrada de taxa (legado/parte3/parte3_restricoes.py:223-226).
    """
    taxa = float(np.mean(np.abs(z) > valor_critico))
    erro_padrao = float(np.sqrt(taxa * (1 - taxa) / len(z)))
    return taxa, erro_padrao


def limites_das_taxas(erro, erro_padrao_erro, poder, erro_padrao_poder, quantil):
    """Limite superior do erro tipo I e limite inferior do poder. Implementa a equação (3.17).

    quantil: multiplicador do erro-padrão. O texto usa z_{0,975}; o código antigo usa a constante 1,96
    (legado/parte3/parte3_restricoes.py:250; divergência D1), que vem de configs/parte3.toml.
    """
    return erro + quantil * erro_padrao_erro, poder - quantil * erro_padrao_poder


def dimensiona_restrito(cenario, n_periodos, sequencia, replicas_calibracao, replicas_verificacao,
                        max_verificacoes, parametros, mapeia):
    """Algoritmo da Subseção 3.3.1 para uma duração: calibra c, atualiza o desenho e verifica as restrições.

    Etapas (Figura 3.5): a) ponto de partida pelas fórmulas com o valor crítico normal; b) calibração de c
    como o quantil 1 - alfa_c de |Z| em réplicas sem efeito, nunca abaixo do valor crítico normal; c)
    atualização pelo máximo entre o desenho atual e o das fórmulas com c e o poder-alvo interno; d)
    verificação com réplicas novas e aceite se os dois limites da equação (3.17) cumprem as restrições do
    problema (3.18). Erro tipo I violado: recalibra no desenho atual. Poder violado: proximo_desenho. As duas
    correções são aplicadas na mesma passagem quando as duas restrições falham (divergência D11).
    sequencia: SeedSequence do cenário e da duração; fornece 4 * max_verificacoes sementes, consumidas na
    ordem das calibrações e verificações.
    Devolve o registro com as chaves do arquivo de resultados do código antigo, incluindo todos os passos.
    Migrada de dimensiona_restrito (legado/parte3/parte3_restricoes.py:229-262).
    """
    teste, otim = parametros.teste, parametros.otimizacao
    critico_normal = teste.valor_critico_normal
    sementes = iter(sequencia.generate_state(4 * max_verificacoes))
    desenho = desenho_pelas_formulas(cenario, n_periodos, critico_normal, teste.poder, parametros)
    saida = dict(cenario=cenario.nome, T=n_periodos, inicial=desenho, aceito=False, passos=[])
    if desenho is None:
        return dict(saida, motivo="fórmulas: poder não atingido")
    valor_critico = None
    for _ in range(max_verificacoes):
        if valor_critico is None:                                   # b) calibração do valor crítico
            z_sem, z_com = estatisticas_do_cenario(cenario, desenho, replicas_calibracao, int(next(sementes)),
                                                   parametros, mapeia, so_sem_efeito=cenario.tipo == "emv")
            if "erro_inicial" not in saida:
                saida["erro_inicial"] = taxa_de_rejeicao(z_sem, critico_normal)
                saida["poder_inicial"] = taxa_de_rejeicao(z_com, critico_normal) if z_com is not None else None
            valor_critico = max(critico_normal, float(np.quantile(np.abs(z_sem), 1 - cenario.alfa_calibracao)))
            novo = desenho_pelas_formulas(cenario, desenho[1], valor_critico, cenario.poder_calibracao,
                                          parametros)                # c) atualização
            if novo is None:
                return dict(saida, c=valor_critico, motivo="fórmulas com c calibrado: poder não atingido")
            desenho = (max(desenho[0], novo[0]), max(desenho[1], novo[1]))
        z_sem, z_com = estatisticas_do_cenario(cenario, desenho, replicas_verificacao, int(next(sementes)),
                                               parametros, mapeia)   # d) verificação independente
        (erro, ep_erro), (poder, ep_poder) = (taxa_de_rejeicao(z_sem, valor_critico),
                                              taxa_de_rejeicao(z_com, valor_critico))
        limite_erro, limite_poder = limites_das_taxas(erro, ep_erro, poder, ep_poder, teste.quantil_dos_limites)
        saida["passos"].append(dict(n=desenho[0], T=desenho[1], c=valor_critico, erro=erro, erro_ls=limite_erro,
                                    poder=poder, poder_li=limite_poder))
        _registro.info("   %s: %s", cenario.nome, saida["passos"][-1])
        if limite_erro <= teste.alfa and limite_poder >= teste.poder:
            return dict(saida, aceito=True, n=desenho[0], T_final=desenho[1], c=valor_critico, erro=erro,
                        erro_ep=ep_erro, erro_ls=limite_erro, poder=poder, poder_ep=ep_poder,
                        poder_li=limite_poder,
                        custo=custo_do_desenho(desenho[0], desenho[1], otim.custo_unidade, otim.custo_periodo))
        if limite_erro > teste.alfa:
            valor_critico = None                                     # recalibra no desenho atual
        if limite_poder < teste.poder:
            desenho = proximo_desenho(cenario, desenho, saida["passos"][-1]["c"], poder, parametros)
            if desenho is None:
                return dict(saida, c=saida["passos"][-1]["c"], motivo="limite de n ou de T atingido")
    return dict(saida, motivo="número máximo de iterações")


# ----------------------------------------------------------------------------- execução
@dataclass(frozen=True)
class Tarefa:
    """Uma aplicação do algoritmo: onde o resultado é gravado, cenário, duração, sementes e réplicas."""

    grupo: str                 # "fronteira" ou "cenarios"
    chave: str                 # nome da fronteira ou do cenário
    cenario: Cenario
    n_periodos: int
    sequencia: object          # numpy.random.SeedSequence
    replicas_calibracao: int
    replicas_verificacao: int
    max_verificacoes: int
    com_emv: bool


def tarefas_das_restricoes(parametros):
    """Tarefas na ordem do código antigo; a ordem define a semente de cada uma.

    SeedSequence(semente): uma filha por duração das fronteiras de efeito constante e de efeito variável e
    uma por cenário (novidade, grafo conhecido, candidato mais fino no pior caso, candidato mais grosso).
    SeedSequence(semente_emv): uma filha por duração com hiperparâmetros estimados.
    Migrada de main (legado/parte3/parte3_restricoes.py:277-303).
    """
    config, otim, grafo, reps = parametros.restricoes, parametros.otimizacao, parametros.grafo, parametros.replicas
    alvos = dict(alfa_calibracao=config.alfa_calibracao, poder_calibracao=config.poder_calibracao)
    comuns = dict(replicas_calibracao=reps.restricoes_replicas, replicas_verificacao=reps.restricoes_replicas,
                  max_verificacoes=config.max_verificacoes, com_emv=False)
    cenarios = [
        (Cenario("novidade", "variavel", desvio_inicial=parametros.efeito_variavel.desvio_novidade, **alvos),
         config.duracao_novidade),
        (Cenario("grafo_conhecido", "grafo", bloco_candidato=grafo.tamanho_regiao, sinal=1, **alvos),
         config.duracao_de_partida_grafo),
        (Cenario("grafo_fino_pior_caso", "grafo", bloco_candidato=grafo.bloco_fino, sinal=2, **alvos),
         config.duracao_de_partida_grafo),
        (Cenario("grafo_grosso", "grafo", bloco_candidato=grafo.bloco_grosso, sinal=1, **alvos),
         config.duracao_de_partida_grafo)]
    filhas = iter(sequencias_filhas(config.semente, 2 * len(otim.duracoes) + len(cenarios)))
    tarefas = []
    for nome, tipo in (("constante", "constante"), ("variavel", "variavel")):
        cenario = Cenario(nome, tipo, **alvos)
        tarefas += [Tarefa("fronteira", nome, cenario, duracao, next(filhas), **comuns) for duracao in otim.duracoes]
    tarefas += [Tarefa("cenarios", cenario.nome, cenario, duracao, next(filhas), **comuns)
                for cenario, duracao in cenarios]
    filhas_emv = iter(sequencias_filhas(config.semente_emv, len(config.duracoes_emv)))
    for duracao in config.duracoes_emv:
        cenario = Cenario(f"emv_T{duracao}", "emv", alfa_calibracao=config.alfa_calibracao_emv,
                          poder_calibracao=config.poder_calibracao_emv)
        tarefas.append(Tarefa("cenarios", cenario.nome, cenario, duracao, next(filhas_emv),
                              replicas_calibracao=reps.restricoes_replicas_emv_calibracao,
                              replicas_verificacao=reps.restricoes_replicas_emv,
                              max_verificacoes=config.max_verificacoes_emv, com_emv=True))
    return tarefas


def parametros_do_resultado(parametros):
    """Bloco "parametros" do arquivo de resultados, com as chaves do código antigo (parte3_restricoes.py:280-282)."""
    teste, config, otim, reps = parametros.teste, parametros.restricoes, parametros.otimizacao, parametros.replicas
    return dict(alfa=teste.alfa, poder=teste.poder, alfa_c=config.alfa_calibracao, poder_c=config.poder_calibracao,
                alfa_c_emv=config.alfa_calibracao_emv, poder_c_emv=config.poder_calibracao_emv,
                reps=reps.restricoes_replicas, reps_emv_cal=reps.restricoes_replicas_emv_calibracao,
                reps_emv=reps.restricoes_replicas_emv, c_u=otim.custo_unidade, c_d=otim.custo_periodo,
                n_min=otim.n_min, n_max=otim.n_max, passo=otim.passo)


def _ja_calculada(resultado, tarefa):
    if tarefa.grupo == "fronteira":
        return any(item["T"] == tarefa.n_periodos for item in resultado["fronteira"].get(tarefa.chave, []))
    return tarefa.chave in resultado["cenarios"]


def executa_restricoes(parametros, mapeia, resultado_anterior=None, so_emv=False, ao_concluir_tarefa=None):
    """Roda o algoritmo em todas as tarefas e devolve o dicionário do arquivo de resultados.

    resultado_anterior: arquivo de uma execução interrompida com os mesmos parâmetros; as tarefas que já
        constam dele são puladas, sem deslocar as sementes das demais (cada tarefa tem a sua sequência).
    so_emv: refaz apenas os cenários com hiperparâmetros estimados, mantendo o restante do resultado
        anterior (opção --so-emv do código antigo, parte3_restricoes.py:272).
    ao_concluir_tarefa(resultado): chamada após cada tarefa (grava o resultado parcial).
    """
    inicio = time.time()
    resultado = dict(fronteira={}, cenarios={})
    if resultado_anterior is not None:
        resultado = dict(fronteira=dict(resultado_anterior.get("fronteira", {})),
                         cenarios=dict(resultado_anterior.get("cenarios", {})))
    segundos_anteriores = resultado_anterior.get("segundos", 0) if resultado_anterior else 0
    resultado["parametros"] = parametros_do_resultado(parametros)
    for tarefa in tarefas_das_restricoes(parametros):
        if so_emv and not tarefa.com_emv:
            continue
        if not (so_emv and tarefa.com_emv) and _ja_calculada(resultado, tarefa):
            _registro.info("%s %s T=%d: reaproveitado do resultado parcial", tarefa.grupo, tarefa.chave,
                           tarefa.n_periodos)
            continue
        registro = dimensiona_restrito(tarefa.cenario, tarefa.n_periodos, tarefa.sequencia,
                                       tarefa.replicas_calibracao, tarefa.replicas_verificacao,
                                       tarefa.max_verificacoes, parametros, mapeia)
        if tarefa.grupo == "fronteira":
            resultado["fronteira"].setdefault(tarefa.chave, []).append(registro)
        else:
            resultado["cenarios"][tarefa.chave] = registro
        _registro.info("%s %s T=%d: %.0f s", tarefa.grupo, tarefa.chave, tarefa.n_periodos, time.time() - inicio)
        resultado["segundos"] = segundos_anteriores + time.time() - inicio
        if ao_concluir_tarefa:
            ao_concluir_tarefa(resultado)
    resultado["segundos"] = segundos_anteriores + time.time() - inicio
    return resultado
