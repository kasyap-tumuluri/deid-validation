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
- Schema mapping: `docs/SCHEMA_MAPPING.md` (written and committed before scoring).
- Dataset provenance/licenses/label classes: `docs/DATASETS.md`.
- Sample size + seed: _TBD — set with the user before the runner is written._

### Results
_Pending Checkpoint 1 approval of the schema mapping, then the runner._
