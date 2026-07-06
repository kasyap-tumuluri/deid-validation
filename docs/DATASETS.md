# DATASETS — External PII corpora for Layer 1 validation

Provenance, license, download date, and the **verbatim** label-class list for each
external dataset used to validate the frozen DIRECT detector. Datasets are downloaded
**once** (data at rest); their text is never sent anywhere during scoring (see
`CLAUDE.md`, ABSOLUTE RULE).

Download date (both): **2026-07-05**. Local cache: `data/hf_cache/` (git-ignored).

---

## 1. ai4privacy/pii-masking-200k

| Field | Value |
|-------|-------|
| Source | HuggingFace `ai4privacy/pii-masking-200k` |
| Publisher | Ai4Privacy |
| Gated / private | No / No |
| License | **Custom Ai4Privacy license** (NOT a standard OSI license). Verbatim head: *"The license depends on the nature of your business, you're given the right to use Ai4Privacy for your projects. Independent users and small businesses (3 staff maximum) can use Ai4Privacy's dataset and models in their product and solutions for free, and conditionally for commercial terms."* Full text: `LICENSE` / `license.md` in the repo. |
| Files | `english_pii_43k.jsonl`, `french_pii_62k.jsonl`, `german_pii_52k.jsonl`, `italian_pii_50k.jsonl`, `pii_class_counts.json`, `summary.json`, `LICENSE`, `README.md` |
| **Subset used** | `english_pii_43k.jsonl` only (detector is English `en_core_web_lg`). **43,501 rows, all with `privacy_mask`.** |
| Record schema | `source_text` (str), `privacy_mask` (list of `{start, end, label, value}`), `target_text`, `span_labels`, `mbert_text_tokens`, `mbert_bio_labels`, `id`, `language`, `set` |
| Span format | Character offsets in `privacy_mask` → directly usable by the frozen overlap scorer |

### Label classes — verbatim (56 PII classes; `language` is metadata, not a class)
```
ACCOUNTNAME, ACCOUNTNUMBER, AGE, AMOUNT, BIC, BITCOINADDRESS, BUILDINGNUMBER,
CITY, COMPANYNAME, COUNTY, CREDITCARDCVV, CREDITCARDISSUER, CREDITCARDNUMBER,
CURRENCY, CURRENCYCODE, CURRENCYNAME, CURRENCYSYMBOL, DATE, DOB, EMAIL,
ETHEREUMADDRESS, EYECOLOR, FIRSTNAME, GENDER, HEIGHT, IBAN, IP, IPV4, IPV6,
JOBAREA, JOBTITLE, JOBTYPE, LASTNAME, LITECOINADDRESS, MAC, MASKEDNUMBER,
MIDDLENAME, NEARBYGPSCOORDINATE, ORDINALDIRECTION, PASSWORD, PHONEIMEI,
PHONENUMBER, PIN, PREFIX, SECONDARYADDRESS, SEX, SSN, STATE, STREET, TIME,
URL, USERAGENT, USERNAME, VEHICLEVIN, VEHICLEVRM, ZIPCODE
```

---

## 2. nvidia/Nemotron-PII

| Field | Value |
|-------|-------|
| Source | HuggingFace `nvidia/Nemotron-PII` |
| Publisher | NVIDIA |
| Gated / private | No / No |
| License | **CC-BY-4.0** |
| Files | `data/train-00000-of-00001.parquet` (100,000 rows), `data/test-00000-of-00001.parquet` (100,000 rows) |
| Content | Synthetic documents across domains (e.g. `domain=Life`, `document_type="visa application"`); locale `us`; form-like / document text |
| Record schema | `uid`, `domain`, `document_type`, `document_description`, `document_format`, `locale`, `text` (str), `spans` (**JSON string** → list of `{start, end, text, label}`), `text_tagged` |
| Span format | `spans` is stored as a JSON-encoded string; parse to a list of char-offset dicts before scoring |

### Label classes — verbatim (55 classes; union over train+test)
```
account_number, age, api_key, bank_routing_number, biometric_identifier,
blood_type, certificate_license_number, city, company_name, coordinate, country,
county, credit_debit_card, customer_id, cvv, date, date_of_birth, date_time,
device_identifier, education_level, email, employee_id, employment_status,
fax_number, first_name, gender, health_plan_beneficiary_number, http_cookie,
ipv4, ipv6, language, last_name, license_plate, mac_address,
medical_record_number, national_id, occupation, password, phone_number, pin,
political_view, postcode, race_ethnicity, religious_belief, sexuality, ssn,
state, street_address, swift_bic, tax_id, time, unique_id, url, user_name,
vehicle_identifier
```

---

## Domain-shift note (a finding in advance, not a correction)
Both corpora are **business/structured/form-like** text (visa forms, transactional
records, contact blocks), **not spoken oral-history interview prose**. Layer 1
deliberately validates the DIRECT detector on this external, someone-else-labeled data
to kill the authorship caveat for direct PII. The domain gap between structured PII and
spoken narrative is expected to affect recall and is itself reported as a finding, not
tuned away. The indirect / spoken-prose differentiator is Layer 2 (real oral histories).

### License carry-over (Layer 1 → Stage 2)
- **ai4privacy/pii-masking-200k** is under a **custom Ai4Privacy license** permitting free
  use only for independent users / small teams (≤3 staff). **A re-review is required
  before any commercial use** of results or derived artifacts. This constraint carries
  into Stage 2 wherever Layer 1 numbers are cited.

---
---

# STAGE 2 — External corpora for the INDIRECT detector

Three external, someone-else-annotated corpora used to validate the frozen INDIRECT path
(`detect_indirect` rules + `detect_llm` local LLM, tag `feasibility-v1`). Same absolute
rule: downloaded **once** as data-at-rest under `data/` (git-ignored, never committed);
all inference is localhost Ollama; **no text leaves the machine**.

**Download date (all three): 2026-07-05.** Local paths under `data/` (git-ignored):
`data/tab/`, `data/wiki_bootstrap/`, `data/dialogpii/`.

**Excerpt rule (for `VALIDATION_LOG.md`):** quoted gold / miss / FP spans are trimmed to
the **identifier span itself** — no surrounding sentences. Full raw model outputs go to
`output/` (git-ignored), never the committed log. Each corpus section carries a one-line
source attribution.

---

## 3. TAB — Text Anonymization Benchmark (ECHR court cases)

| Field | Value |
|-------|-------|
| Source | github.com/NorskRegnesentral/text-anonymization-benchmark |
| Publisher | Norsk Regnesentral (Lison / Pilán et al.) |
| **License** | **MIT** — `data/tab/LICENSE.txt` present in clone. Verbatim: *"The MIT License (MIT) — Copyright (C) 2021-2026 Norsk Regnesentral. Permission is hereby granted, free of charge, to any person obtaining a copy of this software…"* |
| Paper citation | Pilán, Lison, Øvrelid, Papadopoulou, Sánchez, Batet, *"The Text Anonymization Benchmark (TAB): A Dedicated Corpus and Evaluation Framework for Text Anonymization"*, Computational Linguistics 48(4), 2022. |
| Files | `echr_train.json`, `echr_dev.json`, **`echr_test.json`** (used), `guidelines.md`, `evaluation.py` |
| Content | European Court of Human Rights case rulings; **third-person legal prose**; each doc names one `applicant` to anonymise. |
| Split used | **test split: 127 documents.** |

**On-disk schema (verified, not assumed):** top-level = JSON **list** of documents. Each doc:
```
doc_id, text (str, full document), dataset_type ("test"), quality_checked (list),
task ("Task: Annotate the document to anonymise the following person: <name>"),
meta {year, legal_branch, articles, countries, applicant},
annotations { "<annotatorN>": { "entity_mentions": [ {
    start_offset, end_offset,           # char offsets into `text` (document-global)
    span_text, entity_type, identifier_type,
    confidential_status, edit_type, entity_id, entity_mention_id } ] } }
```
- **`identifier_type` ∈ {DIRECT, QUASI, NO_MASK}** — counts (test split): DIRECT 1,612 / QUASI **19,197** / NO_MASK 9,732.
- **`entity_type` ∈ {PERSON, CODE, LOC, ORG, DEM, DATETIME, QUANTITY, MISC}** (`DEM` = demographic: ethnicity/descent, job/rank/education, physical description/diagnosis/age).
- **`confidential_status` ∈ {NOT_CONFIDENTIAL, ETHNIC, HEALTH, SEX, BELIEF, POLITICS}** (special-category flag).
- **Multi-annotator:** 2–10 annotators per doc (test-split distribution over 127 docs:
  {1:22, 2:34, 3:13, 4:6, 5:6, 6:11, 7:6, 8:12, 9:2, 10:15}); 12 distinct annotator ids.
- **Official metric** (`evaluation.py`): entity-level recall (an entity is masked only if
  **all** its mentions are), **micro-averaged over annotators**. We do **not** use this
  scorer — the frozen overlap scorer is span/value-level and type-agnostic (unit-mismatch
  caveat logged in `VALIDATION_LOG.md`).

Source attribution line for the log: *TAB (ECHR), Pilán et al. 2022, MIT, github.com/NorskRegnesentral/text-anonymization-benchmark.*

---

## 4. Wiki bios — bootstrapping-anonymization (Wikipedia biographies)

| Field | Value |
|-------|-------|
| Source | github.com/anthipapa/bootstrapping-anonymization → `text-anonymization/annotated_wikipedia.json` (mirror: github.com/anthipapa/textanonymization, **byte-identical**) |
| Publisher | Papadopoulou / Lison group (Norsk Regnesentral) |
| **License** | **NONE.** Neither `anthipapa/bootstrapping-anonymization` nor `anthipapa/textanonymization` contains a LICENSE file. → **LOCAL-EVALUATION-ONLY status** (see below). |
| Underlying text | Wikipedia biography summaries → **Wikipedia text is CC-BY-SA**; the **annotations** carry no explicit license. |
| Content | **Third-person** biographical summaries (553), same TAB-derived direct/quasi/no-mask span model. |
| Corpus used | **`annotated_wikipedia.json` — 553 bios.** (Sibling `wiki-replace/wiki_test.json` (100 docs, adds `generalized_text`) is a different derived set and is **not** used.) |

**On-disk schema (verified):** JSON **list** of 553 docs, each:
```
doc_id, text (str), dataset_type, task ("Task: Annotate this biographical text to
conceal the identity…"),
annotations { "<annotatorN>": { "entity_mentions": [ {start_offset, end_offset,
    span_text, entity_type, identifier_type, …} ] } }
```
- **`identifier_type`:** DIRECT 1,515 / QUASI **6,275** / NO_MASK 3,351.
- **`entity_type`:** PERSON, DEM, DATETIME, MISC, ORG, LOC, QUANTITY.
- **Annotators/doc:** 533 docs = 1 annotator, 20 docs = 2 annotators.

**LOCAL-EVALUATION-ONLY status (recorded per instruction):**
(a) no explicit annotation license exists in either repo;
(b) the underlying text is Wikipedia (**CC-BY-SA**);
(c) the corpus is used here **locally, for evaluation only, and is never redistributed**
(no corpus text or annotations are committed — `data/` is git-ignored);
(d) **a license-clarification email to the authors (Lison group, Norsk Regnesentral) is a
prerequisite for any future PUBLIC release** of anything containing their annotations
(scores, excerpted spans, derived artifacts). This restriction is on **redistribution**,
not on local scoring, so the Stage 2 run proceeds.

Source attribution line for the log: *Wiki bios (annotated_wikipedia.json), anthipapa/bootstrapping-anonymization, LOCAL-EVALUATION-ONLY (no annotation license; Wikipedia text CC-BY-SA).*

---

## 5. DialogPII — synthetic spoken-register dialogs + ASR transcripts

| Field | Value |
|-------|-------|
| Source | Zenodo record 20863452 |
| **DOI** | **10.5281/zenodo.20863452** — attribution that MUST accompany any published numbers. |
| **License** | **CC-BY-4.0** (confirmed on the Zenodo record at download time, 2026-07-05). |
| Title / authors | *"DialogPII — Multilingual Synthetic Dialogs and Transcripts Annotated for Personally Identifiable Information"*, Roland Roller, Vera Czehmann, Ibrahim Baroud, Lisa Raithel (published 2026-06-25). |
| Guidelines | `DialogPII_Annotation_Scheme_and_Guidelines.pdf` (in the record; schema builds on TAB, Pilán et al. 2022). |
| Content | **Synthetic spoken-register dialogs** — scenarios: anamnesis, triage, therapy, grouptherapy, police, billing, carinsurance, aidashboard. **Multi-speaker** (Person1/Person2/…). |
| Variants | **`dialogs/` = original written dialogs; `transcripts/` = ASR-derived transcripts.** Scored as **two separate runs**. |
| Subset used | **English (`EN/`) only** — original **147 dialogs**, ASR **147 dialogs** (8 scenario files × up to 20 dialogs; some scenarios <20). |

**On-disk schema (verified):** each scenario file = dict `{language, scenario, version,
dialogs}`. `dialogs` = list of `{chat_number, dialog:{turns}}`. Each **turn** =
`{speaker, text, annotations:[ {type, start, end, text} ]}`.
- **Offsets are TURN-LOCAL** (`turn.text[start:end] == span.text`; verified exact on all
  5,042 original / 5,046 ASR EN spans — **0 integrity failures**). The adapter must
  assemble a per-dialog document and shift turn-local offsets by each turn's start in the
  assembled text.
- **19 entity types** (original-EN counts): PERSON 1522, ORG 578, PERSON_SOCIAL_RELATION
  576, DATETIME 537, PROFESSION 467, LOC_CITY 257, CODE 219, QUANTITY 167, PRODUCT 156,
  PERSON_EMAIL 123, DATETIME_AGE 88, LOC_STREET 88, LOC_COUNTRY 86, CODE_PHONE 48,
  LOC_OTHER 43, LOC_HOUSENUMBER 41, LOC_ZIP 27, MISC 14, CODE_URL 5.
- **No `identifier_type` field** — every span is a typed entity (mask decision deferred to
  downstream steps, per the guidelines). Direct/quasi split is therefore assigned by our
  type→taxonomy mapping (`SCHEMA_MAPPING_STAGE2.md`), not by the corpus.
- **Category definitions (verbatim gist from the guidelines):** PROFESSION = "all
  professions, employment status and sociodemographic information (student, prisoner,
  retired)"; DATETIME_AGE = "all ages, only the number itself"; PERSON_SOCIAL_RELATION =
  "family members, partners, friends, professional relations (colleague/manager/boss)";
  LOC_COUNTRY = "includes origin, nationality, and languages"; MISC = "any other
  characteristic that could uniquely identify the individual." **There is no distinct
  ethnicity / religion / health-condition / life-event / community-size type.**

Source attribution line for the log: *DialogPII (EN), Roller/Czehmann/Baroud/Raithel, CC-BY-4.0, DOI 10.5281/zenodo.20863452.*

---

## Length audit (per corpus) — vs the frozen detector's 4096-token context

Assembled-document char lengths; token estimate ≈ chars ÷ 4 (English heuristic; the
`detect_llm` prompt adds ~330 tokens of system+example overhead). "Doc" for DialogPII = one
assembled dialog (turns joined). A doc is at risk of context truncation only if
prompt+text ≳ 4096 tokens (≈ text > ~3,800 tokens ≈ ~15,000 chars).

| Corpus | Docs | char min / median / p90 / max | est-tok median / max | Docs > ~3,800 tok |
|--------|:----:|:-----------------------------:|:--------------------:|:-----------------:|
| TAB (test) | 127 | 1,511 / 3,886 / 9,749 / 12,760 | 971 / 3,190 | **0** |
| Wiki bios | 553 | 56 / 318 / 1,087 / 3,248 | 79 / 812 | **0** |
| DialogPII EN original | 147 | 689 / 3,225 / 6,246 / 9,210 | 806 / 2,302 | **0** |
| DialogPII EN ASR | 147 | 690 / 3,266 / 6,210 / 9,159 | 816 / 2,289 | **0** |

**Finding:** with the ~330-token prompt overhead, **no document in any corpus exceeds the
4096-token context** — even TAB's longest (12,760 chars ≈ 3,190 est. tokens + overhead ≈
3,520 < 4,096). The chunking policy (`SCHEMA_MAPPING_STAGE2.md` §c) is defined for
integrity but is expected to **bind zero documents** in the proposed samples; the runner
still asserts per-document that prompt size stays within budget and chunks on the fixed
rule if any document ever exceeds it.
