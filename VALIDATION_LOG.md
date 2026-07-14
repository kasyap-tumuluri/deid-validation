# VALIDATION_LOG — External Validation of the Frozen De-Identification Pipeline

**THE DELIVERABLE.** Running log of external, someone-else-labeled recall/precision
numbers, method decisions, and findings. Numbers are reported as-is; a low score is a
finding, not a bug (see `CLAUDE.md`).

> **⚠️ STANDING NOTE — READ EVERY NUMBER BELOW THROUGH THIS.**
> Held-out #1 and held-out #2 measured the **same, unchanged v2.1 detector** on two
> independent 1,000-document draws, and they differed by **1.4 points** (ai4privacy) and
> **2.9 points** (nemotron). Nothing was tuned between the draws; that spread is pure
> sampling variance, measured empirically. It applies **retroactively to every
> single-sample number in this log** — the feasibility headline, Layer 1, every dev and
> held-out figure. None of these numbers was ever reported with an error bar, because the
> error bars were never measured. This is how wide they are: **every point estimate below
> should be read as a range of roughly ±1.5–3 points**, and wider still for the small
> fixture corpora, where a single document swings the score by whole points.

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

### Step 4 authorized 2026-07-09; scored run completed 2026-07-10
Step 4 = the scored run: frozen `detect_indirect` + `detect_llm` per chunk on every sampled
doc, frozen overlap scorer, per-corpus/per-variant recall+precision with raw per-type counts,
rules-vs-LLM side by side. Raw outputs → git-ignored `output/stage2/` (`results.json` +
per-corpus `*_preds.jsonl`); committed log gets identifier-span excerpts only. Run harness:
`validation/score_stage2.py` (`dump` = resumable localhost-Ollama inference dump;
`report` = frozen scorer over cached predictions — scorer/detectors/prompt/model unchanged,
predictions fed in via a text-keyed cache). All inference localhost Ollama (`llama3.1:8b`,
temp 0, `num_ctx=4096`, frozen `TIMEOUT_S=120`) — **no text left the machine.**

### Results (Step 4, 2026-07-10) — reported as-is, no verdict-tuning

**Headline = the `excluded` variant** (timed-out docs dropped from the denominator), because
a 120 s frozen-timeout is an *operational* failure, not a *detector* miss — folding it into
recall would conflate two different failures. The strict `timeout_as_miss` variant (timed-out
doc contributes empty predictions → all its gold becomes FN) is reported beside every number;
the two differ by **≤1.6 pp** everywhere, so the treatment is nearly moot. **Combined
detector** = `detect_indirect` ∪ `detect_llm`. Recall is type-agnostic overlap (any prediction
overlapping a gold = hit), same frozen scorer as Layers 1–3.

| Corpus | Headline framing | Combined recall (excluded ‖ as_miss) | LLM-only | Rules-only | Precision | Timeouts |
|--------|------------------|:---:|:---:|:---:|:---:|:---:|
| **TAB** (ECHR) | QUASI-scoped (DEM+MISC) | **0.536** (314/586) ‖ 0.521 (314/603) | 0.473 | 0.249 | 0.388 | 2 |
| **Wiki bios** | QUASI-scoped (DEM+MISC) | **0.681** (380/558) ‖ 0.681 | 0.640 | 0.192 | 0.456 | 0 |
| **DialogPII-orig** | no-PSR (AGE+OCC+MISC) | **0.637** (256/402) ‖ 0.621 (256/412) | 0.597 | 0.117 | 0.261 | 2 |
| **DialogPII-ASR** | no-PSR (AGE+OCC+MISC) | **0.623** (253/406) ‖ 0.613 (253/413) | 0.576 | 0.121 | 0.244 | 2 |

**QUASI-all / with-relations (faithful full-taxonomy denominator, combined, excluded):**
TAB **0.273** (1093/3998) P=0.688; Wiki **0.635** (1326/2088) P=0.745; DialogPII-orig
**0.509** (409/803) P=0.361; DialogPII-ASR **0.516** (410/794) P=0.343. (The TAB collapse to
27% is confound #2 in action — 92% of TAB's QUASI is DATETIME/PERSON/ORG/LOC/CODE the detector
is told not to return; Wiki barely moves because its non-scoped QUASI is mostly PERSON, which
the LLM returns anyway.)

**Per-type recall (headline framing, excluded, combined detector; raw counts):**

| Corpus | Type | Recall |
|--------|------|:---:|
| TAB | DEM (age/nationality/gender/etc.) | 0.70 (224/321) |
| TAB | MISC | 0.34 (90/265) |
| Wiki | DEM | 0.85 (160/189) |
| Wiki | MISC | 0.60 (220/369) |
| DialogPII-orig | AGE | 0.77 (68/88) |
| DialogPII-orig | OCCUPATION | 0.59 (178/301) |
| DialogPII-orig | OTHER_QUASI | 0.77 (10/13) |
| DialogPII-asr | AGE | 0.84 (69/82) |
| DialogPII-asr | OCCUPATION | 0.56 (175/312) |
| DialogPII-asr | OTHER_QUASI | 0.75 (9/12) |

**Headline finding — the authorship caveat is killed with a real number.** External indirect
recall lands at **~52–68%** (combined, headline scope) across four someone-else-annotated
corpora, vs the feasibility test's **89.8%** on the author's own synthetic oblique corpus.
The differentiator (indirect / quasi-identifier detection via a local LLM) now has a number
measured on data the author did not write or score. It is materially lower than the internal
figure — reported as-is, not a bug.

**Systematic patterns (do NOT fix — Layer 2 is measurement):**
1. **The LLM does essentially all the work.** Rules-only recall is **11–25%** everywhere;
   the LLM lifts it to 52–68%. `detect_indirect` (the frozen regex/rule path) is not a
   meaningful indirect detector on external prose — nearly the entire signal is the local LLM.
2. **AGE is the strongest quasi-type** (0.77–0.84, register-matched DialogPII speech);
   **OCCUPATION is middling** (0.56–0.59); **MISC is the weakest** (0.34 TAB / 0.60 Wiki).
   The TAB MISC 0.34 is the single lowest scoped-type number.
3. **Third-person / multi-person penalty (confound #1, now quantified).** TAB (third-person,
   multi-party court prose) scores lowest (0.536); Wiki (third-person biography) 0.681;
   DialogPII (first-person spoken, the register the prompt targets) 0.62–0.64 despite its
   thinner taxonomy. The framing mismatch shows up in the numbers as pre-registered.
4. **DialogPII precision is low (0.24–0.26)** — the LLM over-returns on spoken dialogue
   (relationship words, generic role nouns) that DialogPII does not annotate as PII. TAB/Wiki
   precision (0.39–0.46) is higher because their broader QUASI gold absorbs more predictions.
   Precision is not the gating metric (recall is the dangerous error) and is a lower bound
   here (NO_MASK spans not loaded → real-but-unannotated hits count as FP).
5. **ASR vs original is ~flat** (0.623 vs 0.637 combined) — transcription noise did not
   materially move indirect recall.

**Operational finding — the frozen `detect_llm` cannot finish its longest inputs.** 6 of 594
docs hit the frozen 120 s Ollama ceiling across 3 attempts and produced no output:
TAB `001-59527`, `001-92767`; DialogPII-orig `grouptherapy#3`, `grouptherapy#7`; DialogPII-asr
`billing#8`, `grouptherapy#3`. 588/594 docs have predictions. This is a real property of the
frozen pipeline at `TIMEOUT_S=120`, reported — **not fixed** (raising the timeout would edit
the frozen pipeline). Its effect on recall is bounded by the two-variant report above (≤1.6 pp).

**Interpretation caveats (honest bounds, from the pre-registered confounds):**
- **Numbers are NOT comparable to TAB's published recall** (confound #4: entity-level
  micro-averaged over annotators vs our frozen span-overlap, type-agnostic scorer).
- **QUASI-scoped is the honest headline, not QUASI-all** — but it is a *narrowing to the
  detector's declared scope*, pre-registered and dual-reported, not a silent cherry-pick.
- **Recall is biased downward** (TAB/Wiki gold = UNION across annotators, the hardest bar).
- **Precision is a lower bound** (NO_MASK not loaded; excluded-but-real spans → FP).

**The read (stored next to the number).** The differentiator survives external validation as
a *real but weaker* effect: the local LLM independently recovers **half to two-thirds** of
someone-else's quasi-identifier labels, in the honest direction on every bias (UNION gold,
downward-biased recall, scope narrowed to declared coverage). It is not the 90% of the
in-house synthetic set — that gap **is** the caveat this repo existed to expose, now exposed
with a number. Two things are cleanly separated by the data: (a) the LLM carries the entire
indirect signal (rules ~0), and (b) recall tracks register — best on first-person speech the
prompt targets, worst on multi-person third-person court prose.

### CHECKPOINT 2 — CLOSED (2026-07-10). Numbers reported exactly as they came out.
No fixes proposed, no re-runs, no sample extensions, no prompt/rule changes. `feasibility-v1`
intact (`cdc714aa46dd18fbbb0ede78f310e6e05b8da7e7`), `vendor/pipeline` unedited; all Step 4
adaptation lives in `validation/score_stage2.py`. Raw predictions + full miss/FP lists in
git-ignored `output/stage2/`. **External validation of both detector paths is now complete:
Layer 1 (direct) + Layer 2 (indirect) both have external, someone-else-labeled numbers.**
Queued for a post-validation v2 (does NOT jump the line): the Pile-A direct-regex gaps
(Layer 1) and — if pursued — the indirect gaps named above, each with its own before/after.

---

## v2 — Layer 1 re-run (the pre-registered before/after)

Validation is **closed**; this is the build phase redeeming the promise made at line 188
("v2 gets its own before/after: re-run this same 1,000×2 against v2 and show ID/ADDRESS/
PHONE move"). **Nothing about the test changed** — same two datasets, same 1,000 rows/
dataset, same `seed=42` single draw, same schema mapping, same frozen overlap scorer, same
STATE dual-report. The *only* variable is the pipeline commit. The labels are still
strangers'; nothing was tuned to them.

### What changed in the pipeline (v2, 2026-07-12)
- **Pipeline under test:** `v2/chunking-coverage` @ `f5dab81` (branch off frozen
  `feasibility-v1` / `cdc714aa46dd18fbbb0ede78f310e6e05b8da7e7`, which remains intact and is
  still the pinned baseline). `vendor/pipeline` was moved to `f5dab81` **for this run only**.
- **Direct detector:** structural regex coverage added for the four Pile-A holes — ID
  (space/dot-separated, alphanumeric shapes), PHONE (international, leading-zero grouped),
  DATE (numeric slash + ISO), ADDRESS (street lines, secondary units). All **shape-based**:
  written against identifier forms that exist in the world, **not** against the specific
  values this sample missed. That distinction is the whole integrity claim — the regexes
  were authored from the *miss-pattern descriptions* (§ Systematic miss patterns), never by
  reading the miss list and pattern-matching its contents.
- Also in v2 but **not exercised by Layer 1** (direct detector only, no LLM): in-pipeline
  overlap chunking + configurable LLM timeout. Those are Layer 2's to test.

### Results (2026-07-12) — reported as-is

| Dataset | Recall (no STATE) before → after | Precision before → after |
|---------|:---:|:---:|
| ai4privacy (English) | 75.4% (960/1274) → **83.2% (1060/1274)** — **+7.8pt** | 51.7% (1013/1960) → **51.3% (1113/2169)** — −0.4pt |
| Nemotron-PII (test) | 81.2% (2975/3662) → **88.8% (3253/3662)** — **+7.6pt** | 61.9% (3080/4976) → **61.8% (3358/5434)** — −0.1pt |

**Per-type recall, before → after (raw counts; type-agnostic upper bound):**

| Type | ai4privacy | Nemotron |
|------|:---:|:---:|
| **ID** | 41.0% (16/39) → **79.5% (31/39)** — **+38.5pt** | 50.4% (180/357) → **59.1% (211/357)** — **+8.7pt** |
| **ADDRESS** | 47.2% (101/214) → **73.8% (158/214)** — **+26.6pt** | 63.8% (139/218) → **73.4% (160/218)** — **+9.6pt** |
| **DATE** | 63.0% (87/138) → **81.9% (113/138)** — **+18.9pt** | 73.6% (676/919) → **95.9% (881/919)** — **+22.3pt** |
| **PHONE** | 75.5% (40/53) → **79.2% (42/53)** — **+3.7pt** | 86.1% (174/202) → **95.5% (193/202)** — **+9.4pt** |
| NAME | 82.2% (470/572) → 82.2% (470/572) — flat | 93.1% (820/881) → 93.1% (820/881) — flat |
| ORG | 96.3% (52/54) → 96.3% (52/54) — flat | 83.0% (229/276) → 83.0% (229/276) — flat |
| LOCATION | 93.3% (154/165) → 93.3% (154/165) — flat | 84.2% (404/480) → 84.4% (405/480) — +0.2pt |
| EMAIL | 100.0% (93/93) → 100.0% (93/93) — flat | 99.6% (458/460) → 99.8% (459/460) — +0.2pt |

**The four targeted types moved; the four untargeted types did not.** That is the
signature of a coverage fix rather than a scoring artifact: every gain lands where a regex
was added, and NAME/ORG/LOCATION/EMAIL are unchanged to the span (the two +0.2pt blips are
single golds newly overlapped by a neighbouring ADDRESS/DATE span, credited by the
type-agnostic scorer).

**Precision held flat — the result I did not expect.** New regexes buy recall by predicting
more, so the standing risk was a precision collapse. Predictions rose (ai4privacy 1960 →
2169, Nemotron 4976 → 5434) but true positives rose in near-lockstep, so precision moved
−0.4pt / −0.1pt: essentially free recall. The shape-based patterns are firing on real
identifiers, not noise. **Caveat, unchanged from Layer 1:** precision here is a *lower
bound* — predictions overlapping excluded-but-real PII (ages, occupations) count as FPs —
so "51%/62%" understates it in both columns equally. It is a valid before/after; it is not
an absolute precision figure.

### What is still broken (logged, not fixed)
1. **ID on Nemotron: 59.1%** — still the worst type, and the gap between the two datasets
   (79.5% vs 59.1%) is the finding. ai4privacy's IDs are the shapes I covered; Nemotron's
   remaining 146 misses are not. This is *not* closed, and the honest read is that "general
   ID coverage" may not have a regex-shaped solution at all for arbitrary institutional
   formats.
2. **PHONE on ai4privacy: 79.2%** (+3.7pt only, vs +9.4pt on Nemotron). The international
   patterns paid off on Nemotron's `intl` rows; ai4privacy's residual phone misses are a
   different, unexamined shape.
3. **ADDRESS plateaus ~73–74% on both.** Street/secondary-unit regexes took it most of the
   way from 47%/64%, but bare ZIP/postcodes and spaCy's structured-form address-block drops
   (Layer 1 finding #6) remain. Form-structure degradation is a spaCy property, not a regex
   hole — a regex cannot fix it.
4. **NAME (82% ai4privacy) untouched**, as expected — it is a spaCy/`PREFIX`-boundary
   issue, not a regex hole, and was never in v2's scope.

### The read
The four gaps Layer 1 named as "structured-token regex holes, domain-independent, cheap to
close" **were** cheap to close, and closing them is worth **+7.6 to +7.8pt of external
direct recall against strangers' labels at ~zero precision cost**. The Layer 1 headline
caveat still stands and is *not* repealed by this: these datasets are template-scrambled
synthetic strings and structured markdown forms, **not spoken interview prose**, so this
number still grades the pipeline on a job it will not be asked to do. What the re-run
legitimately proves is narrower and still worth having: **the specific holes were real,
external data confirms they are now closed, and the fix did not cost precision or regress
anything it did not target.**

**Integrity:** `feasibility-v1` (`cdc714a`) is byte-unchanged and remains the pinned
baseline; v2 is purely additive on a branch. No dataset, sample, seed, mapping, or scorer
was touched. No regex was written by reading the miss list.

**Still open:** the chunking/timeout fix (the priority-1 product-existence wall) is
**unvalidated by this run**, which exercises the direct detector only. See next section.

---

## v2 — the chunking fix: long-document before/after

### Why a Layer 2 re-run could NOT have tested this (the finding that redirected the run)
The plan of record was "re-run Layer 2 against v2." **That run would have proved nothing
about chunking, and it is worth writing down why.** `validation/score_stage2.py` pre-chunks
every document to `CHUNK_BUDGET_CHARS = 12_000` (`stage2_core.chunks`) and calls `detect_llm`
**per chunk**. v2's in-pipeline budget is *also* 12,000 — so every chunk the harness hands
the pipeline takes the identity path (`chunk()` returns a single chunk at offset 0). A
three-hour Layer 2 re-run would have re-confirmed identity and exercised **zero** chunking.

The deeper point: **the harness was silently doing the pipeline's job.** That is exactly why
Layer 2 never saw truncation, and it is why the timeout wall got mis-filed as an operational
footnote rather than a product-existence failure. The pipeline's inability to ingest a long
document was invisible to every test we had, because every test pre-chunked for it.

### Method (2026-07-12) — honest about its one weakness
- **Document:** real TAB documents (external text, stranger-annotated QUASI gold)
  **concatenated** to **64,177 chars** — a real 90-minute oral history's scale. The LENGTH is
  realistic and the TEXT and GOLD are external; the DOCUMENT is a composite. **That is the
  caveat and it is stated, not hidden.** 2,277 gold value-occurrences.
- **Handed to `detect_llm` UNCHUNKED** — the pipeline must ingest it by itself. This is the
  product claim under test.
- **Split at 16,000 chars** ≈ what `num_ctx=4096` can actually see. **HEAD** = visible to the
  frozen pipeline; **TAIL** = reachable only if the pipeline truly ingests the whole document.
- Scored with the frozen `occurrences`/`overlaps` primitives. Local Ollama, llama3.1:8b,
  temp 0. No text left the machine.

### Result — reported as-is

| Pipeline | Outcome | Wall time | Spans | Spans past 16k | HEAD recall | TAIL recall |
|---|---|:---:|:---:|:---:|:---:|:---:|
| **frozen** `cdc714a` | **`timeout('timed out')` — CRASHED** | 120 s (died) | **0** | **0** | **0.0%** (0/585) | **0.0%** (0/1692) |
| **v2** `f5dab81` | **completed** | 232 s | **111** | **103** | 5.3% (31/585) | **15.8% (268/1692)** |

**The frozen pipeline does not degrade on a 90-minute transcript. It dies.** It did not
truncate-and-partially-work; it returned **zero spans** and raised `timeout` at the 120 s
ceiling. On the document type this product exists to process, `feasibility-v1` produces
*nothing*. That is the product-existence finding, now reproduced on external text rather
than inferred from six failed docs.

**v2 completes the same document in 232 s and finds 111 spans — 103 of them past the 16k
mark**, in the region the frozen pipeline is structurally blind to.

**Chunking alone fixed the timeout; the timeout knob was not needed.** v2 ran at the
**default 120 s per-call timeout** (`DEID_LLM_TIMEOUT_S` unset) and still succeeded: it made
~6 chunk calls of ~39 s each instead of one monolithic call that could never finish. The
architecture dissolved the wall — `DEID_LLM_TIMEOUT_S` is defensive headroom, not the fix.
This is the cleanest evidence that the timeout was a *symptom* of a missing ingest
architecture, exactly as diagnosed, and not a tuning problem.

### What this does NOT claim (bounds, stated before anyone asks)
- **v2's absolute recall here (13.1% overall, 15.8% tail) is LOW, and it is NOT comparable to
  the Layer 2 numbers above.** Different gold scope (QUASI-**all**, not the DEM+MISC headline
  scope), different detector (**LLM-only**, not combined), different document (composite).
  TAB is already the detector's *worst* corpus — its QUASI-all combined recall was **0.273**
  (§ Layer 2) — so a low absolute number on concatenated TAB court prose is **expected corpus
  behaviour, not a chunking defect**. Do not quote 15.8% as "v2's indirect recall."
- **The only valid comparison is the within-experiment one**: identical document, identical
  scoring, one variable (the pipeline commit). On that comparison the result is not marginal —
  it is **zero vs. working**.
- HEAD recall (5.3%) coming in *below* TAIL (15.8%) is a small-sample artifact: the head is a
  single document's worth of dense court prose. It is not evidence about chunk quality.

### The read
The priority-1 fix is **validated on the only axis that mattered**: the pipeline now finishes
a full-length transcript instead of dying, and it detects identifiers throughout the document
rather than in a first window it never gets to. The thing that made this worth doing was not
the number — it was discovering that **no test we had could see the failure**, because the
harness had been compensating for it. A Layer 2 re-run would have come back green and taught
us nothing.

**Integrity:** `feasibility-v1` (`cdc714a`) byte-unchanged and restored as the pinned
baseline; `vendor/pipeline` was moved to `f5dab81` for these runs only. No harness scoring
code, dataset, or seed was modified. The long-document script is a v2 build artifact, not a
new validation layer — **no new labels were created and nothing was hand-scored.**

---

## v2 — the combination pass: a one-hour sanity check that came back NEGATIVE

### Why this was run
The cross-chunk isolation test (see `docs/chunking.md` in the pipeline repo) established that
the detector **never reasons about combinations**: it flags each quasi-identifier category on
its own merits and emits independent spans. Even shown "34-year-old Samoan dialysis nurse in
a town of 4,000" in a single window, it returns four *separate* spans, not one joint judgment.

That is safe for chunking — nothing is lost, because there was nothing to lose — but it means
the product premise ("these details TOGETHER re-identify you") currently lives in the human
reviewer's head, not in the model. Before designing the product around one answer or the
other, we spent one hour asking: **could a cheap second pass do the grouping?**

### Status of this number: SANITY CHECK, NOT VALIDATION
Run on `t01`–`t10`: 10 **synthetic, single-author** transcripts whose `combinations[]` were
written by the same person who wrote the transcripts. This is precisely the kind of number
this repo exists to distrust. It was pre-agreed that **a good result here would NOT be license
to build the product around combination reasoning** — only license to decide whether the idea
was worth validating externally, later. It did not come to that.

### Method
The transcript plus a list of candidate detail phrases is given to the same local model
(`llama3.1:8b`, temp 0, localhost — ABSOLUTE RULE holds), which is asked to group the
candidates into sets that JOINTLY re-identify the speaker. Scored against the gold
`combo_group` assignments. **Singleton gold groups are scored separately** — a model that
lumps everything into one big group would otherwise look good for the wrong reason.
10 multi-member gold groups; 48 indirect spans.

Three modes, because they answer different questions:

| Mode | Condition | Members recovered together | Groups fully intact |
|------|-----------|:---:|:---:|
| A | gold spans handed in; speaker's name still in the text | 56.1% | 3/10 |
| B | detector's own spans (the real product path) | 34.1% | **0/10** |
| **C** | **gold spans; all direct PII masked — the true product condition** | **51.2%** | **1/10** |

Mode C exists because A and B are **confounded**, which the model's own rationales gave away:

> "…makes it highly likely that the speaker is **Rajiv Menon**." (t07)
> "…uniquely identifies the speaker as **Pieter Vanderveen**, given that his name is
> alre[ady]…" (t09)

It was reading the name off the page and rationalising backwards — not reasoning about
re-identification. It is also the wrong condition: in the real product a combination pass runs
**after** direct redaction, when the name is gone. Mode C masks every gold direct identifier
first (perfect direct redaction — the friendliest fair setup).

### The finding
**The combination pass does not work, and removing the name made it worse, not better**
(56.1% → 51.2%; 3/10 → 1/10 intact). The name was a crutch. Under the condition that actually
matters — Mode C, and the real path (B) is worse still at 0/10 — the model reassembles **one
of ten** combinations intact.

The failure is **systematic, and it is under-grouping**: `2/5`, `2/4`, `3/6`, `2/4`. Extras
pulled into the best group average **0.0**, so the model is not over-grouping and drowning the
signal — it finds *a* plausible pair, declares that the combination, and stops. It can see
that two details are jointly distinctive. It cannot assemble the full set.

**That is the worst possible failure mode for a reviewer aid.** Surfacing "these 2 of your 5
details are the risk" is not a partial win — it is **false completeness**, actively worse than
surfacing nothing, because it invites the reviewer to stop looking at the other three.

### The design consequence (this is what the hour bought)
The evidence says: **do not ship combination grouping.** Not as a headline feature, not as a
"beta" hint, not as a sort order. The pipeline emits independent spans; the product must
present independent spans and let the human do the assembling. Any UI that implies the tool
has judged *which combinations* re-identify someone would be overclaiming a capability that
measurably is not there.

This does not kill the idea forever — it kills the **cheap** version. One model, one prompt,
one hour. A materially different approach (a rarity/population-frequency model, a
retrieval-backed uniqueness estimate, a fine-tune) is untested and remains open. But nothing
in the current stack supports it, and the differentiator must be described accordingly:
**the detector finds the quasi-identifiers; the reviewer judges the combination.**

**Integrity:** no pipeline code was modified. The combination pass is a scratchpad experiment,
deliberately NOT added to `src/` — putting it there would imply we had built the feature. No
new labels were created; the gold `combo_group` assignments already existed in the fixtures.

---

## v2 — ID/ADDRESS fix, scored on the SEALED held-out sample (the one-shot number)

### The discipline (fixed before the fix)
The seed-42 Layer 1 sample was **spent**: its miss list had been read. Tuning regexes against
it would have turned external validation into training and silently rebuilt the authorship
caveat this repo exists to kill. So, **before a single regex was touched** (commit `e0e5e2a`):

* seed-42 (n=1000/dataset) re-designated the **DEV** set — read it, tune against it, freely;
* a **disjoint held-out** set (`holdout_seed=20260712`, n=1000/dataset) drawn from the
  complement and committed as a manifest of ids + hashes. The commit is the pre-registration.
* Held-out scored **exactly once**, after the fix was final. No second draw.

**Finding, caught by the disjointness assertion:** Nemotron's `uid` is an **entity** id, not a
document id — 100,000 rows carry only 50,000 uids, each appearing twice as two documents about
the **same synthetic person** (same DOB, overlapping PII, different prose). A row-level
complement would have put twins of tuned-on documents into the "held-out" set. The complement
is therefore taken over **entities**: 1,990 Nemotron rows barred (1,000 spent + 990 twins).

### The fix (world-shapes, not observed values)
* **ID** — alpha-prefix + **one** hyphen + digits (`MRN-2356789`); the old pattern demanded two
  hyphens, so this very common record-number shape was *entirely uncovered*. Plus hyphenated
  alphanumeric code groups; single tokens mixing letters and digits; long bare digit runs; and
  **zero-padded** runs (the padding is the shape — `007641` is an identifier, `7641` is a number).
* **ADDRESS** — compass directionals and ordinal street names (`266 N Grand Canyon Blvd`,
  `173 N 40th St`) both broke the old street pattern; a much wider suffix set; and **US ZIP /
  ZIP+4, which had no regex at all**.
* **Nesting rule** — a *fragment* of an identifier is not an identifier. The generic shapes were
  matching inside richer spans (the `0142` tail of a phone, the `marsh88` local-part of an
  email, the `04471` half of a case number). Contained spans of a different type are dropped.
  Structural, not tuned to any value.

### The number (held-out, n=1000/dataset, scored once)

| dataset | recall (no STATE) | precision | ID | ADDRESS |
|---------|:---:|:---:|:---:|:---:|
| ai4privacy | **87.5%** | 43.7% | 100.0% | 85.7% |
| nemotron   | **93.4%** | 55.1% |  99.3% | 89.1% |

For reference, dev (the tuned-against split) gave 86.6% and 94.6%. **Held-out tracks dev within
about a point in both directions** — the gain generalises; it is not memorisation. That
agreement is the entire payoff of having reserved the sample, and it is the one thing a
tune-and-report-the-same-sample workflow could never have told us.

Baseline for comparison (v2 before this fix, on dev): ai4privacy 83.2%, nemotron 88.8%, with
ID at 59.1% on Nemotron and ADDRESS plateaued around 73% on both.

### PRECISION FELL, AND THAT IS A DELIBERATE TRADE
51.3% → 43.7% (ai4privacy) and 61.8% → 55.1% (nemotron). The ZIP and reference-code shapes
genuinely fire on non-PII text; the containment rule recovered only a fraction of that. It was
kept anyway, on two grounds: ZIP codes **are** identifiers under HIPAA Safe Harbor, and this
project is **recall-first** — a miss is a privacy breach, a false positive is reviewer work.
This is now the dominant open cost, and it lands squarely on the reviewer UX.

### Honest caveats
* **Per-type recall is an upper bound.** The frozen scorer's recall is **type-agnostic** (any
  overlap counts as a hit), so a broad ZIP pattern can hit an ID gold while labelling it
  ADDRESS. ID at ~100% should be read as "the span was caught", not "caught and typed right".
  The overlap-vs-right-type gap remains unmeasured — unchanged frozen convention.
* **A predicted "ceiling" did not materialise.** Before the fix I judged that bare digit runs
  (`1032`) were unreachable by regex without context. The zero-padded and long-run shapes in
  fact caught nearly all of them. The prediction was wrong; recording it because the reasoning,
  not just the result, is what this log is for.
* **`'street_address'` appears as literal gold text** in Nemotron — a placeholder token in the
  source data, not a detector miss.
* Precision remains understated by construction (spans overlapping EXCLUDED classes count as
  false positives), as noted in Layer 1.

---

## ⚠️ WHICH PIPELINE SHA PRODUCED WHICH NUMBER (read before reproducing anything)

**`vendor/pipeline` is pinned to `cdc714a` (`feasibility-v1`) and is NOT being bumped.** A
fresh clone therefore reproduces the **FROZEN BASELINE** numbers — *not* the v2/v2.1 results
below. The v2 and v2.1 runs were executed against a **temporary, uncommitted** submodule
pointer (and, for the final fix, against the live pipeline working tree). If a clone's output
disagrees with a v2.1 number here, **the clone is not wrong and the log is not wrong — they
are different pipelines.**

| Number in this log | Pipeline SHA | Reproduces from a fresh clone? |
|---|---|---|
| Layer 1 direct recall **75.4%** (ai4privacy) / **81.2%** (nemotron) | `cdc714a` `feasibility-v1` | **yes** — this is the pinned submodule |
| Stage 2c indirect **89.8%** (oblique corpus) | `cdc714a` `feasibility-v1` | **yes** |
| Long-document ingest: **timeout, 0 spans** | `cdc714a` `feasibility-v1` | **yes** |
| Long-document ingest: **completed, 111 spans, 232 s** | `f5dab81` (v2) | no — temporary pointer |
| v2 Layer 1 re-run **83.2%** / **88.8%** (dev) | `f5dab81` (v2) | no — temporary pointer |
| **Held-out 87.5% / 93.4%**, dev 86.6% / 94.6%, ID 99.3%, ADDRESS 85.7/89.1, precision 43.7% / 55.1% | **`3cb56cf` (tag `v2.1`)** | **no** — run against the live working tree |

To reproduce the v2.1 held-out result deliberately, point `vendor/pipeline` at `3cb56cf`
(tag `v2.1`) for that run only. **Do not commit that pointer**: the pinned baseline is what the
frozen-pipeline integrity claim rests on, and bumping it silently would make every earlier
number in this log unreproducible.

---

## Precision-cost audit — HELD-OUT sample, v2.1 (`3cb56cf`)

**Measurement only. No pattern and no detector logic was changed to produce this.** Every
`detect()` span on the 1,000-document held-out split of each corpus was attributed back to the
exact regex (or spaCy) that produced it, and marked FP if it overlaps no gold occurrence under
the frozen, type-agnostic scorer.

v2.1 bought recall (83.2% → 87.5% / 93.4%) and paid precision (51.3 → 43.7, 61.8 → 55.1). That
bill lands on a human reviewer, in units of highlights-to-dismiss. This is what it actually costs.

### Reviewer load per document

| | ai4privacy | nemotron |
|---|---|---|
| highlights/doc, median | 3 | 8 |
| highlights/doc, **worst case** | **45** | **38** |
| false positives/doc, median | 1 | 2 |
| false positives/doc, **worst case** | **32** | **22** |
| overall FP fraction | **53.0%** (1,566 / 2,957) | **34.4%** (2,955 / 8,581) |

The typical document is cheap: adjudicate 3–8 highlights, discard 1–2. The **tail** is the
problem — the worst ai4privacy document emits 45 highlights, 32 of them noise.

### Per-pattern cost, and what each pattern is the SOLE detector of

`ONLY-catch` = gold occurrences that pattern is the **only** detector of. A pattern with many
FPs and zero ONLY-catch is pure cost: deleting it would lose nothing the scorer can see.

| pattern | a4p spans / FP / FP-per-doc / ONLY | nem spans / FP / FP-per-doc / ONLY |
|---|---|---|
| spaCy NER | 1831 / 920 / 0.92 / **792** | 4509 / 1565 / 1.56 / **2602** |
| `id REFERENCE-CODE` *(new)* | 335 / 301 / 0.30 / **0** | 551 / 385 / 0.39 / 31 |
| `id long-digit-run (8+)` *(new)* | 191 / 179 / 0.18 / 8 | 473 / 348 / 0.35 / 61 |
| `id numeric-hyphen` | 104 / 42 / 0.04 / 14 | 432 / 123 / 0.12 / 118 |
| `id alpha-1hyphen (MRN-…)` *(new)* | — | 250 / 129 / 0.13 / 31 |
| `id alpha+6digits` | 20 / 20 / 0.02 / 0 | 197 / 153 / 0.15 / 40 |
| `id dotted-numeric` | 94 / 78 / 0.08 / 12 | 78 / 52 / 0.05 / 24 |
| `id hyphenated-code-groups` *(new)* | — | 111 / 29 / 0.03 / 35 |
| `id zero-padded` *(new)* | 24 / 21 / 0.02 / 1 | 96 / 52 / 0.05 / 12 |
| **`addr ZIP`** *(new)* | **92 / 5 / 0.01 / 35** | **98 / 33 / 0.03 / 36** |
| `addr street-line` *(new)* | 7 / 0 / 0.00 / 5 | 138 / 0 / 0.00 / 36 |
| `addr secondary-unit` *(new)* | 55 / 0 / 0.00 / 47 | 6 / 2 / 0.00 / 0 |
| `email` | 87 / 0 / 0.00 / 69 | 595 / 1 / 0.00 / 570 |
| `numeric-date` | 63 / 0 / 0.00 / 33 | 712 / 14 / 0.01 / 248 |
| `phone` (3 shapes) | 43 / 0 / 0.00 / 9 | 300 / 64 / 0.06 / 193 |

### CORRECTION: "ZIP is the big FP generator" was WRONG

`src/detectors.py` carried this comment on the ZIP pattern:

> *"the precision cost of five-digit collisions is accepted deliberately"* — and, in the commit
> message and in my own reporting, ZIP was named **"the big FP generator."**

**It is not.** ZIP is one of the *cheapest* patterns in the detector: **5 FPs across 1,000
ai4privacy documents (0.01/doc, 5.4% FP rate)** and **33 across 1,000 nemotron documents
(0.03/doc, 33.7%)** — while being the **sole detector of 71 gold occurrences** across the two
corpora. It pays for itself several times over. The claim was asserted from the *shape* of the
pattern (five bare digits *look* collision-prone) and was never measured. It is corrected in the
source comment as of this audit. **This is the second time in this project that a confident
claim about the regexes turned out to be wrong when measured** (the first: "bare digit runs are
an unreachable regex ceiling"). Assert nothing about precision that has not been counted.

### Finding 1 — ZIP STAYS

Cheap (0.01–0.03 FP/doc), high unique catch (71 gold occurrences it alone finds). Not a
candidate for removal. Under HIPAA Safe Harbor a postal code is an identifier regardless.

### Finding 2 — REFERENCE-CODE pattern: OPEN, do not cut

`\b(?=[A-Za-z0-9]*\d)(?=[A-Za-z0-9]*[A-Za-z])[A-Za-z0-9]{5,}\b` is the most expensive regex
in the detector, and the evidence is **split**:

* **ai4privacy: 335 spans, 301 FP (89.9%), ONLY-catch = 0.** On this corpus it is *pure cost* —
  every gold span it hits is already caught by something else.
* **nemotron: 551 spans, 385 FP (69.9%), ONLY-catch = 31.** Here it *does* buy irreplaceable
  recall — 31 gold occurrences nothing else finds — at ~12 wasted highlights per unique catch.

What it fires on: JWTs (`eyJhbGciOiJIUzI1NiIs…`, 8×), base64 blobs, crypto wallet addresses
(`0xaadff3fdb69…`), API-key-shaped strings, user-agent fragments (`Win64`), usernames
(`Linnea6`, `Sarah1995`), test-case labels (`TC001`, `RB001`).

Honest caveat cutting the other way: **several of those ARE identifiers a human would redact** —
the dataset gold simply never labelled them. So the 89.9% FP rate is an **upper bound** on real
reviewer noise. The **zero ONLY-catch on ai4privacy is not** an upper bound, though: it is a hard
statement that the pattern adds no coverage the scorer can see on that corpus.

**Status: OPEN. Not cut.** Cutting it is a free win on ai4privacy and a real recall loss on
nemotron; recall-first doctrine says a 31-occurrence loss needs a better reason than "it is
noisy." Revisit only with a reviewer-cost model that prices a missed identifier against a
dismissed highlight.

### Finding 3 (HEADLINE) — precision is a **NER** problem, not a regex problem

The six v2.1 regex additions are **not** the main source of reviewer noise:

| source of FPs | ai4privacy | nemotron |
|---|---|---|
| **spaCy NER** | **920 (59% of all FPs)**, 50.2% FP rate | **1,565 (53% of all FPs)**, 34.7% FP rate |
| all six v2.1 additions combined | 506 (32%) | 978 (33%) |
| pre-existing regexes | 140 (9%) | 412 (14%) |

spaCy NER produces **more than half of every false highlight a reviewer would see**, at a
**50.2% / 34.7% FP rate** — and it predates v2.1 entirely. The regex work made a bad precision
number *slightly* worse; it did not cause it. **The lever that actually moves reviewer load is
NER precision.** Any reviewer-aid UX that tries to reduce noise by pruning regexes is optimising
the smaller half of the problem.

Caveat on all FP counts here: the scorer is type-agnostic and the gold is the datasets' gold, so
"FP" means "touches nothing anyone labelled," not "wrong type" and not "not PII." These are
**upper bounds** on reviewer noise.

---

## NER precision fix — PROVENANCE OF THE RULES, written BEFORE held-out #2 is scored

**Read this before believing the next number.**

The ORG stop-list and the DATE relative-time filter were not derived from first principles in
a vacuum. Their vocabularies were built by **inspecting held-out #1's false positives**: the
precision-cost audit grouped every spaCy FP by entity label and printed the actual strings, and
I read them — `SSN`, `IP`, `CVV`, `IBAN`, `Mozilla/5.0`, `KHTML`, `Gecko`, `today`, `monthly`,
`30 days`. The rules are generalisations of what I saw there. **That is the definition of
tuning against a sample.**

Held-out #1 is therefore **spent for this question** and its numbers cannot referee this change.
That is not a defect in how it was used — a spent sample is *for* reading, and the audit is what
spent it — but it does mean any precision number quoted against held-out #1 after this point is
a number tuned on itself.

The chain, stated plainly:

| sample | status w.r.t. the NER fix | why |
|---|---|---|
| seed-42 (n=1000) | **DEV** — tuned on freely | spent long ago (the Layer 1 miss list) |
| held-out #1, seed 20260712 (n=1000) | **DEV** — the rules were READ OFF IT | scored once, then its FPs were inspected in the precision-cost audit |
| **held-out #2, seed 20260713 (n=1000)** | **SEALED REFEREE** | pre-registered in `55c5cdf`, drawn from the entity-level complement of both, **before** either filter was written |

The dev numbers (ai4privacy 44.8 → 49.5 precision, nemotron 64.7 → 67.3, recall flat) are
**not** independent evidence. They were measured on seed-42 rather than on held-out #1, which is
a genuinely different sample, so they are better than nothing — but the rule *categories* came
from held-out #1, so a favourable dev result was always somewhat likely.

**Held-out #2 is the only unbiased number this change will ever have.** It is scored exactly
once, immediately below. Whatever it says is the result. If it disappoints, that is the finding,
and no vocabulary is edited afterwards — editing the stop-list in response to held-out #2 would
spend held-out #2 exactly the way held-out #1 was spent, and there is no held-out #3.

### HELD-OUT #2 RESULT — scored once, `0b9c2cb`, n=1000/dataset

BEFORE = `bdc8649` (v2.1, no NER filters). AFTER = `0b9c2cb` (ORG stop-list + DATE
relative-time filter). Both run over the same sealed rows in the same pass, sharing one spaCy
pipeline, so the only difference between them is the filter.

| | recall | precision | spans | FP/doc |
|---|---|---|---|---|
| **ai4privacy** BEFORE | 86.1% | 48.5% | 2,864 | 1.48 |
| **ai4privacy** AFTER | **86.1%** | **53.0%** | 2,619 | 1.23 |
| delta | **+0.0** | **+4.5** | −245 | −0.24 |
| **nemotron** BEFORE | 90.5% | 60.9% | 8,324 | 3.25 |
| **nemotron** AFTER | **90.5%** | **64.1%** | 7,912 | 2.84 |
| delta | **+0.0** | **+3.2** | −412 | −0.41 |

**GOLD OCCURRENCES LOST: 0. On both corpora.** Not "few" — zero. Every per-type recall figure
is byte-identical before and after (NAME 79.8/89.7, ORG 96.2/71.7, LOCATION 93.6/81.2, ADDRESS
84.4/93.6, DATE 86.7/95.1, PHONE 84.7/96.4, EMAIL 100.0/99.8, ID 100.0/98.8). 657 false
highlights removed across 2,000 documents at no recall cost whatsoever.

The dev run had predicted two gold losses on nemotron; on held-out #2 there are none. The
filters generalise: they are removing a category, not a memorised list.

**ACCEPTED.** No vocabulary was edited after this number was seen. Held-out #2 is now SPENT and
joins dev.

#### The unwelcome part: held-out #1 was optimistic about v2.1's RECALL

Held-out #2 also re-measures the **unchanged** v2.1 detector on a fresh, never-seen sample —
the BEFORE column. It does not reproduce held-out #1:

| v2.1 recall | held-out #1 (seed 20260712) | held-out #2 (seed 20260713) | drift |
|---|---|---|---|
| ai4privacy | 87.5% | **86.1%** | **−1.4** |
| nemotron | 93.4% | **90.5%** | **−2.9** |

Same code, same scorer, two independent 1,000-document draws. Nothing was tuned between them.
This is sampling variance in a single 1,000-row draw, and it is the honest width of the error
bar on every single-sample recall number in this log — **±1.5 to ±3 points, not ±0.1.** The
v2.1 headline should be read as *"roughly 86–88% / 90–93%"*, not as 87.5% / 93.4%.

That cuts against my own earlier write-up, which reported held-out #1's figures as *the*
number. They were *a* number. Two draws is still not an error bar, but it is enough to know the
precision I was implying was fake. Any future recall claim in this project needs either
bootstrap confidence intervals or several draws — a single sealed sample proves the result is
not memorised, which is what it was for, but it does not pin the value.

---

## Bootstrap 95% confidence intervals — retiring the false-precision problem

**Method.** No new sample, no new inference, no Ollama. The three already-drawn samples (dev
seed-42, held-out #1, held-out #2 — all now spent) were re-tallied per document with the
current detector (`0b9c2cb`, NER filters in), then documents were resampled with replacement
(B=10,000, seed 20260714) and the pooled recall/precision recomputed per resample. 95% CI =
2.5th–97.5th percentiles. Point estimates here use one uniform occurrence-level tally (the
same one as the precision-cost audit and the held-out #2 run), so they can differ by a few
tenths from earlier harness-reported figures; the CI widths are the deliverable.

| sample | n | recall [95% CI] | precision [95% CI] |
|---|---|---|---|
| **ai4privacy** dev (seed-42) | 1000 | 87.0% [85.3, 88.8] | 49.5% [47.0, 52.1] |
| **ai4privacy** held-out #1 | 1000 | 88.0% [86.3, 89.6] | 51.8% [49.3, 54.3] |
| **ai4privacy** held-out #2 | 1000 | 86.1% [84.3, 87.8] | 53.0% [50.5, 55.4] |
| **ai4privacy POOLED** | **3000** | **87.0% [86.0, 88.0]** | **51.5% [50.0, 52.9]** |
| **nemotron** dev (seed-42) | 1000 | 91.9% [90.8, 93.0] | 67.3% [65.4, 69.1] |
| **nemotron** held-out #1 | 1000 | 90.8% [89.6, 91.9] | 68.5% [66.7, 70.2] |
| **nemotron** held-out #2 | 1000 | 90.5% [88.9, 91.9] | 64.1% [62.1, 66.1] |
| **nemotron POOLED** | **3000** | **91.1% [90.3, 91.8]** | **66.6% [65.5, 67.7]** |

**What this settles.**
- A single 1,000-document draw carries a recall CI of **±1.1 to ±1.8 points** and a precision
  CI of **±1.8 to ±2.6 points**. The 1.4 / 2.9-point drift observed between held-out #1 and #2
  sits exactly where these intervals say two independent draws can sit. Nothing was anomalous
  about either draw; the anomaly was reporting either one to a tenth of a point.
- **The going-forward numbers are the pooled rows**: ai4privacy **87.0% [86.0, 88.0]** recall /
  **51.5% [50.0, 52.9]** precision; nemotron **91.1% [90.3, 91.8]** / **66.6% [65.5, 67.7]**.
- Scope caveat: these CIs cover sampling variance *within* each corpus. They say nothing about
  corpus choice — the gap between ai4privacy and nemotron (4 recall points, 15 precision
  points) is far larger than any CI here, and which corpus resembles real interview
  transcripts remains the untested question it has always been.

---

## Reading these numbers against the fixed thresholds

The decision threshold was fixed before any measurement existed (`FINDINGS.md`): **direct
recall must be ≥95%.** In-house, on the 20 self-authored fixtures: 97.6% — PASS.

External, pooled across all three scored samples (n=3,000/dataset, current detector):
**ai4privacy 87.0% [86.0, 88.0]. Nemotron 91.1% [90.3, 91.8]. Both are below the bar,
and not by sampling noise** — the entire confidence interval sits under 95% in both cases.
No error bar rescues this.

**Why this is argued not to be a failure of the thesis.** The ≥95% threshold was set for a
specific job: direct identifiers in **spoken interview prose**, under Safe Harbor
conventions. Neither external corpus is that. ai4privacy is scrambled synthetic
template-fills; Nemotron is heavily structured markdown records — forms, tables, config
blocks. The Layer 1 read ("The read", above) already decomposed the external drop into two
piles: **Pile A**, architectural gaps that transfer to interview prose (the ID / ADDRESS /
DATE / PHONE coverage holes — since closed in v2.1, which is what moved the pooled numbers
from 75.4/81.2 to 87/91), and **Pile B**, domain-shift artifacts that do not transfer
(form-structure collapse on markdown records nobody speaks; geographically-incoherent
template scrambles that do not occur in prose). With Pile A closed, the residual shortfall
is concentrated where Pile B predicts: NER-dependent categories on template and form text —
NAME 79.8% on ai4privacy's scrambles versus 89.7% on Nemotron's more prose-like spans, while
the language-like categories (EMAIL, ID, PHONE at 96–100%) clear the bar comfortably. The
argument, stated plainly: the external corpora measure the pipeline on a domain it was never
built for, and the part of the failure that transfers to the target domain has been
identified and fixed, while the part that remains is largely an artifact of text shapes that
do not occur in spoken interviews.

**The honest consequence.** That is an argument, not a measurement. The record is:

- ≥95% has been cleared **in-house only**, on fixtures written by the same author who built
  the detector — exactly the authorship caveat this repo exists to distrust.
- ≥95% has **NOT been externally cleared on any corpus.** Not one.
- It **cannot** be cleared until the pipeline is measured on real interview transcripts —
  the domain the threshold was written for. That measurement **does not currently exist and
  is not scheduled.** No plausible-domain proxy has been identified, and no real-transcript
  gold labels are available or planned.

Until that measurement exists, the accurate one-sentence status of this project is:
*externally validated as substantially better than baseline on out-of-domain corpora, with
measured error bars; unvalidated at its own fixed threshold on the domain it is for.*
