"""Adapter: DialogPII (EN) -> frozen Transcript records.

Two variants, scored as two SEPARATE runs (never merged): "original" (written dialogs)
and "asr" (speech-recognition transcripts of the same scenarios).

DialogPII offsets are TURN-LOCAL, so each turn's spans are shifted by that turn's start
position inside the assembled document. The assembly rule is fixed here and applied
identically to every chat in both variants — no per-document improvisation.

Format parsing only. Every gold/protected decision is read from `mapping_stage2`.

Source: DialogPII, CC-BY-4.0, DOI 10.5281/zenodo.20863452.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from mapping_stage2 import DIALOGPII_FLAGGED_CLASSES, DIALOGPII_MAP  # noqa: E402
from stage2_core import Doc, dedup_golds  # noqa: E402

VARIANT_DIRS = {
    "original": os.path.join(ROOT, "data", "dialogpii", "DialogPII", "dialogs", "EN"),
    "asr": os.path.join(ROOT, "data", "dialogpii", "DialogPII", "transcripts", "EN"),
}

# Fixed assembly: one turn per line, speaker-prefixed. Chosen before any score existed;
# it is the interview-transcript shape the frozen detector's prompt describes.
TURN_TEMPLATE = "{speaker}: {text}"
TURN_SEP = "\n"


class OffsetError(ValueError):
    """A turn-local annotation offset did not reconstruct its own span text."""


def _assemble(turns) -> tuple:
    """Return (document_text, [turn_text_start_offset, ...]).

    Each turn's text begins at its recorded offset inside the assembled document, so a
    turn-local span at [start, end) maps to [shift + start, shift + end).
    """
    lines, shifts, pos = [], [], 0
    for t in turns:
        prefix = TURN_TEMPLATE.format(speaker=t["speaker"], text="")
        line = prefix + t["text"]
        shifts.append(pos + len(prefix))
        lines.append(line)
        pos += len(line) + len(TURN_SEP)
    return TURN_SEP.join(lines), shifts


def load_dialogpii(variant: str) -> tuple:
    """Load one DialogPII variant into (docs, stats). `variant` in {"original", "asr"}."""
    if variant not in VARIANT_DIRS:
        raise ValueError(f"unknown variant {variant!r}; use 'original' or 'asr'")
    directory = VARIANT_DIRS[variant]

    docs = []
    occ_indirect = n_protected = 0
    for filename in sorted(os.listdir(directory)):
        if not filename.endswith(".json"):
            continue
        with open(os.path.join(directory, filename), encoding="utf-8") as fh:
            payload = json.load(fh)
        scenario = payload["scenario"]

        for chat in payload["dialogs"]:
            turns = chat["dialog"]["turns"]
            text, shifts = _assemble(turns)
            entries, protected = [], set()

            for turn, shift in zip(turns, shifts):
                for ann in turn.get("annotations", []):
                    stype, value = ann["type"], ann["text"]

                    # Turn-local offsets must reconstruct exactly, before any shifting.
                    if turn["text"][ann["start"]:ann["end"]] != value:
                        raise OffsetError(
                            f"[dialogpii/{variant}] {scenario}#{chat['chat_number']}: "
                            f"turn-local offset [{ann['start']},{ann['end']}) does not "
                            f"reconstruct its span (type={stype}) — aborting."
                        )
                    # ...and so must the document-global position after shifting.
                    s, e = shift + ann["start"], shift + ann["end"]
                    if text[s:e] != value:
                        raise OffsetError(
                            f"[dialogpii/{variant}] {scenario}#{chat['chat_number']}: "
                            f"shifted offset [{s},{e}) does not reconstruct its span "
                            f"(type={stype}) — assembly bug, aborting."
                        )

                    if stype not in DIALOGPII_MAP:
                        raise ValueError(
                            f"[dialogpii/{variant}] unmapped source type {stype!r} — "
                            f"mapping_stage2.DIALOGPII_MAP incomplete"
                        )
                    mapped = DIALOGPII_MAP[stype]
                    if mapped is None:
                        n_protected += 1
                        protected.add(value)          # precision protection
                        continue
                    occ_indirect += 1
                    # Every indirect-mapped DialogPII type is inside the detector's scope.
                    entries.append(
                        (value, mapped, stype, True, stype in DIALOGPII_FLAGGED_CLASSES)
                    )

            golds = dedup_golds(entries)
            gold_values = {g.value for g in golds}
            protected_only = tuple(sorted(v for v in protected if v and v not in gold_values))
            docs.append(
                Doc(f"{scenario}#{chat['chat_number']}", text, golds, protected_only,
                    f"dialogpii/{variant}")
            )

    headline = sum(1 for d in docs for g in d.golds if not g.flagged)
    stats = {
        "documents": len(docs),
        "indirect_occurrences": occ_indirect,                          # pre-dedup
        "indirect_distinct_values": sum(len(d.golds) for d in docs),   # post-dedup, w/ PSR
        "headline_distinct_values": headline,                          # post-dedup, w/o PSR
        "flagged_distinct_values": sum(1 for d in docs for g in d.golds if g.flagged),
        "protected_occurrences": n_protected,
    }
    return docs, stats
