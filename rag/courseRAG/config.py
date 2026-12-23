"""
Configuration for courseRAG.
"""
import os
from pathlib import Path

# Data storage
DATA_DIR = Path(os.environ.get("COURSERAG_DATA", str(Path.home() / ".courserag")))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# MIT OCW API
OCW_API_BASE = "https://ocw.mit.edu/api/v1"
OCW_COURSES_URL = f"{OCW_API_BASE}/courses"
OCW_COURSE_DETAIL_URL = f"{OCW_API_BASE}/courses/{{course_id}}"
OCW_PAGE_URL = "https://ocw.mit.edu/courses/{course_id}/"

# Fetch settings
FETCH_BATCH_SIZE = 50
FETCH_TIMEOUT = 30  # seconds
MAX_COURSES = 500  # cap for indexing speed in a demo

# Embedding model
EMBED_MODEL = "all-MiniLM-L6-v2"  # 384-dim, fast, good enough

# Vector store
INDEX_PATH = DATA_DIR / "courses.index"
META_PATH = DATA_DIR / "courses_meta.json"
CHUNK_SIZE = 300  # words per chunk
CHUNK_OVERLAP = 50  # word overlap between chunks
TOP_K = 5  # default results to return

# CLI
APP_NAME = "courseRAG"
APP_DESC = "Semantic search over MIT OpenCourseWare"
