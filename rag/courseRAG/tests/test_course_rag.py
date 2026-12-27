"""Tests for courseRAG."""

import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
from models import Chunk, Course, SearchResult


class TestModels:
    """Test data models."""

    def test_course_full_text(self):
        c = Course(
            course_id="6-001",
            title="Intro to CS",
            description="A course about computing.",
            department="EECS",
            instructors=["Prof. Smith"],
            topics=["programming", "algorithms"],
            level="undergraduate",
            url="https://ocw.mit.edu/courses/6-001/",
        )
        text = c.full_text()
        assert "Intro to CS" in text
        assert "EECS" in text
        assert "Prof. Smith" in text
        assert "programming" in text

    def test_chunk_creation(self):
        chunk = Chunk(
            chunk_id="test_0",
            course_id="test",
            title="Test Course",
            text="Some content",
            url="https://example.com",
        )
        assert chunk.chunk_id == "test_0"
        assert chunk.course_id == "test"

    def test_search_result(self):
        r = SearchResult(
            course_id="6-001",
            title="Intro to CS",
            chunk_text="Some text",
            url="https://example.com",
            score=0.95,
            department="EECS",
            level="undergraduate",
        )
        assert r.score == 0.95
        assert r.department == "EECS"


class TestFetcher:
    """Test the fetcher module."""

    def test_parse_course_minimal(self):
        """Parse a minimal course dict."""
        from fetcher import parse_course

        raw = {
            "id": "6-001",
            "title": "Intro to CS",
            "description": "A computing course.",
            "department_number": "EECS",
        }
        c = parse_course(raw)
        assert c.course_id == "6-001"
        assert c.title == "Intro to CS"
        assert c.description == "A computing course."
        assert c.department == "EECS"

    def test_parse_course_with_instructors(self):
        from fetcher import parse_course

        raw = {
            "course_id": "18-01",
            "title": "Calculus I",
            "short_description": "Single variable calculus.",
            "instructors": [{"name": "Prof. Doe"}, {"name": "Prof. Lee"}],
        }
        c = parse_course(raw)
        assert c.course_id == "18-01"
        assert "Prof. Doe" in c.instructors
        assert "Prof. Lee" in c.instructors

    def test_parse_course_fallback_fields(self):
        from fetcher import parse_course

        raw = {
            "id": "24-00",
            "name": "Moral Philosophy",
            "about": "An exploration of ethics.",
            "school": "Humanities",
            "tags": ["ethics", "philosophy"],
        }
        c = parse_course(raw)
        assert c.title == "Moral Philosophy"
        assert c.description == "An exploration of ethics."
        assert c.department == "Humanities"
        assert "ethics" in c.topics


class TestEmbedder:
    """Test the embedder module."""

    def test_chunk_text(self):
        from embedder import chunk_text

        text = "word " * 500  # 500 words
        chunks = chunk_text(text, "test", "Test", "https://example.com")
        assert len(chunks) > 0
        for chunk in chunks:
            assert chunk.course_id == "test"
            assert len(chunk.text.split()) >= 20

    def test_chunk_text_empty(self):
        from embedder import chunk_text

        chunks = chunk_text("", "test", "Test", "https://example.com")
        assert len(chunks) == 0

    def test_chunk_courses(self):
        from embedder import chunk_courses

        courses = [
            Course(
                course_id="c1",
                title="Course 1",
                description="A " + "long " * 400 + "course.",
            ),
            Course(
                course_id="c2",
                title="Course 2",
                description="Another " + "detailed " * 400 + "course.",
            ),
        ]
        chunks = chunk_courses(courses)
        assert len(chunks) > 1
        # Verify chunks reference correct courses
        c1_chunks = [c for c in chunks if c.course_id == "c1"]
        c2_chunks = [c for c in chunks if c.course_id == "c2"]
        assert len(c1_chunks) > 0
        assert len(c2_chunks) > 0


class TestVectorStore:
    """Test the vector store module."""

    def test_build_and_search(self, tmp_path):
        """Test building an index and searching it."""
        # Create test data
        chunks = [
            Chunk(
                "c1_0",
                "c1",
                "Course 1",
                "This course is about machine learning and AI.",
                "https://ocw.mit.edu/courses/c1/",
            ),
            Chunk(
                "c2_0",
                "c2",
                "Course 2",
                "This course covers thermodynamics and heat transfer.",
                "https://ocw.mit.edu/courses/c2/",
            ),
            Chunk(
                "c3_0",
                "c3",
                "Course 3",
                "This course is about renaissance art and sculpture.",
                "https://ocw.mit.edu/courses/c3/",
            ),
        ]

        # Manually set INDEX_PATH and META_PATH to tmp
        import config

        old_index = config.INDEX_PATH
        old_meta = config.META_PATH
        config.INDEX_PATH = tmp_path / "test.index"
        config.META_PATH = tmp_path / "test_meta.json"

        # Reload vector_store with new paths
        import importlib

        import vector_store

        importlib.reload(vector_store)
        vector_store.INDEX_PATH = config.INDEX_PATH
        vector_store.META_PATH = config.META_PATH

        # Create simple embeddings (normalized)
        np.random.seed(42)
        dim = 384
        embeddings = np.random.randn(len(chunks), dim).astype(np.float32)
        # Normalize
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        embeddings = embeddings / norms

        index = vector_store.build_index(embeddings, chunks)
        assert index.ntotal == len(chunks)

        # Load it back
        loaded = vector_store.load_index()
        assert loaded is not None
        idx2, meta2 = loaded
        assert idx2.ntotal == len(chunks)
        assert len(meta2) == len(chunks)

        # Search
        query_emb = np.random.randn(1, dim).astype(np.float32)
        query_emb = query_emb / np.linalg.norm(query_emb)
        results = vector_store.search(query_emb, idx2, meta2, k=2)
        assert len(results) <= 2

        # Restore
        config.INDEX_PATH = old_index
        config.META_PATH = old_meta
        importlib.reload(vector_store)
