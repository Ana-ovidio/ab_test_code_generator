"""Criação e derivação das sementes. Toda aleatoriedade vem de numpy.random.Generator com semente registrada."""
import numpy as np


def sequencias_filhas(semente_raiz, quantidade):
    """Sequências filhas de SeedSequence(semente_raiz), na ordem de criação.

    Equivale a chamar `quantidade` vezes raiz.spawn(1)[0], como faz o código antigo a cada cenário
    (legado/parte3/parte3_simulacao.py:215; parte3_restricoes.py:291, 298, 303): a filha i tem sempre a
    chave de derivação (i,), qualquer que seja o número de filhas criadas de uma vez. Criar todas no início
    permite pular cenários já calculados sem deslocar as sementes dos seguintes.
    """
    return np.random.SeedSequence(semente_raiz).spawn(quantidade)


def sementes_das_replicas(sequencia, n_replicas):
    """Uma semente inteira por réplica, tirada da sequência (generate_state), como no código antigo."""
    return [int(s) for s in sequencia.generate_state(n_replicas)]


def gerador(semente):
    """Gerador de números aleatórios a partir de uma semente (inteiro ou SeedSequence)."""
    return np.random.default_rng(semente)
