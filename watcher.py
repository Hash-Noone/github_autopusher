"""Track which repositories have had file activity (via watchdog)."""
from __future__ import annotations

import logging
import threading
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

log = logging.getLogger(__name__)


class RepoWatcher(FileSystemEventHandler):
    def __init__(self, repos: list[Path], exclude_dirs: list[str]):
        self.repos = sorted((Path(r).resolve() for r in repos), key=lambda p: len(p.parts), reverse=True)
        self.exclude_dirs = set(exclude_dirs)
        self._dirty: set[Path] = set()
        self._lock = threading.Lock()
        self._observer = Observer()

    def repo_for(self, path: str | Path) -> Path | None:
        p = Path(path).resolve()
        for repo in self.repos:
            if repo == p or repo in p.parents:
                rel = p.relative_to(repo).parts
                if ".git" in rel or self.exclude_dirs.intersection(rel):
                    return None
                return repo
        return None

    def on_any_event(self, event) -> None:
        if event.is_directory:
            return
        repo = self.repo_for(event.src_path)
        if repo:
            with self._lock:
                self._dirty.add(repo)

    def pending(self) -> set[Path]:
        with self._lock:
            return set(self._dirty)

    def clear(self, repo: Path) -> None:
        with self._lock:
            self._dirty.discard(Path(repo).resolve())

    def start(self) -> None:
        for repo in self.repos:
            self._observer.schedule(self, str(repo), recursive=True)
        self._observer.start()
        log.info("Watching %d repositories for changes", len(self.repos))

    def stop(self) -> None:
        self._observer.stop()
        self._observer.join(timeout=5)
