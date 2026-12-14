#!/usr/bin/env python3
"""Render voiceover bodies + one shared sign-off tail, then join.

Usage:  render_batch.py vo.json outdir [--limit N] [--dry-run]

vo.json = {"01": "<body text, WITHOUT the sign-off>", ...}

Design (see references/tts-ops.md):
  - the sign-off is rendered ONCE and concatenated onto every body
  - resumable: an output that exists and passes the duration check is skipped
  - foreground and chunked: use --limit and call repeatedly
  - 402 is fatal; 429 backs off
  - verification is by DURATION, never file size
  - source renders are never deleted
"""
import hashlib, json, os, subprocess, sys, time, urllib.request, urllib.error

API   = "https://api.heygen.com/v3/models/audio/tts"
WALL  = "https://api.heygen.com/v3/users/me"
VOICE_NAME = os.environ.get("HEYGEN_VOICE_NAME", "Alex 1")
MODEL = "heygen-voice-1-turbo"                   # explicit, never inherited
# The sign-off exists in TWO forms and they are NOT interchangeable.
#   SIGN_TTS  - what is SENT to the engine. Carries a phonetic RESPELLING of the
#               name because the real spelling "Bradeis" is read "brah-DAY-us":
#               -eis is a two-vowel sequence and English TTS splits it into
#               "day-us". "Braydiss" was chosen by ear on 2026-12-12 from eight
#               candidates that differed in syllable count, stress and vowel,
#               each rendered in THIS EXACT sentence. See references/spoken-map.json.
#   SIGN_TEXT - the real spelling, for humans: ID3 metadata, script documents,
#               captions. NEVER send this to the engine.
# Never put a respelling in a document or a real spelling in an API call.
SIGN_TTS  = "I'm Alex Braydiss. LETS GET YOU OUT THE HOUSE"
SIGN_TEXT = "I'm Alex Bradeis. LETS GET YOU OUT THE HOUSE"
SIGN      = SIGN_TTS      # what gets rendered and hashed
CPS   = 18.5      # MEASURED for Alex 1 on turbo. Estimation only - never verification.
SIDE  = "durations.json"   # file -> API-reported duration, the truth for verification
KEY   = os.environ.get("HEYGEN_API_KEY", "dummy")   # proxy injects in CCR


def voice_id():
    """Look the clone up by name on every run. No ID is stored in this repo, and
    a looked-up ID cannot go stale the way a pasted one can."""
    r = urllib.request.Request("https://api.heygen.com/v3/models/audio/voices",
                               headers={"X-Api-Key": KEY})
    vs = json.load(urllib.request.urlopen(r, timeout=60))["data"]
    vs = vs.get("voices", vs) if isinstance(vs, dict) else vs
    for v in vs:
        if v.get("name") == VOICE_NAME:
            if v.get("status") != "ACTIVE":
                sys.exit(f"voice {VOICE_NAME!r} is {v.get('status')}, not ACTIVE")
            return v["voice_id"]
    sys.exit(f"no cloned voice named {VOICE_NAME!r}. Available: "
             f"{[v.get('name') for v in vs]}")


def wallet():
    r = urllib.request.Request(WALL, headers={"X-Api-Key": KEY})
    return json.load(urllib.request.urlopen(r, timeout=60))["data"]["wallet"]["remaining_balance"]


def dur(path):
    """ffprobe duration. Raises on failure - a broken probe is NOT a zero-length
    file, and conflating the two makes every diagnosis ambiguous."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError(f"ffprobe failed on {path}: {r.stderr.strip()[:200]}")
    return float(r.stdout)


def th(text):
    """Hash of the exact text that produced a file. Without this the resume gate
    cannot tell a finished render from a stale one, and a wording change gets
    silently skipped as 'already done'."""
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _side(outdir):
    p = os.path.join(outdir, SIDE)
    return json.load(open(p)) if os.path.exists(p) else {}


def ok(path, text, outdir):
    """Resume gate: the file is on disk and its length matches the duration the
    API said it synthesised. No speech-rate constant involved."""
    if not os.path.exists(path):
        return False
    rec = _side(outdir).get(os.path.basename(path))
    try:
        got = dur(path)
    except RuntimeError:
        return False
    if rec is None:
        return False            # no record of what made it - re-render, do not trust
    if isinstance(rec, (int, float)):
        return False            # pre-hash sidecar entry - re-render once to record
    if rec.get("text") != th(text):
        return False            # the text changed; this file is STALE
    return abs(got - rec["duration"]) <= 0.5


def render(text, out, vid):
    body = json.dumps({"voice_id": vid, "model": MODEL, "text": text}).encode()
    req = urllib.request.Request(API, data=body, method="POST",
            headers={"X-Api-Key": KEY, "Content-Type": "application/json"})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=240))["data"]
    except urllib.error.HTTPError as e:
        if e.code == 402:
            sys.exit("402 insufficient balance / over cap - FATAL, not retried. "
                     "Nothing was billed. Stop and escalate.")
        if e.code == 429:
            print("   429, backing off 30s"); time.sleep(30); return render(text, out, vid)
        raise
    # The URL is short-lived, so download now. Downloads do fail transiently -
    # retry the DOWNLOAD, never the render, because the render is already paid for.
    api = d["duration"]
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(d["audio_url"], timeout=300) as f:
                open(out, "wb").write(f.read())
            got = dur(out)
            if abs(got - api) <= 0.5:
                side = _side(os.path.dirname(out) or ".")
                side[os.path.basename(out)] = {"duration": api, "text": th(text)}
                json.dump(side, open(os.path.join(os.path.dirname(out) or ".", SIDE), "w"), indent=1)
                return api
            print(f"   attempt {attempt}: got {got:.2f}s, API said {api:.2f}s - retrying download")
        except Exception as e:
            print(f"   attempt {attempt}: {type(e).__name__}: {e} - retrying download")
        time.sleep(3)
    if os.path.exists(out):
        os.remove(out)      # never leave a bad file for the resume gate
    sys.exit(f"FAILED {out}: could not download a copy matching the API duration "
             f"({api:.2f}s) in 3 attempts. The render was billed; the URL may have "
             f"expired. Re-run to render again.")


def join(body, tail, out, script_text):
    """Bare concat - the natural gap is already 0.46s. Add no padding."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", body, "-i", tail,
        "-filter_complex", "[0][1]concat=n=2:v=0:a=1[a]", "-map", "[a]",
        "-codec:a", "libmp3lame", "-b:a", "128k",
        "-metadata", f"comment={script_text}", out], check=True)


def main():
    src = sys.argv[1]; outdir = sys.argv[2]
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 16
    dry = "--dry-run" in sys.argv
    os.makedirs(outdir, exist_ok=True)
    d = json.load(open(src))

    for k, t in d.items():
        if SIGN_TTS in t or SIGN_TEXT in t or "LETS GET YOU OUT THE HOUSE" in t:
            sys.exit(f"script {k} still contains the sign-off inline. Strip it - "
                     f"it is the shared tail, rendered once (tts-ops.md).")

    tail = os.path.join(outdir, "_signoff.wav")
    have_tail = ok(tail, SIGN, outdir)
    todo = [(k, t) for k, t in sorted(d.items())
            if not ok(os.path.join(outdir, f"body-{k}.wav"), t, outdir)][:limit]
    chars = sum(len(t) for _, t in todo) + (0 if have_tail else len(SIGN))

    print(f"queue {len(todo)}/{len(d)}  {chars} chars  est ${chars/1e6*4:.4f}")
    print(f"sign-off tail: {'cached' if have_tail else 'will render once'}")
    if dry:
        for k, _ in todo: print(f"   would render {k}")
        return

    vid = voice_id(); print(f"voice {VOICE_NAME!r} resolved, ACTIVE")
    before = wallet(); print(f"wallet before: {before}")

    if not have_tail:
        print("rendering shared sign-off"); render(SIGN, tail, vid); time.sleep(2.6)

    for k, t in todo:
        b = os.path.join(outdir, f"body-{k}.wav")
        print(f"  {k}: {len(t)} chars", end=" ", flush=True)
        print(f"-> {render(t, b, vid):.2f}s")
        time.sleep(2.6)

    # join every body that has one, whether or not it was rendered this run
    for k, t in sorted(d.items()):
        b = os.path.join(outdir, f"body-{k}.wav")
        o = os.path.join(outdir, f"VO-{k}.mp3")
        # gate the join too: a body that merely EXISTS is not a body we have
        # verified. Joining an unverified body ships audio nobody vouched for.
        if not ok(b, t, outdir):
            continue
        # The joined file needs its OWN staleness check, against the same text.
        # An earlier version only asked whether VO-<k>.mp3 existed, so when a
        # script changed the body was re-rendered and the join was left alone -
        # shipping the previous wording under a current script. A duration check
        # does not catch it either: the stale join sat 0.12s from the new
        # expected length, inside any sane tolerance. The text hash does catch
        # it, so the joined file gets a sidecar record exactly like a body.
        if ok(o, t, outdir):
            continue
        prev = _side(outdir).get(os.path.basename(o))
        # Distinguish the two reasons so the log can be trusted: a file with no
        # record yet (first run after this check was added) is NOT evidence that
        # anything was wrong with it.
        why = ("stale - text changed" if isinstance(prev, dict)
               else "no record yet" if os.path.exists(o) else None)
        join(b, tail, o, t + " " + SIGN_TEXT)
        got = dur(o)
        exp = dur(b) + dur(tail)
        if abs(got - exp) > 0.25:
            sys.exit(f"JOIN DRIFT on {o}: {got:.2f}s vs expected {exp:.2f}s")
        side = _side(outdir)
        side[os.path.basename(o)] = {"duration": got, "text": th(t)}
        json.dump(side, open(os.path.join(outdir, SIDE), "w"), indent=1)
        print(f"  {f'rejoined ({why})' if why else 'joined'} {o}  {got:.2f}s")

    after = wallet(); delta = before - after
    est = chars / 1e6 * 4.0
    print(f"wallet after: {after}   delta ${delta:.2f}   est ${est:.4f}")
    # The wallet reports in WHOLE CENTS. Below ~$0.10 of expected spend a single
    # cent of rounding is already >1.6x, so the guard would fire on every small
    # run and train you to ignore it. Only arm it where it can mean something.
    if est < 0.10:
        print(f"  (guard not armed: estimate ${est:.4f} is under the $0.10 floor "
              f"where whole-cent rounding dominates)")
    elif delta > est * 1.6:
        print("  WALLET GUARD: delta over 1.6x estimate - STOP and escalate.")
    elif delta < est * 0.5:
        print("  (under estimate - rounding, not an alarm)")


if __name__ == "__main__":
    main()
