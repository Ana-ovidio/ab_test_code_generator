# Repositório de código da dissertação

Código das simulações e da aplicação a dados reais de uma dissertação de mestrado (LNCC) sobre testes A/B com
tendência, sazonalidade e interferência entre unidades. O repositório é construído por um fluxo de quatro
agentes (`.claude/agents/`) coordenado pelo comando `/fluxo-dissertacao`.

A entrada do fluxo é o arquivo de contexto: a versão atual da dissertação, em `contexto/`. A partir dele os
agentes inferem quais programas existiram e os constroem. Código antigo em `legado/` é contexto opcional.

## Regras que valem para qualquer agente e para a sessão principal

1. Fontes, em ordem de autoridade: `contexto/` (o texto: manda na matemática e nos números relatados),
   `legado/` (código antigo, quando existe: manda em como cada número foi calculado), `kb/` (regras, requisitos
   e informações de fora do texto). Detalhes em `kb/00_indice.md`. Não use a internet nem conhecimento de fora
   para decidir o que a dissertação afirma.
2. Toda afirmação sobre o texto ou o código cita `arquivo:linha`. O que não foi lido não é afirmado.
3. Inferir é permitido: concluir do texto que um programa existiu e o que ele calcula, citando a linha. O que o
   programa precisa e o texto não fixa (sementes, ordem dos sorteios, valores iniciais, tolerâncias) é escolha
   de implementação, registrada como escolha, nunca apresentada como se viesse do texto.
4. Decisão de método que o texto não toma é lacuna: registre a pergunta para a autora. Não complete com a
   literatura nem com o método "usual".
5. Não edite `contexto/`, `legado/` nem `kb/`. Os agentes gravam em `fluxo/` e, o construtor, no código (`src/`,
   `tests/`, `configs/`, `docs/`, `pyproject.toml`).
6. Onde há código antigo, migre preservando os resultados (teste de regressão). Onde não há, os números de
   Monte Carlo são comparados com o texto pela regra de `ferramentas/compativel_mc.py`, só com execução
   completa. Diferença em relação a número relatado na dissertação é pendência bloqueante, nunca silenciosa.
7. Dados reais: ninguém lê `dados/reais/`. O formato vem de `fluxo/esquema_dados_reais.md`. Nomes de colunas e
   valores reais não entram em código de teste, pareceres ou mensagens de commit.
8. Nunca rode `git push`. Registros locais (`git commit`) são feitos só pela sessão principal, um por rodada.
9. Escreva em português: código (nomes sem acento), comentários, docstrings, pareceres e documentação.

## Como ler o texto de contexto

`fluxo/inventario_contexto.json` lista, com linha, as seções, figuras, tabelas, equações numeradas e pistas de
implementação de cada parte (`kb/partes.json` liga parte e capítulo). Leia as seções com a ferramenta Read,
usando os intervalos de linha. O texto é uma exportação: figuras e tabelas aparecem pela legenda, equações
pelo número ao fim da linha, e índices ou acentos podem vir separados da letra ("τ D", "ˆτ").

## Busca na base (use antes de afirmar)

```bash
python ferramentas/kb_buscar.py "termos da pergunta"                 # texto + kb + código
python ferramentas/kb_buscar.py "termos" --fonte tese -k 3           # só o texto da dissertação
python ferramentas/kb_buscar.py "termos" --fonte legado              # só o código antigo
```

"nenhum trecho encontrado" significa que a informação não está na base.

## Comandos de conferência

```bash
python ferramentas/preparar.py --parte parte3        # inventário do contexto, índice de busca, máquina
python ferramentas/confere_inventario.py parte3      # o inventário do matemático bate com os arquivos?
python ferramentas/consenso.py parte3 1              # há consenso na rodada 1?
python ferramentas/compativel_mc.py --tipo taxa --texto 0,055 --simulado 0.051 --reps 10000
python ferramentas/referencia_parte3.py --conferir   # valores determinísticos da Parte 3
python -m unittest discover -s ferramentas/testes    # testes das próprias ferramentas
```

## Formatos

Os arquivos trocados entre agentes seguem `kb/60_contratos.md`. Os requisitos do repositório, o princípio
central e os padrões de engenharia estão em `kb/50_requisitos_repositorio.md`.
