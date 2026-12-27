# Contratos: os arquivos que os agentes trocam

Os agentes não conversam entre si. Cada um lê arquivos e grava arquivos em `fluxo/<parte>/`, com
`<parte>` em `parte1`, `parte2`, `parte3` ou `reais`. Dois programas conferem esses arquivos por regra fixa:
`ferramentas/confere_inventario.py` e `ferramentas/consenso.py`. Um arquivo fora do contrato é devolvido ao
agente para correção.

```
contexto/                        ENTRADA: a versão atual da dissertação (.md, .txt ou .tex)
legado/<parte>/                  entrada opcional: código antigo, quando existir
fluxo/
  inventario_contexto.json       inventário determinístico do contexto (ferramentas/preparar.py)
  ambiente.json                  máquina e pacotes
  esquema_dados_reais.md         formato dos dados reais, sem valores (gerado pela autora)
  <parte>/
    especificacao.md             Fase A: o que o texto define, em linguagem de implementação
    inventario.json              Fase A: programas inferidos, destino de cada figura e tabela, equações, parâmetros
    APROVACAO.md                 ponto de controle: decisão da autora sobre a especificação
    rodada_01/
      construtor.json  validador.json  matematico.json  revisor.json
      consenso.json  CONSENSO.md       gravados por ferramentas/consenso.py
    rodada_02/ ...
    RELATORIO_FINAL.md
```

## Regra comum: evidência

Toda afirmação sobre o texto ou sobre o código cita `arquivo:linha`. Os programas de conferência abrem o
arquivo e verificam se a linha existe. Afirmação sem evidência verificável invalida o arquivo inteiro.

## 1. `inventario.json` (agente matemático, Fase A)

É a resposta à pergunta "que programas existiram para produzir o que está no texto?". Tem cinco listas.
Um exemplo completo e conferido, com dados reais da Parte 3, está em `kb/exemplos/inventario_parte3_exemplo.json`.

### `programas`: o que precisa existir no repositório

```json
{"id": "PRG3-03", "nome": "restricoes",
 "finalidade": "algoritmo da Subseção 3.3.1: calibra o valor crítico e aceita o desenho pelas restrições simuladas (Tabelas 3.4 e 3.5, Figura 3.8)",
 "origem": "codigo_disponivel",
 "codigo": {"arquivo": "legado/parte3/parte3_restricoes.py"},
 "evidencias": ["contexto/dissertacao_AnaOvidio.md:4892", "contexto/dissertacao_AnaOvidio.md:4648"],
 "depende_de": ["PRG3-01", "PRG3-02"]}
```

```json
{"id": "PRG2-02", "nome": "simulacao_interferencia",
 "finalidade": "estudo da Seção 2.6: gera as 12 combinações (6 cenários x 2 desenhos), 200 réplicas cada, e ajusta os métodos da Tabela 2.13",
 "origem": "inferido_do_texto",
 "codigo": null,
 "evidencias": ["contexto/dissertacao_AnaOvidio.md:4002", "contexto/dissertacao_AnaOvidio.md:4024"],
 "depende_de": ["PRG2-01"],
 "nao_determinado_pelo_texto": [
   {"item": "como os quatro geradores independentes são derivados da semente 1000 + r",
    "escolha": "numpy.random.SeedSequence(1000 + r).spawn(4), na ordem linha de base, efeito direto, fração tratada, unidades",
    "justificativa": "o texto fixa a semente e os quatro papéis (linha 4024), mas não o mecanismo de derivação"}
 ]}
```

- `id`: `PRG<1|2|3|R>-<nn>`.
- `origem`: `codigo_disponivel` (existe em `legado/`; exige `codigo.arquivo`) ou `inferido_do_texto` (exige ao
  menos uma evidência no texto de contexto e a lista `nao_determinado_pelo_texto`, que pode ser vazia).
- `nao_determinado_pelo_texto`: tudo o que o programa precisa e o texto não fixa, com a `escolha` proposta e a
  `justificativa`. É a parte mais importante de um programa inferido: separa o que a dissertação afirma do que o
  repositório escolheu. Um programa inferido com essa lista vazia afirma que o texto determina tudo.

### `artefatos`: o destino de cada figura, tabela e número calculado

Toda figura e toda tabela da parte (as do inventário do contexto com `"parte": "<parte>"`) precisa aparecer,
em uma de três situações.

```json
{"id": "A3-008", "tipo": "figura",
 "no_texto": {"arquivo": "contexto/dissertacao_AnaOvidio.md", "linha": 4926, "numero": "3.8"},
 "situacao": "codigo_disponivel",
 "gerador": {"arquivo": "legado/parte3/parte3_figuras.py", "funcao": "fig_restricoes"}, "programa": "PRG3-04"}
```

```json
{"id": "A3-012", "tipo": "tabela",
 "no_texto": {"arquivo": "contexto/dissertacao_AnaOvidio.md", "linha": 4794, "numero": "3.3"},
 "situacao": "inferido_do_texto", "programa": "PRG3-05",
 "evidencias": ["contexto/dissertacao_AnaOvidio.md:4794"]}
```

```json
{"id": "A3-005", "tipo": "figura",
 "no_texto": {"arquivo": "contexto/dissertacao_AnaOvidio.md", "linha": 4694, "numero": "3.5"},
 "situacao": "sem_calculo",
 "justificativa": "fluxograma do algoritmo; nenhum programa de legado/parte3 o gera"}
```

- `tipo`: `figura`, `tabela`, `numero` (número do texto corrido que vem de cálculo e não está em tabela) ou
  `dados` (arquivo de resultados citado no texto).
- `no_texto`: para figura e tabela, `arquivo`, `linha` e `numero` exatamente como em
  `fluxo/inventario_contexto.json` (a linha é a da legenda). Em contexto `.tex`, `linha` é a do
  `\includegraphics` ou do `\begin{table}` e, no lugar de `numero`, vai `grafico` (figuras).
- `situacao`:
  - `codigo_disponivel`: uma função de `legado/` grava esse artefato; exige `gerador.arquivo` e
    `gerador.funcao` existentes. Só declare se você leu a linha do código que o grava.
  - `inferido_do_texto`: vem de cálculo e não há código antigo; exige `programa` (um id da lista) e ao menos
    uma evidência no texto.
  - `sem_calculo`: esquema, fluxograma, tabela de definições ou de hipóteses; exige `justificativa`.

### `equacoes`, `parametros`, `lacunas`

```json
{"numero": "3.17", "origem": "contexto/dissertacao_AnaOvidio.md:4636",
 "descricao": "limites de 95% das taxas simuladas de erro tipo I e de poder",
 "implementada_em": "legado/parte3/parte3_restricoes.py:250", "programa": "PRG3-03"}
```

```json
{"nome": "SIGMA", "valor": 1.5, "origem_texto": "contexto/dissertacao_AnaOvidio.md:4884",
 "origem_codigo": "legado/parte3/parte3_simulacao.py:20", "confere": true}
```

- `equacoes[].numero` precisa existir no inventário do contexto. Liste as equações que algum programa
  implementa, não todas as do capítulo.
- `parametros[].confere`: `true` se texto e código dão o mesmo valor, `false` se divergem, `null` se só há uma
  das origens.
- `lacunas`: perguntas para a autora (`id`, `pergunta`, `onde`). Detalhe de implementação ausente do texto não
  é lacuna: vai em `nao_determinado_pelo_texto`.

Os números de linha dos exemplos valem para o texto de 21/12/2026. Use sempre os do inventário atual.

### Exemplos inválidos (e por quê)

```json
{"id": "A1-004", "tipo": "tabela",
 "no_texto": {"arquivo": "contexto/dissertacao_AnaOvidio.md", "linha": 2266, "numero": "1.7"},
 "situacao": "codigo_disponivel",
 "gerador": {"arquivo": "legado/parte1/simulacao.py", "funcao": "tabela_ultimo_dia"}}
```

Errado: `legado/parte1/simulacao.py` não existe. O agente supôs um arquivo. Sem código antigo, a situação é
`inferido_do_texto`, com o programa inferido e a linha do texto que descreve o estudo.

```json
{"id": "PRG1-02", "nome": "simulacao_seis_cenarios", "origem": "inferido_do_texto",
 "finalidade": "estudo da Seção 1.5", "evidencias": ["contexto/dissertacao_AnaOvidio.md:2116"],
 "nao_determinado_pelo_texto": []}
```

Errado: a Seção 1.5 fala em "sementes distintas" e em "vários valores iniciais" sem listá-los. Um programa
precisa desses valores; a lista vazia esconde que eles foram escolhidos. O programa de conferência não detecta
esse erro (ele só confere o formato): quem o aponta é a auditoria do próprio matemático e a autora, no ponto de
controle.

## 2. `especificacao.md` (agente matemático, Fase A)

Texto curto, em seções fixas, cada afirmação com origem `arquivo:linha`:

1. Objetivo da parte (2 a 4 frases).
2. Modelo e hipóteses, na ordem do texto, com o número de cada equação.
3. Programas: para cada programa do inventário, entradas, passos numerados e saídas, com a origem de cada passo
   no texto e, se existir, no código antigo.
4. Valores dos exemplos e das simulações: tabela parâmetro, valor, origem no texto, origem no código, confere?
5. Escolhas que o texto não determina, por programa (as mesmas de `nao_determinado_pelo_texto`).
6. Divergências entre texto e código antigo (lista; vazia se não houver).
7. Testes que decorrem da matemática: identidades, casos-limite e números determinísticos impressos no texto que
   o código deve reproduzir.
8. Lacunas (perguntas para a autora).

## 3. Pareceres da rodada

Todos têm os campos `agente`, `parte`, `rodada`, `veredito` (`aprovado` ou `mudancas_necessarias`), `resumo` e
`lacunas` (lista, pode ser vazia).

### `construtor.json`

```json
{
  "agente": "construtor", "parte": "parte3", "rodada": 2,
  "veredito": "aprovado",
  "resumo": "Migrado o cálculo de variância para src/abssm/nucleo; respondidas as 3 pendências da rodada 1.",
  "alteracoes": [
    {"arquivo": "src/abssm/nucleo/kalman.py", "tipo": "alterado", "motivo": "P3-MAT-001"},
    {"arquivo": "tests/regressao/test_dimensiona.py", "tipo": "criado", "motivo": "P3-VAL-002"}
  ],
  "respostas": [
    {"id_pendencia": "P3-MAT-001", "resposta": "implementada",
     "evidencias": [{"arquivo": "src/abssm/nucleo/kalman.py", "linha": 58}]},
    {"id_pendencia": "P3-REV-004", "resposta": "contestada",
     "justificativa": "Trocar a ordem dos sorteios muda os resultados e quebra a regressão contra legado/ (kb/50_requisitos_repositorio.md, princípio central).",
     "evidencias": [{"arquivo": "legado/parte3/parte3_simulacao.py", "linha": 105}]}
  ],
  "escolhas": [
    {"programa": "PRG3-05", "item": "nome e formato do arquivo da tabela", "escolha": "tabelas/tab_3_3_erros_padrao_grafo.tex",
     "registrada_em": "docs/escolhas_de_implementacao.md"}
  ],
  "lacunas": []
}
```

- `respostas[].resposta`: `implementada`, `contestada` (discorda, com justificativa e evidência; o autor da
  pendência precisa responder na rodada seguinte) ou `recusada` (melhoria que não será feita agora, com
  justificativa).
- `escolhas`: toda escolha de implementação que o texto não determina e que o construtor aplicou, incluindo as
  que ele precisou fazer além das previstas no inventário.
- `veredito` do construtor é `aprovado` quando ele respondeu a todas as pendências abertas e não tem
  contestação em aberto; caso contrário, `mudancas_necessarias`.

### `validador.json`, `matematico.json`, `revisor.json`

```json
{
  "agente": "validador", "parte": "parte3", "rodada": 2,
  "veredito": "mudancas_necessarias",
  "resumo": "Testes passam; a Tabela 3.2 gerada difere do texto em uma célula.",
  "verificacoes": [
    {"descricao": "testes unitários e de regressão", "comando": "python -m pytest -q", "resultado": "ok",
     "evidencia": "fluxo/parte3/rodada_02/logs/pytest.txt"},
    {"descricao": "valores de referência", "comando": "python ferramentas/referencia_parte3.py --conferir", "resultado": "ok"},
    {"descricao": "Tabelas 3.4 a 3.6 com 10.000 réplicas", "resultado": "nao_executado",
     "motivo": "execução de horas; fica para a autora (comando em RELATORIO_FINAL.md)"}
  ],
  "pendencias": [
    {
      "id": "P3-VAL-003",
      "severidade": "bloqueante",
      "estado": "aberta",
      "descricao": "Na linha T=42 da Tabela 3.2, efeito variável, o código novo grava J=20.998; o texto e o código antigo dão 21.000.",
      "evidencias": [{"arquivo": "src/abssm/parte3/dimensiona.py", "linha": 91, "nota": "arredonda n antes de aplicar o passo"}],
      "fonte": "contexto/dissertacao_AnaOvidio.md:4600; kb/valores_referencia_parte3.json (caso B, T=42, custo 21000.0)",
      "acao_sugerida": "aplicar o passo como em legado/parte3/parte3_dimensiona.py:125-144"
    }
  ],
  "lacunas": []
}
```

- `pendencias[].id`: `P<1|2|3|R>-<VAL|MAT|REV>-<nnn>`; o número não é reaproveitado entre rodadas. A mesma
  pendência mantém o mesmo id até ser encerrada.
- `severidade`: `bloqueante` (erro de matemática, resultado que não reproduz, teste que falha, escolha de
  implementação não declarada, violação de requisito ou de sigilo) ou `melhoria` (qualidade de código sem
  efeito nos resultados).
- `estado`: `aberta`; `resolvida` (o agente conferiu a correção); `encerrada` (aceitou a contestação ou a recusa,
  ou moveu a melhoria para o backlog).
- Pendência bloqueante aberta exige ao menos uma evidência com `arquivo` e `linha` existentes.
- Toda pendência aberta na rodada anterior reaparece no parecer seguinte do mesmo agente, com o estado atual.
  Pendência que some sem ser encerrada invalida o parecer.
- `verificacoes` só existe no parecer do validador e é obrigatória. `resultado`: `ok`, `falhou` ou
  `nao_executado` (com `motivo`). Um item `nao_executado` não bloqueia, mas aparece no relatório final como não
  verificado.

### Exemplo inválido (e por quê)

```json
{"id": "P3-REV-001", "severidade": "bloqueante", "estado": "aberta",
 "descricao": "O filtro de Kalman deveria usar a forma raiz quadrada, que é numericamente melhor.",
 "evidencias": []}
```

Errado: não cita arquivo nem linha; não aponta erro, e sim preferência (seria no máximo `melhoria`); e propõe
trocar um algoritmo que o código antigo define (forma de Joseph), o que mudaria resultados.

## 4. Regra de consenso (`ferramentas/consenso.py`)

Há consenso na rodada quando: os quatro pareceres são válidos; os quatro vereditos são `aprovado`; nenhuma
pendência está `aberta`; nenhuma contestação do construtor ficou sem resposta; o validador tem ao menos uma
verificação `ok` e nenhuma `falhou`. Códigos de saída: 0 consenso; 1 sem consenso (nova rodada); 2 parecer
inválido (reescrever); 3 estagnado (as pendências abertas são as mesmas da rodada anterior: decide a autora).

## 5. Comparação com números de Monte Carlo do texto (`ferramentas/compativel_mc.py`)

Quando o programa foi inferido do texto, a comparação de uma taxa ou média simulada com o número impresso é
feita por regra fixa: a diferença precisa caber em três erros-padrão conjuntos das duas execuções, mais meia
unidade da última casa impressa. Só vale com o perfil completo. O validador cita o comando e a saída.
