#!/usr/bin/env python3
"""Render voiceover bodies + one shared sign-off tail, then join.

Usage:  render_batch.py vo.json outdir [--tail PATH] [--limit N] [--dry-run]
                         [--allow-tail-render]

  --tail PATH          the approved sign-off tail, downloaded from Drive
                       (TAIL_DRIVE_NAME in the batch's parent folder; its ID is
                       in the ledger). Checked against APPROVED_TAIL_SHA256 and
                       copied into outdir. A fresh session MUST pass this.
  --allow-tail-render  render a NEW tail. Attended runs only: the name has to be
                       approved by ear before the new hash replaces
                       APPROVED_TAIL_SHA256. Never pass this in a scheduled run.

vo.json = {"01": "<body text, WITHOUT the sign-off>", ...}

Design (see references/tts-ops.md):
  - the sign-off is rendered ONCE and concatenated onto every body
  - resumable: an output that exists and passes the duration check is skipped
  - foreground and chunked: use --limit and call repeatedly
  - 402 is fatal; 429 backs off
  - verification is by DURATION, never file size
  - source renders are never deleted
"""
import hashlib, json, os, re, subprocess, sys, time, urllib.request, urllib.error

API   = "https://api.heygen.com/v3/models/audio/tts"
WALL  = "https://api.heygen.com/v3/users/me"
VOICE_NAME = os.environ.get("HEYGEN_VOICE_NAME", "Alex 1")
MODEL = "heygen-voice-1-turbo"                   # explicit, never inherited
# The sign-off exists in TWO forms and they are NOT interchangeable.
#   SIGN_TTS  - what is SENT to the engine. Carries a phonetic RESPELLING of the
#               name because the real spelling "Bradeis" is read "brah-DAY-us":
#               -eis is a two-vowel sequence and English TTS splits it into
#               "day-us". "Braydiss" was chosen by ear on 2026-12-12 from eight
#               candidates that differed in syllable count, stress and vowel.
#               The outro changed on 2026-12-16 ("your nomad realtor"; take 4 of
#               four renders, picked by ear) and on 2026-12-21 to the line below:
#               Alex dropped "your nomad realtor". See references/spoken-map.json.
#   SIGN_TEXT - the real spelling, for humans: ID3 metadata, script documents,
#               captions. NEVER send this to the engine.
# Never put a respelling in a document or a real spelling in an API call.
SIGN_TTS  = "Alex Braydiss. LETS GET YOU OUT THE HOUSE"
SIGN_TEXT = "Alex Bradeis. LETS GET YOU OUT THE HOUSE"
SIGN      = SIGN_TTS      # what gets rendered and hashed
CPS   = 18.5      # MEASURED for Alex 1 on turbo. Estimation only - never verification.
SIDE  = "durations.json"   # file -> API-reported duration, the truth for verification
KEY   = os.environ.get("HEYGEN_API_KEY", "dummy")   # proxy injects in CCR
# sha256 of the sign-off tail Alex approved by ear on 2026-12-21: the approved
# 2026-12-16 take with "your nomad realtor" cut out (no new render; the name is
# the same audio he picked). Retired: db62b024... (2026-12-16, "your nomad
# realtor", still the audio in packages done before 2026-12-21) and 5aec21c6...
# (2026-12-12, "I'm Alex ...", still the audio in packages 1-32).
# The tail is the only audio that says his name, so it is never re-rendered on
# its own: a new render of the same text can land the name differently.
APPROVED_TAIL_SHA256 = "7041c4237e3ce68c09e007854c85c6b585713cb8bf0b8bf4abf1beeb6d2eb64c"
# The file itself lives in Drive, in the batch's parent folder, as
# TAIL_DRIVE_NAME. Its ID is in the ledger there, never in this public repo.
TAIL_DRIVE_NAME = "_APPROVED-SIGNOFF-TAIL-do-not-delete.wav"
# A batch of 16 costs about $0.04. Refuse an estimate this far over it: that is a
# bug (the wrong file, a whole document passed as a body), not a batch.
MAX_RUN_USD = 0.50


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


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def install_tail(src, tail, outdir):
    """Copy the approved tail into outdir and record it, after checking it is
    byte-for-byte the file Alex approved."""
    got = sha(src)
    if got != APPROVED_TAIL_SHA256:
        sys.exit(f"--tail {src} is not the approved sign-off (sha256 {got[:16]}..., "
                 f"expected {APPROVED_TAIL_SHA256[:16]}...). Do not render a "
                 f"replacement. Stop and report.")
    if os.path.abspath(src) != os.path.abspath(tail):
        with open(src, "rb") as a, open(tail, "wb") as b:
            b.write(a.read())
    side = _side(outdir)
    side[os.path.basename(tail)] = {"duration": dur(tail), "text": th(SIGN)}
    json.dump(side, open(os.path.join(outdir, SIDE), "w"), indent=1)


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
    allow_tail = "--allow-tail-render" in sys.argv
    tail_src = sys.argv[sys.argv.index("--tail") + 1] if "--tail" in sys.argv else None
    passes_root = sys.argv[sys.argv.index("--passes-root") + 1] if "--passes-root" in sys.argv else None
    os.makedirs(outdir, exist_ok=True)
    d = json.load(open(src))

    # Gate: no audio for text that has not been through Hallmark then Humanizer.
    # Every key must have <passes-root>/<key>/passes.json recorded on the exact
    # text being rendered (check_passes.py). --skip-pass-check is only for
    # re-rendering text that already passed, e.g. a tail-only re-join.
    if "--skip-pass-check" not in sys.argv:
        if not passes_root:
            sys.exit("refusing to render: give --passes-root DIR (DIR/<key>/passes.json per "
                     "package). Steps 3-4 must be recorded first - see SKILL.md.")
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import check_passes
        bad = {}
        for k, t in d.items():
            pkg = os.path.join(passes_root, k)
            errs = check_passes.check(pkg)
            try:
                vo_now = open(check_passes.render_text_file(pkg), encoding="utf-8").read()
                if check_passes.norm(vo_now) != check_passes.norm(t):
                    errs.append("text in the render queue differs from the gated spoken/vo file")
            except Exception:
                pass
            if errs:
                bad[k] = errs
        if bad:
            for k, errs in bad.items():
                print(f"FAIL {k}: " + " | ".join(errs[:4]))
            sys.exit(f"refusing to render: {len(bad)}/{len(d)} packages have no complete "
                     f"Hallmark + Humanizer record on their final text.")
        print(f"pass gate: {len(d)}/{len(d)} packages have Hallmark + Humanizer on final text")

    # Hard rule 6 always blocks, even with --skip-pass-check: no hours, prices,
    # street numbers, phone numbers or parking in a spoken body, spelled out or not.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import scan_hazards
    r6 = {k: scan_hazards.rule6_hits(t) for k, t in d.items()}
    r6 = {k: v for k, v in r6.items() if v}
    if r6:
        for k, v in r6.items():
            print(f"RULE 6 {k}: " + ", ".join(f"{a} '{b}'" for a, b in v[:4]))
        sys.exit(f"refusing to render: {len(r6)} scripts carry hours/prices/addresses/"
                 f"parking. Move them to the caption, re-run both passes, re-record.")

    # Dates go to the voice as ordinal words ("December twenty seventh"), never
    # digits: a number can be read as a cardinal ("twenty-seven"), and words
    # leave the engine nothing to guess. Precaution added Dec 16, not a
    # failure heard by ear.
    MONTHS = (r"(?:January|February|March|April|May|June|July|August|September|"
              r"October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|"
              r"Oct|Nov|Dec)\.?")
    dd = {k: re.findall(rf"\b{MONTHS}\s+\d{{1,2}}(?:st|nd|rd|th)?\b|\b\d{{1,2}}"
                        rf"(?:st|nd|rd|th)?\s+(?:of\s+)?{MONTHS}", t) for k, t in d.items()}
    dd = {k: v for k, v in dd.items() if v}
    if dd:
        for k, v in dd.items():
            print(f"DATE DIGITS {k}: {', '.join(v[:4])}")
        sys.exit(f"refusing to render: {len(dd)} scripts give the voice a date in "
                 f"digits, which it reads as a plain number. Write it as ordinal "
                 f"words in spoken.txt (SKILL.md step 7) and re-run check_passes.py.")

    for k, t in d.items():
        if SIGN_TTS in t or SIGN_TEXT in t or "LETS GET YOU OUT THE HOUSE" in t:
            sys.exit(f"script {k} still contains the sign-off inline. Strip it - "
                     f"it is the shared tail, rendered once (tts-ops.md).")
        if re.search(r"Bradeis|Braydiss|nomad realtor", t, re.I):
            sys.exit(f"script {k} says the name or 'nomad realtor' in the body. "
                     f"The name is only ever in the approved tail. The body ends "
                     f"on 'Need a realtor in <place>?'.")

    tail = os.path.join(outdir, "_signoff.wav")
    if tail_src:
        install_tail(tail_src, tail, outdir)
    have_tail = ok(tail, SIGN, outdir)
    if have_tail and sha(tail) != APPROVED_TAIL_SHA256 and not allow_tail:
        sys.exit(f"{tail} passes the duration check but is not the approved tail "
                 f"(sha256 mismatch). Pass --tail with the Drive copy "
                 f"({TAIL_DRIVE_NAME}). Do not render a replacement.")
    if not have_tail and not allow_tail:
        sys.exit(f"no approved sign-off tail in {outdir}. Download "
                 f"{TAIL_DRIVE_NAME} from the parent folder and pass it with "
                 f"--tail. A new tail needs Alex's ear first, so this run will "
                 f"not render one.")
    todo = [(k, t) for k, t in sorted(d.items())
            if not ok(os.path.join(outdir, f"body-{k}.wav"), t, outdir)][:limit]
    chars = sum(len(t) for _, t in todo) + (0 if have_tail else len(SIGN))

    print(f"queue {len(todo)}/{len(d)}  {chars} chars  est ${chars/1e6*4:.4f}")
    print(f"sign-off tail: {'approved, sha256 ok' if have_tail else 'WILL RENDER A NEW ONE - needs ear approval'}")
    if chars / 1e6 * 4 > MAX_RUN_USD:
        sys.exit(f"estimate ${chars/1e6*4:.2f} is over the ${MAX_RUN_USD:.2f} per-run "
                 f"cap. A normal batch of 16 is about $0.04. Check vo.json.")
    if dry:
        for k, _ in todo: print(f"   would render {k}")
        return

    vid = voice_id(); print(f"voice {VOICE_NAME!r} resolved, ACTIVE")
    before = float(wallet()); print(f"wallet before: {before}")
    if before < chars / 1e6 * 4:
        sys.exit(f"wallet ${before:.2f} is below this run's estimate. Nothing "
                 f"rendered. Alex needs to top up HeyGen.")

    if not have_tail:
        print("rendering a NEW sign-off tail (--allow-tail-render)")
        render(SIGN, tail, vid); time.sleep(2.6)
        print(f"  new tail sha256 {sha(tail)} - NOT approved. Get Alex's ear on it, "
              f"then record it as APPROVED_TAIL_SHA256 and upload it to Drive.")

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
        # The joined file's record covers body AND tail text, so a new
        # approved tail re-joins every package rendered with the old one.
        if ok(o, t + " " + SIGN, outdir):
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
        side[os.path.basename(o)] = {"duration": got, "text": th(t + " " + SIGN)}
        json.dump(side, open(os.path.join(outdir, SIDE), "w"), indent=1)
        print(f"  {f'rejoined ({why})' if why else 'joined'} {o}  {got:.2f}s")

    after = float(wallet()); delta = before - after
    est = chars / 1e6 * 4.0
    print(f"wallet after: {after}   delta ${delta:.2f}   est ${est:.4f}")
    # The wallet reports in WHOLE CENTS. Below ~$0.10 of expected spend a single
    # cent of rounding is already >1.6x, so the guard would fire on every small
    # run and train you to ignore it. Only arm it where it can mean something.
    if est < 0.10:
        print(f"  (guard not armed: estimate ${est:.4f} is under the $0.10 floor "
              f"where whole-cent rounding dominates)")
    elif delta > est * 1.6:
        sys.exit("  WALLET GUARD: delta over 1.6x estimate - STOP and escalate.")
    elif delta < est * 0.5:
        print("  (under estimate - rounding, not an alarm)")


if __name__ == "__main__":
    main()
