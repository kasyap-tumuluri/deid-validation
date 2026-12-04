# De-Identification Pipeline: External Validation

External, someone-else-labeled recall and precision measurements for the offline de-identification pipeline ([deid-pipeline](https://github.com/kasyap-tumuluri/deid-pipeline)).

The pipeline's original numbers (97.6% direct recall, 89.8% indirect recall) were measured on a small synthetic corpus that one person wrote and scored. This repository exists to test those numbers on data the author did not create.

## Rules

- **Frozen pipeline:** the pipeline is imported unchanged as a git submodule (`vendor/pipeline`) and is never tuned to the validation data. A low score is reported as a finding, not fixed.
- **Fixed method first:** the label-class schema mapping ([`docs/SCHEMA_MAPPING.md`](docs/SCHEMA_MAPPING.md)), the sample sizes, and the seeds are fixed before any score is seen.
- **Offline only:** public datasets are downloaded once and scored locally. Dataset text is never committed (see `.gitignore`) and never sent anywhere.

## Datasets

- [`ai4privacy/pii-masking-200k`](https://huggingface.co/datasets/ai4privacy/pii-masking-200k) (English)
- [`nvidia/Nemotron-PII`](https://huggingface.co/datasets/nvidia/Nemotron-PII)
- Further corpora used for indirect identifiers are listed with their provenance, licenses, and download dates in [`docs/DATASETS.md`](docs/DATASETS.md).

`data/holdout/*_manifest.json` records which rows were used for development and which were held out (row keys only, no text). This makes the sealed held-out split reproducible.

## Headline numbers

| Measurement | ai4privacy | Nemotron-PII |
| --- | --- | --- |
| Direct recall, frozen v1 pipeline | 75.4% | 81.2% |
| Direct recall, v2.1 on sealed held-out set (n=1,000 each) | 87.5% | 93.4% |

Two independent 1,000-document held-out draws differed by 1.4 and 2.9 points, so read every single-sample number as roughly ±1.5–3 points. The full log, including per-type breakdowns, miss patterns, and precision, is in [`VALIDATION_LOG.md`](VALIDATION_LOG.md).

## Setup

```bash
git clone --recurse-submodules https://github.com/kasyap-tumuluri/deid-validation
cd deid-validation
pip install -r requirements.txt -r vendor/pipeline/requirements.txt
pytest
```
