# format-lab

Find the format that already works. Pour your own topic into it.

Four skills, no API keys, no accounts, no paid services. Everything runs on your
own machine and nothing phones home.

```
discover      find which videos actually beat their own channel   <- start here
transcript    get usable text out of any video, with a quality grade
fingerprint   measure the structure that made it work
cover         measure the thumbnail the way a feed shows it
deconstruct   turn a confirmed pattern into a reusable format spec
```

## Install

```bash
/plugin marketplace add /path/to/this/directory
/plugin install format-lab
```

Then, once:

```bash
pip install yt-dlp faster-whisper pillow numpy
# plus ffmpeg:  brew install ffmpeg   |   apt install ffmpeg
```

Every dependency is optional per skill - `fingerprint` is pure standard library
and needs none of them.

## The method

1. `discover` which videos beat **their own channel's median**. Raw view counts
   rank channel size, not ideas.
2. `transcript` the top handful. Check the grade.
3. `fingerprint` them to a CSV. Sort by views. Look for the column that moves.
4. `cover` the same videos into the same sheet. Structure and packaging are
   different levers; you cannot tell which one moved without both columns.
5. `deconstruct` the pattern that survives into a format spec.

The format comes **out of** step 4. It is never brought to step 1 — arriving
with a formula list and finding videos that match it measures your own
assumption, and the exercise is circular.
6. Write your own topic into the spec. Publish. Measure. Repeat.

Four videos per channel minimum before you conclude anything. Below that, the
median you are comparing against is noise.

## Two things this is strict about

**Structure is reusable. Content is not.** `deconstruct` records beats, pacing,
where the turn lands and where the ask sits. It never records the donor's
sentences, and it refuses to run without a written reason the donor works and a
`fails_when` section. The point is to learn the shape, not to rewrite somebody
else's video.

**The data carries its own quality grade.** YouTube auto-captions have no
punctuation, and on matched text - same words, punctuation the only difference -
the question rate reads 0.52/min punctuated and **0.0** unpunctuated. So
`transcript` measures sentence marks per 100 words, grades the result, falls
back to local Whisper when the captions are too raw, and `fingerprint` prints a
warning rather than quietly reporting a number it cannot stand behind.

## What these tools cannot tell you

They measure the words and the pixels. They do not know why a video worked.
Thumbnail, timing, the channel's existing audience and plain luck are not in
this data and are often larger than structure. A pattern found across eight
videos is a hypothesis for your next upload, not a rule. Say so when you present
one.

`face_like_pct` in `cover` is a skin-tone heuristic, not face detection - it
counts wooden floors and tan walls. `text_like_pct` is fooled by heavy grain.
Both are labelled in the tool's own output.

## Related

[`Jakeschincariol/youtube-agent-skill`](https://github.com/Jakeschincariol/youtube-agent-skill)
is the complement to this and worth installing alongside it: 21 named hook
formulas, an edit decision list, a retention-export reader, chapters, and an
outlier ranker. It consumes transcripts but cannot fetch one, never opens the
thumbnail image, and classifies against a fixed formula list rather than
learning a new one - which is the three gaps this fills.

MIT.
