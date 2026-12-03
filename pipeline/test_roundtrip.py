#!/usr/bin/env python3
"""Regression test: every published page must survive parse -> build unchanged.

    python3 pipeline/test_roundtrip.py              # all self-canonical families
    python3 pipeline/test_roundtrip.py guides

If this fails, build.py has drifted from what is actually published, and a
rebuild would silently change live pages. Exit 1 on any mismatch.
"""
import sys, pathlib, hashlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import parse as P, build as B                                    # noqa: E402

PROVEN = ["guides"]          # families with a verified 100% round-trip

def run(fam, limit=None):
    pages = sorted((ROOT / fam).glob("*/index.html"))[:limit]
    ok, bad, err = 0, [], []
    for p in pages:
        try:
            meta, body = B.split_front(P.parse(p))
            out = B.render(meta, body).encode()
            if hashlib.sha256(out).digest() == hashlib.sha256(p.read_bytes()).digest():
                ok += 1
            else:
                bad.append((p.parent.name, len(p.read_bytes()), len(out)))
        except Exception as ex:
            err.append((p.parent.name, f"{type(ex).__name__}: {ex}"))
    return pages, ok, bad, err

def main():
    fams = sys.argv[1:] or PROVEN
    rc = 0
    for fam in fams:
        pages, ok, bad, err = run(fam)
        n = len(pages)
        pct = 100 * ok / n if n else 0.0
        print(f"{fam}: {ok}/{n} byte-identical ({pct:.1f}%), "
              f"{len(bad)} mismatched, {len(err)} errored")
        for name, a, b in bad[:6]:
            print(f"    MISMATCH {name}: {a}B published vs {b}B rebuilt ({b - a:+d})")
        for name, msg in err[:6]:
            print(f"    ERROR    {name}: {msg[:110]}")
        if bad or err:
            rc = 1
    print("PASS" if rc == 0 else "FAIL")
    return rc

if __name__ == "__main__":
    sys.exit(main())
