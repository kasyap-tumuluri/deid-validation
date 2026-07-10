"""Import shim for the frozen feasibility-v1 pipeline.

This is the ONLY adaptation layer between the deid-validation repo and the
frozen pipeline. It puts the pinned submodule's ``src/`` directory on
``sys.path`` so the unchanged detectors and scorer import flat — exactly the
way the frozen stage runners import them (``from detectors import detect``).

Integrity rules (see CLAUDE.md):
  * No pipeline code is imported by copy. Everything comes from
    ``vendor/pipeline`` (git submodule pinned to tag ``feasibility-v1``,
    commit cdc714aa46dd18fbbb0ede78f310e6e05b8da7e7).
  * This file lives in the validation repo only. NOTHING here edits, wraps,
    or re-implements pipeline logic — it just fixes up the import path and
    re-exports the frozen symbols unchanged.
  * If making an import work ever seems to require a change inside
    ``vendor/pipeline``, STOP: that would void the "unchanged pipeline" claim.
"""
from __future__ import annotations

import os
import sys

# Absolute path to the frozen pipeline's source, inside the pinned submodule.
PIPELINE_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor", "pipeline")
PIPELINE_SRC = os.path.join(PIPELINE_ROOT, "src")

if not os.path.isdir(PIPELINE_SRC):
    raise RuntimeError(
        f"Frozen pipeline source not found at {PIPELINE_SRC!r}. "
        "Run: git submodule update --init --recursive"
    )

# Prepend so the frozen flat modules (detectors, scoring, ...) resolve first.
if PIPELINE_SRC not in sys.path:
    sys.path.insert(0, PIPELINE_SRC)

# Re-export the frozen symbols the validation harness is allowed to use.
# Layer 1 uses the DIRECT detector (`detect`) and the overlap-based scorer only.
# Layer 2 (Stage 2) adds the INDIRECT path, imported equally unchanged:
#   * `detect_indirect` — the frozen regex/spaCy rules
#   * `detect_llm`      — the frozen llama3.1:8b prompt, temp 0, num_ctx 4096, via
#                         localhost Ollama. No text leaves the machine.
from detectors import Span, detect  # noqa: E402  (frozen; import after path insert)
from indirect_detectors import detect_indirect  # noqa: E402  (frozen)
from llm_detector import detect_llm  # noqa: E402  (frozen)
from scoring import (  # noqa: E402
    FalsePositive,
    Miss,
    Result,
    occurrences,
    overlaps,
    score,
    score_overall,
)

__all__ = [
    "PIPELINE_ROOT",
    "PIPELINE_SRC",
    "Span",
    "detect",
    "detect_indirect",
    "detect_llm",
    "score",
    "score_overall",
    "occurrences",
    "overlaps",
    "Result",
    "Miss",
    "FalsePositive",
]
