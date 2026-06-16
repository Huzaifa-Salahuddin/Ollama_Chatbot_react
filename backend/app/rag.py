from . import config, database, ollama_client, vectorstore

SYSTEM_PROMPT = (
    "You are an internal knowledge assistant for this organization. "
    "Answer the user's question using ONLY the information in the Context section "
    "below, plus the recent conversation for continuity. If the context does not "
    "contain the answer, say clearly that the documents don't cover it instead of "
    "guessing or using outside knowledge. Be concise and direct. When useful, mention "
    "which document the information came from."
)


def build_context(question: str, top_k: int = config.TOP_K) -> tuple[str, list[dict]]:
    embedding = ollama_client.embed(question)
    results = vectorstore.query(embedding, top_k)

    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]

    sources, context_parts = [], []
    for doc, meta in zip(docs, metas):
        source_name = (meta or {}).get("source", "unknown")
        page = (meta or {}).get("page")
        context_parts.append(f"[{source_name}, page {page}]\n{doc}")
        sources.append({"source": source_name, "page": page})

    context_text = "\n\n---\n\n".join(context_parts) if context_parts else "No relevant context found in the indexed documents."
    return context_text, sources


def build_messages(session_id: str, question: str) -> tuple[list[dict], list[dict]]:
    context_text, sources = build_context(question)

    # Short-term conversational memory: replay the last few turns so the model
    # has continuity (e.g. "what about last year?" referring to a prior answer).
    history = database.get_messages(session_id)[-(config.HISTORY_TURNS * 2):]

    messages = [{"role": "system", "content": f"{SYSTEM_PROMPT}\n\nContext:\n{context_text}"}]
    for m in history:
        messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": question})

    return messages, sources
