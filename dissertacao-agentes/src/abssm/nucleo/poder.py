"""Quantis, poder do teste z bilateral e efeito mínimo detectável (Seção 3.1).

Migrado de legado/parte3/parte3_dimensiona.py (funções q_ab e poder_z).
"""
import numpy as np
from scipy.stats import norm


def soma_quantis(alfa, poder):
    """Soma dos quantis q = z_{1-alfa/2} + z_{poder}. Implementa a equação (3.4).

    Migrada de q_ab (legado/parte3/parte3_dimensiona.py:27-29).
    """
    return norm.ppf(1 - alfa / 2) + norm.ppf(poder)


def poder_teste_z(efeito_padronizado, alfa, valor_critico=None):
    """Poder do teste z bilateral. Implementa a equação (3.3).

    efeito_padronizado: efeito dividido pelo erro-padrão (theta).
    valor_critico: se omitido, usa o quantil normal z_{1-alfa/2} (equação (3.2)); na Subseção 3.3.1 é o valor
    crítico c calibrado.
    Migrada de poder_z (legado/parte3/parte3_dimensiona.py:32-38).
    """
    if valor_critico is None:
        valor_critico = norm.ppf(1 - alfa / 2)
    return norm.cdf(efeito_padronizado - valor_critico) + norm.cdf(-efeito_padronizado - valor_critico)


def efeito_minimo_detectavel(variancia, alfa, poder):
    """Efeito mínimo detectável q * sqrt(V). Implementa a Definição 3.1.1 pela equação (3.4)."""
    return soma_quantis(alfa, poder) * np.sqrt(variancia)


def termo_desprezado(alfa, poder):
    """Segundo termo da equação (3.3) em theta = q: Phi(-q - z_{1-alfa/2}) (texto após a equação (3.4))."""
    return norm.cdf(-soma_quantis(alfa, poder) - norm.ppf(1 - alfa / 2))
