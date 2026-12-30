from pathlib import Path

from gfz_scout.db import list_training_feedback
from gfz_scout.exporter import export_match_json
from gfz_scout.schema import (
    CoordinateSystem,
    FootballEvent,
    MatchTelemetryDocument,
    Point2D,
    QAStatus,
    VideoMeta,
)
from gfz_scout.training_feedback import (
    add_manual_touch_event,
    build_few_shot_examples,
    delete_touch_event,
    load_feedback_entries,
    record_feedback_entry,
    summarize_training_feedback,
)


def _base_doc(match_id: str = "m_train_01") -> MatchTelemetryDocument:
    return MatchTelemetryDocument(
        match_id=match_id,
        video=VideoMeta(file=f"{match_id}.mp4", fps=25.0),
        coordinate_system=CoordinateSystem(),
        events=[
            FootballEvent(
                event_id=f"{match_id}_evt_0001",
                frame=134,
                video_time_s=5.36,
                team="Team_A",
                player_jersey=None,
                player_role="outfield",
                event_group="possession",
                sub_event="touch",
                outcome="complete",
                start=Point2D(x=0.43, y=0.58),
                related_event_ids=[],
                qa=QAStatus(reviewed=False, flag="identity_uncertain"),
            )
        ],
    )


def test_add_and_delete_manual_touch_relinks_passes_chronologically():
    doc = _base_doc()

    # Human adds an earlier missed touch at 2.28s by Team_A #8
    doc2, added1 = add_manual_touch_event(
        doc,
        video_time_s=2.28,
        team="Team_A",
        player_jersey=8,
        player_role="outfield",
        x=0.44,
        y=0.66,
    )
    assert len(doc2.events) == 2
    assert doc2.events[0].event_id == added1.event_id
    assert doc2.events[0].frame == 57
    assert doc2.events[0].player_jersey == 8
    assert doc2.events[0].qa.reviewed is True
    assert doc2.events[0].qa.flag is None
    # Earlier Team_A touch followed by 5.36s Team_A touch becomes a completed pass!
    assert doc2.events[0].sub_event == "pass"
    assert doc2.events[0].outcome == "complete"
    assert doc2.events[1].related_event_ids == [doc2.events[0].event_id]

    # Human adds a late interception at 7.60s by Team_B #4
    doc3, added2 = add_manual_touch_event(
        doc2,
        video_time_s=7.60,
        team="Team_B",
        player_jersey=4,
        x=0.42,
        y=0.45,
    )
    assert len(doc3.events) == 3
    # Middle event (5.36s Team_A -> 7.60s Team_B) becomes incomplete pass
    assert doc3.events[1].sub_event == "pass"
    assert doc3.events[1].outcome == "incomplete"
    assert doc3.events[2].event_id == added2.event_id

    # Deleting the false-positive / late event restores middle event back to final touch
    doc4, removed = delete_touch_event(doc3, added2.event_id)
    assert removed is not None
    assert removed.event_id == added2.event_id
    assert len(doc4.events) == 2
    assert doc4.events[1].sub_event == "touch"
    assert doc4.events[1].outcome == "complete"


def test_feedback_jsonl_sqlite_table_summary_and_few_shot_builder(tmp_path: Path):
    fb_path = tmp_path / "training_feedback.jsonl"
    db_path = tmp_path / "palmeiras_scout.db"
    outputs_dir = tmp_path / "outputs"
    outputs_dir.mkdir()

    e1 = record_feedback_entry(
        fb_path,
        action="add_touch",
        match_id="m_train_01",
        event_id="m_train_01_manual_0057",
        frame=57,
        video_time_s=2.28,
        team="Team_A",
        player_jersey=8,
        player_role="outfield",
        sub_event="pass",
        outcome="complete",
        x=0.44,
        y=0.66,
        note="Volante dominou e conduziu no circulo central",
        db_path=db_path,
    )
    assert e1["feedback_id"] == 1
    record_feedback_entry(
        fb_path,
        action="add_touch",
        match_id="m_train_01",
        event_id="m_train_01_manual_0012",
        frame=12,
        video_time_s=0.48,
        team="Team_A",
        player_jersey=4,
        player_role="outfield",
        sub_event="pass",
        outcome="complete",
        x=0.17,
        y=0.52,
        db_path=db_path,
    )
    record_feedback_entry(
        fb_path,
        action="confirm_qa",
        match_id="m_train_01",
        event_id="m_train_01_evt_0001",
        frame=134,
        video_time_s=5.36,
        team="Team_A",
        player_jersey=10,
        player_role="outfield",
        sub_event="touch",
        outcome="complete",
        x=0.43,
        y=0.58,
        db_path=db_path,
    )

    entries = load_feedback_entries(fb_path)
    assert len(entries) == 3

    sqlite_rows = list_training_feedback(db_path, match_id="m_train_01")
    assert len(sqlite_rows) == 3
    assert sqlite_rows[0]["action"] == "confirm_qa"
    assert sqlite_rows[2]["note"] == "Volante dominou e conduziu no circulo central"

    # Export a human-reviewed match into outputs_dir so few-shot builder finds it
    reviewed_doc, _ = add_manual_touch_event(
        _base_doc("m_train_01"),
        video_time_s=2.28,
        team="Team_A",
        player_jersey=8,
        x=0.44,
        y=0.66,
    )
    export_match_json(reviewed_doc, outputs_dir / "m_train_01.json")

    summary = summarize_training_feedback(fb_path, outputs_dir=outputs_dir)
    assert summary["total_entries"] == 3
    assert summary["added_touches"] == 2
    assert summary["deleted_false_positives"] == 0
    assert summary["confirmed_identities"] == 1
    assert summary["verified_matches_count"] == 1
    assert summary["recommended_min_touch_frames"] == 2

    examples = build_few_shot_examples(outputs_dir, exclude_match_id="other_match")
    assert len(examples) == 1
    assert examples[0]["match_id"] == "m_train_01"
