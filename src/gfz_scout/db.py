from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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
"""


def _connect(db_path: str | Path) -> sqlite3.Connection:
    target = Path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_SQL)
    return conn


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
