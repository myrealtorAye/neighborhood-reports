#!/usr/bin/env python3
"""Gate: prove Hallmark (pass one) then Humanizer (pass two) ran on the FINAL text.

    check_passes.py PKG_DIR [PKG_DIR ...]

Each PKG_DIR must hold passes.json (written during steps 3-4) plus the files it
names. passes.json:

{
  "rules": {"hallmark-copy.md": "<sha256 of the file as read>",
            "humanizer.md":     "<sha256 of the file as read>"},
  "vo_file": "vo.txt",                 # spoken body, as sent to the voice engine
  "caption_file": "CAPTION.txt",
  "spoken_file": "spoken.txt",         # optional: the text actually sent to the voice
                                       # engine, when it differs from vo_file
  "speech_map": [{"written": "BB.Q", "spoken": "Bee Bee Q"}],   # optional respellings
  "vo":      {"text_sha256": "...", "hallmark": {...}, "humanizer": {...}},
  "caption": {"text_sha256": "...", "hallmark": {...}, "humanizer": {...}}
}

hallmark has one key per check in references/hallmark-copy.md: swap_test,
three_tests, refused_phrases, punctuation. humanizer has one key per pattern,
"§1" ... "§26". Each value is a list of edits [{"before": "...", "after": "..."}]
- an empty list means "checked, nothing to change". Every key must be present:
a missing key is a pattern nobody looked at.

text_sha256 is sha256 of the text with whitespace collapsed to single spaces.
It ties the record to the final text, so any edit made after the passes fails
the gate until the passes are re-run on the new text.

spoken_file may differ from vo_file ONLY by speech preparation: digits spelled
out, abbreviations expanded, case, punctuation, and the respellings declared in
speech_map. Anything else is an unreviewed content change and fails the gate.

Exit 0 only when every package passes. render_batch.py runs this for every
package it is asked to render (--passes-root).
"""
import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.join(HERE, "..", "references")
HALLMARK_KEYS = ["swap_test", "three_tests", "refused_phrases", "punctuation"]
HUMANIZER_KEYS = [f"§{i}" for i in range(1, 27)]
REFUSED = ["elevate", "unlock", "transform", "game-changer", "seamless", "curated",
           "nestled", "hidden gem", "must-visit", "dive in", "level up"]


def norm(t):
    return " ".join(t.split())


def sha_text(t):
    return hashlib.sha256(norm(t).encode()).hexdigest()


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


NUMW = set("""zero oh one two three four five six seven eight nine ten eleven twelve thirteen
fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy
eighty ninety hundred thousand million billion first second third fourth fifth sixth seventh
eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth
eighteenth nineteenth twentieth thirtieth hundredth thousandth and""".split())
EXPAND = {"st": "saint street", "mt": "mount", "ave": "avenue", "blvd": "boulevard",
          "rd": "road", "dr": "drive doctor", "n": "north", "s": "south", "e": "east", "w": "west",
          "sf": "san francisco", "us": "u s united states", "jr": "junior", "sr": "senior",
          "jan": "january", "feb": "february", "mar": "march", "apr": "april", "jun": "june",
          "jul": "july", "aug": "august", "sep": "september", "sept": "september", "oct": "october",
          "nov": "november", "dec": "december", "mon": "monday", "tue": "tuesday", "tues": "tuesday",
          "wed": "wednesday", "thu": "thursday", "thurs": "thursday", "fri": "friday",
          "sat": "saturday", "sun": "sunday", "am": "a m", "pm": "p m", "&": "and", "%": "percent",
          "+": "plus and", "th": "", "nd": "", "rd": "", "vs": "versus", "no": "number"}
SPOKEN_OK = NUMW | {w for v in EXPAND.values() for w in v.split()}


def _tok(t):
    return re.findall(r"[a-z]+|\d+|[&%+]", t.lower())


def speech_equivalent(written, spoken, speech_map=()):
    """[] if `spoken` is `written` after speech prep only, else the differences."""
    import difflib
    for m in speech_map or ():
        w, sp = m.get("written", ""), m.get("spoken", "")
        if not w or len(w.split()) > 4 or len(sp.split()) > 6:
            return [f"speech_map entry not a short respelling: {m}"]
        written = re.sub(re.escape(w), sp, written, flags=re.I)
    a, b = _tok(written), _tok(spoken)
    bad = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        ws, ss = a[i1:i2], b[j1:j2]
        num = lambda xs: all(x.isdigit() or x in EXPAND for x in xs)
        said = lambda xs: all(x in SPOKEN_OK for x in xs)
        sfx = lambda xs: all(x in ("th", "nd", "rd", "st") for x in xs)
        # speech prep in either direction: "24" <-> "twenty four", "SF" <-> "San Francisco"
        if ws and num(ws) and said(ss) and (ss or sfx(ws)):
            continue
        if ss and num(ss) and said(ws) and (ws or sfx(ss)):
            continue
        if (not ws and all(x == "and" for x in ss)) or (not ss and all(x == "and" for x in ws)):
            continue
        bad.append(f"'{' '.join(ws)}' -> '{' '.join(ss)}'")
    return bad


def lint_vo(t):
    """Mechanical leftovers a real pass cannot leave in a spoken body."""
    bad = []
    if re.search(r"[—–]| - ", t):
        bad.append("dash connector (Hallmark punctuation / Humanizer §8)")
    if re.search(r"[“”‘’]", t):
        bad.append("curly quotes (Humanizer §21)")
    for w in REFUSED:
        if re.search(rf"\b{re.escape(w)}", t, re.I):
            bad.append(f"refused phrase '{w}' (Hallmark)")
    if re.search(r"\bhere'?s (the thing|what you need)|\bhonestly\?|nobody tells you", t, re.I):
        bad.append("staged run-up (Humanizer §4)")
    return bad


def render_text_file(pkg):
    """The file whose text the voice engine must receive for this package."""
    rec = json.load(open(os.path.join(pkg, "passes.json")))
    return os.path.join(pkg, rec.get("spoken_file") or rec["vo_file"])


def check(pkg):
    errs = []
    p = os.path.join(pkg, "passes.json")
    if not os.path.exists(p):
        return [f"no passes.json - steps 3-4 (Hallmark then Humanizer) were not recorded"]
    try:
        rec = json.load(open(p))
    except Exception as e:
        return [f"passes.json unreadable: {e}"]

    for name in ("hallmark-copy.md", "humanizer.md"):
        want = sha_file(os.path.join(REFS, name))
        got = rec.get("rules", {}).get(name)
        if got != want:
            errs.append(f"rules[{name}] is {str(got)[:12]}, current file is {want[:12]} - "
                        f"read the current references/{name} and redo the pass")

    for part, fkey in (("vo", "vo_file"), ("caption", "caption_file")):
        fn = rec.get(fkey)
        if not fn or not os.path.exists(os.path.join(pkg, fn)):
            errs.append(f"{fkey} missing or not found: {fn}")
            continue
        text = open(os.path.join(pkg, fn), encoding="utf-8").read()
        r = rec.get(part, {})
        if r.get("text_sha256") != sha_text(text):
            errs.append(f"{part}: text changed after the passes were recorded - re-run both passes on {fn}")
        for tool, keys in (("hallmark", HALLMARK_KEYS), ("humanizer", HUMANIZER_KEYS)):
            got = r.get(tool)
            if not isinstance(got, dict):
                errs.append(f"{part}.{tool} missing - pass not run")
                continue
            missing = [k for k in keys if k not in got]
            if missing:
                errs.append(f"{part}.{tool} skipped: {', '.join(missing)}")
            for k, edits in got.items():
                if not isinstance(edits, list):
                    errs.append(f"{part}.{tool}.{k} must be a list of edits ([] if clean)")
                    continue
                for e in edits:
                    a = norm(e.get("after", "")) if isinstance(e, dict) else ""
                    if a and a not in norm(text):
                        errs.append(f"{part}.{tool}.{k}: edit not in final text: '{a[:60]}'")
        if part == "vo":
            spf = rec.get("spoken_file")
            if spf:
                if not os.path.exists(os.path.join(pkg, spf)):
                    errs.append(f"spoken_file not found: {spf}")
                else:
                    spoken = open(os.path.join(pkg, spf), encoding="utf-8").read()
                    diff = speech_equivalent(text, spoken, rec.get("speech_map"))
                    errs += [f"spoken text differs beyond speech prep: {d}" for d in diff[:6]]
                    text = spoken
            errs += [f"vo: {b}" for b in lint_vo(text)]
    return errs


def main(pkgs):
    failed = 0
    for pkg in pkgs:
        errs = check(pkg)
        name = os.path.basename(os.path.normpath(pkg))
        if errs:
            failed += 1
            print(f"FAIL {name}")
            for e in errs:
                print(f"   - {e}")
        else:
            print(f"ok   {name}")
    print(f"passes recorded on final text: {len(pkgs) - failed}/{len(pkgs)}")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
