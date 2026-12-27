# contexto/

A entrada do fluxo. Coloque aqui a versão atual da dissertação, em `.md`, `.txt` ou `.tex`. Pode haver mais de
um arquivo (por exemplo, um por capítulo). É a partir deste texto que os agentes inferem quais programas
existiram e o que cada um calcula.

- Para trocar o texto por uma versão mais nova: substitua o arquivo e rode `python ferramentas/preparar.py`
  (ou passe `--contexto caminho/do/arquivo.md`, que copia o arquivo para cá).
- Se a numeração dos capítulos mudar, ajuste `kb/partes.json`.
- Os agentes leem esta pasta e nunca a alteram. O conteúdo está no `.gitignore`: o texto não entra no
  repositório de código.

Código antigo não vai aqui: vai em `legado/<parte>/`, e é opcional.
