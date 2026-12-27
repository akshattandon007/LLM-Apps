#!/usr/bin/env python3
"""BillSage CLI — Multi-agent bill optimizer.

Usage:
    python -m billsage "I pay Verizon $85/month for 5G Play More"
    python -m billsage "My Comcast internet bill is $69.99 for 300Mbps"
    python -m billsage --interactive
    python -m billsage --example internet
"""

import argparse
import json

from .orchestrator import BillSageOrchestrator
from .utils import load_example_bills


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="BillSage — Multi-agent bill optimizer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            '  python -m billsage "I pay Verizon $85/mo for 5G Play More"\n'
            '  python -m billsage "My Comcast internet bill is $69.99 for 300Mbps"\n'
            "  python -m billsage --interactive\n"
            "  python -m billsage --example internet\n"
            '  python -m billsage --json "I pay $122 to Duke Energy"'
        ),
    )
    parser.add_argument("bill", nargs="?", help="Describe your bill in plain language")
    parser.add_argument(
        "--interactive", "-i", action="store_true", help="Run in interactive mode"
    )
    parser.add_argument(
        "--example",
        "-e",
        type=str,
        choices=["internet", "mobile", "electricity"],
        help="Run with a built-in example bill",
    )
    parser.add_argument(
        "--json", "-j", action="store_true", help="Output raw JSON report"
    )
    parser.add_argument("--output", "-o", type=str, help="Save report to file")
    return parser.parse_args(argv)


def run_single(
    text: str, output_json: bool = False, output_path: str | None = None
) -> str:
    """Run BillSage on a single bill description and return formatted output."""
    orchestrator = BillSageOrchestrator()
    report = orchestrator.analyze(text, output_path=output_path)

    if output_json or (output_path and output_path.endswith(".json")):
        return json.dumps(
            {
                "summary": report.summary,
                "bill": {
                    "provider": report.bill.provider,
                    "service_type": report.bill.service_type.value,
                    "monthly_cost": report.bill.monthly_cost,
                    "plan": report.bill.current_plan_name,
                },
                "savings": {
                    "current_annual": round(report.savings.current_annual, 2),
                    "max_annual_savings": round(report.savings.max_annual_savings, 2),
                    "recommendation": report.savings.recommendation,
                },
                "negotiation_script": {
                    "title": report.script.title,
                    "retention_number": report.script.provider_retention_number,
                },
                "tips": report.tips,
            },
            indent=2,
        )

    # Build formatted output
    lines = []
    lines.extend(
        (
            "=" * 60,
            f"  📋 BillSage Report — {report.bill.service_type.value.upper()}",
            "=" * 60,
            "",
            f"  Provider:     {report.bill.provider}",
            f"  Plan:         {report.bill.current_plan_name or 'Not specified'}",
            f"  Monthly Cost: ${report.bill.monthly_cost:.2f}",
            f"  Annual Cost:  ${report.savings.current_annual:.2f}",
            "",
        )
    )

    if report.savings.max_annual_savings > 0:
        lines.extend(
            (
                "  💰 SAVINGS OPPORTUNITY",
                f"     Save up to ${report.savings.max_annual_savings:.0f}/year",
                f"     (${report.savings.max_monthly_savings:.0f}/month)",
                "",
            )
        )
        if report.savings.best_alternative:
            alt = report.savings.best_alternative
            lines.extend(
                (
                    f"  🏆 Best Alternative: {alt.provider}",
                    f"     Plan: {alt.plan_name}",
                    f"     Cost: ${alt.monthly_cost:.2f}/month",
                )
            )
            if alt.speed_mbps:
                lines.append(f"     Speed: {alt.speed_mbps:.0f} Mbps")
            if alt.data_allowance_gb:
                lines.append(f"     Data: {alt.data_allowance_gb:.0f} GB")
            lines.append("")
    else:
        lines.extend(("  ✅ Your current plan is competitively priced.", ""))

    lines.extend(
        (
            "  📝 Recommendation:",
            f"     {report.savings.recommendation}",
            "",
            f"  🎯 Negotiation Script: {report.script.title}",
        )
    )
    if report.script.provider_retention_number:
        lines.append(f"     📞 Retention: {report.script.provider_retention_number}")
    lines.extend(
        (
            "",
            "     Opening:",
            f"     {report.script.opener[:120]}...",
            "",
            "     Key Points:",
        )
    )
    for i, point in enumerate(report.script.key_points[:4], 1):
        lines.append(f"     {i}. {point}")
    lines.extend(("", "  💡 Tips:"))
    for tip in report.tips[:5]:
        lines.append(f"     • {tip}")

    lines.extend(("", "=" * 60))
    return "\n".join(lines)


def run_interactive():
    """Run BillSage in interactive mode."""
    print("📋 BillSage — Multi-agent Bill Optimizer")
    print("Describe your bill in plain language.")
    print("Type 'exit' or 'quit' to stop.")
    print()

    while True:
        try:
            text = input(">> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if text.lower() in ("exit", "quit", "q"):
            break
        if not text.strip():
            continue

        print()
        print(run_single(text))
        print()


def main(argv=None):
    args = parse_args(argv)

    if args.interactive:
        run_interactive()
        return

    if args.example:
        examples = load_example_bills()
        data = examples.get(f"{args.example}_1") or examples.get(args.example)
        if data:
            text = (
                f"I pay {data['provider']} ${data['monthly']}/month for {data['plan']}"
            )
            if "speed" in data:
                text += f" with {data['speed']}Mbps"
            print(run_single(text, args.json, args.output))
        return

    if args.bill:
        print(run_single(args.bill, args.json, args.output))
        return

    # No args — print help
    print("BillSage — Multi-agent bill optimizer")
    print()
    print('Usage: python -m billsage "describe your bill"')
    print("       python -m billsage --interactive")
    print("       python -m billsage --example internet")
    print()
    print("Examples:")
    print('  python -m billsage "I pay Verizon $85/month for 5G Play More"')
    print('  python -m billsage "My Comcast internet bill is $69.99"')
    print()


if __name__ == "__main__":
    main()
