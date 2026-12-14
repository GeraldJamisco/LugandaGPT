#!/usr/bin/env python3
"""
LugandaGPT — Pipeline 1 corpus cleaner (reusable).

Runs ONE common cleaning pass over many Luganda text sources and writes a
structured, de-duplicated, quality-scored corpus.

Per text unit:
  1 normalise     - unescape, strip stray quotes, collapse whitespace
  2 strip_noise   - remove URLs, @mentions, '#', 'RT', emoji, markdown
  3 stray-script  - drop anything with CJK / Cyrillic / other non-Latin script
  4 length filter - drop too-short fragments
  5 english filter- drop units that read as English, not Luganda
  6 quality score - 0..1 from length, alpha-ratio, Luganda-marker density
  7 dedup         - keep first of each normalised duplicate (across ALL sources)

Layout (project-relative; override with --base / --out):
  reads   data/external/<source files>
  writes  data/processed/corpus/clean/<category>.jsonl   (free, corpus-ready)
          data/processed/corpus/quarantine/<name>.jsonl  (license-review)
          data/processed/corpus/free_corpus.jsonl        (all free, combined)
          data/processed/corpus/report.txt               (stats)

Usage:
  python scripts/clean_corpus.py
  python scripts/clean_corpus.py --base data/external --out data/processed/corpus
"""
import os, re, csv, json, sys, html, unicodedata, argparse
from collections import defaultdict

# ---------- tunable thresholds ----------
MIN_WORDS, MIN_CHARS = 4, 20
MIN_ALPHA_RATIO = 0.55
MIN_LANG_SCORE  = 0.50
MIN_QUALITY     = 0.35
TWEETS_MIN_WORDS = 3

# ---------- regexes ----------
STRAY_SCRIPT = re.compile(r"[Ѐ-ӿ぀-ヿ㐀-䶿一-鿿가-힯＀-￯]")
URL      = re.compile(r"https?://\S+|www\.\S+|\S+\.(?:com|org|net|ug|co)\b\S*")
MENTION  = re.compile(r"@\w+")
EMOJI    = re.compile("[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF←-⇿⬀-⯿]")
MULTISPACE = re.compile(r"\s+")
APOSTROPHE_CLUSTER = re.compile(r"\b(?:n|ng|by|ky|w|y|z|b|g|l|t)'[aeiou]?", re.IGNORECASE)
DOUBLE_VOWEL = re.compile(r"(?:aa|ee|ii|oo|uu)", re.IGNORECASE)

LUGANDA_WORDS = set("""
nga era naye oba ne mu ku ye nti bwe eno ono kino kiki ki lwa wa nnyo so ate
wabula kyokka okuba olwo bino bya ebya eby eki ebi ente enn aba abaa abantu
omuntu abaana omwana omukazi omusajja ekintu ebintu ssente emmere ennimiro
amazzi ennaku olunaku lwaki kubanga newankubadde ensi eggwanga buganda
luganda katonda mukama yesu nange nawe naye ndi oli ali tuli muli bali
yagamba agamba bagamba okukola okugenda okuja okulya okunywa okwogera
nnyingi bingi bangi kyenkana buli wano eyo awo olwatuka
""".split())
ENGLISH_WORDS = set("""
the and of to in is are was that for with this you have not but or from by an
a his her their they we on it as at he she my your our has had will would can
could should been being were do does did about into over under then than them
""".split())


def normalise(t):
    t = html.unescape(t); t = unicodedata.normalize("NFC", t)
    t = t.replace('"', " ").replace("“", " ").replace("”", " ").replace("*", " ")
    return MULTISPACE.sub(" ", t).strip(" .,-\t").strip()

def strip_noise(t):
    t = URL.sub(" ", t); t = MENTION.sub(" ", t); t = EMOJI.sub(" ", t)
    t = re.sub(r"^\s*RT\b[:,]?", " ", t); t = t.replace("#", " ")
    return MULTISPACE.sub(" ", t).strip()

def words(t): return re.findall(r"[A-Za-z'À-ɏ]+", t.lower())

def lang_score(t):
    w = words(t)
    if not w: return 0.0
    lug = sum(1 for x in w if x in LUGANDA_WORDS)
    eng = sum(1 for x in w if x in ENGLISH_WORDS)
    lug += len(APOSTROPHE_CLUSTER.findall(t))
    lug += min(len(DOUBLE_VOWEL.findall(t)), len(w))
    return lug / (lug + eng + 1.0)

def alpha_ratio(t):
    return (sum(1 for c in t if c.isalpha()) / len(t)) if t else 0.0

def quality(t, lang):
    wc = len(words(t))
    return round(0.45*lang + 0.35*min(wc/12.0, 1.0) + 0.20*alpha_ratio(t), 3)

def clean_unit(raw, is_tweet=False):
    t = strip_noise(normalise(raw))
    if not t or STRAY_SCRIPT.search(t): return None
    w = words(t); minw = TWEETS_MIN_WORDS if is_tweet else MIN_WORDS
    if len(w) < minw or len(t) < MIN_CHARS: return None
    if alpha_ratio(t) < MIN_ALPHA_RATIO: return None
    lang = lang_score(t)
    if lang < MIN_LANG_SCORE: return None
    qual = quality(t, lang)
    if qual < MIN_QUALITY: return None
    return t, round(lang, 3), qual

# ---------- parsers ----------
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
def parse_wrapped(p):
    blob = open(p, encoding="utf-8", errors="ignore").read().replace('"', " ")
    return [s for s in SENT_SPLIT.split(MULTISPACE.sub(" ", blob)) if s.strip()]
def parse_lines(p):
    return [ln for ln in open(p, encoding="utf-8", errors="ignore").read().splitlines() if ln.strip()]
def parse_csv_col(p, col):
    out = []; r = csv.reader(open(p, encoding="utf-8", errors="ignore")); next(r, None)
    for row in r:
        if len(row) > col and row[col].strip(): out.append(row[col])
    return out
def parse_csv_named(p, name):
    out = []
    for row in csv.DictReader(open(p, encoding="utf-8", errors="ignore")):
        v = (row.get(name) or "").strip()
        if v: out.append(v)
    return out

# ---------- source registry (paths relative to --base) ----------
SOURCES = [
    # name, rel_path, parser, arg, category, license
    ("stories",    "data4good/stories_luganda.txt",      "wrapped",  None,      "everyday",    "free"),
    ("bukedde",    "data4good/bukedde_agric.txt",        "lines",    None,      "agriculture", "free"),
    ("wikipedia",  "data4good/wikipedia_agric.txt",      "lines",    None,      "agriculture", "free"),
    ("twitter",    "data4good/twitter.txt",              "csv_col",  2,         "street",      "free"),
    ("zenodo_news","zenodo-monolingual/Luganda_Monolingual_Corpus.csv", "lines", None, "news",  "free"),
    ("animalfarm", "data4good/animalfarm_luganda.txt",   "wrapped",  None,      "narrative",   "quarantine"),
    ("bible",      "data4good/bible_parallel.txt",       "csv_named","luganda", "religious",   "quarantine"),
]

def run(base, out):
    os.makedirs(f"{out}/clean", exist_ok=True)
    os.makedirs(f"{out}/quarantine", exist_ok=True)
    seen = set(); by_cat = defaultdict(list); stats = []; free_corpus = []
    for name, rel, parser, arg, category, lic in SOURCES:
        path = os.path.join(base, rel)
        if not os.path.exists(path):
            stats.append((name, category, lic, 0, 0, 0, 0.0)); continue
        units = {"wrapped": parse_wrapped, "lines": parse_lines}.get(parser, lambda p: [])(path) \
                if parser in ("wrapped", "lines") else \
                (parse_csv_col(path, arg) if parser == "csv_col" else parse_csv_named(path, arg))
        raw_n = len(units); kept = dups = 0; qsum = 0.0; is_tweet = (name == "twitter")
        for u in units:
            res = clean_unit(u, is_tweet)
            if not res: continue
            text, lang, qual = res
            key = re.sub(r"[^a-z]", "", text.lower())[:120]
            if key in seen: dups += 1; continue
            seen.add(key)
            rec = {"text": text, "category": category, "source": name,
                   "lang_score": lang, "quality": qual, "license": lic}
            (free_corpus.append(rec) or by_cat[category].append(rec)) if lic == "free" \
                else by_cat[f"__q_{name}"].append(rec)
            kept += 1; qsum += qual
        stats.append((name, category, lic, raw_n, kept, dups, round(qsum/kept, 3) if kept else 0.0))
    for cat, recs in by_cat.items():
        p = f"{out}/quarantine/{cat[4:]}.jsonl" if cat.startswith("__q_") else f"{out}/clean/{cat}.jsonl"
        with open(p, "w", encoding="utf-8") as f:
            for r in recs: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(f"{out}/free_corpus.jsonl", "w", encoding="utf-8") as f:
        for r in free_corpus: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    lines = []
    lines.append(f"{'source':<12}{'category':<12}{'lic':<11}{'raw':>8}{'kept':>8}{'dups':>7}{'avgQ':>7}")
    lines.append("-" * 65)
    for s in stats: lines.append(f"{s[0]:<12}{s[1]:<12}{s[2]:<11}{s[3]:>8}{s[4]:>8}{s[5]:>7}{s[6]:>7}")
    lines.append("-" * 65)
    lines.append(f"FREE corpus total:     {len(free_corpus)} clean Luganda units")
    qn = sum(len(v) for k, v in by_cat.items() if k.startswith('__q_'))
    lines.append(f"Quarantined (license): {qn} units (kept separate)")
    cats = defaultdict(int)
    for r in free_corpus: cats[r['category']] += 1
    lines.append("\nFree corpus by category:")
    for c, n in sorted(cats.items(), key=lambda x: -x[1]): lines.append(f"   {c:<14}{n}")
    report = "\n".join(lines)
    open(f"{out}/report.txt", "w", encoding="utf-8").write(report + "\n")
    print(report)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="data/external")
    ap.add_argument("--out", default="data/processed/corpus")
    a = ap.parse_args()
    run(a.base, a.out)
