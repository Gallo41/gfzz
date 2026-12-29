import numpy as np

from gfz_scout.detector import RawDetection, VideoTracker, build_class_role_map


def test_build_class_role_map_handles_1_indexed_coco_and_custom_4_class():
    coco_map = build_class_role_map({1: "person", 37: "sports ball", 2: "bicycle"})
    assert coco_map[1] == "player"
    assert coco_map[37] == "ball"
    assert 2 not in coco_map

    custom_map = build_class_role_map({0: "player", 1: "goalkeeper", 2: "referee", 3: "ball"})
    assert custom_map == {0: "player", 1: "goalkeeper", 2: "referee", 3: "ball"}

    # rfdetr 1.14.x exposes 80-element COCO list while emitting COCO-91 IDs (1=person, 37=sports ball)
    coco80 = [f"cls_{i}" for i in range(80)]
    coco80[0] = "person"
    coco80[32] = "sports ball"
    assert build_class_role_map(coco80) == {1: "player", 37: "ball"}


class _FakeDetector:
    def __init__(self, script: dict[int, list[RawDetection]]):
        self.script = script
        self.calls = 0

    def detect(self, frame_bgr: np.ndarray, frame_idx: int) -> list[RawDetection]:
        self.calls += 1
        return self.script.get(frame_idx, [])


def test_video_tracker_supports_frame_stride_and_interpolates_short_ball_gap():
    script = {
        0: [
            RawDetection(bbox=(100, 100, 160, 240), confidence=0.9, role="player"),
            RawDetection(bbox=(200, 200, 216, 216), confidence=0.8, role="ball"),
        ],
        3: [
            RawDetection(bbox=(106, 100, 166, 240), confidence=0.92, role="player"),
            # Ball occluded at frame 3
        ],
        6: [
            RawDetection(bbox=(112, 100, 172, 240), confidence=0.91, role="player"),
            RawDetection(bbox=(260, 200, 276, 216), confidence=0.85, role="ball"),
        ],
        9: [
            RawDetection(bbox=(118, 100, 178, 240), confidence=0.90, role="player"),
            RawDetection(bbox=(290, 200, 306, 216), confidence=0.88, role="ball"),
        ],
    }
    backend = _FakeDetector(script)
    tracker = VideoTracker(detector=backend, frame_stride=3, max_ball_gap=2)
    dummy = np.zeros((360, 640, 3), dtype=np.uint8)

    frames = [tracker.process_frame(dummy, i) for i in range(10)]
    frames = tracker.interpolate_short_ball_gaps(frames)

    # Detector ran only on stride frames: 0, 3, 6, 9
    assert backend.calls == 4
    # ByteTrack confirms tracks from the 2nd observation onwards and keeps IDs stable
    id3 = frames[3].persons[0].tracker_id
    id6 = frames[6].persons[0].tracker_id
    id9 = frames[9].persons[0].tracker_id
    assert id3 == id6 == id9
    # Interpolated ball fills gap between frames 0 and 6 (including occluded frame 3)
    assert frames[0].ball_bbox is not None
    assert frames[3].ball_bbox is not None
    assert frames[6].ball_bbox is not None
    assert frames[1].ball_bbox is not None


def test_video_tracker_rejects_impossible_ball_jump_and_interpolates_true_trajectory():
    script = {
        0: [
            RawDetection(bbox=(834, 704, 846, 716), confidence=0.60, role="ball"),
        ],
        2: [
            # Real ball occluded by foot; false positive appears 780px away on sideline
            RawDetection(bbox=(1616, 744, 1628, 756), confidence=0.42, role="ball"),
        ],
        4: [
            RawDetection(bbox=(824, 709, 836, 721), confidence=0.55, role="ball"),
        ],
    }
    backend = _FakeDetector(script)
    tracker = VideoTracker(detector=backend, frame_stride=2, max_ball_gap=3)
    dummy = np.zeros((1080, 1920, 3), dtype=np.uint8)

    frames = [tracker.process_frame(dummy, i) for i in range(5)]
    frames = tracker.interpolate_short_ball_gaps(frames)

    # Frame 2 must NOT jump to x~1622; it must stay interpolated near x~835
    assert frames[2].ball_bbox is not None
    cx2 = (frames[2].ball_bbox[0] + frames[2].ball_bbox[2]) * 0.5
    assert 825.0 <= cx2 <= 845.0


def test_video_tracker_interpolates_person_bboxes_across_stride_frames():
    script = {
        0: [RawDetection(bbox=(100, 100, 140, 200), confidence=0.92, role="player")],
        2: [RawDetection(bbox=(120, 100, 160, 200), confidence=0.93, role="player")],
        4: [RawDetection(bbox=(140, 100, 180, 200), confidence=0.94, role="player")],
    }
    backend = _FakeDetector(script)
    tracker = VideoTracker(detector=backend, frame_stride=2, max_ball_gap=2)
    dummy = np.zeros((360, 640, 3), dtype=np.uint8)

    frames = [tracker.process_frame(dummy, i) for i in range(5)]
    frames = tracker.interpolate_short_ball_gaps(frames)

    assert len(frames[3].persons) == 1
    p3 = frames[3].persons[0]
    assert abs(p3.bbox[0] - 130.0) <= 2.0
    assert abs(p3.bbox[2] - 170.0) <= 2.0

