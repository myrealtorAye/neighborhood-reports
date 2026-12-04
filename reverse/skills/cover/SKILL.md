---
name: cover
description: >-
  Measure a thumbnail or cover image the way a feed shows it, not the way you
  designed it - contrast retained at 120px, text area, edge busyness, where the
  visual mass sits. Use for "check my thumbnail", "why is my CTR bad", "will
  this read in the feed", "compare these covers", or a pasted/attached image.
allowed-tools: Bash, Read
---

# cover

```bash
python3 thumbnail.py cover.jpg
python3 thumbnail.py covers/*.jpg --csv covers.csv
```

Needs `pip install pillow numpy`. Nothing else, and no network.

## The metric that matters most

`feed_contrast_kept` - how much of the image's contrast survives being
downscaled to 120px wide. That is roughly the size a thumbnail actually occupies
in a mobile feed, and it is the size almost nobody checks their design at.

A cover can be beautiful at full size and mud at feed size. In testing, a busy
image scored the **highest** edge density of the set and still failed, keeping
only 0.195 of its contrast; a plain bold one kept 0.966. Busy is not the same as
legible, and this is the number that separates them.

Always report `feed_legible` alongside any other judgement.

## The rest

`brightness`, `contrast`, `saturation`, `vivid_pct`, `dark_pct`, `blown_pct` -
exposure and whether colour is doing any work. `edge_density` - busyness.
`text_like_pct` - fraction of the frame occupied by text strokes, interiors
included. `mass_x` / `mass_y` and `centre_vs_frame_energy` - where attention
sits, and whether the edges are wasted. `palette` - the dominant colours.

## Two honest limits

`face_like_pct` is a **skin-tone heuristic**, not face detection. It will count
a wooden floor or a tan wall. Label it as a heuristic every time you report it;
never tell the user there is or is not a face in their image.

`text_like_pct` is fooled by noise - pure random pixels score 8.94%, higher than
real bold text at 6.54%. On a grainy or heavily textured image, treat the number
as unreliable rather than as a text measurement.

## Pair it with the title, never judge it alone

The title and the cover are one unit. A cover that repeats the title's words
wastes half the click surface. If the user has a title too, check the pairing -
the cover should say what the title does not.

Measure the covers of the same videos you fingerprinted, put both in one
spreadsheet, and sort by views. Structure and packaging are different levers and
you cannot tell which one moved until you have both columns.
