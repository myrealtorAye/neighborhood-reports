# reverse — reverse-engineer what already works

Free. No API key, no account, no paid service. Python standard library only.
Two standalone scripts; lift either one out on its own.

## Why

A transcript is worth one article. A *format* is worth every article after it.
These scripts measure structure so it can be compared across many pieces, which
is the only way to tell what actually works from what you happen to like.

**One fingerprint tells you nothing.** Thirty fingerprints sorted by views tell
you which structural properties travel with performance. That is the whole
method. Budget for volume from the start.

## The split, and why

    fetch.py        runs on a NORMAL machine (laptop, home connection)
    fingerprint.py  runs anywhere, including a cloud container

YouTube blocks datacenter and VPN addresses with a CAPTCHA. From an ordinary home
connection, reading a public caption track is free and unremarkable. From a cloud
container it is not, and should not be made to work. So the fetch stays on your
side; everything after it is portable.

## 1. Get the transcript — free

    pip install yt-dlp
    python3 reverse/fetch.py https://youtu.be/VIDEO_ID -o out/

Writes `out/VIDEO_ID.transcript.json` with cues plus title, channel, duration and
view count. The view count is the part that matters later.

**If that is blocked**, no tooling needed: open the video, `...` -> Show
transcript, select all, copy, paste into a `.txt`. `fingerprint.py` reads that
format natively. Twenty seconds, and it is the most reliable route there is.

## 2. Measure it

    python3 reverse/fingerprint.py out/VIDEO_ID.transcript.json
    python3 reverse/fingerprint.py pasted.txt --title "..." --views 412000

Accepts the JSON from `fetch.py`, WebVTT, SRT, or a pasted transcript panel.

What comes out:

| | |
|---|---|
| `wpm` | pace |
| `hook_15s_*` | words in the first 15s; does it carry a question, a number, "you" |
| `beats`, `median_beat_s` | how often the subject actually changes |
| `you_to_i_ratio` | audience-facing vs speaker-facing. The strongest single signal in direct-response |
| `questions_per_min` | punctuated, and a second count that catches unpunctuated captions |
| `numbers_per_min` | specificity; counts "thirty trillion" as well as "30" |
| `struggle_to_relief` | how much of the piece names the problem vs resolves it |
| `first_ask_pct` | how far in the first ask lands |
| `longest_no_question_s` | the longest stretch with nothing to re-engage the viewer |
| beat table | per beat: start, length, keywords, struggle and relief hits |

## 3. Do it at volume

    python3 reverse/fingerprint.py out/*.transcript.json -q --csv fingerprints.csv

Open the CSV, sort by views, look down the columns. Properties that cluster at
the top are the format. Properties that do not are your taste.

Thirty videos on one topic is a usable sample. Ten is a hunch.

## 4. Turn the numbers into a format spec

The numbers say *what* the structure is, not *why* it works. That judgement is
the `deconstruct` skill (`.claude/skills/deconstruct/SKILL.md`), which writes a
spec into `pipeline/formats/`.

**Structure only, never content.** No sentences, no phrasings, no facts, no
numbers from the donor. If the spec could be rearranged back into the original,
it is too close. Keeping the donor's words out is exactly what makes the format
reusable instead of borrowed.

## Known limits

- Segmentation is unsupervised lexical novelty. Tested against a fixture with
  known boundaries: it lands within a cue or two, one exactly. Approximately
  right, not exact.
- Auto-captions have no speaker labels, so a two-person interview reads as one
  voice. `you_to_i_ratio` is less meaningful on interviews than on monologue.
- `struggle_to_relief` uses a fixed word list. Fine for English direct-response;
  re-tune the lists for another register.
- Verified against a constructed fixture, not yet against a real transcript.
  The first real one may expose more.
