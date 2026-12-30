# Graph Report - gfzz  (2026-12-29)

## Corpus Check
- 61 files · ~30,240 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 2, .css 1, .tsbuildinfo 1)

## Summary
- 537 nodes · 1211 edges · 20 communities (15 shown, 5 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 172 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `35d5de10`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- MatchTelemetryDocument
- web.py
- detector.py
- NullSafeJerseyResolver
- numpy
- cv2
- BallTouchDetector
- gfz-scout
- App.tsx
- package.json
- 00 - Home GFZ.md
- Diretrizes de Desenvolvimento — Padrão Delbor
- compilerOptions
- Review Focus
- Análise Tática e de Scout (UEFA Pro) — `palmeiras_sample_uefa_demo`
- GFZ (`gfzz`) — Análise Tática & Scout de Futebol com Baixo Custo Computacional

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 38 edges
2. `run_pipeline()` - 37 edges
3. `MatchTelemetryDocument` - 28 edges
4. `QAStatus` - 25 edges
5. `FootballEvent` - 23 edges
6. `BallTouchDetector` - 23 edges
7. `summarize_telemetry()` - 16 edges
8. `generate_tactical_report()` - 16 edges
9. `VideoTracker` - 16 edges
10. `Point2D` - 16 edges

## Surprising Connections (you probably didn't know these)
- `1.2 Glossário Terminológico do Setor` --references--> `summarize_telemetry()`  [INFERRED]
  CONTEXT.md → src/gfz_scout/analyst.py
- `2.3 Dataset `.jsonl`, Edição Cronológica e Extrator Few-Shot (`src/gfz_scout/training_feedback.py`)` --references--> `relink_events()`  [INFERRED]
  docs/INSTRUCOES_SPRINT3_CONTINUACAO.md → src/gfz_scout/touch_detector.py
- `8. Diretrizes Técnicas & Casos de Borda para IAs Desenvolvedoras` --references--> `validate_report_against_json()`  [INFERRED]
  CONTEXT.md → src/gfz_scout/analyst.py
- `5. Arquitetura Modular (`src/gfz_scout/`)` --references--> `validate_report_against_json()`  [INFERRED]
  docs/superpowers/specs/2026-12-28-gfz-football-scout-poc-design.md → src/gfz_scout/analyst.py
- `Módulos em `src/gfz_scout/`` --references--> `RFDETRDetector`  [INFERRED]
  docs/obsidian/02 - Arquitetura Visao Computacional e LLM.md → src/gfz_scout/detector.py

## Import Cycles
- None detected.

## Communities (20 total, 5 thin omitted)

### Community 0 - "MatchTelemetryDocument"
Cohesion: 0.07
Nodes (38): _connect(), get_touches_by_player(), get_uncertain_events(), ingest_match_json(), insert_training_feedback(), list_matches(), list_training_feedback(), update_event_qa() (+30 more)

### Community 1 - "web.py"
Cohesion: 0.05
Nodes (46): 8. Diretrizes Técnicas & Casos de Borda para IAs Desenvolvedoras, 3. Roteiro Passo a Passo do Que Você Deve Construir (`60%` a `100%`), Marco 100% — Verificação Final E2E, `graphify update .`, Sincronismo Operador e Servidor Online, Marco 60% — Aprendizado *Few-Shot* e Notas do Analista em `src/gfz_scout/analyst.py` (via TDD), Marco 70% — Endpoints FastAPI de "Ensinar o Sistema" em `src/gfz_scout/web.py` (via TDD), Marco 90% — Build de Produção Frontend & Validação com Clipe Real, build_deterministic_uefa_pro_report(), build_user_friendly_report() (+38 more)

### Community 2 - "detector.py"
Cohesion: 0.09
Nodes (17): 1. Regras Mandatórias do Projeto (Padrão Delbor), 2.1 Motor CV de Toques (`detector.py`, `touch_detector.py`, `pipeline.py`), 2.2 Banco SQLite de Treino Humano (`src/gfz_scout/db.py`), 2.3 Dataset `.jsonl`, Edição Cronológica e Extrator Few-Shot (`src/gfz_scout/training_feedback.py`), 2. O Que JÁ Está Pronto (`10%` a `50%` — NÃO Recrie), Guia de Execução Autônoma (Handoff Multi-IA) — Sprint 3 (`60%` -> `100%`), Diário de Bordo & Checkpoints Salvos (10% em 10%), build_class_role_map() (+9 more)

### Community 3 - "NullSafeJerseyResolver"
Cohesion: 0.15
Nodes (13): CallableOCRBackend, JerseyOCRBackend, JerseyReadResult, NullSafeJerseyResolver, UnconfiguredOCRBackend, _dummy_crop(), test_conflicting_high_confidence_readings_mark_uncertain(), test_high_confidence_ocr_caches_identity_per_tracker_id() (+5 more)

### Community 4 - "numpy"
Cohesion: 0.12
Nodes (16): 1. Intenção e Porquê, 2. Metas, Não-Metas e Anti-Metas, 3. Restrições, 4. Abordagens Consideradas, 5. Arquitetura Modular (`src/gfz_scout/`), Design Spec — GFZ (`gfzz`) Fase 1 PoC: Visão Computacional & Analista Tático UEFA Pro, bgr_to_signed_lab(), crop_upper_torso() (+8 more)

### Community 5 - "cv2"
Cohesion: 0.10
Nodes (12): download_real_clip(), main(), trim_to_h264(), _draw_player(), generate_demo_clip(), main(), _color_for(), _draw_badge() (+4 more)

### Community 6 - "BallTouchDetector"
Cohesion: 0.17
Nodes (16): _ball_center(), BallTouchDetector, _bxy(), _step_ok(), _clamp01(), _cos_angle(), _feet_point(), _foot_zone_distance() (+8 more)

### Community 11 - "App.tsx"
Cohesion: 0.08
Nodes (41): Marco 80% — Interface "Ensinar o Sistema" no GFZ Scout Studio (`frontend/src/types.ts` e `frontend/src/App.tsx`), App(), EventFilter, IngestMode, RightTab, PitchMap(), PitchMapProps, parseUserFriendlyReport() (+33 more)

### Community 12 - "package.json"
Cohesion: 0.06
Nodes (32): dependencies, clsx, lucide-react, react, react-dom, tailwind-merge, devDependencies, tailwindcss (+24 more)

### Community 13 - "00 - Home GFZ.md"
Cohesion: 0.05
Nodes (42): 1.1 O Nicho e o Perfil do Negócio, 1.2 Glossário Terminológico do Setor, 1. Visão Geral & Rotina Operacional do Nicho, 2.1 Core PoC — Fase 1 (Este Repositório), 2.2 Diferenciais Competitivos (Fase 2 / Web SaaS), 2.3 Fora de Escopo Inicial (Anti-Escopo Fase 1), 2. Escopo do Produto: MVP Obrigatório vs Diferenciais Futuros, 3. Análise de Concorrentes & Lacunas de Mercado (+34 more)

### Community 14 - "Diretrizes de Desenvolvimento — Padrão Delbor"
Cohesion: 0.09
Nodes (19): 1. Conhecimento de Outros Projetos & Reuso, 2. Git & GitHub Auto-Sync (Obrigatório), 3. Regra Mandatória de Sprint e Checkpoint (10% em 10%), 4. graphify (Economia de Tokens e Contexto Multi-IA), Regras do Agente — Padrão Delbor, 1. Conhecimento de Outros Projetos & Reuso, 2. Git & GitHub Auto-Sync (Obrigatório), 3. Regra Mandatória de Sprint e Checkpoint (10% em 10%) (+11 more)

### Community 16 - "compilerOptions"
Cohesion: 0.14
Nodes (13): compilerOptions, isolatedModules, jsx, lib, module, moduleResolution, noEmit, resolveJsonModule (+5 more)

### Community 17 - "Review Focus"
Cohesion: 0.17
Nodes (11): GFZ (`gfzz`) Fase 1 PoC Implementation Plan, Global Constraints, Review Focus, Task 1 (30%): `schema.py` — Contrato `tm-football-1.1`, Task 2 (40%): `team_classifier.py` — CIE LAB + K-Means (`k=2`) + Guarda Verde, Task 3 (50%): `jersey_reader.py` — Gancho Modular OCR *Fail-Closed*, Task 4 (60%): `touch_detector.py` — Distância Euclidiana + Debounce `N` Frames, Task 5 (70%): `exporter.py` & `db.py` — JSON + SQLite Idempotente (`palmeiras_scout.db`) (+3 more)

### Community 18 - "Análise Tática e de Scout (UEFA Pro) — `palmeiras_sample_uefa_demo`"
Cohesion: 0.25
Nodes (7): Análise Tática e de Scout (UEFA Pro) — `palmeiras_sample_uefa_demo`, Comportamento por Setor/Função, Lacunas de Dados, Linha do Tempo de Lances, Resumo dos Eventos, Team_A, Team_B

### Community 19 - "GFZ (`gfzz`) — Análise Tática & Scout de Futebol com Baixo Custo Computacional"
Cohesion: 0.29
Nodes (6): Abrir no Obsidian (Vault Colaborativo), Abrir o GFZ Scout Studio (Interface Web Interativa), Como rodar via CLI (Windows PowerShell), Estrutura, GFZ (`gfzz`) — Análise Tática & Scout de Futebol com Baixo Custo Computacional, Por que este projeto é diferente?

## Knowledge Gaps
- **5 isolated node(s):** `@types/react`, `@types/react-dom`, `tailwindcss`, `typescript`, `gfz-scout`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 218 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `3. Roteiro Passo a Passo do Que Você Deve Construir (`60%` a `100%`)` connect `web.py` to `detector.py`, `App.tsx`?**
  _High betweenness centrality (0.252) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `create_app()` (e.g. with `Marco 70% — Endpoints FastAPI de "Ensinar o Sistema" em `src/gfz_scout/web.py` (via TDD)` and `DetectorBackend`) actually correct?**
  _`create_app()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `@types/react`, `@types/react-dom`, `tailwindcss` to the rest of the system?**
  _5 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `MatchTelemetryDocument` be split into smaller, more focused modules?**
  _Cohesion score 0.0728395061728395 - nodes in this community are weakly interconnected._
- **Why does `Marco 80% — Interface "Ensinar o Sistema" no GFZ Scout Studio (`frontend/src/types.ts` e `frontend/src/App.tsx`)` connect `App.tsx` to `web.py`?**
  _High betweenness centrality (0.241) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `run_pipeline()` (e.g. with `DetectorBackend` and `.interpolate_short_ball_gaps()`) actually correct?**
  _`run_pipeline()` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Should `web.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05379746835443038 - nodes in this community are weakly interconnected._