import hashlib
import os
import streamlit as st
from dotenv import load_dotenv

from rag import llm, pdf, retrieve

load_dotenv()
st.set_page_config(page_title="Intelligent Multimodal RAG Assistant", layout="wide")
st.title("Intelligent Multimodal RAG Assistant")
state = st.session_state

if llm.missing_config():
    st.warning("Setup needed: add " + ", ".join(llm.missing_config()) +
               " to .env and restart. You can still upload and preview, but not ask questions.")


def go_to(page):
    state.page = page

mode = st.radio("Answer mode", ["PDF Only", "General AI"], horizontal=True)
upload = st.file_uploader("Upload one research paper (PDF)", type="pdf")
if not upload:
    state.pop("doc_id", None)
    st.info("Upload a PDF to begin.")
    st.stop()
data = upload.getvalue()
doc_id = hashlib.sha256(data).hexdigest()
if state.get("doc_id") != doc_id:
    bar = st.progress(0.0, "Reading pages…")
    try:
        pages, warnings = pdf.process(data, lambda i, n: bar.progress(i / n, f"Processed page {i} of {n}"))
        with st.spinner("Indexing (the first ColPali run downloads the model)…"):
            index, note = retrieve.build_index(pages)
    except Exception as e:
        st.error(str(e))
        st.stop()
    bar.empty()
    state.update(doc_id=doc_id, pages=pages, index=index, history=[], page=1,
                 warnings=warnings + ([note] if note else []))

pages = state.pages
for w in state.warnings:
    st.warning(w)

left, right = st.columns(2)
with left:
    st.number_input("PDF page", 1, len(pages), key="page")
    current = pages[state.page - 1]
    st.image(current["image"])
    st.caption(f"Page {state.page} of {len(pages)}" + (" · text from OCR" if current["ocr"] else ""))

with right:
    st.caption(f"Retrieval: {state.index.name}")
    box = st.container(height=600)
    question = st.chat_input("Ask about a chart or table", disabled=bool(llm.missing_config()))
    st.caption(f"Current mode: {mode}")
    if question:
        try:
            with st.spinner("Retrieving evidence and answering…"):
                try:
                    k = max(1, int(os.getenv("TOP_K") or 3))
                except (TypeError, ValueError):
                    k = 3
                if mode == "PDF Only":
                    result = llm.ask(question, state.index.search(question, k))
                    result["source"] = "PDF Only"
                else:
                    result = llm.ask_general(question)
                    result["source"] = "General AI"
            state.history.append((question, result))
        except Exception as e:
            st.error(f"Could not answer: {e}")
    with box:
        for i, (q, r) in enumerate(state.history):
            st.chat_message("user").write(q)
            with st.chat_message("assistant"):
                st.caption(f"Source: {r.get('source', 'PDF Only')}")
                st.write(r["answer"])
                for j, c in enumerate(r["citations"]):
                    kind = {"exact": " · exact value", "estimate": " · estimated from chart"}.get(c["value_type"], "")
                    label = f", {c['label']}" if c["label"] else ""
                    st.button(f"PDF page {c['page']}{label}{kind}", key=f"c{i}_{j}",
                              on_click=go_to, args=(c["page"],))
