import json
from pathlib import Path

import pandas as pd
import pytest

from src.data_collection.chotot import parse_page


def test_parse_page_combines_listings_with_v1_schema(page_data, embedded_html, expected_fields):
    normal = {
        "list_id": 9, "price": 12000000, "motorbikebrand": 3, "regdate": 2015,
        "condition_ad_name": "Đã sử dụng", "is_sticky": False,
    }
    sticky = {
        "list_id": 2, "price": 24000000, "motorbikecapacity": 3,
        "region_name": "Đà Nẵng", "is_sticky": True,
    }
    data = page_data([{**normal, "extra": 1}], [sticky], gallery=[{"list_id": 7}])
    frame = parse_page(embedded_html(data))

    assert isinstance(frame, pd.DataFrame)
    assert frame.shape == (2, 26)
    assert list(frame.columns) == expected_fields
    assert pd.isna(frame.loc[0, "motorbikecapacity"])
    assert frame["company_ad"].isna().all()
    expected = pd.DataFrame([normal, sticky])
    pd.testing.assert_frame_equal(frame.isna(), expected.reindex(columns=expected_fields).isna())
    pd.testing.assert_frame_equal(frame[expected.columns], expected, check_dtype=False, check_exact=True)


def test_parse_page_empty_preserves_schema(page_data, embedded_html, expected_fields):
    frame = parse_page(embedded_html(page_data([], [])))
    assert frame.shape == (0, 26)
    assert list(frame.columns) == expected_fields


def test_parse_page_preserves_duplicates(page_data, embedded_html):
    listing = {"list_id": 1, "price": 10000000}
    frame = parse_page(embedded_html(page_data([listing], [listing])))
    assert frame["list_id"].tolist() == [1, 1]
    assert frame.duplicated().sum() == 1


@pytest.mark.parametrize("html, error", [
    ("<html></html>", ValueError),
    ('<script id="__NEXT_DATA__">{</script>', json.JSONDecodeError),
    ('<script id="__NEXT_DATA__">{"props": null}</script>', ValueError),
])
def test_parse_page_propagates_errors(html, error):
    with pytest.raises(error):
        parse_page(html)


def test_optional_local_snapshot_regression():
    """Notebook cells 20, 47, 53, 54 and 68. Compare aggregate counts only."""
    sample = Path(__file__).resolve().parents[1] / "data/raw/chotot_listing_sample.html"
    if not sample.is_file():
        pytest.skip("Local Chotot snapshot unavailable")

    frame = parse_page(sample.read_text(encoding="utf-8"))
    assert frame.shape == (25, 26)
    counts = frame["is_sticky"].value_counts().to_dict()
    assert counts == {False: 20, True: 5}
    missing = frame.isna().sum()
    assert missing[missing > 0].to_dict() == {
        "motorbikecapacity": 16, "company_ad": 9, "orig_list_time": 2,
    }
    for key in ("list_id", "ad_id"):
        duplicates = frame[key].duplicated().sum()
        assert duplicates == 0
