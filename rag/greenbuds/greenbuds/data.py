"""Data loading and chunking for the plant knowledge base."""

import json
import os
from dataclasses import dataclass, field

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
KB_PATH = os.path.join(DATA_DIR, "plant_kb.json")


@dataclass
class PlantIssue:
    """A single plant health issue with symptom, causes, and treatment."""

    symptom: str
    causes: list[str]
    diagnosis_questions: list[str]
    treatment: str
    prevention: str


@dataclass
class Plant:
    """A plant species with care info and common issues."""

    id: str
    name: str
    common_name: str
    family: str
    care_level: str
    light_needs: str
    watering: str
    humidity: str
    temperature_range: str
    common_issues: list[PlantIssue]
    pests: list[str]
    toxicity: str


@dataclass
class KnowledgeBase:
    """The full plant knowledge base with general tips."""

    plants: list[Plant]
    general_tips: dict
    version: str = "1.0.0"
    sources: list[str] = field(default_factory=list)


def load_knowledge_base(path: str | None = None) -> KnowledgeBase:
    """Load the plant knowledge base from a JSON file."""
    if path is None:
        path = KB_PATH

    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Plant knowledge base not found at {path}. "
            "Ensure plant_kb.json is installed with the package.",
        )

    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    plants = []
    for p in raw.get("plants", []):
        issues = [PlantIssue(**issue) for issue in p.get("common_issues", [])]
        plants.append(
            Plant(
                id=p["id"],
                name=p["name"],
                common_name=p.get("common_name", ""),
                family=p.get("family", ""),
                care_level=p.get("care_level", ""),
                light_needs=p.get("light_needs", ""),
                watering=p.get("watering", ""),
                humidity=p.get("humidity", ""),
                temperature_range=p.get("temperature_range", ""),
                common_issues=issues,
                pests=p.get("pests", []),
                toxicity=p.get("toxicity", ""),
            )
        )

    meta = raw.get("metadata", {})
    return KnowledgeBase(
        plants=plants,
        general_tips=raw.get("general_tips", {}),
        version=meta.get("version", "1.0.0"),
        sources=meta.get("sources", []),
    )


def chunk_knowledge_base(kb: KnowledgeBase) -> list[dict]:
    """Convert the knowledge base into searchable text chunks.

    Each chunk is a dict with:
        - id: unique chunk identifier
        - text: the searchable/retrievable text
        - metadata: plant id, issue symptom, etc.
    """
    chunks = []
    chunk_id = 0

    for plant in kb.plants:
        # Plant-level chunk (care overview)
        plant_text = (
            f"Plant: {plant.name} ({plant.common_name})\n"
            f"Family: {plant.family}\n"
            f"Care Level: {plant.care_level}\n"
            f"Light Needs: {plant.light_needs}\n"
            f"Watering: {plant.watering}\n"
            f"Humidity: {plant.humidity}\n"
            f"Temperature Range: {plant.temperature_range}\n"
            f"Common Pests: {', '.join(plant.pests)}\n"
            f"Toxicity: {plant.toxicity}"
        )
        chunks.append(
            {
                "id": f"plant-{plant.id}",
                "text": plant_text,
                "metadata": {
                    "type": "plant_overview",
                    "plant_id": plant.id,
                    "plant_name": plant.name,
                    "common_name": plant.common_name,
                },
            }
        )

        # Issue-level chunks
        for issue in plant.common_issues:
            issue_text = (
                f"Plant: {plant.name} ({plant.common_name})\n"
                f"Symptom: {issue.symptom}\n"
                f"Possible Causes: {'; '.join(issue.causes)}\n"
                f"Diagnosis Questions: {'; '.join(issue.diagnosis_questions)}\n"
                f"Treatment: {issue.treatment}\n"
                f"Prevention: {issue.prevention}"
            )
            chunks.append(
                {
                    "id": f"issue-{plant.id}-{chunk_id}",
                    "text": issue_text,
                    "metadata": {
                        "type": "issue",
                        "plant_id": plant.id,
                        "plant_name": plant.name,
                        "common_name": plant.common_name,
                        "symptom": issue.symptom,
                        "causes": issue.causes,
                    },
                }
            )
            chunk_id += 1

    # General tips chunks
    for tip_key, tip_text in kb.general_tips.items():
        chunks.append(
            {
                "id": f"tip-{tip_key}",
                "text": f"General {tip_key} tip: {tip_text}",
                "metadata": {
                    "type": "general_tip",
                    "topic": tip_key,
                },
            }
        )

    return chunks
