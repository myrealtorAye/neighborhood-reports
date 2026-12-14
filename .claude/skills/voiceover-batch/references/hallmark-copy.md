# Hallmark copy rules

From Nutlope/hallmark v2.0.0, commit `04977e15f3dfd6ee4b74c887dac3eb52665d6c92`
(2026-11-11), `skills/hallmark/references/craft.md` § 6 (Copy) only. That file
last changed 2026-10-21. Before each run, clone upstream and run
`git log -1 --format=%H -- skills/hallmark/references/craft.md`; if it is newer
than 45af70a, read the § 6 diff and fold in what applies.

The rest of that skill is web UI design - CSS, OKLCH tokens, focus rings, hero
dimensions. It has nothing to say about prose. Do not load it for this work.
Measured footprint: `references/` is 100,457 words, of which roughly 180 apply
to writing.

## The swap test

If the line would work for any other city, any other event, any other business,
it says nothing. "San Francisco's most beautiful lantern night" - any city could
claim that. "San Francisco has lit these lanterns for 24 years" - only this one
can.

Apply it to hooks first. A hook that fails the swap test is the single most
expensive line in a script.

## Three tests a line

1. Is it true, and is it in `SOURCES.md`?
2. Could only this subject say it?
3. Would a person say it out loud?

A line failing any one of them gets rewritten or cut.

## Refused phrases

No "elevate", "unlock", "transform", "game-changer", "seamless", "curated",
"nestled", "hidden gem", "must-visit", "dive in", "level up".

No unfalsifiable superlatives - "most beautiful", "best in the Bay" - unless
`SOURCES.md` carries a citation for the claim.

## Punctuation

No em dashes, no en dashes, no spaced hyphens as connectors.

Hallmark prefers curly quotation marks. **Humanizer §21 overrides this** -
use straight quotes.
