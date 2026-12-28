# GFZ (`gfzz`) Fase 1 PoC Implementation Plan

> **For agentic workers:** Executing natively task-by-task with strict TDD (`RED -> GREEN -> REFACTOR`) and Delbor 10% checkpoints.

**Goal:** Construir um protótipo offline em Python (`src/gfz_scout/`) que processa clipes `.mp4` com `RF-DETR-nano` (Apache 2.0) + `ByteTrack`, separa times em CIE LAB + K-Means, aplica gancho modular de leitura de camisa sem chute, detecta toques na bola, exporta JSON `tm-football-1.1` + SQLite (`palmeiras_scout.db`) e gera análise tática UEFA Pro anti-alucinação.

**Architecture:** Pipeline desacoplado em 9 módulos pequenos com contratos Pydantic v2 e protocolos injetáveis (permitindo testes unitários determinísticos rápidos + smoke test real com `RFDETRNano` na RTX 3050 FP16).

**Tech Stack:** Python 3.13, PyTorch CUDA (`cu126`), `rfdetr` (Apache 2.0), `supervision` (MIT), `opencv-python-headless`, `scikit-learn`, `pydantic` v2, `sqlite3`, `httpx`, `pytest`.

**Spec:** `docs/superpowers/specs/2026-12-28-gfz-football-scout-poc-design.md`

## Global Constraints
- Licenças 100% permissivas (Apache 2.0 / MIT / BSD); proibido Ultralytics YOLOv8/v11 (AGPL-3.0).
- Never guess jersey numbers: `player_jersey: null` + `qa.flag = "identity_uncertain"` when confidence < threshold or illegible.
- CIE LAB must be converted to signed `float32` (`a* = lab[:,:,1] - 128.0`) before filtering `a* < 0`.
- `RF-DETR-nano` runs in `inference_mode()` + `autocast("cuda", float16)` with transparent `OutOfMemoryError` fallback to CPU.
- Never commit `.venv/`, `*.pth`, `*.onnx`, `*.mp4`, `*.db`, `graphify-out/cache/`.

## Review Focus
1. Camisa verde sobre gramado verde (Palmeiras): filtro `a* < 0` pode esvaziar pixels do tronco — coberto em `test_team_classifier.py`.
2. `RF-DETR` retornando `class_names` 1-indexados no COCO vs 0-indexados custom — coberto em `test_detector_tracking.py`.
3. Oclusão curta da bola (1–2 frames) no pé do jogador durante passe — coberto em `test_detector_tracking.py`.
4. Toque de 1 frame isolado (falso positivo por cruzamento visual) — coberto em `test_touch_detector.py`.
5. LLM citando camisa ou `video_time_s` inexistente no JSON — coberto em `test_analyst.py`.

---

### Task 1 (30%): `schema.py` — Contrato `tm-football-1.1`
- Files: `pyproject.toml`, `requirements.txt`, `src/gfz_scout/__init__.py`, `src/gfz_scout/schema.py`, `tests/test_schema.py`
- Verify: `pytest tests/test_schema.py -v`

### Task 2 (40%): `team_classifier.py` — CIE LAB + K-Means (`k=2`) + Guarda Verde
- Files: `src/gfz_scout/team_classifier.py`, `tests/test_team_classifier.py`
- Verify: `pytest tests/test_team_classifier.py -v`

### Task 3 (50%): `jersey_reader.py` — Gancho Modular OCR *Fail-Closed*
- Files: `src/gfz_scout/jersey_reader.py`, `tests/test_jersey_reader.py`
- Verify: `pytest tests/test_jersey_reader.py -v`

### Task 4 (60%): `touch_detector.py` — Distância Euclidiana + Debounce `N` Frames
- Files: `src/gfz_scout/touch_detector.py`, `tests/test_touch_detector.py`
- Verify: `pytest tests/test_touch_detector.py -v`

### Task 5 (70%): `exporter.py` & `db.py` — JSON + SQLite Idempotente (`palmeiras_scout.db`)
- Files: `src/gfz_scout/exporter.py`, `src/gfz_scout/db.py`, `tests/test_exporter_and_db.py`
- Verify: `pytest tests/test_exporter_and_db.py -v`

### Task 6 (80%): `detector.py` — `RF-DETR-nano` FP16 + `ByteTrack` + `frame_stride`
- Files: `src/gfz_scout/detector.py`, `tests/test_detector_tracking.py`
- Verify: `pytest tests/test_detector_tracking.py -v`

### Task 7 (90%): `analyst.py` — Analista Tático UEFA Pro Anti-Alucinação
- Files: `src/gfz_scout/analyst.py`, `tests/test_analyst.py`
- Verify: `pytest tests/test_analyst.py -v`

### Task 8 (100%): `pipeline.py`, Demo Clip, Benchmark RTX 3050, Graphify & Sync
- Files: `src/gfz_scout/pipeline.py`, `scripts/generate_demo_clip.py`, `tests/test_pipeline_e2e.py`, `README.md`
- Verify: `pytest -v`, benchmark real `frame_stride=1` vs `frame_stride=3`, `graphify`, `git-auto-sync.ps1`.
