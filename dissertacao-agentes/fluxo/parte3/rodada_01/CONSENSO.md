# Consenso — parte3, rodada 1

Resultado: sem consenso

| Agente | Veredito |
|---|---|
| construtor | aprovado |
| validador | mudancas_necessarias |
| matematico | mudancas_necessarias |
| revisor | mudancas_necessarias |

## O que impede o consenso
- validador: veredito 'mudancas_necessarias'
- matematico: veredito 'mudancas_necessarias'
- revisor: veredito 'mudancas_necessarias'
- pendência bloqueante aberta: P3-VAL-001 (validador)
- pendência bloqueante aberta: P3-VAL-002 (validador)
- pendência bloqueante aberta: P3-MAT-001 (matematico)
- pendência melhoria aberta: P3-MAT-002 (matematico)
- pendência bloqueante aberta: P3-REV-001 (revisor)
- pendência bloqueante aberta: P3-REV-002 (revisor)
- pendência bloqueante aberta: P3-REV-003 (revisor)
- pendência bloqueante aberta: P3-REV-004 (revisor)
- pendência melhoria aberta: P3-REV-005 (revisor)
- pendência melhoria aberta: P3-REV-006 (revisor)
- pendência melhoria aberta: P3-REV-007 (revisor)
- pendência melhoria aberta: P3-REV-008 (revisor)
- pendência melhoria aberta: P3-REV-009 (revisor)
- validador: há verificação com resultado 'falhou'

## Itens que o validador não executou (não bloqueiam, mas não estão verificados)
- 9a. Texto x código, Monte Carlo: Tabelas 3.4, 3.5 e 3.6 (taxas simuladas), Figuras 3.8 e 3.9 e resumos de PRG3-07 (A3-030 e A3-031) contra o texto — motivo: não há resultados do perfil completo em resultados/ (só resultados/rapido/); a execução completa usa 10.000 réplicas sem grafo, 800 e 2.000/1.000 com máxima verossimilhança e 4.000 com grafo, e não há registro do seu tempo (docs/execucao.md só tem linhas do perfil rápido: 10 s e 57 s com 200/4/40 e 400/8/4 réplicas); não cabe em 15 minutos. Fica para a autora
- 9b. Texto x código, sorteio simples: variância com frações sorteadas entre 0,1% e 0,5% acima da equação (3.8) (linha 4474), com os 1.000 sorteios do perfil completo — motivo: a etapa conferencias do perfil completo lê resultados/parte3_simulacao.json, que só existe depois da simulação completa; no perfil rápido (50 sorteios) só se conferiu que a etapa roda e grava o item
- 11b. Compilação do texto em LaTeX com as figuras e tabelas geradas — motivo: não há fonte LaTeX em contexto/ (só dissertacao_AnaOvidio.md) e latexmk e pdflatex não estão instalados

## Lacunas para a autora responder
- [construtor] As Figuras 3.1 e 3.5 foram desenhadas só a partir dos textos das caixas; disposição, setas e tons são escolhas (E3-08-02 a E3-08-07). Há os arquivos originais para comparar, ou a autora aprova as figuras geradas em figuras/fig_3_1_procedimento.pdf e figuras/fig_3_5_algoritmo.pdf? (mesma questão de L3-M-010, que continua aberta) (onde: contexto/dissertacao_AnaOvidio.md:4296)
- [construtor] Continua sem resposta (L3-M-008): a convergência, as frações de sigma_xi abaixo de 0,005 e as médias de phi da linha 4982 vêm das réplicas sem efeito, das com efeito ou das duas? O programa de resumos grava as três variantes e não marca nenhuma como a do texto. (onde: contexto/dissertacao_AnaOvidio.md:4982)
- [validador] A conferência python ferramentas/referencia_parte3.py --conferir compara por igualdade em 10 casas e falha nesta máquina por diferenças de até 3,3e-9 (o arquivo sugere tolerância de 1e-8). A autora prefere que a ferramenta passe a usar a tolerância do arquivo, ou que kb/valores_referencia_parte3.json seja regravado nesta máquina? Nenhum agente pode alterar ferramentas/ ou kb/. (onde: kb/valores_referencia_parte3.json:3)
- [matematico] Confirma que 'pular' significa só não resolver a numeração da expressão que o texto chama de 'equação (3.4)' (variância do efeito global com regiões), sem retirar cálculo? O código a usa na Figura 3.6, na coluna Planejado da Tabela 3.6 e no desenho com grafo da Tabela 3.5; as docstrings a citam como expressão sem número da Seção 3.4. (onde: contexto/dissertacao_AnaOvidio.md:4792)
- [matematico] 'do efeito tau não ser constante ao longo de todo o teste' contraria a hipótese da Proposição 3.2.1 e o fim do mesmo parágrafo. É 'ser constante'? Não altera o código. (onde: contexto/dissertacao_AnaOvidio.md:4474)
- [matematico] A convergência (98,6% a 99,5%), as frações de sigma_xi abaixo de 0,005 e as médias de phi vêm das réplicas sem efeito, das com efeito ou das duas? Existem os arquivos JSON da execução completa original? O programa grava as três variantes; só a execução completa permite comparar. (onde: contexto/dissertacao_AnaOvidio.md:4982)
- [matematico] Há os arquivos originais das Figuras 3.1 e 3.5 para conferir disposição, setas e cores? O contexto traz só os textos das caixas; as ligações e a geometria do código são escolhas (E3-08-02 a E3-08-07). (onde: contexto/dissertacao_AnaOvidio.md:4296)
