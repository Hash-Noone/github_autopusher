# GitHub Auto-Pusher

A Python tool that discovers local Git repositories and automatically commits and pushes their changes once a day, so your GitHub contribution workflow stays consistent without manual Git operations.

## Features

- [x] Discover Git repositories under configured directories (with an optional allowlist)
- [x] Monitor file changes and track repos with pending activity (optional, Watchdog)
- [x] Commit safe changes once daily and push to the configured remote/branch
- [x] Exclude sensitive files and unnecessary directories
- [x] Scan staged diffs for likely secrets and refuse to commit if any are found
- [x] Retry pushes on failure; handle Git errors per repo without stopping the run
- [x] Activity log with rotation (`logs/activity.log`)
- [x] Recover missed runs on restart (`data/state.json` prevents double pushes)

## Safety

An auto-pusher can publish things you didn't mean to. Defaults are conservative:

- **Dry run is ON by default.** Nothing is committed until you use `--live` or set `"dry_run": false`.
- Never force-pushes; only pushes branches listed in `branches` (default `main`, `master`).
- Files matching `exclude_file_patterns` (`.env`, `*.pem`, `id_rsa*`, ...) are never staged.
- Added lines are scanned for private keys, AWS/GitHub/Slack tokens and hard-coded credentials. A hit aborts that repo's commit and unstages the files. The log names the finding but never prints the secret.
- Use `allowlist` to restrict the tool to specific repos. **Only point it at repos you own and want published.**

## Getting Started

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

1. Edit `config/settings.json` (set `scan_roots`, optionally `allowlist`).
2. List what it finds: `python main.py --discover`
3. Preview: `python main.py --once` (dry run)
4. Go live once: `python main.py --once --live`
5. Run the daily scheduler: `python main.py --live`

Tests: `pytest`

## Settings (`config/settings.json`)

| Key | Meaning |
|---|---|
| `scan_roots` | Directories searched for repos |
| `allowlist` | If non-empty, only these repo paths are managed |
| `max_depth` | How deep to search under each root |
| `exclude_dirs` / `exclude_file_patterns` | Never scanned / never committed |
| `schedule_time`, `timezone` | Daily run time (`HH:MM`, 24h); timezone optional, e.g. `Africa/Lagos` |
| `remote`, `branches` | Remote name; branches allowed to be pushed |
| `commit_message_prefix` | Prefix for generated commit messages |
| `push_retries`, `retry_delay_seconds` | Push retry behaviour |
| `use_watcher` | Track file activity with Watchdog |
| `dry_run` | Preview only |

## Module Responsibilities

| Module | Role |
|---|---|
| `main.py` | CLI; wires everything together |
| `config.py` | Loads and validates settings |
| `discovery.py` | Finds repositories |
| `watcher.py` | Tracks repos with file activity |
| `git_manager.py` | Git commands and the commit/push workflow |
| `security.py` | File exclusion rules and secret scanning |
| `scheduler.py` | Daily schedule, state, missed-run recovery |
| `logger.py` | Console and rotating file logging |

## Running automatically at login

Run `python main.py --live` under your OS service manager (systemd user service, launchd, or Windows Task Scheduler). Because missed runs are recovered on startup, it is fine if the machine was off at the scheduled time.

## Roadmap

- [x] Milestones 1-5: discovery, Git automation, monitoring, scheduling, error handling, security, tests
- [ ] Milestone 6: packaging (`pyproject.toml`, console entry point) and service files
