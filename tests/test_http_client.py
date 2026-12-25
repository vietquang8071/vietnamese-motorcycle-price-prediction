from unittest.mock import Mock, call

import pytest
import requests
from urllib3.exceptions import ReadTimeoutError

from src.data_collection import http_client
from src.data_collection.http_client import AcquisitionError, HttpClient

URL = "https://example.test/page"
NEXT = "https://example.test/next"
HTML = "<html><body>Xe máy</body></html>"


def response(status=200, content=HTML.encode(), **headers):
    result = requests.Response()
    result.status_code = status
    result.headers.update({"Content-Type": "text/html; charset=utf-8", **headers})
    result._content = content
    result._content_consumed = True
    return result


@pytest.fixture(autouse=True)
def transport(monkeypatch):
    session = Mock(spec=requests.Session)
    monkeypatch.setattr(requests, "Session", Mock(return_value=session))
    clock = Mock()
    clock.monotonic.return_value = 0

    def advance(seconds):
        clock.monotonic.return_value += seconds

    clock.sleep.side_effect = advance
    monkeypatch.setattr(http_client, "time", clock)
    return session, clock


def test_reuse_and_spacing(transport):
    session, clock = transport
    session.get.side_effect = [response(), response(), response()]
    with HttpClient([URL]) as client:
        assert client.get_html(URL) == HTML
        clock.monotonic.return_value += 2
        assert client.get_html(URL) == HTML
        clock.monotonic.return_value += 7
        client.get_html(URL)
    requests.Session.assert_called_once_with()
    assert session.get.call_args_list == [
        call(URL, timeout=(5, 15), allow_redirects=False)
    ] * 3
    clock.sleep.assert_called_once_with(3)
    session.close.assert_called_once_with()
    with pytest.raises(RuntimeError):
        client.get_html(URL)


def test_configuration(transport):
    session, clock = transport
    session.get.side_effect = [response(503), response(content=b"<html>\xe9</html>")]
    with HttpClient([URL], connect_timeout=2, read_timeout=9, min_interval=6,
                    max_retries=1, encoding="latin-1") as client:
        assert client.get_html(URL) == "<html>é</html>"
    session.get.assert_called_with(URL, timeout=(2, 9), allow_redirects=False)
    clock.sleep.assert_called_once_with(6)


@pytest.mark.parametrize("status", [400, 401, 403, 404, 429, 201, 204, 304, 418, 501])
def test_immediate_failure(transport, status):
    session, clock = transport
    session.get.return_value = response(status, b"private", **{"Retry-After": "120"})
    with pytest.raises(AcquisitionError) as error:
        with HttpClient([URL]) as client:
            client.get_html(URL)
    assert error.value.status_code == status
    assert error.value.retry_after == ("120" if status == 429 else None)
    assert "private" not in str(error.value)
    session.get.assert_called_once()
    clock.sleep.assert_not_called()
    session.close.assert_called_once()


@pytest.mark.parametrize("failure", [
    response(500), response(502), response(503), response(504),
    requests.ConnectTimeout(), requests.ReadTimeout(), requests.Timeout(),
    requests.ConnectionError(ReadTimeoutError(None, URL, "timeout")),
])
def test_transient_recovery(transport, failure):
    session, clock = transport
    session.get.side_effect = [failure, response()]
    with HttpClient([URL]) as client:
        assert client.get_html(URL) == HTML
    clock.sleep.assert_called_once_with(5)


def test_exhaustion_and_backoff(transport):
    session, clock = transport
    session.get.side_effect = [response(503), requests.ReadTimeout(), response(502)]
    with HttpClient([URL]) as client, pytest.raises(AcquisitionError) as error:
        client.get_html(URL)
    assert error.value.status_code == 502
    assert session.get.call_count == 3
    assert clock.sleep.call_args_list == [call(5), call(10)]


@pytest.mark.parametrize("failure", [
    requests.ConnectionError("private"), requests.exceptions.SSLError("private"),
    requests.exceptions.ChunkedEncodingError("private"), requests.ReadTimeout(),
])
def test_transport_errors(transport, failure):
    session, clock = transport
    session.get.side_effect = failure
    retries = 0 if isinstance(failure, requests.ReadTimeout) else 2
    with HttpClient([URL], max_retries=retries) as client:
        with pytest.raises(AcquisitionError) as error:
            client.get_html(URL)
    assert "private" not in str(error.value)
    session.get.assert_called_once()
    clock.sleep.assert_not_called()


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_explicit_redirect(transport, status):
    session, clock = transport
    session.get.side_effect = [response(status, Location="/next"), response()]
    with HttpClient([URL, NEXT]) as client:
        assert client.get_html(URL) == HTML
    assert [c.args[0] for c in session.get.call_args_list] == [URL, NEXT]
    clock.sleep.assert_called_once_with(5)


@pytest.mark.parametrize("location", [
    "/next", "//other.test/page", "http://example.test/page", "", URL, "https://[",
])
def test_reject_redirect_before_next_request(transport, location):
    session, _ = transport
    session.get.return_value = response(302, Location=location)
    with HttpClient([URL]) as client, pytest.raises(AcquisitionError):
        client.get_html(URL)
    session.get.assert_called_once()


def test_redirect_does_not_reset_retry_budget(transport):
    session, clock = transport
    session.get.side_effect = [
        response(500), response(302, Location=NEXT), response(503),
    ]
    with HttpClient([URL, NEXT], max_retries=1) as client:
        with pytest.raises(AcquisitionError):
            client.get_html(URL)
    assert session.get.call_count == 3
    assert clock.sleep.call_args_list == [call(5), call(5)]


@pytest.mark.parametrize("allowed", [[], [NEXT]])
def test_closed_policy(transport, allowed):
    session, _ = transport
    with HttpClient(allowed) as client, pytest.raises(AcquisitionError):
        client.get_html(URL)
    session.get.assert_not_called()


@pytest.mark.parametrize("result", [
    response(content=b""), response(content=b"   "), response(content=b"\xff"),
    response(content=b'{"private": true}'), response(content=b"<div>fragment</div>"),
    response(**{"Content-Type": "application/json"}), response(**{"Content-Type": ""}),
])
def test_invalid_html(transport, result):
    session, _ = transport
    session.get.return_value = result
    with HttpClient([URL]) as client, pytest.raises(AcquisitionError) as error:
        client.get_html(URL)
    assert error.value.status_code == 200
    assert "private" not in str(error.value)
    session.get.assert_called_once()


@pytest.mark.parametrize("options", [
    {"connect_timeout": 0}, {"read_timeout": -1}, {"read_timeout": True},
    {"min_interval": 4}, {"min_interval": float("nan")}, {"max_retries": 3},
    {"max_retries": -1}, {"max_retries": True}, {"max_retries": 1.5},
    {"encoding": "unknown-codec"}, {"encoding": "base64"}, {"encoding": None},
    {"allowed_urls": URL}, {"allowed_urls": ["http://example.test/"]},
    {"allowed_urls": ["https://user@example.test/"]}, {"allowed_urls": ["relative"]},
    {"allowed_urls": ["https://xe.chotot.com/"]},
    {"allowed_urls": ["https://chotot.com/"]},
])
def test_invalid_config(transport, options):
    with pytest.raises(ValueError):
        HttpClient(**options)
    transport[0].get.assert_not_called()
