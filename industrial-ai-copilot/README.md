# Industrial AI Copilot

A portfolio project combining industrial document Q&A (RAG), equipment-health prediction, and maintenance recommendations.

> Uses synthetic demonstration data. Never upload employer documents, internal PI tags, credentials, or confidential process data.

## Features
- Upload PDF, TXT, and Markdown maintenance documents.
- Retrieve relevant passages using local TF-IDF search.
- Optional OpenAI-powered grounded answers; retrieval-only fallback works without an API key.
- Predict equipment condition (Normal / Warning / Critical) with a scikit-learn pipeline.
- Display risk estimates, class probabilities, and advisory maintenance actions.
- Streamlit dashboard, Dockerfile, tests, and GitHub Actions CI.

## Architecture
```text
Maintenance documents -> extraction -> chunking -> TF-IDF retrieval --+
                                                                       +-> grounded answer (optional LLM)
Question --------------------------------------------------------------+
Telemetry -> feature pipeline -> health classifier -> risk + advisory action
                                      |
                                  Streamlit UI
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

Set `OPENAI_API_KEY` to enable hosted LLM answers. Without it, the app displays retrieved evidence.
See `.env.example`.

Train baseline model and run tests:
```bash
python -m src.train_model
pytest -q
```

The synthetic dataset is generated automatically on first run and stored locally at `data/synthetic_equipment_telemetry.csv`.

## Project structure
```text
industrial-ai-copilot/
├── app.py
├── src/                 # data, RAG, prediction, training
├── tests/
├── .github/workflows/ci.yml
├── requirements.txt
├── Dockerfile
└── README.md
```

## Roadmap
- [ ] Qdrant / pgvector retrieval
- [ ] LangGraph troubleshooting agents with human approval
- [ ] Time-series anomaly detection and model monitoring
- [ ] FastAPI service and React frontend
- [ ] Retrieval and answer-faithfulness evaluation
- [ ] Role-based access control and audit logging

## Responsible use
This is an educational prototype. Synthetic model outputs and recommendations are illustrative, not validated for industrial operation or safety-critical decisions. Qualified engineers must validate any real-world application.
