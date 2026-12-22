#!/usr/bin/env python3
"""Render a checked hypnosis script to MP3 with real timed silences.

    render_hypnosis.py HYPNOSIS-SCRIPT.md OUTDIR --dry-run
    render_hypnosis.py HYPNOSIS-SCRIPT.md OUTDIR --approved
        [--bed brown | --bed music.mp3] [--total 90] [--sample]

- Refuses unless check_script.py passes on the same file, and unless
  passes.json beside the script records both editing stages on its final text.
- --bed brown generates brown noise (no rights needed) under the voice.
- --total N runs the bed on to N minutes after the voice, fading out over the
  last 10 minutes (or the last tenth, if shorter).
- --steady keeps the bed at one level from start to end, no fades, so playlist
  tracks join up. Not with --total.
- --tag slowly|softly|calm puts HeyGen's delivery tag in front of
  every block, so the voice performs it that way. A tag lasts about 233
  characters, so tagged blocks may be no longer than that.
- --tempo changes the speech speed (0.7 to 1.15), pitch unchanged. Below 1
  sounds robotic (Alex, Dec 22); use --tag, then nudge up if too slow. It is applied
  to the finished blocks, so changing it costs nothing; pauses keep their length.
- --sample: a short test clip. Skips the full-track structure check only, and
  caps the text at 1,500 characters. The editing stages still apply.
- Refuses to spend without --approved (Alex says yes per script; see SKILL.md).
- Splits the spoken sections on [pause Ns]; each block is one TTS call through
  voiceover-batch's render() (same voice, model, retry and duration checks);
  blocks are joined with generated silence of the marked length.
- Resumable: a block whose text hash matches its durations.json entry is
  reused, never re-billed.
- No sign-off tail. Audio only. Key is proxy-injected (X-Api-Key: dummy).
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "voiceover-batch", "scripts"))
import render_batch as rb  # noqa: E402
import check_passes as cp  # noqa: E402

USD_PER_CHAR = 4 / 1e6
BROWN_DB = -20
# measured on Alex 1, 2026-12-22: share of his untagged pace
TAGS = {"slowly": 0.70, "softly": 0.88, "calm": 0.92}
HAS_RB = " rubberband " in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
MAX_USD = 1.00            # a 60-minute script is ~$0.20; over this is a bug
SECTIONS = ["Pre-talk", "Induction", "Deepener", "The work", "Future pacing", "Emergence", "Into sleep"]
PAUSE = re.compile(r"\[pause\s+(\d+(?:\.\d+)?)s\]", re.I)


def plan(text):
    parts = re.split(r"^## (.+?)\s*$", text, flags=re.M)
    body = "".join(parts[i + 1] for i in range(1, len(parts) - 1, 2) if parts[i] in SECTIONS)
    out, pos = [], 0
    for m in PAUSE.finditer(body):
        out.append(("say", body[pos:m.start()])); out.append(("gap", float(m.group(1)))); pos = m.end()
    out.append(("say", body[pos:]))
    steps = []
    for kind, v in out:
        if kind == "say":
            v = re.sub(r"\s+", " ", v).strip()
            if v: steps.append(("say", v))
        else:
            steps.append(("gap", v))
    return steps


def silence(sec, path):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=44100:cl=mono", "-t", f"{sec}", "-c:a", "pcm_s16le", path], check=True)


def main():
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    src, outdir = a[0], a[1]
    dry, approved = "--dry-run" in a, "--approved" in a
    bed = a[a.index("--bed") + 1] if "--bed" in a else None
    total = float(a[a.index("--total") + 1]) if "--total" in a else None
    sample = "--sample" in a
    steady = "--steady" in a
    tempo = float(a[a.index("--tempo") + 1]) if "--tempo" in a else 1.0
    tag = a[a.index("--tag") + 1] if "--tag" in a else None
    if tag and tag not in TAGS: sys.exit(f"--tag must be one of {list(TAGS)}")
    if not 0.7 <= tempo <= 1.15: sys.exit("--tempo must be 0.7 to 1.15")
    pace = tempo * TAGS.get(tag, 1.0)
    if total and not bed: sys.exit("--total needs --bed")
    if steady and (total or not bed): sys.exit("--steady needs --bed and no --total")
    if not sample:
        r = subprocess.run([sys.executable, os.path.join(HERE, "check_script.py"), src, "--tempo", str(pace)])
        if r.returncode != 0: sys.exit("check_script.py failed: fix the script first. Nothing rendered.")
    pkg = os.path.dirname(os.path.abspath(src))
    errs = [e for e in cp.check(pkg) if not e.startswith("caption")]   # these tracks have no caption
    pj = os.path.join(pkg, "passes.json")
    if os.path.exists(pj) and json.load(open(pj)).get("vo_file") != os.path.basename(src):
        errs.append("passes.json is for a different script")
    if errs: sys.exit("editing stages not complete, nothing rendered:\n  - " + "\n  - ".join(errs))
    text = open(src, encoding="utf-8").read()
    steps = plan(text)
    if tag:
        long = [v[:40] for k, v in steps if k == "say" and len(v) > 220]
        if long: sys.exit(f"blocks over 220 characters lose the tag partway, add a pause: {long}")
        steps = [(k, f"[{tag}] {v}" if k == "say" else v) for k, v in steps]
    chars = sum(len(v) for k, v in steps if k == "say")
    gaps = sum(v for k, v in steps if k == "gap")
    usd = chars * USD_PER_CHAR
    print(f"{sum(1 for k, _ in steps if k == 'say')} spoken blocks, {chars} chars, "
          f"{gaps/60:.1f} min silence, ~{(chars/rb.CPS/pace + gaps)/60:.1f} min total, est ${usd:.3f}")
    if usd > MAX_USD: sys.exit(f"estimate ${usd:.2f} over the ${MAX_USD:.2f} cap: wrong file? Nothing rendered.")
    if sample and chars > 1500: sys.exit("--sample is capped at 1,500 characters.")
    if dry: return
    if not approved: sys.exit("not rendering without --approved (Alex's yes for this script).")
    os.makedirs(outdir, exist_ok=True)
    before = rb.wallet()
    if before < usd: sys.exit(f"wallet ${before:.2f} below estimate. Nothing rendered.")
    vid = rb.voice_id()
    side = rb._side(outdir)
    files = []
    for n, (k, v) in enumerate(steps):
        p = os.path.join(outdir, f"{n:04d}.wav")
        if k == "say":
            rec = side.get(os.path.basename(p))
            if not (os.path.exists(p) and rec and rec.get("text") == rb.th(v)):
                print(f"  render {n}: {v[:50]}...")
                rb.render(v, p, vid)
            if tempo != 1:
                slow = os.path.join(outdir, f"slow-{n:04d}.wav")
                filt = f"rubberband=tempo={tempo}" if HAS_RB else f"atempo={tempo}"
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-af", filt,
                                "-ar", "44100", "-ac", "1", slow], check=True)
                p = slow
        else:
            silence(v, p)
        files.append(p)
    lst = os.path.join(outdir, "concat.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    title = (re.search(r"^# (.+)$", text, re.M) or [None, "hypnosis"])[1].strip()
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    voice = os.path.join(outdir, "voice.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-ar", "44100", "-ac", "1", voice], check=True)
    out = os.path.join(outdir, f"HYPNOSIS-{slug}.mp3")
    if bed:
        vlen = rb.dur(voice)
        length = max(vlen, (total or 0) * 60)
        fade = min(600, length / 10)
        # brown noise is generated at a level that sits about 20 dB under Alex 1
        src_in = (["-f", "lavfi", "-t", f"{length}", "-i", "anoisesrc=color=brown:r=44100:a=0.5"]
                  if bed == "brown" else ["-stream_loop", "-1", "-t", f"{length}", "-i", bed])
        gain = BROWN_DB if bed == "brown" else -24
        fades = "" if steady else f",afade=t=in:d=8,afade=t=out:st={length - fade}:d={fade}"
        filt = (f"[1]aformat=sample_rates=44100:channel_layouts=mono,volume={gain}dB{fades}[b];"
                f"[0]apad=whole_dur={length}[v];[v][b]amix=inputs=2:duration=longest:normalize=0,"
                f"alimiter=limit=0.95[a]")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", voice] + src_in + [
               "-filter_complex", filt, "-map", "[a]", "-t", f"{length}"]
    else:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", voice]
    subprocess.run(cmd + ["-codec:a", "libmp3lame", "-b:a", "128k", "-metadata", f"title={title}", out], check=True)
    after = rb.wallet()
    print(f"wrote {out}  {rb.dur(out)/60:.1f} min   wallet {before:.2f} -> {after:.2f} (est ${usd:.3f})")


if __name__ == "__main__":
    main()
