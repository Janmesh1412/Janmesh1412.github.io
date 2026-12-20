# DentalFlow AI
## AI-assisted dental clinic operations and patient communication

DentalFlow AI is a portfolio-grade clinic operations prototype. It combines appointment and staff scheduling, treatment-workflow tracking, patient communication reminders, a RAG knowledge assistant, and a simple travel/arrival coordination board.

> Demo only: all included records are synthetic. Do not enter real patient information, clinical images, medical histories, insurance details, or confidential clinic data. This prototype is not an electronic health record, medical device, diagnostic system, or substitute for clinical judgement.

## Features
- Appointment booking, rescheduling, cancellation and status tracking.
- Assign dentists and assistants, with basic staff availability checks.
- Daily operations dashboard and treatment-task board.
- Due/overdue reminder queue with a notification outbox (demo mode; no messages are sent externally).
- RAG assistant over a curated, editable clinic operations knowledge base (TF-IDF retrieval, optional OpenAI answer generation).
- Patient arrival coordination board: manually record ETA/arrival state, flag late arrivals and show schedule impact.
- CSV exports, SQLite persistence, synthetic seed data and tests.
- Clear separation between operational workflow and clinical decisions.

## Architecture
```text
Streamlit UI
  |-- Appointments / staff / tasks / arrival board
  |-- Reminder rules -> notification outbox (demo adapter)
  |-- Clinic SOP documents -> chunking -> TF-IDF retrieval -> optional LLM
  |
SQLite operational store
```

## Run locally
Python 3.10–3.12:
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Optional LLM configuration:
```bash
# Copy .env.example to .env and add a key locally.
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
```
Without a key, the assistant returns retrieved source passages. Never commit secrets.

## Demo data and persistence
The app creates a local SQLite database at `data/dentalflow_demo.db` and seeds fictional appointments and staff on first run. The database is ignored by Git. Reset the demo by stopping the app and deleting that local database.

## Integrations roadmap
- SMS/WhatsApp/email provider adapters with consent, opt-out and delivery receipts.
- Google/Outlook calendar sync and secure patient self-booking portal.
- Maps/traffic API adapter for travel-time estimates and consent-based arrival sharing.
- Role-based access control, audit logs, encryption, backups and tenant isolation.
- FHIR-compatible integration only after privacy, legal and security review.

## Responsible use
- Appointment reminders must respect communication consent and local regulations.
- Do not use AI to diagnose, prescribe, prioritise emergencies, or make treatment decisions.
- Emergency symptoms must be escalated to a qualified clinician or local emergency service using clinic-approved protocols.
- Real deployment requires a privacy impact assessment, security review, clinical governance, access controls, retention policy and jurisdiction-specific legal review.
