"""GitHub Auto-Pusher entry point."""
from __future__ import annotations

import argparse
import logging

from config import LOG_PATH, STATE_PATH, load_settings
from discovery import discover_repos
from logger import setup_logging
from scheduler import StateStore, run_cycle, start


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Automatically commit and push daily changes.")
    ap.add_argument("--config", help="path to settings.json")
    ap.add_argument("--discover", action="store_true", help="list repositories and exit")
    ap.add_argument("--once", action="store_true", help="run a single cycle and exit")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="force dry run")
    mode.add_argument("--live", action="store_true", help="really commit and push")
    args = ap.parse_args(argv)

    cfg = load_settings(args.config)
    if args.live:
        cfg.dry_run = False
    elif args.dry_run:
        cfg.dry_run = True

    setup_logging(LOG_PATH)
    log = logging.getLogger("main")

    if args.discover:
        for repo in discover_repos(cfg):
            print(repo)
        return 0

    state = StateStore(STATE_PATH)
    watcher = None
    if cfg.use_watcher:
        from watcher import RepoWatcher

        watcher = RepoWatcher(discover_repos(cfg), cfg.exclude_dirs)
        watcher.start()

    try:
        if args.once:
            run_cycle(cfg, state, cfg.dry_run, watcher)
        else:
            if cfg.dry_run:
                log.warning("DRY RUN mode: nothing will be committed. Use --live or set dry_run=false.")
            start(cfg, state, watcher)
    finally:
        if watcher:
            watcher.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
