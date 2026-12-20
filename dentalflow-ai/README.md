# DentalFlow AI
## Single-clinic operations and consent-gated patient messaging

DentalFlow AI is a portfolio-grade dental clinic operations prototype. It combines appointment and staff scheduling, task workflows, a clinic SOP RAG assistant, patient arrival coordination, and configurable WhatsApp, SMS and email notification adapters.

> **Demo / pre-production:** Synthetic records only. Do not enter real patient data until a proper security and privacy review is completed. Live messaging is disabled by default. This is not an EHR, medical device, diagnostic system or substitute for clinical judgement.

## Current capabilities
- Text-based patient profiles with searchable names, phone numbers and email addresses.
- Longitudinal visit records: patient-reported complaint, dentist observations, treatment, medication notes, follow-up and dentist notes.
- Patient timeline and keyword search across profile and visit-history text.
- Structured history overview showing visit count, latest visit, recorded treatments and entries with follow-up notes. This is a deterministic summary, not an AI diagnosis or treatment recommendation.
- Appointment booking, status tracking and dentist/assistant overlap checks.
- Per-appointment contact details and separate WhatsApp, SMS and email consent flags.
- Consent-eligible reminder queue with per-channel idempotency keys.
- Provider adapters for WhatsApp Cloud API, Twilio SMS and SMTP email.
- Explicit live-delivery kill switch: `DENTALFLOW_SEND_ENABLED=false` by default.
- Delivery status, provider reference and error tracking.
- Staff task assignment and completion.
- Patient ETA / arrival coordination (manual or voluntarily supplied; no background location tracking).
- RAG assistant over clinic operations SOPs, with TF-IDF retrieval and optional OpenAI answer generation.
- SQLite persistence, CSV exports and automated tests.

## Patient history (Version 3)
The Patient history tab lets clinic staff create a patient profile, save text-based visit notes and search across patient details and visit fields. Each visit remains a separate dated record so the clinic can review the longitudinal timeline. The overview is deterministic and displays the saved facts; it does not infer a diagnosis or recommend treatment. Patient history data is not sent to an external LLM in this version.

## Architecture
```text
Streamlit clinic dashboard
  |-- Booking / staff / task / arrival coordination
  |-- Contact preferences + per-channel consent
  |       |
  |       v
  |   Reminder rules -> idempotent notification outbox
  |       |                  |
  |       |                  v
  |       |           Provider adapters
  |       |           WhatsApp Cloud API
  |       |           Twilio SMS
  |       |           SMTP email
  |       v
  |   Delivery state / provider reference / error
  |
  |-- SOP documents -> TF-IDF retrieval -> optional LLM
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

## Messaging setup
1. Copy `.env.example` to `.env`.
2. Configure only the provider you intend to test.
3. Keep `DENTALFLOW_SEND_ENABLED=false` while testing.
4. Create a test appointment with a valid destination and record consent only after the patient has explicitly opted in.
5. Generate the notification queue and inspect recipient, channel and message text.
6. For a controlled provider test, set `DENTALFLOW_SEND_ENABLED=true`, configure credentials and use a test recipient you control.

Provider variables:
- WhatsApp Cloud API: `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, optional `WHATSAPP_API_VERSION`.
- Twilio SMS: `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`.
- SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, optional `SMTP_FROM`.

The app does not send messages merely because credentials exist. Live sending also requires the explicit kill switch and active channel consent. The current UI sends one selected queued notification at a time. Provider-specific templates, delivery webhooks, retry policies and scheduled background dispatch are future work.

## Database migration
The app performs additive SQLite migrations at startup to add contact preferences and notification delivery fields to existing local databases. New consent values default to false. Existing records are not automatically opted in.

## Tests
```bash
pytest -q
```

## Privacy, security and clinical governance
- Use synthetic records only in this portfolio version. Patient history includes sensitive health information and must not be used with real patients until authentication, role-based permissions, audit logging, encryption, backup/recovery, retention/deletion controls and applicable privacy/legal review are implemented.
- Capture and retain consent evidence, timestamps, source and withdrawal history before production deployment; the current prototype stores only channel-level consent flags and is not a complete consent ledger.
- Respect opt-outs and applicable messaging laws and provider policies.
- Avoid putting diagnosis, treatment or other sensitive clinical details in reminder messages.
- Add authentication, role-based access, audit trails, encryption at rest/in transit, secrets management, backups, retention/deletion workflows and monitoring before real patient use.
- Obtain local legal/privacy review and clinic approval before production use.
- AI is restricted to operational SOP retrieval. It must not diagnose, prescribe, triage emergencies or make treatment decisions.
