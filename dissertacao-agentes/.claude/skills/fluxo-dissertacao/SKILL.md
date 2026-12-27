---
name: fluxo-dissertacao
description: A partir do arquivo de contexto (a versão atual da dissertação), coordena os quatro agentes (matematico, construtor, validador, revisor) que inferem os programas de uma parte e constroem o repositório de código, em rodadas, até o consenso calculado por ferramentas/consenso.py.
argument-hint: "<parte1|parte2|parte3|reais> [especificar|construir|status] [--contexto arquivo] [--direto] [--max-rodadas N]"
disable-model-invocation: true
---

# Fluxo de construção do repositório da dissertação

Argumentos recebidos: `$ARGUMENTS`

Interprete assim:

- o primeiro argumento é a parte: `parte1`, `parte2`, `parte3` ou `reais`;
- o segundo, opcional, é a etapa: `especificar`, `construir` ou `status`. Sem etapa, continue de onde o fluxo
  parou: se não há especificação aprovada, `especificar`; se há, `construir`;
- `--contexto <arquivo>`: arquivo de contexto a usar (a versão atual da dissertação em `.md`, `.txt` ou `.tex`).
  Sem essa opção, vale o que já está em `contexto/`;
- `--direto`: não parar para aprovação da especificação; segue para a construção com as escolhas propostas pelo
  agente matemático;
- `--max-rodadas N`: limite de rodadas de construção (padrão 5).

Sem parte, pergunte qual e sugira começar por `parte3`, a única com código antigo no repositório.

## Seu papel nesta sessão

Você é o coordenador. Você não escreve código, não redige nem corrige pareceres e não decide divergências.
Você faz quatro coisas: roda as ferramentas determinísticas de `ferramentas/`, chama os agentes na ordem,
repassa a eles caminhos de arquivos (não resumos seus) e para nos pontos em que a decisão é da autora.
Quem decide se há consenso é `ferramentas/consenso.py`, pelo código de saída.

A única entrada obrigatória é o arquivo de contexto. Código antigo em `legado/` é opcional: se existir, é
contexto a mais; se não existir, os programas são inferidos do texto.

Chame um agente por vez e espere o resultado, salvo onde este roteiro manda chamar dois em paralelo. A mensagem
de tarefa de cada agente deve ser exatamente o modelo indicado, com os campos preenchidos: o agente não vê esta
conversa.

## Etapa `status`

Mostre, a partir dos arquivos em `fluxo/<parte>/`: se há especificação e se `confere_inventario.py` a aprova; o
conteúdo de `APROVACAO.md`; a última rodada, com o `CONSENSO.md` dela; lacunas abertas. Não chame agentes.

## Etapa `especificar`

1. Rode `python ferramentas/preparar.py --parte <parte>` (acrescente `--contexto <arquivo>` se a opção foi
   passada). Se sair com código 1, mostre as linhas `PROBLEMA` e pare: sem arquivo de contexto o fluxo não
   começa. Mostre as linhas `AVISO` e a linha da parte (quantas figuras, tabelas e equações o texto tem para
   ela, e se há código antigo).
2. Se a pasta não é um repositório git, rode `git init`.
3. Para a parte `reais`: se `fluxo/esquema_dados_reais.md` não existe, pare e peça à autora que rode
   `python ferramentas/esquema_dados.py`, confira o arquivo e complete o significado das colunas.
4. Chame o agente `matematico` com a mensagem:

   ```
   Parte: <parte>. Modo: ESPECIFICAR. Rodada: 0.
   Leia kb/00_indice.md, kb/02_notacao.md, o arquivo da parte em kb/ e kb/60_contratos.md.
   O inventário determinístico do contexto está em fluxo/inventario_contexto.json: os itens com
   "parte": "<parte>" são os seus. Leia inteiro o texto dessas seções em contexto/ e, se existir, o código de
   legado/<parte>/.
   Grave fluxo/<parte>/especificacao.md e fluxo/<parte>/inventario.json e só termine quando
   `python ferramentas/confere_inventario.py <parte>` responder "inventário íntegro".
   ```

5. Rode você mesmo `python ferramentas/confere_inventario.py <parte>`. Se sair com código 2, chame de novo o
   `matematico` com a mesma mensagem acrescida da lista de erros impressa. No máximo duas correções; se persistir,
   pare e mostre os erros.
6. Ponto de controle. Apresente à autora, lendo dos dois arquivos gravados (sem acrescentar interpretação):
   - os programas inferidos, um por linha: id, finalidade, origem (código antigo ou inferido do texto);
   - para cada programa inferido, a lista do que o texto não determina e a escolha proposta;
   - o destino das figuras e tabelas: quantas com código antigo, quantas inferidas, quantas sem cálculo, e a
     lista das sem cálculo;
   - parâmetros com `confere: false` e a seção de divergências;
   - as lacunas, como perguntas numeradas.
   Com `--direto`: grave `fluxo/<parte>/APROVACAO.md` com a data, a linha `Decisão: aprovado` e a frase
   "Aprovação automática (--direto): valem as escolhas propostas no inventário.", e siga para `construir`.
   Sem `--direto`: pergunte se ela aprova, se quer trocar alguma escolha e o que responde às lacunas. Pare e
   espere a resposta.
7. Com a resposta, grave `fluxo/<parte>/APROVACAO.md` com: data, a linha `Decisão: aprovado` ou
   `Decisão: refazer`, as escolhas que ela trocou e as respostas às lacunas, nas palavras dela. Se a decisão for
   refazer, volte ao passo 4 informando ao agente o que ela pediu.

## Etapa `construir`

Só comece se `fluxo/<parte>/APROVACAO.md` contém `Decisão: aprovado`. Caso contrário, faça a etapa `especificar`.

A rodada `NN` é o número seguinte ao da última pasta `fluxo/<parte>/rodada_*` (começa em 01). Crie
`fluxo/<parte>/rodada_NN/logs/`. Repita até o consenso ou até o limite de rodadas:

1. `construtor`:

   ```
   Parte: <parte>. Rodada: NN.
   Especificação aprovada: fluxo/<parte>/especificacao.md, fluxo/<parte>/inventario.json, fluxo/<parte>/APROVACAO.md.
   Texto de contexto em contexto/; código antigo em legado/<parte>/, se existir.
   Pareceres da rodada anterior (se NN > 01): fluxo/<parte>/rodada_<NN-1>/{validador,matematico,revisor}.json e consenso.json.
   Grave seu parecer em fluxo/<parte>/rodada_NN/construtor.json.
   ```

2. `validador`:

   ```
   Parte: <parte>. Rodada: NN.
   Parecer do construtor: fluxo/<parte>/rodada_NN/construtor.json. Inventário: fluxo/<parte>/inventario.json.
   Seu parecer anterior (se NN > 01): fluxo/<parte>/rodada_<NN-1>/validador.json.
   Guarde as saídas em fluxo/<parte>/rodada_NN/logs/ e grave fluxo/<parte>/rodada_NN/validador.json.
   ```

3. `matematico` e `revisor`, em paralelo (os dois só leem o código):

   ```
   Parte: <parte>. Modo: AUDITAR. Rodada: NN.
   Especificação: fluxo/<parte>/especificacao.md e fluxo/<parte>/inventario.json.
   Parecer do construtor: fluxo/<parte>/rodada_NN/construtor.json.
   Seu parecer anterior (se NN > 01): fluxo/<parte>/rodada_<NN-1>/matematico.json.
   Grave fluxo/<parte>/rodada_NN/matematico.json.
   ```

   ```
   Parte: <parte>. Rodada: NN.
   Parecer do construtor: fluxo/<parte>/rodada_NN/construtor.json. Decisões da autora: fluxo/<parte>/APROVACAO.md.
   Seu parecer anterior (se NN > 01): fluxo/<parte>/rodada_<NN-1>/revisor.json.
   Grave fluxo/<parte>/rodada_NN/revisor.json.
   ```

4. Rode `python ferramentas/consenso.py <parte> NN` e aja pelo código de saída:

   | Código | Significado | O que fazer |
   |---|---|---|
   | 0 | consenso | registre a rodada (passo 5) e vá para o fechamento |
   | 2 | parecer inválido | chame de novo só os agentes listados em "Pareceres inválidos", com a mensagem original mais a lista de erros; rode `consenso.py` outra vez. No máximo duas correções por agente; se persistir, pare e mostre os erros |
   | 3 | estagnado | pare. Mostre à autora cada pendência aberta, o argumento de quem a abriu e a resposta do construtor, com os arquivos citados, e pergunte como decidir. Grave a decisão em `fluxo/<parte>/APROVACAO.md` e retome |
   | 1 | sem consenso | registre a rodada (passo 5) e comece a rodada seguinte |

5. Registro da rodada: `git add -A` e `git commit -m "fluxo(<parte>): rodada NN"`, com as pendências resolvidas
   no corpo da mensagem. Antes, confira com `git status --short` que nada de `dados/` nem de `contexto/` entrou.
   Nunca `git push`.

Pare também, antes do limite de rodadas, se algum agente registrar lacuna que impede o trabalho (ele dirá isso no
`resumo`): leve a pergunta à autora.

Se o limite de rodadas chegar sem consenso, não force: vá ao fechamento e relate a discordância.

## Fechamento

Grave `fluxo/<parte>/RELATORIO_FINAL.md` só com o que consta dos pareceres, do inventário e do `consenso.json`
da última rodada (cite o arquivo de onde vem cada item):

1. Resultado: consenso na rodada NN, ou sem consenso, com as pendências abertas e as posições de cada agente.
2. O que foi construído: programas, módulos, comandos da CLI, testes.
3. Como executar: comandos do perfil rápido e do perfil completo de cada etapa.
4. Escolhas que o texto não determina: a lista completa, por programa (de `docs/escolhas_de_implementacao.md`).
   São o que a autora precisa conferir ou declarar no texto.
5. Não verificado: cada item `nao_executado` do validador, com o comando que a autora precisa rodar. Deixe claro
   que os números de Monte Carlo do texto só ficam conferidos depois da execução completa e que, em programas
   inferidos, a conferência é estatística (`ferramentas/compativel_mc.py`), não idêntica.
6. Mapa Figura/Tabela → código (de `docs/mapa_figuras.md`) e artefatos sem cálculo.
7. Lacunas em aberto e melhorias no backlog.

Termine mostrando à autora o resultado em poucas linhas e o caminho do relatório.

## O que nunca fazer

- Editar um parecer, "ajustar" um veredito ou marcar pendência como resolvida no lugar do agente.
- Declarar consenso sem o código de saída 0 de `consenso.py`.
- Resumir o texto da dissertação para um agente em vez de mandá-lo ler o arquivo.
- Pedir a um agente que use a internet ou "o que ele sabe" sobre o assunto.
- Ler `dados/reais/`, editar `contexto/`, `legado/` ou `kb/`, ou rodar `git push`.
