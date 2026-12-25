"""Acquire authorized snapshots and finalize them through the offline collector."""

from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from tempfile import mkdtemp

import pandas as pd

from .chotot import parse_page_with_validation
from .collector import collect_pages
from .http_client import AcquisitionError, HttpClient


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def acquire_pages(
    page_urls: Mapping[int, str],
    output_dir: str | Path,
    *,
    client: HttpClient,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Fetch supplied pages sequentially into a fresh directory under output_dir.

    The caller owns the client. Check the outer report before using partial data.
    Configuration and access policy failures raise before the first request.
    """
    if not isinstance(page_urls, Mapping) or not isinstance(client, HttpClient):
        raise TypeError("Expected a page mapping and an HttpClient")
    if not isinstance(output_dir, (str, Path)) or not str(output_dir).strip():
        raise ValueError("Expected a non-empty output directory")
    if "\0" in str(output_dir):
        raise ValueError("Invalid output directory")
    urls = dict(page_urls)
    for page, url in urls.items():
        if type(page) is not int or page <= 0:
            raise ValueError("Page numbers must be positive integers")
        if not isinstance(url, str) or not url.strip():
            raise ValueError("Expected a non-empty URL")
        client.validate_url(url)

    started = _utc_now()
    pages = sorted(urls)
    accepted = {}
    attempts = []
    reason = "ALL_PAGES_PROCESSED"
    error = None
    root = Path(output_dir)
    batch = None
    if pages:
        try:
            root.mkdir(parents=True, exist_ok=True)
            batch = Path(mkdtemp(prefix="batch_", dir=root))
        except OSError as exc:
            reason = "STORAGE_ERROR"
            error = type(exc).__name__

    for page in pages if batch else ():
        entry = {
            "page": page,
            "status": "FAILED",
            "collected_at": None,
            "snapshot": None,
            "validation_status": None,
            "http_status": None,
            "retry_after": None,
            "error": None,
        }
        attempts.append(entry)
        try:
            html = client.get_html(urls[page])
        except AcquisitionError as exc:
            reason = "HTTP_ERROR"
            entry.update(http_status=exc.status_code, retry_after=exc.retry_after)
            error = type(exc).__name__
            break

        entry.update(http_status=200, collected_at=_utc_now())
        path = batch / f"page_{page:04d}.html"
        try:
            with path.open("x", encoding="utf-8", newline="") as stream:
                stream.write(html)
        except (OSError, UnicodeEncodeError) as exc:
            reason = "STORAGE_ERROR"
            error = type(exc).__name__
            break

        entry["snapshot"] = (Path(batch.name) / path.name).as_posix()
        try:
            _, validation, listings = parse_page_with_validation(html)
        except ValueError as exc:
            reason = "EXTRACTION_ERROR"
            error = type(exc).__name__
            break

        entry["validation_status"] = validation["status"]
        if validation["status"] == "ERROR":
            reason = "SCHEMA_ERROR"
            error = reason
            break
        entry["status"] = "ACCEPTED"
        accepted[page] = path
        if not listings:
            reason = "EMPTY_PAGE"
            break

    if error and attempts:
        attempts[-1]["error"] = error
    remaining = pages[len(attempts):]
    raw, unique, collection = collect_pages(accepted)
    status = "COMPLETED"
    if error:
        status = "FAILED"
    elif collection["status"] != "COMPLETED":
        status = "FAILED"
        reason = "COLLECTION_ERROR"
        error = collection["termination_reason"]
    elif remaining:
        status = "STOPPED_EMPTY"

    return raw, unique, {
        "status": status,
        "termination_reason": reason,
        "error": error,
        "started_at": started,
        "finished_at": _utc_now(),
        "requested_pages": len(pages),
        "attempted_pages": len(attempts),
        "downloaded_pages": sum(p["collected_at"] is not None for p in attempts),
        "accepted_pages": len(accepted),
        "failed_pages": len(attempts) - len(accepted),
        "unprocessed_pages": len(remaining),
        "unprocessed_page_numbers": remaining,
        "page_reports": attempts,
        "collection_report": collection,
    }
