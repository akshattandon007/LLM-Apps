#!/usr/bin/env python3
"""driftwatch CLI — semantic drift monitor for multi-agent conversations."""

import argparse
import logging
import os
import sys

from driftwatch import __version__
from driftwatch.aligner import AlignmentChecker
from driftwatch.models import SimulationConfig
from driftwatch.reporter import DriftReporter
from driftwatch.scanner import DriftScanner
from driftwatch.simulation import SimulationRunner
from driftwatch.storage import DriftStore

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def cmd_simulate(args):
    """Run a multi-agent conversation simulation with drift detection."""
    config = SimulationConfig(
        agent_count=args.agents,
        rounds=args.rounds,
        task=args.task,
        drift_threshold=args.drift_threshold,
        groupthink_threshold=args.groupthink_threshold,
        embedding_model=args.embedding_model,
        output_dir=args.output_dir,
    )

    os.makedirs(config.output_dir, exist_ok=True)
    db_path = os.path.join(config.output_dir, "driftwatch.db")
    store = DriftStore(db_path)
    scanner = DriftScanner(config, store)
    aligner = AlignmentChecker(config, store)
    reporter = DriftReporter(config, store)

    runner = SimulationRunner(config)

    print(f"\n🔬 Driftwatch v{__version__} — Simulation Mode")
    print(f"   Task: {config.task}")
    print(f"   Agents: {config.agent_count} × {config.rounds} rounds")
    print(f"   Drift threshold: Δ{config.drift_threshold}")
    print(f"   Groupthink threshold: >{config.groupthink_threshold}")
    print(f"   DB: {db_path}\n")

    all_drift_records = []

    for round_num in range(1, config.rounds + 1):
        print(f"─── Round {round_num}/{config.rounds} ───")

        # 1. Run simulation
        outputs = runner.run_round(round_num)
        for out in outputs:
            print(f"  {out.agent_name}: {out.text[:80]}...")

        # 2. Scan each output
        for out in outputs:
            scanner.scan_output(out)

        # 3. Check pairwise drift
        records = scanner.check_pairs(round_num)
        all_drift_records.extend(records)

        for rec in records:
            alert = reporter.generate_alert(rec)
            if alert:
                print(f"  ⚠ {alert}")

        print()

    # 4. Generate final report
    recent_outputs = {}
    for agent_name in store.get_all_agents():
        outputs = store.get_recent_outputs(agent_name, limit=1)
        if outputs:
            recent_outputs[agent_name] = outputs[0].text

    alignment_results = aligner.check_goal_alignment(
        list(recent_outputs.keys()),
        config.task,
        recent_outputs,
    )

    report = reporter.generate_report(all_drift_records, alignment_results)
    summary = reporter.print_summary(report)
    print(summary)

    # Save report to file
    report_path = os.path.join(config.output_dir, "drift_report.json")
    import json

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\n📄 Full report saved: {report_path}")

    store.close()
    return 0 if report.get("status") != "drift_detected" else 1


def cmd_history(args):
    """View historical drift data from a previous run."""
    db_path = args.db or "driftwatch_output/driftwatch.db"
    if not os.path.exists(db_path):
        print(f"❌ DB not found: {db_path}")
        return 1

    config = SimulationConfig(output_dir=os.path.dirname(db_path))
    store = DriftStore(db_path)
    reporter = DriftReporter(config, store)

    records = store.get_recent_drift(limit=args.limit)
    if not records:
        print("No drift records found.")
        return 0

    report = reporter.generate_report(records)
    print(reporter.print_summary(report))
    store.close()
    return 0


def cmd_agents(args):
    """List tracked agents from a previous run."""
    db_path = args.db or "driftwatch_output/driftwatch.db"
    if not os.path.exists(db_path):
        print(f"❌ DB not found: {db_path}")
        return 1

    store = DriftStore(db_path)
    agents = store.get_all_agents()
    if agents:
        print(f"Tracked agents ({len(agents)}):")
        for a in agents:
            outputs = store.get_recent_outputs(a, limit=1)
            round_n = outputs[0].round_number if outputs else "?"
            print(f"  • {a} (last output: round {round_n})")
    else:
        print("No agents tracked.")
    store.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="driftwatch",
        description="Real-time semantic drift monitor for multi-agent conversations",
        epilog="Example: driftwatch simulate --agents 3 --task 'design a recommendation system'",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable debug logging"
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # simulate
    sim = sub.add_parser(
        "simulate", help="Run a multi-agent simulation with drift detection"
    )
    sim.add_argument(
        "--agents", type=int, default=3, help="Number of agents (default: 3)"
    )
    sim.add_argument(
        "--rounds",
        type=int,
        default=5,
        help="Number of conversation rounds (default: 5)",
    )
    sim.add_argument(
        "--task",
        type=str,
        default="analyze the current market trends for AI adoption",
        help="The shared task for agents to work on",
    )
    sim.add_argument(
        "--drift-threshold",
        type=float,
        default=0.30,
        help="Max allowed similarity delta before alert (default: 0.30)",
    )
    sim.add_argument(
        "--groupthink-threshold",
        type=float,
        default=0.95,
        help="Min similarity before flagging groupthink (default: 0.95)",
    )
    sim.add_argument(
        "--embedding-model",
        type=str,
        default="all-MiniLM-L6-v2",
        help="Sentence-transformers model name (default: all-MiniLM-L6-v2)",
    )
    sim.add_argument(
        "--output-dir",
        type=str,
        default="driftwatch_output",
        help="Output directory for DB and reports",
    )
    sim.set_defaults(func=cmd_simulate)

    # history
    hist = sub.add_parser(
        "history", help="View historical drift data from a previous run"
    )
    hist.add_argument("--db", type=str, default=None, help="Path to driftwatch.db")
    hist.add_argument("--limit", type=int, default=100, help="Max records to show")
    hist.set_defaults(func=cmd_history)

    # agents
    ag = sub.add_parser("agents", help="List tracked agents from a previous run")
    ag.add_argument("--db", type=str, default=None, help="Path to driftwatch.db")
    ag.set_defaults(func=cmd_agents)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(args.verbose)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\nInterrupted.")
        return 130
    except Exception as e:
        logger.exception("Fatal error: %s", e)  # ruff: ignore[redundant-exception-in-logging-message]  # noqa: TRY401
        print(f"❌ Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
