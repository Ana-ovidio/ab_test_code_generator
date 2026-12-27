# Requisitos do repositório, arquitetura-alvo e padrões de engenharia

## Requisitos declarados pela autora `[D]`

1. Repositório estruturado em módulos, que roda no computador dela, com registro de execução (logs).
2. Os dados do iFood não ficam no repositório nem se tornam públicos.
3. Cada capítulo de simulação terá um fluxograma dos programas e uma tabela com a máquina e o tempo de
   execução. O registro de cada rodada deve gravar máquina, início, fim, sementes e réplicas, para que a tabela
   saia dele sem trabalho manual.
4. Cada figura da metodologia aponta para o código que a gerou.
5. O que é novo na dissertação precisa de detalhe suficiente para ser entendido e replicado.
6. As figuras são geradas por código, todas no mesmo estilo.

## Princípio central: o texto decide; com código antigo, migrar; sem ele, inferir e declarar

A entrada do fluxo é o texto da dissertação. O que o repositório precisa conter é inferido dele: cada figura,
tabela e número calculado do texto precisa de um programa que o produza. Há dois casos.

Com código antigo em `legado/` (hoje, só a Parte 3). O código novo é uma reorganização do antigo, e não uma
nova implementação. A prova é um teste de regressão: mesma entrada e mesma semente, mesma saída.

- A ordem das chamadas ao gerador de números aleatórios é preservada na migração.
- Os valores de planejamento saem do código e vão para arquivos de configuração, com os mesmos valores.
- O código antigo fica intocado em `legado/`. Os agentes não o editam.

Sem código antigo (Partes 1 e 2, salvo se a autora fornecer). O programa é inferido do texto.

- Implementa-se exatamente o que o texto descreve, e cada função cita a equação ou a seção que implementa.
- Tudo o que o texto não determina e o programa precisa (sementes, ordem dos sorteios, valores iniciais não
  listados, tolerâncias, detalhes numéricos) é uma escolha de implementação. Cada escolha é registrada, com
  justificativa, no inventário (`nao_determinado_pelo_texto`) e em `docs/escolhas_de_implementacao.md`. Nenhuma
  escolha é apresentada como se viesse do texto.
- Quando o texto fixa um detalhe em outra parte para a mesma situação (por exemplo, os limites do otimizador
  na Seção 2.6.4), usar esse detalhe é uma escolha legítima, desde que registrada como escolha, com a linha.
- Os números de Monte Carlo não saem idênticos aos do texto. A comparação é estatística, pela regra fixa de
  `ferramentas/compativel_mc.py`, e só com o perfil completo. Grandezas determinísticas (fórmulas, exemplos
  numéricos sem sorteio) devem coincidir com o texto no arredondamento impresso.

Nos dois casos: uma diferença em relação a um número relatado na dissertação nunca é resolvida em silêncio.
Vira pendência bloqueante, com o número do texto, o número obtido e a causa provável, para decisão da autora.
O texto não é alterado pelos agentes.

## Arquitetura-alvo (proposta para o ponto de controle com a autora)

O nome do pacote e os detalhes podem mudar na aprovação da especificação; a divisão de responsabilidades não.

```
src/abssm/                     pacote instalável (pip install -e .)
  nucleo/                      o que as três partes compartilham
    sistema.py                 matrizes do modelo em espaço de estados (transição, choques, observação, alvos)
    kalman.py                  filtro (um caso e em lote), verossimilhança, recursão de covariância
    poder.py                   quantis, poder do teste z, MDE
    emv.py                     máxima verossimilhança dos hiperparâmetros
  parte1/                      geradores dos seis cenários, estimadores M1, M2, M2c, M3, estudo de simulação
  parte2/                      exposição e grafo, estimadores com interferência, estudo de simulação
  parte3/                      dimensionamento, simulação, restrições
  reais/                       leitura com validação de esquema, agregação, análise, dados sintéticos de teste
  figuras/                     estilo único (paleta, fontes, vírgula decimal) e uma função por figura
  infra/
    configuracao.py            leitura e validação dos arquivos de configuração
    registro.py                logs e manifesto de execução
    sementes.py                criação e derivação das sementes
    es.py                      leitura e gravação de resultados (JSON, CSV, tabelas em LaTeX)
  cli.py                       ponto de entrada: python -m abssm <parte> <etapa> [--perfil rapido|completo]
configs/                       um arquivo por parte, com os valores de planejamento e os perfis de execução
tests/                         unitários (identidades do texto), regressão (contra legado/), fumaça (perfil rápido)
docs/
  fluxogramas/                 um fluxograma por parte (Mermaid), gerado a partir das etapas da CLI
  mapa_figuras.md              Figura/Tabela do texto -> comando, função, arquivos de entrada e de saída
  escolhas_de_implementacao.md o que o texto não determina e o que foi escolhido, por programa
  execucao.md                  tabela de máquina e tempo, gerada dos manifestos
resultados/ figuras/ tabelas/  saídas (resultados fora do controle de versão)
contexto/ legado/ kb/ fluxo/ ferramentas/ dados/    já existentes; os agentes não alteram contexto/, legado/ e kb/
```

## Registro de execução (manifesto)

Cada etapa executada grava `resultados/<parte>/<etapa>/manifesto.json` com: comando e argumentos, perfil,
configuração usada (cópia), sementes, número de réplicas, início, fim, duração, descrição da máquina (mesmos
campos de `ferramentas/ambiente.py`), versão do Python e dos pacotes, identificação da versão do código
(`git rev-parse HEAD` e se havia alterações não registradas) e a lista de arquivos gravados com soma de
verificação. O log em texto vai para `resultados/<parte>/<etapa>/execucao.log`, com o módulo `logging`.

## Perfis de execução

- `rapido`: poucas réplicas, termina em minutos; serve para testar o encadeamento. Os números não são os da
  dissertação e ninguém os compara com o texto.
- `completo`: réplicas e sementes do capítulo. É o único perfil cujos números podem ser comparados com o texto.
  Execuções longas são retomáveis (gravam resultados parciais e pulam o que já existe).

## Padrões de engenharia (o que o revisor cobra)

Nomes
- Nomes em português, sem acento, que dizem a unidade ou o papel: `n_periodos`, `var_efeito`, `desvio_erro`.
- Nada de `T` para duas coisas, nem `l`, `a`, `P` soltos fora de trechos curtos que citam a equação.

Funções e módulos
- Uma função, uma responsabilidade; geração de dados, estimação, medição e gravação ficam separadas.
- Funções numéricas são puras: recebem parâmetros e gerador aleatório, devolvem valores; não leem arquivos
  nem variáveis globais. Entrada e saída ficam em `infra/` e na CLI.
- Sem `lambda` atribuído a nome, sem várias instruções na mesma linha com `;`, sem `sys.path.insert`.
- Estruturas com campos fixos viram `dataclass` (por exemplo, o sistema e o desenho), não dicionários soltos.
- Cada função que implementa uma equação cita o rótulo dela na docstring: `Implementa eq:dim_mde.`

Reprodutibilidade
- Toda aleatoriedade vem de `numpy.random.Generator` criado a partir de semente registrada; nunca
  `numpy.random.seed` nem gerador global.
- Dependências com versão fixada em `pyproject.toml`; a versão usada entra no manifesto.
- Mesma entrada, mesma semente, mesma saída, com qualquer número de processos.

Erros e validação
- Entradas validadas na fronteira (configuração, arquivos de dados), com mensagem que diz o que corrigir.
- Nada de `except` genérico que esconde a causa; nada de valor sentinela silencioso em resultado numérico sem
  registro no log.

Testes
- Unitários para identidades do texto (por exemplo: variância com efeito constante igual a
  $4\sigma_\varepsilon^2/(nT)$; soma de um ciclo sazonal igual ao choque; estimativa com médias igual à
  estimativa com dados individuais).
- Regressão contra `legado/`, onde existir, com sementes fixas, e contra `kb/valores_referencia_parte3.json`.
- Onde o programa foi inferido: testes das grandezas determinísticas contra os números impressos no texto.
- Fumaça: cada etapa da CLI roda no perfil rápido e grava os arquivos esperados.

Figuras e tabelas
- Um módulo de estilo; cores `#5B48A8`, `#E0782A`, `#555555`, `#BDBDBD`; vírgula decimal; `pdf.fonttype = 42`.
- Cada figura e tabela é gravada com nome que traz o número do texto (por exemplo `fig_3_4_fronteira.pdf`), ou,
  na Parte 3, com o nome que o código antigo já usa. O mapa em `docs/mapa_figuras.md` liga número e arquivo.

Controle de versão
- Um registro (commit) local por rodada do fluxo, com mensagem que cita as pendências resolvidas. Nunca enviar
  para servidor remoto (`git push`): isso é decisão da autora.
- `dados/`, `resultados/` e `kb/.indice/` ficam fora do controle de versão.

## O que não é motivo de pendência

Preferências sem efeito em correção, reprodutibilidade ou leitura (ordem de importações, aspas, comprimento de
linha dentro de um limite razoável) não bloqueiam e não entram em laço: no máximo uma melhoria agrupada.
