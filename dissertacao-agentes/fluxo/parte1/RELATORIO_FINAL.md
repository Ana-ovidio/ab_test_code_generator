# Relatório final — parte 1 (Capítulo 2 e Apêndice A)

Gerado pelo coordenador só com o que consta dos pareceres, do inventário e do `consenso.json` da rodada 03. Cada item cita o arquivo de origem.

## 1. Resultado

Consenso na rodada 03 (`fluxo/parte1/rodada_03/consenso.json`: `consenso: true`, nenhuma pendência aberta).

| Agente | Veredito |
|---|---|
| construtor | aprovado |
| validador | aprovado |
| matematico | aprovado |
| revisor | aprovado |

Rodadas: 01 e 02 sem consenso (`rodada_01/CONSENSO.md`, `rodada_02/CONSENSO.md`); 03 com consenso. Melhoria encerrada sem implementação: P1-REV-009 (`fluxo/parte1/BACKLOG.md`).

## 2. O que foi construído

Programas (`fluxo/parte1/inventario.json`):

| Id | Nome | Origem | Finalidade |
|---|---|---|---|
| PRG1-01 | exemplos_numericos | codigo_disponivel | números do exemplo motivador e dados e contas dos exemplos das Seções 2.1.5 (diferença de médias, 8 unidades) e 2.2.3 (Frisch-Waugh-Lovell com tendência e par seno-cosseno) |
| PRG1-02 | exemplo_kalman | codigo_disponivel | exemplo numérico do filtro da Seção 2.3.5: gera os dados (Tabela 2.2), roda o filtro do modelo reduzido (2.30) com o limite difuso exato no período 1 (Tabela 2.3), confere o período 2 em frações exatas (Apêndice A.5) e desenha as Figuras 2.2 e 2.3 |
| PRG1-03 | filtro_kalman_duas_series | codigo_disponivel | filtro de Kalman com duas observações por período (2.26)-(2.27), covariância inicial kappa*I, estado inicial nulo, e log-verossimilhança (2.28) sem os primeiros 'descarte' períodos; devolve estado e covariância filtrados do último período |
| PRG1-04 | simulacao_seis_cenarios | codigo_disponivel | estudo da Seção 2.5: gerador dos seis cenários (2.61), estimadores com tau constante (linear simples, determinístico, espaço de estados) e versões dinâmicas M1, M2, M2c e M3, máxima verossimilhança com vários pontos de partida, acompanhamento diário da primeira repetição, repetições de Monte Carlo, checagem da otimização e análise de sensibilidade; grava os quatro arquivos CSV |
| PRG1-05 | figuras_simulacao | codigo_disponivel | Figuras 2.4 a 2.9 a partir de estimativas_diarias_cap1.csv: efeito estimado e variância estimada por dia, na primeira repetição de cada cenário |
| PRG1-06 | tabelas_simulacao | codigo_disponivel | corpo em LaTeX das Tabelas 2.6, 2.7 e 2.8 a partir de monte_carlo_cap1.csv |
| PRG1-07 | gerar_tudo | codigo_disponivel | encadeia os programas: exemplos, exemplo do filtro, figuras e tabelas a partir dos CSV guardados; com --simular, refaz antes a simulação |
| PRG1-08 | numeros_do_texto | inferido_do_texto | números do texto corrido das Seções 2.3.5, 2.4.2 e 2.5.4 a 2.5.8 que vêm de cálculo e que nenhuma função de legado/parte1 imprime: viés, proporção de phi estimado no limite inferior, medianas de phi e do desvio-padrão nas repetições com erro acima de 0,10, razão M3/tau constante, resumos da checagem da otimização e da análise de sensibilidade, valores das figuras citados no texto, regime estacionário do exemplo do filtro, meia-vida e erros-padrão de Monte Carlo |

Módulos, comandos e testes (pareceres do construtor, `rodada_01/construtor.json` a `rodada_03/construtor.json`):

- Pacote `src/abssm/parte1/`, figuras em `src/abssm/figuras/parte1.py`, infraestrutura em `src/abssm/infra/tabular.py` e `src/abssm/infra/retomada.py`, configuração em `configs/parte1.toml`.
- CLI: `python -m abssm parte1 {exemplos, exemplo-filtro, simulacao, figuras, tabelas, numeros, comparacao, tudo, fluxograma}`.
- Testes: `tests/regressao/test_parte1_*.py`, `tests/unitarios/test_parte1_*.py`, `tests/fumaca/test_cli_parte1.py`.

Resumo do construtor na rodada 03 (`fluxo/parte1/rodada_03/construtor.json`):

> Respondidas as 2 pendências abertas da rodada 2, ambas implementadas. P1-VAL-002: as sete conferências de identidade do exemplo do filtro passaram a escrever as duas tolerâncias (relativa 1e-5, absoluta 1e-8, os mesmos valores padrão de numpy.allclose que o código antigo usa), como constantes nomeadas e registradas na escolha nova E1-02-04; os valores não mudaram. P1-MAT-003: reescrita só a justificativa de E1-G-13 (com os valores atuais as duas contas dão exatamente zero; a tolerância serve a outra configuração válida). Três testes novos ou ampliados: as constantes coincidem com o padrão da biblioteca e com o registro; nenhuma chamada de allclose ou isclose em src/abssm/parte1 fica sem rtol e atol; a justificativa de E1-G-13 condiz com a configuração. Nenhuma conta mudou: depois de rodar os dois perfis, git status não lista tabelas/ nem docs/numeros_do_texto_parte1.md, e os oito PDF de figuras/ só diferem do commit da rodada 2 na linha CreationDate (comparação por strings). Execuções: python -m pytest -q, 508 passaram (fluxo/parte1/rodada_03/logs/construtor_pytest.txt); perfil rápido (com a simulação reduzida) e perfil completo a partir dos resultados guardados, código de saída 0 (logs construtor_cli_rapido.txt e construtor_cli_completo_guardados.txt); docs/execucao.md regerado. Não executado: a simulação completa refeita (--simular), que fica para a autora. docs/mapa_figuras.md e o fluxograma da parte não mudaram, porque nenhum comando, função ou saída mudou. As lacunas L1-M-001 a L1-M-008, L1-C-001 e L1-C-002 seguem sem resposta da autora; o código continua nas propostas do inventário. As lacunas L1-V-001 e L1-V-002 do validador também dependem da autora e não pedem mudança de código.

## 3. Como executar

De `docs/mapa_figuras.md` (seção "Parte 1") e dos pareceres:

```bash
.venv/bin/python -m abssm parte1 tudo --perfil rapido                          # testa o encadeamento; não se compara com o texto
.venv/bin/python -m abssm parte1 tudo --perfil completo                        # saídas a partir dos CSV guardados em legado/parte1; não simula
.venv/bin/python -m abssm parte1 tudo --perfil completo --simular --processos 8   # refaz a simulação e a compara com os CSV guardados
.venv/bin/python -m pytest -q
```

## 4. Escolhas que o texto não determina

Lista completa do parecer do construtor (`fluxo/parte1/rodada_03/construtor.json`, campo `escolhas`, 43 itens), registradas em `docs/escolhas_de_implementacao.md`. São o que a autora precisa conferir ou declarar no texto.

| Id | Programa | Item | Escolha |
|---|---|---|---|
| E1-G-01 | PRG1-07 (geral) | formato e lugar dos valores de planejamento | `configs/parte1.toml`, validado ao carregar (`src/abssm/parte1/parametros.py`); cada valor com a linha do texto e a do código antigo |
| E1-G-02 | PRG1-07 (geral) | perfil `rapido` | 2 repetições das versões dinâmicas, 4 dos modelos com τ constante, 2 do espaço de estados com τ constante na novidade, 1 de checagem por cenário, 2 de sensibilidade; os 30 dias do acompanhamento diário não são reduzidos |
| E1-G-03 | PRG1-07 (geral) | pastas e nomes de saída | resultados em `<resultados>/parte1/`; figuras `fig_2_N_<nome antigo>.pdf`; tabelas `tab_2_N_<nome antigo>.tex`; CSV com os nomes antigos sem o sufixo `_cap1` (`monte_carlo.csv`, `estimativas_diarias.csv`, `checagem_inicios.csv`, `monte_carlo_descarte8.csv`); perfil rápido em `resultados/rapido/` |
| E1-G-04 | PRG1-07 (geral) | CSV sem pandas | leitura e gravação em `src/abssm/infra/tabular.py` (biblioteca padrão e NumPy); números gravados com `repr`, que volta sem perda; as medidas das tabelas reproduzem o tratamento de células vazias do pandas |
| E1-G-05 | PRG1-07 (geral) | o filtro da Parte 1 não reutiliza `abssm.nucleo.kalman` | módulo próprio, `src/abssm/parte1/filtro.py` |
| E1-G-06 | PRG1-07 (geral) | fonte dos resultados das etapas `figuras`, `tabelas` e `numeros` | opção `--fonte guardados\|simulacao`; padrão por perfil em `configs/parte1.toml`: `guardados` (os quatro CSV de `legado/parte1`) no perfil completo e `simulacao` no rápido; `--fonte guardados` é recusado fora do perfil completo; `tudo` só refaz a simulação com `--simular` (ou quando a fonte é `simulacao`) |
| E1-G-07 | PRG1-07 (geral) | etapa `comparacao` | compara a simulação refeita com os CSV guardados: colunas dos estimadores sem otimização a 1e-9 nas linhas comuns; no perfil completo, também REQM de cada célula das Tabelas 2.6 a 2.8 igual na terceira casa e coberturas a no máximo 1,5 ponto percentual; diferença fora da regra vai para o log como aviso e para `comparacao_com_guardados.json` |
| E1-G-08 | PRG1-07 (geral) | retomada da simulação | `simulacao.parcial.json`, gravado a cada 96 tarefas concluídas (`tarefas_entre_gravacoes`), com a assinatura da configuração; `--do-zero` ignora; lógica em `src/abssm/infra/retomada.py`, cópia pública das funções internas da Parte 3 |
| E1-G-09 | PRG1-07 (geral) | paralelismo | `--processos N`; lotes de `tarefas_por_lote = 4`, como `chunksize=4` do código antigo (sim:281-289) |
| E1-G-10 | PRG1-07 (geral) | aparência das figuras | cores, marcadores e tamanhos do código antigo (ek:45-52, fig:15-21); cada figura é desenhada dentro de um contexto próprio do Matplotlib, sem alterar a configuração global; só PDF (o código antigo grava também PNG) |
| E1-G-11 | PRG1-07 (geral) | textos dos títulos impressos pelos exemplos | "Exemplo da Seção 2.1.5" e "2.2.3" no lugar de "1.1" e "1.2" |
| E1-G-12 | PRG1-07 (geral) | medida indefinida nas tabelas | célula `n/d` quando nenhuma repetição tem a estimativa |
| E1-02-01 | PRG1-02 | corpo em LaTeX das Tabelas 2.2 e 2.3 | arquivos `tab_2_2_exemplo_filtro_dados.tex` e `tab_2_3_exemplo_filtro.tex`, com as células no arredondamento do texto e vírgula decimal |
| E1-02-02 | PRG1-02 | conferência do período 2 em frações (Apêndice A.5) | médias por Fraction(str(valor)), como no código antigo (exemplo_kalman.py:143); as duas variâncias, que o código antigo escreve direto como Fr(1, 20) e Fr(1, 10) (exemplo_kalman.py:131 e 135), são lidas da configuração em ponto flutuante e convertidas por Fraction(valor).limit_denominator(denominador_maximo_das_fracoes), com denominador_maximo_das_fracoes = 1000000 em configs/parte1.toml [exemplo_filtro]; dão 1/20 e 1/10 |
| E1-02-03 | PRG1-02 | variância inicial da demonstração com períodos anteriores | 1e8 (exemplo_kalman.py:334), só em configs/parte1.toml; filtra_modelo_reduzido exige a variância inicial quando há períodos anteriores, em vez do padrão 'kappa or 1e8' do código antigo (exemplo_kalman.py:92) |
| E1-03-01 | PRG1-03 | núcleo do filtro | `nucleo = "c"` em `configs/parte1.toml`: `src/abssm/parte1/kf.c`, cópia byte a byte de `legado/parte1/kf.c`, compilada com o mesmo comando do código antigo (`gcc -O3 -march=native -shared -fPIC`, sim:7-10); alternativa `nucleo = "numpy"` (`filtra_duas_series`, a mesma recursão, sem compilador) |
| E1-03-02 | PRG1-03 | tolerância entre os dois núcleos | log-verossimilhança 1e-6, estado 1e-8, covariância 1e-10 (teste `test_filtro_em_numpy_faz_a_mesma_conta_de_kf_c`) |
| E1-03-03 | PRG1-03 | onde fica a biblioteca compilada | $ABSSM_PASTA_DE_COMPILACAO ou, por padrão, resultados/.compilado/ na raiz do repositório (fora do controle de versão); o nome do arquivo leva o resumo da fonte, do comando e da primeira linha de '<compilador> --version' |
| E1-03-04 | PRG1-03 | períodos fora da verossimilhança e variância inicial | `periodos_fora_da_verossimilhanca = 5`, `periodos_fora_na_sensibilidade = 8`, `variancia_inicial = 1e4`, em `configs/parte1.toml`, passados como argumento em vez da variável global `DESCARTE` |
| E1-04-01 | PRG1-04 | dias com mais unidades | `dias_da_semana_com_fator = [5, 6, 7]` (sexta a domingo, ctx:2322) no lugar da regra do código antigo "fator quando o efeito sazonal do dia é positivo" (sim:58) |
| E1-04-02 | PRG1-04 | ponto inicial de φ | `phi_inicial = 0.7` e `complemento_do_phi_inicial = 0.3`; o logit é calculado como `log(0.7 / 0.3)` |
| E1-04-03 | PRG1-04 | constantes da busca que só o código fixa | teto da função objetivo 1e12 quando a verossimilhança não é finita (sim:156) e piso 1e-10 do desvio ao converter para a escala log σ² na checagem (sim:152), em `[otimizacao]` |
| E1-04-04 | PRG1-04 | resumo impresso | `resumo_da_simulacao.txt`, com as linhas que o programa antigo imprime ao fim (sim:256-272, sim:290-302) |
| E1-08-01 | PRG1-08 | φ "no limite inferior do intervalo de busca" | `phi_M3 < 0,0185`, nas repetições 0 a 199 de cada cenário (`limiar_phi_no_limite_inferior`) |
| E1-08-02 | PRG1-08 | viés das versões dinâmicas e médias dos modelos com τ constante | viés = média de (estimativa − τ do dia 30) nas repetições 0 a 199; médias dos modelos com τ constante nas 2000 repetições |
| E1-08-03 | PRG1-08 | "cerca de 35% acima" | REQM de M3 dividida pela do espaço de estados com τ constante, ambas nas repetições 0 a 199, em DC e EC |
| E1-08-04 | PRG1-08 | grupos e medidas da discussão do longo prazo | grupo = repetições 0 a 199 com erro absoluto de τ̄ de M3 acima de 0,10; medianas de φ e do desvio-padrão informado dentro e fora do grupo; cobertura com 1,96 |
| E1-08-05 | PRG1-08 | resumos da checagem da otimização | maior `ll_dp48 − ll_dp16`; ajustes com diferença absoluta de τ acima de 0,005; proporção com `ll_dp16 − ll_log16 > 0,1`; sobre as 120 linhas |
| E1-08-06 | PRG1-08 | resumo da sensibilidade | maior diferença absoluta, entre os seis cenários, da REQM e das coberturas de M3 entre 5 e 8 períodos fora |
| E1-08-07 | PRG1-08 | valores das figuras citados | lidos do acompanhamento diário (dias e cenários citados em cada frase) |
| E1-08-08 | PRG1-08 | regime estacionário do exemplo | iterar predição (2.26) e correção (2.27) do modelo (2.30) até a variação de P ficar abaixo de 1e-12; teto de 1 000 000 de períodos, com erro se não convergir |
| E1-08-09 | PRG1-08 | erros-padrão de Monte Carlo | raiz(p(1 − p)/200) no menor e no maior valor entre as coberturas das Tabelas 2.7 e 2.8; raiz(0,95 × 0,05/2000); raiz(2/(R − 1)) para a razão de variâncias |
| E1-08-10 | PRG1-08 | nome e formato da saída | `<resultados>/parte1/numeros_do_texto.json` e `.md`; com `--docs`, também `docs/numeros_do_texto_parte1.md` (gravado só no perfil completo) |
| E1-08-11 | PRG1-08 | regras de conferência | igual, no_maximo e faixa_contem, como na rodada 1; nas duas últimas a comparação entre números já arredondados tem folga de 1e-6 de meia unidade da última casa impressa (FOLGA_RELATIVA_DA_COMPARACAO) |
| E1-08-12 | PRG1-08 | números do perfil rápido | registrados com `confere` vazio (não comparados), salvo os que não dependem da simulação |
| E1-08-13 | PRG1-08 | "19% acima" e erro-padrão "5 pontos" do cenário EN | (média da estimativa − τ̄)/τ̄ e raiz(p(1 − p)/100) com a cobertura p calculada |
| E1-G-13 | PRG1-07 (geral) | tolerância das validações da configuração em ponto flutuante | 1e-12 (TOLERANCIA_DE_VALIDACAO_DA_CONFIGURACAO): perfil semanal de soma zero e complemento_do_phi_inicial = 1 - phi_inicial; não entra em nenhuma conta |
| E1-G-14 | PRG1-06 e PRG1-08 | folga do arredondamento meio para cima | 1e-9 somado antes de truncar (FOLGA_DO_ARREDONDAMENTO), constante do código antigo (tabelas_cap1.py:20), usada nas Tabelas 2.6 a 2.8 e na conferência dos números do texto |
| E1-G-15 | PRG1-02 e PRG1-05 | regressão das figuras | Figuras 2.2 e 2.3 comparadas elemento a elemento com as funções antigas; Figuras 2.4 a 2.9 comparadas com as colunas do CSV guardado e com as constantes e as seis chamadas de figuras_cap1.py, lidas do arquivo sem executá-lo por inteiro (pandas ausente; o arquivo desenha e grava em legado/ ao ser importado) |
| E1-G-16 | PRG1-07 (geral) | caminhos nos registros | arquivos de entrada gravados no manifesto, no log e em numeros_do_texto.json com caminho relativo à raiz do repositório; fora dela, relativo à pasta de trabalho; senão, só o nome |
| E1-G-17 | PRG1-03 e PRG1-04 | identificação do compilador do núcleo em C | a etapa simulacao grava no manifesto, como observações, a primeira linha de '<compilador> --version', o comando de compilação sem caminhos e o nome e a soma de verificação da biblioteca carregada |
| E1-G-18 | PRG1-05 | valores de planejamento desenhados nas figuras | a linha do efeito de longo prazo usa [gerador] efeito_longo_prazo; as faixas de sexta a domingo são calculadas de [gerador] dias_da_semana_com_fator, do número de dias e de [estimacao] periodo_sazonal; mesmos valores que o código antigo escreve direto (figuras_cap1.py:43 e 60) |
| E1-02-04 | PRG1-02 | tolerância das sete conferências de identidade do exemplo do filtro | relativa 1e-5 e absoluta 1e-8, escritas como TOLERANCIA_RELATIVA_DAS_IDENTIDADES e TOLERANCIA_ABSOLUTA_DAS_IDENTIDADES em src/abssm/parte1/exemplo_filtro.py; são os valores padrão de numpy.allclose, que o código antigo usa sem escrever (legado/parte1/exemplo_kalman.py:299-301 e 312-315); só decidem se a etapa exemplo-filtro é interrompida |

## 5. Não verificado

Itens `nao_executado` do validador (`fluxo/parte1/rodada_03/validador.json`). Os números de Monte Carlo do texto só ficam conferidos por simulação refeita depois da execução completa. Nesta parte há código antigo: as tabelas e os números oficiais saem dos CSV guardados (reprodução exata); a simulação refeita é conferida por tolerância e por `ferramentas/compativel_mc.py`.

- **9b. Monte Carlo, simulação completa refeita pelo código novo (200 repetições por cenário, 2000 dos modelos com tau constante, checagem e sensibilidade) comparada com o texto e com os CSV guardados**
  - Comando: `.venv/bin/python -m abssm parte1 tudo --perfil completo --simular --processos 8   (depois, para cada taxa das Tabelas 2.6 a 2.8: .venv/bin/python ferramentas/compativel_mc.py --tipo taxa --texto <célula> --simulado <taxa> --reps <200|2000>)`
  - Motivo: passa de 15 minutos: o texto registra cerca de 63 minutos em dois núcleos (contexto/dissertacao_AnaOvidio.txt:2392); não há registro do tempo com 8 processos nesta máquina (docs/execucao.md só tem a simulação da Parte 1 no perfil rápido). Fica para a autora. Fato observado no perfil rápido e não usado como veredito: refeito nesta máquina, o acompanhamento diário dá M3 no dia 30 do cenário DQ = 0,2347; o CSV guardado dá 0,2376 e o texto imprime 0,238 (ctx:2381). Ver lacuna L1-V-001.
- **11b. compilação do texto em LaTeX com as figuras e tabelas geradas**
  - Comando: `which latexmk pdflatex; ls contexto`
  - Motivo: contexto/ só tem dissertacao_AnaOvidio.txt e LEIAME.md (não há fonte .tex) e latexmk e pdflatex não estão instalados (which não os encontra)
- **12b. sigilo: conteúdo de dados/reais/LEIAME.md (único arquivo rastreado sob dados/)**
  - Comando: ``
  - Motivo: o validador não lê dados/reais/; a autora confirma que o arquivo não contém valores (lacuna L1-V-002). kb/50_requisitos_repositorio.md:132 diz que dados/ fica fora do controle de versão, e .gitignore:3 abre exceção para esse arquivo.

## 6. Mapa Figura/Tabela → código e artefatos sem cálculo

O mapa completo está em `docs/mapa_figuras.md`, seção "Parte 1 (Capítulo 2 e Apêndice A)". Artefatos sem cálculo (`fluxo/parte1/inventario.json`):

- A1-001: fluxograma da organização do capítulo; em legado/parte1 é um desenho TikZ (fluxograma_organizacao.tex), sem Python e sem cálculo; ver lacuna L1-M-006
- A1-010: esquema geométrico da projeção de um vetor sobre col(Z); legado/parte1/README.md:33 informa que o código de origem (operacoes_vetoriais.png) não foi localizado; ver lacuna L1-M-006
- A1-011: tabela em palavras: os dois papéis do filtro de Kalman
- A1-014: comparação em palavras do efeito constante e do efeito variável nos três modelos
- A1-015: definição dos seis cenários em palavras; os valores estão na Seção 2.5.2 e vão para a configuração
- A1-019: resumo em palavras e fórmulas das hipóteses e da variância de cada modelo

## 7. Lacunas em aberto e backlog

Lacunas da especificação (`fluxo/parte1/inventario.json`), sem resposta individual da autora (`fluxo/parte1/APROVACAO.md`); o código segue as propostas do inventário:

- **L1-M-001** (contexto/dissertacao_AnaOvidio.txt:2631): Qual critério definiu 'phi estimado no limite inferior do intervalo de busca' (9% dos ajustes; 21% em DC e 24,5% em EC, também em contexto:2260)? Com monte_carlo_cap1.csv, phi exatamente no limite (0,01799) ocorre em 17,0% (DC), 13,5% (EC) e 5,75% do total; os números do texto saem com phi < 0,0185 (DC 21,0%, EC 24,5%, total 8,6%). Nenhum programa antigo faz essa conta. O código novo usa phi < 0,0185 até a resposta.
- **L1-M-002** (contexto/dissertacao_AnaOvidio.txt:2391): M3 e o espaço de estados com tau constante não se reproduzem bit a bit fora da máquina original (legado/parte1/README.md:42). Nesta máquina (Apple M3, clang), três repetições refeitas com o código antigo deram os estimadores lineares, M1, M2 e M2c iguais ao CSV a menos de 2e-12, e M3 com diferença de até 7,7e-4 em tau30, 1,7e-3 em tau_bar e, em DC, phi diferente (verossimilhança plana). Qual é a regra de aceitação da migração para M3: (a) as tabelas oficiais saem dos CSV guardados em legado/parte1 (reprodução exata) e a simulação refeita é conferida por tolerância, com os limites que o README relata (REQM igual na terceira casa, cobertura até 1,5 ponto), ou (b) outra? O código novo adota (a) até a resposta.
- **L1-M-003** (contexto/dissertacao_AnaOvidio.txt:2390): O texto cita os programas sim_cap1.py, kf.c e figuras_cap1.py pelo nome, e não cita exemplo_kalman.py, exemplos_numericos.py nem tabelas_cap1.py. No repositório novo os nomes mudam (o capítulo agora é o 2). Que caminhos o texto deve citar, nesta frase e na nota de fonte de cada figura? O fluxo entrega o mapa figura/tabela -> comando e módulo em docs/mapa_figuras.md; o texto é atualizado pela autora.
- **L1-M-004** (contexto/dissertacao_AnaOvidio.txt:6052): O título do Apêndice A é 'Demonstrações e contas do Capítulo 1' (também nos cabeçalhos de página, contexto:6093 e 6168), mas a frase seguinte (contexto:6053) e as referências internas dizem Capítulo 2. É resto da numeração antiga?
- **L1-M-005** (contexto/dissertacao_AnaOvidio.txt:2390): O texto afirma que o filtro de Kalman da simulação foi implementado em C (GCC 13.3). O repositório novo deve manter o núcleo em C (exige compilador; README.md:9 restringe a Linux e macOS) ou usar o filtro em NumPy do pacote, com a mesma conta (forma de Joseph, kappa, descarte)? A segunda opção torna a frase do texto desatualizada e pode mudar o ponto em que o otimizador de M3 para. Proposta: manter kf.c como referência de regressão e testar a versão em NumPy contra ele a 1e-10 nos estados filtrados e na verossimilhança; a autora decide qual das duas a simulação usa.
- **L1-M-006** (contexto/dissertacao_AnaOvidio.txt:1168): As Figuras 2.1 (fluxograma em TikZ) e A.1 (esquema da projeção, cujo código não foi localizado, README.md:33) devem ser redesenhadas em Python, como foi pedido para os fluxogramas da Parte 3? Por padrão ficam sem cálculo e o repositório não as recria.
- **L1-M-007** (contexto/dissertacao_AnaOvidio.txt:2389): O texto informa Python 3.13, GCC 13.3 e cerca de 63 minutos em dois núcleos. O ambiente do repositório é Python 3.12.16, NumPy 2.5.5, compilador clang, sem pandas (fluxo/ambiente.json). A tabela de máquina e tempo sairá do manifesto desta máquina. O texto mantém os números da execução original ou passa a citar os do manifesto? E pandas entra como dependência, ou a leitura dos CSV é feita sem ele?
- **L1-M-008** (contexto/dissertacao_AnaOvidio.txt:1883): As figuras antigas da Parte 1 usam uma paleta própria (exemplo_kalman.py:45-52 e figuras_cap1.py:15-21), diferente da paleta única registrada em kb/50_requisitos_repositorio.md (#5B48A8, #E0782A, #555555, #BDBDBD). A legenda da Figura 2.2 fala em linha roxa e linha laranja, o que vale nas duas. As figuras novas mantêm as cores antigas (iguais às que estão no texto) ou adotam a paleta única?

Lacunas abertas nas rodadas (`fluxo/parte1/rodada_03/consenso.json`, campo `lacunas`):

- [construtor] A lacuna L1-M-005 propõe tolerância de 1e-10 entre o filtro em NumPy e o kf.c. Medido nesta máquina, o próprio kf.c compilado com outras opções muda a log-verossimilhança em 1,7e-8 e o estado em 1,7e-10, e o filtro em NumPy difere do kf.c em cerca de 1e-8, 2e-10 e 1e-13 (log-verossimilhança, estado, covariância). Se a autora optar pelo filtro em NumPy, aceita as tolerâncias 1e-6, 1e-8 e 1e-10 e que as estimativas por máxima verossimilhança deixem de coincidir bit a bit com o código antigo?
- [construtor] Com --simular no perfil completo, as figuras, tabelas e números continuam saindo dos CSV guardados (proposta (a) de L1-M-002) e a simulação refeita só é comparada com eles. A autora confirma esse padrão, ou as saídas oficiais devem passar a vir da simulação refeita nesta máquina (--fonte simulacao)?
- [validador] Refeito nesta máquina (Apple M3, gcc = Apple clang 21.0.0), o acompanhamento diário difere dos resultados guardados nas colunas com máxima verossimilhança (tau_M3 até 0,042; phi_M3 até 0,15), e o número "0,238" de M3 no dia 30 do cenário DQ sai 0,235. As figuras e os números oficiais continuam vindo dos CSV guardados (L1-M-002, L1-C-002)? Se passarem a vir da simulação refeita, esse número do texto muda.
- [validador] dados/reais/LEIAME.md está no controle de versão por exceção do .gitignore, enquanto kb/50_requisitos_repositorio.md:132 diz que dados/ fica fora. A autora confirma que a exceção é desejada e que o arquivo não contém valores?

Backlog: `fluxo/parte1/BACKLOG.md` (P1-REV-009).

Observações dos pareceres da rodada 03 sem pendência (`rodada_03/revisor.json`, campo `resumo`): cabeçalhos de `docs/escolhas_de_implementacao.md`, `docs/mapa_figuras.md` e `pyproject.toml` ainda citam `contexto/dissertacao_AnaOvidio.md`, que não existe mais; nesta máquina o comando `gcc` é o Apple clang 21.0.0, e o texto relata GCC 13.3.
