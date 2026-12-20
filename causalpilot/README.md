# CausalPilot
### Evidence-grounded causal discovery for multivariate time series

CausalPilot is an open, reproducible research prototype for investigating directed, lagged relationships in multivariate time-series data. It combines a synthetic structural time-series benchmark, pairwise Granger-causality testing, graph evaluation against known ground truth, and an interactive research dashboard.

> **Research caution:** Granger predictability is not proof of physical causation. Hidden confounders, non-stationarity, sampling choices and omitted variables can produce misleading edges. Treat discovered graphs as hypotheses requiring domain validation.

## Research question
Can a transparent statistical evidence layer improve the reliability and auditability of AI-generated explanations of multivariate time-series behaviour?

## MVP capabilities
- Generate a reproducible multivariate structural time-series dataset with a known directed lagged graph.
- Upload a CSV or use the built-in synthetic benchmark.
- Run pairwise Granger-causality tests across candidate variable pairs and lags.
- Apply Benjamini-Hochberg false-discovery-rate correction.
- Visualise a directed graph with lag and adjusted p-value metadata.
- Compare discovered edges with synthetic ground truth using precision, recall, F1 and structural Hamming distance (SHD).
- Export edge tables and experiment summaries.
- Run automated tests and CI.

## Architecture
```text
CSV / synthetic generator
        |
        v
Validation + preprocessing
        |
        +----------------------+
        |                      |
        v                      v
Granger discovery        Ground-truth graph
        |                      |
        v                      |
Multiple-testing correction   |
        |                      |
        +----------+-----------+
                   v
             Graph metrics
                   |
                   v
        Streamlit research UI
        (graph, evidence, exports)
```

## Quick start
Python 3.10–3.12 recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Run an experiment from the command line
```bash
python -m src.run_experiment --samples 1500 --seed 42 --max-lag 3
pytest -q
```

## Input CSV format
- One row per equally spaced time step.
- Numeric columns are treated as observed variables.
- Missing values are linearly interpolated and remaining edge gaps are dropped.
- The first column can be a timestamp; select variables in the dashboard.
- Do not mix identifiers or categorical labels into the numeric time-series matrix.

## Reproducibility
Every synthetic run records the random seed, sample count, selected lag limit, significance threshold and correction method. The synthetic generator exposes its ground-truth edges so graph-recovery metrics can be computed. For real uploaded data, ground truth is usually unavailable; the app therefore reports discovered edges and statistical evidence, not accuracy.

## Research plan
1. Establish synthetic benchmark baselines and validate graph recovery.
2. Compare Granger with PCMCI+ (Tigramite), VAR-LiNGAM and DYNOTEARS where assumptions permit.
3. Add forecasting baselines and foundation-model adapters.
4. Add an agentic research workflow that proposes analyses but delegates all statistical calculations to tested Python tools.
5. Evaluate explanation faithfulness, abstention, robustness and ablations.

## Limitations
- Pairwise Granger tests do not condition on all other variables and can mistake indirect links for direct links.
- Linear tests can miss nonlinear and contemporaneous relationships.
- Stationarity and sampling assumptions matter.
- Synthetic data is not a substitute for plant validation.
- The MVP does not establish causal effects or recommend operational interventions.

## Safety and privacy
Use public or synthetic data only. Never commit proprietary plant historian exports, PI tags, maintenance records, credentials or employer documents. This educational prototype is not validated for operational or safety-critical decisions.

## License
MIT for the code in this repository. Dataset licences remain with their respective owners; check each source before redistribution.
