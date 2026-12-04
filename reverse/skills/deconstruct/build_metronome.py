#!/usr/bin/env python3
"""build_metronome.py - rebuild the numbered-card-metronome format from a CSV.

The format spec is pipeline/formats/numbered-card-metronome.yml. This is the
executable half: one row per card in, one 9:16 MP4 out, on a fixed beat.

    python3 build_metronome.py cards.csv -o out.mp4
    python3 build_metronome.py cards.csv --hook "10 East Bay Neighborhoods" \
        --sub "Still Under $1M" --beat 1.5 --plate hook.jpg

cards.csv needs three columns, header included:

    label,proof,note
    Rockridge,"$1.24M median","38 days on market"
    Temescal,"$985K median","27 days on market"

  label   the thing being counted
  proof   the number the viewer could check - the load-bearing element
  note    one short supporting line, optional

Deterministic: ffmpeg only, no model, no network, same input gives the same
file every time. That matters for a format you intend to run on volume - a
generative tool redraws the template on every render and the beat stops being
a metronome.

The spec's hard rules are enforced here rather than trusted:
  - the hook's number must equal the row count
  - every row must carry a proof marker
  - every card gets exactly the same duration

Needs ffmpeg on PATH. Nothing else.
"""
import argparse, csv, pathlib, re, shutil, subprocess, sys, tempfile

W, H = 1080, 1920                      # 9:16
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def font():
    for f in FONT_CANDIDATES:
        if pathlib.Path(f).exists():
            return f
    sys.exit("no bold font found; pass one with --font")


def esc(s):
    """Escape for ffmpeg drawtext: backslash, colon, apostrophe, percent."""
    return (s.replace("\\", "\\\\").replace(":", r"\:")
             .replace("'", r"\'").replace("%", r"\%"))


def fit(text, size, margin=120, ratio=0.62):
    """Shrink a font size until the line fits the frame.

    drawtext will happily render past the edge, and a clipped hook is the
    format's worst failure - the countable promise is the whole hook. 0.62 is
    the mean advance width of DejaVu Sans Bold as a fraction of em; it
    overestimates slightly, which is the safe direction.
    """
    usable = W - margin
    if not text:
        return size
    return max(28, min(size, int(usable / (ratio * len(text)))))


def draw(text, y, size, color="white", box=None, boxpad=28):
    size = fit(text, size, margin=160 if box else 120)
    d = (f"drawtext=fontfile={FONT}:text='{esc(text)}':fontcolor={color}"
         f":fontsize={size}:x=(w-text_w)/2:y={y}")
    if box:
        d += f":box=1:boxcolor={box}:boxborderw={boxpad}"
    return d


def card_png(n, total, row, out, accent):
    """One card. Identical template every time - that is the whole format."""
    filters = [
        draw(f"{n:02d} / {total:02d}", 300, 54, "white", f"{accent}@1.0", 22),
        draw(row["label"], 640, 96, "white"),
        draw(row["proof"], 860, 128, accent),
    ]
    if row.get("note"):
        filters.append(draw(row["note"], 1040, 58, "0xBBBBBB"))
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", f"color=c=0x0B0B0F:s={W}x{H}:d=1",
         "-vf", ",".join(filters), "-frames:v", "1", str(out)])


def hook_png(title, sub, out, accent, plate=None):
    src = (["-i", str(plate)] if plate else
           ["-f", "lavfi", "-i", f"color=c=0x0B0B0F:s={W}x{H}:d=1"])
    pre = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
           f"crop={W}:{H},boxblur=28:2," if plate else "")
    filters = pre + ",".join([
        draw(title, 780, 118, "white", f"{accent}@1.0", 30),
        draw(sub, 960, 72, "white", "black@0.85", 22),
    ])
    run(["ffmpeg", "-y", "-loglevel", "error", *src,
         "-vf", filters, "-frames:v", "1", str(out)])


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"ffmpeg failed:\n{(p.stderr or '').strip()[-900:]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--out", default="metronome.mp4")
    ap.add_argument("--hook", default=None, help='defaults to "N <thing>"')
    ap.add_argument("--sub", default="")
    ap.add_argument("--beat", type=float, default=1.5, help="seconds per card")
    ap.add_argument("--hook-seconds", type=float, default=2.0)
    ap.add_argument("--accent", default="0xE02020")
    ap.add_argument("--plate", help="image behind the hook; it gets blurred")
    ap.add_argument("--font")
    a = ap.parse_args()

    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not on PATH")
    global FONT
    FONT = a.font or font()

    rows = [r for r in csv.DictReader(open(a.csv, newline="", encoding="utf-8-sig"))
            if (r.get("label") or "").strip()]
    if not rows:
        sys.exit("no rows with a label")

    # hard_rule: every card carries a proof marker
    bad = [i for i, r in enumerate(rows, 1) if not (r.get("proof") or "").strip()]
    if bad:
        sys.exit(f"rows {bad} have no proof value. The format's persuasion is the\n"
                 f"per-card number a viewer could check; a card without one is\n"
                 f"just fast text. Add it or drop the row.")

    total = len(rows)
    hook = a.hook or f"{total} Things"
    # hard_rule: the hook's number must equal the number of cards delivered
    m = re.search(r"\b(\d+)\b", hook)
    if m and int(m.group(1)) != total:
        sys.exit(f"hook says {m.group(1)} but the csv has {total} rows.\n"
                 f"Breaking the count is the one unrecoverable failure of this\n"
                 f"format. Fix the hook or the csv.")

    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        shots = []
        hp = td / "00.png"
        hook_png(hook, a.sub, hp, a.accent,
                 pathlib.Path(a.plate) if a.plate else None)
        shots.append((hp, a.hook_seconds))
        for i, r in enumerate(rows, 1):
            p = td / f"{i:02d}.png"
            card_png(i, total, r, p, a.accent)
            shots.append((p, a.beat))        # hard_rule: identical duration

        lst = td / "concat.txt"
        lst.write_text("".join(
            f"file '{p}'\nduration {d}\n" for p, d in shots)
            + f"file '{shots[-1][0]}'\n")    # concat demuxer needs the last repeated

        # Constant frame rate on purpose. The beat IS the format, and a VFR
        # output lets a player drift the card durations.
        # -t is not belt and braces: the concat demuxer needs the last entry
        # repeated for its duration to apply, and that repeat then plays as an
        # extra beat. Trimming to the computed runtime is what makes the output
        # length exact, which a metronome format depends on.
        runtime = a.hook_seconds + total * a.beat
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
             "-i", str(lst), "-t", f"{runtime:.3f}", "-fps_mode", "cfr",
             "-r", "30", "-pix_fmt", "yuv420p",
             "-c:v", "libx264", "-crf", "20", a.out])

    runtime = a.hook_seconds + total * a.beat
    print(f"{a.out}\n  {total} cards at {a.beat}s + {a.hook_seconds}s hook"
          f" = {runtime:.1f}s, {W}x{H}")
    print("  silent by design — add music in the editor, never narration")


if __name__ == "__main__":
    main()
