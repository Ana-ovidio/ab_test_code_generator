# Especificação da Parte 1 — Testes A/B sem interferência (Capítulo 2 e Apêndice A)

Rodada 0, modo ESPECIFICAR. Abreviações de origem: `ctx:N` é `contexto/dissertacao_AnaOvidio.txt:N`; `sim:N`,
`kf:N`, `ek:N`, `en:N`, `fig:N`, `tab:N`, `gt:N` e `lm:N` são, em `legado/parte1/`, `sim_cap1.py`, `kf.c`,
`exemplo_kalman.py`, `exemplos_numericos.py`, `figuras_cap1.py`, `tabelas_cap1.py`, `gerar_tudo.py` e
`README.md`. Foram lidos inteiros: o Capítulo 2 (ctx:1109-2663), o Apêndice A (ctx:6051-6256) e todos os
programas de `legado/parte1/`. Dos quatro CSV foram lidos os cabeçalhos e recalculadas as medidas.

"Recalculado" indica número obtido nesta rodada, sem alterar `legado/`: as funções de `en` e `ek` foram
importadas e executadas; os CSV foram lidos com NumPy; três repetições de `sim` foram refeitas a partir de uma
cópia fora do repositório.

Numeração: no texto atual a parte1 é o Capítulo 2. Os programas antigos, o `README.md` e a base `kb/` ainda usam
a numeração anterior (Capítulo 1, Seção 1.5). Esta especificação usa só a numeração do texto atual.

## 1. Objetivo da parte

O capítulo apresenta, em ordem crescente de generalidade, os modelos que separam o efeito do tratamento da
tendência, da sazonalidade e do acaso do sorteio em um teste A/B sem interferência: diferença de médias,
regressão com tendência e sazonalidade determinísticas, espaço de estados com filtro de Kalman e efeito
variável no tempo (ctx:1141-1152). Um estudo de simulação com seis cenários compara os modelos pelo erro e pela
confiabilidade da variância que informam (ctx:2302-2313). O código reproduz os três exemplos numéricos
(Seções 2.1.5, 2.2.3 e 2.3.5), as Figuras 2.2 a 2.9, as Tabelas 2.2, 2.3 e 2.6 a 2.8 e os números do texto
corrido que vêm de cálculo. Há código antigo para tudo, salvo para parte dos números do texto corrido (PRG1-08).

## 2. Modelo e hipóteses, na ordem do texto

Notação de implementação: `n_periodos` para o número de períodos e `transicao` para a matriz **T** (o texto
distingue pelo negrito, ctx:1722; `sim:122` e `kf:5` usam `T` para a matriz). `variancia_inicial` para o κ da
inicialização difusa (ctx:1829, ctx:2363), para não colidir com o κ das Partes 2 e 3 (`kb/02_notacao.md`,
conflito 4, confirmado). λ, neste capítulo, é a inclinação do efeito na especificação linear (ctx:2076-2080);
nenhum programa a usa (conflito 2 de `kb/02_notacao.md`, confirmado no texto).

| Eq. | Origem | O que define, em termos de implementação | Hipóteses |
|---|---|---|---|
| (2.2), (2.5) | ctx:1203, ctx:1247 | efeito = média do tratamento menos média do controle, com as unidades de todos os períodos | aleatorização; sem interferência (ctx:1204) |
| (2.8)-(2.10) | ctx:1298-1308 | variância = `sigma2 (1/n0 + 1/n1)`; `sigma2` estimada por SQR/(n − 2) (ctx:1369-1373) | erro de média nula, variância constante, não correlacionado (ctx:1289) |
| (2.11) | ctx:1419 | regressão com intercepto, `W`, tendência linear e K − 1 indicadoras sazonais | idem, condicional ao calendário |
| (2.12)-(2.15) | ctx:1444-1454 | `Z = [1 t S]`; `M_Z = I − Z(Z'Z)^{-1}Z'`; efeito = `W'M_Z Y / W'M_Z W`; variância = `sigma2 / W'M_Z W` | posto completo |
| (2.16) | ctx:1463 | a mesma variância escrita com o R² de `W` sobre `Z`: `sigma2 / [(n1 n0/n)(1 − R²)]` (Apêndice A.4, ctx:6137-6140) | `W` binário |
| (2.17) | ctx:1554 | métrica por unidade: nível + sazonal + efeito·`W`·I{t ≥ t0} + erro | erro normal independente, variância `sigma2_eps` |
| (2.18), (2.19) | ctx:1560-1561 | tendência linear local: `mu_{t+1} = mu_t + nu_t + eta_t`; `nu_{t+1} = nu_t + zeta_t` | choques normais independentes |
| (2.20) | ctx:1580 | sazonal de período `s`: `gama_{t+1} = −soma_{j=0}^{s−2} gama_{t−j} + omega_t`; estado sazonal com `s − 1` componentes (ctx:1584) | — |
| (2.21) | ctx:1604 | estado `[mu, nu, gama_t, …, gama_{t−s+2}]`, dimensão `s + 1`; com o efeito constante na última posição, dimensão `s + 2`, sem choque (ctx:1622-1624) | — |
| (2.22) | ctx:1625 | vetor de observação da unidade: 1 no nível, 1 no sazonal corrente, `W`·I{t ≥ t0} no efeito | — |
| (2.23)-(2.25) | ctx:1644-1672 | forma agregada: duas observações por período (médias do controle e do tratamento); `C_t` com linhas `[1 0 1 0 … 0 0]` e `[1 0 1 0 … 0 I{t ≥ t0}]`; `H_t = diag(sigma2_eps/n0t, sigma2_eps/n1t)`; na prática `H_t` fixada pelas variâncias amostrais de cada grupo (ctx:1677-1679) | cada unidade observada uma vez (ctx:1679-1681) |
| (2.26) | ctx:1689 | predição: `a = T a`; `P = T P T' + R Q R'` | matrizes conhecidas |
| (2.27) | ctx:1702 | correção: `v = Y − C a`; `F = C P C' + H`; `K = P C' F^{-1}`; `a += K v`; `P = (I − K C) P` | — |
| (2.28) | ctx:1748 | log-verossimilhança: `−½ soma [2 log(2π) + log det F_t + v_t' F_t^{-1} v_t]`, sem os termos dos primeiros períodos sob inicialização difusa (ctx:1753-1758) | normalidade |
| (2.29), (2.30) | ctx:1783, ctx:1804 | exemplo reduzido: estado `(mu, tau)`, transição identidade, choque só no nível, `C = [[1,0],[1,1]]`, `H` constante | sem inclinação, sem sazonal, `t0 = 1` |
| (2.31), (2.32) | ctx:1832, ctx:1844 | limite difuso do período 1: `K1 = C^{-1}`; `a = C^{-1} Y1`; `P = C^{-1} H C^{-T}` | `C` invertível |
| (2.33) | ctx:1885 | efeito filtrado = média dos contrastes `D_1 … D_t`; `P_tautau = 0,10/t`; linha do ganho `(−1/t; 1/t)` | efeito constante, `H` constante, sem período anterior, inicialização difusa (ctx:1897-1899) |
| (2.34) | ctx:1969 | efeito como passeio aleatório; nenhum programa o estima | — |
| (2.35)-(2.39) | ctx:1978-2001 | reversão à média: `tau_{t+1} = tau_bar + phi (tau_t − tau_bar) + xi_t`; desvio `d_{t+1} = phi d_t + xi_t`; esperança `tau_bar + phi^k d_{t0}` | 0 < phi < 1 |
| (2.40) | ctx:2004 | meia-vida `h = ln(1/2)/ln(phi)` | — |
| (2.43), (2.44) | ctx:2034-2042 | efeito por período: contraste do período, variância `sigma2 (1/n0t + 1/n1t)` | — |
| (2.45) | ctx:2061 | decaimento determinístico: colunas `W` (coeficiente `tau_bar`) e `W phi^Delta` (coeficiente `d_{t0}`), `Delta = t − t0`, mais as colunas de (2.11); `phi` por mínimos quadrados perfilados em grade (ctx:2084-2086) | variância condicional a `phi` (ctx:2086) |
| (2.46) | ctx:2066-2070 | variância de `tau_bar` em função do R² com a coluna do decaimento; nenhum programa a calcula nessa forma (a simulação usa o elemento de `sigma2 (X'X)^{-1}`) | — |
| (2.48)-(2.50) | ctx:2091-2119 | espaço de estados com efeito como passeio aleatório; nenhum programa o estima | — |
| (2.52) | ctx:2138-2151 | bloco do efeito com reversão à média: estados `tau_t` e `tau_bar`; transição `[[phi, 1 − phi],[0, 1]]`; choque só em `tau_t`; coluna de `tau_bar` em `C_t` nula; estado de dimensão `s + 3`; `tau_bar` com inicialização difusa | `phi` é hiperparâmetro |
| (2.53)-(2.60) | ctx:2173-2280 | modelo de nível local para o contraste, limites assintóticos, suavizador e efeito médio no período; nenhum programa os calcula | — |
| (2.61) | ctx:2320 | gerador da simulação: `Y = mu_t + gama_t + tau_t W + erro`, desvio do erro 1,5 | Seção 2.5.2 |
| (A.10)-(A.12) | ctx:6142-6210 | contas do período 2 do exemplo: `P_{2|1}`, `F_2^{-1} = (10/3)[[2,−1],[−1,2]]`, `K_2 = [[2/3, 1/6],[−1/2, 1/2]]`, `P_{2|2} = [[1/30, −1/40],[−1/40, 1/20]]` | — |

Parametrização da máxima verossimilhança (ctx:2234-2239, ctx:2359-2363): otimiza-se nos desvios-padrão, com
limite inferior zero, e em `logit(phi)`; `sigma2_eps` não é estimada, porque `H_t` é fixada pelas variâncias
amostrais.

## 3. Programas

### PRG1-01 `exemplos_numericos` (código disponível: `en`)

Entradas: nenhuma (constantes no programa). Saídas: valores impressos; o código novo os grava em arquivo.

1. Exemplo motivador (`en:11-17`): `1,5·raiz(1/200 + 1/200)` (ctx:1125-1127); sábado menos terça e tendência
   em 29 dias (ctx:1130-1131); média de `0,25 + 0,30·0,8^k` para `k = 0..6` e `k = 0..29` (ctx:1136-1137).
2. Exemplo 2.1.5 (`en:20-32`): `W = (0,0,0,0,1,1,1,1)`, `y = 2 + 0,25 W + erro` com os oito erros de ctx:1333-1340;
   médias, efeito, variância teórica com `sigma2 = 1`, SQR, `sigma2` estimada com 6 graus de liberdade,
   variância e erro-padrão estimados (ctx:1341-1391).
3. Exemplo 2.2.3 (`en:35-53`): `W = (0,1,1,0,0,1,1,0)` (ctx:1490), `t = S = 1..8` (ctx:1491),
   `y = 2 + 0,25 W + 0,8 t + 0,9 sen(2πS/12) + 0,4 cos(2πS/12) + erro`, arredondado a duas casas (`en:40`);
   `Z = [1, t, sen, cos]`; resíduos de `W` e de `y` por `M_Z` (`en:44-46`); efeito (2.14); R² de `W` como
   `1 − W'M_Z W/2` (`en:51`); variância teórica (2.15); `sigma2` estimada com 3 graus de liberdade e variância
   estimada (`en:48`, `en:52-53`; ctx:1506-1522).

### PRG1-02 `exemplo_kalman` (código disponível: `ek`)

Entradas: semente 53 e as constantes de `ek:28-35`. Saídas: Tabelas 2.2 e 2.3 (impressas), Figuras 2.2 e 2.3.

1. Dados (`ek:58-64`): gerador `default_rng(53)`; nível `10 + soma acumulada` de 5 normais de variância 0,10,
   com o primeiro período sem choque; depois uma matriz 6×2 de erros de variância 0,05; médias do controle e do
   tratamento (nível + 0,25) arredondadas a duas casas; nível arredondado a duas casas (ctx:1809-1816).
2. Filtro do modelo (2.30) (`ek:70-102`): no período 1, limite difuso exato (2.31)-(2.32) (`ek:85-89`); nos
   demais, predição (2.26) (`ek:94`) e correção (2.27) com `P = (I − KC)P` (`ek:95-99`). Guarda, por período,
   estado e covariância preditos e filtrados, inovação, `F` e ganho.
3. Conferência do período 2 em frações exatas (`ek:130-148`), que reproduz (A.10)-(A.12), e asserções de (2.33)
   (`ek:312-315`).
4. Ganho do período 1 com variância inicial `1e4` (`ek:290-293`; ctx:1833) e intervalo de 95% do último período
   (`ek:318-319`; ctx:1887).
5. Duas demonstrações só impressas, que o texto comenta em palavras (ctx:1900-1904): tamanhos de grupo variando
   (semente 7, `ek:322-330`) e dois períodos anteriores ao teste (`ek:332-338`).
6. Figura 2.2 (`fig_series`, `ek:173-208`): médias observadas (pontos), níveis filtrados do controle e do
   tratamento (linhas), níveis verdadeiros (tracejado), anotação do efeito filtrado do período 6 (ctx:1882-1884).
7. Figura 2.3 (`fig_tau_variancias`, `ek:211-271`): (a) efeito filtrado com faixa de 1,96 desvios, contrastes e
   efeito verdadeiro; (b) variâncias do nível e do efeito após a predição (marcadores vazios, a partir do período
   2) e após a correção (cheios) (ctx:1943-1946).

### PRG1-03 `filtro_kalman_duas_series` (código disponível: `kf`)

Entradas: número de períodos, dimensão do estado, médias (períodos × 2), variâncias das médias (períodos × 2,
diagonal de `H_t`), transição, covariância dos choques já na dimensão do estado, matriz de observação 2 × m,
variância inicial, número de períodos fora da verossimilhança. Saídas: log-verossimilhança, estado e covariância
filtrados do último período.

1. Estado inicial nulo e covariância inicial `variancia_inicial · I` em todos os estados (`kf:7-8`; ctx:1829,
   ctx:2363).
2. Para cada período depois do primeiro, predição (2.26) (`kf:10-15`).
3. Inovação e `F` 2×2 (`kf:16-19`); se `det F ≤ 0`, devolve −infinito (`kf:20-21`); inversa de `F` em forma
   fechada (`kf:22`); ganho e estado corrigido (`kf:23-24`).
4. Covariância corrigida na forma de Joseph, `(I − KC) P (I − KC)' + K H K'` (`kf:25-28`). Ver divergência D1.
5. Termo de (2.28) somado só se o índice do período, contado de zero, for maior ou igual ao descarte (`kf:29`).

### PRG1-04 `simulacao_seis_cenarios` (código disponível: `sim`)

Entradas: constantes de `sim:17-28`. Saídas: `estimativas_diarias_cap1.csv`, `monte_carlo_cap1.csv`,
`checagem_inicios_cap1.csv`, `monte_carlo_descarte8_cap1.csv` (ctx:2391).

Gerador (`simular`, `sim:43-64`; ctx:2316-2331):

1. `default_rng(semente)`.
2. Linha de base: determinística, `10 + 0,03 (t − 1)` (`sim:47`); estocástica, tendência linear local com
   `mu_1 = 10`, `nu_1 = 0,03` e, para cada dia seguinte, primeiro o choque da inclinação (desvio 0,01), depois o
   do nível (desvio 0,30), com `mu_k = mu_{k−1} + nu_{k−1} + choque` (`sim:49-53`).
3. Efeito (`efeito`, `sim:31-40`): constante 0,25; queda linear `0,25 + 0,30 max(0, 1 − (t − 1)/14)`; novidade
   `0,25 + d`, `d_1 = 0,30`, `d_k = 0,8 d_{k−1} + N(0; 0,02)`.
4. Sazonal: perfil semanal de ctx:2321, dia 1 segunda-feira (`sim:55`).
5. Para cada dia: número de unidades Poisson de média 400, vezes 1,3 de sexta a domingo (`sim:58`); `W`
   Bernoulli(0,5) (`sim:59`); `y` por (2.61) (`sim:60`); por grupo guarda-se o número de unidades, a média e a
   soma de quadrados em torno da média (`sim:61-63`). O programa antigo não devolve as unidades.

Estimadores, todos sobre as estatísticas dos dias 1 a `d`:

6. Linear simples (`sim:80-84`): (2.5) e (2.10), `sigma2 = SQR/(N − 2)`.
7. Regressão comum (`_mqo`, `sim:67-77`): mínimos quadrados nas médias por célula de dia e grupo, ponderados
   por `n`, com colunas `[colunas de W, 1, dia, 6 indicadoras de dia da semana]` (`sim:72`); solução pela
   pseudo-inversa de `X' N X` (`sim:74-75`), que é a de norma mínima quando falta posto (ctx:2381-2383); SQR =
   parcela entre células + soma de quadrados dentro das células (`sim:76`); graus de liberdade = total de
   unidades menos o posto (`sim:77`).
8. Determinístico (`sim:87-89`): coeficiente de `W` e `SQR/gl` vezes o elemento da pseudo-inversa (ctx:2353).
9. M1 (`sim:92-95`): contraste do último dia, (2.44), com `sigma2` combinada em todas as células dos dias 1 a
   `d`, graus de liberdade `N − 2d` (ctx:2385).
10. M2 e M2c (`sim:98-110`): para cada `phi` da grade, colunas `W` e `W phi^(dia − 1)`; em M2c, `W` é
    substituído por `W − p_t` nas duas colunas, com `p_t` a proporção de tratados do dia (`sim:101-104`;
    ctx:2357); escolhe-se o `phi` de menor SQR, com desempate pelo menor `phi` (`sim:107`); estimativa do efeito
    no dia `d`: `tau_bar + d_{t0} phi^(d−1)`, com variância `sigma2 · lam' A^+ lam` (`sim:108-110`; ctx:2385-2388);
    `tau_bar` é o coeficiente de `W`, com variância `sigma2 · A^+[0,0]`.
11. Matrizes do espaço de estados (`_matrizes`, `sim:119-137`): estado `[mu, nu, 6 sazonais, tau]` (dimensão 9)
    ou `[…, tau_t, tau_bar]` (dimensão 10); transição de (2.21) e, em M3, o bloco (2.52); covariância dos
    choques com os quadrados dos desvios; `C` de (2.24) com `t0 = 1`.
12. Máxima verossimilhança (`_ajustar`, `sim:140-174`): `H_t` = variância amostral do grupo no dia dividida por
    `n` (`sim:146`; ctx:2359); L-BFGS-B com gradiente por diferenças finitas do SciPy (`sim:157`; ctx:2360);
    limites `[0; e^{1,5}]` nos desvios e `[−4; 5]` em `logit(phi)` (`sim:26`; ctx:2361-2362); pontos de partida:
    o ponto inicial, quatro variantes com `phi` em 0,3; 0,6; 0,85; 0,95 (só M3) e pontos sorteados com
    `log sigma2` uniforme em `[−14; 0]` e `logit(phi)` uniforme em `[−3,5; 4,5]` (`sim:161-171`; ctx:2366-2369);
    retém-se a de maior verossimilhança (`sim:172`). Só otimiza se `d > descarte + 1`; senão filtra com o ponto
    inicial (`sim:160`; ctx:2377-2378).
13. Espaço de estados com tau constante (`sim:186-188`): 3 hiperparâmetros, 4 pontos sorteados; devolve o último
    estado e sua variância. M3 (`sim:191-194`): 5 parâmetros, 16 pontos sorteados; devolve `tau_30`, `tau_bar`,
    variâncias, o ponto ótimo, o ótimo só dos pontos fixos e a verossimilhança.

Etapas:

14. Acompanhamento diário (`diario`, `sim:197-214`; ctx:2375-2383): semente 5000 em cada cenário; para
    `d = 1..30`, todos os modelos com os dias 1 a `d`; em M3 e no espaço de estados com tau constante, a solução
    do dia anterior é o primeiro ponto de partida e a semente dos pontos sorteados é `30000 + d`.
15. Repetições (`repeticao`, `sim:217-242`; ctx:2374-2375, ctx:2384, ctx:2395): semente `5000 + r`; modelos
    com tau constante em todas as repetições dos cenários C (2000) e, só o espaço de estados, nas 100 primeiras
    de DN e EN (`sim:227-229`; o texto usa EN, ctx:2633-2636); versões dinâmicas para `r < 200`; semente dos
    pontos sorteados `10000 + r`; grava também M3 só com os cinco pontos fixos (`sim:238-241`).
16. Checagem da otimização (`checagem_inicios`, `sim:245-253`; ctx:2369-2373): 20 primeiras repetições de cada
    cenário; M3 com 16 pontos, com 48 pontos e com a busca em `log sigma2` (limites `[−20; 3]`, `sim:26`,
    `sim:152-154`).
17. Análise de sensibilidade (`sim:296-302`; ctx:2405-2407): repetições 0 a 199 de cada cenário com descarte 8.
18. Execução em 2 processos (`sim:278`; ctx:2392). As tarefas são independentes: cada uma cria o seu gerador.

### PRG1-05 `figuras_simulacao` (código disponível: `fig`)

Entrada: `estimativas_diarias_cap1.csv`. Saídas: seis PDF em `figuras/`.

1. `efeito` (`fig:39-54`): um painel por cenário; efeito estimado no dia `t` por modelo; linha pontilhada em
   0,25; nas versões dinâmicas, linha tracejada com o efeito verdadeiro do dia. Figuras 2.6 (`fig:70`), 2.7
   (`fig:71`) e 2.4 (`fig:75`, sem a linha do efeito do dia) (ctx:2433-2434, ctx:2505-2507, ctx:2529-2531).
2. `variancia` (`fig:56-66`): variância estimada em escala logarítmica, com faixas cinza de sexta a domingo.
   Figuras 2.8 (`fig:72`), 2.9 (`fig:73`) e 2.5 (`fig:76`) (ctx:2455-2456, ctx:2553-2554, ctx:2574-2575).

### PRG1-06 `tabelas_simulacao` (código disponível: `tab`)

Entrada: `monte_carlo_cap1.csv`. Saídas: `tabelas/mc_constante.tex`, `mc_tau30.tex`, `mc_taubar.tex`.

1. Tabela 2.6 (`tabela_constante`, `tab:28-39`): por cenário C e modelo, REQM, média das variâncias estimadas
   dividida pela variância amostral das estimativas, cobertura (ctx:2395-2400, ctx:2459-2466).
2. Tabela 2.7 (`tabela_tau30`, `tab:42-51`): `rep < 200`; REQM e cobertura de `tau_30` em M1, M2, M2c e M3
   (ctx:2581-2588).
3. Tabela 2.8 (`tabela_taubar`, `tab:54-64`): `rep < 200`; erro absoluto mediano de `tau_bar`, proporção com
   erro acima de 0,10 e cobertura em M2, M2c e M3 (ctx:2609-2618).

### PRG1-07 `gerar_tudo` (código disponível: `gt`)

Encadeia PRG1-01, PRG1-02, PRG1-05 e PRG1-06 e, com `--simular`, antes PRG1-04 (`gt:13-18`). No repositório
novo corresponde às etapas da CLI.

### PRG1-08 `numeros_do_texto` (inferido do texto)

Nenhuma função antiga imprime estes números; todos foram recalculados nesta rodada a partir dos CSV antigos e
conferem com o texto, com as definições da Seção 5. Entradas: os quatro CSV e o filtro do exemplo. Saída: um
registro por número, com a linha do texto, o valor impresso e o valor calculado.

1. Regime estacionário do exemplo (ctx:1892-1896): 0,021 e 0,83.
2. Meia-vida para `phi = 0,8` (ctx:2005, ctx:2329): 3,1.
3. Checagem da otimização (ctx:2371-2373): 0,07; 4 ajustes; 22%.
4. Erros-padrão de Monte Carlo (ctx:2401-2404): 1,1 a 3,2 pontos; 0,5 ponto; 0,03.
5. Sensibilidade (ctx:2406-2407): no máximo 0,003 e 3 pontos.
6. Figuras (ctx:2413-2415, ctx:2479-2481, ctx:2380-2381): cerca de 1,5; até 18%; `phi` 0,02 → 0,78 e
   0,47 → 0,05; 0,43, 0,16, 0,23 e 0,27; 0,238 e 0,229.
7. Médias e viés (ctx:2435, ctx:2578-2579, ctx:2603): 0,249 a 0,250; faixas de viés; −0,024 em DQ.
8. Custo do efeito variável (ctx:2467-2469): cerca de 35%; cobertura de 94,5% a 96,5%.
9. Efeito de longo prazo (ctx:2619-2624): medianas de `phi` e do desvio-padrão; 5 de 67.
10. `phi` no limite inferior (ctx:2260, ctx:2631-2632): 9%; 21%; 24,5%. Ver lacuna L1-M-001.

A frase sobre o cenário EN (ctx:2633-2636: 0,297; 0,300; 54%) tem código antigo (`sim:292-295`) e fica em
PRG1-04.

## 4. Valores dos exemplos e das simulações

Lista completa em `inventario.json` (63 parâmetros). Os que decidem resultados:

| Parâmetro | Valor | Texto | Código | Confere? |
|---|---|---|---|---|
| dias, período sazonal | 30; 7 | ctx:2316, ctx:2321 | sim:17 | sim |
| unidades por dia; fator de sexta a domingo | Poisson(400); 1,3 | ctx:2317 | sim:17, sim:58 | sim |
| probabilidade de tratamento | 0,5 | ctx:2318 | sim:59 | sim |
| desvio do erro | 1,5 | ctx:2320 | sim:17 | sim |
| perfil semanal | (−1,0; −1,2; −0,9; −0,4; 0,7; 1,7; 1,1) | ctx:2321 | sim:19 | sim |
| base determinística | 10 + 0,03 (t − 1) | ctx:2323 | sim:47 | sim |
| base estocástica | nível 10, inclinação 0,03, desvios 0,30 e 0,01 | ctx:2325 | sim:18 | sim |
| efeito de longo prazo | 0,25 | ctx:2326 | sim:17 | sim |
| novidade | d1 = 0,30; phi = 0,8; desvio 0,02 | ctx:2328 | sim:37-39 | sim |
| queda linear | 0,30; 14 dias | ctx:2330 | sim:36 | sim |
| grade de phi | 0,02 a 0,98, passo 0,02 | ctx:2356 | sim:20 | sim |
| limites dos desvios-padrão | [0; 4,48] | ctx:2361 | sim:26 (`exp(1,5)` = 4,4817) | sim |
| limites de phi | [0,018; 0,993] | ctx:2362 | sim:26 (logit de −4 a 5) | sim |
| valores iniciais (variâncias; phi) | 0,02; 1e-4; 1e-3; 1e-3; 0,7 | ctx:2362 | sim:25 | sim |
| variância inicial; descarte | 1e4; 5 | ctx:2363 | sim:21 | sim |
| pontos de M3 | 1 + 4 (phi 0,3; 0,6; 0,85; 0,95) + 16 sorteados | ctx:2366-2368 | sim:22, sim:192 | sim |
| pontos sorteados | log sigma2 em [−14; 0]; phi de 0,03 a 0,99 | ctx:2368 | sim:169-170 (logit de −3,5 a 4,5) | sim |
| pontos com tau constante | 1 + 4 sorteados | ctx:2369 | sim:183 | sim |
| repetições | 200; 2000 (tau constante, cenários C); 100 (EN) | ctx:2395, ctx:2634 | sim:23 | sim |
| semente da repetição | 5000 + r | ctx:2384 | sim:221 | sim |
| semente dos pontos sorteados | 10000 + r; 30000 + d (diário) | não informa | sim:235, sim:207 | só código |
| checagem | 20 repetições por cenário; 48 pontos; log sigma2 | ctx:2369-2372 | sim:250, sim:288 | sim |
| limites de log sigma2 na checagem | [−20; 3] | não informa | sim:26 | só código |
| descarte na sensibilidade | 8 | ctx:2405 | sim:297 | sim |
| exemplo do filtro | 6 períodos; efeito 0,25; 45 por grupo; variâncias 2,25 e 0,10 | ctx:1809-1815 | ek:29-35 | sim |
| semente do exemplo do filtro | 53 | não informa | ek:28 | só código |
| exemplos 2.1.5 e 2.2.3 | erros e atribuições das tabelas | ctx:1333-1340, ctx:1490 | en:7, en:22, en:37 | sim |
| versões | Python 3.13; NumPy 2.5; SciPy 1.18; Matplotlib 3.11; GCC 13.3 | ctx:2389-2390 | lm:11, requirements.txt:1-4, sim:9 | sim (o ambiente atual difere: L1-M-007) |

## 5. Escolhas que o texto não determina

### PRG1-08 (inferido): as mesmas de `nao_determinado_pelo_texto`

1. Critério de `phi` no limite inferior: `phi_M3 < 0,0185`, `rep < 200`. Recalculado: DC 21,0%, EC 24,5%, total
   8,6%. No limite exato: 17,0%, 13,5% e 5,75%. (L1-M-001)
2. Viés: média de estimativa menos `tau_30`, `rep < 200`; médias dos modelos com tau constante nas 2000.
3. "35% acima": REQM de M3 sobre REQM do espaço de estados com tau constante, `rep < 200` (1,350 e 1,339).
4. Grupo de erro alto: `|bar_M3 − 0,25| > 0,10`, `rep < 200`; medianas de `phi_M3` e de `raiz(varbar_M3)`.
5. Checagem: máximo de `ll_dp48 − ll_dp16` (0,066); contagem de `|tau_dp48 − tau_dp16| > 0,005` (4); proporção
   de `ll_dp16 − ll_log16 > 0,1` (21,7%).
6. Sensibilidade: maior diferença absoluta entre cenários, na REQM de `tau_M3` (0,0027) e nas coberturas de
   `tau_30` (3,0 pontos) e de `tau_bar` (2,5 pontos).
7. Valores das figuras: lidos de `estimativas_diarias_cap1.csv` (e `tau_M3` da repetição 0 de DQ).
8. Regime estacionário: iterar (2.26)-(2.27) do modelo (2.30) até convergir (0,02073 e 0,82843).
9. Erros-padrão de Monte Carlo: `raiz(p(1 − p)/200)` nos extremos das coberturas das Tabelas 2.7 e 2.8.
10. Nome e formato da saída: `resultados/parte1/numeros_do_texto.json` e uma tabela em `docs/`.

### Programas com código antigo: decisões de migração que o texto não fixa

Vêm do código (que manda em como o número foi calculado) e devem ser preservadas e declaradas pelo construtor:

- Ordem dos sorteios de uma realização (`sim:45-63`) e do exemplo do filtro (`ek:59-61`).
- Sementes `10000 + r` e `30000 + d` dos pontos sorteados; cada ponto consome 4 uniformes e mais 1, também no
  modelo com tau constante (`sim:167-171`).
- Pseudo-inversa em `_mqo`, graus de liberdade pelo posto, desempate da grade pelo menor `phi` (`sim:74-77`,
  `sim:107`).
- Forma de Joseph, `−infinito` se `det F ≤ 0` e penalidade `1e12` (`kf:21-28`, `sim:156`).
- Arredondamento meio para cima, variância amostral com `R − 1`, mediana (`tab:18-21`, `tab:35`, `tab:61`).
- Arredondamento das médias a duas casas nos exemplos (`ek:62-64`, `en:40`).
- Opções do L-BFGS-B: as do SciPy por omissão (`sim:157`).

Escolhas novas que a migração exige (propostas; o construtor as registra em `docs/escolhas_de_implementacao.md`):

- Tolerância da regressão contra os CSV: 1e-9 nas colunas dos estimadores sem otimização (recalculado: diferença
  máxima 2e-12 em três repetições); para M3 e o espaço de estados com tau constante, regra de L1-M-002.
- Núcleo do filtro: C ou NumPy (L1-M-005). O pacote já tem `src/abssm/nucleo/kalman.py`, da Parte 3; só pode
  ser reutilizado se fizer a mesma conta de `kf.c` (variância inicial em todos os estados, descarte, Joseph).
- Leitura dos CSV e resumos sem pandas, ou pandas como dependência (L1-M-007).
- O gerador novo pode devolver também as unidades, para o teste de equivalência com a forma agregada, desde
  que a ordem dos sorteios não mude.
- Nomes dos arquivos de saída com o número do texto (`fig_2_4_…`, `tab_2_6_…`) e mapa em `docs/mapa_figuras.md`.

## 6. Divergências entre texto e código antigo

Nenhuma muda número relatado. Todas as tabelas e todos os números conferidos saem do código e dos CSV antigos.

- D1. Correção da covariância: o texto escreve `P = (I − KC)P` em (2.27) (ctx:1701); `kf:25-28` usa a forma de
  Joseph. São a mesma matriz em aritmética exata; o texto não menciona a forma usada. O código segue `kf.c`.
- D2. Período 1 do exemplo: o texto diz que a inicialização é `kappa I` com `kappa` grande, "a mesma usada na
  Seção 2.5" (ctx:1829), e dá o limite (2.31); a Tabela 2.3 é calculada com o limite exato (`ek:85-89`), não com
  `1e4`. A tabela imprime `∞` e `(1,000; 0,000)` (ctx:1857), coerente com o limite. Sem efeito nas casas
  impressas (diferença do ganho 1,5e-5, recalculada).
- D3. Numeração: docstrings e comentários antigos citam "Seção 1.5", "seção 1.1.5", "(41)", "(47)-(48)", "(49)" e
  "(50)" (`sim:1`, `ek:2-5`, `ek:32`, `ek:94-95`, `fig:1`, `tab:1`, `gt:1`, `lm:1`). No texto atual: Seção 2.5,
  (2.17), (2.24)-(2.25), (2.26) e (2.27). As docstrings novas citam a numeração atual.
- D4. `ek:32` diz que o desvio 1,5 é "como na seção 1.1.5"; o texto diz que é o do estudo de simulação da
  Seção 2.5 (ctx:1809). Só comentário.
- D5. Programas citados: o texto nomeia `sim_cap1.py`, `kf.c` e `figuras_cap1.py` (ctx:2390-2391); existem
  também `tabelas_cap1.py`, `exemplo_kalman.py`, `exemplos_numericos.py` e `gerar_tudo.py`, que o texto não
  cita. (L1-M-003)
- D6. `sim:227-229` calcula o espaço de estados com tau constante nas 100 primeiras repetições de DN e de EN; o
  texto relata só EN (ctx:2633-2636). O CSV traz as duas.
- D7. Ambiente: o texto e o `README` dizem Python 3.13 e GCC 13.3 (ctx:2389-2390, lm:11); o ambiente do
  repositório é Python 3.12.16 com NumPy 2.5.5 e sem pandas (`fluxo/ambiente.json`). (L1-M-007)

Divergências entre a base `kb/` e o texto atual (vale o texto):

- `kb/10_parte1_espaco_de_estados.md` usa a numeração antiga (Capítulo 1, Seção 1.5, Tabelas 1.5 a 1.8, equação
  (1.87)) e diz que não há código antigo; hoje é Capítulo 2, Seção 2.5, Tabelas 2.5 a 2.8, equação (2.61), e
  `legado/parte1/` tem os programas.
- A base diz 400 repetições para os modelos com tau constante; o texto diz 2000 (ctx:2395, ctx:2459).
- A base diz que as sementes e os valores iniciais não estão no texto; o texto dá a semente `5000 + r`
  (ctx:2384), os valores iniciais, os limites e os 21 pontos (ctx:2361-2368).
- A base propõe a semente `1000 + r` e os valores iniciais da Parte 2 como escolha; não se aplicam.
- `kb/90_lacunas.md`, L1-01 a L1-03, estão respondidas pelo conteúdo de `legado/parte1/`.

## 7. Testes que decorrem da matemática

Números determinísticos impressos no texto (tolerância: meia unidade da última casa impressa):

1. Exemplo motivador (ctx:1125-1137): 0,15; 2,9; 0,87; 0,42; 0,30.
2. Exemplo 2.1.5 (ctx:1341-1391): médias 2,00 e 2,25; efeito 0,25; variância teórica 0,50; erro-padrão 0,71;
   SQR 1,92; `sigma2` 0,32; variância estimada 0,16; erro-padrão 0,40.
3. Exemplo 2.2.3 (ctx:1493-1522): os oito `y`; os dois vetores de resíduos com três casas; 0,5745/1,9614 =
   0,293; R² 0,0193; 1,961; 0,510; 0,714; `sigma2` 0,43; variância 0,22.
4. Tabela 2.2 (ctx:1818-1824): 24 células, com a semente 53.
5. Tabela 2.3 (ctx:1856-1862): todas as células; (2.32): estado `(10,11; 0,43)` e covariância
   `[[0,05, −0,05],[−0,05, 0,10]]`.
6. Apêndice A.5 em frações exatas (ctx:6142-6210): `F_2^{-1}`, `K_2`, `P_{2|2}`; `mu = 10,258`, `tau = 0,35`,
   `P_tautau = 0,05` (ctx:1850).
7. Ganho do período 1 com variância inicial 1e4 a menos de 2e-5 de `C^{-1}` (ctx:1833); intervalo
   0,243 ± 0,253 (ctx:1887); regime estacionário 0,021 e 0,83 (ctx:1893-1895).
8. Meia-vida 3,1 (ctx:2005); `raiz(2/1999)` = 0,03 e 0,5 ponto (ctx:2402-2404); `exp(1,5)` = 4,48 e os limites
   0,018 e 0,993 de `phi` (ctx:2361-2362); grade com 49 valores de 0,02 a 0,98 (ctx:2356).
9. Tabelas 2.6 a 2.8 a partir de `legado/parte1/monte_carlo_cap1.csv`: iguais, célula a célula, ao texto
   (ctx:2461-2466, ctx:2583-2588, ctx:2613-2618) e a `legado/parte1/tabelas/*.tex`.
10. Números de PRG1-08 a partir dos CSV antigos, iguais aos do texto no arredondamento impresso.

Identidades e casos-limite:

11. (2.5) e Apêndice A.1: o coeficiente de `W` na regressão com intercepto é a diferença de médias; (2.10) é o
    elemento de `sigma2 (X'X)^{-1}` (A.2, ctx:6089-6090).
12. (2.14) é o coeficiente de `W` na regressão completa; (2.15) e (2.16) dão o mesmo valor (ctx:6137-6140).
13. (2.23): mínimos quadrados nas médias por célula, ponderados por `n` e com a soma de quadrados dentro das
    células, dão coeficientes, SQR e variância iguais aos da regressão por unidade (`sim:68`).
14. (2.20): a soma dos efeitos sazonais de um ciclo, propagada pela transição sem choque, é zero (ctx:1581); o
    perfil semanal do gerador tem soma nula (ctx:2321).
15. (2.33) no modelo reduzido e, pela afirmação de ctx:1897-1899, no modelo completo (`s + 2` estados) com `H`
    constante e sem período anterior: efeito filtrado igual à média dos contrastes, com tolerância compatível
    com a variância inicial 1e4.
16. Forma de Joseph e `(I − KC)P` coincidem a menos de arredondamento (D1).
17. (2.28) com descarte zero é igual ao logaritmo da densidade normal conjunta das `2T` médias, com a
    covariância montada diretamente do modelo e da variância inicial, em um caso pequeno.
18. Dimensões: estado 9 com tau constante e 10 em M3; coluna de `tau_bar` nula em `C`; bloco
    `[[phi, 1 − phi],[0, 1]]` (ctx:2152-2153).
19. Com um dia, os três modelos de tau constante coincidem com o contraste do dia (ctx:2410-2412; o espaço de
    estados, a menos da variância inicial finita: 0,19613 contra 0,19612 no CSV); nos dias 1 e 2, M2 e M2c
    coincidem com M1 em estimativa e em variância (ctx:2383; diferença máxima no CSV 1e-13); nos dias 1 a 6 o
    `phi` de M3 fica em 0,7 (ctx:2378).
20. Mesmas sementes: as células geradas em DC e DQ são idênticas, e também em EC e EQ, de modo que M1 dá o
    mesmo resultado nos dois cenários de cada par (nota de rodapé, ctx:2625-2626; no CSV, diferença zero).
21. Gerador: dia 1 é segunda-feira, fator 1,3 nos dias 5, 6, 7, 12, …; queda linear constante em 0,25 a partir
    do dia 15 (ctx:2330-2331); novidade com `d_1 = 0,30`.

Regressão contra o código antigo:

22. Estimadores sem otimização (linear simples, determinístico, M1, M2, M2c) e as colunas `tau30` e `taumed`:
    iguais ao CSV a 1e-9, por repetição.
23. Acompanhamento diário: as mesmas colunas, nos 180 pares de cenário e dia.
24. M3 e espaço de estados com tau constante: regra de L1-M-002.

## 8. Lacunas (perguntas para a autora)

- L1-M-001 (ctx:2631, ctx:2260). Critério de "`phi` no limite inferior": os 9%, 21% e 24,5% saem com
  `phi < 0,0185`; com `phi` exatamente no limite saem 5,75%, 17,0% e 13,5%. Qual critério foi usado?
- L1-M-002 (ctx:2391). M3 não se reproduz bit a bit fora da máquina original (lm:42; conferido aqui: até 7,7e-4
  em `tau_30` e 1,7e-3 em `tau_bar` em três repetições). Regra de aceitação: tabelas oficiais a partir dos CSV
  guardados e simulação refeita conferida por tolerância?
- L1-M-003 (ctx:2390). Que nomes e caminhos de programa o texto deve citar, agora que o capítulo é o 2 e o
  repositório é outro?
- L1-M-004 (ctx:6052). O título do Apêndice A diz "Capítulo 1"; a frase seguinte diz Capítulo 2.
- L1-M-005 (ctx:2390). O filtro da simulação continua em C, como o texto afirma, ou passa a NumPy?
- L1-M-006 (ctx:1168, ctx:6128). As Figuras 2.1 e A.1 devem ser redesenhadas em Python?
- L1-M-007 (ctx:2389). Versões e tempo de execução do texto diferem do ambiente atual; pandas não está instalado.
- L1-M-008 (ctx:1883). Paleta das figuras: a antiga da Parte 1 ou a paleta única do repositório?
