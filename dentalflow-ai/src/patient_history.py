from __future__ import annotations
from datetime import date, datetime
from .db import rows, execute

def create_patient(name: str, phone: str = "", email: str = "", date_of_birth: str = "", notes: str = "") -> int:
    name=(name or "").strip()
    if not name:
        raise ValueError("Patient name is required.")
    if phone.strip():
        existing=rows("SELECT id FROM patients WHERE phone=?",(phone.strip(),))
        if existing:
            raise ValueError("A patient with this phone number already exists.")
    return execute("""INSERT INTO patients(name,phone,email,date_of_birth,notes,created_at,updated_at)
        VALUES(?,?,?,?,?,?,?)""",(name,phone.strip(),email.strip(),date_of_birth.strip(),notes.strip(),
        datetime.now().isoformat(timespec="seconds"),datetime.now().isoformat(timespec="seconds")))

def list_patients():
    return rows("SELECT * FROM patients ORDER BY name COLLATE NOCASE")

def get_patient(patient_id: int):
    found=rows("SELECT * FROM patients WHERE id=?",(patient_id,))
    if not found:
        raise ValueError("Patient not found.")
    return found[0]

def save_visit(patient_id: int, visit_date: str, complaint: str, observations: str = "",
               treatment: str = "", medications: str = "", follow_up: str = "", dentist_notes: str = "") -> int:
    get_patient(patient_id)
    try:
        date.fromisoformat(visit_date)
    except ValueError as exc:
        raise ValueError("Visit date must be a valid date.") from exc
    if not any((complaint.strip(),observations.strip(),treatment.strip(),dentist_notes.strip())):
        raise ValueError("Add at least a complaint, observation, treatment or dentist note.")
    visit_id=execute("""INSERT INTO patient_visits(patient_id,visit_date,complaint,observations,treatment,
        medications,follow_up,dentist_notes,created_at) VALUES(?,?,?,?,?,?,?,?,?)""",
        (patient_id,visit_date,complaint.strip(),observations.strip(),treatment.strip(),medications.strip(),
         follow_up.strip(),dentist_notes.strip(),datetime.now().isoformat(timespec="seconds")))
    execute("UPDATE patients SET updated_at=? WHERE id=?",(datetime.now().isoformat(timespec="seconds"),patient_id))
    return visit_id

def patient_history(patient_id: int):
    get_patient(patient_id)
    return rows("SELECT * FROM patient_visits WHERE patient_id=? ORDER BY visit_date DESC,id DESC",(patient_id,))

def search_patient_history(query: str):
    term=(query or "").strip()
    if not term:
        return []
    pattern=f"%{term}%"
    return rows("""SELECT p.id AS patient_id,p.name,p.phone,v.id AS visit_id,v.visit_date,
        v.complaint,v.observations,v.treatment,v.medications,v.follow_up,v.dentist_notes
        FROM patients p LEFT JOIN patient_visits v ON v.patient_id=p.id
        WHERE p.name LIKE ? OR p.phone LIKE ? OR p.email LIKE ? OR v.complaint LIKE ?
          OR v.observations LIKE ? OR v.treatment LIKE ? OR v.medications LIKE ? OR v.follow_up LIKE ?
          OR v.dentist_notes LIKE ?
        ORDER BY p.name COLLATE NOCASE,v.visit_date DESC""",
        (pattern,pattern,pattern,pattern,pattern,pattern,pattern,pattern,pattern))

def build_history_summary(patient_id: int) -> dict:
    patient=get_patient(patient_id)
    visits=patient_history(patient_id)
    treatments=sorted({v["treatment"] for v in visits if v["treatment"]})
    pending=[v for v in visits if v["follow_up"]]
    complaints=[v["complaint"] for v in visits if v["complaint"]]
    return {"patient":patient,"visits":visits,"visit_count":len(visits),
            "latest_visit":visits[0]["visit_date"] if visits else None,
            "treatments":treatments,"follow_ups":pending,"complaints":complaints}
