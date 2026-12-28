from __future__ import annotations

from pathlib import Path

from gfz_scout.schema import MatchTelemetryDocument


def export_match_json(doc: MatchTelemetryDocument, output_path: str | Path) -> Path:
    """Serialize a validated tm-football-1.1 telemetry document to disk."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(doc.model_dump_json(indent=2), encoding="utf-8")
    return target
