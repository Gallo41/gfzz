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
- **Detector:** `RF-DETR-nano` (Apache 2.0, `resolution=560`)
- **Tracker:** `ByteTrack` (`supervision`, MIT)

## Resultados Medidos (A preencher no Marco 100%)
| Configuração | Dispositivo | Precisão | Frames Processados | FPS Efetivo | Tempo Total (s) | Pico VRAM (MiB) | Eventos Gerados |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `frame_stride=1` | *pendente* | FP16 | *pendente* | *pendente* | *pendente* | *pendente* | *pendente* |
| `frame_stride=3` | *pendente* | FP16 | *pendente* | *pendente* | *pendente* | *pendente* | *pendente* |

## Alavancas de Redução de Custo para o SaaS Web
1. `frame_stride` adaptativo (ex: `3` durante posse parada, `1` em finalização/transição).
2. OCR acionado **apenas** em frames de evento confirmado.
3. Exportação ONNX / INT8 / WebGPU na Fase 2 para empurrar parte da inferência para GPU do navegador.
4. Envio de resumo pré-agregado (`tm-football-1.1`) em vez de frames para a LLM.
