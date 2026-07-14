"""Reserve a SECOND held-out sample — the referee for the NER precision fix.

WHY A SECOND ONE EXISTS
Held-out #1 (holdout.py, seed 20260712) has been SPENT. It was scored once, as promised, and
it produced the v2.1 number: 87.5% / 93.4% recall, 43.7% / 55.1% precision. Then the
precision-cost audit read its false positives in detail — grouped them by pattern and by
spaCy label and printed the actual FP strings. That was legitimate; a spent sample is for
reading, and the audit is what spent it. But it means held-out #1 can no longer referee
anything about precision: we have now looked at exactly the failures a NER filter would be
built to fix. Tuning a stop-list against strings we read off held-out #1 and then scoring on
held-out #1 would be training on the test set with extra steps.

So held-out #1 joins the seed-42 sample as DEV. A fresh sample, disjoint from BOTH, is
reserved here as HELD-OUT #2, and it is the only unbiased number the NER fix will ever get.

THE RULE (fixed now, before any NER filter is written)
  1. Drawn ONCE, from the complement of (seed-42 dev  UNION  held-out #1), and committed.
     The commit is the pre-registration. It exists before the thing it will judge.
  2. NOT looked at, scored, sampled, or "just checked" while the ORG stop-list and the DATE
     relative-time filter are being built and measured. Those get measured on DEV.
  3. Scored EXACTLY ONCE, after the filters are final. Whatever comes out is the number. If
     it disappoints, that is the finding. There is no held-out #3 for the same question —
     drawing one would mean the pre-registration was never binding in the first place.

ENTITY-LEVEL EXCLUSION (the thing that nearly broke held-out #1)
Nemotron's `uid` is an ENTITY id, not a document id: 100,000 rows / 50,000 uids, each uid
being two documents about the SAME synthetic person, same DOB, overlapping PII values. A
row-level complement would put a tuned-on person's twin document into the "held-out" set.
So the complement is taken over ENTITIES: any row whose uid appears anywhere in dev or in
held-out #1 is barred, twin included. ai4privacy has unique ids, so the two coincide there.

Rows are keyed `uid:sha256(text)[:16]`. IDs and hashes only. No transcript text is written.

Usage:
    python validation/holdout2.py reserve   # draw + write the manifest (refuses to overwrite)
    python validation/holdout2.py verify    # re-derive and check the manifest is intact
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

from holdout import (  # noqa: E402  (reuse #1's key + draw, so "disjoint" is exact, not approximate)
    LOADERS,
    _holdout_indices,
    _spent_indices,
    doc_key,
)

# Chosen before any NER filter exists and before any held-out #2 score exists. A different
# seed AND a disjoint pool, so overlap with either earlier sample is impossible, not unlikely.
HOLDOUT2_SEED = 20260713
HOLDOUT2_SIZE = 1000  # same size as held-out #1, so the two numbers are directly comparable

MANIFEST = os.path.join(ROOT, "data", "holdout", "holdout2_manifest.json")


def _burned_entities(raw) -> set:
    """Every entity already seen: the seed-42 dev sample AND held-out #1 (now also dev)."""
    spent = _spent_indices(len(raw))
    hold1 = _holdout_indices(raw, spent)
    return {raw[i][0] for i in spent} | {raw[i][0] for i in hold1}


def _holdout2_indices(raw, burned: set) -> list:
    pool = [i for i in range(len(raw)) if raw[i][0] not in burned]
    if len(pool) < HOLDOUT2_SIZE:
        raise ValueError(f"pool too small: {len(pool)} eligible rows < {HOLDOUT2_SIZE} requested")
    return random.Random(HOLDOUT2_SEED).sample(pool, HOLDOUT2_SIZE)


def _derive() -> dict:
    """Re-derive the manifest from source. Pure function of (data, seeds, sizes)."""
    out = {
        "purpose": "Referee for the NER precision fix (ORG stop-list + DATE relative-time "
                   "filter). Disjoint from the seed-42 dev sample AND from held-out #1, both "
                   "of which have been read. Score exactly once.",
        "holdout2_seed": HOLDOUT2_SEED,
        "holdout2_size": HOLDOUT2_SIZE,
        "disjoint_from": ["seed-42 dev sample", "held-out #1 (seed 20260712)"],
        "datasets": {},
    }
    for name, loader in LOADERS.items():
        raw = loader()
        spent = _spent_indices(len(raw))
        hold1 = _holdout_indices(raw, spent)
        burned = _burned_entities(raw)
        hold2 = _holdout2_indices(raw, burned)

        dev_keys = {doc_key(raw[i]) for i in spent}
        hold1_keys = {doc_key(raw[i]) for i in hold1}
        hold2_keys = sorted(doc_key(raw[i]) for i in hold2)
        hold2_entities = {raw[i][0] for i in hold2}

        shared_entity = hold2_entities & burned
        if shared_entity:
            raise AssertionError(
                f"[{name}] held-out #2 shares {len(shared_entity)} ENTITY id(s) with dev or "
                f"held-out #1 — twin documents would leak gold values. RESERVATION INVALID."
            )
        for other_name, other_keys in (("dev", dev_keys), ("held-out #1", hold1_keys)):
            shared_doc = set(hold2_keys) & other_keys
            if shared_doc:
                raise AssertionError(
                    f"[{name}] held-out #2 shares {len(shared_doc)} DOCUMENT(s) with "
                    f"{other_name} — RESERVATION INVALID."
                )

        out["datasets"][name] = {
            "total_rows": len(raw),
            "distinct_entities": len({r[0] for r in raw}),
            "rows_barred_as_seen_or_twin": sum(1 for r in raw if r[0] in burned),
            "holdout2_keys": hold2_keys,
            "holdout2_sha256": hashlib.sha256("\n".join(hold2_keys).encode("utf-8")).hexdigest(),
        }
    return out


def _summarize(m: dict) -> None:
    print(f"  held-out #2: seed={m['holdout2_seed']}  n={m['holdout2_size']}  "
          f"(SEALED — the referee for the NER fix)")
    print(f"  disjoint from: {', '.join(m['disjoint_from'])}")
    for name, d in m["datasets"].items():
        print(f"\n  {name}")
        print(f"    total rows in source : {d['total_rows']:,}  "
              f"({d['distinct_entities']:,} distinct entities)")
        print(f"    barred (seen + twins): {d['rows_barred_as_seen_or_twin']:,}  "
              f"(seed-42 dev + held-out #1, entity-level)")
        print(f"    held-out #2 rows     : {len(d['holdout2_keys']):,}")
        print("    disjoint             : OK (entity-level complement, asserted)")
        print(f"    holdout2 sha256      : {d['holdout2_sha256']}")


def reserve() -> None:
    if os.path.exists(MANIFEST):
        print(f"REFUSING: {MANIFEST} already exists.")
        print("Held-out #2 is drawn ONCE. Re-drawing it after seeing a score is how a")
        print("held-out set silently becomes a training set. Use 'verify' instead.")
        sys.exit(1)
    print(f"Reserving held-out #2 (seed={HOLDOUT2_SEED}, n={HOLDOUT2_SIZE}/dataset)…\n")
    m = _derive()
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=2)
    _summarize(m)
    print(f"\nWROTE {MANIFEST}")
    print("\nIDs only — no transcript text written. Commit this manifest NOW, before the first")
    print("NER filter is written. The commit is the pre-registration; it is worthless after.")


def verify() -> None:
    if not os.path.exists(MANIFEST):
        print(f"NO MANIFEST at {MANIFEST} — run 'reserve' first.")
        sys.exit(1)
    with open(MANIFEST, encoding="utf-8") as fh:
        saved = json.load(fh)
    print("Re-deriving from source datasets and comparing to the committed manifest…\n")
    if _derive() != saved:
        print("MISMATCH: the re-derived sample does not match the committed manifest.")
        print("Either the source data changed or the draw is not reproducible. STOP — the")
        print("held-out #2 claim is void until this is explained.")
        sys.exit(1)
    _summarize(saved)
    print("\nOK — manifest reproduces exactly. Held-out #2 is intact and still sealed.")


def load_holdout2(dataset: str):
    """Return the reserved held-out #2 rows. ONLY for the single final scored run."""
    with open(MANIFEST, encoding="utf-8") as fh:
        m = json.load(fh)
    wanted = set(m["datasets"][dataset]["holdout2_keys"])
    rows = [r for r in LOADERS[dataset]() if doc_key(r) in wanted]
    if len(rows) != len(wanted):
        raise AssertionError(
            f"[{dataset}] recovered {len(rows)} of {len(wanted)} reserved rows — source drifted."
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
