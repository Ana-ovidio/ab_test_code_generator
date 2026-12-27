# Consenso — parte3, rodada 4

Resultado: CONSENSO

| Agente | Veredito |
|---|---|
| construtor | aprovado |
| validador | aprovado |
| matematico | aprovado |
| revisor | aprovado |

## Itens que o validador não executou (não bloqueiam, mas não estão verificados)
- 9a. Texto x código, Monte Carlo: Tabelas 3.4, 3.5 e 3.6 (taxas simuladas), Figuras 3.8 e 3.9 e resumos de PRG3-07 (A3-030 e A3-031) contra o texto — motivo: não há resultados do perfil completo em resultados/ (só resultados/rapido/); a execução completa usa 10.000 réplicas sem grafo, 800 e 2.000/1.000 com máxima verossimilhança e 4.000 com grafo (configs/parte3.toml:135-140), e não há registro do seu tempo (docs/execucao.md só tem linhas do perfil rápido: 8 s e 43 s com 200/4/40 e 400/8/4 réplicas); não cabe em 15 minutos. Fica para a autora
- 9b. Texto x código, sorteio simples: variância com frações sorteadas entre 0,1% e 0,5% acima da equação (3.8) (linha 4474), com os 1.000 sorteios do perfil completo — motivo: a etapa conferencias do perfil completo lê o arquivo da simulação completa, que não existe; no perfil rápido (50 sorteios) só se conferiu que a etapa roda e grava o item
- 11b. Compilação do texto em LaTeX com as figuras e tabelas geradas — motivo: não há fonte LaTeX em contexto/ (só dissertacao_AnaOvidio.md e LEIAME.md) e latexmk, pdflatex, xelatex e tectonic não estão instalados

## Lacunas para a autora responder
- [construtor] As Figuras 3.1 e 3.5 foram desenhadas só a partir dos textos das caixas; disposição, setas e tons são escolhas (E3-08-02 a E3-08-07). Há os arquivos originais para comparar, ou a autora aprova as figuras geradas em figuras/fig_3_1_procedimento.pdf e figuras/fig_3_5_algoritmo.pdf? (mesma questão de L3-M-010, que continua aberta) (onde: contexto/dissertacao_AnaOvidio.md:4296)
- [construtor] Continua sem resposta (L3-M-008; a autora respondeu 'nao sei responder'): a convergência, as frações de sigma_xi abaixo de 0,005 e as médias de phi da linha 4982 vêm das réplicas sem efeito, das com efeito ou das duas? O programa de resumos grava as três variantes e indica como principal a das réplicas sem efeito (escolha E3-07-02); só a execução completa permite confirmar. (onde: contexto/dissertacao_AnaOvidio.md:4982)
- [validador] Reduzida a uma confirmação. Depois da rodada 3 a sessão principal passou a ferramenta de conferência a comparar os números de ponto flutuante com a tolerância de 1e-8 do próprio arquivo de referência, e com isso a conferência passa nesta máquina (maior diferença 3,3e-9; nenhum n, T, total ou custo difere). A resposta da autora à pergunta ('O que é necessário é sempre bater com o que está no texto', fluxo/parte3/APROVACAO.md:27) não escolhe literalmente entre usar a tolerância e regravar o arquivo; o próprio APROVACAO.md marca a decisão como leitura do coordenador (linha 29). A autora confirma essa leitura? (onde: fluxo/parte3/APROVACAO.md:27)
- [matematico] Confirma que 'pular' significa só não resolver a numeração da expressão que o texto chama de 'equação (3.4)' (variância do efeito global com regiões), sem retirar cálculo? O código a usa na Figura 3.6, na coluna Planejado da Tabela 3.6 e no desenho com grafo da Tabela 3.5; as docstrings a citam como expressão sem número da Seção 3.4. (onde: contexto/dissertacao_AnaOvidio.md:4792)
- [matematico] 'do efeito tau não ser constante ao longo de todo o teste' contraria a hipótese da Proposição 3.2.1 e o fim do mesmo parágrafo. É 'ser constante'? Não altera o código. (onde: contexto/dissertacao_AnaOvidio.md:4474)
- [matematico] A convergência (98,6% a 99,5%), as frações de sigma_xi abaixo de 0,005 e as médias de phi vêm das réplicas sem efeito, das com efeito ou das duas? Existem os arquivos JSON da execução completa original? O programa grava as três variantes e indica a das réplicas sem efeito como principal (escolha E3-07-02); só a execução completa permite comparar. (onde: contexto/dissertacao_AnaOvidio.md:4982)
- [matematico] Há os arquivos originais das Figuras 3.1 e 3.5 para conferir disposição, setas e cores? O contexto traz só os textos das caixas; as ligações e a geometria do código são escolhas (E3-08-02 a E3-08-07). (onde: contexto/dissertacao_AnaOvidio.md:4296)
