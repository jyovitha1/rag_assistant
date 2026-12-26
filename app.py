import hashlib
import os
import streamlit as st
from dotenv import load_dotenv

from rag import llm, pdf, retrieve

load_dotenv()

# Streamlit deployments cannot access a local .env file unless it is committed
# (which should not be done). Map Streamlit secrets into the environment used
# by the existing application modules.
try:
    secret_keys = ("VLM_API_KEY", "VLM_MODEL", "VLM_BASE_URL", "USE_COLPALI",
                   "COLPALI_MODEL", "COLPALI_DEVICE", "HF_TOKEN", "TOP_K",
                   "MAX_PAGES", "OCR_LANG", "TESSDATA_PREFIX")
    for key in secret_keys:
        if os.getenv(key):
            continue
        if key in st.secrets:
            os.environ[key] = str(st.secrets[key])
            continue
        for section_name in ("general", "secrets"):
            section = st.secrets.get(section_name, {})
            if key in section:
                os.environ[key] = str(section[key])
                break
except Exception:
    # Local runs may not have Streamlit secrets configured.
    pass

st.set_page_config(page_title="Intelligent Multimodal RAG Assistant", layout="wide")
st.title("Intelligent Multimodal RAG Assistant")
state = st.session_state


@st.cache_data(max_entries=3)
def process_pdf(data, max_pages, ocr_lang):
    return pdf.process(data, max_pages=max_pages, ocr_lang=ocr_lang)


@st.cache_resource(max_entries=3)
def build_text_index(pages):
    return retrieve.TextIndex(pages)

if llm.missing_config():
    st.warning("Setup needed: configure " + ", ".join(llm.missing_config()) +
               " in Streamlit Secrets (or local .env), then reboot/redeploy the app. "
               "You can still upload and preview, but not ask questions.")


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
    try:
        try:
            max_pages = int(os.getenv("MAX_PAGES") or 100)
        except (TypeError, ValueError):
            max_pages = 100
        with st.spinner("Processing PDF and building retrieval index…"):
            pages, warnings = process_pdf(data, max_pages, os.getenv("OCR_LANG") or "eng")
            if (os.getenv("USE_COLPALI") or "true").lower() == "true":
                index, note = retrieve.build_index(pages)
            else:
                index, note = build_text_index(pages), "ColPali is disabled; using text search."
    except Exception as e:
        st.error(str(e))
        st.stop()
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
