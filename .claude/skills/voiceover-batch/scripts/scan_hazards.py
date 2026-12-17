#!/usr/bin/env python3
"""Scan voiceover text for speech hazards.

Usage:  scan_hazards.py vo.json
        vo.json = {"01": "<voiceover text>", "02": ...}

Exits 1 if a hard-rule-6 violation is found (hours, addresses, prices in a
voiceover). Those are removed, never respelled.
"""
import json, re, sys, collections

SIG = "LETS GET YOU OUT THE HOUSE"
SAFE_CAPS = {"PM", "AM"}   # still reported, but common and usually handled

# Real abbreviations only - see the note in main().
ABBREV = re.compile(
    r'\b(?:St|Mt|Ave|Blvd|Rd|Dr|Fwy|Hwy|Pkwy|Ln|Ct|Ste|Apt|Bldg|'
    r'Jr|Sr|Mr|Mrs|Ms|Prof|Gov|Sen|Rep|Capt|Sgt|'
    r'No|Vol|Dept|Est|Approx|Incl|vs|etc|dba)\.'
)

# Hard rule 6 on the FINAL spoken text. Bodies spell numbers out for speech, so
# a digit-only scan is blind exactly where it matters ("nine a m", "twelve
# dollars", "one twenty Main Street"). render_batch.py blocks on any hit.
NUM = (r"(?:zero|oh|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
       r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|"
       r"forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)")
NUMS = rf"{NUM}(?:[ -]{NUM})*"
RULE6 = [
    ("clock time", rf"\b\d{{1,2}}\s*(?:AM|PM|a\.m\.|p\.m\.)(?!\w)|\b\d{{1,2}}:\d{{2}}\b"),
    ("clock time", rf"\b{NUMS}\s+(?:a\.?\s?m\b\.?|p\.?\s?m\b\.?|o'clock\b)"),
    ("clock time", r"\b(?:until|till|til|from|at|to)\s+(?:noon|midnight)\b"),
    ("price", r"\$\s?\d|\b(?:dollars?|bucks|cents)\b"),
    ("street number", r"\b\d{3,5}\s+[A-Z][a-z]+(?:\s+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Drive|Dr))?"),
    ("street number", rf"\b{NUMS}\s+(?:[A-Z][a-z]+\s+){{1,3}}(?:Street|Avenue|Boulevard|Road|Drive|Lane|Way|Court|Place|Parkway)\b"),
    ("phone", r"\b\d{3}[-. )]\s?\d{3}[-. ]\d{4}\b"),
    ("parking", r"\bparking\b"),
]


def rule6_hits(text):
    """[(kind, matched text)] for every hard rule 6 violation in a spoken body."""
    body = text.replace(SIG, "")
    out = []
    for kind, rx in RULE6:
        for m in re.finditer(rx, body, re.I if kind in ("clock time", "price", "parking") else 0):
            out.append((kind, m.group(0)))
    return out


def main(path):
    d = json.load(open(path))
    hits = collections.defaultdict(lambda: collections.defaultdict(set))
    rule6 = collections.defaultdict(set)

    for k, t in sorted(d.items()):
        body = t.replace(SIG, "")
        for m in re.findall(r'\b[A-Z]{2,}\b', body):
            hits["ALL-CAPS"][m].add(k)
        # Mixed case with a capital run inside a word ("SacRT", "BayFC"): the
        # engine may read the run as a word or as letters. Added Dec 17. One
        # capital after a lowercase letter ("McHenry", "eXp") is not flagged.
        for m in re.findall(r'\b[A-Za-z]*[a-z][A-Z]{2,}[A-Za-z]*\b', body):
            hits["MIXED-CASE acronym - spell it out"][m].add(k)
        # Only KNOWN abbreviations. An earlier version matched any short
        # capitalised word before a period, which flagged every sentence that
        # happened to end in "Day." / "City." / "Hill." A scanner that cries
        # wolf gets ignored, so this trades recall for precision: a new
        # abbreviation that is not listed here is caught at the ear-check.
        for m in re.findall(r'\b(?:[A-Z]\.){2,3}', body):
            hits["abbrev-with-period"][m].add(k)
        for m in re.findall(ABBREV, body):
            hits["abbrev-with-period"][m].add(k)
        # Punctuation INSIDE a proper noun. The engine reads it as prosody, so a
        # colon or an internal period puts a pause in the middle of a name.
        # Confirmed by ear: "Magic: The Gathering" paused at the colon.
        for m in re.findall(r"\b[A-Z][\w']*:\s+[A-Z][\w']*", body):
            hits["COLON in a name - remove it"][m].add(k)
        for m in re.findall(r"\b\w*[A-Za-z]\.[A-Za-z]\w*", body):
            hits["INTERNAL PERIOD in a name - remove it"][m].add(k)
        for m in re.findall(r"\b[A-Z][\w']*-[A-Za-z0-9][\w']*", body):
            hits["hyphen in a name - judge by ear"][m].add(k)
        # --- hard rule 6 violations ---
        for kind, m in rule6_hits(t):
            rule6[f"{kind}: {m}"].add(k)

    print(f"{len(d)} scripts, {sum(len(v) for v in d.values())} chars, "
          f"est ${sum(len(v) for v in d.values())/1e6*4:.4f}")
    # Outro since 2026-12-16: the body ends on "Need a realtor in <place>?" and the
    # name + "LETS GET YOU OUT THE HOUSE" come only from the approved tail audio.
    end = re.compile(r"Need a realtor in [^?]+\?$")
    bad = [k for k, t in d.items() if not end.search(t.strip()) or SIG in t
           or re.search(r"Bradeis|Braydiss|nomad realtor", t)]
    print(f"outro shape ok in {len(d) - len(bad)}/{len(d)} (must be all of them)"
          + (f" - fix: {', '.join(map(str, bad))}" if bad else ""))

    for cat, found in hits.items():
        print(f"\n### {cat}")
        if not found: print("   none"); continue
        for tok, ks in sorted(found.items(), key=lambda x: -len(x[1])):
            flag = "" if tok in SAFE_CAPS else "  <-- decide"
            print(f"   {tok!r:30s} scripts {','.join(sorted(ks))}{flag}")

    print("\n### HARD RULE 6 - hours / addresses / prices")
    if not rule6:
        print("   clean")
        return 0
    for tok, ks in sorted(rule6.items()):
        print(f"   {tok:44s} scripts {','.join(sorted(ks))}")
    print(f"\n   {len(rule6)} violations. REMOVE these from the voiceover and put")
    print( "   them in CAPTION.txt. Do not respell them.")
    return 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "vo.json"))
