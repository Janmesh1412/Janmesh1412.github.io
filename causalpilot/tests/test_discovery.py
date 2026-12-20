from src.synthetic import generate_structural_series
from src.discovery import discover_granger, significant_edges

def test_discovery_returns_valid_test_table():
    frame, _ = generate_structural_series(samples=600, seed=21)
    result = discover_granger(frame, max_lag=2, alpha=0.05)
    assert {"source", "target", "lag", "p_value", "q_value", "significant"} <= set(result.columns)
    assert result["p_value"].between(0, 1).all()
    assert isinstance(significant_edges(result), list)
