from dataclasses import dataclass
from io import BytesIO
import re

@dataclass
class Chunk:
    source: str
    text: str

class LocalRetriever:
    def __init__(self):
        self.chunks = []
        self.vectorizer = None
        self.matrix = None

    @staticmethod
    def _split(text: str, size: int = 900, overlap: int = 120):
        text = re.sub(r"\s+", " ", text).strip()
        chunks, start = [], 0
        while start < len(text):
            end = min(start + size, len(text))
            chunks.append(text[start:end])
            if end == len(text):
                break
            start = max(end - overlap, start + 1)
        return chunks

    def add_text(self, text: str, source: str):
        self.chunks.extend(Chunk(source, part) for part in self._split(text))

    def add_file(self, filename: str, raw: bytes):
        suffix = filename.lower().rsplit(".", 1)[-1]
        if suffix == "pdf":
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(raw))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        elif suffix in {"txt", "md"}:
            text = raw.decode("utf-8", errors="ignore")
        else:
            raise ValueError("Supported file types: PDF, TXT and MD.")
        if not text.strip():
            raise ValueError("No readable text found in this file.")
        self.add_text(text, filename)
        self._fit()

    def _fit(self):
        if not self.chunks:
            return
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform([c.text for c in self.chunks])

    def search(self, query: str, top_k: int = 4):
        if not self.chunks:
            return []
        if self.vectorizer is None:
            self._fit()
        from sklearn.metrics.pairwise import cosine_similarity
        scores = cosine_similarity(self.vectorizer.transform([query]), self.matrix).ravel()
        indices = scores.argsort()[::-1][:top_k]
        return [{"source": self.chunks[i].source, "text": self.chunks[i].text, "score": float(scores[i])}
                for i in indices if scores[i] > 0]

def answer_question(query: str, hits: list, api_key: str = "", model: str = "gpt-4.1-mini") -> str:
    if not hits:
        return "No relevant evidence found. Add a maintenance manual or procedure and try again."
    context = "\n\n".join(f"[Source: {h['source']}]\n{h['text']}" for h in hits)
    if api_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model=model, temperature=0.2,
                messages=[
                    {"role": "system", "content": "You are an industrial maintenance knowledge assistant. Answer only from supplied context. If evidence is insufficient, say so. Do not invent operating limits or advise bypassing safety procedures. Cite source filenames."},
                    {"role": "user", "content": f"Question: {query}\n\nContext:\n{context}"},
                ],
            )
            return response.choices[0].message.content or "No answer returned."
        except Exception as exc:
            return f"LLM call failed ({type(exc).__name__}); showing retrieved evidence instead.\n\n{context}"
    return "LLM is not configured. Relevant retrieved evidence:\n\n" + context
