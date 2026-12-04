---
name: deconstruct
description: Extract a reusable content FORMAT from a donor that already works — a video transcript, a top-ranking page, an email that got replies. Produces a format spec in pipeline/formats/ recording structure only, never the donor's content. Use when the user wants to find what format works and apply it to their own material, or says "break this down", "what makes this work", "reverse engineer this video/page".
---

# deconstruct

Turn a piece that works into a format you can run forever.

## The one rule

**Record structure. Never record content.**

Capture what each beat *does*. Never capture what the donor *said* — no
sentences, no phrasings, no facts, no examples, no numbers. If the output could
be rearranged back into the donor, it is too close and you have built a
plagiarism machine instead of a format library.

This is also the whole point. A transcript is worth one article. A format is
worth every article after it.

## Input

A donor plus why it is believed to work. "It has 400k views", "it ranks #1 for a
query I want", "it got 12 replies". Without that, you are copying taste, not
performance — say so and ask.

For a video: a transcript. YouTube's own Show transcript panel is the fastest
legitimate route. `yt-dlp --write-auto-subs --skip-download` works from a
residential IP; from a datacenter IP YouTube serves a CAPTCHA, and routing
around that is not on the table.

## Method

1. **Segment it.** Where does the piece change job? Mark each boundary. Count
   them. Beat count is the single most transferable property of a format.

2. **Name each beat as a job, not a topic.** "Concede the hard part" is a job.
   "Talks about fees" is a topic. Topics produce filler because they say what to
   mention, not what to accomplish.

3. **Find the hook's move.** Not its words — its move. Did it say the reader's
   own sentence back? Invert an assumption? Name a number that should not be
   possible? The move transfers; the words do not.

4. **Locate the proof.** Where does the piece spend credibility, and what does it
   spend it on? Formats that work put proof immediately after the hardest claim.

5. **State the mechanism.** Why does this order work *on this reader*? If you
   cannot write the mechanism in three sentences, you have a shape without an
   explanation, and it will not transfer. Stop and say so.

6. **Record the failure mode.** Which reader does this format lose? Every format
   loses someone. A spec without `fails_when` gets applied where it does not fit.

7. **Strip the donor out.** Re-read the spec. Delete every trace of the donor's
   actual subject matter. The spec should read as useful to someone in a
   different industry.

8. **List the elements, then the stack.** Break the donor into production
   elements — text cards, caption burn-in, cuts, reframe, motion graphics,
   voiceover, b-roll, music, grade — and name a tool per element from
   `rebuild-stack.md`. Element first, tool second; a tool chosen before the
   element is a tool looking for a job.

   Prefer deterministic tools for anything the donor **filmed**, and generative
   ones only for what it **created**. Say which elements need no tool at all.
   Mark the block `audited: false` until the tools have actually been read.

## Output

A YAML spec in `pipeline/formats/<name>.yml` with: `name`, `one_line`,
`mechanism`, `beats` (each with `job`, `detail`, `length`), `proof_obligations`,
`hard_rules`, `fails_when`, `cta_placement`, and `rebuild` (elements, tool per
element, `not_needed`, `audited`). See
`pipeline/formats/probate-struggle-short.yml` for the format half and
`rebuild-stack.md` for the element-to-tool table.

Then log the donor in `pipeline/sources/<slug>.md`: URL, date pulled, who made
it, why it is believed to work, and the measured structure. Research notes, never
publishable material.

## Do not

- Do not write the user's content in this skill. Deconstruct produces the format;
  writing happens against the format afterwards.
- Do not keep a donor's statistics or claims as facts to reuse. Verify
  independently or drop them. A donor's unverified number inherited into bylined
  content under a real licence is the user's exposure, not the donor's.
- Do not deconstruct a donor the user has no legitimate access to.
