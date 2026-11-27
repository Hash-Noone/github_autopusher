"""Decide which files may be committed and scan diffs for likely secrets."""
from __future__ import annotations

import fnmatch
import re
from pathlib import PurePosixPath

SECRET_PATTERNS = {
    "private key block": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "Anthropic/OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    "hard-coded credential": re.compile(
        r"""(?ix)\b(api[_-]?key|secret|passwd|password|token)\b\s*[:=]\s*['"][^'"\s]{12,}['"]"""
    ),
}


def is_blocked(path: str, patterns: list[str], exclude_dirs: list[str]) -> bool:
    """True if the file lives in an excluded dir or matches a blocked pattern."""
    p = PurePosixPath(path.replace("\\", "/"))
    if any(part in exclude_dirs for part in p.parts[:-1]):
        return True
    return any(fnmatch.fnmatch(p.name, pat) or fnmatch.fnmatch(str(p), pat) for pat in patterns)


def scan_diff(diff: str) -> list[str]:
    """Return descriptions of secrets found in ADDED lines (values are never echoed)."""
    findings = []
    current = "?"
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[4:].removeprefix("b/")
        elif line.startswith("+") and not line.startswith("+++"):
            for label, rx in SECRET_PATTERNS.items():
                if rx.search(line):
                    findings.append(f"{label} in {current}")
    return sorted(set(findings))
