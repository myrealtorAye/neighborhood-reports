# Rebuild stack — which tool produces which element

A format spec says what the piece does. This says what to build it with.

Deconstruct a video into **elements**, then pick a tool per element. Do not pick
a tool first and bend the format to it.

Star counts below were read from the GitHub search API on **2026-12-04**. They
move fast — several of these tripled in under a month. Re-check before quoting.

**Nothing here has been audited.** Descriptions are the authors' own words, not
verified behaviour. Audit before installing: read every `SKILL.md` for
instructions that run an installer, reach the network, or escalate to the user
when a sandbox blocks something. See `pipeline/TOOL-SAFETY.md`.

---

## Element → tool

| Element in the donor | Tool | ★ | Lang |
|---|---|---|---|
| **Reference video → editable rebuild** | `nexu-io/openmotion` | 18,611 | TS |
| **Cuts, caption burn-in, reframe 16:9→9:16** | `kajisho5/ffmpeg-skill` | 14,064 | Py |
| **Whole-pipeline orchestration** | `openfilm/openfilm` | 10,266 | TS |
| **Look / style grade** | `lemomo-ai/lemo-opuscar` | 25,037 | JS |
| **Word-level caption sync + motion recipes** | `Vincentwei1021/video-talkcraft` | 2,669 | HTML |
| **Polish pass on existing footage** | `Tejashmakwana/motionmaxxing` | 1,979 | JS |
| **Quality gate / critic loop + sound design** | `echris6/motion-video-kit` | 1,493 | Py |
| **Topic → narrated explainer, with TTS** | `Vincentwei1021/anything2explainer` | 3,869 | TS |
| **Generated b-roll, local GPU** | `FlashML-org/FreeVideo` | 5,797 | Py |
| **Diagram / chart / 3D animation** | `academa-labs/manimgx` | 2,997 | Py |
| **Product-launch film** | `alchaincyf/huashu-motion` | 3,445 | JS |

What each author claims it does:

- **openmotion** — "Turn a reference video into editable motion graphics with
  your brand kit. Export MP4s." The only one aimed squarely at rebuild-from-a-
  reference, which is this skill's exact output.
- **ffmpeg-skill** — "41 FFmpeg tools with a machine-readable contract and an
  MCP server." Local, deterministic, no model in the loop. The mechanical layer.
- **openfilm** — "turns any coding agent into a video agent, with editors to
  change anything it makes."
- **lemo-opuscar** — "99 film styles ready to use, and your own. Each style is a
  style prompt plus a demo film made entirely in code."
- **video-talkcraft** — "word-level voiceover sync, 109 motion recipes."
- **motionmaxxing** — "turns AI slop videos into films that look made by a
  motion designer."
- **motion-video-kit** — "independent critic loop, motion principles from 28
  launch films, quality bar, sound design."
- **anything2explainer** — "Topic in, narrated explainer video out… black-canvas
  motion-graphics explainer with TTS."
- **FreeVideo** — "runs MiniMax H3 in as little as 8 GB of VRAM and 16 GB of RAM."
- **manimgx** — "Manim's Python API, on a Rust GPU core."
- **huashu-motion** — "point at the frame to change it." Docs largely Chinese.

---

## Two stacks that cover most rebuilds

**Mechanical** — donor has cuts, captions, text cards, a reframe, and real
footage. Deterministic, no generation, cheapest to run:

```
ffmpeg-skill          cuts, caption burn-in, reframe, text cards
motionmaxxing         polish pass
motion-video-kit      quality gate before export
```

**Generative** — donor has motion graphics or footage that has to be created:

```
openmotion            reference video -> editable motion graphics
lemo-opuscar          style
anything2explainer    narrated segments + TTS
FreeVideo / manimgx   b-roll / diagrams
```

Most rebuilds are mechanical. Reach for the generative stack only for elements
the donor created rather than filmed.

---

## Emit this with every format spec

Add a `rebuild` block to the YAML:

```yaml
rebuild:
  elements:
    - element: numbered text cards, ~1.5s each
      tool: kajisho5/ffmpeg-skill
      note: drawtext filter; deterministic, no model needed
    - element: caption burn-in, word-level sync
      tool: Vincentwei1021/video-talkcraft
    - element: polish pass
      tool: Tejashmakwana/motionmaxxing
  not_needed:
    - generated b-roll — the donor filmed it
  audited: false
```

**`audited: false` until the audit is done.** A format spec that recommends an
unaudited tool has to say so in the spec, not only in conversation.

## Rules

1. **Element first, tool second.** A tool chosen before the element is a tool
   looking for a job.
2. **Prefer deterministic over generative** for anything the donor filmed
   rather than generated. Cheaper, repeatable, no model drift between takes.
3. **Name what is *not* needed.** A stack listing four tools where the donor
   used one is a cost, not a capability.
4. **Re-read the star counts.** They are a date-stamped snapshot, nothing more,
   and star count is not a safety signal in any case.
