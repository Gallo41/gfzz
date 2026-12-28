import numpy as np

from gfz_scout.jersey_reader import (
    CallableOCRBackend,
    JerseyReadResult,
    NullSafeJerseyResolver,
    UnconfiguredOCRBackend,
)


def _dummy_crop() -> np.ndarray:
    return np.zeros((64, 48, 3), dtype=np.uint8)


def test_unconfigured_ocr_never_guesses_jersey():
    resolver = NullSafeJerseyResolver(backend=UnconfiguredOCRBackend(), min_confidence=0.75)
    jersey, qa = resolver.resolve_player_identity(tracker_id=7, torso_crop=_dummy_crop())
    assert jersey is None
    assert qa.reviewed is False
    assert qa.flag == "identity_uncertain"


def test_low_confidence_or_illegible_ocr_returns_null_and_flag():
    def low_conf(_crop: np.ndarray) -> JerseyReadResult:
        return JerseyReadResult(raw_text="10", number=10, confidence=0.42)

    resolver = NullSafeJerseyResolver(backend=CallableOCRBackend(low_conf), min_confidence=0.75)
    jersey, qa = resolver.resolve_player_identity(tracker_id=3, torso_crop=_dummy_crop())
    assert jersey is None
    assert qa.flag == "identity_uncertain"

    def illegible(_crop: np.ndarray) -> JerseyReadResult:
        return JerseyReadResult(raw_text="??", number=None, confidence=0.99)

    resolver2 = NullSafeJerseyResolver(backend=CallableOCRBackend(illegible), min_confidence=0.75)
    jersey2, qa2 = resolver2.resolve_player_identity(tracker_id=4, torso_crop=_dummy_crop())
    assert jersey2 is None
    assert qa2.flag == "identity_uncertain"


def test_high_confidence_ocr_caches_identity_per_tracker_id():
    calls = 0

    def good_reader(_crop: np.ndarray) -> JerseyReadResult:
        nonlocal calls
        calls += 1
        return JerseyReadResult(raw_text="10", number=10, confidence=0.91)

    resolver = NullSafeJerseyResolver(backend=CallableOCRBackend(good_reader), min_confidence=0.75)
    j1, qa1 = resolver.resolve_player_identity(tracker_id=9, torso_crop=_dummy_crop())
    j2, qa2 = resolver.resolve_player_identity(tracker_id=9, torso_crop=_dummy_crop())

    assert (j1, qa1.flag) == (10, None)
    assert (j2, qa2.flag) == (10, None)
    assert calls == 1


def test_conflicting_high_confidence_readings_mark_uncertain():
    seq = iter(
        [
            JerseyReadResult(raw_text="10", number=10, confidence=0.90),
            JerseyReadResult(raw_text="18", number=18, confidence=0.90),
        ]
    )
    resolver = NullSafeJerseyResolver(
        backend=CallableOCRBackend(lambda _crop: next(seq)),
        min_confidence=0.75,
        confirm_reads=2,
    )
    resolver.resolve_player_identity(tracker_id=11, torso_crop=_dummy_crop())
    jersey, qa = resolver.resolve_player_identity(tracker_id=11, torso_crop=_dummy_crop())
    assert jersey is None
    assert qa.flag == "identity_uncertain"
