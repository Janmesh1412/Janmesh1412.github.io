from __future__ import annotations
from datetime import datetime, timedelta
from .db import rows, execute

CHANNELS = {
    "WhatsApp": ("phone", "consent_whatsapp"),
    "SMS": ("phone", "consent_sms"),
    "Email": ("email", "consent_email"),
}

def list_staff(role=None):
    if role:
        return rows("SELECT * FROM staff WHERE active=1 AND role=? ORDER BY name",(role,))
    return rows("SELECT * FROM staff WHERE active=1 ORDER BY role,name")

def list_appointments():
    return rows("""SELECT a.*, d.name AS dentist_name, s.name AS assistant_name
      FROM appointments a LEFT JOIN staff d ON a.dentist_id=d.id
      LEFT JOIN staff s ON a.assistant_id=s.id ORDER BY a.starts_at""")

def create_appointment(patient_label, starts_at, duration_min, service, dentist_id, assistant_id,
                       phone="", email="", consent_whatsapp=False, consent_sms=False, consent_email=False):
    if not patient_label.strip():
        raise ValueError("A patient label is required.")
    start=datetime.fromisoformat(starts_at)
    if duration_min < 10 or duration_min > 240:
        raise ValueError("Duration must be between 10 and 240 minutes.")
    end=start+timedelta(minutes=duration_min)
    if consent_whatsapp and not phone.strip():
        raise ValueError("A phone number is required for WhatsApp consent.")
    if consent_sms and not phone.strip():
        raise ValueError("A phone number is required for SMS consent.")
    if consent_email and not email.strip():
        raise ValueError("An email address is required for email consent.")
    for staff_id, label in ((dentist_id,"Dentist"),(assistant_id,"Assistant")):
        if not staff_id:
            continue
        existing=rows("""SELECT starts_at,duration_min FROM appointments
          WHERE status NOT IN ('Cancelled','Completed','No-show') AND (dentist_id=? OR assistant_id=?)""",(staff_id,staff_id))
        for item in existing:
            old=datetime.fromisoformat(item["starts_at"])
            old_end=old+timedelta(minutes=item["duration_min"])
            if start < old_end and old < end:
                raise ValueError(f"{label} has an overlapping appointment.")
    appointment_id=execute("""INSERT INTO appointments(patient_label,starts_at,duration_min,service,dentist_id,assistant_id,status,created_at,
      phone,email,consent_whatsapp,consent_sms,consent_email)
      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
      (patient_label.strip(),start.isoformat(timespec="minutes"),duration_min,service,dentist_id or None,
       assistant_id or None,"Booked",datetime.now().isoformat(timespec="minutes"),phone.strip(),email.strip(),
       int(consent_whatsapp),int(consent_sms),int(consent_email)))
    for channel, granted in (("WhatsApp",consent_whatsapp),("SMS",consent_sms),("Email",consent_email)):
        if granted:
            execute("INSERT INTO consent_events(appointment_id,channel,granted,source,recorded_at) VALUES(?,?,?,?,?)",
                    (appointment_id,channel,1,"clinic staff booking form",datetime.now().isoformat(timespec="seconds")))
    return appointment_id

def update_contact_preferences(appointment_id, phone, email, whatsapp, sms, email_consent):
    if whatsapp and not phone.strip():
        raise ValueError("A phone number is required for WhatsApp consent.")
    if sms and not phone.strip():
        raise ValueError("A phone number is required for SMS consent.")
    if email_consent and not email.strip():
        raise ValueError("An email address is required for email consent.")
    previous=rows("SELECT consent_whatsapp,consent_sms,consent_email FROM appointments WHERE id=?",(appointment_id,))
    if not previous:
        raise ValueError("Appointment not found.")
    old=previous[0]
    new_values={"WhatsApp":int(whatsapp),"SMS":int(sms),"Email":int(email_consent)}
    old_values={"WhatsApp":old["consent_whatsapp"],"SMS":old["consent_sms"],"Email":old["consent_email"]}
    execute("""UPDATE appointments SET phone=?,email=?,consent_whatsapp=?,consent_sms=?,consent_email=?
      WHERE id=?""",(phone.strip(),email.strip(),int(whatsapp),int(sms),int(email_consent),appointment_id))
    for channel, granted in new_values.items():
        if int(old_values[channel]) != granted:
            execute("INSERT INTO consent_events(appointment_id,channel,granted,source,recorded_at) VALUES(?,?,?,?,?)",
                    (appointment_id,channel,granted,"clinic staff preference update",datetime.now().isoformat(timespec="seconds")))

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

def queue_reminders(hours=24, channels=("WhatsApp","SMS","Email")):
    now=datetime.now()
    upcoming=rows("""SELECT * FROM appointments WHERE status NOT IN ('Cancelled','Completed','No-show')
      AND starts_at>=? AND starts_at<=? ORDER BY starts_at""",
      (now.isoformat(timespec="minutes"),(now+timedelta(hours=hours)).isoformat(timespec="minutes")))
    created=0
    for appointment in upcoming:
        when=datetime.fromisoformat(appointment["starts_at"]).strftime("%d %b at %I:%M %p")
        message=f"Appointment reminder: your dental clinic appointment is scheduled for {when}. Please contact the clinic if you need to change it."
        for channel in channels:
            if channel not in CHANNELS:
                continue
            field, consent_field=CHANNELS[channel]
            recipient=(appointment.get(field) or "").strip()
            if not appointment.get(consent_field) or not recipient:
                continue
            key=f"appointment:{appointment['id']}:{channel}:{appointment['starts_at']}"
            existing=rows("SELECT id FROM notifications WHERE idempotency_key=?",(key,))
            if existing:
                continue
            execute("""INSERT INTO notifications(appointment_id,channel,recipient_label,message,due_at,status,created_at,
              recipient,idempotency_key) VALUES(?,?,?,?,?,'Queued',?,?,?)""",
              (appointment["id"],channel,appointment["patient_label"],message,now.isoformat(timespec="minutes"),
               now.isoformat(timespec="minutes"),recipient,key))
            created+=1
    return created
