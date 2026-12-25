# DC-03.7.5 — End-to-end integration verification

## Method

The [notebook](../../notebooks/02_multi_page_extraction.ipynb) replayed five
private snapshots through reserved example.test URLs. Requests used real
sessions with the adapter send method replaced by local byte responses.
A socket guard rejected connection attempts. A simulated clock recorded
four five-second waits per run without sleeping.

The real HTTP client checked policy and decoded HTML. The acquisition
pipeline stored snapshots in fresh temporary batch directories, validated
each page and finalized accepted files through the unchanged offline
collector. The second run reversed the URL mapping insertion order.

## Results

Both runs accepted all five pages with zero schema errors, missing IDs,
invalid IDs or network connections. Each produced 110 raw observations
and 100 retained observations across 26 ordered fields. The 10 excess
observations account for 9.09% of the raw rows.

Exact frame comparisons against the [offline baseline](dc_03_6_integration_verification.md)
covered row and column order, retained indices, dtypes and nested values.
Separate checks compared ID types. Every saved file matched its original
bytes and the inputs remained unchanged. Page numbers, filenames and raw
ranges reconciled with offline collection. Both acquisition reports agreed
after excluding timestamps and generated directory names only.

## Reproduce

Run `python -m pytest tests/ -v` from the repository root. All 202 tests
passed, including 197 prior cases and five [end-to-end cases](../../tests/test_acquisition_e2e.py).
Four synthetic cases cover repeatability, HTTP and schema failures with
partial results, and policy rejection before transmission. The fifth skips
unless all five local files are available. For the notebook, use the files
listed in the offline baseline and run all cells from a clean kernel.

The notebook and tests used nlp2 with temporary PYTHONPATH links to pytest
and its dependencies from nlp. A self-contained development environment
remains outstanding. The shared production modules also mean comparisons
against offline collection alone could miss a common defect. The snapshot
test separately checks the fixed reference counts.

## Limits

Mocked transport cannot verify live network behavior or site changes.
Snapshot capture times remain unknown. The two-pass design assumes files
remain intact between reads. [DC-03.7.1](dc_03_7_1_governance.md) remains
unresolved. DC-03 stays open and live Chotot acquisition remains disabled.
