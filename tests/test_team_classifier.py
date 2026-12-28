import numpy as np

from gfz_scout.team_classifier import TeamClassifier, bgr_to_signed_lab, extract_torso_lab_feature


def _make_pitch_with_player(
    shirt_bgr: tuple[int, int, int],
    grass_bgr: tuple[int, int, int] = (40, 150, 40),
    bbox: tuple[int, int, int, int] = (100, 100, 180, 260),
    width: int = 400,
    height: int = 400,
) -> np.ndarray:
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:, :] = grass_bgr
    x1, y1, x2, y2 = bbox
    torso_end = y1 + (y2 - y1) // 2
    # Fill upper torso interior with shirt color; keep thin grass margin at edges.
    pad_x = max(2, (x2 - x1) // 6)
    pad_y = max(2, (torso_end - y1) // 8)
    frame[y1 + pad_y : torso_end - pad_y, x1 + pad_x : x2 - pad_x] = shirt_bgr
    # Legs area (should be ignored by torso crop).
    frame[torso_end:y2, x1 + pad_x : x2 - pad_x] = (20, 20, 20)
    return frame


def test_bgr_to_signed_lab_removes_opencv_uint8_offset():
    green_grass = np.full((8, 8, 3), (40, 160, 40), dtype=np.uint8)
    red_shirt = np.full((8, 8, 3), (30, 30, 220), dtype=np.uint8)
    green_lab = bgr_to_signed_lab(green_grass)
    red_lab = bgr_to_signed_lab(red_shirt)
    assert green_lab[:, :, 1].mean() < 0.0
    assert red_lab[:, :, 1].mean() > 0.0


def test_extract_torso_lab_feature_uses_only_upper_half_and_filters_grass():
    frame = _make_pitch_with_player(shirt_bgr=(220, 220, 220), grass_bgr=(35, 155, 35))
    feat = extract_torso_lab_feature(frame, (100, 100, 180, 260))
    assert feat is not None
    # White shirt has high L* (~85+) and near-zero a*, b*; dark shorts below must be excluded.
    assert feat[0] > 70.0
    assert abs(feat[1]) < 10.0


def test_team_classifier_separates_two_outfield_teams_and_handles_green_shirt():
    # Palmeiras-style dark green shirt on lighter green grass + white shirt opponent.
    grass = (55, 175, 55)
    dark_green = (25, 85, 15)
    white = (235, 235, 235)
    frame = np.zeros((400, 800, 3), dtype=np.uint8)
    frame[:, :] = grass

    bboxes = [
        (50, 100, 110, 260),
        (160, 100, 220, 260),
        (270, 100, 330, 260),
        (450, 100, 510, 260),
        (560, 100, 620, 260),
        (670, 100, 730, 260),
    ]
    colors = [dark_green, dark_green, dark_green, white, white, white]
    for (x1, y1, x2, y2), color in zip(bboxes, colors):
        torso_end = y1 + (y2 - y1) // 2
        frame[y1 + 6 : torso_end - 4, x1 + 8 : x2 - 8] = color

    clf = TeamClassifier(random_state=42)
    roles = ["player"] * 6
    assignments = clf.fit_predict_frame(frame, bboxes, roles)
    assert assignments[0] == assignments[1] == assignments[2]
    assert assignments[3] == assignments[4] == assignments[5]
    assert assignments[0] != assignments[3]
    assert set(assignments) == {"Team_A", "Team_B"}


def test_team_classifier_keeps_goalkeeper_separate_from_kmeans_fit():
    grass = (40, 150, 40)
    blue = (200, 60, 30)
    white = (240, 240, 240)
    neon_gk = (30, 230, 230)
    frame = np.zeros((400, 800, 3), dtype=np.uint8)
    frame[:, :] = grass

    bboxes = [
        (40, 100, 100, 260),   # GK left
        (180, 100, 240, 260),  # Team blue
        (280, 100, 340, 260),  # Team blue
        (460, 100, 520, 260),  # Team white
        (560, 100, 620, 260),  # Team white
    ]
    colors = [neon_gk, blue, blue, white, white]
    roles = ["goalkeeper", "player", "player", "player", "player"]
    for (x1, y1, x2, y2), color in zip(bboxes, colors):
        torso_end = y1 + (y2 - y1) // 2
        frame[y1 + 6 : torso_end - 4, x1 + 8 : x2 - 8] = color

    clf = TeamClassifier(random_state=42)
    assignments = clf.fit_predict_frame(frame, bboxes, roles)
    assert assignments[0] == "Goalkeeper"
    assert assignments[1] == assignments[2]
    assert assignments[3] == assignments[4]
    assert assignments[1] != assignments[3]
