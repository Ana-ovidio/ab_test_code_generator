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

## Máquinas

| Processador | Núcleos | Memória (GB) | Sistema | Python | Pacotes | Etapas |
|---|---|---|---|---|---|---|
| Apple M3 | 8 | 16.0 | Darwin 25.6.0 | 3.12.16 | matplotlib 3.11.2, numpy 2.5.5, pytest 9.2.0, scipy 1.18.1 | parte3/simulacao (completo), parte3/restricoes (completo), parte3/figuras (completo), parte3/tabela-grafo (completo), parte3/conferencias (completo), parte3/fluxogramas (completo), parte3/resumos (completo), parte3/simulacao (rapido), parte3/restricoes (rapido), parte3/figuras (rapido), parte3/conferencias (rapido), parte3/fluxogramas (rapido), parte3/resumos (rapido), parte3/tabela-grafo (rapido) |
