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

[Phase 1](docs/project_foundation/phase_01_completion_report.md) is complete. [Problem Definition V1](docs/problem_definition.md) defines the prediction task. Phase 2 currently supports [offline single-page extraction](docs/data_collection/dc_02_single_page_extraction.md). The observed sample contained only used motorcycles. No trained model or prediction API is available.

## Setup and tests

From the repository root using Python 3.12 and a POSIX shell, run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

Development requirements include runtime dependencies. Mandatory tests work offline without private data. The local regression skips when the sample is absent. See the [repository guide](docs/project_foundation/task_00_repository_initialization.md) for setup details.

## Limitations

Asking prices cannot establish actual transaction prices or collateral liquidation values. DC-03 will assess governance and multi-page collection design. Automated collection and model training require verified permissions.
