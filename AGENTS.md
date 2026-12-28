# Regras do Agente — Padrão Delbor

> **Fontes Globais de Verdade:**
> - **Grafo Global de Regras e Skills**: `C:\Users\Gallo\.gemini\setores\` (Consulte via `Push-Location "C:\Users\Gallo\.gemini\setores"; graphify query "<assunto>"; Pop-Location`).
> - **Catálogo Mestre**: `C:\Users\Gallo\.gemini\CATALOGO_SETORES.md`.
> - **Central de Projetos Delbor**: `C:\Projetos Soft\Operador\Projetos\` e repositórios em `C:\Projetos Soft\`.
> - **Documentos do Projeto**: [`INSTRUCTIONS.md`](INSTRUCTIONS.md), [`Sprint atual.md`](Sprint%20atual.md) e [`.agents/rules/skills-delbor.md`](.agents/rules/skills-delbor.md).

## 1. Conhecimento de Outros Projetos & Reuso
- Quando precisar consultar código, esquemas de banco (`.sql`), regras de negócio ou componentes existentes em outros projetos da Delbor (ex: `B2B`, `Painel`, `LGG`, `ATM`):
  1. Consulte a documentação e ficha técnica na Central do Operador: `C:\Projetos Soft\Operador\Projetos\<Projeto>\`.
  2. Ou use o graphify do projeto de referência: `Push-Location "C:\Projetos Soft\<Projeto>"; graphify query "<duvida>"; Pop-Location`.
  3. Ou inspecione diretamente o código-fonte em `C:\Projetos Soft\<Projeto>\`.

## 2. Git & GitHub Auto-Sync (Obrigatório)
- Automated push is enforced via `.githooks/post-commit` (`core.hooksPath .githooks`).
- Whenever completing a task, fix, refactor or a 10% checkpoint in `Sprint atual.md`, you MUST automatically commit and push the changes:
  `powershell -ExecutionPolicy Bypass -File ./scripts/git-auto-sync.ps1 -Message "<checkpoint or task summary>"`
  or
  `git add -A && git commit -m "<message>" && git push origin <branch>`
- Never stage or commit prohibited files: Firebird `.gdb`/`.fdb` files, compiled `.exe`/`.dll`/`.dcu` binaries, `tests/tmp/` files, or local credentials (`.env`, `Configura.ini`).

## 3. Regra Mandatória de Sprint e Checkpoint (10% em 10%)
- Mantenha `Sprint atual.md` sincronizado com `C:\Projetos Soft\Operador\Projetos\<Projeto>\Sprint atual.md` a cada 10% de avanço.
- Realize o commit do checkpoint imediatamente ao atingir cada 10%.
- O artefato `task.md` do Antigravity/Cursor deve estar espelhado com os mesmos 10 marcos.

## 4. graphify (Economia de Tokens e Contexto Multi-IA)
This project has a knowledge graph at `graphify-out/` with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- When `graphify-out/graph.json` exists, run `graphify query "<question>"` before your first grep, search or source-file read for a codebase question.
- Dirty graphify-out/ files are expected after hooks or incremental updates.
- If `graphify-out/wiki/index.md` exists, use it for broad navigation instead of raw source browsing.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).