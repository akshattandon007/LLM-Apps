#!/usr/bin/env python3
"""secretscope — CLI entry point and interface."""

import argparse
import sys
from pathlib import Path

from secretscope import __version__
from secretscope.scanner import (
    scan_directory,
    scan_staged,
    Finding,
)
from secretscope.reporter import report_plain, exit_code


def _resolve_target(path_str: str) -> Path:
    p = Path(path_str).resolve()
    if not p.exists():
        print(f"❌ Path not found: {p}", file=sys.stderr)
        sys.exit(2)
    return p


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="secretscope",
        description="Lightweight secret scanner — detect API keys, tokens, "
        "private keys, and high-entropy secrets before they hit your repo.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  secretscope scan .                     # scan current directory
  secretscope scan /path/to/project      # scan specific path
  secretscope scan --staged              # scan staged git changes only
  secretscope scan . --json              # JSON output for CI
  secretscope scan . --no-entropy        # skip entropy checks (faster)
  secretscope scan . --exit-code         # exit 0 only if clean""",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"secretscope v{__version__}",
    )
    sub = parser.add_subparsers(dest="command", help="Sub-command")

    # ── scan ────────────────────────────────────────────────────────
    scan_p = sub.add_parser("scan", help="Scan files/directories for secrets")
    scan_p.add_argument(
        "path",
        nargs="?",
        default=".",
        help="File or directory to scan (default: .)",
    )
    scan_p.add_argument(
        "--staged",
        action="store_true",
        help="Scan staged git diff instead of filesystem",
    )
    scan_p.add_argument(
        "--no-entropy",
        action="store_true",
        help="Disable entropy-based detection (faster, fewer false positives)",
    )
    scan_p.add_argument(
        "--json",
        action="store_true",
        help="Output in JSON format",
    )
    scan_p.add_argument(
        "--exit-code",
        action="store_true",
        help="Exit with number of critical/high findings (0 = clean)",
    )
    scan_p.add_argument(
        "--workers",
        type=int,
        default=8,
        help="Max parallel worker threads (default: 8)",
    )

    # ── list-patterns ────────────────────────────────────────────────
    list_p = sub.add_parser(
        "list-patterns",
        help="List all secret patterns secretscope can detect",
    )

    return parser


def do_list_patterns() -> None:
    """Print all detection patterns."""
    from secretscope.patterns import PATTERNS, CATEGORIES

    print("\n🔍 secretscope — detection patterns\n")
    print(f"{'Pattern':40s} {'Severity':12s} Description")
    print("-" * 90)
    for name, _regex, severity, desc in PATTERNS:
        icon, _ = CATEGORIES.get(severity, (" ", " "))
        sev_label = f"{icon} {severity}"
        print(f"{name:40s} {sev_label:12s} {desc}")
    print()


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "list-patterns":
        do_list_patterns()
        return

    if args.command != "scan":
        parser.print_help()
        sys.exit(2)

    findings: list[Finding] = []
    enable_entropy = not args.no_entropy

    if args.staged:
        findings = scan_staged(enable_entropy)
    else:
        target = _resolve_target(args.path)
        if target.is_file():
            from secretscope.scanner import scan_file

            findings = scan_file(target, enable_entropy)
        else:
            findings = scan_directory(
                target, enable_entropy, args.workers
            )

    # Filter by entropy threshold
    if args.no_entropy:
        findings = [
            f for f in findings if f.pattern_name != "High-Entropy String"
        ]

    # Deduplicate findings (same file, same line, same pattern)
    seen: set[tuple[str, int, str, str]] = set()
    unique: list[Finding] = []
    for f in findings:
        key = (f.file_path, f.line_number, f.pattern_name, f.match_text[:40])
        if key not in seen:
            seen.add(key)
            unique.append(f)
    findings = unique

    # Sort by severity then file path
    sev_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    findings.sort(key=lambda f: (sev_order.get(f.severity, 99), f.file_path, f.line_number))

    print(report_plain(findings, json_out=args.json))

    if args.exit_code:
        ec = exit_code(findings)
    else:
        ec = 0

    sys.exit(ec)


if __name__ == "__main__":
    main()