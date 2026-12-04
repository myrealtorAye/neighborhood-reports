#!/usr/bin/env python3
"""Get a usable transcript out of a video. Free, no API key, no account.

    python3 reverse/fetch.py https://youtu.be/VIDEOID -o out/

Two paths, tried in order, because they fail in different places:

  1. CAPTION TRACK   two seconds, free. Works for most long-form YouTube.
  2. WHISPER         slow, always works, much better data.

Why bother with the second path: YouTube auto-captions arrive with no
punctuation. That is not cosmetic. fingerprint.py reads question rate and
sentence beats, and on unpunctuated text it reported 0 questions per minute for
a transcript full of them. So this tool MEASURES the punctuation it got, grades
it, and falls back to Whisper when the captions are too raw to analyse.

Shorts, Reels and TikToks usually publish no caption track at all, which is
exactly where format research lives. Path 2 is the only one that works there.

    --captions-only   never transcribe; for scanning many videos fast
    --whisper         skip straight to Whisper
    --model small     tiny|base|small|medium|large-v3  (default: small)

RUN THIS WHERE YOU LIVE, not in a cloud container. YouTube blocks datacenter
and VPN IPs with a CAPTCHA. From an ordinary home connection it just works.
Both paths hit that same wall; nothing here tries to get around it.

Needs: pip install yt-dlp          (path 1)
       pip install faster-whisper  (path 2, and ffmpeg on your PATH)
"""
import argparse, json, pathlib, re, shutil, subprocess, sys, tempfile

# A transcript worth analysing carries roughly 4-8 sentence marks per 100 words
# (12-25 words a sentence). YouTube auto-captions carry almost none. Below this
# the structural metrics are measuring the caption writer, not the speaker.
PUNCT_FLOOR = 1.5


def video_id(s):
    for pat in (r"(?:v=|/shorts/|youtu\.be/|/embed/)([A-Za-z0-9_-]{11})",
                r"^([A-Za-z0-9_-]{11})$"):
        m = re.search(pat, s)
        if m:
            return m.group(1)
    return None            # not YouTube; yt-dlp still handles ~1,800 other sites


def punct_per_100w(cues):
    text = " ".join(c["text"] for c in cues)
    words = len(text.split())
    if not words:
        return 0.0
    return round(100.0 * len(re.findall(r"[.!?]", text)) / words, 2)


def parse_vtt(text):
    """WebVTT or SRT -> [{start, dur, text}]. Drops rolling-caption duplicates."""
    cues, seen = [], None
    ts = (r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*"
          r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})")
    for b in re.split(r"\n\n+", text):
        m = re.search(ts, b)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        body = re.sub(r"<[^>]+>", "", b[m.end():])          # karaoke timing tags
        body = " ".join(l.strip() for l in body.splitlines() if l.strip())
        body = re.sub(r"\s+", " ", body).strip()
        if not body or body == seen:
            continue
        if seen and body.startswith(seen):                  # auto-caption context repeat
            body = body[len(seen):].strip()
            if not body:
                continue
        cues.append({"start": round(start, 2), "dur": round(end - start, 2), "text": body})
        seen = cues[-1]["text"]
    return cues


def ytdlp_captions(target, lang, td):
    """-> (cues, meta, caption_filename) ; cues empty when no track is published."""
    cmd = ["yt-dlp", "--skip-download", "--write-auto-subs", "--write-subs",
           "--sub-langs", f"{lang}.*,{lang}", "--sub-format", "vtt/srt/best",
           "--print-json", "-o", f"{td}/%(id)s", target]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        if "Sign in to confirm" in (p.stderr or ""):
            sys.exit("YouTube's bot wall. You are on a datacenter or VPN IP.\n"
                     "Run this from a home connection, or open the video, click\n"
                     "... -> Show transcript, copy the panel into a .txt and feed\n"
                     "that straight to fingerprint.py -- it reads the panel format.")
        err = (p.stderr or "").strip().splitlines()
        sys.exit(f"yt-dlp failed: {err[-1] if err else 'unknown error'}")
    meta = json.loads(p.stdout.splitlines()[0])
    subs = sorted(pathlib.Path(td).glob("*.vtt")) + sorted(pathlib.Path(td).glob("*.srt"))
    if not subs:
        return [], meta, None
    return parse_vtt(subs[0].read_text(errors="replace")), meta, subs[0].name


def ytdlp_audio(target, td):
    """Download audio only. -> (path, meta)"""
    cmd = ["yt-dlp", "-f", "bestaudio/best", "-x", "--audio-format", "mp3",
           "--audio-quality", "5", "--print-json", "-o", f"{td}/a.%(ext)s", target]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        if "Sign in to confirm" in (p.stderr or ""):
            sys.exit("YouTube's bot wall on the audio download. Run from a home connection.")
        err = (p.stderr or "").strip().splitlines()
        sys.exit(f"audio download failed: {err[-1] if err else 'unknown error'}")
    got = [q for q in pathlib.Path(td).iterdir() if q.suffix in (".mp3", ".m4a", ".opus", ".webm")]
    if not got:
        sys.exit("audio download produced no file")
    return got[0], json.loads(p.stdout.splitlines()[0])


def whisper(path, model):
    """Local transcription. faster-whisper if present (3-4x quicker), else openai-whisper."""
    if not shutil.which("ffmpeg"):
        sys.exit("Whisper needs ffmpeg on your PATH.\n"
                 "  macOS: brew install ffmpeg   Debian/Ubuntu: apt install ffmpeg")
    try:
        from faster_whisper import WhisperModel
        print(f"  transcribing with faster-whisper {model} (CPU, int8)...", file=sys.stderr)
        segs, _ = WhisperModel(model, device="cpu", compute_type="int8").transcribe(
            str(path), vad_filter=True)
        return [{"start": round(s.start, 2), "dur": round(s.end - s.start, 2),
                 "text": s.text.strip()} for s in segs if s.text.strip()], f"faster-whisper:{model}"
    except ImportError:
        pass
    try:
        import whisper as ow
    except ImportError:
        sys.exit("No local Whisper installed. Pick one:\n"
                 "  pip install faster-whisper   (recommended, 3-4x quicker on CPU)\n"
                 "  pip install openai-whisper\n"
                 "Or pass --captions-only to use the caption track as-is.")
    print(f"  transcribing with openai-whisper {model}...", file=sys.stderr)
    r = ow.load_model(model).transcribe(str(path))
    return [{"start": round(s["start"], 2), "dur": round(s["end"] - s["start"], 2),
             "text": s["text"].strip()} for s in r["segments"] if s["text"].strip()], \
           f"openai-whisper:{model}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("-o", "--outdir", default=".")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--model", default="small",
                    help="tiny|base|small|medium|large-v3 (default small)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--captions-only", action="store_true",
                   help="never transcribe; fast when scanning many videos")
    g.add_argument("--whisper", action="store_true", help="skip the caption track")
    a = ap.parse_args()

    vid = video_id(a.url)
    target = f"https://www.youtube.com/watch?v={vid}" if vid else a.url
    out = pathlib.Path(a.outdir); out.mkdir(parents=True, exist_ok=True)

    cues, meta, source, punct, why = [], {}, None, 0.0, ""
    with tempfile.TemporaryDirectory() as td:
        if not a.whisper:
            cues, meta, fname = ytdlp_captions(target, a.lang, td)
            punct = punct_per_100w(cues)
            source = f"captions:{fname}" if cues else None
            if not cues:
                why = "no caption track published"
            elif punct < PUNCT_FLOOR:
                why = f"captions carry {punct} sentence marks per 100 words (floor {PUNCT_FLOOR})"

        need = a.whisper or (why and not a.captions_only)
        if need:
            if not a.whisper:
                print(f"  caption path rejected: {why}", file=sys.stderr)
            with tempfile.TemporaryDirectory() as td2:
                apath, m2 = ytdlp_audio(target, td2)
                meta = meta or m2
                cues, source = whisper(apath, a.model)
            punct = punct_per_100w(cues)
            why = ""

    if not cues:
        sys.exit(f"nothing to read: {why or 'no transcript obtained'}\n"
                 "Drop --captions-only to transcribe the audio instead.")

    vid = vid or meta.get("id") or "video"
    grade = "good" if punct >= PUNCT_FLOOR else "poor"
    doc = {
        "id": vid,
        "title": meta.get("title"),
        "channel": meta.get("channel") or meta.get("uploader"),
        "duration_s": meta.get("duration"),
        "view_count": meta.get("view_count"),
        "like_count": meta.get("like_count"),
        "upload_date": meta.get("upload_date"),
        "url": meta.get("webpage_url") or target,
        "source": source,
        # Carried with the data on purpose. fingerprint.py reads this and says so,
        # because question rate and beat length are unreliable on "poor".
        "punct_per_100w": punct,
        "analysis_grade": grade,
        "cues": cues,
    }
    dest = out / f"{vid}.transcript.json"
    dest.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    words = sum(len(c["text"].split()) for c in cues)
    print(f"{dest}\n  {len(cues)} cues, {words} words, {doc['duration_s']}s"
          f"\n  source {source}\n  punctuation {punct}/100w -> analysis grade {grade.upper()}")
    if grade == "poor":
        print("  structural metrics will be unreliable. Re-run with --whisper for clean data.")


if __name__ == "__main__":
    main()
