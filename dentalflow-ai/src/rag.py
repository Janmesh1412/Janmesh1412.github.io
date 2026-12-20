from __future__ import annotations
from dataclasses import dataclass
import re

DEFAULT_DOCS = {
"appointment_sop.md": """# Appointment operations
Confirm the patient's preferred contact channel and permission before sending reminders. Record booking changes accurately. If a patient needs to reschedule, offer available slots and confirm the new time. Never expose another patient's information.""",
"front_desk_sop.md": """# Front desk workflow
Verify identity using the clinic-approved process. Keep the waiting area informed about delays without disclosing clinical details. Record arrival status only when shared by the patient or confirmed by staff. Escalate urgent concerns to a qualified clinician using the clinic's approved protocol.""",
"chairside_sop.md": """# Chairside preparation
Prepare the room and instruments according to the clinic's infection prevention and sterilisation procedures. Check the appointment task list and assigned team. The treating clinician is responsible for clinical decisions and treatment planning.""",
"privacy_sop.md": """# Privacy and communication
Use only approved channels and minimum necessary information. Respect consent, opt-outs and communication preferences. Do not send diagnoses, treatment details or sensitive information in unsecured messages. Report misdirected messages or suspected data exposure to the clinic privacy lead.""",
"traffic_sop.md": """# Arrival and traffic coordination
Patients may optionally share an estimated arrival time. Reception can mark a patient as on the way, delayed or arrived. Use the ETA to coordinate the waiting list and notify the team of scheduling impact. Never assume a patient is late based on a third-party location signal alone.""",
}

@dataclass
class Chunk:
    source: str
    text: str

class ClinicRetriever:
    def __init__(self):
        self.chunks=[]
        for source,text in DEFAULT_DOCS.items():
            self.add_text(text,source)
        self.vectorizer=None
        self.matrix=None
        self._fit()

    def add_text(self,text,source):
        clean=re.sub(r"\s+"," ",text).strip()
        for start in range(0,len(clean),750):
            part=clean[start:start+850]
            if part:
                self.chunks.append(Chunk(source,part))

    def _fit(self):
        if not self.chunks:
            return
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.vectorizer=TfidfVectorizer(stop_words="english",ngram_range=(1,2))
        self.matrix=self.vectorizer.fit_transform([c.text for c in self.chunks])

    def add_file(self,name,raw):
        suffix=name.lower().rsplit(".",1)[-1]
        if suffix in {"txt","md"}:
            text=raw.decode("utf-8",errors="ignore")
        elif suffix=="pdf":
            from io import BytesIO
            from pypdf import PdfReader
            text="\n".join(p.extract_text() or "" for p in PdfReader(BytesIO(raw)).pages)
        else:
            raise ValueError("Upload PDF, TXT or Markdown only.")
        if not text.strip():
            raise ValueError("No readable text found.")
        self.add_text(text,name)
        self._fit()

    def search(self,query,top_k=4):
        if not self.chunks:
            return []
        from sklearn.metrics.pairwise import cosine_similarity
        scores=cosine_similarity(self.vectorizer.transform([query]),self.matrix).ravel()
        idx=scores.argsort()[::-1][:top_k]
        return [{"source":self.chunks[i].source,"text":self.chunks[i].text,"score":float(scores[i])}
                for i in idx if scores[i]>0]

def answer_question(question,hits,api_key="",model="gpt-4.1-mini"):
    if not hits:
        return "I could not find relevant clinic guidance. Please consult the clinic SOP or administrator."
    context="\n\n".join(f"[{h['source']}] {h['text']}" for h in hits)
    if api_key:
        try:
            from openai import OpenAI
            client=OpenAI(api_key=api_key)
            response=client.chat.completions.create(model=model,temperature=0.1,messages=[
              {"role":"system","content":"You are a dental clinic operations assistant. Answer only from supplied SOP context. Do not diagnose, recommend treatment, interpret symptoms, or invent clinical guidance. For clinical questions, direct the user to a qualified dentist. Cite source filenames."},
              {"role":"user","content":f"Question: {question}\n\nSOP evidence:\n{context}"}
            ])
            return response.choices[0].message.content or context
        except Exception as exc:
            return f"LLM unavailable ({type(exc).__name__}). Retrieved SOP evidence:\n\n{context}"
    return "Retrieval-only mode. Relevant SOP evidence:\n\n"+context
