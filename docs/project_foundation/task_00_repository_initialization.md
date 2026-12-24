# TASK-00 — Repository Initialization

**Completed for Phase 1.** The objective is a maintainable, reproducible foundation for an end-to-end data science project.

## Repository and architecture

[Vietnamese Motorcycle Price Prediction](https://github.com/vietquang8071/vietnamese-motorcycle-price-prediction) aims to help buyers and sellers estimate advertised motorcycle prices in Vietnam. The current Python implementation extracts one saved page using Beautiful Soup, standard-library JSON parsing and pandas.

| Existing component | Responsibility |
|---|---|
| [README](../../README.md) and [AGENTS.md](../../AGENTS.md) | Project entry point and development rules |
| [src/data_collection/chotot.py](../../src/data_collection/chotot.py) | Validate embedded JSON, combine normal and sticky listings and project 26 ordered fields |
| [check_extraction.py](../../check_extraction.py) | Manual inspection using a private local HTML sample |
| [Exploration notebook](../../notebooks/01_data_extractions.ipynb) | Discovery and initial validation with saved outputs |
| [tests](../../tests/) | Shared synthetic fixtures, unit tests, integration tests and optional snapshot regression |
| [docs](../) | Problem definition, roadmap, foundation records and collection reports |
| `data/raw/`, `data/interim/`, `data/processed/` | Tracked placeholders for separate dataset stages |
| `configs/`, `reports/` | Placeholders for future configuration and generated reports |

Automated acquisition, cleaning, training, deployment and artifact versioning remain planned. See the [roadmap](../roadmap.md) for dependencies.

## Development environment

Python 3.12.16 was used in the [DC-02 verification](../data_collection/dc_02_single_page_extraction.md). No minimum version or lockfile is declared. Use Python 3.12 with pip and venv to approximate that environment. These commands use a POSIX shell.

```bash
git clone https://github.com/vietquang8071/vietnamese-motorcycle-price-prediction.git
cd vietnamese-motorcycle-price-prediction
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

Run from a checkout containing the extraction module. The [development requirements](../../requirements-dev.txt) include the [runtime requirements](../../requirements.txt) plus pytest and coverage, so developers can omit the first install command. Jupyter requires a separate notebook environment. Mandatory tests use synthetic inputs offline. The optional regression skips when `data/raw/chotot_listing_sample.html` is absent.

## Development workflow

Follow [AGENTS.md](../../AGENTS.md) and any narrower instructions. Inspect the working tree and applicable specification, plan one task, then implement, verify and document it. Use task branches such as `feat/dc-02-single-page-extraction` and focused Conventional Commits such as `test(data-collection): verify empty page schema`. Confirm the integration branch before proposing a merge.

Review the diff for scope, interface changes, leakage, sensitive outputs and test evidence. Record decisions and limitations in the relevant report. Agents preserve user changes, report blockers and require explicit requests for Git publication. No enforced review policy or automated CI run is assumed.

## Data and artifact management

Keep source snapshots immutable. Write intermediate transformations to interim storage and validated outputs to processed storage. Preserve missing values and duplicates during extraction. Record source, collection time and version where available.

[.gitignore](../../.gitignore) excludes contents of the three dataset directories except placeholders, plus `.env`, Python environments and caches, notebook checkpoints, logs, `.pkl` and `.joblib` files. Review other formats and notebook outputs manually. Exclude credentials, seller contact details, precise addresses and sensitive HTML. Confirm rights before redistribution. Future dataset and model releases should identify their input versions, transformations and evaluation evidence.

## Acceptance and completion

| Criterion | Verified evidence | Result |
|---|---|---|
| Repository initialized | Git history and configured origin | Met |
| Structure established | Source, tests, notebook, docs and placeholders above | Met |
| Dependency management | Two pip requirements files | Met |
| Basic workflow | Branch, commit and review guidance | Met |
| Testing infrastructure | Executable pytest suite and documented offline results | Met |
| Agent instructions | Tracked root AGENTS.md | Met |
| Sensitive data exclusion policies | Ignore rules and mandatory output review | Met |

All seven foundation criteria are satisfied. Clean-machine installation, exact dependency reproduction and automated privacy enforcement remain unverified.
