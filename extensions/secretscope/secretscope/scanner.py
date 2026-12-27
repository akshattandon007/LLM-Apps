"""Scan files and directories for potential secrets."""

import subprocess  # nosec
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from secretscope.entropy import high_entropy_strings
from secretscope.patterns import PATTERNS

# File extensions and names to always skip
SKIP_EXTENSIONS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".bmp",
        ".ico",
        ".svg",
        ".webp",
        ".mp3",
        ".wav",
        ".ogg",
        ".mp4",
        ".avi",
        ".mov",
        ".mkv",
        ".zip",
        ".tar",
        ".gz",
        ".bz2",
        ".xz",
        ".7z",
        ".rar",
        ".pdf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".ppt",
        ".pptx",
        ".pyc",
        ".pyd",
        ".so",
        ".dll",
        ".dylib",
        ".elf",
        ".bin",
        ".exe",
        ".whl",
        ".egg",
        ".ttf",
        ".otf",
        ".woff",
        ".woff2",
    }
)

SKIP_DIRS = frozenset(
    {
        ".git",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        ".env",
        "env",
        ".eggs",
        "*.egg-info",
        ".cache",
        ".npm",
        ".gradle",
        "target",
        "build",
        "dist",
        ".next",
    }
)

SKIP_FILE_NAMES = frozenset(
    {
        "package-lock.json",
        "yarn.lock",
        "Gemfile.lock",
        "poetry.lock",
        "Pipfile.lock",
        "composer.lock",
        ".gitignore",
        ".gitattributes",
        "LICENSE",
        "LICENSE.txt",
        "LICENSE.md",
    }
)


class Finding:
    """A single secret detection result."""

    __slots__ = (
        "description",
        "entropy",
        "file_path",
        "line_number",
        "match_text",
        "pattern_name",
        "severity",
    )

    def __init__(
        self,
        file_path: str,
        line_number: int,
        match_text: str,
        pattern_name: str,
        severity: str,
        description: str = "",
        entropy: float | None = None,
    ):
        self.file_path = file_path
        self.line_number = line_number
        self.match_text = match_text
        self.pattern_name = pattern_name
        self.severity = severity
        self.description = description
        self.entropy = entropy

    def to_dict(self) -> dict:
        d = {
            "file": self.file_path,
            "line": self.line_number,
            "match": self.match_text[:80],
            "pattern": self.pattern_name,
            "severity": self.severity,
        }
        if self.entropy is not None:
            d["entropy"] = round(self.entropy, 2)
        return d


def _is_binary(path: Path) -> bool:
    """Quick heuristic: check for null bytes in first 8 KB."""
    try:
        with open(path, "rb") as f:
            chunk = f.read(8192)
        return b"\x00" in chunk
    except Exception:  # noqa: BLE001
        return True  # treat unreadable as binary


def _should_skip(path: Path) -> bool:
    """Check if a file should be skipped."""
    if path.suffix.lower() in SKIP_EXTENSIONS:
        return True
    if path.name in SKIP_FILE_NAMES:
        return True
    # Check if any parent dir is in skip list
    for parent in path.parents:
        if parent.name in SKIP_DIRS:
            return True
    return bool(_is_binary(path))


def scan_file(file_path: Path, enable_entropy: bool = True) -> list[Finding]:
    """Scan a single file for secrets. Returns list of Findings."""
    if _should_skip(file_path):
        return []

    findings: list[Finding] = []
    try:
        with open(file_path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except (PermissionError, OSError):
        return []

    for lineno, line in enumerate(lines, start=1):
        # Check regex patterns
        for pattern_name, regex, severity, description in PATTERNS:
            for m in regex.finditer(line):
                # Get the actual matched text
                match_text = m.group()
                findings.append(
                    Finding(
                        file_path=str(file_path),
                        line_number=lineno,
                        match_text=match_text.strip(),
                        pattern_name=pattern_name,
                        severity=severity,
                        description=description,
                    )
                )

        # Entropy-based detection for high-entropy tokens
        if enable_entropy:
            for token, ent, _start, _end in high_entropy_strings(
                line.rstrip("\n")
            ):
                # Only flag if not already caught by a pattern
                already_caught = any(
                    token in f.match_text for f in findings
                )
                if not already_caught:
                    findings.append(
                        Finding(
                            file_path=str(file_path),
                            line_number=lineno,
                            match_text=token,
                            pattern_name="High-Entropy String",
                            severity="MEDIUM",
                            description=(
                                "Random-looking token with Shannon entropy "
                                f"{ent:.1f} — may be an encoded secret."
                            ),
                            entropy=ent,
                        )
                    )
    return findings


def scan_directory(
    path: Path, enable_entropy: bool = True, max_workers: int = 8
) -> list[Finding]:
    """Recursively scan *path* for secrets. Returns flattened Finding list."""
    all_findings: list[Finding] = []
    files = [
        p
        for p in path.rglob("*")
        if p.is_file() and not _should_skip(p)
    ]
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(scan_file, f, enable_entropy): f for f in files
        }
        for future in as_completed(futures):
            try:
                all_findings.extend(future.result())
            except Exception:  # ruff: ignore[try-except-pass]  # noqa: S110, BLE001
                pass
    return all_findings  # nosec


def scan_staged(enable_entropy: bool = True) -> list[Finding]:
    """Scan staged git diff for secrets. Returns list of Findings."""
    findings: list[Finding] = []
    try:
        result = subprocess.run(
            ["git", "diff", "--staged", "--unified=3"],
            check=False, capture_output=True,  # nosec
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            return []
        diff_text = result.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []

    # Parse diff to find added lines with content
    current_file = ""
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if line.startswith("+") and not line.startswith("+++"):
            content = line[1:]  # strip leading +
            if not content.strip():
                continue
            # Use file-based scanning logic on this line
            fake_path = Path(current_file)
            if _should_skip(fake_path):
                continue
            # Create a fake file context for scanning
            for pattern_name, regex, severity, description in PATTERNS:
                for m in regex.finditer(content):
                    findings.append(
                        Finding(
                            file_path=current_file,
                            line_number=0,  # can't easily get line num from unified diff
                            match_text=m.group().strip(),
                            pattern_name=pattern_name,
                            severity=severity,
                            description=description,
                        )
                    )
            if enable_entropy:
                for token, ent, _start, _end in high_entropy_strings(
                    content
                ):
                    already_caught = any(
                        token in f.match_text for f in findings
                    )
                    if not already_caught:
                        findings.append(
                            Finding(
                                file_path=current_file,
                                line_number=0,
                                match_text=token,
                                pattern_name="High-Entropy String",
                                severity="MEDIUM",
                                description=(
                                    "Random-looking token with Shannon "
                                    f"entropy {ent:.1f}."
                                ),
                                entropy=ent,
                            )
                        )
    return findings