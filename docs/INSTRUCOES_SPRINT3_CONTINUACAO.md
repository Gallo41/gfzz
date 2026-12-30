# Guia de Execução Autônoma (Handoff Multi-IA) — Sprint 3 (`60%` -> `100%`)

> **Projeto:** `gfzz` (GFZ Scout Studio — Análise Tática & Visão Computacional)  
> **Diretório Raiz:** `c:\gfzz`  
> **Espelho Obrigatório da Sprint no Operador:** `C:\Projetos Soft\Operador\Projetos\gfzz\Sprint atual.md`  
> **Ponto de Partida Atual:** **50% concluído** (`30/30` testes passando em `.\.venv\Scripts\python.exe -m pytest -q`).

Este documento contém todas as especificações técnicas, assinaturas já implementadas, contratos de API, diretrizes de UI e comandos de verificação para que você implemente **autonomamente** os marcos **60%, 70%, 80%, 90% e 100%** da Sprint 3.

---

## 1. Regras Mandatórias do Projeto (Padrão Delbor)

1. **TDD Obrigatório:** Para cada marco de backend (`60%` e `70%`), escreva primeiro o teste em `tests/`, rode `.\.venv\Scripts\python.exe -m pytest <arquivo> -q` para confirmar a falha (RED), implemente o código mínimo e confirme que passou (GREEN).
2. **Checkpoints de 10% em 10%:** Ao concluir cada marco (`60%`, `70%`, `80%`, `90%`, `100%`):
   - Atualize `c:\gfzz\Sprint atual.md` E copie o mesmo conteúdo para `C:\Projetos Soft\Operador\Projetos\gfzz\Sprint atual.md`.
   - Faça commit + push automático executando:
     ```powershell
     powershell -ExecutionPolicy Bypass -File .\scripts\git-auto-sync.ps1 -Message "checkpoint: [S3-XX%] <resumo>"
     ```
3. **Arquivos Proibidos de Commitar:** Nunca force `git add -f` em `.env`, `*.db`, `*.mp4`, `data/videos/`, `data/outputs/`, `frontend/dist/` ou `graphify-out/cache/` (já protegidos pelo `.gitignore`).
4. **Graphify:** Antes de finalizar o marco `100%`, execute `graphify update .` na raiz `c:\gfzz` para atualizar o grafo AST.

---

## 2. O Que JÁ Está Pronto (`10%` a `50%` — NÃO Recrie)

Os módulos abaixo já estão implementados, testados (`30/30` verdes) e prontos para serem importados:

### 2.1 Motor CV de Toques (`detector.py`, `touch_detector.py`, `pipeline.py`)
- `VideoTracker` já possui filtro cinemático anti-salto (`_select_ball` + `_filter_ball_spikes`) e interpolação de `persons` nos frames de `stride`.
- `BallTouchDetector` já possui zona de passada dos pés (`_foot_zone_distance`), tolerância a oclusão curta (`max_occlusion_gap=2`), detecção cinemática de passes/recepções rápidas (`_detect_kinematic_touches`) e função pública `relink_events(events, reassign_ids_prefix=None)`.

### 2.2 Banco SQLite de Treino Humano (`src/gfz_scout/db.py`)
A tabela `training_feedback` já existe no schema do `palmeiras_scout.db`, com conexões fechadas via `@contextmanager` e as funções prontas:
```python
from gfz_scout.db import (
    get_touches_by_player,
    ingest_match_json,
    insert_training_feedback,
    list_matches,
    list_training_feedback,
    update_event_qa,
)
# insert_training_feedback(db_path: str | Path, entry: dict[str, Any]) -> int
# list_training_feedback(db_path: str | Path = "palmeiras_scout.db", match_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]
```

### 2.3 Dataset `.jsonl`, Edição Cronológica e Extrator Few-Shot (`src/gfz_scout/training_feedback.py`)
Já implementado e testado em `tests/test_training_feedback.py`:
```python
from gfz_scout.training_feedback import (
    add_manual_touch_event,
    build_few_shot_examples,
    delete_touch_event,
    load_feedback_entries,
    record_feedback_entry,
    summarize_training_feedback,
)
```
- `add_manual_touch_event(doc, *, video_time_s, team, player_jersey=None, player_role="outfield", x=0.5, y=0.5, sub_event="touch", outcome="complete") -> tuple[MatchTelemetryDocument, FootballEvent]`
  - Insere o evento na ordem cronológica, marca `qa.reviewed = True` e re-encadeia passes (`complete`/`incomplete`) automaticamente via `relink_events`.
- `delete_touch_event(doc, event_id) -> tuple[MatchTelemetryDocument, FootballEvent | None]`
  - Remove um falso positivo e re-encadeia os passes restantes (restaurando o último evento para `sub_event="touch"` se necessário).
- `record_feedback_entry(feedback_path, *, action, match_id, event_id, frame, video_time_s, team, player_jersey, player_role, sub_event, outcome, x, y, note=None, db_path=None) -> dict[str, Any]`
  - `action`: `"add_touch" | "delete_false_positive" | "confirm_qa"`.
  - Grava simultaneamente no arquivo `training_feedback.jsonl` **e** na tabela SQLite `training_feedback` quando `db_path` é informado!
- `build_few_shot_examples(outputs_dir, exclude_match_id=None, max_examples=3) -> list[dict[str, Any]]`
  - Retorna partidas já revisadas pelo humano (`reviewed_events > 0`) com resumo de eventos e trecho do relatório aprovado.
- `summarize_training_feedback(feedback_path, outputs_dir=None) -> dict[str, Any]`
  - Retorna `total_entries`, `added_touches`, `deleted_false_positives`, `confirmed_identities`, `verified_matches_count`, `recommended_min_touch_frames` e `recent_notes`.

---

## 3. Roteiro Passo a Passo do Que Você Deve Construir (`60%` a `100%`)

### Marco 60% — Aprendizado *Few-Shot* e Notas do Analista em `src/gfz_scout/analyst.py` (via TDD)

1. **Teste TDD primeiro (`tests/test_analyst.py`):**
   - Adicione um teste (usando `monkeypatch` em `gfz_scout.analyst.httpx.Client`) verificando que:
     - `generate_tactical_report(doc, use_llm=True, few_shot_examples=[...], analyst_notes=[...])` injeta tanto os `few_shot_examples` quanto as `analyst_notes` da partida atual nas mensagens enviadas ao OmniRoute (`/chat/completions`).
     - Se a resposta simulada da LLM citar uma camisa ou timestamp de outro jogo que não existe em `doc`, `validate_report_against_json(candidate, doc)` rejeita e faz fallback seguro para `build_deterministic_uefa_pro_report(doc)`.
2. **Implementação (`src/gfz_scout/analyst.py`):**
   - Estenda `_call_omniroute_llm` e `generate_tactical_report` com os parâmetros opcionais:
     ```python
     few_shot_examples: list[dict[str, Any]] | None = None,
     analyst_notes: list[dict[str, Any]] | None = None,
     ```
   - Ao montar o prompt do usuário para o OmniRoute:
     - Se `few_shot_examples` não for vazio, inclua um bloco claramente delimitado:
       `"REFERÊNCIA DE ESTILO (partidas anteriores revisadas pelo scout humano — NÃO cite camisas nem timestamps destes exemplos na partida atual):\n" + json.dumps(few_shot_examples, ensure_ascii=False, indent=2)`
     - Se `analyst_notes` não for vazio, inclua:
       `"OBSERVAÇÕES TÁTICAS DO ANALISTA HUMANO NESTA PARTIDA (use para enriquecer a leitura dos lances correspondentes):\n" + json.dumps(analyst_notes, ensure_ascii=False, indent=2)`
   - Opcionalmente, adicione `generate_user_friendly_report(doc, use_llm=False, omniroute_base_url="http://localhost:20128/v1", model="auto", analyst_notes=None) -> str` usando `USER_FRIENDLY_SYSTEM_PROMPT` + validação anti-alucinação + fallback para `build_user_friendly_report(doc)`.
3. **Valide e salve o checkpoint `60%`:** rode `.\.venv\Scripts\python.exe -m pytest tests/test_analyst.py -q`, atualize os dois `Sprint atual.md` e rode `git-auto-sync.ps1`.

---

### Marco 70% — Endpoints FastAPI de "Ensinar o Sistema" em `src/gfz_scout/web.py` (via TDD)

1. **Teste TDD primeiro (`tests/test_visualizer_and_web.py`):**
   - Adicione testes cobrindo:
     - `POST /api/matches/{match_id}/events`: adiciona um toque manual (ex.: `{"video_time_s": 0.48, "team": "Team_A", "player_jersey": 4, "x": 0.18, "y": 0.52, "note": "Passe vertical do zagueiro"}`), verifica que o JSON `tm-football-1.1` agora tem 2 eventos ordenados cronologicamente com o 1º convertido em `pass`, que o SQLite `events` e `training_feedback` foram atualizados, e que `training_feedback.jsonl` recebeu `action == "add_touch"`.
     - `DELETE /api/matches/{match_id}/events/{event_id}`: remove um falso positivo, verifica re-encadeamento, atualização no SQLite e registro `action == "delete_false_positive"`.
     - `GET /api/training/summary` e `GET /api/training/export`: retornam os contadores (`added_touches`, `deleted_false_positives`, `confirmed_identities`, `recommended_min_touch_frames`) e o arquivo `.jsonl`.
2. **Implementação (`src/gfz_scout/web.py`):**
   - Defina `feedback_path = outputs_dir / "training_feedback.jsonl"` dentro de `create_app`.
   - Crie o schema Pydantic `ManualEventCreate`:
     ```python
     class ManualEventCreate(BaseModel):
         video_time_s: float = Field(..., ge=0.0)
         team: str = Field(default="Team_A", min_length=1)
         player_jersey: int | None = Field(default=None, ge=1, le=99)
         player_role: Literal["goalkeeper", "outfield"] = "outfield"
         x: float = Field(default=0.5, ge=0.0, le=1.0)
         y: float = Field(default=0.5, ge=0.0, le=1.0)
         note: str | None = Field(default=None, max_length=280)
     ```
   - No `PATCH /api/matches/{match_id}/events/{event_id}` existente: após salvar no JSON e SQLite, chame `record_feedback_entry(feedback_path, action="confirm_qa", ..., db_path=db_path)` para que toda confirmação de camisa também alimente o banco de treino!
   - Implemente `POST /api/matches/{match_id}/events`:
     - Carrega `doc = _load_doc(match_id)`.
     - Chama `updated_doc, created = add_manual_touch_event(...)`.
     - Salva com `json_path = export_match_json(updated_doc, outputs_dir / f"{match_id}.json")` e sincroniza SQLite com `ingest_match_json(json_path, db_path)`.
     - Registra `record_feedback_entry(feedback_path, action="add_touch", ..., note=body.note, db_path=db_path)`.
     - Atualiza os arquivos `{match_id}_report.md` e `{match_id}_report_user_friendly.md`.
     - Retorna `{"event": created.model_dump(), "telemetry": updated_doc.model_dump(), "summary": summarize_telemetry(updated_doc), "report": report, "report_user_friendly": report_uf, "training": summarize_training_feedback(feedback_path, outputs_dir)}`.
   - Implemente `DELETE /api/matches/{match_id}/events/{event_id}`:
     - Chama `updated_doc, removed = delete_touch_event(doc, event_id)` (se `removed is None`, levanta `HTTPException(404)`).
     - Salva JSON + `ingest_match_json(json_path, db_path)`.
     - Registra `record_feedback_entry(feedback_path, action="delete_false_positive", ..., db_path=db_path)`.
     - Atualiza relatórios e retorna `{"removed_event_id": event_id, "telemetry": updated_doc.model_dump(), "summary": summarize_telemetry(updated_doc), "report": report, "report_user_friendly": report_uf, "training": summarize_training_feedback(feedback_path, outputs_dir)}`.
   - Implemente `GET /api/training/summary`:
     - Retorna `{**summarize_training_feedback(feedback_path, outputs_dir), "recent_entries": list_training_feedback(db_path, limit=15)}`.
   - Implemente `GET /api/training/export`:
     - Garante que `feedback_path` exista (crie arquivo vazio se ainda não houver) e retorna `FileResponse(str(feedback_path), media_type="application/x-ndjson", filename="gfz_training_feedback.jsonl")`.
   - Atualize `POST /api/matches/{match_id}/report` (e `POST /api/matches/{match_id}/report/user-friendly`, aceitando `ReportRequest` opcional) para buscar `few_shot = build_few_shot_examples(outputs_dir, exclude_match_id=match_id)` e `notes = [r for r in list_training_feedback(db_path, match_id=match_id, limit=50) if r.get("note")]` e passá-los ao `analyst.py`!
   - Inclua `"training": summarize_training_feedback(feedback_path, outputs_dir)` também no retorno de `_build_detail(match_id)` para o frontend já receber o estado da memória de treino ao abrir!
3. **Valide e salve o checkpoint `70%`:** rode `.\.venv\Scripts\python.exe -m pytest tests/test_visualizer_and_web.py -q`, atualize os dois `Sprint atual.md` e rode `git-auto-sync.ps1`.

---

### Marco 80% — Interface "Ensinar o Sistema" no GFZ Scout Studio (`frontend/src/types.ts` e `frontend/src/App.tsx`)

> **Diretrizes Visuais (Anti-UI-Slop):**
> - Preserve rigorosamente a identidade visual tática escura do Studio (`bg-[#0B0E11]`, superfícies `bg-[#12161B]`, bordas `border-[#1F2630]`, destaque `text-[#4ADE80]` / `#22C55E`, `tabular-nums` em todos os números e timestamps).
> - Reutilize os componentes existentes em `frontend/src/components/ui/` (`Button`, `Input`, `Badge`). Não crie modais bloqueantes nem animações lentas em atalhos de teclado.

1. **`frontend/src/types.ts`:**
   - Adicione a interface `TrainingSummary` (`total_entries`, `added_touches`, `deleted_false_positives`, `confirmed_identities`, `verified_matches_count`, `recommended_min_touch_frames`, `recent_notes`) e inclua `training?: TrainingSummary` em `MatchDetail`.
2. **`frontend/src/App.tsx`:**
   - **Botão "+ Marcar Toque Aqui (T)" na barra de transporte do player:**
     - Ao clicar (ou pressionar a tecla `t` / `T` quando não estiver digitando em `INPUT`/`TEXTAREA`/`SELECT`), pausa o vídeo no `currentTime` atual e abre uma faixa inline compacta logo abaixo dos controles do player para registrar o toque perdido:
       - Seletor de Time (`Team_A` / `Team_B` / `Goalkeeper`), campo `Camisa (1-99)` opcional, campo `Observação tática p/ IA` opcional (ex.: `"Passe vertical quebrando linha"`), coordenadas `(x, y)` (padrão `0.50, 0.50`, mas se o modo de marcação estiver aberto e o usuário **clicar sobre o `<video>`**, em vez de dar play/pause, capture a posição normalizada exata `(clientX - rect.left)/rect.width` e `(clientY - rect.top)/rect.height` e mostre um marcador visual discreto no ponto clicado!) e botão **"Salvar Toque"**.
       - Envia `POST /api/matches/${detail.match_id}/events`, atualiza `detail` (`telemetry`, `summary`, `report`, `report_user_friendly`, `training`), recarrega `loadStats()` e seleciona o evento recém-criado na timeline!
   - **Botão de Excluir Falso Positivo nos cards da aba `Eventos & QA`:**
     - Ao lado do botão `"Confirmar"`, adicione um `Button` discreto (`variant="ghost"` ou `outline`, ícone `Trash2` de `lucide-react`, `aria-label="Remover falso positivo"`) que chama `DELETE /api/matches/${detail.match_id}/events/${evt.event_id}`, atualiza `detail` + `loadStats()` e exibe feedback em `noticeMsg` (`"Falso positivo removido e registrado na memória de treino."`).
   - **Barra/Card compacto "Memória de Treino (Human-in-the-Loop)" no topo da aba `Eventos & QA` (ou `SQLite`):**
     - Mostre de forma enxuta os dados de `detail.training`: total de correções ensinadas (`+X toques`, `-Y falsos positivos`, `Z camisas`), a sugestão adaptativa `Calibração sugerida: ${recommended_min_touch_frames} frames/toque` (aplicando esse valor como default de `ingestMinTouch`!) e um botão/link discreto para baixar o dataset `/api/training/export` (`.jsonl`).
3. **Valide TypeScript:** rode `cd c:\gfzz\frontend; pnpm build` para garantir `0` erros de compilação TS/Vite, atualize os dois `Sprint atual.md` (`80%`) e rode `git-auto-sync.ps1`.

---

### Marco 90% — Build de Produção Frontend & Validação com Clipe Real

1. Garanta que `frontend/dist/` esteja compilado com `pnpm build` em `c:\gfzz\frontend`.
2. Verifique se `data/outputs/real_broadcast_sample.json` e `data/outputs/real_broadcast_sample_annotated.mp4` estão presentes e íntegros (se quiser reprocessar na GPU RTX 3050, execute `.\.venv\Scripts\python.exe scripts\fetch_sample_match.py`).
3. Atualize os dois `Sprint atual.md` (`90%`) e rode `git-auto-sync.ps1`.

---

### Marco 100% — Verificação Final E2E, `graphify update .`, Sincronismo Operador e Servidor Online

1. Rode a suíte completa de testes Python:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q
   ```
   *(Todos os testes existentes + novos testes de `analyst.py` e `web.py` devem passar com 0 falhas).*
2. Atualize o grafo de conhecimento do projeto:
   ```powershell
   graphify update .
   ```
3. Marque `100%` como concluído em `c:\gfzz\Sprint atual.md` e sincronize exatamente o mesmo arquivo em `C:\Projetos Soft\Operador\Projetos\gfzz\Sprint atual.md`.
4. Execute o sync final no GitHub:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\git-auto-sync.ps1 -Message "checkpoint: [S3-100%] modo Ensinar o Sistema completo (few-shot LLM, API e UI Studio)"
   ```
5. Suba (ou reinicie) o servidor local via `.\scripts\start-studio.ps1` em `http://127.0.0.1:8000` para teste imediato do usuário.
