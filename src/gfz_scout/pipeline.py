from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2

from gfz_scout.analyst import generate_tactical_report
from gfz_scout.db import ingest_match_json
from gfz_scout.detector import DetectorBackend, RFDETRDetector, VideoTracker
from gfz_scout.exporter import export_match_json
from gfz_scout.jersey_reader import NullSafeJerseyResolver
from gfz_scout.schema import CoordinateSystem, MatchTelemetryDocument, VideoMeta
from gfz_scout.team_classifier import TeamClassifier, crop_upper_torso
from gfz_scout.touch_detector import BallTouchDetector, FrameObservation, PlayerSnapshot
from gfz_scout.visualizer import render_annotated_video


@dataclass
class PipelineConfig:
    video_path: Path
    match_id: str
    output_json: Path
    db_path: Path = Path("palmeiras_scout.db")
    output_report: Path | None = None
    output_annotated_video: Path | None = None
    weights_path: str | None = None
    frame_stride: int = 1
    confidence_threshold: float = 0.35
    ball_confidence_threshold: float = 0.13
    min_consecutive_frames: int = 3
    use_fp16: bool = True
    force_cpu: bool = False
    use_llm: bool = False
    omniroute_base_url: str = "http://localhost:20128/v1"
    llm_model: str = "auto"


@dataclass
class PipelineResult:
    document: MatchTelemetryDocument
    report: str
    metrics: dict[str, Any]
    json_path: Path
    db_path: Path
    report_path: Path | None
    annotated_video_path: Path | None = None


def _get_peak_vram_mib() -> float | None:
    try:
        import torch

        if torch.cuda.is_available():
            return round(torch.cuda.max_memory_allocated() / (1024 * 1024), 2)
    except Exception:
        pass
    return None


def run_pipeline(
    cfg: PipelineConfig,
    detector: DetectorBackend | None = None,
    jersey_resolver: NullSafeJerseyResolver | None = None,
) -> PipelineResult:
    """Run the full offline Phase 1 PoC pipeline on a single .mp4 video clip."""
    cap = cv2.VideoCapture(str(cfg.video_path))
    if not cap.isOpened():
        raise FileNotFoundError(f"Não foi possível abrir o vídeo: {cfg.video_path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)

    if detector is None:
        detector = RFDETRDetector(
            weights_path=cfg.weights_path,
            confidence_threshold=cfg.confidence_threshold,
            ball_confidence_threshold=cfg.ball_confidence_threshold,
            use_fp16=cfg.use_fp16,
            force_cpu=cfg.force_cpu,
        )

    is_coco_mode = bool(getattr(detector, "is_coco_mode", False))
    resolver = jersey_resolver or NullSafeJerseyResolver()
    team_clf = TeamClassifier()
    tracker = VideoTracker(detector=detector, fps=fps, frame_stride=cfg.frame_stride)

    t_start = time.perf_counter()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
    except Exception:
        pass

    tracked_frames = []
    team_by_track: dict[int, str] = {}
    role_by_track: dict[int, str] = {}
    torso_crops_by_track: dict[int, Any] = {}
    frames_detector_ran = 0
    frame_idx = 0

    while True:
        ok, frame_bgr = cap.read()
        if not ok:
            break

        tf = tracker.process_frame(frame_bgr, frame_idx)
        tracked_frames.append(tf)

        if tf.ran_detector:
            frames_detector_ran += 1
            if tf.persons:
                bboxes = [p.bbox for p in tf.persons]
                roles = [p.role for p in tf.persons]
                teams = team_clf.fit_predict_frame(
                    frame_bgr,
                    bboxes,
                    roles,
                    detect_coco_outliers=is_coco_mode,
                )
                for p, team in zip(tf.persons, teams):
                    team_by_track[p.tracker_id] = team
                    if team == "Goalkeeper":
                        role_by_track[p.tracker_id] = "goalkeeper"
                    elif team == "Referee":
                        role_by_track[p.tracker_id] = "referee"
                    else:
                        role_by_track[p.tracker_id] = p.role
                    torso_crops_by_track[p.tracker_id] = crop_upper_torso(frame_bgr, p.bbox)

        frame_idx += 1

    cap.release()
    tracked_frames = tracker.interpolate_short_ball_gaps(tracked_frames)

    touch_detector = BallTouchDetector(
        min_consecutive_frames=cfg.min_consecutive_frames,
        frame_width=width,
        frame_height=height,
        fps=fps,
        event_id_prefix=f"{cfg.match_id}_evt",
    )

    jersey_by_track: dict[int, int | None] = {}
    for tf in tracked_frames:
        snapshots: list[PlayerSnapshot] = []
        for p in tf.persons:
            team = team_by_track.get(p.tracker_id, "Unknown")
            raw_role = role_by_track.get(p.tracker_id, p.role)
            if raw_role == "referee" or team == "Referee":
                continue
            # Cost-saving: only resolve OCR once per active player track via fail-closed resolver.
            jersey, qa = resolver.resolve_player_identity(
                tracker_id=p.tracker_id,
                torso_crop=torso_crops_by_track.get(p.tracker_id),
            )
            jersey_by_track[p.tracker_id] = jersey
            snapshots.append(
                PlayerSnapshot(
                    tracker_id=p.tracker_id,
                    bbox=p.bbox,
                    team=team,
                    role="goalkeeper" if raw_role == "goalkeeper" else "outfield",
                    player_jersey=jersey,
                    qa=qa,
                )
            )
        touch_detector.process_frame(
            FrameObservation(frame_idx=tf.frame_idx, ball_bbox=tf.ball_bbox, players=snapshots)
        )

    events = touch_detector.finalize()
    elapsed_s = max(1e-6, time.perf_counter() - t_start)

    annotated_video_path: Path | None = None
    if cfg.output_annotated_video is not None:
        annotated_video_path = render_annotated_video(
            source_video=cfg.video_path,
            output_video=cfg.output_annotated_video,
            tracked_frames=tracked_frames,
            team_by_track=team_by_track,
            role_by_track=role_by_track,
            jersey_by_track=jersey_by_track,
            events=events,
            fps=fps,
        )

    doc = MatchTelemetryDocument(
        match_id=cfg.match_id,
        video=VideoMeta(file=cfg.video_path.name, fps=round(fps, 3)),
        coordinate_system=CoordinateSystem(),
        events=events,
    )
    json_path = export_match_json(doc, cfg.output_json)
    ingest_match_json(json_path, cfg.db_path)

    report = generate_tactical_report(
        doc,
        use_llm=cfg.use_llm,
        omniroute_base_url=cfg.omniroute_base_url,
        model=cfg.llm_model,
    )
    report_path: Path | None = None
    if cfg.output_report is not None:
        cfg.output_report.parent.mkdir(parents=True, exist_ok=True)
        cfg.output_report.write_text(report, encoding="utf-8")
        report_path = cfg.output_report

    metrics: dict[str, Any] = {
        "device": getattr(detector, "device_used", "unknown"),
        "fp16_enabled": bool(getattr(detector, "fp16_enabled", False)),
        "frame_stride": cfg.frame_stride,
        "frames_total": frame_idx,
        "frames_detector_ran": frames_detector_ran,
        "duration_s": round(frame_idx / fps, 3) if fps > 0 else 0.0,
        "elapsed_s": round(elapsed_s, 3),
        "effective_fps": round(frame_idx / elapsed_s, 2),
        "peak_vram_mib": _get_peak_vram_mib(),
        "events_count": len(events),
        "persons_tracked": len(team_by_track),
        "ball_detected_frames": sum(1 for tf in tracked_frames if tf.ball_bbox is not None),
    }

    metrics_path = json_path.with_name(f"{cfg.match_id}.metrics.json")
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    return PipelineResult(
        document=doc,
        report=report,
        metrics=metrics,
        json_path=json_path,
        db_path=cfg.db_path,
        report_path=report_path,
        annotated_video_path=annotated_video_path,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GFZ Fase 1 PoC — Pipeline CV + Scout Tático")
    parser.add_argument("--video", required=True, help="Caminho do clipe .mp4")
    parser.add_argument("--match-id", required=True, help="Identificador único da partida/clipe")
    parser.add_argument("--output-json", required=True, help="Caminho do JSON tm-football-1.1")
    parser.add_argument("--db", default="palmeiras_scout.db", help="Caminho do banco SQLite local")
    parser.add_argument("--output-report", default=None, help="Caminho do relatório tático .md")
    parser.add_argument("--weights", default=None, help="Pesos fine-tuned opcionais RF-DETR-nano")
    parser.add_argument("--frame-stride", type=int, default=1, help="Rodar detector a cada N frames")
    parser.add_argument("--confidence", type=float, default=0.35, help="Limiar de confiança do detector")
    parser.add_argument("--min-touch-frames", type=int, default=3, help="Frames mínimos de contato bola-pés")
    parser.add_argument("--no-fp16", action="store_true", help="Desativar FP16 em CUDA")
    parser.add_argument("--cpu", action="store_true", help="Forçar execução em CPU")
    parser.add_argument("--use-llm", action="store_true", help="Usar OmniRoute local para redigir o resumo")
    args = parser.parse_args(argv)

    cfg = PipelineConfig(
        video_path=Path(args.video),
        match_id=args.match_id,
        output_json=Path(args.output_json),
        db_path=Path(args.db),
        output_report=Path(args.output_report) if args.output_report else None,
        weights_path=args.weights,
        frame_stride=args.frame_stride,
        confidence_threshold=args.confidence,
        min_consecutive_frames=args.min_touch_frames,
        use_fp16=not args.no_fp16,
        force_cpu=args.cpu,
        use_llm=args.use_llm,
    )
    res = run_pipeline(cfg)
    print(f"[GFZ PoC] Concluído: {res.metrics}")
    print(f"[GFZ PoC] JSON: {res.json_path}")
    print(f"[GFZ PoC] SQLite: {res.db_path}")
    if res.report_path:
        print(f"[GFZ PoC] Relatório UEFA Pro: {res.report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
