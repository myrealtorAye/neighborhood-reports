---
name: fingerprint
description: >-
  Measure the structure of a transcript - hook, beats, question rate, the
  struggle-to-relief turn, where the ask lands - and compare many videos at
  once to see which structure travels. Use for "why did this work", "break
  down the structure", "compare these videos", "what do the winners have in
  common", or after the transcript skill has produced a file.
allowed-tools: Bash, Read, Write
---

# fingerprint

```bash
python3 fingerprint.py out/VIDEOID.transcript.json
python3 fingerprint.py out/*.transcript.json --csv runs.csv    # the volume path
python3 fingerprint.py pasted-panel.txt                        # Show-transcript paste
```

Reads the `transcript` skill's JSON, plus WebVTT, SRT, and a YouTube
Show-transcript panel pasted into a `.txt`.

## What it measures, and what each number is for

| Metric | What it tells you |
|---|---|
| `wpm` | pace. Short-form that travels runs fast; a slow short is usually a long video badly cut. |
| `hook_15s_*` | words, and whether the first 15s carries a question, a number, and "you". |
| `beats`, `median_beat_s` | how often the subject changes. Found from vocabulary shift, not from pauses. |
| `you_to_i_ratio` | who the piece is about. A low ratio is the most common fixable fault. |
| `questions_per_min` / `interrogatives_per_min` | two figures on purpose - see the grade note below. |
| `numbers_per_min` | counts spelled-out numbers too ("nine to eighteen months"), because captions spell them. |
| `struggle_to_relief` | whether it names the problem or sells the fix. |
| `first_ask_pct` | how far in the ask lands, as a percentage of runtime. |
| `longest_no_question_s` | the longest stretch with nothing open. Usually where people leave. |

## Read the grade before you quote anything

Every report carries `analysis_grade`. On `poor` the tool prints a warning and
you must honour it: unpunctuated captions make `questions_per_min (punctuated)`
and the beat split meaningless. Quote `interrogatives_per_min` instead, or
re-fetch with `--whisper`. Do not present a punctuated question rate off a
`poor` transcript - it will read as 0.0 and that is an artefact, not a finding.

## The volume path is the point

One fingerprint tells you almost nothing. `--csv` writes one row per video, and
the discovery happens in the spreadsheet: sort by views, and look for the
column that moves with them. That is the whole method - **compare a creator's
own hits against their own misses**, because comparing across channels mostly
measures channel size.

Collect at least four videos per channel before drawing any conclusion. Fewer
than that and the median you are comparing against is noise.

## Say what this cannot tell you

It measures the words. It does not know why a video worked. Thumbnail, timing,
the channel's existing audience and plain luck are not in this data and are
often larger than structure. When you present a finding, say which of these you
did not control for. A correlation found across eight videos is a hypothesis to
test with your next upload, not a rule.

Hand the result to `deconstruct` to turn a confirmed pattern into a reusable
format spec.
