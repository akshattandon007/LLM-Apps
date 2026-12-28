"""Query the GiftWise vector store and generate gift recommendations."""

from typing import List, Optional

from giftwise.config import LLM_API_KEY, LLM_API_BASE, LLM_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS, chroma_dir

try:
    import chromadb
    from chromadb.config import Settings
except ImportError:
    chromadb = None  # type: ignore

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None  # type: ignore

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None  # type: ignore


def _get_embedder():
    from giftwise.config import EMBEDDING_MODEL
    if SentenceTransformer is None:
        raise ImportError("sentence-transformers not installed")
    return SentenceTransformer(EMBEDDING_MODEL)


def _get_collection():
    if chromadb is None:
        raise ImportError("chromadb not installed")
    db_dir = chroma_dir()
    client = chromadb.PersistentClient(
        path=str(db_dir),
        settings=Settings(anonymized_telemetry=False),
    )
    return client.get_or_create_collection(
        name="giftwise",
        metadata={"hnsw:space": "cosine"},
    )


def retrieve(query: str, n_results: int = 5, person_filter: Optional[str] = None) -> List[dict]:
    """Retrieve relevant note chunks for a query.

    Returns list of dicts with keys: document, metadata, distance.
    """
    model = _get_embedder()
    collection = _get_collection()

    query_embedding = model.encode([query]).tolist()[0]

    where = None
    if person_filter:
        where = {"person": person_filter}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    retrieved = []
    if results and results["documents"] and results["documents"][0]:
        for i, doc in enumerate(results["documents"][0]):
            retrieved.append({
                "document": doc,
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                "distance": results["distances"][0][i] if results["distances"] else 0.0,
            })
    return retrieved


def generate(query: str, context_chunks: List[dict]) -> str:
    """Generate a gift recommendation using an LLM with retrieved context."""
    if not LLM_API_KEY:
        return (
            "⚠  No LLM API key found.\n"
            "Set GIFTWISE_LLM_API_KEY or OPENAI_API_KEY in your environment, "
            "or use `giftwise ask` with a local model.\n\n"
            "Retrieved notes (ungenerated):\n"
            + "\n---\n".join(c["document"] for c in context_chunks)
        )

    if OpenAI is None:
        raise ImportError("openai not installed. Run: pip install openai")

    # Build context string
    context_parts = []
    for i, chunk in enumerate(context_chunks, 1):
        person = chunk["metadata"].get("person", "unknown")
        context_parts.append(f"[Note about {person}]:\n{chunk['document']}")

    context_str = "\n\n".join(context_parts)

    system_prompt = (
        "You are GiftWise, a personal gift recommendation assistant. "
        "You have access to the user's private notes about people — their interests, "
        "sizes, preferences, past gifts, and wish-list items. "
        "Answer the user's gift-related question based ONLY on the notes provided. "
        "If the notes don't contain enough information to give a confident answer, "
        "say so and suggest what additional details would help. "
        "Always cite specific details from the notes (e.g. 'your note says they love ...'). "
        "Be warm and helpful — gift-giving is personal."
    )

    client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_API_BASE)
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Relevant notes:\n\n{context_str}\n\n---\n\nQuestion: {query}"},
        ],
        temperature=LLM_TEMPERATURE,
        max_tokens=LLM_MAX_TOKENS,
    )

    return response.choices[0].message.content.strip()
