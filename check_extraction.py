from pathlib import Path

from src.data_collection.chotot import (
    RAW_FIELDS,
    parse_page,
)

HTML_PATH = Path("data/raw/chotot_listing_sample.html")

html = HTML_PATH.read_text(encoding="utf-8")

df = parse_page(html)

print("Data type:", type(df))
print("Shape:", df.shape)

print("\nSchema valid:")
print(list(df.columns) == RAW_FIELDS)

print("\nFirst 5 records:")
print(
    df[
        [
            "list_id",
            "motorbikebrand",
            "motorbikemodel",
            "regdate",
            "mileage_v2",
            "price",
        ]
    ].head()
)

print("\nMissing values:")
print(df.isna().sum().loc[lambda x: x > 0])

print("\nDuplicate listing IDs:")
print(df.duplicated(subset=["list_id"]).sum())

print("\nNormal listings:")
print((df["is_sticky"] == False).sum())

print("\nSticky listings:")
print((df["is_sticky"] == True).sum())