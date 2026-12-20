from __future__ import annotations
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DB_PATH = DATA / "dentalflow_demo.db"

def connect():
    DATA.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS patients(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL DEFAULT '',
          email TEXT NOT NULL DEFAULT '', date_of_birth TEXT NOT NULL DEFAULT '',
          notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS ix_patients_name ON patients(name);
        CREATE INDEX IF NOT EXISTS ix_patients_phone ON patients(phone);
        CREATE TABLE IF NOT EXISTS patient_visits(
          id INTEGER PRIMARY KEY, patient_id INTEGER NOT NULL, visit_date TEXT NOT NULL,
          complaint TEXT NOT NULL DEFAULT '', observations TEXT NOT NULL DEFAULT '',
          treatment TEXT NOT NULL DEFAULT '', medications TEXT NOT NULL DEFAULT '',
          follow_up TEXT NOT NULL DEFAULT '', dentist_notes TEXT NOT NULL DEFAULT '',
          created_at TEXT NOT NULL,
          FOREIGN KEY(patient_id) REFERENCES patients(id) ON DELETE CASCADE);
        CREATE INDEX IF NOT EXISTS ix_patient_visits_patient_date ON patient_visits(patient_id,visit_date);
        CREATE TABLE IF NOT EXISTS staff(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL,
          specialty TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS appointments(
          id INTEGER PRIMARY KEY, patient_label TEXT NOT NULL, starts_at TEXT NOT NULL,
          duration_min INTEGER NOT NULL, service TEXT NOT NULL, dentist_id INTEGER,
          assistant_id INTEGER, status TEXT NOT NULL DEFAULT 'Booked',
          arrival_eta TEXT, arrival_status TEXT NOT NULL DEFAULT 'Not shared',
          phone TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '',
          consent_whatsapp INTEGER NOT NULL DEFAULT 0,
          consent_sms INTEGER NOT NULL DEFAULT 0,
          consent_email INTEGER NOT NULL DEFAULT 0,
          notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
          FOREIGN KEY(dentist_id) REFERENCES staff(id),
          FOREIGN KEY(assistant_id) REFERENCES staff(id));
        CREATE TABLE IF NOT EXISTS tasks(
          id INTEGER PRIMARY KEY, appointment_id INTEGER, title TEXT NOT NULL,
          owner_id INTEGER, due_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Open',
          priority TEXT NOT NULL DEFAULT 'Normal',
          FOREIGN KEY(appointment_id) REFERENCES appointments(id),
          FOREIGN KEY(owner_id) REFERENCES staff(id));
        CREATE TABLE IF NOT EXISTS notifications(
          id INTEGER PRIMARY KEY, appointment_id INTEGER, channel TEXT NOT NULL,
          recipient_label TEXT NOT NULL, message TEXT NOT NULL,
          due_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Queued',
          created_at TEXT NOT NULL, recipient TEXT NOT NULL DEFAULT '',
          idempotency_key TEXT, sent_at TEXT, provider_ref TEXT,
          delivery_error TEXT,
          FOREIGN KEY(appointment_id) REFERENCES appointments(id));
        CREATE TABLE IF NOT EXISTS consent_events(
          id INTEGER PRIMARY KEY, appointment_id INTEGER NOT NULL,
          channel TEXT NOT NULL, granted INTEGER NOT NULL,
          source TEXT NOT NULL, recorded_at TEXT NOT NULL,
          FOREIGN KEY(appointment_id) REFERENCES appointments(id));
        """)
        # Forward-only, idempotent migration for databases created by earlier MVPs.
        def ensure_column(table, name, declaration):
            existing={row[1] for row in c.execute("PRAGMA table_info(" + table + ")").fetchall()}
            if name not in existing:
                c.execute("ALTER TABLE " + table + " ADD COLUMN " + name + " " + declaration)
        for name, declaration in [
            ("phone", "TEXT NOT NULL DEFAULT ''"), ("email", "TEXT NOT NULL DEFAULT ''"),
            ("consent_whatsapp", "INTEGER NOT NULL DEFAULT 0"),
            ("consent_sms", "INTEGER NOT NULL DEFAULT 0"),
            ("consent_email", "INTEGER NOT NULL DEFAULT 0"),
        ]:
            ensure_column("appointments", name, declaration)
        for name, declaration in [
            ("recipient", "TEXT NOT NULL DEFAULT ''"), ("idempotency_key", "TEXT"),
            ("sent_at", "TEXT"), ("provider_ref", "TEXT"), ("delivery_error", "TEXT"),
        ]:
            ensure_column("notifications", name, declaration)
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_notifications_idempotency ON notifications(idempotency_key) WHERE idempotency_key IS NOT NULL")
        count = c.execute("SELECT COUNT(*) FROM staff").fetchone()[0]
        if count == 0:
            c.executemany("INSERT INTO staff(name,role,specialty) VALUES(?,?,?)", [
                ("Dr. Asha Mehta","Dentist","General dentistry"),
                ("Dr. Rohan Shah","Dentist","Orthodontics"),
                ("Mira Patel","Assistant","Chairside assistance"),
                ("Dev Joshi","Receptionist","Front desk"),
            ])
            now = datetime.now().replace(second=0,microsecond=0)
            staff = c.execute("SELECT id,name FROM staff").fetchall()
            dentist1, dentist2, assistant = staff[0]["id"], staff[1]["id"], staff[2]["id"]
            examples = [
              ("Demo Patient 01",(now+timedelta(hours=1)).isoformat(timespec="minutes"),45,"Cleaning",dentist1,assistant,"Booked"),
              ("Demo Patient 02",(now+timedelta(hours=2)).isoformat(timespec="minutes"),60,"Consultation",dentist2,assistant,"Confirmed"),
              ("Demo Patient 03",(now+timedelta(days=1)).replace(hour=10,minute=0).isoformat(timespec="minutes"),30,"Follow-up",dentist1,assistant,"Booked"),
            ]
            for p in examples:
                c.execute("""INSERT INTO appointments(patient_label,starts_at,duration_min,service,dentist_id,assistant_id,status,created_at)
                  VALUES(?,?,?,?,?,?,?,?)""", (*p, now.isoformat(timespec="minutes")))
            c.execute("""INSERT INTO tasks(title,owner_id,due_at,status,priority)
              VALUES(?,?,?,?,?)""", ("Prepare sterilisation station",assistant,(now+timedelta(minutes=40)).isoformat(timespec="minutes"),"Open","High"))

def rows(query, params=()):
    with connect() as c:
        return [dict(r) for r in c.execute(query,params).fetchall()]

def execute(query, params=()):
    with connect() as c:
        cur=c.execute(query,params)
        return cur.lastrowid

def claim_notification(notification_id):
    """Atomically claim a queued notification so two UI sessions cannot send it."""
    with connect() as c:
        cur=c.execute("UPDATE notifications SET status='Sending' WHERE id=? AND status IN ('Queued','Failed')",(notification_id,))
        return cur.rowcount == 1
