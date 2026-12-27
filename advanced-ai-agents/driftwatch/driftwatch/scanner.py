"""DriftScanner — embeds agent outputs and computes pairwise similarity."""

import logging

import numpy as np

from .models import AgentOutput, DriftRecord, DriftSeverity, SimulationConfig
from .storage import DriftStore

logger = logging.getLogger(__name__)


class DriftScanner:
    """Scans agent outputs, embeds them, and computes pairwise drift metrics.

    Uses sentence-transformers to create embeddings for each agent's output,
    then computes cosine similarity between every pair. Tracks a running
    baseline and flags significant deviation.
    """

    def __init__(self, config: SimulationConfig, store: DriftStore):
        self.config = config
        self.store = store
        self._encoder = None
        self._embed_cache: dict[str, np.ndarray] = {}  # agent_name -> latest embedding

    def _load_encoder(self):
        """Lazy-load the sentence-transformers model."""
        if self._encoder is not None:
            return self._encoder
        try:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading embedding model: %s", self.config.embedding_model)
            self._encoder = SentenceTransformer(self.config.embedding_model)
        except ImportError:
            logger.warning(
                "sentence-transformers not installed; falling back to simple TF-IDF-like char n-gram embedding",
            )
            self._encoder = None
        return self._encoder

    def _embed(self, text: str) -> np.ndarray:
        """Embed a text string into a vector."""
        encoder = self._load_encoder()
        if encoder is not None:
            return encoder.encode(text, show_progress_bar=False)
        # Fallback: simple char n-gram hash embedding (bag-of-chars)
        return self._fallback_embed(text)

    def _fallback_embed(self, text: str, dim: int = 384) -> np.ndarray:
        """Simple deterministic embedding based on character n-gram frequencies.

        Used when sentence-transformers is unavailable.
        """
        vec = np.zeros(dim, dtype=np.float32)
        for ch in text:
            idx = hash(ch) % dim
            vec[idx] += 1.0
        # Normalize
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm
        return vec

    def cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Compute cosine similarity between two vectors."""
        if a.shape != b.shape:
            return 0.0
        dot = float(np.dot(a, b))
        na = float(np.linalg.norm(a))
        nb = float(np.linalg.norm(b))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)

    def scan_output(self, output: AgentOutput) -> None:
        """Process one agent output: embed, cache, compare with peers."""
        self.store.save_output(output)
        self._embed_cache[output.agent_name] = self._embed(output.text)

    def check_pairs(self, current_round: int) -> list[DriftRecord]:
        """Compare all cached embeddings pairwise and generate drift records."""
        agents = list(self._embed_cache.keys())
        records: list[DriftRecord] = []

        if len(agents) < 2:
            return records

        for i in range(len(agents)):
            for j in range(i + 1, len(agents)):
                a, b = agents[i], agents[j]
                sim = self.cosine_similarity(self._embed_cache[a], self._embed_cache[b])
                baseline = self.store.get_baseline_similarity(a, b)
                if baseline is None:
                    baseline = sim  # first measurement becomes baseline

                delta = sim - baseline  # negative = divergence
                severity = self._classify_severity(delta, sim)

                record = DriftRecord(
                    agent_a=a,
                    agent_b=b,
                    similarity=round(sim, 4),
                    similarity_baseline=round(baseline, 4),
                    delta=round(delta, 4),
                    severity=severity,
                )
                self.store.save_drift(record)
                records.append(record)

                logger.debug(
                    "Drift %s↔%s: sim=%.3f baseline=%.3f delta=%.3f [%s]",
                    a,
                    b,
                    sim,
                    baseline,
                    delta,
                    severity.value,
                )

        return records

    def _classify_severity(self, delta: float, similarity: float) -> DriftSeverity:
        """Classify drift severity based on delta from baseline and absolute similarity."""
        # Too similar = groupthink
        if similarity > self.config.groupthink_threshold:
            return DriftSeverity.MILD if delta <= 0 else DriftSeverity.MODERATE

        # Divergence
        abs_delta = abs(delta)
        if abs_delta < self.config.drift_threshold * 0.3:
            return DriftSeverity.NONE
        if abs_delta < self.config.drift_threshold * 0.6:
            return DriftSeverity.MILD
        if abs_delta < self.config.drift_threshold:
            return DriftSeverity.MODERATE
        return DriftSeverity.SEVERE
