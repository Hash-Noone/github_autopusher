from datetime import date

from config import Settings
from scheduler import StateStore, run_cycle


def test_state_roundtrip(tmp_path):
    s = StateStore(tmp_path / "state.json")
    s.mark(tmp_path / "r", date(2026, 1, 1))
    s2 = StateStore(tmp_path / "state.json")
    assert s2.done_today(tmp_path / "r", date(2026, 1, 1))
    assert not s2.done_today(tmp_path / "r", date(2026, 1, 2))


def test_cycle_pushes_once_per_day(repo, tmp_path):
    cfg = Settings(scan_roots=[str(repo.parent)], dry_run=False, retry_delay_seconds=0)
    state = StateStore(tmp_path / "state.json")
    (repo / "a.py").write_text("1\n")
    first = run_cycle(cfg, state, dry_run=False)
    assert list(first.values())[0].status == "pushed"
    (repo / "b.py").write_text("2\n")
    assert run_cycle(cfg, state, dry_run=False) == {}  # already done today


def test_dry_run_does_not_mark_state(repo, tmp_path):
    cfg = Settings(scan_roots=[str(repo.parent)])
    state = StateStore(tmp_path / "state.json")
    run_cycle(cfg, state, dry_run=True)
    assert not (tmp_path / "state.json").exists()
