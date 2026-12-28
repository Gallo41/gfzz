from pathlib import Path
import json

import cv2
import numpy as np

from gfz_scout.db import get_touches_by_player
from gfz_scout.detector import RawDetection
from gfz_scout.pipeline import PipelineConfig, run_pipeline


class _ScriptedDetector:
    """Deterministic scripted detector for fast E2E pipeline verification."""

    def __init__(self, width: int = 640, height: int = 360):
        self.width = width
        self.height = height
        self.device_used = "cpu"
        self.fp16_enabled = False

    def detect(self, frame_bgr: np.ndarray, frame_idx: int) -> list[RawDetection]:
        # Player A (white shirt) left-center, Player B (dark blue) right-center, Ball moves from A -> B
        p_a = RawDetection(bbox=(140, 120, 200, 280), confidence=0.95, role="player")
        p_b = RawDetection(bbox=(420, 120, 480, 280), confidence=0.95, role="player")
        gk = RawDetection(bbox=(25, 130, 80, 275), confidence=0.92, role="goalkeeper")
        if frame_idx < 10:
            ball = RawDetection(bbox=(162, 268, 178, 284), confidence=0.90, role="ball")
        elif frame_idx < 15:
            t = (frame_idx - 10) / 5.0
            bx = 162 + t * (442 - 162)
            ball = RawDetection(bbox=(bx, 268, bx + 16, 284), confidence=0.90, role="ball")
        else:
            ball = RawDetection(bbox=(442, 268, 458, 284), confidence=0.90, role="ball")
        return [gk, p_a, p_b, ball]


def _write_synthetic_video(path: Path, frames: int = 25, fps: float = 25.0) -> None:
    width, height = 640, 360
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    for _ in range(frames):
        frame = np.full((height, width, 3), (40, 155, 40), dtype=np.uint8)
        # GK (neon yellow)
        cv2.rectangle(frame, (32, 138), (72, 198), (30, 230, 230), -1)
        # Player A (white shirt)
        cv2.rectangle(frame, (150, 128), (190, 195), (235, 235, 235), -1)
        # Player B (blue shirt)
        cv2.rectangle(frame, (430, 128), (470, 195), (200, 60, 30), -1)
        writer.write(frame)
    writer.release()


def test_end_to_end_pipeline_writes_json_sqlite_and_report(tmp_path: Path):
    video_path = tmp_path / "demo.mp4"
    json_path = tmp_path / "out.json"
    db_path = tmp_path / "palmeiras_scout.db"
    report_path = tmp_path / "report.md"

    _write_synthetic_video(video_path)
    cfg = PipelineConfig(
        video_path=video_path,
        match_id="e2e_test_001",
        output_json=json_path,
        db_path=db_path,
        output_report=report_path,
        frame_stride=1,
        min_consecutive_frames=3,
        use_llm=False,
    )

    result = run_pipeline(cfg, detector=_ScriptedDetector())

    assert json_path.exists()
    assert db_path.exists()
    assert report_path.exists()
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "tm-football-1.1"
    assert len(payload["events"]) == 2
    assert all(evt["player_jersey"] is None for evt in payload["events"])
    assert all(evt["qa"]["flag"] == "identity_uncertain" for evt in payload["events"])

    totals = get_touches_by_player(db_path)
    assert sum(row["total_touches"] for row in totals) == 2

    report_text = report_path.read_text(encoding="utf-8")
    assert "Resumo dos Eventos" in report_text
    assert "Lacunas de Dados" in report_text
    assert result.metrics["frames_total"] == 25
    assert result.metrics["effective_fps"] > 0.0
