"""Smoke test: the frozen DIRECT detector and scorer import and run via the shim.

This does not measure recall — it only proves the import shim wires the
unchanged pipeline in from the pinned submodule. Corpus-level scoring is the
job of the Layer 1 runner, written after Checkpoint 1.
"""
import os

import pipeline_shim
from pipeline_shim import Span, detect, occurrences, overlaps, score, score_overall


def test_symbols_come_from_the_pinned_submodule():
    """Every imported symbol must resolve to vendor/pipeline, not a stray copy."""
    import detectors
    import scoring

    for mod in (detectors, scoring):
        assert os.path.abspath(mod.__file__).startswith(
            os.path.abspath(pipeline_shim.PIPELINE_ROOT)
        ), f"{mod.__name__} imported from outside the frozen submodule: {mod.__file__}"


def test_direct_detector_runs_unchanged():
    """The frozen `detect` returns Span objects on a trivial synthetic input."""
    text = "Call Maria Gonzalez at 555-0100 or maria@example.com."
    spans = detect(text)

    assert isinstance(spans, list)
    assert spans, "expected the direct detector to flag at least one span"
    assert all(isinstance(s, Span) for s in spans)
    # Spans must be valid substrings of the input (frozen boundary convention).
    for s in spans:
        assert text[s.start:s.end] == s.text


def test_scorer_symbols_are_callable():
    """The overlap helpers and scorers import and are usable."""
    assert callable(score)
    assert callable(score_overall)
    assert overlaps((0, 5), (3, 8)) is True
    assert overlaps((0, 5), (5, 8)) is False
    assert occurrences("ab ab", "ab") == [(0, 2), (3, 5)]
