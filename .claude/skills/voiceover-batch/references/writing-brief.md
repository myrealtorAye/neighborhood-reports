# Script writing brief - voiceover packages

For whoever writes `SCRIPT.md`. Every item below was an actual defect in
folders 17-32, with the count. Fixing them upstream removes a whole rewrite
pass per batch.

Audio is rendered from the voiceover text **exactly as written**. There is no
human reader to smooth over an odd spelling. Write for the ear.

---

## 1. The outro - the one structural rule

Every voiceover ends with **exactly** these two sentences, as the last line
(current since 2026-12-16, folder 33 on):

```
Need a realtor in <place>? Alex Bradeis, your nomad realtor. LETS GET YOU OUT THE HOUSE
```

- `<place>` is the city or region the video is about ("Roseville", "the East
  Bay"). That question is read as part of the body.
- `Alex Bradeis, your nomad realtor. LETS GET YOU OUT THE HOUSE` is one
  approved audio clip joined onto every video. Write it exactly like this.
- The name appears **once**. Do not also put it in the body.
  *(Broke in 4 of 16 in folders 17-32: scripts opened "I am Alex Bradeis, and
  this is the route..." and the name got said twice once the shared clip was
  appended.)*
- Say "Here's the route I'd send your family on" or "Here's where I'd send
  you". Not "I am Alex Bradeis, and...".
- Changing the clip's wording means a new recording and Alex's ear on it
  before it ships. Changing it per script is not possible. Don't.
- Folders 1-32 were built with the earlier sign-off and switched to this one
  on 2026-12-16 (fundraisers held for Alex's call).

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

**Numbers: spell them out. Calendar dates too, as ordinal words.**
*(Broke in 7 of 16 - and 4 of 16 already spelled them out, so the batch was
internally inconsistent.)*

- `December 16` goes to the voice as `December sixteenth`. Changed Dec 16:
  a digit can be read as a plain number, and `render_batch.py` refuses a date
  in digits. The date itself always stays in: it is the whole point of an
  events post (section 4). In `CAPTION.txt` dates stay as digits.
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

## 5. Shelf life - classify before you write

A date passing does not kill a package. **Creators post weeks late and still do
numbers.** What matters is whether the *thing* is still there, not whether the
date is still ahead. Write the line so it survives the queue.

Classify every package into one of four, and write accordingly:

| Class | Shelf life | How to write it |
|---|---|---|
| **Opening / new business** | **Weeks. Gets better with age** - it is open, and most of the audience has not been yet | `just opened`, `opened this past Sunday`, `brand new`. Add a reason to go NOW: early weeks decide whether a new place makes it. Never `the grand opening is today` |
| **Run / season** | Until the run ends | Lead with time left: `still running through Christmas week`, `glowing into late January`, `you have still got time` |
| **One-day event** | Zero after. **The series is not dead** | Write it early. If the date passes, pivot to the next one: `they run these monthly - here is when the next one lands` |
| **Closing / last day** | Zero after, and it never comes back | This is the only genuinely urgent class. Write and ship it first. `Go back and say thanks while you still can` |

**The failure to avoid:** script 17 shipped with *"the grand opening is today"*
and a header reading *"publish before noon Dec 13."* It was handed over Dec 14,
so a line with a long natural shelf life was written with a twelve-hour fuse.
The restaurant was fine. The sentence was not.

Same facts, rewritten, now good for a month:

> A smashburger pop-up that started on a single grill in a Redwood City park
> **just opened** its own restaurant. The doors opened this past Sunday. [...]
> A hometown chef just bet on his own neighborhood, and the first few weeks are
> the ones that tell him whether the neighborhood showed up. **Get there early,
> and go hungry.**

Urgency comes from a real stake, not from a countdown. Do not invent a stake -
no "lines are already out the door" unless a source says so.

**Put a publish WINDOW in the header, not a deadline.** `Publish window: now
through early January. Evergreen.` beats `Publish before: Dec 13, before noon.`
Only a closing earns a hard deadline.

**Never bin a package for being past its date.** Reclassify it first. The only
thing that is truly dead is a closing that already closed - and even that has a
retrospective angle.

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
  invented details anywhere in 16 scripts. Keep that discipline when adding
  urgency - a real stake, never an invented queue.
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

Then: does every script end on "Need a realtor in <place>? Alex Bradeis, your
nomad realtor. LETS GET YOU OUT THE HOUSE", exactly once, with the name nowhere
else in the body?

---

## Appendix - batch 17-32 by shelf life

Applying section 5 to the current queue. Dated from Dec 14, 2026.

**Closing - ship these first, they expire and never return (2)**

| # | Package | Dead after |
|---|---|---|
| 21 | The Coffee Lab, Berkeley campus | Thu Dec 17 |
| 18 | Triple Rock, Berkeley | Sun Dec 20 |

**One-day event - date-locked, but the series is not (4)**

| # | Package | Date |
|---|---|---|
| 20 | Core 4 Trade Night, Stockton | Wed Dec 16 |
| 24 | Holiday Horsepower, Chico | Sat Dec 19 |
| 25 | Hayward Holiday Joy Festival | Sat Dec 19 |
| 26 | Holiday in the Plaza, Citrus Heights | Sat Dec 19 |

**Opening - long tail, gets better with age (3)**

| # | Package | Opened / opens |
|---|---|---|
| 17 | Bay Burgers, Redwood City | Opened Dec 13 - good for weeks |
| 19 | Mumu Hot Pot, Foster City | Reopens Dec 16 - evergreen after |
| 22 | Umeda Food Hall, Pleasant Hill | Opens Dec 18 - evergreen after |

**Run / season - lead with time remaining (7)**

| # | Package | Runs until |
|---|---|---|
| 23 | Theatre of Lights, Old Sacramento | Dec 24 |
| 29 | SF Christmas Wonderland | Christmas week |
| 30 | 7 Free SF Christmas Experiences | Christmas week |
| 32 | Bay Area Christmas Lights | Past Christmas Day |
| 27 | Imaginarium, Cal Expo | Jan 4 |
| 31 | Bay Area Holidays, 10 picks | Into January |
| 28 | Disco Tubing, Palisades Tahoe | February |

**What this says about the queue:** only two of sixteen are on a real clock.
Seven have runways measured in weeks. The batch is far less time-pressured than
a stack of December dates makes it look - but 21 and 18 should go out ahead of
everything else, in that order.
