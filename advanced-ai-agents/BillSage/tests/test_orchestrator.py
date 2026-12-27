"""Tests for BillSageOrchestrator."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from billsage.models import ServiceType
from billsage.orchestrator import BillSageOrchestrator


class TestBillSageOrchestrator:
    def setup_method(self):
        self.orchestrator = BillSageOrchestrator()

    def test_full_pipeline_verizon(self):
        """Full pipeline should produce a complete report for Verizon mobile."""
        report = self.orchestrator.analyze(
            "I pay Verizon $85/month for 5G Play More with 50GB data"
        )

        assert report.bill.provider == "Verizon"
        assert report.bill.service_type == ServiceType.MOBILE
        assert report.bill.monthly_cost == 85.0

        assert len(report.savings.alternatives) > 0
        assert report.savings.current_annual == 85.0 * 12

        assert report.script.title is not None
        assert len(report.script.key_points) > 0

        assert len(report.tips) > 0
        assert report.summary is not None

    def test_full_pipeline_comcast(self):
        """Full pipeline for Comcast internet."""
        report = self.orchestrator.analyze(
            "My Comcast internet bill is $69.99 for 300Mbps"
        )

        assert "Comcast" in report.bill.provider
        assert report.bill.service_type == ServiceType.INTERNET
        assert report.bill.monthly_cost == 69.99
        assert report.bill.speed_mbps == 300.0

        assert len(report.savings.alternatives) > 0
        assert report.script is not None

    def test_full_pipeline_netflix(self):
        """Full pipeline for Netflix streaming."""
        report = self.orchestrator.analyze("Netflix costs me $15.99/month for Premium")

        assert report.bill.provider == "Netflix"
        assert report.bill.service_type == ServiceType.STREAMING
        assert report.bill.monthly_cost == 15.99

    def test_empty_input_handling(self):
        """Should handle empty input gracefully."""
        report = self.orchestrator.analyze("")
        assert report.bill is not None
        assert report.summary is not None  # nosec

    def test_orchestrator_saves_report(self):
        """Should save report to file when output_path provided."""
        output_path = "/tmp/billsage_test_report.json"
        self.orchestrator.analyze(
            "I pay Verizon $85/month for 5G Play More",
            output_path=output_path,
        )
        assert os.path.exists(output_path)
        # Clean up
        os.remove(output_path)

    def test_report_contains_all_sections(self):
        """Report should have bill, savings, script, tips."""
        report = self.orchestrator.analyze("AT&T $55/month for internet")

        assert hasattr(report, "bill")
        assert hasattr(report, "savings")
        assert hasattr(report, "script")
        assert hasattr(report, "tips")
        assert hasattr(report, "summary")
