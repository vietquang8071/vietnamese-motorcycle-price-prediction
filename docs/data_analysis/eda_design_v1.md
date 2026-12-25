# TASK-04.1 — EDA design V1

**Stage A reviewed local integrity and predictor-only grouping.** No production assignment or target-driven exploration has been performed. The questions below are hypotheses for later review, with no new findings about prices.

## Population and purpose

Following [Problem Definition V2](../problem_definition_v2.md), describe the support for estimating a used motorcycle's observed INR price for Indian buyers and sellers. One observation is a logical CSV record. The price stage, observation date, vehicle identity and selection probabilities are unknown. A quoted amount cannot certify a sale, condition or fair value.

The [TASK-03 report](../data_cleaning/task_03_data_cleaning.md) documents 7,857 raw and audit records, 31 zero-target exclusions, 7,826 eligible observations and zero duplicate or outlier removals. Stage A verified the audit and eligible populations against the pinned report. Raw counts and removal policies come from TASK-03. The analysis population conditions on valid positive prices. Zero semantics remain unresolved.

| Variable | Type and interpretation |
|---|---|
| model_name, location | Nominal strings. Location describes the seller and has uncertain geographic granularity. |
| owner | Categorical ownership position with an open-ended last category. Do not assume equal intervals. |
| model_year | Discrete calendar year. Observation age cannot be recovered. |
| kms_driven | Nonnegative distance in km, including retained zero readings. |
| mileage_kmpl, power_bhp | Positive fuel economy in km/L and power in BHP, subject to documented parsing gaps. |
| price_inr | Positive numerical response in INR, unavailable at prediction time. |

## Development-only research plan

Use the [evaluation protocol](evaluation_split_v1.md) before any analysis below. These proposed subtask scopes require separate authorization. Use source units, record denominators and distinct group counts throughout.

| Task and question | Hypothesis to check | Method and visualization |
|---|---|---|
| TASK-04.2 — Where is predictor support concentrated? | A few model and seller labels account for much of the sample. | Tabulate frequencies, cumulative top-ten share and numerical quantiles. Plot rank-frequency curves, histograms and empirical CDFs. |
| TASK-04.3 — How asymmetric are prices? | The upper tail extends farther from the median than the lower tail. | Compare p95 minus p50 with p50 minus p05, median and IQR. Plot the ECDF and histograms on linear and log display axes. |
| TASK-04.4 — Does missingness vary by cohort? | Missing distance rates differ across model years. | Count per-field and joint null patterns, distinguish source blanks from parse failures via separate audit summaries, compare percentage-point gaps and plot a missingness heatmap. |
| TASK-04.5 — How do observed prices vary with inputs? | Within supported model and year strata, higher distance is associated with lower price. | Compare pooled and stratified Spearman coefficients on observed pairs. Use hexbin plots, binned medians and categorical box plots. Report ties, missing denominators and undefined constant-variable cases. |
| TASK-04.6 — Which subgroups support comparisons? | Apparent differences by owner or location shrink within comparable model and year strata. | Compare marginal and within-stratum median differences in INR. Plot counts and interval estimates by group. Report sparse and unmatched strata separately. |
| TASK-04.7 — Are conclusions sensitive to extremes and repeats? | A few large groups or tail observations influence pooled summaries. | Flag values beyond 1.5 IQR fences for review, inspect supported within-model ranges and compare means with medians and record-weighted with equal-group-weighted summaries. Plot box plots and upper-tail ECDFs. Retain all observations. |

Treat the analyses as exploratory. Report effect sizes and uncertainty. As a proposed reporting screen, require at least 30 distinct groups per comparison arm and variation in both variables for associations. This limits dependence on individual groups without guaranteeing adequate precision. For supported contrasts resample whole development groups together with replacement 1,000 times using seed 42 and report percentile 95% intervals and valid replicate counts. Avoid interpreting many exploratory contrasts as confirmatory significance tests. Withhold unstable estimates and disclose sparse coverage.

Check joint missingness and compare observed versus missing subsets before interpreting complete-pair results. Missingness may reflect portal templates, model mix or unsupported units. Observed differences cannot identify the missingness mechanism. No imputation, trimming, recoding or deletion follows from these screens.

Model mix, year, location, use, ownership, unobserved condition and calendar timing can confound associations. The historical portal sample may omit offline sellers or regions. Group resampling cannot correct selection bias or unrecognized dependence. Avoid causal claims, current market extrapolation or transfer to Vietnam. Model name supplies no verified separate brand field.

TASK-02 and TASK-03 already summarized full-release quality and targets. Protect future test outcomes from further exploration and selection. Keep identities, positions, reason codes, group labels and partitions outside model inputs. Publish aggregate summaries only, with sparse or identifying labels suppressed.
