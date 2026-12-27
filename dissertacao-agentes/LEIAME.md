# Fluxo de agentes para o repositório de código da dissertação

Este pacote transforma uma pasta do seu computador no repositório de código da dissertação. A entrada é um
arquivo de contexto: a versão atual da dissertação em `.md`. A partir dele, quatro agentes do Claude Code
inferem quais programas existiram para produzir cada figura, tabela e número do texto, constroem o repositório
e trabalham em rodadas até chegarem a um consenso. Os agentes não consultam a internet.

```mermaid
flowchart TD
    X[/contexto/dissertacao.md<br/>entrada/] --> P[preparar.py<br/>inventário do contexto e índice de busca]
    L[/legado/ : código antigo<br/>opcional/] -.-> P
    P --> M0[1. matemático: ESPECIFICAR<br/>programas inferidos, destino de cada figura e tabela,<br/>o que o texto não determina]
    M0 --> CI{confere_inventario.py<br/>bate com os arquivos?}
    CI -- não --> M0
    CI -- sim --> A[/Você aprova ou troca escolhas<br/>dispensável com --direto/]
    A --> C[2. construtor<br/>implementa os programas inferidos,<br/>migra o código antigo onde existe]
    C --> V[3. validador<br/>executa, compara com o texto, compila]
    V --> MR[matemático: AUDITAR + 4. revisor<br/>em paralelo]
    MR --> K{consenso.py}
    K -- pendências abertas --> C
    K -- parecer inválido --> MR
    K -- estagnado --> D[/Você decide a divergência/]
    D --> C
    K -- consenso --> R[RELATORIO_FINAL.md]
```

## Como rodar

1. Tenha o Claude Code instalado e Python 3.11 ou mais novo, com NumPy, SciPy e Matplotlib.
2. Descompacte a pasta onde o repositório vai ficar. A versão da dissertação de 21/12/2026 já está em
   `contexto/dissertacao_AnaOvidio.md`.
3. Abra o Claude Code na pasta (`claude`) e chame o comando, uma parte por vez:

```
/fluxo-dissertacao parte3
```

Nada precisa ser copiado. Para usar uma versão mais nova do texto:

```
/fluxo-dissertacao parte1 --contexto ~/Downloads/dissertacao_nova.md
```

Outros usos:

```
/fluxo-dissertacao parte2 --direto            # não para para aprovação; usa as escolhas propostas
/fluxo-dissertacao parte3 status              # onde o fluxo parou
/fluxo-dissertacao parte3 construir           # retoma as rodadas
/fluxo-dissertacao parte2 --max-rodadas 4     # limita o número de rodadas (padrão 5)
```

Ordem sugerida: `parte3` (tem código antigo, serve de ensaio), `parte2`, `parte1`, `reais`.

Antes da primeira execução, vale conferir no terminal:

```bash
python -m unittest discover -s ferramentas/testes      # as ferramentas funcionam nesta máquina?
python ferramentas/preparar.py                         # o que o texto tem para cada parte
```

## O que é entrada e o que é opcional

| Caminho | Papel |
|---|---|
| `contexto/` | entrada obrigatória: a versão atual da dissertação (`.md`, `.txt` ou `.tex`) |
| `legado/<parte>/` | opcional: código antigo. Hoje só `legado/parte3/` tem conteúdo |
| `kb/` | regras do projeto, requisitos, formatos e o que não está no texto |
| `dados/reais/` | os dados do iFood, só para a parte `reais`; os agentes não leem esta pasta |

Com e sem código antigo, o que muda é o que dá para garantir:

| | Com código antigo | Sem código antigo |
|---|---|---|
| Como o programa nasce | migração do antigo | inferido do texto |
| O que o texto não fixa (sementes, ordem dos sorteios, valores iniciais não listados) | vem do código antigo | vira escolha registrada, que você confere |
| Números determinísticos (fórmulas, exemplos) | idênticos | idênticos ao arredondamento do texto |
| Números de Monte Carlo | idênticos, com a execução completa | compatíveis dentro do erro de Monte Carlo |

Se você tiver os programas antigos das Partes 1 e 2 e quiser reprodução exata, coloque-os em `legado/parte1/` e
`legado/parte2/`. Se não, o fluxo segue só com o texto.

## Os quatro agentes

| Agente | Lê | Entrega | Não faz |
|---|---|---|---|
| `matematico` | as seções da parte no contexto, inteiras; o código antigo, se houver | `especificacao.md` e `inventario.json`: programas inferidos, destino de cada figura e tabela, equações, parâmetros e o que o texto não determina; depois, um parecer por rodada sobre a fidelidade do código à matemática | não corrige a matemática do texto; não apresenta escolha como se fosse do texto |
| `construtor` | a especificação aprovada, o texto, o código antigo, as pendências | o pacote Python, a CLI, as configurações, os testes, o mapa figura → código, os fluxogramas, a lista de escolhas de implementação | não troca algoritmo nem valor do texto; não roda a simulação completa |
| `validador` | o código e o inventário | execução dos testes, regressão contra o código antigo, perfil rápido de cada etapa, números determinísticos contra o texto, compilação; cada verificação com o comando e o log | não altera código; não compara Monte Carlo reduzido com o texto |
| `revisor` | o código e os requisitos | pendências bloqueantes (reprodutibilidade, requisitos, sigilo, escolha não declarada) e melhorias (clareza, estrutura) | não propõe mudança que altere resultado; não insiste em melhoria recusada |

Os agentes não conversam entre si. Cada um grava um parecer em JSON em `fluxo/<parte>/rodada_NN/`, no formato de
`kb/60_contratos.md`.

## Como o consenso é decidido

Por um programa, não por um agente. `ferramentas/consenso.py` lê os quatro pareceres e declara consenso quando:
os quatro vereditos são "aprovado"; nenhuma pendência está aberta; nenhuma contestação ficou sem resposta; o
validador executou ao menos uma verificação com sucesso e nenhuma falhou; toda evidência citada aponta para um
arquivo e uma linha que existem; nenhuma pendência sumiu de uma rodada para a outra. Melhorias recusadas com
justificativa são encerradas e vão para `fluxo/<parte>/BACKLOG.md`, para o laço convergir.

## O que impede a invenção

1. Sem internet: `WebSearch` e `WebFetch` são removidos pelas permissões do projeto, e `curl` e `wget` são negados.
2. Inventário determinístico do contexto: `ferramentas/inventario_contexto.py` lista toda seção, figura, tabela
   e equação numerada do texto, com a linha. O inventário do matemático é recusado se citar algo que não está
   lá, se deixar uma figura ou tabela sem destino, ou se apontar para arquivo ou função que não existe.
3. Inferência com lastro: todo programa inferido cita a linha do texto que o sustenta e lista o que o texto não
   determina, com a escolha proposta. Essa lista vai para o relatório final.
4. Evidência obrigatória: parecer com arquivo ou linha inexistente é inválido e volta para o agente.
5. Comparação por regra fixa: números determinísticos devem bater com o texto; números de Monte Carlo passam por
   `ferramentas/compativel_mc.py`.
6. Busca local com origem: `ferramentas/kb_buscar.py` devolve o trecho com `arquivo:linha`; quando não acha,
   responde que a informação não está na base.
7. Exemplos nos prompts: cada agente tem exemplos de saída correta e de erro a evitar, tirados do seu texto.

O que essas travas não pegam: um programa inferido que declare, erradamente, que o texto determina tudo. Por
isso o ponto de controle mostra a você, por programa, a lista do que o texto não determina. Vale lê-la.

## A base de conhecimento (a "RAG")

É uma busca local por termos (BM25) sobre três fontes: o texto de `contexto/` (um trecho por seção), `kb/` (um
trecho por título) e o código (um trecho por função). Não usa rede nem serviço externo, e a mesma consulta
devolve sempre o mesmo resultado.

```bash
python ferramentas/kb_indexar.py                       # refaça depois de mudar contexto/, kb/ ou o código
python ferramentas/kb_buscar.py "quatro geradores independentes semente" --fonte tese
```

Para acrescentar contexto, crie ou edite arquivos `.md` em `kb/` com títulos (`##`) e rode o indexador. Os
agentes não alteram a base; só você.

## Sigilo

- `dados/reais/` está fora do controle de versão e bloqueada para leitura pelos agentes. Para a parte `reais`,
  rode antes `python ferramentas/esquema_dados.py`, que grava só nomes de colunas, tipos e contagens.
- Um agente que executa um programa faz esse programa ler os dados no seu computador; o que volta para o modelo é
  o que o programa imprime. Por isso a regra do projeto é imprimir e gravar apenas resultados agregados, e a
  execução sobre os dados reais é sua.
- `contexto/` também está no `.gitignore`: o texto da dissertação não entra no repositório. Antes de tornar o
  repositório público, decida se `kb/`, `fluxo/` e `.claude/` entram: eles descrevem resultados ainda não
  publicados.

## Limites deste pacote

- Os agentes em si não foram executados na montagem do pacote: as ferramentas têm testes, os prompts não. Espere
  ajustar os prompts depois da primeira parte.
- Só o código antigo da Parte 3 estava disponível. Ele foi recuperado, executado de ponta a ponta com poucas
  réplicas, e os valores determinísticos conferem com as Tabelas 3.2 e 3.3 do texto. A execução completa
  (10.000 réplicas) não foi refeita.
- A base (`kb/`) foi conferida contra as Seções 1.5, 2.6, 3.3.1 e 3.6 do texto. O restante dos capítulos não
  foi resumido: os agentes leem direto do contexto.
- O arquivo de contexto é uma exportação em texto: não traz as imagens das figuras. Os agentes conhecem cada
  figura pela legenda e pelo trecho que a comenta.
- O capítulo de dados reais ainda não existe no texto. A parte `reais` depende das respostas em
  `kb/90_lacunas.md`.

## Ajustes

- Modelo: os agentes usam o modelo da sessão (`model: inherit`). Para fixar um modelo por agente, troque o campo
  `model` em `.claude/agents/*.md`.
- Numeração dos capítulos: `kb/partes.json` liga cada parte aos prefixos do texto (hoje 1, 2 e A, 3 e B).
- Permissões pessoais ficam em `.claude/settings.local.json`, sem alterar as do projeto.
- Se a sua skill `clean-code` estiver sincronizada no Claude Code, acrescente `skills: [clean-code]` ao
  cabeçalho de `.claude/agents/revisor.md` para que ele a carregue.
- Se `python` não existir no seu sistema, use `python3` nos comandos.
