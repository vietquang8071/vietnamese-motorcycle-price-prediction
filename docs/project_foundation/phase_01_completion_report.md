# Phase 1 — Project Foundation completion report

**Complete for the V1 scope.** The phase establishes a reproducible repository workflow and defines what a future price estimate should mean to motorcycle buyers and sellers in Vietnam.

## Deliverables and acceptance verification

| Task | Evidence and outcome | Result |
|---|---|---|
| [TASK-00 — Repository Initialization](task_00_repository_initialization.md) | Git repository, directory responsibilities, requirements files, development workflow, pytest infrastructure, agent guidance and exclusion policies verified | 7 of 7 met |
| [TASK-01 — Problem Definition](../problem_definition.md) | Users, objectives, formulation, unit, target, feature candidates, source, metrics, scope, questions, limitations and decision stages documented | 12 of 12 met |

The [README](../../README.md) provides setup and entry points. The [roadmap](../roadmap.md) records dependencies and acceptance criteria across five phases.

## Decisions and evidence

**Approved decisions.** Estimate advertised listing prices in VND for individual listings using supervised tabular regression. Include both new and used motorcycles in the intended scope. Evaluate Chotot first. Keep raw data immutable and separate extraction from cleaning. Preserve missing values and duplicates at extraction.

**Verified implementation.** The [DC-02 report](../data_collection/dc_02_single_page_extraction.md) documents an offline Python parser, 26 raw columns and a 25-row used-only snapshot. It records 35 mandatory test passes and one optional regression pass. This establishes extraction behavior for the tested inputs. There is no trained predictor or deployed service.

**Proposed approaches.** Compare a simple benchmark with candidate regressors using MAE in VND and complementary metrics. Consider chronological validation and separate segment models when coverage permits.

## Remaining assumptions and open decisions

Representative data and reliable full asking prices remain assumptions. Brand and model mappings, mileage units, displacement bands, seller classification and event times need validation. Five sticky listings in a single page may affect sampling. Current evidence cannot assess new motorcycles.

Use the [V1 decision register](../problem_definition.md#open-decisions) to revisit scope, features and target eligibility at DC-05. Cleaning, feature design, evaluation, model choice and deployment remain assigned to later stages. Refine V1 as new evidence becomes available.

## Phase 2 dependencies and blockers

No unresolved item blocks Phase 1 documentation. DC-01 lacks a standalone report in this checkout. Reconcile discovery evidence during **DC-03 — Governance & Multi-Page Collection Design**. Keep CR-02 open under DC-03.2.

Automated collection and training cannot proceed without evidence of the relevant permissions. DC-03 should record source rules, privacy, retention and redistribution constraints, resolve the scope of any pilot and address conflicting page totals. Continue with offline design while permission remains unresolved.
