# Lacunas conhecidas

O que nem o texto de contexto nem esta base dizem. Lacuna é pergunta para a autora; não impede o fluxo, salvo
na parte `reais`. O que é só detalhe de implementação ausente do texto não é lacuna: é escolha registrada em
`nao_determinado_pelo_texto`. A autora responde editando este arquivo.

## Texto

| Id | Pergunta | Por que importa |
|---|---|---|
| L0-01 | Quando a introdução e o referencial entrarem, os capítulos atuais 1 a 3 mudam de número? | Basta atualizar `kb/partes.json`; o código usa `parte1`, `parte2`, `parte3`. |
| L0-02 | As Figuras 3.1 e 3.5 (fluxogramas) e os esquemas do Capítulo 2 foram desenhados por código? Com qual ferramenta? | O código antigo da Parte 3 não os gera. Por padrão ficam como `sem_calculo` e o repositório não os recria. |

## Parte 1

| Id | Pergunta | Por que importa |
|---|---|---|
| L1-01 | Existe o código que gerou as Tabelas 1.6 a 1.8 e as Figuras 1.4 a 1.6? | Sem ele os programas são inferidos do texto e os números só podem ser conferidos estatisticamente. |
| L1-02 | Quais sementes e quais valores iniciais da otimização foram usados na Seção 1.5? | O texto não os lista. |
| L1-03 | Existe o programa do exemplo numérico do filtro (Seção 1.3.5)? | Gera as Tabelas 1.2 e 1.3 e as Figuras 1.2 e 1.3. |

## Parte 2

| Id | Pergunta | Por que importa |
|---|---|---|
| L2-01 | O pacote antigo `simulacao/` pode ser colocado em `legado/parte2/`? | O texto diz que os programas e os resultados de cada réplica acompanham a dissertação; com ele a reprodução é exata. |
| L2-02 | Os resultados por réplica (`resultados/??_?_R200.json`) estão guardados? | Permitem conferir tabelas sem rodar de novo os cerca de 40 minutos. |

## Parte 3

| Id | Pergunta | Por que importa |
|---|---|---|
| L3-01 | Os arquivos `parte3_simulacao.json` e `parte3_restricoes.json` da execução completa estão guardados? Em que máquina e em quanto tempo rodaram? | São a fonte das Tabelas 3.4 a 3.6 e da tabela de execução; o texto não informa o tempo. |
| L3-02 | O endereço `gitlab.com/lncc-group/use-llm-api`, citado para a revisão da Seção 3.6, contém código desta dissertação? | Se contiver, é mais uma fonte de código antigo. |

## Dados reais

| Id | Pergunta | Por que importa |
|---|---|---|
| LR-01 | Qual é a unidade experimental de cada experimento (usuário, sessão, restaurante, pedido)? | Define $i$ e o que é "unidade nova a cada dia". |
| LR-02 | Qual é a métrica $Y$ de cada experimento e em que unidade? | Define o alvo da estimação. |
| LR-03 | Qual é o período (dia?) e quantos períodos tem cada experimento? Há período anterior ao teste? | Define $T$ e $t_0$. |
| LR-04 | Como a região é definida e quantas regiões há por dia? | Define o grafo. |
| LR-05 | Quais análises entram no capítulo: A/B real, A/A, semissintético? Quais modelos e quais alvos (direto, global)? | Define o escopo do código. |
| LR-06 | O que pode aparecer no texto: valores absolutos da métrica ou só efeitos relativos? | Sigilo dos dados. |
| LR-07 | Formato dos arquivos (CSV, Parquet), um arquivo por experimento? | Leitor de dados. |

## Repositório

| Id | Pergunta | Por que importa |
|---|---|---|
| LG-01 | O repositório será público? Em qual endereço? | Licença, e o que pode ser registrado no histórico. |
| LG-02 | Nome do pacote Python (a base propõe `abssm`). | Importações e CLI. |
| LG-03 | Qual versão mínima de Python e quais versões de NumPy, SciPy e Matplotlib fixar? | A base registra Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1 e Matplotlib 3.11.2 como o ambiente em que os códigos antigos rodaram. |
