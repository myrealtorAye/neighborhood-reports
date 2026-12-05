# Events calendar opt-in

`optin-block.html` is the capture block. `deploy-optin.py` inserts or refreshes
it immediately before `</main>` on every `.html` page in the repo. Re-running
replaces the existing block rather than stacking copies, so it is safe to run
repeatedly after editing the snippet.

    python3 .build/deploy-optin.py            # every page
    python3 .build/deploy-optin.py dublin/    # one path, for testing

GitHub Pages does not publish dot-directories, so nothing here is served.

## Before deploying

Six placeholders must be replaced in `optin-block.html`. Until `REPLACE_FORM_ID`
is gone the block deliberately posts nothing, so do not deploy before then:
visitors would see a success message while their details were discarded.

| Placeholder | Where it comes from |
|---|---|
| `REPLACE_GOOGLE_CLIENT_ID` | Google Cloud console, OAuth web client. Authorized JavaScript origin must match the live origin exactly. |
| `REPLACE_FORM_ID` | The Google Form's `/d/e/<id>/formResponse` id. |
| `REPLACE_NAME` `REPLACE_EMAIL` `REPLACE_PHONE` `REPLACE_INTENT` `REPLACE_ADDRESS` `REPLACE_PAGE` | `entry.N` ids, read off the form's pre-filled link. |
| `EVENTS_CALENDAR_URL` | Public URL of the local events calendar. |

`data-auto_prompt` is `false`, so Google One Tap appears only when the button is
clicked. Setting it `true` prompts on page load, which reaches people who never
scroll but is dismissible and carries a cooldown once dismissed. Worth testing,
not worth assuming.

Each rung posts a fresh row carrying everything captured so far, so a person who
stops after the first rung is still recorded, and a person who completes all
four leaves a final row with every field.
