#!/usr/bin/env python3
"""Measure a video's STRUCTURE. No API, no key, no dependencies, no LLM.

    python3 reverse/fingerprint.py out/_tIpUjr2JSs.transcript.json
    python3 reverse/fingerprint.py pasted-panel.txt --title "..." --views 412000
    python3 reverse/fingerprint.py *.json --csv fingerprints.csv

Reads: the JSON from fetch.py, a WebVTT/SRT file, or a plain copy-paste of
YouTube's Show transcript panel (alternating "0:04" / text lines).

Outputs numbers, not opinions: pace, hook composition, beat boundaries, question
and second-person density, where the ask lands. Numbers are comparable across
videos, which is the whole point — fingerprint thirty videos, sort by views, and
the structural properties that travel with performance become visible. That is
reverse engineering. One video tells you nothing.

Records structure only. Never reuse a donor's sentences or claims.
"""
import argparse, csv, json, math, pathlib, re, sys
from collections import Counter

# ---------------------------------------------------------------- input
def _hms(s):
    parts = [float(x) for x in s.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0.0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]

def read_panel(text):
    """YouTube's Show transcript panel, copied: a timestamp line then its text."""
    cues, pend = [], None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if re.fullmatch(r"\d{1,2}:\d{2}(?::\d{2})?", line):
            pend = _hms(line)
            continue
        if pend is not None:
            cues.append({"start": round(pend, 2), "dur": None, "text": line})
            pend = None
        elif cues:
            cues[-1]["text"] += " " + line
    for i, c in enumerate(cues):            # infer duration from the next start
        c["dur"] = round((cues[i + 1]["start"] - c["start"]) if i + 1 < len(cues) else 3.0, 2)
    return cues

def read_vtt(text):
    cues = []
    ts = r"(\d{1,2}:\d{2}:\d{2}[.,]\d{3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[.,]\d{3})"
    for block in re.split(r"\n\n+", text):
        m = re.search(ts, block)
        if not m:
            continue
        a, b = (_hms(x.replace(",", ".")) for x in m.groups())
        body = re.sub(r"<[^>]+>", "", block[m.end():])
        body = re.sub(r"\s+", " ", " ".join(body.split("\n"))).strip()
        if body and (not cues or cues[-1]["text"] != body):
            cues.append({"start": round(a, 2), "dur": round(b - a, 2), "text": body})
    return cues

def load(path):
    p = pathlib.Path(path)
    raw = p.read_text(errors="replace")
    meta = {"source": p.name}
    if p.suffix == ".json":
        d = json.loads(raw)
        if isinstance(d, dict) and "cues" in d:
            meta.update({k: d.get(k) for k in
                         ("id", "title", "channel", "duration_s", "view_count",
                          "like_count", "upload_date", "url", "source",
                          "punct_per_100w", "analysis_grade")})
            return meta, d["cues"]
        if isinstance(d, list):                      # [{t, text}] panel scrape
            cues = [{"start": _hms(x["t"]), "dur": None, "text": x["text"]} for x in d]
            for i, c in enumerate(cues):
                c["dur"] = (cues[i+1]["start"] - c["start"]) if i+1 < len(cues) else 3.0
            return meta, cues
        raise SystemExit(f"{path}: unrecognised JSON shape")
    if "-->" in raw:
        return meta, read_vtt(raw)
    return meta, read_panel(raw)

# ---------------------------------------------------------------- language
WORD = re.compile(r"[a-z']+")
STOP = set("""a an the and or but if then than that this these those of in on at to for with from by
as is are was were be been being am do does did doing have has had having i you he she it we they
me him her us them my your his its our their so not no nor too very can will just dont don't
about into over after before out up down off again more most some such only own same s t now""".split())

NUMWORD = re.compile(
    r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|"
    r"thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|"
    r"billion|trillion|dozen|half|quarter|percent|first|second|third|fourth|"
    r"fifth|tenth|double|triple)\b", re.I)

# A question in a transcript with no punctuation at all. Clause-initial only,
# so "what works" counts and "I know what works" does not.
INTERROG = re.compile(
    r"(?:^|[.!?]\s+|,\s+(?=so\b|but\b)|\bso\s+|\bbut\s+|\band\s+)"
    r"(what|why|how|when|where|who|which|whose|do|does|did|is|are|was|were|"
    r"can|could|should|would|will|have|has|am)\b[^.!?]{6,}", re.I)

ASK = re.compile(r"\b(link in|comment|subscribe|follow|dm me|message me|book a|call me|"
                 r"reach out|download|sign up|free guide|check out|click|join)\b", re.I)
STRUGGLE = re.compile(r"\b(problem|struggle|stuck|hard|difficult|confus\w*|worry|worried|afraid|"
                      r"scared|fail\w*|mistake|lost|overwhelm\w*|pain|risk|lose|losing|wrong|"
                      r"trap|mess|nightmare|stress\w*)\b", re.I)
RELIEF = re.compile(r"\b(simple|easy|solution|fix\w*|answer|instead|here's how|all you|"
                    r"actually|turns out|good news|relief|clear|straightforward|just do)\b", re.I)

def words(s):
    return [w for w in WORD.findall(s.lower())]

def content(s):
    return [w for w in words(s) if w not in STOP and len(w) > 2]

# ---------------------------------------------------------------- segmentation
def beats(cues, target=None, duration_s=None):
    """Topic boundaries by lexical novelty. Pure stdlib cosine on word sets.

    Compares the vocabulary of a window before each candidate point with the
    window after it. Low similarity = the subject changed. Picks the strongest
    boundaries, spaced out, aiming at roughly `target` beats.
    """
    n = len(cues)
    if n < 8:
        return []
    if target is None:
        # roughly one beat per 50 seconds of runtime, which is about how often a
        # working talking-head piece actually changes subject
        secs = duration_s or (cues[-1]["start"] + (cues[-1]["dur"] or 3))
        target = max(4, min(20, round(secs / 50)))
    w = max(3, n // 40)
    scores = []
    for i in range(w, n - w):
        a = Counter(content(" ".join(c["text"] for c in cues[i - w:i])))
        b = Counter(content(" ".join(c["text"] for c in cues[i:i + w])))
        if not a or not b:
            continue
        shared = set(a) & set(b)
        dot = sum(a[k] * b[k] for k in shared)
        na = math.sqrt(sum(v * v for v in a.values()))
        nb = math.sqrt(sum(v * v for v in b.values()))
        scores.append((i, 1 - (dot / (na * nb) if na and nb else 0)))
    if not scores:
        return []
    gap = max(w, n // max(target, 1))
    picked = []
    for i, s in sorted(scores, key=lambda x: -x[1]):
        if all(abs(i - j) >= gap for j in picked):
            picked.append(i)
        if len(picked) >= target - 1:
            break
    return sorted(picked)

# ---------------------------------------------------------------- fingerprint
PUNCT_FLOOR = 1.5          # must match reverse/fetch.py


def grade(meta, cues):
    """Fill in analysis_grade for input fetch.py did not produce (vtt, srt, panel paste).

    Unpunctuated captions make questions_per_min and the beat split meaningless,
    so the grade travels with every report instead of being inferred by the reader.
    """
    if meta.get("analysis_grade"):
        return meta
    text = " ".join(c["text"] for c in cues)
    n = len(text.split())
    pm = round(100.0 * len(re.findall(r"[.!?]", text)) / n, 2) if n else 0.0
    meta["punct_per_100w"] = pm
    meta["analysis_grade"] = "good" if pm >= PUNCT_FLOOR else "poor"
    return meta


def fingerprint(meta, cues):
    if not cues:
        raise SystemExit("no cues parsed — check the input format")
    meta = grade(meta, cues)
    full = " ".join(c["text"] for c in cues)
    ws = words(full)
    nw = len(ws)
    dur = meta.get("duration_s") or round(cues[-1]["start"] + (cues[-1]["dur"] or 3), 1)
    mins = max(dur / 60, 1e-9)

    def win(a, b):
        return " ".join(c["text"] for c in cues if a <= c["start"] < b)

    h15, h30 = win(0, 15), win(0, 30)
    sent = re.split(r"(?<=[.!?])\s+", full)
    qs = [s for s in sent if "?" in s]
    you = sum(1 for w in ws if w in ("you", "your", "yours", "you're", "youre"))
    me = sum(1 for w in ws if w in ("i", "i'm", "im", "my", "me", "we", "our", "us"))
    nums = len(re.findall(r"\b\d[\d,.]*\b", full)) + len(NUMWORD.findall(full))
    interrog = len(INTERROG.findall(full))

    bs = beats(cues, duration_s=dur)
    bounds = [0] + bs + [len(cues)]
    beat_rows = []
    for k in range(len(bounds) - 1):
        seg = cues[bounds[k]:bounds[k + 1]]
        if not seg:
            continue
        txt = " ".join(c["text"] for c in seg)
        top = [w for w, _ in Counter(content(txt)).most_common(5)]
        beat_rows.append({
            "n": k + 1,
            "start_s": seg[0]["start"],
            "dur_s": round(seg[-1]["start"] + (seg[-1]["dur"] or 3) - seg[0]["start"], 1),
            "words": len(words(txt)),
            "keywords": top,
            "struggle_hits": len(STRUGGLE.findall(txt)),
            "relief_hits": len(RELIEF.findall(txt)),
            "questions": txt.count("?") + len(INTERROG.findall(txt)),
        })

    asks = [round(100 * c["start"] / dur, 1) for c in cues if ASK.search(c["text"])]
    # longest stretch with no question — attention risk
    qpos = [c["start"] for c in cues
            if "?" in c["text"] or INTERROG.search(c["text"])]
    marks = [0.0] + qpos + [dur]
    dry = round(max(marks[i + 1] - marks[i] for i in range(len(marks) - 1)), 1)

    return {
        "title": meta.get("title"), "channel": meta.get("channel"),
        "url": meta.get("url"), "source": meta.get("source"),
        "analysis_grade": meta.get("analysis_grade"),
        "punct_per_100w": meta.get("punct_per_100w"),
        "views": meta.get("view_count"), "likes": meta.get("like_count"),
        "duration_s": dur, "words": nw, "wpm": round(nw / mins, 1),
        "hook_15s_words": len(words(h15)),
        "hook_15s_has_question": bool("?" in h15 or INTERROG.search(h15)),
        "hook_15s_has_number": bool(re.search(r"\b\d", h15) or NUMWORD.search(h15)),
        "hook_15s_has_you": bool(re.search(r"\byou(r|'re)?\b", h15, re.I)),
        "hook_30s_words": len(words(h30)),
        "beats": len(beat_rows),
        "median_beat_s": round(sorted(b["dur_s"] for b in beat_rows)[len(beat_rows)//2], 1) if beat_rows else None,
        "questions": len(qs), "questions_per_min": round(len(qs) / mins, 2),
        "interrogatives": interrog,
        "interrogatives_per_min": round(interrog / mins, 2),
        "you_per_100w": round(100 * you / nw, 2) if nw else 0,
        "i_we_per_100w": round(100 * me / nw, 2) if nw else 0,
        "you_to_i_ratio": round(you / me, 2) if me else None,
        "numbers_per_min": round(nums / mins, 2),
        "struggle_hits": len(STRUGGLE.findall(full)),
        "relief_hits": len(RELIEF.findall(full)),
        "struggle_to_relief": round(len(STRUGGLE.findall(full)) / max(len(RELIEF.findall(full)), 1), 2),
        "ask_positions_pct": asks[:8], "ask_count": len(asks),
        "first_ask_pct": asks[0] if asks else None,
        "longest_no_question_s": dry,
        "beat_table": beat_rows,
    }

FLAT = ["title", "channel", "views", "analysis_grade", "duration_s", "words", "wpm", "beats",
        "median_beat_s", "hook_15s_words", "hook_15s_has_question",
        "hook_15s_has_number", "hook_15s_has_you", "questions_per_min", "interrogatives_per_min",
        "you_per_100w", "i_we_per_100w", "you_to_i_ratio", "numbers_per_min",
        "struggle_to_relief", "first_ask_pct", "ask_count",
        "longest_no_question_s", "url"]

def report(f):
    print(f"\n{'=' * 68}")
    print(f"{f['title'] or f['source']}")
    if f["channel"]:
        print(f"  {f['channel']}" + (f"   {f['views']:,} views" if f.get("views") else ""))
    print(f"{'=' * 68}")
    print(f"  length {f['duration_s']}s   {f['words']} words   {f['wpm']} wpm")
    print(f"  hook 0-15s: {f['hook_15s_words']} words"
          f"  question={f['hook_15s_has_question']}  number={f['hook_15s_has_number']}"
          f"  'you'={f['hook_15s_has_you']}")
    print(f"  beats {f['beats']}, median {f['median_beat_s']}s")
    print(f"  you/100w {f['you_per_100w']}   I-we/100w {f['i_we_per_100w']}"
          f"   you:I {f['you_to_i_ratio']}")
    print(f"  questions/min {f['questions_per_min']} (punctuated)"
          f"   {f['interrogatives_per_min']} (incl. unpunctuated)"
          f"   numbers/min {f['numbers_per_min']}")
    if f.get("analysis_grade") == "poor":
        print(f"\n  !! TRANSCRIPT GRADE POOR — {f.get('punct_per_100w', 0)} sentence marks "
              f"per 100 words.\n     This text has no punctuation, so 'questions/min "
              f"(punctuated)' and the beat\n     split below are measuring the caption "
              f"writer, not the speaker. Use the\n     'incl. unpunctuated' figure, and "
              f"re-fetch with --whisper for a real read.")
    print(f"  struggle:relief {f['struggle_to_relief']}"
          f"  ({f['struggle_hits']} vs {f['relief_hits']})")
    print(f"  first ask at {f['first_ask_pct']}% ({f['ask_count']} asks)")
    print(f"  longest stretch with no question: {f['longest_no_question_s']}s")
    print(f"\n  {'#':>2} {'at':>7} {'len':>6} {'words':>6}  {'str':>3} {'rel':>3}  keywords")
    for b in f["beat_table"]:
        print(f"  {b['n']:>2} {b['start_s']:>7.0f} {b['dur_s']:>6.0f} {b['words']:>6}"
              f"  {b['struggle_hits']:>3} {b['relief_hits']:>3}  {', '.join(b['keywords'])}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--title"); ap.add_argument("--views", type=int)
    ap.add_argument("--csv"); ap.add_argument("--json")
    ap.add_argument("-q", "--quiet", action="store_true")
    a = ap.parse_args()

    out = []
    for path in a.inputs:
        meta, cues = load(path)
        if a.title: meta["title"] = a.title
        if a.views: meta["view_count"] = a.views
        f = fingerprint(meta, cues)
        out.append(f)
        if not a.quiet:
            report(f)

    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FLAT, extrasaction="ignore")
            w.writeheader()
            for f in out:
                w.writerow(f)
        print(f"\nwrote {a.csv} ({len(out)} rows) — sort by views to see what travels")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1, ensure_ascii=False))
        print(f"wrote {a.json}")

if __name__ == "__main__":
    main()
