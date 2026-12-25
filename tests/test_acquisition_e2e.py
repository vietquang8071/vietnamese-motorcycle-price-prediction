"""End-to-end checks with real sessions and offline transport."""

import socket
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pandas as pd
import pytest
import requests

from src.data_collection import http_client
from src.data_collection.acquisition import acquire_pages
from src.data_collection.collector import collect_pages
from src.data_collection.http_client import AcquisitionError, HttpClient


@pytest.fixture
def replay(monkeypatch):
    responses = {}
    sent = []

    def send(adapter, request, **kwargs):
        sent.append(request.url)
        status, content = responses[request.url]
        response = requests.Response()
        response.status_code = status
        response.url = request.url
        response.headers["Content-Type"] = "text/html"
        response._content = content
        response._content_consumed = True
        return response

    guard = Mock(side_effect=AssertionError("Unexpected network connection"))
    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
    clock = Mock()
    clock.monotonic.return_value = 0
    monkeypatch.setattr(http_client, "time", clock)
    yield responses, sent, clock
    guard.assert_not_called()


def normalized(report):
    result = deepcopy(report)
    del result["started_at"], result["finished_at"]
    for page in result["page_reports"]:
        del page["collected_at"]
        page["snapshot"] = Path(page["snapshot"]).name
    for page in result["collection_report"]["page_reports"]:
        del page["processed_at"]
    return result


def verify_runs(paths, tmp_path, replay):
    responses, sent, clock = replay
    urls = {p: f"https://example.test/{p}" for p in paths}
    originals = {p: file.read_bytes() for p, file in paths.items()}
    responses.update({urls[p]: (200, data) for p, data in originals.items()})
    offline_raw, offline_unique, baseline = collect_pages(paths)
    assert baseline["status"] == "COMPLETED"
    reports = []
    directories = set()
    for mapping in (urls, dict(reversed(urls.items()))):
        with HttpClient(urls.values()) as client:
            raw, unique, report = acquire_pages(mapping, tmp_path, client=client)
        assert report["status"] == "COMPLETED"
        assert report["requested_pages"] == report["accepted_pages"] == len(paths)
        for actual, expected in [(raw, offline_raw), (unique, offline_unique)]:
            pd.testing.assert_frame_equal(actual, expected, check_exact=True)
            assert list(map(type, actual.list_id)) == list(map(type, expected.list_id))
        for p, entry in zip(sorted(paths), report["page_reports"], strict=True):
            assert entry["page"] == p
            saved = tmp_path / entry["snapshot"]
            assert saved.read_bytes() == paths[p].read_bytes() == originals[p]
            directories.add(saved.parent)
        reports.append(normalized(report))
    assert len(directories) == 2
    assert reports[0] == reports[1]
    assert sent == [urls[p] for p in sorted(paths)] * 2
    assert clock.sleep.call_count == 2 * (len(paths) - 1)
    return reports[0]["collection_report"]


def test_repeatable_batch(tmp_path, replay, embedded_html, page_data):
    paths = {}
    row = {"price": 8, "list_id": 2**53 + 1,
           "params": [{"id": "x", "label": "Xe", "value": "máy"}]}
    for p, rows in [(1, [row, {"price": 5}]), (3, [dict(row, price=9), dict(row, list_id=True)])]:
        paths[p] = tmp_path / f"{p}.html"
        paths[p].write_text("<html>" + embedded_html(page_data(rows, [])) + "</html>",
                            encoding="utf-8")
    result = verify_runs(paths, tmp_path, replay)
    assert result["raw_observations"] == 4
    assert result["unique_observations"] == 3
    assert result["missing_ids"] == result["invalid_ids"] == 1


@pytest.mark.parametrize("status,reason", [(403, "HTTP_ERROR"), (200, "SCHEMA_ERROR")])
def test_partial_failure(status, reason, tmp_path, replay, embedded_html, page_data):
    responses, sent, _ = replay
    urls = {p: f"https://example.test/{p}" for p in (1, 2, 3)}
    for p, row in [(1, {"list_id": 1, "price": 5}), (2, {"price": 6})]:
        html = "<html>" + embedded_html(page_data([row], [])) + "</html>"
        responses[urls[p]] = (200 if p == 1 else status, html.encode())
    with HttpClient(urls.values()) as client:
        raw, unique, report = acquire_pages(urls, tmp_path, client=client)
    assert sent == [urls[1], urls[2]]
    assert report["status"] == "FAILED" and report["termination_reason"] == reason
    assert report["unprocessed_page_numbers"] == [3]
    assert report["collection_report"]["status"] == "COMPLETED"
    assert raw.equals(unique) and raw.list_id.tolist() == [1]


def test_policy_before_transport(tmp_path, replay):
    allowed = "https://example.test/1"
    with HttpClient([allowed]) as client, pytest.raises(AcquisitionError):
        acquire_pages({1: allowed, 2: "https://xe.chotot.com/"}, tmp_path, client=client)
    assert not replay[1] and not list(tmp_path.iterdir())


def test_local_snapshots(tmp_path, replay):
    root = Path(__file__).resolve().parents[1] / "data/raw"
    paths = {1: root / "chotot_listing_sample.html"}
    paths.update({p: root / "chotot" / f"page{p}.html" for p in range(2, 6)})
    if not all(path.is_file() for path in paths.values()):
        pytest.skip("Five private snapshots unavailable")
    result = verify_runs(paths, tmp_path, replay)
    assert result["raw_observations"] == 110
    assert result["unique_observations"] == 100
    assert result["duplicates_removed"] == 10
    assert result["missing_ids"] == result["invalid_ids"] == 0
