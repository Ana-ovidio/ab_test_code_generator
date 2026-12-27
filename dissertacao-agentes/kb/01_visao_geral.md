# Visão geral da dissertação

## Do que trata

Dissertação de mestrado em Modelagem Computacional (LNCC) sobre a estimação do efeito causal em testes A/B
quando a métrica tem tendência e sazonalidade e quando há interferência entre unidades experimentais. `[D]`
O tratamento é genérico: o texto não é sobre uma empresa, embora a aplicação prevista use dados de dois
experimentos do iFood. `[D]`

## Estrutura do texto de contexto atual `[X]`

A versão de 21/12/2026 (`contexto/dissertacao_AnaOvidio.md`) tem três capítulos e dois apêndices. Não tem
ainda introdução, referencial teórico nem capítulo de dados reais.

| Parte do fluxo | No texto | Seções | Estudo de simulação |
|---|---|---|---|
| `parte1` | Capítulo 1, "Testes A/B sem interferência: modelos, exemplos e simulação" | 1.1 a 1.5 | Seção 1.5 |
| `parte2` | Capítulo 2, "Testes A/B com interferência: modelos, exemplos e simulação", e Apêndice A | 2.1 a 2.6; A.1 a A.12 | Seção 2.6 |
| `parte3` | Capítulo 3, "Dimensionamento do experimento", e Apêndice B | 3.1 a 3.6; B.1 a B.7 | Seção 3.6 (e Subseção 3.3.1) |
| `reais` | ainda não escrito | — | — |

A ligação entre parte e capítulo está em `kb/partes.json`. Se a numeração mudar (por exemplo, com a entrada da
introdução e do referencial antes destes capítulos), basta editar esse arquivo e rodar
`python ferramentas/preparar.py`.

O texto é uma exportação em Markdown: os títulos de seção são títulos Markdown; figuras e tabelas aparecem
pela legenda ("Figura 3.4: …", "Tabela 1.7: …"), sem nome de arquivo; as equações aparecem em texto corrido com
o número ao fim da linha, "(3.15)"; símbolos com acento ou índice podem vir separados (por exemplo "τ D" para
$\tau^D$, "ˆτ" para $\hat\tau$). Linhas como "3.6. ESTUDO DE SIMULAÇÃO 99" são cabeçalhos de página.

## O que o texto diz sobre o código `[X]`

- Capítulo 2, Seção 2.2: "Os resultados podem ser reproduzidos com o código que acompanha esta dissertação."
- Seção 2.6: os programas, os resultados de cada réplica e as figuras acompanham a dissertação; estudo
  implementado em Python 3.13 com NumPy 2.5 e SciPy 1.18, figuras com Matplotlib 3.11; cerca de 40 minutos em
  dois núcleos para as 12 combinações.
- Seção 3.6: simulação em Python 3.13 com NumPy 2.5 e SciPy 1.18, figuras com Matplotlib 3.11; os programas
  `parte3_dimensiona.py`, `parte3_restricoes.py`, `parte3_simulacao.py` e `parte3_figuras.py` e as sementes dos
  geradores acompanham a dissertação.

## Fora do escopo

- Parte 3 como processo de decisão de Markov, decisão sequencial e regras de parada antecipada: substituída por
  otimização do tamanho de amostra. `[D]`
- Aprendizado por reforço: só como trabalho relacionado no referencial. `[D]`
- A autora decidiu, em dez/2026, retirar a interferência que se propaga entre períodos e a seção final sobre
  grafo desconhecido. `[D]` O que entra no repositório é o que está no texto atual: se um tema não aparece no
  texto de contexto, não se implementa; se aparece (por exemplo, o Apêndice A.7, "Modelo com realimentação"),
  o agente matemático decide pelo texto se há algo a calcular.

## Regras do texto que afetam o código

- Figuras geradas por código, todas no mesmo estilo; paleta roxo `#5B48A8`, laranja `#E0782A`, cinza `#555555`
  e cinza-claro `#BDBDBD`; vírgula decimal nos eixos; PDF com fontes embutidas (`pdf.fonttype = 42`). `[C]`
- Tabelas em LaTeX com `booktabs`, vírgula decimal escrita como `{,}`, só o ambiente `tabular` (legenda e
  rótulo ficam no texto). `[C]`
- Cada figura da metodologia deve apontar para o código que a gerou. `[D]`
- Cada capítulo de simulação deve ter um fluxograma dos programas e uma tabela com máquina e tempo de
  execução. `[D]`
- A autora escreve o texto em LaTeX no Overleaf, com um arquivo por capítulo. `[D]` Os agentes não editam o
  texto: `contexto/` é só leitura.
