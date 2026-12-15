from src.rag import LocalRetriever

def test_retriever_returns_relevant_document():
    retriever = LocalRetriever()
    retriever.add_text("Pump vibration increased after bearing wear was detected.", "pump_manual.txt")
    retriever.add_text("Cooling water chemistry is checked weekly.", "water_procedure.txt")
    hits = retriever.search("pump bearing vibration", top_k=2)
    assert hits
    assert hits[0]["source"] == "pump_manual.txt"
