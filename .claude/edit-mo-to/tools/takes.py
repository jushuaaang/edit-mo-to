"""Takes ledger for edit-lahat: each generated clip gets at most MAX_TAKES takes, then it is flagged. Standard library only.

    takes.py record "<video folder>" <id> <file> --verdict pass|fail [--reason R ...]
    takes.py status "<video folder>" <id>
    takes.py best "<video folder>" <id>
    takes.py flagged "<video folder>"

Takes are kept in <video folder>/.edit-mo-to/takes.json ({"takes": {id: [{take, file, verdict, reasons, at}]}}),
written atomically. A takes.json that can't be read refuses (fail closed: a reset would hand out fresh takes).
`record` past the limit (MAX_TAKES takes, or a pass already) prints {"ok": false, "error"} and exits 2. Prints JSON.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from collect_download import open_new

MAX_TAKES = 3
VERDICTS = ("pass", "fail")


class TakeLimit(Exception):
    pass


class LedgerError(Exception):
    pass


def _path(folder: Path) -> Path:
    return Path(folder).resolve() / ".edit-mo-to" / "takes.json"


def _read(folder: Path) -> dict:
    path = _path(folder)
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError as e:
        raise LedgerError(f"can't read {path} ({e}); fix or delete it, then try again") from None
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    ledger = data.get("takes") if isinstance(data, dict) else None
    if not isinstance(ledger, dict) or not all(
            isinstance(v, list) and all(isinstance(t, dict) for t in v) for v in ledger.values()):
        raise LedgerError(f"{path} is damaged; fix or delete it, then try again")
    return ledger


def _write(folder: Path, ledger: dict) -> None:
    path = _path(folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f".{path.name}.part")
    try:
        with open_new(part) as f:
            f.write(json.dumps({"takes": ledger}, ensure_ascii=False, indent=1).encode("utf-8"))
        os.replace(part, path)
    finally:
        part.unlink(missing_ok=True)


def status(folder: Path, pid: str) -> dict:
    mine = _read(folder).get(pid, [])
    passed = any(t.get("verdict") == "pass" for t in mine)
    return {"takes": len(mine), "passed": passed, "allowed": not passed and len(mine) < MAX_TAKES}


def record(folder: Path, pid: str, file: str, verdict: str, reasons: list) -> dict:
    if verdict not in VERDICTS:
        raise ValueError(f"verdict must be one of {VERDICTS}, got {verdict!r}")
    ledger = _read(folder)
    mine = ledger.get(pid, [])
    if any(t.get("verdict") == "pass" for t in mine):
        raise TakeLimit(f"{pid} already has a passing take; no more takes")
    if len(mine) >= MAX_TAKES:
        raise TakeLimit(f"{pid} already has {MAX_TAKES} takes; flag it instead of retrying")
    entry = {"take": len(mine) + 1, "file": file, "verdict": verdict, "reasons": list(reasons),
             "at": datetime.now().astimezone().isoformat(timespec="seconds")}
    ledger[pid] = mine + [entry]
    _write(folder, ledger)
    return entry


def _best(mine: list):
    if not mine:
        return None
    for t in mine:
        if t.get("verdict") == "pass":
            return t
    return min(reversed(mine), key=lambda t: len(t.get("reasons") or []))   # fewest reasons; latest on a tie


def best(folder: Path, pid: str):
    return _best(_read(folder).get(pid, []))


def flagged(folder: Path) -> list:
    out = []
    for pid, mine in _read(folder).items():
        if len(mine) >= MAX_TAKES and not any(t.get("verdict") == "pass" for t in mine):
            b = _best(mine)
            out.append({"id": pid, "file": b["file"], "reasons": b.get("reasons") or []})
    return out


def main(argv=None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("folder")
    r.add_argument("id")
    r.add_argument("file")
    r.add_argument("--verdict", required=True, choices=VERDICTS)
    r.add_argument("--reason", action="append", default=[])
    for name in ("status", "best"):
        s = sub.add_parser(name)
        s.add_argument("folder")
        s.add_argument("id")
    sub.add_parser("flagged").add_argument("folder")
    a = p.parse_args(argv)
    try:
        if a.cmd == "record":
            result = {"ok": True, **record(Path(a.folder), a.id, a.file, a.verdict, a.reason)}
        elif a.cmd == "status":
            result = status(Path(a.folder), a.id)
        elif a.cmd == "best":
            result = best(Path(a.folder), a.id)
        else:
            result = flagged(Path(a.folder))
    except TakeLimit as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        sys.exit(2)
    except (LedgerError, OSError) as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        sys.exit(1)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
