import json

import pandas as pd
from bs4 import BeautifulSoup

from .schema import validate_listing_schema

RAW_FIELDS = [
    # Vehicle attributes
    "motorbikebrand",
    "motorbikemodel",
    "motorbiketype",
    "motorbikecapacity",
    "regdate",
    "mileage",
    "mileage_v2",
    "condition_ad",
    "condition_ad_name",
    "params",

    # Location
    "region",
    "region_name",
    "area",
    "area_name",

    # Seller attributes
    "company_ad",
    "is_shop_verified",

    # Price
    "price",
    "price_string",
    "is_price_not_valid",

    # Listing metadata
    "list_id",
    "ad_id",
    "orig_list_time",
    "date",
    "is_sticky",
    "status",
    "category",
]

def extract_next_data(html: str) -> dict:
    """
    Extract embedded Next.js data from a Chotot HTML page.

    Args:
        html: Raw HTML content.

    Returns:
        Deserialized JSON dictionary.

    Raises:
        ValueError: If the script is missing or
            the JSON root is not a dictionary.
        json.JSONDecodeError: If the embedded JSON is invalid.
    """

    soup = BeautifulSoup(html, "html.parser")

    script = soup.find("script", id="__NEXT_DATA__")

    if script is None:
        raise ValueError("Cannot find __NEXT_DATA__ script.")

    json_text = script.get_text()

    data = json.loads(json_text)

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON dictionary.")

    return data

def extract_listings(data: dict) -> list[dict]:
    """
    Extract normal and sticky motorcycle listings
    from deserialized Chotot JSON data.

    Args:
        data: Deserialized Next.js JSON dictionary.

    Returns:
        A combined list of normal and sticky listings.

    Raises:
        ValueError: If the expected JSON structure
            or listing data types are invalid.
    """

    try:
        ad_listing = data["props"]["initialState"]["adlisting"]

        normal_listings = ad_listing["data"]["ads"]

        sticky_listings = ad_listing["stickyAds"]["sticky_ads"]

    except (KeyError, TypeError) as e:
        raise ValueError(
            "Invalid Chotot listing structure."
        ) from e

    if not isinstance(normal_listings, list):
        raise ValueError("Normal listings must be a list.")

    if not isinstance(sticky_listings, list):
        raise ValueError("Sticky listings must be a list.")

    all_listings = normal_listings + sticky_listings

    if not all(
        isinstance(listing, dict)
        for listing in all_listings
    ):
        raise ValueError("Each listing must be a dictionary.")

    return all_listings

def select_fields(listings: list[dict]) -> list[dict]:
    """
    Select predefined raw fields from motorcycle listings.

    Args:
        listings: List of original listing dictionaries.

    Returns:
        List of records following RAW_FIELDS.
        Missing fields are represented as None.
    """

    records = []

    for listing in listings:
        record = {
            field: listing.get(field)
            for field in RAW_FIELDS
        }

        records.append(record)

    return records

def parse_page(html: str) -> pd.DataFrame:
    """
    Parse a Chotot HTML page into a structured DataFrame.

    Args:
        html: Raw HTML content.

    Returns:
        DataFrame following RAW_FIELDS schema.
    """

    data = extract_next_data(html)

    listings = extract_listings(data)

    records = select_fields(listings)

    df = pd.DataFrame(records, columns=RAW_FIELDS)

    return df


def parse_page_with_validation(html: str) -> tuple[pd.DataFrame, dict, list[dict]]:
    """Return frame, page report and original listings even on field errors.

    Structural errors propagate from extraction. Check report["status"] before
    accepting the page. The frame is a projection for inspection.
    """
    listings = extract_listings(extract_next_data(html))
    report = validate_listing_schema(listings)
    frame = pd.DataFrame(select_fields(listings), columns=RAW_FIELDS)
    return frame, report, listings
