# Project roadmap

Phase 1 is complete. Phase 2 has acquired the Indian Kaggle release. The historical Vietnamese pipeline has offline verification. Planned deliverables below describe acceptance conditions. Automated collection and training each require documented permission for that use.

## Phase 1 — Project Foundation

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-00 — Repository Initialization | Establish reproducible work practices | [Repository guide](project_foundation/task_00_repository_initialization.md) | Project scope | Structure, setup, tests, workflow and privacy rules documented | Complete |
| TASK-01 — Problem Definition | Define the buyer and seller use case | [V2](problem_definition_v2.md) and [historical V1](problem_definition.md) | TASK-00 | Target, observation, evaluation, scope and open decisions defined | Complete for V1 and V2 |

See the [Phase 1 completion report](project_foundation/phase_01_completion_report.md).

## Phase 2 — Data Engineering

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-02 — Public Dataset Acquisition | Ingest the Indian used motorcycle CSV | [Versioned raw data and provenance](data_collection/task_02_public_dataset_acquisition.md) | TASK-01 and source review | Permissions, scope, quality and reproducibility documented | Complete |
| TASK-03 — Data Cleaning | Prepare consistent records | Cleaning rules and derived dataset | TASK-02 and permitted processing | Reconcile counts and verify duplicate, null, range and target handling | Complete. [TASK-03.1 investigation](data_cleaning/task_03_1_data_quality_investigation.md) complete. [TASK-03.2 specification](data_cleaning/cleaning_rules_v1.md) approved. [TASK-03.3–TASK-03.8 implementation and verification](data_cleaning/task_03_data_cleaning.md). |

### Historical Chotot collection sequence

Unfinished Chotot work is deferred for the active MVP. Live collection remains blocked by unresolved governance.

| Task | Objective and expected deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|
| DC-01 — Website Discovery | Identify candidate pages and document source behavior | V1 scope | Record source, discovery evidence and constraints | Partial evidence in DC-02. No separate report found, completion unverified |
| DC-02 — Single Page Data Extraction | Extract a local response into Raw Data Schema V1 | Saved page and discovery findings | [DC-02.1–DC-02.10](data_collection/dc_02_single_page_extraction.md) documented and offline tests pass | Complete offline |
| DC-03 — Governance & Multi-Page Collection Design | Produce a permissions decision and collection design | Reconcile DC-01 evidence and DC-02 findings | Record permitted uses, pagination, sampling, limits and schema drift checks | Open. Offline pipeline verified. Governance and authorized HTTP acquisition outstanding |
| DC-04 — Pilot Data Collection | Produce a bounded pilot and collection log | DC-03 and authorization | Verify scope, provenance and collection outcomes | Deferred |
| DC-05 — Pilot Data Quality Assessment | Assess feasibility and refine V1 | DC-04 | Document target validity, feature semantics, segment coverage and decision to proceed | Deferred |
| DC-06 — Scraper Development | Build a tested collector within approved limits | DC-03 and favorable DC-05 decision | Verify collection limits, errors and schema checks | Deferred |
| DC-07 — Large-Scale Data Collection | Produce authorized raw batches | DC-06 and approval for scale | Reconcile counts, failures and sampling coverage | Deferred |
| DC-08 — Data Storage & Versioning | Identify reproducible snapshots | DC-07 and retention rules | Verify versions, provenance, access and retention controls | Deferred |

### DC-03 offline milestones

| Milestone | Status and evidence |
|---|---|
| DC-03.1 | Complete. [Multi-page extraction and overlap experiments](../notebooks/02_multi_page_extraction.ipynb) |
| DC-03.2 | Complete offline. [Schema v1.0](data_collection/raw_schema_v1.md) and [validation tests](../tests/test_schema.py) address CR-02 for selected fields. Unselected keys are inventoried without inferring novelty. |
| DC-03.3 — Collection Pipeline Design | Complete offline. [Collection Design v1.0](data_collection/dc_03_3_collection_design.md) documents the implemented pipeline and acceptance criteria. |
| DC-03.4 | Complete. [Reusable intra-batch deduplication](data_collection/dc_03_4_deduplication.md) |
| DC-03.5 | Complete. [Offline collector and failure handling](data_collection/dc_03_5_offline_collection.md) |
| DC-03.6 | Complete. [Integration and reproducibility checks](data_collection/dc_03_6_integration_verification.md) |

DC-03.1 through DC-03.6 are complete for local snapshots. **DC-03 remains open.** Automated acquisition requires a documented permissions decision.

### DC-03.7 — Governance & HTTP Acquisition

| Milestone | Status and evidence |
|---|---|
| DC-03.7.1 | [Governance review](data_collection/dc_03_7_1_governance.md) open. Owner-supplied robots.txt restrictions recorded. Host-specific verification and permissions remain unresolved. |
| DC-03.7.2 | [HTTP Acquisition Design v1.0](data_collection/dc_03_7_2_http_design.md) complete for the offline-tested scope. |
| DC-03.7.3 | [HTTP client](data_collection/dc_03_7_3_http_client.md) complete for mocked transport tests. Chotot access remains disabled. |
| DC-03.7.4 | [Pagination and pipeline integration](data_collection/dc_03_7_4_acquisition_pipeline.md) complete for offline verification with mocked HTTP. Live acquisition remains blocked. |
| DC-03.7.5 | [End-to-end verification](data_collection/dc_03_7_5_integration_verification.md) complete offline. Two runs reproduced the five-snapshot baseline. |

## Phase 3 — Data Analysis

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-04 — Exploratory Data Analysis | Understand price patterns and bias | Analysis report | TASK-03 | Quantify distributions, subgroup coverage and anomalies while protecting evaluation data | In progress |
| TASK-04.1 — EDA Design & Evaluation Data Protection | Protect evaluation data before target analysis | [Research design](data_analysis/eda_design_v1.md) and [frozen protocol](data_analysis/evaluation_split_v1.md) | TASK-03 and offline authorization | Verify production inputs and grouping, obtain approval and freeze a validated split | Complete. [Grouping evidence](data_analysis/grouping_investigation.json) and [verified freeze](data_analysis/evaluation_split_report.json). |
| TASK-05 — Feature Engineering | Construct prediction-time inputs | Feature specification and transformations | TASK-04 and split design | Verify units, availability, leakage controls and training-only fitting | Planned |

## Phase 4 — Machine Learning

Confirm training rights and finalize evaluation configuration before model development.

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-06 — Baseline Models | Establish reference performance | Reproducible benchmark | TASK-05 and evaluation protocol | Record validation metrics on defined splits | Planned |
| TASK-07 — Model Training & Optimization | Compare candidates | Experiment records and selected candidate | TASK-06 | Justify selection against baseline without using final test outcomes | Planned |
| TASK-08 — Model Evaluation & Error Analysis | Assess generalization | Held-out evaluation report | TASK-07 | Report final metrics, subgroup support and failure cases | Planned |
| TASK-09 — Model Explainability | Explain predictions | Interpretation report | TASK-08 | Document influential inputs, examples and limits on causal claims | Planned |

## Phase 5 — Production

| Task | Objective | Deliverable | Dependencies | Acceptance criteria | Status |
|---|---|---|---|---|---|
| TASK-10 — Deployment & Documentation | Provide a usable estimate | Basic interface or API and operating guide | TASK-09 and permitted deployment | Verify end-to-end predictions, input validation, reproducibility and user-facing limitations | Planned |
