# Fluxograma dos programas da Parte 1

Gerado por `python -m abssm parte1 fluxograma` a partir da lista de etapas (`src/abssm/parte1/etapas.py`).
`python -m abssm parte1 tudo` roda as etapas na ordem em que aparecem; a simulação e a comparação com os resultados guardados só rodam com `--simular` ou `--fonte simulacao`.

```mermaid
flowchart TD
    exemplos[["python -m abssm parte1 exemplos<br/>PRG1-01: exemplo motivador e exemplos das Seções 2.1.5 e 2.2.3"]]
    arq0[/"configs/parte1.toml"/]
    arq0 --> exemplos
    arq1[/"exemplos_numericos.json"/]
    exemplos --> arq1
    arq2[/"exemplos_numericos.txt"/]
    exemplos --> arq2
    exemplo_filtro[["python -m abssm parte1 exemplo-filtro<br/>PRG1-02: exemplo do filtro: Tabelas 2.2 e 2.3, Figuras 2.2 e 2.3"]]
    arq0 --> exemplo_filtro
    arq3[/"exemplo_filtro.json"/]
    exemplo_filtro --> arq3
    arq4[/"tab_2_2_exemplo_filtro_dados.tex"/]
    exemplo_filtro --> arq4
    arq5[/"tab_2_3_exemplo_filtro.tex"/]
    exemplo_filtro --> arq5
    arq6[/"fig_2_2_kalman_exemplo_series.pdf"/]
    exemplo_filtro --> arq6
    arq7[/"fig_2_3_kalman_exemplo_tau_variancias.pdf"/]
    exemplo_filtro --> arq7
    simulacao[["python -m abssm parte1 simulacao<br/>PRG1-03 e PRG1-04: estudo de simulação da Seção 2.5 (opcional em tudo: --simular)"]]
    arq0 --> simulacao
    arq8[/"kf.c"/]
    arq8 --> simulacao
    arq9[/"estimativas_diarias.csv"/]
    simulacao --> arq9
    arq10[/"monte_carlo.csv"/]
    simulacao --> arq10
    arq11[/"checagem_inicios.csv"/]
    simulacao --> arq11
    arq12[/"monte_carlo_descarte8.csv"/]
    simulacao --> arq12
    arq13[/"resumo_da_simulacao.txt"/]
    simulacao --> arq13
    figuras[["python -m abssm parte1 figuras<br/>PRG1-05: Figuras 2.4 a 2.9"]]
    arq0 --> figuras
    arq14[/"CSV do estudo: guardados (legado/parte1/*_cap1.csv) ou da etapa simulacao"/]
    arq14 --> figuras
    arq15[/"fig_2_4_sim_constantes_efeito.pdf"/]
    figuras --> arq15
    arq16[/"fig_2_5_sim_constantes_variancia.pdf"/]
    figuras --> arq16
    arq17[/"fig_2_6_sim_det_efeito.pdf"/]
    figuras --> arq17
    arq18[/"fig_2_7_sim_est_efeito.pdf"/]
    figuras --> arq18
    arq19[/"fig_2_8_sim_det_variancia.pdf"/]
    figuras --> arq19
    arq20[/"fig_2_9_sim_est_variancia.pdf"/]
    figuras --> arq20
    tabelas[["python -m abssm parte1 tabelas<br/>PRG1-06: Tabelas 2.6 a 2.8"]]
    arq0 --> tabelas
    arq14 --> tabelas
    arq21[/"tab_2_6_mc_constante.tex"/]
    tabelas --> arq21
    arq22[/"tab_2_7_mc_tau30.tex"/]
    tabelas --> arq22
    arq23[/"tab_2_8_mc_taubar.tex"/]
    tabelas --> arq23
    numeros[["python -m abssm parte1 numeros<br/>PRG1-08: números do texto corrido"]]
    arq0 --> numeros
    arq14 --> numeros
    arq24[/"numeros_do_texto.json"/]
    numeros --> arq24
    arq25[/"numeros_do_texto.md"/]
    numeros --> arq25
    comparacao[["python -m abssm parte1 comparacao<br/>PRG1-04: simulação refeita contra os resultados guardados (só depois de simulacao)"]]
    arq0 --> comparacao
    arq9 --> comparacao
    arq10 --> comparacao
    arq11 --> comparacao
    arq12 --> comparacao
    arq26[/"legado/parte1/*_cap1.csv"/]
    arq26 --> comparacao
    arq27[/"comparacao_com_guardados.json"/]
    comparacao --> arq27
    arq9 -.-> arq14
    arq10 -.-> arq14
    arq11 -.-> arq14
    arq12 -.-> arq14
```
