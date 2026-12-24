# Project roadmap

Phase 1 is complete. Phase 2 has begun with offline extraction. Planned deliverables below describe acceptance conditions. Automated collection and training each require documented permission for that use.

## Phase 1 — Project Foundation

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-00 — Repository Initialization | Establish reproducible work practices | [Repository guide](project_foundation/task_00_repository_initialization.md) | Project scope | Structure, setup, tests, workflow and privacy rules documented | Complete |
| TASK-01 — Problem Definition | Define the buyer and seller use case | [Problem Definition V1](problem_definition.md) | TASK-00 | Target, observation, evaluation, scope and open decisions defined | Complete for V1 |

See the [Phase 1 completion report](project_foundation/phase_01_completion_report.md).

## Phase 2 — Data Engineering

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-02 — Data Collection | Obtain authorized listing observations | Versioned raw dataset and provenance | TASK-01 and source review | Permissions, scope, quality and reproducibility documented | In progress |
| TASK-03 — Data Cleaning | Prepare consistent records | Cleaning rules and derived dataset | TASK-02 and permitted processing | Reconcile counts and verify duplicate, null, range and target handling | Planned |

### TASK-02 collection sequence

| Task | Objective and expected deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|
| DC-01 — Website Discovery | Identify candidate pages and document source behavior | V1 scope | Record source, discovery evidence and constraints | Partial evidence in DC-02. No separate report found, completion unverified |
| DC-02 — Single Page Data Extraction | Extract a local response into Raw Data Schema V1 | Saved page and discovery findings | [DC-02.1–DC-02.10](data_collection/dc_02_single_page_extraction.md) documented and offline tests pass | Complete offline |
| DC-03 — Governance & Multi-Page Collection Design | Produce a permissions decision and collection design | Reconcile DC-01 evidence and DC-02 findings | Record permitted uses, pagination, sampling, limits and schema drift checks | Next, open |
| DC-04 — Pilot Data Collection | Produce a bounded pilot and collection log | DC-03 and authorization | Verify scope, provenance and collection outcomes | Planned |
| DC-05 — Pilot Data Quality Assessment | Assess feasibility and refine V1 | DC-04 | Document target validity, feature semantics, segment coverage and decision to proceed | Planned |
| DC-06 — Scraper Development | Build a tested collector within approved limits | DC-03 and favorable DC-05 decision | Verify collection limits, errors and schema checks | Planned |
| DC-07 — Large-Scale Data Collection | Produce authorized raw batches | DC-06 and approval for scale | Reconcile counts, failures and sampling coverage | Planned |
| DC-08 — Data Storage & Versioning | Identify reproducible snapshots | DC-07 and retention rules | Verify versions, provenance, access and retention controls | Planned |

**DC-03.2 — Schema Contract & Schema Drift Detection** owns open finding **CR-02**. Define expected fields, types, optionality and how changes are detected and reported. Current parser checks cover known structures. No evidence establishes closure of CR-02.

## Phase 3 — Data Analysis

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-04 — Exploratory Data Analysis | Understand price patterns and bias | Analysis report | TASK-03 | Quantify distributions, subgroup coverage and anomalies while protecting evaluation data | Planned |
| TASK-05 — Feature Engineering | Construct prediction-time inputs | Feature specification and transformations | TASK-04 and split design | Verify units, availability, leakage controls and training-only fitting | Planned |

## Phase 4 — Machine Learning

Confirm training rights and finalize evaluation configuration before model development.

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-06 — Baseline Model | Establish reference performance | Reproducible benchmark | TASK-05 and evaluation protocol | Record validation metrics on defined splits | Planned |
| TASK-07 — Model Training & Optimization | Compare candidates | Experiment records and selected candidate | TASK-06 | Justify selection against baseline without using final test outcomes | Planned |
| TASK-08 — Model Evaluation & Error Analysis | Assess generalization | Held-out evaluation report | TASK-07 | Report final metrics, subgroup support and failure cases | Planned |
| TASK-09 — Model Explainability | Explain predictions | Interpretation report | TASK-08 | Document influential inputs, examples and limits on causal claims | Planned |

## Phase 5 — Production

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-10 — Deployment & Documentation | Provide a usable estimate | Basic interface or API and operating guide | TASK-09 and permitted deployment | Verify end-to-end predictions, input validation, reproducibility and user-facing limitations | Planned |
