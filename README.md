# Intelligent Multimodal RAG Assistant

Next.js frontend plus a Vercel Python serverless API. Streamlit is not used.

## Local setup

```text
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
npm.cmd install
copy .env.example .env
```

Set `VLM_API_KEY` and `VLM_MODEL` in `.env`. Install the Vercel CLI and run
`vercel dev` to emulate both the Next.js frontend and Python API locally. A
plain `npm.cmd run dev` starts only the Next.js frontend.

## Vercel deployment

Import this project as a Next.js project and configure:

- `VLM_API_KEY`
- `VLM_MODEL`
- `VLM_BASE_URL` (optional)
- `USE_COLPALI=false`

Recommended optional settings:

- `TOP_K=3`
- `MAX_PAGES=20`
- `OCR_LANG=eng`

Keep ColPali disabled for serverless deployments. Its model and runtime dependencies are too large for this architecture.

## Layout

- `app/` - Next.js interface
- `api/analyze.py` - Vercel Python serverless endpoint
- `rag/` - PDF processing, retrieval, and model integration
- `eval/` - evaluation support
- `tests/` - core tests

## Limits

- Vercel request and response limits apply; upload smaller PDFs.
- Page text and cited page images are sent to the model provider.
- Serverless OCR may be limited if Tesseract is not available in the runtime.
- Citation checks confirm that labels appear in retrieved page text; they cannot prove an answer is correct.
