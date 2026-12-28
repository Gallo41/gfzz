from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from gfz_scout.schema import FootballEvent, PlayerRole, Point2D, QAStatus


@dataclass(frozen=True)
class PlayerSnapshot:
    tracker_id: int
    bbox: tuple[float, float, float, float]
    team: str
    role: str  # "outfield" | "goalkeeper" | "referee"
    player_jersey: int | None = None
    qa: QAStatus | None = None


@dataclass(frozen=True)
class FrameObservation:
    frame_idx: int
    ball_bbox: tuple[float, float, float, float] | None
    players: Sequence[PlayerSnapshot]


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _ball_center(bbox: Sequence[float]) -> tuple[float, float]:
    return ((bbox[0] + bbox[2]) * 0.5, (bbox[1] + bbox[3]) * 0.5)


def _feet_point(bbox: Sequence[float]) -> tuple[float, float]:
    return ((bbox[0] + bbox[2]) * 0.5, float(bbox[3]))


class BallTouchDetector:
    """Detects sustained ball touches using dynamic feet-to-ball Euclidean distance.

    When the closest eligible player (ignoring referees) stays below a height-scaled
    threshold for `min_consecutive_frames` consecutive frames, emits a single touch
    event and retroactively links the previous event as a completed/incomplete pass.
    """

    def __init__(
        self,
        min_consecutive_frames: int = 3,
        frame_width: int = 1280,
        frame_height: int = 720,
        fps: float = 30.0,
        threshold_ratio: float = 0.30,
        min_threshold_px: float = 16.0,
        max_threshold_px: float = 95.0,
        event_id_prefix: str = "evt",
    ) -> None:
        self.min_consecutive_frames = max(1, min_consecutive_frames)
        self.frame_width = max(1, frame_width)
        self.frame_height = max(1, frame_height)
        self.fps = fps if fps > 0 else 30.0
        self.threshold_ratio = threshold_ratio
        self.min_threshold_px = min_threshold_px
        self.max_threshold_px = max_threshold_px
        self.event_id_prefix = event_id_prefix

        self._candidate_track_id: int | None = None
        self._candidate_streak: int = 0
        self._active_emitted_track_id: int | None = None
        self._events: list[FootballEvent] = []

    def distance_threshold_px(self, bbox: Sequence[float]) -> float:
        bbox_height = max(1.0, float(bbox[3] - bbox[1]))
        scaled = bbox_height * self.threshold_ratio
        return max(self.min_threshold_px, min(self.max_threshold_px, scaled))

    def process_frame(self, obs: FrameObservation) -> list[FootballEvent]:
        if obs.ball_bbox is None:
            self._candidate_track_id = None
            self._candidate_streak = 0
            self._active_emitted_track_id = None
            return []

        bcx, bcy = _ball_center(obs.ball_bbox)
        best_player: PlayerSnapshot | None = None
        best_dist = float("inf")

        for player in obs.players:
            if player.role == "referee" or player.team == "Referee":
                continue
            px, py = _feet_point(player.bbox)
            dist = math.hypot(bcx - px, bcy - py)
            threshold = self.distance_threshold_px(player.bbox)
            if dist <= threshold and dist < best_dist:
                best_dist = dist
                best_player = player

        if best_player is None:
            self._candidate_track_id = None
            self._candidate_streak = 0
            self._active_emitted_track_id = None
            return []

        if best_player.tracker_id == self._candidate_track_id:
            self._candidate_streak += 1
        else:
            self._candidate_track_id = best_player.tracker_id
            self._candidate_streak = 1

        if (
            self._candidate_streak >= self.min_consecutive_frames
            and self._active_emitted_track_id != best_player.tracker_id
        ):
            event = self._build_event(obs.frame_idx, best_player)
            self._link_previous_event(event)
            self._events.append(event)
            self._active_emitted_track_id = best_player.tracker_id
            return [event]

        return []

    def _build_event(self, frame_idx: int, player: PlayerSnapshot) -> FootballEvent:
        event_num = len(self._events) + 1
        px, py = _feet_point(player.bbox)
        role: PlayerRole = "goalkeeper" if player.role == "goalkeeper" else "outfield"
        qa = player.qa or QAStatus(
            reviewed=False,
            flag="identity_uncertain" if player.player_jersey is None else None,
        )
        related = [self._events[-1].event_id] if self._events else []
        return FootballEvent(
            event_id=f"{self.event_id_prefix}_{event_num:04d}",
            frame=frame_idx,
            video_time_s=round(frame_idx / self.fps, 3),
            team=player.team,
            player_jersey=player.player_jersey,
            player_role=role,
            event_group="possession",
            sub_event="touch",
            outcome="complete",
            start=Point2D(
                x=round(_clamp01(px / self.frame_width), 4),
                y=round(_clamp01(py / self.frame_height), 4),
            ),
            related_event_ids=related,
            qa=qa,
        )

    def _link_previous_event(self, current: FootballEvent) -> None:
        if not self._events:
            return
        prev = self._events[-1]
        same_team = prev.team == current.team and prev.team not in {"Unknown", "Referee"}
        updated_prev = prev.model_copy(
            update={
                "sub_event": "pass",
                "outcome": "complete" if same_team else "incomplete",
            }
        )
        self._events[-1] = updated_prev

    def finalize(self) -> list[FootballEvent]:
        return list(self._events)
