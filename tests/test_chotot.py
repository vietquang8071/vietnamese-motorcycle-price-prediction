import json
from copy import deepcopy

import pytest

from src.data_collection.chotot import (
    RAW_FIELDS, extract_listings, extract_next_data, select_fields,
)


@pytest.mark.parametrize("data", [{"props": {"id": 1}}, {}, {"name": "Đã sử dụng"}])
def test_extract_next_data_preserves_object(embedded_html, data):
    assert extract_next_data(embedded_html(data)) == data


def test_extract_next_data_ignores_unrelated_scripts(embedded_html):
    html = '<script id="other">{}</script>' + embedded_html({"id": 2}) + "<script>x()</script>"
    assert extract_next_data(html) == {"id": 2}


def test_extract_next_data_requires_script():
    with pytest.raises(ValueError):
        extract_next_data('<div id="__NEXT_DATA__">{}</div>')


def test_extract_next_data_rejects_malformed_json():
    with pytest.raises(json.JSONDecodeError):
        extract_next_data('<script id="__NEXT_DATA__">{</script>')


@pytest.mark.parametrize("root", [[], 1, "text", False, None])
def test_extract_next_data_requires_object(embedded_html, root):
    with pytest.raises(ValueError):
        extract_next_data(embedded_html(root))


@pytest.mark.parametrize("normal, sticky, expected_ids", [
    ([3, 1], [4, 2], [3, 1, 4, 2]),
    ([1], [], [1]),
    ([], [2], [2]),
    ([], [], []),
    ([1], [1], [1, 1]),
])
def test_extract_listings_preserves_order_and_duplicates(page_data, normal, sticky, expected_ids):
    data = page_data(
        [{"list_id": i} for i in normal],
        [{"list_id": i} for i in sticky],
        gallery=[{"list_id": 99}],
    )
    original = deepcopy(data)
    result = extract_listings(data)
    assert result == [{"list_id": i} for i in expected_ids]
    assert data == original


@pytest.mark.parametrize("data", [
    {},
    {"props": None},
    {"props": {"initialState": []}},
    {"props": {"initialState": {"adlisting": {"data": {"ads": []}}}}},
])
def test_extract_listings_requires_nested_paths(data):
    with pytest.raises(ValueError):
        extract_listings(data)


@pytest.mark.parametrize("normal, sticky", [
    ({}, []), ([], None), ([{}, 1], []), ([{}], ["invalid"]),
])
def test_extract_listings_requires_lists_of_dicts(page_data, normal, sticky):
    with pytest.raises(ValueError):
        extract_listings(page_data(normal, sticky))


def test_raw_fields_match_v1(expected_fields):
    assert len(RAW_FIELDS) == len(set(RAW_FIELDS)) == 26
    assert RAW_FIELDS == expected_fields


def test_select_fields_preserves_all_values_in_schema_order(expected_fields):
    expected = {key: index for index, key in enumerate(expected_fields)}
    listing = dict(reversed(expected.items()))
    listing["extra"] = "ignored"
    original = listing.copy()
    result = select_fields([listing])
    assert result == [expected]
    assert list(result[0]) == expected_fields
    assert listing == original


def test_select_fields_preserves_nulls_falsy_values_and_params(expected_fields):
    listing = {
        "price": 0, "company_ad": None, "is_sticky": False,
        "params": [{"id": "regdate", "value": "2015"}],
    }
    original = deepcopy(listing)
    record, = select_fields([listing])
    assert record == {**dict.fromkeys(expected_fields), **original}
    assert record["is_sticky"] is False
    assert type(record["price"]) is int
    assert listing == original


def test_select_fields_preserves_record_order():
    records = select_fields([{"list_id": 3}, {"list_id": 1}])
    assert [row["list_id"] for row in records] == [3, 1]


def test_select_fields_empty():
    assert select_fields([]) == []
