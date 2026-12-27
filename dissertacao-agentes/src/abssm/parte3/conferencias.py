"""Conferências numéricas do texto corrido do Capítulo 3 (PRG3-06, inferido do texto).

Calcula cada número determinístico (ou de sorteio simples) citado no texto e que nenhum programa antigo
grava, e o compara com o valor impresso, no arredondamento impresso. Cada registro traz a linha do texto.
O que o texto não fixa (pontos das grades, tolerâncias, semente) vem de configs/parte3.toml e está
registrado em docs/escolhas_de_implementacao.md.
"""
from dataclasses import dataclass, replace

import numpy as np
from scipy.stats import norm

from abssm.infra.sementes import gerador
from abssm.nucleo.kalman import covariancia_final
from abssm.nucleo.poder import poder_teste_z, soma_quantis, termo_desprezado
from abssm.parte3 import formulas
from abssm.parte3.comparacao import previsoes
from abssm.parte3.dimensiona import (atenuacao_de_blocos_encaixados, custo_do_desenho, fator_de_pior_caso,
                                     modelo_do_exemplo, n_minimo, sistema_planejado, variancia_efeito_constante,
                                     variancia_global_com_regioes, variancia_planejada)

TEXTO = "contexto/dissertacao_AnaOvidio.md"


def _registro(identificador, descricao, linha, calculado, impresso, confere, criterio):
    """Um número conferido: valor calculado, valor impresso no texto, linha do texto e critério."""
    return dict(id=identificador, descricao=descricao, texto=f"{TEXTO}:{linha}", calculado=calculado,
                impresso=impresso, confere=None if confere is None else bool(confere), criterio=criterio)


def _arredonda(identificador, descricao, linha, calculado, impresso, casas):
    """Registro cujo critério é coincidir com o valor impresso no número de casas impresso."""
    return _registro(identificador, descricao, linha, float(calculado), impresso,
                     round(float(calculado), casas) == round(float(impresso), casas),
                     f"arredondado a {casas} casas decimais")


# ----------------------------------------------------------------------------- cálculos com sorteio ou grade
def diferenca_relativa_da_equacao_3_8(parametros, n, n_periodos):
    """Maior diferença relativa entre a recursão e a equação (3.8), nas combinações de pi e de escalas.

    Confere a Proposição 3.2.1: a variância não depende das variâncias dos estados
    (contexto/dissertacao_AnaOvidio.md:4446). Os valores de pi e as escalas são escolha (configs).
    """
    config, base = parametros.conferencias, modelo_do_exemplo(parametros, "constante")
    maior = 0.0
    for fracao in config.fracoes_tratadas:
        for escala in config.escalas_dos_desvios:
            modelo = replace(base, fracao_tratada=fracao, desvios_base=tuple(escala * d for d in base.desvios_base))
            formula = variancia_efeito_constante(base.desvio_erro ** 2, fracao, n * n_periodos)
            maior = max(maior, abs(variancia_planejada(n, n_periodos, modelo) / formula - 1.0))
    return maior


def acrescimos_com_fracoes_sorteadas(parametros, n, n_periodos, n_sorteios):
    """Acréscimo relativo da variância com frações sorteadas em relação à equação (3.8), em cada sorteio.

    Em cada sorteio, n_1t ~ Binomial(n, pi) em cada período e H_t = sigma^2 diag(1/n_0t, 1/n_1t) entra na
    recursão de covariância (contexto/dissertacao_AnaOvidio.md:4474). Um único gerador, com a semente de
    configs/parte3.toml, percorre os sorteios em sequência; o número de sorteios e a semente são escolha.
    """
    modelo = modelo_do_exemplo(parametros, "constante")
    sistema = sistema_planejado(modelo, com_grafo=False)
    alvo = sistema.alvos["tau"]
    formula = variancia_efeito_constante(modelo.desvio_erro ** 2, modelo.fracao_tratada, n * n_periodos)
    sorteador = gerador(np.random.SeedSequence(parametros.conferencias.semente_fracoes_sorteadas))
    acrescimos = np.empty(n_sorteios)
    for i in range(n_sorteios):
        n_tratamento = sorteador.binomial(n, modelo.fracao_tratada, size=n_periodos)
        n_controle = n - n_tratamento
        covs = [modelo.desvio_erro ** 2 * np.diag([1.0 / n_controle[t], 1.0 / n_tratamento[t]])
                for t in range(n_periodos)]
        cov_estado = covariancia_final(sistema, covs, n_periodos, modelo.variancia_inicial)
        acrescimos[i] = float(alvo @ cov_estado @ alvo) / formula - 1.0
    return acrescimos


def razoes_para_o_piso(parametros):
    """Razão entre a variância do efeito de longo prazo e o piso (3.11), com n grande, por duração."""
    config, variavel = parametros.conferencias, parametros.efeito_variavel
    modelo = modelo_do_exemplo(parametros, "variavel")
    return {duracao: variancia_planejada(config.n_do_piso, duracao, modelo)
            / formulas.piso_da_variancia(variavel.desvio_choque, variavel.phi, duracao)
            for duracao in config.duracoes_do_piso}


def subestimacao_da_aproximacao(parametros):
    """1 - V_assintótica/V_exata na grade de durações e de n (equação (3.13) contra a recursão)."""
    config, variavel = parametros.conferencias, parametros.efeito_variavel
    modelo = modelo_do_exemplo(parametros, "variavel")
    valores = {}
    for duracao in config.duracoes_da_aproximacao:
        for n in config.n_da_aproximacao:
            assintotica = formulas.variancia_assintotica(n, duracao, modelo.desvio_erro, modelo.fracao_tratada,
                                                         variavel.desvio_choque, variavel.phi)
            valores[f"T={duracao},n={n}"] = 1.0 - assintotica / variancia_planejada(n, duracao, modelo)
    return valores


def sensibilidade_a_linha_de_base(parametros, desenhos):
    """Maior variação relativa de V do efeito de longo prazo ao escalar os desvios da linha de base."""
    modelo = modelo_do_exemplo(parametros, "variavel")
    valores = {}
    for n, duracao in desenhos:
        referencia = variancia_planejada(n, duracao, modelo)
        for escala in parametros.conferencias.escalas_da_sensibilidade:
            escalado = replace(modelo, desvios_base=tuple(escala * d for d in modelo.desvios_base))
            valores[f"n={n},T={duracao},escala={escala:g}"] = variancia_planejada(n, duracao, escalado) / referencia - 1.0
    return valores


# ----------------------------------------------------------------------------- lista de conferências
@dataclass(frozen=True)
class Base:
    """Grandezas comuns às conferências: parâmetros, plano das fórmulas e valores derivados usados em várias seções."""

    parametros: object
    simulacao: dict            # conteúdo de parte3_simulacao.json
    plano: dict                # bloco "plano" (desenhos das fórmulas)
    dispersao: float           # s_b^2 simulado (bloco "parametros", chave s2_base)
    alfa: float
    poder: float
    delta: float
    fracao: float              # fração tratada pi
    var_erro: float            # sigma_eps^2
    soma_dos_quantis: float    # q = z_{1-alfa/2} + z_{1-beta}
    n_const: int               # n do efeito constante na duração do exemplo
    n_var: int                 # n do efeito variável na duração do exemplo
    duracao: int               # duração do exemplo
    critico_calibrado: float   # z do quantil de calibração (z_0,98)


def base_das_conferencias(parametros, simulacao):
    """Monta a Base a partir dos parâmetros e de parte3_simulacao.json."""
    modelo, teste, plano = parametros.modelo, parametros.teste, simulacao["plano"]
    return Base(parametros=parametros, simulacao=simulacao, plano=plano,
                dispersao=simulacao["parametros"]["s2_base"], alfa=teste.alfa, poder=teste.poder, delta=teste.delta,
                fracao=modelo.fracao_tratada, var_erro=modelo.desvio_erro ** 2,
                soma_dos_quantis=soma_quantis(teste.alfa, teste.poder), n_const=plano["n_const"],
                n_var=plano["n_var"], duracao=plano["T"],
                critico_calibrado=norm.ppf(parametros.conferencias.quantil_calibracao))


def conferencias_secao_3_1(base):
    """Seção 3.1: quantis, termo desprezado da equação (3.3) e regra dos 16 (linhas 4348 e 4380)."""
    alfa, poder = base.alfa, base.poder
    desprezado = float(termo_desprezado(alfa, poder))
    return [
        _arredonda("quantil_alfa", "z_{1-alfa/2}", 4348, norm.ppf(1 - alfa / 2), "1.96", 2),
        _arredonda("quantil_poder", "z_{1-beta}", 4348, norm.ppf(poder), "0.84", 2),
        _arredonda("soma_quantis", "q = z_{1-alfa/2} + z_{1-beta} (equação (3.4))", 4348, base.soma_dos_quantis,
                   "2.80", 2),
        _registro("termo_desprezado", "Phi(-q - z_{1-alfa/2}), termo desprezado da equação (3.3)", 4348,
                  desprezado, "9.6e-07", f"{desprezado:.1e}" == "9.6e-07", "dois algarismos significativos"),
        _arredonda("regra_16", "2 q^2, unidades por grupo em sigma^2/delta^2 (equação (3.5))", 4380,
                   formulas.unidades_por_grupo_regra_16(alfa, poder), "15.7", 1)]


def conferencias_subsecao_3_2_1(base, n_sorteios):
    """Subseção 3.2.1: N* da equação (3.9), amostra da diferença de médias, razão de variâncias, conferência da
    equação (3.8) pela recursão e frações sorteadas (linhas 4446 a 4532).

    n_sorteios: sorteios das frações tratadas (perfil).
    """
    parametros, config = base.parametros, base.parametros.conferencias
    alfa, poder, delta, fracao, var_erro, dispersao = (base.alfa, base.poder, base.delta, base.fracao, base.var_erro,
                                                       base.dispersao)
    n_const, duracao = base.n_const, base.duracao
    total = formulas.total_exigido(delta, var_erro, fracao, alfa, poder)
    total_medias = formulas.total_exigido(delta, var_erro + dispersao, fracao, alfa, poder)
    lista = [
        _arredonda("dispersao_linha_de_base", "s_b^2 simulado (lido de parte3_simulacao.json)", 4532, dispersao,
                   "1.20", 2),
        _arredonda("N_estrela", "N* da equação (3.9)", 4474, total, "7064", 0),
        _arredonda("N_diferenca_de_medias", "amostra da diferença de médias, equação (3.5) com sigma_tot^2", 4474,
                   total_medias, "10842", 0),
        _arredonda("razao_de_variancias", "sigma_tot^2 / sigma_eps^2", 4472, (var_erro + dispersao) / var_erro,
                   "1.53", 2),
        _arredonda("variancia_total", "sigma_tot^2 = sigma_eps^2 + s_b^2", 4530, var_erro + dispersao, "3.45", 2)]
    diferenca = diferenca_relativa_da_equacao_3_8(parametros, n_const, duracao)
    lista.append(_registro("equacao_3_8_pela_recursao",
                           "maior diferença relativa entre a recursão e a equação (3.8), para as frações tratadas e "
                           "escalas dos desvios de configs/parte3.toml", 4446, diferenca, "seis casas decimais",
                           diferenca < config.tolerancia_relativa_eq_3_8,
                           f"diferença relativa < {config.tolerancia_relativa_eq_3_8:g}"))
    acrescimos = acrescimos_com_fracoes_sorteadas(parametros, n_const, duracao, n_sorteios)
    media = float(acrescimos.mean())
    lista.append(_registro(
        "fracoes_sorteadas", f"acréscimo relativo da variância com frações sorteadas (n = {n_const}, T = {duracao}, "
        f"{n_sorteios} sorteios)", 4474,
        dict(minimo=float(acrescimos.min()), media=media, maximo=float(acrescimos.max()),
             fracao_dos_sorteios_na_faixa=float(np.mean((acrescimos >= 0.001) & (acrescimos <= 0.005)))),
        "entre 0,1% e 0,5%", 0.001 <= media <= 0.005,
        "depende de sorteio: o acréscimo médio pertence à faixa impressa (mínimo e máximo ficam registrados)"))
    return lista


def conferencias_subsecao_3_2_2(base):
    """Subseção 3.2.2: piso (3.11), duração mínima (3.12), aproximação (3.13), sensibilidade à linha de base e os
    desenhos do exemplo, n = 254 e n = 684 (linhas 4500 a 4594)."""
    parametros, config, variavel = base.parametros, base.parametros.conferencias, base.parametros.efeito_variavel
    otim, plano = parametros.otimizacao, base.plano
    n_const, n_var, duracao = base.n_const, base.n_var, base.duracao
    lista = []
    for duracao_piso, razao in razoes_para_o_piso(parametros).items():
        lista.append(_registro(f"piso_T{duracao_piso}", f"razão entre a variância com n = {config.n_do_piso:g} e o piso "
                               f"(3.11), T = {duracao_piso}", 4500, razao, "difere de 1 na sexta casa decimal",
                               abs(razao - 1.0) < config.tolerancia_do_piso,
                               f"|razão - 1| < {config.tolerancia_do_piso:g}"))
    limite = formulas.limite_da_duracao(base.delta, variavel.desvio_choque, variavel.phi, base.alfa, base.poder)
    inviaveis = [linha["T"] for linha in plano["fronteira_var"] if not linha["viavel"]]
    lista.append(_registro("duracao_minima", "lado direito da equação (3.12); durações inviáveis da fronteira", 4594,
                           dict(limite_de_T_menos_1=limite, inviaveis=inviaveis), "7 e 14 inviáveis",
                           inviaveis == [d for d in otim.duracoes if d - 1 <= limite] == [7, 14],
                           "as durações com T - 1 <= limite são exatamente as inviáveis da bisseção"))
    subestimacao = subestimacao_da_aproximacao(parametros)
    menor, maior = min(subestimacao.values()), max(subestimacao.values())
    lista.append(_registro("aproximacao_3_13", "1 - V_assintótica/V_exata na grade de configs/parte3.toml", 4518,
                           dict(minimo=menor, maximo=maior, grade=subestimacao), "entre 3% e 17%",
                           round(100 * menor) == 3 and round(100 * maior) == 17,
                           "mínimo e máximo arredondados ao inteiro, em porcentagem"))
    desenhos = [(n_const, duracao)] + [(linha["n"], linha["T"]) for linha in plano["fronteira_var"] if linha["viavel"]]
    sensibilidade = sensibilidade_a_linha_de_base(parametros, desenhos)
    maior_variacao = max(abs(v) for v in sensibilidade.values())
    lista.append(_registro("sensibilidade_linha_de_base", "maior variação relativa de V ao dividir ou multiplicar por 2 "
                           "os desvios da linha de base", 4518, dict(maximo=maior_variacao, desenhos=sensibilidade),
                           "até 1%", round(100 * maior_variacao) <= 1,
                           "máximo arredondado ao inteiro, em porcentagem, <= 1"))
    lista.append(_registro("n_efeito_constante", "n da equação (3.9) em 28 períodos (bisseção, inteiros pares)", 4570,
                           n_const, "254", n_const == 254, "igualdade"))
    lista.append(_registro("n_efeito_variavel", "n que atinge o poder em 28 períodos com efeito variável", 4570, n_var,
                           "684", n_var == 684, "igualdade"))
    lista.append(_arredonda("poder_constante_em_variavel", "poder do desenho do efeito constante sob efeito variável",
                            4570, plano["poder_const_em_var"], "0.56", 2))
    return lista


def conferencias_secao_3_3(base):
    """Seção 3.3: avaliações da bisseção, solução relaxada (equações (3.16) e (B.6)) e totais das fronteiras
    (linhas 4586 e 4594)."""
    parametros, plano = base.parametros, base.plano
    modelo, variavel, otim = parametros.modelo, parametros.efeito_variavel, parametros.otimizacao
    lista = []
    avaliacoes = sorted({linha["iteracoes"] + 2 for chave in ("fronteira_const", "fronteira_var")
                         for linha in plano[chave] if linha["viavel"]})
    limite_avaliacoes = int(np.ceil(np.log2((otim.n_max - otim.n_min) / otim.passo))) + 2
    lista.append(_registro("avaliacoes_da_bissecao", "iterações da bisseção mais as duas avaliações dos extremos", 4586,
                           dict(avaliacoes=avaliacoes, limite_da_proposicao=limite_avaliacoes), "13 ou 14",
                           set(avaliacoes) <= {13, 14} and max(avaliacoes) <= limite_avaliacoes,
                           "conjunto contido em {13, 14} e dentro do limite da Proposição 3.3.1 d)"))
    n_relaxado, duracao_relaxada, _ = formulas.solucao_relaxada(
        base.delta, modelo.desvio_erro, base.fracao, variavel.desvio_choque, variavel.phi, otim.custo_unidade,
        otim.custo_periodo, base.alfa, base.poder)
    lista.append(_arredonda("n_relaxado", "n° da equação (3.16)", 4594, n_relaxado, "318", 0))
    lista.append(_arredonda("duracao_relaxada", "T° da equação (B.6)", 4594, duracao_relaxada, "36.2", 1))
    constante_viaveis = [linha for linha in plano["fronteira_const"] if linha["viavel"]]
    variavel_viaveis = [linha for linha in plano["fronteira_var"] if linha["viavel"]]
    totais = [linha["total"] for linha in constante_viaveis]
    lista.append(_registro("totais_efeito_constante", "menor e maior total de unidades da fronteira de efeito constante",
                           4594, [min(totais), max(totais)], "7070 a 7168", [min(totais), max(totais)] == [7070, 7168],
                           "igualdade"))
    lista.append(_registro("totais_efeito_variavel", "total de unidades em 21 e em 56 períodos, efeito variável", 4594,
                           [variavel_viaveis[0]["total"], variavel_viaveis[-1]["total"]], "35280 a 10640",
                           [variavel_viaveis[0]["total"], variavel_viaveis[-1]["total"]] == [35280, 10640], "igualdade"))
    return lista


def conferencias_subsecao_3_3_1(base):
    """Subseção 3.3.1: folga da calibração: margens de Monte Carlo, z_0,98, z_0,98 + z_0,82 e o acréscimo de
    cerca de 12% do total (linha 4696)."""
    config, restr = base.parametros.conferencias, base.parametros.restricoes
    lista = []
    quantil_da_margem = norm.ppf(config.quantil_da_margem)   # z_0,975 da linha 4696, lido da configuração
    for rotulo, taxa, impresso in (("alfa_c", restr.alfa_calibracao, "0.004"),
                                   ("poder_c", restr.poder_calibracao, "0.008")):
        lista.append(_arredonda(f"margem_{rotulo}", f"margem de z_0,975 erros-padrão para a taxa {taxa:g} com R = "
                                f"{config.replicas_da_margem}", 4696,
                                formulas.margem_de_monte_carlo(taxa, config.replicas_da_margem, quantil_da_margem),
                                impresso, 3))
    critico = base.critico_calibrado
    soma_calibrada = critico + norm.ppf(restr.poder_calibracao)
    acrescimo = (soma_calibrada / base.soma_dos_quantis) ** 2 - 1
    lista.append(_arredonda("critico_calibrado", "z_0,98, valor crítico calibrado sob normalidade", 4696, critico,
                            "2.05", 2))
    lista.append(_arredonda("soma_calibrada", "z_0,98 + z_0,82", 4696, soma_calibrada, "2.97", 2))
    lista.append(_registro("acrescimo_da_folga", "(soma calibrada / q)^2 - 1, acréscimo do total com efeito constante",
                           4696, acrescimo, "cerca de 12%", round(100 * acrescimo) == 12,
                           "arredondado ao inteiro, em porcentagem"))
    return lista


def conferencias_secao_3_4(base):
    """Seção 3.4: média harmônica (3.20), total com grafo (3.21), duração com regiões (3.22) e poder planejado
    com o grafo conhecido (linhas 4760, 4778 e 4808)."""
    parametros, plano = base.parametros, base.plano
    modelo, grafo, config = parametros.modelo, parametros.grafo, parametros.conferencias
    alfa, poder, fracao, var_erro = base.alfa, base.poder, base.fracao, base.var_erro
    lista = []
    exemplo = config.vizinhos_do_exemplo_harmonico
    lista.append(_arredonda("media_harmonica", f"média harmônica com metade das unidades com {exemplo[0]} e metade com "
                            f"{exemplo[1]} vizinhos efetivos (equação (3.20))", 4760, formulas.media_harmonica(exemplo),
                            "3.6", 1))
    lista.append(_arredonda("media_aritmetica", "média aritmética do mesmo exemplo", 4760, float(np.mean(exemplo)),
                            "10", 0))
    total_global = formulas.total_exigido(grafo.efeito_global, var_erro, fracao, alfa, poder)
    vizinhos = grafo.tamanho_regiao - 1
    total_grafo = formulas.total_com_grafo(total_global, vizinhos)
    lista.append(_arredonda("N_estrela_global", "N* com efeito global de 0,20 (equação (3.9))", 4778, total_global,
                            "1766", 0))
    lista.append(_arredonda("total_com_grafo", "N* (1 + N_ef) com N_ef = 9 (equação (3.21))", 4778, total_grafo,
                            "17660", 0))
    for multiplicador, impresso in ((1, 18), (2, 9)):       # "dobrar o tráfego reduz a duração à metade"
        n = grafo.unidades_por_periodo * multiplicador
        periodos, _ = formulas.em_semanas_inteiras(total_grafo / n, modelo.periodo_sazonal)
        lista.append(_registro(f"periodos_com_n_{n}", f"períodos exigidos pela equação (3.21) com N_ef = {vizinhos} "
                               f"e n = {n}", 4778, dict(exato=total_grafo / n, periodos=periodos), str(impresso),
                               periodos == impresso, "teto"))
    duracao_regioes = formulas.duracao_com_regioes(grafo.efeito_global, modelo.desvio_erro, fracao, grafo.regioes, alfa,
                                                   poder)
    periodos, semanas = formulas.em_semanas_inteiras(duracao_regioes, modelo.periodo_sazonal)
    lista.append(_registro("duracao_grafo_conhecido",
                           "duração da equação (3.22) com r = 100: períodos e semanas inteiras", 4808,
                           dict(exato=duracao_regioes, periodos=periodos, semanas_inteiras=semanas),
                           "18 períodos; T = 21", (periodos, semanas) == (18, 21) and plano["T_grafo"] == 21,
                           "teto e múltiplo de 7; igual à duração ótima da enumeração"))
    poder_grafo = float(poder_teste_z(grafo.efeito_global / np.sqrt(variancia_global_com_regioes(
        modelo.desvio_erro, fracao, grafo.regioes, semanas)), alfa))
    lista.append(_arredonda("poder_grafo_conhecido", "poder planejado em T = 21 com r = 100", 4808, poder_grafo, "0.86",
                            2))
    return lista


# coluna "Planejado" da Tabela 3.6 e poderes com grafo candidato: chave da previsão, linha do texto, valor
# impresso e casas (contexto/dissertacao_AnaOvidio.md:4880 e 4934-4960)
PODERES_PLANEJADOS_IMPRESSOS = (
    ("grafo_m5", 4880, "0.88", 2), ("grafo_m10", 4880, "0.86", 2), ("grafo_m20", 4880, "0.58", 2),
    ("viz_m5", 4880, "0.48", 2), ("const_m1", 4934, "0.621", 3), ("const_m3", 4936, "0.803", 3),
    ("var_m3", 4940, "0.800", 3), ("var_nconst", 4948, "0.556", 3), ("grafo_m10", 4952, "0.863", 3),
    ("grafo_m5", 4954, "0.877", 3), ("grafo_m20", 4954, "0.579", 3), ("viz_m5", 4960, "0.484", 3),
    ("viz_m5_rob", 4960, "0.835", 3))


def conferencias_secao_3_5(base):
    """Seção 3.5: kappa do candidato mais fino, f_min e durações de pior caso (equações (3.23) e (3.25)), fator
    que quadruplica a amostra, poderes planejados (inclusive a coluna "Planejado" da Tabela 3.6) e duração
    robusta (linhas 4860, 4880 e 4934 a 4960)."""
    parametros, plano = base.parametros, base.plano
    modelo, grafo, config = parametros.modelo, parametros.grafo, parametros.conferencias
    alfa, poder, fracao = base.alfa, base.poder, base.fracao
    lista = []
    kappa = atenuacao_de_blocos_encaixados(grafo.bloco_fino, grafo.tamanho_regiao)
    blocos_finos = grafo.unidades_por_periodo // grafo.bloco_fino
    lista.append(_arredonda("kappa_candidato_fino", "kappa = (m_cand - 1)/(m - 1) com m = 10 e m_cand = 5", 4880, kappa,
                            "0.44", 2))
    for rho_max, impresso_f, impresso_periodos, impresso_semanas in zip(config.rho_max_dos_exemplos, ("0.44", "0.72"),
                                                                        (45, 17), (49, 21)):
        f_min = fator_de_pior_caso(rho_max, kappa)
        exato = formulas.duracao_com_regioes(grafo.efeito_global, modelo.desvio_erro, fracao, blocos_finos, alfa, poder,
                                             f_min)
        periodos, semanas = formulas.em_semanas_inteiras(exato, modelo.periodo_sazonal)
        lista.append(_arredonda(f"f_min_rho_{rho_max:g}", f"f_min com rho_max = {rho_max:g} e kappa = 4/9", 4860, f_min,
                                impresso_f, 2))
        lista.append(_registro(f"duracao_pior_caso_rho_{rho_max:g}",
                               f"duração da equação (3.25) com 200 blocos e rho_max = {rho_max:g}", 4860,
                               dict(exato=exato, periodos=periodos, semanas_inteiras=semanas),
                               f"{impresso_periodos} períodos; {impresso_semanas} em semanas inteiras",
                               (periodos, semanas) == (impresso_periodos, impresso_semanas), "teto e múltiplo de 7"))
        # só para registro: a mesma conta com o valor impresso 0,44 no lugar de 4/9 (não é comparada com o texto)
        f_literal = fator_de_pior_caso(rho_max, config.kappa_literal_do_texto)
        exato_literal = formulas.duracao_com_regioes(grafo.efeito_global, modelo.desvio_erro, fracao, blocos_finos, alfa,
                                                     poder, f_literal)
        periodos_literal = formulas.em_semanas_inteiras(exato_literal, modelo.periodo_sazonal)[0]
        lista.append(_registro(f"duracao_pior_caso_rho_{rho_max:g}_kappa_literal",
                               "mesma conta com kappa = 0,44 literal (registro; a autora confirmou 4/9 em "
                               "fluxo/parte3/APROVACAO.md:18)", 4860,
                               dict(exato=exato_literal, periodos=periodos_literal), None, None, "não comparado"))
    lista.append(_arredonda("fator_quadruplica", "1/f_min^2 com rho_max = 1 e kappa_min = 0,5", 4880,
                            1 / fator_de_pior_caso(1.0, 0.5) ** 2, "4", 6))
    previsto = previsoes(base.simulacao, parametros)
    for chave, linha, impresso, casas in PODERES_PLANEJADOS_IMPRESSOS:
        lista.append(_arredonda(f"poder_planejado_{chave}_{casas}casas", f"poder planejado '{chave}'", linha,
                                previsto[chave], impresso, casas))
    lista.append(_registro("duracao_robusta", "duração de pior caso do candidato mais fino (enumeração)", 4880,
                           plano["T_robusto"], "49", plano["T_robusto"] == 49, "igualdade"))
    return lista


def conferencias_secao_3_6(base):
    """Seção 3.6: custos das fórmulas com o mesmo valor crítico z_0,98 e o poder-alvo interno (linha 4928)."""
    parametros = base.parametros
    otim, config, restr = parametros.otimizacao, parametros.conferencias, parametros.restricoes
    modelo_variavel = modelo_do_exemplo(parametros, "variavel")
    lista = []
    for duracao_custo, impresso in zip(config.duracoes_custo_mesmo_critico, (23520, 23324)):
        n, _ = n_minimo(duracao_custo, base.delta, otim.n_min, otim.n_max, base.alfa, restr.poder_calibracao, otim.passo,
                        modelo_variavel, valor_critico=base.critico_calibrado)
        custo = custo_do_desenho(n, duracao_custo, otim.custo_unidade, otim.custo_periodo)
        lista.append(_registro(f"custo_z098_T{duracao_custo}", f"custo das fórmulas com c = z_0,98 e poder-alvo "
                               f"{restr.poder_calibracao:g} em T = {duracao_custo}", 4928, dict(n=n, custo=custo),
                               str(impresso), custo == impresso, "igualdade"))
    return lista


def conferencias_apendice_b1(base):
    """Apêndice B.1: covariância de (e_t, u_t) da equação (B.1) e determinante da transformação (linha 5806).

    O texto enuncia igualdades exatas; as tolerâncias da comparação em ponto flutuante vêm de
    configs/parte3.toml ([conferencias], chaves *_do_apendice_b1) e são escolha (E3-06-14).
    """
    config, fracao, var_erro, n_const = base.parametros.conferencias, base.fracao, base.var_erro, base.n_const
    cov = formulas.cov_contraste_e_media(base.parametros.modelo.desvio_erro, fracao, n_const)
    esperado = np.diag([var_erro / (fracao * (1 - fracao) * n_const), var_erro / n_const])
    determinante = float(np.linalg.det(formulas.matriz_contraste_e_media(fracao)))
    confere = (np.allclose(cov, esperado, rtol=config.tolerancia_relativa_do_apendice_b1,
                           atol=config.tolerancia_absoluta_do_apendice_b1)
               and abs(determinante + 1) < config.tolerancia_do_determinante_do_apendice_b1)
    return [_registro("contraste_e_media",
                      "covariância de (e_t, u_t) da equação (B.1) e determinante da transformação", 5806,
                      dict(covariancia=cov.tolist(), determinante=determinante),
                      "Var(e) = sigma^2/[pi(1-pi)n], Var(u) = sigma^2/n, covariância nula, determinante -1", confere,
                      f"igualdade numérica (tolerância relativa {config.tolerancia_relativa_do_apendice_b1:g}, "
                      f"absoluta {config.tolerancia_absoluta_do_apendice_b1:g}; determinante "
                      f"{config.tolerancia_do_determinante_do_apendice_b1:g})")]


def conferencias(parametros, simulacao, n_sorteios):
    """Lista de registros: cada número do texto corrido com o valor calculado e o impresso.

    Concatena, na ordem do capítulo, as conferências de cada seção (uma função por seção).
    simulacao: conteúdo de parte3_simulacao.json (dispersão s2_base e plano das fórmulas).
    n_sorteios: sorteios das frações tratadas (perfil).
    """
    base = base_das_conferencias(parametros, simulacao)
    return (conferencias_secao_3_1(base) + conferencias_subsecao_3_2_1(base, n_sorteios)
            + conferencias_subsecao_3_2_2(base) + conferencias_secao_3_3(base) + conferencias_subsecao_3_3_1(base)
            + conferencias_secao_3_4(base) + conferencias_secao_3_5(base) + conferencias_secao_3_6(base)
            + conferencias_apendice_b1(base))
