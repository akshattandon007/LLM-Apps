"""Data models for driftwatch."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class DriftSeverity(Enum):
    NONE = "none"
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"


@dataclass
class AgentOutput:
    """A single output sample from one agent at a point in time."""

    agent_name: str
    text: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    round_number: int = 0


@dataclass
class DriftRecord:
    """Record of a drift detection event between two agents."""

    agent_a: str
    agent_b: str
    similarity: float
    similarity_baseline: float
    delta: float  # negative = divergence, positive = convergence
    timestamp: datetime = field(default_factory=datetime.utcnow)
    severity: DriftSeverity = DriftSeverity.NONE
    alignment_notes: Optional[str] = None


@dataclass
class AlignmentResult:
    """Result of an alignment check — agents restating shared goal."""

    agent_name: str
    restated_goal: str
    similarity_to_original: float  # 0–1
    divergence_notes: str = ""


@dataclass
class SimulationConfig:
    """Configuration for a driftwatch simulation run."""

    agent_count: int = 3
    rounds: int = 5
    task: str = ""
    drift_threshold: float = 0.30  # max allowed cosine similarity drop
    groupthink_threshold: float = 0.95  # min allowed similarity (too similar)
    llm_model: str = "gpt-4o-mini"  # default LLM for alignment checks
    embedding_model: str = "all-MiniLM-L6-v2"  # sentence-transformers model
    output_dir: str = "./driftwatch_output"