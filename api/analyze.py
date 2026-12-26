import base64
import json
import os
import sys
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler
from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

load_dotenv(os.path.join(ROOT, ".env"))

from rag import llm, pdf, retrieve


def parse_multipart(body, content_type):
    message = BytesParser(policy=default).parsebytes(
        ("Content-Type: " + content_type + "\r\nMIME-Version: 1.0\r\n\r\n").encode() + body
    )
    fields = {}
    pdf_bytes = None
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        payload = part.get_payload(decode=True) or b""
        if name == "pdf":
            pdf_bytes = payload
        else:
            charset = part.get_content_charset() or "utf-8"
            fields[name] = payload.decode(charset, errors="replace")
    return fields, pdf_bytes


def json_response(handler, status, payload):
    encoded = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(encoded)))
    handler.end_headers()
    handler.wfile.write(encoded)


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length > 4_500_000:
                json_response(self, 413, {"error": "PDF upload is too large. Use a smaller PDF."})
                return
            body = self.rfile.read(content_length)
            content_type = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in content_type:
                json_response(self, 400, {"error": "Expected multipart/form-data."})
                return

            fields, pdf_bytes = parse_multipart(body, content_type)
            question = (fields.get("question") or "").strip()
            mode = fields.get("mode") or "PDF Only"
            if not question:
                json_response(self, 400, {"error": "Enter a question."})
                return

            if mode == "General AI":
                result = llm.ask_general(question)
                json_response(self, 200, {
                    "answer": result["answer"],
                    "citations": [],
                    "images": {},
                    "source": "General AI",
                })
                return

            if not pdf_bytes:
                json_response(self, 400, {"error": "Upload a PDF for PDF-only answers."})
                return

            max_pages = int(os.getenv("MAX_PAGES") or 20)
            pages, warnings = pdf.process(pdf_bytes, max_pages=max_pages, ocr_lang=os.getenv("OCR_LANG") or "eng")
            if (os.getenv("USE_COLPALI") or "false").lower() == "true":
                index, note = retrieve.build_index(pages)
            else:
                index, note = retrieve.TextIndex(pages), "ColPali is disabled; using text search."
            top_k = max(1, int(os.getenv("TOP_K") or 3))
            result = llm.ask(question, index.search(question, top_k))
            images = {}
            for citation in result.get("citations") or []:
                page_number = citation["page"]
                page = next((item for item in pages if item["page"] == page_number), None)
                if page:
                    images[str(page_number)] = base64.b64encode(page["image"]).decode("ascii")

            json_response(self, 200, {
                "answer": result["answer"],
                "citations": result["citations"],
                "images": images,
                "source": "PDF Only",
                "warnings": warnings + ([note] if note else []),
            })
        except Exception as error:
            json_response(self, 500, {"error": str(error)})

    def log_message(self, format, *args):
        return
