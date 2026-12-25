# DC-03.4 — Intra-batch deduplication

Use this operation on a single batch after [page validation](raw_schema_v1.md).
Keep the raw frame for auditing. A repeated listing ID identifies another
observation of a listing. Different listings may describe the same motorcycle.

```python
from src.data_collection.deduplication import deduplicate_listings

unique_df = deduplicate_listings(combined)
```

The input must have a `list_id` column, even when empty. Its absence raises
`ValueError`. The caller determines row order. The notebook uses ascending
page order and the extractor's order within each page. The first occurrence
of each integer ID wins regardless of index label, price or sticky placement.
This deterministic choice gives no guarantee of freshness or accuracy.

The function recognizes Python and NumPy integers, excluding booleans.
It retains every missing or invalid ID individually, including numeric strings
and integral floats. Consequently the output can still contain repeated
invalid values. No ID range is imposed. The returned frame preserves columns,
row order, index labels, dtypes and retained values. Nested JSON objects are
copied so editing the result leaves the input intact.

## Preserve source types before inference

Pandas can infer a floating-point column from integers mixed with missing
values. A stored `1.0` could have come from either an integer or a source
float. A large integer such as `2**53 + 1` can also lose precision. A frame
alone cannot recover that provenance. Such floats remain in the output,
so some genuine repeats may survive.

When needed, use the original listings returned by
`parse_page_with_validation` to construct the ID column in a derived frame
before combining pages. Preserve object storage consistently across pages.
This example assumes the original row order and one row per listing.

```python
batch_page = frame.copy()
batch_page["list_id"] = pd.array(
    [row.get("list_id") for row in listings], dtype=object
)
```

Changing the dtype of an already rounded column cannot restore lost bits.
Source validation still distinguishes absent keys from explicit nulls.

## Cost and verification

For n rows, u distinct valid IDs and k retained rows, the ID scan takes
expected O(n) time and O(u + k) space for a set and row positions.
Copying the selected rows also costs time and space proportional to their
size, including nested values.

Run `python -m pytest tests/ -v` from the repository root. The unit tests use
synthetic frames. For the local regression, run the
[notebook](../../notebooks/02_multi_page_extraction.ipynb) from a clean kernel
with the five saved pages. All 110 source IDs were integers. Removing 10
excess observations (9.09%) retained 100 distinct IDs and all 26 columns.
The original dictionaries and raw frame were unchanged.
