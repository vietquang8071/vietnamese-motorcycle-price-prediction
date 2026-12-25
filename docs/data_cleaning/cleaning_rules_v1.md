# TASK-03.2 — Cleaning Rules V1

Implemented for source release 1. The owner approved R06, R09, R10, R12 and R14 for offline cleaning. Evidence and counts refer to [the v1 investigation](task_03_1_data_quality_investigation.md). Supported means directly grounded in source structure or documented units. Proposed indicates a design choice. Proposed and supported labels preserve the original evidence assessment. All R01–R16 actions are implemented.

## Ordered decisions

Apply R01 first. Keep decoded input and source record position for audit. Evaluate blank reasons before trimming. Apply R03 to a copy before full-string tests. For quantities use ASCII case-insensitive full matches. Q means an optional sign, ASCII digits and an optional decimal point followed by digits. Allow zero or one normalized space before units. Reject numeric overflow and nonfinite results. The notebook contains executable patterns and synthetic assertions.

|ID and scope|Problem, evidence and affected count|Trigger and action|Reason and edge cases|Synthetic example and future verification|Status|
|---|---|---|---|---|---|
|R01 input|Release drift, 0 failures on 7,857 rows|Require readable pinned v1 bytes, digest, size, manifest, ordered eight fields, valid record widths and profile agreement. Stop on mismatch|Protect reproducibility across quoted newlines. Compare inference labels separately across pandas versions|Changed byte or duplicate header fails before output. Quoted newline passes|Supported|
|R02 all fields|61 empty and 727 whitespace-only, zero literal markers detected|Map empty or Unicode whitespace-only to null with separate reasons. Preserve other tokens for field checks|No verified literal sentinel. Do not infer NA automatically|Spaces become null, literal NA in location remains text|Supported|
|R03 text|57 names and 7,846 mileage strings change including blank cases|NFC, strip edges, collapse whitespace runs to one ASCII space, preserve case|Six name and three mileage collision groups. Case folding risks further merges|Two spaces inside Model  X become one. Repeating normalization is stable|Proposed|
|R04 model_name|1,718 normalized names, zero blanks, three case collision groups|Retain normalized string or null. Report many-to-one spellings|Years and cc may describe variants. No fuzzy merge or extraction|X 125cc 2018 keeps all tokens. X and x stay distinct|Proposed|
|R05 model_year|7,857 integer years, four before 1980, zero after 2021|Require signed integer syntax and positive year. Null malformed or nonpositive. Flag years beyond release year or before 1980 for review only|Publication is a reference, vintage is possible. The decade screen is descriptive|1975 retained with flag, 2022 flagged, 0 null, 2010.5 fails|Proposed|
|R06 kms_driven|5,869 parsed, 1,985 mileage repeats and 3 Yes failures|Accept Q km, flag zero and retain. Null negatives and unmatched strings|Distance cannot be reconstructed from fuel economy|12 Km yields 12, Mileage 12 Kmpl fails, 0 Km flagged|Owner approved|
|R07 owner|All 7,857 labels match four documented positions|Identity mapping for first owner, second owner, third owner, fourth owner or more. Preserve and flag other nonblank labels|Last label is open-ended. No numeric encoding|Fourth owner or more with capital F is flagged, lowercase passes|Supported|
|R08 location|19 empty, 561 distinct, 43 descriptor matches|Preserve normalized nonblank seller location. Report descriptor hits in aggregate|Administrative level unverified. No geographic grouping|Example District stays intact. Missing stays null|Supported|
|R09 mileage|6,879 accepted, 738 blank, 240 failures|Accept Q kmpl with optional Mileage prefix per TASK-03.4. Null nonpositive values, Kms, ranges, cooling text and bare numbers|A range lacks one supported scalar. Kms lacks a fuel denominator|32.5Kmpl yields 32.5, 30-40 kmpl and 0 kmpl null|Owner approved|
|R10 power|7,398 accepted including 11 RPM suffixes, 31 blanks, 428 failures|Accept Q bhp optionally followed by space, @ or at, space, integer RPM with optional single thousands comma, space and rpm. Null nonpositive or unmatched values|PS, kW, hp, mixed ratings and bare values require unit or precedence decisions. RPM is ancillary|10 bhp @ 8,000 rpm yields 10. Reject 10 PS, 125 cc and dual ratings|Owner approved|
|R11 predictor failures|2,656 unmatched numeric predictors, zero negative readings|Null only the affected numeric field. Preserve distinct blank, unsupported unit, range, syntax and invalid quantity reasons|Avoid silently losing rows. Zero distance has a separate policy|An invalid power leaves the price and other predictors intact|Proposed|
|R12 price|31 zeros, 7,826 positive, zero other invalid|Require finite Q greater than zero. Null invalid targets in audit copy and exclude from eligibility by one reason in order blank, nonfinite, malformed, negative, zero|Zero meaning unknown. Never impute. Preserve valid fractions|0 excluded with zero reason, 12.50 eligible, infinity excluded|Owner approved|
|R13 full duplicates|Zero exact, normalized or parsed repeats|Report repeated full tuples at each stage and retain every position|Formatting collisions cannot prove identity|Two equal rows yield one group, two affected and one excess|Proposed|
|R14 related observations|277 repeated positive-target predictor groups and 268 proxy groups|Report seven-key repeats including nulls and complete model/year/km/owner proxies separately. Retain all. Review grouping before validation|Nulls can overgroup. Price cannot define future assignment|Equal keys with different prices remain two records in one warning group|Owner approved|
|R15 extremes|One INR 3,000,000 maximum, km up to 1,000,000|Report parsed extrema and retain values passing field rules|No evidence for automatic cutoffs. Quantiles are descriptive|A positive high price survives unchanged|Supported|
|R16 output and audit|7,857 retained positions, 31 ineligible|Require schema, unique audit position, count reconciliation, per-rule counts and exclusion ledger before publication. Fail on discrepancy|Multiple field flags can refer to one row. Keep audit identifiers outside predictors|Two bad fields and zero target yield one exclusion. Missing position fails reconciliation|Proposed|

## Proposed derived schema and simulated impact

Use pandas nullable types. Raw bytes stay immutable. A future cleaned audit population retains every record. Only its eligible subset requires non-null positive price. The observed prices are integral. Float64 permits fractional INR should a separately verified release require it. Keep original lexical values accessible through source positions.

|Source → output|Type and unit|Text changes|Parsed|Failed|Nulls in all rows|Nulls among eligible|
|---|---|---:|---:|---:|---:|---:|
|model_name → model_name|string|57|—|—|0|0|
|model_year → model_year|Int64 year|0|7857|0|0|0|
|kms_driven → kms_driven|Float64 km|0|5869|1988|1988|1983|
|owner → owner|string|0|—|—|0|0|
|location → location|string|0|—|—|19|19|
|mileage → mileage_kmpl|Float64 km/L|7846|6879|240|978|975|
|power → power_bhp|Float64 BHP|0|7398|428|459|453|
|price → price_inr|Float64 INR|0|7857|0|31|0|

Simulated nulls total 788 blank cells + 2,656 parse failures + 31 invalid targets = 3,475 cells across 3,085 distinct rows. Text changes overlap blanks. The 61 original empty strings are included. No full-row duplicate groups were introduced. All 7,857 records reconcile to 7,826 eligible plus 31 excluded from supervised use. Preserve missing predictors. Any later statistical imputation or learned transformation must fit exclusively within training partitions.

## Implementation and verification

Owner approval covers conservative nulling of contaminated distance, ambiguous mileage and power, zero-target exclusion and future grouping sensitivity. No unit conversions or target repairs are assumed. The [scalar tests](../../tests/test_data_cleaning.py) cover R02–R12 and R15. [Integration tests](../../tests/test_data_cleaning_integration.py) cover R01, combined reasons, R13–R14 and R16. The [production verification](task_03_data_cleaning.md) reconciles all rules against the pinned release. Reconcile nulls and duplicate groups against the aggregate JSON for the pinned release. Record source digest, rules version, counts by reason and distinct affected positions in a private audit ledger. Publish aggregates only. Training rights need separate confirmation.
