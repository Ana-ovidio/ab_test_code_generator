"""Resumos dos arquivos de resultados citados no texto corrido da Seção 3.6 (PRG3-07, inferido do texto).

Lê parte3_simulacao.json, parte3_restricoes.json e parte3_previsto.json (já carregados) e calcula as faixas,
médias, contagens e taxas condicionais que o texto relata. Só os resultados do perfil completo podem ser
comparados com o texto; no perfil rápido os mesmos resumos são calculados para testar o encadeamento.
As contas que o texto não explicita estão em docs/escolhas_de_implementacao.md (PRG3-07).
"""
import logging

from abssm.parte3.comparacao import LINHAS_DA_TABELA, custo_e_duracao_final

_registro = logging.getLogger(__name__)

TEXTO = "contexto/dissertacao_AnaOvidio.md"
CENARIOS_EMV = {"sem_novidade": ("var_flut_H0_emv", "var_flut_H1_emv"),
                "com_novidade": ("var_novid_H0_emv", "var_novid_H1_emv")}


def _faixa(valores):
    """Mínimo, máximo e média de uma lista; None se a lista é vazia (registrado no log por quem chama)."""
    valores = list(valores)
    if not valores:
        return None
    return dict(minimo=min(valores), maximo=max(valores), media=sum(valores) / len(valores), quantidade=len(valores))


def resumo_da_fronteira(fronteira, quantil, alfa):
    """Resumos de uma fronteira de parte3_restricoes.json (contexto/dissertacao_AnaOvidio.md:4928).

    Sobre as durações com ponto de partida (viáveis pelas fórmulas): erro tipo I e poder iniciais com 1,96 e
    quantos intervalos de 95% do erro tipo I ficam acima de alfa. Sobre os desenhos aceitos: acréscimo de n em
    relação a n(0), total de unidades, valor crítico, limites da equação (3.17), número de verificações e o
    desenho de menor custo.
    """
    com_partida = [r for r in fronteira if "erro_inicial" in r]
    aceitos = [r for r in fronteira if r.get("aceito")]
    acrescimos = {str(r["T"]): r["n"] / r["inicial"][0] - 1.0 for r in aceitos}
    menor_custo = min(aceitos, key=custo_e_duracao_final) if aceitos else None
    return dict(
        duracoes_com_partida=[r["T"] for r in com_partida],
        duracoes_aceitas=[r["T"] for r in aceitos],
        erro_inicial=_faixa(r["erro_inicial"][0] for r in com_partida),
        poder_inicial=_faixa(r["poder_inicial"][0] for r in com_partida if r.get("poder_inicial")),
        erros_iniciais_com_intervalo_acima_de_alfa=[r["T"] for r in com_partida
                                                    if r["erro_inicial"][0] - quantil * r["erro_inicial"][1] > alfa],
        acrescimo_de_n_por_duracao=acrescimos,
        acrescimo_de_n=_faixa(acrescimos.values()),
        total_de_unidades=_faixa(r["n"] * r["T_final"] for r in aceitos),
        valor_critico=_faixa(r["c"] for r in aceitos),
        limite_superior_do_erro=_faixa(r["erro_ls"] for r in aceitos),
        limite_inferior_do_poder=_faixa(r["poder_li"] for r in aceitos),
        verificacoes_por_duracao={str(r["T"]): len(r["passos"]) for r in fronteira if r.get("passos")},
        menor_custo=None if menor_custo is None else dict(T=menor_custo["T_final"], n=menor_custo["n"],
                                                          custo=menor_custo["custo"]),
        custo_por_duracao={str(r["T"]): r["custo"] for r in aceitos})


def resumo_das_fronteiras(restricoes, quantil, alfa):
    """Resumos das duas fronteiras e dos pontos reunidos (os "14 intervalos" do texto, linha 4928)."""
    por_fronteira = {nome: resumo_da_fronteira(restricoes["fronteira"].get(nome, []), quantil, alfa)
                     for nome in ("constante", "variavel")}
    todos = [r for nome in ("constante", "variavel") for r in restricoes["fronteira"].get(nome, [])]
    com_partida = [r for r in todos if "erro_inicial" in r]
    aceitos = [r for r in todos if r.get("aceito")]
    reunidas = dict(
        pontos_de_partida=len(com_partida),
        erro_inicial=_faixa(r["erro_inicial"][0] for r in com_partida),
        poder_inicial=_faixa(r["poder_inicial"][0] for r in com_partida if r.get("poder_inicial")),
        intervalos_do_erro_acima_de_alfa=sum(r["erro_inicial"][0] - quantil * r["erro_inicial"][1] > alfa
                                             for r in com_partida),
        valor_critico=_faixa(r["c"] for r in aceitos),
        limite_superior_do_erro=_faixa(r["erro_ls"] for r in aceitos),
        limite_inferior_do_poder=_faixa(r["poder_li"] for r in aceitos),
        aceitos_na_primeira_verificacao=sum(len(r["passos"]) == 1 for r in aceitos),
        desenhos_aceitos=len(aceitos))
    return dict(por_fronteira=por_fronteira, reunidas=reunidas)


def diagnosticos_da_emv(cenario):
    """Diagnósticos da máxima verossimilhança em um cenário com hiperparâmetros estimados (linha 4982).

    Taxa de rejeição dentro das réplicas com sigma_xi estimado abaixo do limiar: taxa conjunta dividida pela
    fração dessas réplicas. Fora delas: (taxa total - taxa conjunta) / (1 - fração). O código antigo grava
    só a conjunta e as marginais (legado/parte3/parte3_simulacao.py:128-129).
    """
    fracao_nula = cenario["emv_sigxi_nulo"]["taxa"]
    conjunta = cenario["m3_var_emv_e_sigxi_nulo"]["taxa"]
    total = cenario["m3_var_emv"]["taxa"]
    dentro = conjunta / fracao_nula if fracao_nula > 0 else None
    fora = (total - conjunta) / (1 - fracao_nula) if fracao_nula < 1 else None
    if dentro is None or fora is None:
        _registro.warning("taxa condicional indefinida: fração de sigma_xi nulo igual a %s", fracao_nula)
    return dict(replicas=cenario["m3_var_emv"]["reps"], convergencia=cenario["emv_convergiu"]["taxa"],
                fracao_sigma_xi_nulo=fracao_nula, taxa_de_rejeicao=total, taxa_conjunta=conjunta,
                taxa_dentro_de_sigma_xi_nulo=dentro,
                taxa_fora_de_sigma_xi_nulo=fora, media_de_phi=cenario["est_phi"]["media"])


def _reune(a, b):
    """Diagnósticos de dois cenários reunidos, ponderados pelo número de réplicas."""
    reps = a["replicas"] + b["replicas"]

    def media(chave):
        return (a[chave] * a["replicas"] + b[chave] * b["replicas"]) / reps

    fracao, total, conjunta = media("fracao_sigma_xi_nulo"), media("taxa_de_rejeicao"), media("taxa_conjunta")
    return dict(replicas=reps, convergencia=media("convergencia"), fracao_sigma_xi_nulo=fracao,
                taxa_de_rejeicao=total, taxa_conjunta=conjunta,
                taxa_dentro_de_sigma_xi_nulo=conjunta / fracao if fracao > 0 else None,
                taxa_fora_de_sigma_xi_nulo=(total - conjunta) / (1 - fracao) if fracao < 1 else None,
                media_de_phi=media("media_de_phi"))


def resumo_da_emv(simulacao):
    """Diagnósticos nos quatro cenários com hiperparâmetros estimados e nas três variantes (lacuna L3-M-008).

    O texto (linha 4982) não diz se os números vêm das réplicas sem efeito, com efeito ou das duas. Ficam
    gravadas as três variantes ("sem_efeito", "com_efeito", "reunidas") de cada caso (sem e com novidade).
    Escolha E3-07-02 (docs/escolhas_de_implementacao.md), proposta no inventário (PRG3-07, item 2): a variante
    indicada como principal, para a comparação com o texto, é a das réplicas sem efeito (o trecho trata do erro
    tipo I), e a convergência é resumida pelo mínimo e pelo máximo dos quatro cenários (sem e com novidade, sem
    e com efeito). A indicação é escolha do repositório, não afirmação do texto: a lacuna L3-M-008 segue
    aberta e o campo "criterio_da_variante_principal" do resultado diz isso a quem lê o arquivo.
    """
    cenarios = simulacao["cenarios"]
    variantes = {}
    for rotulo, (sem_efeito, com_efeito) in CENARIOS_EMV.items():
        d_sem, d_com = diagnosticos_da_emv(cenarios[sem_efeito]), diagnosticos_da_emv(cenarios[com_efeito])
        variantes[rotulo] = dict(sem_efeito=d_sem, com_efeito=d_com, reunidas=_reune(d_sem, d_com))
    convergencias = [variantes[r][v]["convergencia"] for r in variantes for v in ("sem_efeito", "com_efeito")]
    return dict(variantes=variantes, variante_principal="sem_efeito",
                criterio_da_variante_principal=(
                    "escolha de implementação E3-07-02, não informação do texto: frações de sigma_xi nulo, taxas "
                    "condicionais e médias de phi nas réplicas sem efeito; convergência pelo mínimo e pelo máximo "
                    "dos quatro cenários (sem e com novidade, sem e com efeito); lacuna L3-M-008 em aberto"),
                convergencia=dict(minimo=min(convergencias), maximo=max(convergencias)))


def poderes_planejados_no_intervalo(simulacao, previsto, quantil):
    """Quantos poderes planejados da Tabela 3.6 pertencem ao intervalo de 95% da taxa simulada (linha 4982).

    Linhas da Tabela 3.6 com previsão, sem as de hiperparâmetros estimados (as "doze ... com
    hiperparâmetros conhecidos"); pertence se |planejado - taxa| <= quantil * erro-padrão (critério da linha
    4892, com o multiplicador de configs/parte3.toml).
    """
    cenarios, linhas = simulacao["cenarios"], []
    for linha in LINHAS_DA_TABELA:
        if linha.previsao is None or linha.hiperparametros_estimados:
            continue
        cenario, chave = linha.com_efeito
        taxa = cenarios[cenario][chave]
        planejado = previsto[linha.previsao]
        linhas.append(dict(cenario=cenario, analise=chave, planejado=planejado, taxa=taxa["taxa"], ep=taxa["ep"],
                           pertence=abs(planejado - taxa["taxa"]) <= quantil * taxa["ep"]))
    return dict(linhas=linhas, total=len(linhas), no_intervalo=sum(l["pertence"] for l in linhas),
                fora_do_intervalo=[f"{l['cenario']}/{l['analise']}" for l in linhas if not l["pertence"]])


def impressos_no_texto():
    """Valores impressos no texto para cada resumo, com a linha (comparação só com o perfil completo)."""
    return {
        f"{TEXTO}:4928": dict(
            valor_critico_calibrado="entre 2,03 e 2,11",
            acrescimo_de_n_efeito_constante="entre 11% e 16%", total_de_unidades_efeito_constante="entre 7.840 e 8.288",
            menor_custo_efeito_constante="T = 7, n = 1.120",
            acrescimo_de_n_efeito_variavel="20% a 27% entre 28 e 56 períodos; 61% em T = 21",
            menor_custo_efeito_variavel="T = 42, n = 364, J = 23.688; diferença de 28 para T = 49",
            limite_superior_do_erro="entre 0,039 e 0,048", limite_inferior_do_poder="entre 0,812 e 0,824",
            erro_inicial="entre 0,047 e 0,055, média 0,052", poder_inicial="entre 0,797 e 0,808",
            intervalos_do_erro_acima_de_alfa="três dos 14", valor_critico_medio="2,07",
            verificacoes="todos aceitos na primeira verificação",
            custo_hiperparametros_estimados="J = 39.200 (T = 56, n = 500), diante de 23.968"),
        f"{TEXTO}:4982": dict(
            convergencia="98,6% a 99,5%", fracao_sigma_xi_nulo="36% sem novidade e 43% com novidade",
            taxa_dentro_de_sigma_xi_nulo="0,28 e 0,31", taxa_fora_de_sigma_xi_nulo="0,09 e 0,11",
            media_de_phi="0,35 sem novidade e 0,56 com novidade",
            estimativa_media_global_candidato_fino="0,144", poderes_planejados="dez de doze no intervalo")}


def resumos(simulacao, restricoes, previsto, parametros):
    """Todos os resumos do texto corrido da Seção 3.6, com os valores impressos ao lado."""
    quantil, alfa = parametros.teste.quantil_dos_limites, parametros.teste.alfa
    bloco_fino = parametros.grafo.bloco_fino
    emv_aceito = {nome: dict(aceito=registro.get("aceito", False), n=registro.get("n"), T=registro.get("T_final"),
                             c=registro.get("c"), custo=registro.get("custo"), verificacoes=len(registro.get("passos", [])),
                             motivo=registro.get("motivo"))
                  for nome, registro in restricoes["cenarios"].items()}
    return dict(
        comparavel_com_o_texto=parametros.perfil == "completo",
        fronteiras=resumo_das_fronteiras(restricoes, quantil, alfa),
        cenarios_das_restricoes=emv_aceito,
        maxima_verossimilhanca=resumo_da_emv(simulacao),
        estimativa_media_global_candidato_fino=simulacao["cenarios"]["grafo_H1"][f"est_global_m{bloco_fino}"],
        poderes_planejados=poderes_planejados_no_intervalo(simulacao, previsto, quantil),
        impressos_no_texto=impressos_no_texto())
