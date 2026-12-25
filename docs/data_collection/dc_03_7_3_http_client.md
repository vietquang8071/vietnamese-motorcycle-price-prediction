# DC-03.7.3 — HTTP Client Implementation

[HttpClient](../../src/data_collection/http_client.py) implements the
[transport design](dc_03_7_2_http_design.md). Use one context manager for a
sequential run. It reuses a requests session and closes it on exit, including
when an exception escapes. Call `close()` explicitly outside a context manager.
A closed client raises RuntimeError on reuse.

## Offline example

This example mocks the session. No destination is contacted.

```python
from unittest.mock import patch
from src.data_collection.http_client import HttpClient

url = "https://example.test/page"
with patch("src.data_collection.http_client.requests.Session") as session:
    response = session.return_value.get.return_value.__enter__.return_value
    response.status_code = 200
    response.headers = {"Content-Type": "text/html"}
    response.content = b"<html><body>Example</body></html>"
    with HttpClient(allowed_urls=[url]) as client:
        html = client.get_html(url)
    assert html == response.content.decode("utf-8")
```

## Configuration and failures

- `allowed_urls` defaults to empty. Supply reviewed, canonical HTTPS URLs
  including their exact paths and queries. Only the default HTTPS port is
  supported. Credentials, fragments and Chotot hosts are rejected. Requests
  environment proxy and netrc lookup are disabled. An allowlist cannot
  establish permission or evaluate robots.txt automatically.
- `connect_timeout=5` and `read_timeout=15` accept positive finite seconds.
  `min_interval=5` can be increased. `max_retries=2` accepts 0, 1 or 2.
  `encoding="utf-8"` selects the text codec. Invalid settings raise ValueError.
- `get_html(url)` returns a string. Catch `AcquisitionError` for policy,
  transport or response failures. Inspect `status_code` when available and
  `retry_after` for the original 429 header. Treat header values as untrusted.
  The client emits no logs. Do not log response content, cookies or credentials.

Pacing applies to one sequential instance. Multiple clients do not coordinate.
The call buffers a complete response and checks the HTML structure without
extracting data. No live transport, remote policy or pagination was tested.

## Verification

Run `python -m pytest tests/test_http_client.py -q` and
`python -m pytest tests/ -v`. All 64 [mocked cases](../../tests/test_http_client.py)
passed, including simulated timing, redirects, restricted access, response
validation, cleanup and retry exhaustion. All 109 existing tests also passed
(173 total). The nlp2 interpreter used requests 2.34.2 and temporary local
PYTHONPATH links for pytest and its dependencies from the nlp environment.
No live HTTP requests or real backoff sleeps were needed.
