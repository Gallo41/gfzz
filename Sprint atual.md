# Sprint Atual: GFZ (`gfzz`) — Sprint 3: Precisão de Toques CV + Human-in-the-Loop ("Ensinar o Sistema")

- **Projeto**: `gfzz` (GFZ — Análise Tática de Futebol com IA)
- **Repositório**: `https://github.com/Gallo41/gfzz.git`
- **Data de Início (Sprint 3)**: 29/12/2026 às 19:05
- **Status**: Concluído (100% Sprint 3 — `34/34` testes verdes + UI Ensinar o Sistema + Studio ativo)
- **Roteador IA**: OmniRoute (`http://localhost:20128/v1`)
- **Base de Conhecimento**: Graphify & Obsidian (`docs/obsidian/` + Central do Operador)

---

## Objetivo Prioritário da Sprint Atual (Sprint 3)
Resolver a subcontagem de toques em vídeos reais de transmissão (`1080p`) combinando duas frentes integradas:
1. **Motor CV de Alta Precisão (`detector.py` + `touch_detector.py`)**: filtro cinemático anti-salto na bola (eliminando falsos positivos de 800–1100px na lateral), interpolação de jogadores em frames de stride, zona elíptica realista pé-bola para condução/passe lateral, tolerância a 1–2 frames de oclusão pela chuteira e detecção cinemática de passes/toques rápidos de 1–2 frames.
2. **Modo "Ensinar o Sistema" / Human-in-the-Loop (`db.py`, `training_feedback.py`, `analyst.py`, `web.py`, `frontend/`)**: permitir marcar toques perdidos direto no frame/vídeo (atalho `T` ou clique espacial no vídeo), remover falsos positivos, re-encadear passes automaticamente no JSON `tm-football-1.1` + SQLite, gravar dataset local de gabarito (`training_feedback.jsonl`) para calibração contínua do CV e injetar exemplos revisados (*few-shot*) no Analista IA via OmniRoute.

### Arquivos Alvo
- `src/gfz_scout/detector.py`
- `src/gfz_scout/touch_detector.py`
- `src/gfz_scout/pipeline.py`
- `src/gfz_scout/db.py`
- `src/gfz_scout/training_feedback.py`
- `src/gfz_scout/analyst.py`
- `src/gfz_scout/web.py`
- `scripts/fetch_sample_match.py`
- `frontend/src/types.ts`, `frontend/src/App.tsx`
- `tests/test_detector_tracking.py`, `tests/test_touch_detector.py`, `tests/test_visualizer_and_web.py`, `tests/test_analyst.py`

---

## Checklist de Progresso Obrigatório — Sprint 3 (Regra dos 10%)

- [x] **10%** - Priorização da Sprint 3 no `Sprint atual.md`, sincronismo com Operador e espelhamento no `task.md`
- [x] **20%** - Filtro cinemático de bola (anti-spike) e interpolação de jogadores em `detector.py` via TDD
- [x] **30%** - Zona elíptica pé-bola, tolerância a oclusão curta e detecção cinemática de passe rápido em `touch_detector.py` via TDD
- [x] **40%** - Calibração dos limiares do pipeline (`pipeline.py`, `web.py`, `fetch_sample_match.py`) validada no clipe real 1080p
- [x] **50%** - Persistência SQLite de adição/remoção de eventos + re-encadeamento de passes e dataset `training_feedback.jsonl` via TDD
- [x] **60%** - Aprendizado *few-shot* com exemplos humanos revisados no Analista Tático LLM (`analyst.py`) via TDD
- [x] **70%** - Endpoints FastAPI (`POST/DELETE` eventos + `GET /api/training/summary` e export `.jsonl`) em `web.py` via TDD
- [x] **80%** - UI "Ensinar o Sistema" no GFZ Scout Studio (`+ Marcar Toque Aqui` / clique no vídeo / atalho `T`, excluir falso positivo e memória de treino)
- [x] **90%** - Reprocessamento GPU RTX 3050 do vídeo real H.264 anotado com múltiplos toques + `pnpm build` do frontend
- [x] **100%** - Verificação E2E (`pytest` + `pnpm build`), `graphify update .`, sync Operador, `git-auto-sync.ps1` e servidor ativo na porta 8000

---

## Diário de Bordo & Checkpoints Salvos (10% em 10%)

| % Concluído | Data / Hora | Descrição do Progresso / Entrega Parcial | Arquivos Modificados |
| :---: | :---: | :--- | :--- |
| **S1-100%** | 28/12/2026 20:39 | Fase 1 PoC completa (`RF-DETR-nano` FP16, `ByteTrack`, CIE LAB K-Means, `tm-football-1.1`, SQLite, UEFA Pro, `20/20` testes) | `src/gfz_scout/*`, `tests/*`, `Sprint atual.md` |
| **S2-100%** | 28/12/2026 21:23 | GFZ Scout Studio Web UI + vídeo H.264 anotado + QA inline (`23/23` testes) | `visualizer.py`, `web.py`, `frontend/` |
| **S3-10%** | 29/12/2026 19:08 | Diagnóstico frame a frame dos 200 quadros do clipe real e abertura prioritária da Sprint 3 (CV + Human-in-the-Loop) sincronizada com Operador | `Sprint atual.md`, `Operador/Projetos/gfzz/Sprint atual.md` |
| **S3-20%** | 29/12/2026 19:21 | Filtro cinemático de bola (`_select_ball` + `_filter_ball_spikes`) e interpolação de bboxes de jogadores em frames de stride (`4/4` testes) | `src/gfz_scout/detector.py`, `tests/test_detector_tracking.py` |
| **S3-30%** | 29/12/2026 20:45 | Zona de passada dos pés, tolerância a oclusão curta pela chuteira, `relink_events` e confirmação cinemática de passes/recepções de 1-2 frames (`7/7` testes) | `src/gfz_scout/touch_detector.py`, `tests/test_touch_detector.py` |
| **S3-40%** | 29/12/2026 20:53 | Calibração `ball_confidence_threshold=0.13` validada no clipe real 1080p (`118 -> 143/200` frames com bola, múltiplos toques reais em `stride=1` e `stride=2`) | `src/gfz_scout/pipeline.py`, `scripts/fetch_sample_match.py`, `src/gfz_scout/touch_detector.py` |
| **S3-50%** | 29/12/2026 21:00 | Tabela SQLite `training_feedback` em `db.py` + módulo `training_feedback.py` (`.jsonl`, adição/remoção com `relink_events`, calibração adaptativa e `build_few_shot_examples`), `30/30` testes verdes + Guia de Handoff Multi-IA (`docs/INSTRUCOES_SPRINT3_CONTINUACAO.md`) | `src/gfz_scout/db.py`, `src/gfz_scout/training_feedback.py`, `tests/test_training_feedback.py`, `docs/INSTRUCOES_SPRINT3_CONTINUACAO.md` |
| **S3-60%** | 02/01/2027 00:25 | Revisão e correção de `analyst.py` (`system_prompt` em `generate_user_friendly_report`, reuso de `validate_report_against_json`, injeção `few_shot_examples` + `analyst_notes`), `.pnpm-store/` no `.gitignore` e `5/5` testes verdes em `tests/test_analyst.py` | `src/gfz_scout/analyst.py`, `tests/test_analyst.py`, `.gitignore` |
| **S3-70%** | 02/01/2027 00:34 | Endpoints FastAPI corrigidos e concluídos em `web.py` (`Literal`, `POST/DELETE /api/matches/{id}/events`, `confirm_qa` no `PATCH`, `GET /api/training/summary`, `GET /api/training/export`, `few_shot_examples` + `analyst_notes` nos relatórios), `4/4` testes verdes em `tests/test_visualizer_and_web.py` | `src/gfz_scout/web.py`, `tests/test_visualizer_and_web.py` |
| **S3-80%** | 02/01/2027 00:38 | UI "Ensinar o Sistema" no GFZ Scout Studio: botão/atalho `T` `+ Marcar Toque Aqui`, clique espacial com mira no vídeo, exclusão de falsos positivos (`Trash2`), strip **Memória de Treino** com download `.jsonl` e calibração adaptativa (`pnpm build` OK em `6.07s`) | `frontend/src/types.ts`, `frontend/src/App.tsx` |
| **S3-90%** | 02/01/2027 00:39 | Build de produção `frontend/dist/index.html` compilado e artefatos reais validados (`real_broadcast_sample.json` + `real_broadcast_sample_annotated.mp4` `15.97 MB`) | `frontend/dist/`, `data/outputs/` |
| **S3-100%** | 02/01/2027 00:40 | Verificação E2E final: `34/34` testes `pytest`, `graphify update .` (`557` nós, `1311` arestas, `23` comunidades), sync Operador, push GitHub e GFZ Scout Studio reiniciado em `http://127.0.0.1:8000` | `Sprint atual.md`, `graphify-out/` |

---
*Gerado e sincronizado com a Central do Operador (`C:\Projetos Soft\Operador\Projetos\gfzz\Sprint atual.md`).*
