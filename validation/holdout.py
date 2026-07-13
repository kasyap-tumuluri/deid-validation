"""Reserve a HELD-OUT external sample — drawn before any tuning, scored exactly once.

WHY THIS EXISTS
Layer 1's seed-42 sample has been SPENT. Its miss list has been read (ID recall 59.1% on
Nemotron, ADDRESS plateau ~73%). The moment a regex is written to recover those misses,
that sample stops being external validation and becomes a training set — which would
quietly reintroduce the exact authorship caveat this repo exists to kill.

So the seed-42 sample is re-designated the DEV set (look at it, tune against it, freely),
and a fresh, provably DISJOINT sample is reserved here as the HELD-OUT set.

THE RULE (fixed now, before any score exists)
  1. The held-out rows are drawn ONCE, from the COMPLEMENT of the spent seed-42 sample,
     and committed as a manifest. The manifest is the pre-registration.
  2. The held-out set is NOT looked at, scored, or sampled from while regexes are being
     written. Not once. Not "just to check".
  3. It is scored EXACTLY ONCE, after the ID/ADDRESS fix is final, and whatever comes out
     is the reported number. If it disappoints, that is the finding — you do NOT get a
     second draw. A second draw spends it too.

ENTITY-LEVEL EXCLUSION (found while building this, not assumed)
Nemotron's `uid` is NOT a document id — it is an ENTITY id. The source has 100,000 rows
but only 50,000 uids: every uid appears exactly TWICE, as two different documents
describing the SAME synthetic person (same DOB, overlapping PII values, different prose).
A row-level complement would therefore have put the twin of a tuned-on document into the
"held-out" set — evaluating on documents that share gold values with the dev set. That is
leakage, so the complement is taken over ENTITIES: any row whose uid appears anywhere in
the spent sample is barred from the held-out pool, twin included. ai4privacy has unique
ids (43,501 rows / 43,501 ids), so for it entity-level and row-level coincide.

Rows are keyed as `uid:sha256(text)[:16]` because a uid alone does not identify a row.
Only ids and hashes are stored. No transcript text is written to disk by this module.

Usage:
    python validation/holdout.py reserve   # draw + write the manifest (refuses to overwrite)
    python validation/holdout.py verify    # re-derive and check the manifest is intact
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from runner_layer1 import (  # noqa: E402  (reuse the EXACT loaders + draw Layer 1 used)
    SAMPLE_SIZE,
    SEED,
    load_ai4privacy,
    load_nemotron,
)

# Chosen before seeing any held-out score. Deliberately NOT 42 — a different seed AND a
# disjoint index pool, so the two samples cannot overlap even by coincidence.
HOLDOUT_SEED = 20260712
HOLDOUT_SIZE = 1000

MANIFEST = os.path.join(ROOT, "data", "holdout", "holdout_manifest.json")

LOADERS = {
    "ai4privacy": load_ai4privacy,
    "nemotron": load_nemotron,
}


def doc_key(row) -> str:
    """Stable per-ROW key: `uid:sha256(text)[:16]`. A uid alone does not identify a row."""
    uid, text = row[0], row[1]
    return f"{uid}:{hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]}"


def _spent_indices(n_rows: int) -> set:
    """The seed-42 indices Layer 1 already drew — identical to runner_layer1.draw_sample."""
    return set(random.Random(SEED).sample(range(n_rows), min(SAMPLE_SIZE, n_rows)))


def _holdout_indices(raw, spent: set) -> list:
    """Draw from the ENTITY-level complement: bar every row sharing a uid with the spent set."""
    barred_entities = {raw[i][0] for i in spent}
    pool = [i for i in range(len(raw)) if raw[i][0] not in barred_entities]
    if len(pool) < HOLDOUT_SIZE:
        raise ValueError(f"pool too small: {len(pool)} eligible rows < {HOLDOUT_SIZE} requested")
    return random.Random(HOLDOUT_SEED).sample(pool, HOLDOUT_SIZE)


def _derive() -> dict:
    """Re-derive the full manifest from the datasets. Pure function of (data, seeds, sizes)."""
    out = {
        "spent_seed": SEED,
        "spent_size": SAMPLE_SIZE,
        "holdout_seed": HOLDOUT_SEED,
        "holdout_size": HOLDOUT_SIZE,
        "datasets": {},
    }
    for name, loader in LOADERS.items():
        raw = loader()
        spent = _spent_indices(len(raw))
        hold = _holdout_indices(raw, spent)

        spent_keys = sorted(doc_key(raw[i]) for i in spent)
        hold_keys = sorted(doc_key(raw[i]) for i in hold)
        spent_entities = {raw[i][0] for i in spent}
        hold_entities = {raw[i][0] for i in hold}

        shared_entity = spent_entities & hold_entities
        if shared_entity:
            raise AssertionError(
                f"[{name}] held-out shares {len(shared_entity)} ENTITY id(s) with the spent "
                f"set — twin documents would leak gold values. Reservation INVALID, aborting."
            )
        shared_doc = set(spent_keys) & set(hold_keys)
        if shared_doc:
            raise AssertionError(
                f"[{name}] held-out shares {len(shared_doc)} DOCUMENT(s) with the spent set — "
                f"reservation INVALID, aborting."
            )
        out["datasets"][name] = {
            "total_rows": len(raw),
            "distinct_entities": len({r[0] for r in raw}),
            "rows_barred_as_spent_or_twin": sum(1 for r in raw if r[0] in spent_entities),
            "spent_seed42_keys": spent_keys,
            "holdout_keys": hold_keys,
            "holdout_sha256": hashlib.sha256("\n".join(hold_keys).encode("utf-8")).hexdigest(),
        }
    return out


def _summarize(m: dict) -> None:
    print(f"  spent  : seed={m['spent_seed']}  n={m['spent_size']}   (DEV — already read, tune freely)")
    print(f"  holdout: seed={m['holdout_seed']}  n={m['holdout_size']}   (SEALED — score once, at the end)")
    for name, d in m["datasets"].items():
        barred = d["rows_barred_as_spent_or_twin"]
        twins = barred - m["spent_size"]
        print(f"\n  {name}")
        print(f"    total rows in source : {d['total_rows']:,}  ({d['distinct_entities']:,} distinct entities)")
        print(f"    spent (dev) rows     : {len(d['spent_seed42_keys']):,}")
        print(f"    barred from holdout  : {barred:,}  (= {m['spent_size']:,} spent + {twins:,} same-entity twins)")
        print(f"    held-out rows        : {len(d['holdout_keys']):,}")
        print("    disjoint             : OK (entity-level complement, asserted)")
        print(f"    holdout sha256       : {d['holdout_sha256']}")


def reserve() -> None:
    if os.path.exists(MANIFEST):
        print(f"REFUSING: {MANIFEST} already exists.")
        print("The held-out set is drawn ONCE. Re-drawing it after seeing a score is how")
        print("a held-out set silently becomes a training set. Use 'verify' instead.")
        sys.exit(1)
    print(f"Reserving held-out sample (holdout_seed={HOLDOUT_SEED}, n={HOLDOUT_SIZE}/dataset)…\n")
    m = _derive()
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=2)
    _summarize(m)
    print(f"\nWROTE {MANIFEST}")
    print("\nIDs only — no transcript text written. Commit this manifest NOW, before any")
    print("regex is touched. The commit is the pre-registration.")


def verify() -> None:
    if not os.path.exists(MANIFEST):
        print(f"NO MANIFEST at {MANIFEST} — run 'reserve' first.")
        sys.exit(1)
    with open(MANIFEST, encoding="utf-8") as fh:
        saved = json.load(fh)
    print("Re-deriving from source datasets and comparing to the committed manifest…\n")
    fresh = _derive()
    if fresh != saved:
        print("MISMATCH: the re-derived sample does not match the committed manifest.")
        print("Either the source data changed or the draw is not reproducible. STOP — the")
        print("held-out claim is void until this is explained.")
        sys.exit(1)
    _summarize(saved)
    print("\nOK — manifest reproduces exactly. Held-out set is intact and still sealed.")


def load_holdout(dataset: str):
    """Return the reserved held-out raw rows for `dataset`. ONLY for the final scored run."""
    with open(MANIFEST, encoding="utf-8") as fh:
        m = json.load(fh)
    wanted = set(m["datasets"][dataset]["holdout_keys"])
    rows = [r for r in LOADERS[dataset]() if doc_key(r) in wanted]
    if len(rows) != len(wanted):
        raise AssertionError(
            f"[{dataset}] recovered {len(rows)} of {len(wanted)} reserved rows — source data drifted."
        )
    return rows


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if mode == "reserve":
        reserve()
    elif mode == "verify":
        verify()
    else:
        print(f"unknown mode {mode!r}; use 'reserve' or 'verify'", file=sys.stderr)
        sys.exit(2)
