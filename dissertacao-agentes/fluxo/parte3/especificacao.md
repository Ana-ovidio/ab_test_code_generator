# Especificação da Parte 3 — Dimensionamento do experimento (Capítulo 3 e Apêndice B)

Rodada 0, modo ESPECIFICAR. Abreviações de origem: `ctx:N` é `contexto/dissertacao_AnaOvidio.md:N`;
`dim:N`, `sim:N`, `res:N` e `fig:N` são `legado/parte3/parte3_dimensiona.py:N`, `parte3_simulacao.py:N`,
`parte3_restricoes.py:N` e `parte3_figuras.py:N`. Foram lidos inteiros: o Capítulo 3 (ctx:4252-4985), o
Apêndice B (ctx:5778-6103) e os quatro programas de `legado/parte3/`. Os números marcados "recalculado" foram
obtidos nesta rodada executando as funções do código antigo, sem alterá-lo.

Segunda versão da rodada 0. `apr:N` é `fluxo/parte3/APROVACAO.md:N`. A autora pediu para refazer e respondeu às
lacunas L3-M-001 a L3-M-009 (apr:17-25). O que mudou: novo programa PRG3-08 para as Figuras 3.1 e 3.5; escolhas
de PRG3-06 e PRG3-07 revistas; divergências D4, D5 e D10 atualizadas e D11 acrescentada; Seção 8 reescrita, com
o destino de cada resposta e as lacunas que continuam abertas.

## 1. Objetivo da parte

Antes da coleta, escolher o número de unidades por período `n` e o número de períodos `T` de um teste A/B cuja
métrica segue o modelo em espaço de estados com tendência e sazonalidade, formulando a escolha como o problema de
menor custo com erro tipo I de no máximo 0,05 e poder de pelo menos 0,80 (ctx:4256). As fórmulas do capítulo dão
o ponto de partida, e as duas exigências são impostas como restrições verificadas por simulação (ctx:4256,
ctx:4620). São tratadas quatro situações: efeito constante, efeito variável no tempo, interferência com grafo
conhecido e com grafo desconhecido (ctx:4256). O código reproduz as Figuras 3.1 a 3.9, as Tabelas
3.2 a 3.6 e os números do texto corrido que vêm de cálculo. As Figuras 3.1 e 3.5 são fluxogramas, sem cálculo, e
passam a ser redesenhadas em Python a pedido da autora (apr:17).

## 2. Modelo e hipóteses, na ordem do texto

Notação de implementação: `n_periodos` para `T` e `transicao` para a matriz **T** (o texto distingue pelo
negrito, ctx:4408; o código antigo usa `T` para os dois, dim:55 e dim:109).

| Eq. | Origem | O que define, em termos de implementação | Hipóteses |
|---|---|---|---|
| (3.1) | ctx:4312 | `Z = estimativa / sqrt(V)`; na simulação, `l'a / sqrt(l'P l)` com estado e covariância filtrados no último período (sim:80, res:72) | estimador normal com variância conhecida (ctx:4308) |
| (3.2) | ctx:4316 | rejeita se `abs(Z) > z_{1-alfa/2}`; na Subseção 3.3.1 o valor crítico passa a ser `c` (ctx:4620) | idem |
| (3.3) | ctx:4336 | `poder(theta) = Phi(theta - z) + Phi(-theta - z)`, `theta = tau/sqrt(V)`; em `theta = 0` devolve `alfa` (ctx:4338) | idem |
| Def. 3.1.1, (3.4) | ctx:4338, ctx:4346 | `q = z_{1-alfa/2} + z_{1-beta}`; `MDE = q sqrt(V)`; o termo desprezado vale `Phi(-q - z) = 9,6e-7` (ctx:4348) | despreza o segundo termo de (3.3) |
| (3.5) | ctx:4376 | `N >= q^2 sigma^2 / [pi (1-pi) delta^2]` para a diferença de médias, com `sigma^2 = sigma_tot^2 = sigma_eps^2 + s_b^2` (ctx:4386-4392) | grupos de mesmo tamanho por `pi` |
| (3.6) | ctx:4402 | `Y_it = mu_t + gama_t + tau_t W_i + eps_it`; observações do filtro: médias do controle e do tratamento por período; `H_t = sigma_eps^2 diag(1/n_0t, 1/n_1t)` (ctx:4404-4406) | erros normais independentes; tendência linear local e sazonalidade de período 7 da Seção 1.3 |
| (3.7) | ctx:4414 | `V(n,T) = l' P_{T|T} l` pela recursão de covariância (1.49), que não usa as observações; contagens planejadas `n_0 = (1-pi) n`, `n_1 = pi n` (ctx:4408); `Poder(n,T) = poder(delta/sqrt(V))` | hiperparâmetros fixados no planejamento; estados não estacionários com inicialização difusa (ctx:4420) |
| (3.8), Prop. 3.2.1 | ctx:4428-4444 | efeito constante: `V = sigma_eps^2 / [pi (1-pi) N]`, `N = soma de n_t`, para quaisquer variâncias dos choques | `tau_t = tau`, `pi_t = pi`, nível e efeito difusos |
| (3.9) | ctx:4454 | `N* = q^2 sigma_eps^2 / [pi (1-pi) delta^2]` | as de (3.8) |
| sem número | ctx:4482-4486 | contraste diário `D_t = tau_t + e_t`, `Var(e_t) = sigma_eps^2 / [pi (1-pi) n]` | — |
| (3.10) | ctx:4492 | `tau_{t+1} = tau_bar + phi (tau_t - tau_bar) + xi_t`, `0 <= phi < 1`; dois estados, `tau_t` e `tau_bar`, inicializados separadamente como difusos (ctx:4494); o alvo é `tau_bar`, constante em todo o intervalo de análise (em ctx:4488 aparece com índice `t`; resposta da autora em apr:20) | choque `xi_t` normal, variância independente de `n` |
| (3.11), Prop. 3.2.2 | ctx:4496-4500 | `V_taubar(n,T) >= sigma_xi^2 / [(T-1)(1-phi)^2]` para `T >= 2`; o lado direito é o limite com `n -> infinito` | `tau_1` e `tau_bar` difusos |
| (3.12) | ctx:4504 | duração viável só se `T - 1 > q^2 sigma_xi^2 / [(1-phi)^2 delta^2]` | — |
| (3.13) | ctx:4516 | `V ≈ (1/T) [sigma_xi^2/(1-phi)^2 + sigma_eps^2/(pi (1-pi) n)]`; só para conferência (ctx:4518) | `T` grande |
| (3.14) | ctx:4576 | `J(n,T) = c_u n T + c_d T`, `c_u > 0`, `c_d >= 0` | — |
| (3.15) | ctx:4580 | minimizar `J` sujeito a `Poder(n,T) >= 1 - beta`, `n_min <= n <= n_max`, `T` em `{s, 2s, …}`, `s = 7`, `n` inteiro (ctx:4582) | poder das fórmulas |
| Prop. 3.3.1 | ctx:4586 | `V` não crescente em `n` e em `T`; para cada `T` os `n` viáveis são `{n >= n*(T)}`; bisseção em grade de passo `p` com no máximo `ceil(log2[(n_max - n_min)/p])` avaliações além dos dois extremos | alvo constante no tempo; variância das observações proporcional a `1/n` |
| (3.16), (B.6) | ctx:4592, ctx:5988 | solução relaxada: `n° = sqrt(c_d B / (c_u A))`, `T° = (A + sqrt(A B c_u/c_d))/V0`, com `A = sigma_xi^2/(1-phi)^2`, `B = sigma_eps^2/[pi (1-pi)]`, `V0 = (delta/q)^2` (ctx:5940-5946) | variância assintótica (3.13), `c_d > 0`, `A > 0` |
| (3.17) | ctx:4622-4636 | `alfa_mais = alfa_R + z_{0,975} sqrt(alfa_R (1 - alfa_R)/R)`; `poder_menos = poder_R - z_{0,975} sqrt(poder_R (1 - poder_R)/R)` | taxas em `R` réplicas |
| (3.18) | ctx:4640-4648 | minimizar `J` em `(n, T, c)` sujeito a `alfa_mais <= alfa` e `poder_menos >= 1 - beta` | réplicas sem efeito geradas pelo modelo; com efeito, soma de `delta` às observações das mesmas réplicas (ctx:4620) |
| (3.19) | ctx:4716 | `V_G = P[tau_D,tau_D] + P[tau_V,tau_V] + 2 P[tau_D,tau_V]` em `P_{T|T}`, com `X_t'X_t` substituída pela esperança sob sorteio com probabilidade `pi`; observações do período: intercepto e coeficientes de `W` e da exposição, com covariância `sigma_eps^2 (X_t'X_t)^{-1}` (ctx:4722-4724) | `Var(W_i) = pi(1-pi)`, `Var(exposição_i) = pi(1-pi)/N_ef_i`, covariância nula (ctx:4736-4742); `n/N_ef` grande (ctx:4760) |
| (3.20) | ctx:4754 | `N_ef_barra = n / soma_i (1/N_ef_i)` (média harmônica) | — |
| sem número | ctx:4762 | `V_G = sigma_eps^2 (1 + N_ef_barra) / [pi (1-pi) n T]` | aproximação da Prop. 3.4.1; expressões confirmadas pela autora (apr:18) |
| (3.21) | ctx:4776 | `n T >= N* (1 + N_ef_barra)` | idem |
| sem número | ctx:4780-4790 | regiões iguais de `m = n/r` unidades e pesos iguais: `V_G ≈ sigma_eps^2 / [pi (1-pi) r T]` (o texto a cita como "(3.4)"; as docstrings a citam como expressão sem número da Seção 3.4, ver L3-M-003) | `1 + N_ef_barra = m` (ctx:4778) |
| (3.22) | ctx:4806 | `T >= q^2 sigma_eps^2 / [pi (1-pi) r delta^2]` | idem |
| (3.23) | ctx:4836 | `theta(kappa, rho) = delta [1 - rho (1 - kappa)] / sqrt(V_G do candidato)`; `tau_D = (1-rho) delta`, `tau_V = rho delta` (ctx:4826) | estimador com grafo candidato tem média `tau_D + kappa tau_V` (ctx:4826) |
| Prop. 3.5.1, (3.24), (3.25) | ctx:4838-4854 | `f_min = 1 - rho_max (1 - kappa_min)`; mesma conta com `f_min delta` no lugar de `delta`; amostra multiplicada por `1/f_min^2` | pior caso no vértice `(kappa_min, rho_max)` (ctx:6082) |
| sem número | ctx:4880, ctx:6102 | partições encaixadas: `kappa = (m_cand - 1)/(m - 1)` se `m_cand < m`; `kappa = 1` se o candidato reúne regiões; no exemplo, 4/9, impresso 0,44 (ver D5) | pesos iguais dentro do bloco |
| (B.1) | ctx:5796-5808 | contraste `Delta_t = tau_t + e_t` e média do período `Ybar_t = L_t + pi_t tau_t + u_t`, com `Var(e_t) = sigma_eps^2/[pi_t (1-pi_t) n_t]`, `Var(u_t) = sigma_eps^2/n_t`, independentes | erros normais independentes |
| (B.3) | ctx:5876-5884 | com nível inicial de variância finita, a variância do efeito fica abaixo de (3.8) | — |

Símbolos com mais de um papel no capítulo, a separar por nome de variável: `T`/**T** (ctx:4408); `alfa` e `beta`
(erros) e o vetor de estados em negrito (ctx:4338); `c` (valor crítico, ctx:4620), `c_u`, `c_d` (custos,
ctx:4578) e `c_j` (soma de pesos, ctx:6032); `p` (passo da grade, ctx:4586; probabilidade de tratamento na
equação (2.19), ctx:4722); `R` (réplicas, ctx:4620); `lambda` (multiplicador de Lagrange, ctx:5952); `rho`
(parcela transmitida pelos vizinhos, ctx:4826); `kappa` (atenuação, ctx:4826). Sugestão de nomes: `valor_critico`,
`custo_unidade`, `custo_periodo`, `passo`, `n_replicas`, `rho_max`, `kappa_min`.

## 3. Programas

### PRG3-01 `dimensiona` (código antigo: `legado/parte3/parte3_dimensiona.py`; citado em ctx:4892)

Entradas: `delta`, `sigma_eps`, `alfa`, `poder`, tipo de efeito, `phi`, `sigma_xi`, desvios da linha de base,
`pi`, regiões por período ou `N_ef`, alvo, grade de `T`, `n_min`, `n_max`, passo, custos, fator de pior caso.

1. `q_ab(alfa, poder)`: equação (3.4) (ctx:4346; dim:27-29).
2. `poder_z(theta, alfa, crit)`: equação (3.3), com valor crítico opcional `c` (ctx:4336, ctx:4650; dim:32-38).
3. `sistema(...)`: estados `[mu, nu, gama_t … gama_{t-5}, efeito(s), (tau_V)]`; dimensão 9, 10, 10 ou 11
   (dim:52-54). Efeito variável: linha de `tau_t` com `phi` em `tau_t` e `1 - phi` em `tau_bar`, variância
   `sigma_xi^2` (equação (3.10), ctx:4492; dim:65-66). Observações sem grafo: duas médias (ctx:4404; dim:75);
   com grafo: intercepto, coeficiente de `W`, coeficiente da exposição (ctx:4722; dim:70-73). Alvos: `tau`
   (último estado de efeito: `tau` ou `tau_bar`), `direto`, `vizinhanca`, `global = direto + vizinhanca`
   (ctx:4716; dim:76-79).
4. `cov_final(sis, H, n_periodos)`: recursão de covariância com `P` inicial `1e7 I`, atualização na forma de
   Joseph, simetrização, e previsão `T P T' + Q` só entre períodos (não após o último) (ctx:4408; dim:83-96).
   `H` pode ser fixa ou uma lista por período.
5. `H_planejada(n, sigma, pi, nef)`: sem grafo, `sigma^2 diag(1/((1-pi) n), 1/(pi n))` (ctx:4406; dim:102); com
   grafo, `sigma^2 inv(E[X'X])`, `E[X'X] = n [[1, pi, pi], [pi, pi, pi^2], [pi, pi^2, pi^2 + pi(1-pi)/nef]]`
   (ctx:4736-4742; dim:103-106).
6. `variancia(n, T, sigma, efeito, alvo, pi, nef, regioes, **hip)`: equação (3.7)/(3.19); com `regioes`,
   `nef = n/regioes - 1` (ctx:4778; dim:109-121).
7. `n_minimo(...)`: bisseção em múltiplos de `passo` sobre `Poder(n,T) >= poder`, com teste prévio de `n_max`
   (inviável) e de `n_min`; ponto médio `lo + max(passo, ((hi - lo) // (2 passo)) passo)`; devolve `(n, iterações)`
   (Prop. 3.3.1 d, ctx:4586; dim:125-144).
8. `dimensiona(...)`: efeito efetivo `delta * fator_pior_caso` (Prop. 3.5.1, ctx:4838; dim:154); `n_max`
   truncado ao múltiplo do passo (dim:156); por duração: `n*`, total, custo (3.14), iterações, poder com
   `z_{1-alfa/2}`, MDE dividido pelo fator (dim:163-167); ótimo pelo menor custo e, em empate, menor `T`
   (ctx:4586; dim:169).
9. `main()`: sugestor de linha de comando; grade `7, 14, …, 7 x semanas_max` (padrão 8); com `--regioes`,
   `n_min = 2 regioes` e passo `regioes` (dim:174-215).

Saída: tabela no terminal. Valores de referência: `kb/valores_referencia_parte3.json` (casos A a D).

### PRG3-02 `simulacao` (código antigo: `legado/parte3/parte3_simulacao.py`; ctx:4892)

Entradas: `--reps 10000 --reps-emv 800 --reps-grafo 4000` (ctx:4892; sim:181-183), pasta de saída, processos.

1. Plano determinístico (sim:193-208): fronteiras de efeito constante e variável (com `c_d = 0`); `n_const` e
   `n_var` em `T = 28` (ctx:4570); variância do desenho constante sob efeito variável e seu poder (ctx:4570);
   duração com grafo conhecido (`r = 100`, alvo global, `delta = 0,20`, passo 100) (ctx:4808); duração robusta do
   candidato mais fino (`r = 200`, fator `kappa_fino = 4/9`) (ctx:4860; sim:201-205).
2. `linha_de_base(T, rng)`: nível 10, inclinação 0,03, padrão semanal; por período, sorteia na ordem choque de
   nível, de inclinação e de sazonalidade (ctx:4884; sim:31-40).
3. `trajetoria_efeito`: equação (3.10) a partir de `tau_bar + d0` (ctx:4884; sim:43-48).
4. `replica_sem_grafo` (sim:103-130): `rng = default_rng(semente)`; ordem dos sorteios: linha de base, trajetória
   do efeito (se variável), `n_1t ~ Binomial(n, 1/2)`, média do controle, média do tratamento, variância amostral
   do controle e do tratamento (qui-quadrado com `n_g - 1` graus). `H_t = diag(s0/n0, s1/n1)` (ctx:4888). Análises:
   `m1` diferença de médias agregada com variância residual agregada (ctx:4888; sim:118-121); `m3_const`;
   `m3_var` com hiperparâmetros de planejamento; `m3_var_emv` com os diagnósticos de convergência, `sigma_xi`
   abaixo de 0,005 e `phi` estimado (ctx:4982; sim:126-129).
5. `emv_variavel`: L-BFGS-B em `log` dos desvios e `logit(phi)`, limites `[-9, 1]` e `[-4, 4]`, partida
   `(0,05; 0,01; 0,10; 0,5; 0,02)`, oito períodos fora da verossimilhança, variância inicial `1e4`, gradiente
   numérico com passo `1e-4` (ctx:4888; sim:83-99). A estatística `Z` é recalculada com o sistema estimado e
   variância inicial `1e7` (sim:127, sim:78).
6. `replica_grafo` (sim:141-163): `W` por inteiros 0/1; exposição verdadeira com regiões de 10; para cada
   candidato (5, 10, 20), regressão por período sobre `(1, W, exposição)`, variância residual com `n - 3` graus,
   `H_t = s2 inv(X'X)` (ctx:4888), filtro e `Z` dos alvos global e direto, mais as estimativas.
7. `resume`: taxa e erro-padrão `sqrt(p (1-p)/R)`, ou média e erro-padrão para chaves `est_` (ctx:4892; sim:166-176).
8. `main`: `SeedSequence(20261207)`; cada cenário recebe `sem.spawn(1)[0].generate_state(reps)`, na ordem
   `const_H0`, `const_H1`, `var_flut_{H0, H1, H0_emv, H1_emv}`, `var_novid_{…}`, `var_flut_H1_nconst`, `grafo_H0`,
   `grafo_H1`, `grafo_H1_viz`, `grafo_H1_viz_rob` (sim:211-231). Dispersão da linha de base: `default_rng(7)`,
   média de `var()` em 4.000 trajetórias de 28 períodos (ctx:4534, ctx:4888; sim:233-234).

Saídas: `resultados/parte3_simulacao.json` (`parametros`, `plano`, `cenarios`, `segundos`) e
`resultados/parte3_simulacao.csv` (sim:235-244).

### PRG3-03 `restricoes` (código antigo: `legado/parte3/parte3_restricoes.py`; ctx:4892, ctx:4650-4654)

Entradas: `--reps 10000 --reps-emv-cal 2000 --reps-emv 1000` (ctx:4892; res:268-270), `--so-emv`, processos.

1. `filtra_lote` e `z_lote`: o mesmo filtro de PRG3-02 para um lote de séries ou de sistemas (res:35-72).
2. `gera_sem_grafo(rng, R, n, T, variavel, d0)`: `R` réplicas sem efeito médio, mesma ordem de sorteios por
   período, vetorizada nas réplicas (res:76-99). `com_efeito`: soma `delta` à média do tratamento das mesmas
   réplicas (ctx:4620; res:102-105).
3. `emv_z`: mesma verossimilhança de PRG3-02, com valor e gradiente por diferenças avançadas em um único lote
   (res:114-129).
4. `z_grafo`: por réplica, `Z` do efeito global sem efeito, com efeito dividido e com todo o efeito pelos
   vizinhos, somando o sinal às mesmas observações (ctx:4620; res:133-159).
5. `Cenario.formula(T, crit, poder)`: sem grafo, `n_minimo` com o valor crítico dado; com grafo, menor duração
   da grade a partir de `T` cujo poder, com `V = 4 sigma^2/(r T)` e efeito `tau_D + kappa tau_V` ou
   `kappa (tau_D + tau_V)`, atinge o alvo; `kappa = min(1, (m_cand - 1)/(m - 1))` (ctx:4806, ctx:4880; res:190-200).
6. `Cenario.proximo`: com grafo, `T + 7` até 56 (ctx:4654; res:209-210); sem grafo, razão `k` entre o efeito
   padronizado observado `c + Phi^{-1}(poder)` e o previsto, novo `n` pelo menor que atinge o poder-alvo com
   `delta min(k, 1)`; se não aumenta, escala `n` pelo quadrado da razão; inviável acima de `n_max` (ctx:4654;
   res:211-220).
7. `dimensiona_restrito(cen, T, sem, R_cal, R_ver, max_it)` (ctx:4650-4654; res:229-262): a) partida pelas
   fórmulas com 1,96; b) calibração: `c = max(Z_CRIT, quantil 1 - alfa_c de |Z|)` em réplicas sem efeito, que
   também dão o erro tipo I e o poder iniciais com 1,96; c) atualização pelo máximo entre o desenho atual e o das
   fórmulas com `c` e `1 - beta_c`; d) verificação com semente nova, limites (3.17), aceite se
   `alfa_mais <= alfa` e `poder_menos >= poder`; erro violado → recalibra no desenho atual; poder violado →
   `proximo`; até `max_it` verificações (8; 4 com hiperparâmetros estimados). Registra todos os passos (ctx:4696).
8. `main` (res:265-307): `SeedSequence(20261208)`, um `spawn` por duração e por cenário, na ordem fronteira
   constante (8 durações), fronteira variável (8), `novidade` (T = 28), `grafo_conhecido`, `grafo_fino_pior_caso`,
   `grafo_grosso` (partindo de T = 7); `SeedSequence(20261209)` para `emv_T28`, `emv_T42`, `emv_T56`, com
   `alfa_c = 0,025`, `1 - beta_c = 0,86` (ctx:4892; res:278, res:300-303).

Saída: `resultados/parte3_restricoes.json` (`parametros`, `fronteira`, `cenarios`, `segundos`).

### PRG3-04 `figuras` (código antigo: `legado/parte3/parte3_figuras.py`; ctx:4892)

Entradas: os dois JSON acima. Cada função foi lida e confrontada com a legenda:

| Artefato | Função | Conferência com o texto |
|---|---|---|
| Figura 3.2 (ctx:4366) | `fig_poder_mde` (fig:41-64) | duas densidades normais deslocadas de `q`, áreas `alfa/2` em cinza e `beta` em lilás, marcas `0`, `z`, `q` (ctx:4354-4364) |
| Figura 3.3 (ctx:4568) | `fig_variancia` (fig:67-97) | (a) `q sqrt(4 s2/N)` para `N` de 10^3 a 10^5 com `sigma_tot^2` e `sigma_eps^2` e pontos do MDE-alvo (ctx:4518-4534); (b) MDE por `n` em `T` = 14, 28, 56 e pisos (ctx:4534-4548) |
| Figura 3.4 (ctx:4616) | `fig_fronteira` com `aparencia="padrao"` (fig:120-147) | menor `n` por duração, rótulos "inviável", custo com dia de 200 unidades, marcador vazado no mínimo (ctx:4604-4616) |
| Figura 3.6 (ctx:4822) | `fig_grafo_conhecido` (fig:172-187) | poder com `V = 4 sigma^2/(r T)`, `r` = 50, 100, 200, efeito global 0,20, linha em 0,80 |
| Figura 3.7 (ctx:4868) | `fig_grafo_candidato` (fig:190-202) | `1/f_min^2` para `kappa_min` de 0,3 a 1 e `rho_max` = 1 e 0,5, eixo logarítmico |
| Figura 3.8 (ctx:4926) | `fig_restricoes` (fig:344-369) | nove cenários, "fórmulas, 1,96" e "desenho aceito", faixas cinza das restrições (ctx:4908-4924) |
| Figura 3.9 (ctx:4976) | `fig_simulacao` (fig:244-263) | onze linhas de `LINHAS` (fig:229-241), intervalos de 95%, losangos do planejado (ctx:4962-4976) |
| Tabela 3.2 (ctx:4596) | `tabelas` (fig:274-289) | `n*`, `n*T`, `J` com asterisco no mínimo |
| Tabela 3.6 (ctx:4934) | `tabelas` (fig:291-321) | 16 linhas, taxa (erro-padrão), planejado de `previsoes` (fig:205-226) |
| Tabela 3.4 (ctx:4894) | `tabelas_restricoes` (fig:372-387) | `n(0)`, `c`, `n`, `J` por duração |
| Tabela 3.5 (ctx:4900) | `tabelas_restricoes` (fig:389-408) | cenários de `CEN_RESTR` (fig:325-335), limites entre colchetes |

Saídas: `figuras/fig_3_*.pdf` (7), `tabelas/tab_3_*.tex` (4), `resultados/parte3_previsto.json` (fig:419-437).
Sem cálculo: Tabela 3.1 (entradas, ctx:4300). As Figuras 3.1 e 3.5, que o código antigo não gera, passam a PRG3-08.

### PRG3-05 `tabela_erros_padrao_grafo` (inferido: ctx:4794, ctx:4798)

O texto determina: `r = 100`, `T = 21`, `sigma_eps = 1,5`, `pi = 1/2`, regiões de 10 e 20 unidades (`n` = 1.000
e 2.000), colunas direto, vizinhança e global "pela equação (3.19)", e os valores 0,021; 0,062; 0,065 e 0,015;
0,064; 0,065 (ctx:4794-4798).

1. Para cada tamanho de região, calcular a raiz de `variancia(n, 21, 1,5, alvo, regioes=100)` nos três alvos.
2. Gravar a tabela. Recalculado: 0,0207; 0,0621; 0,0655 e 0,0146; 0,0638; 0,0655.

### PRG3-06 `conferencias_numericas` (inferido: linhas na tabela)

O texto determina cada resultado; a conta de cada item está abaixo, com o valor recalculado.

| Item | Origem | Conta | Recalculado |
|---|---|---|---|
| termo desprezado | ctx:4348 | `Phi(-q - z)` | 9,606e-7 |
| regra das 16 | ctx:4378-4380 | `2 q^2` | 15,70 |
| `N*` e diferença de médias | ctx:4474 | `4 q^2 s2/delta^2` com `s2 = 2,25` e `2,25 + s_b^2` | 7.064 e 10.842 (com `s_b^2` simulado 1,2033); razão 1,53 |
| (3.8) pela recursão | ctx:4446 | `variancia` contra a fórmula | diferença relativa < 3e-10 |
| frações sorteadas | ctx:4474 | recursão com `H_t` das contagens sorteadas, `n = 254`, `T = 28` | 0,2% a 0,5% em 20 sorteios de ensaio; média 0,31% |
| piso com `n = 10^9` | ctx:4500 | `V / piso`, `T` = 14, 28, 56 | 1,0000011; 1,0000008; 1,0000006 |
| aproximação (3.13) | ctx:4518 | `1 - V_as/V` | 3,3% a 17,3% |
| linha de base x 0,5 e x 2 | ctx:4518 | variação relativa de `V` | até 1,0% |
| poder do desenho constante | ctx:4570 | `poder_z(0,10/sqrt(V(254, 28)))`, efeito variável | 0,5564 |
| avaliações da bisseção | ctx:4586, ctx:4594 | iterações + 2 extremos | 13 ou 14 |
| solução relaxada | ctx:4594 | (3.16) e (B.6) | `n° = 318,2`, `T° = 36,15` |
| folga da calibração | ctx:4696 | `z_{0,98}`, `z_{0,98} + z_{0,82}`, quadrado da razão para `q` | 2,054; 2,969; 1,123 |
| média harmônica | ctx:4760 | metade com 2 e metade com 18 vizinhos | 3,6 |
| Seção 3.4 | ctx:4778, ctx:4808 | `N*` com `delta = 0,20`; `x 10`; `/1000`, `/2000`; `/100` | 1.766; 17.660; 17,66 → 18; 8,83 → 9; 17,66 → 18 → `T = 21`, poder 0,863 |
| Seção 3.5 | ctx:4860 | `f_min`, `N*/(200 f_min^2)` | `rho_max = 1`: 0,444 e 44,7 → 45 → 49; `rho_max = 0,5`: 0,722 e 16,9 → 17 → 21 |
| poderes com candidato | ctx:4880 | `previsoes` | 0,877; 0,863; 0,579; 0,484; pior caso em 49 períodos 0,835 |
| custos com `z_{0,98}` | ctx:4928 | `n_minimo` com `crit = z_{0,98}`, alvo 0,82 | `n = 360`, `J = 23.520`; `n = 276`, `J = 23.324` |

Saída: um arquivo de resultados com valor calculado, valor impresso e linha do texto.

### PRG3-07 `resumos_da_simulacao` (inferido: ctx:4928, ctx:4982)

Entradas: `parte3_simulacao.json`, `parte3_restricoes.json`, `parte3_previsto.json`.

1. Fronteiras (ctx:4928): faixa do acréscimo de `n` em relação a `n(0)`; faixa do total de unidades; faixa e
   média do erro tipo I e faixa do poder nos pontos de partida; quantos dos 14 intervalos ficam acima de 0,05;
   média de `c`; faixas dos dois limites nos desenhos aceitos; número de verificações de cada desenho.
2. Máxima verossimilhança (ctx:4982): convergência; fração de `sigma_xi` estimado abaixo de 0,005; taxas de
   rejeição sem efeito dentro e fora dessas réplicas; média de `phi` estimado.
3. Grafo (ctx:4982): estimativa média do efeito global do candidato mais fino; quantos dos doze poderes
   planejados pertencem ao intervalo de 95% da taxa simulada (ctx:4892 define o critério de confirmação).

Só a execução completa permite comparar com o texto. Os diagnósticos do item 2 são gravados por cenário (sem e
com efeito) e reunidos, porque a autora não soube dizer de quais réplicas vêm os números de ctx:4982 (apr:24).

### PRG3-08 `fluxogramas` (inferido: ctx:4266-4296, ctx:4656-4694; pedido da autora em apr:17)

Não há cálculo. O texto determina os textos das caixas e dos rótulos e, na Figura 3.5, o sentido das cores.

Figura 3.1 (ctx:4266-4296):

1. Sete caixas numeradas: "1. Entradas: δ, α, 1 − β e parâmetros de planejamento" (ctx:4266-4268); "2. Variância
   do efeito, V(n, T), pela recursão do filtro" (ctx:4270-4272); "3. Poder e efeito mínimo detectável"
   (ctx:4274-4276); "4. Problema: minimizar J(n, T) com erro tipo I ≤ α e poder ≥ 1 − β" (ctx:4278-4280);
   "5. Ponto de partida pelas fórmulas: enumeração em T e bisseção em n" (ctx:4282-4284); "6. Simulação: calibra
   o valor crítico c e verifica as duas restrições" (ctx:4286-4288); "7. Saída: n*, T* e c*" (ctx:4290).
2. Nota "Com interferência: alvo passa ao efeito global; grafo conhecido ou candidato" (ctx:4292).
3. Rótulos "aceito" e "não aceito: aumenta n ou T" (ctx:4294).

Figura 3.5 (ctx:4656-4694):

1. Caixas: "Entradas: δ, α, 1 − β, duração T e parâmetros de planejamento" (ctx:4656); a) ponto de partida
   (ctx:4658); b) calibração (ctx:4660); c) atualização (ctx:4662); d) verificação (ctx:4664-4666).
2. Decisões: limite superior do erro tipo I ≤ α? (ctx:4668); limite inferior do poder ≥ 1 − β? (ctx:4670).
3. Saídas: "Desenho aceito na duração T: (n, T, c)" (ctx:4672); "Repete-se para cada T ∈ 𝒯 e escolhe-se o desenho
   aceito de menor custo" (ctx:4674); "Aumenta n (ou T, se n é fixo)" (ctx:4676); "Duração T inviável" (ctx:4678).
4. Rótulos das setas: "sim", "sim", "não", "recalibra", "não", "repete a verificação", "se n > n_max ou após oito
   verificações" (ctx:4680-4692).
5. Cores: etapas que usam as expressões analíticas em lilás e as que usam a simulação em laranja (ctx:4694).

As ligações entre as caixas não vêm do texto exportado: são deduzidas das etapas de ctx:4650 e ctx:4654 e ficam
registradas como escolha (Seção 5). Saídas: `figuras/fig_3_1_procedimento.pdf` e `figuras/fig_3_5_algoritmo.pdf`.

## 4. Valores dos exemplos e das simulações

| Parâmetro | Valor | Texto | Código | Confere? |
|---|---|---|---|---|
| `sigma_eps` | 1,5 | ctx:4884 | sim:20 | sim |
| choques de nível, inclinação, sazonalidade | 0,10; 0,005; 0,05 | ctx:4884 | sim:21 | sim |
| nível e inclinação iniciais | 10; 0,03 | ctx:4884 | sim:22 | sim |
| padrão semanal | −0,8; −1,2; −1,0; −0,4; 0,4; 1,4; 1,6 | ctx:4884 | sim:23 | sim |
| `delta`, `alfa`, poder | 0,10; 0,05; 0,80 | ctx:4596, ctx:4300 | sim:24 | sim |
| `phi`, `sigma_xi`, desvio de novidade | 0,7; 0,04; 0,30 | ctx:4884 | sim:25 | sim |
| fração tratada | 1/2, sorteio por unidade | ctx:4884 | sim:108, sim:146 | sim |
| regiões e tamanho | 100; 10 | ctx:4884 | sim:26 | sim |
| `tau_D`, `tau_V` | 0,10; 0,10 (ou 0 e 0,20) | ctx:4884 | sim:27, sim:230 | sim |
| blocos candidatos | 5, 10, 20 | ctx:4888 | sim:227 | sim |
| `n_min`, `n_max`, passo | 20; 5.000; 2 | ctx:4586 | res:29 | sim |
| `c_u`, `c_d` | 1; 200 | ctx:4594 | res:30, fig:21 | sim |
| grade de `T` | 7, 14, …, 56 | ctx:4582, ctx:4600 | res:31, sim:189 | sim |
| réplicas por amostra, `alfa_c`, `1 - beta_c` | 10.000; 0,04; 0,82 | ctx:4892 | res:268, res:166 | sim |
| máximo de verificações | 8 | ctx:4654 | res:229 | sim |
| hiperparâmetros estimados: calibração, verificação, máximo, alvos | 2.000; 1.000; 4; 0,025; 0,86 | ctx:4892 | res:269, res:270, res:303, res:278 | sim |
| durações com hiperparâmetros estimados | 28, 42, 56 | ctx:4888 | res:301 | sim |
| réplicas da comparação | 10.000; 4.000 (grafo); 800 (estimados) | ctx:4892 | sim:181-183 | sim |
| partida da verossimilhança | 0,05; 0,01; 0,10; 0,5; 0,02 | ctx:4888 | sim:90 | sim |
| limites dos desvios | e^-9 a e | ctx:4888 | sim:91 | sim |
| limites de `phi` | 0,02 a 0,98 | ctx:4888 | sim:91 (`logit` em ±4: 0,0180 a 0,9820) | sim, arredondado (D3) |
| períodos fora da verossimilhança; passo do gradiente | 8; 1e-4 | ctx:4888 | sim:95, sim:97 | sim |
| limiar de `sigma_xi` | 0,005 | ctx:4982 | sim:128 | sim |
| trajetórias de `s_b^2` | 4.000 de 28 períodos | ctx:4888 | sim:234 | sim |
| valor crítico normal | `z_{1-alfa/2}` | ctx:4316 | sim:28 (1,959964) | sim, truncado (D2) |
| variância que aproxima a inicialização difusa | 1e7; 1e4 na verossimilhança | não dá | dim:23, sim:95 | só código |
| sementes | 20261207; 20261208; 20261209; 7 | não lista (ctx:4892) | sim:211, res:277, res:300, sim:233 | só código |
| `kappa` do candidato mais fino | 4/9 (impresso 0,44) | ctx:4880, ctx:4860 | sim:201, res:193 | sim pela expressão; 0,44 literal diverge (D5, L3-M-005) |
| divisor da variância em `s_b^2` | 28 | "variância amostral" (ctx:4534); 1,20 (ctx:4532) | sim:234 | sim no número; a palavra diverge (D4) |
| versão de Python | 3.12 ou superior | declara 3.13 (ctx:4892); autora aceita "acima de 3.12" (apr:25) | — | ambiente registrado: 3.12.16 (D10) |

Números determinísticos impressos conferidos com o código antigo nesta rodada: Tabela 3.2 inteira (ctx:4600),
Tabela 3.3 (ctx:4798), coluna "Planejado" da Tabela 3.6 nas linhas 0,803; 0,863; 0,877; 0,579; 0,484; 0,835;
0,556 (ctx:4936-4960) e a linha 0,621, que depende de `s_b^2` simulado (recalculado: 0,6214).

## 5. Escolhas que o texto não determina, por programa

PRG3-01 a PRG3-04 têm código antigo: o que o texto não fixa (sementes, ordem dos sorteios, variância inicial,
médias e variâncias amostrais sorteadas diretamente em vez de unidade a unidade, detalhes de `proximo`) é o que
o código antigo faz e deve ser preservado; não há escolha nova.

PRG3-05:
1. Cada célula é a raiz de `variancia(...)` pela recursão, não a forma fechada.
2. Choques da linha de base nos valores do exemplo.
3. Coluna do número efetivo de vizinhos igual a `m - 1`.
4. Três casas decimais, vírgula decimal, só o ambiente tabular.
5. Arquivo `tabelas/tab_3_3_erros_padrao_grafo.tex`.

PRG3-06:
1. Conferência de (3.8): `pi` em {0,3; 0,5; 0,7}, desvios multiplicados por {0,5; 1; 3}, `n = 254`, `T = 28`,
   diferença relativa menor que 1e-6.
2. Piso: `|razão - 1| < 5e-6`.
3. Aproximação (3.13): `T` em {28, 56, 84, 112} e `n` em {100, 254, 300, 684}.
4. Sensibilidade: (254; 28) e os seis desenhos viáveis da fronteira variável.
5. Frações sorteadas: 1.000 sorteios, `SeedSequence(20261210)`; comparação com o texto por faixa.
6. `s_b^2` não arredondado, lido de `parte3_simulacao.json`.
7. `kappa` do candidato mais fino igual a 4/9 exato, pela expressão de ctx:4880 e por sim:201; a conta com 0,44
   literal é gravada ao lado, só para registro (L3-M-005 aberta).
8. Custos com `z_{0,98}`: `n_minimo` com `crit = z_{0,98}` e alvo 0,82.
9. Arredondamento de durações: teto e, depois, múltiplo de 7.
10. Arquivo `resultados/parte3_conferencias.json`.

PRG3-07:
1. Taxas condicionais pela razão entre a taxa conjunta e as marginais gravadas.
2. Diagnósticos gravados em cada um dos quatro cenários com hiperparâmetros estimados e também reunidos. Valor
   principal: convergência pelo mínimo e máximo dos quatro; frações e médias de `phi` nos cenários sem efeito. O
   relatório diz qual variante reproduz ctx:4982 (L3-M-008 aberta).
3. Resumos das fronteiras sobre os 14 pontos viáveis, pelos campos `erro_inicial`, `poder_inicial`, `c`,
   `erro_ls`, `poder_li`.
4. Doze poderes planejados: linhas da Tabela 3.6 com previsão, sem as duas de hiperparâmetros estimados;
   pertence se `|planejado - taxa| <= 1,96 ep`.
5. Estimativa média 0,144: `est_global_m5` em `grafo_H1`.
6. Arquivo `resultados/parte3_resumos.json`.

PRG3-08:
1. Biblioteca: Matplotlib (caixas, losangos e setas), sem dependência nova; ctx:4892 só diz que as figuras do
   capítulo usam Matplotlib.
2. Geometria (posição, tamanho, forma, fonte): Figura 3.1 com sete caixas em fila; Figura 3.5 em coluna vertical
   com losangos nas decisões; estilo e fontes de fig:24-30. O contexto não traz a imagem (L3-M-010).
3. Textos: os de ctx:4266-4294 e ctx:4656-4692, em arquivo de configuração; "ltro" e "ver- ica" lidos como
   "filtro" e "verifica" (ligadura perdida na exportação, ctx:4272 e ctx:4288).
4. Ligações da Figura 3.1: 1→2→…→7; "aceito" na seta 6→7; "não aceito: aumenta n ou T" sai do passo 6 e volta
   a ele (ctx:4654: a verificação é repetida); nota de interferência em caixa tracejada ao lado, sem seta.
5. Ligações da Figura 3.5: Entradas→a)→b)→c)→d)→decisão do erro; "sim"→decisão do poder; "sim"→desenho
   aceito→"Repete-se para cada T"; "não" do erro, com "recalibra", volta a b) (ctx:4654; res:238-247 refaz a
   atualização depois de recalibrar); "não" do poder→"Aumenta n", de onde saem "repete a verificação" para d) e
   "se n > n_max ou após oito verificações" para "Duração T inviável" (ctx:4654).
6. Cores: na Figura 3.5, a) e c) em lilás e b) e d) em laranja, tons claros de `ROXO` e `LARANJA` (fig:19); demais
   caixas em cinza neutro. Na Figura 3.1, todas neutras (a legenda de ctx:4296 não fala em cor).
7. Arquivos `figuras/fig_3_1_procedimento.pdf` e `figuras/fig_3_5_algoritmo.pdf`.
8. Conferência: teste automático dos textos e das cores; a semelhança com a figura impressa é conferida pela
   autora.

As justificativas estão em `inventario.json`.

## 6. Divergências entre texto e código antigo

Nenhuma altera número impresso. O código novo segue o código antigo em todas (regressão exata).

- D1. A equação (3.17) usa `z_{0,975}` (ctx:4622-4636); o código usa a constante 1,96 (res:250), também nas
  barras das figuras (fig:251, fig:353). Diferença de 3,6e-5 erros-padrão.
- D2. O valor crítico de partida e o piso da calibração são `Z_CRIT = 1,959964` (sim:28, res:243), truncado; o
  poder analítico usa `norm.ppf(1 - alfa/2)` (dim:37).
- D3. O texto limita a persistência a 0,02 e 0,98 (ctx:4888); o código limita `logit(phi)` a ±4 (sim:91), isto
  é, 0,0180 a 0,9820.
- D4. O texto chama `s_b^2` de "variância amostral" (ctx:4534); o código usa divisor 28 (sim:234), que dá 1,2033;
  com divisor 27 daria 1,2479. A autora respondeu "pode manter aquele que é o mais coerente com o texto" (apr:22).
  Mantido o divisor 28: reproduz os quatro números impressos que dependem dele, 1,20 (ctx:4532), 1,53 e 10.842
  (ctx:4472-4474) e 0,621 (ctx:4934); com 27 seriam 1,25; 1,55; 10.982 e 0,616. Resta no texto a palavra
  "amostral", que ctx:4888 não repete.
- D5. O texto imprime `kappa = 0,44` (ctx:4860) e dá a expressão `(m_cand - 1)/(m - 1)` com `m = 10` e
  `m_cand = 5` (ctx:4880), isto é, 4/9; o código usa 4/9 (sim:201, res:193). Recalculado: com 4/9, a equação
  (3.25) dá 44,70 e 16,93 (45 e 17 períodos, como em ctx:4860) e os poderes planejados 0,877; 0,484; 0,835
  (ctx:4954, ctx:4960); com 0,44 literal, 45,61 e 17,03 (46 e 18 períodos) e 0,875; 0,477; 0,827. A duração em
  semanas inteiras é 49 e 21 nos dois casos. A autora respondeu "mantem o kappa como no texto" (apr:21); como a
  leitura literal contraria números impressos e o código antigo, o código segue 4/9 e a lacuna L3-M-005 continua
  aberta. O sugestor aceita `--kappa-min 0.44` como entrada do usuário (dim:16, caso D de
  `kb/valores_referencia_parte3.json`), o que não muda.
- D6. Na comparação com 1,96 (Tabela 3.6), as réplicas sem efeito e com efeito de um mesmo cenário usam sementes
  diferentes (sim:215, sim:219-220); a soma do efeito às mesmas réplicas (ctx:4620) vale para o algoritmo das
  restrições (res:102, res:146). O texto não diz o contrário para a comparação.
- D7. Sem grafo, o código sorteia a contagem de tratados, as médias e as variâncias amostrais de cada grupo
  (sim:108-113), em vez de gerar cada unidade; o texto diz apenas que cada unidade recebe o tratamento com
  probabilidade 1/2 (ctx:4884). É equivalente em distribuição sob erros normais.
- D8. Com grafo, o desenho das fórmulas no algoritmo das restrições usa a forma fechada `4 sigma^2/(r T)`
  (res:196), não a recursão; a diferença relativa é da ordem de 1e-9 (`kb/valores_referencia_parte3.json`).
- D9. O custo com `c_d = 200` das Tabelas 3.2 e Figura 3.4 é calculado em `parte3_figuras.py` (fig:21, fig:105),
  porque a simulação chama `dimensiona` com `c_d = 0` (sim:193); a constante repete `C_D` de res:30.
- D10. O texto declara Python 3.13 (ctx:4892); `fluxo/ambiente.json` registra Python 3.12.16. A autora aceita
  "acima de 3.12" (apr:25): versão mínima 3.12, e a reprodução é exigida no ambiente registrado.
- D11. A Figura 3.5 mostra as duas decisões em sequência, erro tipo I e depois poder (ctx:4668-4670). O código
  testa as duas na mesma verificação e, quando ambas falham, recalibra e aumenta `n` no mesmo passo (res:256-259).
  O parágrafo de ctx:4654 descreve as duas correções sem dizer que são excludentes. O código novo segue o antigo;
  o fluxograma segue o texto.

## 7. Testes que decorrem da matemática

Identidades e casos-limite:

1. `poder_z(0) = alfa` (ctx:4338); `poder_z(q_ab) - poder = Phi(-q - z) = 9,6e-7` (ctx:4348); `q_ab(0,05; 0,80) =
   2,8015852181` (`kb/valores_referencia_parte3.json`); tolerância 1e-10.
2. Proposição 3.2.1: `variancia` com efeito constante igual a `sigma^2/[pi (1-pi) n T]` para `pi` em {0,3; 0,5;
   0,7} e três escalas dos choques; tolerância relativa 1e-6 ("seis casas decimais", ctx:4446).
3. Proposição 3.2.2: `variancia >= piso` para todo `n` testado e `T >= 2`; com `n = 10^9`, `|V/piso - 1| < 5e-6`
   em `T` = 14, 28, 56 (ctx:4500).
4. Equação (3.12): `n_minimo` devolve inviável exatamente nas durações com `T - 1 <= q^2 sigma_xi^2/[(1-phi)^2
   delta^2]` (= 13,95 no exemplo: 7 e 14 inviáveis, 21 viável; ctx:4594).
5. Proposição 3.3.1: `variancia` não crescente em `n` e em `T`; `poder` não decrescente; o `n` devolvido satisfaz
   a restrição e `n - passo` não; iterações + 2 <= `ceil(log2(2490)) + 2 = 14` (ctx:4586).
6. Custo: com `c_d = 0`, `J = n T` (ctx:4578); ótimo por menor custo e, no empate, menor `T` (dim:169).
7. Aproximação (3.13) abaixo da recursão, entre 3% e 17% na grade da escolha 3 de PRG3-06 (ctx:4518).
8. Solução relaxada: `n° = 318` e `T° = 36,2` (ctx:4594); a restrição (B.4) é ativa no ponto (ctx:5960).
9. Grafo: com regiões iguais, `variancia(alvo="global", regioes=r)` igual a `sigma^2/[pi (1-pi) r T]` a 1e-8
   relativo e independente de `n` (ctx:4792); `V_direto` igual à do caso sem grafo; `V_viz = N_ef V_direto` e
   `V_global = V_direto + V_viz` (ctx:4760).
10. Média harmônica: metade 2 e metade 18 dá 3,6; todos iguais a `k` dá `k` (ctx:4760).
11. Pior caso: `dimensiona` com `fator_pior_caso = f` igual a `dimensiona` com `delta f`; `kappa = (m_cand -
    1)/(m - 1)` limitado a 1 (ctx:4838, ctx:4880).
12. Equação (3.17): limites calculados para taxas conhecidas (0,04 e 0,82 com `R = 10.000` dão margens de cerca
    de 0,004 e 0,008; ctx:4696).
13. Filtro: `filtra` e `filtra_lote` dão o mesmo estado, covariância e verossimilhança; a covariância final do
    filtro com `H` fixa é a de `cov_final`; dimensões do estado 9, 10, 10, 11.
14. Gerador: padrão semanal de soma zero (ctx:4884); com choques nulos a linha de base é `10 + 0,03 t` mais o
    padrão; `exposicao` devolve a fração tratada entre as demais unidades do bloco (ctx:4884).
15. Contraste e média do período (B.1): a transformação tem determinante −1 e as variâncias de `e_t` e `u_t` são
    as do enunciado, com covariância nula (ctx:5794-5838).

Números determinísticos impressos:

16. Tabela 3.2 inteira (ctx:4600) e os ótimos `T = 7`, `n = 1.010` e `T = 42`, `n = 300` (ctx:4594).
17. Tabela 3.3 (ctx:4798).
18. Plano: `n_const = 254`, `n_var = 684`, poder 0,56 (ctx:4570); `T_grafo = 21`, poder 0,86 (ctx:4808);
    `T_robusto = 49` (ctx:4860).
19. Poderes planejados 0,803; 0,800; 0,556; 0,863; 0,877; 0,579; 0,484; 0,835 (ctx:4936-4960; ctx:4880).
20. `N* = 7.064` (ctx:4474), `N* = 1.766` e 17.660 (ctx:4778), 18 e 9 períodos (ctx:4778), 45 e 17 períodos
    (ctx:4860), `J = 23.520` e `J = 23.324` (ctx:4928), 2,05; 2,97; 12% (ctx:4696).
21. Todos os valores de `kb/valores_referencia_parte3.json`, tolerância 1e-8.

22. `kappa`: com 4/9, `ceil(N*/(200 f_min^2))` vale 45 (`rho_max = 1`) e 17 (`rho_max = 0,5`), como em ctx:4860;
    o mesmo teste registra que 0,44 literal daria 46 e 18 (D5).
23. `s_b^2` com a semente do código antigo: 1,2033 com divisor 28 (sim:233-234); arredonda para o 1,20 de ctx:4532.

Fluxogramas (PRG3-08), sem número a comparar:

24. Cada texto de ctx:4266-4294 aparece exatamente uma vez na Figura 3.1, e cada texto de ctx:4656-4692, na
    Figura 3.5 ("sim" e "não" duas vezes cada).
25. Na Figura 3.5, as caixas a) e c) têm a cor das expressões analíticas e b) e d), a da simulação (ctx:4694).
26. O programa grava os dois PDF sem ler arquivos de resultados e é determinístico (mesmos objetos de texto e
    mesmas posições em duas execuções).

Regressão contra o código antigo (mesmas sementes, poucas réplicas): os JSON de `parte3_simulacao` e
`parte3_restricoes` do código novo iguais aos do antigo, campo a campo, exceto `segundos`. As Tabelas 3.4 a 3.6
e os números das linhas ctx:4928 e ctx:4982 só são comparados com o texto na execução completa.

## 8. Lacunas (perguntas para a autora)

Respostas recebidas (apr:17-25) e o que cada uma mudou:

| Lacuna | Resposta da autora | Destino |
|---|---|---|
| L3-M-001 | "Todas as figuras o claude web que fez, o ideal seria ter um código em py para poder replicá-las." (apr:17) | encerrada: criado PRG3-08; Figuras 3.1 e 3.5 passam a `inferido_do_texto`. A falta da imagem de referência virou L3-M-010 |
| L3-M-002 | "sim" (apr:18) | encerrada: valem as expressões de ctx:4760 e ctx:4762 |
| L3-M-003 | "Nao se preocupe com esse código, podemos pular" (apr:19) | aberta, reduzida: lida como "a numeração não precisa ser resolvida"; nenhum cálculo é retirado |
| L3-M-004 | "o indice t é igualado a uma constante que mostra ser igual a todo intervalo de analise" (apr:20) | segunda metade encerrada (`tau_bar` é constante); a primeira metade não foi respondida |
| L3-M-005 | "mantem o kappa como no texto" (apr:21) | aberta: o código segue 4/9 (expressão de ctx:4880 e sim:201); ver D5 |
| L3-M-006 | "pode manter aquele que é o mais coerente com o texto" (apr:22) | encerrada: divisor 28, o único que reproduz os números impressos; ver D4 |
| L3-M-007 | "mesma resposta da 1." (apr:23) | encerrada: não há programa antigo; PRG3-06 e PRG3-07 seguem inferidos; sorteios e semente de ctx:4474 seguem como escolha |
| L3-M-008 | "nao sei responder" (apr:24) | aberta: PRG3-07 grava as três variantes |
| L3-M-009 | "pode ser acima de 3.12" (apr:25) | encerrada: Python 3.12 ou superior; ver D10 |

Lacunas abertas:

- L3-M-003 (ctx:4792; apr:19). Confirma que "pular" significa só não resolver a numeração, sem retirar cálculo? A
  expressão sem número de `V_G` com regiões (ctx:4780-4790), que ctx:4792, ctx:4850, ctx:4880 e ctx:6072 chamam
  de "equação (3.4)", é usada pelo código antigo na Figura 3.6 (fig:179), na coluna "Planejado" da Tabela 3.6
  (fig:212) e no desenho com grafo da Tabela 3.5 (res:196). Retirá-la mudaria esses resultados.
- L3-M-004 (ctx:4474). "do efeito tau não ser constante ao longo de todo o teste" contraria a hipótese da
  Proposição 3.2.1 (ctx:4428) e o fim do mesmo parágrafo. É "ser constante"? Não altera o código.
- L3-M-005 (ctx:4860; apr:21). "Como no texto" é a expressão de ctx:4880 (4/9, impresso 0,44) ou o valor 0,44
  literal? Com 0,44 literal, a equação (3.25) daria 46 e 18 períodos em vez dos 45 e 17 de ctx:4860, e os poderes
  planejados 0,875; 0,477; 0,827 em vez de 0,877; 0,484; 0,835 (ctx:4954, ctx:4960). O código segue 4/9.
- L3-M-008 (ctx:4982; apr:24). Os diagnósticos da máxima verossimilhança vêm das réplicas sem efeito, com efeito
  ou das duas? Os JSON da execução completa existem em algum lugar? Sem eles, as Tabelas 3.4 a 3.6 só são
  conferidas rodando de novo as execuções completas.
- L3-M-010 (ctx:4296; apr:17). Há os arquivos originais das Figuras 3.1 e 3.5 para referência de disposição,
  setas e cores? O contexto traz só os textos. E "todas as figuras" inclui as Figuras 3.2 a 3.9? Para elas já há
  código em Python (`legado/parte3/parte3_figuras.py`, citado em ctx:4892), que será migrado sem mudança;
  confirma que as figuras impressas são as desse programa (Figura 3.4 com a aparência "padrao", fig:120)?
