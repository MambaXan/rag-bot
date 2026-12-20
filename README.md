# RAG Bot: Chat with Your Documents

**[Live demo](https://rag-bot-tan.vercel.app)** · FastAPI, React, Supabase pgvector, Gemini
<<<<<<< HEAD
=======

> The demo runs on free tiers, so the first request after a pause can take up to a minute.

An AI assistant that answers questions about your documents. Ask in plain language and get an answer with numbered citations from the document itself. If the answer isn't in the document, the bot says so instead of making things up.
>>>>>>> 24d5909 (Update README, add demo assets)

> The demo runs on free tiers, so the first request after a pause can take up to a minute.

An AI assistant that answers questions about your documents. Ask in plain language and get an answer with numbered citations from the document itself. If the answer isn't in the document, the bot says so instead of making things up.

![Demo screenshot](docs/demo.gif)

## Try the demo

The public demo is loaded with a sample document: a FAQ of a fictional dental clinic. Try:

- "What are your opening hours?"
- "How much is a cleaning?"
- "Can I pay in installments?"
- "Do you treat children?"
- Something unrelated, such as "What is the capital of France?", to see how it declines.

Uploads are disabled in the public demo. To use your own PDFs, run it locally (see below).

## Try the demo

The public demo is loaded with a sample document: a FAQ of a fictional dental clinic. Try:

- "What are your opening hours?"
- "How much is a cleaning?"
- "Can I pay in installments?"
- "Do you treat children?"
- Something unrelated, such as "What is the capital of France?", to see how it declines.

Uploads are disabled in the public demo. To use your own PDFs, run it locally (see below).

## Use cases

- **Customer support:** answer client questions from a FAQ, price list or manual
- **HR / recruiting:** query resumes and job descriptions
- **Legal / contracts:** find payment terms, deadlines, obligations
- **Internal knowledge base:** search company documentation in natural language

## How it works

```mermaid
flowchart LR
  U[User] --> F[React frontend]
  F --> B[FastAPI backend]
  B --> E[Gemini embeddings]
  B --> D[(Supabase pgvector)]
  B --> G[Gemini generation]
```

1. **Upload:** the PDF is split into overlapping chunks (~700 characters).
2. **Embed:** each chunk is converted into a 768-dimensional vector with Gemini embeddings.
3. **Store:** vectors are saved in Supabase (Postgres + pgvector).
4. **Retrieve:** the question is embedded and the closest chunks are found by cosine similarity.
5. **Generate:** the top chunks and the question go to Gemini with strict instructions: answer only from the context, cite sources, reply in the user's language.

## Tech stack

| Layer | Tools |
|-------|-------|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | Supabase (PostgreSQL + pgvector) |
| AI | Google Gemini (embeddings + generation) |
| Hosting | Vercel (frontend), Render (backend) |

## Features

- PDF upload with automatic indexing
- Semantic search (finds meaning, not just keywords)
- Answers with numbered source citations
- Multilingual: replies in the language of the question
- Declines to answer when the document doesn't contain the information
- Re-uploading a file replaces its old chunks (no duplicates)
- Public demo hardening: uploads disabled, per-IP rate limit (10 requests per minute), question length limit, CORS allow-list
- Clear error messages in the UI

## Run locally

**Requirements:** Node.js 18+, Python 3.9+ (3.11 recommended), a Supabase project, a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

### 1. Database

In the Supabase SQL Editor:

```sql
create extension if not exists vector;

create table if not exists chunks (
  id bigserial primary key,
  content text not null,
  source text,
  embedding vector(768)
);

create or replace function match_chunks(
  query_embedding vector(768),
  match_count int default 5
)
returns table (id bigint, content text, source text, similarity float)
language sql stable
as $$
  select id, content, source,
         1 - (embedding <=> query_embedding) as similarity
  from chunks
  order by embedding <=> query_embedding
  limit match_count;
$$;
```

### 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env`:

```
GEMINI_API_KEY=your_key
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_secret_key
DEMO_MODE=false
```

Demo mode is on by default (uploads are disabled), so `DEMO_MODE=false` is needed to upload your own files locally.

```bash
uvicorn main:app --reload
```

API docs: http://127.0.0.1:8000/docs

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## Deployment

| Service | Settings |
|---------|----------|
| Backend on Render | Root directory `backend`, build `pip install -r requirements.txt`, start `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Frontend on Vercel | Root directory `frontend`, framework Vite |

Backend environment variables:

| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY` | Gemini API key |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_KEY` | Supabase secret key |
| `DEMO_MODE` | `true` disables uploads (default) |
| `ALLOWED_ORIGINS` | Comma-separated list of frontend URLs allowed by CORS |
| `PYTHON_VERSION` | Python version for Render, e.g. `3.11.9` |

Frontend environment variables:

| Variable | Description |
|----------|-------------|
| `VITE_API_URL` | Backend URL |
| `VITE_DEMO` | `true` hides the upload button and shows suggested questions |

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/upload` | Upload a PDF (multipart form, field `file`). Disabled in demo mode |
| POST | `/ask` | Body: `{"question": "..."}`. Returns `answer` and `sources` |

## Known limitations

- One shared knowledge base: all uploaded documents are searched together
- Scanned PDFs are not supported (no OCR)
- Free-tier hosting: the first request after inactivity is slow

## Roadmap

- [x] Public demo deployment
- [ ] Per-user document isolation
- [ ] Streaming answers
- [ ] Support for DOCX and TXT
- [ ] Telegram bot version

## Author

**Marlen Istambaev**: full-stack developer (React, TypeScript, FastAPI, Supabase), open to remote work and freelance projects.
[GitHub](https://github.com/MambaXan) · [Portfolio](https://marlen-portfolio.vercel.app)
