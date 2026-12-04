---
name: discover
description: >-
  Find which videos actually outperformed, from real view counts, before
  studying any of them. Ranks every video against its own channel's median so
  the list is about ideas rather than channel size. Use for "what's working in
  my niche", "find the outliers", "which videos should I study", "build a swipe
  file", or whenever someone is about to analyse videos they picked by feel.
allowed-tools: Bash, Read, Write
---

# discover

**This is step one.** Every other skill in format-lab assumes you already know
which videos are worth taking apart. This is what decides that — from measured
performance, not from a list of formulas somebody published.

## Collect the data on your own machine

No API key, no account, no cost. One command per channel:

```bash
yt-dlp --flat-playlist -J "https://www.youtube.com/@SomeChannel/videos" > ch1.json
```

That returns every video's title, view count and duration without downloading
anything. Run it from a home connection — a datacenter or VPN IP gets the bot
wall, same as everything else.

Eight to fifteen channels in the niche is a working corpus. Then:

```bash
python3 collect.py ch*.json --min 2.0
python3 collect.py ch*.json --max-seconds 180 --csv corpus.csv   # short-form only
```

## Why a multiple and not views

Raw view counts rank channel size, not ideas. A 400k video on a 2M-subscriber
channel is a normal Tuesday. A 400k video on a channel whose median is 30k is
the thing worth taking apart.

In testing, a 279k video correctly ranked **above** an 840k one — 29.6x against
2.3x — because the first one beat its own channel by thirty times and the second
barely cleared its own average. Sorting that list by views would have put the
wrong video on top and sent you off to study a channel's baseline.

## Two rules the tool enforces rather than assumes

**Four videos per channel minimum.** A median off one or two videos is not a
median. Thin channels are skipped and named, not quietly ranked on noise.

**A missing view count is not a zero.** Rows without one are dropped and
counted. Treating `None` as `0` drags the median down and inflates every
multiple on that channel.

## The order matters, and this is the part people skip

1. `discover` — which videos beat their own channel
2. `transcript` — get the text for the top handful
3. `fingerprint` — measure all of them to one CSV
4. look for what the winners share, and what the misses do not
5. `deconstruct` — write that down as a format spec

**The format comes OUT of step 4.** It is not brought to step 1. If you arrive
with a format list and go looking for videos that match it, you have measured
your own assumption and the whole exercise is circular.

Where possible, include a channel's own weak videos in the corpus too. A
creator's hits against their own misses is a far cleaner comparison than hits
across different channels, because it holds audience, niche and production
quality roughly constant.

## What this cannot tell you

A high multiple says a video outperformed its channel. It does not say why.
Thumbnail, timing, an external link, a collaboration, or the algorithm having a
good day are all invisible here and any of them can be larger than format. The
shortlist is where to look, never the answer.
