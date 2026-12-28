---
titulo: Benchmark RTX 3050 e Economia de Custo
tags: [benchmark, gpu, custo, rtx3050, stride]
atualizado: 2026-12-28
---

# 04 — Benchmark RTX 3050 e Economia de Custo

Voltar para [[00 - Home GFZ]].

## Ambiente de Referência (Cliente Real / Hardware Modesto)
- **GPU:** NVIDIA GeForce RTX 3050 Laptop (4096 MiB VRAM total)
- **Python:** 3.13.15 + PyTorch CUDA (`cu126`) + `autocast(float16)`
- **Detector:** `RF-DETR-nano` (Apache 2.0, `resolution=512` — múltiplo de `block_size=32`)
- **Tracker:** `ByteTrackTracker` (`trackers 2.7.1`, MIT)

## Resultados Medidos (RTX 3050 — 28/12/2026)
| Configuração | Dispositivo | Precisão | Frames Processados (Detector) | FPS Efetivo | Tempo Total (s) | Pico VRAM (MiB) | Eventos Gerados* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `frame_stride=1` | `cuda` | FP16 | `150 / 150` | **24.92 FPS** | `6.018s` | `160.11 MiB` | `0` |
| `frame_stride=3` | `cuda` | FP16 | `50 / 150` | **57.87 FPS** | `2.592s` | `160.11 MiB` | `0` |

*\*Clipe sintético de formas geométricas (`demo_palmeiras_poc.mp4`, 5s @ 30 FPS); o detector `RF-DETR-nano` COCO não disparou falsos positivos em bonecos retangulares. Ganho de **2.32× em throughput** (`24.92` → `57.87 FPS`) com apenas `160.11 MiB` de VRAM alocada.*

## Conclusão de Viabilidade SaaS
- Em uma GPU de entrada de notebook (RTX 3050 Laptop 4 GB), `frame_stride=3` processa **quase 2× mais rápido que o tempo real** (57.87 FPS vs 30 FPS de transmissão), sobrando folga de VRAM (> 700 MiB livres mesmo com outros apps abertos).
- Próximo passo: validar acurácia de detecção com um clipe `.mp4` real de futebol (YouTube) e comparar `frame_stride=1` vs `3` em lances de passe rápido.

## Alavancas de Redução de Custo para o SaaS Web
1. `frame_stride` adaptativo (ex: `3` durante posse parada, `1` em finalização/transição).
2. OCR acionado **apenas** em frames de evento confirmado.
3. Exportação ONNX / INT8 / WebGPU na Fase 2 para empurrar parte da inferência para GPU do navegador.
4. Envio de resumo pré-agregado (`tm-football-1.1`) em vez de frames para a LLM.
