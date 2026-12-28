# Diretrizes de Desenvolvimento — Padrão Delbor

## 1. Conexão de IA & Contexto Compartilhado
- **Gateway Local**: OmniRoute em `http://localhost:20128/v1`
- **Ferramentas Ativas**: Antigravity, Claudinho, OpenCode e Obsidian.

## 2. Repositório e Sincronização Automática com GitHub
- **Hook Git Ativo**: `.githooks/post-commit` configurado via `core.hooksPath .githooks` — qualquer commit executa push imediato.
- **Automação**: Script de auto-sync disponível em `scripts/git-auto-sync.ps1` (ou `scripts/git-auto-sync.bat`).
- **Regra**: Cada checkpoint de sprint (10% a 100%) ou término de tarefa deve ser commitado e enviado automaticamente ao GitHub.

## 3. Regra Mandatória de Sprint e Checkpoint (10% em 10%)
- Mantenha `Sprint atual.md` na raiz sincronizado com `C:\Projetos Soft\Operador\Projetos\<Projeto>\Sprint atual.md` a cada 10% de avanço.
- Realize o commit do checkpoint imediatamente.

## 4. Economia de Tokens com Graphify e Obsidian
- Consulte `graphify query "<termo>"` antes de ler arquivos inteiros.
- Ao finalizar alterações de código, execute `graphify update .`.

## 5. Skills Padrão Multi-IA e Compatibilidade Windows
- Skills do projeto em `.agents/skills/` (`skills-lock.json`): `frontend-design`, `algorithmic-art`, `canvas-design`, `theme-factory`, `web-artifacts-builder`, `skill-creator`, `antiwebslop` e `google-maps-scraper` (sem `file-search`).
- Pacote **Superpowers (`v7.0.2`)** mantido no escopo global (`~/.agents/skills/`, `~/.gemini/skills/`, `~/.gemini/config/skills/`, `~/.claude/skills/`).
- Regras de uso e execução no Windows (`pnpm` + Git Bash para `web-artifacts-builder`; Python para validação/empacotamento do `skill-creator`): veja [`.agents/rules/skills-delbor.md`](.agents/rules/skills-delbor.md).
