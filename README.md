# GFZ (`gfzz`) — Análise Tática & Scout de Futebol com Baixo Custo Computacional

Protótipo offline em Python (**Fase 1 PoC**) de um futuro SaaS Web acessível para **treinadores/analistas de clubes pequenos** (Série C, D, Estaduais, Base) e **comentaristas independentes**.

## Por que este projeto é diferente?
- **100% comercialmente seguro:** `RF-DETR-nano` (**Apache 2.0**), `ByteTrack` (`trackers`, MIT), `Supervision` (MIT), `OpenCV` (Apache 2.0) e `scikit-learn` (BSD) — sem YOLO Ultralytics (`AGPL-3.0`).
- **Baixo processamento:** `FP16` com fallback automático para CPU em OOM, `frame_stride` configurável (ex: 1 a cada 3 frames), OCR acionado sob demanda e pré-agregação determinística antes da LLM.
- **Zero alucinação:** nunca adivinha camisa ilegível (`player_jersey: null` + `qa.flag = "identity_uncertain"`) e valida o relatório UEFA Pro contra o JSON `tm-football-1.1`.

## Abrir o GFZ Scout Studio (Interface Web Interativa)
```powershell
powershell -ExecutionPolicy Bypass -File ./scripts/start-studio.ps1
```
O script compila o frontend (se necessário), baixa e analisa um clipe real de transmissão (`08fd33_0.mp4`, 8s em H.264 `yuv420p`) na GPU local e abre o servidor em **`http://127.0.0.1:8000`**.

No estúdio você pode:
- Assistir ao vídeo real com **Visão IA** (elipses nos pés por time/goleiro/árbitro, `#ID` ByteTrack, bola e anel de toque) ou alternar para **Vídeo Original**.
- Pular para qualquer lance pela **timeline** ou pelo **mapa 2D do campo** (`Space` play/pause, `[` e `]` passo frame a frame).
- Confirmar manualmente o número da camisa em lances `identity_uncertain` (atualiza JSON `tm-football-1.1`, SQLite e relatório UEFA Pro na hora).
- Enviar qualquer `.mp4` próprio ou link curto do YouTube testando `frame_stride` `1× / 2× / 3×`.

## Como rodar via CLI (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# Gerar clipe de teste sintético
.\.venv\Scripts\python.exe scripts/generate_demo_clip.py --output data/videos/demo_palmeiras_poc.mp4

# Rodar pipeline completo (JSON tm-football-1.1 + SQLite + Relatório UEFA Pro)
.\.venv\Scripts\python.exe -m gfz_scout.pipeline `
  --video data/videos/demo_palmeiras_poc.mp4 `
  --match-id palmeiras_demo_001 `
  --output-json data/outputs/palmeiras_demo_001.json `
  --db data/outputs/palmeiras_scout.db `
  --output-report data/outputs/palmeiras_demo_001_report.md `
  --frame-stride 3

# Testes unitários e E2E
.\.venv\Scripts\pytest.exe -v
```

## Abrir no Obsidian (Vault Colaborativo)
No Obsidian, clique em **Open folder as vault** e selecione a raiz clonada `gfzz/`. Comece por `docs/obsidian/00 - Home GFZ.md`.

## Estrutura
- `CONTEXT.md` — visão de negócio, mercado brasileiro, licenças e armadilhas técnicas.
- `docs/obsidian/` — vault compartilhado do trio (**G · F · Z**).
- `src/gfz_scout/` — módulos do pipeline CV + SQLite + Analista UEFA Pro.
- `tests/` — suíte TDD (`pytest`).
- `examples/` — exemplo real de JSON `tm-football-1.1` e relatório tático.
