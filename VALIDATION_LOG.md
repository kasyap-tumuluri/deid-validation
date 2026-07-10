# VALIDATION_LOG — External Validation of the Frozen De-Identification Pipeline

**THE DELIVERABLE.** Running log of external, someone-else-labeled recall/precision
numbers, method decisions, and findings. Numbers are reported as-is; a low score is a
finding, not a bug (see `CLAUDE.md`).

---

## Pinned pipeline (frozen reference)

| Field | Value |
|-------|-------|
| Source repo | `De-Identification-Tool` (github.com/kasyap-tumuluri/De-Identification-Tool) |
| Tag | `feasibility-v1` |
| Annotated tag object | `e6863fd5b164e72df80eaf8c83b7ec2f4b435c3a` |
| **Pinned commit (submodule gitlink)** | **`cdc714aa46dd18fbbb0ede78f310e6e05b8da7e7`** |
| Import path | `vendor/pipeline` (git submodule) → `vendor/pipeline/src` (via `pipeline_shim.py`) |
| Pipeline edits during validation | none (integrity rule); adaptation lives only in `pipeline_shim.py` |

### Pre-freeze reproduction (2026-07-05)
Before tagging, the frozen pipeline was re-run in the source repo. **All five stages
reproduced FINDINGS.md exactly:**

| Stage | Recall | Precision | Matches FINDINGS |
|-------|:------:|:---------:|:----------------:|
| 1 — direct (spaCy + regex) | 97.6% (80/82) | 84.2% (80/95) | ✓ |
| 2 — indirect, framed corpus (rules + NORP) | 97.9% (46/47) | 95.8% (46/48) | ✓ |
| 2b — indirect, oblique corpus (rules) | 28.8% (17/59) | 85.0% (17/20) | ✓ |
| 2c — indirect, oblique corpus (local LLM, llama3.1:8b, temp 0) | 89.8% (53/59) | 55.2% | ✓ |
| 3 — overall combined | 98.4% (127/129) | 88.2% (127/144) | ✓ |

### Shim proof (2026-07-05)
`pytest` over the validation repo: **21 passed** — 3 shim smoke tests + 18 frozen unit
tests (`vendor/pipeline/tests/`) imported unchanged through `pipeline_shim.py`.

---

## Layer 1 — external validation of the DIRECT detector

Datasets: `ai4privacy/pii-masking-200k`, `nvidia/Nemotron-PII`. Direct detector only
(`detect`, spaCy + regex); no LLM. Frozen overlap-based scorer.

### Method decisions (fixed before any score)
- Schema mapping: `docs/SCHEMA_MAPPING.md` (written and committed before scoring;
  amended once post-Checkpoint-1 with three deltas — STATE dual-report, employee_id→ID,
  certificate_license_number→ID — all decided before any score existed).
- Dataset provenance/licenses/label classes: `docs/DATASETS.md`.

### Pre-registration (LOCKED 2026-07-05, before any score existed)
- **Datasets / pools:** ai4privacy English subset `english_pii_43k.jsonl` (43,501 rows,
  all `en`); nvidia/Nemotron-PII **full test split** (100,000 rows = 50k `us` + 50k
  `intl`). `intl` kept in-pool deliberately: dropping it would flatter the US-format
  PHONE/ADDRESS regex; the format gap is a pre-registered finding, not a correction.
- **Sample:** 1,000 rows per dataset, `seed=42`, **single draw, no peek-then-extend.**
- **Detector:** frozen `detect` (direct only), no LLM.
- **Scorer:** frozen overlap-based `score`, unchanged.
- **STATE:** mapped to LOCATION, **dual-reported** (recall with / without STATE in the
  denominator, plus STATE-alone).
- **Per-type reporting:** raw counts shown (e.g. 12/14), not just percentages.
- **Gate:** runner prints 10 hand-checkable boundary examples and STOPS for review
  before the full run (Checkpoint before scoring).

### Results (full run, 2026-07-05) — reported as-is, no verdict-tuning

Sample: 1,000 rows/dataset, `seed=42`, single draw. Direct detector only, frozen scorer.
De-dup on `value` within transcript. Recall is **type-agnostic** (any overlap = hit) →
per-type recall is an **UPPER BOUND on correct-type detection**; the overlap-vs-right-type
gap is unmeasured this layer.

| Dataset | Recall (no STATE, apples-to-apples) | Recall (with STATE) | STATE alone | Precision | Gold (pre→post dedup) |
|---------|:---:|:---:|:---:|:---:|:---:|
| ai4privacy (English) | **75.4% (960/1274)** | 76.3% (1013/1328) | 98.1% (53/54) | 51.7% (1013/1960) | 1328 → 1328 |
| Nemotron-PII (test) | **81.2% (2975/3662)** | 81.2% (3080/3793) | 80.2% (105/131) | 61.9% (3080/4976) | 5289 → 3793 |

Nemotron sample locale split: 501 `intl` / 499 `us`. Non-substring golds dropped:
ai4privacy 0, Nemotron 3. Excluded (mapped-out) spans: ai4privacy 1817, Nemotron 3267.

**Per-type recall (raw counts; type-agnostic upper bound):**

| Type | ai4privacy | Nemotron |
|------|:---:|:---:|
| NAME | 82.2% (470/572) | 93.1% (820/881) |
| ORG | 96.3% (52/54) | 83.0% (229/276) |
| LOCATION | 93.3% (154/165) | 84.2% (404/480) |
| ADDRESS | 47.2% (101/214) | 63.8% (139/218) |
| DATE | 63.0% (87/138) | 73.6% (676/919) |
| PHONE | 75.5% (40/53) | 86.1% (174/202) |
| EMAIL | 100.0% (93/93) | 99.6% (458/460) |
| ID | 41.0% (16/39) | 50.4% (180/357) |

**Headline finding (read the narrow version).** External direct recall is **75.4%
(ai4privacy) / 81.2% (Nemotron)** vs the feasibility test's **97.6%**. The honest sentence
is *not* "the authored result didn't reproduce" — that grades feasibility-v1 against a task
it was never built for. The 97.6% was **direct identifiers in spoken interview prose** under
HIPAA Safe Harbor; this run is **direct PII in template-scrambled synthetic strings and
structured markdown forms**. Different tasks. The drop means "the pipeline is worse than I
thought at a job it was never built for and won't be asked to do" — a real finding, but a
narrower one. The value is that the per-type data cleanly separates which gaps transfer to
the target domain (below). **Logged, not fixed.**

**Systematic miss patterns (do NOT fix — Layer 1 is measurement):**
1. **ID (41% / 50%) — worst type.** The structural regex only fires on hyphenated digit
   shapes. Space/dot-separated SSNs (`385 91 7062`, `756.4395.8065`), alphanumeric
   medical/health-plan numbers (`A12457698`, `FL123456789`), and long/odd IDs
   (`PT-112324-B`) are missed. No general ID coverage.
2. **ADDRESS (47% / 64%).** The detector has no street/zip regex (ADDRESS = spaCy `FAC`
   only). Bare building numbers, `Apt.`/`Suite` secondary lines, and many ZIP/postcodes
   are missed; street names are caught only when spaCy incidentally tags them (often as
   `ORG`/`NAME`, credited via type-agnostic overlap).
3. **DATE (63% / 74%).** spaCy misses numeric slash dates (`01/01/2023`) and struggles
   with dates embedded in markdown-form fields. (Was 100% on the 3-date feasibility set.)
4. **PHONE (75% / 86%).** US-format regex only; international formats (`020 6807026`,
   Nemotron `intl` rows) are missed.
5. **NAME (82% ai4privacy).** Standalone `PREFIX` golds (`Mr.`) with no overlapping
   `PERSON` span, plus markdown-form boundary bleeding, drag ai4privacy NAME below
   Nemotron's 93%.
6. **Form-structure degradation (Nemotron).** On heavily-structured/`intl` markdown
   records, spaCy emits boundary-bleeding spans and sometimes drops entire address blocks
   (`Anchorage`/`AK`/`USA` all missed). The frozen direct pipeline degrades hard on
   structured, non-US, non-prose input — a true property of the pipeline.

**What holds up:** EMAIL (100% / 99.6%, robust regex); ORG and LOCATION stay high (83–96%)
where text is prose-like. These are the parts the external test confirms.

**Interpretation caveats (honest bounds):**
- **STATE dual-report worked.** Including STATE inflates ai4privacy recall by +0.9pt
  (STATE-alone 98.1% > overall); the apples-to-apples number (STATE removed) is 75.4%.
  Nemotron STATE effect is ~0. Isolating STATE kept a definitional gap out of "domain shift".
- **Precision is understated (lower bound).** Predictions overlapping *excluded-but-real*
  PII (ages, occupations, etc., removed from gold) count as false positives, so 52% / 62%
  under-credits the detector. Precision is not the gating metric.
- **Per-type recall is an upper bound** on correct-type detection (type-agnostic overlap).

**Exclude list:** full per-class include/exclude in `docs/SCHEMA_MAPPING.md`
(ai4privacy 39 excluded / 56; Nemotron 34 excluded / 55) — all indirect/quasi-identifiers
(deferred to Layer 2) plus financial/credential/device/network/crypto/business identifiers
judged not-spoken in oral history. Decided blind, before scoring.

### The read (stored next to the number so the nuance can't evaporate)

The drop decomposes cleanly into two piles. Sort the findings by whether they transfer to
the target domain (spoken oral-history prose):

**Pile A — architectural gaps that TRANSFER (the valuable half; genuine coverage holes):**
- **ID 41%/50%** — regex catches only hyphenated shapes. "my social was 385 91 7062" would
  miss in an interview too.
- **ADDRESS 47%/64%** — no street/ZIP regex (FAC-only). "I lived at 74, Apartment 748"
  would miss in prose too.
- **DATE 63%/74%** — numeric slash dates missed regardless of domain.
- **PHONE 75%/86%** — US-format only; non-US numbers missed regardless of domain.
These four are domain-independent and are the most actionable output of this run: they
name exactly what to fix, and they would degrade the tool on real transcripts.

**Pile B — domain-shift artifacts that DON'T transfer (real on this input, irrelevant to
target):**
- Form-structure collapse on markdown records (whole address blocks vanishing) — nobody
  speaks a markdown form.
- ai4privacy's geographically-incoherent scrambled templates — an artifact of synthetic
  template-filling, not of prose.
The portion of the drop from Pile B is real degradation on this input but does not bear on
the interview use case.

**The more important half is the part that's easy to skim past.** EMAIL/ORG/LOCATION/NAME
holding at **82–100%** is the load-bearing result. Those are the categories that behave
like **language** rather than **structured tokens**, and they are exactly the ones that
survive the jump from forms to prose. So the precise, externally-confirmed read is:
> The frozen pipeline's **linguistic** detection (names, orgs, places, emails) is
> externally validated. Its **structured-token** detection (IDs, addresses, phones,
> numeric dates) has real, named regex-coverage holes.
That is a far better result than "75%, failed the bar": it says exactly what is solid and
exactly what to fix.

### Sequencing decision (deliberate, not drifted into)

- **Layer 2 is now MORE important, not less.** Everything measured here is DIRECT PII —
  never the differentiator. The thesis (indirect / quasi-identifier detection via a local
  LLM, 89.8% on oblique phrasing) is still measured only on the author's own synthetic
  corpus; today's run leaves that caveat **completely untouched**. Layer 2 is the
  experiment that actually bears on the product thesis.
- **Order held to:** **Layer 2 next, against frozen `feasibility-v1`** (real oral-history
  transcripts, blind-labeled to protocol). Freezing costs nothing on what Layer 2 measures
  (the indirect LLM path; direct-regex fixes don't touch it) and keeps every external
  number pinned to the same SHA.
- **Direct-coverage fixes (space/dot SSN, ZIP regex, intl phone, slash dates) are QUEUED
  as a named v2, explicitly AFTER validation.** They are well-specified by Pile A above,
  cheap, and legitimately not "tuning to the test set" (adding coverage for identifier
  shapes that exist in the world). But they do **not** jump the line — "I'll just quickly
  fix the regexes" is procrastination-disguised-as-progress. v2 gets its own before/after:
  re-run this same 1,000×2 against v2 and show ID/ADDRESS/PHONE move.

### CHECKPOINT 2 — closed. No pipeline changes proposed or made; feasibility-v1 intact.
Next action (user-triggered): Layer 2 setup against the pinned SHA.

---
---

## Stage 2 (Layer 2) — external validation of the INDIRECT detector

Same pinned pipeline (`feasibility-v1`, commit `cdc714aa46dd18fbbb0ede78f310e6e05b8da7e7`,
via `pipeline_shim.py`, unchanged). Frozen indirect path: `detect_indirect` (rules) +
`detect_llm` (llama3.1:8b, temp 0, `num_ctx=4096`), scored with the frozen overlap scorer.
All inference localhost Ollama; no text leaves the machine. Ollama smoke inference through
the frozen `detect_llm` confirmed 2026-07-05 (returns verbatim QUASI spans).

Corpora (someone-else-annotated; `docs/DATASETS.md`): **TAB** (ECHR, MIT), **Wiki bios**
(annotated_wikipedia.json, LOCAL-EVALUATION-ONLY — no annotation license), **DialogPII**
(EN, CC-BY-4.0, DOI 10.5281/zenodo.20863452). Rubric frozen in
`docs/SCHEMA_MAPPING_STAGE2.md` before any detector output existed.

### Pre-registered confounds (LOCKED 2026-07-05, before any score existed — NOT excuses)
These are logged **up front** so a low number cannot later be explained away, and a
mismatch cannot later be used to adjust anything. They are properties of the test, stated
before seeing results.

1. **Speaker-framing mismatch (given at task start).** The frozen `detect_llm` prompt
   targets *"the speaker"* of an interview. **DialogPII matches** this framing (spoken,
   first-person register); **TAB and Wiki bios are third-person**, and **TAB is
   multi-person** (a court case about many parties). This is a known confound for the
   TAB/Wiki numbers and is **not** grounds for any later adjustment.
2. **Taxonomy-breadth mismatch (measured from schema before scoring).** TAB/Wiki
   `identifier_type=QUASI` is far broader than the detector's scope. Of TAB's **19,197**
   QUASI spans, only **DEM+MISC = 1,454 (8%)** are the demographic/other quasi the detector
   targets; the other 92% are DATETIME (9,531), PERSON (3,127), ORG (1,937), LOC (1,459),
   CODE (1,025), QUANTITY (664) — categories the LLM is explicitly told **not** to return.
   Wiki: DEM+MISC = **1,611/6,275 (26%)**. → Dual-report (QUASI-all faithful vs
   QUASI-scoped DEM+MISC), never a silent narrowing.
3. **Taxonomy-coverage gap in DialogPII (measured).** DialogPII has **no** ethnicity /
   religion / health-condition / life-event / community-size type. Its only
   indirect-mappable types are DATETIME_AGE, PROFESSION, PERSON_SOCIAL_RELATION, MISC → it
   tests mainly **AGE + OCCUPATION** recall in register-matched speech, not the full quasi
   taxonomy.
4. **Unit mismatch.** TAB/Wiki's official metric is entity-level, micro-averaged over
   annotators; the frozen scorer is span/value-overlap, type-agnostic. We use the frozen
   scorer (mandated) → our numbers are **not comparable** to TAB's published recall.

### Pre-registered method (LOCKED 2026-07-05, before any score)
- **Indirect gold:** TAB/Wiki = `identifier_type==QUASI`, dual-reported (all vs DEM+MISC);
  DialogPII = {DATETIME_AGE, PROFESSION, MISC} (+PERSON_SOCIAL_RELATION dual-reported).
  DIRECT loaded as `category="direct"` (precision protection); NO_MASK not loaded
  (overlaps → FP, strict precision). Full mapping: `docs/SCHEMA_MAPPING_STAGE2.md`.
- **TAB/Wiki annotator policy:** UNION across annotators (hardest bar, most conservative
  recall — biases reported recall downward, the honest direction).
- **Chunking:** ≤12,000-char chunks on paragraph/turn boundaries; expected to bind 0 docs
  (length audit: max = TAB 12,760 ch; no doc exceeds the 4096-tok context).
- **De-dup:** identical value within document → one gold carrying its source-class set.
- **Sampling (single draw, seed 42):** TAB 100/127 test; Wiki 200/553; DialogPII full EN,
  both variants (original + ASR) scored separately. ≈594 `detect_llm` inferences ≈ ~2.5–3 h.
- **Integrity guard:** every gold value asserted an exact substring at its (offset-shifted)
  position; run aborts on any failure.

### CHECKPOINT 1 — CLOSED (approved 2026-07-09). Decisions locked as pre-registered:
- (a) TAB/Wiki headline = **QUASI-scoped (DEM+MISC)**, QUASI-all reported beside it.
- (b) DialogPII **PERSON_SOCIAL_RELATION excluded from headline**, dual-reported beside.
- (c) Sample sizes confirmed: TAB 100/127, Wiki 200/553, DialogPII full EN × 2 variants,
  seed 42, single draw.
- TAB/Wiki annotators = **UNION** (biases recall down). NO_MASK not loaded (overlap → FP).

### Step 3 — adapters built + integrity guard passed (2026-07-09, commit `718a240`)
One adapter per corpus in `validation/` (`adapter_echr.py` shared TAB+Wiki, `adapter_dialogpii.py`),
plus `mapping_stage2.py` (rubric mirror), `stage2_core.py` (Gold/Doc, de-dup, chunking,
integrity guard, Transcript builder), `runner_stage2.py` (examples mode). `pipeline_shim.py`
additively re-exports frozen `detect_indirect` + `detect_llm`; `vendor/pipeline` unchanged.
- **Integrity guard passed on all four loads**, 0 offset mismatches, 0 docs chunked:
  TAB 4,153 / Wiki 2,088 / DialogPII-orig 835 / DialogPII-asr 816 gold substrings verified.
- **Rubric gap resolved + user-approved ("keep it"):** during the QUASI-scoped run, an
  out-of-scope QUASI span (QUASI-PERSON/DATETIME/etc.) is loaded `category="direct"`
  (precision-protected, extends the DIRECT clause) — a detector overlapping it is neither
  TP nor FP. This is the kept reading; the FP-eligible alternative was declined.

### CHECKPOINT 2 — NEXT GATE (Step 4 authorized 2026-07-09, not yet run)
Step 4 = the scored run: frozen `detect_indirect` + `detect_llm` per chunk on every sampled
doc, frozen overlap scorer, per-corpus/per-variant recall+precision with raw per-type counts
and pre/post-dedup denominators, rules-vs-LLM side by side. Raw outputs → git-ignored
`output/`; committed log gets identifier-span excerpts only. ≈594 local inferences ≈ ~2.5–3 h,
localhost Ollama (`llama3.1:8b`, temp 0) — **no text leaves the machine.** User has approved
crossing into Step 4 (smoke-test Ollama first). **At the STOP: report numbers exactly as they
come out. Propose no fixes, no re-runs, no sample extensions, no prompt/rule changes.**
