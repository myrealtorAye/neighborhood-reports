#!/usr/bin/env python3
"""Insert (or refresh) the events opt-in block just before </main> on every page.
Idempotent: re-running replaces the existing block instead of stacking copies."""
import os, re, sys

ROOT = "/home/user/neighborhood-reports"
SNIP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "optin-block.html")
START, END = "<!-- EVENTS-OPTIN-START -->", "<!-- EVENTS-OPTIN-END -->"

only = sys.argv[1] if len(sys.argv) > 1 else None
block = open(SNIP, encoding="utf-8").read().strip()
pat = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)

added = refreshed = skipped = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d != ".git"]
    for fn in filenames:
        if not fn.endswith(".html"):
            continue
        path = os.path.join(dirpath, fn)
        rel = os.path.relpath(path, ROOT)
        if only and not rel.startswith(only):
            continue
        html = open(path, encoding="utf-8").read()
        if START in html:
            new, n = pat.subn(lambda m: block, html)
            if n:
                refreshed += 1
        elif "</main>" in html:
            new = html.replace("</main>", block + "\n</main>", 1)
            added += 1
        else:
            skipped += 1
            print("  no </main>:", rel)
            continue
        if new != html:
            open(path, "w", encoding="utf-8").write(new)

print(f"added {added}  refreshed {refreshed}  skipped {skipped}")
