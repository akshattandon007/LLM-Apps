"""CLI entry point for errorbreak — screenshots to plain-English fix steps."""

from __future__ import annotations

import argparse
import sys

from errorbreak import __version__
from errorbreak.analyzer import (
    AnalysisResult,
    _simulate_analysis,
    analyze_image,
    analyze_text,
)
from errorbreak.config import settings


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="errorbreak",
        description="Screenshot your error, get plain-English fix steps.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"errorbreak {__version__}",
    )

    # Mutually exclusive input group
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "image",
        nargs="?",
        help="Path or URL to an error screenshot image",
    )
    group.add_argument(
        "-t",
        "--text",
        metavar="ERROR_TEXT",
        help="Paste error message text directly (no screenshot)",
    )

    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Use simulated fallback data (no API key required)",
    )

    parser.add_argument(
        "--model",
        help="Override the OpenRouter model (e.g. 'openai/gpt-4o')",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Output raw JSON instead of formatted text",
    )

    return parser


def _fmt_result(r: AnalysisResult) -> str:
    lines: list[str] = []

    # Severity badge
    severity_map = {
        "info": "INFO",
        "warning": "WARNING",
        "error": "ERROR",
        "critical": "CRITICAL",
    }
    badge = severity_map.get(r.severity, r.severity.upper())

    lines.extend(
        (
            "╔══════════════════════════════════════╗",
            f"║  ERRORBREAK  ANALYSIS  [{badge:>8}]  ║",
            "╚══════════════════════════════════════╝",
            "",
            f"  Type:        {r.error_type}",
            f"  Plain English: {r.plain_english}",
            f"  Severity:    {r.severity}",
        )
    )
    if r.source_field and r.source_field == "simulated":
        lines.append("  Source:      SIMULATED (no API key configured)")
    lines.extend(("", "  Root Cause:"))
    for line in r.root_cause.split("\n"):
        lines.append(f"    {line}")
    lines.extend(("", "  Fix Steps:"))
    for i, step in enumerate(r.fix_steps, 1):
        lines.append(f"    {i}. {step}")
    if r.code_context:
        lines.extend(("", "  Code Context:"))
        for cc_line in r.code_context.split("\n"):
            lines.append(f"    {cc_line}")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    # Override model if given
    if args.model:
        settings.model = args.model

    # Determine the input
    use_simulate = args.simulate or not settings.configured

    try:
        if use_simulate:
            result = _simulate_analysis(args.image or "demo.png")
        elif args.text:
            result = analyze_text(args.text)
        elif args.image:
            result = analyze_image(args.image)
        else:
            # No input — ask interactively
            print("errorbreak 0.1.0 — No input provided.")
            print("Usage: errorbreak <screenshot.png>")
            print('   or: errorbreak --text "Error: ..."')
            print("   or: errorbreak --simulate")
            return 0

        if args.json:
            import json as _json

            print(
                _json.dumps(
                    {
                        "error_type": result.error_type,
                        "plain_english": result.plain_english,
                        "severity": result.severity,
                        "root_cause": result.root_cause,
                        "fix_steps": result.fix_steps,
                        "code_context": result.code_context,
                        "source": result.source_field,
                    },
                    indent=2,
                )
            )
        else:
            print(_fmt_result(result))

        # Non-zero exit for critical errors so it works in CI pipelines
        if result.severity == "critical":
            return 2
        return 0

    except FileNotFoundError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    except RuntimeError as e:
        print(f"API ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
