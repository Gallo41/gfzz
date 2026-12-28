# Community 1

> 37 nodes · cohesion 0.11

## Key Concepts

- **pipeline.py** (35 connections) — `src/gfz_scout/pipeline.py`
- **run_pipeline()** (29 connections) — `src/gfz_scout/pipeline.py`
- **MatchTelemetryDocument** (18 connections) — `src/gfz_scout/schema.py`
- **analyst.py** (15 connections) — `src/gfz_scout/analyst.py`
- **generate_tactical_report()** (10 connections) — `src/gfz_scout/analyst.py`
- **ingest_match_json()** (9 connections) — `src/gfz_scout/db.py`
- **_doc()** (9 connections) — `tests/test_analyst.py`
- **summarize_telemetry()** (8 connections) — `src/gfz_scout/analyst.py`
- **validate_report_against_json()** (7 connections) — `src/gfz_scout/analyst.py`
- **export_match_json()** (7 connections) — `src/gfz_scout/exporter.py`
- **pathlib** (6 connections)
- **build_deterministic_uefa_pro_report()** (6 connections) — `src/gfz_scout/analyst.py`
- **_call_omniroute_llm()** (6 connections) — `src/gfz_scout/analyst.py`
- **exporter.py** (6 connections) — `src/gfz_scout/exporter.py`
- **typing** (6 connections)
- **test_analyst.py** (5 connections) — `tests/test_analyst.py`
- **test_deterministic_uefa_pro_report_respects_anti_hallucination_rules()** (5 connections) — `tests/test_analyst.py`
- **main()** (4 connections) — `src/gfz_scout/pipeline.py`
- **PipelineConfig** (4 connections) — `src/gfz_scout/pipeline.py`
- **PipelineResult** (3 connections) — `src/gfz_scout/pipeline.py`
- **test_validator_flags_invented_jersey_or_timestamp()** (3 connections) — `tests/test_analyst.py`
- **collections** (2 connections)
- **httpx** (2 connections)
- **re** (2 connections)
- **Any** (2 connections)
- *... and 12 more nodes in this community*

## Relationships

- [Community 0](Community_0.md) (34 shared connections)
- [Community 2](Community_2.md) (11 shared connections)
- [Community 5](Community_5.md) (9 shared connections)
- [Community 6](Community_6.md) (7 shared connections)
- [Community 4](Community_4.md) (6 shared connections)
- [Community 3](Community_3.md) (5 shared connections)

## Source Files

- `src/gfz_scout/analyst.py`
- `src/gfz_scout/db.py`
- `src/gfz_scout/exporter.py`
- `src/gfz_scout/pipeline.py`
- `src/gfz_scout/schema.py`
- `tests/test_analyst.py`

## Audit Trail

- EXTRACTED: 125 (84%)
- INFERRED: 23 (16%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*