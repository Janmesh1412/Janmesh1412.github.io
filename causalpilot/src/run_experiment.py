"""Command-line reproducible synthetic benchmark."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from .synthetic import generate_structural_series
from .discovery import discover_granger, significant_edges
from .metrics import edge_metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=1500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-lag", type=int, default=3)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--output", default="outputs")
    args = parser.parse_args()
    frame, truth = generate_structural_series(args.samples, args.seed)
    results = discover_granger(frame, args.max_lag, args.alpha)
    edges = significant_edges(results)
    metrics = edge_metrics(truth, edges)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    results.to_csv(out / "edge_tests.csv", index=False)
    summary = {"seed": args.seed, "samples": args.samples, "max_lag": args.max_lag,
               "alpha": args.alpha, "ground_truth_edges": truth,
               "predicted_edges": edges, "metrics": metrics}
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
