# Parte 3 (Capítulo 3): o que mudar no texto

Gerado em 25/12/2026, a partir da execução completa de 24/12/2026
(`python -m abssm parte3 tudo --perfil completo --processos 8`, commit `1528dc6`).

As linhas citadas são as da exportação `dissertacao-agentes/contexto/dissertacao_AnaOvidio.md`. No seu arquivo
de trabalho as linhas são outras: procure pelo trecho entre aspas na coluna "Como está".

Os números novos vêm de `dissertacao-agentes/resultados/parte3_restricoes.json` e
`dissertacao-agentes/resultados/parte3_resumos.json`.

## Resumo

| Onde | Trocas |
|---|---|
| Tabela 3.5 | 2 linhas (5 números) |
| Parágrafo da linha 4928 | 8 números |
| Parágrafo da linha 4982 | 1 faixa |
| Parágrafo da linha 4892 | versão do Python |
| Figura 3.8 | substituir o arquivo |

Nada muda nas Tabelas 3.2, 3.3, 3.4 e 3.6 nem no parágrafo da linha 4932: todos os números coincidem com a
execução.

## 1. Tabela 3.5 (linha 4904)

Só mudam duas linhas. O arquivo `dissertacao-agentes/tabelas/tab_3_restricoes_cenarios.tex` traz a tabela
inteira já com os números novos, se preferir copiar de lá.

| Linha da tabela | Coluna | Como está | Como fica |
|---|---|---|---|
| Hiperparâmetros estimados, T = 28 | Erro tipo I (fórmulas, 1,96) | 0,136 (0,008) | 0,135 (0,008) |
| Hiperparâmetros estimados, T = 56 | (n, T) do desenho aceito | (500; 56) | (502; 56) |
| Hiperparâmetros estimados, T = 56 | Erro tipo I do desenho aceito | 0,033 [0,044] | 0,025 [0,035] |
| Hiperparâmetros estimados, T = 56 | Poder do desenho aceito | 0,863 [0,842] | 0,869 [0,848] |

As outras colunas dessas duas linhas não mudam: (684; 28), 3,16, "nenhum desenho aceito", (190; 56),
0,076 (0,006) e 2,73.

Em LaTeX, as duas linhas ficam:

```latex
Hiperparâmetros estimados, $T=28$ & (684; 28) & 0{,}135 (0{,}008) & 3{,}16 & \multicolumn{3}{c}{nenhum desenho aceito} \\
Hiperparâmetros estimados, $T=56$ & (190; 56) & 0{,}076 (0{,}006) & 2{,}73 & (502; 56) & 0{,}025 [0{,}035] & 0{,}869 [0{,}848] \\
```

## 2. Parágrafo "Com hiperparâmetros conhecidos, todos os desenhos foram aceitos…" (linha 4928)

| # | Como está | Como fica |
|---|---|---|
| 2.1 | "o limite inferior do poder, entre 0,812 e **0,824**" | "entre 0,812 e **0,823**" |
| 2.2 | "o erro tipo I simulado é de **0,136** em 28 períodos, de 0,092 em 42 e de 0,076 em 56" | "é de **0,135** em 28 períodos, de 0,092 em 42 e de 0,076 em 56" |
| 2.3 | "com n = **4.774**, o limite inferior do poder ficou em **0,797**" | "com n = **4.698**, o limite inferior do poder ficou em **0,796**" |
| 2.4 | "o desenho com n = **500** e c = 2,73 foi aceito na segunda verificação, com erro tipo I de **0,033** e poder de **0,863**" | "o desenho com n = **502** e c = 2,73 foi aceito na segunda verificação, com erro tipo I de **0,025** e poder de **0,869**" |
| 2.5 | "O seu custo é J = **39.200**" | "O seu custo é J = **39.312**" |

Observações:

- **2.1:** a execução dá 0,8234514, que arredonda para 0,823. Esse número não depende do otimizador, então a
  origem do 0,824 pode ser outra (a suspeita do agente matemático, sem confirmação, é arredondamento em duas
  etapas: 0,82345 → 0,8235 → 0,824). De todo modo, o valor que a execução sustenta é 0,823.
- **2.3:** o "0,797" a trocar é o da frase sobre T = 42. O outro "0,797" do mesmo parágrafo ("o poder, entre
  0,797 e 0,808") está certo e fica como está.
- **2.5:** 39.312 = 502 × 56 + 200 × 56.

Frases do mesmo parágrafo que conferi e continuam valendo com os números novos, sem alteração:

- "nenhum desenho foi aceito em três verificações" e "o aumento seguinte ultrapassaria nmax" (T = 42: três
  verificações, parada pelo limite de n, que é 5.000).
- "foi aceito na segunda verificação" e "Como houve duas verificações…" (T = 56: duas verificações).
- "diante de J = 23.968 do desenho de 56 períodos da Tabela 3.4, que usa n = 228".
- "apenas com mais do que o dobro de unidades por período" (502 contra 228).
- valores críticos 3,16, 3,23 e 2,73.

## 3. Parágrafo da comparação com o valor crítico de 1,96 (linha 4982)

| Como está | Como fica |
|---|---|
| "o otimizador registrou convergência em **98,6% a 99,5%** das réplicas" | "em **99,0% a 99,6%** das réplicas" |

A faixa nova é o mínimo e o máximo dos quatro cenários de 800 réplicas: 99,125% e 99,375% sem novidade (sem
efeito e com efeito), 99,625% e 99,0% com novidade. Os outros números do parágrafo (0,159, 0,196, 36%, 43%,
0,28, 0,31, 0,09, 0,11, 0,35, 0,56, 0,144 e os demais) coincidem com a execução.

## 4. Versão do Python (linha 4892)

| Como está | Como fica |
|---|---|
| "A simulação foi programada em Python **3.13** com NumPy 2.5 e SciPy 1.18, e as figuras, com Matplotlib 3.11." | "em Python **3.12** com NumPy 2.5 e SciPy 1.18, e as figuras, com Matplotlib 3.11." |

A execução de 24/12/2026 usou Python 3.12.16, NumPy 2.5.5, SciPy 1.18.1 e Matplotlib 3.11.2 (está no
`manifesto.json` de cada etapa em `dissertacao-agentes/resultados/parte3/`). Como os números do texto passam a
ser os dessa execução, a versão declarada precisa ser a dela. A frase parecida do Capítulo 2 (linha 4080) é de
outro estudo e não entra aqui.

Na mesma linha, o texto cita os programas `parte3_dimensiona.py`, `parte3_restricoes.py`,
`parte3_simulacao.py` e `parte3_figuras.py`. Esses são os nomes do código antigo; no repositório novo o
comando é `python -m abssm parte3 …`. Se o que vai acompanhar a dissertação é o repositório novo, vale ajustar
a frase. É decisão sua.

## 5. Figuras

### Substituir: Figura 3.8

Use `dissertacao-agentes/figuras/fig_3_restricoes.pdf`. A legenda (linha 4926) não muda. O que muda no desenho:

- **Hiperparâmetros estimados, T = 56, desenho aceito:** o ponto do erro tipo I vai de 0,033 para 0,025 e o do
  poder, de 0,863 para 0,869. É a diferença visível.
- **Hiperparâmetros estimados, T = 28, fórmulas com 1,96:** o ponto do erro tipo I vai de 0,136 para 0,135.
  Não se percebe a olho, mas o arquivo novo é o coerente com a Tabela 3.5.

### Sem mudança de dados: Figuras 3.2, 3.3, 3.4, 3.6, 3.7 e 3.9

As Figuras 3.2, 3.3, 3.4, 3.6 e 3.7 são determinísticas, e a Figura 3.9 é desenhada dos mesmos resultados da
Tabela 3.6, que coincide inteira com o texto. Não é preciso trocar. Ressalva: ninguém comparou essas figuras a
olho com as impressas, porque a exportação do texto não traz as imagens. Se quiser um conjunto só, todas estão
em `dissertacao-agentes/figuras/`.

### Decisão sua: Figuras 3.1 e 3.5 (fluxogramas)

As figuras atuais do texto foram feitas fora do repositório. Agora existe versão gerada por código:
`fig_3_1_procedimento.pdf` e `fig_3_5_algoritmo.pdf`, na mesma pasta. Trocar só se você aprovar o desenho. Na
Figura 3.5, o acento de "Poder" na caixa d) encosta na linha de cima.

| Figura | Arquivo em `dissertacao-agentes/figuras/` | Ação |
|---|---|---|
| 3.1 | `fig_3_1_procedimento.pdf` | decidir |
| 3.2 | `fig_3_poder_mde.pdf` | manter |
| 3.3 | `fig_3_variancia.pdf` | manter |
| 3.4 | `fig_3_fronteira.pdf` | manter |
| 3.5 | `fig_3_5_algoritmo.pdf` | decidir |
| 3.6 | `fig_3_grafo_conhecido.pdf` | manter |
| 3.7 | `fig_3_grafo_candidato.pdf` | manter |
| 3.8 | `fig_3_restricoes.pdf` | **substituir** |
| 3.9 | `fig_3_simulacao.pdf` | manter |

## 6. Pontos de redação a conferir (não vêm da execução)

Estes dois estão no parágrafo da linha 4474 e dependem do que você quis dizer. Não são troca obrigatória.

1. **"a variância calculada com frações sorteadas ficou entre 0,1% e 0,5% acima do valor da equação (3.8)".**
   Com 1.000 sorteios, a média é 0,28% e o máximo é 0,64%. Se a frase fala da média, está certa. Se fala do
   menor e do maior valor, o máximo não confere e a frase precisa de ajuste.
2. **"do efeito τ não ser constante ao longo de todo o teste".** O agente matemático perguntou se o correto é
   "ser constante", já que a equação (3.8) é a do efeito constante. Não altera nenhum número.

## 7. Depois de alterar o texto

1. Exporte a versão nova da dissertação e coloque em `dissertacao-agentes/contexto/`, no lugar da atual.
2. Peça uma nova rodada do fluxo (`/fluxo-dissertacao parte3 construir`). O validador compara de novo a
   execução com o texto. Com as trocas das Seções 1 a 4, as três pendências bloqueantes (P3-VAL-002, 003 e 004)
   deixam de ter diferença a apontar.
