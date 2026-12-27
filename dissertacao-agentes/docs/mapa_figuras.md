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
