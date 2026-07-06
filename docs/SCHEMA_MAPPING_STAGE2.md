# SCHEMA_MAPPING_STAGE2 — Blind rubric for INDIRECT external validation

**Frozen and committed BEFORE any detector output exists** (same discipline as Layer 1's
`SCHEMA_MAPPING.md`). Every decision here is made from the corpora's **published
guidelines and on-disk schemas** (`docs/DATASETS.md`), not from any score. Decisions are
not revised to recover a number; a low number is a finding.

Scope: the frozen INDIRECT path only — `detect_indirect` (rules) and `detect_llm`
(llama3.1:8b, temp 0, `num_ctx=4096`), tag `feasibility-v1`, imported unchanged via
`pipeline_shim.py`. The frozen overlap scorer (`score(transcripts, detect_fn,
"indirect")`) is used as-is; recall is **type-agnostic** (any prediction overlapping a
gold's text = hit).

---

## What the detector actually targets (grounding the mapping)
`detect_llm` system prompt (frozen, verbatim scope): *"find INDIRECT / QUASI-IDENTIFIERS…
age; occupation or a distinctive role; ethnicity, nationality, religion, or tribe; a small
community's size; a rare health condition or disability; a unique life event;
generational/lineage facts; and any oddly specific detail…* **Do NOT** *return the
person's name, phone, email, or address (those are handled separately)."*

`detect_indirect` (rules) targets the same via: RARITY, AGE, LOCATION_SIZE, NORP
(ethnicity/religion), OCCUPATION (role frames + rank lexicon), GENERATION.

**Our indirect taxonomy** (the union of what the two detectors aim at): `AGE, OCCUPATION,
ETHNICITY, RELIGION, LOCATION_SIZE, HEALTH_CONDITION, LIFE_EVENT, GENERATION, RARITY,
OTHER_QUASI`. Names / dates / locations / phones / emails / codes are **out of scope** —
they are the DIRECT detector's job (Stage 1 / Layer 1), and the LLM prompt explicitly
disclaims them.

---

## ⚠️ Pre-registered confounds (logged in VALIDATION_LOG.md BEFORE scoring; never used to excuse a number)
1. **Speaker-framing mismatch (given).** The `detect_llm` prompt targets *"the speaker"*
   in an interview. **DialogPII** (spoken register, participants speaking in first person)
   matches this framing; **TAB** and **Wiki bios** are **third-person** narration, and TAB
   is **multi-person** (a court case about many parties). This mismatch is a known confound
   for the TAB/Wiki numbers.
2. **Taxonomy-breadth mismatch (measured).** TAB/Wiki `identifier_type=QUASI` is far
   broader than our detector's scope: of TAB's 19,197 QUASI spans, only **DEM+MISC = 1,454
   (8%)** are demographic/other-characteristic quasi the detector targets; the other 92%
   are DATETIME (9,531), PERSON (3,127), ORG (1,937), LOC (1,459), CODE (1,025), QUANTITY
   (664) — categories the LLM is told **not** to return. Wiki: DEM+MISC = **1,611/6,275
   (26%)**. Handled by the **dual-report** below (§a), not by silently narrowing gold.
3. **Taxonomy-coverage gap in DialogPII (measured).** DialogPII has **no** ethnicity /
   religion / health-condition / life-event / community-size entity type. Its only
   indirect-mappable types are DATETIME_AGE, PROFESSION, PERSON_SOCIAL_RELATION, MISC. So
   DialogPII tests mainly **AGE + OCCUPATION** recall in register-matched speech, not the
   full quasi taxonomy.
4. **Unit mismatch.** TAB/Wiki's official metric is **entity-level, micro-averaged over
   annotators**; our frozen scorer is **span/value-overlap, type-agnostic**. We use the
   frozen scorer (mandated), so our numbers are **not comparable** to TAB's published
   recall.

---

## a. INDIRECT GOLD DEFINITION (per corpus)

### TAB and Wiki bios (identical rule)
- **Candidate gold** = `entity_mentions` with `identifier_type == "QUASI"`.
  - `DIRECT` → **not** indirect gold (loaded as `category="direct"` so the scorer does not
    count a detector overlap with a direct name/date as a false positive; the DIRECT
    detector's job, not this stage's).
  - `NO_MASK` → **not loaded at all.** A prediction overlapping a NO_MASK entity is counted
    as a false positive (strict precision, lower bound — consistent with the Stage 2c
    "precision understated" caveat).
- **Dual-report over QUASI (the STATE-pattern from Layer 1 — one flag, two numbers, no
  hidden reconciliation):**
  1. **QUASI-all (faithful):** recall over **every** QUASI span. Corpus-faithful; heavily
     depressed by the 74–92% out-of-scope share (confound 2). Reported as-is.
  2. **QUASI-scoped (differentiator):** recall over QUASI spans whose `entity_type ∈ {DEM,
     MISC}` — the demographic / other-characteristic quasi the detector actually targets.
     This is the interpretable measure of the indirect differentiator.
  Plus a full **per-`entity_type` breakdown** so both are auditable.
- **OPEN DECISION FOR CHECKPOINT 1:** which of the two is the *headline*. Recommendation:
  headline **QUASI-scoped (DEM+MISC)**, with **QUASI-all** printed beside it as the
  faithful-but-confounded co-number. (Neither is hidden; this only chooses emphasis.)

### DialogPII (type → taxonomy mapping; no `identifier_type` field, so we assign it)
| Source type | → category | Justification |
|-------------|-----------|---------------|
| DATETIME_AGE | **INDIRECT** (AGE) | Age = core quasi-identifier the detector targets |
| PROFESSION | **INDIRECT** (OCCUPATION) | "professions, employment status, sociodemographic" = OCCUPATION scope |
| MISC | **INDIRECT** (OTHER_QUASI) | "any other characteristic that could uniquely identify" = OTHER_QUASI |
| PERSON_SOCIAL_RELATION | **INDIRECT (FLAGGED)** (OTHER_QUASI) | Family/social relations; borderline — adjacent to GENERATION/lineage but also covers colleague/boss. Largest quasi-ish type (576). **Dual-reported** with/without. |
| PERSON, PERSON_EMAIL | direct | Name / email = DIRECT detector's job |
| CODE, CODE_PHONE, CODE_URL | direct | Codes / phone / URL = DIRECT |
| LOC_STREET, LOC_HOUSENUMBER, LOC_CITY, LOC_ZIP, LOC_OTHER | direct | Address / place = DIRECT |
| LOC_COUNTRY | direct | Predominantly country location (DIRECT); the conflated nationality/language minority is inseparable at type level → ethnicity/nationality is **not cleanly testable** in DialogPII (a finding, not a fix) |
| ORG | direct | Organisation = DIRECT-adjacent |
| DATETIME | direct | Calendar date/time = DIRECT |
| PRODUCT | direct (non-gold) | Medication / insurance / device model — not a personal quasi-identifier; loaded non-indirect so overlaps aren't FPs |
| QUANTITY | direct (non-gold) | Percentages / money / enumerations — not a personal identifier |

- **Indirect gold (DialogPII)** = {DATETIME_AGE, PROFESSION, MISC} (+ PERSON_SOCIAL_RELATION
  in the "with-relations" variant). Everything else is loaded as `category="direct"` for
  precision protection (a prediction overlapping any annotated entity is not an FP).
- **Dual-report:** recall **without** PERSON_SOCIAL_RELATION (headline) and **with** it.
- **OPEN DECISION FOR CHECKPOINT 1:** whether PERSON_SOCIAL_RELATION counts as indirect gold.
  Recommendation: **headline without it** (it is not squarely in the detector's target
  taxonomy), report **with it** beside.

---

## b. TAB ANNOTATOR POLICY (one rule)
TAB provides **no single designated gold** — `evaluation.py` micro-averages over
annotators. Since our frozen scorer takes one gold set per document, we fix:

- **UNION across annotators.** A span is indirect gold if **any** annotator marked that
  value QUASI (in scope per §a) in that document. (Applied to Wiki identically for the 20
  two-annotator docs.)
- **Recall consequence (stated up front):** union **maximises the denominator** → it is
  the **hardest** recall bar and yields the **most conservative (lowest)** recall estimate,
  because it includes every span even a single annotator found re-identifying, including
  idiosyncratic one-annotator calls. This biases our reported recall **downward** — the
  honest, non-score-chasing direction. (Intersection would shrink the denominator and
  flatter recall; rejected.)
- De-dup (§d) then collapses identical values across annotators to one gold, so union does
  not double-count a value two annotators both flagged.

---

## c. CHUNKING POLICY (one fixed harness rule, applied identically everywhere)
- **Budget:** if a document's assembled text exceeds **12,000 characters**, split it into
  contiguous chunks of ≤12,000 chars on the **nearest paragraph/turn boundary** at or
  before the budget (never mid-sentence). 12,000 chars ≈ 3,000 est. tokens + ~330 prompt
  overhead ≈ 3,330 < 4,096, safe under any reasonable tokens/char ratio.
- Run the frozen detector **per chunk**; **merge** predicted spans back to document offsets
  by adding each chunk's start offset. Gold offsets are unchanged (document-global for
  TAB/Wiki; assembled-document for DialogPII).
- **No per-document improvisation** — the same char budget and boundary rule apply to every
  document in every corpus.
- **Expected to bind zero documents** in the proposed samples (length audit: max doc =
  TAB 12,760 chars → exactly one doc would split into two; all others are under budget).
  The runner still asserts the budget per document and chunks if ever exceeded, so a future
  larger sample can never silently truncate.

---

## d. DE-DUP (Layer 1 convention, within-document only)
- Identical span **value** within one document = **one gold**, carrying the **set** of
  source classes it appeared under (TAB/Wiki: the set of `entity_type`s and annotators;
  DialogPII: the set of source `type`s). Never de-dup across documents.
- Representative type for reporting = the first in a fixed taxonomy order (deterministic),
  exactly as Layer 1's runner did.
- The runner logs **pre-dedup (mapped occurrences)** and **post-dedup (distinct values)**
  denominators per corpus, so the de-dup delta is visible.

---

## e. SAMPLING (one draw, fixed seed, sizes fixed before scoring)

| Corpus | Pool | Proposed sample | Seed | Runs | Est. `detect_llm` runtime* |
|--------|------|-----------------|:----:|------|----------------------------|
| TAB | 127 (official test split) | **100 docs** | 42 | 1 | ~40–70 min (long legal docs, ~22–40 s/doc) |
| Wiki bios | 553 | **200 docs** | 42 | 1 | ~25–30 min (short, ~8 s/doc) |
| DialogPII EN | 147 orig + 147 ASR | **full subset, both variants** | — (full) | 2 (orig, ASR scored separately) | ~70 min (~14 s/doc × 294) |

\* Measured on this machine: TAB(3,052 ch)=21.9 s, Wiki(766 ch)=8.6 s, Dialog(3,794 ch)=13.6 s.
**Total ≈ 594 `detect_llm` inferences ≈ ~2.5–3 h wall-clock.** `detect_indirect` (rules) is
effectively instant. If the TAB estimate is impractical, a smaller pre-registered TAB
sample (e.g. 50) can be set **now, at the checkpoint** — never after seeing a score.

- **Single draw, no peek-then-extend** (Layer 1 rule). Seeded with Python `random.Random(42)`.
- **OPEN DECISION FOR CHECKPOINT 1:** confirm or amend the three sample sizes.

---

## f. INTEGRITY GUARD (assert before scoring, fail loudly)
- Every extracted gold's `value` must be an **exact substring** of its assembled document
  at the recorded (offset-shifted) position — reusing the frozen
  `assert_spans_are_substrings` contract. If any gold fails, the run **aborts** (a
  label/offset artifact must never masquerade as a detector miss).
- Additionally assert, per document, that `prompt_overhead + len(chunk_text)` stays within
  the 4,096-token budget before calling the detector (chunking §c triggers otherwise).
- Non-substring golds after offset shifting are a bug in the adapter, **not** dropped
  silently — unlike Layer 1's tolerated non-substring drops, here offsets are provided and
  must reconstruct exactly (verified: TAB/Wiki document-global, DialogPII turn-local, 0
  failures in the audit).

---

## Reporting shape (matches Stage 2b/2c)
Per corpus and per variant (DialogPII original vs ASR separately), the log records:
recall + precision, **per-type breakdown with raw counts** (e.g. 12/14), sample size +
seed, pre/post-dedup denominators, misses and false positives (identifier spans only, per
the excerpt rule), and **rules (`detect_indirect`) vs LLM (`detect_llm`) side by side**.
Caveats printed per corpus: recall is type-agnostic (**upper bound** on correct-type
detection); precision is **understated** where gold does not enumerate every real quasi
(and where NO_MASK overlaps are counted as FPs).
