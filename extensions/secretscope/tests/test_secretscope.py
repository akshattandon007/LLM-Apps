"""Tests for secretscope — secret scanner."""

import json
import os
import sys
import tempfile
from pathlib import Path

# Make project importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import re

import pytest
from secretscope.entropy import (
    high_entropy_strings,
    shannon_entropy,
)
from secretscope.patterns import CATEGORIES, PATTERNS
from secretscope.reporter import exit_code, report_plain
from secretscope.scanner import (
    Finding,
    scan_directory,
    scan_file,
)

# ═══════════════════════════════════════════════════
# Pattern detection tests
# ═══════════════════════════════════════════════════


class TestPatternDetection:
    """Verify each pattern type catches known-good examples."""

    @pytest.mark.parametrize(
        "sample,expected_name",
        [
            ('export AWS_ACCESS_KEY_ID="AKIA1234567890123456"', "AWS Client ID"),
            ("AKIA1234567890ABCDEF", "AWS Client ID"),
            ("ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "GitHub PAT (classic)"),
            (
                "github_pat_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                "GitHub PAT (fine-grained)",
            ),
            ("glpat-aaaaaaaaaaaaaaaaaaaa", "GitLab PAT"),
            (
                "-----BEGIN RSA PRIVATE KEY-----",
                "SSH Private Key (RSA/DSA/ECDSA/Ed25519)",
            ),
            (
                "-----BEGIN OPENSSH PRIVATE KEY-----",
                "SSH Private Key (RSA/DSA/ECDSA/Ed25519)",
            ),
            ("AIza12345678901234567890123456789012345", "Google API Key"),
            (
                "SG.abc123def456ghi789jkl012mno345pqr678",
                "Twilio / SendGrid / Mailgun Key",
            ),
        ],
    )
    def test_detects_secret(self, sample, expected_name):
        """Check that the expected pattern triggers on a known secret format."""
        found = False
        for pname, regex, _severity, _desc in PATTERNS:
            if pname == expected_name and regex.search(sample):
                found = True
                break
        assert found, f"Pattern '{expected_name}' did not match '{sample}'"

    def test_stripe_live_key_detection(self):
        """Stripe live keys constructed at runtime should be detected."""
        prefix = "sk_live_"  # built at runtime to avoid GitHub push protection
        key = prefix + "x" * 28
        for pname, regex, _sev, _desc in PATTERNS:
            if pname == "Stripe Live Key":
                assert regex.search(key), (
                    f"Stripe Live Key pattern failed to match '{key[:20]}...'"
                )
                return
        pytest.fail("Stripe Live Key pattern not found in PATTERNS")

    def test_no_false_positive_on_safe(self):
        """Verify safe strings don't trigger pattern matches."""
        safe_strings = [
            "hello world",
            "12345",
            "def hello():",
            "import os",
            "AKIA is not a key",
            "ghp_ is just text",
        ]
        # Ensure none trigger HIGH/CRITICAL patterns

        {n for n, r, s, d in PATTERNS if s in ("HIGH", "CRITICAL")}
        for text in safe_strings:
            for pname, regex, sev, _desc in PATTERNS:
                if sev in ("HIGH", "CRITICAL") and regex.search(text):
                    pytest.fail(
                        f"Safe text '{text}' matched HIGH pattern '{pname}'",
                    )


class TestScanFile:
    """Test scanning a single file."""

    def test_scan_clean_file(self):
        """A file with no secrets should return zero findings."""
        with tempfile.NamedTemporaryFile(
            encoding="utf-8",
            mode="w",
            suffix=".py",
            delete=False,
        ) as f:
            f.write("# clean python file\nx = 42\nprint(x)\n")
            fpath = f.name
        try:
            findings = scan_file(Path(fpath))
            # Should have 0 findings but may have entropy matches on '42' etc
            high_sev = [f for f in findings if f.severity in ("CRITICAL", "HIGH")]
            assert len(high_sev) == 0, f"Unexpected findings: {findings}"
        finally:
            os.unlink(fpath)

    def test_scan_with_secret(self):
        """A file containing a known secret format should detect it."""
        with tempfile.NamedTemporaryFile(
            encoding="utf-8",
            mode="w",
            suffix=".env",
            delete=False,
        ) as f:
            f.write(
                "AWS_ACCESS_KEY_ID=AKIA1234567890123456\n"
                "AWS_SECRET_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY\n"
                "SAFE_VAR=hello\n",
            )
            fpath = f.name
        try:
            findings = scan_file(Path(fpath))
            pattern_names = {f.pattern_name for f in findings}
            assert "AWS Client ID" in pattern_names, (
                f"Should detect AWS Key ID. Got: {pattern_names}"
            )
        finally:
            os.unlink(fpath)

    def test_scan_binary_skipped(self):
        """Binary files should be skipped without error."""
        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=".bin",
            delete=False,
        ) as f:
            f.write(b"\x00\x01\x02\x03\x04")
            fpath = f.name
        try:
            findings = scan_file(Path(fpath))
            assert len(findings) == 0
        finally:
            os.unlink(fpath)


class TestEntropy:
    """Test Shannon entropy calculation."""

    def test_known_entropy_values(self):
        """Known entropy values for simple strings."""
        # All same character = 0 entropy
        assert shannon_entropy("AAAA") == 0.0
        # Empty string
        assert shannon_entropy("") == 0.0
        # Random-looking
        ent = shannon_entropy("aB3kQ9xZ2pLmN4wR7")
        assert ent > 3.0, f"Expected >3.0, got {ent}"

    def test_high_entropy_detection(self):
        """High-entropy strings should be flagged."""
        high_ent = "aB3kQ9xZ2pLmN4wR7tY6uI8oP1zX5vC2bN9mQ3wE8rT5yU1iO"
        results = high_entropy_strings(high_ent)
        assert len(results) > 0


class TestReporter:
    """Test the reporting output."""

    def test_clean_report(self):
        """No findings produces a 'clean' message."""
        report = report_plain([])
        assert "No secrets detected" in report

    def test_json_output(self):
        """JSON output should be valid and contain expected fields."""
        findings = [
            Finding(
                file_path="/test/.env",
                line_number=1,
                match_text="AKIA1234567890123456",
                pattern_name="AWS Client ID",
                severity="HIGH",
                description="AWS key test",
            ),
        ]
        output = report_plain(findings, json_out=True)
        data = json.loads(output)
        assert len(data) == 1
        assert data[0]["file"] == "/test/.env"
        assert data[0]["severity"] == "HIGH"

    def test_exit_code_clean(self):
        """Clean findings should yield exit code 0."""
        assert exit_code([]) == 0

    def test_exit_code_findings(self):
        """Findings should yield non-zero exit code."""
        findings = [
            Finding(
                file_path="test.txt",
                line_number=1,
                match_text="secret",
                pattern_name="Test",
                severity="MEDIUM",
            ),
        ]
        assert exit_code(findings) > 0

    def test_exit_code_high(self):
        """High-severity findings return count."""
        findings = [
            Finding(
                file_path="test.txt",
                line_number=1,
                match_text="AKIA1234567890123456",
                pattern_name="AWS Client ID",
                severity="HIGH",
            ),
            Finding(
                file_path="test2.txt",
                line_number=2,
                match_text="ghp_test",
                pattern_name="GitHub PAT",
                severity="HIGH",
            ),
        ]
        assert exit_code(findings) == 2


class TestScanDirectory:
    """Test scanning directories."""

    def test_scan_empty_dir(self):
        """An empty directory should return zero findings."""
        with tempfile.TemporaryDirectory() as tmpdir:
            findings = scan_directory(Path(tmpdir))
            assert len(findings) == 0

    def test_scan_dir_with_files(self):
        """A directory with clean and dirty files should detect secrets."""
        with tempfile.TemporaryDirectory() as tmpdir:
            d = Path(tmpdir)
            # Clean file
            (d / "clean.py").write_text("x = 1\n")
            # Dirty file
            (d / "keys.txt").write_text("ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n")
            # Subdir
            sub = d / "sub"
            sub.mkdir()
            (sub / "config").write_text("password = 'supersecret!'\n")

            findings = scan_directory(d, enable_entropy=True)
            # Should detect GitHub PAT
            pat_names = {f.pattern_name for f in findings}
            # The entropy detector may also catch random strings
            assert any("GitHub" in n for n in pat_names), (
                f"Expected GitHub PAT pattern. Got: {pat_names}"
            )


class TestListPatterns:
    """Test the list-patterns subcommand."""

    def test_all_patterns_have_required_fields(self):
        """Every pattern entry must have all fields."""
        for name, regex, severity, desc in PATTERNS:
            assert name, "Pattern missing name"
            assert isinstance(regex, type(re.compile(""))), f"{name} not compiled"
            assert severity in CATEGORIES, f"{name} has unknown severity {severity}"
            assert desc, f"{name} missing description"

    def test_no_duplicate_names(self):
        """Each pattern name must be unique."""
        names = [p[0] for p in PATTERNS]
        assert len(names) == len(set(names)), "Duplicate pattern names found"
