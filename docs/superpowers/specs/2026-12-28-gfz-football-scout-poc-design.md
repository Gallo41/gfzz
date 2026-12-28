# Design Spec — GFZ (`gfzz`) Fase 1 PoC: Visão Computacional & Analista Tático UEFA Pro

**Data:** 2026-12-28  
**Status:** Aprovado pelo usuário (Opção 1 — Modular "Web-Ready" em FP16 + Analista LLM Integrado)  
**Contexto de negócio:** `CONTEXT.md`

## 1. Intenção e Porquê
Validar offline em Python (com hardware real modesto: **RTX 3050 Laptop 4 GB VRAM**) um pipeline completo e comercialmente seguro (licenças Apache 2.0 / MIT / BSD) capaz de extrair eventos estruturados `tm-football-1.1` de clipes `.mp4` e produzir análise tática objetiva sem alucinação — provando que o custo computacional pode ser baixo o suficiente para um futuro SaaS web acessível a clubes pequenos e comentaristas.

## 2. Metas, Não-Metas e Anti-Metas
- **Metas:**
  1. Detecção de classes (`player`, `goalkeeper`, `referee`, `ball`) via `RF-DETR-nano` (Apache 2.0) com fallback híbrido COCO + LAB outlier, integrado ao `ByteTrack`.
  2. Separação de times `Team_A` / `Team_B` em CIE LAB (`a* < 0` remove gramado + guarda para camisa verde) e `KMeans(k=2)`, preservando goleiros separados.
  3. Gancho modular de leitura de camisa com política *fail-closed* (`player_jersey: null`, `qa.flag = "identity_uncertain"`).
  4. Detecção de toques/posse por distância euclidiana bola ↔ pés com limiar dinâmico sustentado por `N` frames.
  5. Exportação JSON `tm-football-1.1`, ingestão idempotente em `palmeiras_scout.db` (SQLite) e Analista Tático UEFA Pro determinístico + cliente opcional OmniRoute.
  6. Benchmark real na RTX 3050 (`frame_stride=1` vs `frame_stride=3`).
- **Não-Metas:** Frontend web, streaming ao vivo HLS/RTMP, OCR pesado de produção (apenas contrato modular plugável), calibração homográfica de câmera em metros.
- **Anti-Metas:** Dependências AGPL-3.0, alucinação de camisas/gols/passes no relatório, quebra por OOM em GPU de 4 GB, versionar `.venv`, pesos `.pth` ou `.mp4` no Git.

## 3. Restrições
- Python 3.13.15 em Windows 10/11 (PowerShell 5.1).
- GPU local: NVIDIA GeForce RTX 3050 Laptop (4096 MiB VRAM, ~900 MiB livres com apps abertos).
- `git` sem `gh` CLI instalado; remote `origin` configurado para `https://github.com/Gallo41/gfzz.git`.

## 4. Abordagens Consideradas
1. **Modular "Web-Ready" em FP16 + Analista LLM Integrado *(Escolhida)*** — módulos desacoplados reutilizáveis em FastAPI depois, FP16 com fallback CPU, `frame_stride` configurável, OCR sob demanda e validação anti-alucinação.
2. **Runtime 100% ONNX/CPU** — menor memória, mas adiciona fricção inicial de exportação antes de validar o pipeline em PyTorch.
3. **Script Monolítico Frame-a-Frame** — rápido para descartar, mas inviável para testar a tese de baixo custo e ruim para reaproveitar na web.

## 5. Arquitetura Modular (`src/gfz_scout/`)
- `schema.py` — Modelos Pydantic v2 do padrão `tm-football-1.1`.
- `detector.py` — `RFDETRDetector` (FP16 CUDA + fallback CPU + mapeamento dinâmico de `class_names`) e `VideoTracker` (`ByteTrack` para humanos, associação + interpolação curta para bola, `frame_stride`).
- `team_classifier.py` — `extract_torso_lab_feature()` (metade superior da bbox, CIE LAB assinado `float32`, remoção de `a* < 0` com guarda de camisa verde) e `TeamClassifier` (`KMeans k=2`, separação de goleiro/árbitro).
- `jersey_reader.py` — Protocolo `JerseyOCRBackend`, `NullSafeJerseyResolver` com votação/cache por `tracker_id` e fallback seguro `None` + `identity_uncertain`.
- `touch_detector.py` — `BallTouchDetector` (distância euclidiana centro da bola ↔ base dos pés, limiar dinâmico `clip(alpha * bbox_h, min_px, max_px)`, debounce por `N` frames, encadeamento `related_event_ids` e classificação `pass complete/incomplete`).
- `exporter.py` — Gravação JSON `tm-football-1.1`.
- `db.py` — Ingestão idempotente e consultas acumuladas no SQLite (`palmeiras_scout.db`).
- `analyst.py` — `UEFA_PRO_SYSTEM_PROMPT`, agregador determinístico, gerador UEFA Pro, cliente opcional OmniRoute (`http://localhost:20128/v1`) e `validate_report_against_json()`.
- `pipeline.py` — Orquestrador end-to-end e CLI (`python -m gfz_scout.pipeline`).
