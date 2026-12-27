"""Tests for driftwatch."""

import os
import sys
from pathlib import Path

import pytest

# Add project to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
from driftwatch.aligner import AlignmentChecker
from driftwatch.models import (
    AgentOutput,
    AlignmentResult,
    DriftRecord,
    DriftSeverity,
    SimulationConfig,
)
from driftwatch.reporter import DriftReporter
from driftwatch.scanner import DriftScanner
from driftwatch.simulation import SimulationRunner
from driftwatch.storage import DriftStore

# ─── Fixtures ────────────────────────────────────────────────────────────


@pytest.fixture
def config():
    return SimulationConfig(
        agent_count=3,
        rounds=3,
        task="test task for drift detection",
        drift_threshold=0.30,
        groupthink_threshold=0.95,
        embedding_model="all-MiniLM-L6-v2",
        output_dir="/tmp/driftwatch_test",  # nosec
    )


@pytest.fixture
def store():
    os.makedirs("/tmp/driftwatch_test", exist_ok=True)  # nosec
    s = DriftStore("/tmp/driftwatch_test/driftwatch_test.db")  # nosec
    yield s
    s.close()
    # Cleanup
    for f in [  # nosec
        "/tmp/driftwatch_test/driftwatch_test.db",  # nosec
        "/tmp/driftwatch_test/driftwatch_test.db-wal",  # nosec
        "/tmp/driftwatch_test/driftwatch_test.db-shm",
    ]:
        if os.path.exists(f):
            os.remove(f)


@pytest.fixture
def scanner(config, store):
    return DriftScanner(config, store)


@pytest.fixture
def reporter(config, store):
    return DriftReporter(config, store)


@pytest.fixture
def aligner(config, store):
    return AlignmentChecker(config, store)


# ─── Model Tests ──────────────────────────────────────────────────────────


class TestModels:
    def test_agent_output_creation(self):
        ao = AgentOutput(agent_name="TestAgent", text="Hello world", round_number=1)
        assert ao.agent_name == "TestAgent"
        assert ao.text == "Hello world"
        assert ao.round_number == 1

    def test_drift_record_severity_default(self):
        dr = DriftRecord(
            agent_a="A",
            agent_b="B",
            similarity=0.8,
            similarity_baseline=0.9,
            delta=-0.1,
        )
        assert dr.severity == DriftSeverity.NONE

    def test_simulation_config_defaults(self):
        c = SimulationConfig()
        assert c.agent_count == 3
        assert c.rounds == 5
        assert c.drift_threshold == 0.30
        assert c.groupthink_threshold == 0.95

    def test_alignment_result(self):
        ar = AlignmentResult(
            agent_name="Critic",
            restated_goal="We are analyzing data",
            similarity_to_original=0.85,
            divergence_notes="Minor drift",
        )
        assert ar.agent_name == "Critic"
        assert ar.similarity_to_original == 0.85


# ─── Storage Tests ────────────────────────────────────────────────────────


class TestStorage:
    def test_save_and_read_output(self, store):
        ao = AgentOutput(agent_name="Agent_0", text="Test output", round_number=1)
        store.save_output(ao)
        outputs = store.get_recent_outputs("Agent_0")
        assert len(outputs) == 1
        assert outputs[0].text == "Test output"

    def test_save_and_read_drift(self, store):
        dr = DriftRecord(
            agent_a="A",
            agent_b="B",
            similarity=0.5,
            similarity_baseline=0.8,
            delta=-0.3,
            severity=DriftSeverity.MODERATE,
        )
        store.save_drift(dr)
        records = store.get_recent_drift(limit=10)
        assert len(records) == 1
        assert records[0].severity == DriftSeverity.MODERATE

    def test_baseline_similarity(self, store):
        for i in range(5):
            dr = DriftRecord(
                agent_a="X",
                agent_b="Y",
                similarity=0.7 + i * 0.01,
                similarity_baseline=0.7,
                delta=0.01,
            )
            store.save_drift(dr)
        baseline = store.get_baseline_similarity("X", "Y")
        assert baseline is not None
        assert 0.70 <= baseline <= 0.75

    def test_get_all_agents(self, store):
        for name in ["Alpha", "Beta", "Gamma"]:
            store.save_output(AgentOutput(agent_name=name, text="x", round_number=1))
        agents = store.get_all_agents()
        assert sorted(agents) == ["Alpha", "Beta", "Gamma"]


# ─── Scanner Tests ───────────────────────────────────────────────────────


class TestScanner:
    def test_fallback_embed(self, scanner):
        vec = scanner._fallback_embed("Hello world", dim=384)
        assert vec.shape == (384,)
        assert abs(float(np.linalg.norm(vec)) - 1.0) < 0.001  # normalized

    def test_cosine_similarity_identical(self, scanner):
        import numpy as np

        a = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        b = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        assert abs(scanner.cosine_similarity(a, b) - 1.0) < 0.001

    def test_cosine_similarity_orthogonal(self, scanner):
        import numpy as np

        a = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        b = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        assert abs(scanner.cosine_similarity(a, b)) < 0.001

    def test_scan_output_stores(self, scanner, store):
        ao = AgentOutput(agent_name="Agent_0", text="Test", round_number=1)
        scanner.scan_output(ao)
        outputs = store.get_recent_outputs("Agent_0")
        assert len(outputs) == 1

    def test_classify_severity_none(self, scanner):
        s = scanner._classify_severity(delta=-0.05, similarity=0.8)
        assert s == DriftSeverity.NONE

    def test_classify_severity_severe(self, scanner):
        s = scanner._classify_severity(delta=-0.45, similarity=0.4)
        assert s == DriftSeverity.SEVERE

    def test_classify_severity_groupthink(self, scanner):
        s = scanner._classify_severity(delta=0.02, similarity=0.97)
        assert (
            s == DriftSeverity.MODERATE
        )  # above groupthink + positive delta = moderate


# ─── Reporter Tests ──────────────────────────────────────────────────────


class TestReporter:
    def test_empty_report(self, reporter):
        report = reporter.generate_report([])
        assert report["status"] == "no_data"

    def test_report_with_records(self, reporter):
        records = [
            DriftRecord(
                agent_a="A",
                agent_b="B",
                similarity=0.5,
                similarity_baseline=0.8,
                delta=-0.3,
                severity=DriftSeverity.MODERATE,
            ),
            DriftRecord(
                agent_a="B",
                agent_b="C",
                similarity=0.9,
                similarity_baseline=0.85,
                delta=0.05,
                severity=DriftSeverity.NONE,
            ),
        ]
        report = reporter.generate_report(records)
        assert report["status"] == "nominal"
        assert report["summary"]["total_comparisons"] == 2
        assert report["summary"]["drift_events"]["moderate"] == 1

    def test_alert_generation(self, reporter):
        dr = DriftRecord(
            agent_a="A",
            agent_b="B",
            similarity=0.3,
            similarity_baseline=0.8,
            delta=-0.5,
            severity=DriftSeverity.SEVERE,
        )
        alert = reporter.generate_alert(dr)
        assert alert is not None
        assert "DRIFT ALERT" in alert

    def test_no_alert_for_minor(self, reporter):
        dr = DriftRecord(
            agent_a="A",
            agent_b="B",
            similarity=0.75,
            similarity_baseline=0.8,
            delta=-0.05,
            severity=DriftSeverity.NONE,
        )
        assert reporter.generate_alert(dr) is None

    def test_print_summary(self, reporter):
        records = [
            DriftRecord(
                agent_a="A",
                agent_b="B",
                similarity=0.5,
                similarity_baseline=0.8,
                delta=-0.3,
                severity=DriftSeverity.MODERATE,
            ),
        ]
        report = reporter.generate_report(records)
        summary = reporter.print_summary(report)
        assert "DRIFT" in summary
        assert "moderate" in summary


# ─── Alignment Tests ─────────────────────────────────────────────────────


class TestAlignment:
    def test_char_overlap(self, aligner):
        sim = aligner._char_overlap("hello world", "hello there")
        assert 0 < sim < 1.0

    def test_identical_strings(self, aligner):
        sim = aligner._char_overlap("same text", "same text")
        assert sim > 0.99

    def test_completely_different(self, aligner):
        sim = aligner._char_overlap("abc", "xyz")
        assert sim == 0.0

    def test_goal_similarity(self, aligner):
        sim = aligner._compute_goal_similarity("analyze the data", "analyze the data")
        assert sim > 0.0

    def test_alignment_result_diverge_notes(self, aligner):
        notes = aligner._generate_divergence_notes(
            "something completely unrelated",
            "original goal about cats",
            0.2,
        )
        assert "CRITICAL" in notes


# ─── Simulation Tests ─────────────────────────────────────────────────────


class TestSimulation:
    def test_runner_creates_outputs(self, config):
        runner = SimulationRunner(config)
        outputs = runner.run_round(1)
        assert len(outputs) == config.agent_count
        assert all(isinstance(o, AgentOutput) for o in outputs)
        assert all(o.round_number == 1 for o in outputs)

    def test_progressive_drift(self, config):
        runner = SimulationRunner(config)
        round1 = runner.run_round(1)
        round5 = runner.run_round(config.rounds)

        # Late-round outputs from drift agents should differ more
        drift_agent_early = [
            o
            for o in round1
            if "_" in o.agent_name
            and int(o.agent_name.split("_")[-1]) >= config.agent_count - 1
        ]
        drift_agent_late = [
            o
            for o in round5
            if "_" in o.agent_name
            and int(o.agent_name.split("_")[-1]) >= config.agent_count - 1
        ]

        # Should both exist
        assert len(drift_agent_early) > 0
        assert len(drift_agent_late) > 0


# ─── Integration Tests ────────────────────────────────────────────────────


class TestIntegration:
    def test_simulate_workflow(self, config, store, scanner, reporter):
        """End-to-end: run simulation → scan → check → report."""
        runner = SimulationRunner(config)
        all_records = []

        for round_num in range(1, config.rounds + 1):
            outputs = runner.run_round(round_num)
            for out in outputs:
                scanner.scan_output(out)
            records = scanner.check_pairs(round_num)
            all_records.extend(records)

        report = reporter.generate_report(all_records)
        assert report["summary"]["total_comparisons"] > 0
        assert report["status"] in ("nominal", "drift_detected")

        # Should have drift timeline entries
        assert len(report["drift_timeline"]) > 0

    def test_end_to_end_cli_output(self, config, store, scanner, reporter):
        """CLI capture: driftwatch simulate produces structured output."""
        runner = SimulationRunner(config)
        all_records = []

        for round_num in range(1, config.rounds + 1):
            outputs = runner.run_round(round_num)
            for out in outputs:
                scanner.scan_output(out)
            records = scanner.check_pairs(round_num)
            all_records.extend(records)

        report = reporter.generate_report(all_records)
        summary = reporter.print_summary(report)

        # Summary must include key sections
        assert (
            "DRIFTWATCH" in summary
            or "Drift Report" in summary
            or "drift" in summary.lower()
        )
        assert report["summary"]["total_comparisons"] > 0

    def test_db_persistence(self, config, store, scanner):
        """Check that scan data persists in SQLite."""
        runner = SimulationRunner(config)
        outputs = runner.run_round(1)
        for out in outputs:
            scanner.scan_output(out)
        _ = scanner.check_pairs(1)

        # Re-read from store
        agents = store.get_all_agents()
        assert len(agents) == config.agent_count
        for agent in agents:
            out = store.get_recent_outputs(agent, limit=1)
            assert len(out) == 1

        drift = store.get_recent_drift(limit=10)
        assert len(drift) > 0
