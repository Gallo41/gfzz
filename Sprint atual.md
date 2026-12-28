# Sprint Atual: GFZ (`gfzz`) — Fase 1 PoC (CV + Scout Tático UEFA Pro + Obsidian + GitHub)

- **Projeto**: `gfzz` (GFZ — Análise Tática de Futebol com IA)
- **Repositório**: `https://github.com/Gallo41/gfzz.git`
- **Data de Início**: 28/12/2026 às 20:15
- **Data de Conclusão**: Em andamento
- **Status**: Em andamento (20%)
- **Roteador IA**: OmniRoute (`http://localhost:20128/v1`)
- **Base de Conhecimento**: Graphify & Obsidian (`docs/obsidian/` + Central do Operador)

---

## Objetivo da Sprint
Construir o protótipo offline em Python (Fase 1 PoC) para processar clipes `.mp4` com `RF-DETR-nano` (Apache 2.0, FP16 + fallback CPU) + `ByteTrack`, separação de times em CIE LAB + K-Means (`k=2`, com guarda para camisas verdes), gancho modular de leitura de camisa (*fail-closed*), detecção de toques na bola por distância euclidiana, exportação `tm-football-1.1` + SQLite (`palmeiras_scout.db`) e Analista Tático UEFA Pro anti-alucinação, deixando o vault do Obsidian e o repositório prontos para colaboração.

---

## Checklist de Progresso Obrigatório (Regra dos 10%)

- [x] **10%** - Onboarding Delbor, Git blindado (`.gitignore`), `CONTEXT.md`, Design Spec e Plano TDD
- [x] **20%** - Configuração do Obsidian (Vault colaborativo no repo + Ficha/Pesquisa/Bíblia v1 no Operador)
- [ ] **30%** - Ambiente `.venv` CUDA (RTX 3050) + contrato `tm-football-1.1` (`schema.py`) via TDD
- [ ] **40%** - Separação de times CIE LAB + K-Means (`team_classifier.py`) via TDD
- [ ] **50%** - Gancho modular de leitura de camisa (`jersey_reader.py`) via TDD
- [ ] **60%** - Detecção de toques na bola por distância euclidiana (`touch_detector.py`) via TDD
- [ ] **70%** - Exportador JSON `tm-football-1.1` + ingestão SQLite `palmeiras_scout.db` (`exporter.py`, `db.py`) via TDD
- [ ] **80%** - Detector `RF-DETR-nano` (FP16 + `frame_stride`) + `ByteTrack` (`detector.py`) via TDD
- [ ] **90%** - Analista Tático e de Scout Sênior UEFA Pro (`analyst.py`) via TDD
- [ ] **100%** - Pipeline CLI E2E, benchmark real RTX 3050 (`frame_stride=1` vs `3`), Graphify + ObsidianGraph e sync Git/GitHub

---

## Diário de Bordo & Checkpoints Salvos (10% em 10%)

| % Concluído | Data / Hora | Descrição do Progresso / Entrega Parcial | Arquivos Modificados |
| :---: | :---: | :--- | :--- |
| **10%** | 28/12/2026 20:19 | Onboarding Delbor, `git init -b main`, remote `Gallo41/gfzz.git`, `.gitignore` blindado para pesos/vídeos/Obsidian colaborativo, `CONTEXT.md`, Spec e Plano TDD | `.gitignore`, `CONTEXT.md`, `docs/superpowers/`, `Sprint atual.md` |
| **20%** | 28/12/2026 20:20 | Vault colaborativo Obsidian no repo (`.obsidian/` + `docs/obsidian/`), Ficha Técnica, Pesquisa e Bíblia v1 na Central do Operador | `.obsidian/`, `docs/obsidian/`, `Operador/Projetos/gfzz/`, `Operador/Biblias/gfzz/` |

---
*Gerado e sincronizado com a Central do Operador (`C:\Projetos Soft\Operador\Projetos\gfzz\Sprint atual.md`).*
