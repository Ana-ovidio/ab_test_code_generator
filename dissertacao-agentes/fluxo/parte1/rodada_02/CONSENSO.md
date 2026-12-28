# Consenso — parte1, rodada 2

Resultado: sem consenso

| Agente | Veredito |
|---|---|
| construtor | aprovado |
| validador | mudancas_necessarias |
| matematico | mudancas_necessarias |
| revisor | aprovado |

## O que impede o consenso
- validador: veredito 'mudancas_necessarias'
- matematico: veredito 'mudancas_necessarias'
- pendência bloqueante aberta: P1-VAL-002 (validador)
- pendência melhoria aberta: P1-MAT-003 (matematico)
- validador: há verificação com resultado 'falhou'

## Itens que o validador não executou (não bloqueiam, mas não estão verificados)
- 9b. Monte Carlo, simulação completa refeita pelo código novo (200 repetições por cenário, 2000 dos modelos com tau constante, checagem e sensibilidade) comparada com o texto e com os CSV guardados — motivo: passa de 15 minutos: o texto registra cerca de 63 minutos em dois núcleos (contexto/dissertacao_AnaOvidio.txt:2392); não há registro do tempo com 8 processos nesta máquina. Fica para a autora. Fato observado no perfil rápido e não usado como veredito: refeito nesta máquina, o acompanhamento diário dá M3 no dia 30 do cenário DQ = 0,2347; o CSV guardado dá 0,2376 e o texto imprime 0,238 (ctx:2381). Ver lacuna L1-V-001.
- 11b. compilação do texto em LaTeX com as figuras e tabelas geradas — motivo: contexto/ só tem dissertacao_AnaOvidio.txt e LEIAME.md (não há fonte .tex) e latexmk e pdflatex não estão instalados (which não os encontra)
- 12b. sigilo: conteúdo de dados/reais/LEIAME.md (único arquivo rastreado sob dados/) — motivo: o validador não lê dados/reais/; a autora confirma que o arquivo não contém valores (lacuna L1-V-002). kb/50_requisitos_repositorio.md:132 diz que dados/ fica fora do controle de versão, e .gitignore:3 abre exceção para esse arquivo.

## Lacunas para a autora responder
- [construtor] A lacuna L1-M-005 propõe tolerância de 1e-10 entre o filtro em NumPy e o kf.c. Medido nesta máquina, o próprio kf.c compilado com outras opções muda a log-verossimilhança em 1,7e-8 e o estado em 1,7e-10, e o filtro em NumPy difere do kf.c em cerca de 1e-8, 2e-10 e 1e-13 (log-verossimilhança, estado, covariância). Se a autora optar pelo filtro em NumPy, aceita as tolerâncias 1e-6, 1e-8 e 1e-10 e que as estimativas por máxima verossimilhança deixem de coincidir bit a bit com o código antigo? (onde: fluxo/parte1/inventario.json:1581)
- [construtor] Com --simular no perfil completo, as figuras, tabelas e números continuam saindo dos CSV guardados (proposta (a) de L1-M-002) e a simulação refeita só é comparada com eles. A autora confirma esse padrão, ou as saídas oficiais devem passar a vir da simulação refeita nesta máquina (--fonte simulacao)? (onde: fluxo/parte1/inventario.json:1566)
- [validador] Refeito nesta máquina (Apple M3, gcc = Apple clang 21.0.0), o acompanhamento diário difere dos resultados guardados nas colunas com máxima verossimilhança (tau_M3 até 0,042; phi_M3 até 0,15), e o número "0,238" de M3 no dia 30 do cenário DQ sai 0,235. As figuras e os números oficiais continuam vindo dos CSV guardados (L1-M-002, L1-C-002)? Se passarem a vir da simulação refeita, esse número do texto muda. (onde: contexto/dissertacao_AnaOvidio.txt:2381)
- [validador] dados/reais/LEIAME.md está no controle de versão por exceção do .gitignore, enquanto kb/50_requisitos_repositorio.md:132 diz que dados/ fica fora. A autora confirma que a exceção é desejada e que o arquivo não contém valores? (onde: kb/50_requisitos_repositorio.md:132)
