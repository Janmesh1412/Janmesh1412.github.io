from __future__ import annotations
from datetime import datetime, timedelta
import os
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from src.db import init_db, rows
from src.operations import (list_staff,list_appointments,create_appointment,update_appointment_status,
    update_arrival,create_task,queue_reminders)
from src.rag import ClinicRetriever,answer_question

load_dotenv()
init_db()
st.set_page_config(page_title="DentalFlow AI",page_icon="🦷",layout="wide")
st.title("🦷 DentalFlow AI")
st.caption("Clinic operations, patient communication and team coordination — demo environment")
st.warning("Synthetic demo only. Do not enter real patient data. AI is limited to clinic operations and SOP retrieval, not diagnosis or treatment advice.")

if "retriever" not in st.session_state:
    st.session_state.retriever=ClinicRetriever()

appointments=list_appointments()
today=datetime.now().date()
today_rows=[a for a in appointments if datetime.fromisoformat(a["starts_at"]).date()==today]
active=[a for a in appointments if a["status"] not in {"Cancelled","Completed","No-show"}]
tasks=rows("""SELECT t.*,s.name AS owner_name FROM tasks t LEFT JOIN staff s ON t.owner_id=s.id ORDER BY t.due_at""")
notifs=rows("SELECT * FROM notifications ORDER BY id DESC LIMIT 20")

m1,m2,m3,m4=st.columns(4)
m1.metric("Today's appointments",len(today_rows))
m2.metric("Upcoming / active",len(active))
m3.metric("Open tasks",sum(t["status"]=="Open" for t in tasks))
m4.metric("Queued reminders",sum(n["status"]=="Queued" for n in notifs))

tabs=st.tabs(["Appointments","Team & tasks","Arrival coordination","RAG clinic assistant","Alerts & reports"])

with tabs[0]:
    st.subheader("Appointment schedule")
    if appointments:
        view=pd.DataFrame(appointments)
        st.dataframe(view[["id","patient_label","starts_at","duration_min","service","dentist_name","assistant_name","status","arrival_status"]],use_container_width=True,hide_index=True)
    with st.expander("Book an appointment",expanded=True):
        dentists=list_staff("Dentist"); assistants=list_staff("Assistant")
        with st.form("book_form"):
            patient=st.text_input("Demo patient label",placeholder="Demo Patient 04")
            col1,col2=st.columns(2)
            start_date=col1.date_input("Appointment date",value=(datetime.now()+timedelta(days=1)).date())
            start_time=col1.time_input("Appointment time",value=(datetime.now()+timedelta(days=1)).replace(minute=0,second=0,microsecond=0).time())
            start=datetime.combine(start_date,start_time)
            duration=col2.selectbox("Duration (minutes)",[20,30,45,60,90,120],index=2)
            service=st.selectbox("Appointment type",["Consultation","Cleaning","Follow-up","Orthodontic review","Restoration","Other"])
            d=st.selectbox("Dentist",dentists,format_func=lambda x:x["name"])
            a=st.selectbox("Assistant",assistants,format_func=lambda x:x["name"])
            submitted=st.form_submit_button("Create booking",type="primary")
            if submitted:
                try:
                    create_appointment(patient,start.isoformat(timespec="minutes"),duration,service,d["id"],a["id"])
                    st.success("Appointment created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
    st.markdown("**Update appointment status**")
    if appointments:
        selected=st.selectbox("Appointment",appointments,format_func=lambda x:f"#{x['id']} · {x['patient_label']} · {x['starts_at']}")
        status=st.selectbox("New status",["Booked","Confirmed","Arrived","In treatment","Completed","Cancelled","No-show"])
        if st.button("Save status"):
            update_appointment_status(selected["id"],status); st.success("Status updated."); st.rerun()

with tabs[1]:
    st.subheader("Team assignment and task board")
    staff=list_staff()
    st.dataframe(pd.DataFrame(staff),use_container_width=True,hide_index=True)
    with st.form("task_form"):
        title=st.text_input("Task",placeholder="Prepare room for next appointment")
        owner=st.selectbox("Assign to",staff,format_func=lambda x:f"{x['name']} · {x['role']}")
        due_date=st.date_input("Task due date",value=(datetime.now()+timedelta(hours=1)).date())
        due_time=st.time_input("Task due time",value=(datetime.now()+timedelta(hours=1)).replace(second=0,microsecond=0).time())
        due=datetime.combine(due_date,due_time)
        priority=st.selectbox("Priority",["Low","Normal","High"])
        if st.form_submit_button("Assign task"):
            if title.strip():
                create_task(title,owner["id"],due.isoformat(timespec="minutes"),priority)
                st.success("Task assigned."); st.rerun()
    if tasks:
        st.dataframe(pd.DataFrame(tasks),use_container_width=True,hide_index=True)
        task_ids=[t["id"] for t in tasks if t["status"]=="Open"]
        if task_ids:
            tid=st.selectbox("Mark task complete",task_ids)
            if st.button("Complete task"):
                from src.db import execute
                execute("UPDATE tasks SET status='Completed' WHERE id=?",(tid,))
                st.rerun()

with tabs[2]:
    st.subheader("Patient arrival and traffic coordination")
    st.caption("Arrival details are entered voluntarily by the patient or receptionist. No live location tracking is performed.")
    if appointments:
        chosen=st.selectbox("Appointment to update",appointments,key="arrival_appt",format_func=lambda x:f"#{x['id']} · {x['patient_label']} · {x['starts_at']}")
        eta=st.text_input("ETA (optional)",value=chosen.get("arrival_eta") or "",placeholder="e.g. 10:25 AM")
        arrival=st.selectbox("Arrival state",["Not shared","On the way","Delayed","Arrived","Unable to attend"],index=["Not shared","On the way","Delayed","Arrived","Unable to attend"].index(chosen["arrival_status"]))
        if st.button("Update arrival"):
            update_arrival(chosen["id"],eta,arrival); st.success("Arrival board updated."); st.rerun()
    st.markdown("**Today's arrival board**")
    arrivals=[a for a in appointments if datetime.fromisoformat(a["starts_at"]).date()==today]
    if arrivals:
        st.dataframe(pd.DataFrame(arrivals)[["patient_label","starts_at","service","dentist_name","arrival_eta","arrival_status","status"]],use_container_width=True,hide_index=True)
    else:
        st.info("No appointments scheduled today in the demo.")

with tabs[3]:
    st.subheader("RAG assistant for clinic SOPs")
    st.write("Ask about appointment workflows, front desk procedures, chairside preparation, privacy or arrival coordination.")
    uploads=st.file_uploader("Add clinic operations SOP (PDF / TXT / MD)",type=["pdf","txt","md"],accept_multiple_files=True)
    if st.button("Index SOP documents"):
        errors=[]
        for file in uploads or []:
            try: st.session_state.retriever.add_file(file.name,file.getvalue())
            except Exception as exc: errors.append(f"{file.name}: {exc}")
        if uploads: st.success("SOP files indexed for this session.")
        for error in errors: st.error(error)
    question=st.text_input("Ask an operations question",placeholder="What should reception do when a patient reports a delay?")
    if st.button("Ask DentalFlow",type="primary",disabled=not question.strip()):
        hits=st.session_state.retriever.search(question)
        st.markdown(answer_question(question,hits,os.getenv("OPENAI_API_KEY",""),os.getenv("OPENAI_MODEL","gpt-4.1-mini")))
        with st.expander("Retrieved evidence"):
            for hit in hits: st.markdown(f"**{hit['source']}** · {hit['score']:.3f}\n\n{hit['text']}")
    st.caption(f"Knowledge chunks loaded: {len(st.session_state.retriever.chunks)}")

with tabs[4]:
    st.subheader("Reminder queue and operational reports")
    horizon=st.selectbox("Reminder horizon",["Next 24 hours","Next 48 hours","Next 7 days"])
    hours={"Next 24 hours":24,"Next 48 hours":48,"Next 7 days":168}[horizon]
    if st.button("Generate due reminders",type="primary"):
        count=queue_reminders(hours)
        st.success(f"Created {count} demo reminder(s) in the outbox.")
        st.rerun()
    st.info("Demo mode: reminders are queued locally only. No SMS, WhatsApp, email or phone calls are sent.")
    current=rows("SELECT * FROM notifications ORDER BY id DESC")
    if current:
        st.dataframe(pd.DataFrame(current),use_container_width=True,hide_index=True)
        st.download_button("Export reminder log",pd.DataFrame(current).to_csv(index=False),"dentalflow_reminders.csv","text/csv")
    report=pd.DataFrame(appointments)
    if not report.empty:
        st.download_button("Export appointment report",report.to_csv(index=False),"dentalflow_appointments.csv","text/csv")
