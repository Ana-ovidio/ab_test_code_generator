# Parte 3 — Dimensionamento do experimento (Capítulo 3 e Apêndice B)

O código antigo desta parte está completo em `legado/parte3/` e foi executado de ponta a ponta na montagem desta
base. O texto cita os quatro programas pelo nome (Seção 3.6). O que vem do código está marcado `[C]`; o que foi
conferido no texto de contexto, `[X]`.

## Onde está no texto `[X]`

| Seção | Assunto |
|---|---|
| 3.1 | Poder, significância e efeito mínimo detectável |
| 3.2 | Poder no modelo em espaço de estados sem interferência: 3.2.1 efeito constante, 3.2.2 efeito variável |
| 3.3 | Problema de otimização e método de solução; 3.3.1 restrições verificadas por simulação |
| 3.4 | Dimensionamento com grafo conhecido |
| 3.5 | Dimensionamento com grafo desconhecido |
| 3.6 | Estudo de simulação |
| B.1 a B.7 | Demonstrações do capítulo |

## Ideia da parte

Antes da coleta, decide-se quantas unidades por período ($n$) e quantos períodos ($T$) o teste terá. O
planejamento é um problema de otimização: minimizar o custo $J(n,T)=c_u\,nT+c_d\,T$ sujeito a erro tipo I de no
máximo 0,05 e poder de pelo menos 0,80. `[X]` As duas restrições são impostas aos limites do intervalo de
confiança de 95% das taxas simuladas, equação (3.17), e o problema com restrições simuladas é o (3.18). `[X]`
A exigência de que a restrição esteja na própria simulação é da autora. `[D]`

O algoritmo da Subseção 3.3.1 (Figura 3.5), para cada duração $T$: a) ponto de partida $n^{(0)}=n^*(T)$ com
$c=z_{1-\alpha/2}$; b) calibração: $R$ réplicas sem efeito, e $c$ passa a ser o quantil $1-\alpha_c$ de $|Z|$,
nunca abaixo de $z_{1-\alpha/2}$; c) atualização: menor $n$ com poder analítico de pelo menos $1-\beta_c$ para
esse $c$; d) verificação com réplicas independentes; se o erro tipo I falha, recalibra; se o poder falha,
aumenta $n$ (ou $T$ em uma semana, quando $n$ é fixo); a duração é inviável se $n$ passa de $n_{\max}$ ou após
oito verificações. `[X]` `[C]`

## Resultados analíticos

| Resultado | Fórmula | Conferência |
|---|---|---|
| Poder do teste z bilateral | $\Phi(\theta-z)+\Phi(-\theta-z)$, com $\theta=\delta/\sqrt V$ e $z=z_{1-\alpha/2}$ ou o valor crítico $c$ | `[C]` `poder_z` |
| Soma dos quantis | $q_{\alpha\beta}=z_{1-\alpha/2}+z_{1-\beta}=2{,}8016$ para $\alpha=0{,}05$ e poder 0,80 | `[C]` `q_ab` |
| MDE | $q_{\alpha\beta}\sqrt{V(n,T)}$ (dividido pelo fator de pior caso, quando houver) | `[C]` `dimensiona` |
| Efeito constante | $V=\sigma_\varepsilon^2/[\pi(1-\pi)N]$; com $\pi=1/2$, $V=4\sigma_\varepsilon^2/(nT)$; não depende das variâncias da tendência e da sazonalidade (Proposição 3.2.1) | `[X]` e `[C]`: a recursão dá 0,001265466816 para $n=254$, $T=28$; a fórmula, 0,001265466817 |
| Efeito variável AR(1) | piso de variância $\sigma_\xi^2/[(T-1)(1-\phi)^2]$, que só a duração reduz (Proposição 3.2.2) | `[T]`; no código, o piso do MDE é `q * sx / ((1 - phi) * sqrt(T - 1))` `[C]` |
| Grafo conhecido, efeito global | $V=4\sigma_\varepsilon^2/(rT)$: o poder depende de regiões × períodos | `[C]`: a recursão dá 0,004285714284 para $r=100$, $T=21$; a fórmula, 0,004285714286 |
| Grafo candidato | efeito detectável multiplicado por $f_{\min}=1-\rho_{\max}(1-\kappa_{\min})$; a amostra é multiplicada por $1/f_{\min}^2$ (Figura 3.7) | `[X]` `[C]` `fator_pior_caso` |
| Atenuação com região candidata menor | $\kappa=(m_{\text{cand}}-1)/(m-1)$, limitado a 1 | `[C]` (`kappa_fino = (5-1)/(10-1)`) |

Conferências entre texto e código antigo `[X]` `[C]`:

- Tabela 3.2 (menor $n$ por duração e custo com $c_u=1$, $c_d=200$): os valores do texto, $n^*(T)$ = 1.010, 506,
  338, 254, 202, 170, 146, 128 com efeito constante e 1.680, 684, 418, 300, 232, 190 com efeito variável
  (durações 7 e 14 inviáveis), e os custos, são exatamente os do código antigo
  (`kb/valores_referencia_parte3.json`, casos A e B).
- Tabela 3.3 (erros-padrão planejados com $r=100$, $T=21$): o texto traz 0,021; 0,062; 0,065 para regiões de
  10 unidades e 0,015; 0,064; 0,065 para regiões de 20; `variancia(..., alvo=..., regioes=100)` devolve 0,0207;
  0,0621; 0,0655 e 0,0146; 0,0638; 0,0655. Nenhum programa antigo grava essa tabela em arquivo.
- Seção 3.4: com grafo conhecido, 100 regiões e efeito global 0,20, o código devolve $T^*=21$ e poder 0,863, o
  "planejado" da Tabela 3.6.

## Valores de planejamento dos exemplos `[C]`

Definidos em `legado/parte3/parte3_simulacao.py`. A Seção 3.6 do texto traz os mesmos valores `[X]`:

| Constante | Valor | Significado |
|---|---|---|
| `SIGMA` | 1,5 | desvio-padrão dentro do grupo-dia |
| `SIG_BASE` | (0,10; 0,005; 0,05) | choques de nível, inclinação e sazonalidade |
| `MU1`, `NU1` | 10,0; 0,03 | nível e inclinação iniciais |
| `SAZ` | (−0,8; −1,2; −1,0; −0,4; 0,4; 1,4; 1,6) | padrão semanal, soma zero |
| `DELTA`, `ALFA`, `PODER` | 0,10; 0,05; 0,80 | MDE, significância, poder |
| `PHI`, `SIG_XI`, `D0` | 0,7; 0,04; 0,30 | persistência e choque do efeito; desvio inicial (novidade) |
| `R_REG`, `M_REG` | 100; 10 | regiões por dia e tamanho da região-dia |
| `TAU_D`, `TAU_V` | 0,10; 0,10 | efeito direto e de vizinhança (global 0,20) |
| `Z_CRIT` | 1,959964 | valor crítico normal |
| `C_U`, `C_D` (em `parte3_restricoes.py`) | 1,0; 200,0 | custo por unidade e por dia |
| `N_MIN`, `N_MAX`, `PASSO` | 20; 5000; 2 | limites e passo da busca em $n$ |
| grade de $T$ | 7, 14, …, 56 | semanas inteiras |

Atenção: o padrão semanal `SAZ` da Parte 3 é diferente do perfil semanal das Partes 1 e 2, e os desvios dos
choques também. Não unificar: cada parte reproduz os valores do seu capítulo.

## Programas, entradas e saídas `[C]`

| Programa | O que faz | Lê | Grava |
|---|---|---|---|
| `parte3_dimensiona.py` | funções de poder, sistema, variância planejada e otimização; também é o sugestor de linha de comando | — | saída no terminal |
| `parte3_simulacao.py` | Monte Carlo da Seção 3.6: erro tipo I e poder nos tamanhos calculados pelas fórmulas, com e sem grafo | `parte3_dimensiona` | `resultados/parte3_simulacao.json`, `resultados/parte3_simulacao.csv` |
| `parte3_restricoes.py` | dimensionamento com as duas restrições verificadas por simulação; calibra o valor crítico $c$ | `parte3_dimensiona`, constantes e funções de `parte3_simulacao` | `resultados/parte3_restricoes.json` |
| `parte3_figuras.py` | figuras em PDF e tabelas `.tex` | os dois JSON acima | 7 figuras, 4 tabelas, `resultados/parte3_previsto.json` |

Ordem de execução: `parte3_simulacao.py` → `parte3_restricoes.py` → `parte3_figuras.py`.

Réplicas padrão: simulação `--reps 10000 --reps-emv 800 --reps-grafo 4000`; restrições `--reps 10000
--reps-emv-cal 2000 --reps-emv 1000`. Sementes: `SeedSequence(20261207)` na simulação; `20261208` (fronteiras e
cenários) e `20261209` (hiperparâmetros estimados) nas restrições; `default_rng(7)` para a dispersão da linha de
base. O texto diz que as sementes acompanham a dissertação, mas não as lista `[X]`; estão só no código `[C]`. O tempo da
execução completa não aparece no texto nem foi registrado `[?]`.

### Mapa figura/tabela do texto → função geradora `[X]` `[C]`

A correspondência foi feita pela legenda do texto e pelo conteúdo de cada função. O agente matemático a
reconfirma ao montar o inventário.

| No texto | Arquivo gerado | Função em `parte3_figuras.py` | Dados de entrada |
|---|---|---|---|
| Figura 3.1 (procedimento de dimensionamento) | — | nenhuma: fluxograma, sem cálculo | — |
| Figura 3.2 (distribuição sem efeito e com efeito igual ao MDE) | `figuras/fig_3_poder_mde.pdf` | `fig_poder_mde()` | nenhum |
| Figura 3.3 (MDE em função da amostra) | `figuras/fig_3_variancia.pdf` | `fig_variancia(res)` | `parte3_simulacao.json` (`parametros`) |
| Figura 3.4 (solução do problema (3.15)) | `figuras/fig_3_fronteira.pdf` | `fig_fronteira(res)` | `parte3_simulacao.json` (`plano`) |
| Figura 3.5 (algoritmo com restrições simuladas) | — | nenhuma: fluxograma, sem cálculo | — |
| Figura 3.6 (poder com o grafo conhecido) | `figuras/fig_3_grafo_conhecido.pdf` | `fig_grafo_conhecido(res)` | `parte3_simulacao.json` (`parametros`) |
| Figura 3.7 (fator $1/f_{\min}^2$) | `figuras/fig_3_grafo_candidato.pdf` | `fig_grafo_candidato()` | nenhum |
| Figura 3.8 (fórmulas com 1,96 × desenho aceito) | `figuras/fig_3_restricoes.pdf` | `fig_restricoes(res2)` | `parte3_restricoes.json` |
| Figura 3.9 (comparação com o valor crítico de 1,96) | `figuras/fig_3_simulacao.pdf` | `fig_simulacao(res)` | `parte3_simulacao.json` (`cenarios`) e `previsoes(res)` |
| Tabela 3.1 (entradas do dimensionamento) | — | nenhuma: tabela de texto | — |
| Tabela 3.2 | `tabelas/tab_3_fronteira.tex` | `tabelas(res, pasta)` | `parte3_simulacao.json` |
| Tabela 3.3 | — | nenhuma função grava; os valores saem de `variancia()` | — |
| Tabela 3.4 | `tabelas/tab_3_restricoes_fronteira.tex` | `tabelas_restricoes(res2, pasta)` | `parte3_restricoes.json` |
| Tabela 3.5 | `tabelas/tab_3_restricoes_cenarios.tex` | `tabelas_restricoes(res2, pasta)` | `parte3_restricoes.json` |
| Tabela 3.6 | `tabelas/tab_3_simulacao.tex` | `tabelas(res, pasta)` | `parte3_simulacao.json` |

`resultados/parte3_previsto.json` é gravado por `previsoes(res)`. As Figuras 3.1 e 3.5 são fluxogramas e não
têm programa no código antigo `[?]`.

### Cenários da simulação (`parte3_simulacao.py`)

Sem grafo, $T=28$: `const_H0`, `const_H1`; `var_flut_H0/H1` e `var_novid_H0/H1` (efeito variável sem e com
novidade), cada um também com sufixo `_emv` (hiperparâmetros estimados por máxima verossimilhança);
`var_flut_H1_nconst` (efeito variável analisado com a amostra do efeito constante). Com grafo: `grafo_H0`,
`grafo_H1` (metade do efeito pelos vizinhos), `grafo_H1_viz` (todo o efeito pelos vizinhos), com regiões
candidatas de tamanho 5, 10 e 20; `grafo_H1_viz_rob` (candidato mais fino, duração de pior caso).

Análises por réplica: `m1` (diferença das médias agregadas), `m3_const` (espaço de estados com efeito
constante), `m3_var` (efeito variável com hiperparâmetros conhecidos), `m3_var_emv` (hiperparâmetros
estimados), `global_m5/m10/m20` e `direto_m5/m10/m20`.

Plano calculado pelas fórmulas (determinístico): `n_const = 254`, `n_var = 684`, `T = 28`, `T_grafo = 21`,
`T_robusto = 49`, `kappa_fino = 0,4444`, `poder_const_em_var = 0,5564`.

### Procedimento com restrições (`parte3_restricoes.py`)

Um desenho $(n,T,c)$ só é aceito se, em uma amostra de réplicas independente da calibração, o limite superior
de 95% do erro tipo I simulado é ≤ α e o limite inferior de 95% do poder simulado é ≥ poder. Passos: partir das
fórmulas com $c=1{,}96$; calibrar $c$ como o quantil $1-\alpha_c$ de $|z|$ em réplicas sem efeito (nunca abaixo
de 1,96); recalcular o desenho com $c$ e poder-alvo interno; verificar em réplicas novas; se o erro excede,
recalibrar; se o poder falta, aumentar $n$ (ou $T$ em 7, no caso com grafo). Alvos internos: $\alpha_c=0{,}04$ e
poder 0,82; com hiperparâmetros estimados, 0,025 e 0,86. Cenários: fronteiras `constante` e `variavel` para
cada $T$ da grade; `novidade`; `grafo_conhecido`; `grafo_fino_pior_caso`; `grafo_grosso`; `emv_T28`, `emv_T42`,
`emv_T56`.

Máxima verossimilhança dos cinco hiperparâmetros (três desvios da linha de base, $\phi$ e $\sigma_\xi$):
L-BFGS-B em escala logarítmica (logística para $\phi$), limites `[(-9,1)]*3 + [(-4,4), (-9,1)]`, partida
`log(0,05; 0,01; 0,10)`, `logit(0,5)`, `log(0,02)`, oito primeiros períodos fora da verossimilhança, variância
inicial `1e4`, gradiente numérico com passo `1e-4`.

## Valores de referência para regressão

`kb/valores_referencia_parte3.json` guarda saídas determinísticas do código antigo (quantis, dimensões do
estado, variâncias e as quatro tabelas do sugestor). O código novo deve reproduzi-las com tolerância `1e-8`.
`python ferramentas/referencia_parte3.py --conferir` recalcula e compara. Resumo dos ótimos:

| Caso | Comando do sugestor | Ótimo |
|---|---|---|
| A | `--delta 0.10 --sigma 1.5` | $n^*=1010$, $T^*=7$, total 7070, poder 0,800 |
| B | `--delta 0.10 --sigma 1.5 --efeito variavel --phi 0.7 --sig-xi 0.04 --custo-dia 200` | $n^*=300$, $T^*=42$, total 12600, poder 0,801; $T=7$ e $T=14$ inviáveis |
| C | `--delta 0.20 --sigma 1.5 --regioes 100 --alvo global` | $n^*=200$, $T^*=21$, poder 0,863; $T=7$ e $T=14$ inviáveis |
| D | `--delta 0.20 --sigma 1.5 --regioes 200 --alvo global --kappa-min 0.44 --rho-max 1.0` | $n^*=400$, $T^*=49$, poder 0,827; $T\le42$ inviável |

Os resultados de Monte Carlo (Tabelas 3.4 a 3.6) dependem de sementes e do número de réplicas. Como o código
antigo desta parte existe, a execução completa do código novo com as mesmas sementes deve reproduzir as tabelas
do texto; em execução reduzida o validador confere só o funcionamento.

Réplicas do texto (Seção 3.6) `[X]`: 10.000 por amostra, com $\alpha_c=0{,}04$ e $1-\beta_c=0{,}82$; com
hiperparâmetros estimados, 2.000 na calibração, 1.000 em cada verificação, no máximo quatro verificações,
$\alpha_c=0{,}025$ e $1-\beta_c=0{,}86$; na comparação com 1,96, 10.000 sem grafo, 4.000 com grafo e 800 com
hiperparâmetros estimados. São os mesmos valores do código antigo `[C]`.
