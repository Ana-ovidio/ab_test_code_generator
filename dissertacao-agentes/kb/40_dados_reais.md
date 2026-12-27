# Aplicação a dados reais

Ainda não existe código nem texto para esta parte. `[D]` Este arquivo reúne o que a autora declarou. Tudo o que
não estiver aqui é lacuna: perguntar, não supor.

## O que se sabe `[D]`

- São dois experimentos do iFood, plataforma brasileira de entrega de refeições, e podem ser citados:
  1. algoritmo de busca do aplicativo: compara configurações de busca;
  2. restaurantes classificados como "super": maior destaque na página inicial do aplicativo em relação aos demais.
- Divisão fixa de 50% para cada grupo, sem liberação gradual e sem regiões ou períodos com outra fração.
- A cada dia chegam unidades novas: as unidades não são as mesmas ao longo dos dias.
- É possível segmentar por região. A região é usada como grafo: interferência dentro da região-dia.
- Os dados já estão com a autora e não são públicos. Ficam fora do repositório, lidos de uma pasta local.
- A execução sobre os dados reais leva cerca de dois dias (estimativa da autora).
- O capítulo deve conter a receita para replicação, os resultados e a discussão.
- Os valores de planejamento da Parte 3 (desvios, persistência, MDE) devem ser calibrados nesses dados.

## Consequências para o método

- Com 50/50 fixo só é possível ajustar os modelos em que a divisão se mantém a mesma. Os desenhos com fração
  variável (Extensão A da Parte 2, desenho B das simulações) não se aplicam aos dados reais. `[D]`
- Com 50/50 fixo e sem grafo, o efeito de vizinhança não é identificado; com a região como grafo, a
  identificação vem da variação realizada do sorteio dentro de cada região-dia (argumento da Seção 3.4 do texto). `[T]`
- Como as unidades são novas a cada dia, a forma agregada por período (médias e variâncias por grupo e, com
  grafo, coeficientes por período) é a entrada natural do filtro.

## Desenhos de análise já discutidos (proposta, sem decisão registrada) `[?]`

Em outubro/2026 foram sugeridos três desenhos para o capítulo: estudo semissintético (injetar um efeito
conhecido na linha de base real), teste A/A real (efeito verdadeiro nulo) e teste A/B real (diagnósticos, sem
verdade conhecida). Não há registro de que a autora os tenha adotado. Perguntar antes de implementar.

## Regras de sigilo (valem para todos os agentes)

1. Os arquivos ficam em `dados/reais/`, que está no `.gitignore` e bloqueado para leitura pelos agentes em
   `.claude/settings.json`. Nenhum agente abre, imprime ou copia linhas desses arquivos.
2. O formato dos dados é conhecido apenas por `fluxo/esquema_dados_reais.md`, gerado pela autora com
   `python ferramentas/esquema_dados.py` (só nomes de colunas, tipos e contagens) e completado por ela com o
   significado de cada coluna.
3. O código de leitura é desenvolvido e testado com dados sintéticos no mesmo formato, gerados por um programa
   do repositório. A execução sobre os dados reais é feita pela autora.
4. Programas que leem os dados reais só gravam resultados agregados (estimativas, variâncias, contagens por
   período e grupo). Registros de execução não contêm valores individuais.
5. Nomes de colunas, identificadores e valores dos dados reais não entram em mensagens de commit, pareceres,
   testes nem exemplos.

## O que o construtor pode entregar sem ver os dados

- Leitor que valida o esquema (colunas obrigatórias, tipos, grupos, datas) e falha com mensagem clara.
- Agregação por período e grupo (e por região-período) para o formato de entrada dos estimadores.
- Gerador de dados sintéticos no mesmo esquema, para testes.
- Programa de análise que aplica os estimadores das Partes 1 e 2 e a calibração da Parte 3, com registro de
  execução (máquina, início, fim, sementes, versão do código).
- Programa de figuras e tabelas no mesmo estilo das demais partes.

O mapeamento entre as colunas reais e as variáveis do modelo ($Y$, $W$, período, região) depende do esquema e
de decisão da autora. Sem `fluxo/esquema_dados_reais.md` completo, a parte `reais` não começa.
