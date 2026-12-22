#!/usr/bin/env python3
"""Lint a hypnosis script before it goes to Drive or to the voice engine.

    check_script.py HYPNOSIS-SCRIPT.md [--book book.txt] [--minutes N]

Checks (see ../references/hypnosis-craft.md and safety.md):
  - header block present (title, "Based on the ideas in", Length target, Ending)
  - required sections, in order, for the ending type
  - safety lines (driving, any time, wide/fully awake or fully alert)
  - banned claims (medical, regression, control, money promises)
  - negative phrasing inside "The work" (warning only, max 3 allowed)
  - pause markers well-formed, 1-30 s
  - estimated length within +/-15% of the target
  - with --book: no run of 8+ consecutive words shared with the book
Exit 0 only when nothing FAILs.
"""
import re, sys

CPS = 18.5                       # Alex 1 on turbo, measured (render_batch.py)
PAUSE = re.compile(r"\[pause\s+(\d+(?:\.\d+)?)s\]", re.I)
ANYBRACKET = re.compile(r"\[[^\]]*\]")
WAKE = ["Pre-talk", "Induction", "Deepener", "The work", "Future pacing", "Emergence"]
SLEEP = WAKE[:-1] + ["Into sleep"]
BANNED = [
    r"\bcure[sd]?\b", r"\bheal(s|ed|ing)?\b", r"\btreat(s|ment|ed|ing)?\b", r"\bdiagnos",
    r"\btherapy\b", r"\bmedication\b", r"\bprescription\b",
    r"\bregress", r"\bgo back to (the|a) (time|moment|day) when\b", r"\brecovered memor",
    r"\bobey\b", r"\bsurrender (your )?control\b", r"\bwhatever (i|you are told)\b", r"\bsubliminal\b",
    r"\byou will (lose|earn|make) \$?\d", r"\bguarantee", r"\bpounds\b",
]
NEG = re.compile(r"\b(don'?t|won'?t|never|stop|no longer|can'?t)\b", re.I)


def words(t):
    return re.findall(r"[a-z']+", t.lower())


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    path = a[0]
    book = a[a.index("--book") + 1] if "--book" in a else None
    text = open(path, encoding="utf-8").read()
    fails, warns = [], []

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
    want = SLEEP if ending == "sleep" else WAKE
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
    if "driving" not in pre: fails.append("Pre-talk lacks the not-while-driving line")
    if "any time" not in pre and "anytime" not in pre: fails.append("Pre-talk lacks the in-control / stop any time line")
    if ending == "wake":
        em = sec.get("Emergence", "").lower()
        if "wide awake" not in em and "fully awake" not in em: fails.append("Emergence lacks 'wide awake' / 'fully awake'")
        if not re.search(r"\bfive\b", em): warns.append("Emergence has no count up to five")
    else:
        if "fully alert" not in sec.get("Into sleep", "").lower():
            fails.append("Into sleep lacks the 'wake fully alert if anything needs your attention' line")

    # banned claims
    low = body.lower()
    for pat in BANNED:
        for m in re.finditer(pat, low):
            ctx = low[max(0, m.start() - 40): m.end() + 40].replace("\n", " ")
            fails.append(f"banned claim /{pat}/: ...{ctx}...")

    # negative phrasing in the work
    negs = [m.group(0) for m in NEG.finditer(sec.get("The work", ""))]
    if len(negs) > 3: fails.append(f"The work has {len(negs)} negative phrasings {negs[:8]}: reframe positively")
    elif negs: warns.append(f"The work has negative phrasing {negs}: reframe if you can")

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

    # verbatim overlap with the book
    if book:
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
            fails.append(f"copied from the book ({len(h.split())} words): \"{h}\"")

    print(line)
    for w in warns: print("WARN ", w)
    fails = list(dict.fromkeys(fails))
    for f in fails: print("FAIL ", f)
    print("OK" if not fails else f"{len(fails)} failure(s)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
