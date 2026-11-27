import subprocess

from config import Settings
from git_manager import GitRepo, sync_repo

from conftest import git


def remote_count(repo):
    out = subprocess.run(["git", "-C", str(repo), "rev-list", "--count", "origin/main"],
                         capture_output=True, text=True).stdout
    return int(out)


def test_commits_and_pushes_changes(repo):
    (repo / "new.py").write_text("print(1)\n")
    res = sync_repo(GitRepo(repo), Settings(), dry_run=False)
    git(repo, "fetch", "origin")
    assert res.status == "pushed"
    assert remote_count(repo) == 2


def test_dry_run_changes_nothing(repo):
    (repo / "new.py").write_text("x\n")
    res = sync_repo(GitRepo(repo), Settings(), dry_run=True)
    assert res.status == "dry-run"
    assert GitRepo(repo).changed_files() == ["new.py"]


def test_no_changes(repo):
    assert sync_repo(GitRepo(repo), Settings(), dry_run=False).status == "nothing"


def test_blocked_file_is_never_committed(repo):
    (repo / ".env").write_text("TOKEN=abc\n")
    (repo / "ok.py").write_text("print(2)\n")
    res = sync_repo(GitRepo(repo), Settings(), dry_run=False)
    tracked = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True).stdout
    assert res.status == "pushed"
    assert "ok.py" in tracked and ".env" not in tracked


def test_secret_in_diff_blocks_commit(repo):
    (repo / "cfg.py").write_text("k = 'AKIAABCDEFGHIJKLMNOP'\n")
    res = sync_repo(GitRepo(repo), Settings(), dry_run=False)
    assert res.status == "blocked"
    assert GitRepo(repo).staged_files() == []


def test_disallowed_branch_skipped(repo):
    git(repo, "checkout", "-b", "feature")
    (repo / "f.py").write_text("x\n")
    assert sync_repo(GitRepo(repo), Settings(), dry_run=False).status == "skipped"


def test_pushes_previously_unpushed_commits(repo):
    (repo / "a.py").write_text("x\n")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "local only")
    assert sync_repo(GitRepo(repo), Settings(), dry_run=False).status == "pushed"
