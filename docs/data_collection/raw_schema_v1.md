# DC-03 — Chotot Raw Data Schema v1.0

This raw data schema applies to original JSON listing dictionaries on **one
page**. A pass says nothing about training eligibility, value accuracy or
permission to use the data. A training schema would require separate decisions.

## Evidence and scope

The [offline notebook](../../notebooks/02_multi_page_extraction.ipynb) found
97 distinct top-level keys in 110 observations from five pages, including
10 excess observations by listing ID. All 26 selected fields appeared, 19 on
every record. Seven had absent keys and none had explicit nulls or mixed
non-null types. All 387 parameter entries had three string fields.
The 71 other keys are evidence of ordinary variation. The validator inventories
them without claiming that any key is new.

These observations do not guarantee future structure. Mileage units, category
mappings, time semantics and the meaning of absent flags remain unresolved.
No ranges, mappings, parameter vocabulary or cross-field rules are enforced.

## Ordered source fields

Types refer to decoded Python values. Exact checks distinguish booleans from
integers. DataFrame dtypes can change when pandas represents missing values.

| Field | Type | Policy |
|---|---|---|
| `motorbikebrand` | `int` | Flexible |
| `motorbikemodel` | `int` | Flexible |
| `motorbiketype` | `int` | Flexible |
| `motorbikecapacity` | `int` | Flexible |
| `regdate` | `int` | Flexible |
| `mileage` | `int` | Flexible |
| `mileage_v2` | `int` | Flexible |
| `condition_ad` | `int` | Flexible |
| `condition_ad_name` | `str` | Flexible |
| `params` | `list` | Flexible |
| `region` | `int` | Flexible |
| `region_name` | `str` | Flexible |
| `area` | `int` | Flexible |
| `area_name` | `str` | Flexible |
| `company_ad` | `bool` | Flexible |
| `is_shop_verified` | `bool` | Flexible |
| `price` | `int` | Critical |
| `price_string` | `str` | Flexible |
| `is_price_not_valid` | `bool` | Flexible |
| `list_id` | `int` | Critical |
| `ad_id` | `int` | Flexible |
| `orig_list_time` | `int` | Flexible |
| `date` | `str` | Flexible |
| `is_sticky` | `bool` | Flexible |
| `status` | `str` | Flexible |
| `category` | `int` | Flexible |

## Extraction and handling

The existing `parse_page(html)` continues to return a DataFrame without
validation. Use the following entry point when validation is required.

```python
from src.data_collection.chotot import parse_page_with_validation

frame, report, listings = parse_page_with_validation(html)
```

1. `extract_next_data` requires a script with ID `__NEXT_DATA__` containing
   a JSON object. Under `props.initialState.adlisting`, `extract_listings`
   requires both `data.ads` and `stickyAds.sticky_ads` as lists of objects,
   combined normal first. Structural failures are ERRORs raised as
   `ValueError` (including `JSONDecodeError`). There is no valid page to report.
2. `validate_listing_schema(listings)` in [schema.py](../../src/data_collection/schema.py)
   accepts one list of dictionaries or raises `ValueError`. Run it before
   projection or deduplication. Combining pages first can hide a missing key.
3. `select_fields` projects 26 columns. Inspect the returned original listings
   for source values and key presence. Projection represents absence and null
   alike. Nested objects may be shared, so treat the results as read-only.
   Keep raw listings private. Use the report for aggregate diagnostics.

| Condition | Result and action |
|---|---|
| Nonempty page with either critical key absent everywhere | ERROR. Retain for inspection and exclude from validated successes |
| Individual missing critical key or explicit critical null, even if all null | WARNING. Continue with the report |
| Any wrong non-null source type or malformed parameter entry | WARNING. Continue with the report |
| Flexible absence or null, duplicate IDs, empty collection | Normal. Preserve rows and order |
| Unselected keys | INFO. Count names only |

ERROR takes precedence over WARNING. Otherwise the status is PASS.
A non-null `params` must be a list of any length, including zero. Every
item must be a dictionary with string `id`, `label` and `value`. Additional
keys and unseen IDs are allowed. A wrong container type counts as a field
mismatch. Problems inside a list count separately.

## Report

The JSON-compatible dictionary includes `schema_version`, `listing_count`,
`status` and these mappings.

- `fields` contains all selected keys in order. For each key, `absent`,
  `null`, `valid` and `unexpected` sum to the page size. `unexpected_types`
  lists distinct mismatched type names in sorted order. A valid list type
  alone does not establish that its entries are valid.
- `critical_violations` repeats only nonzero issue counts by critical field.
  Avoid summing these with the field counts.
- `nested_violations` counts non-object entries and individual missing or
  non-string required keys, including nulls. One entry can have several issues.
- `unselected_fields` counts occurrences by top-level name. No listing
  values are included in the report.

For example, a single synthetic row with integer `list_id`, null `price`
and `params` equal to `[{}]` yields this report excerpt.

```json
{
  "schema_version": "1.0",
  "listing_count": 1,
  "status": "WARNING",
  "critical_violations": {"price": {"null": 1}},
  "nested_violations": {"id.absent": 1, "label.absent": 1, "value.absent": 1},
  "unselected_fields": {}
}
```

## Reproduction

Run `python -m pytest tests/ -v` from the repository root. The schema tests
use synthetic pages. For the optional five-page verification, run the linked
notebook from a clean kernel with the DC-02 sample and pages 2–5 at the paths
in its first section. All five pages passed independently with 27, 62, 49,
58 and 49 absent flexible keys respectively. The raw frame retained 110 rows,
26 ordered columns and 100 distinct IDs. Validation performs no deduplication.
