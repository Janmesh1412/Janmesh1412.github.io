from __future__ import annotations

import json
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import networkx as nx

from src.data import load_csv_bytes, prepare_frame
from src.synthetic import generate_structural_series
from src.discovery import discover_granger, significant_edges
from src.metrics import edge_metrics

st.set_page_config(page_title="CausalPilot | Research Lab", page_icon="🧪", layout="wide")
st.title("🧪 CausalPilot")
st.caption("Evidence-grounded causal discovery for multivariate time-series research")
st.warning("A Granger-causality edge indicates predictive precedence, not proof of physical causation. Validate assumptions and domain mechanisms.")

with st.sidebar:
    st.header("Experiment settings")
    samples = st.slider("Synthetic samples", 300, 5000, 1500, 100)
    seed = st.number_input("Random seed", min_value=0, max_value=999999, value=42)
    max_lag = st.slider("Maximum lag", 1, 8, 3)
    alpha = st.select_slider("FDR significance level", options=[0.01, 0.025, 0.05, 0.1], value=0.05)
    uploaded = st.file_uploader("Or upload a numeric CSV", type=["csv"])

if uploaded:
    try:
        data = load_csv_bytes(uploaded.getvalue())
        truth = None
        st.success(f"Loaded {len(data):,} rows and {len(data.columns)} numeric variables.")
    except Exception as exc:
        st.error(f"Could not load CSV: {exc}")
        st.stop()
else:
    data, truth = generate_structural_series(int(samples), int(seed))
    st.info("Using the built-in structural synthetic benchmark with known ground-truth edges.")

st.subheader("Dataset preview")
st.dataframe(data.head(12), use_container_width=True)
st.line_chart(data.iloc[:, :min(5, len(data.columns))], height=220)

if st.button("Run causal discovery", type="primary", use_container_width=True):
    try:
        with st.spinner("Testing lagged predictive relationships and correcting for multiple comparisons..."):
            tests = discover_granger(prepare_frame(data), int(max_lag), float(alpha))
            edges = significant_edges(tests)
            st.session_state["tests"] = tests
            st.session_state["edges"] = edges
            st.session_state["truth"] = truth
            st.session_state["metrics"] = edge_metrics(truth, edges) if truth is not None else None
    except Exception as exc:
        st.error(f"Analysis failed: {exc}")

if "tests" in st.session_state:
    tests = st.session_state["tests"]
    edges = st.session_state["edges"]
    st.subheader("Discovery results")
    c1, c2, c3 = st.columns(3)
    c1.metric("Candidate tests", len(tests))
    c2.metric("Significant ordered pairs", len(edges))
    c3.metric("Variables", len(data.columns))
    graph = nx.DiGraph()
    graph.add_nodes_from(data.columns)
    for source, target, lag in edges:
        graph.add_edge(source, target, lag=lag)
    pos = nx.spring_layout(graph, seed=7)
    edge_x, edge_y = [], []
    for source, target in graph.edges():
        x0, y0 = pos[source]; x1, y1 = pos[target]
        edge_x += [x0, x1, None]; edge_y += [y0, y1, None]
    node_x = [pos[n][0] for n in graph.nodes()]
    node_y = [pos[n][1] for n in graph.nodes()]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines", line=dict(width=1.7), hoverinfo="none"))
    fig.add_trace(go.Scatter(x=node_x, y=node_y, mode="markers+text", text=list(graph.nodes()),
                             textposition="bottom center", marker=dict(size=24), hoverinfo="text"))
    fig.update_layout(title="Discovered directed predictive graph", showlegend=False,
                      xaxis=dict(visible=False), yaxis=dict(visible=False), height=420,
                      margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig, use_container_width=True)
    edge_view = tests[tests["significant"]].copy()
    st.markdown("**Significant tests after Benjamini–Hochberg correction**")
    st.dataframe(edge_view, use_container_width=True)
    st.download_button("Download all test results", tests.to_csv(index=False), "causal_tests.csv", "text/csv")
    if st.session_state.get("metrics") is not None:
        st.markdown("**Synthetic ground-truth evaluation**")
        st.json(st.session_state["metrics"])
        st.caption("Metrics compare directed variable pairs; lag accuracy is not included in this first MVP.")
    else:
        st.info("Ground truth is unknown for uploaded data. Accuracy metrics are therefore not available.")
