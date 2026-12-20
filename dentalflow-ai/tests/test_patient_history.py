from datetime import date
import pytest
from src.db import init_db, rows
from src.patient_history import create_patient, save_visit, patient_history, search_patient_history, build_history_summary

def test_patient_history_is_saved_and_searchable():
    init_db()
    suffix=str(__import__("time").time_ns())
    patient_id=create_patient("History Test "+suffix,"+919876"+suffix[-6:],"history"+suffix+"@example.invalid")
    save_visit(patient_id,date.today().isoformat(),"Pain in lower molar","Sensitivity noted","Consultation","None","Review in one week","Demo note")
    visits=patient_history(patient_id)
    assert len(visits)==1
    assert visits[0]["treatment"]=="Consultation"
    found=search_patient_history("lower molar")
    assert any(item["patient_id"]==patient_id for item in found)
    summary=build_history_summary(patient_id)
    assert summary["visit_count"]==1
    assert summary["follow_ups"][0]["follow_up"]=="Review in one week"

def test_patient_requires_name_and_visit_requires_content():
    init_db()
    with pytest.raises(ValueError):
        create_patient("   ")
    patient_id=create_patient("Validation Test "+str(__import__("time").time_ns()))
    with pytest.raises(ValueError):
        save_visit(patient_id,date.today().isoformat(),"","","","","","")
