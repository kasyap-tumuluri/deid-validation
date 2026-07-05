# SCHEMA_MAPPING — External label classes → frozen pipeline direct types

**Frozen and committed BEFORE any scoring** (method rule 1, `CLAUDE.md`). Every source
label class maps to exactly one pipeline DIRECT type or to `EXCLUDED`, each with a
one-line justification. These decisions are made blind — before seeing their effect on
recall — and are not revised to recover a number.

> ## Amendments (2026-07-05, post-Checkpoint-1 review — before any score existed)
> Three deltas from the version first submitted, all decided before scoring:
> 1. **STATE → LOCATION, dual-reported.** The feasibility numbers were earned under a
>    convention where bare US states are **not** gold (HIPAA Safe Harbor keeps state).
>    Scoring STATE as gold would grade the frozen pipeline on a stricter rubric than the
>    one it was built and reported against — and, because spaCy tags most states as
>    `GPE`→`LOCATION`, it distorts in **both** directions (some false misses, some free
>    hits). So STATE stays mapped to LOCATION but the runner reports the headline recall
>    **two ways — with STATE in the denominator (dataset rubric) and with it removed
>    (pipeline's own rubric)** — plus STATE-alone recall. One flag, two numbers, no hidden
>    reconciliation.
> 2. **employee_id → ID** (was EXCLUDED). Badge/employee numbers do surface in oral
>    histories, and the frozen ID regex is built for hyphenated record shapes — the
>    feasibility corpus scored exactly these (`44-2201-9` t06, `ACP-778-2231` t10).
>    Excluding them would let Layer 1 dodge a capability the detector claims.
> 3. **certificate_license_number → ID** (was EXCLUDED). Same reasoning: license/service
>    numbers are cited in interviews and match the ID detector's declared shape-based scope.
>
> `customer_id` and `fax_number` remain EXCLUDED (business-transaction context; fax is
> near-dead in spoken interviews). Everything else is unchanged from the submitted version.

## Pipeline direct types (what `detect` actually emits)
Grounded in `vendor/pipeline/src/detectors.py` (frozen), not assumed:

| Type | Detector source |
|------|-----------------|
| `NAME` | spaCy `PERSON` |
| `ORG` | spaCy `ORG` |
| `LOCATION` | spaCy `GPE`, `LOC` |
| `ADDRESS` | spaCy `FAC` **only** (no street/zip regex) |
| `DATE` | spaCy `DATE`, minus bare 4-digit years (HIPAA Safe Harbor) |
| `PHONE` | regex, **US format** `(NNN) NNN-NNNN` / `NNN-NNN-NNNN` |
| `EMAIL` | regex, standard address |
| `ID` | **structural** regex only: `US Patent N,NNN`; alpha-prefix + hyphenated digit groups (`ACP-778-2231`); ≥2 hyphenated digit groups (`44-2201-9`, `123-45-6789`) |

## Include / exclude criteria (applied uniformly, decided blind)
1. **Direct-only scope.** Layer 1 tests the DIRECT detector. **Every indirect /
   quasi-identifier class is EXCLUDED and deferred to Layer 2** — regardless of whether
   the detector might incidentally catch it. (age, gender, sex, race/ethnicity, religion,
   politics, sexuality, occupation/job*, education, employment status, height, eye color,
   blood type, spoken language, biometrics.)
2. **Occurrence-in-interview criterion.** A class is EXCLUDED if it **cannot plausibly
   appear, spoken, in an oral-history interview transcript** — even if it maps cleanly to
   a type. This keeps the recall estimate honest for the target domain in *both*
   directions (it neither pads nor trims the denominator to favor a number).
3. **Structured identifiers.** Map to `ID` the **government / medical / record**
   identifiers a narrator might reference about themselves — incl. **employer/professional
   record numbers actually cited in interviews** (SSN, national ID, tax ID, medical record
   number, health-plan beneficiary number, employee/badge number, certificate/license
   number). EXCLUDE **financial-account, payment-card, credential, device, network, crypto,
   and business-transaction** identifiers as structured fields not spoken in narrative
   (account/routing numbers, cards, CVV/PIN, passwords, API keys, MAC/IP, VIN/plate,
   customer_id, fax).
4. **Report as-is.** Where a mapped class is one the detector structurally under-covers
   (e.g. granular ADDRESS components, non-US phone formats, un-hyphenated IDs), it is
   still mapped and the miss is reported as a finding — never excluded to hide it.

---

## Dataset 1 — ai4privacy/pii-masking-200k (56 classes → 17 mapped, 39 EXCLUDED)

| Source class | → | Justification |
|--------------|---|---------------|
| FIRSTNAME | NAME | Personal given name |
| LASTNAME | NAME | Personal surname |
| MIDDLENAME | NAME | Personal middle name |
| PREFIX | NAME | Honorific/title, part of a personal name (boundary note below) |
| COMPANYNAME | ORG | Organization name |
| CITY | LOCATION | Populated place (GPE) |
| COUNTY | LOCATION | Administrative area (GPE) |
| STATE | LOCATION | Administrative area (GPE); **dual-reported** (with/without STATE in denominator) — see amendment 1 & boundary note 3 |
| BUILDINGNUMBER | ADDRESS | Street-address component |
| STREET | ADDRESS | Street name, address component |
| SECONDARYADDRESS | ADDRESS | Apt/suite, address component |
| ZIPCODE | ADDRESS | Postal code, address component |
| DATE | DATE | Calendar date |
| DOB | DATE | Date of birth = calendar date |
| PHONENUMBER | PHONE | Telephone number |
| EMAIL | EMAIL | Email address |
| SSN | ID | Government identifier (structural) |
| AGE | EXCLUDED | Quasi-identifier — Layer 2 |
| GENDER | EXCLUDED | Quasi-identifier — Layer 2 |
| SEX | EXCLUDED | Quasi-identifier — Layer 2 |
| EYECOLOR | EXCLUDED | Physical descriptor / quasi-identifier — Layer 2 |
| HEIGHT | EXCLUDED | Physical descriptor / quasi-identifier — Layer 2 |
| JOBAREA | EXCLUDED | Occupational field / quasi-identifier — Layer 2 |
| JOBTITLE | EXCLUDED | Occupation / quasi-identifier — Layer 2 |
| JOBTYPE | EXCLUDED | Occupation / quasi-identifier — Layer 2 |
| ACCOUNTNAME | EXCLUDED | Account credential; not spoken in oral history |
| ACCOUNTNUMBER | EXCLUDED | Financial account number; structured field, not spoken |
| AMOUNT | EXCLUDED | Monetary amount; not a personal identifier |
| BIC | EXCLUDED | Bank SWIFT/BIC code; structured financial field, not spoken |
| IBAN | EXCLUDED | International bank account number; structured field, not spoken |
| CREDITCARDCVV | EXCLUDED | Card security code; credential, not spoken |
| CREDITCARDISSUER | EXCLUDED | Payment-card issuer brand; not an individual identifier |
| CREDITCARDNUMBER | EXCLUDED | Card number; financial credential, not spoken |
| CURRENCY | EXCLUDED | Currency denomination; not a personal identifier |
| CURRENCYCODE | EXCLUDED | Currency code; not a personal identifier |
| CURRENCYNAME | EXCLUDED | Currency name; not a personal identifier |
| CURRENCYSYMBOL | EXCLUDED | Currency symbol; not a personal identifier |
| BITCOINADDRESS | EXCLUDED | Crypto wallet address; not spoken |
| ETHEREUMADDRESS | EXCLUDED | Crypto wallet address; not spoken |
| LITECOINADDRESS | EXCLUDED | Crypto wallet address; not spoken |
| IP | EXCLUDED | Network address; not spoken |
| IPV4 | EXCLUDED | Network address; not spoken |
| IPV6 | EXCLUDED | Network address; not spoken |
| MAC | EXCLUDED | Hardware MAC address; not spoken |
| USERAGENT | EXCLUDED | Browser user-agent string; not spoken |
| URL | EXCLUDED | Web URL; not spoken in oral-history narrative |
| USERNAME | EXCLUDED | Online handle; credential-like, not spoken |
| PASSWORD | EXCLUDED | Credential; not spoken |
| PIN | EXCLUDED | Credential; not spoken |
| PHONEIMEI | EXCLUDED | Device IMEI; structured identifier, not spoken |
| MASKEDNUMBER | EXCLUDED | Masked/redacted number placeholder; not a spoken identifier |
| NEARBYGPSCOORDINATE | EXCLUDED | GPS coordinate literal; not spoken in narrative |
| ORDINALDIRECTION | EXCLUDED | Compass direction; not a personal identifier |
| VEHICLEVIN | EXCLUDED | Vehicle VIN; structured identifier, not spoken |
| VEHICLEVRM | EXCLUDED | Vehicle registration plate; not spoken |
| TIME | EXCLUDED | Clock time; not a HIPAA direct identifier; detector targets calendar DATE |

---

## Dataset 2 — nvidia/Nemotron-PII (55 classes → 21 mapped, 34 EXCLUDED)

| Source class | → | Justification |
|--------------|---|---------------|
| first_name | NAME | Personal given name |
| last_name | NAME | Personal surname |
| company_name | ORG | Organization name |
| city | LOCATION | Populated place (GPE) |
| county | LOCATION | Administrative area (GPE) |
| state | LOCATION | Administrative area (GPE); **dual-reported** (with/without STATE in denominator) — see amendment 1 & boundary note 3 |
| country | LOCATION | Nation (GPE) |
| street_address | ADDRESS | Full street address |
| postcode | ADDRESS | Postal code, address component |
| date | DATE | Calendar date |
| date_of_birth | DATE | Date of birth = calendar date |
| date_time | DATE | Contains a calendar date (clock component ignored) |
| phone_number | PHONE | Telephone number |
| email | EMAIL | Email address |
| ssn | ID | Government identifier (structural) |
| national_id | ID | Government identifier (structural) |
| tax_id | ID | Government/tax identifier (structural) |
| medical_record_number | ID | Medical record identifier (structural) |
| health_plan_beneficiary_number | ID | Health-plan identifier (structural) |
| employee_id | ID | Employer/badge record number; cited in interviews, matches ID shape scope (amendment 2) |
| certificate_license_number | ID | License/certificate record number; cited in interviews, matches ID shape scope (amendment 3) |
| age | EXCLUDED | Quasi-identifier — Layer 2 |
| gender | EXCLUDED | Quasi-identifier — Layer 2 |
| sexuality | EXCLUDED | Quasi-identifier — Layer 2 |
| race_ethnicity | EXCLUDED | Quasi-identifier — Layer 2 |
| religious_belief | EXCLUDED | Quasi-identifier — Layer 2 |
| political_view | EXCLUDED | Quasi-identifier — Layer 2 |
| occupation | EXCLUDED | Occupation / quasi-identifier — Layer 2 |
| education_level | EXCLUDED | Quasi-identifier — Layer 2 |
| employment_status | EXCLUDED | Quasi-identifier — Layer 2 |
| blood_type | EXCLUDED | Health quasi-identifier — Layer 2 |
| language | EXCLUDED | Spoken/written language; quasi-identifier — Layer 2 |
| biometric_identifier | EXCLUDED | Biometric; not spoken in narrative |
| account_number | EXCLUDED | Financial account number; not spoken |
| bank_routing_number | EXCLUDED | Financial routing number; not spoken |
| credit_debit_card | EXCLUDED | Payment-card number; financial credential, not spoken |
| cvv | EXCLUDED | Card security code; credential, not spoken |
| swift_bic | EXCLUDED | Bank SWIFT/BIC code; structured financial field, not spoken |
| pin | EXCLUDED | Credential; not spoken |
| password | EXCLUDED | Credential; not spoken |
| api_key | EXCLUDED | Credential; not spoken |
| http_cookie | EXCLUDED | Web credential/token; not spoken |
| mac_address | EXCLUDED | Hardware MAC address; not spoken |
| ipv4 | EXCLUDED | Network address; not spoken |
| ipv6 | EXCLUDED | Network address; not spoken |
| device_identifier | EXCLUDED | Device identifier; structured field, not spoken |
| coordinate | EXCLUDED | GPS coordinate literal; not spoken in narrative |
| url | EXCLUDED | Web URL; not spoken in oral-history narrative |
| user_name | EXCLUDED | Online handle; credential-like, not spoken |
| customer_id | EXCLUDED | Business-transaction identifier; not spoken |
| unique_id | EXCLUDED | Opaque system identifier; not spoken |
| vehicle_identifier | EXCLUDED | Vehicle VIN; structured identifier, not spoken |
| license_plate | EXCLUDED | Vehicle registration plate; not spoken |
| fax_number | EXCLUDED | Business fax contact artifact; not narrated in oral history |
| time | EXCLUDED | Clock time; not a HIPAA direct identifier; detector targets calendar DATE |

---

## Boundary & convention notes (verify on the 10 hand-checked examples before the full run)
These are where source and detector span conventions differ; the scorer is
overlap-based, but alignment must be confirmed, not assumed (method rule 3):

1. **Name split.** Source labels `FIRSTNAME`/`LASTNAME`/`MIDDLENAME`/`PREFIX` as separate
   spans; spaCy emits one `PERSON` span often excluding the title. Overlap scoring should
   credit each source name-part that the PERSON span overlaps — confirm on examples.
2. **PREFIX/title.** A standalone `Mr.`/`Dr.` gold span may have no overlapping detection;
   watch for it deflating NAME recall. Reported as a boundary finding if so.
3. **STATE (Safe Harbor) — dual-reported.** The feasibility corpus did **not** count bare
   US states as gold; these datasets **do**. Grading the frozen pipeline on the stricter
   rubric would mix a definitional gap into "domain shift", and (since spaCy emits states
   as `GPE`→`LOCATION`) distorts recall in both directions. The runner therefore reports
   headline recall **with** and **without** STATE golds, plus STATE-alone recall. The
   apples-to-apples number (STATE removed) is the one comparable to the feasibility result.
4. **ADDRESS components.** ai4privacy splits addresses into BUILDINGNUMBER/STREET/
   SECONDARYADDRESS/ZIPCODE; the detector has **no address regex** (ADDRESS = spaCy `FAC`
   only). Expect low ADDRESS recall — a real coverage finding, mapped and reported, not
   excluded.
5. **ID shape dependence.** The ID regex is structural (hyphenated digit groups). IDs
   formatted without hyphens (e.g. a 9-digit SSN, plain account-style numbers) will be
   missed. Mapped and reported as a finding.
6. **PHONE format.** The PHONE regex is US-format; international/other formats will be
   missed. Nemotron's test split is 50% `intl` (non-US identifier formats), so this
   finding will show; the runner records the us/intl split of the drawn sample so the
   PHONE number is interpretable.

## Deferred to Layer 2 (indirect/quasi) — not scored here
All quasi-identifier classes above (age, gender, sex, race/ethnicity, religion, politics,
sexuality, occupation/job*, education, employment status, height, eye color, blood type,
language, biometrics) are the differentiator tested on real oral histories in Layer 2.
