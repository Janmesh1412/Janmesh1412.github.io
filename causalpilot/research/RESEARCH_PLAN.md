# CausalPilot research plan

## Research question
Does an evidence-verification workflow improve the reliability of explanations generated from multivariate time-series analyses compared with an LLM-only explanation baseline?

## Hypotheses
- H1: Explicit statistical evidence and graph-level verification reduce unsupported causal claims in generated explanations.
- H2: Performance varies materially across linear, nonlinear, autocorrelated and confounded synthetic processes.
- H3: Agentic orchestration improves task completion and evidence traceability, but may increase latency and cost.

## Experimental design
1. Establish statistical baselines on synthetic datasets with known graphs.
2. Compare pairwise Granger, PCMCI+, VAR-LiNGAM and DYNOTEARS where assumptions and data formats are appropriate.
3. Compare LLM-only, tool-augmented and verified-agent explanation workflows.
4. Conduct ablations removing causal tools, retrieval, and verification.
5. Evaluate robustness under noise, missingness, sample-size changes and hidden confounding.

## Metrics
Forecasting: MAE, RMSE, sMAPE.
Graph recovery: precision, recall, F1, structural Hamming distance.
Explanation: unsupported-claim rate, evidence coverage, citation correctness, expert review.
Agent workflow: tool success, completion rate, latency and token/cost budget.

## Important methodological safeguards
- Separate discovery, tuning and evaluation data.
- Avoid random row splits for time-series tasks.
- Use multiple seeds and report confidence intervals.
- Do not interpret Granger predictability as physical causation.
- Report negative results and dataset limitations.
- Pre-register the primary hypothesis and primary metric before final evaluation.

## Next extensions
- PCMCI+ with Tigramite and conditional-independence testing.
- VAR-LiNGAM / DYNOTEARS comparison.
- Forecasting baselines and TimesFM adapter.
- LangGraph orchestration with deterministic tools.
- Retrieval of research literature with source-level citations.
