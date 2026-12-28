---
trigger: always_on
description: Padrão Delbor de skills Multi-IA em 8 setores, convivência de skills visuais/motion/QA e compatibilidade Windows.
---

# Padrão Delbor de Skills por Setores e Compatibilidade Windows

## 1. Distribuição Padrão
- **No repositório (`.agents/skills/` + `skills-lock.json`)**: `frontend-design`, `algorithmic-art`, `canvas-design`, `theme-factory`, `web-artifacts-builder`, `skill-creator`, `antiwebslop` e `google-maps-scraper` (sem `file-search`).
- **Escopo Global Organizado em 8 Setores (`~/.gemini/setores/`)**:
  - Registrado no Antigravity via `~/.gemini/config/skills.json` e espelhado via Junctions em `~/.agents/skills/`, `~/.gemini/skills/`, `~/.gemini/config/skills/` e `~/.claude/skills/`.
  - **Grafo Global de Configurações**: antes de procurar regras ou skills manualmente, consulte `graphify query "<assunto>"` em `C:\Users\Gallo\.gemini\setores` (ou abra `~/.gemini/CATALOGO_SETORES.md`).
  - Setores ativos:
    - `01-governanca-delbor` (`niche-discovery` + Sprints 10%, Git Auto-Sync, Onboarding, Multi-IA)
    - `02-engenharia-superpowers` (Pacote **Superpowers v7.0.2** completo — 13 skills globais)
    - `03-frontend-ui-design` (`impeccable`, `design-taste-frontend` v2.5.1, `anti-ui-slop`, `thinkui-anti-slop`, `thinkui`, `frontend-design`, `gemini-frontend-design`, `antiwebslop`, `web-design-guidelines`, `ui-component-libraries`, `pick-ui-library`, `figma-context` MCP, `pocket-design` MCP, Temas, Protótipos & Arte)
    - `04-motion-animacoes-acabamento` (13 skills web de motion e UI engineering do **Emil Kowalski**: `emil-design-eng`, `apple-design`, `animate`, `choreograph`, `gestures`, `ask-sonner`, etc.)
    - `05-react-nextjs-mobile` (4 skills Vercel + 3 Emil Mobile/Native/Swift: `animate-expo`, `mobile-native`, `write-swift`)
    - `06-seguranca-cloud-deploy` (`security-audit`, Vercel Deploy/Optimize/CLI)
    - `07-qa-browser-testes` (`playwright-cli` + MCP `@playwright/mcp`, `agent-browser`, `break-ui`)
    - `08-automacao-ia-conhecimento` (`graphify`, `agy-fast` MCP, `google-maps-scraper`, `skill-creator`, `writing-skills`, `diagnosing-superpowers`)

## 2. Coexistência e Escolha da Skill (Setores 03, 04 e 07)
- Ao acionar uma skill, cite o nome explicitamente quando houver opções próximas:
  - **Design a partir de Figma**: `figma-context` (`figma` MCP) + `ui-component-libraries`.
  - **UI / Web / Refinamento**: combine `impeccable` (comandos `polish`, `critique`, `audit`, `typeset`), `design-taste-frontend` (`v2.5.1`) ou `frontend-design` + `gemini-frontend-design` + `antiwebslop`.
  - **Motion & Acabamento**: `emil-design-eng`, `animate`, `choreograph`, `gestures`, `animation-performance` e `review-animations`.
  - **QA & Navegador Real**: `playwright-cli` (eficiência de tokens via CLI), `playwright` MCP, `agent-browser` e stress-test `break-ui`.
  - **Artifacts React complexos**: `web-artifacts-builder` **apenas** para aplicações multi-tela com estado, React 18, Tailwind 3.4.1 e shadcn/ui; não usar para HTML simples de arquivo único.
  - **Criação e validação de skills**: `skill-creator` (Setor 08).

## 3. Compatibilidade no Windows (Ambiente Delbor)
- **`web-artifacts-builder`**: os scripts `scripts/init-artifact.sh` e `scripts/bundle-artifact.sh` exigem `pnpm` (instalado globalmente) e Bash. No Windows, execute via **Git Bash**:
  ```powershell
  & "C:\Program Files\Git\bin\bash.exe" <caminho-da-skill>/scripts/init-artifact.sh <nome-do-projeto>
  ```
  Não use `C:\Windows\System32\bash.exe` (launcher WSL).
- **`skill-creator`**: `scripts/quick_validate.py`, `scripts/package_skill.py`, `scripts/generate_report.py`, `scripts/aggregate_benchmark.py` e `eval-viewer/generate_review.py` rodam nativamente com Python + `pyyaml`. Os scripts `scripts/run_eval.py` e `scripts/run_loop.py` dependem do CLI `claude` (`claude -p`) e de `select` POSIX em pipes (não suportado nativamente no Windows).
- **`skills-lock.json` e `npx skills`**: no PowerShell, invoque via `cmd /c "npx --yes skills ..."` e salve arquivos JSON em UTF-8 **sem BOM**.
