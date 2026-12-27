# legado/

Contexto opcional: código antigo, exatamente como gerou figuras, tabelas e números já escritos na dissertação.
O fluxo funciona sem ele, inferindo os programas do texto. A diferença é o que se consegue garantir:

- com o código antigo de uma parte, o código novo é uma migração e precisa reproduzir os mesmos números
  (mesmas sementes, mesma ordem dos sorteios);
- sem ele, os programas são reconstruídos a partir do texto, o que o texto não fixa vira escolha registrada, e
  os resultados de Monte Carlo são conferidos estatisticamente, não número a número.

| Pasta | Conteúdo | Situação |
|---|---|---|
| `parte1/` | simulação dos seis cenários e exemplo numérico do filtro de Kalman | vazia |
| `parte2/` | pacote `simulacao/` do capítulo de interferência | vazia |
| `parte3/` | `parte3_dimensiona.py`, `parte3_simulacao.py`, `parte3_restricoes.py`, `parte3_figuras.py` | completa |

Para acrescentar código antigo de uma parte, copie os arquivos para a pasta dela e rode
`python ferramentas/preparar.py`. Os agentes leem e executam estes programas, mas não os alteram.
