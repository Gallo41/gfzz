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


def _foot_zone_distance(ball_xy: tuple[float, float], bbox: Sequence[float]) -> float:
    """Distance from ball center to the player's lower-leg / stride zone [x1..x2, y2-0.18h..y2]."""
    bcx, bcy = ball_xy
    x1, y1, x2, y2 = float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])
    bh = max(1.0, y2 - y1)
    qx = min(max(bcx, x1), x2)
    qy = min(max(bcy, y2 - 0.18 * bh), y2)
    return math.hypot(bcx - qx, bcy - qy)


def _cos_angle(v1: tuple[float, float], v2: tuple[float, float]) -> float:
    n1 = math.hypot(v1[0], v1[1])
    n2 = math.hypot(v2[0], v2[1])
    if n1 < 1e-6 or n2 < 1e-6:
        return 1.0
    return max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))


def relink_events(
    events: Sequence[FootballEvent],
    reassign_ids_prefix: str | None = None,
) -> list[FootballEvent]:
    """Sort events chronologically, link consecutive touches into passes, and optionally renumber IDs."""
    if not events:
        return []
    ordered = sorted(events, key=lambda e: (e.frame, e.video_time_s))
    result: list[FootballEvent] = []
    for idx, evt in enumerate(ordered):
        new_id = f"{reassign_ids_prefix}_{idx + 1:04d}" if reassign_ids_prefix else evt.event_id
        related = [result[-1].event_id] if result else []
        sub_event = evt.sub_event
        outcome = evt.outcome
        if idx < len(ordered) - 1:
            nxt = ordered[idx + 1]
            if sub_event in {"touch", "pass"}:
                same_team = evt.team == nxt.team and evt.team not in {"Unknown", "Referee"}
                sub_event = "pass"
                outcome = "complete" if same_team else "incomplete"
        else:
            if sub_event == "pass" and idx == len(ordered) - 1 and len(ordered) == 1:
                sub_event = "touch"
                outcome = "complete"
        result.append(
            evt.model_copy(
                update={
                    "event_id": new_id,
                    "sub_event": sub_event,
                    "outcome": outcome,
                    "related_event_ids": related,
                }
            )
        )
    return result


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
        threshold_ratio: float = 0.36,
        min_threshold_px: float = 16.0,
        max_threshold_px: float = 95.0,
        max_occlusion_gap: int = 2,
        enable_kinematic_touch: bool = True,
        event_id_prefix: str = "evt",
    ) -> None:
        self.min_consecutive_frames = max(1, min_consecutive_frames)
        self.frame_width = max(1, frame_width)
        self.frame_height = max(1, frame_height)
        self.fps = fps if fps > 0 else 30.0
        self.threshold_ratio = threshold_ratio
        self.min_threshold_px = min_threshold_px
        self.max_threshold_px = max_threshold_px
        self.max_occlusion_gap = max(0, max_occlusion_gap)
        self.enable_kinematic_touch = enable_kinematic_touch
        self.event_id_prefix = event_id_prefix

        self._candidate_track_id: int | None = None
        self._candidate_streak: int = 0
        self._occlusion_gap: int = 0
        self._active_emitted_track_id: int | None = None
        self._events: list[FootballEvent] = []
        self._event_track_ids: list[tuple[int, int]] = []  # (frame_idx, tracker_id)
        self._history: list[FrameObservation] = []

    def distance_threshold_px(self, bbox: Sequence[float]) -> float:
        bbox_height = max(1.0, float(bbox[3] - bbox[1]))
        scaled = bbox_height * self.threshold_ratio
        return max(self.min_threshold_px, min(self.max_threshold_px, scaled))

    def process_frame(self, obs: FrameObservation) -> list[FootballEvent]:
        self._history.append(obs)
        if obs.ball_bbox is None:
            if self._candidate_track_id is not None and self._occlusion_gap < self.max_occlusion_gap:
                self._occlusion_gap += 1
                return []
            self._candidate_track_id = None
            self._candidate_streak = 0
            self._occlusion_gap = 0
            self._active_emitted_track_id = None
            return []

        self._occlusion_gap = 0
        bcx, bcy = _ball_center(obs.ball_bbox)
        best_player: PlayerSnapshot | None = None
        best_score = float("inf")

        for player in obs.players:
            if player.role == "referee" or player.team == "Referee":
                continue
            zone_dist = _foot_zone_distance((bcx, bcy), player.bbox)
            threshold = self.distance_threshold_px(player.bbox)
            if zone_dist <= threshold:
                px, py = _feet_point(player.bbox)
                tie_break = zone_dist + 0.05 * math.hypot(bcx - px, bcy - py)
                if tie_break < best_score:
                    best_score = tie_break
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
            self._event_track_ids.append((obs.frame_idx, best_player.tracker_id))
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

    def _detect_kinematic_touches(self) -> list[tuple[int, PlayerSnapshot]]:
        """Detect 1-2 frame quick passes, receptions, or deflections with physical ball trajectories."""
        if not self.enable_kinematic_touch or len(self._history) < 4:
            return []

        min_speed = 3.5
        max_speed = 95.0
        ball_indices = [idx for idx, o in enumerate(self._history) if o.ball_bbox is not None]
        if len(ball_indices) < 3:
            return []

        pos_in_ball = {h_idx: b_pos for b_pos, h_idx in enumerate(ball_indices)}

        def _bxy(h_idx: int) -> tuple[float, float]:
            bb = self._history[h_idx].ball_bbox
            assert bb is not None
            return _ball_center(bb)

        def _step_ok(idx_a: int, idx_b: int) -> tuple[bool, tuple[float, float], float]:
            dt = self._history[idx_b].frame_idx - self._history[idx_a].frame_idx
            if dt < 1 or dt > 3:
                return False, (0.0, 0.0), 0.0
            ax, ay = _bxy(idx_a)
            bx, by = _bxy(idx_b)
            vx, vy = bx - ax, by - ay
            spd = math.hypot(vx, vy) / dt
            return (min_speed <= spd <= max_speed), (vx / dt, vy / dt), spd

        raw_candidates: list[tuple[int, float, PlayerSnapshot]] = []

        for h_idx in ball_indices:
            obs = self._history[h_idx]
            bxy = _bxy(h_idx)
            best_p: PlayerSnapshot | None = None
            best_d = float("inf")
            for p in obs.players:
                if p.role == "referee" or p.team == "Referee":
                    continue
                d = _foot_zone_distance(bxy, p.bbox)
                if d <= self.distance_threshold_px(p.bbox) * 1.25 and d < best_d:
                    best_d = d
                    best_p = p
            if best_p is None:
                continue

            b_pos = pos_in_ball[h_idx]

            # Check outgoing trajectory (departure: h_idx -> f1 -> f2)
            has_departure = False
            v_out: tuple[float, float] = (0.0, 0.0)
            spd_out = 0.0
            if b_pos + 2 < len(ball_indices):
                f1, f2 = ball_indices[b_pos + 1], ball_indices[b_pos + 2]
                ok1, v1, s1 = _step_ok(h_idx, f1)
                ok2, v2, s2 = _step_ok(f1, f2)
                if ok1 and ok2 and _cos_angle(v1, v2) >= 0.72:
                    d_f2 = _foot_zone_distance(_bxy(f2), best_p.bbox)
                    if d_f2 > best_d + 12.0:
                        has_departure = True
                        v_out = v1
                        spd_out = 0.5 * (s1 + s2)

            # Check incoming trajectory (arrival: p2 -> p1 -> h_idx)
            has_arrival = False
            v_in: tuple[float, float] = (0.0, 0.0)
            spd_in = 0.0
            if b_pos >= 2:
                p2, p1 = ball_indices[b_pos - 2], ball_indices[b_pos - 1]
                ok1, v1, s1 = _step_ok(p2, p1)
                ok2, v2, s2 = _step_ok(p1, h_idx)
                if ok1 and ok2 and _cos_angle(v1, v2) >= 0.72:
                    d_p2 = _foot_zone_distance(_bxy(p2), best_p.bbox)
                    if d_p2 > best_d + 12.0:
                        has_arrival = True
                        v_in = v2
                        spd_in = 0.5 * (s1 + s2)

            is_touch = False
            if has_departure and not has_arrival:
                # Ball started occluded/stationary at player's feet (or jumped from a prior false positive) and launched
                prev_occluded = (
                    b_pos == 0
                    or (obs.frame_idx - self._history[ball_indices[b_pos - 1]].frame_idx) >= 2
                    or not _step_ok(ball_indices[b_pos - 1], h_idx)[0]
                    or _foot_zone_distance(_bxy(ball_indices[b_pos - 1]), best_p.bbox)
                    <= self.distance_threshold_px(best_p.bbox) * 1.35
                )
                if prev_occluded:
                    is_touch = True
            elif has_arrival and not has_departure:
                # Ball arrived consistently at player's feet and stopped / became occluded by boot
                next_occluded_or_slow = (
                    b_pos == len(ball_indices) - 1
                    or (self._history[ball_indices[b_pos + 1]].frame_idx - obs.frame_idx) >= 2
                    or not _step_ok(h_idx, ball_indices[b_pos + 1])[0]
                    or _foot_zone_distance(_bxy(ball_indices[b_pos + 1]), best_p.bbox)
                    <= self.distance_threshold_px(best_p.bbox) * 1.35
                )
                if next_occluded_or_slow:
                    is_touch = True
            elif has_arrival and has_departure:
                # Ball passed through foot zone: only count if deflected in angle or speed
                cos_io = _cos_angle(v_in, v_out)
                speed_ratio = spd_out / max(1e-3, spd_in)
                if cos_io < 0.93 or speed_ratio < 0.68 or speed_ratio > 1.38:
                    is_touch = True

            if is_touch:
                raw_candidates.append((obs.frame_idx, best_d, best_p))

        if not raw_candidates:
            return []

        # Group nearby candidate frames for the same tracker_id and pick minimum-distance frame
        grouped: list[list[tuple[int, float, PlayerSnapshot]]] = []
        for cand in raw_candidates:
            if (
                grouped
                and grouped[-1][-1][2].tracker_id == cand[2].tracker_id
                and (cand[0] - grouped[-1][-1][0]) <= 6
            ):
                grouped[-1].append(cand)
            else:
                grouped.append([cand])

        accepted: list[tuple[int, PlayerSnapshot]] = []
        existing_records = list(self._event_track_ids)
        min_gap_same_player = max(8, int(round(self.fps * 0.45)))
        min_gap_any = 4

        for grp in grouped:
            best_frame, _, best_player = min(grp, key=lambda item: item[1])
            conflict = False
            for ef, etid in existing_records:
                if etid == best_player.tracker_id and abs(best_frame - ef) <= min_gap_same_player:
                    conflict = True
                    break
                if abs(best_frame - ef) < min_gap_any:
                    conflict = True
                    break
            if not conflict:
                accepted.append((best_frame, best_player))
                existing_records.append((best_frame, best_player.tracker_id))

        return accepted

    def finalize(self) -> list[FootballEvent]:
        extra = self._detect_kinematic_touches()
        if not extra:
            return list(self._events)
        combined = list(self._events)
        for frame_idx, player in extra:
            combined.append(self._build_event(frame_idx, player))
        self._events = relink_events(combined, reassign_ids_prefix=self.event_id_prefix)
        return list(self._events)
