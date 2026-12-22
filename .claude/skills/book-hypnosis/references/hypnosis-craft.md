# Hypnosis craft: how the script is built

Read this in full before writing a script. Rebuilt 2026-12-22 from three
books Alex supplied. Page numbers are printed pages.

- **HW**: Havens & Walters, *Hypnotherapy Scripts* (Brunner/Mazel, 1989).
  Read whole.
- **Y**: Yapko, *Trancework*, 4th ed. (Routledge, 2012). Technique, delivery
  and safety chapters read.
- **H**: Hammond (ed.), *Handbook of Hypnotic Suggestions and Metaphors*
  (Norton, 1990). Suggestion-writing, confidence, performance, sleep and
  future-rehearsal sections read.

All three were written for clinicians working live with one person. None
gives a design for a one-way recording that ends in sleep. Lines marked
**[ours]** are our design choice, not something a book says. Learn the
methods; never reuse the books' scripts.

## The fact that shapes a sleep track

Once someone is asleep they are very unlikely to benefit from suggestions
(Y, p. 200). Sleep-learning is not a plan. So:

- The work happens while the listener is drowsy but awake. **[ours]** It
  starts by minute 8 and ends by minute 20 of a 30-minute track.
- Everything after that has one job: letting them drift. Put nothing there
  that they need to hear.
- Never tell Alex or a listener that the track "works while you sleep".

And: trying to sleep keeps people awake (H, p. 12). Never order sleep or
test for it. Give attention something gentle to rest on. Racing thoughts at
bedtime are the usual problem, and pleasant, directed attention is the
usual answer (Y, pp. 432-433).

## Shape of a 30-minute sleep track

`check_script.py` requires these H2 headings in this order. Headings and the
header block are not spoken. Minutes are **[ours]**.

| Section | Minutes | Job |
|---|---|---|
| `## Pre-talk` | 1 to 1.5 | What this is, the safety lines, permission |
| `## Induction` | 4 | True things, then small steps into ease |
| `## Deepener` | 2 | One slow sinking or drifting image |
| `## The work` | 8 to 9 | One change, one or two stories, few suggestions |
| `## Future pacing` | 2 | One real moment tomorrow, and how it feels |
| `## Into sleep` | 11 to 13 | Words thin out, silence grows, then stop |

A wake track (only when BRIEF.md asks) ends with `## Emergence` instead.

**Pre-talk.** Name the book once. Say the safety lines (safety.md) here,
because a listener may never hear the end. Give permission to move, to skip
anything that does not fit, and to fall asleep whenever it happens. Say that
there will be long quiet stretches, so silence does not feel like a fault
(Y, pp. 293, 316).

**Induction.** Open with things already true: the bed, the dark, the breath.
Then link one small suggestion to each (Y, pp. 294-295; H, pp. 15-16). Go
from general to specific. Release effort: nothing to try, get right or
remember (HW, pp. 52-53). A body scan is fine but optional; it suits people
in pain badly (Y, p. 308).

**Deepener.** One image, slow and downward or drifting. Offer a way to swap
it, because stairs, lifts and water bother some people (Y, pp. 314-315; HW,
p. 59). Depth is not the goal; absorption is (Y, p. 314).

**The work.** This is where the book lives.
- **One change per track.** One or two good stories and a few direct
  suggestions beat a list of ideas (HW, pp. 28, 36). A book with seven ideas
  is a series, not one track. **[ours]**
- Order: story, then a bridge that says how it relates, then the direct
  suggestion (H, p. 13; HW, pp. 36-38).
- Choose a story whose shape matches the problem and already contains the
  way out. Prefer real, ordinary things: tides, roots, a path worn by
  walking (HW, pp. 35-36).
- Say the core suggestion three or four times across the section, in
  different words (H, p. 13).
- Never order a problem away. Give a reason it can ease and something to do
  instead (HW, p. 38).
- Tie it to a feeling the listener already wants (H, pp. 13-14).
- Finish the section with the core suggestion in its simplest form.

**Future pacing.** Use a cue that is certain to happen: "when you pick up
your phone tomorrow, you..." (Y, pp. 272-273; H, pp. 31-32). Include one
small snag and an easy recovery (H, pp. 547-548), then the good feeling
after. Keep it calm: it is bedtime, not a pep talk. **[ours]**

**Into sleep.** **[ours]**, built from HW's slowing pace (p. 51) and H's sleep
imagery (pp. 253-256).
- Hand over: "nothing more to listen for", and the voice can become
  background.
- One quiet scene with slow natural motion and no plot. No new ideas.
- No numbness, heaviness or stillness that is meant to last: a sleep track
  has no ending that cancels it (Y, p. 229).
- Sentences get shorter, and pauses go from about 10 seconds to 30.
- The last 3 to 4 minutes are a few words between full pauses.
- End on a soft image. No goodbye, count, thanks, website or call to action.
- Never use: "wide awake", "open your eyes", counting up, "drift back up",
  any rise in energy, alarms, storms, chases, or questions to solve.

## Wording

- **Calm certainty on the main suggestions.** Use "is", "will" and "begins
  to". Hedges such as "perhaps", "maybe" and "might" weaken them (H, p. 12).
- **Freedom about when and how.** "In your own time", "soon", "in its own
  way" (H, p. 13). Be confident about the change and relaxed about the route.
- Indirect wording is not stronger than direct. Hammond's review found no
  advantage (H, pp. 23-25), and Yapko says neither is proven better
  (Y, pp. 266-267). Use whichever is clearer.
- **Do not assert what they feel.** You cannot see them. "You may notice
  warmth, or coolness, or nothing at all" survives being wrong; "your hands
  are warm" does not (Y, pp. 268, 295-296).
- **Let them fill in the details.** "A place where you've felt safe" beats
  describing a beach they may dislike (Y, pp. 268-270).
- **Mostly positive wording.** Name what they do, not what they avoid. This
  is clinical wisdom rather than proven (H, p. 14). Lines that release effort
  are good: "you don't need to do anything" (H, p. 29).
- **Every response is fine.** Wandering off, hearing half of it or shifting
  position all count as doing it right (HW, pp. 27, 50).
- **Offer more than pictures.** Some people do not visualize, so include
  sound, touch and a sense of knowing (H, pp. 22-23).
- **Stories are third person or clearly imagined.** Never "a client of mine"
  or any invented experience: in Alex's voice that is a false claim. **[ours]**
- Link with "and", "as" and "while". Write in breath-length phrases.
- Plain words. No jargon, and no "highest self" or "abundance".

## Pauses and length

- Format: `[pause 3s]`, from 1 to 30 seconds.
- Alex 1 reads at about 18.5 characters a second, a normal talking pace. The
  voice cannot slow down or soften on cue, so phrase length and silence do
  that job. HW treats tone as half the effect (pp. 39-41), so a sample must be
  heard before a full render.
- minutes = (spoken characters / 18.5 + pause seconds) / 60.
- In the approved sleep voice he runs at about 14.5 characters a second
  (`check_script.py --tempo 0.784`). For 30 minutes: about 8,000 to 9,500
  spoken characters plus 18 to 20 minutes of pause.
- Typical pauses: 2 to 4 seconds in the induction, 4 to 6 in the deepener,
  5 to 10 after a key suggestion, 10 to 30 in Into sleep.
- Slow down gradually. No sudden jump from talk to long silence.

## For the ear

- Check how each line sounds, not how it reads: "a no" is heard as "a know",
  and "it" needs an obvious owner.
- Never have the listener breathe out while going under water. The leaf
  sinks; the listener stays on dry ground.
- Never assert a memory ("you've done this before"). Use "if you've ever".
- Digits spelled out, no abbreviations, no ellipses (the voice ignores them).
- Respell only names the voice gets wrong, with a source.
- No hard, loud or comic words after the deepener.
