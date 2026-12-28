# Backlog de melhorias da parte 1

Melhorias de engenharia encerradas sem implementação (recusadas ou contestadas com justificativa aceita). Não
bloqueiam o consenso; ficam para quando o trecho de código puder ser tocado. Uma linha por melhoria.

| Id | Rodada em que foi encerrada | Melhoria | Onde | Por que ficou para depois |
|---|---|---|---|---|
| P1-REV-009 | 02 | A lógica de retomada existe duas vezes: `src/abssm/infra/retomada.py` (pública, usada pela Parte 1) e as funções internas `_assinatura`, `_le_parcial`, `_normaliza`, `_retoma`, `_atualiza_tempo_do_parcial` da Parte 3. A Parte 3 deve passar a importar `abssm.infra.retomada` e remover as cópias; a regressão de ponta a ponta e o teste de retomada da Parte 3 garantem o mesmo comportamento. | `src/abssm/infra/retomada.py:20`; `src/abssm/parte3/etapas.py:56` | Recusada pelo construtor: exige alterar código da Parte 3, já aprovado e fora do escopo da Parte 1 (E1-G-08, `docs/escolhas_de_implementacao.md:123`). Fazer quando a Parte 3 for reaberta. |
