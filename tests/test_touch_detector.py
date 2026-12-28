import pytest

from gfz_scout.schema import QAStatus
from gfz_scout.touch_detector import BallTouchDetector, FrameObservation, PlayerSnapshot


def _player(
    tracker_id: int,
    bbox: tuple[float, float, float, float],
    team: str = "Team_A",
    role: str = "outfield",
    jersey: int | None = None,
    qa_flag: str | None = "identity_uncertain",
) -> PlayerSnapshot:
    return PlayerSnapshot(
        tracker_id=tracker_id,
        bbox=bbox,
        team=team,
        role=role,
        player_jersey=jersey,
        qa=QAStatus(reviewed=False, flag=qa_flag),
    )


def test_single_frame_proximity_does_not_emit_false_positive():
    det = BallTouchDetector(min_consecutive_frames=3, frame_width=1000, frame_height=500, fps=30.0)
    p = _player(1, (100, 100, 160, 220))  # feet=(130, 220), height=120
    frames = [
        FrameObservation(frame_idx=0, ball_bbox=(400, 210, 420, 230), players=[p]),
        FrameObservation(frame_idx=1, ball_bbox=(122, 212, 142, 232), players=[p]),  # close 1 frame
        FrameObservation(frame_idx=2, ball_bbox=(400, 210, 420, 230), players=[p]),
    ]
    events = []
    for f in frames:
        events.extend(det.process_frame(f))
    assert events == []


def test_sustained_contact_emits_single_event_and_links_passes():
    det = BallTouchDetector(min_consecutive_frames=3, frame_width=1000, frame_height=500, fps=30.0)
    p_a1 = _player(1, (100, 100, 160, 220), team="Team_A", jersey=8, qa_flag=None)
    p_a2 = _player(2, (500, 100, 560, 220), team="Team_A", jersey=None, qa_flag="identity_uncertain")
    p_b1 = _player(3, (800, 100, 860, 220), team="Team_B", jersey=4, qa_flag=None)
    ref = _player(99, (110, 100, 150, 220), team="Referee", role="referee", jersey=None, qa_flag=None)

    observations = [
        # Referee closer on frame 0..3 but must be ignored
        FrameObservation(0, (122, 212, 142, 232), [ref, p_a1, p_a2, p_b1]),
        FrameObservation(1, (122, 212, 142, 232), [ref, p_a1, p_a2, p_b1]),
        FrameObservation(2, (122, 212, 142, 232), [ref, p_a1, p_a2, p_b1]),
        FrameObservation(3, (122, 212, 142, 232), [ref, p_a1, p_a2, p_b1]),
        # Ball travels
        FrameObservation(4, (300, 212, 320, 232), [ref, p_a1, p_a2, p_b1]),
        # Same team receives -> previous becomes pass complete
        FrameObservation(5, (522, 212, 542, 232), [ref, p_a1, p_a2, p_b1]),
        FrameObservation(6, (522, 212, 542, 232), [ref, p_a1, p_a2, p_b1]),
        FrameObservation(7, (522, 212, 542, 232), [ref, p_a1, p_a2, p_b1]),
        # Opponent intercepts -> previous becomes pass incomplete
        FrameObservation(8, (822, 212, 842, 232), [ref, p_a1, p_a2, p_b1]),
        FrameObservation(9, (822, 212, 842, 232), [ref, p_a1, p_a2, p_b1]),
        FrameObservation(10, (822, 212, 842, 232), [ref, p_a1, p_a2, p_b1]),
    ]

    for obs in observations:
        det.process_frame(obs)
    events = det.finalize()

    assert len(events) == 3
    assert events[0].team == "Team_A"
    assert events[0].player_jersey == 8
    assert events[0].sub_event == "pass"
    assert events[0].outcome == "complete"
    assert events[0].video_time_s == pytest.approx(2 / 30.0, abs=1e-3)
    assert events[0].start.x == pytest.approx(0.13, abs=0.01)
    assert events[0].start.y == pytest.approx(0.44, abs=0.01)

    assert events[1].team == "Team_A"
    assert events[1].player_jersey is None
    assert events[1].qa.flag == "identity_uncertain"
    assert events[1].sub_event == "pass"
    assert events[1].outcome == "incomplete"
    assert events[1].related_event_ids == [events[0].event_id]

    assert events[2].team == "Team_B"
    assert events[2].related_event_ids == [events[1].event_id]


def test_dynamic_threshold_scales_with_player_bbox_height():
    det = BallTouchDetector(
        min_consecutive_frames=1,
        frame_width=1000,
        frame_height=500,
        fps=30.0,
        threshold_ratio=0.30,
        min_threshold_px=12.0,
        max_threshold_px=80.0,
    )
    tall = _player(1, (100, 100, 160, 300))  # height=200 -> threshold=60
    short = _player(2, (500, 100, 520, 150))  # height=50 -> threshold=15
    assert det.distance_threshold_px(tall.bbox) == pytest.approx(60.0)
    assert det.distance_threshold_px(short.bbox) == pytest.approx(15.0)
