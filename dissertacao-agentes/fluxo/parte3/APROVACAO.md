# Aprovação da especificação — parte3

Data: 2026-12-22

Decisão: aprovado

A aprovação vale para a segunda versão da especificação (8 programas, com PRG3-08 `fluxogramas`), gravada
depois do pedido de refazer registrado no histórico abaixo.

## Resposta da autora ao segundo ponto de controle

Pergunta do coordenador: "Você aprova esta especificação da parte3 para eu iniciar a construção (até 5
rodadas), e confirma que o kappa de planejamento é 4/9?"

Resposta da autora: "sim"

- Especificação aprovada.
- L3-M-005: confirmado que o kappa de planejamento é 4/9 (0,44 é o arredondamento impresso).
- L3-M-003, L3-M-004, L3-M-008 e L3-M-010: a autora não respondeu neste ponto de controle; continuam abertas,
  com o tratamento provisório descrito em `fluxo/parte3/inventario.json`.

## Escolhas trocadas pela autora

Nenhuma declarada além do que consta nas respostas abaixo.

## Respostas às lacunas no primeiro ponto de controle, nas palavras da autora

- L3-M-001: "Todas as figuras o claude web que fez, o ideal seria ter um código em py para poder replicá-las."
- L3-M-002: "sim"
- L3-M-003: "Nao se preocupe com esse código, podemos pular"
- L3-M-004: "o indice t é igualado a uma constante que mostra ser igual a todo intervalo de analise"
- L3-M-005: "mantem o kappa como no texto"
- L3-M-006: "pode manter aquele que é o mais coerente com o texto"
- L3-M-007: "mesma resposta da 1."
- L3-M-008: "nao sei responder"
- L3-M-009: "pode ser acima de 3.12"

## Histórico

- 2026-12-22, primeiro ponto de controle: decisão registrada como "refazer", porque as respostas às lacunas
  1 e 7 pediam código Python para as figuras feitas fora do repositório, o que mudava o inventário.
- 2026-12-22, segundo ponto de controle: aprovado (acima).

## Decisão sobre a pendência P3-VAL-001 (2026-12-24, depois da rodada 03)

Pergunta do coordenador: "Você autoriza que eu altere `ferramentas/referencia_parte3.py` para comparar com
tolerância de 1e-8, ou prefere regravar `kb/valores_referencia_parte3.json` nesta máquina?"

Resposta da autora: "O que é necessário é sempre bater com o que está no texto"

Leitura do coordenador (interpretação, não palavras da autora): o critério é reproduzir os números do texto;
diferenças de até 3,3e-9 entre máquinas, abaixo da tolerância de 1e-8 que o próprio arquivo de referência
declara, não alteram nenhum número impresso. Por isso a referência em `kb/` foi mantida como está e a sessão
principal alterou `ferramentas/referencia_parte3.py`: a opção `--conferir` passa a comparar os números de
ponto flutuante pela diferença absoluta com a `tolerancia_sugerida` do arquivo, e inteiros, textos e a forma
da estrutura por igualdade, listando cada campo que diferir. Nenhum arquivo de `kb/`, `legado/`, `contexto/`
ou do código construído foi alterado por essa decisão.

## Execução completa feita pela autora (2026-12-24, depois da rodada 04)

Mensagem da autora: "Acho que podemos fechar a parte 3? A simulacao finalizou", com o log do terminal de
`python3 -m abssm parte3 tudo --perfil completo --processos 8` (início 20:48:17, fim 21:11:40; simulacao em
256,9 s, restricoes em 1.139,7 s; "conferências: 64 itens, 62 comparados, 0 divergentes").

Fatos registrados pelo coordenador:

- A autora rodou o comando a partir da pasta acima do repositório (`ab_test_code_generator/`), então as saídas
  foram gravadas lá (`../resultados/`, `../figuras/`, `../tabelas/`). Os manifestos registram
  `arquivo_de_configuracao = dissertacao-agentes/configs/parte3.toml`.
- A sessão principal copiou essas saídas, sem alterá-las, para `resultados/`, `figuras/` e `tabelas/` do
  repositório, para que possam ser conferidas. Os originais continuam na pasta de cima.
- Com isso existem os resultados do perfil completo que faltavam aos itens `nao_executado` 9a e 9b do validador
  (`fluxo/parte3/rodada_04/validador.json`): a comparação dos números de Monte Carlo com o texto, pela regra de
  `ferramentas/compativel_mc.py`, passa a ser possível e ainda não foi feita.

## Decisão sobre as pendências P3-VAL-002, 003 e 004 (2026-12-25, depois da rodada 05)

Pergunta feita: refazer a execução completa num ambiente com Python 3.13.18 e NumPy 2.5.3, ou atualizar o
texto com os números da execução de 24/12/2026?

Resposta da autora: "Irei atualizar o texto, pode gerar um arquivo .md em uma pasta
ab_test_code_generator/actions me dizendo o que preciso mudar no meu texto, sendo até se for o caso mudar
figura?"

Fatos registrados pelo coordenador:

- A sessão principal gravou `../actions/parte3_mudancas_no_texto.md` (fora do repositório, a pedido da autora),
  com as trocas na Tabela 3.5, nas linhas ctx:4928, ctx:4982 e ctx:4892 e na Figura 3.8.
- Nenhum arquivo de `contexto/`, `kb/`, `legado/` ou do código foi alterado. As pendências continuam abertas
  nos pareceres da rodada 05 até que o texto atualizado entre em `contexto/` e uma nova rodada o confira.
