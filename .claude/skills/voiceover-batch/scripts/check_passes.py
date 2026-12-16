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
