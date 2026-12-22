#!/usr/bin/env python3
"""Lint a hypnosis script before it goes to Drive or to the voice engine.

    check_script.py HYPNOSIS-SCRIPT.md [--book book.txt ...] [--minutes N] [--tempo 0.85]

Checks (see ../references/hypnosis-craft.md and safety.md):
  - header block present (title, "Based on the ideas in", Length target, Ending)
  - required sections, in order, for the ending type
  - safety lines (driving, any time, wide/fully awake or fully alert)
  - banned claims (medical, regression, control, money promises)
  - negative or hedging phrasing inside "The work" (warnings only)
  - sleep tracks: The work starts by 8/30 and ends by 20/30 of the running
    time, nothing rousing after the deepener, pauses lengthen into sleep
  - pause markers well-formed, 1-30 s
  - estimated length within +/-15% of the target
  - with --book: no run of 8+ consecutive words shared with the book
Header "Kind: settle" or "Kind: lesson" marks a playlist track (SKILL.md step 4).
Exit 0 only when nothing FAILs.
"""
import re, sys

CPS = 18.5                       # Alex 1 on turbo, measured (render_batch.py)
PAUSE = re.compile(r"\[pause\s+(\d+(?:\.\d+)?)s\]", re.I)
ANYBRACKET = re.compile(r"\[[^\]]*\]")
WAKE = ["Pre-talk", "Induction", "Deepener", "The work", "Future pacing", "Emergence"]
SLEEP = WAKE[:-1] + ["Into sleep"]
# playlist format: one "settle" track played once, then "lesson" tracks in any order
KINDS = {"settle": SLEEP[:3], "lesson": SLEEP[3:]}
BANNED = [
    r"\bcure[sd]?\b", r"\bheal(s|ed|ing)?\b", r"\btreat(s|ment|ed|ing)?\b", r"\bdiagnos",
    r"\btherapy\b", r"\bmedication\b", r"\bprescription\b",
    r"\bregress", r"\bgo back to (the|a) (time|moment|day) when\b", r"\brecovered memor",
    r"\bobey\b", r"\bsurrender (your )?control\b", r"\bwhatever (i|you are told)\b", r"\bsubliminal\b",
    r"\byou will (lose|earn|make) \$?\d", r"\bguarantee", r"\bpounds\b",
]
# "you don't need/have to" releases effort and is good technique: not flagged.
NEG = re.compile(r"\b(don'?t(?! (?:need|have) to)|won'?t|never|stop|no longer|can'?t)\b", re.I)
HEDGE = re.compile(r"\b(perhaps|maybe|might)\b", re.I)
ROUSE = re.compile(r"\b(wide awake|fully awake|open your eyes|eyes open|wake up|drift back up|energi[sz]ed|alarm|subscribe|website)\b", re.I)


def words(t):
    return re.findall(r"[a-z']+", t.lower())


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    path = a[0]
    books = [a[i + 1] for i, x in enumerate(a) if x == "--book"]
    text = open(path, encoding="utf-8").read()
    fails, warns = [], []
    global CPS
    if "--tempo" in a: CPS *= float(a[a.index("--tempo") + 1])

    # header
    m_len = re.search(r"Length target:\s*(\d+)\s*min", text)
    m_end = re.search(r"Ending:\s*(wake|sleep)\b", text, re.I)
    if not re.search(r"^# .+", text, re.M): fails.append("no '# Title' line")
    if "Based on the ideas in:" not in text: fails.append("header missing 'Based on the ideas in:'")
    if not m_len: fails.append("header missing 'Length target: N min'")
    if not m_end: fails.append("header missing 'Ending: wake|sleep'")
    target = float(a[a.index("--minutes") + 1]) if "--minutes" in a else (float(m_len.group(1)) if m_len else None)
    ending = m_end.group(1).lower() if m_end else "wake"

    # sections
    heads = re.findall(r"^## (.+?)\s*$", text, re.M)
    m_kind = re.search(r"Kind:\s*(settle|lesson)\b", text)
    kind = m_kind.group(1) if m_kind else None
    want = KINDS[kind] if kind else SLEEP if ending == "sleep" else WAKE
    got = [h for h in heads if h in WAKE + ["Into sleep"]]
    if got != want:
        fails.append(f"sections {got} != required {want}")
    sec = {}
    parts = re.split(r"^## (.+?)\s*$", text, flags=re.M)
    for i in range(1, len(parts) - 1, 2):
        sec[parts[i]] = parts[i + 1]
    body = "".join(sec.get(h, "") for h in want)

    # safety lines
    pre = sec.get("Pre-talk", "").lower()
    lesson = kind == "lesson"     # its spoken safety lines are on the settle track
    if lesson and "Do not listen while driving" not in text: fails.append("lesson lacks the written disclaimer")
    if not lesson and "driving" not in pre: fails.append("Pre-talk lacks the not-while-driving line")
    if not lesson and "any time" not in pre and "anytime" not in pre: fails.append("Pre-talk lacks the in-control / stop any time line")
    if ending == "wake":
        em = sec.get("Emergence", "").lower()
        if "wide awake" not in em and "fully awake" not in em: fails.append("Emergence lacks 'wide awake' / 'fully awake'")
        if not re.search(r"\bfive\b", em): warns.append("Emergence has no count up to five")
    else:
        if not lesson and "fully alert" not in pre:
            fails.append("Pre-talk lacks the 'wake fully alert if anything needs you' line")
        for h in ("The work", "Future pacing", "Into sleep"):
            for m in ROUSE.finditer(sec.get(h, "")):
                fails.append(f"rousing phrase in {h} of a sleep track: {m.group(0)!r}")
    if not lesson and not re.search(r"switch (it|this) off|turn (it|this) off|stop listening", pre):
        fails.append("Pre-talk lacks the way out (switch it off if it upsets you)")

    # banned claims
    low = body.lower()
    for pat in BANNED:
        for m in re.finditer(pat, low):
            ctx = low[max(0, m.start() - 40): m.end() + 40].replace("\n", " ")
            fails.append(f"banned claim /{pat}/: ...{ctx}...")

    # negative phrasing in the work
    negs = [m.group(0) for m in NEG.finditer(sec.get("The work", ""))]
    if negs: warns.append(f"The work has negative phrasing {negs}: reframe if you can")
    hedges = [m.group(0) for m in HEDGE.finditer(sec.get("The work", ""))]
    if hedges: warns.append(f"The work hedges {hedges}: use is/will on the key suggestions")

    # pauses and stray brackets
    for b in ANYBRACKET.findall(body):
        m = PAUSE.fullmatch(b)
        if not m: fails.append(f"stray bracket text (would be spoken): {b}")
        elif not 1 <= float(m.group(1)) <= 30: fails.append(f"pause out of range 1-30s: {b}")
    if "..." in body or "\u2026" in body: warns.append("ellipses found: the voice ignores them, use [pause Ns]")
    if re.search(r"\d", PAUSE.sub("", body)): warns.append("digits in spoken text: spell them out")

    # length
    spoken = ANYBRACKET.sub("", body)
    spoken = re.sub(r"\s+", " ", spoken).strip()
    pause_s = sum(float(x) for x in PAUSE.findall(body))
    est = (len(spoken) / CPS + pause_s) / 60
    line = f"length: {len(spoken)} chars speech ({len(spoken)/CPS/60:.1f} min) + {pause_s/60:.1f} min pauses = ~{est:.1f} min"
    if target and abs(est - target) > target * 0.15:
        fails.append(f"{line}, target {target:.0f} min (+/-15%)")

    # sleep tracks: suggestions must land while the listener is still awake
    if ending == "sleep" and got == want and est and kind != "settle":
        def mins(t):
            sp = re.sub(r"\s+", " ", ANYBRACKET.sub("", t)).strip()
            return (len(sp) / CPS + sum(float(x) for x in PAUSE.findall(t))) / 60
        at, marks = 0.0, {}
        for h in want:
            marks[h] = (at, at + mins(sec[h])); at = marks[h][1]
        print("sections: " + ", ".join(f"{h} {s:.1f}-{e:.1f}" for h, (s, e) in marks.items()))
        s, e = marks["The work"]
        if not kind and s > est * 8 / 30: fails.append(f"The work starts at {s:.1f} min: too late, must be by {est*8/30:.1f}")
        if not kind and e > est * 20 / 30: fails.append(f"The work ends at {e:.1f} min: too late, must be by {est*20/30:.1f}")
        ps = [float(x) for x in PAUSE.findall(sec["Into sleep"])]
        k = len(ps) // 3
        if k and sum(ps[-k:]) <= sum(ps[:k]): fails.append("Into sleep: pauses do not lengthen toward the end")

    # verbatim overlap with the source book and any craft books
    for book in books:
        bw = words(open(book, encoding="utf-8", errors="ignore").read())
        grams = {tuple(bw[i:i + 8]) for i in range(len(bw) - 7)}
        sw = words(spoken)
        hits, i = [], 0
        while i < len(sw) - 7:
            if tuple(sw[i:i + 8]) in grams:
                j = i + 8
                while j < len(sw) and tuple(sw[j - 7:j + 1]) in grams: j += 1
                hits.append(" ".join(sw[i:j])); i = j
            else:
                i += 1
        for h in hits:
            fails.append(f"copied from {book.split('/')[-1]} ({len(h.split())} words): \"{h}\"")

    print(line)
    for w in warns: print("WARN ", w)
    fails = list(dict.fromkeys(fails))
    for f in fails: print("FAIL ", f)
    print("OK" if not fails else f"{len(fails)} failure(s)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
