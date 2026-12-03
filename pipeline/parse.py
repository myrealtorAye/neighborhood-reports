#!/usr/bin/env python3
"""Turn an already-published page back into pipeline content (markdown + frontmatter).

    python3 pipeline/parse.py guides/eb-adult-education/index.html

Two jobs: prove build.py is faithful (parse -> build -> diff), and migrate the
1,894 existing pages into a form where one edit changes one thing.
"""
import re, sys, json, html, pathlib, argparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = json.loads((ROOT / "pipeline/data/site.json").read_text())
BASE = SITE["base_url"]
FAM_BY_PATH = {v["crumb"][1]: k for k, v in SITE["families"].items()}

def un(s):
    return html.unescape(s)

def to_md(frag):
    """HTML fragment -> markdown, inverse of build.body_to_html."""
    s = frag
    s = re.sub(r'<a href="([^"]+)"(?: rel="noopener")?>(.*?)</a>', r"[\2](\1)", s, flags=re.S)
    s = re.sub(r"<strong>(.*?)</strong>", r"**\1**", s, flags=re.S)
    s = re.sub(r"<h([234]) id=\"[^\"]*\">(.*?)</h\1>",
               lambda m: "\n" + "#" * int(m.group(1)) + " " + m.group(2).strip() + "\n", s, flags=re.S)
    s = re.sub(r"<li>(.*?)</li>", r"- \1", s, flags=re.S)
    s = re.sub(r"</?ul>", "", s)
    s = re.sub(r"<hr>", "\n---\n", s)
    s = re.sub(r"<p>(.*?)</p>", lambda m: "\n" + m.group(1).strip() + "\n", s, flags=re.S)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return un(s).strip()

def parse(path):
    p = pathlib.Path(path).resolve()
    t = p.read_text()
    rel = p.parent.relative_to(ROOT)
    fam_path = str(rel.parent) + "/"
    fam = FAM_BY_PATH.get(fam_path, "guide")
    slug = p.parent.name

    title = un(re.search(r"<title>(.*?)</title>", t, re.S).group(1))
    desc = un(re.search(r'<meta name="description" content="(.*?)">', t, re.S).group(1))
    main = re.search(r"<main>\n(.*)\n</main>", t, re.S).group(1)
    h1 = un(re.search(r"<h1 id=\"[^\"]*\">(.*?)</h1>", main, re.S).group(1))

    nav = re.search(r"(<nav aria-label=.*?</nav>)", main, re.S)
    related = []
    if nav:
        for href, label in re.findall(r'<li><a href="([^"]+)">(.*?)</a></li>', nav.group(1), re.S):
            related.append(f"{href.rstrip('/').split('/')[-1]} | {un(label)}")
        main = main.replace(nav.group(1), "")

    head, _, tail = main.partition("<hr>")
    body_html = head.split("</h1>", 1)[1]
    paras = re.findall(r"<p>(.*?)</p>", tail, re.S)
    sig = f'{SITE["author"]} | {SITE["brokerage"]} | CA DRE #{SITE["dre"]}'
    paras = [un(x).strip() for x in paras]
    try:
        i = paras.index(sig)
    except ValueError:
        i = len(paras)
    closing = paras[0] if i > 0 else None
    cta = paras[1] if i > 1 else None
    sourcing = paras[i + 1] if len(paras) > i + 1 else None

    fm = [f"family: {fam}", f"slug: {slug}", f'h1: "{h1}"', f'title: "{title}"',
          f'description: "{desc}"']
    if closing:  fm.append(f'closing: "{closing}"')
    if cta:      fm.append(f'cta: "{cta}"')
    if sourcing: fm.append(f'sourcing: "{sourcing}"')
    if related:
        fm.append("related:")
        fm += [f'  - "{r}"' for r in related]
    return "---\n" + "\n".join(fm) + "\n---\n\n" + to_md(body_html) + "\n"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("page"); ap.add_argument("-o", "--out")
    a = ap.parse_args()
    out = parse(a.page)
    if a.out:
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.out).write_text(out)
        print(f"wrote {a.out} ({len(out)} bytes)")
    else:
        sys.stdout.write(out)
