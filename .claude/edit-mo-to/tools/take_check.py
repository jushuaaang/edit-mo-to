"""Take choice for realistic drama clips, right after each clip renders (film method stage 9; looks/realistic.md §8).

Not an export gate: it decides whether ONE fresh clip is kept or retried, before it ever reaches the edit.

  take_check.py <clip.mp4> --video-folder <vf> (--beat SB-n | --beats SB-3,SB-4)

Prints {"verdict": PASS|CHECK|FAIL, "words": {...}, "voice": {...}, "lips": {...}}; exit 1 on FAIL.
- words: two Whisper models (small.en, medium.en), no prompt; every script word heard, nothing added by both, no line
  twice, every cast/words.json hard word heard in one of its `hear` forms. A shot with no line: only "no invented
  speech" (both models hear words -> CHECK).
- voice: speaker embedding (speechbrain ECAPA) of the clip vs cast/voices.json refs: PASS >= 0.45, CHECK 0.30-0.45 or
  under 1 s of speech, FAIL < 0.30 or closer to another character. SKIP while the speaker has no reference yet.
- lips: lip_sync.measure_lag minus the normal voice-after-lips lag (lip_sync.DEFAULT_LAG, fixed by audio_lead in
  the edit): |off| >= 3 frames FAIL, 2 frames CHECK; unmeasurable -> SKIP.
"""
import argparse
import json
import re
import sys
from pathlib import Path

FILLERS = {"oh", "uh", "um", "uhm", "hmm", "mm", "ah", "er", "erm"}
ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
        "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
PASS_SIM, FAIL_SIM, MIN_SPEECH_S = 0.45, 0.30, 1.0


def _num(n: int) -> list[str]:
    if n < 20:
        return [ONES[n]]
    if n < 100:
        return [TENS[n // 10]] + ([ONES[n % 10]] if n % 10 else [])
    if n < 1000:
        return [ONES[n // 100], "hundred"] + (_num(n % 100) if n % 100 else [])
    if n < 1_000_000:
        return _num(n // 1000) + ["thousand"] + (_num(n % 1000) if n % 1000 else [])
    return [str(n)]


def tokens(text: str) -> list[str]:
    """Lowercase words with fillers dropped and digits spelled as said ("$600" -> six hundred dollars)."""
    out = []
    for raw in re.findall(r"\$?[\d,]+|[\w']+", str(text or "").lower()):
        if raw[0] == "$" or raw[0].isdigit():
            digits = raw.lstrip("$").replace(",", "")
            if digits.isdigit():
                out += _num(int(digits)) + (["dollars"] if raw[0] == "$" else [])
            continue
        if raw not in FILLERS:
            out.append(raw)
    return out


def _count_seq(toks: list[str], seq: list[str]) -> int:
    n = len(seq)
    return sum(toks[i:i + n] == seq for i in range(len(toks) - n + 1)) if n else 0


def _canon(heard: list[str], s: list[str], hard: dict) -> list[str]:
    """Each accepted `hear` form of a hard word in the script, mapped back to the script word's tokens."""
    out = list(heard)
    for word, v in (hard or {}).items():
        want = tokens(word)
        if word.startswith("_") or not want or not set(want) <= set(s):
            continue
        for form in (v or {}).get("hear") or []:
            f = tokens(form)
            i = 0
            while f and i <= len(out) - len(f):
                if out[i:i + len(f)] == f:
                    out[i:i + len(f)] = want
                    i += len(want)
                else:
                    i += 1
    return out


def score_words(script: str, heard_a: list[str], heard_b: list[str], hard: dict) -> dict:
    s = tokens(script)
    if not s:                                   # a shot with no line
        invented = bool(heard_a) and bool(heard_b)
        return {"verdict": "CHECK" if invented else "PASS", "missing": [], "added": [],
                "hard_missing": [], "invented": invented}
    raw_a, raw_b = heard_a, heard_b
    heard_a, heard_b = _canon(heard_a, s, hard), _canon(heard_b, s, hard)
    miss_a = [w for w in dict.fromkeys(s) if w not in heard_a]
    miss_b = [w for w in dict.fromkeys(s) if w not in heard_b]
    missing = [w for w in miss_a if w in miss_b]
    added = [w for w in dict.fromkeys(heard_a) if w not in s and w in heard_b]
    twice = _count_seq(heard_a, s) >= 2 and _count_seq(heard_b, s) >= 2
    hard_missing = []
    joined = " " + " ".join(raw_a) + " | " + " ".join(raw_b) + " "
    for word, v in (hard or {}).items():
        if word.startswith("_") or not set(tokens(word)) <= set(s):
            continue
        forms = [" ".join(tokens(h)) for h in (v or {}).get("hear") or [word]]
        if not any(f" {f} " in joined for f in forms if f):
            hard_missing.append(word)
    if missing or added or twice or hard_missing:
        verdict = "FAIL"
    elif miss_a or miss_b:
        verdict = "CHECK"
    else:
        verdict = "PASS"
    return {"verdict": verdict, "missing": missing, "added": added, "hard_missing": hard_missing,
            "said_twice": twice, "one_model_missed": sorted(set(miss_a) ^ set(miss_b))}


def score_voice(sim_self: float | None, sim_others: dict, dur_s: float) -> str:
    if sim_self is None:
        return "SKIP"
    if any(v > sim_self for v in (sim_others or {}).values()) or sim_self < FAIL_SIM:
        return "FAIL"
    if sim_self < PASS_SIM or dur_s < MIN_SPEECH_S:
        return "CHECK"
    return "PASS"


def score_lips(off_s: float | None, fps: float) -> str:
    if off_s is None:
        return "SKIP"
    frames = abs(off_s) * fps
    return "FAIL" if frames >= 3 - 1e-6 else "CHECK" if frames >= 2 - 1e-6 else "PASS"


def verdict(parts: dict) -> str:
    vals = set(parts.values())
    return "FAIL" if "FAIL" in vals else "CHECK" if "CHECK" in vals else "PASS"


# --- the CLI (models load only here) ----------------------------------------------

def has_audio(clip: Path) -> bool:
    import subprocess
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                        str(clip)], capture_output=True, text=True)
    return bool(r.stdout.strip())


def _transcribe(clip: Path, model: str) -> list[str]:
    from faster_whisper import WhisperModel
    import media_timing
    m = WhisperModel(model, device="auto", compute_type="int8")
    segs, _ = m.transcribe(media_timing._load_16k(clip), language="en", vad_filter=True)
    return tokens(" ".join(s.text for s in segs if getattr(s, "no_speech_prob", 0) < 0.3))


def _embed(path: Path):
    from speechbrain.inference.speaker import EncoderClassifier
    import torch
    import media_timing
    enc = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb")
    wav = torch.tensor(media_timing._load_16k(path)).unsqueeze(0)
    return enc.encode_batch(wav).squeeze()


def _cos(a, b) -> float:
    import torch
    return float(torch.nn.functional.cosine_similarity(a, b, dim=0))


def run(clip: Path, vf: Path, beat_ids: list[str]) -> dict:
    sb = json.loads((vf / "storyboard" / "storyboard.json").read_text(encoding="utf-8"))
    beats = [b for b in sb.get("beats") or [] if b.get("id") in beat_ids]
    dlg = [x for b in beats for x in (b.get("direction") or {}).get("dialogue") or [] if x.get("char") != "VO"]
    script = " ".join(x.get("text", "") for x in dlg)
    wj, vj = vf / "cast" / "words.json", vf / "cast" / "voices.json"
    hard = json.loads(wj.read_text(encoding="utf-8")) if wj.exists() else {}
    voices = json.loads(vj.read_text(encoding="utf-8")) if vj.exists() else {}
    if not has_audio(clip):
        words = score_words(script, [], [], hard) if not script else {
            "verdict": "FAIL", "missing": tokens(script), "added": [], "hard_missing": [], "why": "clip has no audio"}
        return {"verdict": words["verdict"], "words": words, "voice": {"verdict": "SKIP"}, "lips": {"verdict": "SKIP"}}
    words = score_words(script, _transcribe(clip, "small.en"), _transcribe(clip, "medium.en"), hard)
    voice = {"verdict": "SKIP"}
    speakers = {x.get("char") for x in dlg}
    if len(speakers) == 1 and dlg:
        spk = speakers.pop()
        refs = {c: v.get("ref") for c, v in voices.items() if v.get("ref")}
        if spk in refs:
            e = _embed(clip)
            sims = {c: _cos(e, _embed(vf / r)) for c, r in refs.items()}
            dur = sum(len(tokens(x.get("text"))) for x in dlg) / 3.0
            shown = {c: round(v, 3) for c, v in sims.items()}
            voice = {"verdict": score_voice(sims.pop(spk), sims, dur), "speaker": spk, "similarity": shown}
    elif len(speakers) > 1:
        voice = {"verdict": "CHECK", "why": "two speakers in one clip: judge each voice by ear"}
    lips = {"verdict": "SKIP"}
    if dlg:
        import lip_sync
        m = lip_sync.measure_lag(str(clip))
        off = m["lag"] - lip_sync.DEFAULT_LAG if m.get("source") == "lips" else None
        lips = {"verdict": score_lips(off, lip_sync._fps(str(clip))), **m}
    parts = {"words": words["verdict"], "voice": voice["verdict"], "lips": lips["verdict"]}
    return {"verdict": verdict(parts), "words": words, "voice": voice, "lips": lips}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--video-folder", required=True)
    ap.add_argument("--beat")
    ap.add_argument("--beats")
    a = ap.parse_args(argv)
    ids = a.beats.split(",") if a.beats else [a.beat] if a.beat else []
    if not ids:
        ap.error("--beat or --beats")
    r = run(Path(a.clip), Path(a.video_folder), ids)
    print(json.dumps(r, indent=1, default=str))
    return 1 if r["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
