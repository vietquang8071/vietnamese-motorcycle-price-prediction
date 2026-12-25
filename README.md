# Used Motorcycle Price Prediction

The active MVP estimates the observed price of a used motorcycle in India in INR using tabular data from Kaggle. Buyers and sellers are the intended users. The price stage and sampling frame are unknown. Historical Indian records cannot establish current values or predictive validity in Vietnam. See [Problem Definition V2](docs/problem_definition_v2.md) and the [roadmap](docs/roadmap.md).

## Acquire the dataset

Download **version 1** from the [approved Kaggle dataset](https://www.kaggle.com/datasets/ropali/used-bike-price-in-india/versions/1) using Download, then extract `bikes.csv`. From the repository root after setup, run

```bash
python -m src.data_collection.kaggle_motorcycles --input /path/to/bikes.csv
```

This offline command stores verified original bytes at `data/raw/kaggle/used_bikes_india/1/bikes.csv`. The [acquisition report](docs/data_collection/task_02_public_dataset_acquisition.md) links the manifest, profile and failure behavior.

## Clean the local release

TASK-03 is complete. Run from the repository root after acquisition.

```bash
python -m src.data_cleaning.motorcycles --input data/raw/kaggle/used_bikes_india/1/bikes.csv
```

The [cleaning pipeline](docs/data_cleaning/task_03_data_cleaning.md) preserves 7,857 audit records and produces 7,826 technically eligible records with positive prices. Keep the CSVs private. The [aggregate report](docs/data_cleaning/data_quality_report.json) records validation results. Training rights remain unresolved.

## Historical Vietnamese collection workflow

[Problem Definition V1](docs/problem_definition.md) and the [Phase 1 report](docs/project_foundation/phase_01_completion_report.md) preserve the Vietnamese listing project. No trained model or prediction API is available.

DC-03.1 through DC-03.6 are complete for the offline scope. [DC-03.3 — Collection Pipeline Design](docs/data_collection/dc_03_3_collection_design.md) documents the implemented workflow and links each milestone to its evidence. [DC-03.6 verification](docs/data_collection/dc_03_6_integration_verification.md) reproduced 110 observations and 100 distinct listing IDs from five saved pages. The [notebook](notebooks/02_multi_page_extraction.ipynb) requires those local snapshots.

DC-03.7.2 through DC-03.7.5 are complete for offline testing. The [acquisition pipeline](docs/data_collection/dc_03_7_4_acquisition_pipeline.md) connects the HTTP client to the offline collector through private snapshots. [End-to-end verification](docs/data_collection/dc_03_7_5_integration_verification.md) reproduced the offline results twice with mocked transport and no network access.

## Setup and tests

From the repository root using Python 3.12 and a POSIX shell, run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

Development requirements include runtime dependencies. Mandatory tests work offline without private data. Local regressions skip when their snapshots are absent. See the [repository guide](docs/project_foundation/task_00_repository_initialization.md) for setup details.

## Historical source restrictions

Asking prices cannot establish actual transaction prices or collateral liquidation values. DC-03 remains open. The [HTTP client](docs/data_collection/dc_03_7_3_http_client.md) blocks Chotot access pending [source permission review](docs/data_collection/dc_03_7_1_governance.md). Automated collection and model training each require verified permission.
