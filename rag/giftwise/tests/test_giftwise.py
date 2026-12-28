"""Tests for GiftWise — personal gift recommendation RAG."""

import os
import tempfile
from pathlib import Path

# Override config paths before importing giftwise modules
os.environ["GIFTWISE_NOTES_DIR"] = "/tmp/giftwise_test_notes"
os.environ["GIFTWISE_CHROMA_DIR"] = "/tmp/giftwise_test_chroma"


def setup_module():
    """Create test notes directory."""
    Path("/tmp/giftwise_test_notes").mkdir(parents=True, exist_ok=True)


def teardown_module():
    """Clean up test directories."""
    import shutil
    for d in ["/tmp/giftwise_test_notes", "/tmp/giftwise_test_chroma"]:
        if Path(d).exists():
            shutil.rmtree(d)


class TestCLI:
    def test_init_creates_notes_dir(self):
        from giftwise.cli import main
        # Run init
        rc = main(["init"])
        assert rc == 0
        assert Path("/tmp/giftwise_test_notes").exists()
        assert (Path("/tmp/giftwise_test_notes") / "alice.txt").exists()
        assert (Path("/tmp/giftwise_test_notes") / "bob.txt").exists()

    def test_add_creates_note_file(self):
        from giftwise.cli import main
        rc = main(["add", "testperson", "Loves: hiking, photography"])
        assert rc == 0
        fpath = Path("/tmp/giftwise_test_notes") / "testperson.txt"
        assert fpath.exists()
        content = fpath.read_text().strip()
        assert "Loves: hiking" in content

    def test_add_appends_to_existing(self):
        from giftwise.cli import main
        rc = main(["add", "testperson", "Birthday: June 1"])
        assert rc == 0
        fpath = Path("/tmp/giftwise_test_notes") / "testperson.txt"
        content = fpath.read_text().strip()
        assert "Loves: hiking" in content
        assert "Birthday: June 1" in content

    def test_list_shows_people(self):
        from giftwise.cli import main
        rc = main(["list"])
        assert rc == 0

    def test_show_person(self):
        from giftwise.cli import main
        rc = main(["show", "testperson"])
        assert rc == 0

    def test_show_missing_person(self):
        from giftwise.cli import main
        rc = main(["show", "nonexistent"])
        assert rc == 1

    def test_index_works(self):
        """Test indexing — requires sentence-transformers and chromadb."""
        from giftwise.cli import main
        rc = main(["index"])
        assert rc == 0

    def test_ask_no_llm(self):
        """Test retrieval without LLM generation."""
        from giftwise.cli import main
        rc = main(["ask", "--no-llm", "what should I get for testperson?"])
        assert rc == 0

    def test_ask_person_filter(self):
        """Test retrieval filtered by person."""
        from giftwise.cli import main
        rc = main(["ask", "--no-llm", "--person", "testperson", "gift ideas"])
        assert rc == 0
