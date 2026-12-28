# BallTouchDetector

> God node · 16 connections · `src/gfz_scout/touch_detector.py`

**Community:** [Community 0](Community_0.md)

## Connections by Relation

### calls
- [run_pipeline()](run_pipeline.md) `EXTRACTED`

### contains
- touch_detector.py `EXTRACTED`

### imports
- pipeline.py `EXTRACTED`

### method
- .process_frame() `EXTRACTED`
- ._build_event() `EXTRACTED`
- .finalize() `EXTRACTED`
- ._link_previous_event() `EXTRACTED`
- .distance_threshold_px() `EXTRACTED`
- .__init__() `EXTRACTED`

### rationale_for
- Detects sustained ball touches using dynamic feet-to-ball Euclidean distance.… `EXTRACTED`

### uses
- [QAStatus](QAStatus.md) `INFERRED`
- [FootballEvent](FootballEvent.md) `INFERRED`
- Point2D `INFERRED`
- test_sustained_contact_emits_single_event_and_links_passes() `INFERRED`
- test_dynamic_threshold_scales_with_player_bbox_height() `INFERRED`
- test_single_frame_proximity_does_not_emit_false_positive() `INFERRED`

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*