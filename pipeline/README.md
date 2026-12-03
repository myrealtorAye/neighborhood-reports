# pipeline

Turns content into the pages this site already publishes, reproducibly.

## Why this exists

1,894 pages, 48 commits, and no build tooling in the repo. Every change was a
fresh conversation that re-derived the template from scratch. Two consequences
showed up in the history:

- `fe827e68` — *"Fix a 400 percent mortgage rate that reached every published page."*
  One wrong number reached everything, because there was no single source of
  truth and no gate before publish.
- `99da375d` — *"Add Alex Bradeis linked-entity layer across all 1,334 pages."*
  A one-line entity change cost a 1,334-file commit.

Both are shared-layer problems. The shared layer now lives in one place.

## Layout

    data/agent.jsonld     the RealEstateAgent entity, byte-identical on all 1,894 pages
    data/agent.json       the same, parsed, for editing as data
    data/site.json        base URL, GA4 id, footer, per-family schema profile
    data/figures.json     (not yet) every figure the build may publish, with source + date
    templates/page.css    the Orca Sunset system, one variant across the whole site
    content/              markdown + frontmatter, one file per page
    formats/              reverse-engineered format specs — structure only, never content
    build.py              content -> index.html
    parse.py              index.html -> content (round-trip proof, and the migration path)
    validate.py           pre-publish gate
    test_roundtrip.py     regression test

## Use

    python3 pipeline/build.py pipeline/content/probate/01-x.md     # write the page
    python3 pipeline/build.py pipeline/content/probate/01-x.md -n  # dry run
    python3 pipeline/validate.py                                   # audit everything
    python3 pipeline/test_roundtrip.py                             # must stay PASS

## State

- `guides` (661 pages): round-trips **100% byte-identical**. Safe to rebuild.
- `answers`: off by 57-109 bytes, undiagnosed. Do not rebuild yet.
- `short` (548 pages): canonicalised to their city page by design — Substack
  syndication sources, not indexable pages. They correctly carry only the agent
  entity. Do not add Article schema to them.

## Known, from the audit

- 22 headings truncated at an abbreviation: `Mrs`, `Mr`, `Dr`, `St`, `Mt`, `J`.
  Real business names mangled on live pages.
- 636 meta descriptions hard-cut mid-word.
- ~500 titles over the 50-60 character target.

## The figure gate is not built

`validate.py` deliberately does **not** guess what a number means from nearby
prose. A 1.42% property-tax rate, an 80% LTV and a 6.45% mortgage rate all read
identically; guessing produced thousands of false positives. Figures get checked
against `data/figures.json` — a manifest of every value the build may publish,
with its source and date, as `llms.txt` already promises readers. Until that
manifest exists, figure checking stays off and says so.
