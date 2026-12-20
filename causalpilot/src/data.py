"""Input validation and time-series preparation."""
from __future__ import annotations

import pandas as pd


def prepare_frame(frame: pd.DataFrame, max_missing_fraction: float = 0.35) -> pd.DataFrame:
    if frame.empty:
        raise ValueError("Dataset is empty.")
    numeric = frame.select_dtypes(include="number").copy()
    if numeric.shape[1] < 2:
        raise ValueError("At least two numeric time-series columns are required.")
    numeric = numeric.replace([float("inf"), float("-inf")], float("nan"))
    bad = [c for c in numeric if numeric[c].isna().mean() > max_missing_fraction]
    if bad:
        raise ValueError(f"Too many missing values in columns: {', '.join(map(str, bad))}")
    numeric = numeric.interpolate(limit_direction="both").dropna()
    if len(numeric) < 50:
        raise ValueError("At least 50 usable time steps are required.")
    constant = [c for c in numeric if numeric[c].nunique() < 2]
    if constant:
        raise ValueError(f"Constant columns cannot be analysed: {', '.join(map(str, constant))}")
    return numeric.astype(float)


def load_csv_bytes(raw: bytes) -> pd.DataFrame:
    from io import BytesIO
    return prepare_frame(pd.read_csv(BytesIO(raw)))
