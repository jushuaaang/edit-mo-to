"""Cast, voice and word locks for realistic drama (film method stage 6; director/looks/realistic.md §3).

  drama_lock.py check <video_folder>     {"ok", "errors", "warnings"}

<video_folder>/cast/voices.json  {"CHAR-n": {"profile", "ref", "ref_s", "generator": "flow"|"seedance"}}
    Flow: `ref` is the character's first approved pilot clip (null until the pilot: a warning).
    Seedance: `ref` is a 10-15 s voice sample used as the audio reference on every clip (`ref_s` >= 9.5).
<video_folder>/cast/words.json   {"<script word>": {"say", "hear": [...], "speaker", "status": "locked"|"watch"}}
    `say` is the spelling written inside the quotes of every prompt (tested in the speaker's voice); `hear` is what
    unprompted Whisper must write. Every word in direction.json `hard_words` and the product name needs an entry.
"""
import json
import re
import sys
from pathlib import Path

NARRATOR = "VO"
SEEDANCE_MIN_S = 9.5
WORD = re.compile(r"[\w'-]+", re.UNICODE)


def normalise(word: str) -> str:
    return re.sub(r"[^\w]", "", str(word).lower())


def has_word(text: str, word: str) -> bool:
    """`word` (one or more words) appears in `text`, ignoring case and punctuation, as whole words."""
    toks = [normalise(t) for t in WORD.findall(str(text))]
    want = [normalise(t) for t in WORD.findall(str(word))]
    n = len(want)
    return bool(n) and any(toks[i:i + n] == want for i in range(len(toks) - n + 1))


def _load(p: Path) -> dict | None:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _direction(folder: Path) -> dict:
    for p in (folder / "storyboard" / "direction.json", folder / "direction.json"):
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    return {}


def check(folder: Path) -> dict:
    folder = Path(folder)
    errors, warnings = [], []
    d = _direction(folder)
    voices = _load(folder / "cast" / "voices.json")
    words = _load(folder / "cast" / "words.json")
    speakers = sorted({r.get("character") for r in d.get("script") or []
                       if r.get("character") not in (None, NARRATOR)})
    if voices is None:
        errors.append("cast/voices.json missing: one voice entry per speaking character before any scene clip")
        voices = {}
    for c in speakers:
        v = voices.get(c)
        if not v:
            errors.append(f"{c}: no entry in cast/voices.json (profile + reference)")
            continue
        if not str(v.get("profile") or "").strip():
            errors.append(f"{c}: voices.json profile missing (the VOICE line pasted into every clip)")
        if v.get("generator") == "seedance":
            if not v.get("ref") or (v.get("ref_s") or 0) < SEEDANCE_MIN_S:
                errors.append(f"{c}: Seedance voice sample must be >= {SEEDANCE_MIN_S} s of clean speech (has {v.get('ref_s')})")
        elif not v.get("ref"):
            warnings.append(f"{c}: no voice reference yet: set it to the character's first approved clip after the pilot")
    if words is None:
        errors.append("cast/words.json missing: every hard word and the product name with its tested spelling")
        words = {}
    hard = list(d.get("hard_words") or [])
    brief = d.get("brief") or {}
    product = brief.get("product_name") or str(brief.get("product") or "").split(":")[0].strip()
    if product:
        hard.append(product)
    keys = {normalise(k) for k in words}
    for w in hard:
        if normalise(w) not in keys:
            errors.append(f"hard word {w!r} has no entry in cast/words.json (test 3-4 spellings in its speaker's voice)")
    for k, v in words.items():
        if k.startswith("_"):
            continue
        if not v.get("say"):
            errors.append(f"words.json {k!r}: 'say' missing (the spelling written inside the quotes)")
        if not v.get("hear"):
            errors.append(f"words.json {k!r}: 'hear' missing (what unprompted Whisper must write)")
    for r in d.get("script") or []:
        if r.get("character") not in (None, NARRATOR) and re.search(r"\d", str(r.get("text") or "")):
            warnings.append(f"script line {r.get('n')}: write numbers as words, the way they must be said")
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] != "check":
        print(__doc__)
        return 2
    r = check(Path(argv[1]))
    print(json.dumps(r, indent=1, ensure_ascii=False))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
