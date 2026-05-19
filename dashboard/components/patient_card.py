"""Display helpers for handling None/NaN values and JSON fields."""

import json

import pandas as pd


def display_value(val, default: str = "--") -> str:
    """Return a display-safe string. Returns default if val is None or NaN."""
    if val is None:
        return default
    try:
        if pd.isna(val):
            return default
    except (TypeError, ValueError):
        pass
    result = str(val).strip()
    return result if result else default


def parse_json_field(val, default=None) -> dict | list:
    """Parse a JSON string field, returning default on failure.

    Returns {} if default is None and parsing fails or val is empty.
    """
    if default is None:
        default = {}
    if val is None:
        return default
    try:
        if pd.isna(val):
            return default
    except (TypeError, ValueError):
        pass
    if isinstance(val, (dict, list)):
        return val
    try:
        return json.loads(val)
    except (json.JSONDecodeError, TypeError):
        return default
