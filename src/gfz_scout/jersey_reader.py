from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Callable, Protocol

import numpy as np

from gfz_scout.schema import QAStatus


@dataclass(frozen=True)
class JerseyReadResult:
    raw_text: str | None
    number: int | None
    confidence: float


class JerseyOCRBackend(Protocol):
    """Modular OCR hook invoked on the upper torso crop of a detected player."""

    def read_number(self, torso_crop: np.ndarray) -> JerseyReadResult: ...


class UnconfiguredOCRBackend:
    """Default offline backend that explicitly declines to guess jersey numbers."""

    def read_number(self, torso_crop: np.ndarray) -> JerseyReadResult:
        return JerseyReadResult(raw_text=None, number=None, confidence=0.0)


class CallableOCRBackend:
    """Adapter wrapping a plain Python callable as a JerseyOCRBackend."""

    def __init__(self, fn: Callable[[np.ndarray], JerseyReadResult]) -> None:
        self._fn = fn

    def read_number(self, torso_crop: np.ndarray) -> JerseyReadResult:
        return self._fn(torso_crop)


class NullSafeJerseyResolver:
    """Fail-closed jersey resolver with per-track caching and conflict detection.

    Whenever confidence is below `min_confidence`, the number is illegible/out of
    [1, 99], or high-confidence readings conflict, this class returns
    `(None, QAStatus(reviewed=False, flag='identity_uncertain'))`.
    """

    def __init__(
        self,
        backend: JerseyOCRBackend | None = None,
        min_confidence: float = 0.75,
        confirm_reads: int = 1,
    ) -> None:
        self.backend: JerseyOCRBackend = backend or UnconfiguredOCRBackend()
        self.min_confidence = min_confidence
        self.confirm_reads = max(1, confirm_reads)
        self._votes: dict[int, Counter[int]] = {}
        self._resolved: dict[int, tuple[int | None, QAStatus]] = {}

    @staticmethod
    def _uncertain() -> tuple[int | None, QAStatus]:
        return None, QAStatus(reviewed=False, flag="identity_uncertain")

    def resolve_player_identity(
        self,
        tracker_id: int,
        torso_crop: np.ndarray | None,
    ) -> tuple[int | None, QAStatus]:
        if tracker_id in self._resolved:
            return self._resolved[tracker_id]

        if torso_crop is None or torso_crop.size == 0:
            return self._uncertain()

        result = self.backend.read_number(torso_crop)
        if (
            result.number is None
            or not (1 <= result.number <= 99)
            or result.confidence < self.min_confidence
        ):
            return self._uncertain()

        votes = self._votes.setdefault(tracker_id, Counter())
        votes[result.number] += 1

        if len(votes) > 1:
            # Conflicting high-confidence readings -> never guess.
            self._resolved[tracker_id] = self._uncertain()
            return self._resolved[tracker_id]

        if votes[result.number] >= self.confirm_reads:
            self._resolved[tracker_id] = (
                result.number,
                QAStatus(reviewed=False, flag=None),
            )
            return self._resolved[tracker_id]

        # Not enough confirming reads yet -> keep uncertain until confirmed.
        return self._uncertain()
