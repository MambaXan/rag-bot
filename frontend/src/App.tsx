import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import "./App.css";

const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
const DEMO = import.meta.env.VITE_DEMO === "true";

const SUGGESTIONS = [
  "What are your opening hours?",
  "How much is a cleaning?",
  "Can I pay in installments?",
];

type Source = { content: string; source: string; similarity: number };
type Message = { role: "user" | "bot"; text: string; sources?: Source[] };
type Status = { kind: "info" | "ok" | "error"; text: string };

export default function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState<Status | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function uploadFile(e: React.ChangeEvent<HTMLInputElement>) {
    const el = e.target;
    const file = el.files?.[0];
    if (!file) return;
    setStatus({ kind: "info", text: "Uploading and indexing..." });
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await fetch(`${API}/upload`, { method: "POST", body: form });
      const data = await res.json();
      setStatus(
        res.ok
          ? { kind: "ok", text: `${data.filename} indexed (${data.chunks} chunks)` }
          : { kind: "error", text: data.detail ?? "Upload failed" },
      );
    } catch {
      setStatus({ kind: "error", text: "Server is unreachable" });
    }
    el.value = "";
  }

  async function send(text?: string) {
    const question = (text ?? input).trim();
    if (!question || loading) return;
    setMessages((m) => [...m, { role: "user", text: question }]);
    setInput("");
    setLoading(true);
    try {
      const res = await fetch(`${API}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const data = await res.json();
      if (!res.ok) {
        setMessages((m) => [...m, { role: "bot", text: `Error: ${data.detail}` }]);
      } else {
        setMessages((m) => [...m, { role: "bot", text: data.answer, sources: data.sources }]);
      }
    } catch {
      setMessages((m) => [...m, { role: "bot", text: "Error: server is unreachable" }]);
    }
    setLoading(false);
  }

  return (
    <div className="app">
      <header className="header">
        <div className="title">Document Assistant</div>
        {!DEMO && (
          <label className="upload">
            Upload PDF
            <input type="file" accept=".pdf" onChange={uploadFile} hidden />
          </label>
        )}
      </header>

      {status && <div className={`status ${status.kind}`}>{status.text}</div>}

      <main className="chat">
        {messages.length === 0 && (
          <div className="empty">
            <h1>Ask your document</h1>
            <p>
              {DEMO
                ? "Ask about the demo document, a dental clinic FAQ. Try one of the questions below."
                : "Upload a PDF and ask anything. Answers come with sources from the file itself."}
            </p>
            {DEMO && (
              <div className="chips">
                {SUGGESTIONS.map((s) => (
                  <button key={s} className="chip" onClick={() => send(s)}>
                    {s}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <ReactMarkdown>{m.text}</ReactMarkdown>
            {m.sources && m.sources.length > 0 && (
              <details>
                <summary>Sources</summary>
                {m.sources.map((s, j) => (
                  <p key={j} className="source">
                    [{j + 1}] {s.content.slice(0, 200)}…
                  </p>
                ))}
              </details>
            )}
          </div>
        ))}

        {loading && (
          <div className="msg bot typing">
            <span />
            <span />
            <span />
          </div>
        )}
        <div ref={bottomRef} />
      </main>

      <footer className="composer">
        <div className="input-row">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            placeholder="Ask a question"
          />
          <button onClick={() => send()} disabled={!input.trim() || loading} aria-label="Send">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M8 13V3M8 3L3.5 7.5M8 3l4.5 4.5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
        </div>
      </footer>
    </div>
  );
}