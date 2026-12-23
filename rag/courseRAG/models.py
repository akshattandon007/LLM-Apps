"""
Data models for courseRAG.
"""
from dataclasses import dataclass, field, asdict
from typing import List, Optional


@dataclass
class Course:
    """Represents an MIT OCW course."""
    course_id: str
    title: str
    description: str
    department: str = ""
    instructors: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    level: str = ""  # undergraduate, graduate, both
    url: str = ""

    def full_text(self) -> str:
        """Combine all text fields for embedding."""
        parts = [
            f"Course: {self.title}",
            f"Department: {self.department}",
            f"Level: {self.level}",
            f"Description: {self.description}",
            f"Instructors: {', '.join(self.instructors)}" if self.instructors else "",
            f"Topics: {', '.join(self.topics)}" if self.topics else "",
        ]
        return "\n".join(p for p in parts if p)


@dataclass
class Chunk:
    """A chunk of course text with its embedding metadata."""
    chunk_id: str  # course_id + index
    course_id: str
    title: str
    text: str
    url: str


@dataclass
class SearchResult:
    """A single search hit."""
    course_id: str
    title: str
    chunk_text: str
    url: str
    score: float
    department: str = ""
    level: str = ""
