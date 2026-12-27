"""SpoilerGuardAgent — Makes final safety judgments and redacts spoilers.

Responsibilities:
- Classify each scanner finding as safe/mild/major
- Redact major spoilers from text
- Add spoiler warnings for mild spoilers
- Produce a human-readable redaction report
"""


class SpoilerGuardAgent:
    """Decision agent that applies redactions based on scanner findings."""

    # Patterns that escalate severity
    MAJOR_KEYWORDS = [  # ruff: ignore[mutable-class-default] — class constant, not mutated  # noqa: RUF012
        "dies",
        "died",
        "dead",
        "death",
        "killed",
        "kills",
        "killing",
        "murder",
        "murdered",
        "murders",
        "betray",
        "betrayed",
        "betrayal",
        "finale",
        "final episode",
        "twist",
        "reveal",
        "surprise ending",
        "tragic",
        "shocking",
        "unexpected death",
        "kills off",
    ]

    def __init__(self, strictness: str = "normal"):
        """Args:
        strictness: "relaxed" (only redact major plot points),
                    "normal" (redact episode titles + major character spoilers),
                    "strict" (redact all character mentions from unwatched content).

        """
        self.strictness = strictness

    def classify(self, findings: list[dict]) -> list[dict]:
        """Final classification pass on scanner findings.

        Can upgrade mild -> major based on context, or downgrade major -> mild
        based on strictness setting.
        """
        classified = []
        for f in findings:
            severity = f.get("severity", "mild")
            context = f.get("context", "")
            context_lower = context.lower()

            # Upgrade mild character mentions if death keywords nearby
            if severity == "mild" and f["type"] == "character":
                for kw in self.MAJOR_KEYWORDS:
                    if kw in context_lower:
                        severity = "major"
                        break

            # Apply strictness
            if self.strictness == "relaxed" and severity == "mild":
                # Skip mild in relaxed mode
                continue

            if self.strictness == "strict" and severity == "mild":
                # Upgrade mild to major in strict mode
                severity = "major"

            classified.append({**f, "severity": severity})

        return classified

    def redact(self, text: str, findings: list[dict]) -> tuple[str, list[dict]]:
        """Apply redactions to text.

        Args:
            text: Original text.
            findings: Classified findings from classify().

        Returns:
            (redacted_text, redaction_report)
            redaction_report is a list of dicts with what was redacted.

        """
        redacted = text
        report = []

        # Process major spoilers first (replace whole sentence)
        major_findings = [f for f in findings if f["severity"] == "major"]
        for f in major_findings:
            show = f["show"]
            match = f["match"]
            context = f.get("context", "")

            if context and context in redacted:
                replacement = (
                    f"\n[🚨 SPOILER REDACTED — {show}]\n"
                    f"⚠️  This section contains spoilers for {show}.\n"
                    f"    Skipped {len(context.split())} words.\n"
                )
                redacted = redacted.replace(context, replacement, 1)
                report.append(
                    {
                        "type": f["type"],
                        "show": show,
                        "match": match,
                        "severity": "major",
                        "removed": context[:100],
                    }
                )
            elif match and match in redacted:
                # Fallback: just redact the match
                replacement = f"[SPOILER REDACTED — {show}]"
                redacted = redacted.replace(match, replacement, 1)
                report.append(
                    {
                        "type": f["type"],
                        "show": show,
                        "match": match,
                        "severity": "major",
                        "removed": match[:100],
                    }
                )

        # Process mild spoilers (add warning banner)
        mild_findings = [f for f in findings if f["severity"] == "mild"]
        for f in mild_findings:
            show = f["show"]
            match = f["match"]
            context = f.get("context", "")

            if context and context in redacted:
                # Add spoiler warning above the paragraph
                warning = f"\n[⚠️ SPOILER WARNING — may contain {show} references]\n"
                redacted = redacted.replace(context, warning + context, 1)
                report.append(
                    {
                        "type": f["type"],
                        "show": show,
                        "match": match,
                        "severity": "mild",
                        "removed": None,  # Not removed, just warned
                    }
                )

        return redacted, report

    def generate_report_text(self, report: list[dict]) -> str:
        """Generate a human-readable redaction report."""
        if not report:
            return "✅ No spoilers detected — text is safe to read!"

        lines = ["📋 Spoiler Analysis Report:\n"]

        major = [r for r in report if r["severity"] == "major"]
        mild = [r for r in report if r["severity"] == "mild"]

        if major:
            lines.append(f"🔴 {len(major)} Major Spoiler(s) Redacted:")
            for r in major:
                lines.append(f'   • {r["show"]} ({r["type"]}): "{r["match"][:60]}"')

        if mild:
            lines.append(f"🟡 {len(mild)} Mild Spoiler(s) — Warning Added:")
            for r in mild:
                lines.append(f'   • {r["show"]} ({r["type"]}): "{r["match"][:60]}"')

        lines.append("\n💡 Tip: Add more shows with 'spoilerfree add <show-name>'")
        return "\n".join(lines)

    def get_severity_counts(self, findings: list[dict]) -> dict:
        """Count findings by severity."""
        counts = {"major": 0, "mild": 0, "total": len(findings)}
        for f in findings:
            sev = f.get("severity", "mild")
            if sev in counts:
                counts[sev] += 1
        return counts
