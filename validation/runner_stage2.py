"""Stage 2 runner — external validation of the frozen INDIRECT detectors.

Step 3 (this file, `examples` mode): load every corpus through its adapter, run the
integrity guard, and print 10 hand-checkable examples per corpus. NOTHING is scored here;
no detector is called. Scoring is Step 4, behind Checkpoint 2.

Pre-registered (docs/SCHEMA_MAPPING_STAGE2.md, committed before any score existed):
  TAB 100/127 docs, Wiki 200/553 docs, DialogPII full EN both variants. seed=42, one draw.

Usage:
    python validation/runner_stage2.py examples   # integrity guard + 10 examples/corpus, STOP
"""
from __future__ import annotations

import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)   # pipeline_shim
sys.path.insert(0, HERE)   # adapters

from adapter_dialogpii import load_dialogpii  # noqa: E402
from adapter_echr import load_tab, load_wiki  # noqa: E402
from mapping_stage2 import CHUNK_BUDGET_CHARS, SAMPLE_SIZES, SEED  # noqa: E402
from pipeline_shim import occurrences  # noqa: E402  (frozen)
from stage2_core import assert_chunk_budget, assert_gold_substrings, chunks  # noqa: E402

EXAMPLES_PER_CORPUS = 10


def draw_sample(docs, k):
    """One draw, fixed seed, no peek-then-extend (Layer 1 rule). k=None keeps everything."""
    if k is None or k >= len(docs):
        return list(docs)
    idx = random.Random(SEED).sample(range(len(docs)), k)
    return [docs[i] for i in sorted(idx)]


def _chunk_label(text: str, start: int) -> str:
    """Which chunk boundary a span at `start` falls inside, per the fixed §c rule."""
    cs = chunks(text, CHUNK_BUDGET_CHARS)
    if len(cs) == 1:
        return f"1 chunk [0,{len(text)})"
    for n, (c_start, c_text) in enumerate(cs, 1):
        if c_start <= start < c_start + len(c_text):
            return f"chunk {n}/{len(cs)} [{c_start},{c_start + len(c_text)})"
    return f"?? of {len(cs)} chunks"


def _stratified(pairs, k):
    """Round-robin over reporting types so the examples span the mapping, not one type."""
    by_type = {}
    for doc, gold in pairs:
        by_type.setdefault(gold.type, []).append((doc, gold))
    rng = random.Random(SEED)
    for bucket in by_type.values():
        rng.shuffle(bucket)

    out, types = [], sorted(by_type)
    while len(out) < k and any(by_type[t] for t in types):
        for t in types:
            if by_type[t] and len(out) < k:
                out.append(by_type[t].pop())
    return out


def print_examples(name: str, docs, stats: dict, note: str = "") -> None:
    print(f"\n{'#' * 78}\n# {name}\n{'#' * 78}")
    print("  whole-corpus stats:", ", ".join(f"{k}={v}" for k, v in stats.items()))
    if note:
        print(f"  note: {note}")

    # Sample-level denominators. The `stats` above describe the whole corpus; scoring uses
    # only the drawn sample, so its gold counts are reported separately to avoid two
    # denominators masquerading as one.
    n_gold = sum(len(d.golds) for d in docs)
    n_scoped = sum(1 for d in docs for g in d.golds if g.scoped)
    n_flagged = sum(1 for d in docs for g in d.golds if g.flagged)
    print(f"  SAMPLE   : {len(docs)} docs, {n_gold} distinct gold values "
          f"({n_scoped} scoped, {n_flagged} flagged)")

    checked = assert_gold_substrings(docs)
    assert_chunk_budget(docs)
    n_chunked = sum(1 for d in docs if len(chunks(d.text)) > 1)
    print(f"  INTEGRITY: {checked} gold values are exact substrings at their offsets — OK")
    print(f"  CHUNKING : {n_chunked}/{len(docs)} documents exceed {CHUNK_BUDGET_CHARS:,} chars")

    pairs = [(d, g) for d in docs for g in d.golds]
    print(f"\n  {EXAMPLES_PER_CORPUS} hand-checkable examples "
          f"(stratified by type, seed={SEED}):\n")
    for doc, gold in _stratified(pairs, EXAMPLES_PER_CORPUS):
        occ = occurrences(doc.text, gold.value)
        start = occ[0][0] if occ else -1
        classes = "/".join(sorted(gold.source_classes))
        tags = []
        if gold.scoped:
            tags.append("scoped")
        if gold.flagged:
            tags.append("FLAGGED")
        print(f"    doc {doc.id}")
        print(f"      gold span   : {gold.value!r}")
        print(f"      offsets     : {occ[0] if occ else '(none)'}"
              f"{f'  (+{len(occ) - 1} more occurrence(s))' if len(occ) > 1 else ''}")
        print(f"      source class: {classes}  ->  mapped type: {gold.type}"
              f"{'  [' + ', '.join(tags) + ']' if tags else ''}")
        print(f"      chunk       : {_chunk_label(doc.text, start)}")
        print()


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "examples"
    if mode != "examples":
        print("Only 'examples' is implemented. Scoring is Step 4, behind Checkpoint 2.",
              file=sys.stderr)
        sys.exit(2)

    print(f"Loading corpora through frozen adapters (seed={SEED}, one draw, no peek-then-extend)…")
    print("No detector is called in this mode; nothing is scored.")

    tab_docs, tab_stats = load_tab()
    wiki_docs, wiki_stats = load_wiki()
    orig_docs, orig_stats = load_dialogpii("original")
    asr_docs, asr_stats = load_dialogpii("asr")

    tab_s = draw_sample(tab_docs, SAMPLE_SIZES["tab"])
    wiki_s = draw_sample(wiki_docs, SAMPLE_SIZES["wiki"])
    orig_s = draw_sample(orig_docs, SAMPLE_SIZES["dialogpii"])
    asr_s = draw_sample(asr_docs, SAMPLE_SIZES["dialogpii"])

    print_examples(
        f"TAB / ECHR test split — sampled {len(tab_s)} of {len(tab_docs)} docs",
        tab_s, tab_stats,
        note="gold = any-annotator QUASI (UNION); 'scoped' = entity_type in {DEM, MISC}",
    )
    print_examples(
        f"Wiki bios — sampled {len(wiki_s)} of {len(wiki_docs)} docs",
        wiki_s, wiki_stats,
        note="same rule as TAB; LOCAL-EVALUATION-ONLY corpus, never redistributed",
    )
    print_examples(
        f"DialogPII EN, original — full subset ({len(orig_s)} docs)",
        orig_s, orig_stats,
        note="FLAGGED = PERSON_SOCIAL_RELATION, excluded from headline, reported beside",
    )
    print_examples(
        f"DialogPII EN, ASR — full subset ({len(asr_s)} docs)",
        asr_s, asr_stats,
        note="scored as a SEPARATE run from 'original'; never merged",
    )

    print("\n[STOP] Examples printed, integrity guard passed. No scoring performed.")
    print("Review the mappings above before Step 4 (Checkpoint 2).")


if __name__ == "__main__":
    main()
