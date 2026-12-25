# Intelligent Multimodal RAG Assistant

## Setup (Python 3.10+)
    python -m venv .venv
    source .venv/bin/activate            # Windows: .venv\Scripts\activate
    pip install -r requirements.txt      # text-search fallback only
    pip install -r requirements-colpali.txt   # optional: ColPali (large; GPU advised)
    cp .env.example .env                 # set VLM_API_KEY and VLM_MODEL

OCR needs Tesseract (`sudo apt install tesseract-ocr`, `brew install tesseract`, or the Windows installer).
If OCR fails, set TESSDATA_PREFIX to its `tessdata` folder.
ColPali's base model may require accepting its licence on Hugging Face and setting HF_TOKEN.

## Run, test, evaluate
    streamlit run app.py
    python -m pytest
    python evaluate.py      # calls your model; may cost money

## Layout
    app.py          interface
    rag/            pdf.py (text, OCR, rendering), retrieve.py (ColPali, BM25), llm.py (answers, citation checks)
    eval/           questions.json (10 sample questions), make_papers.py (3 synthetic papers)
    evaluate.py     text-only vs multimodal
    tests/

## Limits
- Page text and images are sent to your model provider.
- Citation checks confirm the page was retrieved and the label appears in its text; they cannot prove the answer is right.
- Unverifiable labels are hidden.
- The evaluation papers are small synthetic ones. Automatic scoring is simple string/number matching, so review eval/results.json.
  Add real papers and questions before drawing conclusions.
