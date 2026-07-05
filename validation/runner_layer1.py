"""Layer 1 runner — external validation of the frozen DIRECT detector.

Pre-registered (VALIDATION_LOG.md): 1,000 rows/dataset, seed=42, single draw.
Direct detector only, frozen overlap scorer. STATE dual-reported.

Usage:
    python validation/runner_layer1.py examples   # print 10 boundary examples, STOP
    python validation/runner_layer1.py full        # full 1,000-row scored run
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.environ.setdefault("HF_HOME", os.path.join(ROOT, "data", "hf_cache"))
sys.path.insert(0, ROOT)   # pipeline_shim
sys.path.insert(0, HERE)   # mapping

import pipeline_shim  # noqa: F401,E402  (puts vendor/pipeline/src on sys.path)
from loader import Identifier, Transcript  # noqa: E402  (frozen types)
from pipeline_shim import detect, occurrences, overlaps, score  # noqa: E402

from mapping import AI4PRIVACY_MAP, NEMOTRON_MAP, STATE_CLASSES  # noqa: E402

SEED = 42
SAMPLE_SIZE = 1000
DIRECT_TYPES = ["NAME", "ORG", "LOCATION", "ADDRESS", "DATE", "PHONE", "EMAIL", "ID"]


@dataclass(frozen=True)
class Gold:
    value: str
    type: str               # representative mapped pipeline type
    source_classes: frozenset  # original dataset label(s) this value carried in THIS transcript


@dataclass(frozen=True)
class Sample:
    id: str
    text: str
    golds: tuple       # tuple[Gold, ...] (mapped, substring-verified)
    locale: str = ""   # "us"/"intl" for Nemotron, "" otherwise


# ------------------------------------------------------------------ caching detect
@lru_cache(maxsize=None)
def _detect_cached(text: str) -> tuple:
    return tuple(detect(text))


def detect_cached(text: str) -> list:
    return list(_detect_cached(text))


# ------------------------------------------------------------------ dataset loading
def _hf(path: str, repo: str) -> str:
    from huggingface_hub import hf_hub_download
    return hf_hub_download(repo, path, repo_type="dataset")


def _build_samples(raw, mapping, dataset):
    """raw: list of (id, text, [(source_class, value)], locale). Returns (samples, stats).

    De-dup is on `value` alone, WITHIN a transcript only (never across) — matching the
    frozen scorer's atomic unit (a string occurrence, hit if caught anywhere). A value
    that appeared under several source classes becomes ONE gold carrying the class set.
    """
    samples = []
    nonsub = dropped_excluded = occ_mapped = collisions = 0
    for rid, text, spans, locale in raw:
        by_value = {}  # value -> {"classes": set(), "types": [in text order]}
        for cls, value in spans:
            mapped = mapping.get(cls, "__UNKNOWN__")
            if mapped == "__UNKNOWN__":
                raise ValueError(f"[{dataset}] unmapped class {cls!r} — mapping incomplete")
            if mapped is None:
                dropped_excluded += 1
                continue
            if not value or value not in text:
                nonsub += 1  # label/offset artifact, not a detector miss — excluded
                continue
            occ_mapped += 1  # pre-dedup mapped gold occurrence
            slot = by_value.setdefault(value, {"classes": set(), "types": []})
            slot["classes"].add(cls)
            slot["types"].append(mapped)
        golds = []
        for value, slot in by_value.items():
            distinct_types = set(slot["types"])
            if len(distinct_types) > 1:
                collisions += 1  # same value, >1 mapped type in one transcript (rare)
            rep_type = min(distinct_types, key=DIRECT_TYPES.index)  # deterministic
            golds.append(Gold(value, rep_type, frozenset(slot["classes"])))
        samples.append(Sample(rid, text, tuple(golds), locale))
    stats = {
        "nonsubstring_golds": nonsub,
        "excluded_spans": dropped_excluded,
        "occurrences_mapped": occ_mapped,                           # pre-dedup
        "distinct_values": sum(len(s.golds) for s in samples),      # post-dedup
        "type_collisions": collisions,
    }
    return samples, stats


def load_ai4privacy():
    p = _hf("english_pii_43k.jsonl", "ai4privacy/pii-masking-200k")
    raw = []
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            text = r["source_text"]
            spans = [(m["label"], m["value"]) for m in r.get("privacy_mask", [])]
            raw.append((str(r.get("id", len(raw))), text, spans, ""))
    return raw


def _parse_spans(sp):
    """Nemotron `spans` is a Python-repr string (single quotes), not valid JSON."""
    if not isinstance(sp, str):
        return sp or []
    import ast
    try:
        return json.loads(sp)
    except Exception:
        try:
            return ast.literal_eval(sp)
        except Exception:
            return []


def load_nemotron():
    import pyarrow.parquet as pq
    p = _hf("data/test-00000-of-00001.parquet", "nvidia/Nemotron-PII")
    tbl = pq.read_table(p, columns=["uid", "text", "spans", "locale"])
    uids, texts = tbl["uid"].to_pylist(), tbl["text"].to_pylist()
    spans_col, locales = tbl["spans"].to_pylist(), tbl["locale"].to_pylist()
    raw = []
    for uid, text, sp, loc in zip(uids, texts, spans_col, locales):
        items = _parse_spans(sp)
        spans = [(it["label"], it.get("text", "")) for it in items]
        raw.append((str(uid), text, spans, loc or ""))
    return raw


def draw_sample(raw, seed=SEED, k=SAMPLE_SIZE):
    import random
    idx = random.Random(seed).sample(range(len(raw)), min(k, len(raw)))
    return [raw[i] for i in idx]


# ------------------------------------------------------------------ scoring helpers
def _transcripts(samples, keep=lambda g: True):
    return [
        Transcript(s.id, s.text, tuple(Identifier(g.value, g.type, "direct")
                                       for g in s.golds if keep(g)))
        for s in samples
    ]


def _pct(hit, total):
    return f"{100*hit/total:5.1f}%  ({hit}/{total})" if total else "   n/a  (0/0)"


def run_scored(name, samples, stats):
    is_state = lambda g: g.source_classes <= STATE_CLASSES  # noqa: E731  (pure-state value)
    t_all = _transcripts(samples)
    t_nost = _transcripts(samples, keep=lambda g: not is_state(g))
    t_st = _transcripts(samples, keep=is_state)

    r_all = score(t_all, detect_cached, "direct")
    r_nost = score(t_nost, detect_cached, "direct")
    r_st = score(t_st, detect_cached, "direct")

    print(f"\n{'='*70}\n{name}  (n={len(samples)} docs, seed={SEED})\n{'='*70}")
    loc = {}
    for s in samples:
        loc[s.locale] = loc.get(s.locale, 0) + 1
    if any(k for k in loc):
        print("  sample locale split:", {k: v for k, v in loc.items() if k})
    print(f"  gold counts: pre-dedup(mapped occurrences)={stats['occurrences_mapped']}  ->  "
          f"post-dedup(distinct values)={stats['distinct_values']}   [within-transcript de-dup on value]")
    print(f"  data note: excluded_spans(mapped-out)={stats['excluded_spans']}, "
          f"nonsubstring_golds(dropped)={stats['nonsubstring_golds']}, "
          f"type_collisions={stats['type_collisions']}")
    print("\n  DIRECT RECALL")
    print(f"    with STATE   : {_pct(r_all.tp, r_all.tp + r_all.fn)}   <- dataset rubric")
    print(f"    without STATE: {_pct(r_nost.tp, r_nost.tp + r_nost.fn)}   <- pipeline rubric (apples-to-apples)")
    print(f"    STATE alone  : {_pct(r_st.tp, r_st.tp + r_st.fn)}")
    print(f"  PRECISION (vs all mapped-direct gold): {_pct(r_all.tp, r_all.tp + r_all.fp)}")
    print("\n  Recall by type (with STATE in LOCATION):")
    for ty in DIRECT_TYPES:
        tot = r_all.by_type_total.get(ty, 0)
        if tot:
            print(f"    {ty:9s} {_pct(r_all.by_type_hit.get(ty, 0), tot)}")
    print("  NOTE: recall is type-agnostic (ANY overlap = hit), so per-type recall is an")
    print("        UPPER BOUND on correct-type detection; the overlap-vs-right-type gap is")
    print("        unmeasured this layer (frozen Stage-3 convention, kept unchanged).")
    return r_all, r_nost, r_st


# ------------------------------------------------------------------ boundary examples
def _interest(s: Sample) -> int:
    types = {g.type for g in s.golds}
    names = sum(1 for g in s.golds if g.type == "NAME")
    return (len(types) + 2 * ("ADDRESS" in types) + 2 * ("ID" in types)
            + ("LOCATION" in types) + (names >= 2))


def _window(text: str, n=360) -> str:
    t = text.replace("\n", " ")
    return t if len(t) <= n else t[:n] + " …"


def print_examples(name, samples, k=5):
    cands = [s for s in samples if s.golds]
    cands = sorted(cands, key=lambda s: (-_interest(s), s.id))[:k]
    print(f"\n{'#'*70}\n# {name} — {len(cands)} boundary examples\n{'#'*70}")
    for s in cands:
        preds = detect_cached(s.text)
        print(f"\n--- {s.id}" + (f"  [locale={s.locale}]" if s.locale else "") + " ---")
        print("  TEXT:", _window(s.text))
        print("  DETECTED:", [(p.text, p.type) for p in preds] or "(none)")
        print("  GOLD (source_class -> mapped_type)  =>  match:")
        for g in s.golds:
            ranges = occurrences(s.text, g.value)
            hits = [p.text for p in preds if any(overlaps((p.start, p.end), r) for r in ranges)]
            verdict = f"HIT via {hits}" if hits else "MISS"
            classes = "/".join(sorted(g.source_classes))
            print(f"    {g.value!r:40s} {classes} -> {g.type:8s}  =>  {verdict}")


# ------------------------------------------------------------------ main
def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "examples"
    print("Loading + sampling (seed=%d, %d rows/dataset, single draw)…" % (SEED, SAMPLE_SIZE))
    ai_raw = draw_sample(load_ai4privacy())
    ne_raw = draw_sample(load_nemotron())
    ai_s, ai_stats = _build_samples(ai_raw, AI4PRIVACY_MAP, "ai4privacy")
    ne_s, ne_stats = _build_samples(ne_raw, NEMOTRON_MAP, "nemotron")

    if mode == "examples":
        print_examples("ai4privacy/pii-masking-200k", ai_s)
        print_examples("nvidia/Nemotron-PII", ne_s)
        print("\n[STOP] 10 boundary examples printed. Review alignment before the full run.")
        return
    if mode == "full":
        run_scored("ai4privacy/pii-masking-200k (English)", ai_s, ai_stats)
        run_scored("nvidia/Nemotron-PII (test split)", ne_s, ne_stats)
        return
    print(f"unknown mode {mode!r}; use 'examples' or 'full'", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
