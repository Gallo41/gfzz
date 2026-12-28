from __future__ import annotations

from collections.abc import Sequence

import cv2
import numpy as np
from sklearn.cluster import KMeans


def bgr_to_signed_lab(image_bgr: np.ndarray) -> np.ndarray:
    """Convert BGR uint8 image to signed mathematical CIE LAB float32.

    OpenCV encodes uint8 LAB as L in [0,255], a = a* + 128, b = b* + 128.
    Converting explicitly prevents the classic bug where uint8 a < 0 is always False.
    """
    lab_u8 = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    out = np.empty_like(lab_u8, dtype=np.float32)
    out[:, :, 0] = lab_u8[:, :, 0] * (100.0 / 255.0)
    out[:, :, 1] = lab_u8[:, :, 1] - 128.0
    out[:, :, 2] = lab_u8[:, :, 2] - 128.0
    return out


def estimate_pitch_lab(frame_bgr: np.ndarray) -> np.ndarray | None:
    """Estimate dominant green grass color in signed CIE LAB from the frame."""
    if frame_bgr.size == 0:
        return None
    lab = bgr_to_signed_lab(frame_bgr)
    grass_pixels = lab[lab[:, :, 1] < -2.0]
    if len(grass_pixels) < 50:
        return None
    return np.median(grass_pixels, axis=0).astype(np.float32)


def crop_upper_torso(
    frame_bgr: np.ndarray,
    bbox: Sequence[float],
) -> np.ndarray:
    """Return the upper half (torso) crop of a player bounding box."""
    h, w = frame_bgr.shape[:2]
    x1, y1, x2, y2 = bbox
    ix1 = max(0, min(w - 1, int(round(x1))))
    iy1 = max(0, min(h - 1, int(round(y1))))
    ix2 = max(ix1 + 1, min(w, int(round(x2))))
    iy2 = max(iy1 + 1, min(h, int(round(y2))))
    torso_y2 = max(iy1 + 1, iy1 + (iy2 - iy1) // 2)
    return frame_bgr[iy1:torso_y2, ix1:ix2]


def extract_torso_lab_feature(
    frame_bgr: np.ndarray,
    bbox: Sequence[float],
    pitch_lab: np.ndarray | None = None,
    min_non_grass_ratio: float = 0.12,
    grass_delta_e: float = 14.0,
) -> np.ndarray | None:
    """Extract median signed CIE LAB shirt color from the upper half of bbox.

    Filters green pitch pixels where a* < 0. If the team itself wears green
    (e.g. Palmeiras) and too few pixels remain, falls back to the inner torso
    patch excluding only pixels very close to the estimated grass LAB color.
    """
    torso = crop_upper_torso(frame_bgr, bbox)
    if torso.size == 0 or torso.shape[0] < 2 or torso.shape[1] < 2:
        return None

    lab = bgr_to_signed_lab(torso)
    total_pixels = lab.shape[0] * lab.shape[1]
    non_grass_mask = lab[:, :, 1] >= 0.0
    selected = lab[non_grass_mask]

    if len(selected) < max(10, int(min_non_grass_ratio * total_pixels)):
        # Green-jersey guard (e.g. Palmeiras dark green over lighter green pitch)
        th, tw = lab.shape[:2]
        inner = lab[
            int(th * 0.15) : max(int(th * 0.15) + 1, int(th * 0.85)),
            int(tw * 0.25) : max(int(tw * 0.25) + 1, int(tw * 0.75)),
        ]
        flat_inner = inner.reshape(-1, 3)
        if pitch_lab is not None:
            dist = np.linalg.norm(flat_inner - pitch_lab.reshape(1, 3), axis=1)
            far = flat_inner[dist >= grass_delta_e]
            selected = far if len(far) >= 6 else flat_inner
        else:
            selected = flat_inner

    if len(selected) == 0:
        return None
    return np.median(selected, axis=0).astype(np.float32)


class TeamClassifier:
    """Separates outfield players into Team_A and Team_B via K-Means (k=2) in CIE LAB."""

    def __init__(
        self,
        random_state: int = 42,
        n_init: int = 10,
        outlier_distance_threshold: float = 38.0,
    ) -> None:
        self.random_state = random_state
        self.n_init = n_init
        self.outlier_distance_threshold = outlier_distance_threshold
        self._kmeans: KMeans | None = None
        self._centers: np.ndarray | None = None

    @property
    def is_fitted(self) -> bool:
        return self._kmeans is not None and self._centers is not None

    def fit(self, features: Sequence[np.ndarray]) -> None:
        if len(features) < 2:
            return
        matrix = np.vstack([np.asarray(f, dtype=np.float32) for f in features])
        # Weight a* and b* slightly higher than L* so lighting shadows don't flip kits.
        weighted = matrix.copy()
        weighted[:, 0] *= 0.8
        km = KMeans(n_clusters=2, n_init=self.n_init, random_state=self.random_state)
        km.fit(weighted)
        # Canonicalize cluster order deterministically by luminance (L*) then a*.
        order = np.argsort(km.cluster_centers_[:, 0] * 10.0 + km.cluster_centers_[:, 1])
        self._centers = km.cluster_centers_[order].astype(np.float32)
        self._kmeans = km

    def predict_feature(self, feature: np.ndarray | None) -> tuple[str, float]:
        if feature is None or self._centers is None:
            return "Unknown", float("inf")
        weighted = np.asarray(feature, dtype=np.float32).copy()
        weighted[0] *= 0.8
        dists = np.linalg.norm(self._centers - weighted.reshape(1, 3), axis=1)
        idx = int(np.argmin(dists))
        return ("Team_A" if idx == 0 else "Team_B"), float(dists[idx])

    def fit_predict_frame(
        self,
        frame_bgr: np.ndarray,
        bboxes: Sequence[Sequence[float]],
        roles: Sequence[str],
        detect_coco_outliers: bool = False,
    ) -> list[str]:
        pitch_lab = estimate_pitch_lab(frame_bgr)
        features = [extract_torso_lab_feature(frame_bgr, b, pitch_lab=pitch_lab) for b in bboxes]

        outfield_feats = [
            feat
            for feat, role in zip(features, roles)
            if role == "player" and feat is not None
        ]
        if len(outfield_feats) >= 2:
            self.fit(outfield_feats)

        frame_w = max(1, frame_bgr.shape[1])
        labels: list[str] = []
        for bbox, feat, role in zip(bboxes, features, roles):
            if role == "goalkeeper":
                labels.append("Goalkeeper")
                continue
            if role == "referee":
                labels.append("Referee")
                continue

            team, dist = self.predict_feature(feat)
            if detect_coco_outliers and dist > self.outlier_distance_threshold:
                cx_norm = ((bbox[0] + bbox[2]) * 0.5) / frame_w
                if cx_norm <= 0.12 or cx_norm >= 0.88:
                    labels.append("Goalkeeper")
                    continue
                labels.append("Referee")
                continue
            labels.append(team)
        return labels
