from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

import cv2
import numpy as np
import supervision as sv
from trackers import ByteTrackTracker

logger = logging.getLogger(__name__)

_ROLE_ALIASES: dict[str, str] = {
    "player": "player",
    "person": "player",
    "goalkeeper": "goalkeeper",
    "gk": "goalkeeper",
    "goalie": "goalkeeper",
    "referee": "referee",
    "ref": "referee",
    "ball": "ball",
    "sports ball": "ball",
    "football": "ball",
    "soccer ball": "ball",
}


def build_class_role_map(class_names: Mapping[int, str] | Sequence[str]) -> dict[int, str]:
    """Dynamically map model class IDs to canonical football roles.

    Avoids hardcoding COCO 0-indexed vs 1-indexed numeric IDs by matching normalized
    class names for both standard COCO weights and custom 4-class football models.
    """
    if isinstance(class_names, Mapping):
        items = class_names.items()
        is_coco_list = False
    else:
        raw_list = list(class_names)
        items = list(enumerate(raw_list))
        norm_set = {str(n).strip().lower() for n in raw_list}
        is_coco_list = "person" in norm_set and "sports ball" in norm_set and len(raw_list) == 80
    role_map: dict[int, str] = {}
    for cls_id, raw_name in items:
        normalized = str(raw_name).strip().lower()
        if normalized in _ROLE_ALIASES:
            role_map[int(cls_id)] = _ROLE_ALIASES[normalized]
    # rfdetr 1.14.x exposes an 80-item list for `class_names` while `predict()` emits
    # 91-category 1-indexed COCO IDs (1="person", 37="sports ball").
    if is_coco_list:
        role_map = {1: "player", 37: "ball"}
    return role_map


@dataclass(frozen=True)
class RawDetection:
    bbox: tuple[float, float, float, float]
    confidence: float
    role: str  # "player" | "goalkeeper" | "referee" | "ball"


@dataclass(frozen=True)
class TrackedPerson:
    tracker_id: int
    bbox: tuple[float, float, float, float]
    confidence: float
    role: str  # "player" | "goalkeeper" | "referee"


@dataclass(frozen=True)
class TrackedFrame:
    frame_idx: int
    persons: list[TrackedPerson]
    ball_bbox: tuple[float, float, float, float] | None
    ball_confidence: float = 0.0
    ran_detector: bool = False


class DetectorBackend(Protocol):
    def detect(self, frame_bgr: np.ndarray, frame_idx: int) -> list[RawDetection]: ...


class RFDETRDetector:
    """Apache 2.0 RF-DETR-nano wrapper with CUDA FP16 and graceful CPU fallback."""

    def __init__(
        self,
        weights_path: str | None = None,
        confidence_threshold: float = 0.35,
        ball_confidence_threshold: float = 0.20,
        resolution: int = 640,
        use_fp16: bool = True,
        force_cpu: bool = False,
    ) -> None:
        import torch
        from rfdetr import RFDETRNano

        self._torch = torch
        self.confidence_threshold = confidence_threshold
        self.ball_confidence_threshold = ball_confidence_threshold
        self.resolution = resolution
        self.fp16_enabled = False
        self.device_used = "cpu"
        self.is_coco_mode = False

        kwargs: dict[str, Any] = {"resolution": resolution}
        if weights_path:
            kwargs["pretrain_weights"] = weights_path

        want_cuda = torch.cuda.is_available() and not force_cpu
        self._model = RFDETRNano(**kwargs)
        self.role_map = build_class_role_map(getattr(self._model, "class_names", {}))
        self.is_coco_mode = "goalkeeper" not in self.role_map.values()

        if want_cuda:
            try:
                inner = getattr(self._model, "model", None)
                if inner is not None and hasattr(inner, "model"):
                    inner.model.to("cuda")
                    inner.device = torch.device("cuda")
                self.device_used = "cuda"
                self.fp16_enabled = bool(use_fp16)
            except torch.cuda.OutOfMemoryError:
                logger.warning("CUDA OOM while loading RF-DETR-nano; falling back to CPU.")
                self._fallback_to_cpu()

    def _fallback_to_cpu(self) -> None:
        torch = self._torch
        inner = getattr(self._model, "model", None)
        if inner is not None and hasattr(inner, "model"):
            inner.model.to("cpu")
            inner.device = torch.device("cpu")
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        self.device_used = "cpu"
        self.fp16_enabled = False

    def detect(self, frame_bgr: np.ndarray, frame_idx: int) -> list[RawDetection]:
        torch = self._torch
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)

        frame_h, frame_w = frame_bgr.shape[:2]
        min_thresh = min(self.confidence_threshold, self.ball_confidence_threshold)

        def _predict() -> sv.Detections:
            with torch.inference_mode():
                if self.device_used == "cuda" and self.fp16_enabled:
                    with torch.autocast("cuda", dtype=torch.float16):
                        return self._model.predict(
                            frame_rgb,
                            threshold=min_thresh,
                            shape=(self.resolution, self.resolution),
                        )
                return self._model.predict(
                    frame_rgb,
                    threshold=min_thresh,
                    shape=(self.resolution, self.resolution),
                )

        try:
            detections = _predict()
        except torch.cuda.OutOfMemoryError:
            logger.warning("CUDA OOM at frame %d; retrying on CPU.", frame_idx)
            self._fallback_to_cpu()
            detections = _predict()

        if detections is None or len(detections) == 0:
            return []

        results: list[RawDetection] = []
        class_ids = detections.class_id if detections.class_id is not None else []
        confs = detections.confidence if detections.confidence is not None else []
        class_names_data = (
            detections.data.get("class_name")
            if isinstance(getattr(detections, "data", None), dict)
            else None
        )
        for idx, (bbox, cls_id, conf) in enumerate(zip(detections.xyxy, class_ids, confs)):
            role: str | None = None
            if class_names_data is not None and idx < len(class_names_data):
                role = _ROLE_ALIASES.get(str(class_names_data[idx]).strip().lower())
            if role is None:
                role = self.role_map.get(int(cls_id))
            if role is None:
                continue
            conf_f = float(conf)
            x1, y1, x2, y2 = float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])
            if role == "ball":
                if conf_f < self.ball_confidence_threshold:
                    continue
                bw, bh = x2 - x1, y2 - y1
                if bw >= 0.08 * frame_w or bh >= 0.12 * frame_h:
                    continue
            elif conf_f < self.confidence_threshold:
                continue
            results.append(
                RawDetection(
                    bbox=(x1, y1, x2, y2),
                    confidence=conf_f,
                    role=role,
                )
            )
        return results


class VideoTracker:
    """Combines strided detection, ByteTrack for humans, and proximity ball tracking."""

    def __init__(
        self,
        detector: DetectorBackend,
        fps: float = 30.0,
        frame_stride: int = 1,
        max_ball_gap: int = 2,
        track_activation_threshold: float = 0.35,
    ) -> None:
        self.detector = detector
        self.fps = fps if fps > 0 else 30.0
        self.frame_stride = max(1, frame_stride)
        self.max_ball_gap = max(0, max_ball_gap)
        effective_fps = max(1.0, self.fps / self.frame_stride)
        self._byte_track = ByteTrackTracker(
            lost_track_buffer=max(15, int(round(effective_fps * 1.5))),
            frame_rate=effective_fps,
            track_activation_threshold=track_activation_threshold,
            minimum_consecutive_frames=1,
            minimum_iou_threshold=0.1,
            high_conf_det_threshold=track_activation_threshold,
        )
        self._last_persons: list[TrackedPerson] = []
        self._last_ball: tuple[float, float, float, float] | None = None
        self._last_ball_conf: float = 0.0
        self._last_ball_step_idx: int = -10_000
        self._role_by_track: dict[int, str] = {}

    def _select_ball(
        self, ball_dets: list[RawDetection], frame_idx: int
    ) -> tuple[tuple[float, float, float, float] | None, float]:
        if not ball_dets:
            return None, 0.0
        if self._last_ball is not None and (frame_idx - self._last_ball_step_idx) <= self.frame_stride * 3:
            lx = (self._last_ball[0] + self._last_ball[2]) * 0.5
            ly = (self._last_ball[1] + self._last_ball[3]) * 0.5

            def _score(d: RawDetection) -> float:
                cx = (d.bbox[0] + d.bbox[2]) * 0.5
                cy = (d.bbox[1] + d.bbox[3]) * 0.5
                dist = float(np.hypot(cx - lx, cy - ly))
                return d.confidence - 0.0005 * dist

            best = max(ball_dets, key=_score)
        else:
            best = max(ball_dets, key=lambda d: d.confidence)
        self._last_ball = best.bbox
        self._last_ball_conf = best.confidence
        self._last_ball_step_idx = frame_idx
        return best.bbox, best.confidence

    def process_frame(self, frame_bgr: np.ndarray, frame_idx: int) -> TrackedFrame:
        run_det = (frame_idx % self.frame_stride) == 0
        if not run_det:
            return TrackedFrame(
                frame_idx=frame_idx,
                persons=list(self._last_persons),
                ball_bbox=None,
                ball_confidence=0.0,
                ran_detector=False,
            )

        dets = self.detector.detect(frame_bgr, frame_idx)
        person_dets = [d for d in dets if d.role in {"player", "goalkeeper", "referee"}]
        ball_dets = [d for d in dets if d.role == "ball"]

        tracked_persons: list[TrackedPerson] = []
        if person_dets:
            role_to_id = {"player": 0, "goalkeeper": 1, "referee": 2}
            id_to_role = {v: k for k, v in role_to_id.items()}
            sv_dets = sv.Detections(
                xyxy=np.array([d.bbox for d in person_dets], dtype=np.float32),
                confidence=np.array([d.confidence for d in person_dets], dtype=np.float32),
                class_id=np.array([role_to_id[d.role] for d in person_dets], dtype=int),
            )
            tracked = self._byte_track.update(sv_dets)
            if tracked.tracker_id is not None and len(tracked) > 0:
                confs = (
                    tracked.confidence
                    if tracked.confidence is not None
                    else np.ones(len(tracked), dtype=np.float32)
                )
                cids = (
                    tracked.class_id
                    if tracked.class_id is not None
                    else np.zeros(len(tracked), dtype=int)
                )
                for bbox, tid, conf, cid in zip(tracked.xyxy, tracked.tracker_id, confs, cids):
                    if tid < 0:
                        continue
                    role = id_to_role.get(int(cid), self._role_by_track.get(int(tid), "player"))
                    # Keep native specialized role if already detected on this track.
                    if int(tid) in self._role_by_track and role == "player":
                        role = self._role_by_track[int(tid)]
                    else:
                        self._role_by_track[int(tid)] = role
                    tracked_persons.append(
                        TrackedPerson(
                            tracker_id=int(tid),
                            bbox=(float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])),
                            confidence=float(conf),
                            role=role,
                        )
                    )

        ball_bbox, ball_conf = self._select_ball(ball_dets, frame_idx)
        self._last_persons = list(tracked_persons)
        return TrackedFrame(
            frame_idx=frame_idx,
            persons=tracked_persons,
            ball_bbox=ball_bbox,
            ball_confidence=ball_conf,
            ran_detector=True,
        )

    def interpolate_short_ball_gaps(self, frames: list[TrackedFrame]) -> list[TrackedFrame]:
        """Linearly fill missing ball bboxes across gaps up to max_ball_gap * frame_stride."""
        if not frames or self.max_ball_gap <= 0:
            return frames
        max_span = self.max_ball_gap * self.frame_stride + self.frame_stride
        known = [i for i, f in enumerate(frames) if f.ball_bbox is not None]
        if len(known) < 2:
            return frames

        out = list(frames)
        for left_i, right_i in zip(known, known[1:]):
            gap = right_i - left_i - 1
            if gap <= 0 or (out[right_i].frame_idx - out[left_i].frame_idx) > max_span:
                continue
            b0 = np.array(out[left_i].ball_bbox, dtype=np.float32)
            b1 = np.array(out[right_i].ball_bbox, dtype=np.float32)
            for k in range(left_i + 1, right_i):
                alpha = (k - left_i) / float(right_i - left_i)
                interp = tuple(float(v) for v in (b0 * (1.0 - alpha) + b1 * alpha))
                cur = out[k]
                out[k] = TrackedFrame(
                    frame_idx=cur.frame_idx,
                    persons=cur.persons,
                    ball_bbox=(interp[0], interp[1], interp[2], interp[3]),
                    ball_confidence=min(cur.ball_confidence, 0.5),
                    ran_detector=cur.ran_detector,
                )
        return out
