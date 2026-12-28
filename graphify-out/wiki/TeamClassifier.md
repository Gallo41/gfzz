# TeamClassifier

> God node · 11 connections · `src/gfz_scout/team_classifier.py`

**Community:** [Community 4](Community_4.md)

## Connections by Relation

### calls
- [run_pipeline()](run_pipeline.md) `EXTRACTED`

### contains
- team_classifier.py `EXTRACTED`

### imports
- pipeline.py `EXTRACTED`

### method
- .fit_predict_frame() `EXTRACTED`
- .fit() `EXTRACTED`
- .predict_feature() `EXTRACTED`
- .is_fitted() `EXTRACTED`
- .__init__() `EXTRACTED`

### rationale_for
- Separates outfield players into Team_A and Team_B via K-Means (k=2) in CIE LAB. `EXTRACTED`

### uses
- test_team_classifier_keeps_goalkeeper_separate_from_kmeans_fit() `INFERRED`
- test_team_classifier_separates_two_outfield_teams_and_handles_green_shirt() `INFERRED`

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*