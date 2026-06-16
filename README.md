# Org Knowledge Chatbot (Local RAG with Ollama)

A fully local chatbot for your organization's documents. PDFs go into a
backend folder (no upload UI), get embedded automatically on startup and on
a timer, and questions are answered using only that content. Conversations
are saved and survive a restart, and replies stream in token-by-token like
a normal chat app instead of appearing all at once.

Everything runs on your machine: Ollama for the chat + embedding models,
ChromaDB for the vector store (just a local folder, no server to install),
and SQLite for chat history.

## How it fits together

```
backend/documents/*.pdf  --(on startup + every 30s)-->  chunk + embed (nomic-embed-text)
                                                              |
                                                              v
                                                         ChromaDB (local folder)
                                                              |
your question --> embed --> search ChromaDB --> top chunks --> llama3.2 (streamed) --> your screen
                                                              |
                                                  saved to SQLite (memory.db)
```

## 1. Prerequisites

- [Ollama](https://ollama.com) installed and running (`ollama serve`, or it
  already runs in the background after installing).
- The two models you'll use, pulled once:
  ```bash
  ollama pull llama3.2
  ollama pull nomic-embed-text
  ```
- Python 3.10+
- Node.js 18+

## 2. Add your documents

Copy your organization's PDFs into:

```
backend/documents/
```

That's it — no upload step anywhere in the UI. The backend scans this
folder when it starts, and again every 30 seconds while it's running, so
dropping a new PDF in (or replacing one) is picked up automatically without
restarting anything. Removing a PDF from the folder removes it from the
index too.

## 3. Run the backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

First run will log how many files/chunks it indexed. Leave this running —
it's serving the API on `http://localhost:8000`.

A couple of things you'll see in the logs that are safe to ignore:
- A "Failed to send telemetry event" message from ChromaDB — it's a known
  cosmetic bug in that library's analytics call, not a real error.

### Useful endpoints

- `GET /api/health` — quick check that the server and configured models are reachable
- `GET /api/documents` — which PDFs are currently indexed and how many chunks each produced
- `POST /api/documents/sync` — force an immediate re-scan instead of waiting for the 30s timer

## 4. Run the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the URL it prints (usually `http://localhost:5173`). The dev server
proxies `/api/*` calls to the backend on port 8000, so both need to be
running.

To build a production bundle instead: `npm run build`, then serve the
`frontend/dist` folder with any static file server.

## 5. Using it

- Start typing — a chat session is created automatically on your first
  message, and shows up in the left sidebar with past conversations.
- Conversation history is stored in `backend/data/memory.db` (SQLite), so
  closing the browser or restarting the backend doesn't lose anything.
- Assistant replies stream in as they're generated, and show small chips
  underneath naming the source PDF and page each part of the answer came
  from.
- If a question isn't covered by the indexed documents, the model is
  instructed to say so rather than guess.

## Configuration

All of these can be set as environment variables before starting the
backend, instead of editing code:

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_HOST` | `http://localhost:11434` | Where Ollama is running |
| `CHAT_MODEL` | `llama3.2` | Model used to answer questions |
| `EMBED_MODEL` | `nomic-embed-text` | Model used to embed chunks/questions |

Chunk size, overlap, how many chunks are retrieved per question, how much
conversation history is replayed, and the re-scan interval are in
`backend/app/config.py` if you want to tune them.

## Project layout

```
backend/
  app/
    main.py        FastAPI app, startup + periodic indexing, all routes
    indexer.py      Scans backend/documents, chunks + embeds new/changed PDFs
    vectorstore.py   ChromaDB wrapper
    ollama_client.py Embeddings + streaming chat against Ollama
    rag.py            Builds the retrieval-augmented prompt
    database.py       SQLite: sessions + message history
    config.py          All tunables in one place
  documents/        <- put your org's PDFs here
  data/             <- chroma db, memory.db, index state (auto-created)
frontend/
  src/
    App.jsx, api.js, components/   React chat UI
```

## Swapping models or document types later

- Different chat model: `ollama pull <model>` then set `CHAT_MODEL=<model>`.
- Different embedding model: same idea, but you'll need to delete
  `backend/data/chroma` and `backend/data/index_state.json` afterwards so
  everything gets re-embedded with the new model (embeddings from different
  models aren't compatible with each other).
- Other file types (.docx, .txt, etc.): `indexer.py` currently only reads
  `.pdf` files via `pypdf`. Adding another loader is a matter of extending
  `_extract_pages`-style logic for that format and including it in the
  `config.DOCUMENTS_DIR.glob(...)` scan.
