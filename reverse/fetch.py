#!/usr/bin/env python3
"""Pull a video's caption track. Free, no API key, no account.

RUN THIS ON A NORMAL MACHINE, not in a cloud container. YouTube blocks
datacenter IPs with a CAPTCHA; from an ordinary home connection this just works.

    pip install yt-dlp
    python3 reverse/fetch.py https://youtu.be/_tIpUjr2JSs -o out/

Writes <id>.transcript.json in the normalised shape fingerprint.py expects.
If yt-dlp is blocked, open the video, click ... -> Show transcript, copy the
panel, save it to a .txt and run fingerprint.py on that directly — it reads the
panel format natively.
"""
import argparse, json, pathlib, re, subprocess, sys, tempfile

def video_id(s):
    for pat in (r"(?:v=|/shorts/|youtu\.be/|/embed/)([A-Za-z0-9_-]{11})", r"^([A-Za-z0-9_-]{11})$"):
        m = re.search(pat, s)
        if m:
            return m.group(1)
    raise SystemExit(f"could not find a video id in {s!r}")

def parse_vtt(text):
    """WebVTT -> [{start, dur, text}]. Drops the duplicate rolling-caption lines."""
    cues, seen = [], None
    blocks = re.split(r"\n\n+", text)
    ts = (r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*"
          r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})")
    for b in blocks:
        m = re.search(ts, b)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        body = b[m.end():]
        body = re.sub(r"<[^>]+>", "", body)                 # karaoke timing tags
        body = " ".join(l.strip() for l in body.splitlines() if l.strip())
        body = re.sub(r"\s+", " ", body).strip()
        if not body or body == seen:
            continue
        # auto-captions repeat the previous line as context; keep only the new tail
        if seen and body.startswith(seen):
            body = body[len(seen):].strip()
            if not body:
                continue
        cues.append({"start": round(start, 2), "dur": round(end - start, 2), "text": body})
        seen = cues[-1]["text"]
    return cues

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("-o", "--outdir", default=".")
    ap.add_argument("--lang", default="en")
    a = ap.parse_args()

    vid = video_id(a.url)
    out = pathlib.Path(a.outdir); out.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        cmd = ["yt-dlp", "--skip-download", "--write-auto-subs", "--write-subs",
               "--sub-langs", f"{a.lang}.*,{a.lang}", "--sub-format", "vtt/srt/best",
               "--print-json", "-o", f"{td}/%(id)s",
               f"https://www.youtube.com/watch?v={vid}"]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0:
            err = (p.stderr or "").strip().splitlines()
            tail = err[-1] if err else "unknown error"
            if "Sign in to confirm" in (p.stderr or ""):
                sys.exit("yt-dlp hit YouTube's bot wall. You are on a datacenter or VPN IP.\n"
                         "Run this from a normal home connection, or copy the Show transcript\n"
                         "panel into a .txt and feed that to fingerprint.py instead.")
            sys.exit(f"yt-dlp failed: {tail}")

        meta = json.loads(p.stdout.splitlines()[0])
        subs = sorted(pathlib.Path(td).glob("*.vtt")) + sorted(pathlib.Path(td).glob("*.srt"))
        if not subs:
            sys.exit("no caption track published for this video; nothing to read")
        cues = parse_vtt(subs[0].read_text(errors="replace"))

    doc = {
        "id": vid,
        "title": meta.get("title"),
        "channel": meta.get("channel") or meta.get("uploader"),
        "duration_s": meta.get("duration"),
        "view_count": meta.get("view_count"),
        "like_count": meta.get("like_count"),
        "upload_date": meta.get("upload_date"),
        "url": f"https://www.youtube.com/watch?v={vid}",
        "caption_source": subs[0].name,
        "cues": cues,
    }
    dest = out / f"{vid}.transcript.json"
    dest.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    words = sum(len(c["text"].split()) for c in cues)
    print(f"{dest}  {len(cues)} cues, {words} words, {doc['duration_s']}s")

if __name__ == "__main__":
    main()
