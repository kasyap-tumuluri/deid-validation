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

**Headline finding.** External direct recall is **75.4% (ai4privacy) / 81.2% (Nemotron)** —
far below the feasibility test's **97.6%** and the frozen **≥95%** direct bar. The
someone-else-labeled external number does **not** reproduce the in-house result. Part of
the gap is domain shift (both corpora are structured/form/business text, not spoken
interview prose — a pre-registered expectation), but the specific coverage gaps below are
architectural and would hold in any domain. **This is a finding, logged, not fixed.**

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

### CHECKPOINT 2 — reported, awaiting read. No pipeline changes proposed or made.
