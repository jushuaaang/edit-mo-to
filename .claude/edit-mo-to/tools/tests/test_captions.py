import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import captions  # noqa: E402


def _w(spec):
    """[(word, start, end), ...] -> word dicts."""
    return [{"word": w, "start": s, "end": e} for w, s, e in spec]


def _texts(chunks):
    return [c["text"] for c in chunks]


def test_chunks_cut_at_punctuation_and_pause():
    words = _w([("Hi", 0.0, 0.2), ("there,", 0.25, 0.5), ("friend.", 0.55, 0.9),
                ("How", 1.3, 1.5), ("are", 1.55, 1.7), ("you", 1.75, 2.0)])
    out = captions.chunk(words)
    assert _texts(out) == ["Hi there, friend.", "How are you"]
    assert out[0]["start"] == 0.0
    assert out[0]["end"] == pytest.approx(1.3)          # gap 0.4 is under the long pause: held to the next chunk
    assert out[1]["end"] == pytest.approx(2.3)
    assert [w["word"] for w in out[1]["words"]] == ["How", "are", "you"]


def test_no_one_word_orphan_and_number_glue():
    words = _w([("Save", 0.0, 0.3), ("50", 0.35, 0.6), ("%", 0.6, 0.9), ("today", 0.95, 1.3), ("now", 1.35, 1.6)])
    out = captions.chunk(words)
    assert all(len(c["words"]) > 1 for c in out)
    assert any(["50", "%"] == [w["word"] for w in c["words"]][i:i + 2]
               for c in out for i in range(len(c["words"])))
    assert " ".join(_texts(out)) == "Save 50 % today now"


def test_short_chunk_merges():
    # "gamma delta," is on screen 0.3 s: it joins its neighbour in the same sentence
    words = _w([("Alpha", 0.0, 0.3), ("beta,", 0.35, 0.7), ("gamma", 0.8, 0.9), ("delta,", 0.92, 1.0),
                ("epsilon", 1.1, 1.4), ("zeta", 1.45, 1.7), ("eta.", 1.75, 2.1)])
    out = captions.chunk(words)
    assert "gamma delta," not in _texts(out)
    assert any("gamma delta," in t and t != "gamma delta," for t in _texts(out))
    assert " ".join(_texts(out)) == "Alpha beta, gamma delta, epsilon zeta eta."


def test_chunk_respects_max_chars():
    words = _w([(w, i * 0.4, i * 0.4 + 0.35) for i, w in enumerate("extraordinarily complicated internationalisation considerations.".split())])
    out = captions.chunk(words, max_words=4, max_chars=22)
    assert all(len(c["text"]) <= 44 or len(c["words"]) == 1 for c in out)


def test_to_timeline_follows_a_trim():
    dump = {"segments": [
        {"track": "vo", "track_type": "audio", "at": 0.0, "duration": 2.0, "src_in": 0.0, "speed": 1.0},
        {"track": "vo", "track_type": "audio", "at": 2.0, "duration": 3.0, "src_in": 4.0, "speed": 1.0},
        {"track": "music", "track_type": "audio", "at": 0.0, "duration": 9.0, "src_in": 0.0, "speed": 1.0},
    ]}
    words = _w([("cut", 3.0, 3.4), ("kept", 4.5, 4.9)])
    kept, dropped = captions.to_timeline(words, dump)
    assert [w["word"] for w in dropped] == ["cut"]
    assert [w["word"] for w in kept] == ["kept"]
    assert kept[0]["start"] == pytest.approx(2.5) and kept[0]["end"] == pytest.approx(2.9)


def test_to_timeline_src_in_none_and_speed():
    dump = {"segments": [{"track": "vo_1", "track_type": "audio", "at": 1.0, "duration": 2.0, "src_in": None, "speed": 2.0}]}
    kept, dropped = captions.to_timeline(_w([("a", 1.0, 2.0), ("b", 3.9, 4.5)]), dump)
    assert [(w["start"], w["end"]) for w in kept] == [(1.5, 2.0)]
    assert [w["word"] for w in dropped] == ["b"]


def test_to_timeline_without_vo_segments_uses_vo_in():
    kept, dropped = captions.to_timeline(_w([("a", 0.5, 0.8), ("b", 2.0, 2.4)]), {"segments": []}, vo_in=1.0)
    assert [w["word"] for w in dropped] == ["a"]
    assert kept[0]["start"] == pytest.approx(1.0) and kept[0]["end"] == pytest.approx(1.4)


def test_script_words_replace_asr_spelling():
    asr = _w([("It's", 0.0, 0.3), ("seventy", 0.4, 0.8), ("percent", 0.85, 1.2), ("off.", 1.25, 1.5)])
    out = captions.script_words(asr, ["It's 70 % off."])
    assert [w["word"] for w in out] == ["It's", "70", "%", "off."]
    assert (out[1]["start"], out[1]["end"]) == (0.4, 0.8)
    assert (out[2]["start"], out[2]["end"]) == (0.85, 1.2)
    assert all(w["line"] == 0 for w in out)


def test_script_words_fill_missed_words_and_mark_lines():
    asr = _w([("Hello", 0.0, 0.4), ("world.", 0.5, 0.9), ("Bye", 1.5, 1.8)])
    out = captions.script_words(asr, ["Hello big world.", "Bye now"])
    assert [w["word"] for w in out] == ["Hello", "big", "world.", "Bye", "now"]
    assert [w["line"] for w in out] == [0, 0, 0, 1, 1]
    assert out[1]["start"] >= out[0]["end"] - 1e-9 and out[1]["end"] <= out[2]["start"] + 1e-9
    assert out[1].get("interpolated") and not out[0].get("interpolated")
    assert out[4] == {"word": "now", "start": None, "end": None, "line": 1, "unmatched": True}
    # a script line end is a hard stop for the chunker; unmatched words never reach it
    assert _texts(captions.chunk(out)) == ["Hello big world.", "Bye"]


def test_temp_en_rows_one_per_line():
    lines = [{"line": "Ciao a tutti", "start": 0.5, "end": 1.7, "matched": True},
             {"line": "Come state?", "start": 2.0, "end": 3.0, "matched": True}]
    rows = captions.temp_en_rows(lines, ["Hi everyone", "How are you?"])
    assert rows == [{"text": "Hi everyone", "at": 0.5, "duration": pytest.approx(1.2), "style": "temp_en"},
                    {"text": "How are you?", "at": 2.0, "duration": pytest.approx(1.0), "style": "temp_en"}]


def test_temp_en_count_mismatch_raises():
    with pytest.raises(ValueError):
        captions.temp_en_rows([{"line": "a", "start": 0, "end": 1, "matched": True}], ["a", "b"])


def test_cli_temp_en(tmp_path, capsys):
    vo = tmp_path / "vo.json"
    vo.write_text(json.dumps({"words": [], "lines": [{"line": "Hola", "start": 0.0, "end": 1.0, "matched": True}]}), encoding="utf-8")
    en = tmp_path / "script_en.txt"
    en.write_text("Hello\n\n", encoding="utf-8")
    out = tmp_path / "rows.json"
    captions.main(["temp-en", str(vo), str(en), "--out", str(out)])
    printed = json.loads(capsys.readouterr().out)
    assert printed["rows"] == 1 and Path(printed["out"]) == out
    assert json.loads(out.read_text(encoding="utf-8"))[0]["text"] == "Hello"


def test_cli_chunks_uses_timeline_dump(tmp_path, capsys, monkeypatch):
    vo = tmp_path / "vo.json"
    vo.write_text(json.dumps({"words": _w([("Hi", 0.0, 0.2), ("there.", 0.25, 0.6), ("Gone", 3.0, 3.4), ("now.", 3.45, 3.8)])}), encoding="utf-8")
    script = tmp_path / "script.txt"
    script.write_text("Hi there.\nGone now.\n", encoding="utf-8")
    dump = {"segments": [{"track": "vo", "track_type": "audio", "at": 0.0, "duration": 2.0, "src_in": 0.0, "speed": 1.0}]}
    monkeypatch.setattr(captions.capcut_project, "segments", lambda project, name, search_dirs=(): dump)
    out = tmp_path / "chunks.json"
    captions.main(["chunks", str(vo), str(script), str(tmp_path), "Main", "--out", str(out)])
    printed = json.loads(capsys.readouterr().out)
    assert printed["chunks"] == 1
    assert [w["word"] for w in printed["dropped_words"]] == ["Gone", "now."]
    assert _texts(json.loads(out.read_text(encoding="utf-8"))["chunks"]) == ["Hi there."]


def test_script_words_prefix_of_vo_ignores_the_rest():
    asr = _w([(w, i * 0.3, i * 0.3 + 0.25) for i, w in enumerate("the cat sat down then a dog ran around the yard all day".split())])
    out = captions.script_words(asr, ["the cat sat down"])
    assert [(w["start"], w["end"]) for w in out] == [(0.0, 0.25), (0.3, 0.55), (0.6, 0.85), (0.9, 1.15)]


def test_script_words_skip_an_ad_lib_in_the_middle():
    asr = _w([(w, i * 0.3, i * 0.3 + 0.25) for i, w in enumerate("the cat um you know sat down".split())])
    out = captions.script_words(asr, ["the cat sat down."])
    assert [(w["word"], w["start"]) for w in out] == [("the", 0.0), ("cat", 0.3), ("sat", 1.5), ("down.", 1.8)]
    assert all(w["end"] - w["start"] < 0.3 for w in out)


def test_to_timeline_keeps_a_word_across_a_plain_split():
    dump = {"segments": [
        {"track": "vo", "track_type": "audio", "at": 0.0, "duration": 2.0, "src_in": 0.0, "speed": 1.0},
        {"track": "vo", "track_type": "audio", "at": 2.0, "duration": 3.0, "src_in": 2.0, "speed": 1.0},
    ]}
    kept, dropped = captions.to_timeline(_w([("hello", 1.9, 2.2)]), dump)
    assert not dropped
    assert (kept[0]["start"], kept[0]["end"]) == (pytest.approx(1.9), pytest.approx(2.2))


def test_to_timeline_split_with_second_half_moved_keeps_larger_share():
    dump = {"segments": [
        {"track": "vo", "track_type": "audio", "at": 0.0, "duration": 2.0, "src_in": 0.0, "speed": 1.0},
        {"track": "vo", "track_type": "audio", "at": 5.0, "duration": 3.0, "src_in": 2.0, "speed": 1.0},
    ]}
    kept, dropped = captions.to_timeline(_w([("hello", 1.9, 2.2), ("cut", 6.0, 6.5)]), dump)
    assert [w["word"] for w in dropped] == ["cut"]
    assert (kept[0]["start"], kept[0]["end"]) == (pytest.approx(5.0), pytest.approx(5.2))


def test_to_timeline_needs_a_vo_track():
    dump = {"segments": [{"track": "narration", "track_type": "audio", "at": 0.0, "duration": 2.0, "src_in": 0.0, "speed": 1.0},
                         {"track": "music", "track_type": "audio", "at": 0.0, "duration": 9.0, "src_in": 0.0, "speed": 1.0}]}
    with pytest.raises(ValueError, match="--vo-track"):
        captions.to_timeline(_w([("a", 0.1, 0.3)]), dump)
    kept, _ = captions.to_timeline(_w([("a", 0.1, 0.3)]), dump, vo_track="music")
    assert kept[0]["start"] == pytest.approx(0.1)


def test_cli_reads_cp1252_crlf(tmp_path, capsys):
    vo = tmp_path / "vo.json"
    vo.write_bytes(json.dumps({"words": [], "lines": [{"line": "Boron \u2014 zinc", "start": 0.0, "end": 1.0, "matched": True}]},
                              ensure_ascii=False).encode("cp1252"))
    en = tmp_path / "script_en.txt"
    en.write_bytes("Boron \u2014 zinc\r\n".encode("cp1252"))
    out = tmp_path / "rows.json"
    captions.main(["temp-en", str(vo), str(en), "--out", str(out)])
    cap = capsys.readouterr()
    assert "cp1252" in cap.err
    assert json.loads(out.read_text(encoding="utf-8"))[0]["text"] == "Boron \u2014 zinc"


def _asr(text, step=0.3):
    return [{"word": w, "start": round(i * step, 3), "end": round(i * step + 0.25, 3)} for i, w in enumerate(text.split())]


@pytest.mark.parametrize("vo,script,expected", [
    ("the cat basically honestly really sat on the mat", "The cat sat on the mat.",
     [0.0, 0.3, 1.5, 1.8, 2.1, 2.4]),
    ("after one week basically honestly really the stress starts to drop", "After one week, the stress starts to drop.",
     [0.0, 0.3, 0.6, 1.8, 2.1, 2.4, 2.7, 3.0]),
    ("if you recognize basically honestly really one of those signs", "If you recognize one of those signs",
     [0.0, 0.3, 0.6, 1.8, 2.1, 2.4, 2.7]),
    ("the cat sat on the uh you know like mat today", "The cat sat on the mat.",
     [0.0, 0.3, 0.6, 0.9, 1.2, 2.7]),
])
def test_script_words_ad_libs_do_not_move_neighbours(vo, script, expected):
    out = captions.script_words(_asr(vo), [script])
    assert [w["start"] for w in out] == [pytest.approx(e, abs=0.05) for e in expected]
    assert all(w["end"] - w["start"] == pytest.approx(0.25, abs=0.05) for w in out)


def test_script_words_number_spans_both_asr_words():
    out = captions.script_words(_asr("save seventy percent today"), ["Save 70% today."])
    assert [w["word"] for w in out] == ["Save", "70%", "today."]
    assert (out[1]["start"], out[1]["end"]) == (pytest.approx(0.3), pytest.approx(0.85))
    assert out[2]["start"] == pytest.approx(0.9)


def test_trailing_script_words_past_the_vo_are_dropped():
    out = captions.script_words(_asr("the cat sat"), ["The cat sat on the mat today friends."])
    assert [w["start"] for w in out[:3]] == [0.0, 0.3, 0.6]
    assert all(w["unmatched"] and w["start"] is None and w["end"] is None for w in out[3:])
    seg = {"segments": [{"track": "vo", "track_type": "audio", "at": 0.0, "duration": 3.0, "src_in": 0.0, "speed": 1.0}]}
    for dump in (seg, {"segments": []}):
        kept, dropped = captions.to_timeline(out, dump)
        assert [w["word"] for w in kept] == ["The", "cat", "sat"]
        assert [w["word"] for w in dropped] == ["on", "the", "mat", "today", "friends."]
        assert _texts(captions.chunk(kept)) == ["The cat sat"]
    assert _texts(captions.chunk(out)) == ["The cat sat"]


def test_leading_script_words_not_in_the_vo_are_unmatched():
    out = captions.script_words(_asr("sat on the mat"), ["Hello there, the cat sat on the mat."])
    assert [w.get("unmatched", False) for w in out] == [True, True, True, True, False, False, False, False]
    assert out[4]["start"] == pytest.approx(0.0)
    kept, dropped = captions.to_timeline(out, {"segments": []})
    assert [w["word"] for w in dropped] == ["Hello", "there,", "the", "cat"]


def test_interior_missed_word_is_interpolated_and_kept():
    out = captions.script_words(_asr("the cat sat on mat"), ["The cat sat on the mat."])
    the = out[4]
    assert the["interpolated"] and not the.get("unmatched")
    assert out[3]["end"] <= the["start"] <= the["end"] <= out[5]["start"]
    kept, dropped = captions.to_timeline(out, {"segments": []})
    assert not dropped and len(kept) == 6


def _cplan(**kw):
    tls = [{"name": "Body", "vo": "/v/vo.mp3"}, {"name": "Hook", "vo": "/v/hook.mp3",
                                                 "temp_en": {"english": "/v/h_en.txt", "timings": "/v/hook.json"}}]
    return {"captions": {"script": "/v/s.txt", "timings": "/v/vo.json", "vo": "/v/vo.mp3"}, "timelines": tls, **kw}


def test_caption_inputs_plan_captions_only_for_the_plan_vo():
    plan = _cplan()
    assert captions.caption_inputs(plan, "Body") == ("/v/s.txt", "/v/vo.json")
    with pytest.raises(ValueError, match="its own VO"):
        captions.caption_inputs(plan, "Hook")                       # never the hook's temp_en timings
    plan["timelines"][1]["captions"] = {"script": "/v/hook.txt", "timings": "/v/hook2.json"}
    assert captions.caption_inputs(plan, "Hook") == ("/v/hook.txt", "/v/hook2.json")
    assert captions.caption_inputs(plan, "Hook", "/a.txt", "/b.json") == ("/a.txt", "/b.json")


def test_caption_inputs_without_a_recorded_vo_use_the_one_vo_of_the_plan():
    plan = _cplan()
    del plan["captions"]["vo"]
    with pytest.raises(ValueError, match="its own VO"):            # two VOs: which one is the plan's is unknown
        captions.caption_inputs(plan, "Body")
    plan["timelines"] = plan["timelines"][:1]
    assert captions.caption_inputs(plan, "Body") == ("/v/s.txt", "/v/vo.json")


def test_caption_inputs_errors():
    with pytest.raises(ValueError, match="unknown timeline"):
        captions.caption_inputs(_cplan(), "Nope")
    with pytest.raises(ValueError, match="--script and --timings"):
        captions.caption_inputs({"timelines": [{"name": "Body", "vo": "/v/vo.mp3"}]}, "Body")


def _seg(**k):
    return {"track": "video", "track_type": "video", "material_type": "videos", "source": "/c.mp4", "at": 2.0, "duration": 2.0, "src_in": 1.0,
            "speed": 1.0, "volume": 1.0, **k}


def test_clip_audio_words_maps_src_to_timeline():
    tr = {"/c.mp4": _w([("early", 0.5, 0.8), ("in", 1.2, 1.5), ("cross", 2.8, 3.1)])}
    out = captions.clip_audio_words({"segments": [_seg()]}, tr)
    assert [(w["word"], w["start"], w["end"]) for w in out] == [("in", 2.2, 2.5)]


def test_clip_audio_words_skips_muted_and_handles_speed():
    tr = {"/c.mp4": _w([("in", 1.2, 1.5)])}
    assert captions.clip_audio_words({"segments": [_seg(volume=0.0)]}, tr) == []
    out = captions.clip_audio_words({"segments": [_seg(speed=2.0)]}, tr)
    assert (out[0]["start"], out[0]["end"]) == (2.1, 2.25)


def test_audible_clips_only_real_talking_videos():
    def boom(p):
        raise AssertionError(f"transcribed {p}")
    segs = [_seg(source="/photo.png"),
            _seg(source="/o.mp4", track="video_overlay"),
            _seg(source="/ov.mov", track="overlay_1"),
            _seg(source="/nov.mp4", volume=None)]
    assert captions.clip_words_for_script({"segments": segs}, ["Hi"], boom)[0] == []
    seen = []
    captions.clip_words_for_script({"segments": [_seg()]}, ["Hi"], lambda p: seen.append(p.as_posix()) or [])
    assert seen == ["/c.mp4"]
