import json
from copy import deepcopy

import pandas as pd
import pytest

from src.data_collection.chotot import (
    RAW_FIELDS, parse_page, parse_page_with_validation,
)
from src.data_collection.schema import (
    CRITICAL_FIELDS, EXPECTED_TYPES, validate_listing_schema,
)

BASE = {"list_id": 1, "price": 0}
PARAM = {"id": "unseen", "label": "", "value": "x", "extra": True}


def test_contract(expected_fields):
    assert list(EXPECTED_TYPES) == RAW_FIELDS == expected_fields
    assert CRITICAL_FIELDS == {"price", "list_id"}
    assert list(EXPECTED_TYPES.values()) == [
        int, int, int, int, int, int, int, int, str, list, int, str, int,
        str, bool, bool, int, str, bool, int, int, int, str, bool, str, int,
    ]


@pytest.mark.parametrize("rows", [None, {}, (), [None], [BASE, 2]])
def test_invalid_input(rows):
    with pytest.raises(ValueError):
        validate_listing_schema(rows)


@pytest.mark.parametrize("rows", [
    [], [BASE, BASE], [{**BASE, "company_ad": None, "params": None}],
    [{k: t() for k, t in EXPECTED_TYPES.items()}],
])
def test_normal_cases(rows):
    report = validate_listing_schema(rows)
    assert report["status"] == "PASS"
    assert report["listing_count"] == len(rows)
    assert report["schema_version"] == "1.0"
    assert not report["critical_violations"]


@pytest.mark.parametrize("field", ["price", "list_id"])
def test_critical_absence_and_null(field):
    partial = BASE.copy()
    del partial[field]
    for rows, status, issues in [
        ([partial, BASE], "WARNING", {"absent": 1}),
        ([partial, partial], "ERROR", {"absent": 2}),
        ([{**BASE, field: None}], "WARNING", {"null": 1}),
        ([{**BASE, field: True}], "WARNING", {"unexpected": 1}),
    ]:
        report = validate_listing_schema(rows)
        assert report["status"] == status
        assert report["critical_violations"] == {field: issues}


@pytest.mark.parametrize("key,value", [
    ("price", True), ("price", 1.0), ("mileage", "1"), ("date", 1),
    ("company_ad", 0), ("params", {}), ("region", []),
])
def test_exact_types(key, value):
    report = validate_listing_schema([{**BASE, key: value}])
    assert report["status"] == "WARNING"
    assert report["fields"][key]["unexpected_types"] == [type(value).__name__]


def test_counts_and_privacy():
    rows = [{**BASE, "extra": "private", "other": 1}, {**BASE, "extra": 2}]
    info = validate_listing_schema(rows)
    assert info["status"] == "PASS"
    assert info["unselected_fields"] == {"extra": 2, "other": 1}
    rows.extend({**BASE, "area": v} for v in (None, 0, "private", True, True))
    report = validate_listing_schema(rows)
    assert report["fields"]["area"] == {
        "absent": 2, "null": 1, "valid": 1, "unexpected": 3,
        "unexpected_types": ["bool", "str"],
    }
    encoded = json.dumps(report)
    assert "private" not in encoded
    assert json.loads(encoded) == report
    assert encoded == json.dumps(validate_listing_schema(rows[::-1]))


@pytest.mark.parametrize("items", [[], [PARAM], [PARAM] * 5])
def test_flexible_params(items):
    assert validate_listing_schema([{**BASE, "params": items}])["status"] == "PASS"


@pytest.mark.parametrize("key", ["id", "label", "value"])
def test_nested_violations(key):
    incomplete = PARAM.copy()
    del incomplete[key]
    rows = [{**BASE, "params": [None, 2, incomplete, {**PARAM, key: None}]}]
    original = deepcopy(rows)
    report = validate_listing_schema(rows)
    assert report["status"] == "WARNING"
    assert report["nested_violations"] == {
        "non_object": 2, f"{key}.absent": 1, f"{key}.non_string": 1,
    }
    assert rows == original


@pytest.mark.parametrize("normal,sticky,status", [
    ([], [], "PASS"), ([BASE], [BASE], "PASS"),
    ([{"list_id": 2}], [BASE], "WARNING"),
    ([{"list_id": False, "params": [1], "extra": 3}], [], "ERROR"),
])
def test_page_integration(page_data, embedded_html, normal, sticky, status):
    html = embedded_html(page_data(normal, sticky))
    frame, report, original = parse_page_with_validation(html)
    assert report["status"] == status
    assert original == normal + sticky
    assert list(frame) == RAW_FIELDS
    pd.testing.assert_frame_equal(frame, parse_page(html))


@pytest.mark.parametrize("html", ["", '<script id="__NEXT_DATA__">{</script>',
                                  '<script id="__NEXT_DATA__">{}</script>'])
def test_structural_errors_propagate(html):
    with pytest.raises(ValueError):
        parse_page_with_validation(html)
