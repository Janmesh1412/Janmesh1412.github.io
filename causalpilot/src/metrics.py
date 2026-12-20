"""Graph recovery metrics for datasets with known ground-truth edges."""
from __future__ import annotations


def edge_metrics(truth: list[tuple[str, str, int]],
                 predicted: list[tuple[str, str, int]]) -> dict[str, float | int]:
    truth_set = {(a, b) for a, b, _ in truth}
    pred_set = {(a, b) for a, b, _ in predicted}
    tp = len(truth_set & pred_set)
    fp = len(pred_set - truth_set)
    fn = len(truth_set - pred_set)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    # Directed structural Hamming distance: edge addition/deletion/reversal cost 1.
    shd = 0
    remaining_truth = set(truth_set)
    remaining_pred = set(pred_set)
    for a, b in list(remaining_truth):
        if (b, a) in remaining_pred and (a, b) not in remaining_pred:
            shd += 1
            remaining_truth.remove((a, b))
            remaining_pred.remove((b, a))
    shd += len(remaining_truth ^ remaining_pred)
    return {"true_positive": tp, "false_positive": fp, "false_negative": fn,
            "precision": precision, "recall": recall, "f1": f1, "shd": shd}
