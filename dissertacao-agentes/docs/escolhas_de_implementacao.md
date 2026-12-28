# Escolhas de implementação

O que o programa precisa e o texto não fixa. Nada aqui vem do texto: cada linha é uma escolha, com a
justificativa e a linha que mostra a ausência ou a ambiguidade. `ctx:N` é `contexto/dissertacao_AnaOvidio.md:N`;
`sim`, `res`, `dim` e `fig` são os programas de `legado/parte3/` (`parte3_simulacao.py`, `parte3_restricoes.py`,
`parte3_dimensiona.py`, `parte3_figuras.py`).

Os programas PRG3-01 a PRG3-04 têm código antigo: foram migrados sem mudança de algoritmo, parametrização,
ordem dos sorteios, sementes e valores de planejamento (testes em `tests/regressao/`). As divergências entre o
código antigo e o texto listadas na especificação (`fluxo/parte3/especificacao.md`, Seção 6) foram mantidas
como no código antigo; não são escolhas novas.

## Parte 3, geral (estrutura do repositório)

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E3-G-01 | formato e lugar dos valores de planejamento | `configs/parte3.toml` (TOML, lido com `tomllib`), validado ao carregar; textos dos fluxogramas em `configs/parte3_fluxogramas.toml` | TOML está na biblioteca padrão do Python 3.12; os valores são as constantes do código antigo (sim:20-28, res:31), com a linha ao lado | ctx:4892 cita os programas, não como os valores são guardados |
| E3-G-02 | perfil `rapido` | 200 réplicas sem grafo, 4 com hiperparâmetros estimados, 40 com grafo; restrições com 400 por amostra, 8 e 4 com hiperparâmetros estimados; 50 sorteios de frações | só testa o encadeamento em cerca de um minuto; os números do perfil rápido não são os da dissertação | ctx:4892 dá só as réplicas da execução completa |
| E3-G-03 | pastas de saída | perfil `completo`: `resultados/`, `figuras/`, `tabelas/` (como o código antigo); perfil `rapido`: `resultados/rapido/`, `resultados/rapido/figuras/`, `resultados/rapido/tabelas/` | uma execução rápida nunca sobrescreve os resultados completos | ctx:4892 não trata de pastas |
| E3-G-04 | manifesto e log | `<pasta de resultados>/parte3/<etapa>/manifesto.json` e `execucao.log`; caminhos relativos à pasta de trabalho | requisito de `kb/50_requisitos_repositorio.md`; caminho relativo evita gravar o nome do usuário | o código antigo grava só `segundos` (sim:179) |
| E3-G-05 | retomada de execução interrompida | arquivo `parte3_simulacao.parcial.json` / `parte3_restricoes.parcial.json`, gravado a cada cenário concluído, com assinatura (perfil e configuração inteira) e o bloco `tempo` (início da primeira chamada, segundos já gastos, número de retomadas; ver E3-G-18); `--do-zero` ignora; `--so-emv` mantido do código antigo (res:272) | as sementes de cada cenário são filhas criadas de uma vez (`SeedSequence(semente).spawn(n)`), iguais às de `spawn(1)` sucessivos do código antigo (teste `test_sementes_dos_cenarios_iguais_as_do_legado`), então retomar não muda resultado | o código antigo não retoma a simulação (sim:179) |
| E3-G-06 | nomes dos arquivos e das chaves dos resultados | os do código antigo (`parte3_simulacao.json/.csv`, `parte3_restricoes.json`, `parte3_previsto.json`, `fig_3_*.pdf`, `tab_3_*.tex`; chaves `T`, `n`, `viavel`...) | permite comparar campo a campo com o código antigo (`tests/regressao/test_ponta_a_ponta.py`) | — |
| E3-G-07 | valores de planejamento fora das assinaturas | as funções migradas não têm mais valor padrão para alfa, poder, desvios, limites de n e passo; tudo vem de `configs/parte3.toml` ou do arquivo de resultados | regra "nada de escolha escondida em valor padrão"; os valores são os mesmos (teste `test_valores_de_planejamento_sao_os_do_legado`) | dim:125, dim:147 tinham os valores como padrão |
| E3-G-08 | número de linhas de execução das bibliotecas numéricas | `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` e `MKL_NUM_THREADS` iguais a 1 em todas as etapas | o código antigo faz isso em parte3_restricoes.py (res:16); estendido às demais etapas para não disputar núcleos com os processos da simulação; não altera resultados (regressão de ponta a ponta) | sim não fixa |
| E3-G-09 | `python -m abssm parte3 sugere` | utilitário de terminal, sem perfil e sem manifesto; imprime o mesmo texto do sugestor antigo | é uma consulta interativa, não gera artefato do texto (dim:174) | — |
| E3-G-10 | Tabela 3.4 quando não há desenho aceito | a tabela é gravada sem asterisco e o log recebe um aviso | o código antigo interrompe com erro (`min` de lista vazia, fig:376), o que só ocorre com poucas réplicas; com resultados iguais o texto gerado é idêntico | — |
| E3-G-11 | aparência da Figura 3.4 | `aparencia_da_fronteira = "padrao"` em `configs/parte3.toml`; a variante `computacional` do código antigo (fig:120) foi mantida e é selecionável | a legenda (ctx:4616) descreve a aparência padrão; lacuna L3-M-010 pede confirmação | ctx:4616 |
| E3-G-12 | alfa, poder, regiões e custos nas figuras e previsões | lidos do arquivo de resultados ou da configuração, em vez dos literais do código antigo (fig:181, fig:254, fig:350) | mesmos valores; evita constante repetida | — |
| E3-G-13 | ambiente de testes | `pytest` com `pythonpath = ["legado/parte3"]` em `pyproject.toml`; os testes importam os programas antigos sem alterá-los; marcador `lento` | exigência do teste de regressão | — |
| E3-G-14 | versão do Python | `requires-python >= 3.12` | resposta da autora ("pode ser acima de 3.12", `fluxo/parte3/APROVACAO.md:36`); o texto cita Python 3.13 (ctx:4892) | ctx:4892 |
| E3-G-15 | mensagens de bibliotecas de terceiros no log | `fontTools` e `matplotlib` só a partir de aviso | cada PDF gravado gera centenas de linhas informativas da incorporação de fontes | — |
| E3-G-16 | log-verossimilhança quando o determinante da covariância da inovação não é finito e positivo | o filtro devolve −1e10 (constante `VEROSSIMILHANCA_INVALIDA` de `src/abssm/nucleo/kalman.py`); a ocorrência é emitida só em nível DEBUG e não aparece em `execucao.log`; o desfecho de cada réplica fica nos resultados (`emv_convergiu`) e a taxa de convergência nos resumos de PRG3-07 | é o valor do código antigo (sim:70, res:62) e a regressão depende dele; fica no núcleo, que não lê configuração, porque não é valor de planejamento (só faz o otimizador rejeitar o ponto); registrar cada ocorrência exigiria mexer no caminho numérico do otimizador, em vários processos | ctx:4888 descreve a maximização e não cita o caso |
| E3-G-17 | tolerância da validação "o padrão semanal soma zero" | 1e-12 (constante `TOLERANCIA_DA_SOMA_DO_PADRAO_SEMANAL` de `src/abssm/parte3/parametros.py`) | arredondamento da soma de sete valores em ponto flutuante; só valida o arquivo de configuração e não entra em nenhuma conta | ctx:4884 dá os sete valores, não uma tolerância |
| E3-G-18 | tempo de uma execução retomada no manifesto e em `docs/execucao.md` | o arquivo parcial guarda início da primeira chamada, segundos já gastos e retomadas; o manifesto grava `inicio_da_primeira_execucao`, `retomadas` e `duracao_acumulada_segundos` além de `inicio`, `fim` e `duracao_segundos` desta chamada; a tabela usa o início original e a duração acumulada e tem a coluna Observações; com `--so-emv`, o tempo anterior vem do manifesto da execução que gravou o resultado mantido. Limite: se o processo é encerrado à força, o tempo depois do último resultado parcial gravado não é contado (com erro ou Ctrl+C ele é gravado) | a tabela de máquina e tempo deve sair dos manifestos sem correção manual (`kb/50_requisitos_repositorio.md`, requisito 3) | o código antigo grava só `segundos` (sim:179) |
| E3-G-19 | configuração copiada no manifesto | cada etapa copia o arquivo que de fato leu e o caminho dele (`arquivo_de_configuracao`): `configs/parte3.toml` (ou `--config`) em todas, exceto `fluxogramas`, que copia `configs/parte3_fluxogramas.toml` (ou `--config-fluxogramas`) | "configuração usada (cópia)" de `kb/50_requisitos_repositorio.md` | — |
| E3-G-20 | fração tratada aceita na configuração | só 0,5; outro valor é recusado ao carregar, com a explicação | os cenários com grafo sorteiam o tratamento por inteiros 0/1 (sim:146, res:143), que só representam π = 1/2; outro valor entraria nas fórmulas e seria ignorado na geração. O sorteio não foi trocado para não mudar a sequência do gerador | ctx:4884 fixa π = 1/2 no exemplo |
| E3-G-21 | constantes que só o código antigo fixa e que foram para `configs/parte3.toml` nesta rodada | `restricoes.limite_da_taxa_observada = 1e-3` (res:211: o poder simulado é limitado a [1e-3; 1 − 1e-3] antes de inverter a normal); grades das Figuras 3.3 e 3.7 em `[figuras]` (expoentes 3 a 5 com 80 pontos, fig:72; 2 a 4,3 com 40 pontos, fig:84; κ_min de 0,3 a 1 com 100 pontos, fig:193) | mesmos valores do código antigo, agora fora do código (regressão: `test_formulas_e_proximo_desenho_iguais_ao_legado`, `test_figuras_*_iguais_as_do_legado`) | ctx:4654 não cita o limite; ctx:4520, ctx:4538 e ctx:4862 dão as faixas dos eixos, não o número de pontos |
| E3-G-22 | linhas da Tabela 3.5 e da Figura 3.8 | montadas da configuração (`otimizacao.duracao_do_exemplo`, `restricoes.duracoes_emv`) por `comparacao.cenarios_das_restricoes`; cenário esperado e ausente do arquivo de resultados é pulado com aviso no log | com a configuração atual a lista é a constante `CEN_RESTR` do código antigo (fig:325-335), que pula o ausente em silêncio (fig:346, fig:399) | — |

## PRG3-05 tabela_erros_padrao_grafo (Tabela 3.3)

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E3-05-01 | função de cada célula | raiz da variância pela recursão de covariância com a esperança de X'X (a função migrada de dim:109-121), com n = 1.000 e n = 2.000, e não a forma fechada | a legenda diz "planejados pela equação (3.19)" | ctx:4794 |
| E3-05-02 | desvios dos choques da linha de base | (0,10; 0,005; 0,05), os do exemplo | a legenda não os cita; pela Seção 3.4 a variância não depende deles | ctx:4794, ctx:4884 |
| E3-05-03 | coluna do número efetivo de vizinhos | m − 1 (9 e 19) | "cada unidade tem m − 1 vizinhos" | ctx:4778 |
| E3-05-04 | arredondamento e formato | três casas, vírgula decimal, ponto de milhar; só o ambiente `tabular`, como as demais tabelas (fig:274) | formato impresso | ctx:4798 |
| E3-05-05 | nome do arquivo | `tabelas/tab_3_3_erros_padrao_grafo.tex` | nenhum programa antigo grava esta tabela | — |

## PRG3-06 conferencias_numericas

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E3-06-01 | conferência da equação (3.8) | π em {0,3; 0,5; 0,7}, desvios da linha de base vezes {0,5; 1; 3}, n = 254, T = 28; critério: diferença relativa < 1e-6 | o texto diz só "diferentes valores" e "seis casas decimais" | ctx:4446 |
| E3-06-02 | "difere de 1 na sexta casa decimal" | \|razão − 1\| < 5e-6, com n = 10^9 e T em {14, 28, 56} | o texto fixa n e T, não a tolerância | ctx:4500 |
| E3-06-03 | grade da aproximação (3.13) | T em {28, 56, 84, 112}, n em {100, 254, 300, 684}; medida 1 − V_aprox/V_exata; critério: mínimo e máximo arredondam para 3% e 17% | o texto dá os extremos e o resultado | ctx:4518 |
| E3-06-04 | sensibilidade à linha de base | desenhos (254; 28) e os seis viáveis da fronteira de efeito variável; desvios divididos e multiplicados por 2; critério: máximo arredonda para 1% | "nos exemplos do capítulo" | ctx:4518 |
| E3-06-05 | frações sorteadas | 1.000 sorteios (50 no perfil rápido) de n_1t ~ Binomial(254; 1/2) em 28 períodos; semente 20261210 (continua a série 20261207 a 20261209); relatam-se mínimo, média, máximo e fração dos sorteios na faixa; critério: a média está entre 0,1% e 0,5% | o texto dá o desenho e a faixa, não os sorteios nem a semente | ctx:4474 |
| E3-06-06 | dispersão usada em 10.842 e 1,53 | o valor simulado sem arredondar (1,2033), lido de `parte3_simulacao.json` | com 1,20 a conta dá 10.831 | ctx:4474 |
| E3-06-07 | κ do candidato mais fino | 4/9, pela expressão (m_cand − 1)/(m − 1); grava-se também a conta com 0,44 literal, sem comparar | decisão da autora (`fluxo/parte3/APROVACAO.md:18`) | ctx:4860, ctx:4880 |
| E3-06-08 | custos com o mesmo valor crítico | menor n com poder interno 0,82 e valor crítico z_0,98, J = nT + 200T | o texto dá só os resultados | ctx:4928 |
| E3-06-09 | arredondamento das durações | teto do valor real e depois o menor múltiplo de 7 que o cobre | o texto imprime os pares sem enunciar a regra | ctx:4808, ctx:4860 |
| E3-06-10 | saída | `parte3_conferencias.json`: por número, valor calculado, impresso, linha do texto, critério e `confere` | nenhum programa antigo grava estes números | — |
| E3-06-11 | critério geral de "confere" | o valor calculado, arredondado nas casas impressas, é igual ao impresso; itens sem número impresso têm `confere` nulo | o texto não define tolerância | — |
| E3-06-12 | réplicas e quantil na margem de Monte Carlo | R = 10.000 nas margens 0,004 e 0,008; o multiplicador é o quantil normal de ordem 0,975 calculado (`norm.ppf`), e não a constante 1,96 de `teste.quantil_dos_limites`; os dois valores ficam em `[conferencias]` de `configs/parte3.toml` (`replicas_da_margem`, `quantil_da_margem`) | é o R por amostra e o "z0,975" do texto; o texto não diz se o quantil é o exato ou o arredondado 1,96 (as margens impressas, com três casas, saem iguais nos dois casos) | ctx:4696 |
| E3-06-13 | conferências além da lista do inventário | coluna "Planejado" da Tabela 3.6 e poderes com candidatos (duas e três casas; ctx:4880, ctx:4934-4960), identidade do Apêndice B.1 (determinante −1, covariância nula; ctx:5806), regra dos 16 (15,7; ctx:4380), número de avaliações da bisseção (13 ou 14; ctx:4586), quantis 1,96, 0,84 e 2,80 (ctx:4348), variância total 3,45 (ctx:4530), n = 254 e n = 684 (ctx:4570), totais das fronteiras 7.070 a 7.168 e 35.280 a 10.640 e durações 7 e 14 inviáveis (ctx:4594), média aritmética 10 (ctx:4760), fator 4 com κ_min = 0,5 (ctx:4880) e duração robusta 49 (ctx:4880). A lista completa é a dos identificadores de `parte3_conferencias.json` (64 itens), gerada por uma função por seção em `src/abssm/parte3/conferencias.py` | são números determinísticos impressos; todos seguem a regra geral E3-06-11 | ctx:4348, ctx:4594, ctx:4880 |
| E3-06-14 | tolerâncias da identidade do Apêndice B.1 | relativa 1e-12 para Var(e) e Var(u) contra as formas fechadas, absoluta 1e-18 para a covariância nula e 1e-12 para \|det + 1\| da transformação; em `configs/parte3.toml`, `[conferencias]`, chaves `*_do_apendice_b1` | o texto enuncia igualdades exatas; a conta em ponto flutuante precisa de tolerância, fixada perto da precisão da máquina (as variâncias são da ordem de 1e-2) | ctx:5806 |

## PRG3-07 resumos_da_simulacao

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E3-07-01 | taxas condicionais a σ_ξ estimado abaixo de 0,005 | dentro: taxa conjunta / fração; fora: (taxa total − conjunta) / (1 − fração), nos cenários sem efeito com hiperparâmetros estimados | o texto dá só as taxas | ctx:4982 |
| E3-07-02 | cenários dos diagnósticos (convergência, frações, médias de φ) | gravam-se três variantes de cada caso (sem e com novidade): só sem efeito, só com efeito e as duas reunidas (média ponderada pelas réplicas). A variante indicada como principal para a comparação com o texto (campo `variante_principal = "sem_efeito"`) é a das réplicas sem efeito, e a convergência é resumida pelo mínimo e pelo máximo dos quatro cenários (sem e com novidade, sem e com efeito). O campo `criterio_da_variante_principal` do arquivo repete que isto é escolha, não informação do texto | é a proposta do inventário (PRG3-07, item 2): o trecho trata do erro tipo I, o que sugere as réplicas sem efeito. A autora respondeu "nao sei responder" (`fluxo/parte3/APROVACAO.md:35`): a lacuna L3-M-008 segue aberta e só a execução completa permite dizer qual variante reproduz os números. Execução completa de 24/12/2026 (`resultados/parte3_resumos.json`): a variante sem efeito dá 36% e 43%, 0,28 e 0,31, 0,09 e 0,11, e médias de φ de 0,35 e 0,56, iguais aos impressos; a com efeito dá 34% e 45% e médias 0,38 e 0,55, e a reunida, 35% e 44% e médias 0,36 e 0,56, que não coincidem. A faixa de convergência não coincide em nenhuma leitura: 99,0% a 99,6% nos quatro cenários, diante de 98,6% a 99,5% do texto | ctx:4982 |
| E3-07-03 | resumos das fronteiras | mínimo, máximo e média de erro e poder iniciais, de c, dos limites e do acréscimo de n nos pontos viáveis das duas fronteiras; contagem dos intervalos de 95% do erro inicial inteiramente acima de alfa | o texto dá os resumos, não a conta | ctx:4928 |
| E3-07-04 | "doze poderes planejados" | as linhas da Tabela 3.6 com poder planejado, exceto as de hiperparâmetros estimados; pertence se \|planejado − taxa\| ≤ 1,96 ep | critério enunciado sem a lista | ctx:4892, ctx:4982 |
| E3-07-05 | estimativa média do candidato mais fino | média de `est_global_m5` no cenário `grafo_H1` | "metade do efeito é direta", 21 períodos | ctx:4982 |
| E3-07-06 | saída | `parte3_resumos.json`, com bloco `impressos_no_texto` (valores e linhas) e o campo `comparavel_com_o_texto` (falso no perfil rápido) | a comparação estatística com o texto é feita fora do programa, por `ferramentas/compativel_mc.py`, só com execução completa | — |

## PRG3-08 fluxogramas (Figuras 3.1 e 3.5)

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E3-08-01 | biblioteca | Matplotlib (caixas, losangos e setas), sem dependência nova | as figuras do capítulo usam Matplotlib; a autora pediu "um código em py" (`fluxo/parte3/APROVACAO.md:28`) | ctx:4892 |
| E3-08-02 | geometria da Figura 3.1 | sete caixas numeradas em fila, 6,5 × 2,45 pol, fonte 6,2 pt, vão maior entre os passos 6 e 7 para o rótulo "aceito"; nota em caixa tracejada abaixo, sem seta | o contexto traz só os textos; lacuna L3-M-010 | ctx:4266-4296 |
| E3-08-03 | geometria da Figura 3.5 | coluna vertical (Entradas, a) a d), dois losangos, saídas), 6,2 × 7,3 pol; "Aumenta n" e "Duração T inviável" à direita | idem | ctx:4656-4694 |
| E3-08-04 | textos | os das linhas citadas, em notação matemática do Matplotlib, em `configs/parte3_fluxogramas.toml`; "ltro" e "ver- ica" lidos como "filtro" e "verifica" | a exportação perdeu a ligadura "fi" | ctx:4272, ctx:4288 |
| E3-08-05 | ligações da Figura 3.1 | 1→2→…→7; "aceito" em 6→7; "não aceito: aumenta n ou T" em seta que sai do passo 6 e volta a ele | o texto dá os rótulos, não as ligações | ctx:4292-4294 |
| E3-08-06 | ligações da Figura 3.5 | Entradas→a)→b)→c)→d)→decisão do erro→(sim) decisão do poder→(sim) aceito→repete para cada T; "não" do erro, "recalibra", volta a b); "não" do poder→"Aumenta n", de onde "repete a verificação" volta a d) e "se n > n_max ou após oito verificações" leva a "Duração T inviável" | segue os passos da Subseção 3.3.1 | ctx:4648-4692 |
| E3-08-07 | cores | a) e c) em lilás, b) e d) em laranja (cores do código antigo, fig:19, clareadas com 80% de branco, borda na cor cheia); demais caixas em cinza `#F2F2F2`; Figura 3.1 toda neutra | a legenda só diz o que lilás e laranja significam | ctx:4694 |
| E3-08-08 | quebra de linha dos textos | por largura em caracteres, sem dividir fórmulas | detalhe de desenho | — |
| E3-08-09 | arquivos | `fig_3_1_procedimento.pdf` e `fig_3_5_algoritmo.pdf` | padrão `fig_3_*.pdf` do código antigo (fig:428) | — |
| E3-08-10 | critério de conferência | teste automático: cada texto aparece uma vez, cores de a) a d) conforme a legenda, mesma figura em duas execuções; a semelhança com a figura impressa é conferida pela autora | não há imagem de referência | ctx:4296 |

---

# Parte 1 (Capítulo 2 e Apêndice A)

Nesta parte, `ctx:N` é `contexto/dissertacao_AnaOvidio.txt:N`; `sim`, `kf`, `ek`, `en`, `fig`, `tab`, `gt` e
`lm` são `sim_cap1.py`, `kf.c`, `exemplo_kalman.py`, `exemplos_numericos.py`, `figuras_cap1.py`,
`tabelas_cap1.py`, `gerar_tudo.py` e `README.md` de `legado/parte1/`.

Os programas PRG1-01 a PRG1-07 têm código antigo: foram migrados sem mudança de algoritmo, parametrização,
ordem dos sorteios, sementes e valores de planejamento. Os testes de `tests/regressao/test_parte1_*.py`
comparam cada função com a antiga (mesma entrada, mesma semente, mesma saída, bit a bit, inclusive nas
estimativas por máxima verossimilhança quando as duas versões rodam na mesma máquina). As divergências entre o
código antigo e o texto listadas na especificação (`fluxo/parte1/especificacao.md`, Seção 6) foram mantidas como
no código antigo; não são escolhas novas. As lacunas L1-M-001 a L1-M-008 seguem sem resposta da autora
(`fluxo/parte1/APROVACAO.md`); onde o código precisou de um valor, vale a proposta do inventário, indicada
abaixo, e a troca é de uma linha de `configs/parte1.toml`.

## Parte 1, geral (estrutura)

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E1-G-01 | formato e lugar dos valores de planejamento | `configs/parte1.toml`, validado ao carregar (`src/abssm/parte1/parametros.py`); cada valor com a linha do texto e a do código antigo | mesma convenção da Parte 3 (E3-G-01); os valores são as constantes do código antigo (sim:14-34, ek:28-37, en:8-9) | ctx:2390 cita os programas, não como os valores são guardados |
| E1-G-02 | perfil `rapido` | 2 repetições das versões dinâmicas, 4 dos modelos com τ constante, 2 do espaço de estados com τ constante na novidade, 1 de checagem por cenário, 2 de sensibilidade; os 30 dias do acompanhamento diário não são reduzidos | testa o encadeamento em cerca de um minuto em oito núcleos; os números não são os da dissertação, e a etapa `numeros` não os compara com o texto | ctx:2395 dá só as repetições do estudo completo |
| E1-G-03 | pastas e nomes de saída | resultados em `<resultados>/parte1/`; figuras `fig_2_N_<nome antigo>.pdf`; tabelas `tab_2_N_<nome antigo>.tex`; CSV com os nomes antigos sem o sufixo `_cap1` (`monte_carlo.csv`, `estimativas_diarias.csv`, `checagem_inicios.csv`, `monte_carlo_descarte8.csv`); perfil rápido em `resultados/rapido/` | padrão de nomes com o número do texto (`kb/50_requisitos_repositorio.md`); as colunas dos CSV são as do código antigo, na mesma ordem (teste `test_colunas_iguais_as_dos_csv_guardados`) | ctx:2391 diz só que os arquivos de resultados acompanham o texto |
| E1-G-04 | CSV sem pandas | leitura e gravação em `src/abssm/infra/tabular.py` (biblioteca padrão e NumPy); números gravados com `repr`, que volta sem perda; as medidas das tabelas reproduzem o tratamento de células vazias do pandas | pandas não está no ambiente registrado (`fluxo/ambiente.json`; lacuna L1-M-007) e o texto não o cita; as Tabelas 2.6 a 2.8 saem idênticas às do código antigo (`test_tabelas_dos_guardados_iguais_as_do_codigo_antigo`) | ctx:2389-2390 lista NumPy, SciPy e Matplotlib |
| E1-G-05 | o filtro da Parte 1 não reutiliza `abssm.nucleo.kalman` | módulo próprio, `src/abssm/parte1/filtro.py` | o filtro antigo da Parte 1 difere do da Parte 3 em pontos que mudam os números: forma de Joseph (kf:23-27), períodos iniciais fora da verossimilhança (kf:29), devolução de −infinito com determinante não positivo (kf:21) e variância inicial κ I; migrar exige a mesma conta | — |
| E1-G-06 | fonte dos resultados das etapas `figuras`, `tabelas` e `numeros` | opção `--fonte guardados|simulacao`; padrão por perfil em `configs/parte1.toml`: `guardados` (os quatro CSV de `legado/parte1`) no perfil completo e `simulacao` no rápido; `--fonte guardados` é recusado fora do perfil completo; `tudo` só refaz a simulação com `--simular` (ou quando a fonte é `simulacao`) | proposta (a) da lacuna L1-M-002: as tabelas oficiais saem dos resultados guardados, porque M3 não se reproduz bit a bit em outra máquina (lm:51); `gerar_tudo.py` também só simula com `--simular` (gt:13-15) | lacuna L1-M-002, sem resposta |
| E1-G-07 | etapa `comparacao` | compara a simulação refeita com os CSV guardados: colunas dos estimadores sem otimização a 1e-9 nas linhas comuns; no perfil completo, também REQM de cada célula das Tabelas 2.6 a 2.8 igual na terceira casa e coberturas a no máximo 1,5 ponto percentual; diferença fora da regra vai para o log como aviso e para `comparacao_com_guardados.json` | é a regra proposta na lacuna L1-M-002 (especificação, Seção 5); os limites ficam em `[comparacao]` de `configs/parte1.toml` | lacuna L1-M-002, sem resposta |
| E1-G-08 | retomada da simulação | `simulacao.parcial.json`, gravado a cada 96 tarefas concluídas (`tarefas_entre_gravacoes`), com a assinatura da configuração; `--do-zero` ignora; lógica em `src/abssm/infra/retomada.py`, cópia pública das funções internas da Parte 3 | cada tarefa (cenário, repetição) tem sementes próprias (5000 + r e 10000 + r; 30000 + d no diário), então retomar não muda resultado (teste `test_simulacao_retomada_da_o_mesmo_resultado`); o módulo da Parte 3 não foi alterado para não mexer em código já aprovado | o código antigo não retoma (sim:279-289) |
| E1-G-09 | paralelismo | `--processos N`; lotes de `tarefas_por_lote = 4`, como `chunksize=4` do código antigo (sim:281-289) | a ordem das linhas dos CSV é a das tarefas, não a de conclusão; o número de processos não muda resultado | ctx:2392 cita "dois núcleos" como medida de tempo |
| E1-G-10 | aparência das figuras | cores, marcadores e tamanhos do código antigo (ek:45-52, fig:15-21); cada figura é desenhada dentro de um contexto próprio do Matplotlib, sem alterar a configuração global; só PDF (o código antigo grava também PNG) | migração; a paleta única de `kb/50_requisitos_repositorio.md` não foi aplicada porque a lacuna L1-M-008 está sem resposta; PNG não é usado pelo texto | lacuna L1-M-008 |
| E1-G-11 | textos dos títulos impressos pelos exemplos | "Exemplo da Seção 2.1.5" e "2.2.3" no lugar de "1.1" e "1.2" | o capítulo mudou de número; as 27 linhas de conteúdo são idênticas às do programa antigo (`test_texto_dos_exemplos_igual_ao_do_programa_antigo`) | — |
| E1-G-12 | medida indefinida nas tabelas | célula `n/d` quando nenhuma repetição tem a estimativa | só ocorre com pouquíssimas repetições (perfil rápido); o código antigo escreveria `nan` | — |

## PRG1-02 exemplo do filtro

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E1-02-01 | corpo em LaTeX das Tabelas 2.2 e 2.3 | arquivos `tab_2_2_exemplo_filtro_dados.tex` e `tab_2_3_exemplo_filtro.tex`, com as células no arredondamento do texto e vírgula decimal | o código antigo só imprime as tabelas no terminal (ek:263-289); os valores vêm das mesmas funções | ctx:1818-1824 e ctx:1856-1862 dão as células, não um arquivo |
| E1-02-02 | conferência do período 2 em frações | as médias são convertidas com `Fraction(...).limit_denominator(1000)`, como no código antigo (ek:237-238) | migração; as médias têm duas casas decimais | — |
| E1-02-03 | variância inicial da demonstração com períodos anteriores | 1e8 (ek:334), em `configs/parte1.toml` | com períodos anteriores ao teste o limite difuso exato do código antigo não se aplica (ek:108) | ctx:1900-1904 descreve a demonstração em palavras |

## PRG1-03 filtro de duas séries

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E1-03-01 | núcleo do filtro | `nucleo = "c"` em `configs/parte1.toml`: `src/abssm/parte1/kf.c`, cópia byte a byte de `legado/parte1/kf.c`, compilada com o mesmo comando do código antigo (`gcc -O3 -march=native -shared -fPIC`, sim:7-10); alternativa `nucleo = "numpy"` (`filtra_duas_series`, a mesma recursão, sem compilador) | o texto afirma que o filtro foi implementado em C (ctx:2390) e a regressão bit a bit com o código antigo depende disso; a lacuna L1-M-005 está sem resposta, e a troca é de uma linha | lacuna L1-M-005 |
| E1-03-02 | tolerância entre os dois núcleos | log-verossimilhança 1e-6, estado 1e-8, covariância 1e-10 (teste `test_filtro_em_numpy_faz_a_mesma_conta_de_kf_c`) | a tolerância de 1e-10 proposta na lacuna L1-M-005 não é atingível: com variância inicial 1e4 a conta é mal condicionada nos primeiros períodos, e o próprio `kf.c` compilado com outras opções (`-O0 -ffp-contract=off`) muda a log-verossimilhança em 1,7e-8 e o estado em 1,7e-10; NumPy e C diferem em cerca de 1e-8, 2e-10 e 1e-13 | — |
| E1-03-03 | onde fica a biblioteca compilada | `$ABSSM_PASTA_DE_COMPILACAO` ou `<pasta temporária do sistema>/abssm_compilado/kf_<soma de verificação da fonte e do comando>.so`; gravação atômica; erro claro, que cita `nucleo = "numpy"`, se o compilador faltar | o código antigo grava `kf.so` ao lado do programa (sim:8), o que sujaria `src/`; o nome com a soma de verificação recompila quando a fonte ou as opções mudam | — |
| E1-03-04 | períodos fora da verossimilhança e variância inicial | `periodos_fora_da_verossimilhanca = 5`, `periodos_fora_na_sensibilidade = 8`, `variancia_inicial = 1e4`, em `configs/parte1.toml`, passados como argumento em vez da variável global `DESCARTE` | mesmos valores (ctx:2363, ctx:2405; sim:21, sim:297) | — |

## PRG1-04 simulação

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E1-04-01 | dias com mais unidades | `dias_da_semana_com_fator = [5, 6, 7]` (sexta a domingo, ctx:2322) no lugar da regra do código antigo "fator quando o efeito sazonal do dia é positivo" (sim:58) | as duas regras dão os mesmos dias com o perfil semanal do texto (teste `test_calendario_do_gerador`), e a do texto não depende do perfil | — |
| E1-04-02 | ponto inicial de φ | `phi_inicial = 0.7` e `complemento_do_phi_inicial = 0.3`; o logit é calculado como `log(0.7 / 0.3)` | reproduz bit a bit a constante do código antigo (sim:26); `log(0.7 / (1 - 0.7))` difere no último bit e mudaria as trajetórias do otimizador | ctx:2362 dá φ inicial 0,7 |
| E1-04-03 | constantes da busca que só o código fixa | teto da função objetivo 1e12 quando a verossimilhança não é finita (sim:156) e piso 1e-10 do desvio ao converter para a escala log σ² na checagem (sim:152), em `[otimizacao]` | migração; valores fora do código | ctx:2360-2368 descreve a busca e não cita esses casos |
| E1-04-04 | resumo impresso | `resumo_da_simulacao.txt`, com as linhas que o programa antigo imprime ao fim (sim:256-272, sim:290-302) | fica registrado em arquivo, com manifesto, em vez de só no terminal | — |

## PRG1-08 números do texto corrido (inferido do texto)

O texto dá os números, não as contas. As definições abaixo são as escolhas propostas no inventário
(`fluxo/parte1/inventario.json`, PRG1-08, `nao_determinado_pelo_texto`), sem decisão contrária da autora; com
elas os 58 números (N1-01 a N1-58) coincidem com o texto no arredondamento impresso
(`docs/numeros_do_texto_parte1.md`).

| Id | Item | Escolha | Justificativa | Onde o texto não fixa |
|---|---|---|---|---|
| E1-08-01 | φ "no limite inferior do intervalo de busca" | `phi_M3 < 0,0185`, nas repetições 0 a 199 de cada cenário (`limiar_phi_no_limite_inferior`) | reproduz 9%, 21% e 24,5%; com φ no limite exato saem 5,75%, 17,0% e 13,5% (teste `test_criterio_de_phi_no_limite_e_o_da_lacuna`) | ctx:2260, ctx:2631-2632; lacuna L1-M-001, sem resposta |
| E1-08-02 | viés das versões dinâmicas e médias dos modelos com τ constante | viés = média de (estimativa − τ do dia 30) nas repetições 0 a 199; médias dos modelos com τ constante nas 2000 repetições | o texto diz só "o viés no último dia" | ctx:2578, ctx:2435 |
| E1-08-03 | "cerca de 35% acima" | REQM de M3 dividida pela do espaço de estados com τ constante, ambas nas repetições 0 a 199, em DC e EC | dá 1,350 e 1,339 | ctx:2468 |
| E1-08-04 | grupos e medidas da discussão do longo prazo | grupo = repetições 0 a 199 com erro absoluto de τ̄ de M3 acima de 0,10; medianas de φ e do desvio-padrão informado dentro e fora do grupo; cobertura com 1,96 | o texto cita os valores sem definir o grupo | ctx:2619-2624 |
| E1-08-05 | resumos da checagem da otimização | maior `ll_dp48 − ll_dp16`; ajustes com diferença absoluta de τ acima de 0,005; proporção com `ll_dp16 − ll_log16 > 0,1`; sobre as 120 linhas | o código antigo grava as colunas e não resume (sim:245-253) | ctx:2371-2373 |
| E1-08-06 | resumo da sensibilidade | maior diferença absoluta, entre os seis cenários, da REQM e das coberturas de M3 entre 5 e 8 períodos fora | o código antigo imprime as medidas de cada execução (sim:302), não a diferença | ctx:2405-2407 |
| E1-08-07 | valores das figuras citados | lidos do acompanhamento diário (dias e cenários citados em cada frase) | o texto cita valores lidos das figuras | ctx:2380-2381, ctx:2413-2415, ctx:2479-2481 |
| E1-08-08 | regime estacionário do exemplo | iterar predição (2.26) e correção (2.27) do modelo (2.30) até a variação de P ficar abaixo de 1e-12; teto de 1 000 000 de períodos, com erro se não convergir | o texto dá os limites 0,021 e 0,83, não como foram obtidos; a variação por período cai como 0,025/t², por isso o critério 1e-12 só é atingido perto do período 158 mil (cerca de 2 s) | ctx:1892-1896 |
| E1-08-09 | erros-padrão de Monte Carlo | raiz(p(1 − p)/200) no menor e no maior valor entre as coberturas das Tabelas 2.7 e 2.8; raiz(0,95 × 0,05/2000); raiz(2/(R − 1)) para a razão de variâncias | dá 1,1, 3,2, 0,5 e 0,03 | ctx:2401-2404 |
| E1-08-10 | nome e formato da saída | `<resultados>/parte1/numeros_do_texto.json` e `.md`; com `--docs`, também `docs/numeros_do_texto_parte1.md` (gravado só no perfil completo) | o texto não cita arquivo para esses números | — |
| E1-08-11 | regras de conferência | `igual`: o valor, arredondado meio para cima às casas impressas, é o impresso; `no_maximo`: o texto diz "no máximo" e o valor arredondado não passa do impresso; `faixa_contem`: o texto diz "cerca de" para uma grandeza que varia entre cenários ou dias, e o impresso fica entre o menor e o maior valor calculados | três formas de frase no texto; a regra de cada número está no registro | — |
| E1-08-12 | números do perfil rápido | registrados com `confere` vazio (não comparados), salvo os que não dependem da simulação | com poucas repetições os números não são os da dissertação | — |
| E1-08-13 | "19% acima" e erro-padrão "5 pontos" do cenário EN | (média da estimativa − τ̄)/τ̄ e raiz(p(1 − p)/100) com a cobertura p calculada | o código antigo imprime a média, o efeito médio e a cobertura (sim:291-295), não esses dois números derivados | ctx:2635-2636 |
