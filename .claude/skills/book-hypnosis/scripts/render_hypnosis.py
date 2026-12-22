#!/usr/bin/env python3
"""Render a checked hypnosis script to MP3 with real timed silences.

    render_hypnosis.py HYPNOSIS-SCRIPT.md OUTDIR --dry-run
    render_hypnosis.py HYPNOSIS-SCRIPT.md OUTDIR --approved [--bed music.mp3]

- Refuses unless check_script.py passes on the same file.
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

USD_PER_CHAR = 4 / 1e6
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
                    "anullsrc=r=24000:cl=mono", "-t", f"{sec}", path], check=True)


def main():
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    src, outdir = a[0], a[1]
    dry, approved = "--dry-run" in a, "--approved" in a
    bed = a[a.index("--bed") + 1] if "--bed" in a else None
    r = subprocess.run([sys.executable, os.path.join(HERE, "check_script.py"), src])
    if r.returncode != 0: sys.exit("check_script.py failed: fix the script first. Nothing rendered.")
    text = open(src, encoding="utf-8").read()
    steps = plan(text)
    chars = sum(len(v) for k, v in steps if k == "say")
    gaps = sum(v for k, v in steps if k == "gap")
    usd = chars * USD_PER_CHAR
    print(f"{sum(1 for k, _ in steps if k == 'say')} spoken blocks, {chars} chars, "
          f"{gaps/60:.1f} min silence, ~{(chars/rb.CPS + gaps)/60:.1f} min total, est ${usd:.3f}")
    if usd > MAX_USD: sys.exit(f"estimate ${usd:.2f} over the ${MAX_USD:.2f} cap: wrong file? Nothing rendered.")
    if dry: return
    if not approved: sys.exit("not rendering without --approved (Alex's yes for this script).")
    os.makedirs(outdir, exist_ok=True)
    before = rb.wallet()
    if before < usd: sys.exit(f"wallet ${before:.2f} below estimate. Nothing rendered.")
    vid = rb.voice_id()
    side = rb._side(outdir)
    files = []
    for n, (k, v) in enumerate(steps):
        p = os.path.join(outdir, f"{n:04d}.{'mp3' if k == 'say' else 'wav'}")
        if k == "say":
            rec = side.get(os.path.basename(p))
            if not (os.path.exists(p) and rec and rec.get("text") == rb.th(v)):
                print(f"  render {n}: {v[:50]}...")
                rb.render(v, p, vid)
        else:
            silence(v, p)
        files.append(p)
    lst = os.path.join(outdir, "concat.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    title = (re.search(r"^# (.+)$", text, re.M) or [None, "hypnosis"])[1].strip()
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    voice = os.path.join(outdir, "voice.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-ar", "24000", "-ac", "1", voice], check=True)
    out = os.path.join(outdir, f"HYPNOSIS-{slug}.mp3")
    if bed:
        filt = "[1]volume=-24dB,aloop=loop=-1:size=2e9[b];[0][b]amix=inputs=2:duration=first:dropout_transition=0[a]"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", voice, "-i", bed, "-filter_complex", filt, "-map", "[a]"]
    else:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", voice]
    subprocess.run(cmd + ["-codec:a", "libmp3lame", "-b:a", "128k", "-metadata", f"title={title}", out], check=True)
    after = rb.wallet()
    print(f"wrote {out}  {rb.dur(out)/60:.1f} min   wallet {before:.2f} -> {after:.2f} (est ${usd:.3f})")


if __name__ == "__main__":
    main()
