"use client";

import { FormEvent, useEffect, useState } from "react";

type Citation = {
  page: number;
  label: string | null;
  value_type: string;
};

type Result = {
  answer: string;
  citations: Citation[];
  images?: Record<string, string>;
  source: string;
};

export default function Home() {
  const [mode, setMode] = useState("PDF Only");
  const [question, setQuestion] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [pdfUrl, setPdfUrl] = useState("");

  useEffect(() => {
    if (!file) {
      setPdfUrl("");
      return;
    }
    const url = URL.createObjectURL(file);
    setPdfUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setResult(null);
    if (!question.trim()) {
      setError("Enter a question.");
      return;
    }
    if (mode === "PDF Only" && !file) {
      setError("Upload a PDF for PDF-only answers.");
      return;
    }

    setBusy(true);
    const body = new FormData();
    body.set("question", question);
    body.set("mode", mode);
    if (file) body.set("pdf", file);

    try {
      const response = await fetch("/api/analyze", { method: "POST", body });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Request failed.");
      setResult(data);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Request failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <h1>Intelligent Multimodal RAG Assistant</h1>
      <form onSubmit={submit} className="panel">
        <div className="row">
          <label>
            Answer mode
            <select value={mode} onChange={(event) => setMode(event.target.value)}>
              <option>PDF Only</option>
              <option>General AI</option>
            </select>
          </label>
          {mode === "PDF Only" && (
            <label>
              Research paper
              <input type="file" accept="application/pdf,.pdf" onChange={(event) => setFile(event.target.files?.[0] || null)} />
            </label>
          )}
        </div>
        <label style={{ marginTop: 16 }}>
          Question
          <textarea value={question} onChange={(event) => setQuestion(event.target.value)} />
        </label>
        <button type="submit" disabled={busy} style={{ marginTop: 12 }}>
          {busy ? "Analyzing..." : "Ask"}
        </button>
      </form>

      {pdfUrl && (
        <section className="panel">
          <h2>Uploaded PDF</h2>
          <object
            data={pdfUrl}
            type="application/pdf"
            aria-label="Uploaded PDF preview"
            style={{ width: "100%", height: 700, border: 0 }}
          >
            <p>
              PDF preview is unavailable in this browser.{" "}
              <a href={pdfUrl} target="_blank" rel="noreferrer">Open the uploaded PDF</a>.
            </p>
          </object>
        </section>
      )}

      {error && <p className="error">{error}</p>}

      {result && (
        <section className="panel">
          <h2>Answer</h2>
          <p className="answer">{result.answer}</p>
          <p><strong>Source:</strong> {result.source}</p>
          {result.citations.length > 0 && (
            <>
              <h3>Citations</h3>
              <div className="citations">
                {result.citations.map((citation, index) => (
                  <div className="citation" key={`${citation.page}-${index}`}>
                    <strong>PDF page {citation.page}{citation.label ? ` — ${citation.label}` : ""}</strong>
                    {result.images?.[String(citation.page)] && (
                      <img
                        alt={`PDF page ${citation.page}${citation.label ? `, ${citation.label}` : ""}`}
                        src={`data:image/png;base64,${result.images[String(citation.page)]}`}
                      />
                    )}
                  </div>
                ))}
              </div>
            </>
          )}
        </section>
      )}
    </main>
  );
}
