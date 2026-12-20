from src.rag import ClinicRetriever

def test_default_sop_retrieval_finds_privacy_guidance():
    retriever=ClinicRetriever()
    hits=retriever.search("patient consent opt out communication privacy")
    assert hits
    assert any("privacy" in h["source"] for h in hits)
