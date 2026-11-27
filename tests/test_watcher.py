from watcher import RepoWatcher


def test_maps_files_to_repo_and_ignores_git_and_excluded(tmp_path):
    repo = tmp_path / "proj"
    (repo / ".git").mkdir(parents=True)
    w = RepoWatcher([repo], ["node_modules"])
    assert w.repo_for(repo / "src" / "a.py") == repo.resolve()
    assert w.repo_for(repo / ".git" / "index") is None
    assert w.repo_for(repo / "node_modules" / "x.js") is None
    assert w.repo_for(tmp_path / "elsewhere.txt") is None
