# TASK-02 — Public Dataset Acquisition

## Objective and source decision

Establish a reproducible zero-cost input for the India MVP. A static CSV permits offline verification and needs no crawler. The project owner's selected Kaggle identifier resolves to version 1 of **Used Bike Prices In India**, published by ropali and updated on 2021-10-11. Its archive contains one member, `bikes.csv`. The originally anticipated 32,648-record schema belongs outside this contract.

Kaggle's download CLI reported CC0-1.0 and its metadata labels the dataset “CC0: Public Domain”. CC0 permits copying, modifying and distributing material within the scope of the dedicator's rights. The publisher describes scraping an online portal. Upstream rights and the sampling methodology are unverified. Confirm training rights before modeling. Project approval to redistribute the raw file has not been granted. [Version 1](https://www.kaggle.com/datasets/ropali/used-bike-price-in-india/versions/1) · [Kaggle metadata](https://api.kaggle.com/v1/datasets/view/ropali/used-bike-price-in-india) · [CC0 deed](https://creativecommons.org/publicdomain/zero/1.0/)

## Reproduction

After repository setup, download version 1 from the link above and extract its CSV. Alternatively, with an available Kaggle CLI, the following downloads the current release. Ingestion verifies the pinned v1 digest and rejects drift. Run the Python command from the repository root. Only download requires network access.

```bash
kaggle datasets download -d ropali/used-bike-price-in-india -p /tmp/moto-kaggle
unzip /tmp/moto-kaggle/used-bike-price-in-india.zip bikes.csv -d /tmp/moto-kaggle
python -m src.data_collection.kaggle_motorcycles --input /tmp/moto-kaggle/bikes.csv
python -m pytest tests/ -v
```

```text
Downloaded Kaggle CSV
        |
        v
File and Schema Validation
        |
        v
Immutable Raw Data Storage
        |
        +--> SHA-256 Checksum
        +--> Dataset Manifest
        +--> Dataset Profile
        |
        v
TASK-03 Data Cleaning (planned)
```

The sole required CLI argument is the local input path. Read one byte snapshot, validate all CSV records and compute the digest before publishing. The [schema contract](kaggle_raw_schema_v1.md) separates structural errors from diagnostic findings. The raw path is recorded in the [manifest](manifests/used_bikes_india.json). A same-directory hard link atomically installs the staged raw bytes without replacing an existing path. Identical bytes reuse the raw file. Missing inputs, parse errors, drift and raw conflicts exit nonzero. Rerunning completes an interrupted report write. Each JSON report is replaced atomically. The UTC manifest time records local ingestion and may change on replay.

## Acquisition profile and verification

The [aggregate profile](manifests/used_bikes_india_profile.json) records 727,407 bytes, 7,857 records and eight columns. All rows are distinct on decoded source fields. Missing counts are 19 for location, 11 for mileage and 31 for power. All remaining columns have zero empty fields. Every price parses numerically. The range is INR 0–3,000,000, with 31 zeros and no negative prices. Zero-price meaning and physical vehicle identity are unknown.

Acceptance checks passed for approved-source acquisition, source/license evidence, observed schema, immutable storage, checksum, manifest, real profile, offline reproduction, deterministic statistics, conflict protection, Git exclusion, synthetic and historical regressions, and documented usage. Work ended at acquisition. Baseline was 202 passed and final was 212 passed, both with zero failures and skips. The default shell lacked a working pytest environment. Verification used an existing Python 3.12 environment with pandas 3.1.1. Two real runs produced the same profile checksum. Byte comparison with the archive member and Git ignore checks passed.

Recommended next task is TASK-03. Investigate the 31 zero targets and document rules for quantity strings, whitespace and missing fields in a derived dataset before making modeling choices.
