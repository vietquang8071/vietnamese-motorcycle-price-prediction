# Kaggle used bikes India — raw schema v1

The ordered header below comes from version 1 of the approved archive. All eight columns are required. Individual values may be missing. Descriptions and units follow the [publisher's source dictionary](https://api.kaggle.com/v1/datasets/view/ropali/used-bike-price-in-india).

| Column in source order | Expected CSV content | Observed pandas dtype | Meaning |
|---|---|---|---|
| model_name | text | str | Model description, potentially including year or engine information |
| model_year | integer text | int64 | Year the model was built. Age at observation is unknown |
| kms_driven | quantity text | str | Distance driven in km |
| owner | categorical text | str | Current owner's position in the ownership sequence |
| location | text | str | Seller location. Geographic granularity is unverified |
| mileage | quantity text | str | Publisher describes fuel economy in km per litre of petrol |
| power | quantity text | str | Publisher describes engine power in brake horsepower (BHP) |
| price | numeric text | int64 | Target, observed price in INR. Asking versus transaction status is unknown |

Accept UTF-8 CSV with standard comma delimiters, quoted fields and embedded line breaks. Require a readable file, unique exact header in source order, at least one data record and eight fields per record. Reject malformed quoting, short or long records, additional, missing or reordered columns. Review a different checksum as a new release before acquisition. Unit labels describe the dictionary and do not validate each value.

Only empty fields count as missing. Preserve whitespace, literal tokens, duplicates, signs and raw bytes. Dtypes use pandas inference (observed with pandas 3.1.1). Exact duplicates count occurrences after the first across all decoded source fields. Distinct values exclude empty fields and retain lexical distinctions. The target diagnostic parses finite numbers separately. Invalid or zero values remain in the raw data. Physical identity, category validity, unit normalization and plausibility are downstream questions.
