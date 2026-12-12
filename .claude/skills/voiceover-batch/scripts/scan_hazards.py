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

def main(path):
    d = json.load(open(path))
    hits = collections.defaultdict(lambda: collections.defaultdict(set))
    rule6 = collections.defaultdict(set)

    for k, t in sorted(d.items()):
        body = t.replace(SIG, "")
        for m in re.findall(r'\b[A-Z]{2,}\b', body):
            hits["ALL-CAPS"][m].add(k)
        for m in re.findall(r'\b(?:[A-Z]\.){1,3}|\b[A-Z][a-z]{0,3}\.(?=\s[A-Z])', body):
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
        for m in re.findall(r'\b\d{1,2}\s*(?:AM|PM|a\.m\.|p\.m\.)\b', body):
            rule6[f"clock time: {m}"].add(k)
        for m in re.findall(r'\b\d{1,2}:\d{2}\b', body):
            rule6[f"clock time: {m}"].add(k)
        for m in re.findall(r'\$\d[\d,]*', body):
            rule6[f"price: {m}"].add(k)
        for m in re.findall(r'\b\d{3,5}\s+[A-Z][a-z]+(?:\s+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Drive|Dr))?', body):
            rule6[f"street number: {m}"].add(k)
        for m in re.findall(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}\b', body):
            rule6[f"numeric date: {m}"].add(k)

    print(f"{len(d)} scripts, {sum(len(v) for v in d.values())} chars, "
          f"est ${sum(len(v) for v in d.values())/1e6*4:.4f}")
    print(f"sign-off present in {sum(1 for t in d.values() if SIG in t)}/{len(d)} "
          f"(must be all of them)")

    for cat, found in hits.items():
        print(f"\n### {cat}")
        if not found: print("   none"); continue
        for tok, ks in sorted(found.items(), key=lambda x: -len(x[1])):
            flag = "" if tok in SAFE_CAPS else "  <-- decide"
            print(f"   {tok!r:30s} scripts {','.join(sorted(ks))}{flag}")

    print("\n### HARD RULE 6 - hours / addresses / prices / numeric dates")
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
