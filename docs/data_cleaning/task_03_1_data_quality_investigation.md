# TASK-03.1 — Data quality investigation

## Objective and reproduction

Measure source defects and simulate the [proposed rules](cleaning_rules_v1.md) before implementation. Run the [notebook](../../notebooks/03_data_quality_investigation.ipynb) sequentially from the root or notebooks directory with pandas and a Python kernel. It rewrites only the [aggregate JSON](data_quality_investigation.json). Local investigation follows owner authorization and the [TASK-02 publisher evidence](../data_collection/task_02_public_dataset_acquisition.md). Upstream rights, training permission and raw redistribution remain unresolved.

The pinned ropali/used-bike-price-in-india release 1 matched SHA-256 `9ec4441163abb7092e1c752f7b37a071d92a2c4ab107a5292366e2b34681975a` before and after analysis. File size was 727,407 bytes. The acquisition validator confirmed UTF-8 CSV structure, record widths and ordered header. The manifest and profile agreed with the file. Independent CSV decoding preserved embedded line breaks, literal strings and empties. All calculations below use copies. Inferred dtypes are diagnostic only.

## Source profile

Each column has 7,857 values. Distinct counts and cardinality exclude only empty strings. L/R counts include whitespace-only fields. The notebook's explicit marker vocabulary matched zero cells. Other literal tokens remain unclassified until supported by evidence.

|Column in order|Inferred|Meaning|Empty (%)|Distinct|Cardinality|L/R|Whitespace only|Changed by text normalization|
|---|---|---|---:|---:|---:|---:|---:|---:|
|model_name|str|model description|0 (0.000%)|1724|0.21942|1/1|0|57|
|model_year|int64|year|0 (0.000%)|36|0.00458|0/0|0|0|
|kms_driven|str|km|0 (0.000%)|1801|0.22922|0/0|0|0|
|owner|str|ownership category|0 (0.000%)|4|0.00051|0/0|0|0|
|location|str|seller location|19 (0.242%)|561|0.07157|0/0|0|0|
|mileage|str|km/L|11 (0.140%)|117|0.01491|7846/729|727|7846|
|power|str|BHP|31 (0.395%)|272|0.03476|0/0|0|0|
|price|int64|INR|0 (0.000%)|1627|0.20708|0/0|0|0|

Across 62,856 cells, 61 empty fields affect 61 rows. Including whitespace yields 788 blanks across 759 rows. The 727 additional blanks all occur in mileage. Three mileage string groups collide after text normalization.

- Model descriptions contain 56 cases of repeated internal whitespace. NFC changes none of the 28 non-ASCII rows. Trimming and collapsing whitespace changes 57 values, creates six collision groups and leaves 1,718 distinct names and zero blanks. Case folding would combine three additional groups. All names contain a year-like token, 5,761 contain a digit followed by cc and 1,004 contain a standalone two or three digit token. The limited currency and price keyword scan found zero matches. Indirect target information remains possible.
- Owner frequencies are first owner 6,817, second owner 833, third owner 134 and fourth owner or more 73. These represent ownership sequence per the publisher. All labels match exactly.
- Location and owner show zero case collisions, non-ASCII characters, internal whitespace runs or normalization changes. Location contains 43 matches to the descriptor screen (district, city, road, nagar, village or dist). Granularity may vary. Such terms cannot establish administrative boundaries.
- All years are integers within the publication period or earlier. Four pre-1980 records warrant review as possible vintage models. Observation dates are unavailable.

Year frequencies (year=count)

1950=2, 1970=1, 1978=1, 1982=7, 1985=1, 1986=3, 1990=4, 1991=4, 1993=2, 1994=2, 1996=4, 1997=5, 1998=4, 1999=3, 2000=7, 2001=10, 2002=8, 2003=12, 2004=27, 2005=44, 2006=62, 2007=80, 2008=92, 2009=161, 2010=210, 2011=268, 2012=332, 2013=443, 2014=620, 2015=785, 2016=1026, 2017=1160, 2018=1101, 2019=895, 2020=380, 2021=91

## Full-string parsing experiment

N denotes a run of digits. Shapes preserve case and spacing after whitespace normalization. Each accepted shape yields the named unit. Rejecting a shape here means flagging the field and simulating null. Blank counts include whitespace. No thousands separators appear in measured quantities. Commas in RPM suffixes group thousands. Decimal points appear in fuel economy and power.

|Field|Shape|Total|Parsed|Failed|Blank|Output|
|---|---|---:|---:|---:|---:|---|
|model_year|`N`|7857|7857|0|0|year|
|kms_driven|`Mileage N Kmpl`|1843|0|1843|0|null|
|kms_driven|`Mileage N Kms`|118|0|118|0|null|
|kms_driven|`Mileage N-N Kmpl`|8|0|8|0|null|
|kms_driven|`Mileage N.N Kmpl`|5|0|5|0|null|
|kms_driven|`Mileage NKmpl`|11|0|11|0|null|
|kms_driven|`N Km`|5869|5869|0|0|km|
|kms_driven|`Yes Km`|3|0|3|0|null|
|mileage|`(blank)`|738|0|0|738|null|
|mileage|`Liquid Cooled`|36|0|36|0|null|
|mileage|`N`|4|0|4|0|null|
|mileage|`N KMPL`|1|1|0|0|km/L|
|mileage|`N Kmpl`|1843|1843|0|0|km/L|
|mileage|`N Kms`|118|0|118|0|null|
|mileage|`N kmpl`|4710|4710|0|0|km/L|
|mileage|`N-N`|22|0|22|0|null|
|mileage|`N-N Kmpl`|8|0|8|0|null|
|mileage|`N-N kmpl`|52|0|52|0|null|
|mileage|`N.N Kmpl`|5|5|0|0|km/L|
|mileage|`N.N kmpl`|71|71|0|0|km/L|
|mileage|`NKmpl`|11|11|0|0|km/L|
|mileage|`Nkmpl`|238|238|0|0|km/L|
|power|`(blank)`|31|0|0|31|null|
|power|`N BHP`|7|7|0|0|BHP|
|power|`N BHP at N rpm`|1|1|0|0|BHP|
|power|`N Bhp`|37|37|0|0|BHP|
|power|`N Kw`|5|0|5|0|null|
|power|`N bhp`|2189|2189|0|0|BHP|
|power|`N bhp @ N,N rpm`|4|4|0|0|BHP|
|power|`N-N BHP (Approx., not officially announced)`|1|0|1|0|null|
|power|`N.N`|42|0|42|0|null|
|power|`N.N BHP`|65|65|0|0|BHP|
|power|`N.N Bhp`|500|500|0|0|BHP|
|power|`N.N Bhp @ N rpm`|2|2|0|0|BHP|
|power|`N.N KW (N.N BHP)`|3|0|3|0|null|
|power|`N.N KW (N.N Ps)`|28|0|28|0|null|
|power|`N.N PS`|125|0|125|0|null|
|power|`N.N bhp`|4558|4558|0|0|BHP|
|power|`N.N bhp @ N rpm`|1|1|0|0|BHP|
|power|`N.N bhp @ N,N rpm`|3|3|0|0|BHP|
|power|`N.N hp / N kW`|1|0|1|0|null|
|power|`N.N kW (N BHP)`|1|0|1|0|null|
|power|`N.N kW (N.N Ps)`|5|0|5|0|null|
|power|`N.N kW (N.NPS)`|3|0|3|0|null|
|power|`N.N kw`|32|0|32|0|null|
|power|`N.N ps`|76|0|76|0|null|
|power|`N.NPS`|36|0|36|0|null|
|power|`N.Nbhp`|14|14|0|0|BHP|
|power|`N.Nhp`|14|0|14|0|null|
|power|`N.NkW (N.N Ps)`|43|0|43|0|null|
|power|`N.Nps`|13|0|13|0|null|
|power|`Nbhp`|17|17|0|0|BHP|
|price|`N`|7857|7857|0|0|INR|

Every one of the 1,985 distance fields starting with Mileage repeats the normalized mileage value after the prefix. This supports field contamination, with unknown cause. Three Yes strings lack numbers. One zero km is ambiguous and retained for review. The maximum of one million km needs corroboration.

Mileage failures comprise 118 Kms labels, 82 ranges, 36 cooling descriptions and four bare numbers. Neither a distance label nor a range supplies one unambiguous fuel economy. The 5 and 104 km/L endpoints merit review. Power includes 11 usable RPM annotations. PS and kW can in principle be converted under verified definitions. Generic hp, dual ratings, approximate ranges and bare values require a decision on units, precision and precedence. No cc value was accepted. Single positive ratings up to 197.3 BHP remain plausible pending validation.

## Numeric diagnostics

Quantiles use all parsed values, including zero targets. Valid counts apply the simulated semantic policy. No negative values occurred. Quantiles are descriptive, with no fitted cutoffs.

|Field|Parsed|Blank|Failed|Invalid|Valid|Min|P01|P25|Median|P75|P99|Max|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|kms_driven|5869|0|1988|0|5869|0|500|8903|17000|30000|95660|1e+06|
|mileage|6879|738|240|0|6879|5|5|35|40|58|95|104|
|model_year|7857|0|0|0|7857|1950|2003|2014|2016|2018|2021|2021|
|power|7398|31|428|0|7398|7|7.5|14.3|19.1|24.5|82.7|197.3|
|price|7857|0|0|31|7826|0|10500|42000|75000|125000|778950|3e+06|

### Price eligibility

All prices are finite integers. Missing, nonnumeric and negative counts are zero. Positive prices span INR 2,000 to 3,000,000, with one record at the maximum. The 31 zeros cover 28 normalized model names and 13 years. None has an empty source field. Twelve have a null predictor under the simulation and 25 share a model name with a positive price. The pattern permits placeholders, entry errors or an undocumented convention. It establishes no specific cause. Hold these 31 out of regression pending review. Preserve expensive records and avoid target imputation.

## Duplicate sensitivity

Affected counts include the first record. Excess sums group size minus one. Missing keys compare equal. On this file, replacing zero targets by null preserves their equality pattern. The seven predictors are all columns except price.

|Comparison|Groups|Affected|Excess|
|---|---:|---:|---:|
|All eight original fields|0|0|0|
|All eight after text normalization|0|0|0|
|All eight after parsing, also identical predictors with identical price|0|0|0|
|Seven original predictors|280|691|411|
|Seven simulated predictors with one common price|0|0|0|
|Seven simulated predictors with differing price states including null|279|691|412|
|Seven simulated predictors, positive targets only, differing prices|277|687|410|
|Seven simulated predictors, complete keys only|55|111|56|
|Normalized model, year, parsed km and owner, complete keys only|268|584|316|

Null comparisons can group unrelated observations. Formatting and lost measurements change predictor equivalence even without creating exact row duplicates. Related listings may also differ in price, location or odometer reading. With no vehicle identifier, retain all records. Evaluate grouping repeated predictors together and sensitivity to the four-field proxy before future validation. Keep price outside assignment keys.

## Acceptance and limits

Integrity, all eight profiles, format frequencies, missingness, semantic checks, target review, duplicate diagnostics and in-memory impact reconciliation are covered by the notebook and aggregate JSON. The full suite passed 212 tests with zero failures or skips. No physical identity, exact observation date, price stage or market representativeness can be established. Owner decisions are listed in Cleaning Rules V1.
