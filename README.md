# RAG Bot: Chat with Your Documents

A full-stack AI assistant that answers questions about your PDF documents. Upload a file, ask in plain language, and get an answer with cited sources from the document itself. If the answer isn't in the document, the bot says so instead of making things up.

![Demo screenshot](docs/screenshot.png)

## Use cases

- **Customer support:** answer client questions from a FAQ, price list or manual
- **HR / recruiting:** query resumes and job descriptions
- **Legal / contracts:** find payment terms, deadlines, obligations
- **Internal knowledge base:** search company documentation in natural language

## How it works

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

## Features

- PDF upload with automatic indexing
- Semantic search (finds meaning, not just keywords)
- Answers with numbered source citations
- Multilingual: replies in the language of the question
- Re-uploading a file replaces its old chunks (no duplicates)
- Clear error messages in the UI

## Run locally

**Requirements:** Node.js 18+, Python 3.9+, a Supabase project, a Gemini API key.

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
```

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

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/upload` | Upload a PDF (multipart form, field `file`) |
| POST | `/ask` | Body: `{"question": "..."}`. Returns `answer` and `sources` |

## Roadmap

- [ ] Per-user document isolation
- [ ] Streaming answers
- [ ] Support for DOCX and TXT
- [ ] Telegram bot version
- [ ] Public demo deployment

## Author

**Marlen Istambaev**: full-stack developer (React, TypeScript, FastAPI, Supabase), open to remote work and freelance projects.
[GitHub](https://github.com/MambaXan) · [Portfolio](https://marlen-portfolio.vercel.app)