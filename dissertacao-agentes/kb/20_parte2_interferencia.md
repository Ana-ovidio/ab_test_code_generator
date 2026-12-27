# Parte 2 — Testes A/B com interferência (Capítulo 2 e Apêndice A)

Não há código antigo desta parte no repositório: os programas são inferidos do texto, a menos que a autora
forneça o pacote antigo em `legado/parte2/`. As equações do capítulo não são repetidas aqui: a fonte é o texto.

## Onde está no texto `[X]`

| Seção | Assunto |
|---|---|
| 2.1 | Visão geral e exemplo motivador (anel de quatro unidades) |
| 2.2 | Interferência no modelo linear simples: grafo e matriz de pesos, exposição, número efetivo de vizinhos, efeitos de interesse, variância dos estimadores, diferença de médias com grafo desconhecido, hipóteses |
| 2.3 | Interferência com tendência e sazonalidade: estimação com e sem o grafo |
| 2.4 | Interferência no modelo em espaço de estados: Extensões A (sem grafo, com $\pi_t$) e B (com grafo) |
| 2.5 | Interferência com efeito variável no tempo |
| 2.6 | Estudo de simulação |
| A.1 a A.12 | Demonstrações e contas do capítulo |

O capítulo tem 16 figuras e 18 tabelas, e o Apêndice A mais uma tabela (inventário do contexto). Várias
figuras e tabelas das Seções 2.2 a 2.5 vêm de exemplos pequenos (o anel, o Exemplo 2.2.1) ou de simulações
auxiliares, diferentes do estudo da Seção 2.6. O agente matemático classifica cada uma lendo o trecho.

## Simulações auxiliares da Seção 2.2 `[X]`

Na Subseção 2.2.8 (linha que antecede a Tabela 2.4): grafo com pesos $\exp(-r_{ij}^2/\ell)$, $\ell=0{,}05$,
normalizados por linha, com $1/\bar\chi\approx5{,}4$; "salvo indicação em contrário", sorteio de Bernoulli com
$p=0{,}5$, $\alpha=10$, $\tau^D=2$, $\tau^V=-1$, erros $\mathcal N(0,1)$ e 4 000 réplicas por cenário; a Tabela 2.5
usa as mesmas posições e 3 000 réplicas. O texto afirma que esses resultados podem ser reproduzidos com o
código que acompanha a dissertação. Os demais detalhes (número de unidades, posições, sementes) devem ser
lidos nas Subseções 2.2.8 e 2.2.9.

## O que o estudo de simulação fixa (Seção 2.6) `[X]`

Mecanismo gerador (2.6.2):
- A estrutura da Seção 1.5: $T=30$ dias, dia 1 segunda-feira, Poisson de média 400 (vezes 1,3 de sexta a
  domingo), $\sigma_\varepsilon=1{,}5$, o mesmo perfil semanal, $t_0=1$, os seis cenários DC, DN, DQ, EC, EN, EQ
  aplicados ao efeito direto, com $\bar\tau=0{,}25$.
- Grafo de cada dia: posições uniformes no quadrado unitário; pesos $M_{ij}=\exp(-r_{ij}^2/\ell)$ com
  $\ell=0{,}0025$, diagonal nula, normalização por linha (2.4); cerca de 6 vizinhos efetivos
  ($1/\bar\chi=6{,}0$, $1/\tilde\chi=6{,}1$).
- Métrica pela equação (2.44): a equação (1.87) mais $\tau^V\widetilde W_i$, com $\tau^V=-0{,}15$; efeito global
  de longo prazo $\bar\tau+\tau^V=0{,}10$.
- Desenho A: $W_i\sim$ Bernoulli(0,5) todos os dias. Desenho B: a cada dia sorteia-se $\pi_t\in\{0{,}2;0{,}8\}$
  com probabilidade 1/2, independente entre os dias, e depois $W_i\sim$ Bernoulli($\pi_t$).
- 12 combinações (6 cenários × 2 desenhos), 200 réplicas cada. A réplica $r=0,\dots,199$ usa a semente
  $1000+r$, da qual derivam quatro geradores independentes: linha de base; efeito direto; fração tratada;
  unidades (número de unidades, posições, sorteio do tratamento e erros).

Alvos (2.6.3): efeito direto e efeito global, no último dia e no longo prazo (Tabela 2.11); nos cenários de
novidade, o erro é calculado contra o valor verdadeiro da própria réplica.

Métodos (2.6.4, Tabela 2.13):

| Modelo | Sem vizinhança | Com grafo conhecido | Sem grafo, com $\pi_t$ (só desenho B) |
|---|---|---|---|
| Diferença de médias por dia | combinação dos $D_t$ | — | — |
| Regressão com tendência e sazonalidade | REG: eq. (1.13) | REG+G: eq. (2.25) | REG+π: eq. (2.31) |
| Espaço de estados, efeito constante | EE: eq. (1.47) | EE+G: Extensão B | EE+π: Extensão A |
| Espaço de estados, reversão à média | M3: eq. (1.78) | M3+G: eq. (2.43), Extensão B | M3+π: eq. (2.43), Extensão A |

- Diferença de médias por dia: contrastes $D_t$ com pesos inversos às variâncias
  $v_t=s^2_{0,t}/n_{0,t}+s^2_{1,t}/n_{1,t}$; variância da combinação $1/\sum_t v_t^{-1}$.
- Regressões por mínimos quadrados com intercepto, tratamento, tendência linear e seis indicadores de dia da
  semana; variância usual $\hat\sigma^2(X^\top X)^{-1}$; nas versões com termo de vizinhança, também a variância
  agrupada por dia, com as correções $T/(T-1)$ e $(N-1)/(N-k)$.
- Espaço de estados: versões sem vizinhança e com $\pi_t$ observam as duas médias diárias, com $\mathbf H_t$ das
  variâncias amostrais (1.48); versões com grafo observam os três coeficientes da regressão diária em
  $(1,W_i,\widetilde W_i)$, com $\mathbf H_t=\hat\sigma_t^2(X_t^\top X_t)^{-1}$ (Proposição 2.4.1).
- Modelos de efeito constante avaliados em DC e EC; versões M3, nos seis cenários.
- Hiperparâmetros por máxima verossimilhança com os 30 dias, L-BFGS-B com gradiente numérico; otimização nos
  logaritmos dos desvios-padrão, limitados a $[-12;1]$ ($[-12;0]$ para $\sigma_\xi$), e no logito de $\phi$,
  limitado a $[-4{,}6;4{,}6]$; valores iniciais $\sigma_\eta=0{,}1$, $\sigma_\zeta=0{,}01$, $\sigma_\omega=0{,}05$; nas
  versões M3, dois pontos de partida, $(\phi,\sigma_\xi)=(0{,}8;0{,}02)$ e $(0{,}5;0{,}05)$, ficando a solução de
  maior verossimilhança; inicialização difusa com média nula e variância $10^4$; os primeiros $\lceil m/p\rceil$
  dias fora da verossimilhança.

Medidas (2.6.5): no último dia, viés, REQM e cobertura do intervalo de 95%; no longo prazo, erro absoluto
mediano e cobertura. Quatro previsões teóricas, P1 a P4 (Tabela 2.14), contra as quais os resultados são
comparados; entre elas, o viés de $\lambda\tau^V\approx-0{,}043$ com $\lambda\approx0{,}29$ no desenho B.

Ambiente declarado: Python 3.13, NumPy 2.5, SciPy 1.18, Matplotlib 3.11; cerca de 40 minutos em dois núcleos
para a geração dos dados e os ajustes das 12 combinações.

## O que a Seção 2.6 não determina

A seção é detalhada. O agente matemático confere se ficam em aberto, por exemplo: como os quatro geradores são
derivados da semente; a ordem dos sorteios dentro do gerador das unidades; o valor de $\sigma_\omega$ verdadeiro
nos cenários (o perfil semanal é fixo); a tolerância do otimizador. O que ficar em aberto vai para
`nao_determinado_pelo_texto`.

## O que se sabe do pacote de código antigo `[T]`

Foi entregue em zip, em conversas anteriores, um pacote `simulacao/` com `modelo.py` (gerador e estimadores;
constantes `TAU_V`, `TAU_BAR`), `roda.py` (réplicas, retomável; grava `resultados/??_?_R200.json`),
`trajetorias.py`, `analisa.py` (`tabelas.json`, `medidas.csv`, `resumo_resultados.txt`), `numeros_texto.py`,
`figuras.py` e `texto/monta_texto.py`. Ordem: `roda.py 200` → `trajetorias.py` → `analisa.py` →
`numeros_texto.py` → `figuras.py`. Não está no repositório. Se a autora o colocar em `legado/parte2/`, ele
passa a ser a referência de como os números foram calculados e valem as regras de migração.

## Ligação com os dados reais `[D]`

Nos dados reais a fração tratada é fixa em 50% e as unidades são novas a cada dia: só os métodos do desenho A
se aplicam, com a região usada como grafo (interferência dentro da região-dia).
