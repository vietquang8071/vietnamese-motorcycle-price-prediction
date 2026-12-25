"""Offline collection of one batch of saved Chotot pages."""

from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .chotot import RAW_FIELDS, parse_page_with_validation
from .deduplication import deduplicate_listings
from .schema import SCHEMA_VERSION


def collect_pages(
    page_files: Mapping[int, str | Path],
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return accepted raw rows, first observations and a batch report.

    Validate configuration before reading files. Stop at the first failure
    or empty page. Check the report status before using a partial batch.
    """
    if not isinstance(page_files, Mapping):
        raise TypeError("page_files must be a mapping")
    for page, path in page_files.items():
        if type(page) is not int or page <= 0:
            raise ValueError("Page numbers must be positive integers")
        if (not isinstance(path, (str, Path))
                or not str(path).strip() or "\0" in str(path)):
            raise ValueError("Each page requires a non-empty local file path")

    pages = sorted(page_files)
    frames = []
    reports = []
    offset = missing = invalid = 0
    reason = "ALL_PAGES_PROCESSED"

    for page in pages:
        path = Path(page_files[page])
        entry = {
            "page": page,
            "source": path.name,
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "collected_at": None,
            "status": "ERROR",
            "observations": None,
            "validation": None,
            "raw_range": None,
            "error": None,
        }
        reports.append(entry)
        try:
            html = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            reason = "FILE_ERROR"
            entry["error"] = type(exc).__name__
            break

        try:
            frame, validation, listings = parse_page_with_validation(html)
        except ValueError as exc:
            reason = "EXTRACTION_ERROR"
            entry["error"] = type(exc).__name__
            break

        entry.update(
            status=validation["status"],
            observations=len(listings),
            validation=validation,
        )
        if validation["status"] == "ERROR":
            reason = "SCHEMA_ERROR"
            entry["error"] = reason
            break

        entry["raw_range"] = [offset, offset + len(listings)]
        if not listings:
            reason = "EMPTY_PAGE"
            break

        # Inference may already have rounded integers or merged bool and int.
        frame["list_id"] = pd.array(
            [listing.get("list_id") for listing in listings], dtype=object
        )
        frames.append(frame)
        offset += len(listings)
        ids = validation["fields"]["list_id"]
        missing += ids["absent"] + ids["null"]
        invalid += ids["unexpected"]

    if frames:
        raw = pd.concat(frames, ignore_index=True)
    else:
        raw = pd.DataFrame(columns=RAW_FIELDS, dtype=object)
    unique = deduplicate_listings(raw)
    removed = len(raw) - len(unique)
    remaining = pages[len(reports):]
    failed = sum(row["status"] == "ERROR" for row in reports)
    status = "COMPLETED"
    if failed:
        status = "FAILED"
    elif remaining:
        status = "STOPPED_EMPTY"

    report = {
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "termination_reason": reason,
        "requested_pages": len(pages),
        "processed_pages": len(reports),
        "successful_pages": len(reports) - failed,
        "failed_pages": failed,
        "warning_pages": sum(row["status"] == "WARNING" for row in reports),
        "unprocessed_pages": len(remaining),
        "unprocessed_page_numbers": remaining,
        "raw_observations": len(raw),
        "unique_observations": len(unique),
        "distinct_valid_ids": len(unique) - missing - invalid,
        "duplicates_removed": removed,
        "missing_ids": missing,
        "invalid_ids": invalid,
        "duplicate_rate": removed / len(raw) if len(raw) else 0.0,
        "page_reports": reports,
    }
    return raw, unique, report
