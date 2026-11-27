"""All Git operations (via subprocess) and the per-repo sync workflow."""
from __future__ import annotations

import logging
import subprocess
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import security
from config import Settings

log = logging.getLogger(__name__)


class GitError(Exception):
    pass


@dataclass
class Result:
    status: str  # pushed | committed | nothing | skipped | blocked | dry-run | error
    detail: str = ""


class GitRepo:
    def __init__(self, path: str | Path, timeout: int = 120):
        self.path = Path(path)
        self.timeout = timeout

    def run(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        cmd = ["git", "-C", str(self.path), *args]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout)
        except FileNotFoundError as exc:
            raise GitError("git executable not found") from exc
        except subprocess.TimeoutExpired as exc:
            raise GitError(f"git {args[0]} timed out") from exc
        if check and proc.returncode != 0:
            raise GitError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.stdout.strip()}")
        return proc

    def branch(self) -> str:
        return self.run("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()

    def remotes(self) -> list[str]:
        return self.run("remote").stdout.split()

    def changed_files(self) -> list[str]:
        out = self.run("status", "--porcelain", "-z", "-uall").stdout
        entries, files, i = out.split("\0"), [], 0
        while i < len(entries):
            entry = entries[i]
            i += 1
            if len(entry) < 4:
                continue
            xy, path = entry[:2], entry[3:]
            if "R" in xy or "C" in xy:
                i += 1  # skip the original path of a rename/copy
            files.append(path)
        return files

    def stage(self, files: list[str]) -> None:
        self.run("add", "--", *files)

    def unstage(self, files: list[str]) -> None:
        if files:
            self.run("reset", "-q", "--", *files, check=False)

    def staged_files(self) -> list[str]:
        return [f for f in self.run("diff", "--cached", "--name-only", "-z").stdout.split("\0") if f]

    def staged_diff(self) -> str:
        return self.run("diff", "--cached", "-U0", "--no-color").stdout

    def staged_summary(self) -> str:
        counts: dict[str, int] = {}
        names = {"A": "added", "M": "modified", "D": "deleted", "R": "renamed"}
        for line in self.run("diff", "--cached", "--name-status").stdout.splitlines():
            key = names.get(line[:1], "changed")
            counts[key] = counts.get(key, 0) + 1
        return ", ".join(f"{n} {k}" for k, n in counts.items())

    def commit(self, message: str) -> None:
        self.run("commit", "-m", message)

    def unpushed_count(self, remote: str, branch: str) -> int:
        proc = self.run("rev-list", "--count", f"{remote}/{branch}..HEAD", check=False)
        return int(proc.stdout.strip() or 0) if proc.returncode == 0 else 0

    def push(self, remote: str, branch: str, retries: int, delay: float) -> None:
        """Plain push (never forced) with retries for transient network failures."""
        last: GitError | None = None
        for attempt in range(1, retries + 1):
            try:
                self.run("push", remote, branch)
                return
            except GitError as exc:
                last = exc
                log.warning("Push attempt %d/%d failed for %s: %s", attempt, retries, self.path.name, exc)
                if attempt < retries:
                    time.sleep(delay * attempt)
        raise GitError(f"push failed after {retries} attempts: {last}")


def build_message(prefix: str, summary: str, files: list[str]) -> str:
    shown = "\n".join(f"- {f}" for f in files[:10])
    more = f"\n...and {len(files) - 10} more" if len(files) > 10 else ""
    return f"{prefix} ({date.today().isoformat()}): {summary}\n\n{shown}{more}"


def sync_repo(repo: GitRepo, cfg: Settings, dry_run: bool) -> Result:
    """Commit safe changes and push. Never force-pushes; refuses on suspected secrets."""
    branch = repo.branch()
    if branch == "HEAD" or (cfg.branches and branch not in cfg.branches):
        return Result("skipped", f"branch '{branch}' is not in the allowed branches")
    if cfg.remote not in repo.remotes():
        return Result("skipped", f"no remote named '{cfg.remote}'")

    files = repo.changed_files()
    safe = [f for f in files if not security.is_blocked(f, cfg.exclude_file_patterns, cfg.exclude_dirs)]
    skipped = [f for f in files if f not in safe]
    if skipped:
        log.info("%s: excluded %d file(s) by policy: %s", repo.path.name, len(skipped), ", ".join(skipped[:5]))

    if dry_run:
        ahead = repo.unpushed_count(cfg.remote, branch)
        return Result("dry-run", f"would commit {len(safe)} file(s) and push ({ahead} unpushed commit(s) already)")

    committed = False
    if safe:
        repo.stage(safe)
        repo.unstage([f for f in repo.staged_files() if security.is_blocked(f, cfg.exclude_file_patterns, cfg.exclude_dirs)])
        findings = security.scan_diff(repo.staged_diff())
        if findings:
            repo.unstage(safe)
            return Result("blocked", "possible secrets: " + "; ".join(findings))
        staged = repo.staged_files()
        if staged:
            repo.commit(build_message(cfg.commit_message_prefix, repo.staged_summary(), staged))
            committed = True

    if committed or repo.unpushed_count(cfg.remote, branch) > 0:
        repo.push(cfg.remote, branch, cfg.push_retries, cfg.retry_delay_seconds)
        return Result("pushed", f"pushed {branch} to {cfg.remote}")
    return Result("nothing", "no changes")
