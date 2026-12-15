import streamlit as st
import pandas as pd
from src.config import OPENAI_API_KEY, OPENAI_MODEL
from src.data import FEATURES, load_telemetry, validate_telemetry
from src.predictor import predict_condition
from src.rag import LocalRetriever, answer_question

st.set_page_config(page_title="Industrial AI Copilot", page_icon="🏭", layout="wide")
st.title("🏭 Industrial AI Copilot")
st.caption("Portfolio prototype for industrial knowledge retrieval and equipment-health analytics.")

if "retriever" not in st.session_state:
    st.session_state.retriever = LocalRetriever()

with st.sidebar:
    st.header("Knowledge base")
    uploads = st.file_uploader("Upload maintenance documents", type=["pdf", "txt", "md"], accept_multiple_files=True)
    if st.button("Index uploaded documents", use_container_width=True):
        errors, before = [], len(st.session_state.retriever.chunks)
        for upload in uploads or []:
            try:
                st.session_state.retriever.add_file(upload.name, upload.getvalue())
            except Exception as exc:
                errors.append(f"{upload.name}: {exc}")
        added = len(st.session_state.retriever.chunks) - before
        if added:
            st.success(f"Indexed {added} text chunks.")
        for error in errors:
            st.error(error)
    st.info(f"Indexed chunks: {len(st.session_state.retriever.chunks)}")
    st.success(f"LLM enabled · {OPENAI_MODEL}") if OPENAI_API_KEY else st.warning("No API key: retrieval-only mode.")

tab1, tab2, tab3 = st.tabs(["Equipment health", "Maintenance copilot", "About & data"])
with tab1:
    st.subheader("Equipment condition assessment")
    left, right = st.columns(2)
    with left:
        defaults = {"temperature_c":78.0, "vibration_mm_s":3.2, "pressure_bar":8.5, "motor_current_a":42.0, "operating_hours":12000.0}
        labels = {"temperature_c":("Temperature (°C)",0,180), "vibration_mm_s":("Vibration (mm/s)",0,50), "pressure_bar":("Pressure (bar)",0,100), "motor_current_a":("Motor current (A)",0,500), "operating_hours":("Operating hours",0,200000)}
        values = {}
        for key in FEATURES:
            label, low, high = labels[key]
            values[key] = st.number_input(label, min_value=float(low), max_value=float(high), value=defaults[key])
        run = st.button("Assess equipment", type="primary")
    with right:
        st.markdown("**Prediction**")
        if run:
            try:
                result = predict_condition(validate_telemetry(values))
                c1, c2 = st.columns(2)
                c1.metric("Predicted condition", result["condition"])
                c2.metric("Estimated risk score", f'{result["risk_score"]}%')
                st.progress(min(result["risk_score"] / 100, 1.0))
                st.bar_chart(pd.Series(result["probabilities"], name="Probability"))
                st.info(result["recommendation"])
                st.caption("Illustrative model output only. Validate with qualified engineers and site-specific limits.")
            except Exception as exc:
                st.error(str(exc))
        else:
            st.write("Enter readings and select Assess equipment.")
with tab2:
    st.subheader("Ask the maintenance knowledge base")
    question = st.text_input("Question", placeholder="What checks should be performed when vibration increases?")
    if st.button("Ask copilot", type="primary", disabled=not question.strip()):
        hits = st.session_state.retriever.search(question, top_k=4)
        st.markdown(answer_question(question, hits, OPENAI_API_KEY, OPENAI_MODEL))
        if hits:
            with st.expander("Retrieved evidence"):
                for index, hit in enumerate(hits, 1):
                    st.markdown(f"**{index}. {hit['source']}** · relevance {hit['score']:.3f}")
                    st.write(hit["text"])
with tab3:
    st.subheader("Prototype scope")
    st.write("Demonstrates document retrieval and supervised equipment-condition classification.")
    st.dataframe(load_telemetry().head(12), use_container_width=True)
    st.warning("Synthetic data and baseline model are for learning only, not certified condition monitoring or safety decisions.")
