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

# The sign-off comes in several shapes in the user's originals: "I am Alex
# Bradeis - LETS GET YOU OUT THE HOUSE", "I'm Alex Bradeis. LETS ...", the bare
# tagline in packages that leave the name out, and (from 2026-12-16, folder 33
# on) "Alex Bradeis, your nomad realtor. LETS GET YOU OUT THE HOUSE", and (from
# 2026-12-21) "Alex Bradeis. LETS GET YOU OUT THE HOUSE". All of
# them are the shared tail, not part of the body. "Need a realtor in <place>?"
# varies per package, so it stays in the body.
SIGNOFF = re.compile(
    r"\s*(?:I(?:'|\u2019)?m\s+Alex\s+Bradeis\W*|I\s+am\s+Alex\s+Bradeis\W*"
    r"|Alex\s+Bradeis\W*(?:your\s+nomad\s+realtor\W*)?)?"
    r"LETS\s+GET\s+YOU\s+OUT\s+THE\s+HOUSE\W*$",
    re.I)


# Headings the user's writers have used for the spoken text: "## Voiceover",
# "## Spoken script", "## Script (81 spoken words)".
VO_HEAD = re.compile(r"(voiceover|spoken script|script\b(?!\s*notes))", re.I)


# A writer's note line such as "Word count: 81 spoken words" sometimes sits inside
# the voiceover section. It is not spoken, and it hides the sign-off from SIGNOFF.
WORDCOUNT = re.compile(r"^\s*[*_(]*\s*word count\b", re.I)


def vo(text):
    """The voiceover body. Shapes seen: the older one keeps it under a
    '## Voiceover' heading (a shot list after it); some from folder 33 use
    '## Spoken script' or '## Script (N spoken words)'; most from folder 33 are
    a '# Title' line and the voiceover paragraph, with no other headings."""
    lines, keep = text.splitlines(), []
    on = False
    for ln in lines:
        if ln.startswith("## "):
            if on:
                break
            on = bool(VO_HEAD.match(ln[3:].strip()))
            continue
        if on and not WORDCOUNT.match(ln):
            keep.append(ln)
    if not on and not keep:
        if any(ln.startswith("## ") for ln in lines):
            raise SystemExit("no voiceover section found (## Voiceover / ## Spoken script / ## Script)")
        keep = [ln for ln in lines if not ln.startswith("# ") and not WORDCOUNT.match(ln)]
    body = " ".join(" ".join(keep).split())
    if not body:
        raise SystemExit("no voiceover text found")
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
