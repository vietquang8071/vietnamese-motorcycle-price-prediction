"""Synthetic Cleaning Rules V1 cases, including unsupported measurements."""

import pytest

from src.data_cleaning.motorcycles import OWNERS, normalize, parse


@pytest.mark.parametrize("key", ["model_name", "location", "owner", "model_year",
                                 "price", "kms_driven", "mileage", "power"])
def test_missing_reasons(key):
    assert parse(key, "") == (None, "MISSING_SOURCE")
    assert parse(key, " \t\n") == (None, "WHITESPACE_ONLY")


def test_text():
    name = "  Cafe\u0301-X   125cc\n 2018 "
    assert parse("model_name", name) == ("Café-X 125cc 2018", "")
    assert normalize(normalize(name)) == normalize(name)
    assert parse("location", " A   District ") == ("A District", "")
    assert parse("location", "NA") == ("NA", "")
    for owner in OWNERS:
        assert parse("owner", owner) == (owner, "")
    assert parse("owner", "Other") == ("Other", "INVALID_CATEGORY")


@pytest.mark.parametrize(("key", "source", "value", "reason"), [
    ("model_year", "1950", 1950, "YEAR_REVIEW"),
    ("model_year", "2022", 2022, "YEAR_REVIEW"),
    ("model_year", "2021", 2021, ""),
    ("model_year", "0", None, "INVALID_MODEL_YEAR"),
    ("model_year", "-2", None, "INVALID_MODEL_YEAR"),
    ("model_year", "2010.5", None, "INVALID_MODEL_YEAR"),
    ("kms_driven", "15000 Km", 15000, ""),
    ("kms_driven", "1.5km", 1.5, ""),
    ("kms_driven", "1000000 Km", 1000000, ""),
    ("kms_driven", "0 Km", 0, "ZERO_DISTANCE_REVIEW"),
    ("kms_driven", "-2 Km", None, "INVALID_PHYSICAL_VALUE"),
    ("kms_driven", "Mileage 45 Kmpl", None, "SOURCE_FIELD_CONTAMINATION"),
    ("kms_driven", "Mileage 45 Kms", None, "SOURCE_FIELD_CONTAMINATION"),
    ("kms_driven", "Mileage 40-45 Kmpl", None, "SOURCE_FIELD_CONTAMINATION"),
    ("kms_driven", "Yes Km", None, "UNSUPPORTED_FORMAT"),
    ("kms_driven", "12 miles", None, "UNSUPPORTED_UNIT"),
    ("kms_driven", "1,500 Km", None, "UNSUPPORTED_FORMAT"),
    ("kms_driven", "1 2 Km", None, "UNSUPPORTED_FORMAT"),
    ("kms_driven", "12 Km extra", None, "UNSUPPORTED_FORMAT"),
    ("kms_driven", "Infinity Km", None, "NONFINITE_VALUE"),
    ("mileage", "Mileage 45 Kmpl", 45, ""),
    ("mileage", "Mileage 42.5 Kmpl", 42.5, ""),
    ("mileage", "  45KMPL", 45, ""),
    ("mileage", "Mileage 45 Kms", None, "UNSUPPORTED_UNIT"),
    ("mileage", "Mileage 40-45 Kmpl", None, "RANGE"),
    ("mileage", "42", None, "UNSUPPORTED_FORMAT"),
    ("mileage", "Liquid Cooled", None, "SOURCE_FIELD_CONTAMINATION"),
    ("mileage", "0 kmpl", None, "INVALID_PHYSICAL_VALUE"),
    ("mileage", "-3 kmpl", None, "INVALID_PHYSICAL_VALUE"),
    ("mileage", "NaN kmpl", None, "NONFINITE_VALUE"),
    ("mileage", "35 kmpl!", None, "UNSUPPORTED_FORMAT"),
    ("power", "15 BHP", 15, ""),
    ("power", "15.5 bhp", 15.5, ""),
    ("power", "15.5 bhp @ 8,000 rpm", 15.5, ""),
    ("power", "15 BHP at 8000 rpm", 15, ""),
    ("power", "15 bhp @ 1,2 rpm", None, "UNSUPPORTED_FORMAT"),
    ("power", "15 PS", None, "UNSUPPORTED_UNIT"),
    ("power", "10 kW", None, "UNSUPPORTED_UNIT"),
    ("power", "15hp", None, "UNSUPPORTED_UNIT"),
    ("power", "125 cc", None, "UNSUPPORTED_UNIT"),
    ("power", "10 kW (13 BHP)", None, "UNSUPPORTED_UNIT"),
    ("power", "15", None, "UNSUPPORTED_FORMAT"),
    ("power", "-3 bhp", None, "INVALID_PHYSICAL_VALUE"),
    ("power", "0 bhp", None, "INVALID_PHYSICAL_VALUE"),
    ("power", "-inf bhp", None, "NONFINITE_VALUE"),
    ("power", "15 BHP extra", None, "UNSUPPORTED_FORMAT"),
    ("price", "1.25", 1.25, ""),
    ("price", "3000000", 3000000, ""),
    ("price", "0", None, "ZERO_TARGET"),
    ("price", "-5", None, "NEGATIVE_TARGET"),
    ("price", "unknown", None, "INVALID_TARGET"),
    ("price", "NaN", None, "NONFINITE_VALUE"),
    ("price", "+Infinity", None, "NONFINITE_VALUE"),
    ("price", "-Infinity", None, "NONFINITE_VALUE"),
    ("price", "9" * 400, None, "NONFINITE_VALUE"),
])
def test_scalar(key, source, value, reason):
    assert parse(key, source) == (value, reason)
