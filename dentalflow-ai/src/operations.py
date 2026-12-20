from __future__ import annotations
from datetime import datetime, timedelta
from .db import rows, execute

def list_staff(role=None):
    if role:
        return rows("SELECT * FROM staff WHERE active=1 AND role=? ORDER BY name",(role,))
    return rows("SELECT * FROM staff WHERE active=1 ORDER BY role,name")

def list_appointments():
    return rows("""SELECT a.*, d.name AS dentist_name, s.name AS assistant_name
      FROM appointments a LEFT JOIN staff d ON a.dentist_id=d.id
      LEFT JOIN staff s ON a.assistant_id=s.id ORDER BY a.starts_at""")

def create_appointment(patient_label, starts_at, duration_min, service, dentist_id, assistant_id):
    if not patient_label.strip():
        raise ValueError("A demo patient label is required.")
    start=datetime.fromisoformat(starts_at)
    if duration_min < 10 or duration_min > 240:
        raise ValueError("Duration must be between 10 and 240 minutes.")
    end=start+timedelta(minutes=duration_min)
    for staff_id, label in ((dentist_id,"Dentist"),(assistant_id,"Assistant")):
        if not staff_id:
            continue
        existing=rows("""SELECT starts_at,duration_min FROM appointments
          WHERE status NOT IN ('Cancelled','Completed') AND (dentist_id=? OR assistant_id=?)""",(staff_id,staff_id))
        for item in existing:
            old=datetime.fromisoformat(item["starts_at"])
            old_end=old+timedelta(minutes=item["duration_min"])
            if start < old_end and old < end:
                raise ValueError(f"{label} has an overlapping appointment.")
    return execute("""INSERT INTO appointments(patient_label,starts_at,duration_min,service,dentist_id,assistant_id,status,created_at)
      VALUES(?,?,?,?,?,?,?,?)""",(patient_label.strip(),start.isoformat(timespec="minutes"),duration_min,service,dentist_id or None,assistant_id or None,"Booked",datetime.now().isoformat(timespec="minutes")))

def update_appointment_status(appointment_id,status):
    if status not in {"Booked","Confirmed","Arrived","In treatment","Completed","Cancelled","No-show"}:
        raise ValueError("Unsupported appointment status.")
    execute("UPDATE appointments SET status=? WHERE id=?",(status,appointment_id))

def update_arrival(appointment_id,eta,status):
    if status not in {"Not shared","On the way","Arrived","Delayed","Unable to attend"}:
        raise ValueError("Unsupported arrival status.")
    execute("UPDATE appointments SET arrival_eta=?,arrival_status=? WHERE id=?",(eta or None,status,appointment_id))

def create_task(title,owner_id,due_at,priority):
    return execute("INSERT INTO tasks(title,owner_id,due_at,priority) VALUES(?,?,?,?)",(title,owner_id or None,due_at,priority))

def reminder_candidates(hours=24):
    now=datetime.now()
    upcoming=rows("""SELECT * FROM appointments WHERE status NOT IN ('Cancelled','Completed','No-show')
      AND starts_at>=? AND starts_at<=? ORDER BY starts_at""",
      (now.isoformat(timespec="minutes"),(now+timedelta(hours=hours)).isoformat(timespec="minutes")))
    queued=rows("SELECT appointment_id FROM notifications WHERE status='Queued'")
    already={r["appointment_id"] for r in queued}
    return [a for a in upcoming if a["id"] not in already]

def queue_reminders(hours=24):
    candidates=reminder_candidates(hours)
    for a in candidates:
        when=datetime.fromisoformat(a["starts_at"]).strftime("%d %b at %I:%M %p")
        msg=f"Demo reminder: your dental clinic appointment is scheduled for {when}. Please contact the clinic if you need to change it."
        execute("""INSERT INTO notifications(appointment_id,channel,recipient_label,message,due_at,created_at)
          VALUES(?,?,?,?,?,?)""",(a["id"],"Demo / in-app",a["patient_label"],msg,datetime.now().isoformat(timespec="minutes"),datetime.now().isoformat(timespec="minutes")))
    return len(candidates)
