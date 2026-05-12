# AI Research Paper Assistant

A production-grade, full-stack AI research copilot. Upload PDFs, chat with them using RAG, generate summaries, extract citations, compare papers, and synthesize literature reviews — all powered by local LLMs via Ollama.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   Next.js 15 Frontend                        │
│  Landing → Dashboard → Chat → Library → Workspace → Search  │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST + SSE (streaming)
┌──────────────────────▼──────────────────────────────────────┐
│                    FastAPI Backend                           │
│  /auth  /papers  /chats  /search  /research                 │
└──────┬───────────────┬──────────────────────┬───────────────┘
       │               │                      │
┌──────▼──────┐  ┌─────▼──────┐  ┌───────────▼──────────────┐
│ PostgreSQL  │  │   FAISS    │  │   Ollama (Mistral/Llama3) │
│ Users/Chats │  │  Vectors   │  │   Local inference         │
└─────────────┘  └────────────┘  └──────────────────────────┘
```

### RAG Pipeline

```
PDF Upload → Text Extraction (PyMuPDF) → Cleaning → Chunking
→ Embedding (all-MiniLM-L6-v2) → FAISS Index → Semantic Retrieval
→ Prompt Construction → Ollama LLM → Streaming Response + Citations
```

---

## Tech Stack

| Layer     | Technology                                              |
|-----------|---------------------------------------------------------|
| Frontend  | Next.js 15, TypeScript, Tailwind CSS, Framer Motion     |
| State     | Zustand, TanStack Query                                 |
| Backend   | FastAPI, Python 3.11, SQLAlchemy (async), Pydantic v2   |
| AI/ML     | sentence-transformers, FAISS, Groq API                  |
| Database  | SQLite (via aiosqlite — zero setup)                     |
| LLM       | Groq free API — Llama3-70b / Mixtral (free tier)        |
| Auth      | JWT (access + refresh tokens), bcrypt                   |

---

## Features

- **RAG Chat** — Ask questions grounded in your papers with source citations
- **Streaming** — Real-time token streaming via SSE
- **Semantic Search** — Vector similarity search across all papers
- **Auto Summaries** — Structured summaries with findings, methodology, contributions
- **Citation Extraction** — Automatic bibliography parsing
- **Literature Reviews** — AI-synthesized reviews across multiple papers
- **Paper Comparison** — Side-by-side analysis of multiple papers
- **Research Questions** — AI-generated follow-up questions
- **JWT Auth** — Secure register/login with refresh tokens
- **Dark/Light mode** — Full theme support

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- A free Groq API key → [console.groq.com](https://console.groq.com) (no credit card)

### Windows

```bat
setup.bat
```

### Mac / Linux

```bash
chmod +x setup.sh && ./setup.sh
```

### Manual setup

**Backend:**
```bash
cd apps/api
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set GROQ_API_KEY
uvicorn app.main:app --reload --port 8000
```

**Frontend (new terminal):**
```bash
cd apps/web
npm install
cp .env.local.example .env.local
npm run dev
```

Open **http://localhost:3000** — that's it. No Docker, no PostgreSQL, no Ollama.

> **Database:** SQLite file is created automatically at `apps/api/research_assistant.db`  
> **API Docs:** http://localhost:8000/docs

---

## Project Structure

```
.
├── apps/
│   ├── api/                        # FastAPI backend
│   │   ├── app/
│   │   │   ├── api/v1/endpoints/   # Route handlers
│   │   │   │   ├── auth.py         # Register, login, refresh
│   │   │   │   ├── papers.py       # Upload, CRUD, summaries
│   │   │   │   ├── chat.py         # Chat + streaming
│   │   │   │   ├── search.py       # Semantic search
│   │   │   │   └── research.py     # Lit review, compare, questions
│   │   │   ├── core/               # Config, security, logging
│   │   │   ├── db/                 # SQLAlchemy engine + session
│   │   │   ├── models/             # ORM models (User, Paper, Chat...)
│   │   │   ├── schemas/            # Pydantic request/response schemas
│   │   │   ├── services/           # Business logic layer
│   │   │   ├── rag/                # RAG pipeline
│   │   │   │   ├── pdf_processor.py  # PyMuPDF + pdfplumber extraction
│   │   │   │   ├── chunker.py        # RecursiveCharacterTextSplitter
│   │   │   │   ├── embeddings.py     # sentence-transformers + FAISS
│   │   │   │   ├── llm_client.py     # Ollama async client
│   │   │   │   ├── pipeline.py       # Full RAG orchestration
│   │   │   │   └── prompts.py        # Engineered prompts
│   │   │   ├── auth/               # JWT dependencies
│   │   │   └── workers/            # Background ingestion task
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   │
│   └── web/                        # Next.js frontend
│       ├── app/                    # App Router pages
│       │   ├── page.tsx            # Landing page
│       │   ├── dashboard/          # Dashboard
│       │   ├── upload/             # PDF upload
│       │   ├── chat/               # Chat list + [chatId] interface
│       │   ├── library/            # Paper library
│       │   ├── search/             # Semantic search
│       │   ├── workspace/          # Research tools
│       │   └── auth/               # Login + register
│       ├── components/
│       │   ├── ui/                 # Button, Input, Badge, Skeleton
│       │   ├── features/           # Chat, Papers, Upload components
│       │   ├── layout/             # Sidebar, AppLayout
│       │   └── shared/             # Providers
│       ├── services/               # API service layer
│       ├── store/                  # Zustand stores
│       ├── types/                  # TypeScript types
│       └── utils/                  # cn() and helpers
│
├── docker-compose.yml
└── README.md
```

---

## API Reference

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Create account |
| POST | `/api/v1/auth/login` | Get JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| GET | `/api/v1/auth/me` | Current user |

### Papers
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/papers/upload` | Upload PDF (multipart) |
| GET | `/api/v1/papers` | List papers |
| GET | `/api/v1/papers/{id}` | Get paper |
| GET | `/api/v1/papers/{id}/status` | Processing status |
| GET | `/api/v1/papers/{id}/summary` | AI summary |
| GET | `/api/v1/papers/{id}/citations` | Extracted citations |
| DELETE | `/api/v1/papers/{id}` | Delete paper + vectors |

### Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/chats` | Create chat session |
| GET | `/api/v1/chats` | List chats |
| GET | `/api/v1/chats/{id}` | Chat + message history |
| POST | `/api/v1/chats/{id}/messages/stream` | Streaming SSE response |
| POST | `/api/v1/chats/{id}/messages` | Non-streaming response |

### Search & Research
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/search` | Semantic search |
| POST | `/api/v1/research/literature-review` | Generate lit review |
| POST | `/api/v1/research/compare` | Compare papers |
| POST | `/api/v1/research/questions` | Research questions |

---

## Environment Variables

### Backend (`apps/api/.env`)

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Free key from console.groq.com | — |
| `GROQ_MODEL` | Model name | `llama3-70b-8192` |
| `DATABASE_URL` | SQLite path (auto-created) | `sqlite+aiosqlite:///./research_assistant.db` |
| `SECRET_KEY` | JWT signing key (min 32 chars) | — |
| `EMBEDDING_MODEL` | Sentence transformer model | `all-MiniLM-L6-v2` |
| `UPLOAD_DIR` | PDF storage path | `./uploads` |
| `FAISS_INDEX_PATH` | Vector index storage | `./faiss_indexes` |
| `TOP_K_RETRIEVAL` | Chunks to retrieve per query | `6` |
| `CHUNK_SIZE` | Characters per chunk | `1000` |
| `CHUNK_OVERLAP` | Overlap between chunks | `200` |

### Available Groq Models (all free)

| Model | Context | Best for |
|-------|---------|----------|
| `llama3-70b-8192` | 8k | Best quality, recommended |
| `llama3-8b-8192` | 8k | Fastest responses |
| `mixtral-8x7b-32768` | 32k | Long papers, literature reviews |
| `gemma2-9b-it` | 8k | Alternative option |

### Frontend (`apps/web/.env.local`)

| Variable | Description |
|----------|-------------|
| `NEXT_PUBLIC_API_URL` | Backend API base URL |

---

## Deployment

### Vercel (Frontend)
```bash
cd apps/web
npx vercel --prod
# Set NEXT_PUBLIC_API_URL to your backend URL
```

### Railway / Render (Backend)
1. Connect your repo
2. Set root directory to `apps/api`
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add all environment variables

### Ollama (LLM)
- Local: `ollama serve` + `ollama pull mistral`
- Cloud GPU: Deploy on RunPod/Modal with Ollama Docker image

---

## Security Notes

- JWT tokens expire in 24h (access) / 30d (refresh)
- Passwords hashed with bcrypt (cost factor 12)
- File uploads validated for PDF type and size (50MB max)
- CORS restricted to configured origins
- Rate limiting: 60 req/min per IP
- All DB queries use parameterized statements via SQLAlchemy

---

## License

MIT
