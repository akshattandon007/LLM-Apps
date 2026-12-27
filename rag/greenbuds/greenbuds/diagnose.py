"""Diagnosis engine — retrieves relevant plant care info and generates a response.

Uses the retrieved chunks to synthesize a diagnosis and treatment plan.
Supports both a template-based response generator and an optional LLM mode.
"""

from greenbuds.data import KnowledgeBase, chunk_knowledge_base
from greenbuds.embed import PlantEmbedder


class DiagnosisEngine:
    """RAG engine that retrieves plant care info and generates diagnoses."""

    def __init__(self, kb: KnowledgeBase | None = None):
        self.kb = kb
        self.embedder = PlantEmbedder()
        self._ready = False

    def load(self, kb: KnowledgeBase) -> None:
        """Load a knowledge base and build/load the search index."""
        self.kb = kb
        chunks = chunk_knowledge_base(kb)
        if not self.embedder.load_index(chunks):
            self.embedder.build_index(chunks)
        self._ready = True

    def diagnose(self, query: str, top_k: int = 5) -> dict:
        """Run a full diagnosis: search KB and generate a response.

        Args:
            query: User's description of their plant problem.
            top_k: Number of relevant chunks to retrieve.

        Returns:
            dict with keys:
                - query: original query
                - matched_plants: list of plants matched
                - matched_symptoms: list of symptoms matched
                - top_chunks: the retrieved context chunks
                - diagnosis: generated diagnosis text
                - treatment: treatment recommendations
                - prevention: prevention tips

        """
        if not self._ready or self.kb is None:
            raise RuntimeError(
                "Diagnosis engine not loaded. Call load(kb) first.",
            )

        # Retrieve relevant chunks
        results = self.embedder.search(query, k=top_k)
        chunks = [r[0] for r in results]

        # Extract matched plant names and symptoms
        matched_plants = set()
        matched_symptoms = set()
        for c in chunks:
            meta = c.get("metadata", {})
            if meta.get("plant_name"):
                matched_plants.add(meta["plant_name"])
            if meta.get("common_name"):
                matched_plants.add(meta["common_name"])
            if meta.get("symptom"):
                matched_symptoms.add(meta["symptom"])

        # Generate diagnosis from retrieved context
        diagnosis, treatment, prevention = self._generate_response(query, chunks)

        return {
            "query": query,
            "matched_plants": sorted(matched_plants),
            "matched_symptoms": sorted(matched_symptoms),
            "top_chunks": chunks,
            "diagnosis": diagnosis,
            "treatment": treatment,
            "prevention": prevention,
        }

    def _generate_response(
        self,
        query: str,
        chunks: list[dict],
    ) -> tuple[str, str, str]:
        """Generate a structured diagnosis from retrieved chunks.

        Uses template-based synthesis since it runs fully offline.
        """
        # Separate chunks by type
        plant_chunks = [
            c for c in chunks if c["metadata"].get("type") == "plant_overview"
        ]
        issue_chunks = [c for c in chunks if c["metadata"].get("type") == "issue"]
        [c for c in chunks if c["metadata"].get("type") == "general_tip"]

        # Build diagnosis from matched issues
        if issue_chunks:
            best_issue = issue_chunks[0]
            meta = best_issue["metadata"]
            causes = meta.get("causes", [])
            symptom = meta.get("symptom", "unknown issue")

            diagnosis_parts = [
                (
                    f"Based on your description, this looks like **{symptom}** "
                    f"affecting your **{meta.get('common_name', meta.get('plant_name', 'plant'))}**."
                ),
                "",
                "**Possible causes:**",
            ]
            for cause in causes:
                diagnosis_parts.append(f"- {cause}")

            # Extract treatment from chunk text
            text = best_issue["text"]
            treatment = ""
            prevention = ""
            for line in text.split("\n"):
                if line.startswith("Treatment:"):
                    treatment = line.replace("Treatment:", "").strip()
                elif line.startswith("Prevention:"):
                    prevention = line.replace("Prevention:", "").strip()

            diagnosis = "\n".join(diagnosis_parts)

            return diagnosis, treatment, prevention

        # If no specific issue matched, use plant overview
        if plant_chunks:
            plant = plant_chunks[0]
            meta = plant["metadata"]
            text = plant["text"]

            diagnosis = (
                f"Your **{meta.get('common_name', meta.get('plant_name', 'plant'))}** "
                f"matches a plant in our database. Here's its care profile:"
            )

            treatment = (
                "For a more specific diagnosis, please describe the symptoms you're seeing "
                "(e.g., yellowing leaves, brown spots, drooping)."
            )
            prevention = "Follow the care guidelines above for best results."

            return diagnosis, treatment, prevention

        # No match at all
        return (
            (
                "I couldn't find a specific match in our plant database. "
                "Try describing the plant type and the symptoms in more detail."
            ),
            "",
            "",
        )

    def list_plants(self) -> list[dict]:
        """List all plants in the knowledge base."""
        if self.kb is None:
            return []
        return [
            {
                "name": p.name,
                "common_name": p.common_name,
                "care_level": p.care_level,
            }
            for p in self.kb.plants
        ]

    def interactive_mode(self) -> None:
        """Run an interactive diagnosis session."""
        print("🌿 GreenBudds — Plant Health Q&A")
        print("=" * 40)
        print("Describe your plant's symptoms and I'll help diagnose them.")
        print("Type 'plants' to list all plants in my database.")
        print("Type 'quit' to exit.\n")

        while True:
            try:
                query = input("🌱 You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye! Happy planting 🌿")
                break

            if not query:
                continue
            if query.lower() in ("quit", "exit", "q"):
                print("Goodbye! Happy planting 🌿")
                break
            if query.lower() in ("plants", "list"):
                plants = self.list_plants()
                print(f"\n📋 Plants in database ({len(plants)}):")
                for p in plants:
                    print(f"  - {p['name']} ({p['common_name']}) [{p['care_level']}]")
                print()
                continue

            result = self.diagnose(query)
            self._print_diagnosis(result)

    def _print_diagnosis(self, result: dict) -> None:
        """Pretty-print a diagnosis result."""
        print(f"\n🔍 Diagnosis for: '{result['query']}'")
        print("-" * 40)

        if result["matched_plants"]:
            print(f"📌 Matched plants: {', '.join(result['matched_plants'])}")
        if result["matched_symptoms"]:
            print(f"📌 Matched symptoms: {', '.join(result['matched_symptoms'])}")

        print(f"\n{result['diagnosis']}")

        if result["treatment"]:
            print(f"\n💊 Treatment:\n{result['treatment']}")
        if result["prevention"]:
            print(f"\n🛡️ Prevention:\n{result['prevention']}")

        print()
