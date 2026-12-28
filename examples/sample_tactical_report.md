# Análise Tática e de Scout (UEFA Pro) — `palmeiras_sample_uefa_demo`

- **Vídeo:** `melhores_momentos_demo.mp4` (30.00 FPS) | **Schema:** `tm-football-1.1`

## Resumo dos Eventos
- **Total de eventos/toques registrados:** 4
- **Passes registrados:** 2 completos / 1 incompletos
- **Finalizações: 0** | **Gols: 0**

### Team_A
- Total de toques/eventos no time: **3**
  - Camisa 10: 1 evento(s)
  - Camisa 21: 1 evento(s)
  - **1 evento(s) com `player_jersey: null` / `identity_uncertain`**: contabilizados no total do time, porém a autoria individual não pôde ser confirmada no vídeo.
### Team_B
- Total de toques/eventos no time: **1**
  - **1 evento(s) com `player_jersey: null` / `identity_uncertain`**: contabilizados no total do time, porém a autoria individual não pôde ser confirmada no vídeo.

### Linha do Tempo de Lances
- `1.50s` (frame 45, `evt_0001`): **Team_A** — camisa 21, função `goalkeeper`, `possession/pass` (complete) em (`x=0.08`, `y=0.50`).
- `3.50s` (frame 105, `evt_0002`): **Team_A** — autoria individual não confirmada (`player_jersey: null`), função `outfield`, `possession/pass` (complete) em (`x=0.28`, `y=0.38`).
- `5.50s` (frame 165, `evt_0003`): **Team_A** — camisa 10, função `outfield`, `possession/pass` (incomplete) em (`x=0.61`, `y=0.54`).
- `7.00s` (frame 210, `evt_0004`): **Team_B** — autoria individual não confirmada (`player_jersey: null`), função `outfield`, `possession/touch` (complete) em (`x=0.79`, `y=0.41`).

## Comportamento por Setor/Função
- **Goleiro (`goalkeeper`):** 1 evento(s) (`1.50s`).
- **Linha defensiva / terço inicial (`outfield`, `x < 0.33`):** 1 evento(s) (`3.50s`).
- **Meio / construção (`outfield`, `0.33 <= x <= 0.66`):** 1 evento(s) (`5.50s`).
- **Setor ofensivo / terço final (`outfield`, `x > 0.66`):** 1 evento(s) (`7.00s`).

## Lacunas de Dados
**2 evento(s)** exigem revisão humana por autoria incerta (`identity_uncertain`):
- `evt_0002` em `3.50s` — **Team_A** (`outfield`, `qa.flag: "identity_uncertain"`) — autoria individual não pôde ser confirmada no vídeo.
- `evt_0004` em `7.00s` — **Team_B** (`outfield`, `qa.flag: "identity_uncertain"`) — autoria individual não pôde ser confirmada no vídeo.
