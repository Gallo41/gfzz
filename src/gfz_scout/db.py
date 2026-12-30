from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from gfz_scout.schema import MatchTelemetryDocument

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL,
    video_file TEXT NOT NULL,
    video_fps REAL NOT NULL,
    coordinate_system_json TEXT NOT NULL,
    ingested_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    event_id TEXT NOT NULL,
    match_id TEXT NOT NULL,
    frame INTEGER NOT NULL,
    video_time_s REAL NOT NULL,
    team TEXT NOT NULL,
    player_jersey INTEGER,
    player_role TEXT NOT NULL,
    event_group TEXT NOT NULL,
    sub_event TEXT NOT NULL,
    outcome TEXT NOT NULL,
    start_x REAL NOT NULL,
    start_y REAL NOT NULL,
    related_event_ids_json TEXT NOT NULL,
    qa_reviewed INTEGER NOT NULL,
    qa_flag TEXT,
    PRIMARY KEY (match_id, event_id),
    FOREIGN KEY (match_id) REFERENCES matches(match_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS training_feedback (
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp_utc TEXT NOT NULL,
    action TEXT NOT NULL,
    match_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    frame INTEGER NOT NULL,
    video_time_s REAL NOT NULL,
    team TEXT NOT NULL,
    player_jersey INTEGER,
    player_role TEXT NOT NULL,
    sub_event TEXT NOT NULL,
    outcome TEXT NOT NULL,
    start_x REAL NOT NULL,
    start_y REAL NOT NULL,
    note TEXT
);
"""


@contextmanager
def _connect(db_path: str | Path) -> Iterator[sqlite3.Connection]:
    target = Path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_SQL)
        yield conn
    finally:
        conn.close()


def ingest_match_json(json_path: str | Path, db_path: str | Path = "palmeiras_scout.db") -> int:
    """Ingest a tm-football-1.1 JSON file idempotently into SQLite.

    Re-ingesting the same `match_id` updates its metadata and replaces its events
    so duplicate rows are never created across retries.
    """
    raw = json.loads(Path(json_path).read_text(encoding="utf-8"))
    doc = MatchTelemetryDocument.model_validate(raw)
    now_iso = datetime.now(timezone.utc).isoformat()

    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO matches (match_id, schema_version, video_file, video_fps, coordinate_system_json, ingested_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(match_id) DO UPDATE SET
                schema_version = excluded.schema_version,
                video_file = excluded.video_file,
                video_fps = excluded.video_fps,
                coordinate_system_json = excluded.coordinate_system_json,
                ingested_at = excluded.ingested_at
            """,
            (
                doc.match_id,
                doc.schema_version,
                doc.video.file,
                doc.video.fps,
                doc.coordinate_system.model_dump_json(),
                now_iso,
            ),
        )
        conn.execute("DELETE FROM events WHERE match_id = ?", (doc.match_id,))
        conn.executemany(
            """
            INSERT INTO events (
                event_id, match_id, frame, video_time_s, team, player_jersey,
                player_role, event_group, sub_event, outcome, start_x, start_y,
                related_event_ids_json, qa_reviewed, qa_flag
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    evt.event_id,
                    doc.match_id,
                    evt.frame,
                    evt.video_time_s,
                    evt.team,
                    evt.player_jersey,
                    evt.player_role,
                    evt.event_group,
                    evt.sub_event,
                    evt.outcome,
                    evt.start.x,
                    evt.start.y,
                    json.dumps(evt.related_event_ids),
                    1 if evt.qa.reviewed else 0,
                    evt.qa.flag,
                )
                for evt in doc.events
            ],
        )
        conn.commit()
    return len(doc.events)


def get_touches_by_player(db_path: str | Path = "palmeiras_scout.db") -> list[dict[str, Any]]:
    """Aggregate total events (touches/possessions) by team and jersey number."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT team, player_jersey, COUNT(*) AS total_touches
            FROM events
            GROUP BY team, player_jersey
            ORDER BY team ASC, total_touches DESC, player_jersey ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_uncertain_events(db_path: str | Path = "palmeiras_scout.db") -> list[dict[str, Any]]:
    """Return events flagged for human review (`identity_uncertain` or null jersey)."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT match_id, event_id, frame, video_time_s, team, player_jersey, player_role, sub_event, qa_flag
            FROM events
            WHERE qa_flag IS NOT NULL OR player_jersey IS NULL
            ORDER BY match_id ASC, video_time_s ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def list_matches(db_path: str | Path = "palmeiras_scout.db") -> list[dict[str, Any]]:
    """Return summary metadata for all ingested matches ordered newest first."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                m.match_id,
                m.schema_version,
                m.video_file,
                m.video_fps,
                m.ingested_at,
                COUNT(e.event_id) AS events_count,
                SUM(CASE WHEN e.qa_flag = 'identity_uncertain' OR e.player_jersey IS NULL THEN 1 ELSE 0 END) AS uncertain_count
            FROM matches m
            LEFT JOIN events e ON e.match_id = m.match_id
            GROUP BY m.match_id
            ORDER BY m.ingested_at DESC
            """
        ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        item["events_count"] = int(item["events_count"] or 0)
        item["uncertain_count"] = int(item["uncertain_count"] or 0)
        out.append(item)
    return out


def update_event_qa(
    db_path: str | Path,
    match_id: str,
    event_id: str,
    player_jersey: int | None,
    team: str | None = None,
    reviewed: bool = True,
) -> dict[str, Any] | None:
    """Persist a human QA review decision for a single event in SQLite."""
    qa_flag = None if player_jersey is not None else "identity_uncertain"
    with _connect(db_path) as conn:
        existing = conn.execute(
            "SELECT * FROM events WHERE match_id = ? AND event_id = ?",
            (match_id, event_id),
        ).fetchone()
        if existing is None:
            return None
        new_team = team if team is not None else existing["team"]
        conn.execute(
            """
            UPDATE events
            SET player_jersey = ?,
                team = ?,
                qa_reviewed = ?,
                qa_flag = ?
            WHERE match_id = ? AND event_id = ?
            """,
            (player_jersey, new_team, 1 if reviewed else 0, qa_flag, match_id, event_id),
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM events WHERE match_id = ? AND event_id = ?",
            (match_id, event_id),
        ).fetchone()
    return dict(updated) if updated is not None else None


def insert_training_feedback(
    db_path: str | Path,
    entry: dict[str, Any],
) -> int:
    """Persist a human training feedback record into the SQLite `training_feedback` table."""
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO training_feedback (
                timestamp_utc, action, match_id, event_id, frame, video_time_s,
                team, player_jersey, player_role, sub_event, outcome,
                start_x, start_y, note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(entry["timestamp_utc"]),
                str(entry["action"]),
                str(entry["match_id"]),
                str(entry["event_id"]),
                int(entry["frame"]),
                float(entry["video_time_s"]),
                str(entry["team"]),
                entry.get("player_jersey"),
                str(entry["player_role"]),
                str(entry["sub_event"]),
                str(entry["outcome"]),
                float(entry["x"]),
                float(entry["y"]),
                entry.get("note"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid or 0)


def list_training_feedback(
    db_path: str | Path = "palmeiras_scout.db",
    match_id: str | None = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    """List human training feedback records stored in SQLite (newest first)."""
    safe_limit = max(1, int(limit))
    with _connect(db_path) as conn:
        if match_id:
            rows = conn.execute(
                """
                SELECT * FROM training_feedback
                WHERE match_id = ?
                ORDER BY feedback_id DESC
                LIMIT ?
                """,
                (match_id, safe_limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM training_feedback
                ORDER BY feedback_id DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
    return [dict(r) for r in rows]
