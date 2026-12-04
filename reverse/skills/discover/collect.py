#!/usr/bin/env python3
"""collect.py - find which videos actually outperformed, from real view counts.

This is the step that comes FIRST. Everything else in format-lab assumes you
already know which videos are worth studying; this is what decides that, from
measured performance rather than from anybody's opinion about what works.

    # on your own machine, once per channel (no API key, no account):
    yt-dlp --flat-playlist -J "https://www.youtube.com/@SomeChannel/videos" > ch1.json

    # then, here:
    python3 collect.py ch1.json ch2.json ch3.json
    python3 collect.py *.json --min 2.5 --csv corpus.csv

Reads yt-dlp --flat-playlist -J dumps (one per channel), or a hand-written list
of {channel, title, views, url, duration}.

WHY A MULTIPLE AND NOT VIEWS. Raw view counts rank channel size, not ideas. A
400k video on a 2M-subscriber channel is a normal Tuesday; a 400k video on a
channel whose median is 30k is the thing worth taking apart. So every video is
scored against ITS OWN channel's median.

WHY FOUR VIDEOS MINIMUM. A median off one or two videos is not a median. The
tool skips thin channels and says which, rather than quietly ranking noise.

The output is a shortlist. Feed its urls to the transcript skill, fingerprint
those, and only then look for what the winners share. The format comes out of
that comparison - it is not brought to it.
"""
import argparse, csv, json, pathlib, statistics, sys


def from_ytdlp(doc):
    """yt-dlp --flat-playlist -J -> [{channel, title, views, url, duration}]"""
    ch = (doc.get("channel") or doc.get("uploader")
          or doc.get("playlist_channel") or doc.get("title") or "?")
    rows = []
    for e in doc.get("entries") or []:
        if not isinstance(e, dict):
            continue
        if e.get("entries"):                       # a tab page wrapping playlists
            rows += from_ytdlp(e)
            continue
        vid = e.get("id")
        if not vid:
            continue
        rows.append({
            "channel": e.get("channel") or e.get("uploader") or ch,
            "title": e.get("title") or "",
            "views": e.get("view_count"),
            "url": e.get("url") or f"https://www.youtube.com/watch?v={vid}",
            "duration": e.get("duration"),
        })
    return rows


def load(path):
    d = json.loads(pathlib.Path(path).read_text(errors="replace"))
    if isinstance(d, dict) and ("entries" in d or "_type" in d):
        return from_ytdlp(d)
    if isinstance(d, dict):
        d = d.get("videos") or d.get("items") or []
    if not isinstance(d, list):
        raise SystemExit(f"{path}: unrecognised shape; expected yt-dlp -J or a list")
    return [x for x in d if isinstance(x, dict)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--min", type=float, default=1.5,
                    help="keep videos at this multiple of their channel median (default 1.5)")
    ap.add_argument("--max-seconds", type=int, default=None,
                    help="e.g. 180 to look only at short-form")
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--csv")
    a = ap.parse_args()

    rows = []
    for f in a.files:
        rows += load(f)
    if not rows:
        sys.exit("no videos loaded")

    # A missing view count is not a zero. Dropping them is the only honest
    # option: a None counted as 0 drags the median down and inflates every
    # multiple on that channel.
    missing = sum(1 for r in rows if r.get("views") in (None, ""))
    rows = [r for r in rows if r.get("views") not in (None, "")]
    if a.max_seconds:
        rows = [r for r in rows if (r.get("duration") or 0) <= a.max_seconds]
    if not rows:
        sys.exit("every row was dropped - no view counts, or the duration filter removed all")

    by = {}
    for r in rows:
        by.setdefault(r.get("channel") or "?", []).append(r)

    out, thin = [], []
    for ch, vids in by.items():
        if len(vids) < 4:
            thin.append((ch, len(vids)))
            continue
        med = statistics.median(float(v["views"]) for v in vids)
        if not med:
            thin.append((ch, len(vids)))
            continue
        for v in vids:
            out.append({
                "multiple": round(float(v["views"]) / med, 2),
                "views": int(float(v["views"])),
                "median": int(med),
                "channel": ch,
                "title": v.get("title", ""),
                "duration": v.get("duration"),
                "url": v.get("url", ""),
            })

    kept = sorted((r for r in out if r["multiple"] >= a.min),
                  key=lambda r: -r["multiple"])

    print(f"\n  {len(rows)} videos, {len(by)} channels, {len(kept)} at {a.min}x or better")
    if missing:
        print(f"  {missing} row(s) dropped for having no view count")
    print()
    for r in kept[:a.top]:
        d = f"{r['duration']}s" if r["duration"] else "?"
        print(f"    {r['multiple']:6.2f}x  {r['views']:>10,} vs {r['median']:>9,}  {d:>6}  "
              f"{r['channel'][:20]:<20} {r['title'][:46]}")
    if not kept:
        print("    nothing cleared the threshold. Collect more per channel, or lower --min.")
    if thin:
        print(f"\n  skipped {len(thin)} channel(s) under 4 videos - a median off one or two")
        print("  videos is not a median: " + ", ".join(f"{c} ({n})" for c, n in thin[:8]))

    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(kept[0].keys()) if kept else
                               ["multiple", "views", "median", "channel", "title",
                                "duration", "url"])
            w.writeheader()
            w.writerows(kept)
        print(f"\n  wrote {a.csv} ({len(kept)} rows)")

    print("\n  Next: transcript the top handful, fingerprint them, and look for what")
    print("  they share. The format comes OUT of that comparison.\n")


if __name__ == "__main__":
    main()
