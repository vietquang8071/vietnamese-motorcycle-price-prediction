import json
from datetime import datetime

import pandas as pd
import pytest

from src.data_collection.chotot import RAW_FIELDS
from src.data_collection.collector import collect_pages


@pytest.fixture
def save(tmp_path, embedded_html, page_data):
    def write(number, normal, sticky=None):
        path = tmp_path / f"page{number}.html"
        html = embedded_html(page_data(normal, sticky or []))
        path.write_text(html, encoding="utf-8")
        return path

    return write


def collect_checked(files):
    raw, unique, report = collect_pages(files)
    assert json.loads(json.dumps(report, allow_nan=False)) == report
    assert report["schema_version"] == "1.0"
    assert list(raw) == list(unique) == RAW_FIELDS
    assert raw["list_id"].dtype == unique["list_id"].dtype == object
    assert raw.index.equals(pd.RangeIndex(len(raw)))
    assert report["requested_pages"] == len(files)
    assert report["processed_pages"] + report["unprocessed_pages"] == len(files)
    assert report["processed_pages"] == len(report["page_reports"])
    assert len(report["page_reports"]) == (
        report["successful_pages"] + report["failed_pages"]
    )
    assert report["warning_pages"] <= report["successful_pages"]
    assert report["raw_observations"] == len(raw)
    assert report["unique_observations"] == len(unique)
    assert len(raw) == len(unique) + report["duplicates_removed"]
    valid_ids = {i for i in raw.list_id if type(i) is int}
    assert report["distinct_valid_ids"] == len(valid_ids)
    assert len(unique) == (report["distinct_valid_ids"] + report["missing_ids"]
                           + report["invalid_ids"])
    return raw, unique, report


def test_single_page_and_independence(save):
    row = {"list_id": 7, "price": 10, "params": [
        {"id": "x", "value": "private", "label": "test"}
    ]}
    path = save(1, [row])
    raw, unique, report = collect_checked({1: str(path)})
    assert report["status"] == "COMPLETED"
    assert report["termination_reason"] == "ALL_PAGES_PROCESSED"
    page, = report["page_reports"]
    assert page["source"] == path.name
    assert datetime.fromisoformat(page["processed_at"]).utcoffset() is not None
    assert page["collected_at"] is None
    assert page["status"] == page["validation"]["status"] == "PASS"
    assert "private" not in json.dumps(report)
    unique.at[0, "price"] = 20
    unique.at[0, "params"][0]["value"] = "changed"
    assert raw.at[0, "price"] == 10
    assert raw.at[0, "params"] == row["params"]


def test_source_types_order_and_provenance(save):
    big = 2**53 + 1
    first = save(2, [{"list_id": big, "price": 10}, {"price": 1}],
                 [{"list_id": 1, "price": 2}])
    second = save(10, [{"list_id": i, "price": 30} for i in
                       [True, 1.0, "1", big - 1, None, big, 1, [], {}]])
    last = save(12, [{"list_id": 4, "price": 4}])
    raw, unique, report = collect_checked({12: last, 10: second, 2: first})
    expected = [big, None, 1, True, 1.0, "1", big - 1, None, big, 1, [], {}, 4]
    assert raw.list_id.tolist() == expected
    assert list(map(type, raw.list_id)) == list(map(type, expected))
    pd.testing.assert_frame_equal(unique, raw.drop(index=[8, 9]))
    assert report["status"] == "COMPLETED"
    assert report["warning_pages"] == 2
    assert report["invalid_ids"] == 5
    assert report["missing_ids"] == 2
    assert report["duplicate_rate"] == 2 / 13
    pages = report["page_reports"]
    assert [p["page"] for p in pages] == [2, 10, 12]
    assert [p["raw_range"] for p in pages] == [[0, 3], [3, 12], [12, 13]]
    assert [p["validation"]["status"] for p in pages] == ["WARNING", "WARNING", "PASS"]


@pytest.mark.parametrize("bad, reason", [
    (None, "FILE_ERROR"), (b"\xff", "FILE_ERROR"),
    (b"<html>", "EXTRACTION_ERROR"),
    (b'<script id="__NEXT_DATA__">{</script>', "EXTRACTION_ERROR"),
    (b'<script id="__NEXT_DATA__">{}</script>', "EXTRACTION_ERROR"),
    ("schema", "SCHEMA_ERROR"),
])
def test_stop_at_first_failure(save, tmp_path, bad, reason):
    first = save(1, [{"list_id": 1, "price": 10}])
    path = tmp_path / "bad.html"
    if bad == "schema":
        path = save(2, [{"list_id": 2}])
    elif bad is not None:
        path.write_bytes(bad)
    raw, unique, report = collect_checked({1: first, 2: path, 4: first})
    assert raw.list_id.tolist() == [1]
    pd.testing.assert_frame_equal(raw, unique)
    assert report["status"] == "FAILED"
    assert report["termination_reason"] == reason
    assert report["failed_pages"] == report["successful_pages"] == 1
    assert report["unprocessed_page_numbers"] == [4]
    assert str(tmp_path) not in json.dumps(report)
    error = report["page_reports"][-1]
    assert error["status"] == "ERROR" and error["error"]
    assert error["raw_range"] is None
    if bad == "schema":
        assert error["observations"] == 1
        assert error["validation"]["critical_violations"] == {"price": {"absent": 1}}
    else:
        assert error["validation"] is None


@pytest.mark.parametrize("more", [True, False])
def test_empty_page(save, more):
    files = {1: save(1, [{"list_id": 1, "price": 2}]), 3: save(3, [])}
    if more:
        files[5] = files[1]
    raw, _, report = collect_checked(files)
    assert len(raw) == 1
    assert report["status"] == ("STOPPED_EMPTY" if more else "COMPLETED")
    assert report["termination_reason"] == "EMPTY_PAGE"
    assert report["successful_pages"] == 2
    assert report["unprocessed_page_numbers"] == ([5] if more else [])
    assert report["page_reports"][-1]["raw_range"] == [1, 1]


def test_empty_first_page(save):
    raw, _, report = collect_checked({1: save(1, [])})
    assert raw.empty
    assert report["status"] == "COMPLETED"
    assert report["termination_reason"] == "EMPTY_PAGE"
    assert report["page_reports"][0]["observations"] == 0


@pytest.mark.parametrize("files,status", [
    ({}, "COMPLETED"), ({1: "missing"}, "FAILED"),
])
def test_no_rows(tmp_path, files, status):
    raw, unique, report = collect_checked({k: tmp_path / v for k, v in files.items()})
    assert raw.empty and unique.empty
    assert report["status"] == status
    assert report["duplicate_rate"] == 0


@pytest.mark.parametrize("page", [True, False, 0, -1, "1", 1.0])
def test_invalid_numbers(page):
    with pytest.raises(ValueError, match="positive integers"):
        collect_pages({page: "page.html"})


@pytest.mark.parametrize("path", [None, 1, "", "  ", "a\0b"])
def test_validate_paths_before_reading(path):
    with pytest.raises(ValueError, match="path"):
        collect_pages({1: "missing.html", 2: path})


def test_requires_mapping():
    with pytest.raises(TypeError, match="mapping"):
        collect_pages([])
