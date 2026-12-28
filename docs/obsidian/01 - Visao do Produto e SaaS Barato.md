---
titulo: Visão do Produto e Tese de SaaS Acessível
tags: [produto, saas, negocio, licencas]
atualizado: 2026-12-28
---

# 01 — Visão do Produto e SaaS Barato

Voltar para [[00 - Home GFZ]].

## Problema Real
Plataformas consolidadas como **Wyscout** e **Hudl Sportscode** têm custo em dólar inviável para clubes de divisões de acesso (Série C, D, Estaduais, Base), analistas independentes e comentaristas no Brasil. O caminho alternativo atual (gravar YouTube no OBS + marcar horas manualmente no LongoMatch/planilhas) consome muito tempo humano.

## Tese Competitiva do GFZ
Ganhar no **baixo custo computacional** para oferecer uma plataforma web acessível (jogos gravados primeiro; transmissões ao vivo depois):
1. **Modelos 100% Apache 2.0 / MIT:** `RF-DETR-nano` em vez de YOLO Ultralytics (`AGPL-3.0`), eliminando risco de licença comercial cara ou abertura obrigatória do código-fonte.
2. **Menos inferências pesadas por minuto:** `frame_stride` configurável (ex: rodar detector a cada 3 frames enquanto `ByteTrack` propaga IDs em CPU).
3. **OCR sob demanda:** ler número da camisa apenas quando ocorre um evento de toque/posse (nunca em 22 jogadores em todos os frames).
4. **LLM barata e sem alucinação:** pré-agregação matemática em Python + JSON `tm-football-1.1` enxuto enviado à LLM com validador automático.

## Fases de Evolução
- **Fase 1 (Atual — PoC Offline):** Pipeline Python modular + SQLite + Analista UEFA Pro + benchmark na RTX 3050.
- **Fase 2 (MVP Web):** Backend FastAPI + fila assíncrona + player web com timeline clicável e revisão humana de `identity_uncertain`.
- **Fase 3 (Ao Vivo / Escala):** Stream HLS/RTMP, fine-tuning 4-classes próprio e quantização ONNX/INT8 ou WebGPU.

Relacionado: [[CONTEXT]], [[02 - Arquitetura Visao Computacional e LLM]], [[04 - Benchmark RTX 3050 e Economia de Custo]].
