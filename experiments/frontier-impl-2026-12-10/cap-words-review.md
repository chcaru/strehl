# Review of lane cap-words: the words for a hold's cap (2026-12-17)

Independent review of `impl/cap-words` at 866e42c13 (code e2029c591 and 4a0156a04; record
[cap-words.md](cap-words.md)), against its merge base 1f6300902, on `impl/review-cap-words` made at the
lane's head. Ledger row `frontier-impl-review-cap-words-2026-12-17`. Scripts, the review's tests as a
patch and the cited results are in [cap-words-review/](cap-words-review/).

Nothing here reached the thermostat, the Pi, the camera, a receiver or the owner's install or settings.
The one process test used `strehl-capture-headless --demo` on a free scratch port, the hold fixture (a
state file) as a host hold, a desktop launched headless by `scripts/strehl-control.py launch --capture`
on scratch Capture settings, catalog and `LOCALAPPDATA`, and a logging proxy of this review's own
between them. Copies of the seven largest journals in the owner's library (read only) were read from
scratch; the scratch folder is deleted.

## Verdict

**Fit after two named changes (R1, R2), one trivial (R5).** The lane closes both of day 10's failed
sub-lines: before Start a line appears where the host gave none, and at the cap the words say why and
from which plane. Off is main. The estimate is good enough to warn, but one remedy it offers is wrong
in a case it does not test (R1), and "raise its cap" points at nothing the owner can find for the hold
he uses (R2). Reading the journal does slow the capture client's thread measurably, but by hundreds of
milliseconds, not seconds (R4): not blocking, worth fixing.

## Findings, by weight

**R1. A kept hold is told "release it now and Start holds it afresh" when a fresh hold would be capped
too (wrong advice; reproduced).** The kept line always offers release-now. When the plan alone is
longer than what a fresh hold's cap leaves after its settle, releasing now costs the full settle (15
minutes on the rig) and the fresh hold is still released by its cap. Failing input (test
`review_a_kept_hold_is_not_told_release_now_when_a_fresh_hold_would_be_capped_too`): day 10's B5 kept
hold with its plan made 300 planes, the same plan with a fresh hold also gets a cap line, and the kept
line reads "... during plane 52 of 300: it has been held 74 of its 90 minutes; release it now and Start
holds it afresh after its settle, or split the stack". MEASURED: fails, exit 101. Smallest change: in
`plan_cap_lines`, for a standing hold also run `cap_fall` with `CapHold::Fresh { settle_s, max_minutes }`
(the entry's own); if that falls too, offer only "split the stack" (or "raise its time limit").

**R2. "raise its cap" names no control the owner has (wording; VERIFIED by reading).** For the hold
the owner uses (`Heating`, a `command` hold), the cap is `max_minutes` in the holds settings file on the
machine that runs it (the Pi's `holds.json`, session-hold.md step 7); the desktop refuses to change a
file-defined hold ("it is changed there, never here", `capture-holds.rs` line 1059). For a hold made in
the desktop, the field is labelled "At most, min" and the entry reads "at most 90 min"; the word "cap"
appears in neither. Main's host line already said "raise its cap" (pre-existing), but this lane
rewrites the line and should name the place: for a file hold, "raise max_minutes in its settings file
on the camera host"; for a desktop hold, "raise its At most time". A one-minute cap also prints "its 1
minute count from" (R5).

**R3. "during plane N" is an estimate stated as a fact (wording; DERIVED, and one live run).** For a
kept hold the time is the row's own cap, exact, yet the line says "at about 13:55"; the plane is the
estimate and carries no "about". The lane's own rig figure is 2 planes early in 54 (3.7 %, 18.3 s a
plane estimated against 17.8 s run); the same relative error over the fresh fixture's 247 planes is about
9 planes. The estimate is the desktop's timing model, not this session's measured pace: on the demo
host (a camera far faster than the model) the line said "during plane 34 of 1500" and the journal
marked plane 250 (`live-cap-result.json`; the host's own line said "after plane 33", the same model).
Suggest "at 13:55, about plane 52 of 70" for a kept hold, "at about 17:54, about plane 247 of 300" for a
fresh one.

**R4. The run's journal is re-parsed whole on the capture client's thread every 2 s during a capped
stack (cost; MEASURED, indicative).** `read_cap_marks` runs in `run()`'s receiver block. While the host
shows any row ended `cap`, it reads the in-progress journal again each time its length changes (every
plane), whole, and parses every line into a `serde_json::Value`; the first time it also reads up to six
finished runs (cached by length after). Bounded at 64 MB a file, at most 7 files; no tail read.

- Unit timing (`review_time_read_cap_marks`, debug build, `cargo test --locked -p strehl-ui --
  --ignored review_time_read_cap_marks --nocapture`, exit 0): first read of the 7 largest journals in
  the owner's library (13.7 MB in all, the largest 2.6 MB): **486 ms**; a re-read of the grown 2.7 MB
  journal: **96 ms** at worst of 10.
- Process level (`cap-words-review/live-cap.py`, debug binaries of 866e42c13, exit 0): a capped row
  standing, the stack in flight, the in-progress run a 2.7 MB journal grown every 0.5 s; the proxy
  timed each `GET /api/state` of the desktop's client. Words on: **82 reads in 40 s, median gap 463
  ms, longest 924 ms**. A second desktop with `STREHL_CAP_WORDS=off`, same host and journal: **112
  reads, median 360 ms, longest 387 ms**.
- Host load: three `cargo test -p strehl-ui` suite runs and their builds were running beside both
  measurements (CARGO_BUILD_JOBS=4); debug builds. Indicative only; not a performance claim. The
  installed build is release and should be several times faster there (UNVERIFIED).

So no stall of seconds, but the thread that feeds the holds agent loses about a quarter of its reads
for as long as the capped row stands. Smallest change: keep each journal's read offset and parse only
the appended bytes (a `hold_marked` line is never rewritten), and stop once a mark within 5 minutes of
the cap is found; or move the read to the history thread's cadence off this thread.

**R5. A one-minute cap: "its 1 minute count from when it goes on" (grammar; reproduced).** Test
`review_a_one_minute_cap_reads_in_good_english` fails (exit 101); seen live in the plan view on the
demo host. "counts" for one minute, "count" for more.

**R6. Retakes and a slower link are outside the estimate (ARGUED).** Deferred retakes run after the
last plane; a camera on a USB 2.0 link (the rig's state until 2026-11-22) takes planes slower than the
model. Either can make a stack whose estimate ends inside the cap cross it, with no line before Start:
the original symptom, rarer. Early is the safe side; late is not. Note for the record, no change asked.

**R7. "the stack is not held from plane 54" (wording, low).** The journal's `from_plane` is the shot the
release began in or before (`hold.rs`, `take_release`): planes from there were taken and marked, none
lost. The stack report already uses these words. A reader could take "not held" for "not kept"; "shot
without it from plane 54 (marked)" is plainer. Optional.

## The brief's items

**A. The words against the promise.** session-hold.md step 7 promises, before the stack that crosses
the cap, "Heating will be released after plane N of M: it has been held X of its Y minutes", and point
2 adds the remedy for a kept hold. Built for a kept hold and for a fresh one (VERIFIED by reading and
by the lane's fixtures). The lane's change of "after plane N" to "during plane N" is reasoned in its
record and matches the journal's mark. At the cap the promise was the row, the journal mark and
`held: false`; the words are new and true (the row `ended: cap`, the mark's plane), with R2, R3, R5 and
R7 above.

**B. The estimate.** `stack_times` lays out the plan view's own figure plane by plane: planes, highlight
groups where they apply, sentinel visits spread evenly, the camera's warm-up wait and the light's
warm-up before the hold, the first move after it; a kept hold's settle left is counted. A ladder plan
is in (highlight groups by plane). Not in: retakes, a slower link (R6), and anything measured from the
session (R3). A stack already in flight gets no line (the line is the plan view's). A failing input far
from the truth: the demo host, 34 against 250 (a model error, not a rig case); on the rig, 2 planes.
Yes, it should say "about plane".

**C. The edges** (by reading and the lane's tests unless marked):
- Plan ends exactly at the cap: no line; 1 ms more names the last plane (lane's test).
- A hold already past its cap and still held: "before the first of N planes" (lane's test).
- No hold configured, switched off, or not taken by the plan: no line (lane's test).
- A kept hold released by hand before Start: `View::standing` keeps only rows `held`, so the next
  Start is timed as a fresh hold (VERIFIED by reading).
- A second stack adopted into a kept hold: timed as standing, the fixed cap (the B5 fixture).
- Midnight: the line gives the clock without a date; a 1440-minute cap would name the same clock time
  a day later. Not tested; harmless in practice.
- A cap other than 90 minutes: the setting exists (`max_minutes`, 1 to 1440, `hold.rs` line 397).
  MEASURED with 1 minute on the demo host (below): R5.
- Not tested: a stand (calibration) and a kept hold at once.

**D. The journal read and its thread:** R4.

**E. Off is main.**
- With `STREHL_CAP_WORDS=off`, `cap_mark_folders` returns nothing (no read), `plan_cap_words` returns
  the host's lines, `held_words` returns main's `held_line`, and the report's summary keeps the
  reason's own word (VERIFIED by reading).
- Live, the off desktop's words at the cap were main's: `["Heating released"]` (MEASURED,
  `live-cap-result.json`).
- `cap_marks` is a `Snapshot` field only; it is not in the control interface's JSON
  (`capture-holds.rs` `public()` emits `caps` and `held` strings) (VERIFIED by search).
- No new saved state: the diff writes no file outside its tests (VERIFIED by search of the diff for
  writes; rule 56 not engaged).
- The lane's pixel comparison of six fixtures off against candidate 18 was not repeated here.

**F. The suite.** `cargo test --locked -p strehl-ui` three times on the branch (with the review's tests
added) and three times on main 1f6300902, "Compiling strehl-ui" seen:

| Tree | Runs | Result |
| --- | --- | --- |
| branch 866e42c13 + review tests | 3 | 1976 passed, 64 ignored, the 2 review tests failed (R1, R5), exit 101 each; no other failure |
| main 1f6300902 | 3 | 1964 passed, 63 ignored, exit 0 each |

Neither `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once` nor
`app::agent::export_tests::agent_export_defaults_beside_photo_and_folder_change_invalidates_revision`
failed in six runs (the branch's first run overlapped the process test). No sign this lane made them
worse; three runs cannot show a rate. Also: `cargo clippy --locked -p strehl-ui --all-targets --no-deps
-- -D warnings` exit 0 ("Compiling strehl-ui"); `cargo fmt -p strehl-ui -- --check` on the lane's head
exit 0.

**G. A real cap on a desktop** (`cap-words-review/live-cap.py`, MEASURED, debug binaries of 866e42c13):
the demo host with `Heating` (`on: host`, the fixture), `settle_s: 0`, `max_minutes: 1`; 1500 planes.
- Before Start the plan view said "Heating will be released at about 16:48, during plane 34 of 1500:
  its 1 minute count from when it goes on; raise its cap or split the stack" (R3, R5).
- The host's row read `released`, `ended: cap` 61.4 s after the Start. The desktop's words said "Heating
  released by its 1-minute cap at 16:48" **0.37 s** after the row was first read so, and named the plane
  ("... the stack is not held from plane 250", the journal's mark) **1.7 s** after.
- In this test the desktop read the host's own live run folder (a scratch `receiver.runs.json`); with
  a real receiver the plane waits for the journal's transfer to the PC (UNVERIFIED how long).
- The cap needs no rebuild to shorten: `max_minutes` in a scratch host's holds file.

## Not checked

The rig; a real receiver's transfer delay; the phone page (host words, left alone by the lane, as it
says); a release build's cost of R4; a stand and a kept hold together; the lane's pixel comparisons
(not repeated); `scripts/check-defaults.py`.

## Scratch

`C:\strehl-scratch\impl\review-cap-words\` (builds, logs, the journal copies, the demo host's run) is
deleted, its `target` first. Every process this review started was stopped by its script (the desktops
by `shutdown` over the control interface, the host by its handle); afterwards no process had that
folder in its command line (`Get-CimInstance Win32_Process`).

## Second look: the lane's answer at adc63c821

Read: `impl/cap-words` at **adc63c821** (code fc94203e2, the record 2a0283303, the file hold's wording
adc63c821), merged into this branch as 3d3a59077 and 3e72c3326. Diff read: `git diff 866e42c13
adc63c821 -- crates`. Tests of my own, not the lane's, as a patch:
[cap-words-review/second-look-tests.patch](cap-words-review/second-look-tests.patch); their output in
`second-look-cap-tests.txt`. Builds: debug, `CARGO_BUILD_JOBS=4`, line-tables debug info, NASM on
`PATH`, "Compiling strehl-ui" seen each time.

**Verdict: fit to integrate at adc63c821.** R1 to R5 are fixed against inputs of my own. Three small
points remain, none blocking: S1 and S2 are wording, S3 a reader case the receiver does not produce.

| Finding | At adc63c821 | Evidence |
| --- | --- | --- |
| R1 | Fixed. B5's kept hold with 200 planes (a fresh hold lasts it) is told "release it now ..."; with 260 planes (a fresh hold is capped too) it is not, and is told to split the stack or raise the limit | `review2_release_now_only_when_a_fresh_hold_lasts_the_plan` passes; my first-look R1 test passes |
| R2 | Fixed, and true. File hold: "split the stack, or raise this hold's limit (max_minutes, now 90, in the holds file on the camera host)". A hold made in the desktop: `raise its "At most, min" (now 90) in the rig settings`. `max_minutes` is in the host's entry, also for a hold run `on: desktop` (the desktop's holds file has programs and `timeout_s` only); the form with "At most, min" is drawn by `rig_rows` | `review2_the_remedy_names_where_the_limit_is_set` passes; VERIFIED by reading |
| R3 | Fixed. Kept: "will be released at 13:55, about plane 52 of 70"; fresh: "at about ..., about plane ..." | `review2_about_goes_on_what_is_estimated` passes |
| R4 | Fixed (below) | MEASURED |
| R5 | Fixed: "its 1 minute counts" (seen live too) | my first-look test passes |

**R4, my own measure** (`cap-words-review/live-cap.py`, debug binaries of 3e72c3326 = adc63c821 plus
nothing in the code, the owner's largest journal copied, 2,716,388 bytes, grown every 0.5 s as the
in-progress run while the capped row stands; CPU 0 to 2 % before and after, no other build running;
indicative only):

| Run | Words on: reads in 40 s, median, longest gap | `STREHL_CAP_WORDS=off` |
| --- | --- | --- |
| first look, 866e42c13 (under load) | 82, 463 ms, 924 ms | 112, 360 ms, 387 ms |
| second look, run 1 | 100, 377 ms, 600 ms | 112, 357 ms, 389 ms |
| second look, run 2 | 111, 362 ms, 398 ms | 101, 373 ms, 544 ms |

On and off now overlap; the single long gaps fall on either side. The reader under a changing file, my
own test `review2_the_offset_reader_survives_partial_lines_truncation_and_replacement`: a half-written
mark line is not read until its newline arrives, then once; read again unchanged, once; the journal
replaced by a longer copy of itself (what the receiver does: `receiver.rs` lets `events.jsonl` be
replaced by the controller's append-only copy), once; shrunk and rewritten, read from its start, the
new mark only. All pass.

**S3 (low, reproduced, not reachable through the receiver as far as I can see).** The journal replaced
by *different* content at least as long as the offset already read: the reader cannot tell, keeps the
old mark and adds the new one (got `[7, 61]`, wanted `[61]`); `cap_plane` takes the lowest, so the words
would name the stale plane. That one assertion fails (exit 101). The receiver replaces a run's journal
only with that run's own longer copy (ARGUED from `receiver.rs`), so this needs a run folder reused for
another run. Fix if wanted: keep the file's first line (or its creation time) with the offset and start
again when it changes.

**S1 (wording, ARGUED from session-hold.md section 8.2, point 3).** A kept hold that a fresh hold would
not save is told "..., and held afresh it would reach its limit too; split the stack, or raise this
hold's limit (...)". Raising the limit does not move the kept hold's cap (a cap change does not release
it; its cap was fixed when it went on). The owner must also release it so Start holds it afresh. The
plan view then shows the release-now line, so it corrects itself in two steps. Plainer in one: "...
raise this hold's limit (...), then release it now and Start holds it afresh".

**S2 (wording).** The cap's words lower-case the hold's name: "planes from 54 on were shot with the fan
free", "with the hvac free" (`review2_the_words_at_the_cap_for_other_names`, printed). Keep the name as
written ("with Fan free", or "without Fan held").

**Live, the cap on the demo host (MEASURED, `second-look-live-2.json`).** The plan view before Start:
"Heating will be released at about 17:43, about plane 34 of 1500: its 1 minute counts from when it goes
on; split the stack, or raise this hold's limit (max_minutes, now 1, in the holds file on the camera
host)". The row read `ended: cap` 61.1 s after Start; the words "Heating released by its 1-minute cap at
17:43" came 0.52 s after, and "...: planes from 254 on were shot with the heating free" 2.4 s after,
the journal's mark being 254. (The first second-look run, `second-look-live-1.json`, shows no plane
time only because my script still looked for the first look's words "from plane"; corrected.)

**Off is still main.** With `STREHL_CAP_WORDS=off` the code paths are the first look's
(`cap_mark_folders` empty, the host's lines, `held_line`; VERIFIED by reading); live, the off desktop
said "Heating released". `cargo test --locked -p strehl-ui`: on 1985 passed, off 1985 passed, each with
my S3 assertion the one failure (exit 101 each, nothing else failed). `cargo clippy --locked -p
strehl-ui --all-targets --no-deps -- -D warnings` exit 0 ("Compiling strehl-ui"). The lane's pixel
comparison was not repeated.

**Nothing new on disk.** The answer diff writes files only in `capture-hold-cap-tests.rs` (VERIFIED by
search of the added lines).

**Not checked:** the rig; a real receiver's delay; a release build; the phone page.

Scratch `C:\strehl-scratch\impl\review-cap-words2\` is deleted; no process of it was left.
