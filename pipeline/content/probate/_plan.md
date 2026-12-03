# Probate cluster — content plan

Format: `pipeline/formats/probate-struggle-short.yml`
Status: plan only. Nothing written. Needs the figure manifest before any page ships.

## Why this cluster

Probate is the highest-intent, lowest-competition work available in these three
counties, and it is almost entirely un-served at the neighborhood level. Every
competitor writes "What is probate in California?" Nobody writes "the house is in
Castro Valley, my brother lives in it, and he won't leave."

The reader is not comparing agents. They are two to eight weeks past a death,
holding a house they did not ask for. They search one worry, in their own words,
at 11pm. Thirteen pieces, each owning one worry, is how you are the one who
shows up.

## Ordering principle

Not subtopics. **Stages of the actual journey.** A reader at stage 2 cannot use
stage 9's answer, and serving them the wrong stage is why generic probate content
converts badly.

## Pillar (~2,200 words)

**The inherited-home decision, county by county.** What actually happens to a
house in Alameda, Contra Costa or San Joaquin County after a death: which court,
which path, what it costs, how long it really takes, and the four exits (sell,
keep, buy out a sibling, rent). Links to all twelve spokes. This is the only page
in the cluster that tries to be comprehensive.

## Twelve spokes

| # | The reader's sentence | Stage | Why it is ours to win |
|---|---|---|---|
| 1 | "The house is in my mom's name and she's gone. What do I do first?" | Shock | Highest-volume entry point; almost always answered in legalese |
| 2 | "Do we even have to go through probate?" | Triage | Trust vs. small-estate vs. full probate; the fork everything else depends on |
| 3 | "My sibling wants to keep it and I want to sell." | Conflict | Pure emotion, zero competition, and it is a listing either way |
| 4 | "The court ordered an appraisal. Is that the price I can sell for?" | Process | Probate referee value vs. market value — genuinely misunderstood |
| 5 | "What does the executor actually have the authority to do?" | Process | Full vs. limited authority changes the whole sale path |
| 6 | "It needs $80k of work and the estate has no cash." | Condition | The as-is reality; most common actual blocker |
| 7 | "There's a reverse mortgage on it." | Condition | Hard deadline after death; people find out late and lose the house |
| 8 | "Someone is living in it and won't leave." | Conflict | Occupancy is the single biggest killer of inherited-home sales |
| 9 | "Will we owe capital gains?" | Money | Step-up in basis; widely misunderstood in the optimistic direction |
| 10 | "Did Prop 19 just cost us the tax basis?" | Money | Large, confused, specifically Californian search intent |
| 11 | "How long is this actually going to take?" | Timeline | County-specific; the question every heir asks and nobody answers locally |
| 12 | "We got a cash offer way under market. Should we take it?" | Decision | Where heirs lose the most money, and the clearest demonstration of value |

## Local specificity each spoke must carry

The moat is the county layer. Every spoke names:

- The actual court: Alameda County Superior Court (Berkeley probate), Contra Costa
  (Martinez), San Joaquin (Stockton). *Verify current departments and filing
  locations before publishing.*
- Realistic local timeline, not the statutory minimum.
- The county's effective property tax rate and transfer tax, from the existing
  site data rather than re-researched per page.
- Where relevant, neighborhood-level value from the existing reports, linked.

## Needs verification before any page ships

Flagged rather than asserted. Each becomes an entry in `pipeline/data/figures.json`
with its source and date, per the `llms.txt` promise.

- Current small-estate affidavit threshold (Probate Code §13100 series) — the
  figure has been raised more than once; do not publish a remembered number.
- Statutory attorney and executor compensation (§10800, §10810) and how it is
  calculated on a house sale.
- Prop 19 parent-child exclusion mechanics and current exclusion amount, effective
  16 Feb 2021.
- Whether and when court confirmation of sale is required vs. Notice of Proposed
  Action under full IAEA authority.
- Reverse mortgage repayment deadline and extension mechanics after a borrower's death.
- Typical filing-to-authority duration in each of the three counties.

## Compliance

Alex is a REALTOR, not an attorney or a CPA. Every spoke touching law or tax says
so plainly, names the code section so the reader can take it to a professional,
and never substitutes for advice. CA DRE #02244910 appears on every page, which
is exactly why the sourcing discipline is not optional.

## Format donor

Pending: the CEO1440 Show / Phillip Vincent interview on the senior housing
wealth transfer. Used for **structure only** — how a long interview sequences a
macro claim into personal stakes. Its claims are not inherited as facts. Logged
in `pipeline/sources/` when pulled.
