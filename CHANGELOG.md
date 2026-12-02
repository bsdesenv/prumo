# Changelog

Uma seção por versão, e cada versão é uma tag. O `atualizar.py` grava a versão no projeto
(`spec/_fontes/kit.json`) quando todas as cópias diretas ficam em dia, e o `aviso-kit.py` avisa o
usuário, na abertura da sessão, quando sai tag mais nova.

## v1.0.0 (01/12/2026)

- **O prumo.** Instala no projeto as regras da casa (a pasta `spec/`), um processo do tamanho de cada
  tarefa, subagentes por degrau e travas que barram o erro antes do commit, para o Claude Code e o
  OpenCode: `npx @bsdesenv/prumo instalar`. A atualização (`npx @bsdesenv/prumo atualizar`) traz só o que mudou e pergunta
  antes de trocar o que o projeto editou.
- **O que vale em cada runtime está numa tabela** (`docs/DOCUMENTACAO.md`, seção 17.1), conferida
  contra o código, linha a linha.
