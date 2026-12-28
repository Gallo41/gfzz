# run_pipeline()

> God node · 29 connections · `src/gfz_scout/pipeline.py`

**Community:** [Community 1](Community_1.md)

## Connections by Relation

### calls
- [MatchTelemetryDocument](MatchTelemetryDocument.md) `EXTRACTED`
- [BallTouchDetector](BallTouchDetector.md) `EXTRACTED`
- [NullSafeJerseyResolver](NullSafeJerseyResolver.md) `EXTRACTED`
- [TeamClassifier](TeamClassifier.md) `EXTRACTED`
- .process_frame() `INFERRED`
- [generate_tactical_report()](generate_tactical_report.md) `EXTRACTED`
- cv2 `EXTRACTED`
- ingest_match_json() `EXTRACTED`
- VideoTracker `EXTRACTED`
- .fit_predict_frame() `INFERRED`
- test_end_to_end_pipeline_writes_json_sqlite_and_report() `EXTRACTED`
- VideoMeta `EXTRACTED`
- CoordinateSystem `EXTRACTED`
- export_match_json() `EXTRACTED`
- RFDETRDetector `EXTRACTED`
- .process_frame() `INFERRED`
- crop_upper_torso() `EXTRACTED`
- PlayerSnapshot `EXTRACTED`
- FrameObservation `EXTRACTED`
- .interpolate_short_ball_gaps() `INFERRED`
- *…and 5 more `calls` connection(s) not listed (lowest-degree first to go)*

### contains
- pipeline.py `EXTRACTED`

### rationale_for
- Run the full offline Phase 1 PoC pipeline on a single .mp4 video clip. `EXTRACTED`

### references
- PipelineConfig `EXTRACTED`

### uses
- DetectorBackend `INFERRED`

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*