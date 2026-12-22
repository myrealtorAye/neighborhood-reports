# Hypnosis craft: how the script is built

Read this in full before writing a script. The structure is the standard one
taught in clinical and self-hypnosis training. Further reading:
- D. Corydon Hammond (ed.), *Handbook of Hypnotic Suggestions and Metaphors*
  (ASCH / W. W. Norton, 1990);
- Milton H. Erickson and Ernest L. Rossi, *Hypnotic Realities* (Irvington,
  1976), for permissive and indirect language;
- Dave Elman, *Hypnotherapy* (Westwood, 1964), for rapid inductions;
- Michael Yapko, *Trancework* (5th ed., Routledge, 2019), the standard modern
  textbook.

## Section markers

`check_script.py` requires these H2 headings, in this order:

```
## Pre-talk
## Induction
## Deepener
## The work
## Future pacing
## Emergence        (wake tracks)
## Into sleep       (sleep tracks, in place of Emergence)
```

Headings and the header block are not spoken. Only the body text is rendered.

## Pause markers

- Format: `[pause 3s]`, on its own line or at the end of a sentence. The
  allowed range is 1 to 30 seconds.
- The voice engine reads at its own speed: Alex 1 runs about 18.5 characters
  a second, roughly conversational. The slow hypnotic pace comes from the
  pauses, not from the voice. So pause generously.
  - About 2 to 4 seconds after most sentences in the induction and deepener.
  - 5 to 10 seconds after a key suggestion in The work.
  - 15 to 30 seconds where the listener is asked to imagine or rehearse.
- **Length math:** minutes = (spoken chars / 18.5 + total pause seconds) / 60.
  For 20 minutes, aim for about 12,000 to 14,000 spoken characters and
  7 to 9 minutes of total pause.

## The sections

**Pre-talk (about 1 min).**
- What this track is for, in one or two plain sentences. Name the book here
  once: "This session draws on the ideas in <title> by <author>."
- The safety line (see safety.md).
- Find a comfortable place to sit or lie down.
- Hypnosis is a focused, relaxed state that they stay in control of, and they
  can open their eyes at any time.

**Induction (3 to 4 min).**
- Progressive relaxation is the default: breath, then body regions top to
  bottom.
- An eye-fixation opening ("find a spot... let your eyelids grow heavy") is
  fine.
- Pace and lead: describe what is already true ("you can feel the weight of
  your body on the chair"), then lead ("and as you notice that, your
  shoulders can soften").

**Deepener (2 to 3 min).**
- A count down from 10 to 1 on a staircase, a path or an elevator. Pick one
  image and keep it.
- Every number gets a short suggestion of going deeper and a pause.

**The work (8 to 10 min).** This is where the book lives.
- Open with **the one change** from IDEAS.md, framed as something the
  listener is already starting to move toward.
- Then 3 to 5 of the core ideas. Each one gets three things:
  1. a direct suggestion in plain words;
  2. an image or metaphor, from the book's own picture where it has one,
     described freshly;
  3. a short rehearsal: the listener imagines a specific real moment
     (tomorrow morning, the next time X happens) and acting on the idea.
     Give 15 to 30 seconds of pause for it.
- Repeat the central suggestion two or three times across the section, in
  slightly different words each time. This repetition is technique, not
  filler. Record it as kept in passes.json.
- Optional anchor: a small physical cue (thumb and finger together) linked to
  the state, which the listener can use later. One anchor per track at most.

**Future pacing (1 to 2 min).**
- Walk through the next day or week with the change already in place.
- Make it concrete and observable: what they see themselves doing, not
  abstract feelings.

**Emergence (1 min), for wake tracks.**
- Count up from 1 to 5. Suggest energy returning, then the eyes opening at 5,
  wide awake, alert, refreshed.
- Close with "wide awake" or an equivalent. A listener must never be left
  drowsy on a wake track.

**Into sleep (1 to 2 min), for sleep tracks.**
- Let the suggestions settle as they drift into natural sleep.
- Include the safety line: they will wake normally, and wake fully alert if
  anything needs their attention.
- Then fade with long pauses. No count-up.

## Language

- **Second person, present tense, positive framing.** Say what to do, not
  what to stop. "You breathe easily", not "you won't feel anxious". The mind
  has to picture "anxious" to negate it. `check_script.py` flags "don't",
  "won't", "never", "stop" and "no longer" inside The work.
- **Permissive, not commanding** (the Ericksonian style). "You might notice...",
  "you can let...", "perhaps you'll find...". It respects the listener and is
  harder to resist.
- **Linking words** carry the listener from one true thing to the next:
  "and as...", "and while...", "the more... the more...".
- **Sensory and concrete.** Name weight, warmth, sound, breath. Avoid abstract
  self-help language ("abundance", "your highest self") unless the book
  itself uses it, and then still prefer the concrete version.
- **Short sentences in the induction**, longer flowing sentences in the
  deepener and the work.
- **Plain American English, no jargon.** The voice is Alex's clone, so it
  should sound like him talking someone down gently, not like a meditation
  app.

## Writing it for the ear

Prepare the text for speech the way voiceover-batch step 7 does:
- digits spelled out;
- no abbreviations;
- respell only names the voice gets wrong, with a source.
- Count words for numbers: "ten... nine..." each on its own line, with a
  pause marker.
- No ellipses for timing. The TTS ignores them; use `[pause Ns]`.
