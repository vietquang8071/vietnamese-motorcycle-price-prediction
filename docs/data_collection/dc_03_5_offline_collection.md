# DC-03.5 — Offline collection of saved Chotot pages

Use `collect_pages(page_files: Mapping[int, str | Path])` for one batch of
UTF-8 HTML snapshots. Offline processing establishes no permission for
automated acquisition, redistribution or model training.

## Usage

Run from the repository root with local files available.

```python
from pathlib import Path

from src.data_collection.collector import collect_pages

root = Path("data/raw")
files = {1: root / "chotot_listing_sample.html"}
files.update({i: root / "chotot" / f"page{i}.html" for i in range(2, 6)})
raw_df, unique_df, report = collect_pages(files)
print(report["status"], report["termination_reason"])
for page in report["page_reports"]:
    print(page["page"], page["status"], page["raw_range"])
```

Check the batch status before using either frame. Both can contain partial
results. The caller supplies the page numbers and file associations. Keys
must be positive Python integers excluding booleans. Values must be paths
or nonblank path strings. A non-mapping raises TypeError. Invalid numbers or
path specifications raise ValueError before any page is read. File availability
is checked during processing. Gaps are allowed and never filled automatically.

## Processing and termination

Process only supplied pages, in numerical order. For each local file,
`parse_page_with_validation` extracts normal then sticky observations and
applies [Raw Data Schema v1.0](raw_schema_v1.md) independently before selection.
The collector preserves order within each page and stops at the first failure
or valid empty page.

| Event | Handling | Batch status and reason |
|---|---|---|
| PASS or WARNING with rows | Accept and continue | On exhaustion, COMPLETED / ALL_PAGES_PROCESSED |
| Empty mapping | Return two empty frames | COMPLETED / ALL_PAGES_PROCESSED |
| Valid empty page | Count as successful and stop | STOPPED_EMPTY / EMPTY_PAGE if pages remain, otherwise COMPLETED / EMPTY_PAGE |
| Read or UTF-8 decoding error | Stop before extraction | FAILED / FILE_ERROR |
| Malformed page, JSON or required structure | Stop without accepting rows | FAILED / EXTRACTION_ERROR |
| Page schema ERROR | Preserve validation report and reject page | FAILED / SCHEMA_ERROR |

The collector retains earlier accepted rows on failure. Unexpected exceptions
outside the documented read and extraction failures propagate.

## DataFrames and IDs

Both frames have the 26 ordered RAW_FIELDS columns, even with zero rows.
Before concatenation, each accepted frame receives an object array of
`list_id` values taken directly from the original dictionaries. This avoids
precision loss from inferred floats and preserves boolean, string and float
IDs as invalid. An absent ID and explicit null both appear as missing in the
frame. The page validator counts them separately. Other columns retain the
existing projection and pandas inference behavior.

The raw frame uses a sequential zero-based index and keeps every accepted
observation. [Intra-batch deduplication](dc_03_4_deduplication.md) runs once
on that frame. The independent derived frame retains the original index of
each first valid integer ID and every missing or invalid ID. Distinct listing
IDs do not establish distinct motorcycles.

## Report and provenance

The JSON-compatible report includes the schema version, batch status,
termination reason and ordered page reports. The page totals are counts.
`unprocessed_page_numbers` lists the remaining supplied keys in ascending order.

- Requested pages equal processed plus unprocessed pages. A failed page
  counts as processed. Processed pages equal successful plus failed pages.
  Warning pages are a subset of successful pages.
- Raw observations equal unique observations plus duplicates removed.
  Unique observations equal distinct valid IDs plus missing and invalid IDs.
  The latter two counts come from accepted pages' validation reports.
- Duplicate rate is the fraction removed from raw rows, or zero for no rows.

Each page report records the page number, source basename, UTC processing
start time, status, observation count, validation report and safe error code
or exception class. Collection time is unknown (`collected_at` is null).
Use neutral filenames. Basenames alone may collide, so keep the original
page mapping privately. The collector does not verify capture times or
whether the supplied page numbers match the HTML.

The half-open `raw_range` of an accepted page gives its inclusive start and
exclusive stop in the raw frame. For example, [25, 50) covers indices 25–49.
The retained indices in the derived frame use the same ranges. A rejected
page has a null range even when its source count is known. Read and structural
failures have null counts and null validation reports.

## Verification

Run `python -m pytest tests/ -v` for synthetic temporary-file tests and the
existing suite. The example above uses optional private snapshots. All five
pages passed with 110 raw rows, 100 distinct valid IDs and 100 retained rows.
Ten duplicates were removed (9.09%). No IDs were missing or invalid. This
sample provides an offline regression check only.
