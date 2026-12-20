from src.metrics import edge_metrics

def test_edge_metrics_perfect_graph():
    edges = [("a", "b", 1), ("b", "c", 2)]
    result = edge_metrics(edges, edges)
    assert result["precision"] == 1
    assert result["recall"] == 1
    assert result["f1"] == 1
    assert result["shd"] == 0

def test_edge_metrics_detects_reversal():
    result = edge_metrics([("a", "b", 1)], [("b", "a", 1)])
    assert result["shd"] == 1
