"""Adapter: ECHR/TAB annotation schema -> frozen Transcript records.

TAB and Wiki bios ship the identical on-disk schema and the rubric gives them the
identical rule (SCHEMA_MAPPING_STAGE2.md §a: "TAB and Wiki bios (identical rule)"), so
they share one code path. `load_tab()` and `load_wiki()` differ only in file location and
corpus label — there is no logic fork between them.

Format parsing only. Every gold/protected decision is read from `mapping_stage2`.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from mapping_stage2 import (  # noqa: E402
    TAB_DIRECT,
    TAB_NO_MASK,
    TAB_QUASI,
    TAB_QUASI_ENTITY_TYPES,
    TAB_SCOPED_ENTITY_TYPES,
    TAB_TYPE_ORDER,
)
from stage2_core import Doc, dedup_golds  # noqa: E402

TAB_PATH = os.path.join(ROOT, "data", "tab", "echr_test.json")
WIKI_PATH = os.path.join(
    ROOT, "data", "wiki_textanon", "text-anonymization", "annotated_wikipedia.json"
)


def _load(path: str, corpus: str) -> tuple:
    """Parse one ECHR-schema file into (docs, stats).

    Annotator policy (§b): UNION. A value is indirect gold if ANY annotator marked it
    QUASI in that document. De-dup (§d) then collapses identical values across annotators
    to one gold, so union never double-counts a value two annotators both flagged.
    """
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)

    docs = []
    occ_quasi = span_text_mismatch = n_nomask = n_direct = 0
    for rec in raw:
        text = rec["text"]
        entries, direct_values = [], set()

        for block in rec["annotations"].values():          # UNION across annotators
            for m in block["entity_mentions"]:
                itype, etype = m["identifier_type"], m["entity_type"]
                value = text[m["start_offset"]:m["end_offset"]]

                # The offsets are authoritative; span_text must agree with them.
                if value != m["span_text"]:
                    span_text_mismatch += 1

                if itype == TAB_QUASI:
                    if etype not in TAB_QUASI_ENTITY_TYPES:
                        raise ValueError(
                            f"[{corpus}] doc {rec['doc_id']}: unmapped QUASI entity_type "
                            f"{etype!r} — mapping_stage2.TAB_QUASI_ENTITY_TYPES incomplete"
                        )
                    occ_quasi += 1
                    entries.append(
                        (value, etype, etype, etype in TAB_SCOPED_ENTITY_TYPES, False)
                    )
                elif itype == TAB_DIRECT:
                    n_direct += 1
                    direct_values.add(value)              # precision protection
                elif itype == TAB_NO_MASK:
                    n_nomask += 1                          # NOT loaded: overlap => FP
                else:
                    raise ValueError(f"[{corpus}] unknown identifier_type {itype!r}")

        golds = dedup_golds(entries, type_order=TAB_TYPE_ORDER)
        # A value that is QUASI for one annotator and DIRECT for another is gold (union).
        # Drop it from `protected` so it is not loaded twice under two categories.
        gold_values = {g.value for g in golds}
        protected = tuple(sorted(v for v in direct_values if v and v not in gold_values))
        docs.append(Doc(rec["doc_id"], text, golds, protected, corpus))

    stats = {
        "documents": len(docs),
        "quasi_occurrences": occ_quasi,                             # pre-dedup
        "quasi_distinct_values": sum(len(d.golds) for d in docs),   # post-dedup
        "scoped_distinct_values": sum(1 for d in docs for g in d.golds if g.scoped),
        "direct_occurrences": n_direct,
        "no_mask_occurrences": n_nomask,                            # never loaded
        "span_text_offset_mismatches": span_text_mismatch,
    }
    return docs, stats


def load_tab() -> tuple:
    """TAB / ECHR official test split (127 docs, 1-10 annotators each). MIT licensed."""
    return _load(TAB_PATH, "tab")


def load_wiki() -> tuple:
    """Wiki bios (553 docs, 1-2 annotators). LOCAL-EVALUATION-ONLY — never redistributed."""
    return _load(WIKI_PATH, "wiki")
