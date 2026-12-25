"""Offline regression checks using a miniature source release."""

import csv
import hashlib
import json

import pytest

from src.data_collection import kaggle_motorcycles as bikes

HEADER = ",".join(bikes.FIELDS)
ROW = 'Example,2010,2 Km,first owner,,"10\nkmpl",3 bhp,'


@pytest.mark.parametrize(("content", "reason"), [
    ("", "Empty"), (HEADER, "Header-only"),
    (HEADER.replace("owner", "price"), "Duplicate"),
    (HEADER.replace(",owner", ""), "Expected columns"),
    (HEADER + ",extra", "Expected columns"),
    (HEADER + '\n"unfinished', "unexpected end"),
    (HEADER + "\na,b", "field count"),
    (HEADER + "\n" + "," * 8, "field count"),
])
def test_invalid_structure(content, reason):
    with pytest.raises((ValueError, csv.Error), match=reason):
        bikes.profile_csv(content.encode())


def test_missing_and_unreadable_input(tmp_path):
    with pytest.raises(FileNotFoundError):
        bikes.ingest(tmp_path / "absent", tmp_path)
    with pytest.raises(IsADirectoryError):
        bikes.ingest(tmp_path, tmp_path)


def test_release_ingestion(tmp_path, monkeypatch):
    source = tmp_path / "bikes.csv"
    prices = ["2", "2", "02", "?", "", "-1", "0"]
    data = (HEADER + "\r\n" + "\r\n".join(ROW + price for price in prices)).encode()
    source.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    monkeypatch.setattr(bikes, "SOURCE_SHA256", digest)
    raw = tmp_path / bikes.RAW
    manifest = bikes.ingest(source, tmp_path)
    profile_path = tmp_path / bikes.REPORTS / "used_bikes_india_profile.json"
    first = profile_path.read_bytes()
    profile = json.loads(first)
    assert (profile["rows"], profile["columns"], profile["distinct_rows"]) == (7, 8, 6)
    assert profile["exact_duplicates"] == 1
    assert profile["duplicate_percent"] == pytest.approx(100 / 7)
    assert profile["missing"]["location"] == 7
    assert profile["missing_percent"]["location"] == 100
    assert profile["distinct_nonmissing"]["price"] == 5
    assert profile["target"] == dict(present=6, numeric=5, missing=1,
                                     non_numeric_or_nonfinite=1, zero=1, negative=1,
                                     min=-1, max=2)
    assert profile["sha256"] == manifest["sha256"] == digest
    assert manifest["file_size_bytes"] == len(data)
    assert {"dataset_id", "source_url", "source_version", "source_updated_utc",
            "acquired_utc", "original_filename", "publisher", "platform", "license",
            "license_evidence_url", "usage", "method", "schema_version", "target_column",
            "target_currency", "raw_path", "limitations"} <= manifest.keys()
    assert json.loads((tmp_path / bikes.REPORTS / "used_bikes_india.json").read_bytes()) == manifest
    inode = raw.stat().st_ino
    bikes.ingest(source, tmp_path)
    assert profile_path.read_bytes() == first
    assert raw.read_bytes() == source.read_bytes() == data
    assert raw.stat().st_ino == inode
    source.write_bytes(data + b"\n")
    with pytest.raises(ValueError, match="Checksum"):
        bikes.ingest(source, tmp_path)
    assert raw.read_bytes() == data
    source.write_bytes(data)
    raw.write_bytes(b"existing")
    with pytest.raises(ValueError, match="Conflicting"):
        bikes.ingest(source, tmp_path)
    assert raw.read_bytes() == b"existing"
