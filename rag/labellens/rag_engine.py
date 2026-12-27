"""
LabelLens — RAG Engine
Embedding, retrieval, and LLM generation pipeline.
"""

import logging
import os

import chromadb
from chromadb.config import Settings
from config import Config
from data_sources import build_allergen_corpus
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

# Global singleton for the embedding model (loaded once)
_embedding_model = None


def _get_embedding_model():
    """Lazy-load the sentence-transformer embedding model."""
    global _embedding_model
    if _embedding_model is None:
        logger.info("Loading embedding model: %s", Config.EMBEDDING_MODEL)
        _embedding_model = SentenceTransformer(Config.EMBEDDING_MODEL)
    return _embedding_model


def _embed(texts: list[str]) -> list[list[float]]:
    """Embed a list of texts using the sentence-transformer model."""
    model = _get_embedding_model()
    embeddings = model.encode(texts, show_progress_bar=False)
    return embeddings.tolist()


def _get_chroma_client():
    """Get or create the ChromaDB client with persistence."""
    os.makedirs(Config.CHROMA_DB_DIR, exist_ok=True)
    return chromadb.PersistentClient(
        path=Config.CHROMA_DB_DIR,
        settings=Settings(anonymized_telemetry=False),
    )


def initialize_corpus(force: bool = False):
    """Build and populate the RAG corpus in ChromaDB."""
    client = _get_chroma_client()

    # Delete existing collection if forcing rebuild
    if force:
        try:
            client.delete_collection(Config.CHROMA_COLLECTION)
            logger.info("Deleted existing collection for rebuild")  # nosec
        except Exception:  # ruff: ignore[try-except-pass]  # noqa: S110, BLE001
            pass

    # Get or create collection
    try:
        collection = client.get_collection(Config.CHROMA_COLLECTION)
        count = collection.count()
        if count > 0 and not force:
            logger.info("Corpus already exists with %d documents", count)
            return count
    except Exception:  # noqa: BLE001
        collection = client.create_collection(Config.CHROMA_COLLECTION)

    # Build documents
    documents = build_allergen_corpus()
    logger.info("Building corpus with %d documents", len(documents))

    # Prepare data for ChromaDB
    ids = [doc["id"] for doc in documents]
    contents = [doc["content"] for doc in documents]
    metadatas = [doc["metadata"] for doc in documents]

    # Embed and add in batches
    batch_size = 32
    for i in range(0, len(documents), batch_size):
        batch_end = min(i + batch_size, len(documents))
        batch_texts = contents[i:batch_end]
        batch_embeddings = _embed(batch_texts)

        collection.add(
            ids=ids[i:batch_end],
            documents=batch_texts,
            embeddings=batch_embeddings,
            metadatas=metadatas[i:batch_end],
        )

    count = collection.count()
    logger.info("Corpus built with %d documents", count)
    return count


def retrieve(query: str, k: int | None = None) -> list[dict]:
    """Retrieve the top-k most relevant documents for a query."""
    if k is None:
        k = Config.RETRIEVAL_K

    client = _get_chroma_client()
    try:
        collection = client.get_collection(Config.CHROMA_COLLECTION)
    except Exception as e:  # noqa: BLE001
        logger.error("Collection not found: %s. Call initialize_corpus() first.", e)
        return []

    query_embedding = _embed([query])[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
    )

    retrieved = []
    if results["documents"] and results["documents"][0]:
        for i in range(len(results["documents"][0])):
            retrieved.append({
                "content": results["documents"][0][i],
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                "distance": results["distances"][0][i] if results["distances"] else None,
            })

    return retrieved


def generate_answer(query: str, context: list[dict], model: str | None = None) -> str:
    """
    Generate a plain-English answer using the LLM, grounded in retrieved context.
    Falls back to a context-summary answer if no LLM is configured.
    """
    if model is None:
        model = Config.LLM_MODEL

    # Build the prompt with context
    context_text = "\n\n".join([
        f"[Source: {r['metadata'].get('allergen', r['metadata'].get('ingredient', 'unknown'))}]\n{r['content']}"
        for r in context
    ])

    system_prompt = (
        "You are LabelLens, an AI food-ingredient assistant. "
        "Answer questions about food ingredients, allergens, and label safety. "
        "Use ONLY the provided context to ground your answer. "
        "If the context doesn't contain enough information, say so clearly. "
        "Always cite which specific ingredient or allergen rule applies. "
        "Be clear about whether something is a confirmed allergen, a possible hidden source, "
        "or unrelated. Use plain English — avoid legal jargon."
    )

    user_prompt = f"""CONTEXT:
{context_text}

USER QUESTION: {query}

Provide a clear, plain-English answer based on the context above. If the user asked about a specific ingredient list, analyze each ingredient. Include a safety summary at the end."""

    # Try LLM generation
    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=Config.LLM_API_KEY,
            base_url=Config.LLM_API_BASE,
        )
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
            max_tokens=1000,
        )
        return response.choices[0].message.content.strip()

    except Exception as e:  # noqa: BLE001
        logger.warning("LLM generation failed (%s). Falling back to context summary.", e)
        return _fallback_answer(query, context)


def _fallback_answer(query: str, context: list[dict]) -> str:
    """Generate a summary from context when LLM is unavailable."""
    lines = ["**LabelLens Analysis (LLM-free mode)**", ""]
    lines.extend((f"**Query:** {query}", ""))

    allergens_found = {}
    for r in context:
        meta = r["metadata"]
        if meta.get("type") == "allergen":
            allergen = meta.get("allergen", "")
            if allergen not in allergens_found:
                allergens_found[allergen] = r["content"]

    if allergens_found:
        lines.append("**Relevant Allergen Information:**")
        for allergen, content in allergens_found.items():
            lines.append(f"• **{allergen.title()}**: {content.split('.')[0]}.")
        lines.append("")

    lines.append("**Note:** Connect an LLM API key (set LABELLENS_API_KEY) for full "
                 "natural-language answers with ingredient-level analysis.")
    return "\n".join(lines)


def analyze_ingredient_list(ingredient_text: str) -> str:
    """
    Analyze a full ingredient list (comma-separated).
    Returns an LLM-generated safety analysis.
    """
    # First, retrieve context for the overall query
    context = retrieve(f"Analyze these food ingredients: {ingredient_text}")

    # Also do individual lookups for each ingredient
    ingredients = [i.strip().lower() for i in ingredient_text.split(",")]
    for ing in ingredients:
        if ing:
            extra = retrieve(ing, k=2)
            for item in extra:
                if item not in context:
                    context.append(item)

    # Deduplicate by content
    seen = set()
    deduped = []
    for item in context:
        if item["content"] not in seen:
            seen.add(item["content"])
            deduped.append(item)

    query = f"Analyze this ingredient list: {ingredient_text}. "
    query += "For each ingredient, identify if it's a known allergen or contains hidden allergens. "
    query += "Flag any safety concerns for people with common food allergies."

    return generate_answer(query, deduped)
