# GitHub Auto-Pusher

## Overview

GitHub Auto-Pusher is a local utility that discovers Git repositories and previews a daily commit-and-push workflow. When you opt in to live mode, it syncs eligible changes to the configured remote.

## Problem Statement

It is easy to forget to push changes across several local repositories. Automating that routine is useful, but only if you can preview what the tool will touch and restrict which repositories it manages.

**Key Features**

- Discover repositories under configured roots or limit discovery to an explicit allowlist.
- Schedule a daily cycle or run one on demand. The tool retries failed pushes and handles Git errors per repository.
- Optionally track file activity with Watchdog. Sync cycles still check every eligible repository.

**Safety**

An auto-pusher can publish things you didn't mean to. Defaults are conservative:

- **Dry run is on by default.** It does not stage, commit, or push. Use `--dry-run` to force a preview even if your settings enable live mode.
- The tool never force-pushes. It uses the current branch, restricted to `main` and `master` by default. An empty `branches` list removes that filter.
- Matching paths (such as `.env`, `*.pem`, and `id_rsa*`) are excluded when staging changes. In live mode, the tool checks added lines in the staged diff for likely secrets. A finding blocks that repository's commit, unstages the files staged for that attempt, and logs the finding type and path, not the secret value.
- Secret scanning is not a guarantee and does not review commits that already exist. Use an explicit `allowlist`, review your changes and unpushed commits, and **only point the tool at repositories you own and want published**.

## Tech Stack

- Python and the Git CLI
- APScheduler for daily scheduling
- Watchdog for optional file activity monitoring
- pytest for tests

**Install and run**

From the repository root, with Python 3 and Git available:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

1. Edit [`config/settings.json`](config/settings.json) to set `scan_roots` and, preferably, an explicit `allowlist`. To use a different settings file, pass `--config path/to/settings.json`.
2. List eligible repositories: `python main.py --discover`.
3. Preview one cycle: `python main.py --once` with the default settings, or `python main.py --once --dry-run` to force a preview.
4. After reviewing the preview, run live once with `python main.py --once --live`, or start the live daily scheduler with `python main.py --live`.

Run the test suite with `pytest`. Git integration tests use disposable local repositories and local remotes.

## Deployment

Run locally under a systemd user service, launchd, or Windows Task Scheduler to start the daily scheduler at login. Use your virtual environment's Python executable with `main.py --live` once you have verified the settings and preview. For live runs, the service user needs a Git identity and access to the configured remote.

If today's scheduled time has already passed according to the machine's local clock, startup runs a catch-up cycle. It does not replay earlier days.

## Architecture & Design Decisions

Discovery finds eligible repositories, and each cycle checks their Git status. In live mode the tool stages permitted changes, checks the staged diff, then commits and pushes to the configured remote. It can also push existing local commits that are ahead of the remote-tracking branch. Successful pushes are recorded in `data/state.json` so subsequent cycles skip those repositories for the rest of the day. Activity is written to the console and a rotating log at `logs/activity.log`.

**Settings (`config/settings.json`)**

| Key | Meaning |
|---|---|
| `scan_roots` | Directories searched for repos |
| `allowlist` | If non-empty, only these repo paths are managed |
| `max_depth` | How deep to search under each root |
| `exclude_dirs` / `exclude_file_patterns` | Directories skipped during discovery and staging / file patterns excluded from staging |
| `schedule_time`, `timezone` | Daily run time (`HH:MM`, 24h); timezone optional, e.g. `Africa/Lagos` |
| `remote`, `branches` | Remote name (`origin` by default); allowed branches (`main`, `master` by default) |
| `commit_message_prefix` | Prefix for generated commit messages |
| `push_retries`, `retry_delay_seconds` | Push retry behaviour |
| `use_watcher` | Track file activity with Watchdog (off by default) |
| `dry_run` | Preview only (on by default); set to `false` to default to live mode |

**Module responsibilities**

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

## Current Status

The CLI, repository discovery, Git workflow, optional monitoring, daily scheduler, and safety checks are implemented and tested.

## Future Improvements

- Add packaging with `pyproject.toml` and a console entry point.
- Provide service files for running the scheduler at login.

## Why This Project Exists

The project reduces repetitive Git work across local repositories while keeping repository selection and the decision to publish under your control.

## Author

Built by Moikpe.
