from gfz_scout.analyst import (
    USER_FRIENDLY_SYSTEM_PROMPT,
    generate_tactical_report,
    generate_user_friendly_report,
    summarize_telemetry,
    validate_report_against_json,
)
from gfz_scout.schema import (
    CoordinateSystem,
    FootballEvent,
    MatchTelemetryDocument,
    Point2D,
    QAStatus,
    VideoMeta,
)


def _doc() -> MatchTelemetryDocument:
    return MatchTelemetryDocument(
        match_id="palmeiras_clip_42",
        video=VideoMeta(file="clip42.mp4", fps=30.0),
        coordinate_system=CoordinateSystem(),
        events=[
            FootballEvent(
                event_id="e1",
                frame=30,
                video_time_s=1.0,
                team="Team_A",
                player_jersey=21,
                player_role="goalkeeper",
                event_group="possession",
                sub_event="pass",
                outcome="complete",
                start=Point2D(x=0.06, y=0.50),
                related_event_ids=[],
                qa=QAStatus(reviewed=False, flag=None),
            ),
            FootballEvent(
                event_id="e2",
                frame=90,
                video_time_s=3.0,
                team="Team_A",
                player_jersey=None,
                player_role="outfield",
                event_group="possession",
                sub_event="touch",
                outcome="complete",
                start=Point2D(x=0.78, y=0.35),
                related_event_ids=["e1"],
                qa=QAStatus(reviewed=False, flag="identity_uncertain"),
            ),
        ],
    )


def test_deterministic_uefa_pro_report_respects_anti_hallucination_rules():
    doc = _doc()
    summary = summarize_telemetry(doc)
    assert summary["totals"]["shots"] == 0
    assert summary["totals"]["goals"] == 0
    assert summary["totals"]["uncertain_events"] == 1
    assert summary["teams"]["Team_A"]["touches"] == 2

    report = generate_tactical_report(doc, use_llm=False)
    assert "Resumo dos Eventos" in report
    assert "Comportamento por Setor/Função" in report
    assert "Lacunas de Dados" in report
    assert "1.0s" in report or "1.00s" in report
    assert "3.0s" in report or "3.00s" in report
    assert "identity_uncertain" in report
    assert "não pôde ser confirmada" in report.lower()
    assert "Finalizações: 0" in report or "finalizações: 0" in report.lower()
    assert "Gols: 0" in report or "gols: 0" in report.lower()

    issues = validate_report_against_json(report, doc)
    assert issues == []


def test_validator_flags_invented_jersey_or_timestamp():
    doc = _doc()
    hallucinated = (
        "## Resumo dos Eventos\n"
        "O camisa 99 fez um gol aos 12.50s.\n"
        "## Comportamento por Setor/Função\nOK\n"
        "## Lacunas de Dados\nNenhuma.\n"
    )
    issues = validate_report_against_json(hallucinated, doc)
    assert any("99" in msg for msg in issues)
    assert any("12.50" in msg or "12.5" in msg for msg in issues)


def _install_fake_httpx_client(monkeypatch, content: str, captured: list[dict]):
    import gfz_scout.analyst as analyst_mod

    class _FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"choices": [{"message": {"content": content}}]}

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url: str, json: dict):
            captured.append({"url": url, "payload": json})
            return _FakeResp()

    monkeypatch.setattr(analyst_mod.httpx, "Client", _FakeClient)


def test_llm_report_injects_human_few_shot_examples_and_notes(monkeypatch):
    captured: list[dict] = []
    valid_reply = (
        "## Resumo dos Eventos\n"
        "Aos 1.00s o camisa 21 iniciou passe curto e aos 3.00s houve recepção no ataque.\n"
        "## Comportamento por Setor/Função\n"
        "Saída limpa desde o goleiro até o terço ofensivo.\n"
        "## Lacunas de Dados\n"
        "O lance em 3.00s possui autoria individual incerta.\n"
    )
    _install_fake_httpx_client(monkeypatch, valid_reply, captured)

    doc = _doc()
    few_shot = [
        {
            "match_id": "reviewed_prev_match",
            "reviewed_events": 3,
            "total_events": 3,
            "events": [{"video_time_s": 4.2, "team": "Team_B", "player_jersey": 8}],
            "approved_report": "Exemplo aprovado pelo scout humano.",
        }
    ]
    notes = [{"video_time_s": 1.0, "note": "Goleiro quebrou a primeira linha de pressão"}]

    report = generate_tactical_report(
        doc,
        use_llm=True,
        few_shot_examples=few_shot,
        analyst_notes=notes,
    )
    assert "camisa 21" in report
    assert len(captured) == 1
    user_msg = captured[0]["payload"]["messages"][1]["content"]
    assert "REFERÊNCIA DE ESTILO" in user_msg
    assert "reviewed_prev_match" in user_msg
    assert "OBSERVAÇÕES TÁTICAS DO ANALISTA HUMANO" in user_msg
    assert "Goleiro quebrou a primeira linha de pressão" in user_msg


def test_llm_report_falls_back_when_leaking_few_shot_jersey_or_timestamp(monkeypatch):
    captured: list[dict] = []
    leaked_reply = (
        "## Resumo dos Eventos\n"
        "Aos 4.20s o camisa 8 dominou com calma.\n"
        "## Comportamento por Setor/Função\n"
        "Construção apoiada.\n"
        "## Lacunas de Dados\n"
        "Nenhuma.\n"
    )
    _install_fake_httpx_client(monkeypatch, leaked_reply, captured)

    doc = _doc()
    few_shot = [
        {
            "match_id": "reviewed_prev_match",
            "events": [{"video_time_s": 4.2, "team": "Team_B", "player_jersey": 8}],
        }
    ]
    report = generate_tactical_report(doc, use_llm=True, few_shot_examples=few_shot)
    assert "camisa 8" not in report.lower()
    assert "4.20s" not in report
    assert "identity_uncertain" in report
    assert validate_report_against_json(report, doc) == []


def test_user_friendly_llm_report_uses_friendly_prompt_and_guards_hallucinations(monkeypatch):
    captured: list[dict] = []
    _install_fake_httpx_client(
        monkeypatch,
        "O goleiro camisa 21 iniciou a jogada aos 1.00s e a bola chegou ao ataque aos 3.00s.",
        captured,
    )
    doc = _doc()
    report = generate_user_friendly_report(
        doc,
        use_llm=True,
        analyst_notes=[{"video_time_s": 1.0, "note": "Saída calma sob pressão"}],
    )
    assert "camisa 21" in report
    assert captured[0]["payload"]["messages"][0]["content"] == USER_FRIENDLY_SYSTEM_PROMPT
    assert "Saída calma sob pressão" in captured[0]["payload"]["messages"][1]["content"]
