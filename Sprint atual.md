# Sprint Atual: GFZ (`gfzz`) — Fase 1 PoC (CV + Scout Tático UEFA Pro + Obsidian + GitHub)

- **Projeto**: `gfzz` (GFZ — Análise Tática de Futebol com IA)
- **Repositório**: `https://github.com/Gallo41/gfzz.git`
- **Data de Início**: 28/12/2026 às 20:15
- **Data de Conclusão**: 28/12/2026 (Sprint 1 + Sprint 2)
- **Status**: Concluído (100% Sprint 1 & Sprint 2)
- **Roteador IA**: OmniRoute (`http://localhost:20128/v1`)
- **Base de Conhecimento**: Graphify & Obsidian (`docs/obsidian/` + Central do Operador)

---

## Objetivo da Sprint
Construir o protótipo offline em Python (Fase 1 PoC) para processar clipes `.mp4` com `RF-DETR-nano` (Apache 2.0, FP16 + fallback CPU) + `ByteTrack`, separação de times em CIE LAB + K-Means (`k=2`, com guarda para camisas verdes), gancho modular de leitura de camisa (*fail-closed*), detecção de toques na bola por distância euclidiana, exportação `tm-football-1.1` + SQLite (`palmeiras_scout.db`) e Analista Tático UEFA Pro anti-alucinação, deixando o vault do Obsidian e o repositório prontos para colaboração.

---

## Checklist de Progresso Obrigatório (Regra dos 10%)

- [x] **10%** - Onboarding Delbor, Git blindado (`.gitignore`), `CONTEXT.md`, Design Spec e Plano TDD
- [x] **20%** - Configuração do Obsidian (Vault colaborativo no repo + Ficha/Pesquisa/Bíblia v1 no Operador)
- [x] **30%** - Ambiente `.venv` CUDA (RTX 3050) + contrato `tm-football-1.1` (`schema.py`) via TDD
- [x] **40%** - Separação de times CIE LAB + K-Means (`team_classifier.py`) via TDD
- [x] **50%** - Gancho modular de leitura de camisa (`jersey_reader.py`) via TDD
- [x] **60%** - Detecção de toques na bola por distância euclidiana (`touch_detector.py`) via TDD
- [x] **70%** - Exportador JSON `tm-football-1.1` + ingestão SQLite `palmeiras_scout.db` (`exporter.py`, `db.py`) via TDD
- [x] **80%** - Detector `RF-DETR-nano` (FP16 + `frame_stride`) + `ByteTrack` (`detector.py`) via TDD
- [x] **90%** - Analista Tático e de Scout Sênior UEFA Pro (`analyst.py`) via TDD
- [x] **100%** - Pipeline CLI E2E, benchmark real RTX 3050 (`frame_stride=1` vs `3`), Graphify + ObsidianGraph e sync Git/GitHub

---

## Diário de Bordo & Checkpoints Salvos (10% em 10%)

| % Concluído | Data / Hora | Descrição do Progresso / Entrega Parcial | Arquivos Modificados |
| :---: | :---: | :--- | :--- |
| **10%** | 28/12/2026 20:19 | Onboarding Delbor, `git init -b main`, remote `Gallo41/gfzz.git`, `.gitignore` blindado para pesos/vídeos/Obsidian colaborativo, `CONTEXT.md`, Spec e Plano TDD | `.gitignore`, `CONTEXT.md`, `docs/superpowers/`, `Sprint atual.md` |
| **20%** | 28/12/2026 20:20 | Vault colaborativo Obsidian no repo (`.obsidian/` + `docs/obsidian/`), Ficha Técnica, Pesquisa e Bíblia v1 na Central do Operador | `.obsidian/`, `docs/obsidian/`, `Operador/Projetos/gfzz/`, `Operador/Biblias/gfzz/` |
| **30%** | 28/12/2026 20:32 | `.venv` Python 3.13 com PyTorch `2.14.1+cu126` (RTX 3050 CUDA), `rfdetr 1.14.2`, `supervision 0.34.3`, `trackers 2.7.1`, e contrato Pydantic v2 `tm-football-1.1` (`schema.py`) | `pyproject.toml`, `requirements.txt`, `src/gfz_scout/schema.py`, `tests/test_schema.py` |
| **40%** | 28/12/2026 20:33 | Separação de times em CIE LAB assinado (`a* = a - 128`) com guarda de camisa verde (Palmeiras) + `KMeans(k=2)` e isolamento de goleiro/árbitro | `src/gfz_scout/team_classifier.py`, `tests/test_team_classifier.py` |
| **50%** | 28/12/2026 20:33 | Gancho modular OCR *fail-closed* (`player_jersey: null`, `qa.flag = "identity_uncertain"`) com cache/votação temporal por `tracker_id` | `src/gfz_scout/jersey_reader.py`, `tests/test_jersey_reader.py` |
| **60%** | 28/12/2026 20:33 | Detecção de toques na bola por distância euclidiana bola-pés com limiar dinâmico proporcional à altura da bbox e debounce por `N` frames | `src/gfz_scout/touch_detector.py`, `tests/test_touch_detector.py` |
| **70%** | 28/12/2026 20:33 | Exportador JSON `tm-football-1.1` e ingestão idempotente no SQLite local (`palmeiras_scout.db`) com consultas acumuladas e fila de revisão humana | `src/gfz_scout/exporter.py`, `src/gfz_scout/db.py`, `tests/test_exporter_and_db.py` |
| **80%** | 28/12/2026 20:35 | Wrapper `RF-DETR-nano` (Apache 2.0, `resolution=512`, CUDA FP16 + fallback CPU OOM) + `ByteTrackTracker` + `frame_stride` + interpolação curta de bola | `src/gfz_scout/detector.py`, `tests/test_detector_tracking.py` |
| **90%** | 28/12/2026 20:33 | Analista Tático UEFA Pro determinístico + cliente opcional OmniRoute (`localhost:20128/v1`) + validador anti-alucinação (`validate_report_against_json`) | `src/gfz_scout/analyst.py`, `tests/test_analyst.py` |
| **100%** | 28/12/2026 20:39 | Pipeline CLI E2E (`20/20` testes verdes), benchmark real RTX 3050 (`24.92` -> `57.87 FPS`, `160.11 MiB` VRAM), exemplos `tm-football-1.1` + relatório UEFA Pro, Graphify AST/HTML/Wiki/ObsidianGraph e sync Git local (`main`) pronto para push | `src/gfz_scout/pipeline.py`, `scripts/generate_demo_clip.py`, `examples/`, `README.md`, `graphify-out/`, `Sprint atual.md` |
| **S2-100%** | 28/12/2026 21:23 | **GFZ Scout Studio (Web UI + H.264 real):** `visualizer.py` (`libx264 yuv420p`), fix crítico de mapeamento COCO-80/91 do `rfdetr 1.14.2`, `db.py` (`update_event_qa`), `web.py` (FastAPI), frontend React/Vite/Tailwind/shadcn (`frontend/`) e clipe real `08fd33_0.mp4` processado na RTX 3050 (`39` rastreados, bola em `118/200` frames, `179.98 MiB` VRAM, 1 toque real em `5.36s`), `23/23` testes verdes | `src/gfz_scout/visualizer.py`, `src/gfz_scout/web.py`, `src/gfz_scout/detector.py`, `src/gfz_scout/db.py`, `frontend/`, `scripts/fetch_sample_match.py`, `scripts/start-studio.ps1` |

---
*Gerado e sincronizado com a Central do Operador (`C:\Projetos Soft\Operador\Projetos\gfzz\Sprint atual.md`).*
