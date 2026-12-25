import json

from eval import make_papers
from rag import llm, pdf, retrieve


def test_pages_and_search():
    make_papers.main()
    pages, _ = pdf.process((make_papers.OUT / "solar.pdf").read_bytes())
    assert [p["page"] for p in pages] == [1, 2, 3]
    assert all(isinstance(p["chunks"], list) for p in pages)
    index = retrieve.TextIndex(pages)
    assert index.search("LSTM MAE", 1)[0]["page"] == 2
    assert index.search("LSTM MAE", 0)[0]["page"] == 2


def test_citation_validation():
    pages = [{"page": 2, "text": "Table 10: results"}]
    cite = lambda n, label: json.dumps({"abstain": False, "answer": "x",
                                        "citations": [{"page": n, "label": label}]})
    assert llm.validate(cite(9, None), pages)["abstain"]
    assert llm.validate(cite(2, "Table 1"), pages)["citations"][0]["label"] is None
    assert llm.validate(cite(2, "Table 10"), pages)["citations"][0]["label"] == "Table 10"
