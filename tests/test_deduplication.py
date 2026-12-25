import numpy as np
import pandas as pd
import pytest

from src.data_collection.deduplication import deduplicate_listings


@pytest.mark.parametrize("ids, kept", [
    ([], []),
    ([3, 1, 2], [0, 1, 2]),
    ([3, 1, 3, 2, 1], [0, 1, 3]),
    ([None, pd.NA, np.nan, None, np.nan], [0, 1, 2, 3, 4]),
    (["1", 1, "1", 1], [0, 1, 2]),
    ([True, 1, False, 0, 1, True, 0, np.bool_(False)], [0, 1, 2, 3, 5, 7]),
    ([1.0, 1, 1.0, 1, 2.5, 2.5], [0, 1, 2, 4, 5]),
    ([np.int64(-1), -1, np.uint64(0), 0], [0, 2]),
    ([2**53, 2**53 + 1, None, 2**53, 2**80, 2**80], [0, 1, 2, 4]),
    ([1, None, "1", [], {}, 1, True, None], [0, 1, 2, 3, 4, 6, 7]),
])
def test_id_policy_and_idempotence(ids, kept):
    frame = pd.DataFrame({"list_id": pd.Series(ids, dtype=object)})
    result = deduplicate_listings(frame)
    pd.testing.assert_frame_equal(result, frame.iloc[kept], check_exact=True)
    assert list(map(type, result["list_id"])) == [type(ids[i]) for i in kept]
    pd.testing.assert_frame_equal(deduplicate_listings(result), result)


@pytest.mark.parametrize("dtype, kept", [
    ("Int64", [0, 1, 3]), ("float64", [0, 1, 2, 3]),
])
def test_nullable_integer_and_ambiguous_float_columns(dtype, kept):
    frame = pd.DataFrame({"list_id": pd.Series([1, None, 1, None], dtype=dtype)})
    pd.testing.assert_frame_equal(deduplicate_listings(frame), frame.iloc[kept])


def test_first_position_wins_regardless_of_index_or_placement():
    frame = pd.DataFrame({
        "price": [10, 20, 30, 40, 10],
        "list_id": [7, 3, 7, 3, 7],
        "is_sticky": [True, False, False, True, True],
    }, index=[9, 2, 9, 1, 0])
    original = frame.copy()
    result = deduplicate_listings(frame)
    pd.testing.assert_frame_equal(result, original.iloc[:2])
    result.iloc[0, 0] = 99
    pd.testing.assert_frame_equal(frame, original)


def test_nested_values_are_independent():
    frame = pd.DataFrame({"list_id": [1], "params": [[{"value": "first"}]]})
    result = deduplicate_listings(frame)
    pd.testing.assert_frame_equal(result, frame)
    result.at[0, "params"][0]["value"] = "changed"
    assert frame.at[0, "params"] == [{"value": "first"}]


def test_missing_id_column():
    with pytest.raises(ValueError, match="list_id"):
        deduplicate_listings(pd.DataFrame())
