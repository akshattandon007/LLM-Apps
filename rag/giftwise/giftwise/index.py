"""Index personal notes about people into a local ChromaDB vector store."""

import hashlib
from pathlib import Path
from typing import List, Tuple

from giftwise.config import chroma_dir, notes_dir

try:
    import chromadb
    from chromadb.config import Settings
except ImportError:
    chromadb = None  # type: ignore

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None  # type: ignore


def _get_embedding_model():
    """Lazy-load the sentence-transformers model."""
    if SentenceTransformer is None:
        raise ImportError(
            "sentence-transformers is not installed. Run: pip install sentence-transformers"
        )
    from giftwise.config import EMBEDDING_MODEL
    return SentenceTransformer(EMBEDDING_MODEL)


def _chunk_text(text: str, person_name: str, max_chars: int = 800) -> List[Tuple[str, dict]]:
    """Split text into overlapping chunks with metadata.

    Returns list of (chunk_text, metadata_dict).
    """
    lines = text.split("\n")
    chunks: List[Tuple[str, dict]] = []
    current_chunk: List[str] = []
    current_len = 0

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue
        if current_len + len(line_stripped) > max_chars and current_chunk:
            chunk_text = "\n".join(current_chunk)
            chunk_id = hashlib.md5(f"{person_name}:{chunk_text[:50]}".encode()).hexdigest()[:12]
            chunks.append((
                chunk_text,
                {"person": person_name, "chunk_id": chunk_id, "source": f"notes/{person_name}"}
            ))
            current_chunk = [line_stripped]
            current_len = len(line_stripped)
        else:
            current_chunk.append(line_stripped)
            current_len += len(line_stripped)

    if current_chunk:
        chunk_text = "\n".join(current_chunk)
        chunk_id = hashlib.md5(f"{person_name}:{chunk_text[:50]}".encode()).hexdigest()[:12]
        chunks.append((
            chunk_text,
            {"person": person_name, "chunk_id": chunk_id, "source": f"notes/{person_name}"}
        ))

    return chunks


def index_notes(person: str = "") -> int:
    """Index notes from the notes directory into ChromaDB.

    If *person* is given, only index that person's file.
    Returns number of chunks indexed.
    """
    if chromadb is None:
        raise ImportError("chromadb is not installed. Run: pip install chromadb")

    nd = notes_dir()
    db_dir = chroma_dir()

    client = chromadb.PersistentClient(
        path=str(db_dir),
        settings=Settings(anonymized_telemetry=False),
    )
    collection = client.get_or_create_collection(
        name="giftwise",
        metadata={"hnsw:space": "cosine"},
    )

    model = _get_embedding_model()

    # Discover note files
    if person:
        files = [nd / f"{person}.txt"]
    else:
        files = sorted(nd.glob("*.txt"))

    total_indexed = 0
    for fpath in files:
        if not fpath.is_file():
            print(f"  ⚠  No notes file found for '{fpath.stem}' at {fpath}")
            continue

        person_name = fpath.stem
        text = fpath.read_text(encoding="utf-8").strip()
        if not text:
            print(f"  ⚠  Empty notes file for '{person_name}', skipping")
            continue

        chunks = _chunk_text(text, person_name)
        if not chunks:
            continue

        texts = [c[0] for c in chunks]
        metadatas = [c[1] for c in chunks]
        ids = [c[1]["chunk_id"] for c in chunks]

        # Compute embeddings in batch
        embeddings = model.encode(texts, show_progress_bar=False).tolist()

        # Upsert — replaces existing chunks for this person
        collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)
        total_indexed += len(chunks)
        print(f"  ✓  Indexed {len(chunks)} chunks for '{person_name}'")

    if total_indexed == 0:
        print("  ℹ  No notes indexed. Add notes first with: giftwise add <person> <note>")

    return total_indexed


def list_indexed_people() -> List[str]:
    """Return list of person names that have indexed notes."""
    if chromadb is None:
        return []

    db_dir = chroma_dir()
    if not db_dir.exists():
        return []

    client = chromadb.PersistentClient(
        path=str(db_dir),
        settings=Settings(anonymized_telemetry=False),
    )
    try:
        collection = client.get_collection("giftwise")
    except ValueError:
        return []

    results = collection.get(include=["metadatas"])
    people = set()
    if results and results["metadatas"]:
        for m in results["metadatas"]:
            if m and "person" in m:
                people.add(m["person"])
    return sorted(people)
