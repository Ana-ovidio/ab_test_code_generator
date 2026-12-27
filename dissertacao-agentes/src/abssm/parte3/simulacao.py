"""Estudo de simulação da Seção 3.6: comparação com o valor crítico de 1,96 nos desenhos das fórmulas.

Mede, por Monte Carlo, o erro tipo I e o poder nos tamanhos de amostra calculados pelas fórmulas (Tabela 3.6,
Figura 3.9) e a dispersão da linha de base s_b^2 (Figura 3.3a). Migrado de legado/parte3/parte3_simulacao.py.
"""
import logging
import time
from dataclasses import dataclass
from functools import partial

import numpy as np

from abssm.infra.sementes import gerador, sementes_das_replicas, sequencias_filhas
from abssm.nucleo.emv import emv_efeito_variavel
from abssm.nucleo.kalman import filtra
from abssm.nucleo.poder import poder_teste_z
from abssm.nucleo.sistema import monta_sistema
from abssm.parte3 import analises, geradores
from abssm.parte3.dimensiona import (atenuacao_de_blocos_encaixados, dimensiona, modelo_do_exemplo,
                                     variancia_planejada)

_registro = logging.getLogger(__name__)


# ----------------------------------------------------------------------------- plano das fórmulas
def plano_das_formulas(parametros):
    """Desenhos calculados pelas fórmulas, em que as taxas são medidas (determinístico).

    Fronteiras de efeito constante e variável (com custo por período nulo), n do efeito constante e do
    variável na duração do exemplo, poder do desenho constante sob efeito variável, duração com grafo
    conhecido e duração de pior caso do candidato mais fino. As chaves são as do arquivo de resultados do
    código antigo.
    Migrada de main (legado/parte3/parte3_simulacao.py:189-208).
    """
    teste, otim, grafo = parametros.teste, parametros.otimizacao, parametros.grafo
    duracoes, duracao = list(otim.duracoes), otim.duracao_do_exemplo
    modelo_constante = modelo_do_exemplo(parametros, "constante")
    modelo_variavel = modelo_do_exemplo(parametros, "variavel")
    # o código antigo chama dimensiona com c_u = 1 e c_d = 0 (padrões de parte3_dimensiona.py:148), de modo
    # que "custo" nestas fronteiras é o total de unidades; o custo com c_d vem das figuras (divergência D9)
    comum = dict(alfa=teste.alfa, poder=teste.poder, custo_unidade=1.0, custo_periodo=0.0)
    linhas_constante, _ = dimensiona(teste.delta, duracoes, otim.n_min, otim.n_max, passo=otim.passo,
                                     fator_pior_caso=1.0, modelo=modelo_constante, **comum)
    linhas_variavel, _ = dimensiona(teste.delta, duracoes, otim.n_min, otim.n_max, passo=otim.passo,
                                    fator_pior_caso=1.0, modelo=modelo_variavel, **comum)
    n_constante = next(linha.n for linha in linhas_constante if linha.n_periodos == duracao)
    n_variavel = next(linha.n for linha in linhas_variavel if linha.n_periodos == duracao)
    variancia_constante_em_variavel = variancia_planejada(n_constante, duracao, modelo_variavel)
    # grafo conhecido: n fixo pelo tráfego; a busca em n parte de duas unidades por região, em passos de uma
    # unidade por região (parte3_simulacao.py:198-199)
    linhas_grafo, otimo_grafo = dimensiona(
        grafo.efeito_global, duracoes, 2 * grafo.regioes, grafo.unidades_por_periodo, passo=grafo.regioes,
        fator_pior_caso=1.0, modelo=modelo_do_exemplo(parametros, "constante", alvo="global", regioes=grafo.regioes),
        **comum)
    # candidato mais fino no pior caso (todo o efeito pelos vizinhos): fator de pior caso igual a kappa
    kappa_fino = atenuacao_de_blocos_encaixados(grafo.bloco_fino, grafo.tamanho_regiao)
    blocos_finos = grafo.unidades_por_periodo // grafo.bloco_fino
    linhas_robusto, otimo_robusto = dimensiona(
        grafo.efeito_global, duracoes, 2 * blocos_finos, blocos_finos * grafo.bloco_fino, passo=blocos_finos,
        fator_pior_caso=kappa_fino,
        modelo=modelo_do_exemplo(parametros, "constante", alvo="global", regioes=blocos_finos), **comum)
    return dict(
        n_const=n_constante, n_var=n_variavel, T=duracao, T_grafo=otimo_grafo.n_periodos,
        T_robusto=otimo_robusto.n_periodos, kappa_fino=kappa_fino,
        poder_const_em_var=float(poder_teste_z(teste.delta / np.sqrt(variancia_constante_em_variavel), teste.alfa)),
        fronteira_const=[linha.como_registro() for linha in linhas_constante],
        fronteira_var=[linha.como_registro() for linha in linhas_variavel],
        grafo=[linha.como_registro() for linha in linhas_grafo],
        grafo_robusto=[linha.como_registro() for linha in linhas_robusto])


# ----------------------------------------------------------------------------- uma réplica
def replica_sem_grafo(semente, n, n_periodos, efeito_longo_prazo, desvio_inicial, variavel, com_emv, parametros):
    """Gera uma réplica sem grafo e aplica as análises; devolve as decisões de rejeição com 1,96.

    Análises: "m1" (diferença de médias agregada), "m3_const" (espaço de estados com efeito constante) e, se
    o efeito é variável, "m3_var" (hiperparâmetros de planejamento) e, com com_emv, "m3_var_emv"
    (hiperparâmetros estimados por máxima verossimilhança) com os diagnósticos da estimação.
    As chaves são as do arquivo de resultados do código antigo.
    Migrada de replica_sem_grafo (legado/parte3/parte3_simulacao.py:103-130).
    """
    modelo, teste, variavel_cfg = parametros.modelo, parametros.teste, parametros.efeito_variavel
    difusa, critico = modelo.variancia_inicial_difusa, teste.valor_critico_normal
    (n_controle, n_tratamento, media_controle, media_tratamento, var_controle,
     var_tratamento) = geradores.gera_medias_sem_grafo(
        gerador(semente), n, n_periodos, efeito_longo_prazo, desvio_inicial, variavel, parametros)
    observacoes = np.column_stack([media_controle, media_tratamento])
    covs = [np.diag([var_controle[t] / n_controle[t], var_tratamento[t] / n_tratamento[t]])
            for t in range(n_periodos)]
    saida = {}
    saida["m1"] = analises.rejeita_diferenca_de_medias(n_controle, n_tratamento, media_controle, media_tratamento,
                                                       var_controle, var_tratamento, critico)
    sistema_constante = monta_sistema("constante", com_grafo=False, phi=0.0, desvios_base=modelo.desvios_base,
                                      desvio_choque_efeito=0.0, periodo_sazonal=modelo.periodo_sazonal)
    saida["m3_const"] = analises.rejeita(sistema_constante, observacoes, covs, "tau", critico, difusa)
    if variavel:
        sistema_variavel = monta_sistema("variavel", com_grafo=False, phi=variavel_cfg.phi,
                                         desvios_base=modelo.desvios_base,
                                         desvio_choque_efeito=variavel_cfg.desvio_choque,
                                         periodo_sazonal=modelo.periodo_sazonal)
        saida["m3_var"] = analises.rejeita(sistema_variavel, observacoes, covs, "tau", critico, difusa)
        if com_emv:
            sistema_estimado, convergiu, phi_estimado, desvio_estimado = emv_efeito_variavel(
                observacoes, covs, parametros.emv)
            rejeitou = analises.rejeita(sistema_estimado, observacoes, covs, "tau", critico, difusa)
            desvio_nulo = desvio_estimado < parametros.limiar_desvio_choque_nulo
            saida.update(m3_var_emv=rejeitou, emv_convergiu=convergiu, emv_sigxi_nulo=desvio_nulo,
                         m3_var_emv_e_sigxi_nulo=bool(rejeitou and desvio_nulo), est_phi=phi_estimado,
                         est_sig_xi=desvio_estimado)
    return saida


def replica_grafo(semente, n_periodos, efeito_direto, efeito_vizinhanca, candidatos, parametros):
    """Gera uma réplica com grafo e, para cada bloco candidato, testa os efeitos global e direto com 1,96.

    Para cada candidato: regressão por período sobre (1, W, exposição no bloco candidato), filtro com os
    três coeficientes como observações, e Z dos alvos global e direto, mais as estimativas ("est_").
    Migrada de replica_grafo (legado/parte3/parte3_simulacao.py:141-163).
    """
    modelo, critico = parametros.modelo, parametros.teste.valor_critico_normal
    tratamento, metrica = geradores.gera_unidades_com_grafo(gerador(semente), n_periodos, efeito_direto,
                                                            efeito_vizinhanca, parametros)
    sistema = monta_sistema("constante", com_grafo=True, phi=0.0, desvios_base=modelo.desvios_base,
                            desvio_choque_efeito=0.0, periodo_sazonal=modelo.periodo_sazonal)
    saida = {}
    for bloco in candidatos:
        regressores = analises.matriz_de_regressores(tratamento, geradores.exposicao(tratamento, bloco))
        coeficientes, covs = analises.regressao_por_periodo(regressores, metrica)
        estado, cov_estado, _ = filtra(sistema, coeficientes, covs, modelo.variancia_inicial_difusa)
        for alvo in ("global", "direto"):
            vetor = sistema.alvos[alvo]
            saida[f"{alvo}_m{bloco}"] = abs(vetor @ estado) / np.sqrt(vetor @ cov_estado @ vetor) > critico
            saida[f"est_{alvo}_m{bloco}"] = float(vetor @ estado)
    return saida


# ----------------------------------------------------------------------------- medição
def resume(resultados):
    """Taxa de rejeição (chaves booleanas) ou média (chaves "est_") e o erro-padrão de Monte Carlo.

    Taxa: erro-padrão sqrt(p (1 - p)/R). Média: desvio-padrão amostral sobre sqrt(R) (Seção 3.6).
    Migrada de resume (legado/parte3/parte3_simulacao.py:166-176).
    """
    n_replicas, saida = len(resultados), {}
    for chave in resultados[0]:
        valores = np.array([float(resultado[chave]) for resultado in resultados])
        if chave.startswith("est_"):
            saida[chave] = dict(media=float(valores.mean()),
                                ep=float(valores.std(ddof=1) / np.sqrt(n_replicas)), reps=n_replicas)
        else:
            taxa = float(valores.mean())
            saida[chave] = dict(taxa=taxa, ep=float(np.sqrt(taxa * (1 - taxa) / n_replicas)), reps=n_replicas)
    return saida


def dispersao_da_linha_de_base(parametros):
    """Dispersão s_b^2: média, nas trajetórias simuladas, da variância de mu_t + gama_t na duração do exemplo.

    Usa o divisor T (numpy.var padrão), como o código antigo; é o valor que reproduz os números impressos
    (divergência D4 da especificação). Um único gerador, com a semente de configs/parte3.toml, percorre as
    trajetórias em sequência.
    Migrada de main (legado/parte3/parte3_simulacao.py:233-234).
    """
    config = parametros.simulacao
    sorteador = gerador(config.semente_dispersao)
    duracao = parametros.otimizacao.duracao_do_exemplo
    return float(np.mean([geradores.linha_de_base(duracao, sorteador, parametros.modelo).var()
                          for _ in range(config.trajetorias_dispersao)]))


# ----------------------------------------------------------------------------- cenários
@dataclass(frozen=True)
class CenarioDaComparacao:
    """Um cenário: nome, função de réplica (já com os argumentos fixos) e número de réplicas."""

    nome: str
    funcao: object
    replicas: int


def cenarios_da_comparacao(plano, parametros):
    """Cenários da comparação, na ordem do código antigo (a ordem define a semente de cada um).

    Migrada de main (legado/parte3/parte3_simulacao.py:219-231).
    """
    teste, grafo, reps = parametros.teste, parametros.grafo, parametros.replicas
    n_constante, n_variavel, duracao = plano["n_const"], plano["n_var"], plano["T"]
    duracao_grafo, duracao_robusta = plano["T_grafo"], plano["T_robusto"]
    novidade = parametros.efeito_variavel.desvio_novidade

    def sem_grafo(n, efeito, desvio_inicial, variavel, com_emv):
        return partial(replica_sem_grafo, n=n, n_periodos=duracao, efeito_longo_prazo=efeito,
                       desvio_inicial=desvio_inicial, variavel=variavel, com_emv=com_emv, parametros=parametros)

    def com_grafo(n_periodos, direto, vizinhanca, candidatos):
        return partial(replica_grafo, n_periodos=n_periodos, efeito_direto=direto, efeito_vizinhanca=vizinhanca,
                       candidatos=candidatos, parametros=parametros)

    cenarios = [
        CenarioDaComparacao("const_H0", sem_grafo(n_constante, 0.0, 0.0, False, False), reps.simulacao_replicas),
        CenarioDaComparacao("const_H1", sem_grafo(n_constante, teste.delta, 0.0, False, False),
                            reps.simulacao_replicas)]
    for rotulo, desvio_inicial in (("flut", 0.0), ("novid", novidade)):
        cenarios += [
            CenarioDaComparacao(f"var_{rotulo}_H0", sem_grafo(n_variavel, 0.0, desvio_inicial, True, False),
                                reps.simulacao_replicas),
            CenarioDaComparacao(f"var_{rotulo}_H1", sem_grafo(n_variavel, teste.delta, desvio_inicial, True, False),
                                reps.simulacao_replicas),
            CenarioDaComparacao(f"var_{rotulo}_H0_emv", sem_grafo(n_variavel, 0.0, desvio_inicial, True, True),
                                reps.simulacao_replicas_emv),
            CenarioDaComparacao(f"var_{rotulo}_H1_emv",
                                sem_grafo(n_variavel, teste.delta, desvio_inicial, True, True),
                                reps.simulacao_replicas_emv)]
    candidatos = tuple(grafo.blocos_candidatos)
    cenarios += [
        CenarioDaComparacao("var_flut_H1_nconst", sem_grafo(n_constante, teste.delta, 0.0, True, False),
                            reps.simulacao_replicas),
        CenarioDaComparacao("grafo_H0", com_grafo(duracao_grafo, 0.0, 0.0, candidatos),
                            reps.simulacao_replicas_grafo),
        CenarioDaComparacao("grafo_H1", com_grafo(duracao_grafo, grafo.efeito_direto, grafo.efeito_vizinhanca,
                                                  candidatos), reps.simulacao_replicas_grafo),
        CenarioDaComparacao("grafo_H1_viz", com_grafo(duracao_grafo, 0.0, grafo.efeito_global, candidatos),
                            reps.simulacao_replicas_grafo),
        CenarioDaComparacao("grafo_H1_viz_rob", com_grafo(duracao_robusta, 0.0, grafo.efeito_global,
                                                          (grafo.bloco_fino,)), reps.simulacao_replicas_grafo)]
    return cenarios


def parametros_do_resultado(parametros, dispersao):
    """Bloco "parametros" do arquivo de resultados, com as chaves do código antigo (parte3_simulacao.py:235-237)."""
    modelo, teste, variavel, grafo = parametros.modelo, parametros.teste, parametros.efeito_variavel, parametros.grafo
    return dict(sigma=modelo.desvio_erro, sig_base=list(modelo.desvios_base), delta=teste.delta, alfa=teste.alfa,
                poder=teste.poder, phi=variavel.phi, sig_xi=variavel.desvio_choque, d0=variavel.desvio_novidade,
                regioes=grafo.regioes, m=grafo.tamanho_regiao, tau_D=grafo.efeito_direto,
                tau_V=grafo.efeito_vizinhanca, s2_base=dispersao)


def executa_simulacao(parametros, mapeia, cenarios_prontos=None, ao_concluir_cenario=None,
                      segundos_anteriores=0.0):
    """Roda a comparação inteira e devolve o dicionário do arquivo de resultados.

    mapeia(funcao, sementes, tarefas_por_lote): aplica a função de réplica a cada semente e devolve a lista
        de resultados na ordem das sementes (multiprocessing.Pool.map ou equivalente em série).
    cenarios_prontos: resultados já calculados (retomada), por nome; esses cenários são pulados sem
        deslocar as sementes dos demais.
    ao_concluir_cenario(nome, resumo): chamada após cada cenário (grava o resultado parcial).
    segundos_anteriores: tempo já gasto em chamadas anteriores de uma execução retomada; soma-se ao campo
        "segundos" do resultado, que assim cobre também os cenários reaproveitados.
    Sementes: SeedSequence(semente).spawn, uma filha por cenário na ordem de cenarios_da_comparacao, e
    generate_state(réplicas) dá a semente de cada réplica (legado/parte3/parte3_simulacao.py:211-216).
    """
    inicio = time.time()
    plano = plano_das_formulas(parametros)
    _registro.info("plano: %s", {chave: valor for chave, valor in plano.items() if not isinstance(valor, list)})
    cenarios = cenarios_da_comparacao(plano, parametros)
    filhas = sequencias_filhas(parametros.simulacao.semente, len(cenarios))
    resumos = {}
    for cenario, filha in zip(cenarios, filhas):
        if cenarios_prontos and cenario.nome in cenarios_prontos:
            resumos[cenario.nome] = cenarios_prontos[cenario.nome]
            _registro.info("%s: reaproveitado do resultado parcial", cenario.nome)
            continue
        sementes = sementes_das_replicas(filha, cenario.replicas)
        resumos[cenario.nome] = resume(mapeia(cenario.funcao, sementes, parametros.simulacao.tarefas_por_lote))
        _registro.info("%s: %.0f s", cenario.nome, time.time() - inicio)
        if ao_concluir_cenario:
            ao_concluir_cenario(cenario.nome, resumos[cenario.nome])
    dispersao = dispersao_da_linha_de_base(parametros)
    return dict(parametros=parametros_do_resultado(parametros, dispersao), plano=plano, cenarios=resumos,
                segundos=segundos_anteriores + time.time() - inicio)


def linhas_do_csv(cenarios):
    """Conteúdo de parte3_simulacao.csv (mesmo formato de legado/parte3/parte3_simulacao.py:240-244)."""
    linhas = ["cenario,analise,valor,erro_mc,replicas"]
    for nome, resumo in cenarios.items():
        for chave, valor in resumo.items():
            linhas.append(f"{nome},{chave},{valor.get('taxa', valor.get('media')):.5f},{valor['ep']:.5f},{valor['reps']}")
    return "\n".join(linhas) + "\n"
