from datetime import datetime, timedelta
from src.db import init_db, rows
from src.operations import list_staff, create_appointment, update_contact_preferences, queue_reminders
from src.notifications import delivery_enabled

def test_channel_consent_is_required_for_reminder_queue():
    init_db()
    dentist=list_staff("Dentist")[0]
    assistant=list_staff("Assistant")[0]
    start=(datetime.now()+timedelta(days=35)).replace(second=0,microsecond=0)
    appointment_id=create_appointment(
        "Test Patient Queue",start.isoformat(timespec="minutes"),30,"Consultation",
        dentist["id"],assistant["id"],"+919999000111","test@example.invalid",True,False,True
    )
    created=queue_reminders(hours=36*24,channels=["WhatsApp","SMS","Email"])
    records=rows("SELECT channel FROM notifications WHERE appointment_id=?",(appointment_id,))
    assert created >= 2
    assert {r["channel"] for r in records} == {"WhatsApp","Email"}

def test_reminder_queue_is_idempotent_for_same_appointment_and_channel():
    init_db()
    dentist=list_staff("Dentist")[0]
    assistant=list_staff("Assistant")[0]
    start=(datetime.now()+timedelta(days=36)).replace(second=0,microsecond=0)
    appointment_id=create_appointment(
        "Test Patient Idempotency",start.isoformat(timespec="minutes"),30,"Consultation",
        dentist["id"],assistant["id"],"+919999000112","test2@example.invalid",True,False,False
    )
    first=queue_reminders(hours=37*24,channels=["WhatsApp"])
    second=queue_reminders(hours=37*24,channels=["WhatsApp"])
    records=rows("SELECT id FROM notifications WHERE appointment_id=? AND channel='WhatsApp'",(appointment_id,))
    assert first >= 1
    assert second == 0
    assert len(records) == 1

def test_live_delivery_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("DENTALFLOW_SEND_ENABLED",raising=False)
    assert delivery_enabled() is False
