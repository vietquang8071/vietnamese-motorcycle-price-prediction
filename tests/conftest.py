import json

import pytest


@pytest.fixture
def expected_fields():
    return [
        "motorbikebrand", "motorbikemodel", "motorbiketype", "motorbikecapacity",
        "regdate", "mileage", "mileage_v2", "condition_ad", "condition_ad_name",
        "params", "region", "region_name", "area", "area_name", "company_ad",
        "is_shop_verified", "price", "price_string", "is_price_not_valid",
        "list_id", "ad_id", "orig_list_time", "date", "is_sticky", "status", "category",
    ]


@pytest.fixture
def page_data():
    def build(normal, sticky, gallery=None):
        listings = {
            "data": {"ads": normal},
            "stickyAds": {"sticky_ads": sticky, "gallery_ads": gallery or []},
        }
        return {"props": {"initialState": {"adlisting": listings}}}

    return build


@pytest.fixture
def embedded_html():
    def build(data):
        payload = json.dumps(data, ensure_ascii=False)
        return f'<script id="__NEXT_DATA__" type="application/json">{payload}</script>'

    return build
