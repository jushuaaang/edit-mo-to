"""The brief for the fresh outside judge (realistic drama film method, stage 7; looks/realistic.md §3).

The writer of a prompt reads what they meant; a fresh reader only reads what is written, and so does the generator.
So the judge is a FRESH agent (never a fork) that gets this brief and nothing of our reasoning. It writes
<video_folder>/storyboard/judge.json; director_check.py blocks the prompts until that verdict is GO with no MUST and
matches the current prompts2.json (by sha1).

  judge_brief.py <video_folder> [--prompts <prompts2.json> ...]
                                           write storyboard/judge_BRIEF.md (prompts default: in the video folder;
                                           edit-mo-to keeps them in {tmp}/reports/<job>/, so pass --prompts)
  judge_brief.py --sha1 <prompts2.json>    print the sha1 the verdict must carry
"""
import hashlib
import json
import sys
from pathlib import Path

CHECKLIST = """\
Check, in this order, and only from what the files say:
1. Script: every spoken word in the prompts equals the script word for word; hard words use the spelling in
   cast/words.json inside the quotes; nothing else is in quotes.
2. Board: each prompt matches its storyboard beat(s): camera, size, side, eyeline (camera side = eyeline side), never
   into the lens, never a wide the board did not plan, at most 2 speakers per clip.
3. Props: where each handled object starts and ends in every shot; would a viewer know where it came from and where
   it went? No prop appears, moves or changes state without a shot that shows it.
4. Actions: every action plays start -> action -> end; the next shot opens on that end state; every link of an
   action chain is on screen and has its sound.
5. Geography: the same SET / FLOOR / LIGHT words in every prompt of a room; the 180 line holds across the scene; what
   is behind each person matches the camera's BEHIND / NOT lines.
6. References and voices: each attachment has one stated job; each speaker has their voice lock; the listener keeps
   their lips closed.
7. Story with the sound off: the feeling and who-is-where read from the pictures alone.
8. Generator traps (looks/realistic.md §5): polish words, negated features, ownerless hands, "line/queue", a soft
   background without EMPTY, shouted lines, prompts too long for Flow.
"""


def sha1_of(path: Path) -> str:
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()


def verdict_path(folder: Path, prompts: Path) -> Path:
    """One verdict file per prompts file (several timelines = several prompts2.json), keyed by the file's path."""
    key = hashlib.sha1(str(Path(prompts).resolve()).encode()).hexdigest()[:8]
    return Path(folder) / "storyboard" / f"judge_{key}.json"


def find_prompts(folder: Path) -> list[Path]:
    return [p for p in (folder / "prompts2.json", folder / "storyboard" / "prompts2.json") if p.exists()]


def _inputs(folder: Path, prompts: list[Path]) -> list[str]:
    sb = folder / "storyboard"
    cands = [folder / "refs" / "brief.txt", sb / "direction.json", sb / "storyboard.json", *prompts,
             folder / "cast" / "words.json", folder / "cast" / "voices.json"]
    return [str(p) for p in cands if Path(p).exists()]


def build_brief(folder: Path, prompts: list[Path] | None = None) -> tuple[str, list[str]]:
    folder = Path(folder)
    prompts = [Path(p) for p in (prompts or find_prompts(folder))]
    inputs = _inputs(folder, prompts)
    outs = "".join(f"- for {p}: write {verdict_path(folder, p)} with \"prompts_sha1\": \"{sha1_of(p)}\"\n"
                   for p in prompts)
    text = (
        "# Outside judge brief\n\n"
        "You are a fresh judge. You have not seen how these prompts were written and must not ask. Read ONLY these "
        "files:\n\n" + "\n".join(f"- {p}" for p in inputs) + "\n\n" + CHECKLIST +
        "\nFor each prompts file, write its verdict JSON:\n" + outs +
        '{"verdict": "GO" or "FIX", "prompts_sha1": "<as above>", "must": [...], "should": [...], '
        '"not_checked": [...]}\n'
        "Each MUST names the prompt id and the exact change. GO only when MUST is empty. Put anything you could not "
        "judge from the files in not_checked. (Older jobs: storyboard/judge.json is also read.)\n")
    return text, inputs


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "--sha1":
        print(sha1_of(Path(argv[1])))
        return 0
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    folder = Path(argv[0])
    rest = argv[1:]
    prompts = [Path(rest[i + 1]) for i, a in enumerate(rest) if a == "--prompts" and i + 1 < len(rest)]
    text, inputs = build_brief(folder, prompts or None)
    (folder / "storyboard").mkdir(parents=True, exist_ok=True)
    brief = folder / "storyboard" / "judge_BRIEF.md"
    brief.write_text(text, encoding="utf-8")
    ps = prompts or find_prompts(folder)
    print(json.dumps({"brief": str(brief), "inputs": inputs,
                      "verdicts": {str(p): str(verdict_path(folder, p)) for p in ps}}, indent=1))
    return 0 if ps else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
