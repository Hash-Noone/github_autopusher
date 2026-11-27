"""Find Git repositories under the configured roots."""
from __future__ import annotations

import logging
from pathlib import Path

from config import Settings

log = logging.getLogger(__name__)


def _walk(directory: Path, depth: int, cfg: Settings, found: list[Path]) -> None:
    if (directory / ".git").exists():
        found.append(directory)  # don't descend into repos (avoids submodules/vendored repos)
        return
    if depth >= cfg.max_depth:
        return
    try:
        children = sorted(directory.iterdir())
    except OSError as exc:
        log.warning("Cannot read %s: %s", directory, exc)
        return
    for child in children:
        if child.is_symlink() or not child.is_dir():
            continue
        if child.name in cfg.exclude_dirs or child.name.startswith("."):
            continue
        _walk(child, depth + 1, cfg, found)


def discover_repos(cfg: Settings) -> list[Path]:
    """Return repos to manage. A non-empty allowlist restricts the result to those paths."""
    found: list[Path] = []
    for root in cfg.scan_roots:
        root_path = Path(root).expanduser()
        if root_path.is_dir():
            _walk(root_path, 0, cfg, found)
        else:
            log.warning("Scan root does not exist: %s", root_path)
    if cfg.allowlist:
        allowed = {Path(p).expanduser().resolve() for p in cfg.allowlist}
        found += [p for p in allowed if (p / ".git").exists()]
        found = [p for p in found if p.resolve() in allowed]
    unique = {p.resolve(): p.resolve() for p in found}
    return sorted(unique.values())
