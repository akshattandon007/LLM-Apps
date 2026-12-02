"""Report formatting for secretscope findings."""

import json
import sys
from collections import Counter
from typing import Optional

from secretscope.scanner import Finding
from secretscope.patterns import classify, CATEGORIES


def report_plain(findings: list[Finding], json_out: bool = False) -> str:
    """Produce a human-readable or JSON report from *findings*."""
    if json_out:
        return json.dumps(
            [f.to_dict() for f in findings], indent=2
        )

    if not findings:
        return "✅ No secrets detected. ✨"

    lines: list[str] = []
    # Summary header
    sev_counter: Counter = Counter()
    pattern_counter: Counter = Counter()
    file_counter: Counter = Counter()

    for f in findings:
        sev_counter[f.severity] += 1
        pattern_counter[f.pattern_name] += 1
        file_counter[f.file_path] += 1

    lines.append("")
    lines.append("╔══════════════════════════════════════════╗")
    lines.append("║   🔒  secretscope — scan results         ║")
    lines.append("╚══════════════════════════════════════════╝")
    lines.append("")

    # Severity summary
    lines.append("  Severity breakdown:")
    for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        count = sev_counter.get(sev, 0)
        if count > 0:
            icon, label = CATEGORIES.get(sev, ("⚪", sev))
            lines.append(f"    {icon} {label}: {count}")
    lines.append(f"  📁 Files affected: {len(file_counter)}")
    lines.append("")

    # Pattern summary
    lines.append("  Pattern breakdown:")
    for pname, count in pattern_counter.most_common():
        lines.append(f"    • {pname}: {count}")
    lines.append("")

    # Detailed findings grouped by file
    lines.append("  ── Detailed findings ──")
    lines.append("")

    by_file: dict[str, list[Finding]] = {}
    for f in findings:
        by_file.setdefault(f.file_path, []).append(f)

    for filepath, file_findings in sorted(by_file.items()):
        icon, _ = CATEGORIES.get(
            max(f.severity for f in file_findings), ("⚪", "")
        )
        lines.append(f"  {icon} {filepath}")
        for f in file_findings:
            sev_icon, _ = CATEGORIES.get(f.severity, ("⚪", ""))
            location = f"L{f.line_number}" if f.line_number else ""
            lines.append(
                f"    {sev_icon} {f.pattern_name}  {location}"
            )
            # Show match preview
            preview = f.match_text[:72]
            lines.append(f"       Match: {preview}")
            if f.description:
                lines.append(f"       {f.description}")
            lines.append("")

    lines.append(
        "  ──────────────────────────────────────────────"
    )
    if sev_counter.get("CRITICAL", 0) > 0:
        lines.append(
            "  🚨 CRITICAL secrets found — rotate them immediately!"
        )
    if sev_counter.get("HIGH", 0) > 0:
        lines.append(
            "  ⚠️  High-severity secrets found — rotate and remove."
        )
    lines.append("")
    return "\n".join(lines)


def exit_code(findings: list[Finding]) -> int:
    """Return exit code based on findings severity."""
    for f in findings:
        if f.severity in ("CRITICAL", "HIGH"):
            return len([x for x in findings if x.severity in ("CRITICAL", "HIGH")])
    if findings:
        return 1  # non-zero for findings, even LOW/MEDIUM
    return 0