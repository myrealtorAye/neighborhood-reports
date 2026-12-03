#!/usr/bin/env python3
"""Generate a neighborhood-reports page from content + the shared data layer.

    python3 pipeline/build.py pipeline/content/probate/01-house-in-moms-name.md

Content is markdown with YAML-ish frontmatter. The shared layer (agent entity,
Orca Sunset CSS, site config) lives in pipeline/data and pipeline/templates, so
a change there is one edit plus a rebuild, not a 1,894-file commit.
"""
import json, re, sys, html, pathlib, argparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
PIPE = ROOT / "pipeline"
SITE = json.loads((PIPE / "data/site.json").read_text())
CSS = (PIPE / "templates/page.css").read_text()
AGENT_LD = ('<script type="application/ld+json">\n'
            + (PIPE / "data/agent.jsonld").read_text().strip()
            + "\n</script>")
BASE = SITE["base_url"]
AGENT_ID = BASE + "about/#agent"

# ---------------------------------------------------------------- frontmatter
def split_front(text):
    if not text.startswith("---"):
        raise SystemExit("content needs a --- frontmatter block")
    _, fm, body = text.split("---", 2)
    meta, key = {}, None
    for line in fm.strip().splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if re.match(r"^\s*-\s", line):                      # list item
            if not isinstance(meta.get(key), list):         # key was set to None
                meta[key] = []
            meta[key].append(line.split("-", 1)[1].strip().strip('"'))
        else:
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip().strip('"')
            meta[key] = val if val else None
    return meta, body.strip()

# ------------------------------------------------------------------- markdown
def slugify(s):
    """Matches the ids already published.

    Derived empirically from 5,408 heading/id pairs: lowercase, drop ( ) , . and
    turn whitespace runs into hyphens. Apostrophes, ampersands, slashes, plus and
    bang are all KEPT.

    Legal HTML5, but an apostrophe in an id is awkward in CSS selectors and URL
    fragments. Kept deliberately so rebuilds don't silently change every anchor
    on the live site; change it as its own commit if you want it cleaned up.
    """
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"[(),.]", "", s.lower())           # derived from 5,408 live headings
    return re.sub(r"[\s_]+", "-", s).strip("-")

def esc(s):
    """Escape for a double-quoted attribute. Leaves ' raw, as the live pages do."""
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))

def inline(s):
    """Markdown inline -> HTML. Links get rel=noopener when external."""
    s = s.replace("&", "&amp;")                    # before any tag is inserted
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    def link(m):
        label, href = m.group(1), m.group(2)
        rel = "" if href.startswith(BASE) or href.startswith("/") else ' rel="noopener"'
        return f'<a href="{href}"{rel}>{label}</a>'
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, s)

def body_to_html(md):
    out, buf, in_ul = [], [], False
    def flush():
        if buf:
            out.append("<p>" + inline(" ".join(buf)) + "</p>")
            buf.clear()
    def close_ul():
        nonlocal in_ul
        if in_ul:
            out.append("</ul>")
            in_ul = False
    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush(); close_ul(); continue
        m = re.match(r"^(#{2,4})\s+(.*)$", line)
        if m:
            flush(); close_ul()
            lvl, txt = len(m.group(1)), m.group(2).strip()
            out.append(f'<h{lvl} id="{slugify(txt)}">{inline(txt)}</h{lvl}>')
            continue
        if line.strip() == "---":
            flush(); close_ul(); out.append("<hr>"); continue
        if re.match(r"^\s*[-*]\s+", line):
            flush()
            if not in_ul:
                out.append("<ul>"); in_ul = True
            out.append("<li>" + inline(re.sub(r"^\s*[-*]\s+", "", line)) + "</li>")
            continue
        buf.append(line.strip())
    flush(); close_ul()
    return "\n".join(out)

# --------------------------------------------------------------------- schema
def ld(obj):
    return ('<script type="application/ld+json">\n'
            + json.dumps(obj, indent=2, ensure_ascii=False)
            + "\n</script>")

def article_ld(h1, url):
    return ld({
        "@context": "https://schema.org", "@type": "Article", "headline": h1,
        "author": {"@type": "Person", "@id": AGENT_ID, "name": SITE["author"]},
        "publisher": {"@type": "Organization",
                      "name": f'{SITE["author"]}, {SITE["brokerage"]}'},
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "url": url,
    })

def crumb_ld(h1, url, fam):
    label, path = SITE["families"][fam]["crumb"]
    items = [("Home", BASE), (label, BASE + path), (h1, url)]
    return ld({
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n, "item": u}
            for i, (n, u) in enumerate(items, 1)
        ],
    })

def faq_ld(pairs):
    return ld({
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in pairs
        ],
    })

# ----------------------------------------------------------------------- page
def describe(meta, body, limit=155):
    """Meta description. Faithful to existing pages: hard char cut, no ellipsis."""
    if meta.get("description"):
        return meta["description"]
    first = next((l.strip() for l in body.splitlines()
                  if l.strip() and not l.startswith("#")), "")
    first = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", first)
    return first[:limit]

def related_nav(meta, fam):
    rel = meta.get("related") or []
    if not rel:
        return ""
    lis = "".join(
        f'<li><a href="{BASE}{fam}s/{r.split("|")[0].strip()}/">'
        f'{r.split("|")[1].strip()}</a></li>' for r in rel if "|" in r)
    label, path = SITE["families"][fam]["crumb"]
    return (f'<nav aria-label="Related {fam}s"><h2>More Bay Area local {fam}s</h2>'
            f'<ul>{lis}</ul><p><a href="{BASE}{path}">All local {fam}s</a> · '
            f'<a href="{BASE}">Neighborhood market reports</a></p></nav>')

def render(meta, body):
    fam = meta.get("family", "guide")
    if fam not in SITE["families"]:
        raise SystemExit(f"unknown family {fam!r}; have {list(SITE['families'])}")
    slug = meta["slug"]
    h1 = meta["h1"]
    url = f'{BASE}{SITE["families"][fam]["crumb"][1]}{slug}/'
    title = meta.get("title") or f'{h1} | {SITE["author"]}'
    desc = describe(meta, body)
    e = esc

    blocks = []
    want = SITE["families"][fam]["schema"]
    if "Article" in want:        blocks.append(article_ld(h1, url))
    if "BreadcrumbList" in want: blocks.append(crumb_ld(h1, url, fam))
    if "FAQPage" in want and meta.get("faq"):
        pairs = [tuple(x.split("||", 1)) for x in meta["faq"] if "||" in x]
        if pairs: blocks.append(faq_ld([(q.strip(), a.strip()) for q, a in pairs]))
    blocks.append(AGENT_LD)

    ga = SITE["ga4_id"]
    head = "\n".join([
        "<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script>',
        "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push"
        f"(arguments);}}gtag('js',new Date());gtag('config','{ga}');</script>",
        f"<title>{e(title)}</title>",
        f'<meta name="description" content="{e(desc)}">',
        f'<link rel="canonical" href="{url}">',
        f'<meta name="author" content="{SITE["author"]}">',
        '<meta name="robots" content="index, follow, max-snippet:-1, '
        'max-image-preview:large">',
        '<meta property="og:type" content="article">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{url}">',
        *blocks,
        '<link rel="preconnect" href="https://fonts.googleapis.com">',
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        f'<link rel="stylesheet" href="{SITE["fonts_href"]}">',
        f"<style>{CSS}</style>", "</head>",
    ])

    sig = f'{SITE["author"]} | {SITE["brokerage"]} | CA DRE #{SITE["dre"]}'
    parts = [f'<h1 id="{slugify(h1)}">{e(h1)}</h1>', body_to_html(body), "<hr>"]
    for k in ("closing", "cta"):
        if meta.get(k): parts.append(f"<p>{inline(meta[k])}</p>")
    parts.append(f"<p>{sig}</p>")
    tail = f'<p>{inline(meta["sourcing"])}</p>' if meta.get("sourcing") else ""
    tail += related_nav(meta, fam)
    if tail: parts.append(tail)

    return (head + "\n<body>\n<main>\n" + "\n".join(parts)
            + f'\n</main>\n<footer>{SITE["footer_html"]}</footer>\n</body>\n</html>')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("content", nargs="+")
    ap.add_argument("-o", "--outdir", default=str(ROOT))
    ap.add_argument("-n", "--dry-run", action="store_true")
    a = ap.parse_args()
    for c in a.content:
        meta, body = split_front(pathlib.Path(c).read_text())
        page = render(meta, body)
        fam = meta.get("family", "guide")
        dest = (pathlib.Path(a.outdir) / SITE["families"][fam]["crumb"][1]
                / meta["slug"] / "index.html")
        if a.dry_run:
            print(f"[dry-run] {dest}  ({len(page)} bytes)")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(page)
            print(f"wrote {dest}  ({len(page)} bytes)")

if __name__ == "__main__":
    main()
