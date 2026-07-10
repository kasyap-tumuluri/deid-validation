"""Shared Stage 2 machinery: gold records, within-document de-dup, chunking, integrity guard.

Harness-level only. Nothing here reimplements or wraps pipeline logic — the detectors and
the scorer are imported unchanged from `pipeline_shim`. Every rule below is a transcription
of docs/SCHEMA_MAPPING_STAGE2.md; none of it is corpus-specific (adapters do format
parsing, this module does the rubric).
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)   # pipeline_shim
sys.path.insert(0, HERE)   # mapping_stage2

import pipeline_shim  # noqa: F401,E402  (puts vendor/pipeline/src on sys.path)

from loader import Identifier, Transcript  # noqa: E402  (frozen types)
from mapping_stage2 import CHUNK_BUDGET_CHARS, TAXONOMY_ORDER  # noqa: E402


@dataclass(frozen=True)
class Gold:
    """One de-duped indirect gold value within one document."""
    value: str
    type: str                  # representative reporting type (entity_type or taxonomy)
    source_classes: frozenset  # every source class this value carried in THIS document
    scoped: bool               # in the detector's declared target scope
    flagged: bool = False      # DialogPII PERSON_SOCIAL_RELATION (dual-reported)


@dataclass(frozen=True)
class Doc:
    """One document: assembled text, its indirect gold, and its precision-protected spans."""
    id: str
    text: str
    golds: tuple      # tuple[Gold, ...] — indirect gold candidates (all variants)
    protected: tuple  # tuple[str, ...] — annotated but NOT indirect gold; loaded as
                      # category="direct" so a detector overlap is not scored as an FP
    corpus: str


# ------------------------------------------------------------------ de-dup (§d)
def dedup_golds(entries, type_order=None) -> tuple:
    """Collapse identical span VALUES within one document into one Gold.

    `entries` is an iterable of (value, type, source_class, scoped, flagged). A value that
    appeared under several source classes becomes ONE gold carrying the class set — the
    frozen scorer's atomic unit is a string occurrence, hit if caught anywhere. De-dup is
    never applied across documents.

    The representative type is the first in `type_order` (deterministic).

    `scoped` is ANY: a value one annotator called DEM is in the detector's scope even if
    another called it PERSON. `flagged` is ALL: a value counts as borderline only if EVERY
    class it carried was borderline — otherwise a value annotated both PROFESSION and
    PERSON_SOCIAL_RELATION would vanish from the headline, which excludes flagged gold.
    (Same "pure-class" rule Layer 1 used for STATE: `source_classes <= STATE_CLASSES`.)
    """
    order = type_order or TAXONOMY_ORDER
    by_value = {}
    for value, gtype, source_class, scoped, flagged in entries:
        slot = by_value.setdefault(
            value, {"types": set(), "classes": set(), "scoped": False, "flagged": True}
        )
        slot["types"].add(gtype)
        slot["classes"].add(source_class)
        slot["scoped"] = slot["scoped"] or scoped
        slot["flagged"] = slot["flagged"] and flagged

    golds = []
    for value, slot in by_value.items():
        known = [t for t in slot["types"] if t in order]
        rep = min(known, key=order.index) if known else sorted(slot["types"])[0]
        golds.append(Gold(value, rep, frozenset(slot["classes"]), slot["scoped"], slot["flagged"]))
    return tuple(golds)


# ------------------------------------------------------------------ chunking (§c)
def chunks(text: str, budget: int = CHUNK_BUDGET_CHARS) -> list:
    """Split `text` into contiguous [(start_offset, chunk_text), ...] of <= budget chars.

    Splits on the nearest paragraph/turn boundary at or before the budget, never
    mid-sentence. One fixed rule for every document in every corpus; no per-document
    improvisation. Predicted spans are merged back to document offsets by adding `start`.
    """
    if len(text) <= budget:
        return [(0, text)]

    out, pos = [], 0
    while pos < len(text):
        if len(text) - pos <= budget:
            out.append((pos, text[pos:]))
            break
        window = text[pos:pos + budget]
        # Prefer a paragraph break, then a turn/line break, then a sentence, then a space.
        for sep in ("\n\n", "\n", ". ", " "):
            cut = window.rfind(sep)
            if cut > 0:
                cut += len(sep)
                break
        else:
            cut = budget  # pathological: no boundary at all, hard-split at the budget
        out.append((pos, text[pos:pos + cut]))
        pos += cut
    return out


# ------------------------------------------------------------------ integrity guard (§f)
class IntegrityError(AssertionError):
    """A gold value did not reconstruct from the assembled document. Adapter bug — abort."""


def assert_gold_substrings(docs) -> int:
    """Every gold value must be an exact substring of its assembled document.

    Offsets are provided by all three corpora and must reconstruct exactly, so unlike
    Layer 1 a non-substring gold is NOT tolerated or dropped: it is an adapter bug, and a
    label/offset artifact must never masquerade as a detector miss. Fails loudly.
    """
    checked = 0
    for d in docs:
        for g in d.golds:
            if not g.value or g.value not in d.text:
                raise IntegrityError(
                    f"[{d.corpus}] doc {d.id}: gold value (len={len(g.value)}, "
                    f"type={g.type}, classes={sorted(g.source_classes)}) is not a substring "
                    f"of the assembled document — adapter bug, aborting before scoring."
                )
            checked += 1
    return checked


def assert_chunk_budget(docs, budget: int = CHUNK_BUDGET_CHARS) -> None:
    """No chunk may exceed the char budget that keeps prompt+text inside num_ctx=4096."""
    for d in docs:
        for start, chunk in chunks(d.text, budget):
            if len(chunk) > budget:
                raise IntegrityError(
                    f"[{d.corpus}] doc {d.id}: chunk at {start} is {len(chunk)} chars "
                    f"(> {budget}) — would risk silent truncation at num_ctx=4096."
                )


# ------------------------------------------------------------------ scorer adaptation
def to_transcripts(docs, keep) -> list:
    """Build frozen Transcript records for one reporting variant.

    `keep(gold) -> bool` selects which golds are indirect gold in this variant. Every gold
    NOT selected, plus every `protected` value, is loaded as category="direct": the frozen
    scorer counts a prediction overlapping *any* gold of *any* category as neither TP nor
    FP, so annotated-but-out-of-variant spans do not inflate the false-positive count.
    NO_MASK spans are never loaded, so overlapping them DOES count as an FP (strict floor).
    """
    out = []
    for d in docs:
        indirect = [Identifier(g.value, g.type, "indirect") for g in d.golds if keep(g)]
        protected = [Identifier(g.value, g.type, "direct") for g in d.golds if not keep(g)]
        protected += [Identifier(v, "DIRECT", "direct") for v in d.protected]
        out.append(Transcript(d.id, d.text, tuple(indirect + protected)))
    return out
