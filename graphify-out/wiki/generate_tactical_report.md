# generate_tactical_report()

> God node · 10 connections · `src/gfz_scout/analyst.py`

**Community:** [Community 1](Community_1.md)

## Connections by Relation

### calls
- [run_pipeline()](run_pipeline.md) `EXTRACTED`
- summarize_telemetry() `EXTRACTED`
- validate_report_against_json() `EXTRACTED`
- _call_omniroute_llm() `EXTRACTED`
- build_deterministic_uefa_pro_report() `EXTRACTED`
- test_deterministic_uefa_pro_report_respects_anti_hallucination_rules() `EXTRACTED`

### contains
- analyst.py `EXTRACTED`

### imports
- pipeline.py `EXTRACTED`

### rationale_for
- Generate a verified UEFA Pro tactical report; falls back safely on LLM issues. `EXTRACTED`

### uses
- [MatchTelemetryDocument](MatchTelemetryDocument.md) `INFERRED`

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*