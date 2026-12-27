# legado/parte3/

Os quatro programas do capítulo de dimensionamento, na versão de dezembro/2026.

| Programa | Uso |
|---|---|
| `parte3_dimensiona.py` | `python parte3_dimensiona.py --delta 0.10 --sigma 1.5` (sugestor) e biblioteca dos demais |
| `parte3_simulacao.py` | `python parte3_simulacao.py [--reps 10000] [--reps-emv 800] [--reps-grafo 4000]` |
| `parte3_restricoes.py` | `python parte3_restricoes.py [--reps 10000] [--reps-emv-cal 2000] [--reps-emv 1000]` |
| `parte3_figuras.py` | `python parte3_figuras.py [--resultados resultados] [--saida figuras] [--tabelas tabelas]` |

Ordem: simulação, restrições, figuras. Na montagem deste pacote os quatro foram executados de ponta a ponta com
poucas réplicas (só para conferir o funcionamento) e produziram as 7 figuras, as 4 tabelas e os 4 arquivos de
resultados descritos em `kb/30_parte3_dimensionamento.md`. Os valores determinísticos estão em
`kb/valores_referencia_parte3.json`.
