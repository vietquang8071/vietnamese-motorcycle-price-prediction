# AGENTS.md

## 1. Project Context

**Project:** Vietnamese Motorcycle Price Prediction

**Repository:** `vietquang8071/vietnamese-motorcycle-price-prediction`

### Objective

Develop an end-to-end, reproducible machine learning system for predicting motorcycle prices in Vietnam, supporting buyers and sellers in making informed decisions.

The intended scope includes both new and used motorcycles, subject to data availability, quality, and usage permissions.

The current prediction target candidate is the advertised listing price in VND, not the actual transaction price. Refer to the latest problem definition before making modeling decisions.

### Development Principles

- Prioritize correctness, simplicity, reproducibility, and maintainability.
- Follow evidence-driven Data Science practices.
- Prefer interpretable baselines before complex models.
- Avoid premature optimization and overengineering.
- Treat this repository as both a practical Data Science project and a professional portfolio.

When the owner requests guidance, explain the methodology, assumptions, and trade-offs before providing implementation. Do not replace learning-oriented tasks with unsolicited implementations.

## 2. Repository Map

Follow the existing repository structure and inspect relevant files before making changes.

| Path | Responsibility |
|---|---|
| `AGENTS.md` | Repository-level agent instructions |
| `README.md` | Project overview and usage instructions |
| `src/` | Reusable Python implementation |
| `src/data_collection/` | Data extraction and authorized collection |
| `notebooks/` | Exploration, analysis, and experimentation |
| `tests/` | Automated tests |
| `docs/` | Technical documentation and project decisions |
| `docs/data_collection/` | Data collection technical reports |
| `data/raw/` | Immutable source data |
| `data/interim/` | Intermediate datasets |
| `data/processed/` | Processed datasets |
| `requirements.txt` | Runtime dependencies |
| `requirements-dev.txt` | Development dependencies |

Some directories may not exist yet. Create them only when required by an approved task.

Use existing source code, tests, notebooks, and documentation as the primary sources of truth.

Read applicable nested `AGENTS.md` files before modifying files within their scope.

Do not duplicate implementation logic between notebooks and source modules.

## 3. Environment & Commands

Use the active Python environment and existing dependency management conventions.

Do not assume a specific Conda environment name, Python installation path, or operating system.

### Install dependencies

```bash
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

### Run all tests

```bash
python -m pytest tests/ -v
```

### Run extraction tests

```bash
python -m pytest tests/test_chotot.py -v
```

### Measure extraction coverage

```bash
python -m coverage run --branch \
    --include=src/data_collection/chotot.py \
    -m pytest tests/ -q

python -m coverage report -m
```

### Inspect repository state

```bash
git status --short
git branch --show-current
git diff
```

Run commands from the repository root unless otherwise documented.

Declare new dependencies in the appropriate dependency file. Avoid unnecessary dependency upgrades.

Report environment limitations, missing dependencies, and execution workarounds explicitly.

Never fabricate command execution results.

## 4. Agent Workflow

Follow the workflow:

**Inspect → Plan → Implement → Verify → Document → Report**

### Inspect

- Read applicable instructions and relevant project documentation.
- Inspect existing implementation and tests.
- Check the current Git branch and working tree.
- Identify the task scope, acceptance criteria, and dependencies.
- Preserve existing user changes.

### Plan

- Identify the smallest coherent implementation.
- Consider edge cases, data quality risks, and downstream impact.
- Explain significant technical decisions.
- Request clarification when requirements are ambiguous or consequential decisions require approval.

### Implement

- Stay within the approved task scope.
- Reuse existing functions and conventions.
- Preserve public interfaces unless changes are explicitly approved.
- Avoid unrelated refactoring and speculative features.

### Verify

- Run relevant automated tests.
- Validate actual outputs against acceptance criteria.
- Review the final diff.
- Investigate failures rather than suppressing them.

### Document and Report

- Update affected documentation.
- Record assumptions, limitations, and unresolved issues.
- Report actual implementation and verification results.
- Do not automatically begin the next task.

## 5. Coding Standards

### Python

- Follow PEP 8 and existing repository conventions.
- Use descriptive English identifiers.
- Provide type hints for public functions.
- Write meaningful docstrings for reusable functions and classes.
- Prefer `pathlib.Path` for filesystem operations.
- Use explicit exception handling.
- Avoid bare `except` clauses and silent failures.
- Avoid hard-coded absolute paths, credentials, and environment-specific values.
- Prefer vectorized pandas and NumPy operations when appropriate.
- Use logging for operational pipelines when needed.

### Architecture

- Keep functions small and focused.
- Separate acquisition, extraction, validation, cleaning, transformation, and modeling.
- Prefer explicit, readable logic over unnecessary abstractions.
- Keep configuration separate from implementation when appropriate.
- Avoid introducing frameworks or dependencies without demonstrated need.

### Notebook Development

Use notebooks for exploration, statistical analysis, and experimentation.

Document objectives, methodology, results, and limitations using Markdown cells.

Prefer notebooks that execute sequentially from a clean kernel.

Move stable, reusable logic into `src/` and add corresponding tests.

Follow the development pattern:

**Experiment → Validate → Implement → Test**

## 6. Data Governance & Integrity

### Data Governance

Chotot is the initial candidate data source.

Before automated collection or model training using third-party data, verify and document applicable:

- Robots.txt rules and Terms of Service.
- Data collection and usage permissions.
- Model training and redistribution permissions.
- Privacy and data protection requirements.

Public accessibility does not establish unrestricted permission to collect, redistribute, or train models on data.

Do not bypass access controls, CAPTCHA, anti-bot mechanisms, or explicit collection restrictions.

Do not use undocumented endpoints to circumvent restrictions.

If required permissions remain unresolved, restrict development to permitted offline analysis and synthetic data.

### Data Privacy

- Collect only information necessary for the approved objective.
- Exclude unnecessary personal information.
- Never commit credentials, seller contact details, precise residential addresses, or sensitive raw HTML.
- Review notebook outputs and generated artifacts before staging changes.
- Do not publish third-party datasets without confirming redistribution rights.

### Data Integrity

- Treat raw datasets as immutable.
- Apply transformations to derived datasets.
- Preserve source values and missing values during extraction.
- Do not perform implicit cleaning, imputation, or deduplication.
- Track source, collection time, dataset version, and relevant provenance when available.
- Distinguish listing identity from actual vehicle identity.

### Extraction Contract

The initial Chotot extraction module is:

`src/data_collection/chotot.py`

The raw extraction schema is defined by `RAW_FIELDS`.

Preserve existing extraction contracts, including:

- Strict validation of required JSON structures.
- Flexible handling of optional listing attributes.
- Explicit exceptions for extraction failures.
- Preservation of duplicate records during extraction.
- Preservation of column names and ordering.

Do not silently convert extraction failures into empty datasets.

Schema changes require justification, downstream impact assessment, updated tests, and updated documentation.

Never invent category mappings, physical units, timestamp semantics, or missing-value meanings.

## 7. Data Science Standards

### Data Understanding and Quality

Assess datasets for completeness, uniqueness, validity, consistency, and representativeness.

Distinguish verified observations, inferred hypotheses, and unresolved questions.

Document validation rules and their rationale.

Do not assume that categorical numerical codes are continuous measurements.

Do not automatically remove statistical outliers or replace missing values with arbitrary defaults.

Investigate sampling bias, selection bias, and limitations of the data source.

### Experimentation

For significant experiments, record:

- Research question and hypothesis.
- Dataset version and experimental configuration.
- Baseline and evaluation methodology.
- Actual results and interpretation.
- Assumptions and limitations.

Use reproducible random seeds where applicable.

Prefer controlled comparisons and ablation studies when evaluating modeling decisions.

Do not confuse correlation with causation or fabricate experimental findings.

### Model Development

Before training:

- Confirm the target and unit of observation.
- Define the intended prediction scenario.
- Establish a meaningful baseline.
- Define evaluation metrics and validation strategy.
- Identify potential data leakage.

During development:

- Split data before fitting preprocessing transformations.
- Fit imputers, encoders, scalers, and feature selection only on training data within the appropriate validation split.
- Prevent duplicate or related observations from leaking across splits.
- Consider temporal validation when timestamps are reliable.
- Keep the final test set separate from model selection and hyperparameter tuning.
- Record model configurations and hyperparameters.

### Model Evaluation

Consider appropriate regression metrics, including MAE, RMSE, Median Absolute Error, R², and MAPE when suitable.

Justify the primary metric before final model selection.

Evaluate relevant subgroups, including vehicle condition, brand, model, age, mileage, geographic region, and price range, when sufficient data is available.

Do not claim market-wide generalization without supporting evidence.

## 8. Testing Requirements

Use pytest for automated testing.

Maintain appropriate unit, integration, and regression tests.

- Test observable behavior rather than internal implementation details.
- Cover happy paths, edge cases, and failure paths.
- Use deterministic synthetic fixtures.
- Follow the Arrange–Act–Assert pattern.
- Use `pytest.raises()` for expected exceptions.
- Use parametrization for related scenarios.
- Avoid unnecessary mocking and test-order dependencies.

Mandatory tests must run without:

- Internet access.
- External services.
- Credentials.
- Private datasets.
- Locally saved raw HTML.

Optional local regression tests must skip gracefully when required data is unavailable.

Add or update tests whenever behavior, schemas, or public interfaces change.

Preserve meaningful assertions. Do not weaken tests to conceal implementation defects.

Prioritize behavioral coverage over numerical coverage targets.

Run relevant tests before declaring a task complete. Report passed, failed, and skipped tests accurately.

If tests cannot be executed, report the exact blocker.

## 9. Git & Documentation

### Git Workflow

Use task-oriented branches and Conventional Commits.

Branch naming:

```text
feat/<task-id>-<description>
fix/<description>
docs/<task-id>-<description>
test/<description>
refactor/<description>
chore/<description>
```

Examples:

```text
feat/dc-02-single-page-extraction
docs/dc-03-collection-design
```

Commit examples:

```text
feat(data-collection): implement extraction pipeline
test(data-collection): add regression tests
docs(data-collection): document extraction methodology
fix(data-collection): handle invalid JSON structure
```

Keep changes focused on a single logical task.

Follow the repository's established integration branch. Do not assume that `develop` exists.

Do not create branches, commits, pushes, pull requests, or merges unless explicitly requested.

Never force-push, reset, or discard existing user changes without explicit authorization.

Before staging changes, inspect the diff and check for sensitive data, raw datasets, caches, and generated artifacts.

### Documentation

Write source code, docstrings, commit messages, and technical documentation in English.

Communicate with the owner in their preferred language.

Use `TASK-XX` and `DC-XX` identifiers consistently.

Maintain significant technical decisions, experimental findings, task progress, and acceptance criteria in the appropriate files under `docs/`.

Technical reports should include objectives, methodology, implementation, results, validation, limitations, and reproducibility instructions.

Update documentation when behavior, interfaces, schemas, or assumptions change.

Do not store temporary task progress or experimental metrics in `AGENTS.md`.

## 10. Definition of Done

A task is complete only when:

- [ ] Approved objectives and acceptance criteria are satisfied.
- [ ] Implementation remains within the assigned scope.
- [ ] Relevant automated tests pass.
- [ ] Data integrity and privacy are preserved.
- [ ] Existing behavior is preserved unless changes were approved.
- [ ] Results are reproducible.
- [ ] Relevant documentation is updated.
- [ ] Assumptions, limitations, and blockers are documented.
- [ ] No unrelated changes or sensitive artifacts are introduced.

### Completion Report

After completing a task, report:

1. Task identifier and completion status.
2. Summary of implementation.
3. Created and modified files.
4. Significant technical decisions.
5. Commands executed.
6. Actual test and validation results.
7. Discovered defects and limitations.
8. Remaining blockers.
9. Acceptance criteria status.
10. Recommended next step.

Distinguish completed, partially completed, blocked, and unverified work.

Never fabricate results or claim successful execution without evidence.