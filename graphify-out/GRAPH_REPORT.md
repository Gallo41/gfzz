# Graph Report - gfzz  (2026-12-28)

## Corpus Check
- 58 files · ~23,814 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 2, .css 1, .tsbuildinfo 1)

## Summary
- 470 nodes · 1011 edges · 21 communities (16 shown, 5 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 125 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9fa50610`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- MatchTelemetryDocument
- web.py
- RawDetection
- NullSafeJerseyResolver
- pipeline.py
- fetch_sample_match.py
- db.py
- gfz-scout
- App.tsx
- package.json
- 00 - Home GFZ.md
- Diretrizes de Desenvolvimento — Padrão Delbor
- Contexto de Nicho & Arquitetura de Domínio — GFZ (`gfzz`)
- compilerOptions
- Review Focus
- Análise Tática e de Scout (UEFA Pro) — `palmeiras_sample_uefa_demo`
- GFZ (`gfzz`) — Análise Tática & Scout de Futebol com Baixo Custo Computacional

## God Nodes (most connected - your core abstractions)
1. `run_pipeline()` - 37 edges
2. `create_app()` - 34 edges
3. `QAStatus` - 22 edges
4. `MatchTelemetryDocument` - 22 edges
5. `FootballEvent` - 18 edges
6. `BallTouchDetector` - 18 edges
7. `generate_tactical_report()` - 15 edges
8. `summarize_telemetry()` - 14 edges
9. `NullSafeJerseyResolver` - 14 edges
10. `test_fastapi_endpoints_match_detail_qa_report_stats_and_upload()` - 14 edges

## Surprising Connections (you probably didn't know these)
- `1.2 Glossário Terminológico do Setor` --references--> `summarize_telemetry()`  [INFERRED]
  CONTEXT.md → src/gfz_scout/analyst.py
- `8. Diretrizes Técnicas & Casos de Borda para IAs Desenvolvedoras` --references--> `validate_report_against_json()`  [INFERRED]
  CONTEXT.md → src/gfz_scout/analyst.py
- `5. Arquitetura Modular (`src/gfz_scout/`)` --references--> `validate_report_against_json()`  [INFERRED]
  docs/superpowers/specs/2026-12-28-gfz-football-scout-poc-design.md → src/gfz_scout/analyst.py
- `Diário de Bordo & Checkpoints Salvos (10% em 10%)` --references--> `validate_report_against_json()`  [INFERRED]
  Sprint atual.md → src/gfz_scout/analyst.py
- `Diário de Bordo & Checkpoints Salvos (10% em 10%)` --references--> `update_event_qa()`  [INFERRED]
  Sprint atual.md → src/gfz_scout/db.py

## Import Cycles
- None detected.

## Communities (21 total, 5 thin omitted)

### Community 0 - "MatchTelemetryDocument"
Cohesion: 0.16
Nodes (24): CoordinateSystem, FootballEvent, MatchTelemetryDocument, Point2D, QAStatus, VideoMeta, _ball_center(), BallTouchDetector (+16 more)

### Community 1 - "web.py"
Cohesion: 0.07
Nodes (31): build_deterministic_uefa_pro_report(), _call_omniroute_llm(), generate_tactical_report(), _sector_from_x(), summarize_telemetry(), validate_report_against_json(), update_event_qa(), export_match_json() (+23 more)

### Community 2 - "RawDetection"
Cohesion: 0.10
Nodes (9): 02 — Arquitetura de Visão Computacional & LLM, Módulos em `src/gfz_scout/`, build_class_role_map(), RawDetection, RFDETRDetector, _FakeDetector, test_build_class_role_map_handles_1_indexed_coco_and_custom_4_class(), _ScriptedDetector (+1 more)

### Community 3 - "NullSafeJerseyResolver"
Cohesion: 0.11
Nodes (19): 1. Intenção e Porquê, 2. Metas, Não-Metas e Anti-Metas, 3. Restrições, 4. Abordagens Consideradas, 5. Arquitetura Modular (`src/gfz_scout/`), Design Spec — GFZ (`gfzz`) Fase 1 PoC: Visão Computacional & Analista Tático UEFA Pro, CallableOCRBackend, JerseyOCRBackend (+11 more)

### Community 4 - "pipeline.py"
Cohesion: 0.07
Nodes (25): DetectorBackend, TrackedFrame, TrackedPerson, VideoTracker, _get_peak_vram_mib(), main(), PipelineResult, run_pipeline() (+17 more)

### Community 5 - "fetch_sample_match.py"
Cohesion: 0.20
Nodes (6): download_real_clip(), main(), trim_to_h264(), _draw_player(), generate_demo_clip(), main()

### Community 6 - "db.py"
Cohesion: 0.16
Nodes (7): _connect(), get_touches_by_player(), get_uncertain_events(), ingest_match_json(), list_matches(), api_stats_players(), test_export_and_idempotent_sqlite_ingestion()

### Community 11 - "App.tsx"
Cohesion: 0.09
Nodes (38): App(), EventFilter, IngestMode, RightTab, PitchMap(), PitchMapProps, renderInlineWithTimestamps(), TacticalReportView() (+30 more)

### Community 12 - "package.json"
Cohesion: 0.06
Nodes (32): dependencies, clsx, lucide-react, react, react-dom, tailwind-merge, devDependencies, tailwindcss (+24 more)

### Community 13 - "00 - Home GFZ.md"
Cohesion: 0.08
Nodes (22): Fluxo de Trabalho Rápido com os Amigos, GFZ (`gfzz`) — Análise Tática de Futebol com IA, Mapa Rápido, 01 — Visão do Produto e SaaS Barato, Fases de Evolução, Problema Real, Tese Competitiva do GFZ, 03 — Quadro de Ideias e Anotações (G · F · Z) (+14 more)

### Community 14 - "Diretrizes de Desenvolvimento — Padrão Delbor"
Cohesion: 0.09
Nodes (19): 1. Conhecimento de Outros Projetos & Reuso, 2. Git & GitHub Auto-Sync (Obrigatório), 3. Regra Mandatória de Sprint e Checkpoint (10% em 10%), 4. graphify (Economia de Tokens e Contexto Multi-IA), Regras do Agente — Padrão Delbor, 1. Conhecimento de Outros Projetos & Reuso, 2. Git & GitHub Auto-Sync (Obrigatório), 3. Regra Mandatória de Sprint e Checkpoint (10% em 10%) (+11 more)

### Community 15 - "Contexto de Nicho & Arquitetura de Domínio — GFZ (`gfzz`)"
Cohesion: 0.11
Nodes (19): 1.1 O Nicho e o Perfil do Negócio, 1.2 Glossário Terminológico do Setor, 1. Visão Geral & Rotina Operacional do Nicho, 2.1 Core PoC — Fase 1 (Este Repositório), 2.2 Diferenciais Competitivos (Fase 2 / Web SaaS), 2.3 Fora de Escopo Inicial (Anti-Escopo Fase 1), 2. Escopo do Produto: MVP Obrigatório vs Diferenciais Futuros, 3. Análise de Concorrentes & Lacunas de Mercado (+11 more)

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
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 196 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Diário de Bordo & Checkpoints Salvos (10% em 10%)` connect `Diretrizes de Desenvolvimento — Padrão Delbor` to `web.py`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `run_pipeline()` (e.g. with `DetectorBackend` and `.interpolate_short_ball_gaps()`) actually correct?**
  _`run_pipeline()` has 6 INFERRED edges - model-reasoned connections that need verification._
- **What connects `@types/react`, `@types/react-dom`, `tailwindcss` to the rest of the system?**
  _5 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `web.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06957047791893527 - nodes in this community are weakly interconnected._
- **Why does `run_pipeline()` connect `pipeline.py` to `MatchTelemetryDocument`, `web.py`, `RawDetection`, `NullSafeJerseyResolver`, `fetch_sample_match.py`, `db.py`?**
  _High betweenness centrality (0.068) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `create_app()` (e.g. with `DetectorBackend` and `MatchTelemetryDocument`) actually correct?**
  _`create_app()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `RawDetection` be split into smaller, more focused modules?**
  _Cohesion score 0.09846153846153846 - nodes in this community are weakly interconnected._