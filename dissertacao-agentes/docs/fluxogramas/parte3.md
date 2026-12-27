# Fluxograma dos programas da Parte 3

Gerado por `python -m abssm parte3 fluxograma` a partir da lista de etapas (`src/abssm/parte3/etapas.py`).
As etapas rodam na ordem em que aparecem; `python -m abssm parte3 tudo` roda todas.

```mermaid
flowchart TD
    nucleo["abssm.nucleo e abssm.parte3.dimensiona<br/>PRG3-01: poder, sistema, recursão de covariância, bisseção e enumeração"]
    sugere[["python -m abssm parte3 sugere<br/>PRG3-01: sugestor de n* e T* (terminal)"]]
    nucleo --> sugere
    simulacao[["python -m abssm parte3 simulacao<br/>PRG3-02: comparação com 1,96 e dispersão da linha de base"]]
    nucleo --> simulacao
    arq0[/"configs/parte3.toml"/]
    arq0 --> simulacao
    arq1[/"parte3_simulacao.json"/]
    simulacao --> arq1
    arq2[/"parte3_simulacao.csv"/]
    simulacao --> arq2
    restricoes[["python -m abssm parte3 restricoes<br/>PRG3-03: restrições verificadas por simulação"]]
    nucleo --> restricoes
    arq0 --> restricoes
    arq3[/"parte3_restricoes.json"/]
    restricoes --> arq3
    figuras[["python -m abssm parte3 figuras<br/>PRG3-04: figuras e tabelas do capítulo"]]
    nucleo --> figuras
    arq0 --> figuras
    arq1 --> figuras
    arq3 --> figuras
    arq4[/"fig_3_poder_mde.pdf"/]
    figuras --> arq4
    arq5[/"fig_3_variancia.pdf"/]
    figuras --> arq5
    arq6[/"fig_3_fronteira.pdf"/]
    figuras --> arq6
    arq7[/"fig_3_grafo_conhecido.pdf"/]
    figuras --> arq7
    arq8[/"fig_3_grafo_candidato.pdf"/]
    figuras --> arq8
    arq9[/"fig_3_simulacao.pdf"/]
    figuras --> arq9
    arq10[/"fig_3_restricoes.pdf"/]
    figuras --> arq10
    arq11[/"tab_3_fronteira.tex"/]
    figuras --> arq11
    arq12[/"tab_3_simulacao.tex"/]
    figuras --> arq12
    arq13[/"tab_3_restricoes_fronteira.tex"/]
    figuras --> arq13
    arq14[/"tab_3_restricoes_cenarios.tex"/]
    figuras --> arq14
    arq15[/"parte3_previsto.json"/]
    figuras --> arq15
    tabela_grafo[["python -m abssm parte3 tabela-grafo<br/>PRG3-05: Tabela 3.3"]]
    nucleo --> tabela_grafo
    arq0 --> tabela_grafo
    arq16[/"tab_3_3_erros_padrao_grafo.tex"/]
    tabela_grafo --> arq16
    conferencias[["python -m abssm parte3 conferencias<br/>PRG3-06: números do texto corrido"]]
    nucleo --> conferencias
    arq0 --> conferencias
    arq1 --> conferencias
    arq17[/"parte3_conferencias.json"/]
    conferencias --> arq17
    resumos[["python -m abssm parte3 resumos<br/>PRG3-07: resumos da Seção 3.6"]]
    nucleo --> resumos
    arq0 --> resumos
    arq1 --> resumos
    arq3 --> resumos
    arq15 --> resumos
    arq18[/"parte3_resumos.json"/]
    resumos --> arq18
    fluxogramas[["python -m abssm parte3 fluxogramas<br/>PRG3-08: Figuras 3.1 e 3.5"]]
    nucleo --> fluxogramas
    arq19[/"configs/parte3_fluxogramas.toml"/]
    arq19 --> fluxogramas
    arq20[/"fig_3_1_procedimento.pdf"/]
    fluxogramas --> arq20
    arq21[/"fig_3_5_algoritmo.pdf"/]
    fluxogramas --> arq21
```
