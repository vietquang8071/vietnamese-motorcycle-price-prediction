# DC-02 — Single Page Data Extraction

## 1. Executive Summary

DC-02 established that a saved Chotot motorcycle page contains structured listing data suitable for offline extraction. The notebook built an in-memory table of **25 listings × 26 fields**. All listings were used motorcycles. Both identifiers were unique within the sample, and all three cross-field comparisons passed. Capacity was missing for 64% of listings. One price and three mileage values warrant review.

**DC-02 is complete for offline single-page extraction.** All 35 mandatory tests and the optional local regression passed. The primary evidence is [01_data_extractions.ipynb](../../notebooks/01_data_extractions.ipynb). Cell numbers below count all cells from 1, including Markdown, independently of execution counters.

## 2. Objectives and Scope

The experiment traced a local HTML response to its listing arrays, selected raw attributes and measured initial data quality. It read one file. The URL constant in cell 3 triggered no request. The experiment did not test live access, pagination, scheduling, persistence or model performance.

The broader objective includes new and used motorcycles. The [README](../../README.md) currently describes used motorcycles only. The sample supports only the used segment.

## 3. Technical Environment

| Component | Evidence and use |
|---|---|
| Python 3.12.16 | Notebook language metadata, Jupyter/IPython kernel format |
| Standard library | `pathlib.Path` for the file path, `json.loads` for decoding, `collections.Counter` for parameter frequencies |
| Beautiful Soup 4 | `bs4.BeautifulSoup` with Python's `html.parser` |
| pandas | DataFrame construction, inspection, grouping, numeric conversion, quantiles and comparisons |
| Local input | `data/raw/chotot_listing_sample.html`, read as UTF-8 |

Cells 2–4 and 29 establish imports and input. The notebook did not record package versions. The test environment is documented below.

## 4. HTML and Embedded JSON Discovery

Cells 5–11 found the marker in 2,076,323 characters of HTML. BeautifulSoup located a script with ID `__NEXT_DATA__` and type `application/json`. Cell 8 raises `ValueError` if it is absent. Calling `get_text()` yielded 1,386,024 characters. Decoding produced a dictionary with 11 root keys.

Cells 13–20 followed `props` (4 keys) → `initialState` (46) → `adlisting` (22). Paths below are relative to `props.initialState.adlisting`.

| Path | Saved result | Use |
|---|---:|---|
| `data.ads` | 20 | Normal listing records |
| `stickyAds.sticky_ads` | 5 | Separately placed sticky records |
| `stickyAds.gallery_ads` | 0 | Empty gallery array, inspected only |
| `data.total` | 10,000 | Reported total |
| `totalLiveAds` | 0 | Separate state counter |

The page title displayed 60,627 motorcycles and 15/12/2026 (cell 7). Neither counter agrees with the title or measures the number of extracted rows. The snapshot cannot establish whether the counters use different scopes, caps or initialization states. Use array lengths for page coverage. The title date does not establish capture time.

```mermaid
flowchart TD
    A[Local UTF-8 HTML] --> B[BeautifulSoup]
    B --> C[__NEXT_DATA__ script text]
    C --> D[json.loads]
    D --> E[props.initialState.adlisting]
    E --> F[data.ads · 20]
    E --> G[stickyAds.sticky_ads · 5]
    E --> H[stickyAds.gallery_ads · 0]
    F --> I[Combine and select 26 fields]
    G --> I
    I --> J[pandas DataFrame · 25 rows]
    J --> K[Quality checks]
```

## 5. Data Extraction Methodology

| Subtask | Cells | Procedure and outcome |
|---|---|---|
| DC-02.1 — Read HTML Response | 1–5 | Read text, check type, length and marker. |
| DC-02.2 — HTML Parsing | 6–7 | Parse the document and inspect the title. |
| DC-02.3 — Extract Embedded JSON | 8–9 | Guard script lookup and extract text. These cells have no separate numbered heading. |
| DC-02.4 — JSON Deserialization | 10–11 | Decode JSON and inspect root keys. |
| DC-02.5 — Explore Nested JSON Structure | 12–18 | Inspect dictionary keys, types, lengths and counters. |
| DC-02.6 — Extract Listings | 19–22 | Isolate three arrays and inspect the first normal record's 84 keys and types. |
| DC-02.7 — Feature Selection | 23–45 | Inspect nested attributes, search for mappings, combine normal then sticky records and project 26 keys. |
| DC-02.8 — DataFrame Construction | 46–50 | Build the table and inspect its head, column information and selected values. |
| DC-02.9 — Data Validation | 51–68 | Profile missingness, identifiers, types, ranges, extremes and agreement. |
| DC-02.10 — Function Implementation | [Python module](../../src/data_collection/chotot.py) | Complete. Four functions implement the V1 contract and pass automated tests. |

Cells 25–29 found four parameter IDs. Condition, manufacture year and vehicle type appeared 25 times each, capacity nine times. The first listing's `pty_characteristics` was empty. This observation applies only to that listing.

Cell 45 uses the following projection. Absent keys and explicit nulls both become Python `None` before pandas infers types.

```python
record = {field: listing.get(field) for field in RAW_FIELDS}
```

### DC-02.10 — Function Implementation and Testing

The caller supplies HTML text. `check_extraction.py` reads the local file for manual inspection. The module performs no file or network access. Its entry point `parse_page` composes the other three functions and passes `RAW_FIELDS` as explicit DataFrame columns, including on empty pages.

[Shared fixtures](../../tests/conftest.py) build synthetic JSON and HTML and define the expected schema independently. Related scenarios share parameterized cases or assertions, so the 39 scenario IDs do not correspond one-to-one to pytest items.

| Scenarios | Function | Verified behavior |
|---|---|---|
| TC-01–08 | `extract_next_data` | Select the correct script, preserve objects and Vietnamese text, reject missing scripts and non-object roots with `ValueError`, and propagate `JSONDecodeError` for malformed JSON. |
| TC-09–19 | `extract_listings` | Require nested paths, arrays and dictionary entries. Preserve input, normal-before-sticky order and duplicates. Ignore gallery entries. |
| TC-20–29 | `select_fields` | Enforce 26 unique ordered keys, exclude extras, preserve input, record order, nested parameters, zeros, false and null values. Absent keys yield `None`. |
| TC-30–39 | `parse_page` | Verify complete synthetic pages, exact values, Unicode, duplicates, error propagation and empty shape (0, 26). Compare missingness separately from values with pandas frame assertions to accommodate different null representations. |

[Unit tests](../../tests/test_chotot.py) contributed 29 items. [Integration tests](../../tests/test_chotot_integration.py) contributed six mandatory items and one optional regression. The latter checks only aggregate shape, placement counts, missingness and duplicate counts against cells 20, 47, 53, 54 and 68. It skips when the file is absent.

| Offline run | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Repository with local snapshot | 36 | 0 | 0 |
| Temporary tree containing only module and tests | 35 | 0 | 1 |
| Full suite under coverage.py | 36 | 0 | 0 |

The module reached **41/41 statements and 13/13 branches (100% each)**. No production defect was found. Coverage applies to this implementation and cannot establish compatibility with future site changes or validate source semantics.

## 6. Raw Data Schema V1

Field order follows cell 43. Types and missingness come from cells 49 and 52–57. Roles describe possible downstream uses. “Observed” confirms the representation in this sample only. “Matched” indicates a comparison with another source field. No official codebook was established.

| Field | Observed dtype | Semantic type | Description | Missing count | Missing rate | Intended role | Verification status |
|---|---|---|---|---:|---:|---|---|
| `motorbikebrand` | int64 | Categorical | Brand code | 0 | 0% | Vehicle feature | Mapping unresolved |
| `motorbikemodel` | int64 | Categorical | Model code | 0 | 0% | Vehicle feature | Mapping unresolved |
| `motorbiketype` | int64 | Categorical | Vehicle type code | 0 | 0% | Vehicle feature | Example label only |
| `motorbikecapacity` | float64 | Categorical | Displacement band code | 16 | 64% | Vehicle feature | Sample pairs checked |
| `regdate` | int64 | Numerical | Manufacture year | 0 | 0% | Age derivation | Matched |
| `mileage` | int64 | Ordinal candidate | Mileage band code | 0 | 0% | Grouped usage | Inferred |
| `mileage_v2` | int64 | Numerical candidate | Reported mileage value | 0 | 0% | Usage feature | Unit unresolved |
| `condition_ad` | int64 | Categorical | Condition code | 0 | 0% | Segment | Mapping incomplete |
| `condition_ad_name` | str | Categorical | Condition label | 0 | 0% | Segment check | Matched |
| `params` | object | Nested | List of ID, label and value objects | 0 | 0% | Audit and mapping | Observed |
| `region` | int64 | Categorical | Region code | 0 | 0% | Location feature | Mapping unchecked |
| `region_name` | str | Categorical | Region label | 0 | 0% | Location reference | Observed |
| `area` | int64 | Categorical | Local area code | 0 | 0% | Location feature | Mapping unchecked |
| `area_name` | str | Categorical | Local area label | 0 | 0% | Location reference | Observed |
| `company_ad` | object | Categorical | Company indicator | 9 | 36% | Seller feature candidate | Null meaning unresolved |
| `is_shop_verified` | bool | Categorical | Shop verification flag | 0 | 0% | Seller feature candidate | Observed |
| `price` | int64 | Numerical | Advertised amount in VND | 0 | 0% | Target candidate | Matched |
| `price_string` | str | Text metadata | Formatted amount | 0 | 0% | Target audit only | Matched |
| `is_price_not_valid` | bool | Boolean metadata | Source price warning | 0 | 0% | Quality check | Observed |
| `list_id` | int64 | Identifier | Listing key | 0 | 0% | Duplicate check | Unique in sample |
| `ad_id` | int64 | Identifier | Ad key | 0 | 0% | Duplicate check | Unique in sample |
| `orig_list_time` | float64 | Temporal metadata | Timestamp-like number | 2 | 8% | Time audit | Semantics unresolved |
| `date` | str | Text metadata | Display time, sometimes relative | 0 | 0% | Time context | Observed |
| `is_sticky` | bool | Boolean metadata | Sticky placement flag | 0 | 0% | Sampling audit | Counts agree |
| `status` | str | Categorical metadata | Listing state | 0 | 0% | Eligibility check | Observed |
| `category` | int64 | Categorical metadata | Category code | 0 | 0% | Scope check | Observed |

## 7. Data Quality Assessment

### 7.1. Dataset Overview

Cells 47–50 and 68 show 25 records, 26 columns, 20 normal (80%) and five sticky (20%). All 25 were active, category `2020`, and marked `Đã sử dụng` (used). None were marked new. Across the table, 623 of 650 top-level cells were populated (95.85%, calculated). A populated list does not guarantee complete nested attributes.

### 7.2. Missing Value Analysis

| Field | Missing | Rate | Observed non-null values |
|---|---:|---:|---|
| `motorbikecapacity` | 16 | 64% | Eight code 3, one code 1 |
| `company_ad` | 9 | 36% | 16 true |
| `orig_list_time` | 2 | 8% | 23 timestamp-like values |

The other 23 fields had no missing entries (cells 52–53, 57). Counts overlap potentially across rows, so 27 missing cells cannot be interpreted as 27 incomplete records.

### 7.3. Duplicate Detection

Cells 54–55 counted 25 distinct values and zero duplicates independently for each of `list_id` and `ad_id`. The all-occurrences filter on duplicated listing IDs returned an empty table. Distinct IDs cannot rule out relisting the same motorcycle.

### 7.4. Data Type Validation

Cells 49 and 56 report 13 `int64`, six `str`, three `bool`, two `float64` and two `object` columns. Missing capacity codes and timestamps coexist with floating-point storage. After checking integrality, nullable pandas `Int64` could preserve both fields without fractional notation. Nullable `boolean` could retain unknown company status. Keep nested parameters structured. These conversions were not applied. Integer storage alone does not justify arithmetic on codes.

### 7.5. Range Validation

Cells 58–61 supply the summaries below. Means and sample standard deviations use the notebook display precision.

| Field | Minimum | Q1 | Median | Q3 | Maximum | Mean | Sample SD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Price (VND) | 3,300,000 | 7,000,000 | 13,500,000 | 33,000,000 | 525,000,000 | 4.249294e7 | 1.023495e8 |
| Manufacture year | 2002 | 2011 | 2015 | 2019 | 2026 | 2015.64 | 5.815783 |
| Mileage code | 1 | 1 | 3 | 6 | 37 | 5.84 | 8.429512 |
| Mileage v2 | 1 | 10 | 10,000 | 27,000 | 999,999 | 58,218.4 | 197,994.495928 |

No price was non-positive or flagged by the source. Zero years failed $0 < regdate \le 2026$, using the notebook's fixed reference year. Neither mileage field had negative values. The code statistics reproduce the notebook output and have no distance interpretation. These checks establish basic ranges only.

### 7.6. Outlier Detection

Cells 62–63 flag values strictly outside the following fences, recalculated here from cell 58.

$$
IQR=Q_3-Q_1,\qquad L=Q_1-1.5\,IQR,\qquad U=Q_3+1.5\,IQR
$$

| Variable | IQR | L | U | Flagged observations |
|---|---:|---:|---:|---|
| Price (VND) | 26,000,000 | −32,000,000 | 72,000,000 | 525,000,000 (1/25, 4%) |
| `mileage_v2` | 26,990 | −40,475 | 67,485 | 100,000 twice and 999,999 once (3/25, 12%) |

The high asking price belongs to a 2026 motorcycle with mileage value 4,988. A premium model or entry error could explain it. The two 100,000 values occur for 2011 and 2013 motorcycles and could reflect heavy use or rounding. The 2002 motorcycle's 999,999 could represent a placeholder or an input limit. None of these explanations was verified. **Statistical flags do not establish invalidity.** Negative lower fences also illustrate why independent domain checks matter.

### 7.7. Consistency Validation

| Cells | Comparison across 25 records | Result |
|---|---|---|
| 65 | Remove literal periods and `đ`, trim whitespace and convert `price_string` to numeric. Compare with `price`. | 0 unparseable, 0 mismatches |
| 66 | Convert the first matching `params` value for `regdate` to numeric and compare with the top-level year. | 0 unparseable, 0 mismatches |
| 67 | Compare `condition_ad_name` directly with the parameter value for ID `condition_ad`. | 0 missing labels, 0 mismatches |

Agreement shows internal consistency. Both representations may originate from the same seller input.

## 8. Semantic Analysis and Findings

**Verified observation — mileage pairs.** Cell 64 groups the finer-grained values by code. These are observed ranges, with no evidence for the unobserved gaps.

| `mileage` | Count | Minimum `mileage_v2` | Maximum | Median |
|---:|---:|---:|---:|---:|
| 1 | 9 | 1 | 4,988 | 10 |
| 2 | 3 | 6,000 | 9,999 | 8,386 |
| 3 | 1 | 10,000 | 10,000 | 10,000 |
| 4 | 2 | 16,000 | 18,000 | 17,000 |
| 5 | 3 | 20,000 | 23,000 | 20,000 |
| 6 | 2 | 27,000 | 28,000 | 27,500 |
| 7 | 2 | 30,000 | 30,205 | 30,102.5 |
| 21 | 2 | 100,000 | 100,000 | 100,000 |
| 37 | 1 | 999,999 | 999,999 | 999,999 |

**Inferred hypothesis — mileage bands.** Codes 1–7 fit successive 5,000-unit bands starting at zero, and code 21 fits a band starting at 100,000. Code 37 at 999,999 breaks that simple extrapolation. Units, exact cutoffs and any overflow category remain unverified. Avoid treating both fields as independent measurements.

**Verified observation — capacity.** Cell 25 shows code 3's associated label when read alongside cell 24. An additional offline comparison for this report paired each top-level code with the same record's `params` entry for `motorbikecapacity`. All eight code 3 entries read `100 - 175 cc`, the single code 1 entry read `Dưới 50 cc` (below 50 cc), and 16 lacked both. These sample pairs provide no official mapping for other codes or exact boundary rules.

**Unresolved question — seller classification.** Cell 57 shows only 16 true and nine missing entries for `company_ad`. No explicit false value supports interpreting missing as private seller.

**Unresolved question — vehicle identity.** Cells 30–41 found empty `brandModelInfo.brand` and `.model` dictionaries. Recursive searches returned 25 matches each for brand, model and both mileage keys. The inspected configuration and category structures yielded no verified brand or model lookup. Cell 25's type label `Xe số` is one example only.

**Inferred hypothesis — time.** The 13-digit values around $1.8\times10^{12}$ in cells 24 and 57 resemble Unix milliseconds. The event represented, time zone for display and relation to the relative `date` text remain unresolved. Avoid deriving listing age without a reliable reference time.

**Verified observation — prediction target.** The README defines the objective as advertised asking price. Cell 65 confirms display agreement. There is no observed sale amount or collateral liquidation value. Exclude the formatted price from predictors to prevent target leakage.

## 9. Data Quality Issues Register

Severity and follow-up assignments are proposed for planning. Open items require evidence beyond the current checks.

| Issue ID | Description | Evidence | Severity | Proposed action | Target task | Status |
|---|---|---|---|---|---|---|
| Q01 | Conflicting counts | 60,627 / 10,000 / 0 | High | Count arrays locally and verify pagination semantics separately | Collection design | Open |
| Q02 | Segment coverage | 25 used, zero new | High | Reconcile scope and define segment sampling | Sampling design | Open |
| Q03 | Placement bias | 20% sticky | Medium | Compare strata and monitor repeat IDs | Sampling design | Open |
| Q04 | Sparse capacity | 64% missing | High | Preserve nulls and validate code labels | Cleaning | Open |
| Q05 | Ambiguous company flag | 36% missing, no false | Medium | Preserve unknown state | Cleaning | Open |
| Q06 | Time ambiguity | Two missing, relative display | Medium | Verify event, units and capture time | Time validation | Open |
| Q07 | Unmapped vehicle codes | Empty brand/model dictionaries | High | Obtain verified reference mappings | Feature mapping | Open |
| Q08 | Mileage encoding | Sparse codes and extreme code 37 | High | Confirm units, bands and special values | Feature mapping | Open |
| Q09 | Extreme observations | One price, three mileage flags | Medium | Review by model and year before filtering | Cleaning | Retained |
| Q10 | Duplicate coverage | Only one page checked | Medium | Test cross-page and repeated-snapshot identity | Collection QA | Open |
| Q11 | Schema drift | One script path, empty gallery | High | Monitor authorized snapshots for new layouts | Maintenance | Known failure paths tested |
| Q12 | Reproducibility | Unpinned dependencies | Medium | Recheck on environment upgrades | Maintenance | Versions documented |
| Q13 | Collection and reuse authority | No permission evidence in reviewed files | High | Document approved uses and retention limits | Governance review | Unconfirmed |
| Q14 | Target leakage | Display amount matches all prices | High | Exclude target representations from inputs | Feature selection | Identified |

## 10. Limitations and Potential Biases

A single page of 25 listings cannot represent Vietnam's regional, seasonal or price distributions. Sticky placement could overrepresent particular sellers or inventory. No comparison with new motorcycles is possible. Sparse categories make quartile fences and inferred mappings sensitive to individual records. The page's embedded state can change across builds, and an empty gallery provides no example of its record format. Offline access alone establishes no permission for automated collection or model training.

## 11. Technical Decisions

The following rationales describe effects of the observed workflow. The notebook contains no separate decision log.

| Observed choice | Practical rationale and evidence |
|---|---|
| Read embedded JSON | Structured arrays expose codes, labels and nested parameters together without per-card HTML selectors (8–25). |
| Keep source names | Direct projection preserves traceability to listing keys (43–45). |
| Include both populated arrays | Retains all observed records and supports separate placement analysis via `is_sticky` (28, 68). |
| Keep missing values | Enables coverage measurement without inventing seller or vehicle attributes (45, 52–57). |
| Retain outliers | Separate filtered tables allow inspection while preserving the original sample (62–68). |
| Separate extraction and validation | The raw table precedes diagnostics. No cleaned dataset was produced (45–68). |
| Limit personal information | The allowlist omits account identifiers and names visible in the source key inventory (21–22, 43). Nested content and listing IDs still require care. |

## 12. Next Steps

**Conditional follow-up.** Establish permitted collection, storage, retention, cleaning and training uses first. Within approved scope, sample across pages, times, placements and conditions, record capture context, and check duplicate IDs across batches. Keep raw observations separate from cleaned outputs. Validate mappings, review extremes and quantify missingness by segment before choosing transformations. Confirm training permission before fitting models.

## 13. Acceptance Criteria and Status

- [x] DC-02.1 — Read the local UTF-8 response and confirm the marker.
- [x] DC-02.2 — Parse HTML and inspect the title.
- [x] DC-02.3 — Locate and extract the JSON script text.
- [x] DC-02.4 — Decode the root dictionary.
- [x] DC-02.5 — Trace nested listing paths and inspect counters.
- [x] DC-02.6 — Identify 20 normal, five sticky and zero gallery entries.
- [x] DC-02.7 — Select 26 raw fields and investigate mappings.
- [x] DC-02.8 — Construct the 25 × 26 DataFrame.
- [x] DC-02.9 — Complete preliminary diagnostics and consistency checks.
- [x] DC-02.10 — Implement all four functions and verify the V1 contract with mandatory offline tests.

## 14. Reproducibility

1. Verify that the plural-named notebook and local HTML file in Sections 1 and 3 are available. The notebook was untracked at review time and `.gitignore` excludes raw data. A fresh checkout may lack both.
2. Use an existing offline Python environment with pandas, beautifulsoup4 and a Jupyter-compatible kernel. Match Python 3.12.16 where possible. Package-dependent string inference may differ.
3. Open the notebook with the kernel working directory set to `notebooks/` so `../data/raw/chotot_listing_sample.html` resolves correctly. Run cells in order in a fresh kernel without saving changes. No live URL access is required.
4. Compare text lengths with Section 4, then verify shape, missing counts, ID uniqueness, the 1/3 price and mileage flag counts respectively, and zero comparison failures. Keep the reference year at 2026 for this comparison.
5. Keep the HTML and detailed notebook displays private. Share aggregate diagnostics only.

This report uses saved execution outputs and independent offline checks of the local snapshot. A full kernel rerun and exact package-version reproduction were not performed.

### Automated verification

From the repository root, use an environment provisioned with `requirements-dev.txt`, which includes runtime requirements. The offline run used Python 3.12.16, pandas 3.1.1, beautifulsoup4 4.15.0, pytest 8.4.2 and coverage.py 7.4.4. Locally cached pytest packages were used with third-party plugin autoload disabled because an unrelated plugin failed to import. pytest-cov was unavailable, so coverage.py measured branches directly.

```bash
python -m pytest tests/ -v
python -m coverage run --branch --include=src/data_collection/chotot.py -m pytest tests/ -q
python -m coverage report -m
```

The automated suite requires neither Jupyter nor the notebook. To run only mandatory cases when the sample is present, add `-k "not optional_local_snapshot"` to the pytest command.
