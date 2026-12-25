"""Compare a text-only baseline with the multimodal pipeline."""
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

from eval import make_papers
from rag import llm, pdf, retrieve


def score(q, r):
    if not q["answerable"]:
        return {"abstention": r["abstain"]}
    text = r["answer"].lower()
    if "number" in q:
        nums = [float(x) for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", text)]
        right = any(abs(n - q["number"]) <= q["tolerance"] for n in nums)
    else:
        right = all(re.search(r"(?<![\w.])" + re.escape(s) + r"(?!\w|\.\d)", text) for s in q["contains"])
    cited = {c["page"] for c in r["citations"]}
    return {"answer": right and not r["abstain"], "citation": cited == {q["page"]},
            "abstention": not r["abstain"]}


def main():
    load_dotenv()
    if llm.missing_config():
        sys.exit("Setup needed: set " + ", ".join(llm.missing_config()) + " in .env. No results were produced.")
    make_papers.main()
    questions = json.loads(Path("eval/questions.json").read_text())
    k = int(os.getenv("TOP_K") or 2)
    cache, rows = {}, []
    for q in questions:
        if q["paper"] not in cache:
            pages, warnings = pdf.process((make_papers.OUT / q["paper"]).read_bytes())
            visual, note = retrieve.build_index(pages)
            print(q["paper"], *warnings, note or "")
            cache[q["paper"]] = {"text-only": retrieve.TextIndex(pages), "multimodal": visual}
        for mode, index in cache[q["paper"]].items():
            row = {"id": q["id"], "mode": mode, "retriever": index.name}
            try:
                r = llm.ask(q["question"], index.search(q["question"], k), use_images=mode == "multimodal")
                row.update(result=r, scores=score(q, r))
            except Exception as e:
                row["error"] = str(e)
            rows.append(row)
            print(q["id"], mode, row.get("scores", row.get("error")))
    for mode in ("text-only", "multimodal"):
        mine = [r for r in rows if r["mode"] == mode]
        print(f"\n{mode} ({mine[0]['retriever']}), errors: {sum('error' in r for r in mine)}")
        for metric in ("answer", "citation", "abstention"):
            vals = [r["scores"][metric] for r in mine if metric in r.get("scores", {})]
            print(f"  {metric}: {sum(vals)}/{len(vals)}")
    Path("eval/results.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
