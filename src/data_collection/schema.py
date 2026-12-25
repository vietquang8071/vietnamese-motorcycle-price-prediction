"""Chotot raw listing contract for one decoded page."""

from collections import Counter

SCHEMA_VERSION = "1.0"
EXPECTED_TYPES = {
    "motorbikebrand": int,
    "motorbikemodel": int,
    "motorbiketype": int,
    "motorbikecapacity": int,
    "regdate": int,
    "mileage": int,
    "mileage_v2": int,
    "condition_ad": int,
    "condition_ad_name": str,
    "params": list,
    "region": int,
    "region_name": str,
    "area": int,
    "area_name": str,
    "company_ad": bool,
    "is_shop_verified": bool,
    "price": int,
    "price_string": str,
    "is_price_not_valid": bool,
    "list_id": int,
    "ad_id": int,
    "orig_list_time": int,
    "date": str,
    "is_sticky": bool,
    "status": str,
    "category": int,
}
CRITICAL_FIELDS = {"list_id", "price"}


def _check_params(items: list, violations: Counter) -> None:
    for item in items:
        if not isinstance(item, dict):
            violations["non_object"] += 1
            continue
        for key in ("id", "label", "value"):
            if key not in item:
                violations[f"{key}.absent"] += 1
            elif type(item[key]) is not str:
                violations[f"{key}.non_string"] += 1


def validate_listing_schema(listings: list[dict]) -> dict:
    """Report one page before projection. Raise ValueError for invalid input."""
    if not isinstance(listings, list) or not all(
        isinstance(row, dict) for row in listings
    ):
        raise ValueError("Expected a list of listing dictionaries.")

    fields = {}
    critical = {}
    nested = Counter()
    extras = Counter(
        key for row in listings for key in row if key not in EXPECTED_TYPES
    )
    status = "PASS"
    for key, expected in EXPECTED_TYPES.items():
        counts = {"absent": 0, "null": 0, "valid": 0, "unexpected": 0}
        unexpected_types = set()
        for row in listings:
            if key not in row:
                counts["absent"] += 1
            elif row[key] is None:
                counts["null"] += 1
            elif type(row[key]) is not expected:
                counts["unexpected"] += 1
                unexpected_types.add(type(row[key]).__name__)
            else:
                counts["valid"] += 1
                if key == "params":
                    _check_params(row[key], nested)

        fields[key] = {**counts, "unexpected_types": sorted(unexpected_types)}
        if counts["unexpected"]:
            status = "WARNING"
        if key in CRITICAL_FIELDS:
            issues = {k: counts[k] for k in ("absent", "null", "unexpected")
                      if counts[k]}
            if issues:
                critical[key] = issues

    if nested or critical:
        status = "WARNING"
    if listings and any(
        fields[key]["absent"] == len(listings) for key in CRITICAL_FIELDS
    ):
        status = "ERROR"

    return {
        "schema_version": SCHEMA_VERSION,
        "listing_count": len(listings),
        "status": status,
        "fields": fields,
        "critical_violations": critical,
        "nested_violations": dict(sorted(nested.items())),
        "unselected_fields": dict(sorted(extras.items())),
    }
