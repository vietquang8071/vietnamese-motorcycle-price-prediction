"""Intra-batch listing deduplication for Chotot observations."""

from copy import deepcopy
from numbers import Integral

import pandas as pd


def deduplicate_listings(frame: pd.DataFrame) -> pd.DataFrame:
    """Keep the first row per integer list_id in input order.

    Return an independent frame with original indices. Keep all missing and
    invalid IDs, including booleans and floats of uncertain source type.
    """
    if "list_id" not in frame.columns:
        raise ValueError("Deduplication requires a 'list_id' column.")

    seen = set()
    positions = []
    for position, listing_id in enumerate(frame["list_id"]):
        if isinstance(listing_id, Integral) and not isinstance(listing_id, bool):
            if listing_id in seen:
                continue
            seen.add(listing_id)
        positions.append(position)

    result = frame.iloc[positions].copy()
    # DataFrame.copy alone shares nested JSON objects such as params.
    for i, dtype in enumerate(result.dtypes):
        if dtype == object:
            result.isetitem(i, deepcopy(result.iloc[:, i].to_numpy()))
    return result
