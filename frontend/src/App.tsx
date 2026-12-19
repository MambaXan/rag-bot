import { useState } from "react";
import "./App.css";
import ReactMarkdown from "react-markdown";

const API = "http://127.0.0.1:8000";

type Source = { content: string; source: string; similarity: number };
type Message = { role: "user" | "bot"; text: string; sources?: Source[] };

export default function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState("");

  async function uploadFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setStatus("Загружаю...");
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await fetch(`${API}/upload`, { method: "POST", body: form });
      const data = await res.json();
      setStatus(
        res.ok
          ? `✅ ${data.filename}: ${data.chunks} кусков`
          : `❌ ${data.detail}`,
      );
    } catch {
      setStatus("❌ Бэкенд недоступен");
    }
  }

  async function send() {
    const question = input.trim();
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
        setMessages((m) => [
          ...m,
          { role: "bot", text: `Ошибка: ${data.detail}` },
        ]);
      } else {
        setMessages((m) => [
          ...m,
          { role: "bot", text: data.answer, sources: data.sources },
        ]);
      }
    } catch {
      setMessages((m) => [
        ...m,
        { role: "bot", text: "Ошибка: бэкенд недоступен" },
      ]);
    }
    setLoading(false);
  }

  return (
    <div className="app">
      <h1>RAG Bot</h1>
      <label className="upload">
        📄 Загрузить PDF
        <input type="file" accept=".pdf" onChange={uploadFile} hidden />
      </label>
      <div className="status">{status}</div>

      <div className="chat">
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <ReactMarkdown>{m.text}</ReactMarkdown>
            {m.sources && (
              <details>
                <summary>Источники</summary>
                {m.sources.map((s, j) => (
                  <p key={j} className="source">
                    [{j + 1}] {s.content.slice(0, 200)}...
                  </p>
                ))}
              </details>
            )}
          </div>
        ))}
        {loading && <div className="msg bot">Думаю...</div>}
      </div>

      <div className="input-row">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Задай вопрос по документу"
        />
        <button onClick={send}>Отправить</button>
      </div>
    </div>
  );
}
