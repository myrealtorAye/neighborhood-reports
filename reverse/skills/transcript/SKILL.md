---
name: transcript
description: >-
  Get a usable transcript out of any video - YouTube, Shorts, TikTok, Reels,
  Loom, a podcast, a local file - with a quality grade that says whether the
  text is good enough to analyse. Use for "get the transcript", "pull this
  video", "what did they say", or whenever another skill needs a transcript
  and does not have one.
allowed-tools: Bash, Read, Write
---

# transcript

```bash
python3 fetch.py https://youtu.be/VIDEOID -o out/
python3 fetch.py URL --whisper            # skip captions, transcribe the audio
python3 fetch.py URL --captions-only      # fast, for scanning many videos
python3 fetch.py URL --model medium       # tiny|base|small|medium|large-v3
```

## Run it where the user lives, not in a container

YouTube blocks datacenter and VPN IPs with a CAPTCHA. Both paths below hit that
same wall, and nothing here tries to get around it. From an ordinary home
connection it just works.

If it is blocked anyway, there is a manual path that always works and takes
fifteen seconds: open the video, `...` → **Show transcript**, select the panel,
paste it into a `.txt`. `fingerprint.py` reads that panel format natively. Offer
this instead of retrying.

## Two paths, and why the second one exists

1. **Caption track.** Two seconds, free. Fine for most long-form YouTube.
2. **Whisper**, locally. Slow, always works, much better text.

The reason this is not just path 1: **YouTube auto-captions have no
punctuation.** That is not cosmetic. On matched text - same words, punctuation
the only difference - `fingerprint.py` reports 0.52 questions per minute
punctuated and **0.0** unpunctuated. Question rate and the beat split are two of
the things you are measuring, and raw captions silently destroy both.

So `fetch.py` counts sentence marks per 100 words, grades the result, and falls
back to Whisper on its own when the captions are too raw. Real text lands near
4-8 per 100 words; auto-captions land at 0. The floor is 1.5, which sits in
empty space between them.

Shorts, Reels and TikToks usually publish **no caption track at all** - which is
exactly where short-form format research lives. Path 2 is the only one that
works there, which is the main reason not to lean on a caption-only tool.

## The grade travels with the data

Output carries `analysis_grade` (`good` or `poor`) and `punct_per_100w`. Every
downstream skill reads it. On `poor`, say so when you present numbers and point
at the `(incl. unpunctuated)` figure instead - never quote the punctuated
question rate off a `poor` transcript as though it meant something.

## Install, first run only

```bash
pip install yt-dlp              # path 1
pip install faster-whisper      # path 2 - 3-4x quicker on CPU than openai-whisper
```

Plus `ffmpeg` on PATH (`brew install ffmpeg`, or `apt install ffmpeg`).

Model choice: `small` is the default and is the right trade for English speech.
Go to `medium` when names and figures matter and you can wait. `tiny` is for
checking the pipeline runs, not for data you will act on.

Expect roughly 0.5-2x realtime on a normal laptop CPU - a 40-minute video is a
coffee break, not a second. Apple Silicon is far quicker. This is the cost of
the better text; it is why the tool tries captions first.

## What not to do with this

Transcribe to study **structure** - pacing, where the turn lands, how the ask is
placed. Never to republish someone's words. The format is reusable; the content
is theirs. `deconstruct` enforces that split and is where the output should go.
