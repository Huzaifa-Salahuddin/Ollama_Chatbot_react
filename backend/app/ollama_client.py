import ollama

from . import config

_client = ollama.Client(host=config.OLLAMA_HOST)


def embed(text: str) -> list[float]:
    """Get an embedding vector for a piece of text using the local embedding model."""
    response = _client.embeddings(model=config.EMBED_MODEL, prompt=text)
    return response["embedding"]


def chat_stream(messages: list[dict]):
    """Stream a chat completion from the local chat model.

    Yields plain text tokens/fragments as they are generated, so the caller
    can forward them to the client immediately instead of waiting for the
    full response.
    """
    stream = _client.chat(model=config.CHAT_MODEL, messages=messages, stream=True)
    for chunk in stream:
        content = chunk.get("message", {}).get("content", "")
        if content:
            yield content
        if chunk.get("done"):
            break
