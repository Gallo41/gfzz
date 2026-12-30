from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from gfz_scout.db import insert_training_feedback
from gfz_scout.schema import (
    FootballEvent,
    MatchTelemetryDocument,
    PlayerRole,
    Point2D,
    QAStatus,
)
from gfz_scout.touch_detector import relink_events

FeedbackAction = Literal["add_touch", "delete_false_positive", "confirm_qa"]


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def add_manual_touch_event(
    doc: MatchTelemetryDocument,
    *,
    video_time_s: float,
    team: str,
    player_jersey: int | None = None,
    player_role: PlayerRole = "outfield",
    x: float = 0.5,
    y: float = 0.5,
    sub_event: str = "touch",
    outcome: str = "complete",
) -> tuple[MatchTelemetryDocument, FootballEvent]:
    """Insert a human-annotated touch event chronologically and relink team passes."""
    t_sec = round(max(0.0, float(video_time_s)), 3)
    frame = max(0, int(round(t_sec * doc.video.fps)))
    existing_ids = {e.event_id for e in doc.events}
    seq = 1
    while f"{doc.match_id}_manual_{frame:04d}_{seq:02d}" in existing_ids:
        seq += 1
    event_id = f"{doc.match_id}_manual_{frame:04d}_{seq:02d}"

    qa = QAStatus(
        reviewed=True,
        flag=None if player_jersey is not None else "identity_uncertain",
    )
    raw_event = FootballEvent(
        event_id=event_id,
        frame=frame,
        video_time_s=t_sec,
        team=team,
        player_jersey=player_jersey,
        player_role=player_role,
        event_group="possession",
        sub_event=sub_event,
        outcome=outcome,
        start=Point2D(x=round(_clamp01(x), 4), y=round(_clamp01(y), 4)),
        related_event_ids=[],
        qa=qa,
    )
    relinked = relink_events([*doc.events, raw_event])
    created = next(e for e in relinked if e.event_id == event_id)
    return doc.model_copy(update={"events": relinked}), created


def delete_touch_event(
    doc: MatchTelemetryDocument,
    event_id: str,
) -> tuple[MatchTelemetryDocument, FootballEvent | None]:
    """Delete a false-positive event and relink remaining chronological passes."""
    removed: FootballEvent | None = None
    remaining: list[FootballEvent] = []
    for evt in doc.events:
        if evt.event_id == event_id and removed is None:
            removed = evt
        else:
            remaining.append(evt)
    if removed is None:
        return doc, None
    relinked = relink_events(remaining)
    return doc.model_copy(update={"events": relinked}), removed


def record_feedback_entry(
    feedback_path: str | Path,
    *,
    action: FeedbackAction,
    match_id: str,
    event_id: str,
    frame: int,
    video_time_s: float,
    team: str,
    player_jersey: int | None,
    player_role: str,
    sub_event: str,
    outcome: str,
    x: float,
    y: float,
    note: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Append a human ground-truth correction to JSONL and optionally into SQLite `training_feedback`."""
    target = Path(feedback_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    entry: dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "match_id": match_id,
        "event_id": event_id,
        "frame": int(frame),
        "video_time_s": round(float(video_time_s), 3),
        "team": team,
        "player_jersey": player_jersey,
        "player_role": player_role,
        "sub_event": sub_event,
        "outcome": outcome,
        "x": round(float(x), 4),
        "y": round(float(y), 4),
        "note": (note.strip() if note and note.strip() else None),
    }
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if db_path is not None:
        entry["feedback_id"] = insert_training_feedback(db_path, entry)
    return entry


def load_feedback_entries(feedback_path: str | Path) -> list[dict[str, Any]]:
    target = Path(feedback_path)
    if not target.exists():
        return []
    entries: list[dict[str, Any]] = []
    for line in target.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw:
            continue
        try:
            entries.append(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return entries


def build_few_shot_examples(
    outputs_dir: str | Path,
    exclude_match_id: str | None = None,
    max_examples: int = 3,
) -> list[dict[str, Any]]:
    """Collect human-reviewed matches as verified few-shot examples for the tactical LLM."""
    out_path = Path(outputs_dir)
    if not out_path.exists():
        return []

    candidates: list[tuple[int, float, dict[str, Any]]] = []
    for json_file in sorted(out_path.glob("*.json")):
        if json_file.name.endswith(".metrics.json"):
            continue
        try:
            raw = json.loads(json_file.read_text(encoding="utf-8"))
            doc = MatchTelemetryDocument.model_validate(raw)
        except Exception:
            continue
        if exclude_match_id and doc.match_id == exclude_match_id:
            continue
        reviewed_count = sum(1 for e in doc.events if e.qa.reviewed)
        if reviewed_count == 0 or not doc.events:
            continue
        report_file = out_path / f"{doc.match_id}_report.md"
        report_excerpt = ""
        if report_file.exists():
            report_excerpt = report_file.read_text(encoding="utf-8").strip()[:1200]
        compact_events = [
            {
                "video_time_s": e.video_time_s,
                "team": e.team,
                "player_jersey": e.player_jersey,
                "player_role": e.player_role,
                "sub_event": e.sub_event,
                "outcome": e.outcome,
                "reviewed": e.qa.reviewed,
            }
            for e in doc.events[:12]
        ]
        candidates.append(
            (
                reviewed_count,
                json_file.stat().st_mtime,
                {
                    "match_id": doc.match_id,
                    "reviewed_events": reviewed_count,
                    "total_events": len(doc.events),
                    "events": compact_events,
                    "approved_report": report_excerpt,
                },
            )
        )

    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [item[2] for item in candidates[: max(1, max_examples)]]


def summarize_training_feedback(
    feedback_path: str | Path,
    outputs_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Summarize accumulated human teaching signals and suggest CV sensitivity calibration."""
    entries = load_feedback_entries(feedback_path)
    added = sum(1 for e in entries if e.get("action") == "add_touch")
    deleted = sum(1 for e in entries if e.get("action") == "delete_false_positive")
    confirmed = sum(1 for e in entries if e.get("action") == "confirm_qa")

    # Adaptive calibration hint based on missed touches vs false positives
    if added > deleted:
        recommended_min_frames = 2
    elif deleted > added + 1:
        recommended_min_frames = 4
    else:
        recommended_min_frames = 3

    verified_matches = 0
    if outputs_dir is not None:
        verified_matches = len(build_few_shot_examples(outputs_dir, max_examples=100))

    return {
        "total_entries": len(entries),
        "added_touches": added,
        "deleted_false_positives": deleted,
        "confirmed_identities": confirmed,
        "verified_matches_count": verified_matches,
        "recommended_min_touch_frames": recommended_min_frames,
        "recent_notes": [
            {"match_id": e.get("match_id"), "video_time_s": e.get("video_time_s"), "note": e.get("note")}
            for e in reversed(entries)
            if e.get("note")
        ][:5],
    }
