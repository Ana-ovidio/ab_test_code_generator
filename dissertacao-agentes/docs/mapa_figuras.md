# Mapa das figuras, tabelas e números do texto

Cada item do texto, o comando que o gera, a função, as entradas e o arquivo de saída. `ctx:N` é
`contexto/dissertacao_AnaOvidio.md:N`. Os caminhos de saída são os do perfil `completo`; no perfil `rapido`
tudo vai para `resultados/rapido/` (figuras em `resultados/rapido/figuras/`, tabelas em
`resultados/rapido/tabelas/`). Todos os comandos aceitam `--perfil rapido|completo`.

`python -m abssm parte3 tudo --perfil completo` roda todas as etapas, na ordem: simulacao, restricoes, figuras,
tabela-grafo, conferencias, resumos, fluxogramas.

## Parte 3 (Capítulo 3)

### Figuras

| Item | Linha | Comando | Função | Entradas | Saída |
|---|---|---|---|---|---|
| Figura 3.1 | ctx:4296 | `python -m abssm parte3 fluxogramas` | `abssm.figuras.fluxogramas.fig_procedimento` | `configs/parte3_fluxogramas.toml` | `figuras/fig_3_1_procedimento.pdf` |
| Figura 3.2 | ctx:4366 | `python -m abssm parte3 figuras` | `abssm.figuras.parte3.fig_poder_mde` | `configs/parte3.toml` | `figuras/fig_3_poder_mde.pdf` |
| Figura 3.3 | ctx:4568 | `python -m abssm parte3 figuras` | `abssm.figuras.parte3.fig_variancia` | `resultados/parte3_simulacao.json` (blocos `parametros` e `plano`); `configs/parte3.toml` (`[figuras]`: grades dos eixos) | `figuras/fig_3_variancia.pdf` |
| Figura 3.4 | ctx:4616 | `python -m abssm parte3 figuras` | `abssm.figuras.parte3.fig_fronteira` | `resultados/parte3_simulacao.json` (bloco `plano`) | `figuras/fig_3_fronteira.pdf` |
| Figura 3.5 | ctx:4694 | `python -m abssm parte3 fluxogramas` | `abssm.figuras.fluxogramas.fig_algoritmo` | `configs/parte3_fluxogramas.toml` | `figuras/fig_3_5_algoritmo.pdf` |
| Figura 3.6 | ctx:4822 | `python -m abssm parte3 figuras` | `abssm.figuras.parte3.fig_grafo_conhecido` | `resultados/parte3_simulacao.json` | `figuras/fig_3_grafo_conhecido.pdf` |
| Figura 3.7 | ctx:4868 | `python -m abssm parte3 figuras` | `abssm.figuras.parte3.fig_grafo_candidato` | `configs/parte3.toml` | `figuras/fig_3_grafo_candidato.pdf` |
| Figura 3.8 | ctx:4926 | `python -m abssm parte3 figuras` | `abssm.figuras.parte3.fig_restricoes` (linhas: `abssm.parte3.comparacao.cenarios_das_restricoes`) | `resultados/parte3_restricoes.json`; `configs/parte3.toml` | `figuras/fig_3_restricoes.pdf` |
| Figura 3.9 | ctx:4976 | `python -m abssm parte3 figuras` | `abssm.figuras.parte3.fig_simulacao` | `resultados/parte3_simulacao.json` | `figuras/fig_3_simulacao.pdf` |

### Tabelas

| Item | Linha | Comando | Função | Entradas | Saída |
|---|---|---|---|---|---|
| Tabela 3.1 | ctx:4298 | — (sem cálculo: lista de entradas) | — | — | — |
| Tabela 3.2 | ctx:4596 | `python -m abssm parte3 figuras` | `abssm.parte3.tabelas.tabela_fronteira` | `resultados/parte3_simulacao.json` (bloco `plano`) | `tabelas/tab_3_fronteira.tex` |
| Tabela 3.3 | ctx:4794 | `python -m abssm parte3 tabela-grafo` | `abssm.parte3.tabelas.tabela_erros_padrao_grafo` | `configs/parte3.toml` | `tabelas/tab_3_3_erros_padrao_grafo.tex` |
| Tabela 3.4 | ctx:4894 | `python -m abssm parte3 figuras` | `abssm.parte3.tabelas.tabela_restricoes_fronteira` | `resultados/parte3_restricoes.json` | `tabelas/tab_3_restricoes_fronteira.tex` |
| Tabela 3.5 | ctx:4900 | `python -m abssm parte3 figuras` | `abssm.parte3.tabelas.tabela_restricoes_cenarios` (linhas: `abssm.parte3.comparacao.cenarios_das_restricoes`) | `resultados/parte3_restricoes.json`; `configs/parte3.toml` | `tabelas/tab_3_restricoes_cenarios.tex` |
| Tabela 3.6 | ctx:4934 | `python -m abssm parte3 figuras` | `abssm.parte3.tabelas.tabela_simulacao` e `abssm.parte3.comparacao.previsoes` | `resultados/parte3_simulacao.json` | `tabelas/tab_3_simulacao.tex`, `resultados/parte3_previsto.json` |

### Resultados de simulação que alimentam figuras e tabelas

| Item | Comando | Função | Entradas | Saída |
|---|---|---|---|---|
| comparação com 1,96 (Tabela 3.6, Figura 3.9) | `python -m abssm parte3 simulacao` | `abssm.parte3.simulacao.executa_simulacao` | `configs/parte3.toml` | `resultados/parte3_simulacao.json`, `resultados/parte3_simulacao.csv` |
| restrições simuladas (Tabelas 3.4 e 3.5, Figura 3.8) | `python -m abssm parte3 restricoes` | `abssm.parte3.restricoes.executa_restricoes` | `configs/parte3.toml` | `resultados/parte3_restricoes.json` |

### Números citados no corpo do texto

| Artefato | Número | Linha | Comando | Função | Saída (campo) |
|---|---|---|---|---|---|
| A3-016 | dispersão da linha de base, 1,20 | ctx:4534 | `parte3 simulacao` | `abssm.parte3.simulacao.dispersao_da_linha_de_base` | `parte3_simulacao.json` (`parametros.s2_base`) |
| A3-017 | n = 254 e 684, poder 0,56 | ctx:4570 | `parte3 simulacao` | `abssm.parte3.simulacao.plano_das_formulas` | `parte3_simulacao.json` (`plano`) |
| A3-018 | poderes planejados com grafo candidato; T = 49 | ctx:4880 | `parte3 figuras` | `abssm.parte3.comparacao.previsoes` | `parte3_previsto.json` |
| A3-019 | diagnósticos da máxima verossimilhança por réplica | ctx:4982 | `parte3 simulacao` | `abssm.parte3.simulacao.replica_sem_grafo` | `parte3_simulacao.json` (`cenarios.*_emv`) |
| A3-020 | 7.064; 10.842; 1,53 | ctx:4474 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_subsecao_3_2_1` (`abssm.parte3.formulas.total_exigido`) | `parte3_conferencias.json` (`N_estrela`, `N_diferenca_de_medias`, `razao_de_variancias`) |
| A3-021 | frações sorteadas, 0,1% a 0,5% | ctx:4474 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_subsecao_3_2_1` (`acrescimos_com_fracoes_sorteadas`) | `parte3_conferencias.json` (`fracoes_sorteadas`) |
| A3-022 | recursão reproduz (3.8) com seis casas | ctx:4446 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_subsecao_3_2_1` (`diferenca_relativa_da_equacao_3_8`) | `parte3_conferencias.json` (`equacao_3_8_pela_recursao`) |
| A3-023 | razão entre variância e piso | ctx:4500 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_subsecao_3_2_2` (`razoes_para_o_piso`) | `parte3_conferencias.json` (`piso_T14`, `piso_T28`, `piso_T56`) |
| A3-024 | aproximação (3.13), 3% a 17%; sensibilidade até 1% | ctx:4518 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_subsecao_3_2_2` (`subestimacao_da_aproximacao`, `sensibilidade_a_linha_de_base`) | `parte3_conferencias.json` (`aproximacao_3_13`, `sensibilidade_linha_de_base`) |
| A3-025 | n = 318, T = 36,2; 13 ou 14 avaliações | ctx:4594 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_secao_3_3` (`abssm.parte3.formulas.solucao_relaxada`, `abssm.parte3.dimensiona.n_minimo`) | `parte3_conferencias.json` (`n_relaxado`, `duracao_relaxada`, `avaliacoes_da_bissecao`) |
| A3-026 | c = 2,05; 2,97; cerca de 12% | ctx:4696 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_subsecao_3_3_1` (`abssm.parte3.formulas.margem_de_monte_carlo`) | `parte3_conferencias.json` (`critico_calibrado`, `soma_calibrada`, `acrescimo_da_folga`) |
| A3-027 | 3,6; 1.766; 17.660; 18 e 9 períodos | ctx:4778 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_secao_3_4` (`abssm.parte3.formulas.media_harmonica`, `total_com_grafo`, `duracao_com_regioes`) | `parte3_conferencias.json` (`media_harmonica`, `N_estrela_global`, `total_com_grafo`, `periodos_com_n_1000`, `periodos_com_n_2000`) |
| A3-028 | f_min 0,44 e 0,72; 45 e 17 períodos (49 e 21) | ctx:4860 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_secao_3_5` (`abssm.parte3.dimensiona.fator_de_pior_caso`, `abssm.parte3.formulas.em_semanas_inteiras`) | `parte3_conferencias.json` (`f_min_rho_*`, `duracao_pior_caso_rho_*`) |
| A3-029 | J = 23.520 e 23.324 | ctx:4928 | `parte3 conferencias` | `abssm.parte3.conferencias.conferencias_secao_3_6` (`abssm.parte3.dimensiona.n_minimo`, `custo_do_desenho`) | `parte3_conferencias.json` (`custo_z098_T42`, `custo_z098_T49`) |
| A3-030 | resumos das duas fronteiras | ctx:4928 | `parte3 resumos` | `abssm.parte3.resumos.resumo_das_fronteiras` | `parte3_resumos.json` (`fronteiras`) |
| A3-031 | taxas condicionais; poderes planejados no intervalo | ctx:4982 | `parte3 resumos` | `abssm.parte3.resumos.resumo_da_emv`, `poderes_planejados_no_intervalo` | `parte3_resumos.json` (`maxima_verossimilhanca`, `poderes_planejados`) |

Além dos artefatos acima, `parte3 conferencias` grava os demais números determinísticos do texto corrido, uma
função por seção em `src/abssm/parte3/conferencias.py`: `conferencias_secao_3_1` (quantis, termo desprezado,
regra dos 16; ctx:4348, ctx:4380), `conferencias_subsecao_3_2_2` (duração mínima, n = 254 e 684, poder 0,56;
ctx:4570, ctx:4594), `conferencias_secao_3_3` (totais das fronteiras; ctx:4594), `conferencias_secao_3_4` (poder
com o grafo conhecido; ctx:4808), `conferencias_secao_3_5` (coluna "Planejado" da Tabela 3.6, fator 4, duração
robusta; ctx:4880, ctx:4934-4960) e `conferencias_apendice_b1` (identidade do Apêndice B.1; ctx:5806).
`conferencias.conferencias` só concatena as seções, na ordem do capítulo.

Os números determinísticos acima também são testes (`tests/unitarios/test_numeros_do_texto.py`). Os resumos
A3-030 e A3-031 e as Tabelas 3.4 a 3.6 dependem de Monte Carlo: só se comparam com o texto com a execução
completa, pela regra de `ferramentas/compativel_mc.py`.

### Utilitários

| Comando | O que faz |
|---|---|
| `python -m abssm parte3 sugere --delta 0.10 --sigma 1.5 ...` | sugestor de n* e T* no terminal (mesma saída de `legado/parte3/parte3_dimensiona.py`) |
| `python -m abssm parte3 fluxograma` | regrava `docs/fluxogramas/parte3.md` a partir da lista de etapas |
| `python -m abssm execucao` | regrava `docs/execucao.md` a partir dos manifestos (em execução retomada, início da primeira chamada e duração acumulada) |

---

## Parte 1 (Capítulo 2 e Apêndice A)

Nesta seção, `ctx:N` é `contexto/dissertacao_AnaOvidio.txt:N`. Todos os comandos aceitam
`--perfil rapido|completo`, `--config`, `--resultados`, `--figuras`, `--tabelas` e `--fonte guardados|simulacao`.

`python -m abssm parte1 tudo --perfil completo` roda, na ordem: exemplos, exemplo-filtro, figuras, tabelas,
numeros, lendo os resultados guardados do estudo de simulação (`legado/parte1/*_cap1.csv`); não simula.
Com `--simular` roda também `simulacao` (antes de `figuras`) e `comparacao` (ao fim), e as etapas seguintes
continuam lendo os resultados guardados, a menos que se passe `--fonte simulacao`. No perfil `rapido` a
simulação é sempre refeita, com pouquíssimas repetições, e as saídas vão para `resultados/rapido/`.
Fluxograma: `docs/fluxogramas/parte1.md`.

"CSV do estudo" abaixo são os quatro arquivos: acompanhamento diário, repetições, checagem da otimização e
sensibilidade (guardados: `estimativas_diarias_cap1.csv`, `monte_carlo_cap1.csv`, `checagem_inicios_cap1.csv`,
`monte_carlo_descarte8_cap1.csv`; da etapa `simulacao`: os mesmos nomes sem `_cap1`, em `resultados/parte1/`).

### Figuras

| Item do texto | Linha | Comando | Função | Entradas | Saída |
|---|---|---|---|---|---|
| Figura 2.1 (fluxograma dos modelos) | ctx:1168 | não é recriada (`sem_calculo`; lacuna L1-M-006) | — | — | — |
| Figura 2.2 | ctx:1882 | `python -m abssm parte1 exemplo-filtro` | `abssm.figuras.parte1.fig_series_do_exemplo` (desenho em `monta_series_do_exemplo`) | `configs/parte1.toml` `[exemplo_filtro]` (semente 53) | `figuras/fig_2_2_kalman_exemplo_series.pdf` |
| Figura 2.3 | ctx:1943 | `python -m abssm parte1 exemplo-filtro` | `abssm.figuras.parte1.fig_efeito_e_variancias_do_exemplo` (desenho em `monta_efeito_e_variancias_do_exemplo`) | idem | `figuras/fig_2_3_kalman_exemplo_tau_variancias.pdf` |
| Figura 2.4 | ctx:2433 | `python -m abssm parte1 figuras` | `abssm.figuras.parte1.monta_efeito_por_dia` (chamada por `figuras_da_simulacao`, que grava) | acompanhamento diário (CSV do estudo), cenários DC e EC; `[gerador] efeito_longo_prazo` | `figuras/fig_2_4_sim_constantes_efeito.pdf` |
| Figura 2.5 | ctx:2455 | `python -m abssm parte1 figuras` | `abssm.figuras.parte1.monta_variancia_por_dia` (idem) | acompanhamento diário, cenários DC e EC; `[gerador] dias_da_semana_com_fator` e `[estimacao] periodo_sazonal` (faixas de sexta a domingo) | `figuras/fig_2_5_sim_constantes_variancia.pdf` |
| Figura 2.6 | ctx:2505 | `python -m abssm parte1 figuras` | `abssm.figuras.parte1.monta_efeito_por_dia` (idem) | acompanhamento diário, cenários DC, DN, DQ | `figuras/fig_2_6_sim_det_efeito.pdf` |
| Figura 2.7 | ctx:2529 | `python -m abssm parte1 figuras` | `abssm.figuras.parte1.monta_efeito_por_dia` (idem) | acompanhamento diário, cenários EC, EN, EQ | `figuras/fig_2_7_sim_est_efeito.pdf` |
| Figura 2.8 | ctx:2553 | `python -m abssm parte1 figuras` | `abssm.figuras.parte1.monta_variancia_por_dia` (idem) | acompanhamento diário, cenários DC, DN, DQ | `figuras/fig_2_8_sim_det_variancia.pdf` |
| Figura 2.9 | ctx:2574 | `python -m abssm parte1 figuras` | `abssm.figuras.parte1.monta_variancia_por_dia` (idem) | acompanhamento diário, cenários EC, EN, EQ | `figuras/fig_2_9_sim_est_variancia.pdf` |
| Figura A.1 (esquema da projeção) | ctx:6128 | não é recriada (`sem_calculo`; lacuna L1-M-006) | — | — | — |

### Tabelas

| Item do texto | Linha | Comando | Função | Entradas | Saída |
|---|---|---|---|---|---|
| Tabelas 2.1, 2.4, 2.5 e 2.9 | ctx:1723, 2289, 2339, 2655 | não são recriadas (`sem_calculo`) | — | — | — |
| Tabela 2.2 | ctx:1817 | `python -m abssm parte1 exemplo-filtro` | `abssm.parte1.exemplo_filtro.gera_dados`; `abssm.parte1.tabelas.tabela_dados_do_exemplo` | `[exemplo_filtro]` | `tabelas/tab_2_2_exemplo_filtro_dados.tex` |
| Tabela 2.3 | ctx:1853 | `python -m abssm parte1 exemplo-filtro` | `abssm.parte1.exemplo_filtro.filtra_modelo_reduzido`; `abssm.parte1.tabelas.tabela_filtro_do_exemplo` | `[exemplo_filtro]` | `tabelas/tab_2_3_exemplo_filtro.tex` |
| Tabela 2.6 | ctx:2459 | `python -m abssm parte1 tabelas` | `abssm.parte1.tabelas.tabela_constante` | repetições (CSV do estudo), `[medidas]` | `tabelas/tab_2_6_mc_constante.tex` |
| Tabela 2.7 | ctx:2581 | `python -m abssm parte1 tabelas` | `abssm.parte1.tabelas.tabela_ultimo_dia` | idem | `tabelas/tab_2_7_mc_tau30.tex` |
| Tabela 2.8 | ctx:2609 | `python -m abssm parte1 tabelas` | `abssm.parte1.tabelas.tabela_longo_prazo` | idem | `tabelas/tab_2_8_mc_taubar.tex` |

### Resultados de simulação que alimentam figuras e tabelas

| Arquivo | Linha | Comando | Função | Entradas | Saída |
|---|---|---|---|---|---|
| acompanhamento diário (180 linhas) | ctx:2377 | `python -m abssm parte1 simulacao` | `abssm.parte1.estudo.acompanhamento_diario` | `configs/parte1.toml`; `src/abssm/parte1/kf.c` | `resultados/parte1/estimativas_diarias.csv` |
| repetições (4800 linhas) | ctx:2391, ctx:2395 | `python -m abssm parte1 simulacao` | `abssm.parte1.estudo.repeticao` | idem | `resultados/parte1/monte_carlo.csv` |
| checagem da otimização (120 linhas) | ctx:2369 | `python -m abssm parte1 simulacao` | `abssm.parte1.estudo.checagem_da_otimizacao` | idem | `resultados/parte1/checagem_inicios.csv` |
| sensibilidade, 8 períodos fora (1200 linhas) | ctx:2405 | `python -m abssm parte1 simulacao` | `abssm.parte1.estudo.repeticao` com `periodos_fora_na_sensibilidade` | idem | `resultados/parte1/monte_carlo_descarte8.csv` |
| resumo impresso | — | `python -m abssm parte1 simulacao` | `abssm.parte1.tabelas.linhas_do_resumo`, `resumo_ee_na_novidade` | os dois CSV de repetições | `resultados/parte1/resumo_da_simulacao.txt` |
| comparação com os resultados guardados | lacuna L1-M-002 | `python -m abssm parte1 comparacao` | `abssm.parte1.comparacao.compara_com_guardados` | CSV da etapa `simulacao` e CSV guardados | `resultados/parte1/comparacao_com_guardados.json` |

### Números citados no corpo do texto

| Item do texto | Linha | Comando | Função | Entradas | Saída |
|---|---|---|---|---|---|
| exemplo motivador: 0,15; 2,9; 0,87; 0,42; 0,30 | ctx:1125-1137 | `python -m abssm parte1 exemplos` | `abssm.parte1.exemplos.exemplo_motivador` | `[exemplo_motivador]` | `resultados/parte1/exemplos_numericos.json` e `.txt` |
| exemplo da Seção 2.1.5 (tabela sem número e contas) | ctx:1332-1391 | `python -m abssm parte1 exemplos` | `abssm.parte1.exemplos.exemplo_diferenca_de_medias` | `[exemplos_lineares]` | idem |
| exemplo da Seção 2.2.3 (tabela sem número, resíduos e contas) | ctx:1493-1522 | `python -m abssm parte1 exemplos` | `abssm.parte1.exemplos.exemplo_frisch_waugh_lovell` | `[exemplos_lineares]` | idem |
| ganho do período 1 com κ = 1e4; período 2 em frações (Apêndice A.5); intervalo 0,243 ± 0,253; duas demonstrações | ctx:1833, ctx:1850, ctx:1887, ctx:1900-1904, ctx:6142-6210 | `python -m abssm parte1 exemplo-filtro` | `abssm.parte1.exemplo_filtro.resultados_do_exemplo` (`confere_periodo_2`, `intervalo_do_ultimo_periodo`) | `[exemplo_filtro]` | `resultados/parte1/exemplo_filtro.json` |
| regime estacionário: 0,021 e 0,83 (N1-01, N1-02) | ctx:1893-1895 | `python -m abssm parte1 numeros` | `abssm.parte1.exemplo_filtro.regime_estacionario` | `[exemplo_filtro]` | `resultados/parte1/numeros_do_texto.json` e `.md`; `docs/numeros_do_texto_parte1.md` |
| meia-vida 3,1 (N1-03, N1-04) | ctx:2005, ctx:2329 | `python -m abssm parte1 numeros` | `abssm.parte1.numeros.numeros_da_meia_vida` | `[numeros_do_texto] persistencia_da_meia_vida` | idem |
| checagem da otimização: 0,07; 4; 22% (N1-05 a N1-07) | ctx:2371-2373 | `python -m abssm parte1 numeros` | `abssm.parte1.numeros.numeros_da_checagem` | checagem (CSV do estudo) | idem |
| erros-padrão de Monte Carlo: 1,1 a 3,2; 0,5; 0,03 | ctx:2401-2404 | `python -m abssm parte1 numeros` | `abssm.parte1.numeros.numeros_do_erro_de_monte_carlo` | repetições | idem |
| sensibilidade a 8 períodos fora da verossimilhança | ctx:2405-2407 | `python -m abssm parte1 numeros` | `abssm.parte1.numeros.numeros_da_sensibilidade` | repetições e sensibilidade | idem |
| valores lidos das figuras | ctx:2380-2381, ctx:2413-2415, ctx:2479-2481 | `python -m abssm parte1 numeros` | `abssm.parte1.numeros.numeros_das_figuras` | acompanhamento diário | idem |
| "cerca de 35% acima" e coberturas de M3 com efeito constante (N1-36 a N1-38) | ctx:2468-2469 | `python -m abssm parte1 numeros` | `abssm.parte1.numeros.numeros_do_custo_do_efeito_variavel` | repetições | idem |
| médias dos modelos com τ constante (N1-26, N1-27) e viés no último dia (N1-28 a N1-35) | ctx:2435, ctx:2578-2579, ctx:2603 | `python -m abssm parte1 numeros` | `abssm.parte1.numeros.numeros_do_vies` | repetições | idem |
| longo prazo: medianas de φ e do desvio-padrão, 5 de 67 | ctx:2619-2624 | `python -m abssm parte1 numeros` | `abssm.parte1.numeros.numeros_do_longo_prazo` | repetições | idem |
| φ no limite inferior: 9%, 21%, 24,5% | ctx:2260, ctx:2631-2632 | `python -m abssm parte1 numeros` | `abssm.parte1.numeros.numeros_do_phi_no_limite` | repetições | idem |
| espaço de estados com τ constante na novidade: 0,297; 0,300; 54%; 19%; 5 | ctx:2634-2636 | `python -m abssm parte1 numeros` (também em `resumo_da_simulacao.txt`) | `abssm.parte1.numeros.numeros_do_ee_na_novidade`; `abssm.parte1.tabelas.resumo_ee_na_novidade` | repetições | idem |

A lista completa, número a número (N1-01 a N1-58), com a linha do texto, o valor impresso, o valor calculado e
a regra de conferência, está em `docs/numeros_do_texto_parte1.md`.

A regressão das figuras contra o código antigo está em `tests/regressao/test_parte1_figuras.py` (Figuras 2.2 e
2.3 contra as funções antigas; 2.4 a 2.9 contra o CSV guardado e as constantes de `figuras_cap1.py`; E1-G-15).
O manifesto da etapa `simulacao` identifica o compilador do núcleo em C (E1-G-17), e os caminhos de entrada
registrados são relativos à raiz do repositório (E1-G-16).

### Utilitários

| Comando | O que faz |
|---|---|
| `python -m abssm parte1 fluxograma` | grava `docs/fluxogramas/parte1.md` a partir da lista de etapas |
| `python -m abssm execucao` | grava `docs/execucao.md` (máquina e tempo) a partir dos manifestos |
