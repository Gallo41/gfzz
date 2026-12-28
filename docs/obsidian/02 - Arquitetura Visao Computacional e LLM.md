---
titulo: Arquitetura Visão Computacional e LLM
tags: [arquitetura, cv, llm, rf-detr, bytetrack]
atualizado: 2026-12-28
---

# 02 — Arquitetura de Visão Computacional & LLM

Voltar para [[00 - Home GFZ]].

```mermaid
flowchart LR
    MP4["Clipe .mp4"] --> DET["RF-DETR-nano (FP16 / Apache 2.0)\n+ frame_stride"]
    DET --> TRK["ByteTrack (humanos)\n+ BallTracker (interp. curta)"]
    TRK --> LAB["CIE LAB (a* < 0) + Guarda Verde\n+ K-Means (k=2)"]
    LAB --> OCR["JerseyOCRBackend\n(fail-closed: null + identity_uncertain)"]
    OCR --> TCH["BallTouchDetector\n(dist. euclidiana bola-pés, N frames)"]
    TCH --> JSON["JSON tm-football-1.1"]
    JSON --> SQL["SQLite palmeiras_scout.db"]
    JSON --> LLM["Analista Tático UEFA Pro\n(Determinístico / OmniRoute + Validador)"]
```

## Módulos em `src/gfz_scout/`
- `schema.py` — Contrato Pydantic v2 (`tm-football-1.1`).
- `detector.py` — `RFDETRDetector` (FP16 + fallback CPU OOM + mapeamento dinâmico de classes COCO/custom) e `VideoTracker`.
- `team_classifier.py` — Tronco superior → CIE LAB assinado (`a* = a - 128`) → filtro gramado + guarda Palmeiras → `KMeans(k=2)`.
- `jersey_reader.py` — Gancho modular plugável para OCR (`player_jersey: null` + `qa.flag = "identity_uncertain"` quando não confiável).
- `touch_detector.py` — Distância euclidiana com limiar dinâmico proporcional à altura da bbox + debounce `N` frames.
- `exporter.py` / `db.py` — Exportação JSON e ingestão idempotente SQLite.
- `analyst.py` — Relatório tático UEFA Pro com 3 regras rígidas anti-alucinação e validador pós-geração.
- `pipeline.py` — Orquestrador CLI end-to-end.

Relacionado: [[04 - Benchmark RTX 3050 e Economia de Custo]].
