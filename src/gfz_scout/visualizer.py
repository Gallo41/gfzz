from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import av
import cv2
import numpy as np

from gfz_scout.detector import TrackedFrame
from gfz_scout.schema import FootballEvent

# Broadcast palette (BGR for OpenCV)
_TEAM_COLORS_BGR: dict[str, tuple[int, int, int]] = {
    "Team_A": (94, 197, 34),      # emerald #22C55E
    "Team_B": (248, 189, 56),     # sky #38BDF8
    "Goalkeeper": (21, 204, 250), # amber #FACC15
    "Referee": (184, 163, 148),   # slate #94A3B8
    "Unknown": (163, 163, 163),
}


def _color_for(team: str, role: str) -> tuple[int, int, int]:
    if role == "goalkeeper":
        return _TEAM_COLORS_BGR["Goalkeeper"]
    if role == "referee":
        return _TEAM_COLORS_BGR["Referee"]
    return _TEAM_COLORS_BGR.get(team, _TEAM_COLORS_BGR["Unknown"])


def _draw_badge(
    frame: np.ndarray,
    text: str,
    center_x: int,
    top_y: int,
    accent_bgr: tuple[int, int, int],
) -> None:
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.42
    thickness = 1
    (tw, th), baseline = cv2.getTextSize(text, font, scale, thickness)
    pad_x, pad_y = 5, 3
    h, w = frame.shape[:2]
    x1 = max(2, min(w - tw - pad_x * 2 - 2, center_x - (tw + pad_x * 2) // 2))
    y1 = max(2, min(h - th - pad_y * 2 - 2, top_y - th - pad_y * 2))
    x2 = x1 + tw + pad_x * 2
    y2 = y1 + th + pad_y * 2

    overlay = frame.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), (14, 18, 23), -1)
    cv2.addWeighted(overlay, 0.78, frame, 0.22, 0, frame)
    cv2.rectangle(frame, (x1, y1), (x2, y2), accent_bgr, 1)
    cv2.putText(
        frame,
        text,
        (x1 + pad_x, y2 - pad_y - baseline + 1),
        font,
        scale,
        (242, 245, 248),
        thickness,
        cv2.LINE_AA,
    )


def render_annotated_video(
    source_video: str | Path,
    output_video: str | Path,
    tracked_frames: Sequence[TrackedFrame],
    team_by_track: Mapping[int, str],
    role_by_track: Mapping[int, str],
    jersey_by_track: Mapping[int, int | None],
    events: Sequence[FootballEvent],
    fps: float = 30.0,
) -> Path:
    """Render a browser-compatible H.264 (yuv420p) MP4 with broadcast CV overlays."""
    src_path = Path(source_video)
    out_path = Path(output_video)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(src_path))
    if not cap.isOpened():
        raise FileNotFoundError(f"Não foi possível abrir o vídeo fonte: {src_path}")

    raw_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)
    raw_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)
    out_w = max(2, raw_w - (raw_w % 2))
    out_h = max(2, raw_h - (raw_h % 2))
    rate = max(1, int(round(fps or cap.get(cv2.CAP_PROP_FPS) or 30.0)))

    by_frame: dict[int, TrackedFrame] = {tf.frame_idx: tf for tf in tracked_frames}
    event_frames = [(e.frame, e) for e in events]

    container = av.open(str(out_path), mode="w", options={"movflags": "+faststart"})
    try:
        stream = container.add_stream("libx264", rate=rate)
        stream.width = out_w
        stream.height = out_h
        stream.pix_fmt = "yuv420p"
        stream.options = {"preset": "ultrafast", "crf": "23"}

        frame_idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if frame.shape[1] != out_w or frame.shape[0] != out_h:
                frame = frame[:out_h, :out_w].copy()

            tf = by_frame.get(frame_idx)
            if tf is not None:
                # Draw subtle feet ellipses first so badges sit cleanly on top.
                for p in tf.persons:
                    team = team_by_track.get(p.tracker_id, "Unknown")
                    role = role_by_track.get(p.tracker_id, p.role)
                    color = _color_for(team, role)
                    x1, y1, x2, y2 = p.bbox
                    cx = int(round((x1 + x2) * 0.5))
                    feet_y = int(round(y2))
                    rx = max(10, int(round((x2 - x1) * 0.55)))
                    ry = max(4, int(round(rx * 0.34)))

                    cv2.ellipse(
                        frame,
                        (cx, feet_y),
                        (rx, ry),
                        0,
                        -45,
                        225,
                        color,
                        2,
                        cv2.LINE_AA,
                    )

                    jersey = jersey_by_track.get(p.tracker_id)
                    if role == "referee":
                        label = f"ARB #{p.tracker_id}"
                    elif role == "goalkeeper":
                        label = f"GK {jersey}" if jersey is not None else f"GK #{p.tracker_id}"
                    else:
                        tag = "A" if team == "Team_A" else ("B" if team == "Team_B" else "?")
                        label = f"{tag} · {jersey}" if jersey is not None else f"{tag} · #{p.tracker_id}"
                    _draw_badge(frame, label, cx, int(round(y1)) - 4, color)

                if tf.ball_bbox is not None:
                    bx1, by1, bx2, by2 = tf.ball_bbox
                    bcx = int(round((bx1 + bx2) * 0.5))
                    bcy = int(round((by1 + by2) * 0.5))
                    br = max(7, int(round(max(bx2 - bx1, by2 - by1) * 0.65)))
                    cv2.circle(frame, (bcx, bcy), br + 3, (15, 23, 42), 2, cv2.LINE_AA)
                    cv2.circle(frame, (bcx, bcy), br + 1, (255, 255, 255), 2, cv2.LINE_AA)

            # Highlight active touch/pass moments for ~0.4s around the event frame.
            active_evts = [
                (ev_f, ev) for ev_f, ev in event_frames if 0 <= (frame_idx - ev_f) <= 10
            ]
            for ev_f, ev in active_evts:
                age = frame_idx - ev_f
                ex = int(round(ev.start.x * out_w))
                ey = int(round(ev.start.y * out_h))
                radius = 18 + age * 4
                ring_color = (21, 204, 250) if ev.qa.flag == "identity_uncertain" else (94, 197, 34)
                cv2.circle(frame, (ex, ey), radius, ring_color, 2, cv2.LINE_AA)
                ev_label = (
                    f"TOQUE {ev.team} · #{ev.player_jersey}"
                    if ev.player_jersey is not None
                    else f"TOQUE {ev.team} · ?"
                )
                _draw_badge(frame, ev_label, ex, max(28, ey - 24), ring_color)

            # Subtle HUD timestamp pill (top-left).
            ts_text = f"{frame_idx / rate:05.2f}s  |  F{frame_idx:04d}"
            cv2.rectangle(frame, (12, 12), (170, 36), (11, 14, 17), -1)
            cv2.rectangle(frame, (12, 12), (170, 36), (44, 54, 68), 1)
            cv2.putText(
                frame,
                ts_text,
                (20, 29),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.46,
                (230, 236, 242),
                1,
                cv2.LINE_AA,
            )

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            av_frame = av.VideoFrame.from_ndarray(rgb, format="rgb24")
            for packet in stream.encode(av_frame):
                container.mux(packet)
            frame_idx += 1

        for packet in stream.encode():
            container.mux(packet)
    finally:
        cap.release()
        container.close()

    return out_path
