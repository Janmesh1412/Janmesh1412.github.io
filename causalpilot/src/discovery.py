"""Pairwise Granger-causality screening with FDR correction.

A significant test indicates incremental predictive information, not proof of
physical causation. Pairwise testing does not control for all other variables.
"""
from __future__ import annotations

import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import grangercausalitytests
from statsmodels.stats.multitest import multipletests


def discover_granger(frame: pd.DataFrame, max_lag: int = 3,
                     alpha: float = 0.05) -> pd.DataFrame:
    if max_lag < 1:
        raise ValueError("max_lag must be >= 1")
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1")
    if len(frame) <= 5 * max_lag + 20:
        raise ValueError("Not enough observations for the selected max_lag")
    columns = list(frame.columns)
    tests: list[dict] = []
    for source in columns:
        for target in columns:
            if source == target:
                continue
            pair = frame[[target, source]].to_numpy(dtype=float)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                try:
                    result = grangercausalitytests(pair, maxlag=max_lag, verbose=False)
                    for lag, values in result.items():
                        p_value = float(values[0]["ssr_ftest"][1])
                        tests.append({"source": source, "target": target, "lag": int(lag),
                                      "p_value": p_value})
                except (ValueError, np.linalg.LinAlgError):
                    continue
    if not tests:
        return pd.DataFrame(columns=["source", "target", "lag", "p_value", "q_value", "significant"])
    result = pd.DataFrame(tests)
    reject, q_values, _, _ = multipletests(result["p_value"].to_numpy(), alpha=alpha, method="fdr_bh")
    result["q_value"] = q_values
    result["significant"] = reject
    return result.sort_values(["q_value", "p_value", "source", "target"]).reset_index(drop=True)


def significant_edges(results: pd.DataFrame) -> list[tuple[str, str, int]]:
    if results.empty:
        return []
    selected = results[results["significant"]].sort_values("q_value")
    # Keep the strongest lag per ordered pair for a compact graph.
    selected = selected.drop_duplicates(["source", "target"], keep="first")
    return [(str(r.source), str(r.target), int(r.lag)) for r in selected.itertuples()]
