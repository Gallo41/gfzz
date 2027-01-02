from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Literal

import av
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from gfz_scout.analyst import (
    build_user_friendly_report,
    generate_tactical_report,
    generate_user_friendly_report,
    summarize_telemetry,
)
from gfz_scout.db import (
    get_touches_by_player,
    ingest_match_json,
    list_matches,
    list_training_feedback,
    update_event_qa,
)
from gfz_scout.detector import DetectorBackend, RFDETRDetector
from gfz_scout.exporter import export_match_json
from gfz_scout.pipeline import PipelineConfig, run_pipeline
from gfz_scout.schema import MatchTelemetryDocument, QAStatus
from gfz_scout.training_feedback import (
    add_manual_touch_event,
    build_few_shot_examples,
    delete_touch_event,
    record_feedback_entry,
    summarize_training_feedback,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_VIDEOS_DIR = PROJECT_ROOT / "data" / "videos"
DEFAULT_OUTPUTS_DIR = PROJECT_ROOT / "data" / "outputs"
DEFAULT_DB_PATH = DEFAULT_OUTPUTS_DIR / "palmeiras_scout.db"
DEFAULT_FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", value.strip()).strip("_")
    return (cleaned or "clip")[:48]


class EventQAPatch(BaseModel):
    player_jersey: int | None = Field(default=None, ge=1, le=99)
    team: str | None = Field(default=None, min_length=1)
    reviewed: bool = True


class ReportRequest(BaseModel):
    use_llm: bool = False
    model: str = "auto"


class UserFriendlyReportRequest(BaseModel):
    """Request for a natural-language, user-friendly report (translated for final users)."""
    pass


class ManualEventCreate(BaseModel):
    video_time_s: float = Field(..., ge=0.0)
    team: str = Field(default="Team_A", min_length=1)
    player_jersey: int | None = Field(default=None, ge=1, le=99)
    player_role: Literal["goalkeeper", "outfield"] = "outfield"
    x: float = Field(default=0.5, ge=0.0, le=1.0)
    y: float = Field(default=0.5, ge=0.0, le=1.0)
    note: str | None = Field(default=None, max_length=280)


class DemoReprocessRequest(BaseModel):
    match_id: str = "real_broadcast_sample"
    frame_stride: int = Field(default=2, ge=1, le=6)
    min_touch_frames: int = Field(default=3, ge=1, le=10)


class YouTubeAnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=8)
    match_id: str = Field(default="youtube_clip")
    start_s: float = Field(default=0.0, ge=0.0)
    duration_s: float = Field(default=10.0, gt=0.0, le=15.0)
    frame_stride: int = Field(default=2, ge=1, le=6)
    min_touch_frames: int = Field(default=3, ge=1, le=10)


def _trim_to_h264(src_path: Path, dst_path: Path, start_s: float, duration_s: float) -> Path:
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with av.open(str(src_path)) as inp:
        vstream = inp.streams.video[0]
        fps = float(vstream.average_rate or 25.0)
        rate = max(1, int(round(fps)))
        out_w = max(2, vstream.width - (vstream.width % 2))
        out_h = max(2, vstream.height - (vstream.height % 2))
        end_s = start_s + duration_s

        with av.open(str(dst_path), mode="w") as out:
            ostream = out.add_stream("libx264", rate=rate)
            ostream.width = out_w
            ostream.height = out_h
            ostream.pix_fmt = "yuv420p"
            ostream.options = {"preset": "ultrafast", "crf": "23", "movflags": "+faststart"}

            for frame in inp.decode(video=0):
                t = float(frame.time) if frame.time is not None else 0.0
                if t < start_s:
                    continue
                if t > end_s:
                    break
                rgb = frame.to_ndarray(format="rgb24")[:out_h, :out_w]
                av_frame = av.VideoFrame.from_ndarray(rgb, format="rgb24")
                for pkt in ostream.encode(av_frame):
                    out.mux(pkt)
            for pkt in ostream.encode():
                out.mux(pkt)
    return dst_path


def create_app(
    videos_dir: Path = DEFAULT_VIDEOS_DIR,
    outputs_dir: Path = DEFAULT_OUTPUTS_DIR,
    db_path: Path = DEFAULT_DB_PATH,
    frontend_dist: Path = DEFAULT_FRONTEND_DIST,
    detector_factory: Callable[..., DetectorBackend] | None = None,
) -> FastAPI:
    videos_dir = Path(videos_dir)
    outputs_dir = Path(outputs_dir)
    db_path = Path(db_path)
    frontend_dist = Path(frontend_dist)
    videos_dir.mkdir(parents=True, exist_ok=True)
    outputs_dir.mkdir(parents=True, exist_ok=True)

    feedback_path = outputs_dir / "training_feedback.jsonl"

    cached_detector: dict[str, DetectorBackend] = {}

    def _get_detector() -> DetectorBackend:
        if "instance" not in cached_detector:
            if detector_factory is not None:
                cached_detector["instance"] = detector_factory()
            else:
                cached_detector["instance"] = RFDETRDetector()
        return cached_detector["instance"]

    def _load_doc(match_id: str) -> MatchTelemetryDocument:
        json_path = outputs_dir / f"{match_id}.json"
        if not json_path.exists():
            raise HTTPException(status_code=404, detail=f"Partida '{match_id}' não encontrada.")
        raw = json.loads(json_path.read_text(encoding="utf-8"))
        return MatchTelemetryDocument.model_validate(raw)

    def _load_metrics(match_id: str) -> dict[str, Any]:
        metrics_path = outputs_dir / f"{match_id}.metrics.json"
        if metrics_path.exists():
            return json.loads(metrics_path.read_text(encoding="utf-8"))
        return {}

    def _load_or_build_report(match_id: str, doc: MatchTelemetryDocument) -> str:
        report_path = outputs_dir / f"{match_id}_report.md"
        if report_path.exists():
            return report_path.read_text(encoding="utf-8")
        return generate_tactical_report(doc, use_llm=False)

    def _load_or_build_uf_report(match_id: str, doc: MatchTelemetryDocument) -> str:
        report_path = outputs_dir / f"{match_id}_report_user_friendly.md"
        if report_path.exists():
            return report_path.read_text(encoding="utf-8")
        return build_user_friendly_report(doc)

    def _media_urls(match_id: str, video_file: str) -> dict[str, str | None]:
        orig_path = videos_dir / video_file
        ann_path = outputs_dir / f"{match_id}_annotated.mp4"
        return {
            "original_video_url": f"/media/videos/{orig_path.name}" if orig_path.exists() else None,
            "annotated_video_url": f"/media/outputs/{ann_path.name}" if ann_path.exists() else None,
        }

    def _build_detail(match_id: str) -> dict[str, Any]:
        doc = _load_doc(match_id)
        metrics = _load_metrics(match_id)
        report = _load_or_build_report(match_id, doc)
        report_uf = _load_or_build_uf_report(match_id, doc)
        urls = _media_urls(match_id, doc.video.file)
        training = summarize_training_feedback(feedback_path, outputs_dir)
        return {
            "match_id": match_id,
            "telemetry": doc.model_dump(),
            "summary": summarize_telemetry(doc),
            "metrics": metrics,
            "report": report,
            "report_user_friendly": report_uf,
            **urls,
            "training": training,
        }

    app = FastAPI(title="GFZ Scout Studio API", version="0.2.0")

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "db": str(db_path)}

    @app.get("/api/matches")
    def api_list_matches() -> list[dict[str, Any]]:
        rows = list_matches(db_path)
        result: list[dict[str, Any]] = []
        for row in rows:
            mid = row["match_id"]
            if not (outputs_dir / f"{mid}.json").exists():
                continue
            metrics = _load_metrics(mid)
            urls = _media_urls(mid, row["video_file"])
            result.append({**row, "metrics": metrics, **urls})
        return result

    @app.get("/api/matches/{match_id}")
    def api_get_match(match_id: str) -> dict[str, Any]:
        return _build_detail(match_id)

    @app.get("/api/matches/{match_id}/json")
    def api_download_json(match_id: str) -> FileResponse:
        json_path = outputs_dir / f"{match_id}.json"
        if not json_path.exists():
            raise HTTPException(status_code=404, detail="JSON não encontrado.")
        return FileResponse(
            path=str(json_path),
            media_type="application/json",
            filename=f"{match_id}_tm-football-1.1.json",
        )

    @app.patch("/api/matches/{match_id}/events/{event_id}")
    def api_patch_event_qa(match_id: str, event_id: str, body: EventQAPatch) -> dict[str, Any]:
        doc = _load_doc(match_id)
        updated_event = None
        new_events = []
        for evt in doc.events:
            if evt.event_id == event_id:
                new_team = body.team if body.team is not None else evt.team
                new_qa = QAStatus(
                    reviewed=body.reviewed,
                    flag=None if body.player_jersey is not None else "identity_uncertain",
                )
                updated_event = evt.model_copy(
                    update={
                        "player_jersey": body.player_jersey,
                        "team": new_team,
                        "qa": new_qa,
                    }
                )
                new_events.append(updated_event)
            else:
                new_events.append(evt)

        if updated_event is None:
            raise HTTPException(status_code=404, detail=f"Evento '{event_id}' não encontrado.")

        updated_doc = doc.model_copy(update={"events": new_events})
        export_match_json(updated_doc, outputs_dir / f"{match_id}.json")
        update_event_qa(
            db_path=db_path,
            match_id=match_id,
            event_id=event_id,
            player_jersey=body.player_jersey,
            team=body.team,
            reviewed=body.reviewed,
        )
        record_feedback_entry(
            feedback_path,
            action="confirm_qa",
            match_id=match_id,
            event_id=updated_event.event_id,
            frame=updated_event.frame,
            video_time_s=updated_event.video_time_s,
            team=updated_event.team,
            player_jersey=updated_event.player_jersey,
            player_role=updated_event.player_role,
            sub_event=updated_event.sub_event,
            outcome=updated_event.outcome,
            x=updated_event.start.x,
            y=updated_event.start.y,
            db_path=db_path,
        )

        report = generate_tactical_report(updated_doc, use_llm=False)
        (outputs_dir / f"{match_id}_report.md").write_text(report, encoding="utf-8")
        report_uf = build_user_friendly_report(updated_doc)
        (outputs_dir / f"{match_id}_report_user_friendly.md").write_text(report_uf, encoding="utf-8")

        return {
            "event": updated_event.model_dump(),
            "summary": summarize_telemetry(updated_doc),
            "report": report,
            "report_user_friendly": report_uf,
            "training": summarize_training_feedback(feedback_path, outputs_dir),
        }

    @app.post("/api/matches/{match_id}/events")
    def api_add_manual_touch_event(
        match_id: str,
        body: ManualEventCreate,
    ) -> dict[str, Any]:
        doc = _load_doc(match_id)
        updated_doc, created = add_manual_touch_event(
            doc,
            video_time_s=body.video_time_s,
            team=body.team,
            player_jersey=body.player_jersey,
            player_role=body.player_role,
            x=body.x,
            y=body.y,
            sub_event="touch",
            outcome="complete",
        )
        json_path = export_match_json(updated_doc, outputs_dir / f"{match_id}.json")
        ingest_match_json(json_path, db_path)
        record_feedback_entry(
            feedback_path,
            action="add_touch",
            match_id=match_id,
            event_id=created.event_id,
            frame=created.frame,
            video_time_s=created.video_time_s,
            team=created.team,
            player_jersey=created.player_jersey,
            player_role=created.player_role,
            sub_event=created.sub_event,
            outcome=created.outcome,
            x=created.start.x,
            y=created.start.y,
            note=body.note,
            db_path=db_path,
        )
        report = generate_tactical_report(updated_doc, use_llm=False)
        (outputs_dir / f"{match_id}_report.md").write_text(report, encoding="utf-8")
        report_uf = build_user_friendly_report(updated_doc)
        (outputs_dir / f"{match_id}_report_user_friendly.md").write_text(report_uf, encoding="utf-8")
        training_summary = summarize_training_feedback(feedback_path, outputs_dir)
        return {
            "event": created.model_dump(),
            "telemetry": updated_doc.model_dump(),
            "summary": summarize_telemetry(updated_doc),
            "report": report,
            "report_user_friendly": report_uf,
            "training": training_summary,
        }

    @app.delete("/api/matches/{match_id}/events/{event_id}")
    def api_delete_touch_event(
        match_id: str,
        event_id: str,
    ) -> dict[str, Any]:
        doc = _load_doc(match_id)
        updated_doc, removed = delete_touch_event(doc, event_id)
        if removed is None:
            raise HTTPException(status_code=404, detail=f"Evento '{event_id}' não encontrado.")
        json_path = export_match_json(updated_doc, outputs_dir / f"{match_id}.json")
        ingest_match_json(json_path, db_path)
        record_feedback_entry(
            feedback_path,
            action="delete_false_positive",
            match_id=match_id,
            event_id=removed.event_id,
            frame=removed.frame,
            video_time_s=removed.video_time_s,
            team=removed.team,
            player_jersey=removed.player_jersey,
            player_role=removed.player_role,
            sub_event=removed.sub_event,
            outcome=removed.outcome,
            x=removed.start.x,
            y=removed.start.y,
            db_path=db_path,
        )
        report = generate_tactical_report(updated_doc, use_llm=False)
        (outputs_dir / f"{match_id}_report.md").write_text(report, encoding="utf-8")
        report_uf = build_user_friendly_report(updated_doc)
        (outputs_dir / f"{match_id}_report_user_friendly.md").write_text(report_uf, encoding="utf-8")
        training_summary = summarize_training_feedback(feedback_path, outputs_dir)
        return {
            "removed_event_id": event_id,
            "telemetry": updated_doc.model_dump(),
            "summary": summarize_telemetry(updated_doc),
            "report": report,
            "report_user_friendly": report_uf,
            "training": training_summary,
        }

    def _analyst_context(match_id: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        few_shot = build_few_shot_examples(outputs_dir, exclude_match_id=match_id)
        notes = [
            {
                "video_time_s": r.get("video_time_s"),
                "team": r.get("team"),
                "player_jersey": r.get("player_jersey"),
                "action": r.get("action"),
                "note": r.get("note"),
            }
            for r in list_training_feedback(db_path, match_id=match_id, limit=50)
            if r.get("note")
        ]
        return few_shot, notes

    @app.post("/api/matches/{match_id}/report")
    def api_regenerate_report(match_id: str, body: ReportRequest) -> dict[str, Any]:
        doc = _load_doc(match_id)
        few_shot, notes = _analyst_context(match_id)
        report = generate_tactical_report(
            doc,
            use_llm=body.use_llm,
            model=body.model,
            few_shot_examples=few_shot,
            analyst_notes=notes,
        )
        (outputs_dir / f"{match_id}_report.md").write_text(report, encoding="utf-8")
        return {"match_id": match_id, "report": report, "summary": summarize_telemetry(doc)}

    @app.post("/api/matches/{match_id}/report/user-friendly")
    def api_user_friendly_report(
        match_id: str,
        body: ReportRequest | None = None,
    ) -> dict[str, Any]:
        doc = _load_doc(match_id)
        use_llm = body.use_llm if body is not None else False
        model = body.model if body is not None else "auto"
        few_shot, notes = _analyst_context(match_id)
        report = generate_user_friendly_report(
            doc,
            use_llm=use_llm,
            model=model,
            few_shot_examples=few_shot,
            analyst_notes=notes,
        )
        (outputs_dir / f"{match_id}_report_user_friendly.md").write_text(report, encoding="utf-8")
        return {"match_id": match_id, "report": report, "summary": summarize_telemetry(doc)}

    @app.get("/api/stats/players")
    def api_stats_players() -> dict[str, Any]:
        return {"players": get_touches_by_player(db_path)}

    @app.get("/api/training/summary")
    def api_training_summary() -> dict[str, Any]:
        return {
            **summarize_training_feedback(feedback_path, outputs_dir),
            "recent_entries": list_training_feedback(db_path, limit=15),
        }

    @app.get("/api/training/export")
    def api_training_export() -> FileResponse:
        if not feedback_path.exists():
            feedback_path.write_text("", encoding="utf-8")
        return FileResponse(
            str(feedback_path),
            media_type="application/x-ndjson",
            filename="gfz_training_feedback.jsonl",
        )

    @app.post("/api/analyze/upload")
    async def api_analyze_upload(
        file: UploadFile = File(...),
        match_id: str = Form("uploaded_clip"),
        frame_stride: int = Form(2),
        min_touch_frames: int = Form(3),
    ) -> dict[str, Any]:
        mid = _slugify(match_id or Path(file.filename or "clip").stem)
        dest_video = videos_dir / f"{mid}.mp4"
        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail="Arquivo de vídeo vazio.")
        dest_video.write_bytes(data)

        cfg = PipelineConfig(
            video_path=dest_video,
            match_id=mid,
            output_json=outputs_dir / f"{mid}.json",
            db_path=db_path,
            output_report=outputs_dir / f"{mid}_report.md",
            output_annotated_video=outputs_dir / f"{mid}_annotated.mp4",
            frame_stride=max(1, min(6, int(frame_stride))),
            min_consecutive_frames=max(1, min(10, int(min_touch_frames))),
            use_llm=False,
        )
        run_pipeline(cfg, detector=_get_detector())
        return _build_detail(mid)

    @app.post("/api/analyze/demo")
    def api_reprocess_demo(body: DemoReprocessRequest) -> dict[str, Any]:
        mid = _slugify(body.match_id)
        src_video = videos_dir / f"{mid}.mp4"
        if not src_video.exists():
            fallback = videos_dir / "real_broadcast_sample.mp4"
            if not fallback.exists():
                raise HTTPException(status_code=404, detail="Clipe de demonstração não encontrado.")
            src_video = fallback
            mid = "real_broadcast_sample"
        cfg = PipelineConfig(
            video_path=src_video,
            match_id=mid,
            output_json=outputs_dir / f"{mid}.json",
            db_path=db_path,
            output_report=outputs_dir / f"{mid}_report.md",
            output_annotated_video=outputs_dir / f"{mid}_annotated.mp4",
            frame_stride=body.frame_stride,
            min_consecutive_frames=body.min_touch_frames,
            use_llm=False,
        )
        run_pipeline(cfg, detector=_get_detector())
        return _build_detail(mid)

    @app.post("/api/analyze/youtube")
    def api_analyze_youtube(body: YouTubeAnalyzeRequest) -> dict[str, Any]:
        mid = _slugify(body.match_id)
        raw_dl = videos_dir / f"{mid}_yt_raw.mp4"
        trimmed = videos_dir / f"{mid}.mp4"
        cmd = [
            sys.executable,
            "-m",
            "yt_dlp",
            "-f",
            "mp4[height<=720]/best[ext=mp4]/best",
            "-o",
            str(raw_dl),
            body.url,
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if proc.returncode != 0 or not raw_dl.exists():
                raise HTTPException(
                    status_code=400,
                    detail="Não foi possível baixar o vídeo do YouTube. Verifique o link ou tente enviar um .mp4 local.",
                )
            _trim_to_h264(raw_dl, trimmed, body.start_s, body.duration_s)
        except subprocess.TimeoutExpired as exc:
            raise HTTPException(status_code=504, detail="Tempo esgotado ao baixar vídeo do YouTube.") from exc

        cfg = PipelineConfig(
            video_path=trimmed,
            match_id=mid,
            output_json=outputs_dir / f"{mid}.json",
            db_path=db_path,
            output_report=outputs_dir / f"{mid}_report.md",
            output_annotated_video=outputs_dir / f"{mid}_annotated.mp4",
            frame_stride=body.frame_stride,
            min_consecutive_frames=body.min_touch_frames,
            use_llm=False,
        )
        run_pipeline(cfg, detector=_get_detector())
        return _build_detail(mid)

    app.mount("/media/videos", StaticFiles(directory=str(videos_dir)), name="media_videos")
    app.mount("/media/outputs", StaticFiles(directory=str(outputs_dir)), name="media_outputs")

    if frontend_dist.exists():
        assets_dir = frontend_dist / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/")
        def serve_index() -> FileResponse:
            return FileResponse(str(frontend_dist / "index.html"))

        @app.get("/{full_path:path}")
        def serve_spa(full_path: str) -> FileResponse:
            candidate = frontend_dist / full_path
            if candidate.is_file():
                return FileResponse(str(candidate))
            return FileResponse(str(frontend_dist / "index.html"))

    return app


app = create_app()
