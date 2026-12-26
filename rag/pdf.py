import os
import pymupdf
from langchain_text_splitters import RecursiveCharacterTextSplitter

MIN_CHARS = 40
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


def render(data: bytes, page: int, dpi: int = 120) -> bytes:
    """PNG of a 1-based PDF page."""
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return doc[page - 1].get_pixmap(dpi=dpi).tobytes("png")


def process(data: bytes, progress=lambda done, total: None, max_pages=None, ocr_lang=None):
    """Return (pages, warnings). Page numbers are the original 1-based ones."""
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as e:
        raise ValueError(f"Could not open this PDF: {e}") from e
    with doc:
        if doc.needs_pass:
            raise ValueError("This PDF is password protected.")
        limit = int(max_pages if max_pages is not None else (os.getenv("MAX_PAGES") or 100))
        if not 0 < doc.page_count <= limit:
            raise ValueError(f"PDF has {doc.page_count} pages; allowed 1 to {limit}.")
        pages, warnings = [], []
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )
        for i, page in enumerate(doc):
            text, ocr = page.get_text().strip(), False
            if len(text) < MIN_CHARS:
                try:
                    tp = page.get_textpage_ocr(language=ocr_lang if ocr_lang is not None else (os.getenv("OCR_LANG") or "eng"), dpi=200, full=True)
                    text, ocr = page.get_text(textpage=tp).strip(), True
                except Exception as e:
                    warnings.append(f"OCR failed on page {i + 1}: {e}. Install Tesseract and set TESSDATA_PREFIX.")
            image = page.get_pixmap(dpi=120).tobytes("png")
            chunks = text_splitter.split_text(text) if text else []
            pages.append({
                "page": i + 1,
                "text": text,
                "chunks": chunks,
                "image": image,
                "ocr": ocr,
            })
            progress(i + 1, doc.page_count)
    return pages, warnings
