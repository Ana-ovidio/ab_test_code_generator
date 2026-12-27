# Parte 1 — Testes A/B sem interferência (Capítulo 1)

Não há código antigo desta parte no repositório: os programas são inferidos do texto. Este arquivo diz onde
está cada coisa, o que o estudo de simulação fixa e o que ele deixa em aberto. As equações do capítulo não são
repetidas aqui: a fonte é o texto.

## Onde está no texto `[X]`

| Seção | Assunto | O que pode exigir código |
|---|---|---|
| 1.1 | Teste A/B simples: modelo linear, estimador, variância | 1.1.6, exemplo numérico ilustrativo |
| 1.2 | Tendência e sazonalidade determinísticas (Frisch–Waugh–Lovell) | 1.2.3, exemplo numérico ilustrativo |
| 1.3 | Tendência e sazonalidade como variáveis aleatórias: espaço de estados, agregação por grupo, filtro de Kalman, estimação dos hiperparâmetros | 1.3.5, exemplo numérico do filtro (Tabelas 1.2 e 1.3, Figuras 1.2 e 1.3) |
| 1.4 | Efeito do tratamento variável no tempo | — |
| 1.5 | Estudo de simulação | Tabelas 1.5 a 1.8, Figuras 1.4 a 1.6 |

O capítulo tem 6 figuras, 8 tabelas e 86 equações numeradas (inventário do contexto). Os exemplos numéricos
das Seções 1.1.6, 1.2.3 e 1.3.5 não foram resumidos nesta base `[?]`: o agente matemático os lê no texto.

## O que o estudo de simulação fixa (Seção 1.5) `[X]`

Estrutura comum (1.5.1):
- $T=30$ dias; unidades por dia com distribuição de Poisson de média 400, multiplicada por 1,3 de sexta-feira a
  domingo; cada unidade tratada com probabilidade 1/2; cada observação é uma unidade distinta.
- Métrica pela equação (1.87): $Y_{it}=\mu_t+\gamma_t+\tau_tW_i+\varepsilon_{it}$, com $\sigma_\varepsilon=1{,}5$.
- Perfil semanal fixo, de soma nula, de segunda a domingo: $(-1{,}0;-1{,}2;-0{,}9;-0{,}4;0{,}7;1{,}7;1{,}1)$; $t_0=1$.

Fatores (1.5.2), seis cenários (Tabela 1.5):

| Cenário | Linha de base | Efeito (sempre $\bar\tau=0{,}25$) |
|---|---|---|
| DC, DN, DQ | determinística, $\mu_t=10+0{,}03\,(t-1)$ | C: constante; N: novidade, $d_1=0{,}30$, $d_{t+1}=0{,}8\,d_t+\xi_t$, $\sigma_\xi=0{,}02$; Q: queda linear, $\tau_t=\bar\tau+0{,}30\max\{0,1-(t-1)/14\}$ |
| EC, EN, EQ | estocástica, tendência linear local com $\mu_1=10$, $\nu_1=0{,}03$, $\sigma_\eta=0{,}30$, $\sigma_\zeta=0{,}01$ | as mesmas três trajetórias |

Modelos e medidas (1.5.3):
- Efeito constante (cenários DC e EC): diferença de médias, equação (1.5); regressão com
  $\mathbf Z=[\mathbf 1\;\mathbf t\;\mathbf S]$ e variância (1.40); espaço de estados na forma agregada (1.47).
- Versões dinâmicas (todos os cenários): M1, efeito por período (1.70); M2, decaimento exponencial (1.71), com
  $\phi$ por mínimos quadrados perfilados na grade $\{0{,}02;0{,}04;\dots;0{,}98\}$; M2c, igual com $W_i-p_t$;
  M3, espaço de estados com reversão à média (1.78).
- No espaço de estados: $\mathbf H_t$ fixada pelas variâncias amostrais de cada grupo; demais hiperparâmetros,
  inclusive $\phi$ em M3, por máxima verossimilhança com os dados até o dia $d$, a partir de vários valores
  iniciais; inicialização difusa aproximada por $\kappa=10^4$; cinco primeiros períodos fora da
  log-verossimilhança.
- 200 repetições por cenário; 400 para os modelos com $\tau$ constante; mesmas sementes em todos os cenários.
- Medidas no último dia: para $\tau_{30}$, viés, REQM e cobertura do intervalo de 95%; para os modelos com
  $\tau$ constante, também a razão entre a média das variâncias estimadas e a variância empírica; para
  $\bar\tau$, erro absoluto mediano, proporção de repetições com erro absoluto acima de 0,10 e cobertura.

Procedimento (1.5.4): gera-se a realização completa; para cada dia $d$, ajusta-se cada modelo só com os dias 1
a $d$ (isso alimenta as figuras, com a primeira repetição de cada cenário); nas repetições que alimentam as
tabelas, os modelos são ajustados só com os 30 dias.

## O que a Seção 1.5 não determina `[X]`

Pontos que o trecho lido não fixa. O agente matemático confirma no restante do capítulo e, se continuarem em
aberto, registra-os em `nao_determinado_pelo_texto`, com a escolha proposta:

- os valores das sementes (o texto diz apenas "sementes distintas" e "mesmas sementes em todos os cenários");
- quantos e quais são os "vários valores iniciais" da otimização da verossimilhança;
- os limites da otimização e a parametrização dos hiperparâmetros (a Seção 2.6.4 fixa esses detalhes para o
  estudo do Capítulo 2; não está dito que o Capítulo 1 usou os mesmos);
- a ordem dos sorteios dentro de cada realização.

Sem as sementes e a ordem dos sorteios originais, os números das Tabelas 1.6 a 1.8 não saem idênticos: a
comparação é estatística (`ferramentas/compativel_mc.py`), com a execução completa.

## Informação de fora do texto

- O Capítulo 2 afirma repetir os seis cenários desta seção com a semente $1000+r$ na réplica $r$ e quatro
  geradores independentes (Seção 2.6.2). `[X]` Se o código antigo da Parte 2 for fornecido, ele mostra como os
  cenários comuns foram gerados lá.
- Existiram programas desta parte entregues em conversas anteriores (simulação fatorial dos seis cenários;
  exemplo numérico do filtro; `refazer_figuras.py` do artigo do EAMC, que redesenha figuras a partir de CSV
  extraídos de PDF). `[T]` Nenhum está no repositório. Se a autora os fornecer em `legado/parte1/`, passam a
  valer as regras de migração.
- Um protótipo de setembro/2026 (`ab_sim`, com sazonalidade de Fourier e $T\in\{28,84,168\}$) usava outro
  desenho e não corresponde a este estudo. `[T]` Não usar como referência.
