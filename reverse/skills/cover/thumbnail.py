#!/usr/bin/env python3
"""Measure a thumbnail / cover image. Free. Pillow + numpy only, no API, no model.

    python3 reverse/thumbnail.py thumbs/*.jpg --csv thumbs.csv

The thumbnail decides whether anyone ever reaches the video, so it is the first
thing worth measuring and the easiest to measure wrongly. Everything here is a
number you can compare across fifty images; none of it is an opinion.

The metric most people miss is `feed_*`. A thumbnail is judged at roughly 120px
wide on a phone, not at 1280. Detail and contrast that vanish at that size were
never doing any work. Compare `contrast` with `feed_contrast_kept`.

Face detection is a skin-tone-and-shape HEURISTIC, not a model. It is reported as
`face_like_pct`, and the name is a warning: treat it as "how much of the frame
looks like skin", which on a real headshot thumbnail tracks face area well and on
a desert landscape does not.
"""
import argparse, csv, json, math, pathlib, sys

try:
    import numpy as np
    from PIL import Image, ImageFilter
except ImportError:
    sys.exit("needs Pillow and numpy:  pip install pillow numpy")

FEED_W = 120          # about how wide a thumbnail renders in a phone feed


def _rgb(path):
    im = Image.open(path)
    im = im.convert("RGB")
    return im


def _lum(a):
    """Rec. 709 luminance, 0..255."""
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def _sat(a):
    mx = a.max(axis=2).astype(np.float32)
    mn = a.min(axis=2).astype(np.float32)
    return np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0.0)


def _edges(l):
    """Gradient magnitude, normalised 0..1. Proxy for visual busyness."""
    gy, gx = np.gradient(l.astype(np.float32))
    return np.hypot(gx, gy) / 255.0


def _text_like(l):
    """Fraction of the frame occupied by text-like strokes, interiors included.

    Counting edge pixels badly undercounts: a bold headline is mostly stroke
    INTERIOR, which has no local gradient. So compare each pixel with its
    neighbourhood mean instead — a stroke and its fill both sit far from local
    average, while a photo's gradients do not.

    Big flat graphics score low. Fine repetitive texture (a fence, heavy noise)
    scores high, so read this next to edge_density and feed_contrast_kept rather
    than alone.
    """
    im = Image.fromarray(l.astype(np.uint8))
    blur = np.asarray(im.filter(ImageFilter.BoxBlur(9)), dtype=np.float32)
    dev = np.abs(l.astype(np.float32) - blur)
    return float((dev > 40).mean())


def _skin(a):
    """Crude skin-tone mask. A heuristic, deliberately named as one."""
    r, g, b = (a[..., i].astype(np.int16) for i in range(3))
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    return ((r > 95) & (g > 40) & (b > 20) & (mx - mn > 15)
            & (abs(r - g) > 15) & (r > g) & (r > b))


def _palette(im, k=5):
    small = im.resize((80, 45))
    q = small.quantize(colors=k, method=Image.Quantize.FASTOCTREE)
    pal = q.getpalette()[: k * 3]
    hist = q.histogram()[:k]
    total = sum(hist) or 1
    out = []
    for idx, n in sorted(enumerate(hist), key=lambda x: -x[1])[:k]:
        if n == 0:
            continue
        r, g, b = pal[idx * 3: idx * 3 + 3]
        out.append({"hex": f"#{r:02x}{g:02x}{b:02x}", "pct": round(100 * n / total, 1)})
    return out


def measure(path):
    im = _rgb(path)
    W, H = im.size
    a = np.asarray(im, dtype=np.uint8)
    l = _lum(a)
    s = _sat(a)
    e = _edges(l)

    # what survives at feed size
    feed = im.resize((FEED_W, max(1, round(FEED_W * H / W))), Image.LANCZOS)
    fl = _lum(np.asarray(feed, dtype=np.uint8))
    kept = (fl.std() / l.std()) if l.std() > 0 else 0.0

    skin = _skin(a)

    # where the visual mass sits: brightness-weighted centroid, 0..1 each axis
    wsum = l.sum() or 1
    ys, xs = np.mgrid[0:l.shape[0], 0:l.shape[1]]
    cx, cy = (l * xs).sum() / wsum / l.shape[1], (l * ys).sum() / wsum / l.shape[0]

    # thirds: how much energy is away from dead centre
    h3, w3 = l.shape[0] // 3, l.shape[1] // 3
    centre = e[h3:2 * h3, w3:2 * w3].mean() if h3 and w3 else 0
    overall = e.mean() or 1e-9

    return {
        "file": pathlib.Path(path).name,
        "w": W, "h": H, "aspect": round(W / H, 3),
        "brightness": round(float(l.mean()), 1),
        "contrast": round(float(l.std()), 1),
        "saturation": round(float(s.mean()), 3),
        "vivid_pct": round(100 * float((s > 0.5).mean()), 1),
        "edge_density": round(float(e.mean()), 4),
        "text_like_pct": round(100 * _text_like(l), 2),
        "face_like_pct": round(100 * float(skin.mean()), 2),
        "dark_pct": round(100 * float((l < 60).mean()), 1),
        "blown_pct": round(100 * float((l > 235).mean()), 1),
        # NB: a flat image "keeps" its contrast perfectly because it has none to
        # lose, so this number only means something alongside `contrast`.
        # feed_legible combines the two.
        "feed_contrast_kept": round(float(kept), 3),
        "feed_legible": bool(kept > 0.80 and l.std() > 38),
        "mass_x": round(float(cx), 3), "mass_y": round(float(cy), 3),
        "centre_vs_frame_energy": round(float(centre / overall), 3),
        "palette": _palette(im),
    }


FLAT = ["file", "w", "h", "aspect", "brightness", "contrast", "saturation",
        "vivid_pct", "edge_density", "text_like_pct", "face_like_pct",
        "dark_pct", "blown_pct", "feed_contrast_kept", "feed_legible",
        "mass_x", "mass_y", "centre_vs_frame_energy"]


def report(m):
    print(f"\n{m['file']}  {m['w']}x{m['h']}")
    print(f"  brightness {m['brightness']:>5}   contrast {m['contrast']:>5}"
          f"   saturation {m['saturation']}")
    print(f"  vivid {m['vivid_pct']}%   dark {m['dark_pct']}%   blown {m['blown_pct']}%")
    print(f"  edges {m['edge_density']}   text-like {m['text_like_pct']}%"
          f"   face-like {m['face_like_pct']}%  (heuristic)")
    print(f"  at {FEED_W}px feed size: keeps {m['feed_contrast_kept']} of its contrast"
          f"  -> legible={m['feed_legible']}")
    print(f"  visual mass at x={m['mass_x']} y={m['mass_y']}"
          f"   centre/frame energy {m['centre_vs_frame_energy']}")
    print(f"  palette: " + "  ".join(f"{p['hex']} {p['pct']}%" for p in m["palette"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="+")
    ap.add_argument("--csv"); ap.add_argument("--json")
    ap.add_argument("-q", "--quiet", action="store_true")
    a = ap.parse_args()

    out = []
    for p in a.images:
        try:
            m = measure(p)
        except Exception as ex:
            print(f"{p}: SKIPPED ({type(ex).__name__}: {ex})", file=sys.stderr)
            continue
        out.append(m)
        if not a.quiet:
            report(m)

    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FLAT, extrasaction="ignore")
            w.writeheader()
            for m in out:
                w.writerow(m)
        print(f"\nwrote {a.csv} ({len(out)} rows) — join on views, then look for what clusters")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
        print(f"wrote {a.json}")


if __name__ == "__main__":
    main()
