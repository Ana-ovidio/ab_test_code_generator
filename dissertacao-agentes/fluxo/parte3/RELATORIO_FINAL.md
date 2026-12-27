# Relatório final — parte3 (Capítulo 3 e Apêndice B)

Data: 2026-12-24. Tudo aqui vem dos pareceres, do inventário e do `consenso.json` da rodada 05 (e da 04, onde indicado); cada item cita
o arquivo de origem. `ctx:N` é `contexto/dissertacao_AnaOvidio.md:N`.

## 1. Resultado

**Sem consenso ao fim da rodada 05, a última do limite** (`fluxo/parte3/rodada_05/consenso.json`,
`CONSENSO.md`; `ferramentas/consenso.py` saiu com código 1). A rodada 04 tinha chegado a consenso sobre o que
era verificável sem a execução completa; a rodada 05 foi aberta depois que a autora rodou o perfil completo, e
a comparação com o texto encontrou diferenças.

| Rodada | construtor | validador | matemático | revisor | consenso.py |
|---|---|---|---|---|---|
| 01 | aprovado | mudancas_necessarias | mudancas_necessarias | mudancas_necessarias | 1 |
| 02 | aprovado | mudancas_necessarias | aprovado | mudancas_necessarias | 1 |
| 03 | aprovado | mudancas_necessarias | aprovado | aprovado | 1 |
| 04 | aprovado | aprovado | aprovado | aprovado | 0 |
| 05 | aprovado | mudancas_necessarias | aprovado | aprovado | 1 |

**O código migrado reproduz o código antigo; o que não fecha é a comparação com o texto.** A execução completa
de 24/12/2026 difere do texto em números dos cenários com hiperparâmetros estimados (Seção 5). Nenhuma das
pendências abertas pede mudança em `src/`: a decisão é da autora.

**Pendências bloqueantes abertas** (`rodada_05/validador.json`)

- **P3-VAL-002:** cenários de hiperparâmetros estimados das restrições (Tabela 3.5, Figura 3.8, ctx:4928).
- **P3-VAL-003:** faixa de convergência do otimizador (ctx:4982).
- **P3-VAL-004:** maior limite inferior do poder nas fronteiras, 0,824 no texto e 0,823 na execução (ctx:4928).

**Posição de cada agente** (`rodada_05/*.json`)

- **Validador (`mudancas_necessarias`):** a conferência prescrita falha em três verificações. Rodou o código
  antigo nesta máquina com as réplicas completas: a simulação inteira e os três cenários estimados das
  restrições (T = 28, 42 e 56) são iguais ao código novo por igualdade exata. Logo a migração não é a causa; o
  próprio código antigo, neste ambiente, não dá os números do texto nesses pontos. A causa não foi determinada.
- **Construtor (`aprovado`, pela definição do contrato):** relata as mesmas diferenças e diz que não há
  correção que leve aos números do texto sem deixar de coincidir com o código antigo.
- **Matemático (`aprovado`, só quanto à conformidade matemática do código):** não há linha de código que divirja
  do texto ou do código antigo. Os números do texto fecham entre si (colchetes, J = (500 + 200) × 56 = 39.200),
  então vêm de uma execução real do mesmo procedimento. Fora o 0,824, todas as diferenças são de uma a três
  réplicas em cenários com otimização por máxima verossimilhança.
- **Revisor (`aprovado`):** sem pendência própria; afirma que isso não autoriza fechar a parte.

**Hipótese não testada** (construtor, validador, matemático): diferença numérica do otimizador entre
ambientes. Esta máquina tem Python 3.12.16 e NumPy 2.5.5; `kb/90_lacunas.md:54` registra Python 3.13.18 e
NumPy 2.5.3 para os códigos antigos, e o texto declara Python 3.13 (ctx:4892). Ninguém testou outro ambiente; os
números do texto também podem vir de outra versão dos programas.

As 14 pendências das rodadas 01 a 04 (P3-VAL-001 e a primeira P3-VAL-002, P3-MAT-001 e 002, P3-REV-001 a 010)
constam como resolvidas nos pareceres de quem as abriu.

**Ressalva sobre a P3-VAL-001** (`rodada_04/validador.json`, `rodada_04/matematico.json`,
`rodada_04/revisor.json`; `fluxo/parte3/APROVACAO.md`, seção "Decisão sobre a pendência P3-VAL-001"). A
conferência `python ferramentas/referencia_parte3.py --conferir` falhava por diferenças de até 3,3e-9 em 14
campos de ponto flutuante. A autora respondeu "O que é necessário é sempre bater com o que está no texto". Essa
frase não escolhe literalmente entre as duas saídas propostas; a sessão principal a leu como "o critério é
reproduzir os números do texto" e alterou a ferramenta para comparar os números de ponto flutuante com a
tolerância de 1e-8 que o próprio `kb/valores_referencia_parte3.json` declara (inteiros, textos e estrutura por
igualdade). O arquivo de referência não foi alterado. **Falta a autora confirmar essa leitura.**

## 2. O que foi construído

Fonte: `fluxo/parte3/inventario.json`, `rodada_01/construtor.json` a `rodada_04/construtor.json`.

**Programas (8)**

| Id | Nome | Origem | Comando |
|---|---|---|---|
| PRG3-01 | `dimensiona` | código antigo | `python -m abssm parte3 sugere` |
| PRG3-02 | `simulacao` | código antigo | `python -m abssm parte3 simulacao` |
| PRG3-03 | `restricoes` | código antigo | `python -m abssm parte3 restricoes` |
| PRG3-04 | `figuras` | código antigo | `python -m abssm parte3 figuras` |
| PRG3-05 | `tabela_erros_padrao_grafo` | inferido do texto | `python -m abssm parte3 tabela-grafo` |
| PRG3-06 | `conferencias_numericas` | inferido do texto | `python -m abssm parte3 conferencias` |
| PRG3-07 | `resumos_da_simulacao` | inferido do texto | `python -m abssm parte3 resumos` |
| PRG3-08 | `fluxogramas` | inferido do texto (pedido da autora) | `python -m abssm parte3 fluxogramas` |

**Módulos** (pacote `src/abssm/`)

- `cli.py`
- `nucleo/`: `poder.py`, `sistema.py`, `kalman.py`, `emv.py`
- `infra/`: `es.py`, `sementes.py`, `configuracao.py`, `registro.py`, `paralelo.py`, `relatorio.py`
- `parte3/`: `parametros.py`, `dimensiona.py`, `sugestor.py`, `geradores.py`, `analises.py`, `simulacao.py`,
  `restricoes.py`, `comparacao.py`, `tabelas.py`, `formulas.py`, `conferencias.py`, `resumos.py`, `etapas.py`
- `figuras/`: `estilo.py`, `parte3.py`, `fluxogramas.py`
- Configuração: `configs/parte3.toml`, `configs/parte3_fluxogramas.toml`; `pyproject.toml`

**Comandos da CLI** (`python -m abssm parte3 <etapa>`): `simulacao`, `restricoes`, `figuras`, `tabela-grafo`,
`conferencias`, `resumos`, `fluxogramas`, `tudo`, `fluxograma`, `sugere`; e `python -m abssm execucao`
(regrava `docs/execucao.md` a partir dos manifestos).

**Testes** (`rodada_04/validador.json`): 257 testes, todos passam, nenhum pulado.

- `tests/regressao/` (142 testes): `test_dimensiona.py`, `test_simulacao.py`, `test_restricoes.py`,
  `test_figuras_e_tabelas.py`, `test_ponta_a_ponta.py`.
- `tests/unitarios/` e `tests/fumaca/test_cli.py`.
- Regressão de ponta a ponta feita pelo validador, com as réplicas do perfil rápido e as mesmas sementes: os
  três JSON (1.453 valores, exceto `segundos`), o CSV e as quatro tabelas saem idênticos aos do código antigo.

**Números determinísticos conferidos com o texto** (`rodada_04/validador.json`): Tabelas 3.2 e 3.3 célula a
célula, colunas determinísticas das Tabelas 3.4 a 3.6 e as conferências do texto corrido.

## 3. Como executar

Fonte: `docs/mapa_figuras.md`, `rodada_04/validador.json`.

```bash
python -m pytest -q                                   # 257 testes, cerca de 3 min

# Perfil rápido (só testa o encadeamento, cerca de 1 min; grava em resultados/rapido/)
python -m abssm parte3 tudo --perfil rapido

# Perfil completo (os números da dissertação; grava em resultados/, figuras/, tabelas/)
python -m abssm parte3 tudo --perfil completo --processos 8
```

`tudo` roda as etapas na ordem: `simulacao`, `restricoes`, `figuras`, `tabela-grafo`, `conferencias`,
`resumos`, `fluxogramas`. Cada etapa aceita `--perfil rapido|completo` e pode ser rodada sozinha, por exemplo:

```bash
python -m abssm parte3 simulacao --perfil completo --processos 8
python -m abssm parte3 restricoes --perfil completo --processos 8
python -m abssm parte3 figuras --perfil completo
python -m abssm parte3 conferencias --perfil completo
```

Execução interrompida é retomada pelo arquivo `.parcial.json`; `--do-zero` ignora o que já foi gravado
(escolha E3-G-05). A execução completa de 24/12/2026 levou cerca de 23 minutos nesta máquina
(`docs/execucao.md`). Rode sempre a partir da raiz do repositório: as pastas de saída são relativas à pasta de
chamada.

## 4. Escolhas que o texto não determina

Fonte: `docs/escolhas_de_implementacao.md` (justificativa e linha do texto de cada uma estão lá). São o que a
autora precisa conferir ou declarar no texto. PRG3-01 a PRG3-04 foram migrados sem mudança de algoritmo,
ordem de sorteios, sementes e valores de planejamento; as divergências D1 a D11 entre texto e código antigo
(`fluxo/parte3/especificacao.md`, Seção 6) foram mantidas como no código antigo.

**Geral (estrutura do repositório)**

- E3-G-01: valores de planejamento em `configs/parte3.toml`; textos dos fluxogramas em
  `configs/parte3_fluxogramas.toml`.
- E3-G-02: perfil rápido com 200 réplicas sem grafo, 4 com hiperparâmetros estimados, 40 com grafo; restrições
  com 400 por amostra, 8 e 4; 50 sorteios de frações.
- E3-G-03: perfil completo grava em `resultados/`, `figuras/`, `tabelas/`; o rápido, em `resultados/rapido/`.
- E3-G-04: manifesto e log em `<pasta de resultados>/parte3/<etapa>/`.
- E3-G-05: retomada por arquivo `.parcial.json` com assinatura da configuração; `--do-zero`, `--so-emv`.
- E3-G-06: nomes de arquivos e chaves iguais aos do código antigo.
- E3-G-07: funções migradas sem valores padrão; tudo vem da configuração.
- E3-G-08: uma linha de execução das bibliotecas numéricas por processo em todas as etapas.
- E3-G-09: `sugere` é utilitário de terminal, sem perfil nem manifesto.
- E3-G-10: Tabela 3.4 gravada sem asterisco, com aviso, quando não há desenho aceito.
- E3-G-11: Figura 3.4 com a aparência `padrao`; a variante `computacional` segue selecionável.
- E3-G-12: alfa, poder, regiões e custos das figuras lidos dos resultados ou da configuração.
- E3-G-13: `pytest` importa os programas antigos sem alterá-los; marcador `lento`.
- E3-G-14: `requires-python >= 3.12`.
- E3-G-15: mensagens de `fontTools` e `matplotlib` no log só a partir de aviso.
- E3-G-16: log-verossimilhança inválida devolve −1e10, como no código antigo; a ocorrência não aparece no log.
- E3-G-17: tolerância 1e-12 na validação "o padrão semanal soma zero".
- E3-G-18: tempo de execução retomada acumulado no manifesto; trecho encerrado à força depois do último
  resultado parcial não é contado.
- E3-G-19: cada etapa copia no manifesto o arquivo de configuração que de fato leu.
- E3-G-20: a configuração só aceita fração tratada 0,5.
- E3-G-21: limite da taxa observada (1e-3) e grades das Figuras 3.3 e 3.7 na configuração, com os valores do
  código antigo.
- E3-G-22: linhas da Tabela 3.5 e da Figura 3.8 montadas da configuração; cenário ausente gera aviso.

**PRG3-05 (Tabela 3.3)**

- E3-05-01: cada célula é a raiz da variância pela recursão, com n = 1.000 e n = 2.000, não a forma fechada.
- E3-05-02: desvios dos choques da linha de base (0,10; 0,005; 0,05), os do exemplo.
- E3-05-03: coluna do número efetivo de vizinhos igual a m − 1 (9 e 19).
- E3-05-04: três casas, vírgula decimal, só o ambiente `tabular`.
- E3-05-05: arquivo `tabelas/tab_3_3_erros_padrao_grafo.tex`.

**PRG3-06 (números do texto corrido)**

- E3-06-01: conferência de (3.8) com π em {0,3; 0,5; 0,7}, desvios vezes {0,5; 1; 3}, n = 254, T = 28;
  diferença relativa < 1e-6.
- E3-06-02: "difere de 1 na sexta casa" como |razão − 1| < 5e-6, com n = 10^9 e T em {14, 28, 56}.
- E3-06-03: grade da aproximação (3.13): T em {28, 56, 84, 112}, n em {100, 254, 300, 684}.
- E3-06-04: sensibilidade nos desenhos (254; 28) e nos seis viáveis da fronteira variável; desvios divididos e
  multiplicados por 2.
- E3-06-05: frações sorteadas com 1.000 sorteios (50 no rápido), semente 20261210; critério: a média fica entre
  0,1% e 0,5%.
- E3-06-06: dispersão sem arredondar (1,2033) nas contas de 10.842 e 1,53.
- E3-06-07: κ do candidato mais fino igual a 4/9 (decisão da autora); grava-se também a conta com 0,44.
- E3-06-08: custos com z_0,98: menor n com poder interno 0,82, J = nT + 200T.
- E3-06-09: durações arredondadas pelo teto e depois pelo múltiplo de 7.
- E3-06-10: saída `parte3_conferencias.json`.
- E3-06-11: "confere" quando o valor calculado, arredondado nas casas impressas, é igual ao impresso.
- E3-06-12: margem de Monte Carlo com R = 10.000 e o quantil normal de ordem 0,975 calculado, não 1,96.
- E3-06-13: conferências além da lista do inventário (64 itens no total).
- E3-06-14: tolerâncias da identidade do Apêndice B.1 (1e-12 relativa, 1e-18 absoluta).

**PRG3-07 (resumos da Seção 3.6)**

- E3-07-01: taxas condicionais pela razão entre a taxa conjunta e a fração.
- E3-07-02: três variantes dos diagnósticos (sem efeito, com efeito, reunidas); a principal é a das réplicas sem
  efeito, e a convergência é o mínimo e o máximo dos quatro cenários. Ligada à lacuna L3-M-008.
- E3-07-03: resumos das fronteiras sobre os pontos viáveis.
- E3-07-04: "doze poderes planejados" = linhas da Tabela 3.6 com previsão, sem as de hiperparâmetros
  estimados; pertence se |planejado − taxa| ≤ 1,96 ep.
- E3-07-05: estimativa média do candidato mais fino = média de `est_global_m5` em `grafo_H1`.
- E3-07-06: saída `parte3_resumos.json`, com o campo `comparavel_com_o_texto`.

**PRG3-08 (Figuras 3.1 e 3.5)**

- E3-08-01: Matplotlib, sem dependência nova.
- E3-08-02: Figura 3.1 com sete caixas numeradas em fila; nota em caixa tracejada, sem seta.
- E3-08-03: Figura 3.5 em coluna vertical com dois losangos; "Aumenta n" e "Duração T inviável" à direita.
- E3-08-04: textos das linhas ctx:4266-4294 e ctx:4656-4692; "ltro" e "ver- ica" lidos como "filtro" e
  "verifica".
- E3-08-05: ligações da Figura 3.1: 1→2→…→7; "não aceito" volta ao passo 6.
- E3-08-06: ligações da Figura 3.5: "recalibra" volta a b); "repete a verificação" volta a d).
- E3-08-07: a) e c) em lilás, b) e d) em laranja, demais em cinza; Figura 3.1 neutra.
- E3-08-08: quebra de linha por largura, sem dividir fórmulas.
- E3-08-09: arquivos `fig_3_1_procedimento.pdf` e `fig_3_5_algoritmo.pdf`.
- E3-08-10: teste automático dos textos e das cores; a semelhança com a figura impressa é conferida pela autora.

## 5. Execução completa contra o texto, e o que segue não verificado

Fonte: `rodada_05/validador.json` (evidência em `rodada_05/logs/mc_x_texto_completo.txt`,
`legado_emv_x_novo.txt`, `legado_simulacao_x_novo.txt`), `rodada_05/matematico.json`.

A autora rodou `python -m abssm parte3 tudo --perfil completo --processos 8` em 24/12/2026 (simulacao em
4 min 17 s, restricoes em 19 min 00 s; `docs/execucao.md`).

**Coincide com o texto, como impresso**

- Tabela 3.4 inteira (8 linhas) e Tabela 3.6 inteira (16 linhas, inclusive as de hiperparâmetros estimados).
- Tabela 3.5 em 7 de 9 linhas.
- Texto corrido: 42 de 50 números de ctx:4928 e ctx:4932, e 12 de 14 de ctx:4982.
- Conferências determinísticas: 64 itens, 62 comparados, 0 divergentes.

**Não coincide** (pendências bloqueantes P3-VAL-002 a 004)

| Onde | Execução completa | Texto |
|---|---|---|
| Tabela 3.5 e ctx:4928, estimados T = 28, erro tipo I | 0,135 | 0,136 |
| ctx:4928, estimados T = 42, n da última verificação | 4.698 | 4.774 |
| ctx:4928, estimados T = 42, limite inferior do poder | 0,796 | 0,797 |
| Tabela 3.5 e ctx:4928, estimados T = 56, desenho aceito | (502; 56), 0,025 [0,035], 0,869 [0,848] | (500; 56), 0,033 [0,044], 0,863 [0,842] |
| ctx:4928, estimados T = 56, custo J | 39.312 | 39.200 |
| ctx:4982, convergência do otimizador | 99,0% a 99,6% | 98,6% a 99,5% |
| ctx:4928, maior limite inferior do poder nas fronteiras | 0,823 (0,8234514) | 0,824 |

As 63 taxas e médias comparadas passam por `ferramentas/compativel_mc.py` (63 compatíveis). O validador
registra que isso não desfaz as falhas: n e J não são taxas, as tolerâncias com 800 a 2.000 réplicas são
largas, e os programas são migrados com as mesmas sementes, de modo que o esperado era igualdade. A Figura 3.8
herda as diferenças da Tabela 3.5.

**Tamanho das diferenças** (`rodada_05/matematico.json`; mede o tamanho, não prova a causa): em T = 42, o n do
texto (4.774) sai se o poder da segunda verificação for 0,812 em vez de 0,813, uma rejeição em 1.000; em T = 28
são 270 rejeições em 2.000 contra 271 ou 272; na convergência, 792 e 797 réplicas de 800 contra 789 e 796. Para
o 0,824 seriam precisas cinco rejeições a mais em 10.000; a hipótese do matemático, não confirmada, é
arredondamento em duas etapas no texto (0,82345 → 0,8235 → 0,824).

**Frações sorteadas (ctx:4474, "entre 0,1% e 0,5%")**: com 1.000 sorteios a média é 0,28% e o máximo é 0,64%.
Passa pelo critério declarado em E3-06-05 (média na faixa); se a frase se refere aos extremos, não confere
(lacuna L3-V-003).

**Não executado** (itens `nao_executado` de `rodada_05/validador.json`)

1. **Regressão do código antigo nas fronteiras e nos cenários sem estimação, com as réplicas completas.** Serve
   para dizer se o 0,823 vem também do código antigo. Cerca de 15 minutos:

   ```bash
   .venv/bin/python legado/parte3/parte3_restricoes.py --processos 8 --saida <pasta temporária>
   # ler poder_li de fronteira.constante, T = 42
   ```

2. **Compilação do texto em LaTeX** com as figuras e tabelas geradas. Não há fonte `.tex` em `contexto/` e
   `latexmk`, `pdflatex`, `xelatex` e `tectonic` não estão instalados.

Também sem conferência: as figuras não foram comparadas visualmente com as impressas (o contexto é uma
exportação sem imagens), e o caminho `--so-emv` da soma do tempo de execução retomada não tem teste
(`rodada_02/construtor.json`).

**Onde rodar** (`rodada_05/revisor.json`): as pastas de saída são relativas à pasta de onde o comando é
chamado. A execução de 24/12 partiu da pasta acima do repositório e gravou lá; a sessão principal copiou as 34
saídas, sem alterá-las, para `resultados/`, `figuras/` e `tabelas/` do repositório
(`fluxo/parte3/APROVACAO.md`). Rode a partir da raiz do repositório ou passe `--resultados`, `--figuras` e
`--tabelas`.

## 6. Mapa Figura/Tabela → código

Fonte: `docs/mapa_figuras.md` (lá estão também a função e as entradas de cada item, e os 16 números do texto
corrido, A3-016 a A3-031).

| Item | Linha | Comando | Saída |
|---|---|---|---|
| Figura 3.1 | ctx:4296 | `parte3 fluxogramas` | `figuras/fig_3_1_procedimento.pdf` |
| Figura 3.2 | ctx:4366 | `parte3 figuras` | `figuras/fig_3_poder_mde.pdf` |
| Figura 3.3 | ctx:4568 | `parte3 figuras` | `figuras/fig_3_variancia.pdf` |
| Figura 3.4 | ctx:4616 | `parte3 figuras` | `figuras/fig_3_fronteira.pdf` |
| Figura 3.5 | ctx:4694 | `parte3 fluxogramas` | `figuras/fig_3_5_algoritmo.pdf` |
| Figura 3.6 | ctx:4822 | `parte3 figuras` | `figuras/fig_3_grafo_conhecido.pdf` |
| Figura 3.7 | ctx:4868 | `parte3 figuras` | `figuras/fig_3_grafo_candidato.pdf` |
| Figura 3.8 | ctx:4926 | `parte3 figuras` (depende de `restricoes`) | `figuras/fig_3_restricoes.pdf` |
| Figura 3.9 | ctx:4976 | `parte3 figuras` (depende de `simulacao`) | `figuras/fig_3_simulacao.pdf` |
| Tabela 3.2 | ctx:4596 | `parte3 figuras` | `tabelas/tab_3_fronteira.tex` |
| Tabela 3.3 | ctx:4794 | `parte3 tabela-grafo` | `tabelas/tab_3_3_erros_padrao_grafo.tex` |
| Tabela 3.4 | ctx:4894 | `parte3 figuras` (depende de `restricoes`) | `tabelas/tab_3_restricoes_fronteira.tex` |
| Tabela 3.5 | ctx:4900 | `parte3 figuras` (depende de `restricoes`) | `tabelas/tab_3_restricoes_cenarios.tex` |
| Tabela 3.6 | ctx:4934 | `parte3 figuras` (depende de `simulacao`) | `tabelas/tab_3_simulacao.tex`, `resultados/parte3_previsto.json` |

**Artefato sem cálculo:** Tabela 3.1 (ctx:4298), lista das entradas do dimensionamento; só texto
(`fluxo/parte3/inventario.json`, A3-010).

## 7. Lacunas em aberto e melhorias no backlog

Fonte: `rodada_05/CONSENSO.md`, seção "Lacunas para a autora responder", e os pareceres da rodada 05.

1. **Origem dos números do texto nos cenários de hiperparâmetros estimados (L3-V-002, L3-M-011, L3-C-003).** Em
   que ambiente e com que versão dos programas foram gerados? A autora prefere refazer a execução no ambiente
   original (Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1) ou atualizar a Tabela 3.5, a Figura 3.8 e as linhas
   ctx:4928 e ctx:4982 com os números de 24/12/2026? **É a que decide o fechamento.**
2. **0,824 contra 0,823 (L3-M-012, L3-C-004; ctx:4928).** É arredondamento duplo de 0,82345? Se for, a frase
   deve dizer 0,823.
3. **Frações sorteadas (L3-V-003; ctx:4474).** "Entre 0,1% e 0,5%" refere-se à média (0,28%, confere) ou aos
   extremos (máximo 0,64%, não confere)?
4. **Ferramenta de referência (L3-V-001).** A autora confirma a leitura da sessão principal (tolerância de 1e-8
   na conferência, referência em `kb/` mantida)? Ver a ressalva da Seção 1.
5. **Diagnósticos da máxima verossimilhança (L3-M-008, L3-C-002; ctx:4982).** A execução completa confirma a
   variante das réplicas sem efeito para as frações, as taxas condicionais e as médias de φ; as outras duas
   variantes não coincidem. Falta a origem da faixa de convergência de 98,6% a 99,5%.
6. **Figuras 3.1 e 3.5 (L3-M-010, L3-C-001).** Há os arquivos originais para comparar, ou a autora aprova as
   figuras geradas em `figuras/fig_3_1_procedimento.pdf` e `figuras/fig_3_5_algoritmo.pdf`? O validador notou
   que, na Figura 3.5, o acento sobre "Poder" na caixa d) encosta na linha de cima
   (`rodada_01/validador.json`).
7. **Numeração (L3-M-003; ctx:4792).** Confirma que "pular" significa só não resolver a numeração da expressão
   que o texto chama de "equação (3.4)", sem retirar cálculo?
8. **Redação (L3-M-004; ctx:4474).** "do efeito τ não ser constante" deveria ser "ser constante"? Não altera o
   código.

**Observações dos agentes, sem pendência**

- A especificação (Seção 8 e D5) ainda dá L3-M-005 como aberta, embora a autora tenha confirmado κ = 4/9
  (`rodada_04/matematico.json`).
- O item `contraste_e_media` das conferências cita ctx:5806, mas a frase "determinante vale −1" está em
  ctx:5794 (`rodada_04/validador.json`).
- `dados/reais/LEIAME.md` está versionado, liberado de propósito pelo `.gitignore`; o conteúdo não foi
  conferido, porque a leitura da pasta é proibida (`rodada_04/validador.json`).
- Com `--so-emv` repetido, a duração acumulada do manifesto soma também tentativas anteriores substituídas
  (`rodada_04/revisor.json`; escolha E3-G-18).

**Backlog:** `fluxo/parte3/BACKLOG.md` não foi criado; nenhuma melhoria foi recusada ou contestada em nenhuma
rodada (`rodada_05/revisor.json`).
