# Vietnamese Motorcycle Price Prediction

This project aims to help motorcycle buyers and sellers in Vietnam compare advertised asking prices. The proposed system uses supervised tabular regression to estimate `listing_price` in Vietnamese dong (VND) for one listing. New and used motorcycles are in scope, subject to pilot data quality and coverage.

## Objectives

- Collect motorcycle listings from approved sources.
- Build a reproducible data processing pipeline.
- Perform exploratory data analysis and statistical analysis.
- Develop and evaluate machine learning models.
- Investigate factors associated with motorcycle prices.

## Project Roadmap

The [five-phase roadmap](docs/roadmap.md) covers Project Foundation, Data Engineering, Data Analysis, Machine Learning and Production.

## Project Status

[Phase 1](docs/project_foundation/phase_01_completion_report.md) is complete. [Problem Definition V1](docs/problem_definition.md) defines the prediction task. Phase 2 supports [offline multi-page collection](docs/data_collection/dc_03_5_offline_collection.md), including per-page validation and intra-batch deduplication. No trained model or prediction API is available.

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

## Limitations

Asking prices cannot establish actual transaction prices or collateral liquidation values. DC-03 remains open. The [HTTP client](docs/data_collection/dc_03_7_3_http_client.md) blocks Chotot access pending [source permission review](docs/data_collection/dc_03_7_1_governance.md). Automated collection and model training each require verified permission.
