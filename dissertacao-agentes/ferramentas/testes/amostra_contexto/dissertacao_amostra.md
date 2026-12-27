# Sumário

3 Dimensionamento do experimento 5 3.1 Poder, significância e efeito mínimo detectável . . . . 5 (3.1)

# Capítulo 3

# Dimensionamento do experimento

AMOSTRA PARA TESTE DAS FERRAMENTAS. Não é o texto da dissertação.

Figura 3.1: Procedimento de dimensionamento. Os passos 1 a 5 são descritos nas Seções 3.1 a 3.3.

Tabela 3.1: Entradas do dimensionamento

## 3.1 Poder, significância e efeito mínimo detectável

O efeito mínimo detectável é dado por

MDE = qαβ √V (n, T ), qαβ = z1−α/2 + z1−β . (3.1)

Proposição 3.1.1 (Variância do efeito constante). No modelo com efeito constante, V (n, T ) = 4σ2/(nT ). (3.2)

## 3.2 Problema de otimização e método de solu-

## ção

Tabela 3.2: Menor número de unidades por período que atinge poder de 0,80, por duração, e custo correspondente com cu = 1 e cd = 200.

T n∗(T ) n∗T J 7 1.010 7.070 8.470 14 506 7.084 9.884

Figura 3.2: Fator 1/f 2

min que multiplica a amostra quando a análise usa um grafo candidato.

## 3.3 Estudo de simulação

Cada amostra simulada tem R = 10.000 réplicas. A simulação foi programada em Python 3.13 com NumPy 2.5. Os programas parte3_dimensiona.py e parte3_figuras.py e as sementes dos geradores acompanham a dissertação.

Figura 3.3: Taxas de rejeição simuladas, com intervalo de 95% de Monte Carlo, no desenho das fórmulas e no desenho aceito.

# Referências

[1] Autor. Título. Periódico, 2020. Ver a equação (9.9)

# Apêndice B

# Demonstrações do Capítulo 3

## B.1 Contraste e média do período

Dt = ¯Y1,t − ¯Y0,t (B.1)
