# DC-03.6 — Offline integration verification

The [integration notebook](../../notebooks/02_multi_page_extraction.ipynb)
verified the [collector](../../src/data_collection/collector.py) at commit
`01a4ccb` using five local snapshots. Both runs completed all requested pages.

## Architecture and method

`collect_pages` sorts the supplied page numbers and reads local HTML.
`parse_page_with_validation` extracts normal and sticky listings and validates
each page against [schema v1.0](raw_schema_v1.md) before field selection.
The collector restores original IDs in object storage, combines accepted
frames and applies [keep-first deduplication](dc_03_4_deduplication.md).
Page reports keep provenance separate from the 26 raw columns.

The clean kernel reran the earlier experiments before the integration cells.
All earlier saved outputs matched. The reference frames used object storage
for the ID column only during comparison. A separate check compared each ID
and its exact Python type with the original dictionaries. The retained frame
matched the earlier keep-first selection, including indices and nested values.

## Acceptance results

| Check | Verified result |
|---|---|
| Per-page validation | 5 PASS, 0 warnings, 0 errors. Full reports matched the earlier validation experiment. |
| Provenance | Pages 1–5 matched the supplied filenames and contiguous raw row ranges [0, 25), [25, 50), [50, 70), [70, 90), [90, 110). |
| Raw data | 110 rows, 26 ordered fields, unchanged original dictionaries and raw reference frame |
| Identity | 100 distinct valid integer IDs, 0 missing and 0 invalid |
| Reconciliation | 100 retained + 10 removed = 110 raw. Removal rate 10 / 110 = 9.09%. |
| Reproducibility | Reversing mapping insertion order produced identical frames and reports after excluding only each page's processing timestamp. |
| Automated tests | 109 passed, 0 failed, 0 skipped, including the local snapshot regression |

## Reproduction and limits

Use a Python environment with the development requirements and a Jupyter
kernel. Run `python -m pytest tests/ -v` from the repository root. For the
notebook, supply `data/raw/chotot_listing_sample.html` and
`data/raw/chotot/page2.html` through `page5.html`. Restart the kernel and run
all cells. The comparisons use results derived from these files. The table
records the baseline for this snapshot set.

Both checks used the same nlp2 Python 3.12.16 interpreter, pandas 3.1.1 and
Beautiful Soup 4.15.0. The environment lacked pytest and coverage. Temporary
PYTHONPATH links to locally installed pytest 9.2.0 and its dependencies from
the nlp environment enabled the suite. Coverage was not measured.

Capture times are unknown. The input mapping supplies page identity. These
checks establish repeatability on the saved files only. They cannot establish
live pagination behavior, market coverage or permission to collect or train.
DC-03 remains open pending governance and authorization for HTTP acquisition.
