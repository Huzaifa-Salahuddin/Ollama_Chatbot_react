import os
from pathlib import Path

# backend/app/config.py -> backend/
BASE_DIR = Path(__file__).resolve().parent.parent

DOCUMENTS_DIR = BASE_DIR / "documents"
DATA_DIR = BASE_DIR / "data"
CHROMA_DIR = DATA_DIR / "chroma"
SQLITE_PATH = DATA_DIR / "memory.db"
INDEX_STATE_PATH = DATA_DIR / "index_state.json"

# Ollama connection + models (override via environment variables if needed)
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "llama3.2")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")

# Chunking (characters, not tokens -- simple and dependency-free)
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200

# Retrieval
TOP_K = 4

# Conversation memory: how many past turns (user+assistant pairs) to replay to the model
HISTORY_TURNS = 6

# How often (seconds) to re-scan the documents folder for new/changed/removed PDFs
REINDEX_INTERVAL_SECONDS = 30

DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)
