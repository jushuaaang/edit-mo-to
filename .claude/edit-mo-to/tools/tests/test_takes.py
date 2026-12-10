"""takes.py: the per-clip takes ledger (3 takes, then flag). A corrupt ledger fails closed."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import takes  # noqa: E402


def test_first_fail_allows_retry(tmp_path):
    takes.record(tmp_path, "C07", "c07_t1.mp4", "fail", ["a"])
    assert takes.status(tmp_path, "C07") == {"takes": 1, "passed": False, "allowed": True}


def test_pass_stops_retries(tmp_path):
    takes.record(tmp_path, "C07", "c07_t1.mp4", "fail", ["a"])
    takes.record(tmp_path, "C07", "c07_t2.mp4", "pass", [])
    assert takes.status(tmp_path, "C07")["allowed"] is False
    assert takes.best(tmp_path, "C07")["verdict"] == "pass"
    with pytest.raises(takes.TakeLimit):
        takes.record(tmp_path, "C07", "c07_t3.mp4", "fail", ["x"])


def test_fourth_take_refused_and_flagged(tmp_path):
    for n, reasons in enumerate([["a", "b"], ["a"], ["a", "b", "c"]], 1):
        takes.record(tmp_path, "C07", f"c07_t{n}.mp4", "fail", reasons)
    with pytest.raises(takes.TakeLimit):
        takes.record(tmp_path, "C07", "c07_t4.mp4", "fail", ["a"])
    assert takes.flagged(tmp_path) == [{"id": "C07", "file": "c07_t2.mp4", "reasons": ["a"]}]


def test_cli_record_past_limit_exits_2(tmp_path):
    cli = [sys.executable, str(TOOLS / "takes.py")]
    for n in range(3):
        r = subprocess.run([*cli, "record", str(tmp_path), "C07", f"t{n}.mp4", "--verdict", "fail", "--reason", "x"],
                           capture_output=True, text=True)
        assert r.returncode == 0
    r = subprocess.run([*cli, "record", str(tmp_path), "C07", "t4.mp4", "--verdict", "fail"],
                       capture_output=True, text=True)
    assert r.returncode == 2
    assert json.loads(r.stdout)["ok"] is False


def test_unreadable_ledger_fails_closed(tmp_path):
    (tmp_path / ".edit-mo-to").mkdir()
    (tmp_path / ".edit-mo-to" / "takes.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(Exception):
        takes.record(tmp_path, "C07", "t1.mp4", "fail", ["a"])
    assert (tmp_path / ".edit-mo-to" / "takes.json").read_text(encoding="utf-8") == "{not json"
