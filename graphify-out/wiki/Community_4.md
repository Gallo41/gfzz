# Community 4

> 26 nodes · cohesion 0.16

## Key Concepts

- **numpy** (18 connections)
- **team_classifier.py** (11 connections) — `src/gfz_scout/team_classifier.py`
- **TeamClassifier** (11 connections) — `src/gfz_scout/team_classifier.py`
- **.fit_predict_frame()** (9 connections) — `src/gfz_scout/team_classifier.py`
- **bgr_to_signed_lab()** (8 connections) — `src/gfz_scout/team_classifier.py`
- **extract_torso_lab_feature()** (8 connections) — `src/gfz_scout/team_classifier.py`
- **ndarray** (7 connections)
- **test_team_classifier.py** (7 connections) — `tests/test_team_classifier.py`
- **crop_upper_torso()** (6 connections) — `src/gfz_scout/team_classifier.py`
- **estimate_pitch_lab()** (6 connections) — `src/gfz_scout/team_classifier.py`
- **_make_pitch_with_player()** (4 connections) — `tests/test_team_classifier.py`
- **test_team_classifier_keeps_goalkeeper_separate_from_kmeans_fit()** (4 connections) — `tests/test_team_classifier.py`
- **test_team_classifier_separates_two_outfield_teams_and_handles_green_shirt()** (4 connections) — `tests/test_team_classifier.py`
- **.fit()** (3 connections) — `src/gfz_scout/team_classifier.py`
- **.predict_feature()** (3 connections) — `src/gfz_scout/team_classifier.py`
- **test_bgr_to_signed_lab_removes_opencv_uint8_offset()** (3 connections) — `tests/test_team_classifier.py`
- **test_extract_torso_lab_feature_uses_only_upper_half_and_filters_grass()** (3 connections) — `tests/test_team_classifier.py`
- **sklearn_cluster** (1 connections)
- **Convert BGR uint8 image to signed mathematical CIE LAB float32. OpenCV encodes…** (1 connections) — `src/gfz_scout/team_classifier.py`
- **Estimate dominant green grass color in signed CIE LAB from the frame.** (1 connections) — `src/gfz_scout/team_classifier.py`
- **Return the upper half (torso) crop of a player bounding box.** (1 connections) — `src/gfz_scout/team_classifier.py`
- **Extract median signed CIE LAB shirt color from the upper half of bbox. Filters…** (1 connections) — `src/gfz_scout/team_classifier.py`
- **Separates outfield players into Team_A and Team_B via K-Means (k=2) in CIE LAB.** (1 connections) — `src/gfz_scout/team_classifier.py`
- **.__init__()** (1 connections) — `src/gfz_scout/team_classifier.py`
- **.is_fitted()** (1 connections) — `src/gfz_scout/team_classifier.py`
- *... and 1 more nodes in this community*

## Relationships

- [Community 5](Community_5.md) (6 shared connections)
- [Community 1](Community_1.md) (6 shared connections)
- [Community 2](Community_2.md) (4 shared connections)
- [Community 3](Community_3.md) (2 shared connections)

## Source Files

- `src/gfz_scout/team_classifier.py`
- `tests/test_team_classifier.py`

## Audit Trail

- EXTRACTED: 66 (93%)
- INFERRED: 5 (7%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*