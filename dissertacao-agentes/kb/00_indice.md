# Base de conhecimento da dissertação — índice

A entrada do fluxo é o arquivo de contexto: a versão atual da dissertação, em `contexto/`. A partir dele os
agentes inferem quais programas existiram e constroem o repositório. Esta pasta (`kb/`) guarda o que ajuda a
ler o contexto e o que não está nele: regras do projeto, requisitos da autora, formatos e informações de fora
do texto. Nenhum agente consulta a internet nem usa conhecimento de fora para decidir o que a dissertação
afirma.

## Ordem de precedência das fontes

1. `contexto/` — o texto da dissertação (`.md`, `.txt` ou `.tex`). É a autoridade sobre a matemática, a
   notação, os valores dos exemplos e os números relatados. Se a base disser uma coisa e o texto outra, vale o
   texto, e a divergência é registrada como lacuna.
2. `legado/` — código antigo, quando existir. É opcional. Onde existe, é a autoridade sobre como cada número
   foi calculado (sementes, ordem dos sorteios, detalhes que o texto não dá).
3. `kb/*.md` — esta base. Serve para localizar e entender; não substitui as duas fontes acima.
4. `fluxo/` — o que os próprios agentes produziram. Nunca é fonte sobre a dissertação.

## Marcas de origem usadas na base

- `[X]` conferido no texto de contexto de 21/12/2026, com a seção indicada. Se o texto mudar, reconfirmar.
- `[C]` conferido no código de `legado/` incluído neste repositório.
- `[T]` vem de conversas ou de versões anteriores do texto e não foi conferido no contexto atual: confirmar
  antes de usar, citando arquivo e linha.
- `[D]` decisão ou requisito declarado pela autora. Vale como regra do projeto.
- `[?]` não se sabe. Está em `90_lacunas.md`.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `01_visao_geral.md` | Estrutura do texto atual, o que está fora do escopo, regras do texto que afetam o código |
| `02_notacao.md` | Símbolos, termos obrigatórios e conflitos de notação conhecidos |
| `10_parte1_espaco_de_estados.md` | Capítulo 1: onde está cada coisa, o que o estudo de simulação fixa, o que ele não fixa |
| `20_parte2_interferencia.md` | Capítulo 2 e Apêndice A: idem, mais o que se sabe do pacote de código antigo |
| `30_parte3_dimensionamento.md` | Capítulo 3 e Apêndice B: idem, com o mapa completo código antigo → figura/tabela |
| `40_dados_reais.md` | Aplicação a dados reais: o que se sabe, regras de sigilo, o que falta |
| `50_requisitos_repositorio.md` | Requisitos da autora, arquitetura-alvo, padrões de engenharia, regra de inferência |
| `60_contratos.md` | Formato exato dos arquivos que os agentes trocam, com exemplos válidos e inválidos |
| `90_lacunas.md` | O que não se sabe |
| `partes.json` | Quais capítulos e apêndices do texto pertencem a cada parte do fluxo |
| `valores_referencia_parte3.json` | Valores determinísticos calculados pelo código antigo da Parte 3 |

## Como buscar

```bash
python ferramentas/kb_buscar.py "quatro geradores independentes semente" --fonte tese   # só o texto
python ferramentas/kb_buscar.py "forma de Joseph covariância" --fonte legado            # só o código antigo
python ferramentas/kb_buscar.py "requisitos manifesto de execução" --fonte kb           # só esta base
```

A busca devolve o trecho com `arquivo:linha_inicial-linha_final`. Um trecho só é devolvido se contiver a maior
parte dos termos da consulta. Quando a resposta é "nenhum trecho encontrado", a informação não existe na base:
o agente registra isso (lacuna, ou escolha de implementação que o texto não determina) e não completa por
dedução.

O inventário determinístico do contexto (`fluxo/inventario_contexto.json`) lista, com linha, todas as seções,
figuras, tabelas, equações numeradas e as "pistas de implementação" (linhas que falam de sementes, réplicas,
bibliotecas, otimizador, tempo de execução).
