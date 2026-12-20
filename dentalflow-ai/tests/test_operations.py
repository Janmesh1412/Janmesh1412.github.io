from datetime import datetime, timedelta
from src.db import init_db, rows
from src.operations import list_staff, create_appointment

def test_demo_database_seeds_staff():
    init_db()
    staff=list_staff()
    assert any(s["role"]=="Dentist" for s in staff)
    assert any(s["role"]=="Assistant" for s in staff)

def test_booking_validation_rejects_empty_patient_label():
    init_db()
    dentist=list_staff("Dentist")[0]
    assistant=list_staff("Assistant")[0]
    try:
        create_appointment("",(datetime.now()+timedelta(days=30)).isoformat(),30,"Consultation",dentist["id"],assistant["id"])
    except ValueError:
        assert True
    else:
        assert False
