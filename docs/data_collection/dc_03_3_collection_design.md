# DC-03.3 — Collection Pipeline Design

Collection Design v1.0 documents the implemented offline scope. One batch
processes caller-supplied UTF-8 HTML snapshots in memory. The public entry
point is [collect_pages](../../src/data_collection/collector.py).

```python
from src.data_collection.collector import collect_pages

raw_df, unique_df, report = collect_pages(page_files)
```

## Processing order and responsibilities

1. **Collection.** The caller maps positive integer page numbers to local
   paths. Boolean keys are invalid. The collector checks the mapping before
   reading files, then processes supplied pages sequentially in ascending
   numerical order. Gaps stay unfilled. Invalid configuration raises
   `TypeError` or `ValueError` before processing.
2. **Extraction.** [chotot.py](../../src/data_collection/chotot.py) reads
   embedded JSON through `parse_page_with_validation`. It requires both
   listing arrays and preserves normal rows followed by sticky rows in
   their respective source order.
3. **Validation.** [schema.py](../../src/data_collection/schema.py) checks
   original dictionaries separately for each page before field selection.
   On a nonempty page, complete absence of either critical key (`list_id`
   or `price`) is an error. Partial absence, critical nulls, unexpected
   non-null types and malformed parameter entries produce warnings.
   Flexible absence and nulls are allowed. Unselected keys are counted
   for information. See [Raw Data Schema v1.0](raw_schema_v1.md).
4. **Assembly.** For accepted rows the collector builds an object array
   from the original `list_id` values before concatenation. This preserves
   large integers and distinguishes integers from booleans, strings and
   floats even when pandas inferred a different type during projection.
   Absent and explicitly null IDs both appear as missing in the frame.
   The validation report distinguishes them. Other fields retain the
   extractor's pandas representation.
5. **Deduplication.** [deduplication.py](../../src/data_collection/deduplication.py)
   runs once on all accepted rows. It retains the first occurrence of each
   integer ID in batch order, treating normal and sticky listings equally.
   Every missing or invalid ID survives individually, including integral
   floats. First occurrence provides no guarantee of recency or accuracy.
   A listing ID cannot establish physical motorcycle identity.

## Page decisions and batch termination

| Event | Page decision | Batch outcome |
|---|---|---|
| Nonempty PASS or WARNING | Accept, record validation and continue | COMPLETED on exhaustion |
| Empty input mapping | Process no pages | COMPLETED, ALL_PAGES_PROCESSED |
| Valid empty page | Count as successful and stop | EMPTY_PAGE reason. STOPPED_EMPTY if pages remain, otherwise COMPLETED |
| Read or decoding failure | Reject and stop | FAILED, FILE_ERROR |
| Invalid JSON or required structure | Reject and stop | FAILED, EXTRACTION_ERROR |
| Schema ERROR | Reject and retain validation report | FAILED, SCHEMA_ERROR |

Check the batch status before using either frame. A failure returns the
accepted prefix and its deduplicated result. The failed page counts as
processed and contributes no rows. Later pages remain unprocessed.

## Outputs and reconciliation

Both frames preserve the 26 ordered `RAW_FIELDS`. The raw frame retains
all accepted observations with sequential zero-based indices. The independent
deduplicated frame keeps the corresponding raw indices.

The JSON-compatible report records schema version, status, termination
reason, counts and unprocessed page numbers. Each page records its number,
source basename, UTC processing time, unknown capture time (`null`), status,
observation count, validation when available and safe error information.
An accepted page's `raw_range` includes the start and excludes the stop.
Use a retained row's index to locate its page. Rejected pages have no range.
Keep the original mapping privately because basenames can collide.

- Requested pages equal processed plus unprocessed pages.
- Processed pages equal successful plus failed pages. Warning pages count
  toward successful pages.
- Raw observations equal retained observations plus duplicates removed.
- Retained observations equal distinct valid IDs plus missing and invalid ID
  observations.
- Duplicate rate is removed rows divided by raw rows, or zero for no rows.

## Offline acceptance evidence

| Milestone | Verified criterion |
|---|---|
| DC-03.1 | [Notebook](../../notebooks/02_multi_page_extraction.ipynb) combines five snapshots and measures overlap before deduplication. |
| DC-03.2 | [Schema tests](../../tests/test_schema.py) distinguish absent keys, nulls, type violations and nested violations per page. |
| DC-03.3 | This design records the implemented boundaries, decisions and outputs against the [collector contract](dc_03_5_offline_collection.md). |
| DC-03.4 | [Deduplication tests](../../tests/test_deduplication.py) verify keep-first selection, ID handling and independence under the [batch policy](dc_03_4_deduplication.md). |
| DC-03.5 | [Collector tests](../../tests/test_collector.py) cover ordering, early termination, partial results, provenance and reconciliation. |
| DC-03.6 | [Integration verification](dc_03_6_integration_verification.md) reproduced 110 raw and 100 retained rows across two runs. Only processing timestamps were excluded from report equality. |

## Governance and limitations

DC-03 remains open. DC-03.7 — Governance & HTTP Acquisition is pending.
The caller supplies page identities. Five snapshots cannot establish live
pagination behavior, market coverage or future schema stability. This
pipeline performs no HTTP acquisition or cross-batch tracking.

Public access alone establishes no usage rights. Review robots.txt, terms,
privacy requirements and permissions for automated collection, training
and redistribution separately. Until resolved, restrict work to permitted
offline analysis and synthetic data. Keep private HTML and seller details
out of version control.
