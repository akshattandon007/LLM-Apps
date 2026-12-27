"""Regex patterns for detecting common secret formats.

Each entry: (name, regex, severity, description)
Severity: HIGH / MEDIUM / LOW
"""

import re

PATTERNS: list[tuple[str, re.Pattern, str, str]] = [
    # ── Cloud provider keys ──────────────────────────────────────────
    (
        "AWS Client ID",
        re.compile(r"(?<![a-zA-Z0-9])(AKIA[0-9A-Z]{16})(?![a-zA-Z0-9/+])"),
        "HIGH",
        "Amazon AWS Access Key ID — grants programmatic API access.",
    ),
    (
        "AWS Secret Key",
        re.compile(
            r"(?<![a-zA-Z0-9/+])(?i:(?<!// ))(?P<key>[a-zA-Z0-9/+]{40})(?!\S)",
        ),
        "HIGH",
        "Amazon AWS Secret Access Key — full API access to AWS services.",
    ),
    (
        "Google API Key",
        re.compile(
            r"(?i)(AIza[0-9A-Za-z\-_]{35})(?![a-zA-Z0-9\-_])",
        ),
        "HIGH",
        "Google API key — access to Google Cloud / Maps / OAuth.",
    ),
    (
        "Google OAuth / JWT / Service Acct",
        re.compile(
            r"(?i)([0-9]{12,20}-[a-zA-Z0-9_]{20,40}\.apps\.googleusercontent\.com)",
        ),
        "HIGH",
        "Google service-account or OAuth client identifier.",
    ),
    # ── GitHub tokens ────────────────────────────────────────────────
    (
        "GitHub PAT (fine-grained)",
        re.compile(
            r"(?i)(github_pat_[0-9a-zA-Z_]{36,84})(?![a-zA-Z0-9_])",
        ),
        "HIGH",
        "GitHub Personal Access Token (fine-grained) — full repo write access.",
    ),
    (
        "GitHub PAT (classic)",
        re.compile(
            r"(?i)(ghp_[0-9a-zA-Z_]{36,251})(?![a-zA-Z0-9_])",
        ),
        "HIGH",
        "GitHub Personal Access Token (classic) — full repo write access.",
    ),
    (
        "GitHub OAuth Access Token",
        re.compile(r"(?i)(gho_[0-9a-zA-Z]{36,251})(?![a-zA-Z0-9_])"),
        "HIGH",
        "GitHub OAuth access token — user-authorized API access.",
    ),
    (
        "GitHub App Token",
        re.compile(r"(?i)(ghu_[0-9a-zA-Z]{36,251})(?![a-zA-Z0-9_])"),
        "HIGH",
        "GitHub App user token — acts as the GitHub App installation.",
    ),
    (
        "GitLab PAT",
        re.compile(
            r"(?i)(glpat-[0-9a-zA-Z\-_]{18,40})(?![a-zA-Z0-9\-_])",
        ),
        "HIGH",
        "GitLab Personal Access Token.",
    ),
    # ── Generic API keys (prefix patterns) ───────────────────────────
    (
        "Generic API Key / Bearer token",
        re.compile(
            r"(?i)((?:api|secret|bearer|token|key)[_-]?[\s:=]+['\"]?"
            r"[a-zA-Z0-9_\-\.]{16,64})",
        ),
        "MEDIUM",
        "Possible API key or bearer token assigned to a variable.",
    ),
    (
        "Slack Token",
        re.compile(r"(?i)(xox[bprs]-[0-9a-zA-Z]{8,24}-[0-9a-zA-Z]{,72})"),
        "HIGH",
        "Slack API token — access to workspace messages and files.",
    ),
    (
        "Stripe Live Key",
        re.compile(r"(?i)(sk_live_[0-9a-zA-Z]{24,48})(?![a-zA-Z0-9_])"),
        "HIGH",
        "Stripe live secret key — real payment processing access.",
    ),
    (
        "Stripe Test Key",
        re.compile(r"(?i)(sk_test_[0-9a-zA-Z]{24,48})(?![a-zA-Z0-9_])"),
        "LOW",
        "Stripe test secret key (safe in test environments, still avoid hard-coding).",
    ),
    (
        "Twilio / SendGrid / Mailgun Key",
        re.compile(
            r"(?i)(SG\.[0-9a-zA-Z\-_]{22,68}|key-[0-9a-zA-Z]{32})",
        ),
        "HIGH",
        "SendGrid API key or Mailgun API key — email service access.",
    ),
    (
        "Heroku API Key",
        re.compile(r"(?i)([hH][eE][rR][oO][kK][uU]\s*:\s*[0-9a-zA-Z\-_]{20,40})"),
        "HIGH",
        "Heroku API key — platform management access.",
    ),
    (
        "Docker Hub PAT",
        re.compile(r"(?i)(dckr_pat_[0-9a-zA-Z\-_]{20,40})"),
        "HIGH",
        "Docker Hub Personal Access Token — registry access.",
    ),
    # ── SSH / PGP private keys ──────────────────────────────────────
    (
        "SSH Private Key (RSA/DSA/ECDSA/Ed25519)",
        re.compile(
            r"-----BEGIN (RSA |DSA |EC |OPENSSH |PGP )?PRIVATE KEY-----",
        ),
        "CRITICAL",
        "Private cryptographic key — full access to whatever the public key protects.",
    ),
    (
        "SSH Private Key (PuTTY / ppk)",
        re.compile(r"PuTTY-User-Key-File-2"),
        "HIGH",
        "PuTTY private key file — SSH access to any configured server.",
    ),
    # ── JWT tokens ──────────────────────────────────────────────────
    (
        "JWT Token",
        re.compile(
            r"(?i)(ey[Ja][A-Za-z0-9\-_]{10,30}\.[A-Za-z0-9\-_]{10,100}\."
            r"[A-Za-z0-9\-_]{20,80})(?!\S)",
        ),
        "MEDIUM",
        "JSON Web Token — authentication or session token.",
    ),
    # ── Generic password / connection strings ────────────────────────
    (
        "Password in connection string",
        re.compile(
            r"(?i)((?:mysql|postgres(?:ql)?|mongodb|redis|amqp|rabbitmq)"
            r"://\w+:\w+@)",
        ),
        "HIGH",
        "Database/queue connection string containing plaintext credentials.",
    ),
    (
        "Password assignment",
        re.compile(
            r"""(?i)(password\s*[=:]\s*['\"][^'"]{6,}['\"])""",
        ),
        "MEDIUM",
        "Hard-coded password assignment in source code.",
    ),
]

# Grouped categories for report display
CATEGORIES = {
    "CRITICAL": ("🔴", "CRITICAL — immediate action required"),
    "HIGH": ("🔶", "HIGH — rotate this secret now"),
    "MEDIUM": ("🟡", "MEDIUM — review and address"),
    "LOW": ("🟢", "LOW — informational"),
}


def classify(severity: str) -> str:
    """Return the severity label with its icon prefix."""
    icon, label = CATEGORIES.get(severity, ("⚪", severity))
    return f"{icon} {label}"
