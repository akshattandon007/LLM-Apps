"""DriftReporter — generates reports and alerts on drift trajectory."""

import logging

from .models import AlignmentResult, DriftRecord, DriftSeverity, SimulationConfig
from .storage import DriftStore

logger = logging.getLogger(__name__)


class DriftReporter:
    """Analyzes drift records and produces structured reports."""

    def __init__(self, config: SimulationConfig, store: DriftStore):
        self.config = config
        self.store = store

    def generate_report(
        self,
        drift_records: list[DriftRecord],
        alignment_results: list[AlignmentResult] | None = None,
    ) -> dict:
        """Generate a comprehensive drift report from records."""
        if not drift_records:
            return {"status": "no_data", "message": "No drift data recorded."}

        severe_count = sum(
            1 for r in drift_records if r.severity == DriftSeverity.SEVERE
        )
        moderate_count = sum(
            1 for r in drift_records if r.severity == DriftSeverity.MODERATE
        )
        mild_count = sum(1 for r in drift_records if r.severity == DriftSeverity.MILD)

        # Find the most divergent pair
        [r for r in drift_records if r.delta < -self.config.drift_threshold]
        worst_pair = (
            min(drift_records, key=lambda r: r.delta) if drift_records else None
        )

        # Identify groupthink (too similar)
        groupthink = [
            r for r in drift_records if r.similarity > self.config.groupthink_threshold
        ]

        avg_similarity = sum(r.similarity for r in drift_records) / len(drift_records)
        avg_delta = sum(r.delta for r in drift_records) / len(drift_records)

        report = {
            "status": "drift_detected" if severe_count > 0 else "nominal",
            "summary": {
                "total_comparisons": len(drift_records),
                "drift_events": {
                    "severe": severe_count,
                    "moderate": moderate_count,
                    "mild": mild_count,
                },
                "groupthink_events": len(groupthink),
                "avg_similarity": round(avg_similarity, 4),
                "avg_delta_from_baseline": round(avg_delta, 4),
                "threshold": self.config.drift_threshold,
                "groupthink_threshold": self.config.groupthink_threshold,
            },
            "most_divergent_pair": {
                "agents": [worst_pair.agent_a, worst_pair.agent_b],
                "similarity": worst_pair.similarity,
                "delta": worst_pair.delta,
                "severity": worst_pair.severity.value,
            }
            if worst_pair
            else None,
            "drift_timeline": [
                {
                    "round": i,
                    "pair": f"{r.agent_a}↔{r.agent_b}",
                    "similarity": r.similarity,
                    "delta": r.delta,
                    "severity": r.severity.value,
                }
                for i, r in enumerate(drift_records)
            ],
        }

        if alignment_results:
            report["alignment"] = [
                {
                    "agent": r.agent_name,
                    "similarity_to_goal": r.similarity_to_original,
                    "notes": r.divergence_notes,
                }
                for r in alignment_results
            ]

        return report

    def print_summary(self, report: dict) -> str:
        """Generate a human-readable summary from the report."""
        if report.get("status") == "no_data":
            return "No drift data recorded yet."

        s = report["summary"]
        lines = [
            "╔══════════════════════════════════════╗",
            "║      DRIFTWATCH — Drift Report       ║",
            "╚══════════════════════════════════════╝",
            "",
            f"Status: {report['status'].upper()}",
            f"Total pair comparisons: {s['total_comparisons']}",
            (
                f"Drift events: {s['drift_events']['severe']} severe, "
                f"{s['drift_events']['moderate']} moderate, {s['drift_events']['mild']} mild"
            ),
            f"Groupthink events (too similar): {s['groupthink_events']}",
            f"Average similarity: {s['avg_similarity']:.3f}",
            f"Average drift delta: {s['avg_delta_from_baseline']:.3f}",
            "",
        ]

        if report.get("most_divergent_pair"):
            d = report["most_divergent_pair"]
            lines.extend(
                [
                    "⚠ Most divergent pair:",
                    f"  {d['agents'][0]} ↔ {d['agents'][1]}",
                    f"  Similarity: {d['similarity']:.3f}",
                    f"  Delta: {d['delta']:.3f} [{d['severity']}]",
                    "",
                ]
            )

        if report.get("alignment"):
            lines.append("— Alignment Check —")
            for a in report["alignment"]:
                indicator = "✅" if a["similarity_to_goal"] > 0.7 else "⚠️"
                lines.append(
                    f"  {indicator} {a['agent']}: "
                    f"goal-sim={a['similarity_to_goal']:.3f} — {a['notes']}"
                )

        return "\n".join(lines)

    def generate_alert(self, drift_record: DriftRecord) -> str | None:
        """Generate an alert string for a single drift event that exceeds threshold."""
        if drift_record.severity in (DriftSeverity.SEVERE, DriftSeverity.MODERATE):
            direction = (
                "DIVERGING" if drift_record.delta < 0 else "CONVERGING (groupthink)"
            )
            return (
                f"[DRIFT ALERT] {drift_record.agent_a} ↔ {drift_record.agent_b} | "
                f"{direction} | similarity={drift_record.similarity:.3f} "
                f"(delta={drift_record.delta:.3f}) — {drift_record.severity.value}"
            )
        return None
