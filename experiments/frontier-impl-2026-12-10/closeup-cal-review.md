# Review of lane closeup-cal (2026-12-17)

Independent review of commit 5eb207e30 (branch `impl/closeup-cal`, record [closeup-cal.md](closeup-cal.md)).
Worktree `C:\strehl-scratch\impl\wt\review-closeup-cal`, branch `impl/review-closeup-cal`. I did not write the
change and changed no product code. Scripts and small results are in [closeup-cal-review/](closeup-cal-review/).
No rig, no camera, no host on the Pi, no plugs, no holds, no timings.

## Verdict

**Fit after the listed fixes.** Gap (a)'s cause holds line by line, and the fix finds night 9's subject in
simulation. But the new "cut off at the lens's end of travel" rule fires on two inputs where main does better,
and the docs still describe main. Gap (b) holds and is a clear gain; its error out of sample is stated below.

| # | Severity | Finding | Failing input | Where |
| --- | --- | --- | --- | --- |
| 1 | should fix | A lens end is named "cut off" whenever 3 % of the tiles still peak at a window end that is the lens's end, even when no kept peak comes near it. The survey then runs to the lens's end and Use offers it as End. Main finds the subject. | night 9's band (56,225 to 60,149) and a 4 x 4 patch only sharpening toward 63,487 (in focus at 63,900: a pin head, a fibre, a highlight's rim). Off and main: Light, In focus 56,240 to 60,176. On: Light, `lens_cut` (None, 63,487), row "56,240 - 63,487, cut off at the lens's end of travel", kept range still ends at 60,175. | `capture-sweep.rs` `next_extending`, the `high_cut` and `low_cut` lines; `capture-workspace.rs` `start_survey` (lane lines in the diff); `capture-measure.rs` `rows` |
| 2 | should fix | A far end the host holds that is short of the lens's real end is taken for the lens's end. Main tells the owner to move past it (from the end itself the host lets the lens go further and widens the end). | band to 60,149, host's `lens_travel.far` 60,000, lens really reaches 63,487, lens at 59,000. Off: "still in focus at the sweep's far end, 60,000: move the lens past it". On: Light, row "56,243 - 60,000, cut off at the lens's end of travel". `LensTravel` says a stall can be taken for an end. | same lines |
| 3 | note | A cut at the near end (1,509) passes the sweep, then the survey's first position is 1,509 and its upward approach starts at 1,381: the host's travel check refuses it ("The approach to 1509 would start at 1381, past the lens's near end"). Use would set Start 1,509, which the same check refuses for an upward plan. Not reachable on the owner's rig (1,509 is the far-focus end); it lowers the record's "generic". | subject 800 to 4,400, lens 3,000 | `start_survey`, `lens_end_line` |
| 4 | should fix | Words: `docs/desktop-control.md` (`calibrate`: "33 lens positions over 6,000 units"; `stored_raws` "the basis of the expected stack size"; no `lens_cut`), `docs/native-capture.md` and `crates/strehl-ui/README.md` "Disk space" (mean per RAW of the newest capture) and spec 4.1 ("moved half its width ... once") still describe main. The owner sees a new RAW count, a new size and a new readout and Depth line. | read | the four files |
| 5 | note | After three added windows the owner still reads "move the lens past it and calibrate again"; after 24,000 units of sweeping, "mark the range by hand" is the useful advice. | lane test `a_subject_deeper_than_the_windows_allowed_still_fails` | `next_extending` `Failed` |
| 6 | note | The price comes from the newest registered run of the camera whatever its kind (a survey, a test shot, a test stack through the owner's receiver), as on main. A run without rungs prices every rung at the base size: night 9's tile from a no-ladder run would read +22.3 % (DERIVED). | read | `stored_by_model` |
| 7 | note | The pairing check by original bytes is weak: 111 distinct camera file sizes over 960 RAWs; a shift of one group is caught, but 2 swaps of neighbouring groups would pass. The receipts are not in name order on disk; the sort by name is what makes them pair. | `sizes.py` on the tile | `shutter_sizes` |
| 8 | note | With windows added, the sweep's `kept_by_position` (the rail's bars and the record) still has 33 bins, now over the whole span: 375 units a bin with two windows, 750 with four. | real desktop, night 9 input on | `Peaks::histogram` |

## Claims of the lane

| Claim | Holds? | Label | The fact behind it |
| --- | --- | --- | --- |
| Night 9 failed from the half-width move, not a margin or the lens | holds | VERIFIED | Every move in `d3log.txt` 02:28 to 02:34 lies on the windows the lane names: 59,174/60,112/61,237/62,549 on 57,487 + 187.5 k; 54,862/56,174/58,799 on 54,487 + 187.5 k; 62,837 and 57,212 for the lens at 60,400; 58,043/59,168/60,105/61,980 then 54,668/56,543/57,480/59,543 for the search. `calibration-step.json` window 54,487 to 60,487. |
| A second cause is hidden | not shown either way | ARGUED | Nothing in the logs says what peaked past 60,400. The fix includes it in the range whatever it was (finding 1 is the case where it is not the subject). |
| On: night 9's input found from 62,000, 60,400 and the search | holds | VERIFIED | lane tests, rerun on my build: 12 passed with the ignored reader. |
| Ordinary subject: same requests on and off | holds, and same as main | VERIFIED | my traces, whole-body subject 23,850 to 25,206: 34 Focus requests from the marks' seed, 88 from the search; on, off and main byte-identical. |
| Off is main | holds | VERIFIED | off traces equal main's in all four cases I ran (ordinary seed, search, one-move case, finding 1's input); the diff changes nothing else on the off path; `check-defaults.py` gains two entries only. |
| No shutter for the sweeps | holds | VERIFIED (code) | `Sweep::poll` only sends Focus moves; frames are live view. A cut side's survey takes more RAWs (finding 1: about 74 more positions at w0 45, DERIVED). |
| Lens end not yet known: learnt and read | holds | VERIFIED | lane test, rerun. |
| "Generic: no constant of this lens" | lowered | ARGUED | `MAX_EXTENSIONS` is a count, but the 6,000-unit window (main) sets its reach in this lens's units; findings 2 and 3. |
| Stored sizes by kind (37.98, 26.37, 21.93 MB; 38.07, 29.19 MB) | holds | VERIFIED | `sizes.py`, written from the record's description, not the lane's code: equal to the byte; every `.straw` file's size equals its receipt (960, 83, 368, 368). |
| Tile priced from itself: 29,825,917,920 against 29,825,918,005 | holds, circular | VERIFIED | product reader (`the_night9_tile_reads_by_shutter` with `CLOSEUP_RUN`) passed. In-sample, so no evidence of accuracy. |
| Out of sample -0.3 % to +8.3 % | holds for the owner's exposure | VERIFIED | see "The size figure". |
| Off: 2 failures that pass alone | lowered | MEASURED | on my machine the off suite passed whole, twice: 1,962 passed, 0 failed; both tests passed alone 3 times each, off and on main. Not caused by the change. |
| Read once per finished run, client thread, not in snapshots | holds | VERIFIED (code) | `stored_by_model` on the client thread every 5 s; `by_shutter` read once and cached with the receipts' time; `#[serde(skip)]`. No new saved state (rule 56 not engaged). |
| Desktop not exercised | done here | MEASURED | real desktop against a stand-in host: findings 1 and the fix both shown (see "The real desktop"). |

## The cause (challenge 1)

The story fits the log. The first window at 62,000 is clamped at 63,487, so its low end is 57,487 and the moved
window ends at 60,487. The same arithmetic gives 60,400 and 59,918 for the other two runs. Night 9's failing sweep
kept 0 peaks at 60,299.5 and 60,487 yet judged the subject off its high end, so at least 3 % of the prominent
tiles, each with three such neighbours, were still rising at 60,487 (DERIVED). Whether that was weevil is not in
the record. With the fix on it lands in the range either way. On the rig, step 3 must look at it (below).

## The fix at its limits (challenge 2)

Each case ran through the product's `poll_pass` with the lane's simulated lens (my file
[review-tests.rs](closeup-cal-review/review-tests.rs), included only while testing; 6 passed).

| Input | Off (= main) | On |
| --- | --- | --- |
| whole-body 23,850 to 25,206, seeded and searched | Light; 34 and 88 requests | identical |
| 20,000 to 23,400 seeded at 25,000 (one move fits) | Light, 68 requests, 20,016 to 23,427 | Light, 67 requests, same range |
| 20,000 to 32,000 seeded at 26,000 (both sides) | not run | Light, 2 windows added, 100 requests |
| finding 1 (detail past the far end) | Light, 56,240 to 60,176 | Light, cut at 63,487 |
| finding 2 (held far end 60,000) | "move the lens past it" | cut at 60,000 |
| finding 3 (near end) | "move the lens past it" | cut at 1,509; survey refused by the host |
| deeper than four windows (lane test) | | fails with the words of before |

Not tested: a pass stopped during an added window (a new pass rebuilds `Pass` from default, so nothing carries
over: ARGUED); a host that answers late or refuses a move (unchanged `Sweep::poll` path); two places in one pass
(the only new path to a second place is the whole-travel search, reached only when nothing is kept, before any
window is added: ARGUED).

**Suggested fix for findings 1 and 2** (for the lane, not written here): name a lens end only when the kept range
reaches within a sweep spacing or two of it (detail continuous to the end), and only for an end the host met in
this connection or the sweep was stopped at; otherwise extend or fail as before.

## The size figure (challenge 5)

[sizes.py](closeup-cal-review/sizes.py) over the four stacks (read only), [sizes.json](closeup-cal-review/sizes.json).
Each target's own RAW mix priced from another stack's sizes by stops below its base:

| Source -> target | By kind | Mean of all RAWs | Before (lane's figure) |
| --- | --- | --- | --- |
| night 7 a -> tile | +8.3 % | +12.9 % | -43.5 % |
| tile -> night 7 a / b | -0.3 % / -0.5 % | -11.4 % / -11.6 % | -41.3 % |
| night 7 a <-> b (same session) | -0.2 % / +0.2 % | same | -34 % |
| arm (2 stops brighter by hand) -> tile / night 7 | +19.4 % / +21.4 % | +19.0 % / +5.4 % | |
| tile / night 7 -> arm | -16.2 % / -9.2 % | -16.0 % / -5.1 % | |

The honest out-of-sample error, from one subject and night to another at the owner's exposure, is -0.5 % to
+8.3 % (MEASURED, three independent pairs; the night 7 pair is one session and says little). Where the source's
base was exposed differently it is -16 % to +21 %, and by kind is then no better than one mean. The rest of
challenge 5 is findings 6 and 7. A format-1 source is scaled by the 0.96 factor; an uncompressed or unpaired
source prices every RAW at the old figure; another camera model is never read (ARGUED from the code).

## Off failures (challenge 6)

| Run (my target dirs, `--locked`, 4 jobs) | Result |
| --- | --- |
| branch, on (twice) | 1,962 passed, 0 failed, 63 ignored |
| branch, both switches `off` (twice) | 1,962 passed, 0 failed |
| main 740ddf815 (twice) | first: 1,945 passed, 1 failed (`photo_viewport::...a_pan_shows_prefetched_tiles...`, a timing test, run straight after the build); second: 1,946 passed |
| the two tests alone, branch off and main, 3 times each | 12 of 12 passed |

So the suite has load-sensitive tests on main too; the lane's two failures are of that kind. Counts include this
review's own tests (6 on the branch, 1 on main). Summary: [results/suites/summary.txt](closeup-cal-review/results/suites/summary.txt).

A trap for later reviewers, met here: two worktrees of this repository sharing one `CARGO_TARGET_DIR` reuse one
`strehl_ui-<hash>.exe`, and Cargo then reports the other tree's binary as fresh. My first suites ran main's binary
twice; they are discarded. Use one target dir per tree, or `cargo clean -p strehl-ui` after switching.

## The real desktop (challenge 7)

The demo host (`strehl-capture-headless --demo`) cannot play a sweep: its subject is in focus over 23 units and
the sweep samples every 187.5, so a window sees it at one position at most and the pass reads "nothing". So I wrote
a loopback stand-in for the host and the receiver, [fakehost.py](closeup-cal-review/fakehost.py): the lane's
simulated lens and 640 x 384 live view as JPEG, a lens that stops at 1,509 and 63,487, capture requests refused,
no plugs, no holds, no camera. [drive.py](closeup-cal-review/drive.py) builds scratch Capture settings, receiver
config and registry, starts the stand-in, starts my build of the branch through `rig-night/launch.py` (scratch
`LOCALAPPDATA`, `scratchguard.py` checks), sends `calibrate` through `scripts/strehl-control.py`, reads snapshots
and `plan-view`, then shuts the session down. Results: [results/desktop/](closeup-cal-review/results/desktop/).

| Run | Pass | Readout's In focus row (`plan-view`) | Focus requests |
| --- | --- | --- | --- |
| night 9 input, on | leaves the sweep (test pair next), 2 windows, 65 positions | 56,240 - 60,633 | 67 |
| night 9 input, off | failed: "The subject is still in focus at the sweep's far end, 60,487: move the lens past it and calibrate again" | 56,239 - 60,176 | 68 |
| subject past 63,487, on | `lens_cut` {high 63,487}, test pair next | 59,520 - 63,487, cut off at the lens's end of travel | 34 |
| subject past 63,487, off | failed: "... far end, 63,487: move the lens past it ..." | 59,520 - 63,131 | 68 |
| finding 1's input, on | `lens_cut` {high 63,487} | 56,240 - 63,487, cut off at the lens's end of travel | 67 |
| finding 1's input, off | test pair next | 56,239 - 60,176 | 68 |

The host saw only Focus moves and one `pixel_shift` (the test pair's single shot): no capture during any sweep
(VERIFIED from the stand-in's request log).

The plan strip with night 9's tile plan (120 planes, four-shot, 2.5 s, ladder 1/8 s and 1/80 s every second plane)
and the tile's own records registered as the newest run (copies of its four small JSON files, no RAW): on, the
strip reads "120 planes · 960 RAWs · 37 min · 29.8 GB"; off, "120 planes · 480 RAWs · 37 min · 14.9 GB" (MEASURED,
`plan-view`). Offscreen screenshots of the Depth step from the same build and settings (GPU lock held):
[on](closeup-cal-review/results/desktop/strip-on-plan.png) shows 29.8 GB at step 17 and 31.8 to 100.9 GB for
steps 16 to 5; [off](closeup-cal-review/results/desktop/strip-off-plan.png) 14.9 GB and 15.9 to 50.5 GB.

Not shown as pixels: the pass readout. An offscreen screenshot is a fresh process and cannot run a pass; its words
above come from the running session's `plan-view`. A trap for the root (on main too): the offscreen Capture
screenshot is "ready" before the first stored-run read, so a first shot showed the worst case in the DISK column
(161.7 GB on, 81.1 GB off). The stand-in holds its live view back 8 s to get the real figure.

## Rig run sheet (challenge 9)

The lane's sheet is safe as written but misses three checks. As I would run it (PC payload only):

1. Set-up as the lane's step 1; record `lens_travel` from the host's state.
2. Off control from 62,000: the night's words at 60,487 (pass: it reproduces).
3. On, from 62,000, 60,400 and the search. Pass: no failure, at most 33 + 3 x 32 positions, **`lens_cut`
   absent** (the subject is not at the lens's end); then move the lens to the range's high end and take a
   live-view screenshot: the sharp detail there is the weevil (if it is a pin, glint or fibre, finding 1 is real).
4. One full pass on from 62,000 through survey and compare. Pass: "Calibrated", In focus within two sharp widths
   of step 3, Accept sets Start and End around it.
5. Size: before the first short stack, record which run `capture.stored_raws` names (a stack, not the survey or
   a test pair). Pass: the strip counts 8 RAWs a plane on ladder planes; the second 8-plane stack's estimate
   within 3 % of stored; the first's within 10 % only if its source was a stack at the same base exposure.
6. Restore: plan, exposure and lens as found; test desktop closed; Heating hold released and Heat 21 read back;
   the camera's plug cut (never left on); short stacks moved off D:. Step 5 of the lane's sheet (the lens's end)
   only with a subject really sharp at 63,487.

## What was not checked

The rig. Rule 51 smoothness and timings (none allowed here): an integration smoothness run must cover the Capture
plan with a two-rung ladder plan open and a stored run read by shutter (every redraw prices the step table's rows
and reads two switches from the environment), and the readout during a sweep with three added windows. The lane's
mutation check was not rerun. Clippy and fmt were not rerun (no product code changed here).

## Commands

All from my worktree or a scratch worktree of main 740ddf815, `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`,
line-table debug info, NASM on PATH, one target dir per tree under `C:\strehl-scratch\impl\review-closeup-cal`.
"Compiling strehl-ui" was seen for each tree before its results were used.

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-ui closeup_review_tests -- --nocapture` (my file included by a `#[path]` module, not committed) | 0 | 6 passed; traces in [results/traces/](closeup-cal-review/results/traces/) |
| the same file's main twin on main ([review-main-tests.rs](closeup-cal-review/review-main-tests.rs)) | 0 | 1 passed; `*-main.txt` traces |
| `cargo test --locked -p strehl-ui closeup_pass_tests -- --include-ignored` with `CLOSEUP_RUN` = the tile (read only) | 0 | 12 passed |
| full suites, branch on and off twice each, main twice; the two tests alone | see above | |
| `cargo build --locked -p strehl-ui --bin strehl-ui`, copied to scratch as `Strehl.exe` | 0 | the desktop driven above |
| `python scripts/check-defaults.py` (branch) | 1 | 14 undeclared as on main, 363 found, both new switches declared |
| `python -I closeup-cal-review/sizes.py ...` over the four stacks (read only) | 0 | [sizes.json](closeup-cal-review/sizes.json) |
| `python -I closeup-cal-review/drive.py ...` eight runs | 0 | [results/desktop/](closeup-cal-review/results/desktop/) |

## Second pass (head 9fd9f93df, 2026-12-17)

The lane merged this review (e56838766) and answered it in one commit, 9fd9f93df (its record, section 10). I
reviewed `git diff e56838766 9fd9f93df` and ran what follows on my own build of 9fd9f93df (scratch target, 4 jobs,
"Compiling strehl-ui" seen). New inputs are in [second-pass-tests.rs](closeup-cal-review/second-pass-tests.rs),
included by a `#[path]` module only while testing; results in [results/second-pass/](closeup-cal-review/results/second-pass/).

**Verdict: fit to integrate at 9fd9f93df.** Every finding of the first pass is fixed or answered. What remains is
notes, listed below; none sends a request the host refuses on the default path.

| # | Point | Result | Label |
| --- | --- | --- | --- |
| 1 | F1's 375 | `end_reach` is `2 * spacing()`, and `spacing()` is computed from the constants `HALF_WINDOW` and `POSITIONS` (187.5), not read from the sweep. A window on a travel shorter than 6,000 units has a real spacing of 108, so 375 is then 3.5 spacings. At the threshold, `next_extending` names the end at 374 and 375 short and not at 376. Through the pass (band top moved, patch past the end), the switch falls between kept ranges 380 and 358 short: it is decided on the kept range, which carries the coarse-to-fine offset, not on the subject. | VERIFIED (test) |
| 1a | strays | A stray at 63,300 inside the travel: on, range 56,240 to 63,358; off and main, 56,240 to 60,176. A stray from 63,250 to past the end: on, the end is named, "56,240 - 63,487, to the lens's recorded end of travel". Both are the union keeping every coherent cluster (by design, note). The original F1 input: no end, 56,240 to 60,175, as main. | MEASURED (test, desktop) |
| 1b | sparse end | A subject that runs past the end with no kept tile in its last 375 units (bands 533 apart) gets no end named: Light, range ending 557 short, no word about the end at the sweep (main fails "still in focus at the far end"). The survey's Depth line then says the subject may go on (ARGUED). Note. | MEASURED (test) |
| 2 | F2's "met" | With the far end on record (the owner's rig) the windows never ask past it, so the wording is always "to the lens's recorded end of travel" and the Depth line "If the lens can focus further, move it past that end and calibrate again." That is shown in the real desktop on a true end (63,487): the advice invites a recalibration that cannot help, but it is conditional and Use still sets 63,487. Harmless; note. A stall once in this session self-corrects: the host lets the next move from the end go on, widens the end, and "met" is the true 63,487. Only a stall repeated on every ask (63,300 here) reads "met in this calibration: the lens cannot focus past it", which is then true of the lens as it stands. | MEASURED (test, desktop) |
| 3 | F3's mirror | Read against `session.rs` `within_travel` and `model.rs` `Plan::direction`, `prestart`, `positions`: the same rule (first position = Start; approach from `Start - direction * approach`; every position and the approach inside the recorded ends; direction up when End >= Start). `plan::startable` checked with the host's own `Plan` (deserialised) and `LensTravel::outside`, both directions, approach 128 and 300, marks at either end: 12 of 12 accepted. | VERIFIED (test) |
| 3a | unfenced | Measured-step offer's Use (`capture-station.rs:2314`, option off by default): its bounds are not fenced, and `step_plan::ends` (`capture-step-plan.rs:419`) widens End by `past` with no clamp to the travel, so a cut at the far end would give an End past 63,487. The host then refuses at Start with "Focus ... is past the lens's far end: move the mark inside the lens's travel". Note (off by default; refused with a clear sentence, nothing moves). Review card on a downward plan cut at the far end: the comparison keeps naming Start 128 units apart and Accept all fences it again; cosmetic, nothing refused. Note. | ARGUED (code) |
| 4 | N2 | `stored_by_model` runs on the client's thread every 5 s (`capture-client.rs` run loop, `history_due`); each finished run's sizes are read once and cached with its receipts' time (manifest, receipts, journal), at most 8 stacks a camera. Pricing (`expected_stack_bytes`) runs on the UI thread per step-table row and redraw but reads no file. The registry is the one named by the desktop's own Capture settings; under `launch.py` that and `LOCALAPPDATA` are scratch (my runs read only the scratch registry). No rule 51 file read per frame. | VERIFIED (code, desktop) |
| 5 | off = main | My traces on 9fd9f93df against main's from the first pass: off identical in all four cases; on identical to off for the ordinary subject seeded (34 requests) and searched (88). Full suite default: 1,969 passed, 0 failed, 63 ignored, exit 0 (1,964 + my 5); both switches `off`: 1,969 passed, exit 0. All `closeup` tests: 24 passed, 1 ignored. | MEASURED |
| 6 | F4 words | The four documents match the code, with two small imprecisions: `desktop-control.md` says an end is named "when the kept range itself reaches it" (the code: within 375 units); `native-capture.md` quotes this review's -0.5 % to +8.3 %, measured with the first rule (newest run only), which gives the same figures for single-source pairs. Note. | VERIFIED (read) |
| 7 | outside the findings | `PassView.lens_cut`, the snapshot's `lens_cut` sides now `{at, met}`; `survey_reach` applies to every survey with the switch on, but it moves only positions below near + approach, which the host refused anyway; the review's tests became product tests (`capture-closeup-review-tests.rs`); the lane edited this review's `fakehost.py` (a `stale` scenario with `keep_inside`), which I used and checked. Nothing else. | VERIFIED (diff) |

**The real desktop** (my build of 9fd9f93df through `launch.py`, the stand-in host, `calibrate`; records in
[results/second-pass/desktop/](closeup-cal-review/results/second-pass/desktop/)):

| Input | On | Off |
| --- | --- | --- |
| F1 (patch past the end) | no `lens_cut`, "56,240 - 60,175", 65 bars | "56,239 - 60,176" |
| F2 (far end recorded at 60,000, real 63,487) | `lens_cut` {60,000, met false}, "56,243 - 60,000, to the lens's recorded end of travel" | failed: "still in focus at the sweep's far end, 60,000: move the lens past it" |
| subject past the true end 63,487 (on record) | {63,487, met false}, "59,520 - 63,487, to the lens's recorded end of travel" | |
| night 9's input | "56,240 - 60,633", no `lens_cut` | |
| strip, night 9's tile plan | "120 planes · 960 RAWs · 37 min · 29.8 GB" | "120 planes · 480 RAWs · 37 min · 14.9 GB" |

Only focus moves and one `pixel_shift` reached the host in the pass runs (no capture).

**What an integration smoothness run must cover:** Capture's Depth step with a two-rung ladder plan and eight
stored stacks with sizes (the step table prices every row from them on each redraw); the readout and rail during a
sweep grown by three windows (65 to 129 bars); the first history read after start-up with a full registry (up to
eight journals read once on the client thread).

**Not checked:** the rig; timings; the measured-step offer and the review card with a lens end in the real desktop
(argued from code); clippy and fmt (no product code changed here); the lane's mutation check.

## Third pass (round 3, acd54dfe8, 2026-12-17)

The lane's round 3 (`git diff 9fd9f93df acd54dfe8`, its record section 11) after rig day 10. Merged into this branch
(ac0acdde5). Product changes are in `capture-client.rs` (size samples, a registry reader thread) and
`capture-plan.rs` (`sample_at_stops`, `host_bound`, `expected_stack_bytes`; no worst-case fallback with the switch
on). Built in scratch (4 jobs, "Compiling strehl-ui" seen); candidate 18 (9fd9f93df) built in its own worktree and
target for the thread comparison. No request to the rig, its host or the owner's receiver; the owner's registry and
`D:\StrehlCaptures` were read as files, metadata only. Files: [third-pass/](closeup-cal-review/third-pass/).

**Verdict: fit to integrate, with the size figure read as an estimate good to about -45 % to +75 %.** The new rule
is clearly better than main's on the owner's real registry (half the median error, no bias, 7 of 12 within 10 %
against none), but its tails are as wide as main's, and it reads high on a single-exposure sample and low when the
plan's base stores more than the sample's. Nothing found here sends a request the host refuses.

### A. Both rules on real registries (my code: [backtest.py](closeup-cal-review/third-pass/backtest.py))

Each finished `plan` stack, planned as shot (its own RAW count at each shutter), priced from the runs that existed
before it: off = main's `expected_per_raw` x base RAWs from the newest run of any kind; on = round 3's newest size
sample at the same ISO, by stops below its base, x 1.05 past its darkest. No host clamp (the bound of the time is not
recorded). MEASURED, [backtest.json](closeup-cal-review/third-pass/backtest.json):

| Registry | Rule | Targets priced | Median ratio | Median error | Within 10 % | Within 25 % | Range |
| --- | --- | --- | --- | --- | --- | --- | --- |
| owner (registry + `D:\StrehlCaptures`, 155 runs, ISO 100 stacks) | off (main) | 13 of 13 | 0.74 | 26 % | 0 | 6 | -71 % to -12 % |
| | on (round 3) | 12 of 13 | 1.04 | 10 % | 7 | 10 | -43 % to +73 % |
| mixed (`registry8`, 8 runs, ISO 100 / 800 / 3200) | off | 4 of 5 | 0.83 | 59 % | 0 | 1 | -64 % to +28 % |
| | on | 2 of 5 | 1.70 / 0.84 | | 0 | 1 | -16 % to +70 % |

- Main reads low because it counts only the base groups' RAWs; that alone is the 0.74. The new rule's centre is right.
- Its tails come from the base: base frames stored 28.9 to 61.7 MB a RAW across the owner's ISO 100 stacks, so the
  newest stack's base can be half or twice the next one's. Its worst (+73 %) priced a 952-RAW stack from a 76-RAW
  stack at 57 MB a RAW.
- Main's real source was often a run that no longer exists (1,494 registry entries, 155 folders left; surveys and
  test shots deleted), so main here is priced from surviving runs only, which flatters it.
- The rig's day 10 plans (lane's figures, not mine): on reads 131.8 GB against about 92 to 100 (+32 % to +43 %) and
  2.8 GB against 1.94 / 1.99 (+41 % to +44 %).

### B. The unseen-exposure rule

| Case | Way it reads | Fact |
| --- | --- | --- |
| (i) plan base longer (or brighter) than the sample's | **low**; the 1.05 never applies to the base | the rule is relative: the plan's base is priced at the sample's base whatever its shutter. Failing input from the owner's registry: `stack-1796590004308` (base 0.5 s, 58.6 MB a RAW) priced from `stack-1796555766941` (base 0.4 s, 28.9 MB): 21.8 GB against 38.5 GB stored, **-43 %** (MEASURED). |
| (ii) rung shorter than anything stored | high | held at the darkest stored x 1.05; darker RAWs store smaller (tile: 38.0 / 26.4 / 21.9 MB). |
| (iii) single-exposure sample, ladder plan | high | every rung at the base x 1.05. Night 9's tile priced from a 36-RAW single-exposure stack (51.6 MB a RAW): 50.8 GB against 29.8, **+70 %** (MEASURED, mixed registry). |

### C. Eligibility (`size_sample`, my synthetic run folders, [third-pass-tests.rs](closeup-cal-review/third-pass/third-pass-tests.rs))

Refused (VERIFIED): proof plane and test shot (`test`), survey, aperture arm (`positions`), a run in flight (no
`result.json`), two ISOs, 7 RAWs, receipts that do not pair, an older host's manifest without `capture_kind`.
Another ISO and another camera are kept as samples and filtered where the price is made (by ISO and model; the
model by reading). **Slips through: a plan stack stopped early with `result.json` and 8 or more RAWs** (accepted
with 8). Its sizes are real; but a stack stopped after two plane groups is a single-exposure sample, so the next
ladder plan reads high as in B(iii). A stack with retakes pairs and is kept; its sizes are real. Note.

### D. The clamp and the blank

- Host bound absent (`storage_frame_bytes` none: an older host, or no plan marked): no clamp. Present: the figure is
  `min(expected, bound)` with no word; my test shows expected 2.64 GB shown as exactly the bound, 2.01 GB (VERIFIED).
  The bound counts the first group at the camera's limit and 512 MiB headroom, so it bites only on short plans or a
  sample far above the host's history. Note: when it bites the strip shows the host's bound as "expected".
- Receiver down: `expected_stack_bytes` is `None`, so the DISK column, the strip and the review card show no
  figure; the footer still shows the host's own "needs up to" (the admission, as intended). No desktop worst case
  remains with the switch on (`step_row` and `review_card` have no fallback; VERIFIED by reading; the lane's
  receiver-down desktop run shows "351 planes · 2812 RAWs · 251 min" with no GB). The preflight blocker's own worst
  case for a host that reports no requirement is unchanged and is admission, not the estimate.

### E. The reader thread

- Start and stop: one `capture-stored` thread a connection; it holds only a weak handle to the snapshot and ends on
  its next cycle after the snapshot is dropped (up to 5 s plus one read). It takes no hold lock; a window close and
  the hold-close release do not wait for it, and process exit ends it (ARGUED from code). Staleness: a stack that
  finishes is read on the next 5 s cycle. A registry that changes or fails to read keeps the last good lists.
- Rule 51 in miniature, MEASURED (indicative; debug builds; host load idle, cpu 2 to 10 %), a slow registry of 32
  finished stacks with 40 MB journals ([slowreg.py](closeup-cal-review/third-pass/slowreg.py),
  [gaps.py](closeup-cal-review/third-pass/gaps.py)), the stand-in host logging every state read for 75 s:

| Build | Longest gap between state reads | Next longest |
| --- | --- | --- |
| candidate 18 (9fd9f93df), on, twice | **2.29 s and 2.24 s**, at the first registry read | 0.30 s |
| round 3, on | 0.42 s | 0.31 s |
| round 3, off (main's reading) | 0.35 s | 0.30 s |

- So the first cut stalls the client thread, which feeds the hold agent, for seconds on a big registry; round 3 does
  not. But candidate 18 read at most 8 journals (each capped at 64 MiB), so the stall is bounded at a few seconds,
  not the 41 s the host waited. I did not run the real headless host with a hold, and could not make the first cut
  lose a hold request. Rig day 10's (2) stays UNVERIFIED; this read is an unlikely cause (ARGUED).

### F. The hold account

- Desktop: `start_pass` calls `stand_for_calibration` before the first sweep, every pass (VERIFIED, code).
- Host: a desktop hold waits `timeout_s x 2 + 15` s for the desktop's answer (`hold.rs` `desktop_wait`); 41 s fits a
  heating hold with `timeout_s` 13 (DERIVED; the default 20 gives 55 s). The owner's `holds.json` was not read.
- Day 10's log (`d3log-1203-1206.txt`) starts at 12:03:02 mid-sweep with no hold row until 12:03:30, when the row
  appears as "failed: the desktop did not answer in time": a request made at the pass's start, 12:02:49, fits
  exactly. The next pass (moves from 12:04:12) logs the hold program's `hold` at 12:04:18, during its sweep, well
  before its test pair (light warm at 12:05:25). **The lane's account fits; "took the stand at the test stage" does
  not.** The 12:02:49 start itself is outside the log I have (DERIVED from the lane's record).

### G. The words (cal-A5)

- VERIFIED from `cal-A5.json`: the survey's first frame (56,169) holds 15 subject tiles in focus and the last
  (62,109) holds 5; `tiles_needed` is 4, so both ends "reach". The survey ran every 45 units (the seeded sharp
  depth) while it measured a width of 126: its margins are 3 x 45 below the sweep's 56,304 and 2 x 45 above its
  62,005, exactly the grid. The lane's reading holds.
- How far the subject goes past Start and End (DERIVED from that survey's per-tile focus map only, 3,813 tiles):
  - **Below Start 56,169:** 7 tiles peak at the first frame itself (their focus is at 56,169 or lower), and the
    density falls 20, 9, 6 tiles per 45 units toward it. The sparse detail goes on about 45 to 90 units past
    Start: **0.4 to 0.7 sharp depths** of 126.
  - **Above End 62,109:** 1 tile peaks at the last frame and none lies in 62,065 to 62,109; dense detail ends near
    62,065. **End is already about 45 units (0.35 sharp depth) past the subject**; at most a stray tile goes on.

### H. Off is main

My request traces on acd54dfe8, switches off, against main's from the first pass: identical in all four cases; on
identical to off for the ordinary subject seeded and searched. The strip with both switches off reads "120 planes ·
480 RAWs · 37 min · 14.9 GB", word for word main's; `step_row`, `strip_summary` and `review_card` keep main's code
off (VERIFIED, diff). Full strehl-ui: 1,966 passed, 0 failed, 63 ignored, exit 0 (the lane's 1,964 and my 2), on and
with both switches off.

### Findings of the third pass

1. Note, should be said in the docs: the estimate's real spread on the owner's registry is -43 % to +73 % (median
   10 %); it follows the newest stack's base size, which varies twofold between subjects.
2. Note: an unseen brighter base reads low (B(i), -43 % measured); the margin covers rungs only.
3. Note: a plan stack stopped early with `result.json` becomes the sample (C).
4. Note: the clamp replaces the expected figure by the host's bound without a word (D).
5. Note: candidate 18's registry read stalled the client thread 2.3 s on a big registry; round 3 removes it. Not the
   41 s of day 10.

Not checked: the rig; the real headless host with a hold; release-build timings; the measured-step offer and the
review card with the new figure in the real desktop beyond the strip; the lane's mutation check; clippy and fmt (no
product code changed here).

## Fourth pass: rig day 10's lost requests, on scratch (2026-12-17, 15:08 to 16:15)

The question: were day 10's lost requests (A2 no hold row, A3a hold failed after 41 s, C1a no focus move and
"The lens did not reach its position" at +40 s), all on candidate 18's first cut within about 10 s of a test
desktop's start, caused by the first cut reading the stored-runs registry on the capture client thread?

**Set-up.** The real `strehl-capture-headless --demo` (built here, scratch port), one desktop hold, Heating, run by
the test desktop through the hold fixture (a state file; no thermostat, no pairing file), the host's wait set as the
rig's (`timeout_s` 13, 41 s). The three packages, copied to scratch and checked by SHA-256 before use: first cut
5ede2d70...0b27d9, second cut 876946e8...74c9bc, candidate 17 a9487916...8acb00 (all equal to the given hashes).
Each test desktop started only through `rig-night/launch.py` (scratch settings with `holds.json` beside them,
library, LOCALAPPDATA). The registry: 32 finished `plan` runs with 62 MB journals that never pair, so the first cut
reads all 32 journals, its caps ([slowreg.py](closeup-cal-review/third-pass/slowreg.py) `nopair`), 2.0 GB. Driver:
[hold-drive.py](closeup-cal-review/fourth-pass/hold-drive.py); results in
[fourth-pass/](closeup-cal-review/fourth-pass/). Host idle (cpu 0 to 10 %), owner away. Timings indicative.

**Result: the lost focus move is reproduced on all three builds; a refused pass with no hold row on the first cut only; the 41 s hold failure on none.**

| Pass started (after launch) | First cut | Second cut | Candidate 17 |
| --- | --- | --- | --- |
| at once (+0.9 to 1.1 s), 2 runs each | 2 of 2 lost the first move, failed at +40 s | 2 of 2 | 2 of 2 |
| +3 s, 2 runs each | moved at +1.0 s, 0 lost | 0 lost | 0 lost |
| +6 s, 2 runs each | 0 lost | 0 lost | 0 lost |
| +10 s, 2 runs each | 2 of 2 lost | 2 of 2 | 2 of 2 |
| hold request, all 24 runs | held, 0 lost | held, 0 lost | held, 0 lost |

Controls (same set-up): candidate 17 and the first cut with an EMPTY registry lose the move at +10 s too (2 of 2) and
not at +3 s or +6 s (0 of 2), so the +10 s loss is not the registry; without any hold (no `HoldStand`), candidate 17
moved at +1.3 s. The first cut's start-up read stalled the client thread 1.55 s at its caps (32 runs, 62 MB
journals; candidate 17 0.24 s), MEASURED with the stand-in host's state-read gaps.

**Where the first cut does differ: a lens move just before the pass** (as A2 and A3a had one). The move is sent
through the desktop at +2.9 s, then `calibrate` at +3.4 s (and at +6.4 s):

| Lens move, then the pass | First cut | Second cut | Candidate 17 |
| --- | --- | --- | --- |
| pass at +3.4 s | **4 of 4: `calibrate` refused "The camera is not ready"; no pass, no hold row** | 0 of 3 | 0 of 4 |
| pass at +6.4 s | 1 of 1: the pass ran, held, lost its first move, failed at +40 s | | 0 of 1 |

The move itself always reached the host. While the first cut's client thread is busy, that move stays `pending`,
and `start_pass` refuses to start while anything is pending (`!s.pending` in its "camera is not ready" check); a
later pass starts but its first move meets the same refusal. So a request made during the read is not lost
itself: it holds the client's single request slot, and the requests that follow it are refused. That is what turns
the first cut's start-up read into lost passes, and it fits A2 (no hold row at all) if its `calibrate` was refused
the same way. Why the first cut's client thread was still busy 3 to 6 s after launch here, when its read measured
1.55 s against the stand-in host, is not settled (DERIVED from the refusals only).

**Why the move is lost and not late** (VERIFIED from code, all three builds):
1. `Connection::send` (`capture-client.rs`) refuses any request while the previous one is pending: "Wait for the
   previous control request". `pending` is cleared only when the capture client thread has posted that request.
2. A pass sends `HoldStand` at its start (`stand_for_calibration` in `start_pass`). The host answers it at once and
   applies the stand on its own thread (`hold.rs` `stand`), so the request is pending only until the client thread
   has posted it.
3. When the camera is already at the lens's preferred aperture (or has none, as here), the pass goes straight to
   the sweep. The sweep's first move is `Step::Move` -> `command(Focus)`. A refused request is only written to the
   workspace's error field; the sweep has already set its phase to "approach sent" and never sends it again.
4. `waiting_move` then waits for a lens that never moves, and fails at 40 s: "The lens did not reach its position".
   That is C1a to the second (hold on at +6 s, no move, failed at +40 s).
5. The aperture step, when it runs, waits for `idle` before sending, so it is not lost the same way; that is why most
   rig passes (and the +3 s and +6 s runs here) moved.

So any work that keeps the client thread from posting the stand before the next frame loses the sweep's first move:
a request made then is dropped, not delayed. Here it was the client thread's own start-up and its 5 s history cycle
(the pass at +10 s met it on every build; see the controls). On the rig, the first cut's start-up registry read was
one more such delay, which fits the three losses all falling within about 10 s of the first cut's start; but the
second cut and candidate 17 lose the move just the same when the timing meets it.

**The lost hold (A2, A3a): not reproduced; cause UNVERIFIED.** In all 24 runs the stand was held within 0.7 to 2.3 s,
on every build, early or late, with the slow registry. The first cut's registry read stalled the client thread
1.55 s at its caps (32 runs, 62 MB journals; MEASURED with the stand-in host, release package); candidate 17 0.24 s.
That is far from the host's 41 s wait, and the host applies a stand on its own thread. A2's "no hold row at all"
would follow if `HoldStand` itself were refused by `send` because another request was still pending (the rig had
moved the lens through the desktop just before): with a move just before the pass the first cut refused `calibrate` 4 times of 4 ("The camera is not ready"), which leaves no hold row, see above. A3a's 41 s needs the desktop's hold agent not to
answer for 41 s, which nothing here produced.

**Suggested fix (for the lane; not written here):** the sweep (and the search) should resend a move that `send`
refused, or wait for `!pending` before its first move as the aperture step waits for `idle`.

### Block B of rig day 10, re-measured from the kept stacks (read only)

[day10_blockb.py](closeup-cal-review/fourth-pass/day10_blockb.py) over the six stacks in
`C:\strehl-scratch\impl\rig\caps\day10\` (records only: manifest, journal, receipts) and the rig lane's
`thermostat.jsonl` and `d3log.txt` on main. MEASURED:

1. **Holds.** First hold-on 12:25:42.6 (the journal's `held_at`; the hold program confirmed at 12:25:48). Cap release:
   the program's `release` at 13:55:52, the host's `released_at` 13:55:56.1, `ended` "cap"; the row read "releasing"
   at 13:55:51 and "released" at 13:55:57. The thermostat log reads target 15 at 13:55:47 and Heat 21 (target 21,
   state on) at 13:55:55, 12.4 s after 13:55:42.6. **Confirmed.**
2. **The stack in flight** (`stack-1797543597643`, 70 planes): `hold_marked` {from_plane 54, reason "cap"} at
   13:55:58; `finished` complete, 70 of 70 (70 `focus_complete`, 560 RAWs paired). A reader sees, in order: the kept
   hold adopted (settle_left 0), the mark from plane 54, then at the end `hold_released` ended "cap" with its
   released time 13:55:56 and `holds` held false. **Confirmed.**
3. **The next Start** (`stack-1797544874471`): a new `held_at` (14:01:14.6), not adopted, `holds_settled` 907.8 s after
   it (900 s settle and the start). **Confirmed.**
4. **Sizes.** 2.5 s: 36.8 MB on the first stack (36.5 to 37.7), 37.9 to 38.0 MB on the other five; 1/8 s 26.0 to
   26.6 MB; 1/80 s 21.8 to 22.1 MB. Totals 1.942, 1.992, 1.992, 1.994, 17.445, 1.994 GB. **Confirmed**, with the first
   stack's base at 36.8 MB, just under the stated 37 to 38.

**May day 10's stacks be deleted?** For everything this review checked, yes: only their small records were used
(manifest, journal, receipts, result), and every block B claim is re-measured. Keep those records (a few MB) if the
size samples are to be re-measured later; nothing here needs the RAWs. Whether a picture lane still wants them is
not known to me.
