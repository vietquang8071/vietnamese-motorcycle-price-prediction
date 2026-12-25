# TASK-03 — Offline cleaning of used motorcycle records

## Objective and evidence

Produce a reproducible audit population and a technically eligible regression input for the Indian MVP. The [acquisition manifest](../data_collection/manifests/used_bikes_india.json) identifies ropali/used-bike-price-in-india version 1. The source has 727,407 bytes, 7,857 logical records and eight fields. [Investigation](task_03_1_data_quality_investigation.md) established the formats and [Cleaning Rules V1](cleaning_rules_v1.md) records owner decisions. The [production report](data_quality_report.json) gives actual counts at the top level and regression expectations under verification.

## Reproduce

Run from the repository root after TASK-02 with the investigation JSON present. Verification used Python 3.12.16 and pandas 3.1.1. Use the same versions for byte comparison.

```bash
python -m src.data_cleaning.motorcycles --input data/raw/kaggle/used_bikes_india/1/bikes.csv
python -m pytest tests/ -v
```

Optional `--root` sets the output project directory. Input is resolved from the working directory. Use a private root with equivalent Git exclusions. No network connection is required.

## Processing and audit

1. Read one snapshot, verify SHA-256, reuse acquisition validation and decode CSV strings with embedded newlines intact. Verify the release size, counts and investigation reference before publication.
2. Assign one-based logical positions in source order. Preserve case and punctuation, normalize NFC and collapse whitespace. Distinguish empty fields from whitespace. No literal marker was verified. Keep literal NA strings in text. Flag unfamiliar owner labels without encoding them. Leave seller geography intact.
3. Parse entire normalized strings using ASCII case-insensitive expressions. A signed scalar permits a decimal point with digits on both sides. Reject thousands separators in quantities. Year requires a positive integer. Flag values outside 1980–2021 for review. Retain all four pre-1980 years. Retain the single zero distance with a flag.
4. Require km for distance. Mileage-prefixed distance is contaminated. Accept kmpl for fuel economy with an optional Mileage prefix in that column only, as explicitly requested in TASK-03.4. This extension has no effect on v1. Require bhp for power. An optional @ or at suffix accepts an integer RPM value with at most one properly placed thousands comma followed by rpm. Extract only BHP. Retain positive scalar measurements. Leave ranges, ambiguous units and alternative power units unresolved.
5. Apply the positive finite INR rule to the target. Keep every audit position. Select eligible rows in original order solely by valid price. No imputation, clipping or automatic duplicate removal occurs.
6. Compute duplicate diagnostics, check reconciliation and compare with the investigation. Stage files in the destination directories, read back with declared types and compare frames, then replace each file with the report last. Reject unsafe aliases, raw destinations and conflicts. Ordinary replacement errors trigger rollback. This is per-file atomic replacement. A crash, rollback failure or concurrent writers can leave mixed generations. Run one writer at a time and verify report digests before consuming outputs. After failure, correct the input or filesystem problem and rerun. A prior report may represent an earlier successful run.

### Local outputs and loading

|Path|Contents|
|---|---|
|data/interim/kaggle/used_bikes_india/1/cleaned_audit.csv|source_id followed by eight canonical fields, 7,857 rows|
|data/interim/kaggle/used_bikes_india/1/cleaning_audit.csv|source_id, eight field reasons, eligible, eligible_position and exclusion_reason, 7,857 rows|
|data/processed/kaggle/used_bikes_india/1/used_bikes_india_clean.csv|Eight canonical fields only, 7,826 rows|
|docs/data_cleaning/data_quality_report.json|Deterministic aggregate diagnostics, schemas and CSV digests|

The identifier used_bikes_india:1:N references the Nth logical record after the header. Join audit files one-to-one by source_id. Eligible position is one-based and null for exclusions. Keep both positions outside model inputs. CSV uses UTF-8, LF and empty fields for nulls. Use this loader for any output by setting key to audit, metadata or eligible.

```python
import json
from pathlib import Path
import pandas as pd

report = json.loads(Path("docs/data_cleaning/data_quality_report.json").read_text())
key = "eligible"
artifact = report["artifacts"][key]
frame = pd.read_csv(artifact["path"], dtype=artifact["dtypes"],
                    keep_default_na=False, na_values=[""])
assert list(frame) == artifact["columns"]
```

One reason per field permits simultaneous independent flags across columns. Empty and whitespace-only reasons precede parsing. A contaminated distance takes precedence over a range. For unmatched measurements distinguish nonfinite tokens, ranges, cooling descriptions, unsupported units and generic format failures. Semantic checks flag invalid physical values or model years. YEAR_REVIEW, ZERO_DISTANCE_REVIEW and INVALID_CATEGORY retain values. Only target reasons exclude rows. They distinguish missing, whitespace, nonfinite, malformed, negative and zero prices. A blank reason means no flag. Aggregate text change counts include ordinary normalization.

## Production reconciliation

All expected counts matched. 7,857 raw = 7,857 audit = 7,826 eligible + 31 ZERO_TARGET. No duplicate or outlier exclusions. Observed eligible INR minimum, median and maximum were 2,000, 75,000 and 3,000,000. Distance retained the 1,000,000 km maximum. Model names changed in 57 records, reducing 1,724 distinct strings to 1,718 with six collision groups.

|Canonical column|Type|Audit nulls expected = actual|Eligible nulls expected = actual|
|---|---|---:|---:|
|model_name|string|0|0|
|model_year|Int64|0|0|
|kms_driven|Float64|1988|1983|
|owner|string|0|0|
|location|string|19|19|
|mileage_kmpl|Float64|978|975|
|power_bhp|Float64|459|453|
|price_inr|Float64|31|0|

61 original empties + 727 whitespace-only + 2,656 parsing failures + 31 zero targets = 3,475 nulls in 3,085 audit rows. Distance parsed 5,869 and rejected 1,985 mileage expressions and three Yes entries. Fuel economy parsed 6,879 with 738 blanks and 240 unsupported. Power parsed 7,398 including 11 RPM annotations with 31 blanks and 428 unsupported.

### Duplicate diagnostics

All figures matched TASK-03.1. Groups require at least two records. Affected includes the first, excess excludes it. Empty source strings compare equal. Parsed nulls form shared keys and count as a distinct target state. Complete and proxy checks require every grouping field. Equal attributes cannot establish vehicle identity. Null equality can inflate overlap, while changing odometer values can conceal related listings.

|Population and key|Groups|Affected|Excess|
|---|---:|---:|---:|
|Source, all eight decoded strings|0|0|0|
|Source, all eight normalized strings|0|0|0|
|Audit, all eight canonical fields including price|0|0|0|
|Source, seven original predictors|280|691|411|
|Audit, repeated predictors with one common target state|0|0|0|
|Audit, repeated predictors with different states|279|691|412|
|Eligible, repeated predictors with different prices|277|687|410|
|Audit, complete seven predictors|55|111|56|
|Audit, complete normalized model, year, distance and owner|268|584|316|

## Verification and limits

Baseline 212 passed in 2.65 s. Final suite 284 passed in 3.63 s. Both had zero failures and skips. Synthetic cases exercise parsing, reason precedence, multiline identity, grouping, CLI, drift, rollback and repeat runs. Two consecutive real CLI runs produced identical bytes for every file. Independent reload verified the eligible projection and ordinal mapping.

|Artifact|SHA-256|
|---|---|
|Raw before and after|9ec4441163abb7092e1c752f7b37a071d92a2c4ab107a5292366e2b34681975a|
|Cleaned audit|d8c9be796409e3c0095e57604019871ca3935bf00b0772dd00adc0cbeaf19d56|
|Audit metadata|10b738d92e702355885d8fc58c49ab95d3f2e82e751e0057ca6955116ed90de2|
|Eligible|db81b59b4ec393a70ae04e8c651f0f6a5464c8a85b5c29bd09963264936d602c|
|Report|926ffbf1f44b09457d7545a3aafcc32572a22bedcaefa68903be36699bfa1b50|

The owner approved offline cleaning only. Upstream training, redistribution, commercial and deployment rights remain unresolved. Keep all record-level outputs private. Price stage, zero meaning, observation dates and coverage remain uncertain. TASK-04 should account for missingness, repeated records and independent evaluation data. TASK-05 should check prediction-time availability and fit learned preprocessing only on training folds. Defer group assignment to evaluation design and exclude price from grouping keys.
