"""PRG1-08: números do texto corrido que vêm de cálculo e que nenhuma função antiga imprime.

Programa inferido do texto (fluxo/parte1/inventario.json, PRG1-08). Cada função cita a linha do texto que
relata o número (`ctx:N` é contexto/dissertacao_AnaOvidio.txt:N). O texto dá o número, não a conta: as
definições usadas são as escolhas registradas no inventário (nao_determinado_pelo_texto) e em
docs/escolhas_de_implementacao.md (E1-08-01 a E1-08-13). Os números de ctx:2633-2636 (cenário EN) têm código
antigo (legado/parte1/sim_cap1.py:291-295) e entram aqui só para ficarem no mesmo registro.

Entradas: os quatro CSV do estudo (guardados em legado/parte1 ou gravados pela etapa simulacao) e o modelo do
exemplo do filtro. Saída: um registro por número, com a linha do texto, o valor impresso e o valor calculado.
"""
import math
from dataclasses import dataclass, replace

import numpy as np

from abssm.infra.tabular import filtra
from abssm.parte1 import tabelas
from abssm.parte1.exemplo_filtro import regime_estacionario

REGRAS = ("igual", "no_maximo", "faixa_contem")
# Folga das regras "no_maximo" e "faixa_contem", como fração de meia unidade da última casa impressa: as duas
# regras comparam números já arredondados (múltiplos de 10^-casas), e a folga só absorve o erro de
# representação em ponto flutuante dessa comparação (docs/escolhas_de_implementacao.md, E1-08-11).
FOLGA_RELATIVA_DA_COMPARACAO = 1e-6


@dataclass(frozen=True)
class NumeroDoTexto:
    """Um número do texto: o que é, onde está, como está impresso e quanto foi calculado."""

    id: str                        # N1-nn
    artefato: str                  # id do artefato no inventário (A1-nnn)
    programa: str
    linha: str                     # ctx:N
    descricao: str
    impresso: str                  # como está no texto, com vírgula decimal
    valor: float | None
    valor_maximo: float | None     # só na regra "faixa_contem"
    casas: int                     # casas decimais impressas
    regra: str                     # uma de REGRAS
    depende_da_simulacao: bool
    confere: bool | None = None    # None: não comparado

    def para_json(self):
        """Dicionário gravado em numeros_do_texto.json, com os campos na ordem da classe."""
        return {campo: getattr(self, campo) for campo in self.__dataclass_fields__}


def meia_vida(persistencia):
    """Meia-vida do desvio do efeito, em períodos. Implementa a equação (2.40): h = ln(1/2) / ln(phi)."""
    return math.log(0.5) / math.log(persistencia)


def erro_padrao_de_proporcao(proporcao, repeticoes):
    """Erro-padrão de Monte Carlo de uma proporção estimada com `repeticoes` repetições (ctx:2401-2403)."""
    return math.sqrt(proporcao * (1 - proporcao) / repeticoes)


def erro_padrao_da_razao_de_variancias(repeticoes):
    """Erro-padrão de uma variância empírica relativa sob normalidade, raiz(2 / (R - 1)) (ctx:2403-2404)."""
    return math.sqrt(2 / (repeticoes - 1))


def _minimo(valores):
    validos = [valor for valor in valores if not math.isnan(valor)]
    return min(validos) if validos else math.nan


def _maximo(valores):
    validos = [valor for valor in valores if not math.isnan(valor)]
    return max(validos) if validos else math.nan


def _texto_arredondado(valor, casas):
    """Valor arredondado meio para cima às casas impressas, com vírgula; "-0,000" vira "0,000"."""
    if math.isnan(valor):
        return "n/d"
    texto = tabelas.com_virgula(valor, casas)
    return texto[1:] if texto.startswith("-") and set(texto[1:]) <= set("0,") else texto


def _registro(identificador, artefato, linha, descricao, impresso, valor, casas, depende_da_simulacao,
              regra="igual", valor_maximo=None, programa="PRG1-08"):
    """Monta o registro de um número do texto (NumeroDoTexto), ainda sem o campo `confere`.

    regra: "igual" (o valor, arredondado meio para cima às casas impressas, é o impresso); "no_maximo" (o
    texto diz "no máximo": o valor arredondado não passa do impresso); "faixa_contem" (o texto diz "cerca de"
    para uma grandeza que varia entre cenários ou dias: o impresso fica entre o menor valor, `valor`, e o
    maior, `valor_maximo`, arredondados).
    """
    if regra not in REGRAS:
        raise ValueError(f"regra desconhecida em {identificador}: {regra!r}; use uma de {REGRAS}")
    return NumeroDoTexto(id=identificador, artefato=artefato, programa=programa, linha=linha, descricao=descricao,
                         impresso=impresso, valor=None if valor is None else float(valor),
                         valor_maximo=None if valor_maximo is None else float(valor_maximo), casas=casas,
                         regra=regra, depende_da_simulacao=depende_da_simulacao)


def _confere(registro):
    """True se o valor calculado reproduz o impresso segundo a regra do registro; None se não há valor."""
    valor, casas, impresso = registro.valor, registro.casas, registro.impresso
    if valor is None or math.isnan(valor):
        return None
    numero_impresso = float(impresso.replace(",", "."))
    folga = 0.5 * 10 ** -casas * FOLGA_RELATIVA_DA_COMPARACAO
    arredondado = tabelas.arredonda_meio_para_cima(valor, casas)
    if registro.regra == "igual":
        return _texto_arredondado(valor, casas) == impresso
    if registro.regra == "no_maximo":
        return arredondado <= numero_impresso + folga
    maximo = tabelas.arredonda_meio_para_cima(registro.valor_maximo, casas)
    return arredondado - folga <= numero_impresso <= maximo + folga


def _do_dia(diario, cenario, dia, coluna):
    """Valor de uma coluna do acompanhamento diário no cenário e no dia; NaN se a linha não existe."""
    mascara = (diario["cenario"] == cenario) & (diario["dia"] == dia)
    return float(diario[coluna][mascara][0]) if mascara.any() else math.nan


def numeros_do_exemplo_do_filtro(cfg):
    """Regime estacionário do exemplo do filtro (ctx:1892-1896): P_mumu -> 0,021 e soma do ganho -> 0,83."""
    variancia, soma_do_ganho, _ = regime_estacionario(cfg.variancia_da_media, cfg.variancia_choque_nivel,
                                                      cfg.tolerancia_do_regime_estacionario,
                                                      cfg.maximo_de_periodos_do_regime)
    return [
        _registro("N1-01", "A1-024", "ctx:1893", "limite da variância filtrada do nível, P_mumu, em experimentos "
                  "mais longos", "0,021", variancia, 3, False),
        _registro("N1-02", "A1-024", "ctx:1895", "limite da soma das entradas da linha do nível no ganho", "0,83",
                  soma_do_ganho, 2, False)]


def numeros_da_meia_vida(cfg):
    """Meia-vida com phi = 0,8, equação (2.40) (ctx:2005: 3,1 períodos; ctx:2329: cerca de 3 dias)."""
    valor = meia_vida(cfg.persistencia_da_meia_vida)
    return [_registro("N1-03", "A1-038", "ctx:2005", "meia-vida com phi = 0,8, em períodos", "3,1", valor, 1, False),
            _registro("N1-04", "A1-038", "ctx:2329", "meia-vida da trajetória de novidade, em dias (cerca de 3)", "3",
                      valor, 0, False)]


def numeros_da_checagem(checagem, cfg):
    """Resumos da checagem da otimização de M3 (ctx:2369-2373).

    Maior aumento da log-verossimilhança com mais pontos sorteados; número de ajustes em que tau_30 mudou
    mais do que o limiar; proporção de ajustes em que a busca em log sigma^2 ficou mais do que o limiar abaixo.
    """
    ganho = checagem["ll_dp48"] - checagem["ll_dp16"]
    mudanca = np.abs(checagem["tau_dp48"] - checagem["tau_dp16"])
    queda = checagem["ll_dp16"] - checagem["ll_log16"]
    n_ajustes = len(ganho)
    return [
        _registro("N1-05", "A1-029", "ctx:2371", "maior aumento da log-verossimilhança com 48 pontos sorteados em "
                  "vez de 16", "0,07", float(ganho.max()) if n_ajustes else math.nan, 2, True),
        _registro("N1-06", "A1-029", "ctx:2372", f"ajustes em que tau_30 mudou mais de {cfg.limiar_da_mudanca_de_tau}",
                  "4", float((mudanca > cfg.limiar_da_mudanca_de_tau).sum()), 0, True),
        _registro("N1-07", "A1-029", "ctx:2373", "proporção de ajustes (%) com log-verossimilhança mais de "
                  f"{cfg.limiar_da_queda_da_verossimilhanca} abaixo na busca em log sigma^2", "22",
                  tabelas.proporcao_acima(queda, cfg.limiar_da_queda_da_verossimilhanca), 0, True)]


def _coberturas_das_tabelas(monte_carlo, medidas, repeticoes):
    """Todas as coberturas das Tabelas 2.7 e 2.8, em proporção."""
    coberturas = []
    for cenario in tabelas.CENARIOS:
        for modelo in tabelas.MODELOS_DINAMICOS:
            coberturas.append(tabelas.medidas_ultimo_dia(monte_carlo, cenario, modelo, medidas.quantil_do_intervalo,
                                                         repeticoes).cobertura / 100)
        for modelo in tabelas.MODELOS_COM_LONGO_PRAZO:
            coberturas.append(tabelas.medidas_longo_prazo(monte_carlo, cenario, modelo, medidas,
                                                          repeticoes).cobertura / 100)
    return coberturas


def numeros_do_erro_de_monte_carlo(monte_carlo, par):
    """Erros-padrão de Monte Carlo citados em ctx:2401-2404.

    Com as repetições das versões dinâmicas: menor e maior erro-padrão entre as coberturas das Tabelas 2.7 e
    2.8. Com as repetições dos modelos com tau constante: erro-padrão de uma cobertura igual à nominal e da
    razão entre variâncias.
    """
    rep, cfg = par.repeticoes, par.numeros_do_texto
    erros = [100 * erro_padrao_de_proporcao(cobertura, rep.repeticoes_dinamicas)
             for cobertura in _coberturas_das_tabelas(monte_carlo, par.medidas, rep.repeticoes_dinamicas)
             if not math.isnan(cobertura)]
    return [
        _registro("N1-08", "A1-036", "ctx:2402", "menor erro-padrão de Monte Carlo (pontos percentuais) entre as "
                  "coberturas das Tabelas 2.7 e 2.8", "1,1", _minimo(erros), 1, True),
        _registro("N1-09", "A1-036", "ctx:2402", "maior erro-padrão de Monte Carlo (pontos percentuais) entre as "
                  "coberturas das Tabelas 2.7 e 2.8", "3,2", _maximo(erros), 1, True),
        _registro("N1-10", "A1-036", "ctx:2403", "erro-padrão de Monte Carlo (pontos percentuais) de uma cobertura "
                  "de 95% com as repetições dos modelos com tau constante", "0,5",
                  100 * erro_padrao_de_proporcao(cfg.cobertura_nominal, rep.repeticoes_constantes), 1, True),
        _registro("N1-11", "A1-036", "ctx:2404", "erro-padrão da razão entre variâncias, raiz(2/(R - 1))", "0,03",
                  erro_padrao_da_razao_de_variancias(rep.repeticoes_constantes), 2, True)]


def numeros_da_sensibilidade(monte_carlo, descarte8, par):
    """Análise de sensibilidade com oito períodos fora da verossimilhança (ctx:2405-2407).

    Maior diferença absoluta, entre os cenários, da REQM de tau_30 de M3 e das coberturas de tau_30 e de
    tau_bar de M3, entre o estudo e a análise de sensibilidade, nas mesmas repetições.
    """
    repeticoes = par.repeticoes.repeticoes_da_sensibilidade
    diferencas_reqm, diferencas_cobertura = [], []
    for cenario in tabelas.CENARIOS:
        argumentos = (cenario, "M3", par.medidas.quantil_do_intervalo, repeticoes)
        estudo, sensibilidade = (tabelas.medidas_ultimo_dia(tabela, *argumentos) for tabela in (monte_carlo, descarte8))
        longo_estudo, longo_sensibilidade = (tabelas.medidas_longo_prazo(tabela, cenario, "M3", par.medidas, repeticoes)
                                             for tabela in (monte_carlo, descarte8))
        diferencas_reqm.append(abs(estudo.reqm - sensibilidade.reqm))
        diferencas_cobertura += [abs(estudo.cobertura - sensibilidade.cobertura),
                                 abs(longo_estudo.cobertura - longo_sensibilidade.cobertura)]
    return [
        _registro("N1-12", "A1-030", "ctx:2406", "maior mudança da REQM de M3 com a exclusão de oito períodos", "0,003",
                  _maximo(diferencas_reqm), 3, True, regra="no_maximo"),
        _registro("N1-13", "A1-030", "ctx:2406", "maior mudança (pontos percentuais) das coberturas de M3 (tau_30 e "
                  "tau_bar) com a exclusão de oito períodos", "3", _maximo(diferencas_cobertura), 0, True,
                  regra="no_maximo")]


def numeros_das_figuras(diario, monte_carlo, cfg):
    """Valores das figuras citados no texto (ctx:2413-2415, ctx:2479-2481, ctx:2380-2381).

    Lidos do acompanhamento diário da primeira repetição de cada cenário; o último compara M3 no dia 30 do
    acompanhamento com M3 na repetição 0 das tabelas, no cenário DQ.
    """
    razoes = []
    for cenario in tabelas.CENARIOS_DE_EFEITO_CONSTANTE:
        grupo = filtra(diario, (diario["cenario"] == cenario) & (diario["dia"] >= cfg.primeiro_dia_da_razao_de_variancias))
        razoes += (grupo["var_simples"] / grupo["var_det"]).tolist()
    estocastico = filtra(diario, diario["cenario"] == "EC")
    reducao = 100 * (1 - estocastico["var_ee"] / estocastico["var_det"])
    ultimo_dia = int(_maximo(diario["dia"].tolist())) if len(diario["dia"]) else 0
    repeticao_zero = tabelas.do_cenario(monte_carlo, "DQ", 1)["tau_M3"]
    registros = [
        _registro("N1-14", "A1-035", "ctx:2413", "razão entre a variância da diferença de médias e a do modelo "
                  "determinístico a partir do oitavo dia, em DC e EC (cerca de 1,5): menor e maior valor", "1,5",
                  _minimo(razoes), 1, True, regra="faixa_contem", valor_maximo=_maximo(razoes)),
        _registro("N1-15", "A1-035", "ctx:2414", "maior redução (%) da variância do espaço de estados em relação ao "
                  "modelo determinístico no cenário EC", "18", _maximo(reducao.tolist()), 0, True)]
    saltos = (("N1-16", "EN", 10, "0,02"), ("N1-17", "EN", 11, "0,78"), ("N1-18", "DN", 7, "0,47"),
              ("N1-19", "DN", 8, "0,05"))
    for identificador, cenario, dia, impresso in saltos:
        registros.append(_registro(identificador, "A1-035", "ctx:2479", f"phi estimado por M3 no dia {dia} do cenário "
                                   f"{cenario}, na primeira repetição", impresso, _do_dia(diario, cenario, dia, "phi_M3"),
                                   2, True))
    ultimos = (("N1-20", "tau_M2", "M2", "0,43", "ctx:2480"), ("N1-21", "tau_t", "efeito verdadeiro", "0,16", "ctx:2481"),
               ("N1-22", "tau_M2c", "M2c", "0,23", "ctx:2481"), ("N1-23", "tau_M3", "M3", "0,27", "ctx:2481"))
    for identificador, coluna, nome, impresso, linha in ultimos:
        registros.append(_registro(identificador, "A1-035", linha, f"{nome} no último dia do cenário EN, na primeira "
                                   "repetição", impresso, _do_dia(diario, "EN", ultimo_dia, coluna), 2, True))
    registros += [
        _registro("N1-24", "A1-035", "ctx:2381", "M3 no dia 30 do cenário DQ no acompanhamento diário (figuras)", "0,238",
                  _do_dia(diario, "DQ", ultimo_dia, "tau_M3"), 3, True),
        _registro("N1-25", "A1-035", "ctx:2381", "M3 no dia 30 do cenário DQ na repetição 0 (tabelas)", "0,229",
                  float(repeticao_zero[0]) if len(repeticao_zero) else math.nan, 3, True)]
    return registros


def numeros_do_vies(monte_carlo, par):
    """Médias dos modelos com tau constante e viés das versões dinâmicas (ctx:2435, ctx:2578-2579, ctx:2603).

    Médias: nas repetições todas dos cenários de efeito constante. Viés: média de (estimativa - tau_30) nas
    primeiras repetições (as das versões dinâmicas), menor e maior valor entre os seis cenários.
    """
    quantil, repeticoes = par.medidas.quantil_do_intervalo, par.repeticoes.repeticoes_dinamicas
    medias = [tabelas.medidas_tau_constante(monte_carlo, cenario, modelo, quantil).media
              for cenario in tabelas.CENARIOS_DE_EFEITO_CONSTANTE for modelo in tabelas.NOMES_DOS_MODELOS_CONSTANTES]
    vies = {modelo: {cenario: tabelas.medidas_ultimo_dia(monte_carlo, cenario, modelo, quantil, repeticoes).vies
                     for cenario in tabelas.CENARIOS} for modelo in tabelas.MODELOS_DINAMICOS}
    decaimento = list(vies["M2"].values()) + list(vies["M2c"].values())
    return [
        _registro("N1-26", "A1-032", "ctx:2435", "menor média das estimativas dos modelos com tau constante (DC e EC)",
                  "0,249", _minimo(medias), 3, True),
        _registro("N1-27", "A1-032", "ctx:2435", "maior média das estimativas dos modelos com tau constante (DC e EC)",
                  "0,250", _maximo(medias), 3, True),
        _registro("N1-28", "A1-032", "ctx:2578", "menor viés de M1 no último dia entre os cenários", "-0,010",
                  _minimo(vies["M1"].values()), 3, True),
        _registro("N1-29", "A1-032", "ctx:2578", "maior viés de M1 no último dia entre os cenários", "0,010",
                  _maximo(vies["M1"].values()), 3, True),
        _registro("N1-30", "A1-032", "ctx:2578", "menor viés de M3 no último dia entre os cenários", "-0,005",
                  _minimo(vies["M3"].values()), 3, True),
        _registro("N1-31", "A1-032", "ctx:2578", "maior viés de M3 no último dia entre os cenários", "0,003",
                  _maximo(vies["M3"].values()), 3, True),
        _registro("N1-32", "A1-032", "ctx:2579", "menor viés de M2 e M2c no último dia entre os cenários", "-0,024",
                  _minimo(decaimento), 3, True),
        _registro("N1-33", "A1-032", "ctx:2579", "maior viés de M2 e M2c no último dia entre os cenários (o texto "
                  "imprime 0)", "0,000", _maximo(decaimento), 3, True),
        _registro("N1-34", "A1-032", "ctx:2603", "viés de M2 no cenário DQ", "-0,024", vies["M2"]["DQ"], 3, True),
        _registro("N1-35", "A1-032", "ctx:2603", "viés de M2c no cenário DQ", "-0,024", vies["M2c"]["DQ"], 3, True)]


def numeros_do_custo_do_efeito_variavel(monte_carlo, par):
    """Custo de permitir que o efeito varie quando ele é constante (ctx:2467-2469).

    REQM de M3 dividida pela REQM do espaço de estados com tau constante, nas mesmas repetições (as das
    versões dinâmicas), em DC e EC; e cobertura de M3 nesses cenários.
    """
    quantil, repeticoes = par.medidas.quantil_do_intervalo, par.repeticoes.repeticoes_dinamicas
    excessos, coberturas = [], []
    for cenario in tabelas.CENARIOS_DE_EFEITO_CONSTANTE:
        dinamico = tabelas.medidas_ultimo_dia(monte_carlo, cenario, "M3", quantil, repeticoes)
        constante = tabelas.medidas_ultimo_dia(monte_carlo, cenario, "ee", quantil, repeticoes)
        excessos.append(100 * (dinamico.reqm / constante.reqm - 1))
        coberturas.append(dinamico.cobertura)
    return [
        _registro("N1-36", "A1-037", "ctx:2468", "quanto a REQM de M3 fica acima (%) da do espaço de estados com tau "
                  "constante nas mesmas repetições, em DC e EC (cerca de 35%): menor e maior valor", "35",
                  _minimo(excessos), 0, True, regra="faixa_contem", valor_maximo=_maximo(excessos)),
        _registro("N1-37", "A1-037", "ctx:2469", "menor cobertura (%) de M3 nos cenários de efeito constante", "94,5",
                  _minimo(coberturas), 1, True),
        _registro("N1-38", "A1-037", "ctx:2469", "maior cobertura (%) de M3 nos cenários de efeito constante", "96,5",
                  _maximo(coberturas), 1, True)]


def numeros_do_longo_prazo(monte_carlo, par):
    """Repetições de M3 com erro de tau_bar acima do limiar (ctx:2619-2624).

    Grupo: primeiras repetições (as das versões dinâmicas) com |bar_M3 - tau_bar| acima do limiar. Medianas de
    phi no grupo e no cenário inteiro; medianas do desvio-padrão informado no grupo e fora dele; quantos
    intervalos do grupo contêm tau_bar. As faixas são sobre os cenários DQ, EN e EQ, como no texto.
    """
    medidas, repeticoes = par.medidas, par.repeticoes.repeticoes_dinamicas
    phi_no_grupo, phi_no_cenario, desvio_no_grupo, desvio_fora = {}, {}, {}, {}
    n_no_grupo, n_cobertos = {}, 0
    for cenario in tabelas.CENARIOS:
        grupo = tabelas.do_cenario(monte_carlo, cenario, repeticoes)
        erro = np.abs(grupo["bar_M3"] - medidas.efeito_longo_prazo)
        desvio = np.sqrt(grupo["varbar_M3"])
        acima = erro > medidas.limiar_do_erro_de_longo_prazo
        n_no_grupo[cenario] = int(acima.sum())
        n_cobertos += int((erro[acima] <= medidas.quantil_do_intervalo * desvio[acima]).sum())
        phi_no_grupo[cenario], phi_no_cenario[cenario] = tabelas.mediana(grupo["phi_M3"][acima]), tabelas.mediana(grupo["phi_M3"])
        desvio_no_grupo[cenario], desvio_fora[cenario] = tabelas.mediana(desvio[acima]), tabelas.mediana(desvio[~acima])
    citados = ("DQ", "EN", "EQ")
    return [
        _registro("N1-39", "A1-034", "ctx:2621", "menor mediana de phi nas repetições com erro de tau_bar acima de 0,10 "
                  "(DQ, EN e EQ)", "0,91", _minimo(phi_no_grupo[c] for c in citados), 2, True),
        _registro("N1-40", "A1-034", "ctx:2621", "maior mediana de phi nas repetições com erro de tau_bar acima de 0,10 "
                  "(DQ, EN e EQ)", "0,94", _maximo(phi_no_grupo[c] for c in citados), 2, True),
        _registro("N1-41", "A1-034", "ctx:2622", "menor mediana de phi no conjunto das repetições (DQ, EN e EQ)", "0,68",
                  _minimo(phi_no_cenario[c] for c in citados), 2, True),
        _registro("N1-42", "A1-034", "ctx:2622", "maior mediana de phi no conjunto das repetições (DQ, EN e EQ)", "0,85",
                  _maximo(phi_no_cenario[c] for c in citados), 2, True),
        _registro("N1-43", "A1-034", "ctx:2622", "repetições do cenário DN com erro de tau_bar acima de 0,10", "10",
                  float(n_no_grupo["DN"]), 0, True),
        _registro("N1-44", "A1-034", "ctx:2622", "mediana de phi nessas repetições do cenário DN", "0,78",
                  phi_no_grupo["DN"], 2, True),
        _registro("N1-45", "A1-034", "ctx:2623", "menor mediana do desvio-padrão informado para tau_bar nas repetições "
                  "com erro acima de 0,10 (DQ, EN e EQ)", "0,04", _minimo(desvio_no_grupo[c] for c in citados), 2, True),
        _registro("N1-46", "A1-034", "ctx:2623", "maior mediana do desvio-padrão informado para tau_bar nas repetições "
                  "com erro acima de 0,10 (DQ, EN e EQ)", "0,06", _maximo(desvio_no_grupo[c] for c in citados), 2, True),
        _registro("N1-47", "A1-034", "ctx:2623", "menor mediana do desvio-padrão informado nas demais repetições (DQ, "
                  "EN e EQ)", "0,03", _minimo(desvio_fora[c] for c in citados), 2, True),
        _registro("N1-48", "A1-034", "ctx:2623", "maior mediana do desvio-padrão informado nas demais repetições (DQ, "
                  "EN e EQ)", "0,04", _maximo(desvio_fora[c] for c in citados), 2, True),
        _registro("N1-49", "A1-034", "ctx:2624", "intervalos de 95% que contêm tau_bar entre as repetições com erro "
                  "acima de 0,10 (seis cenários)", "5", float(n_cobertos), 0, True),
        _registro("N1-50", "A1-034", "ctx:2624", "repetições com erro de tau_bar acima de 0,10 (seis cenários)", "67",
                  float(sum(n_no_grupo.values())), 0, True)]


def numeros_do_phi_no_limite(monte_carlo, par):
    """Proporção de ajustes de M3 com phi no limite inferior da busca (ctx:2260, ctx:2631-2632).

    Critério (escolha; lacuna L1-M-001): phi estimado abaixo do limiar da configuração, nas primeiras
    repetições (as das versões dinâmicas) de cada cenário.
    """
    limiar, repeticoes = par.numeros_do_texto.limiar_phi_no_limite_inferior, par.repeticoes.repeticoes_dinamicas
    no_limite, total = {}, 0
    for cenario in tabelas.CENARIOS:
        phi = tabelas.do_cenario(monte_carlo, cenario, repeticoes)["phi_M3"]
        no_limite[cenario] = (int((phi < limiar).sum()), len(phi))
        total += len(phi)
    geral = 100 * sum(n for n, _ in no_limite.values()) / total if total else math.nan
    por_cenario = {c: 100 * n / tamanho if tamanho else math.nan for c, (n, tamanho) in no_limite.items()}
    return [
        _registro("N1-51", "A1-033", "ctx:2631", "ajustes de M3 (%) com phi no limite inferior da busca, nos seis "
                  "cenários (também em ctx:2260)", "9", geral, 0, True),
        _registro("N1-52", "A1-033", "ctx:2632", "ajustes de M3 (%) com phi no limite inferior no cenário DC", "21",
                  por_cenario["DC"], 0, True),
        _registro("N1-53", "A1-033", "ctx:2632", "ajustes de M3 (%) com phi no limite inferior no cenário EC", "24,5",
                  por_cenario["EC"], 1, True)]


def numeros_do_ee_na_novidade(monte_carlo, par):
    """Espaço de estados com tau constante no cenário EN (ctx:2633-2636).

    As três primeiras medidas são as que o programa antigo imprime (legado/parte1/sim_cap1.py:291-295); as
    duas últimas são aritmética sobre elas: quanto a média fica acima de tau_bar e o erro-padrão de Monte Carlo
    da cobertura.
    """
    repeticoes = par.repeticoes.repeticoes_ee_novidade
    resumo = tabelas.resumo_ee_na_novidade(monte_carlo, par.medidas, "EN", repeticoes)
    cobertura = resumo.cobertura_de_tau_bar
    acima = 100 * (resumo.media_da_estimativa / par.medidas.efeito_longo_prazo - 1)
    erro_padrao = (100 * erro_padrao_de_proporcao(cobertura / 100, repeticoes) if not math.isnan(cobertura) else math.nan)
    return [
        _registro("N1-54", "A1-031", "ctx:2634", "média do espaço de estados com tau constante no último dia, cenário "
                  "EN", "0,297", resumo.media_da_estimativa, 3, True, programa="PRG1-04"),
        _registro("N1-55", "A1-031", "ctx:2635", "média do efeito acumulada até o último dia, cenário EN", "0,300",
                  resumo.efeito_medio_acumulado, 3, True, programa="PRG1-04"),
        _registro("N1-56", "A1-031", "ctx:2636", "cobertura (%) de tau_bar pelo intervalo do espaço de estados com tau "
                  "constante, cenário EN", "54", cobertura, 0, True, programa="PRG1-04"),
        _registro("N1-57", "A1-031", "ctx:2635", "quanto essa média fica acima de tau_bar (%)", "19", acima, 0, True),
        _registro("N1-58", "A1-031", "ctx:2636", "erro-padrão de Monte Carlo dessa cobertura (pontos percentuais)", "5",
                  erro_padrao, 0, True)]


def numeros_do_texto(par, monte_carlo, descarte8, checagem, diario, comparavel):
    """Todos os registros, com o campo `confere`.

    comparavel: True quando os CSV são os do estudo completo (guardados ou simulação no perfil completo). Com
    False, os números que dependem da simulação ficam com confere = None (perfil rápido: não são os da
    dissertação e não se comparam com o texto); os determinísticos são sempre conferidos.
    """
    registros = (numeros_do_exemplo_do_filtro(par.exemplo_filtro) + numeros_da_meia_vida(par.numeros_do_texto)
                 + numeros_da_checagem(checagem, par.numeros_do_texto) + numeros_do_erro_de_monte_carlo(monte_carlo, par)
                 + numeros_da_sensibilidade(monte_carlo, descarte8, par)
                 + numeros_das_figuras(diario, monte_carlo, par.numeros_do_texto) + numeros_do_vies(monte_carlo, par)
                 + numeros_do_custo_do_efeito_variavel(monte_carlo, par) + numeros_do_longo_prazo(monte_carlo, par)
                 + numeros_do_phi_no_limite(monte_carlo, par) + numeros_do_ee_na_novidade(monte_carlo, par))
    return [replace(registro, confere=_confere(registro) if comparavel or not registro.depende_da_simulacao else None)
            for registro in registros]


def tabela_em_markdown(registros, origem):
    """Tabela dos números em Markdown: linha do texto, valor impresso, valor calculado e se confere."""
    linhas = ["# Números do texto corrido da Parte 1 (PRG1-08)", "",
              f"Gerado por `python -m abssm parte1 numeros`. Origem dos resultados: {origem}.",
              "`ctx:N` é `contexto/dissertacao_AnaOvidio.txt:N`. Regras: `igual`, o valor arredondado meio para cima "
              "às casas impressas é o impresso; `no_maximo`, o texto diz \"no máximo\"; `faixa_contem`, o texto diz "
              "\"cerca de\" e o impresso fica entre o menor e o maior valor calculados.", "",
              "| Id | Linha | O que é | Impresso | Calculado | Regra | Confere |", "|---|---|---|---|---|---|---|"]
    for r in registros:
        calculado = "n/d" if r.valor is None or math.isnan(r.valor) else f"{r.valor:.6g}".replace(".", ",")
        if r.valor_maximo is not None and not math.isnan(r.valor_maximo):
            calculado += f" a {r.valor_maximo:.6g}".replace(".", ",")
        confere = {True: "sim", False: "NÃO", None: "não comparado"}[r.confere]
        linhas.append(f"| {r.id} | {r.linha} | {r.descricao} | {r.impresso} | {calculado} | {r.regra} | {confere} |")
    return "\n".join(linhas) + "\n"
