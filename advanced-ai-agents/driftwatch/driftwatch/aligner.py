"""AlignmentChecker — prompts agents to restate shared goals and checks for interpretation drift."""

import json
import logging
import os
from typing import List, Optional

from .models import AlignmentResult, DriftRecord, DriftSeverity, SimulationConfig
from .storage import DriftStore

logger = logging.getLogger(__name__)


class AlignmentChecker:
    """Checks whether agents maintain a shared understanding of their goal.

    When drift is detected, this agent prompts each monitored agent to
    restate the shared goal in its own words, then compares interpretations
    for semantic divergence.
    """

    def __init__(self, config: SimulationConfig, store: DriftStore):
        self.config = config
        self.store = store

    def check_goal_alignment(
        self, agents: List[str], original_goal: str, recent_outputs: dict
    ) -> List[AlignmentResult]:
        """Check each agent's understanding of the shared goal.

        Args:
            agents: List of agent names to check.
            original_goal: The original shared task description.
            recent_outputs: Dict mapping agent_name -> their latest output text.

        Returns:
            List of AlignmentResult, one per agent.
        """
        results: List[AlignmentResult] = []
        for agent in agents:
            output_text = recent_outputs.get(agent, "")
            restated = self._query_restatement(agent, original_goal, output_text)
            sim = self._compute_goal_similarity(restated, original_goal)
            notes = self._generate_divergence_notes(restated, original_goal, sim)
            result = AlignmentResult(
                agent_name=agent,
                restated_goal=restated,
                similarity_to_original=round(sim, 4),
                divergence_notes=notes,
            )
            results.append(result)
            logger.info(
                "Alignment for %s: similarity=%.3f — %s",
                agent, sim, "aligned" if sim > 0.7 else "DIVERGED",
            )
        return results

    def _query_restatement(self, agent_name: str, goal: str, recent_output: str) -> str:
        """Simulate asking an agent to restate the goal.

        In production this would call the actual agent's API. Here we use
        a deterministic restatement based on extracted keywords from the
        agent's recent output.
        """
        # In a real setup, this would send prompt to the agent via LLM API.
        # For the simulation, we extract a restatement from the agent's work.
        if not recent_output:
            return f"I am working on: {goal}"
        # Extract first sentence as a simplified restatement
        first_line = recent_output.strip().split("\n")[0][:150]
        return f"Based on my analysis: {first_line}"

    def _compute_goal_similarity(self, restated: str, original: str) -> float:
        """Compute semantic similarity between restated and original goal.

        Uses a simple character-based overlap as fallback when
        sentence-transformers is not available.
        """
        try:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer(self.config.embedding_model)
            emb_a = model.encode(restated, show_progress_bar=False)
            emb_b = model.encode(original, show_progress_bar=False)
            import numpy as np
            dot = float(np.dot(emb_a, emb_b))
            na = float(np.linalg.norm(emb_a))
            nb = float(np.linalg.norm(emb_b))
            if na == 0 or nb == 0:
                return 0.0
            return dot / (na * nb)
        except ImportError:
            # Fallback: character n-gram overlap
            return self._char_overlap(restated, original)

    def _char_overlap(self, a: str, b: str) -> float:
        """Simple character n-gram overlap as similarity proxy."""
        a_grams = set(a[i:i+3] for i in range(len(a)-2))
        b_grams = set(b[i:i+3] for i in range(len(b)-2))
        if not a_grams or not b_grams:
            return 0.0
        intersection = a_grams & b_grams
        union = a_grams | b_grams
        return len(intersection) / len(union)

    def _generate_divergence_notes(self, restated: str, original: str, sim: float) -> str:
        """Generate human-readable notes about divergence."""
        if sim > 0.8:
            return "Agent is well-aligned with the original goal."
        elif sim > 0.6:
            return "Agent has a moderately different interpretation — minor drift possible."
        elif sim > 0.4:
            return "Agent interpretation diverges significantly from the original goal."
        else:
            return "CRITICAL: Agent appears to be pursuing a different objective."