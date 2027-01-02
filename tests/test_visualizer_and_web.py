from pathlib import Path
import json

import av
import cv2
import numpy as np
from fastapi.testclient import TestClient

from gfz_scout.db import get_touches_by_player, ingest_match_json, update_event_qa
from gfz_scout.detector import RawDetection, TrackedFrame, TrackedPerson
from gfz_scout.exporter import export_match_json
from gfz_scout.schema import (
    CoordinateSystem,
    FootballEvent,
    MatchTelemetryDocument,
    Point2D,
    QAStatus,
    VideoMeta,
)
from gfz_scout.visualizer import render_annotated_video
from gfz_scout.web import create_app


def _write_test_mp4(path: Path, frames: int = 12, fps: float = 24.0, width: int = 320, height: int = 180) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    for _ in range(frames):
        frame = np.full((height, width, 3), (40, 150, 45), dtype=np.uint8)
        writer.write(frame)
    writer.release()


def test_render_annotated_video_produces_browser_compatible_h264_yuv420p(tmp_path: Path):
    src = tmp_path / "src.mp4"
    out = tmp_path / "annotated.mp4"
    _write_test_mp4(src, frames=10, fps=25.0, width=321, height=181)  # odd dims must become even

    tracked_frames = [
        TrackedFrame(
            frame_idx=i,
            persons=[
                TrackedPerson(tracker_id=1, bbox=(80, 50, 120, 130), confidence=0.92, role="player"),
                TrackedPerson(tracker_id=2, bbox=(200, 50, 240, 130), confidence=0.91, role="player"),
            ],
            ball_bbox=(95, 122, 107, 134),
            ball_confidence=0.65,
            ran_detector=True,
        )
        for i in range(10)
    ]
    events = [
        FootballEvent(
            event_id="evt_0001",
            frame=4,
            video_time_s=0.16,
            team="Team_A",
            player_jersey=None,
            player_role="outfield",
            event_group="possession",
            sub_event="touch",
            outcome="complete",
            start=Point2D(x=0.31, y=0.72),
            related_event_ids=[],
            qa=QAStatus(reviewed=False, flag="identity_uncertain"),
        )
    ]

    result_path = render_annotated_video(
        source_video=src,
        output_video=out,
        tracked_frames=tracked_frames,
        team_by_track={1: "Team_A", 2: "Team_B"},
        role_by_track={1: "outfield", 2: "outfield"},
        jersey_by_track={1: 10},
        events=events,
        fps=25.0,
    )
    assert result_path.exists()
    assert result_path.stat().st_size > 0

    with av.open(str(result_path)) as container:
        vstream = container.streams.video[0]
        assert vstream.codec_context.name == "h264"
        assert vstream.pix_fmt == "yuv420p"
        assert vstream.width % 2 == 0
        assert vstream.height % 2 == 0
        decoded = sum(1 for _ in container.decode(video=0))
        assert decoded == 10


def test_update_event_qa_updates_sqlite_and_clears_uncertain_flag(tmp_path: Path):
    db_path = tmp_path / "palmeiras_scout.db"
    json_path = tmp_path / "m1.json"
    doc = MatchTelemetryDocument(
        match_id="m_qa_01",
        video=VideoMeta(file="m1.mp4", fps=25.0),
        coordinate_system=CoordinateSystem(),
        events=[
            FootballEvent(
                event_id="evt_0001",
                frame=25,
                video_time_s=1.0,
                team="Team_A",
                player_jersey=None,
                player_role="outfield",
                event_group="possession",
                sub_event="touch",
                outcome="complete",
                start=Point2D(x=0.4, y=0.5),
                related_event_ids=[],
                qa=QAStatus(reviewed=False, flag="identity_uncertain"),
            )
        ],
    )
    export_match_json(doc, json_path)
    ingest_match_json(json_path, db_path)

    updated = update_event_qa(
        db_path=db_path,
        match_id="m_qa_01",
        event_id="evt_0001",
        player_jersey=10,
        team="Team_A",
        reviewed=True,
    )
    assert updated is not None
    assert updated["player_jersey"] == 10
    assert updated["qa_reviewed"] == 1
    assert updated["qa_flag"] is None

    totals = get_touches_by_player(db_path)
    assert totals == [{"team": "Team_A", "player_jersey": 10, "total_touches": 1}]


class _TinyDetector:
    device_used = "cpu"
    fp16_enabled = False
    is_coco_mode = False

    def detect(self, frame_bgr: np.ndarray, frame_idx: int) -> list[RawDetection]:
        return [
            RawDetection(bbox=(80, 50, 120, 140), confidence=0.95, role="player"),
            RawDetection(bbox=(200, 50, 240, 140), confidence=0.95, role="player"),
            RawDetection(bbox=(92, 130, 108, 146), confidence=0.80, role="ball"),
        ]


def test_fastapi_endpoints_match_detail_qa_report_stats_and_upload(tmp_path: Path):
    videos_dir = tmp_path / "videos"
    outputs_dir = tmp_path / "outputs"
    videos_dir.mkdir()
    outputs_dir.mkdir()
    db_path = outputs_dir / "palmeiras_scout.db"

    match_id = "demo_web_01"
    raw_vid = videos_dir / f"{match_id}.mp4"
    _write_test_mp4(raw_vid, frames=8, fps=24.0)

    doc = MatchTelemetryDocument(
        match_id=match_id,
        video=VideoMeta(file=f"{match_id}.mp4", fps=24.0),
        coordinate_system=CoordinateSystem(),
        events=[
            FootballEvent(
                event_id="evt_0001",
                frame=3,
                video_time_s=0.125,
                team="Team_A",
                player_jersey=None,
                player_role="outfield",
                event_group="possession",
                sub_event="touch",
                outcome="complete",
                start=Point2D(x=0.32, y=0.72),
                related_event_ids=[],
                qa=QAStatus(reviewed=False, flag="identity_uncertain"),
            )
        ],
    )
    export_match_json(doc, outputs_dir / f"{match_id}.json")
    ingest_match_json(outputs_dir / f"{match_id}.json", db_path)
    (outputs_dir / f"{match_id}.metrics.json").write_text(
        json.dumps({"device": "cuda", "effective_fps": 55.2, "peak_vram_mib": 160.1, "frame_stride": 2}),
        encoding="utf-8",
    )

    app = create_app(
        videos_dir=videos_dir,
        outputs_dir=outputs_dir,
        db_path=db_path,
        frontend_dist=tmp_path / "no_dist",
        detector_factory=lambda **_: _TinyDetector(),
    )
    client = TestClient(app)

    r_list = client.get("/api/matches")
    assert r_list.status_code == 200
    matches = r_list.json()
    assert len(matches) == 1
    assert matches[0]["match_id"] == match_id
    assert matches[0]["uncertain_count"] == 1

    r_detail = client.get(f"/api/matches/{match_id}")
    assert r_detail.status_code == 200
    detail = r_detail.json()
    assert detail["telemetry"]["schema_version"] == "tm-football-1.1"
    assert detail["metrics"]["effective_fps"] == 55.2
    assert "Lacunas de Dados" in detail["report"]

    # Patch QA review -> updates JSON + SQLite + report immediately
    r_patch = client.patch(
        f"/api/matches/{match_id}/events/evt_0001",
        json={"player_jersey": 23, "team": "Team_A"},
    )
    assert r_patch.status_code == 200
    patched = r_patch.json()
    assert patched["event"]["player_jersey"] == 23
    assert patched["event"]["qa"] == {"reviewed": True, "flag": None}
    assert "camisa 23" in patched["report"].lower()

    persisted_json = json.loads((outputs_dir / f"{match_id}.json").read_text(encoding="utf-8"))
    assert persisted_json["events"][0]["player_jersey"] == 23
    assert persisted_json["events"][0]["qa"]["reviewed"] is True

    # Regenerate report endpoint
    r_rep = client.post(f"/api/matches/{match_id}/report", json={"use_llm": False})
    assert r_rep.status_code == 200
    assert "Resumo dos Eventos" in r_rep.json()["report"]

    # Accumulated stats endpoint
    r_stats = client.get("/api/stats/players")
    assert r_stats.status_code == 200
    assert r_stats.json()["players"] == [
        {"team": "Team_A", "player_jersey": 23, "total_touches": 1}
    ]

    # Upload MP4 endpoint runs pipeline & creates H.264 annotated video
    upload_src = tmp_path / "upload_clip.mp4"
    _write_test_mp4(upload_src, frames=8, fps=24.0)
    with upload_src.open("rb") as fh:
        r_up = client.post(
            "/api/analyze/upload",
            files={"file": ("upload_clip.mp4", fh, "video/mp4")},
            data={"match_id": "uploaded_01", "frame_stride": "1", "min_touch_frames": "2"},
        )
    assert r_up.status_code == 200
    up_data = r_up.json()
    assert up_data["match_id"] == "uploaded_01"
    assert (outputs_dir / "uploaded_01_annotated.mp4").exists()
    assert up_data["annotated_video_url"] == "/media/outputs/uploaded_01_annotated.mp4"


def test_fastapi_training_endpoints_add_delete_confirm_and_export(tmp_path: Path):
    from gfz_scout.db import list_training_feedback
    from gfz_scout.training_feedback import load_feedback_entries

    videos_dir = tmp_path / "videos"
    outputs_dir = tmp_path / "outputs"
    videos_dir.mkdir()
    outputs_dir.mkdir()
    db_path = outputs_dir / "palmeiras_scout.db"

    match_id = "demo_train_01"
    _write_test_mp4(videos_dir / f"{match_id}.mp4", frames=200, fps=25.0)
    doc = MatchTelemetryDocument(
        match_id=match_id,
        video=VideoMeta(file=f"{match_id}.mp4", fps=25.0),
        coordinate_system=CoordinateSystem(),
        events=[
            FootballEvent(
                event_id="evt_0001",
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
    export_match_json(doc, outputs_dir / f"{match_id}.json")
    ingest_match_json(outputs_dir / f"{match_id}.json", db_path)

    app = create_app(
        videos_dir=videos_dir,
        outputs_dir=outputs_dir,
        db_path=db_path,
        frontend_dist=tmp_path / "no_dist",
        detector_factory=lambda **_: _TinyDetector(),
    )
    client = TestClient(app)

    # Confirm QA also logs to training_feedback (JSONL + SQLite)
    r_patch = client.patch(
        f"/api/matches/{match_id}/events/evt_0001",
        json={"player_jersey": 10, "team": "Team_A"},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["training"]["confirmed_identities"] == 1

    # Add earlier manual touch -> sorted chronologically and first event becomes pass complete
    r_add = client.post(
        f"/api/matches/{match_id}/events",
        json={
            "video_time_s": 0.48,
            "team": "Team_A",
            "player_jersey": 4,
            "player_role": "outfield",
            "x": 0.18,
            "y": 0.52,
            "note": "Passe vertical do zagueiro",
        },
    )
    assert r_add.status_code == 200
    add_data = r_add.json()
    created_id = add_data["event"]["event_id"]
    assert len(add_data["telemetry"]["events"]) == 2
    assert add_data["telemetry"]["events"][0]["event_id"] == created_id
    assert add_data["telemetry"]["events"][0]["sub_event"] == "pass"
    assert add_data["telemetry"]["events"][0]["outcome"] == "complete"
    assert add_data["training"]["added_touches"] == 1
    assert add_data["training"]["recommended_min_touch_frames"] == 2

    # Delete the original event as false positive -> remaining reverts to final touch
    r_del = client.delete(f"/api/matches/{match_id}/events/evt_0001")
    assert r_del.status_code == 200
    del_data = r_del.json()
    assert del_data["removed_event_id"] == "evt_0001"
    assert len(del_data["telemetry"]["events"]) == 1
    assert del_data["telemetry"]["events"][0]["sub_event"] == "touch"
    assert del_data["training"]["deleted_false_positives"] == 1

    # Missing event returns 404
    assert client.delete(f"/api/matches/{match_id}/events/does_not_exist").status_code == 404

    # Summary & export endpoints
    r_sum = client.get("/api/training/summary")
    assert r_sum.status_code == 200
    sum_data = r_sum.json()
    assert sum_data["total_entries"] == 3
    assert sum_data["added_touches"] == 1
    assert sum_data["deleted_false_positives"] == 1
    assert sum_data["confirmed_identities"] == 1
    assert len(sum_data["recent_entries"]) == 3

    r_exp = client.get("/api/training/export")
    assert r_exp.status_code == 200
    assert "add_touch" in r_exp.text
    assert "delete_false_positive" in r_exp.text

    # Verify both JSONL and SQLite persisted identically
    fb_entries = load_feedback_entries(outputs_dir / "training_feedback.jsonl")
    assert [e["action"] for e in fb_entries] == ["confirm_qa", "add_touch", "delete_false_positive"]
    sqlite_rows = list_training_feedback(db_path, match_id=match_id)
    assert len(sqlite_rows) == 3

    # Detail endpoint includes training summary
    r_det = client.get(f"/api/matches/{match_id}")
    assert r_det.status_code == 200
    assert r_det.json()["training"]["total_entries"] == 3

