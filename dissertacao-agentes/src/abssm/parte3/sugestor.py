"""Sugestor de linha de comando: n* e T* para um efeito mínimo detectável (Capítulo 3).

Migrado de main (legado/parte3/parte3_dimensiona.py:174-215). A tabela impressa é a mesma.
"""
from abssm.parte3.dimensiona import ModeloPlanejado, dimensiona, fator_de_pior_caso


def sugere(delta, desvio_erro, alfa, poder, efeito, phi, desvio_choque_efeito, desvios_base, regioes, alvo,
           kappa_min, rho_max, semanas_max, n_min, n_max, custo_periodo, fracao_tratada, periodo_sazonal,
           variancia_inicial, n_min_sem_regioes, passo_sem_regioes):
    """Resolve o problema (3.15) na grade de semanas inteiras e devolve (linhas, ótimo).

    Com regiões, a busca em n parte de duas unidades por região (se n_min não é informado), em passos de uma
    unidade por região (parte3_dimensiona.py:194-195); sem regiões, valem n_min_sem_regioes e
    passo_sem_regioes (os valores de configs/parte3.toml, 20 e 2 no código antigo).
    O custo por unidade é 1, como no código antigo.
    """
    if alvo == "global" and regioes is None:
        raise ValueError("o alvo 'global' exige o número de regiões por período (--regioes)")
    passo = regioes if regioes else passo_sem_regioes
    if n_min is None:
        n_min = 2 * regioes if regioes else n_min_sem_regioes
    modelo = ModeloPlanejado(
        desvio_erro=desvio_erro, desvios_base=tuple(desvios_base), periodo_sazonal=periodo_sazonal,
        variancia_inicial=variancia_inicial, fracao_tratada=fracao_tratada, efeito=efeito,
        phi=phi if efeito == "variavel" else 0.0,
        desvio_choque_efeito=desvio_choque_efeito if efeito == "variavel" else 0.0, alvo=alvo, regioes=regioes)
    duracoes = [periodo_sazonal * semana for semana in range(1, semanas_max + 1)]
    return dimensiona(delta, duracoes, n_min, n_max, alfa, poder, passo, custo_unidade=1.0,
                      custo_periodo=custo_periodo, fator_pior_caso=fator_de_pior_caso(rho_max, kappa_min),
                      modelo=modelo)


def texto_da_sugestao(linhas, otimo):
    """Tabela e frase final, no formato do código antigo (parte3_dimensiona.py:204-215)."""
    saida = [f"{'T':>4} {'n*':>7} {'total':>9} {'custo':>10} {'poder':>7} {'MDE':>8}"]
    for linha in linhas:
        if linha.viavel:
            saida.append(f"{linha.n_periodos:4d} {linha.n:7d} {linha.total:9d} {linha.custo:10.0f} "
                         f"{linha.poder:7.3f} {linha.mde:8.4f}")
        else:
            saida.append(f"{linha.n_periodos:4d} {'inviável':>7}")
    if otimo:
        saida.append(f"\nSugestão: n* = {otimo.n} unidades por período durante T* = {otimo.n_periodos} "
                     f"períodos (total {otimo.total}), poder planejado {otimo.poder:.3f}.")
    else:
        saida.append("\nNenhuma duração da grade atinge o poder: aumente T, n_max ou o MDE.")
    return "\n".join(saida)
