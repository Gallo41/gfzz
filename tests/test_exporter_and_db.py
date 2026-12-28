import json
from pathlib import Path

from gfz_scout.db import get_touches_by_player, get_uncertain_events, ingest_match_json
from gfz_scout.exporter import export_match_json
from gfz_scout.schema import (
    CoordinateSystem,
    FootballEvent,
    MatchTelemetryDocument,
    Point2D,
    QAStatus,
    VideoMeta,
)


def _sample_doc(match_id: str) -> MatchTelemetryDocument:
    return MatchTelemetryDocument(
        match_id=match_id,
        video=VideoMeta(file=f"{match_id}.mp4", fps=30.0),
        coordinate_system=CoordinateSystem(),
        events=[
            FootballEvent(
                event_id=f"{match_id}_evt_0001",
                frame=30,
                video_time_s=1.0,
                team="Team_A",
                player_jersey=10,
                player_role="outfield",
                event_group="possession",
                sub_event="pass",
                outcome="complete",
                start=Point2D(x=0.55, y=0.48),
                related_event_ids=[],
                qa=QAStatus(reviewed=False, flag=None),
            ),
            FootballEvent(
                event_id=f"{match_id}_evt_0002",
                frame=75,
                video_time_s=2.5,
                team="Team_A",
                player_jersey=None,
                player_role="goalkeeper",
                event_group="possession",
                sub_event="touch",
                outcome="complete",
                start=Point2D(x=0.07, y=0.50),
                related_event_ids=[f"{match_id}_evt_0001"],
                qa=QAStatus(reviewed=False, flag="identity_uncertain"),
            ),
        ],
    )


def test_export_and_idempotent_sqlite_ingestion(tmp_path: Path):
    db_path = tmp_path / "palmeiras_scout.db"
    j1 = tmp_path / "m1.json"
    j2 = tmp_path / "m2.json"

    export_match_json(_sample_doc("match_001"), j1)
    export_match_json(_sample_doc("match_002"), j2)

    raw = json.loads(j1.read_text(encoding="utf-8"))
    assert raw["schema_version"] == "tm-football-1.1"
    assert raw["events"][1]["player_jersey"] is None

    # Ingest match_001 twice -> must remain idempotent.
    assert ingest_match_json(j1, db_path) == 2
    assert ingest_match_json(j1, db_path) == 2
    # Ingest second clip -> accumulates totals.
    assert ingest_match_json(j2, db_path) == 2

    totals = get_touches_by_player(db_path)
    by_key = {(row["team"], row["player_jersey"]): row["total_touches"] for row in totals}
    assert by_key[("Team_A", 10)] == 2
    assert by_key[("Team_A", None)] == 2

    uncertain = get_uncertain_events(db_path)
    assert len(uncertain) == 2
    assert all(row["qa_flag"] == "identity_uncertain" for row in uncertain)
