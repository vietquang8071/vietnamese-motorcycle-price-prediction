# DC-03.7.4 — Acquisition Pipeline Design v1.0

**Complete for offline integration only.** Tests use synthetic pages and
mock the network and clock. [Source permissions](dc_03_7_1_governance.md)
remain unresolved. Chotot access stays disabled.

## Interface and preflight

```python
from src.data_collection.acquisition import acquire_pages

raw_df, unique_df, report = acquire_pages(page_urls, output_dir, client=client)
```

The caller owns one open [HttpClient](dc_03_7_3_http_client.md) and supplies
a mapping of positive integer page numbers (excluding booleans) to URL
strings. Supply a private output parent as a string or Path. Configuration
errors raise TypeError or ValueError. The client's non-network
`validate_url` checks every destination against its existing exact allowlist
before storage or transmission. A denied destination raises AcquisitionError
and a closed client raises RuntimeError. No URL is generated or authorized
by the pipeline.

## Option B — two passes

1. Visit only the supplied pages in ascending numeric order. Each page has
   one `get_html` call on the same client. Its five-second minimum spacing,
   redirect checks and bounded retries apply across the batch.
2. Create a fresh private `batch_*` directory beneath the output parent for
   each nonempty request mapping. Write decoded HTML as UTF-8 with exclusive
   creation, for example `page_0001.html`. Page numbers retain gaps.
   Snapshot paths in the report are relative to the output parent.
3. Immediately parse the saved content in memory with
   `parse_page_with_validation`. Accept PASS and WARNING. Stop at the first
   failure or valid empty page. A saved but rejected snapshot stays private
   for diagnosis and is excluded from the accepted mapping. A failed write
   can leave an incomplete file. Only successful writes receive report paths.
4. Call [collect_pages](dc_03_5_offline_collection.md) once with the accepted
   mapping, including a terminal empty page. This also handles zero accepted
   pages. The offline collector rereads the files, preserves source ID types,
   combines the ordered 26-field frames and deduplicates once. Its retained
   indices and raw ranges link rows to acquisition pages by page number.

Parsing accepted pages twice costs CPU and file I/O. It permits early stopping
without another download and keeps one implementation of aggregation,
validation and deduplication. Keep the directory private and unchanged
between passes. There is no snapshot integrity check or resume mechanism.

## Outcomes and provenance

| Event | Outer status and reason |
|---|---|
| Exhaustion, including empty input | COMPLETED / ALL_PAGES_PROCESSED |
| Empty page with later supplied pages | STOPPED_EMPTY / EMPTY_PAGE |
| Empty final page | COMPLETED / EMPTY_PAGE |
| Client, storage, extraction or schema failure | FAILED / HTTP_ERROR, STORAGE_ERROR, EXTRACTION_ERROR or SCHEMA_ERROR |
| Unexpected stop during offline finalization after successful acquisition | FAILED / COLLECTION_ERROR |

Always inspect the outer status. On acquisition failure the nested
`collection_report` can still show successful processing of the accepted
prefix. The outer failure takes precedence. If rereading fails, the nested
report identifies the rows actually returned.

The JSON-compatible report includes UTC start and finish times, counts,
unprocessed page numbers and ordered page reports. Each attempted page
records its number, acceptance status, UTC receipt time on successful fetch,
relative snapshot path after storage, validation status when available,
HTTP status and Retry-After when supplied, and safe failure information.
Receipt time is distinct from the offline processing timestamp. URLs and
response bodies are omitted. Treat Retry-After as untrusted header data.

- Requested = attempted + unprocessed. Retries and redirects belong to
  the same page attempt.
- Attempted = accepted + failed. Directory setup failure leaves all pages
  unprocessed and zero attempts.
- Downloaded counts successful returns from `get_html`, including pages
  subsequently rejected. Accepted includes warnings and valid empty pages.
- Accepted equals the number of pages requested in the nested report.

## Verification

Run `python -m pytest tests/test_acquisition.py -q` and
`python -m pytest tests/ -v` from the repository root. All 24
[integration cases](../../tests/test_acquisition.py) and 173 prior tests
passed (197 total). Tests exercise real extraction, validation, storage,
collection and deduplication, including second-pass read failure. The nlp2
interpreter used temporary links to locally installed pytest dependencies
from nlp. Live pagination and source authorization remain unverified.
