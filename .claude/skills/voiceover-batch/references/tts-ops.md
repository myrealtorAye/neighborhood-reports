# HeyGen TTS operations

Measured against the live API, not read off a docs page.

## Endpoint

    POST https://api.heygen.com/v3/models/audio/tts     render  (44.1kHz mono WAV)
    GET  https://api.heygen.com/v3/users/me             wallet
    GET  https://api.heygen.com/v3/models/audio/voices  your clones

Body: `{"voice_id": ..., "model": "heygen-voice-1-turbo", "text": ...}`

- The field is **`text`**. `input_text` returns `invalid_parameter` naming no
  parameter.
- `output_format` is rejected. Transcode yourself.
- The response gives a **URL, not bytes**, and it is short-lived. Download
  immediately; never queue it.
- Header is `X-Api-Key`. Not `Authorization`, not `Bearer`.

Voice: **Alex 1**. Resolve the ID at runtime from `GET /v3/models/audio/voices`
by name and assert `status == "ACTIVE"`. Do not store the ID in this repo - it is
an account identifier, and a looked-up value cannot go stale.

**Pass `model` explicitly on every call.** Never inherit the dashboard default -
a UI setting must not be able to silently change paid output.

**Do not use `POST /v3/voices/speech`.** It exists and returns mp3 plus word
timestamps, but it defaults to the `orca` engine, which the user has rejected on
listening. Turbo only.

`resource2.heygen.ai` must be in the environment allowlist or downloads 403.

## Money

$4 per 1,000,000 characters. 1 usage credit = $1.00.

| Characters | Cost |
|---:|---:|
| 9,500 (a 16-pack) | $0.04 |
| 50,000 | $0.20 |
| 1,000,000 | $4.00 |

Speech rate is **voice-specific - measure it, never inherit it.** Alex 1 on
turbo runs **~18.5 characters/second** (measured 17.7-19.5 across four scripts).
A borrowed 15.3 figure failed a perfectly good 31.21s render against a 31.84s
floor. TTS is effectively free next to video; do not contort the design to save
calls.

**The wallet reports in whole cents.** Below ~1,000 characters the delta is
noise - a 278-character test "cost" $0.02. Judge the rate across runs.

Read `remaining_balance`. **Ignore `remaining_quota`, `tts_free_credit` and
`tts_shared_free_ms`** - they look like budget, they are static, they never
decrement.

Keep auto-reload **off** while developing so a runaway loop stops at the balance
instead of billing a card.

## Errors

| Code | Meaning | Billed |
|---|---|---|
| 200 | success | **YES, already charged** |
| 401 | bad or revoked key | no |
| 402 | over cap / insufficient balance | no |
| 429 | rate limited | no |

**A 200 is already paid for, so never probe a request shape by firing one.**
Validate against a known-good saved body. On a sibling video API one "does this
exist" probe returned 200 with a task ID and cost ~$0.33 for output nobody
wanted.

**402 is free and fatal. Stop the run.** It is a clean stop signal, not
something to retry around.

Rate limit 30 req/min; `sleep(2.6)` between calls. A render is 10-20s for ~1,500
characters, so the sleep is rarely the bottleneck.

## Verify by duration, never file size

A truncated render passed a size check at **411 KB while 37% complete**.

**Verify against the API's own reported `duration`, not a speech-rate estimate.**
The response says what it synthesised; ffprobe says what landed on disk. If they
differ by more than ~0.5s the download is bad.

    assert abs(ffprobe_duration(path) - response["duration"]) <= 0.5

A characters-per-second constant cannot do this job: it is voice-specific, and a
wrong one rejects good audio. Keep it for cost and runtime estimates only.

Store the API duration **and a hash of the exact input text** in a sidecar next
to the audio. The duration proves the download is whole; the hash proves the
file came from the text you are about to render.

Without the hash the resume gate cannot distinguish finished from stale, so a
wording change is silently skipped as "already done" - which is precisely how a
library ends up with files carrying an old spelling. Treat a missing sidecar
entry as "re-render", never as "trust it".

**Retry the download, never the render.** The render is already billed; a failed
download is free to repeat. Observed: one download of a valid 2.7 MB WAV
returned nothing, and the identical render succeeded moments later.

Delete a bad file rather than keeping it, or the resume gate sees it and skips.

Make `ffprobe` failure raise, not return 0.0. A broken probe and a zero-length
file are different problems and conflating them makes every diagnosis
ambiguous - it cost a cycle here.

## Split the volatile text

Render the sign-off **once** and concatenate it onto every body. Never bake it
into a body.

Why, with real numbers: a library of 331 clips had a name baked in and the
bodies deleted after joining. The spelling changed - 50 clips could not be
re-joined, 54,037 characters were re-rendered, and 21 files still carried the
wrong name a day later. With the split it is one render plus N joins: $0.00.

**Keep every source render forever.** They are small and they are the cheapest
insurance available.

Variant tails are free - a plain sign-off plus one with a disclaimer is two
renders and then nothing, applied to any number of files.

## Joining - measure, do not pad

| | |
|---|---|
| HeyGen median pause between sentences | 0.46s (n=497) |
| Trailing silence on a body | 0.26s |
| Leading silence on a tail | 0.20s |
| Gap a bare concatenation produces | **0.46s** |
| Loudness body vs tail | 0.14 dB apart |

The unaided join already lands on the natural sentence pause. **Add nothing.**
Pad only if a measured gap falls below ~0.48s.

    ffmpeg -y -i body.wav -i tail.wav \
      -filter_complex "[0][1]concat=n=2:v=0:a=1[a]" -map "[a]" \
      -codec:a libmp3lame -b:a 128k \
      -metadata "comment=<the full script>" out.mp3

Put the script in the ID3 `comment` tag so the words travel with the audio.

## Runner

**Resumable.** Skip an output that exists and passes the duration check. A
30-item run interrupted three times re-billed $0.00.

**Foreground, chunked.** Take a `limit` argument and call repeatedly. One
detached background run went 10 hours, rendered 2 items, hit a cap, slept in its
retry loop and never woke.

**Wallet guard, with an arming floor.** Compare the delta to `chars/1e6 * 4.0`.
Over 1.6x, stop and escalate; under 0.5x, report only.

**Do not arm it below ~$0.10 of expected spend.** The wallet reports in whole
cents, so one cent of rounding on a $0.0106 estimate is already 1.9x and fires
the alarm on a completely normal run. Observed exactly that. An alarm that
cries wolf on every small batch is worse than no alarm.

## Pronunciation

The only lever is **the spelling of the input**. There is no phoneme or SSML
parameter.

**Punctuation inside a proper noun becomes a pause.** The engine reads
punctuation as prosody, so it does not matter that the characters sit inside a
name - a colon is a clause break and an internal period is a sentence break,
dropped into the middle of a brand.

Confirmed by ear: `Magic: The Gathering` paused at the colon. `Magic The
Gathering`, with the colon simply deleted, reads straight through.

| In the name | Effect | Action |
|---|---|---|
| `:` or `;` | clause break, worst | delete it |
| internal `.` (`BB.Q`) | sentence break | delete it |
| `-` (`E-40`, `Merry-Achi`) | minor break | judge by ear |
| possessive `'s` | none, normal English | leave it |

Deleting the mark is usually the whole fix and needs no ear check, because it
removes a break rather than changing a sound. A hyphen may be doing real work -
`E-40` should read "E forty" - so those go to the ear.

This is the same class of fault as ALL-CAPS and it is just as invisible on the
page. Scan for it before rendering, not after listening.

ALL-CAPS is the biggest hazard. Measured in one file: `PIER 39` rendered as
**"PIR39"**, run into the digits. `Pier Market` and `the pier` were both
correct. **Title case was fine; the caps broke it.**

**Transcription cannot verify pronunciation.** `faster-whisper` wrote "Bratus",
"Bradis", "Bradus" for byte-identical audio. It catches wrong words, dropped
sentences, letters read individually and truncation. It cannot hear vowel
quality or stress. A proper noun passed transcription twice and was wrong both
times.

So for anything where the sound is the deliverable, cut a short clip and send it
to a human. That is the only real test. Build it into the workflow.

If transcribing for captions: keep whisper's **clock times**, throw away its
text, and map the times onto your own script tokens. Never pass
`initial_prompt` - measured 6 words transcribed with one, 55 without.
