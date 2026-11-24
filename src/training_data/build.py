"""Build the first fine-tuning set (train-v0.1) under decision D-024.

Sources: rule-generated time/day data, native-written situations, cleaned SALT train split
(with the group's corrections; the rejected sentence excluded). SALT dev/test and Wikipedia are never used.
Output is chat-format JSONL plus a manifest. No credentials are read.
"""
import csv
import hashlib
import json
import random
import re
from pathlib import Path

from rule_data.normalize import normalize

HELDOUT_PATTERN = re.compile(r"(?!x)x")  # D-029: clock hours 8,9,10am,1,2pm released into training; guard matches nothing
# Guard: no stray non-Luganda scripts in training rows (CJK, kana, Hangul, Cyrillic, fullwidth). Luganda uses Latin incl. "ŋ".
STRAY_SCRIPT = re.compile(r"[\u0400-\u04ff\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\uff00-\uffef]")


def _msg(id_, source, user, assistant):
    return {"id": id_, "source": source,
            "messages": [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}]}


def time_days(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    return [_msg(r["id"], "rule_time_days", r["question"], r["answer"]) for r in rows]


def situations(path):
    out = []
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        text = (r.get("luganda_normalised") or "").strip()
        if text:
            prompt = r.get("prompt") or ("Write this in Luganda: " + r["english_situation"])
            out.append(_msg(r["id"], "native_situations", prompt, text))
    return out


def time_frames(path):
    """Luganda-hour to English-time questions in sentence frames written by the native group."""
    if not Path(path).exists():
        return []
    return [_msg(r["id"], "rule_time_frames", r["question"], r["answer"])
            for r in (json.loads(l) for l in open(path, encoding="utf-8") if l.strip())]


def trad_hours(path):
    """Archaic/intellectual traditional hour-names (e.g. Ggandaalo=2pm). Comprehension-only, light weight (D-029)."""
    if not Path(path).exists():
        return []
    return [_msg(r["id"], "trad_hours_comprehension", r["question"], r["answer"])
            for r in (json.loads(l) for l in open(path, encoding="utf-8") if l.strip())]


def lubaale_days(path):
    """Deity-based day-names (e.g. Mukasa=Wednesday). Comprehension-only, light, context-aware (D-031)."""
    if not Path(path).exists():
        return []
    return [_msg(r["id"], "lubaale_days_comprehension", r["question"], r["answer"])
            for r in (json.loads(l) for l in open(path, encoding="utf-8") if l.strip())]


def months(path):
    """Traditional Luganda month names + origins (e.g. Museenene=November). Comprehension/knowledge, light (D-032)."""
    if not Path(path).exists():
        return []
    return [_msg(r["id"], "months_comprehension", r["question"], r["answer"])
            for r in (json.loads(l) for l in open(path, encoding="utf-8") if l.strip())]


def honesty(path):
    """v0.6 honesty: decline when unsure a specific thing exists/is right, + contrastive real answers (D-036)."""
    if not Path(path).exists():
        return []
    out=[]
    for line in open(path, encoding="utf-8"):
        line=line.strip()
        if not line: continue
        r=json.loads(line); text=(r.get("luganda_normalised") or "").strip()
        if text:
            prompt=r.get("prompt") or ("Write this in Luganda: "+r["english_situation"])
            out.append(_msg(r["id"], "honesty_v0.6", prompt, text))
    return out


def engero(path):
    """Proverb completion: cue -> full proverb (from verified engero.txt). D-033."""
    if not Path(path).exists():
        return []
    return [_msg(r["id"], "engero_completion", r["question"], r["answer"])
            for r in (json.loads(l) for l in open(path, encoding="utf-8") if l.strip())]


def clans(path):
    """Buganda clan->totem knowledge (verified) + honesty. Comprehension, light (D-034)."""
    if not Path(path).exists():
        return []
    return [_msg(r["id"], "clans_comprehension", r["question"], r["answer"])
            for r in (json.loads(l) for l in open(path, encoding="utf-8") if l.strip())]


def salt(train_path, check_csv, seed=7, max_salt=None, to_english=True):
    fixes, drops = {}, set()
    for r in csv.DictReader(open(check_csv, encoding="utf-8-sig")):
        if not r["id"].startswith("SALT-train-"):
            continue
        if r["verdict"] == "drop":
            drops.add(r["id"])
        elif r["verdict"] == "fix" and r["corrected_luganda"].strip():
            fixes[r["id"]] = r["corrected_luganda"].strip()
    rng = random.Random(seed)
    out = []
    for line in open(train_path, encoding="utf-8"):
        r = json.loads(line)
        if r.get("split") != "train" or r["id"] in drops:
            continue
        lug = normalize(fixes.get(r["id"], r["luganda"]).strip())
        eng = r["english"].strip()
        if not lug or not eng:
            continue
        if not to_english or rng.random() < 0.5:
            out.append(_msg(r["id"], "salt_train", "Translate into Luganda: " + eng, lug))
        else:
            out.append(_msg(r["id"], "salt_train", "Translate into English: " + lug, eng))
    if max_salt is not None and len(out) > max_salt:
        rng.shuffle(out)
        out = out[:max_salt]
    return out, len(fixes), len(drops)


def build(root, out_path, repeat_rule=1, repeat_native=1, max_salt=None, salt_to_english=True, repeat_frames=1, repeat_honesty=3):
    root = Path(root)
    t = time_days(root / "data/synthetic/time-days-all.csv")
    n = situations(root / "data/synthetic/situations-native-v0.4.jsonl")
    s, nfix, ndrop = salt(root / "data/external/clean/salt-luganda-train.jsonl",
                          root / "data/external/outside-check-Group-1-2026-11-04.csv", max_salt=max_salt, to_english=salt_to_english)
    fr = time_frames(root / "data/synthetic/time-frames-v0.1.jsonl")
    th = trad_hours(root / "data/synthetic/trad-hours-comprehension.jsonl")
    ld = lubaale_days(root / "data/synthetic/lubaale-days-comprehension.jsonl")
    mo = months(root / "data/synthetic/months-comprehension.jsonl")
    cl = clans(root / "data/synthetic/clans-comprehension.jsonl")
    eng = engero(root / "data/synthetic/engero-completion-train-draft.jsonl")
    ho = honesty(root / "data/synthetic/situations-honesty-v0.6.jsonl")
    rows = t * repeat_rule + n * repeat_native + fr * repeat_frames + th + ld + mo + cl + eng + ho * repeat_honesty + s
    for r in rows:
        text = " ".join(m["content"] for m in r["messages"])
        if HELDOUT_PATTERN.search(text):
            raise ValueError("held-out hour in training row " + r["id"])
        if STRAY_SCRIPT.search(text):
            raise ValueError("stray non-Luganda script (CJK/Cyrillic/etc.) in training row " + r["id"])
    random.Random(1).shuffle(rows)
    out_path = Path(out_path)
    with open(out_path, "w", encoding="utf-8", newline="\n") as h:
        for r in rows:
            h.write(json.dumps(r, ensure_ascii=False) + "\n")
    digest = hashlib.sha256(out_path.read_bytes()).hexdigest()
    manifest = {"file": out_path.name, "sha256": digest, "rows": len(rows),
                "unique_time_days": len(t), "unique_native_situations": len(n), "salt_rows": len(s),
                "repeat_rule": repeat_rule, "repeat_native": repeat_native, "max_salt": max_salt,
                "unique_time_frames": len(fr), "repeat_frames": repeat_frames, "unique_trad_hours": len(th), "unique_lubaale_days": len(ld), "unique_months": len(mo), "unique_clans": len(cl), "unique_engero": len(eng), "unique_honesty": len(ho), "repeat_honesty": repeat_honesty, "salt_to_english": salt_to_english,
                "salt_corrected": nfix, "salt_dropped": ndrop, "decisions": ["D-020", "D-022", "D-023", "D-024", "D-029", "D-030", "D-031", "D-032", "D-033", "D-034"],
                "released_D029": ["8:00am", "9:00am", "10:00am", "1:00pm", "2:00pm"],
                "excluded": ["salt dev/test", "wikipedia", "held-out day facts"]}
    Path(str(out_path) + ".manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--output", default="data/training/train-v0.1.jsonl")
    p.add_argument("--repeat-rule", type=int, default=1)
    p.add_argument("--repeat-native", type=int, default=1)
    p.add_argument("--max-salt", type=int, default=None)
    p.add_argument("--no-salt-to-english", action="store_true")
    p.add_argument("--repeat-frames", type=int, default=1)
    p.add_argument("--repeat-honesty", type=int, default=3)
    a = p.parse_args()
    print(json.dumps(build(a.root, a.output, a.repeat_rule, a.repeat_native, a.max_salt, not a.no_salt_to_english, a.repeat_frames, a.repeat_honesty), indent=1))
