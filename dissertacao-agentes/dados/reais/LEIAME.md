# dados/reais/

Coloque aqui os arquivos dos dois experimentos. Esta pasta:

- está no `.gitignore` (só este LEIAME é versionado);
- está bloqueada para leitura pelos agentes (`Read(/dados/reais/**)` em `.claude/settings.json`).

Para que os agentes conheçam o formato sem ver nenhum valor, rode
`python ferramentas/esquema_dados.py`, confira `fluxo/esquema_dados_reais.md` e escreva nele o significado de
cada coluna. As regras de sigilo estão em `kb/40_dados_reais.md`.
