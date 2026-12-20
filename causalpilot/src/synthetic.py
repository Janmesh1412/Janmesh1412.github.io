"""Reproducible structural time-series generator with known lagged edges."""
from __future__ import annotations

import numpy as np
import pandas as pd

GROUND_TRUTH_EDGES = [
    ("sensor_a", "sensor_b", 1),
    ("sensor_a", "sensor_c", 2),
    ("sensor_b", "sensor_c", 1),
    ("sensor_c", "sensor_d", 1),
]


def generate_structural_series(samples: int = 1500, seed: int = 42,
                               burn_in: int = 200) -> tuple[pd.DataFrame, list[tuple[str, str, int]]]:
    """Generate a stable linear structural process; edges are source -> target."""
    if samples < 100:
        raise ValueError("samples must be at least 100")
    rng = np.random.default_rng(seed)
    total = samples + burn_in
    x = np.zeros((total, 4), dtype=float)
    noise = rng.normal(0, 0.65, size=(total, 4))
    for t in range(2, total):
        x[t, 0] = 0.35 * x[t - 1, 0] + noise[t, 0]
        x[t, 1] = 0.25 * x[t - 1, 1] + 0.75 * x[t - 1, 0] + noise[t, 1]
        x[t, 2] = (0.20 * x[t - 1, 2] + 0.48 * x[t - 1, 1]
                   + 0.35 * x[t - 2, 0] + noise[t, 2])
        x[t, 3] = 0.20 * x[t - 1, 3] + 0.70 * x[t - 1, 2] + noise[t, 3]
    frame = pd.DataFrame(x[burn_in:], columns=["sensor_a", "sensor_b", "sensor_c", "sensor_d"])
    frame.index.name = "time"
    return frame, list(GROUND_TRUTH_EDGES)
