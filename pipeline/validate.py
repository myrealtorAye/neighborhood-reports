#!/usr/bin/env python3
"""Pre-publish gate for neighborhood-reports.

    python3 pipeline/validate.py                  # audit every published page
    python3 pipeline/validate.py guides/eb-x/index.html

Exists because of commit fe827e68, "Fix a 400 percent mortgage rate that reached
every published page". Exit 1 on any ERROR; WARN never blocks.

On checking figures: guessing a number's meaning from nearby prose does not work
(a 1.42% property-tax rate, an 80% LTV and a 6.45% mortgage rate all read alike).
So figures are checked against pipeline/data/figures.json — a manifest of every
value the build is allowed to publish, with its source and date, exactly as
llms.txt promises. No manifest, no figure check, and this says so rather than
inventing confidence.
"""
import re, sys, json, html, pathlib, argparse, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
PIPE = ROOT / "pipeline"
SITE = json.loads((PIPE / "data/site.json").read_text())
BASE = SITE["base_url"]
FAM_BY_PATH = {v["crumb"][1]: k for k, v in SITE["families"].items()}

FIG_PATH = PIPE / "data/figures.json"
FIGURES = json.loads(FIG_PATH.read_text()) if FIG_PATH.exists() else None

SOURCE_CUE = re.compile(r"(Zillow|Realtor\.com|Freddie Mac|PMMS|FHFA|HUD|Census|"
                        r"American Community Survey|Department of Education|"
                        r"California City Finance)", re.I)

def resolves(rel):
    rel = rel.strip("/")
    if not rel:
        return True
    return (ROOT / rel / "index.html").exists() or (ROOT / rel).is_file()

def text_of(h):
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", h, flags=re.S | re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", t))

def family_of(path):
    parts = path.parent.relative_to(ROOT).parts
    return FAM_BY_PATH.get(parts[0] + "/") if parts else None

def check(path):
    E, W, I = [], [], []
    raw = path.read_text(errors="replace")
    body = text_of(raw)
    here = BASE + str(path.parent.relative_to(ROOT)).replace("\\", "/") + "/"
    fam = family_of(path)
    self_canon = SITE["families"].get(fam, {}).get("self_canonical", True) if fam else True

    # ---- title
    m = re.search(r"<title>(.*?)</title>", raw, re.S)
    if not m:
        E.append("no <title>")
    else:
        t = html.unescape(m.group(1)).strip()
        if len(t) > 65: W.append(f"title {len(t)} chars, over the 50-60 target: {t[:72]!r}")

    # ---- meta description
    m = re.search(r'<meta name="description" content="(.*?)">', raw, re.S)
    if not m:
        E.append("no meta description")
    else:
        d = html.unescape(m.group(1)).strip()
        if len(d) > 165: W.append(f"description {len(d)} chars (>165)")
        if d and not re.search(r"[.!?\"')\]…]$", d):
            W.append(f"description cut mid-word, Google shows this verbatim: ...{d[-30:]!r}")

    # ---- canonical
    m = re.search(r'<link rel="canonical" href="(.*?)">', raw)
    if not m:
        E.append("no canonical")
    else:
        c = m.group(1)
        if not c.startswith(BASE):
            E.append(f"canonical points off-site: {c}")
        elif c == here:
            if not self_canon:
                W.append(f"{fam} page is self-canonical; family config says it should "
                         f"point at its city page")
        else:
            tgt = c[len(BASE):]
            if not resolves(tgt):
                E.append(f"canonical target does not exist: {c}")
            elif self_canon:
                E.append(f"canonical {c} != page location {here}")
            else:
                I.append(f"canonicalised to {tgt} (by design for {fam})")

    # ---- schema, only what this family should carry
    want = set(SITE["families"].get(fam, {}).get("schema", [])) if fam else set()
    types = set()
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S):
        try:
            o = json.loads(b)
        except json.JSONDecodeError as ex:
            E.append(f"invalid JSON-LD: {ex}")
            continue
        ty = o.get("@type")
        types |= set(ty) if isinstance(ty, list) else {ty}
    if "RealEstateAgent" not in types:
        W.append("no RealEstateAgent entity block")
    for req in ("Article", "BreadcrumbList"):
        if req in want and req not in types:
            W.append(f"family {fam!r} should carry {req} schema, missing")

    # ---- heading sanity (catches <h2 id="mt">Mt</h2>)
    for lvl, _sid, txt in re.findall(r'<h([234]) id="([^"]*)">(.*?)</h\1>', raw, re.S):
        h = html.unescape(re.sub(r"<[^>]+>", "", txt)).strip()
        if len(h) <= 3 and h.isalpha() and h.lower() not in {"adu", "faq", "ca", "ged", "esl"}:
            E.append(f"h{lvl} looks truncated: {h!r} — sentence split on a period?")

    # ---- figures, against the manifest only
    if FIGURES is not None:
        for key, spec in FIGURES.get("values", {}).items():
            lo, hi = spec["min"], spec["max"]
            for mm in re.finditer(spec["pattern"], body):
                v = float(mm.group(1).replace(",", ""))
                if not (lo <= v <= hi):
                    E.append(f"{key}={v} outside allowed {lo}..{hi}")
        if not SOURCE_CUE.search(body) and re.search(r"\d+(?:\.\d+)?\s*%", body):
            W.append("states figures but names no approved source (llms.txt promises one)")

    # ---- internal links resolve
    for href in set(re.findall(r'href="(' + re.escape(BASE) + r'[^"#]*)"', raw)):
        if not resolves(href[len(BASE):]):
            E.append(f"internal link 404: {href}")
    return E, W, I

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pages", nargs="*")
    ap.add_argument("-v", "--verbose", action="store_true", help="show warnings per page")
    ap.add_argument("--max-show", type=int, default=20)
    a = ap.parse_args()

    pages = ([pathlib.Path(p).resolve() for p in a.pages] if a.pages
             else sorted(p for p in ROOT.rglob("index.html")
                         if ".git" not in p.parts and "pipeline" not in p.parts))
    nE = nW = 0
    kinds, shown = collections.Counter(), 0
    for p in pages:
        E, W, _I = check(p)
        nE += len(E); nW += len(W)
        for m in E: kinds["ERROR " + re.split(r"[:—]", m)[0].strip()[:50]] += 1
        for m in W: kinds["warn  " + re.split(r"[:—(]", m)[0].strip()[:50]] += 1
        if E and shown < a.max_show:
            shown += 1
            print(f"\n{p.relative_to(ROOT)}")
            for m in E: print(f"  ERROR {m}")
            if a.verbose:
                for m in W: print(f"  warn  {m}")

    print(f"\n{'=' * 66}")
    print(f"pages checked: {len(pages)}   errors: {nE}   warnings: {nW}")
    if FIGURES is None:
        print("figure checking: OFF — pipeline/data/figures.json does not exist yet.")
        print("  This is the gap that let a 400% mortgage rate reach every page.")
    print("\nby kind:")
    for k, c in kinds.most_common(14):
        print(f"  {c:6d}  {k}")
    return 1 if nE else 0

if __name__ == "__main__":
    sys.exit(main())
