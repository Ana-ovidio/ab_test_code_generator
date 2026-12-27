# Notação e termos

A notação definitiva é a do texto de contexto. Esta tabela reúne o que foi visto em versões anteriores do texto
`[T]` e no código antigo da Parte 3 `[C]`; serve de guia de leitura. O agente matemático confirma cada símbolo
em `contexto/` e registra o que divergir. No texto exportado, índices e acentos podem aparecer separados da
letra: "τ D" é $\tau^D$, "τ V" é $\tau^V$, "ˆτ" é $\hat\tau$, "¯τ" é $\bar\tau$, "˜︂W" é $\widetilde W$, "σ2 ε" é
$\sigma^2_\varepsilon$.

## Símbolos

| Símbolo | Significado | Origem |
|---|---|---|
| $Y_{it}$, $Y_i$ | métrica da unidade $i$ (observada no período $t$) | `[T]` |
| $W_i\in\{0,1\}$ | indicador de tratamento da unidade | `[T]` |
| $n$, $n_0$, $n_1$ | unidades (por período, na Parte 3), no controle e no tratamento | `[T]` `[C]` |
| $T$ | número de períodos do experimento (dias) | `[T]` `[C]` |
| $N=nT$ | total de unidades | `[C]` |
| $\pi$ | fração tratada (1/2 nos exemplos e nos dados reais) | `[T]` `[D]` |
| $\tau$ | efeito do tratamento (constante) | `[T]` |
| $\tau_t$, $\bar\tau$ | efeito no período $t$ e efeito de longo prazo | `[T]` |
| $\phi$, $\xi_t$, $\sigma_\xi$ | persistência e choque do efeito: $\tau_{t+1}=\bar\tau+\phi(\tau_t-\bar\tau)+\xi_t$ | `[T]` `[C]` |
| $d_t=\tau_t-\bar\tau$ | desvio do efeito em relação ao longo prazo (Parte 1) | `[T]` |
| $\mu_t$, $\nu_t$ | nível e inclinação da tendência linear local | `[T]` `[C]` |
| $\gamma_t$ | componente sazonal, período $s=7$ | `[T]` `[C]` |
| $\eta_t,\zeta_t,\omega_t$ | choques de nível, inclinação e sazonalidade, desvios $\sigma_\eta,\sigma_\zeta,\sigma_\omega$ | `[T]` |
| $\varepsilon_{it}$, $\sigma_\varepsilon$ | erro individual e seu desvio-padrão dentro do grupo-dia | `[T]` `[C]` |
| $\boldsymbol\alpha_t$ | vetor de estados | `[T]` |
| $\mathbf{T}$, $\mathbf{R}$, $\mathbf{Q}$ | transição, seleção dos choques e covariância dos choques | `[T]` `[C]` |
| $\mathbf{c}_{it}$, $\mathbf{C}_t$ | vetor de observação da unidade e matriz de observação agregada | `[T]` `[C]` |
| $\mathbf{H}_t$ | covariância do erro das observações agregadas | `[T]` `[C]` |
| $v_t$, $F_t$, $K_t$, $P_t$ | inovação, sua variância, ganho de Kalman e covariância do estado | `[T]` `[C]` |
| $\mathbf{Z}=[\mathbf{1}\;\mathbf{t}\;\mathbf{S}]$, $\mathbf{M}_Z$ | regressores de tendência e sazonalidade e projeção no complemento ortogonal | `[T]` |
| $R^2_{W\mid Z}$ | coeficiente de determinação da regressão de $W$ sobre $Z$ | `[T]` |
| $\mathbf{G}$, $g_{ij}$ | grafo ponderado normalizado por linha | `[T]` |
| $\widetilde W_i=\sum_j g_{ij}W_j$ | exposição: fração tratada entre as vizinhas | `[T]` `[C]` |
| $N^{\mathrm{ef}}=1/\sum_j g_{ij}^2$ | número efetivo de vizinhos | `[T]` `[C]` |
| $\tau^D,\tau^V,\tau^G$ | efeito direto, de vizinhança e global, com $\tau^G=\tau^D+\tau^V$ | `[T]` `[C]` |
| $\pi_t$, $p_t$ | fração tratada planejada e proporção realizada no período | `[T]` |
| $\lambda$ | contaminação: parcela da variação do tratamento que vem da diferença entre períodos (Parte 2) | `[T]` |
| $\kappa$ | fator de atenuação do efeito de vizinhança com grafo candidato | `[T]` `[C]` |
| $\delta$ | efeito mínimo detectável (MDE) usado no planejamento | `[T]` `[C]` |
| $\alpha$, $1-\beta$ | nível de significância e poder | `[T]` `[C]` |
| $q_{\alpha\beta}=z_{1-\alpha/2}+z_{1-\beta}$ | soma dos quantis | `[T]` `[C]` |
| $c$ | valor crítico calibrado por simulação (parte de 1,96) | `[T]` `[C]` |
| $J(n,T)=c_u\,nT+c_d\,T$ | custo do desenho | `[T]` `[C]` |
| $r$, $m$ | regiões por período e tamanho da região-período | `[C]` |
| $\rho$, $\rho_{\max}$, $\kappa_{\min}$, $f_{\min}$ | parcela do efeito transmitida pelos vizinhos, seus limites e $f_{\min}=1-\rho_{\max}(1-\kappa_{\min})$ | `[T]` `[C]` |

## Termos obrigatórios (decisões da autora)

- "linha de base" para $\mu_t+\gamma_t$ (não "baseline" no texto da dissertação). `[D]`
- "choque" ou "perturbação do estado" para os termos aleatórios das equações de estado; "inovação" só para o erro
  de previsão do filtro, $v_t$; "ruído" ou "erro" para a equação de observação. `[D]`
- "série" é a série temporal de valores agregados da métrica, uma por grupo. `[D]`
- "aleatorizado", não "randomizado". `[D]`
- Nomes dos modelos da Parte 1: M1 (diferença de médias), M2 (regressão com tendência e sazonalidade), M2c (M2 com
  $W_i$ centrado pela proporção de tratados no dia), M3 (espaço de estados). `[T]`

## Conflitos de notação conhecidos

Devem ser tratados no código por nomes de variável sem ambiguidade e apontados no parecer do matemático.
Os itens abaixo vêm de versões anteriores `[T]`: confirmar no texto atual.

1. $T$ é o número de períodos e $\mathbf{T}$ é a matriz de transição. No código antigo da Parte 3, `T` é usado
   para as duas coisas (`sis["T"]` e o argumento `T`). `[C]` No código novo: `n_periodos` e `transicao`.
2. $\lambda$ é a contaminação na Parte 2 e, em uma versão da Parte 1, a inclinação do efeito. `[T]`
3. $\rho$ da Parte 3 (parcela transmitida pelos vizinhos) colidia com o $\rho$ de um modelo SAR da Parte 2; a
   autora apontou o conflito e não se sabe qual símbolo ficou. `[?]`
4. $\kappa$ é o fator de atenuação (Partes 2 e 3) e também a variância da inicialização difusa aproximada
   ($\kappa=10^4$) na descrição da simulação da Parte 1. `[T]`
5. Versões antigas usaram $K_t$ para o vetor de observações e para o ganho, e $Z_t$ para a matriz de
   observação. `[T]` A versão unificada usa $\mathbf{c}_{it}$ e $\mathbf{C}_t$.
6. $\tilde e_i$ e $e_t$ foram apontados como símbolos próximos demais na Parte 2. `[T]`

## Convenções do código antigo da Parte 3 `[C]`

- Vetor de estados: `[mu, nu, gama_t, …, gama_{t-s+2}, efeito(s), (tau_V)]`, com `s = 7`.
- Dimensão do estado: 9 (efeito constante, sem grafo), 10 (efeito variável, sem grafo), 10 (constante, com
  grafo), 11 (variável, com grafo).
- Efeito variável: dois estados, `tau_t` e `tau_bar`; o alvo `"tau"` é `tau_bar` (efeito de longo prazo).
- Observações sem grafo: médias do controle e do tratamento no período. Observações com grafo: intercepto,
  coeficiente de `W` e coeficiente da exposição, estimados por mínimos quadrados em cada período.
- Inicialização difusa aproximada por variância inicial `1e7` (`1e4` dentro da máxima verossimilhança).
- Atualização de covariância na forma de Joseph, seguida de simetrização.
