from __future__ import annotations
from datetime import datetime, timedelta
import os
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from src.db import init_db, rows
from src.operations import (list_staff,list_appointments,create_appointment,update_appointment_status,
    update_arrival,create_task,queue_reminders,update_contact_preferences)
from src.notifications import delivery_enabled,send_notification
from src.rag import ClinicRetriever,answer_question
from src.patient_history import create_patient, list_patients, save_visit, patient_history, build_history_summary, search_patient_history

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

tabs=st.tabs(["Appointments","Team & tasks","Arrival coordination","RAG clinic assistant","Alerts & reports","Patient history"])

with tabs[0]:
    st.subheader("Appointment schedule")
    if appointments:
        view=pd.DataFrame(appointments)
        st.dataframe(view[["id","patient_label","starts_at","duration_min","service","dentist_name","assistant_name","status","arrival_status"]],use_container_width=True,hide_index=True)
    with st.expander("Book an appointment",expanded=True):
        dentists=list_staff("Dentist"); assistants=list_staff("Assistant")
        with st.form("book_form"):
            patient=st.text_input("Patient label",placeholder="Demo Patient 04")
            phone=st.text_input("Phone number (E.164 format)",placeholder="+919876543210")
            email=st.text_input("Email address",placeholder="patient@example.com")
            st.caption("Record channel consent only when the patient has explicitly agreed through your clinic-approved process.")
            cc1,cc2,cc3=st.columns(3)
            consent_whatsapp=cc1.checkbox("WhatsApp consent")
            consent_sms=cc2.checkbox("SMS consent")
            consent_email=cc3.checkbox("Email consent")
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
                    create_appointment(patient,start.isoformat(timespec="minutes"),duration,service,d["id"],a["id"],
                      phone,email,consent_whatsapp,consent_sms,consent_email)
                    st.success("Appointment created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
    st.markdown("**Contact details and communication consent**")
    if appointments:
        contact_appt=st.selectbox("Appointment contact record",appointments,key="contact_appt",
          format_func=lambda x:f"#{x['id']} · {x['patient_label']} · {x['starts_at']}")
        with st.form("contact_preferences_form"):
            p=st.text_input("Phone number",value=contact_appt.get("phone") or "")
            e=st.text_input("Email address",value=contact_appt.get("email") or "")
            w=st.checkbox("WhatsApp consent active",value=bool(contact_appt.get("consent_whatsapp")))
            s=st.checkbox("SMS consent active",value=bool(contact_appt.get("consent_sms")))
            em=st.checkbox("Email consent active",value=bool(contact_appt.get("consent_email")))
            if st.form_submit_button("Save contact preferences"):
                try:
                    update_contact_preferences(contact_appt["id"],p,e,w,s,em)
                    st.success("Contact preferences updated."); st.rerun()
                except Exception as exc:
                    st.error(str(exc))
        consent_history=rows("SELECT channel,granted,source,recorded_at FROM consent_events WHERE appointment_id=? ORDER BY id DESC",(contact_appt["id"],))
        if consent_history:
            st.caption("Communication consent history")
            st.dataframe(pd.DataFrame(consent_history),use_container_width=True,hide_index=True)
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
    selected_channels=st.multiselect("Channels to queue",["WhatsApp","SMS","Email"],default=["WhatsApp","SMS","Email"])
    st.caption("Only appointments with an available destination and active consent for the selected channel are queued.")
    if st.button("Generate consent-eligible reminders",type="primary"):
        count=queue_reminders(hours,selected_channels)
        st.success(f"Created {count} notification(s). Duplicate reminders are prevented.")
        st.rerun()
    if delivery_enabled():
        st.warning("Live provider delivery is enabled. Confirm provider credentials, consent records and recipient numbers before sending.")
    else:
        st.info("Safe mode: live delivery is disabled. Notifications can be queued and inspected, but no messages are sent.")
    current=rows("SELECT * FROM notifications ORDER BY id DESC")
    if current:
        st.dataframe(pd.DataFrame(current),use_container_width=True,hide_index=True)
        st.download_button("Export notification log",pd.DataFrame(current).to_csv(index=False),"dentalflow_notifications.csv","text/csv")
        queued=[n for n in current if n["status"] in {"Queued","Failed"}]
        if queued and delivery_enabled():
            send_id=st.selectbox("Notification to send",queued,format_func=lambda n:f"#{n['id']} · {n['channel']} · {n['recipient_label']} · {n['status']}")
            if st.button("Send selected notification"):
                try:
                    result=send_notification(send_id["id"])
                    st.success(f"Provider accepted message: {result['status']}")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Delivery failed: {exc}")
    report=pd.DataFrame(appointments)
    if not report.empty:
        st.download_button("Export appointment report",report.to_csv(index=False),"dentalflow_appointments.csv","text/csv")


with tabs[5]:
    st.subheader("Patient records & visit history")
    st.caption("Text-based longitudinal records for one clinic. Use synthetic data in this demo; production use requires authentication, access controls, encryption and privacy review.")
    left,right=st.columns(2)
    with left:
        with st.expander("Register a patient",expanded=False):
            with st.form("patient_register_form"):
                pname=st.text_input("Full name")
                pphone=st.text_input("Phone number")
                pemail=st.text_input("Email")
                pdob=st.text_input("Date of birth (YYYY-MM-DD, optional)")
                pnotes=st.text_area("Administrative notes (avoid unnecessary sensitive details)")
                if st.form_submit_button("Save patient"):
                    try:
                        create_patient(pname,pphone,pemail,pdob,pnotes)
                        st.success("Patient profile saved."); st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
    patients=list_patients()
    with right:
        st.metric("Registered patients",len(patients))
        st.metric("Recorded visits",len(rows("SELECT id FROM patient_visits")))
    st.markdown("#### Add a visit record")
    if patients:
        selected=st.selectbox("Patient",patients,format_func=lambda p:f"{p['name']} · #{p['id']}",key="history_patient")
        with st.form("patient_visit_form"):
            vdate=st.date_input("Visit date",value=datetime.now().date())
            complaint=st.text_area("Patient-reported complaint / reason for visit")
            observations=st.text_area("Dentist observations")
            treatment=st.text_area("Treatment performed / procedure")
            medications=st.text_area("Medication or prescription notes")
            followup=st.text_area("Follow-up plan / pending item")
            dentist_notes=st.text_area("Additional clinical notes")
            if st.form_submit_button("Save visit record",type="primary"):
                try:
                    save_visit(selected["id"],vdate.isoformat(),complaint,observations,treatment,medications,followup,dentist_notes)
                    st.success("Visit record saved to patient history."); st.rerun()
                except Exception as exc:
                    st.error(str(exc))
        st.markdown("#### Patient timeline")
        summary=build_history_summary(selected["id"])
        st.write(f"**{summary['patient']['name']}** · {summary['patient'].get('phone') or 'No phone recorded'}")
        a,b,c1=st.columns(3)
        a.metric("Visits",summary["visit_count"])
        b.metric("Latest visit",summary["latest_visit"] or "No visits")
        c1.metric("Treatments recorded",len(summary["treatments"]))
        if summary["follow_ups"]:
            st.warning(f"{len(summary['follow_ups'])} visit record(s) contain follow-up notes. Review the original entries.")
        if summary["visits"]:
            for visit in summary["visits"]:
                with st.expander(f"{visit['visit_date']} · {visit['treatment'] or visit['complaint'] or 'Visit record'}",expanded=False):
                    for label,key in [("Complaint","complaint"),("Observations","observations"),("Treatment","treatment"),("Medication notes","medications"),("Follow-up","follow_up"),("Dentist notes","dentist_notes")]:
                        if visit[key]:
                            st.markdown(f"**{label}**")
                            st.write(visit[key])
        else:
            st.info("No visit history has been recorded for this patient.")
    else:
        st.info("Register a patient to start creating visit records.")
    st.divider()
    st.markdown("#### Search patient records")
    search_term=st.text_input("Search name, phone, complaint, observation, treatment, medication or follow-up",key="patient_history_search")
    if search_term.strip():
        matches=search_patient_history(search_term)
        if matches:
            st.dataframe(pd.DataFrame(matches),use_container_width=True,hide_index=True)
            st.caption("Search results show matching text from saved records. Open the patient timeline above to review the full visit context.")
        else:
            st.info("No matching patient or visit records found.")
