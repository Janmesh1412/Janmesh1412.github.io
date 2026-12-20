"""Provider adapters for consent-gated appointment notifications.

Real delivery is disabled unless DENTALFLOW_SEND_ENABLED=true. Credentials are
read from environment variables only. No provider SDK is required.
"""
from __future__ import annotations
import os
import smtplib
from email.message import EmailMessage
import requests
from .db import rows, execute, claim_notification

CHANNEL_FIELDS = {
    "WhatsApp": ("phone", "consent_whatsapp"),
    "SMS": ("phone", "consent_sms"),
    "Email": ("email", "consent_email"),
}

def delivery_enabled() -> bool:
    return os.getenv("DENTALFLOW_SEND_ENABLED", "false").strip().lower() == "true"

def _send_whatsapp(to: str, message: str) -> str:
    token=os.environ["WHATSAPP_ACCESS_TOKEN"]
    number_id=os.environ["WHATSAPP_PHONE_NUMBER_ID"]
    version=os.getenv("WHATSAPP_API_VERSION","v22.0")
    url=f"https://graph.facebook.com/{version}/{number_id}/messages"
    response=requests.post(url,headers={"Authorization":f"Bearer {token}"},
        json={"messaging_product":"whatsapp","to":to,"type":"text","text":{"body":message}},
        timeout=20)
    response.raise_for_status()
    data=response.json()
    return str((data.get("messages") or [{}])[0].get("id",""))

def _send_sms(to: str, message: str) -> str:
    sid=os.environ["TWILIO_ACCOUNT_SID"]
    token=os.environ["TWILIO_AUTH_TOKEN"]
    sender=os.environ["TWILIO_FROM_NUMBER"]
    url=f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    response=requests.post(url,auth=(sid,token),data={"To":to,"From":sender,"Body":message},timeout=20)
    response.raise_for_status()
    return str(response.json().get("sid",""))

def _send_email(to: str, subject: str, message: str) -> str:
    host=os.environ["SMTP_HOST"]
    port=int(os.getenv("SMTP_PORT","587"))
    user=os.environ["SMTP_USERNAME"]
    password=os.environ["SMTP_PASSWORD"]
    sender=os.getenv("SMTP_FROM",user)
    mail=EmailMessage()
    mail["From"]=sender
    mail["To"]=to
    mail["Subject"]=subject
    mail.set_content(message)
    with smtplib.SMTP(host,port,timeout=20) as smtp:
        smtp.starttls()
        smtp.login(user,password)
        smtp.send_message(mail)
    return "smtp-accepted"

def send_notification(notification_id: int) -> dict:
    """Send one queued notification after checking channel consent again."""
    if not delivery_enabled():
        raise RuntimeError("Live sending is disabled. Set DENTALFLOW_SEND_ENABLED=true only after provider setup and consent review.")
    item=rows("""SELECT n.*,a.phone,a.email,a.consent_whatsapp,a.consent_sms,a.consent_email,a.status AS appointment_status
      FROM notifications n JOIN appointments a ON a.id=n.appointment_id WHERE n.id=?""",(notification_id,))
    if not item:
        raise ValueError("Notification not found.")
    n=item[0]
    if n["status"] not in {"Queued","Failed"}:
        raise ValueError("Only queued or failed notifications can be sent.")
    if n["appointment_status"] in {"Cancelled","Completed","No-show"}:
        raise ValueError("Appointment is no longer eligible for a reminder.")
    field,consent_field=CHANNEL_FIELDS[n["channel"]]
    recipient=n[field]
    if not n[consent_field] or not recipient:
        raise PermissionError("Missing destination or active channel consent.")
    if not claim_notification(notification_id):
        raise RuntimeError("Notification is already being sent or is no longer queued.")
    try:
        if n["channel"]=="WhatsApp":
            provider_ref=_send_whatsapp(recipient,n["message"])
        elif n["channel"]=="SMS":
            provider_ref=_send_sms(recipient,n["message"])
        elif n["channel"]=="Email":
            provider_ref=_send_email(recipient,"Dental appointment reminder",n["message"])
        else:
            raise ValueError("Unsupported channel.")
        execute("UPDATE notifications SET status='Sent',sent_at=CURRENT_TIMESTAMP,provider_ref=?,delivery_error=NULL WHERE id=?",
                (provider_ref,notification_id))
        return {"status":"Sent","provider_ref":provider_ref}
    except Exception as exc:
        execute("UPDATE notifications SET status='Failed',delivery_error=? WHERE id=?",(str(exc)[:500],notification_id))
        raise
