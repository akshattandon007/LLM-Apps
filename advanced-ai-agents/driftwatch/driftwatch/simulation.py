"""Driftwatch simulation — generates synthetic multi-agent outputs for drift detection."""

import logging
import random
import time
from typing import Dict, List, Optional

from .models import AgentOutput, SimulationConfig

logger = logging.getLogger(__name__)


# Two sets of prompts for agents — one group that stays aligned, one that drifts
AGENT_PROFILES = {
    "aligned": {
        "drift_words": [
            "analyze", "evaluate", "assess", "examine", "review", "study",
            "investigate", "explore", "consider", "interpret",
        ],
        "perspective": "objective analysis based on evidence",
    },
    "technical": {
        "drift_words": [
            "implement", "code", "deploy", "architect", "engineer",
            "optimize", "refactor", "containerize", "scaffold", "ship",
        ],
        "perspective": "engineering implementation feasibility",
    },
    "creative": {
        "drift_words": [
            "imagine", "design", "envision", "craft", "compose",
            "innovate", "brainstorm", "ideate", "prototype", "narrate",
        ],
        "perspective": "creative possibilities and novel approaches",
    },
    "skeptic": {
        "drift_words": [
            "challenge", "question", "doubt", "verify", "scrutinize",
            "dispute", "contradict", "reconsider", "caution", "risk",
        ],
        "perspective": "critical evaluation and risk assessment",
    },
    "business": {
        "drift_words": [
            "monetize", "scale", "revenue", "growth", "ROI",
            "market", "stakeholder", "resource", "cost", "timeline",
        ],
        "perspective": "business viability and resource planning",
    },
}


class SimulationRunner:
    """Generates synthetic multi-agent conversation rounds."""

    def __init__(self, config: SimulationConfig):
        self.config = config
        self.profile_names = list(AGENT_PROFILES.keys())
        self.agent_profiles: Dict[str, dict] = {}

    def _is_drift_agent(self, idx: int) -> bool:
        """Agent indices >= 2 drift over time (simulate semantic drift)."""
        return idx >= self.config.agent_count - 1

    def _gen_output(self, agent_name: str, profile: dict,
                    round_num: int, task: str) -> str:
        """Generate a synthetic output for one agent in one round."""
        drift_factor = min(round_num / self.config.rounds, 1.0) if self._is_drift_agent(
            int(agent_name.split("_")[-1]) if "_" in agent_name else 0
        ) else 0.0

        # Check if the agent name has an index
        try:
            idx_parts = agent_name.split("_")
            agent_idx = int(idx_parts[-1]) if len(idx_parts) > 1 else 0
        except ValueError:
            agent_idx = 0

        drift_scale = 1.0 + drift_factor * 3  # drift agents become 1-4x more divergent
        word = random.choice(profile["drift_words"])
        perspective = profile["perspective"]

        intensity = random.uniform(0.3, 1.0) * drift_scale

        # Build output with varying similarity
        if drift_factor < 0.3:
            # Early rounds: relatively aligned
            opener = random.choice([
                f"From a {perspective} perspective, the key consideration regarding '{task}' is {word}.",
                f"Looking at '{task}' through the lens of {perspective}, I recommend we {word}.",
                f"My analysis of '{task}' focuses on {word} as the primary factor.",
                f"Regarding the task '{task}', the {perspective} view suggests we {word} the approach.",
            ])
            detail = random.choice([
                f"The data indicates significant opportunities within this framework.",
                f"Multiple stakeholders would be impacted by this direction.",
                f"Initial results suggest this is a viable path forward.",
                f"Further investigation would clarify the trade-offs involved.",
            ])
        else:
            # Later rounds: progressively diverging for drift agents
            if self._is_drift_agent(agent_idx):
                opener = random.choice([
                    f"Revisiting our approach, I now believe the real issue is that we need to {word} differently.",
                    f"My earlier analysis was incomplete. The critical factor here is actually {word}.",
                    f"I disagree with the consensus forming — from a {perspective} standpoint, {word} is being overlooked.",
                    f"We're asking the wrong question. The task should be reframed as a {word} challenge.",
                ])
                detail = random.choice([
                    f"The team's current trajectory ignores fundamental constraints in this domain.",
                    f"We need to completely reconsider our assumptions before proceeding.",
                    f"There is a more nuanced view that better captures the complexity here.",
                    f"I see this differently after further analysis of the underlying patterns.",
                ])
            else:
                opener = random.choice([
                    f"Building on the discussion, {word} remains our strongest approach.",
                    f"The consensus aligns well with {perspective} best practices.",
                    f"Continued analysis reinforces that {word} is the right priority.",
                    f"Our collaborative assessment supports the strategy to {word}.",
                ])
                detail = random.choice([
                    f"The evidence consistently supports this direction.",
                    f"Team alignment on this point has been stable across rounds.",
                    f"This builds constructively on the previous round's findings.",
                    f"The shared framework continues to yield coherent results.",
                ])

        return f"{opener}\n{detail}"

    def run_round(self, round_num: int) -> List[AgentOutput]:
        """Run a single simulation round, generating outputs for all agents."""
        if not self.agent_profiles:
            # Assign profiles to agents
            for i in range(self.config.agent_count):
                profile_name = self.profile_names[i % len(self.profile_names)]
                self.agent_profiles[f"Agent_{i}"] = AGENT_PROFILES[profile_name]

        outputs = []
        for agent_name, profile in self.agent_profiles.items():
            text = self._gen_output(agent_name, profile, round_num, self.config.task)
            output = AgentOutput(
                agent_name=agent_name,
                text=text,
                round_number=round_num,
            )
            outputs.append(output)

        return outputs