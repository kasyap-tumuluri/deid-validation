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
