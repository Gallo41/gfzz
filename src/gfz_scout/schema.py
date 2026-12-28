from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "tm-football-1.1"
PlayerRole = Literal["goalkeeper", "outfield"]
QAFlag = Literal["identity_uncertain"]


class VideoMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file: str = Field(..., min_length=1)
    fps: float = Field(..., gt=0.0)


class CoordinateSystem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = "normalized_image"
    origin: str = "top_left"
    x_range: tuple[float, float] = (0.0, 1.0)
    y_range: tuple[float, float] = (0.0, 1.0)


class Point2D(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x: float = Field(..., ge=0.0, le=1.0)
    y: float = Field(..., ge=0.0, le=1.0)


class QAStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reviewed: bool = False
    flag: QAFlag | None = None


class FootballEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(..., min_length=1)
    frame: int = Field(..., ge=0)
    video_time_s: float = Field(..., ge=0.0)
    team: str = Field(..., min_length=1)
    player_jersey: int | None = Field(default=None, ge=1, le=99)
    player_role: PlayerRole
    event_group: str = Field(..., min_length=1)
    sub_event: str = Field(..., min_length=1)
    outcome: str = Field(..., min_length=1)
    start: Point2D
    related_event_ids: list[str] = Field(default_factory=list)
    qa: QAStatus = Field(default_factory=QAStatus)


class MatchTelemetryDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["tm-football-1.1"] = SCHEMA_VERSION
    match_id: str = Field(..., min_length=1)
    video: VideoMeta
    coordinate_system: CoordinateSystem = Field(default_factory=CoordinateSystem)
    events: list[FootballEvent] = Field(default_factory=list)
