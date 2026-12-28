# Máquina e tempo de execução

Gerado por `python -m abssm execucao` a partir dos manifestos (`manifesto.json`) de cada etapa.
Só as linhas do perfil `completo` descrevem as execuções cujos números são os da dissertação.
Em execução retomada, o início é o da primeira chamada e a duração soma todos os trechos; o tempo de um trecho encerrado à força depois do último resultado parcial gravado não é contado.

| Parte | Etapa | Perfil | Situação | Início | Fim | Duração | Réplicas | Sementes | Processos | Observações |
|---|---|---|---|---|---|---|---|---|---|---|
| parte3 | simulacao | completo | concluida | 2026-12-24T20:48:17-03:00 | 2026-12-24T20:52:34-03:00 | 4 min 17 s | sem_grafo = 10000; hiperparametros_estimados = 800; com_grafo = 4000; trajetorias_da_dispersao = 4000 | simulacao = 20261207; dispersao_da_linha_de_base = 7 | 8 |  |
| parte3 | restricoes | completo | concluida | 2026-12-24T20:52:34-03:00 | 2026-12-24T21:11:34-03:00 | 19 min 00 s | por_amostra = 10000; calibracao_com_hiperparametros_estimados = 2000; verificacao_com_hiperparametros_estimados = 1000 | fronteiras_e_cenarios = 20261208; hiperparametros_estimados = 20261209 | 8 |  |
| parte3 | figuras | completo | concluida | 2026-12-24T21:11:34-03:00 | 2026-12-24T21:11:37-03:00 | 0 min 03 s | sem sorteio | sem sorteio | 8 |  |
| parte3 | tabela-grafo | completo | concluida | 2026-12-24T21:11:37-03:00 | 2026-12-24T21:11:37-03:00 | 0 min 00 s | sem sorteio | sem sorteio | 8 |  |
| parte3 | conferencias | completo | concluida | 2026-12-24T21:11:38-03:00 | 2026-12-24T21:11:39-03:00 | 0 min 01 s | sorteios_de_fracoes = 1000 | fracoes_sorteadas = 20261210 | 8 |  |
| parte3 | fluxogramas | completo | concluida | 2026-12-24T21:11:39-03:00 | 2026-12-24T21:11:40-03:00 | 0 min 01 s | sem sorteio | sem sorteio | 8 |  |
| parte3 | resumos | completo | concluida | 2026-12-24T21:11:39-03:00 | 2026-12-24T21:11:39-03:00 | 0 min 00 s | sem sorteio | sem sorteio | 8 |  |
| parte3 | simulacao | rapido | concluida | 2026-12-24T21:29:32-03:00 | 2026-12-24T21:29:40-03:00 | 0 min 08 s | sem_grafo = 200; hiperparametros_estimados = 4; com_grafo = 40; trajetorias_da_dispersao = 4000 | simulacao = 20261207; dispersao_da_linha_de_base = 7 | 8 |  |
| parte3 | restricoes | rapido | concluida | 2026-12-24T21:29:40-03:00 | 2026-12-24T21:30:22-03:00 | 0 min 42 s | por_amostra = 400; calibracao_com_hiperparametros_estimados = 8; verificacao_com_hiperparametros_estimados = 4 | fronteiras_e_cenarios = 20261208; hiperparametros_estimados = 20261209 | 8 |  |
| parte3 | figuras | rapido | concluida | 2026-12-24T21:30:22-03:00 | 2026-12-24T21:30:24-03:00 | 0 min 02 s | sem sorteio | sem sorteio | 8 |  |
| parte3 | conferencias | rapido | concluida | 2026-12-24T21:30:24-03:00 | 2026-12-24T21:30:24-03:00 | 0 min 00 s | sorteios_de_fracoes = 50 | fracoes_sorteadas = 20261210 | 8 |  |
| parte3 | fluxogramas | rapido | concluida | 2026-12-24T21:30:24-03:00 | 2026-12-24T21:30:25-03:00 | 0 min 01 s | sem sorteio | sem sorteio | 8 |  |
| parte3 | resumos | rapido | concluida | 2026-12-24T21:30:24-03:00 | 2026-12-24T21:30:24-03:00 | 0 min 00 s | sem sorteio | sem sorteio | 8 | perfil rápido: os resumos não são comparáveis com os números do texto |
| parte3 | tabela-grafo | rapido | concluida | 2026-12-24T21:30:24-03:00 | 2026-12-24T21:30:24-03:00 | 0 min 00 s | sem sorteio | sem sorteio | 8 |  |
| parte1 | exemplo-filtro | completo | concluida | 2026-12-28T01:16:31-03:00 | 2026-12-28T01:16:32-03:00 | 0 min 01 s | realizacoes = 1 | dados_do_exemplo = 53; tamanhos_variando = 7; periodos_anteriores = 54 | 8 |  |
| parte1 | exemplos | completo | concluida | 2026-12-28T01:16:31-03:00 | 2026-12-28T01:16:31-03:00 | 0 min 00 s | sem sorteio | sem sorteio | 8 |  |
| parte1 | figuras | completo | concluida | 2026-12-28T01:16:32-03:00 | 2026-12-28T01:16:34-03:00 | 0 min 01 s | sem sorteio | sem sorteio | 8 | fonte dos resultados: guardados (legado/parte1/estimativas_diarias_cap1.csv) |
| parte1 | numeros | completo | concluida | 2026-12-28T01:16:34-03:00 | 2026-12-28T01:16:36-03:00 | 0 min 02 s | sem sorteio | sem sorteio | 8 | fonte dos resultados: guardados (legado/parte1/estimativas_diarias_cap1.csv, legado/parte1/monte_carlo_cap1.csv, legado/parte1/checagem_inicios_cap1.csv, legado/parte1/monte_carlo_descarte8_cap1.csv) |
| parte1 | tabelas | completo | concluida | 2026-12-28T01:16:34-03:00 | 2026-12-28T01:16:34-03:00 | 0 min 00 s | versoes_dinamicas = 200; tau_constante = 2000 | sem sorteio | 8 | fonte dos resultados: guardados (legado/parte1/monte_carlo_cap1.csv) |
| parte1 | exemplo-filtro | rapido | concluida | 2026-12-28T01:16:38-03:00 | 2026-12-28T01:16:39-03:00 | 0 min 01 s | realizacoes = 1 | dados_do_exemplo = 53; tamanhos_variando = 7; periodos_anteriores = 54 | 8 |  |
| parte1 | exemplos | rapido | concluida | 2026-12-28T01:16:38-03:00 | 2026-12-28T01:16:38-03:00 | 0 min 00 s | sem sorteio | sem sorteio | 8 |  |
| parte1 | simulacao | rapido | concluida | 2026-12-28T01:16:39-03:00 | 2026-12-28T01:17:36-03:00 | 0 min 57 s | versoes_dinamicas = 2; tau_constante = 4; ee_na_novidade = 2; checagem_por_cenario = 1; sensibilidade = 2 | repeticao_r = 5000 + r; pontos_sorteados_nas_repeticoes = 10000 + r; pontos_sorteados_no_dia_d = 30000 + d | 8 | núcleo do filtro: c; compilador do filtro em C: Apple clang version 21.0.0 (clang-2100.4.1.1); comando de compilação: gcc -O3 -march=native -shared -fPIC kf.c -o kf_447b795c3cec25c8.so -lm; biblioteca carregada: kf_447b795c3cec25c8.so, sha256 bcfab29ea9d8a715812715f4da9d5ffcfd2508ec894ffdb3233300215de88533 |
| parte1 | figuras | rapido | concluida | 2026-12-28T01:17:36-03:00 | 2026-12-28T01:17:38-03:00 | 0 min 01 s | sem sorteio | sem sorteio | 8 | fonte dos resultados: simulacao (resultados/rapido/parte1/estimativas_diarias.csv); perfil rápido: os números não são os da dissertação e não se comparam com o texto |
| parte1 | numeros | rapido | concluida | 2026-12-28T01:17:38-03:00 | 2026-12-28T01:17:40-03:00 | 0 min 02 s | sem sorteio | sem sorteio | 8 | fonte dos resultados: simulacao (resultados/rapido/parte1/estimativas_diarias.csv, resultados/rapido/parte1/monte_carlo.csv, resultados/rapido/parte1/checagem_inicios.csv, resultados/rapido/parte1/monte_carlo_descarte8.csv); perfil rápido: os números não são os da dissertação e não se comparam com o texto |
| parte1 | tabelas | rapido | concluida | 2026-12-28T01:17:38-03:00 | 2026-12-28T01:17:38-03:00 | 0 min 00 s | versoes_dinamicas = 2; tau_constante = 4 | sem sorteio | 8 | fonte dos resultados: simulacao (resultados/rapido/parte1/monte_carlo.csv); perfil rápido: os números não são os da dissertação e não se comparam com o texto |
| parte1 | comparacao | rapido | concluida | 2026-12-28T01:17:40-03:00 | 2026-12-28T01:17:40-03:00 | 0 min 00 s | sem sorteio | sem sorteio | 8 | perfil rápido: só as colunas sem otimização são conferidas, nas linhas comuns; as medidas das tabelas não são comparadas |

## Máquinas

| Processador | Núcleos | Memória (GB) | Sistema | Python | Pacotes | Etapas |
|---|---|---|---|---|---|---|
| Apple M3 | 8 | 16.0 | Darwin 25.6.0 | 3.12.16 | matplotlib 3.11.2, numpy 2.5.5, pytest 9.2.0, scipy 1.18.1 | parte3/simulacao (completo), parte3/restricoes (completo), parte3/figuras (completo), parte3/tabela-grafo (completo), parte3/conferencias (completo), parte3/fluxogramas (completo), parte3/resumos (completo), parte3/simulacao (rapido), parte3/restricoes (rapido), parte3/figuras (rapido), parte3/conferencias (rapido), parte3/fluxogramas (rapido), parte3/resumos (rapido), parte3/tabela-grafo (rapido), parte1/exemplo-filtro (completo), parte1/exemplos (completo), parte1/figuras (completo), parte1/numeros (completo), parte1/tabelas (completo), parte1/exemplo-filtro (rapido), parte1/exemplos (rapido), parte1/simulacao (rapido), parte1/figuras (rapido), parte1/numeros (rapido), parte1/tabelas (rapido), parte1/comparacao (rapido) |
