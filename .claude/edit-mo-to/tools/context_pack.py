"""Context pack: only the rules one agent dispatch needs, instead of the whole preferences file.

usage: python context_pack.py <style> [--client name] [--generator higgsfield|google-flow [--model <id>]]
                              [--genre <id> [--genre <ad format id>]] --out pack.md
prints {"pack", "chars", "sections"}. Style: ugc | broll | claymation | pixar | product-ad | drama.
Drama and pixar packs also carry the director modules (director/engines/*.md); with --genre the chosen genre profile(s)
(the family base plus that `### <id>` section only), without it a one-line index of every genre to choose from.
Sections come from preferences.md by `## ` heading; the editor's my-preferences.md follows
under its own header (wins on conflict), then the client file. With a generator, the pack also carries that
generator's (and Higgsfield model's) limits from generators.json, with a warning when they are not verified.
Old names still work: `seedance` = Higgsfield · Seedance 2.0, `flow` = Google Flow.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import director_check as dc  # noqa: E402
import generators as gens  # noqa: E402
from machine import ROOT  # noqa: E402

STYLES = {"ugc": "UGC", "broll": "B-roll", "claymation": "Claymation", "pixar": "Pixar", "product-ad": "Product ad",
          "drama": "Drama", "cartoon-drama": "Drama"}   # cartoon-drama: old name of the drama agent


def _sections(text: str) -> dict[str, str]:
    """`## ` heading -> its full block (heading line included)."""
    out, name, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"##\s+(.+?)\s*$", line)
        if m:
            if name:
                out[name] = "\n".join(buf).rstrip()
            name, buf = m.group(1), [line]
        elif name:
            buf.append(line)
    if name:
        out[name] = "\n".join(buf).rstrip()
    return out


def _pick(secs: dict[str, str], wanted: list[str]) -> list[tuple[str, str]]:
    """Wanted headings in order; 'Known generation failures' matches by prefix."""
    picked = []
    for w in wanted:
        for name, block in secs.items():
            if name == w or (w.endswith("failures") and name.startswith(w)):
                picked.append((name, block))
                break
    return picked


def _gen_sections(rule: dict) -> list[str]:
    """preferences.md headings for this generator: the site, the site · model, and the row's own `prefs`."""
    site = gens.load()["generators"][rule["generator"]]["label"]
    return list(dict.fromkeys([site, rule["label"], *rule["prefs"]]))


ENGINES = ("brand", "story", "dialogue", "performance", "cinematography", "continuity", "sound-edit", "storyboard",
           "critique")   # director/engines/<name>.md, in the order the agent uses them


def _director(root: Path, genres: list[str]) -> tuple[list[str], list[str]]:
    """The drama agent's director modules: engines, then the chosen genre profile(s) or the genre index."""
    d = root / ".claude" / "edit-mo-to" / "director"
    if not (d / "genres.json").exists():
        if genres:
            raise SystemExit(f"--genre given but {d} has no genres.json")
        return [], []   # an install without the director modules: the pack is as before
    reg = dc.load_registry(d)
    parts, names = [], []
    readme = _sections((d / "README.md").read_text(encoding="utf-8")) if (d / "README.md").exists() else {}
    for name, block in readme.items():   # who decides what, and the only exceptions to the rules above
        if name.startswith(("Decisions", "Scoped exceptions")):
            parts.append(block.strip())
            names.append(f"director:{name.split(':')[0].split(' ')[0].lower()}")
    for e in ENGINES:
        parts.append((d / "engines" / f"{e}.md").read_text(encoding="utf-8").strip())
        names.append(f"director:{e}")
    if not genres:
        rows = [f"- `{k}`: {v['name']} ({reg['families'][v['family']]['name']}; shots {v['shot_s'][0]}–{v['shot_s'][1]} s, "
                f"≤ {v['wps']} words/s, laughs {'yes' if v['laughs'] else 'no'})" for k, v in reg["genres"].items()]
        parts.append("# Genre index (choose one; then the pack is rewritten with --genre)\n\n" + "\n".join(rows))
        names.append("director:genre-index")
        return parts, names
    bases_done = set()
    for gid in genres:
        g = reg["genres"].get(gid)
        if not g:
            raise SystemExit(f"unknown genre {gid!r}: one of {', '.join(reg['genres'])}")
        fam = reg["families"][g["family"]]
        base, secs = dc.profile_sections(d / fam["file"])
        if fam["file"] not in bases_done:
            parts.append(base.strip())
            bases_done.add(fam["file"])
            names.append(f"director:{g['family']}-base")
        limits = {k: g[k] for k in ("shot_s", "wps", "pause_s", "hook_s", "laughs", "moves", "dialogue_moves") if k in g}
        checks = dict(reg.get("family_checks", {}).get(g["family"], {}), **(g.get("checks") or {}))
        if checks:
            limits["checks"] = checks
        parts.append(secs[gid].strip() + f"\n- **Limits (genres.json, checked by director_check.py):** {json.dumps(limits)}")
        names.append(f"director:{gid}")
    return parts, names


def _look(root: Path, look: str) -> tuple[list[str], list[str]]:
    """A shared look module (director/looks/<look>.md), e.g. the Pixar look for the pixar and drama agents."""
    f = root / ".claude" / "edit-mo-to" / "director" / "looks" / f"{look}.md"
    if not f.exists():
        return [], []
    return [f.read_text(encoding="utf-8").strip()], [f"look:{look}"]


def _build(style: str, client: str | None, generator: str | None, root: Path,
           model: str | None = None, genres: list[str] | None = None,
           look: str | None = None) -> tuple[str, list[str]]:
    base = root / ".claude" / "edit-mo-to"
    wanted = ["General", "Prompts (all generators)"]
    rule = gens.rules(generator, model) if generator else None
    if rule:
        wanted += _gen_sections(rule)
    # Captions: the editor's caption look, which the plan's captions_style carries to step 10
    wanted += [STYLES[style.lower()], "Editing in CapCut", "Captions", "Known generation failures"]
    names, parts = [], []
    for name, block in _pick(_sections((base / "preferences.md").read_text(encoding="utf-8")), wanted):
        names.append(name)
        parts.append(block)
    if rule:   # the limits block goes right after the generator's own sections
        gen_names = set(_gen_sections(rule)) | {"Prompts (all generators)", "General"}
        at = max((i + 1 for i, n in enumerate(names) if n in gen_names), default=0)
        parts.insert(at, gens.describe(rule))
        names.insert(at, f"generator:{rule['label']}")
    mine = base / "my-preferences.md"
    if mine.exists():
        own = _pick(_sections(mine.read_text(encoding="utf-8")), wanted)
        if own:
            parts.append("# Editor's own rules (win on conflict)\n\n" + "\n\n".join(b for _, b in own))
            names += [f"mine:{n}" for n, _ in own]
    kind = STYLES[style.lower()]
    if look and kind != "Drama":
        raise SystemExit("--look is for the drama style only (the pixar style always gets the Pixar look)")
    if kind in ("Drama", "Pixar"):
        lparts, lnames = _look(root, "pixar" if kind == "Pixar" else (look or ""))
        if lparts:
            parts.append("# Look\n\n" + "\n\n".join(lparts))
            names += lnames
        dparts, dnames = _director(root, list(genres or []))
        if dparts:
            parts.append(f"# Director modules ({kind.lower()} agent)\n\nHow to direct. The rules above ({kind}, the "
                         "editor's own, the client) still win on conflict, except the scoped exceptions listed here.\n\n"
                         + "\n\n".join(dparts))
        names += dnames
    elif genres:
        raise SystemExit("--genre is for the drama and pixar styles only")
    if client:
        cf = base / "clients" / f"{client}.md"
        if cf.exists():
            parts.append("# Client\n\n" + cf.read_text(encoding="utf-8").strip())
            names.append(f"client:{client}")
    return "\n\n".join(parts) + "\n", names


def build_pack(style: str, client: str | None = None, generator: str | None = None, root: Path = ROOT,
               model: str | None = None, genres: list[str] | None = None, look: str | None = None) -> str:
    return _build(style, client, generator, Path(root), model, genres, look)[0]


def main(argv: list[str]) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # Windows consoles default to cp1252
    ap = argparse.ArgumentParser()
    ap.add_argument("style", choices=sorted(STYLES))
    ap.add_argument("--client")
    ap.add_argument("--generator", choices=gens.names())
    ap.add_argument("--model", help="the model id from generators.json (e.g. kling-3.0, veo-3.1-fast)")
    ap.add_argument("--genre", action="append", default=[],
                    help="drama and pixar: the genre id, then optionally a commercial ad-format id (director/genres.json)")
    ap.add_argument("--look", choices=["realistic", "cartoon", "pixar"],
                    help="drama only: the look; pixar adds the shared Pixar look (director/looks/pixar.md)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    pack, names = _build(a.style, a.client, a.generator, ROOT, a.model, a.genre, a.look)
    Path(a.out).write_text(pack, encoding="utf-8")
    print(json.dumps({"pack": a.out, "chars": len(pack), "sections": names}))


if __name__ == "__main__":
    main(sys.argv[1:])
