#!/usr/bin/env python3
"""Change detection for packages that were already processed.

Drive keeps old revisions, but the connector cannot download them, so a run
cannot diff today's SCRIPT.md against the one our v2 was built from. The ledger
keeps that text instead: `src_vo` is the user's voiceover, exactly as it stood
when our current SCRIPT-vN was written.

Usage:
  ledger.py vo SCRIPT.md                 print the normalized voiceover body
  ledger.py check LEDGER.json NN SCRIPT.md
        SAME      voiceover unchanged - no re-render. Other sections (shot
                  list, ADDED / REMOVED blocks, header) may still have changed.
        CHANGED   voiceover changed - prints a word diff. Re-process and
                  re-render this package.
        UNKNOWN   ledger has no src_vo for it - compare by reading.
  ledger.py stale LEDGER.json MODTIMES.json
        MODTIMES.json = {"NN": {"SCRIPT.md": iso, "CAPTION.txt": iso,
                                "SOURCES.md": iso}, ...}
        prints every package with a source edited after its basis, and which
        files. A package missing from the ledger is reported as NEW.

The ledger is a Drive file, never a repo file. This script only reads it.
"""
import difflib, json, re, sys

# The sign-off comes in three shapes in the user's originals: "I am Alex Bradeis
# - LETS GET YOU OUT THE HOUSE", "I'm Alex Bradeis. LETS ...", and the bare
# tagline in packages that leave the name out. All three are the shared tail,
# not part of the body.
SIGNOFF = re.compile(
    r"\s*(?:I(?:'|’)?m\s+Alex\s+Bradeis\W*|I\s+am\s+Alex\s+Bradeis\W*)?"
    r"LETS\s+GET\s+YOU\s+OUT\s+THE\s+HOUSE\W*$",
    re.I)


def vo(text):
    lines, keep = text.splitlines(), []
    on = False
    for ln in lines:
        if ln.startswith("## "):
            if on:
                break
            on = ln[3:].strip().lower().startswith("voiceover")
            continue
        if on:
            keep.append(ln)
    if not on and not keep:
        raise SystemExit("no '## Voiceover' section found")
    body = " ".join(" ".join(keep).split())
    return SIGNOFF.sub("", body).strip()


def check(ledger, n, path):
    rec = json.load(open(ledger))["packages"].get(n)
    now = vo(open(path, encoding="utf-8").read())
    if rec is None:
        print("NEW"); return
    old = rec.get("src_vo")
    if old is None:
        print("UNKNOWN"); print(now); return
    if old == now:
        print("SAME"); return
    print("CHANGED")
    a, b = old.split(), now.split()
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if op != "equal":
            print(f"  {op:7} - {' '.join(a[i1:i2])!r}\n          + {' '.join(b[j1:j2])!r}")


def stale(ledger, modtimes):
    pk = json.load(open(ledger))["packages"]
    for n, files in sorted(json.load(open(modtimes)).items()):
        rec = pk.get(n)
        if rec is None:
            print(f"{n} NEW"); continue
        hit = [f"{f} {t}" for f, t in sorted(files.items()) if t and t > rec["basis"]]
        if hit:
            print(f"{n} REVIEW  basis {rec['basis']}  " + "; ".join(hit))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "vo":
        print(vo(open(sys.argv[2], encoding="utf-8").read()))
    elif cmd == "check":
        check(*sys.argv[2:5])
    elif cmd == "stale":
        stale(*sys.argv[2:4])
    else:
        sys.exit(__doc__)
