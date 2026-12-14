# Script writing brief - voiceover packages

For whoever writes `SCRIPT.md`. Every item below was an actual defect in
folders 17-32, with the count. Fixing them upstream removes a whole rewrite
pass per batch.

Audio is rendered from the voiceover text **exactly as written**. There is no
human reader to smooth over an odd spelling. Write for the ear.

---

## 1. The sign-off - the one structural rule

Every voiceover ends with **exactly** this line, on its own, as the last line:

```
I'm Alex Bradeis. LETS GET YOU OUT THE HOUSE
```

- It appears **once**. Do not also put the name in the body.
  *(Broke in 4 of 16: scripts 29-32 opened "I am Alex Bradeis, and this is the
  route..." and then closed on a bare "LETS GET YOU OUT THE HOUSE" - so the
  name got said twice once the shared sign-off was appended.)*
- Say "Here's the route I'd send your family on" or "Here's where I'd send
  you". Not "I am Alex Bradeis, and...".
- The sign-off is rendered once and joined onto every video. Changing its
  wording costs one render. Changing it per-script costs sixteen. Don't.

---

## 2. Speech hazards - mechanical, no judgment needed

These break the voice engine. Measured, not theoretical.

| Do not write | Write instead | Why |
|---|---|---|
| `PIER 39` | `Pier Thirty Nine` | ALL-CAPS renders as one mashed word - measured as "PIR39" |
| `UC Berkeley` | `the Berkeley campus` | same |
| `VIP parking` | `reserved parking` | same |
| `St. Nick`, `St. Rose` | `Saint Nick`, `Saint Rose` | period reads letter-by-letter |
| `Ritz-Carlton`, `In-N-Out`, `Kanazawa-style` | `Ritz Carlton`, `In and Out`, `Kanazawa style` | a hyphen **inside a proper noun** inserts a pause |
| `Magic: The Gathering` | `Magic The Gathering` | a colon inside a name is a full clause break |
| `'Twas the Night Before Christmas` | `the Night Before Christmas` | leading apostrophe is unpredictable |
| `23 years`, `1993`, `200 people`, `60-foot`, `360 photobooth` | `twenty three years`, `nineteen ninety three`, `two hundred people`, `sixty foot`, `three sixty photobooth` | see below |

**Numbers: spell them out, except a calendar date.**
*(Broke in 7 of 16 - and 4 of 16 already spelled them out, so the batch was
internally inconsistent.)*

- `December 16` stays as digits. Dates read correctly and are the whole point
  of an events post.
- Everything else spells out: years, counts, measurements, percentages.

**Ordinary hyphenated adjectives are fine.** `cold-weather`, `self-service`,
`family-friendly`, `timed-entry` all read correctly. The rule is only about
hyphens inside a **name**.

---

## 3. Voice - how the lines should sound

**Contractions, always.** *(Broke in 16 of 16.)*
`I am` -> `I'm`. `it is` -> `it's`. `that is` -> `that's`. `do not` -> `don't`.
This single find-and-replace fixes the most common defect in the batch.

**Vary the arrival verb.** *(Broke in 9 of 16.)* These all showed up in one
batch: "is back" x3, "takes over" x2, "lands in", "rolls into", "kicks off".
Nine of sixteen videos opened with the same move. Pick a plain verb that fits
the actual event - `opens`, `reopens`, `runs`, `pours its last day`, `fills
the grounds`, `is on`.

**Vary the close.** *(Broke in 4 of 4 list posts - all ended "save this".)*
Rotate: `send this to your crew`, `pin this for the week after Christmas`,
`tell me which one your family is hitting first`, `grab a coffee and walk it`.

**One idea, one word.** 27 said "included" twice in one sentence. 25 said
"first" three times in two. 21 called a window "one of the most loved" with
nothing behind it - cut hollow superlatives unless a source said it.

---

## 4. Hours, addresses, prices - and what that rule does NOT cover

**Out of the voiceover:** clock times, street addresses, cross streets, prices,
ticket tiers, phone numbers. Spoken aloud nobody retains them.

**In the voiceover:** the city or region ("Oakland", "the East Bay",
"Pleasant Hill"), the day of week, the relative timing, **and the date**.

> A date is the load-bearing fact of an events post. "Wednesday, December 16"
> belongs in the voiceover. An earlier version of my own checker flagged this
> as a violation across six scripts - that was my error, not the writer's.
> **Keep writing dates.**

Everything stripped from the voiceover goes into `CAPTION.txt`, where a viewer
can read, pause and screenshot it.

---

## 5. Lifecycle - the one that killed a whole package

**Script 17 was unusable on arrival.** Its header said *"Publish before: Dec 13,
before the noon grand opening"* and its voiceover said *"the grand opening is
today."* It was handed over on Dec 14.

- Put the publish deadline in the header - that part was done right.
- **If an event is inside 48 hours, say so at handoff**, or write the line so it
  survives slipping: "it opened this weekend" instead of "the opening is today".
- Prefer durable framing for anything that might sit in the queue. "Opens
  Friday" ages badly; "now open" does not.

---

## 6. Shot lists

Video is handled by another agent, but the shot list lives in this document.

- **Every script needs a step 1 hook with an on-screen text line.** *(20 was
  the only one missing it - its list started at step 2.)*
- **Never point at a removed image.** Several packages carry a footer:
  `REMOVED <date> (children's faces audit, Alex rule - no recognizable
  children's faces)`. The numbering has gaps where those were pulled.
- **Carry that footer forward verbatim** into every revision. It is the record
  of what was pulled and why. Lose it and someone re-adds the image.
- **Never write a line that needs a child's face to illustrate it.** If the
  strongest line requires a shot of kids reacting, write the weaker line.

---

## 7. Formatting

Write plain markdown. **No backslash escapes.** *(Broke in 16 of 16: `\#` on
headings, `1\.` on numbered lists, backslash-backtick on filenames, `\-` on
bullets.)* These leak through as literal characters into anything that reads
the file as text.

---

## 8. What NOT to change - this batch got these right

- **Facts were clean.** Names, dates, prices, provenance all checked out. No
  invented details anywhere in 16 scripts.
- **The caption/script split was respected** - reference data was already being
  kept out of the spoken text.
- **Editor notes on photo provenance were excellent** - "illustrative, not this
  event", "do not caption the tent as the new restaurant", "no Santa photo
  exists yet; do not fake one". Keep writing those.
- **The children's-faces footers were present and accurate.**
- **Word counts in the header matched the body.**

---

## Pre-flight check - run before handoff

Five searches, two minutes:

1. `I am` -> should be zero
2. `\` (backslash) -> should be zero
3. Any ALL-CAPS word that is not `LETS GET YOU OUT THE HOUSE` -> fix or justify
4. `St.` / `Mt.` / any capitalised word followed by a period mid-sentence -> spell out
5. Open every script's first sentence side by side -> no two should use the same arrival verb

Then: is the sign-off the last line of every script, exactly once, with the
name nowhere else in the body?
