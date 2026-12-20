import pandas as pd
import pytest
from src.data import prepare_frame

def test_prepare_frame_interpolates_missing_values():
    frame = pd.DataFrame({"a": [1.0, None, 3.0, 4.0], "b": [2.0, 3.0, 4.0, 5.0]})
    # The minimum length check is intentionally tested with a longer frame.
    frame = pd.concat([frame] * 15, ignore_index=True)
    result = prepare_frame(frame)
    assert result.isna().sum().sum() == 0

def test_prepare_frame_rejects_single_numeric_column():
    with pytest.raises(ValueError):
        prepare_frame(pd.DataFrame({"a": range(60), "label": ["x"] * 60}))
