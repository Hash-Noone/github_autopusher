"""Daily scheduling, per-day state, and recovery of missed runs."""
from __future__ import annotations

import json
import logging
import os
from datetime import date, datetime
from pathlib import Path

from config import Settings
from discovery import discover_repos
from git_manager import GitError, GitRepo, Result, sync_repo

log = logging.getLogger(__name__)


class StateStore:
    """Remembers the last day each repo was pushed so we only push once per day."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.data: dict[str, dict] = {}
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text())
            except (OSError, json.JSONDecodeError):
                log.warning("State file unreadable; starting fresh")

    def done_today(self, repo: Path, today: date) -> bool:
        return self.data.get(str(repo), {}).get("last_success") == today.isoformat()

    def mark(self, repo: Path, today: date) -> None:
        self.data[str(repo)] = {"last_success": today.isoformat()}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2))
        os.replace(tmp, self.path)  # atomic


def run_cycle(cfg: Settings, state: StateStore, dry_run: bool, watcher=None) -> dict[Path, Result]:
    today = date.today()
    results: dict[Path, Result] = {}
    repos = discover_repos(cfg)
    log.info("Cycle start: %d repo(s) found%s", len(repos), " [DRY RUN]" if dry_run else "")
    for path in repos:
        if state.done_today(path, today):
            log.info("%s: already pushed today, skipping", path.name)
            continue
        try:
            result = sync_repo(GitRepo(path), cfg, dry_run)
        except GitError as exc:
            result = Result("error", str(exc))
        results[path] = result
        level = logging.ERROR if result.status in ("error", "blocked") else logging.INFO
        log.log(level, "%s: %s - %s", path.name, result.status, result.detail)
        if result.status == "pushed" and not dry_run:
            state.mark(path, today)
            if watcher:
                watcher.clear(path)
    return results


def start(cfg: Settings, state: StateStore, watcher=None) -> None:
    from apscheduler.schedulers.blocking import BlockingScheduler

    hour, minute = cfg.schedule_hm()
    job = lambda: run_cycle(cfg, state, cfg.dry_run, watcher)  # noqa: E731

    # Recovery: if today's slot already passed (app was off), run now. State prevents double-pushes.
    if datetime.now().time() >= datetime.now().replace(hour=hour, minute=minute).time():
        log.info("Scheduled time %s already passed today; running catch-up cycle", cfg.schedule_time)
        job()

    sched = BlockingScheduler(timezone=cfg.timezone) if cfg.timezone else BlockingScheduler()
    sched.add_job(job, "cron", hour=hour, minute=minute, misfire_grace_time=6 * 3600, coalesce=True)
    log.info("Scheduled daily run at %s%s", cfg.schedule_time, " (dry run)" if cfg.dry_run else "")
    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Shutting down")
