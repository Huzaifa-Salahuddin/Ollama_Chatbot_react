import hashlib
import json
import logging
from pathlib import Path

from pypdf import PdfReader

from . import config, ollama_client, vectorstore

logger = logging.getLogger("indexer")


def _load_state() -> dict:
    if config.INDEX_STATE_PATH.exists():
        try:
            return json.loads(config.INDEX_STATE_PATH.read_text())
        except json.JSONDecodeError:
            logger.warning("index_state.json was corrupt, starting fresh")
            return {}
    return {}


def _save_state(state: dict) -> None:
    config.INDEX_STATE_PATH.write_text(json.dumps(state, indent=2))


def _file_hash(path: Path) -> str:
    digest = hashlib.md5()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def _extract_pages(path: Path) -> list[str]:
    reader = PdfReader(str(path))
    return [page.extract_text() or "" for page in reader.pages]


def _chunk_text(text: str, size: int, overlap: int) -> list[str]:
    text = " ".join(text.split())
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return chunks


def _embed_and_store(filename: str, pages: list[str]) -> int:
    # Wipe any previous chunks for this file first, in case it shrank.
    vectorstore.delete_by_source(filename)

    ids, embeddings, documents, metadatas = [], [], [], []
    for page_num, page_text in enumerate(pages, start=1):
        for chunk_idx, chunk in enumerate(_chunk_text(page_text, config.CHUNK_SIZE, config.CHUNK_OVERLAP)):
            ids.append(f"{filename}::p{page_num}::c{chunk_idx}")
            embeddings.append(ollama_client.embed(chunk))
            documents.append(chunk)
            metadatas.append({"source": filename, "page": page_num})

    if ids:
        vectorstore.upsert_chunks(ids, embeddings, documents, metadatas)
    return len(ids)


def sync_documents() -> dict:
    """Scan backend/documents for PDFs and bring the vector store up to date.

    - New files are embedded.
    - Changed files (different content hash) are re-embedded.
    - Unchanged files are skipped (cheap, just a hash check).
    - Files removed from disk have their chunks removed from the index too.

    This is called once on startup and then on a timer, so simply dropping a
    PDF into backend/documents is enough -- no manual step, no frontend upload.
    """
    state = _load_state()
    current_files = {p.name: p for p in config.DOCUMENTS_DIR.glob("*.pdf")}

    added, updated, removed, failed = [], [], [], []

    for filename, path in current_files.items():
        try:
            file_hash = _file_hash(path)
        except OSError:
            continue

        old_entry = state.get(filename)
        if old_entry and old_entry.get("hash") == file_hash:
            continue  # unchanged, nothing to do

        try:
            pages = _extract_pages(path)
            chunk_count = _embed_and_store(filename, pages)
            state[filename] = {"hash": file_hash, "chunks": chunk_count}
            (updated if old_entry else added).append(filename)
        except Exception:
            logger.exception("Failed to index %s", filename)
            failed.append(filename)

    for filename in list(state.keys()):
        if filename not in current_files:
            vectorstore.delete_by_source(filename)
            del state[filename]
            removed.append(filename)

    _save_state(state)

    summary = {
        "added": added,
        "updated": updated,
        "removed": removed,
        "failed": failed,
        "total_documents": len(current_files),
        "total_chunks": vectorstore.count(),
    }
    if added or updated or removed or failed:
        logger.info("Index sync: %s", summary)
    return summary
