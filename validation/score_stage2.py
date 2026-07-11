"""Stage 2 Step 4 — scored run of the frozen INDIRECT detectors. Two modes:

  dump   : resumable inference pass. Runs frozen detect_indirect + detect_llm per §c
           chunk on every sampled doc, shifts predicted offsets back to document
           coordinates, and appends each doc's predictions to
           output/stage2/<corpus>_preds.jsonl (append + flush, skip-if-already-done).
           This is the hours-long part; safe to run in the background and re-run —
           a doc that raises (Ollama timeout/network) is simply left unmarked and
           retried on the next run.
  report : reads the dumped predictions and feeds them to the FROZEN scorer via a
           cache-backed detect_fn (the scorer, detectors, prompt, and model are all
           unchanged). Produces the per-corpus / per-framing / per-detector
           recall+precision matrix with per-type counts, misses, and false positives,
           and writes it to output/stage2/results.json.

No text leaves the machine: detect_llm is localhost Ollama (llama3.1:8b, temp 0);
predictions live only in git-ignored output/. Nothing here reimplements pipeline
logic — the detectors and the scorer are imported unchanged from pipeline_shim.
"""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)   # pipeline_shim
sys.path.insert(0, HERE)   # adapters

import pipeline_shim  # noqa: F401,E402  (puts vendor/pipeline/src on sys.path)

from detectors import Span  # noqa: E402  (frozen)
from pipeline_shim import detect_indirect, detect_llm, score  # noqa: E402  (frozen)

from adapter_dialogpii import load_dialogpii  # noqa: E402
from adapter_echr import load_tab, load_wiki  # noqa: E402
from mapping_stage2 import SAMPLE_SIZES  # noqa: E402
from runner_stage2 import draw_sample  # noqa: E402
from stage2_core import chunks, to_transcripts  # noqa: E402

OUT_DIR = os.path.join(ROOT, "output", "stage2")


# ---------------------------------------------------------------- corpus registry
def _tabwiki_framings():
    # First entry is the HEADLINE. QUASI-scoped = DEM+MISC (approved headline);
    # QUASI-all reported beside it. Out-of-scope QUASI spans are precision-protected
    # in the scoped framing (loaded category="direct" by to_transcripts).
    return [("quasi_scoped", lambda g: g.scoped), ("quasi_all", lambda g: True)]


def _dialog_framings():
    # First entry is the HEADLINE. PERSON_SOCIAL_RELATION (flagged) is excluded from
    # the headline and precision-protected; with_relations reports it beside.
    return [("headline_no_psr", lambda g: not g.flagged),
            ("with_relations", lambda g: True)]


CORPORA = [
    ("tab", lambda: draw_sample(load_tab()[0], SAMPLE_SIZES["tab"]), _tabwiki_framings),
    ("wiki", lambda: draw_sample(load_wiki()[0], SAMPLE_SIZES["wiki"]), _tabwiki_framings),
    ("dialogpii_original",
     lambda: draw_sample(load_dialogpii("original")[0], SAMPLE_SIZES["dialogpii"]),
     _dialog_framings),
    ("dialogpii_asr",
     lambda: draw_sample(load_dialogpii("asr")[0], SAMPLE_SIZES["dialogpii"]),
     _dialog_framings),
]


# ------------------------------------------------------------------ dump (Phase A)
def _shift(spans, off: int) -> list:
    """Return new Spans with offsets moved to document coordinates (immutable)."""
    return [Span(s.start + off, s.end + off, s.text, s.type, s.source) for s in spans]


def _predict(text: str) -> tuple:
    """Frozen detectors per §c chunk, offsets shifted back to the document.

    For the sampled docs (0 chunked) this is exactly one call each on the full text —
    identical to what the frozen scorer would pass detect_fn — but the chunk loop keeps
    the §c contract if any doc ever exceeds the budget.
    """
    rules, llm = [], []
    for start, chunk in chunks(text):
        rules += _shift(detect_indirect(chunk), start)
        llm += _shift(detect_llm(chunk), start)
    return rules, llm


def _load_done(path: str) -> set:
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    done.add(json.loads(line)["id"])
    return done


def _as_rows(spans) -> list:
    return [[s.start, s.end, s.text, s.type, s.source] for s in spans]


def dump_corpus(name: str, docs) -> None:
    """Resumable inference dump for one corpus. Append+flush per doc; skip done ids."""
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, f"{name}_preds.jsonl")
    done = _load_done(path)
    todo = [d for d in docs if d.id not in done]
    print(f"[{name}] {len(done)} already done, {len(todo)} to do (of {len(docs)})",
          flush=True)

    with open(path, "a", encoding="utf-8") as fh:
        for n, d in enumerate(todo, 1):
            t0 = time.time()
            try:
                rules, llm = _predict(d.text)
            except Exception as exc:  # noqa: BLE001 — network/timeout: leave undone
                print(f"[{name}] ERROR doc {d.id}: {exc!r} — left undone, retried on "
                      f"next run", file=sys.stderr, flush=True)
                continue
            rec = {"id": d.id, "rules": _as_rows(rules), "llm": _as_rows(llm)}
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
            print(f"[{name}] {n}/{len(todo)} {d.id} "
                  f"rules={len(rules)} llm={len(llm)} {time.time() - t0:.0f}s", flush=True)
    print(f"[{name}] dump complete -> {path}", flush=True)


# ---------------------------------------------------------------- report (Phase B)
def _spans_from(rows) -> list:
    return [Span(a, b, c, d, e) for a, b, c, d, e in rows]


def load_preds(name: str) -> dict:
    path = os.path.join(OUT_DIR, f"{name}_preds.jsonl")
    if not os.path.exists(path):
        raise SystemExit(f"[{name}] no predictions at {path} — run `dump` first.")
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            out[r["id"]] = (_spans_from(r["rules"]), _spans_from(r["llm"]))
    return out


def _cache_fn(docs, preds: dict, which: str):
    """Cache-backed detect_fn keyed by transcript text — lets the FROZEN scorer run
    unchanged over predictions computed in the dump phase. which in {rules,llm,combined}.

    A doc with no predictions (frozen detect_llm timed out) is simply absent from the
    cache, so the returned fn yields [] for it — every gold in that doc becomes a miss.
    That is the faithful "the pipeline produced nothing here" read; the caller decides
    whether such docs are IN the scored set (timeout_as_miss) or dropped (excluded).
    """
    cache = {}
    for d in docs:
        if d.id not in preds:
            continue
        rules, llm = preds[d.id]
        cache[d.text] = {"rules": rules, "llm": llm, "combined": rules + llm}[which]
    return lambda text: cache.get(text, [])


def _detector_block(res) -> dict:
    return {
        "recall": res.recall, "precision": res.precision,
        "tp": res.tp, "fn": res.fn, "fp": res.fp,
        "by_type": {t: [res.by_type_hit.get(t, 0), res.by_type_total[t]]
                    for t in sorted(res.by_type_total)},
        "misses": [[m.transcript_id, m.text, m.type] for m in res.misses],
        "false_positives": [[f.transcript_id, f.text, f.source]
                            for f in res.false_positives],
    }


def _score_set(docs, preds, framings) -> dict:
    """Run the FROZEN scorer over one doc set, for every framing and detector."""
    fns = {w: _cache_fn(docs, preds, w) for w in ("rules", "llm", "combined")}
    out = {}
    for fname, keep in framings():
        transcripts = to_transcripts(docs, keep)
        n_gold = sum(1 for t in transcripts for i in t.identifiers if i.category == "indirect")
        out[fname] = {
            "indirect_gold": n_gold,
            "detectors": {w: _detector_block(score(transcripts, fn, "indirect"))
                          for w, fn in fns.items()},
        }
    return out


def report_corpus(name: str, docs, framings) -> dict:
    """Two variants, computed side by side, differing ONLY in whether the frozen-timeout
    docs are in the scored set:
      timeout_as_miss — all sampled docs; a timed-out doc contributes empty predictions,
                        so every indirect gold in it is a false negative (strict/faithful).
      excluded        — timed-out docs dropped from the denominator entirely.
    The scorer, detectors, and gold are identical in both; only the doc set changes.
    """
    preds = load_preds(name)
    missing = [d.id for d in docs if d.id not in preds]
    have = [d for d in docs if d.id in preds]
    return {
        "corpus": name,
        "docs_sampled": len(docs),
        "docs_with_preds": len(have),
        "timeout_docs": missing,
        "timeout_as_miss": _score_set(docs, preds, framings),
        "excluded": _score_set(have, preds, framings),
    }


def _print_summary(results) -> None:
    for r in results:
        to = r["timeout_docs"]
        tail = f"  timeouts={len(to)} [{', '.join(to)}]" if to else "  timeouts=0"
        print(f"\n{'=' * 78}\n{r['corpus']}  sampled={r['docs_sampled']} "
              f"with_preds={r['docs_with_preds']}{tail}\n{'=' * 78}")
        for fname in r["timeout_as_miss"]:
            head = " <- HEADLINE" if fname in ("quasi_scoped", "headline_no_psr") else ""
            am, ex = r["timeout_as_miss"][fname], r["excluded"][fname]
            print(f"  [{fname}]{head}   gold: as_miss={am['indirect_gold']} "
                  f"excluded={ex['indirect_gold']}")
            for w in ("rules", "llm", "combined"):
                a, e = am["detectors"][w], ex["detectors"][w]
                print(f"      {w:9s} "
                      f"as_miss R={a['recall']:.3f} ({a['tp']}/{a['tp'] + a['fn']}) "
                      f"P={a['precision']:.3f}"
                      f"  |  excluded R={e['recall']:.3f} ({e['tp']}/{e['tp'] + e['fn']}) "
                      f"P={e['precision']:.3f}")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "dump":
        only = sys.argv[2] if len(sys.argv) > 2 else None
        for name, loader, _ in CORPORA:
            if only and name != only:
                continue
            dump_corpus(name, loader())
        print("[dump] ALL requested corpora complete.", flush=True)
    elif mode == "report":
        os.makedirs(OUT_DIR, exist_ok=True)
        results = [report_corpus(name, loader(), framings)
                   for name, loader, framings in CORPORA]
        with open(os.path.join(OUT_DIR, "results.json"), "w", encoding="utf-8") as fh:
            json.dump(results, fh, ensure_ascii=False, indent=2)
        _print_summary(results)
        print(f"\n[report] written -> {os.path.join(OUT_DIR, 'results.json')}")
    else:
        print("usage: score_stage2.py [dump [corpus] | report]", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
