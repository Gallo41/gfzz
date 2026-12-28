"""Gera um clipe curto .mp4 sintético (campo verde, 2 times, goleiro e bola em movimento)
para validar e benchmarkar o pipeline GFZ localmente sem depender de vídeos protegidos."""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np


def _draw_player(
    frame: np.ndarray,
    cx: int,
    feet_y: int,
    shirt_bgr: tuple[int, int, int],
    shorts_bgr: tuple[int, int, int] = (230, 230, 230),
    height: int = 110,
) -> None:
    half_w = max(12, height // 6)
    head_r = max(7, height // 12)
    top_y = feet_y - height
    # Legs / shorts
    cv2.rectangle(frame, (cx - half_w, feet_y - height // 2), (cx + half_w, feet_y), shorts_bgr, -1)
    # Torso / shirt
    cv2.rectangle(frame, (cx - half_w, top_y + head_r * 2), (cx + half_w, feet_y - height // 2), shirt_bgr, -1)
    # Head
    cv2.circle(frame, (cx, top_y + head_r), head_r, (180, 200, 235), -1)


def generate_demo_clip(output_path: Path, width: int = 960, height: int = 540, fps: float = 30.0, seconds: int = 5) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    total_frames = int(fps * seconds)
    writer = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))

    for i in range(total_frames):
        # Striped green pitch
        frame = np.full((height, width, 3), (38, 148, 42), dtype=np.uint8)
        for s in range(0, width, 80):
            if (s // 80) % 2 == 0:
                cv2.rectangle(frame, (s, 0), (s + 80, height), (45, 162, 48), -1)
        # Pitch lines
        cv2.rectangle(frame, (40, 50), (width - 40, height - 50), (235, 245, 235), 2)
        cv2.line(frame, (width // 2, 50), (width // 2, height - 50), (235, 245, 235), 2)
        cv2.circle(frame, (width // 2, height // 2), 65, (235, 245, 235), 2)

        # Goalkeeper (left, neon yellow)
        _draw_player(frame, 90, 310, (30, 230, 235), shorts_bgr=(20, 20, 20))
        # Team A (Palmeiras-style dark green)
        ax1, ax2 = 240 + int(np.sin(i / 25.0) * 18), 460 + int(np.cos(i / 30.0) * 15)
        _draw_player(frame, ax1, 355, (28, 92, 22), shorts_bgr=(240, 240, 240))
        _draw_player(frame, ax2, 330, (28, 92, 22), shorts_bgr=(240, 240, 240))
        # Team B (white shirt)
        bx1, bx2 = 640 - int(np.sin(i / 28.0) * 14), 760
        _draw_player(frame, bx1, 350, (240, 240, 240), shorts_bgr=(30, 40, 120))
        _draw_player(frame, bx2, 320, (240, 240, 240), shorts_bgr=(30, 40, 120))

        # Ball moving A1 -> A2 -> B1
        if i < 45:
            ball_pos = (ax1 + 10, 352)
        elif i < 75:
            t = (i - 45) / 30.0
            ball_pos = (int(ax1 + t * (ax2 - ax1)), int(352 + t * (327 - 352)))
        elif i < 110:
            ball_pos = (ax2 + 8, 327)
        elif i < 130:
            t = (i - 110) / 20.0
            ball_pos = (int(ax2 + t * (bx1 - ax2)), int(327 + t * (347 - 327)))
        else:
            ball_pos = (bx1 - 8, 347)

        cv2.circle(frame, ball_pos, 11, (245, 245, 245), -1)
        cv2.circle(frame, ball_pos, 11, (30, 30, 30), 2)
        writer.write(frame)

    writer.release()
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera clipe .mp4 de demonstração para o GFZ PoC")
    parser.add_argument("--output", default="data/videos/demo_palmeiras_poc.mp4")
    parser.add_argument("--seconds", type=int, default=5)
    parser.add_argument("--fps", type=float, default=30.0)
    args = parser.parse_args()
    out = generate_demo_clip(Path(args.output), fps=args.fps, seconds=args.seconds)
    print(f"Clipe gerado: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
