import asyncio
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from . import config, database, indexer, ollama_client, rag

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("main")

_reindex_task: asyncio.Task | None = None


async def _periodic_reindex() -> None:
    while True:
        await asyncio.sleep(config.REINDEX_INTERVAL_SECONDS)
        try:
            await asyncio.to_thread(indexer.sync_documents)
        except Exception:
            logger.exception("Periodic reindex failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    # Embed any new/changed PDFs sitting in backend/documents before serving requests.
    logger.info("Running startup document sync...")
    summary = indexer.sync_documents()
    logger.info("Startup sync complete: %s", summary)

    global _reindex_task
    _reindex_task = asyncio.create_task(_periodic_reindex())
    try:
        yield
    finally:
        if _reindex_task:
            _reindex_task.cancel()


app = FastAPI(title="Org Knowledge Chatbot", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    session_id: str
    message: str


@app.get("/api/health")
def health():
    return {"status": "ok", "chat_model": config.CHAT_MODEL, "embed_model": config.EMBED_MODEL}


@app.get("/api/documents")
def documents_status():
    state = json.loads(config.INDEX_STATE_PATH.read_text()) if config.INDEX_STATE_PATH.exists() else {}
    return {
        "documents": [
            {"name": name, "chunks": info.get("chunks", 0)} for name, info in state.items()
        ]
    }


@app.post("/api/documents/sync")
def trigger_sync():
    """Manual trigger in case someone doesn't want to wait for the periodic scan."""
    return indexer.sync_documents()


@app.get("/api/sessions")
def get_sessions():
    return database.list_sessions()


@app.post("/api/sessions")
def new_session():
    return database.create_session()


@app.get("/api/sessions/{session_id}/messages")
def get_session_messages(session_id: str):
    if not database.session_exists(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    return database.get_messages(session_id)


@app.delete("/api/sessions/{session_id}")
def remove_session(session_id: str):
    database.delete_session(session_id)
    return {"deleted": True}


@app.post("/api/chat")
def chat(req: ChatRequest):
    if not database.session_exists(req.session_id):
        raise HTTPException(status_code=404, detail="Session not found")

    database.maybe_set_title(req.session_id, req.message)
    database.add_message(req.session_id, "user", req.message)
    messages, sources = rag.build_messages(req.session_id, req.message)

    def event_stream():
        # Newline-delimited JSON: one small event per line. The frontend reads
        # this incrementally so tokens appear as they're generated, instead of
        # waiting for the full answer.
        full_reply: list[str] = []
        yield json.dumps({"type": "sources", "sources": sources}) + "\n"
        try:
            for token in ollama_client.chat_stream(messages):
                full_reply.append(token)
                yield json.dumps({"type": "token", "content": token}) + "\n"
        except Exception as exc:
            logger.exception("Chat stream failed")
            yield json.dumps({"type": "error", "message": str(exc)}) + "\n"
        finally:
            reply_text = "".join(full_reply)
            if reply_text:
                database.add_message(req.session_id, "assistant", reply_text, sources)
            yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(event_stream(), media_type="application/x-ndjson")
