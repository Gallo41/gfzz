from gfz_scout.analyst import (
    generate_tactical_report,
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

