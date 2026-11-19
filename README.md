# GitHub Auto-Pusher

A Python-based automation tool that monitors local Git repositories and automatically commits and pushes daily changes to GitHub.

The goal is to reduce the need for manual Git operations while maintaining a consistent GitHub contribution workflow.

## Features

### Planned Features

- [ ] Automatically discover Git repositories within configured directories.
- [ ] Monitor file changes across discovered repositories.
- [ ] Track repositories with pending changes.
- [ ] Automatically commit changes once daily.
- [ ] Push commits to configured GitHub remote branches.
- [ ] Exclude sensitive files and unnecessary directories.
- [ ] Handle network failures and Git errors gracefully.
- [ ] Maintain activity logs.
- [ ] Recover missed scheduled pushes when the application restarts.

## Tech Stack

- **Language:** Python
- **File Monitoring:** Watchdog
- **Git Operations:** Python subprocess
- **Scheduling:** APScheduler
- **Configuration:** JSON
- **Logging:** Python logging
- **Testing:** Pytest

## Project Structure

```text
github_autopusher/
├── main.py
├── config.py
├── discovery.py
├── watcher.py
├── git_manager.py
├── scheduler.py
├── security.py
├── logger.py
├── config/
├── data/
├── logs/
├── tests/
├── .gitignore
├── requirements.txt
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone <repository-url>
cd github_autopusher
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure monitored directories

Configure the directories you want the application to monitor in `config/settings.json`.

### 5. Run the application

```bash
python main.py
```

## Development Roadmap

- [ ] **Milestone 1:** Git repository discovery.
- [ ] **Milestone 2:** Git operations and automation.
- [ ] **Milestone 3:** Filesystem monitoring.
- [ ] **Milestone 4:** Daily scheduling.
- [ ] **Milestone 5:** Error handling, security and testing.
- [ ] **Milestone 6:** Packaging and deployment.

## Safety Consider