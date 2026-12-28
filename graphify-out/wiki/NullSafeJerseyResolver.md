# NullSafeJerseyResolver

> God node · 12 connections · `src/gfz_scout/jersey_reader.py`

**Community:** [Community 3](Community_3.md)

## Connections by Relation

### calls
- [run_pipeline()](run_pipeline.md) `EXTRACTED`

### contains
- jersey_reader.py `EXTRACTED`

### imports
- pipeline.py `EXTRACTED`

### method
- .resolve_player_identity() `EXTRACTED`
- .__init__() `EXTRACTED`
- ._uncertain() `EXTRACTED`

### rationale_for
- Fail-closed jersey resolver with per-track caching and conflict detection.… `EXTRACTED`

### uses
- [QAStatus](QAStatus.md) `INFERRED`
- test_low_confidence_or_illegible_ocr_returns_null_and_flag() `INFERRED`
- test_high_confidence_ocr_caches_identity_per_tracker_id() `INFERRED`
- test_conflicting_high_confidence_readings_mark_uncertain() `INFERRED`
- test_unconfigured_ocr_never_guesses_jersey() `INFERRED`

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*