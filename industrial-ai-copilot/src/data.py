from pathlib import Path
import random
import pandas as pd
from .config import DATA_DIR

FEATURES = ["temperature_c", "vibration_mm_s", "pressure_bar", "motor_current_a", "operating_hours"]

def _generate_synthetic_dataset(path: Path, rows: int = 600) -> None:
    rng = random.Random(42)
    records = []
    for _ in range(rows):
        condition = rng.choices(["Normal", "Warning", "Critical"], weights=[0.68, 0.23, 0.09])[0]
        if condition == "Normal":
            temp, vib, pressure, current = rng.gauss(68, 7), max(.2, rng.gauss(2, .7)), rng.gauss(8.5, .8), rng.gauss(38, 5)
        elif condition == "Warning":
            temp, vib, pressure, current = rng.gauss(91, 9), max(.5, rng.gauss(5.8, 1.4)), rng.gauss(7.2, 1.2), rng.gauss(47, 7)
        else:
            temp, vib, pressure, current = rng.gauss(116, 12), max(1, rng.gauss(10.5, 2.2)), rng.gauss(5.8, 1.5), rng.gauss(58, 9)
        records.append({
            "temperature_c": round(max(20, temp), 2),
            "vibration_mm_s": round(vib, 2),
            "pressure_bar": round(max(.5, pressure), 2),
            "motor_current_a": round(max(5, current), 2),
            "operating_hours": round(rng.uniform(500, 45000), 1),
            "condition": condition,
        })
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records).to_csv(path, index=False)

def load_telemetry() -> pd.DataFrame:
    path = DATA_DIR / "synthetic_equipment_telemetry.csv"
    if not path.exists():
        _generate_synthetic_dataset(path)
    return pd.read_csv(path)

def validate_telemetry(values: dict) -> dict:
    limits = {
        "temperature_c": (0, 180), "vibration_mm_s": (0, 50),
        "pressure_bar": (0, 100), "motor_current_a": (0, 500),
        "operating_hours": (0, 200000),
    }
    clean = {}
    for feature, (low, high) in limits.items():
        value = float(values[feature])
        if not low <= value <= high:
            raise ValueError(f"{feature} must be between {low} and {high}.")
        clean[feature] = value
    return clean
