"""Alert computation for clinical flags.

Pure function that adds alert boolean columns to a DataFrame.
Alerts are computed on-the-fly from existing fields — no database writes.
"""

import pandas as pd


def compute_alerts(df: pd.DataFrame) -> pd.DataFrame:
    """Add alert boolean columns to DataFrame. Non-destructive (returns copy).

    Columns added:
    - alert_ecog: True if ECOG >= 3 (performance status comprometido)
    - alert_incomplete: True if parse failed or extraction partial/error
    - has_alert: True if any alert is active
    """
    df = df.copy()

    # ALERT-01: ECOG >= 3
    ecog_numeric = pd.to_numeric(df["ecog"], errors="coerce")
    df["alert_ecog"] = (ecog_numeric >= 3).fillna(False)

    # ALERT-02: Incomplete data (parse failed or partial extraction)
    parse_incomplete = df["parse_status"] != "success"
    extraction_incomplete = df["extraction_status"].isin(["PARTIAL", "ERROR"])
    df["alert_incomplete"] = (parse_incomplete | extraction_incomplete).fillna(False)

    # Combined: any alert active
    df["has_alert"] = df["alert_ecog"] | df["alert_incomplete"]

    return df
