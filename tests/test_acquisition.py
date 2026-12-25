import json
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from src.data_collection import acquisition, http_client
from src.data_collection.acquisition import acquire_pages
from src.data_collection.http_client import AcquisitionError, HttpClient

URLS = {i: f"https://example.test/{i}" for i in (1, 4, 7)}
ROW = {"list_id": 1, "price": 10}


@pytest.fixture(autouse=True)
def transport(monkeypatch):
    session = Mock(spec=requests.Session)
    monkeypatch.setattr(requests, "Session", Mock(return_value=session))
    clock = Mock()
    clock.monotonic.return_value = 0
    monkeypatch.setattr(http_client, "time", clock)
    return session, clock


@pytest.fixture
def client():
    with HttpClient(URLS.values()) as instance:
        yield instance


@pytest.fixture
def page(embedded_html, page_data):
    def build(rows, sticky=None):
        return "<html>Xe máy" + embedded_html(page_data(rows, sticky or [])) + "</html>"

    return build


def reply(html="", status=200, **headers):
    response = requests.Response()
    response.status_code = status
    response.headers.update({"Content-Type": "text/html", **headers})
    response._content = html.encode()
    response._content_consumed = True
    return response


def check(report):
    assert json.loads(json.dumps(report, allow_nan=False)) == report
    start = datetime.fromisoformat(report["started_at"])
    end = datetime.fromisoformat(report["finished_at"])
    assert start.tzinfo and start <= end
    pages = report["page_reports"]
    assert len(pages) == report["attempted_pages"]
    assert len(pages) + report["unprocessed_pages"] == report["requested_pages"]
    assert len(pages) == report["accepted_pages"] + report["failed_pages"]
    assert report["accepted_pages"] == report["collection_report"]["requested_pages"]
    assert report["downloaded_pages"] == sum(bool(p["collected_at"]) for p in pages)
    for p in pages:
        if p["collected_at"]:
            assert start <= datetime.fromisoformat(p["collected_at"]) <= end


@pytest.mark.parametrize("bad", [True, False, 0, -1, 1.5, "2"])
def test_bad_page(bad, tmp_path, client, transport):
    with pytest.raises(ValueError):
        acquire_pages({bad: URLS[1]}, tmp_path, client=client)
    transport[0].get.assert_not_called()


@pytest.mark.parametrize("url,exc", [
    ("", ValueError), (None, ValueError), ("https://example.test/2", AcquisitionError),
    ("https://xe.chotot.com/", AcquisitionError),
])
def test_preflight_all_urls(url, exc, tmp_path, client, transport):
    with pytest.raises(exc):
        acquire_pages({1: URLS[1], 2: url}, tmp_path, client=client)
    transport[0].get.assert_not_called()
    assert not list(tmp_path.iterdir())


def test_configuration(client, transport, tmp_path):
    with pytest.raises(TypeError):
        acquire_pages([], tmp_path, client=client)
    with pytest.raises(TypeError):
        acquire_pages(URLS, tmp_path, client=None)
    for path in ("", None, "a\0b"):
        with pytest.raises(ValueError):
            acquire_pages(URLS, path, client=client)
    transport[0].get.assert_not_called()


def test_batch(tmp_path, transport, client, page, monkeypatch):
    session, clock = transport
    big = 2**53 + 1
    first = page([ROW, {"price": 9}], [{"list_id": big, "price": 5}])
    second = page([{"list_id": k, "price": 20} for k in (1, True, "1", 1.0, big)])
    session.get.side_effect = [reply(first), reply(second), reply(page([ROW]))]
    collect = Mock(wraps=acquisition.collect_pages)
    monkeypatch.setattr(acquisition, "collect_pages", collect)
    raw, unique, report = acquire_pages(dict(reversed(URLS.items())), tmp_path,
                                        client=client)
    check(report)
    collect.assert_called_once()
    assert [c.args[0] for c in session.get.call_args_list] == list(URLS.values())
    assert [c.args[0] for c in clock.sleep.call_args_list] == [5, 5]
    assert report["status"] == "COMPLETED"
    assert report["accepted_pages"] == 3
    assert report["collection_report"]["duplicates_removed"] == 3
    assert raw.list_id.tolist() == [1, None, big, 1, True, "1", 1.0, big, 1]
    assert unique.index.tolist() == [0, 1, 2, 4, 5, 6]
    assert list(map(type, unique.list_id)) == [int, type(None), int, bool, str, float]
    entries = report["page_reports"]
    assert [p["validation_status"] for p in entries] == ["WARNING", "WARNING", "PASS"]
    paths = [tmp_path / p["snapshot"] for p in entries]
    assert [p.name for p in paths] == [f"page_{i:04d}.html" for i in URLS]
    assert paths[0].read_bytes() == first.encode()
    assert all(p.parent == paths[0].parent for p in paths)
    assert str(tmp_path) not in json.dumps(report)
    assert "example.test" not in json.dumps(report)


@pytest.mark.parametrize("reason, failure, status", [
    ("HTTP_ERROR", 403, 403), ("HTTP_ERROR", 429, 429), ("HTTP_ERROR", 503, 503),
    ("EXTRACTION_ERROR", "broken", 200), ("SCHEMA_ERROR", "schema", 200),
])
def test_partial_failure(reason, failure, status, client, transport, tmp_path, page):
    session, _ = transport
    body = page([{"price": 5}]) if failure == "schema" else "<html>private</html>"
    count = 3 if status == 503 else 1
    session.get.side_effect = [reply(page([ROW]))] + [
        reply(body, status, **{"Retry-After": "90"}) for _ in range(count)
    ]
    raw, unique, report = acquire_pages(URLS, tmp_path, client=client)
    check(report)
    assert session.get.call_count == count + 1
    assert raw.equals(unique) and len(raw) == 1
    assert report["status"] == "FAILED"
    assert report["termination_reason"] == reason
    assert report["collection_report"]["status"] == "COMPLETED"
    assert report["unprocessed_page_numbers"] == [7]
    assert report["failed_pages"] == 1
    assert report["downloaded_pages"] == (2 if status == 200 else 1)
    accepted, rejected = report["page_reports"]
    assert (tmp_path / accepted["snapshot"]).is_file()
    assert rejected["http_status"] == status
    assert rejected["retry_after"] == ("90" if status == 429 else None)
    assert rejected["error"] and "private" not in json.dumps(report)
    if status == 200:
        assert (tmp_path / rejected["snapshot"]).is_file()


@pytest.mark.parametrize("more", [True, False])
def test_empty_page(more, client, transport, tmp_path, page):
    transport[0].get.side_effect = [reply(page([ROW])), reply(page([]))]
    urls = URLS if more else {1: URLS[1], 4: URLS[4]}
    raw, _, report = acquire_pages(urls, tmp_path, client=client)
    check(report)
    assert len(raw) == 1 and transport[0].get.call_count == 2
    assert report["status"] == ("STOPPED_EMPTY" if more else "COMPLETED")
    assert report["termination_reason"] == "EMPTY_PAGE"
    assert report["collection_report"]["successful_pages"] == 2


def test_empty_input(tmp_path, client, transport):
    raw, unique, report = acquire_pages({}, tmp_path, client=client)
    check(report)
    assert raw.empty and unique.empty and report["status"] == "COMPLETED"
    transport[0].get.assert_not_called()


def test_storage_setup_failure(tmp_path, client, transport):
    target = tmp_path / "file"
    target.touch()
    _, _, report = acquire_pages(URLS, target, client=client)
    check(report)
    assert report["status"] == "FAILED"
    assert report["termination_reason"] == "STORAGE_ERROR"
    transport[0].get.assert_not_called()


def test_no_overwrite(tmp_path, client, transport, page, monkeypatch):
    transport[0].get.side_effect = [reply(page([ROW])), reply(page([ROW]))]
    batch = tmp_path / "batch"
    batch.mkdir()
    existing = batch / "page_0004.html"
    existing.write_text("original", encoding="utf-8")
    monkeypatch.setattr(acquisition, "mkdtemp", lambda **kw: str(batch))
    raw, _, report = acquire_pages(URLS, tmp_path, client=client)
    check(report)
    assert report["termination_reason"] == "STORAGE_ERROR"
    assert report["status"] == "FAILED" and len(raw) == 1
    assert existing.read_text(encoding="utf-8") == "original"
    assert transport[0].get.call_count == 2


def test_separate_batches(client, transport, page, tmp_path):
    transport[0].get.side_effect = [reply(page([ROW])), reply(page([]))]
    reports = [acquire_pages({1: URLS[1]}, tmp_path, client=client)[2] for _ in range(2)]
    paths = [tmp_path / r["page_reports"][0]["snapshot"] for r in reports]
    assert paths[0].parent != paths[1].parent
    assert paths[0].read_text(encoding="utf-8") == page([ROW])


def test_second_pass_read_failure(client, transport, page, tmp_path, monkeypatch):
    transport[0].get.return_value = reply(page([ROW]))
    monkeypatch.setattr(Path, "read_text", Mock(side_effect=PermissionError))
    raw, _, report = acquire_pages({1: URLS[1]}, tmp_path, client=client)
    check(report)
    assert raw.empty and report["accepted_pages"] == 1
    assert report["status"] == "FAILED"
    assert report["termination_reason"] == "COLLECTION_ERROR"
    assert report["collection_report"]["termination_reason"] == "FILE_ERROR"
