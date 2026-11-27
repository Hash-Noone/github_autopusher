from config import Settings
from discovery import discover_repos


def test_finds_repos_and_respects_excludes(tmp_path):
    (tmp_path / "a" / ".git").mkdir(parents=True)
    (tmp_path / "group" / "b" / ".git").mkdir(parents=True)
    (tmp_path / "node_modules" / "c" / ".git").mkdir(parents=True)
    cfg = Settings(scan_roots=[str(tmp_path)], exclude_dirs=["node_modules"])
    names = {p.name for p in discover_repos(cfg)}
    assert names == {"a", "b"}


def test_depth_limit(tmp_path):
    (tmp_path / "x" / "y" / "z" / ".git").mkdir(parents=True)
    assert discover_repos(Settings(scan_roots=[str(tmp_path)], max_depth=2)) == []
    assert len(discover_repos(Settings(scan_roots=[str(tmp_path)], max_depth=3))) == 1


def test_allowlist_restricts(tmp_path):
    (tmp_path / "a" / ".git").mkdir(parents=True)
    (tmp_path / "b" / ".git").mkdir(parents=True)
    cfg = Settings(scan_roots=[str(tmp_path)], allowlist=[str(tmp_path / "a")])
    assert [p.name for p in discover_repos(cfg)] == ["a"]
