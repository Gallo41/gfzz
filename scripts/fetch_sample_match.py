"""Baixa um clipe real de transmissão de futebol (Roboflow Sports) via gdown,
recorta os primeiros 8 segundos em H.264 (yuv420p) compatível com HTML5,
e processa com RF-DETR-nano na GPU local gerando vídeo anotado, JSON e SQLite."""

from __future__ import annotations

import argparse
from pathlib import Path

import av
import gdown

from gfz_scout.pipeline import PipelineConfig, run_pipeline

ROBOFLOW_CANDIDATES = [
    ("08fd33_0.mp4", "1OG8K6wqUw9t7lp9ms1M48DxRhwTYciK-"),
    ("2e57b9_0.mp4", "19PGw55V8aA6GZu5-Aac5_9mCy3fNxmEf"),
]


def trim_to_h264(src: Path, dst: Path, max_seconds: float = 8.0) -> tuple[float, int]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with av.open(str(src)) as inp:
        vstream = inp.streams.video[0]
        fps = float(vstream.average_rate or 25.0)
        rate = max(1, int(round(fps)))
        out_w = max(2, vstream.width - (vstream.width % 2))
        out_h = max(2, vstream.height - (vstream.height % 2))
        max_frames = int(round(rate * max_seconds))

        written = 0
        with av.open(str(dst), mode="w", options={"movflags": "+faststart"}) as out:
            ostream = out.add_stream("libx264", rate=rate)
            ostream.width = out_w
            ostream.height = out_h
            ostream.pix_fmt = "yuv420p"
            ostream.options = {"preset": "ultrafast", "crf": "23"}

            for frame in inp.decode(video=0):
                if written >= max_frames:
                    break
                rgb = frame.to_ndarray(format="rgb24")[:out_h, :out_w]
                av_frame = av.VideoFrame.from_ndarray(rgb, format="rgb24")
                for pkt in ostream.encode(av_frame):
                    out.mux(pkt)
                written += 1
            for pkt in ostream.encode():
                out.mux(pkt)
    return float(rate), written


def download_real_clip(target_full: Path) -> Path:
    if target_full.exists() and target_full.stat().st_size > 100_000:
        print(f"[GFZ Demo] Clipe já presente em cache: {target_full}")
        return target_full
    target_full.parent.mkdir(parents=True, exist_ok=True)
    for name, file_id in ROBOFLOW_CANDIDATES:
        url = f"https://drive.google.com/uc?id={file_id}"
        print(f"[GFZ Demo] Tentando baixar {name} ({url})...")
        try:
            downloaded = gdown.download(url, str(target_full), quiet=False)
            if downloaded and target_full.exists() and target_full.stat().st_size > 100_000:
                print(f"[GFZ Demo] Download OK: {target_full} ({target_full.stat().st_size / 1e6:.2f} MB)")
                return target_full
        except Exception as exc:
            print(f"[GFZ Demo] Falhou {name}: {exc}")
    raise RuntimeError("Não foi possível baixar nenhum clipe real do Roboflow Sports.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepara clipe real de futebol e processa no GFZ PoC")
    parser.add_argument("--seconds", type=float, default=8.0)
    parser.add_argument("--frame-stride", type=int, default=2)
    parser.add_argument("--match-id", default="real_broadcast_sample")
    args = parser.parse_args()

    videos_dir = Path("data/videos")
    outputs_dir = Path("data/outputs")
    full_path = videos_dir / "roboflow_08fd33_full.mp4"
    sample_path = videos_dir / f"{args.match_id}.mp4"

    download_real_clip(full_path)
    fps, written = trim_to_h264(full_path, sample_path, max_seconds=args.seconds)
    print(f"[GFZ Demo] Recorte H.264 yuv420p pronto: {sample_path} ({written} frames @ {fps:.0f} FPS)")

    cfg = PipelineConfig(
        video_path=sample_path,
        match_id=args.match_id,
        output_json=outputs_dir / f"{args.match_id}.json",
        db_path=outputs_dir / "palmeiras_scout.db",
        output_report=outputs_dir / f"{args.match_id}_report.md",
        output_annotated_video=outputs_dir / f"{args.match_id}_annotated.mp4",
        frame_stride=args.frame_stride,
        confidence_threshold=0.35,
        ball_confidence_threshold=0.13,
        min_consecutive_frames=3,
        use_fp16=True,
    )
    res = run_pipeline(cfg)
    print(f"[GFZ Demo] Métricas RTX 3050: {res.metrics}")
    print(f"[GFZ Demo] Vídeo anotado H.264: {res.annotated_video_path}")
    print(f"[GFZ Demo] JSON tm-football-1.1: {res.json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
