import json
import pytest
from pydantic import ValidationError

from gfz_scout.schema import (
    CoordinateSystem,
    FootballEvent,
    MatchTelemetryDocument,
    Point2D,
    QAStatus,
    VideoMeta,
)


def test_schema_validates_full_tm_football_1_1_document():
    doc = MatchTelemetryDocument(
        match_id="palmeiras_demo_001",
        video=VideoMeta(file="demo_palmeiras_poc.mp4", fps=30.0),
        coordinate_system=CoordinateSystem(name="normalized_image", x_range=[0.0, 1.0], y_range=[0.0, 1.0]),
        events=[
            FootballEvent(
                event_id="evt_0001",
                frame=45,
                video_time_s=1.5,
                team="Team_A",
                player_jersey=None,
                player_role="outfield",
                event_group="possession",
                sub_event="touch",
                outcome="complete",
                start=Point2D(x=0.42, y=0.61),
                related_event_ids=[],
                qa=QAStatus(reviewed=False, flag="identity_uncertain"),
            ),
            FootballEvent(
                event_id="evt_0002",
                frame=72,
                video_time_s=2.4,
                team="Team_A",
                player_jersey=10,
                player_role="goalkeeper",
                event_group="possession",
                sub_event="pass",
                outcome="complete",
                start=Point2D(x=0.08, y=0.50),
                related_event_ids=["evt_0001"],
                qa=QAStatus(reviewed=False, flag=None),
            ),
        ],
    )

    payload = json.loads(doc.model_dump_json())
    assert payload["schema_version"] == "tm-football-1.1"
    assert payload["match_id"] == "palmeiras_demo_001"
    assert payload["video"] == {"file": "demo_palmeiras_poc.mp4", "fps": 30.0}
    assert payload["coordinate_system"]["origin"] == "top_left"
    assert len(payload["events"]) == 2
    assert payload["events"][0]["player_jersey"] is None
    assert payload["events"][0]["qa"] == {"reviewed": False, "flag": "identity_uncertain"}
    assert payload["events"][1]["player_jersey"] == 10
    assert payload["events"][1]["related_event_ids"] == ["evt_0001"]


def test_schema_rejects_invalid_player_role_and_out_of_bounds_coordinates():
    with pytest.raises(ValidationError):
        FootballEvent(
            event_id="evt_bad_role",
            frame=10,
            video_time_s=0.33,
            team="Team_A",
            player_jersey=7,
            player_role="referee",  # type: ignore[arg-type]
            event_group="possession",
            sub_event="touch",
            outcome="complete",
            start=Point2D(x=0.5, y=0.5),
            related_event_ids=[],
            qa=QAStatus(reviewed=False, flag=None),
        )

    with pytest.raises(ValidationError):
        Point2D(x=1.25, y=0.5)


def test_schema_rejects_invalid_jersey_number():
    with pytest.raises(ValidationError):
        FootballEvent(
            event_id="evt_bad_jersey",
            frame=10,
            video_time_s=0.33,
            team="Team_B",
            player_jersey=150,
            player_role="outfield",
            event_group="possession",
            sub_event="touch",
            outcome="complete",
            start=Point2D(x=0.5, y=0.5),
            related_event_ids=[],
            qa=QAStatus(reviewed=False, flag=None),
        )
