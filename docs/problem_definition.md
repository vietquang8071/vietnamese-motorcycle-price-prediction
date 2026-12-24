# TASK-01 — Problem Definition V1

**Completed for Phase 1.** This specification defines the prediction problem. DC-05 will reassess the target and segment coverage using pilot evidence.

## Business understanding and problem statement

Motorcycle buyers in Vietnam need a reference when comparing listings. Sellers need a reference when setting an asking price. A model estimate could help both groups identify unusually high or low advertised prices relative to comparable listings and understand associated factors. A difference from the estimate cannot establish objective market value.

Develop a supervised regression system using primarily tabular vehicle characteristics and market information available at prediction time. The intended population includes new and used motorcycles in Vietnam. Reassess both segments after collection and quality assessment.

## Formulation and unit of observation

$$
\hat{y}_i = f_{\theta}(\mathbf{x}_i)
$$

For listing $i$, $\mathbf{x}_i$ contains available predictors, $y_i$ is the observed advertised price and $\hat{y}_i$ is the estimate from regression model $f_{\theta}$ with parameters $\theta$. Training uses examples with observed prices to fit the parameters. For an unseen listing, the model receives only predictors. A known price can then be used for evaluation or comparison.

One observation represents one listing. A seller can post multiple listings, and several listing IDs can refer to the same motorcycle. Neither an ID nor a listing's disappearance confirms a completed transaction.

## Target variable

The approved V1 regression target is **`listing_price`**, a numerical advertised asking price in Vietnamese dong (VND). Chotot's raw `price` is the candidate source. Keep the raw name during extraction. Exclude the amount and its formatted equivalent `price_string` from predictors.

The intended amount covers the whole motorcycle. Screen for down payments and installment amounts before training. A positive amount consistent with the display may still be unsuitable. The target is distinct from a negotiated selling price, actual transaction price, manufacturer's suggested retail price or independent appraisal. DC-05 — Pilot Data Quality Assessment will validate this definition and refine eligibility rules.

## Candidate input features

The following concepts describe possible model inputs. The [DC-02 raw schema and semantic findings](data_collection/dc_02_single_page_extraction.md) establish only the observations in the last column. A raw code may require a lookup or support only a coarser feature.

| Feature | Meaning and expected type | Potential relevance | Availability and verification |
|---|---|---|---|
| `brand` | Manufacturer, categorical | Brand-specific demand | Verify `motorbikebrand` codes |
| `model` | Product line, categorical | Comparable market segment | Verify `motorbikemodel` codes and brand association |
| `variant` | Trim, categorical | Equipment differences | Availability unestablished |
| `manufacture_year` | Production year, integer year | Age and generation | `regdate` matched parameter years in the snapshot |
| `mileage_km` | Distance traveled, numerical km | Usage intensity | Verify `mileage` bands and `mileage_v2` meaning and units |
| `engine_capacity_cc` | Exact displacement, numerical cm³ | Engine class | `motorbikecapacity` uses band codes. Retain ranges separately if exact values are unavailable |
| `vehicle_type` | Motorcycle category, categorical | Different use cases | `motorbiketype` has example labels only |
| `condition` | New or used, categorical | Pricing regime | `condition_ad_name` matched parameters for used listings only |
| `location` | Geographic market, categorical | Regional supply and demand | Region and area codes and names observed. Verify market boundaries |
| `seller_type` | Individual or commercial, categorical | Seller pricing practices | `company_ad` was true or missing. Missing cannot establish private status |
| `description` | Listing narrative, text | Equipment or condition detail | Outside V1 extraction. Review privacy, price leakage and availability before use |
| `listed_at` | Listing event, datetime | Market conditions over time | Verify event, units and time zone of `orig_list_time`. Relative `date` text alone is insufficient |

## Candidate derived features

$$
\text{vehicle age in years}=\text{reference year}-\text{manufacture year}
$$

$$
\text{annual mileage in km/year}=\frac{\text{verified mileage in km}}{\text{vehicle age in years}}
$$

Define the reference date consistently with the intended prediction moment, including for historical examples. Year differences approximate age. Compute annual mileage only for a valid positive age and verified units. Leave it undefined for zero or invalid age. Brand–model interactions, geographic market indicators and condition indicators are also candidates. None has been implemented or selected for final use.

## Data source strategy

Prioritize evaluating [Chotot motorcycle listings](https://xe.chotot.com/mua-ban-xe-may) for the MVP before expanding platforms. Document source discovery under DC-01 and resolve permitted uses under [DC-03](roadmap.md). Review applicable terms, robots rules, privacy, retention and rights for automated collection, training and redistribution separately. The repository establishes no such permissions.

| Population | What a count would establish |
|---|---|
| Publicly visible listings | Entries displayed under a particular query and time |
| Collectible listings | Entries within authorized scope and technically accessible |
| Unique listings | Distinct ads after reconciling repeat appearances |
| Unique motorcycles | Physical vehicles after sufficiently reliable identity matching |
| Valid training observations | Authorized examples satisfying target, quality and leakage checks |

The title and counters in DC-02 disagreed. None establishes dataset size. A training observation may still share a motorcycle with another observation.

## Modeling strategy

Start with a meaningful benchmark such as the training-set median price. Compare linear and regularized linear regression, decision trees, random forests and gradient boosting as evidence warrants. XGBoost, LightGBM and CatBoost are possible later options only. No model architecture or additional dependency is approved here.

Measure segment coverage first. Compare unified and separate new/used models on comparable held-out data only if both segments support reliable evaluation. Report insufficient coverage explicitly.

## Evaluation strategy

Propose mean absolute error (MAE) as the primary metric over $n$ held-out observations.

$$
\mathrm{MAE}=\frac{1}{n}\sum_{i=1}^{n}|y_i-\hat{y}_i|
$$

MAE expresses the average size of a miss in VND, directly interpretable by buyers and sellers. It conceals direction and can obscure rare large errors.

| Secondary metric | Use | Limitation |
|---|---|---|
| RMSE | Highlights large misses in VND | Sensitive to extreme prices and errors |
| R² | Compares squared error with variation around the evaluation mean | Unitless, can be negative and is uninformative for constant targets |
| Median absolute error | Describes a typical miss robustly | Can hide severe tail errors |
| MAPE | Expresses relative error across price levels | Undefined at zero and unstable near zero. Use only with suitable validated denominators |

Before model development, specify the prediction moment, splits, metrics and subgroup reporting. Reserve a final test set for evaluation after selection. Compare candidates on validation data. Fit preprocessing only on each split's training portion. Exclude price proxies and information unavailable at prediction time. Keep duplicates and related vehicles together across splits. Consider chronological validation with reliable timestamps and audit repeat listings across time boundaries.

Report errors and sample sizes by condition, brand and model, age, mileage, region and price range where supported. Set performance expectations after examining target distribution and baseline results.

## Research questions

1. How does motorcycle age relate to advertised price?
2. How does mileage relate to price among comparable motorcycles?
3. Which brands and models retain higher advertised prices as they age?
4. How do prices differ across geographic markets?
5. How does condition affect prediction accuracy?
6. Which vehicle characteristics have nonlinear relationships with price?
7. Does feature engineering improve held-out performance?
8. Which features contribute most to predictions?
9. Should new and used motorcycles be modeled separately?
10. How well do estimates generalize to future listings?

These questions concern prediction and association. Observational differences alone cannot establish causation.

## MVP scope

**In scope** are approved acquisition of Vietnamese motorcycle listings, validation and cleaning, exploratory data analysis, feature engineering, tabular regression baselines and candidates, evaluation, error analysis, explainability and a basic prediction interface or API.

**Excluded from the initial MVP** are guaranteed transaction-price estimation, automated buying or selling, financing recommendations, real-time nationwide coverage, image-based condition assessment, large-scale multimodal modeling and production-scale distributed infrastructure. Expansion requires justification.

## Assumptions and limitations

**Observed in DC-02.** One snapshot contained 25 used listings, including five sticky placements. Capacity was missing in 16 records. No new motorcycles or verified sale outcomes were available. Distinct IDs establish only within-page identifier uniqueness.

**Risks to assess.** Asking prices may differ from final payments. Inaccuracies, omissions, relistings, paid placement and regional or brand imbalance may distort estimates. New and used pricing mechanisms may differ. Source schemas and meanings can change, and historical relationships may weaken in future markets. Availability of sufficiently representative, permitted data remains an assumption.

## Open decisions

| Decision | Resolution stage |
|---|---|
| Final target validity and definition | DC-05 |
| Final data collection scope | DC-03 through DC-05 |
| Final feature availability | DC-05 |
| Raw field semantic mappings | TASK-02 Data Collection / TASK-03 Data Cleaning |
| Missing-value treatment | TASK-03 |
| Outlier treatment | TASK-03 / TASK-04 |
| Final feature engineering strategy | TASK-05 |
| Baseline model selection | TASK-06 |
| Final model selection | TASK-07 / TASK-08 |
| Final evaluation configuration | Before model development |
| Deployment architecture | TASK-10 |

## Acceptance criteria

| Criteria assessed | Evidence in V1 | Status |
|---|---|---|
| Business objectives and users | Buyer and seller decisions and expected benefits | Met |
| Problem type, unit and initial target | Supervised regression per listing in VND | Met |
| Input candidates and source strategy | Twelve concepts with availability and permission constraints | Met |
| Proposed metrics and MVP boundaries | MAE, secondary measures and explicit exclusions | Met |
| Research questions, assumptions and limitations | Ten questions and separate observations and risks | Met |
| Resolution stages | All eleven open decisions assigned above | Met |

All twelve criteria are met for V1. Revisit the specification when pilot evidence changes feasibility. See the [Phase 1 report](project_foundation/phase_01_completion_report.md).
