import io
import math
import os
import re
from collections import Counter
from functools import lru_cache


def tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower())


class TextIndex:
    """BM25 over page text."""
    name = "text (BM25)"

    def __init__(self, pages):
        self.pages = pages
        self.chunks = []
        for page_index, page in enumerate(pages):
            for chunk_index, chunk in enumerate(page.get("chunks") or [page["text"]]):
                self.chunks.append({
                    "page_index": page_index,
                    "chunk_index": chunk_index,
                    "text": chunk,
                })
        self.docs = [Counter(tokens(chunk["text"])) for chunk in self.chunks]
        self.df = Counter(t for d in self.docs for t in d)
        self.avg = sum(sum(d.values()) for d in self.docs) / len(self.docs) or 1

    def search(self, query, k=3):
        try:
            k = max(1, int(k))
        except (TypeError, ValueError):
            k = 3
        n, scores = len(self.docs), []
        for d in self.docs:
            size = sum(d.values())
            scores.append(sum(
                math.log(1 + (n - self.df[t] + .5) / (self.df[t] + .5))
                * d[t] * 2.5 / (d[t] + 1.5 * (.25 + .75 * size / self.avg))
                for t in set(tokens(query)) if t in d))
        order = sorted(range(n), key=lambda i: -scores[i])
        results = []
        seen_pages = set()
        for chunk_index in order:
            page_index = self.chunks[chunk_index]["page_index"]
            if page_index in seen_pages:
                continue
            seen_pages.add(page_index)
            results.append(self.pages[page_index])
            if len(results) >= k:
                break
        return results


@lru_cache(maxsize=1)
def load_colpali():
    import torch
    from colpali_engine.models import ColPali, ColPaliProcessor
    name = os.getenv("COLPALI_MODEL") or "vidore/colpali-v1.3"
    device = os.getenv("COLPALI_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.bfloat16 if device.startswith("cuda") else torch.float32
    model = ColPali.from_pretrained(name, torch_dtype=dtype, device_map=device).eval()
    return model, ColPaliProcessor.from_pretrained(name), torch


class ColPaliIndex:
    name = "visual (ColPali)"

    def __init__(self, pages):
        from PIL import Image
        self.pages = pages
        self.model, self.proc, self.torch = load_colpali()
        self.embs = []
        for p in pages:
            image = Image.open(io.BytesIO(p["image"])).convert("RGB")
            batch = self.proc.process_images([image]).to(self.model.device)
            with self.torch.no_grad():
                self.embs.append(self.model(**batch)[0].cpu())

    def search(self, query, k=3):
        batch = self.proc.process_queries([query]).to(self.model.device)
        with self.torch.no_grad():
            q = self.model(**batch).cpu()
        scores = self.proc.score_multi_vector(list(q), self.embs)[0]
        order = scores.argsort(descending=True)[:k].tolist()
        return [self.pages[i] for i in order]


def build_index(pages):
    """Return (index, warning or None). Falls back to text search."""
    if (os.getenv("USE_COLPALI") or "true").lower() != "true":
        return TextIndex(pages), "ColPali is disabled; using text search."
    try:
        return ColPaliIndex(pages), None
    except Exception as e:
        return TextIndex(pages), f"ColPali unavailable ({type(e).__name__}: {e}). Using text search."
