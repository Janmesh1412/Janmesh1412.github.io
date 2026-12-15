from src.data import validate_telemetry
from src.predictor import predict_condition

def test_prediction_has_expected_fields():
    values = validate_telemetry({
        "temperature_c": 78, "vibration_mm_s": 3.2, "pressure_bar": 8.5,
        "motor_current_a": 42, "operating_hours": 12000,
    })
    result = predict_condition(values)
    assert result["condition"] in {"Normal", "Warning", "Critical"}
    assert 0 <= result["risk_score"] <= 100
    assert result["recommendation"]
