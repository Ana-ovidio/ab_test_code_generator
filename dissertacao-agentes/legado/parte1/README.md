# Código do Capítulo 1

## Como rodar

```
pip install -r requirements.txt
python3 gerar_tudo.py
```

O comando recria as pastas `figuras/` e `tabelas/` em segundos, a partir dos resultados de simulação que já estão na pasta (`*.csv`). Para refazer também a simulação, use `python3 gerar_tudo.py --simular`, que sobrescreve os CSV. A simulação precisa de um compilador C com o nome `gcc` (no macOS, `xcode-select --install`) e roda em Linux ou macOS; no Windows, use o WSL.

Versões usadas: Python 3.13, com as bibliotecas de `requirements.txt`.

## O que gera cada item do capítulo

| Item | Rótulo no .tex | Programa |
|---|---|---|
| Números do exemplo motivador | (texto) | `exemplos_numericos.py` |
| Dados e contas do exemplo da Seção 1.1 | (sem rótulo) | `exemplos_numericos.py` |
| Dados e contas do exemplo da Seção 1.2 | (sem rótulo) | `exemplos_numericos.py` |
| Dados do exemplo do filtro de Kalman | `tab:ex_kf_dados` | `exemplo_kalman.py` |
| Filtro de Kalman no exemplo | `tab:ex_kf_filtro` | `exemplo_kalman.py` |
| `kalman_exemplo_series.pdf` | `fig:ex_kf_series` | `exemplo_kalman.py` |
| `kalman_exemplo_tau_variancias.pdf` | `fig:ex_kf_tau_var` | `exemplo_kalman.py` |
| `sim_constantes_efeito.pdf` | `fig:sim_constantes` | `sim_cap1.py`, depois `figuras_cap1.py` |
| `sim_constantes_variancia.pdf` | `fig:sim_constantes_var` | idem |
| `sim_det_efeito.pdf` | `fig:sim_dinamicos_efeito` | idem |
| `sim_est_efeito.pdf` | `fig:sim_dinamicos_efeito_est` | idem |
| `sim_det_variancia.pdf` | `fig:sim_dinamicos_var` | idem |
| `sim_est_variancia.pdf` | `fig:sim_dinamicos_var_est` | idem |
| Modelos com efeito constante | `tab:mc_constante` | `sim_cap1.py`, depois `tabelas_cap1.py` |
| Efeito no último dia | `tab:mc_tau30` | idem |
| Efeito de longo prazo | `tab:mc_taubar` | idem |
| Fluxograma da organização do capítulo | `fig:org_cap1` | `fluxograma_organizacao.tex` (TikZ, sem Python) |

Não têm código, por serem tabelas de texto: `tab:papeis-kalman`, `tab:tau_dinamico`, `tab:cenarios_simulacao` e `tab:sintese_cap1`.

Não incluída: `operacoes_vetoriais.png` (`fig:projecao_A`, no apêndice), cujo código de origem não foi localizado.

## Arquivos de resultados

- `estimativas_diarias_cap1.csv`: primeira repetição de cada cenário, dia a dia (figuras).
- `monte_carlo_cap1.csv`: uma linha por cenário e repetição (tabelas).
- `monte_carlo_descarte8_cap1.csv`: análise de sensibilidade, com oito períodos excluídos da verossimilhança.
- `checagem_inicios_cap1.csv`: checagem da otimização de M3.

`kf.c` é o filtro de Kalman em C, compilado automaticamente por `sim_cap1.py`.

## Reprodutibilidade

As sementes são fixas. Ao refazer as repetições em outra máquina, os modelos lineares, M1, M2 e M2c coincidiram a menos de erro de arredondamento. M3 é estimado por otimização com gradiente numérico e pode parar em um ponto ligeiramente diferente conforme o processador. Nas 1200 repetições refeitas em outra máquina, as REQM de M3 não mudaram na terceira casa decimal, as coberturas mudaram no máximo 1,5 ponto percentual e a mediana do erro de longo prazo mudou apenas no cenário DQ (0,035 para 0,031). As tabelas do capítulo correspondem aos CSV desta pasta.
