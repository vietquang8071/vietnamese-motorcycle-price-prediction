"""Offline ingestion of the ropali used motorcycle CSV, source version 1."""

import argparse
import csv
import hashlib
import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

DATASET = "ropali/used-bike-price-in-india"
URL = f"https://www.kaggle.com/datasets/{DATASET}"
FIELDS = "model_name model_year kms_driven owner location mileage power price".split()
RAW = Path("data/raw/kaggle/used_bikes_india/1/bikes.csv")
REPORTS = Path("docs/data_collection/manifests")
SOURCE_SHA256 = "9ec4441163abb7092e1c752f7b37a071d92a2c4ab107a5292366e2b34681975a"


def profile_csv(data: bytes) -> dict:
    """Validate UTF-8 CSV records and profile exact decoded field values."""
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, None)
    if header is None:
        raise ValueError("Empty CSV")
    if len(header) != len(set(header)):
        raise ValueError("Duplicate column header")
    if header != FIELDS:
        raise ValueError(f"Expected columns in order {FIELDS}, received {header}")
    rows = []
    for row in reader:
        if len(row) != len(header):
            raise ValueError(f"Incorrect field count at line {reader.line_num}")
        rows.append(row)
    if not rows:
        raise ValueError("Header-only CSV")

    # Compare source strings before numeric inference can collapse distinct records.
    raw = pd.DataFrame(rows, columns=header)
    frame = pd.read_csv(io.BytesIO(data), engine="python", keep_default_na=False,
                        na_values=[""])
    count = len(rows)
    missing = raw.eq("").sum()
    duplicates = int(raw.duplicated().sum())
    present = raw.price[raw.price.ne("")]
    target = pd.to_numeric(present, errors="coerce")
    numeric = target.dropna()
    if numeric.isin([float("inf"), float("-inf")]).any():
        numeric = numeric[~numeric.isin([float("inf"), float("-inf")])]
    return {
        "rows": count, "columns": len(header), "column_names": header,
        "dtypes": frame.dtypes.astype(str).to_dict(),
        "missing": missing.to_dict(), "missing_percent": (100 * missing / count).to_dict(),
        "distinct_nonmissing": (raw.nunique() - missing.gt(0).astype(int)).to_dict(),
        "exact_duplicates": duplicates, "duplicate_percent": 100 * duplicates / count,
        "distinct_rows": count - duplicates,
        "target": {"present": len(present), "numeric": len(numeric),
                   "missing": count - len(present), "non_numeric_or_nonfinite": len(present) - len(numeric),
                   "zero": int(numeric.eq(0).sum()), "negative": int(numeric.lt(0).sum()),
                   "min": float(numeric.min()) if len(numeric) else None,
                   "max": float(numeric.max()) if len(numeric) else None},
        "file_size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
    }


def _publish(path: Path, data: bytes, immutable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        staged = Path(temp.name)
    try:
        staged.write_bytes(data)
        if immutable:
            try:
                os.link(staged, path)
            except FileExistsError:
                if path.read_bytes() != data:
                    raise ValueError(f"Conflicting immutable raw file at {path}") from None
        else:
            staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def ingest(input_path: Path, root: Path = Path(".")) -> dict:
    """Publish verified v1 bytes and aggregate reports relative to the project root."""
    data = input_path.read_bytes()
    profile = profile_csv(data)
    if profile["sha256"] != SOURCE_SHA256:
        raise ValueError("Checksum differs from Kaggle v1. Review the new source version.")
    _publish(root / RAW, data, immutable=True)
    manifest = {
        "dataset_id": DATASET, "title": "Used Bike Prices In India",
        "platform": "Kaggle", "source_url": URL, "publisher": "ropali",
        "source_version": 1, "source_updated_utc": "2021-10-11T02:37:55.52Z",
        "acquired_utc": datetime.now(timezone.utc).isoformat(),
        "original_filename": RAW.name, "raw_path": RAW.as_posix(),
        "schema_version": "1", "target_column": "price", "target_currency": "INR",
        "license": "CC0-1.0", "license_evidence_url": f"https://api.kaggle.com/v1/datasets/view/{DATASET}",
        "usage": "Publisher designates CC0. Upstream portal rights are unverified. Raw redistribution lacks project approval.",
        "method": "Local CSV from Kaggle version 1, verified against archive member checksum",
        "limitations": ["Sampling frame unknown", "Price stage unknown", "No vehicle identifier"],
        **{key: profile[key] for key in ("rows", "columns", "file_size_bytes", "sha256")},
    }
    for name, report in [("used_bikes_india_profile", profile), ("used_bikes_india", manifest)]:
        _publish(root / REPORTS / f"{name}.json",
                 (json.dumps(report, indent=2, allow_nan=False) + "\n").encode())
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(ingest(args.input)["raw_path"])
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Ingestion failed: {error}\n")
