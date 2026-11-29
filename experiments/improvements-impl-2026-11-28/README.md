# Improvements implementation, 2026-11-28

The owner asked for the survey's short list
([the survey](../../docs/proposals/2026-11-improvement-opportunities.md), section 1) to be
built "in the order you think best", with the rig available and performance timings held
while they might be gaming. This is the record: what changed, what each change rests on,
and what is still owed. Labels as in `AGENTS.md`. Author-run throughout; nothing here has
had independent review.

## Identities

- Repository: `ba03d60e4` plus the commits that carry this folder.
- Pi controller under test: `strehl-capture-headless` sha256 `8afbb6f6…7e57`
  (cross-built from the working tree, `experiments/capture-implementation-2026-11-20/build-pi.sh`);
  the bridge `strehl-sony-ptp` is unchanged (`a28a2932…6da3`, as installed before).
  Deployed with `rig/deploy.py` (backup and automatic rollback; the 11-20 script with this
  folder's names). Backups on the Pi: `/root/strehl-before-impl-1795902940` (the build in
  service before this work) and `/root/strehl-before-impl-1795903062`.
- Desktop under test: `target/release/strehl-ui.exe` from the working tree, run headless by
  `rig/desk.py` with `LOCALAPPDATA` pointed at a scratch folder holding a copy of the
  capture settings, so the owner's catalog, lens memory and engine cache were not written.
  The owner's installed desktop was not changed.
- Rig: A7CR, FE 100mm F2.8 Macro GM OSS + 2x converter, KL 1500, the re-staged dragonfly
  wing (in focus about 56,800 to 59,900).

## What changed

| Item | Change | Where |
| --- | --- | --- |
| W1 look, not remember | A pass seeded from memory (the marks, the plan, the subject's last range) holds the live frame at the lens's own position against its window; when many more tiles are sharper there, it sweeps there instead. "Moved since connect" is now any move, not "position differs". | `capture-sweep.rs` `here_against`; `capture-workspace.rs` `start_pass`, `poll_pass` |
| W13 search the whole travel | A search of the lens's travel, 1,200 units apart, picks the position most tiles are sharpest at; run when the sweep finds nothing, and on "Search the whole travel" (plan column, `search_whole_travel` control). A sweep reads a lens that stopped at an end of its travel where it stands. | `capture-sweep.rs` `travel_positions`, `search_best`; `capture-measure.rs` `Stage::Search` |
| W2 stale marks | Two causes, both fixed. (1) The fill kept the marks whole when the survey reached an end (no suggestion on that side); now a mark already beyond the measured end stays, otherwise the measured end is used. (2) The fill's mark moves were sent only from the Capture station's paint: headless, or with the owner on another station, they timed out and the old marks stayed. Start is also blocked when a finished calibration measured the subject where the marks do not reach ("use the measured range"), or when the lens stands more than a sweep half-window outside the marks ("go to the marks and look"). | `capture-measure.rs` `measured_bounds`, `fill`; `capture-workspace.rs` `poll_tools`; `capture-preflight.rs` `marks_blocker` |
| W3, H18 stop | Stopping a pass in its survey stops the survey on the host (it went on for 34 frames) and sets four-shot again (the restore was cleared by the test pair's end). A four-shot camera a stopped pass left single-shot is still a four-shot camera to the next pass. | `capture-workspace.rs` `stop_calibration`, `start_survey`, `four_owed` |
| U2 | Start is blocked during the one-button pass and its proof plane; Start by key is Ctrl+Enter (bare Enter started a capture). | `capture-preflight.rs`; `capture-station.rs` |
| W8b | Calibration surveys are journalled as `capture_kind: "survey"` (host capability `survey_kind`); every desktop treats them as not a stack. | `strehl-capture` `PositionsKind::Survey`; `capture-client.rs` `not_a_stack_kind` |
| H10 | The host keeps where the lens stood when the camera went off (`lens-position.json`) and returns it there, through a move from below, at Connect and at camera power-on; the state says `lens_restored`. | `worker.rs` `remember_lens`, `restore_lens` |
| C5 | A run that took highlight groups leaves the camera at its base shutter on every exit. | `worker.rs` `capture` |
| H1, H2 | A shutter change no longer waits for the upload queue; a highlight group pre-moves the lens to the next plane as a base group does. | `transfer.rs` `set_exposure`; `worker.rs` `highlight_group` |
| H22b | The worker carries out the command it was sent, not the one matching a shared revision. Hardening only: see below. | `worker.rs` `pending_revision` |
| U1, U3, U4, U7, U9, U10 | Start time in the past; Stack lenses without evidence drawn disabled and keys 1-2 in the hint; the dead compare control removed; the check count counts measured checks; export history cells cut to their columns; offline Calibrate note; AVIF export tiles show their version; stale words (welcome placard, "the weevil", "Projects", "Edit", the LAN placeholder, the subject-page scale tip, the engine room's hints, the Preferences note). | the files named in the commit |
| Q29, Q2 (Checks) | "Four-shot planes": planes from four shots and from one, by the engine's reason, read from the render log's demotion lines. "Alignment": the held-out error marked against the engine's own 4 px usable line. | `pipeline.rs`; `app-station-stack.rs` |
| T3 | The CLI test that left a folder in the tree on every run now writes to the temp directory and keeps it only on failure. The 129 ignored leftovers were deleted; the 47 tracked evidence folders were not touched. | `experiments/m194f-production-bridge/independent-reader-controls.rs` |

## Evidence

Unit tests (author-written; each new gate was run against the old code where cheap):

- `strehl-capture`: 87 passed. New: a state change between `send` and the worker does not
  drop the command (fails against the old check with "That command used an older
  state"); a connect returns the lens and a manual move keeps the new position; a survey
  run is journalled as a survey and never held for a check.
- `strehl-ui`: 1,600 passed, 56 ignored (as before). New: the whole-travel search, the
  lens's own frame against a sweep in the wrong place, the marks blockers, the pass and
  proof blocking Start, the measured bounds against held marks (the rig's case), the
  background mark move (fails without the fix), a disabled segment, a start time before
  now, the four-shot and alignment rows, the demotion lines.

Rig checks (`rig/host-checks.jsonl`, `rig/desk-*.jsonl`), MEASURED, one evening, one subject:

| Check | Result |
| --- | --- |
| H10 restore | Camera off at 58,000 and on again: woke at 51,048, returned to 58,000, ready 8.9 s after power-on. |
| H22b | 40 sequential focus commands with live view running: 0 dropped on the new build and 0 on the old (rolled back for the control). Two clients sending at once from one state, 20 trials: one 200 and one 409 every time. The drops seen on 2026-11-27 and 2026-11-28 are therefore not explained by the host's revision check; the change stays as hardening and the cause is open (likely on a client). |
| W1 | Marks at the previous staging's 32,332 to 33,169, lens on the wing at 58,000: the pass found 478 tiles sharper at the lens than anywhere in the marks' window (61 the other way), swept there and found the wing at 56,895 to 59,791 (the survey's good pass of 2026-11-28: 56,801 to 59,793). |
| W13 | Lens at 30,000 (where the plain sweep found backdrop dust on 2026-11-28): the search took 53 positions in 63 s, found the wing near 57,539, and the pass completed. |
| W2 | Before the fixes the host kept 32,332 to 33,169 after both passes (the survey reached its far end, and the mark move never went out headless). After: the host's marks were 56,791 to 59,903 at the end of the pass. |
| W3, H18 | Stop during the survey: the host's survey ended 2.2 s later (5 of 80 frames), four-shot set again within the same 2.2 s; the stopped survey's RAWs were deleted. |
| W8b | The kept survey's manifest reads `capture_kind: "survey"`; the desktop did not follow it. |
| H1, H2, C5 | Six four-shot planes, highlight groups every second plane: complete; base shutter after the run equals before. Exposure changes 0.18 to 0.35 s (median 0.28 s; 0.83 s in the 2026-11-28 stack's journal). Provisional: host load not controlled, no same-day control on the old build. |

## Second batch

| Item | Change | Evidence |
| --- | --- | --- |
| O1 depth map | `STREHL_DEPTH_MAP=on` (default off, declared in `scripts/check-defaults.py`) writes the depth map a restored render already measures beside the output: `<stem>.depth.tif` (focus in frames and peak contrast, 32-bit float pages, 8 plane px cells) and `<stem>.depth.json` (cells, domain, the frames). Nothing in the render reads it. | Unit test; MEASURED on the 2026-11-28 wing (216 planes, this build, private cache): 594 x 396 cells, 92 % with a focus peak, focus at frames 18 / 66 / 172 (5 / 50 / 95 %), the median focus moving down the frame with the wing's tilt. |
| Q42 | `strehl stack` on a folder whose manifest says four shots, without `STREHL_PIXEL_SHIFT`, prints "pixel shift : NOT ASSEMBLED …" before folding every RAW. | Unit test on the manifest decision. |
| T2 harness | `scripts/second-subject.py`: a switch against the default on a named stack, GPU and/or CPU fold, full and odd/even renders per arm with a private cache per arm, the flat-ground control first (refuses the comparison when plain ground reads signal), the half-stack instrument per band, wall times with the machine's load sampled before each render, TIFFs deleted after. | Smoke run on an 11-plane four-shot stack with the gate floor halved: runs end to end; the control refused (that stack fills the frame: its darkest tiles hold texture, S/N 261 in the coarsest band), as it should. Not yet run on a stack with plain ground. |
| U12 | The calibration's progress line names its stages (Sweep, Light, Test, Survey, Return); the idle note says 8 to 10 minutes (today's passes: 457 to 550 s). | Compiles; not screenshotted. |
| Not built | Q3 (the lateral-colour preview's stride is a documented byte-stability choice; changing it moves every four-shot render's refinement, so it waits for the harness). Q41 (the decoder carries ISO but not the shutter, and the host already refuses any exposure change inside a run). Q26 and N11 (folding a group's members as separate frames changes the fold's one-frame-per-plane structure: an engine project, not started). | |

## Third batch

| Item | Change | Evidence |
| --- | --- | --- |
| H24, H25, H30, H31 (commit 54b03cae7, built by a delegated agent, reviewed and rig-checked here) | `aperture` command (written to 0x5007, read back, refused mid-run and off the camera's list); sixteen-shot selectable but refused at capture until the engine assembles it; file type, compression and drive mode set at connect and put back at disconnect, by name when refused; `GET /api/camera-properties`, the camera's whole property list. | Linux cross-build of controller and bridge compiles. MEASURED on the rig (`rig/driver-checks.py`): f/8 then f/5.6, each read back ("Aperture f/8"); f/12 refused with 409; sixteen selected and read back, a test capture then refused with the sixteen-shot message before any exposure (no new sequence, nothing uncertain), four-shot set back; the dump returned 428 properties in under a second (the census: 428), 401 without the key; one four-shot test plane afterwards complete with 4 RAWs (deleted). The connect-time settings were not exercised: the body already had the required values, and changing them needs hands on the camera. |
| T1 | CI runs the core library (825 tests) and the capture host suite on Windows and Linux, the capture host's fmt and clippy on Linux, and builds the 40 CLI examples on Linux. Four examples that stopped compiling build again (a stub for the gather's highlight-fusion field; the `shoulder` field in one pilot, `None` as before it existed). `receiver.rs` formatted (formatting only). | Locally: core 825 passed; capture 97 passed, clippy clean, `cargo fmt -p strehl-capture --check` clean; `cargo build -p strehl-cli --examples` clean. The workflow parses; not yet run on GitHub. |

## Fourth batch (continued the same evening)

| Item | Change | Evidence |
| --- | --- | --- |
| T4 (`1a54b6c5d`, delegated, report reviewed here) | All 219 runtime switches declared in `scripts/check-defaults.py` with the code line behind each default; the script now fails only on `STREHL_RESTORE`, which its own note keeps open. Five switches that silently took a typo as their default (FINISH_CHECK, DEVICE_FINISH, GPU_PREP, FOLD_TRACE, RESTORE_DEVICE) refuse an unknown value; nine research knobs in `pyramid.rs` that panicked are checked once after argument parsing and end the CLI with an error. | Author-run: core 826 passed; the five parsers' tests pass; `STREHL_HULL=perlevel` exits 1 with the knob's message. Every value accepted before chooses the same arm (read, not rendered). |
| Q40, U23 | Checks gain the lateral-colour refinement (measured and applied, reused, or not applied and why) and the field of view (whole, scaled, cropped, or may be black). The agent snapshot carries every row as `diagnostics.checks` with its mark. No receipt file: the saved `render.log` is replayed into the same rows for a reopened render, so a second format would only duplicate it. | Tests for each engine outcome line. VERIFIED offscreen on the 2026-11-26 dragonfly reopened from its log: "Measured on this stack and applied", "Field of view scaled to 0.9862 … (1.4 % of the width dropped)". |
| U29 | A reopened render's Activity shows the saved log's summary (build, frames, alignment, fold device, decoding, file reads, archive checks, four-shot journal, highlights, fold, collapse and write, total: the last full pass, not the colour preview's) with Copy and Open log (a log over 64 MB is shown in its folder instead). | Test on the dragonfly's lines; VERIFIED offscreen on the same render. |
| U55 | The window opens where it was closed (position, size, maximised), unless that place is on no connected display (MonitorFromRect) or the launch asks for a size; saved with the preferences or on exit, not per frame of a drag. Zoom per station is not kept. | Tests for sanitising and for a place on no display. Not exercised in a real window (it would open on the owner's screen). |
| U11, U8 | A finished calibration shows one review card: the plan in one line (range, step, planes, time, size, shutter, ISO, highlight groups), each value the plan holds against the calibration's, Accept all and Adjust; the readout rows fold under it. Accept all takes exactly the values the card names (marks that already fit the in-focus range stay); `accept_calibration` does the same for agents. | Tests for W2's case, an agreeing plan, fitting marks and unset marks. VERIFIED offscreen (`--capture-fixture plan+calibrated`): the card's 112 planes, 8.2 min and 29.1 GB match the step table's row. |
| H26 | `pixel_shift_interval` sets 0xd23b from the camera's list (65535, 1, 2, 3, 4, 5, 10, 15, 30), read back and checked before every group; each connect starts at the shortest. | MEASURED on the rig at one lens position, 1 s shutter (`rig/interval-ab.py`, `interval-timing.py`, `interval-ab.jsonl`): one group took 7.18 s at shortest, 7.16 s at 1 s, 17.66 s at 5 s, so the interval runs start to start and 1 s is shorter than the camera's own 1.8 s cadence. 48 interleaved groups, shortest against 1 s (in effect an A/A): 8 and 3 of 24 passed. 48 groups, shortest against 3 s: 0 and 0 passed, retakes 14 and 18, median member residual 0.39 and 0.49 px, 7.12 against 11.65 s a plane. A longer interval does not help; the shortest stays. Both arms got worse over the 25 minutes (cause not found). The installed engine's `strehl pixel-shift` scored every group; RAWs deleted after. |
| H29 | The bridge reports `BodyFirmware` (0xd040) and `LensName` (0xd07b) in every status. `lens-travel.json` and `lens-position.json` record the lens; another lens's ends and position are not used, and the connect says so; older files are adopted by the connected lens. Serial number (PTP device info), SteadyShot and shutter type not done: no property found for the last two. | Test with an earlier file and another lens's. VERIFIED on the rig: the lens read "FE 100mm F2.8 Macro GM OSS + 2X Teleconverter" and the kept ends (1,509 to 63,487) were adopted under it. |
| Words | "Connect your A7C II", "inspect the SD card" gone from host messages. | Capture suite 100 passed; clippy clean. |
| Harness: red and blue against green | `scripts/second-subject.py` now also measures red's and blue's placement against green on each arm's full linear master (band-limited phase correlation on subject tiles, peak-gated), by distance from the centre, with a self-check every run. | Estimator: green against green 0; planted (0.25, -0.40) and (1.50, 0.75) read (0.22, -0.37) and (1.50, 0.78); an unrelated tile peaks at 0.046 (gate 0.15). MEASURED on the 2026-11-26 dragonfly, GPU fold, installed engine ([report](results/harness-ca-components-registration-dragonfly-2026-11-28.md)): the default already holds red and blue within a median 0.032 and 0.027 px of green (431 tiles); `STREHL_CA_COMPONENTS=on` gives the same medians and is worse toward the corners (outer third red 0.051 against 0.036 px, blue 0.042 against 0.029) and at p90. On this stack the switch has nothing to fix; the per-capture refinement already does it. One stack; small values are read about 14 % low. |
| Q6 (`16c0e874f`, delegated, report reviewed here) | `STREHL_PLACEMENT_CHECK=on|self` (default off) registers each frame's tiles, through the render's own gather, against the merged result after the finish and writes `<stem>.placement.json`. | Synthetic fixture through the real render: output bytes identical off, on and planted; planted shifts recovered (0.3, -0.2 read 0.297, -0.188; 3, 1 read 3.000, 1.000). The finding: a frame misplaced in the map the merge uses moves the reference with it, so in-focus tiles read only 0.01 to 0.22 of the true shift. Q6 as written cannot replace the corner figure; a reference without the frame (half-stacks, leave-one-out) is the next step. Not run on a real stack: the agent's dragonfly render was refused by the permission system. [Record](../q6-placement-2026-11-28/README.md). |
| N1 proof picture | After a calibration, "Proof picture" (and `proof_picture` for agents) takes one frame where the lens stands at one shot and f/22 (the lens's nearest below), at the shutter that keeps the exposure (30 s at most; the shortfall is said), puts the camera's shots, aperture and shutter back even after a failure, develops the frame on a worker (its own white balance and matrix, 2,400 px wide) and shows it in the canvas instead of the live view until Back to live; the RAW is deleted. | Tests: the planner (f/5.6 at 1/8 s becomes f/22 at 2 s), one step at a time with the camera put back, a refused step that still restores. VERIFIED on the rig (test host installed for the run, then rolled back): from 2.5 s at f/5.6 and four shots, the proof took one shot at f/22 and 30 s ("0.4 stops darker than the stack"), then the camera read four shots, f/5.6 and 2.5 s again; developed 34 s after the button; no RAW left on D:. The develop step VERIFIED by eye on a stored 2026-11-28 RAW; the canvas VERIFIED offscreen (`--capture-fixture plan+proof`). |
| Q2 (`1d5b13df1`, delegated, report reviewed here) | `STREHL_ALIGN_ROTATION=free|zero|linear|drift=<w>` (default free, the ordinary solve on its unchanged path) and `STREHL_ALIGN_EDGES_OUT` for per-plane placements and pair residuals. `strehl align` now aligns member 1 of each plane on a four-shot folder, as the render does (it solved every RAW before). | Default map byte-identical to the owner's cached one on both stacks. MEASURED on the 2026-11-26 dragonfly: held-out 6.52 px free, 7.10 zero, 6.21 linear, 6.36 drift; on a second holdout (span >= 32) linear and zero are worse. The V-shaped rotation is in the direct short-span pair measurements, so the solve is not inventing it. No arm brings the stack under 4 px; the default solve stays. [Record](../q2-rotation-2026-11-28/README.md). |
| Q26 step 1 (`fd3861347`, delegated, report reviewed here) | `STREHL_DEMOTED_MEMBERS=fold` (default off): a demoted four-shot group's placeable members are combined into member 1's mosaic at their measured offsets and residuals, each sample gated within 4 sigma of member 1's; no colour assembly. `negate` is a placebo. | Default render file-identical to the build before (master and TIFF). Tests: error against truth 1439 to 478 DN² on a still group; a member moved 3 photosites is held by the gate; the reversed-residual placebo is worse. MEASURED on the 2026-11-28 wing (harness, GPU fold, control passed): the 10 demoted planes fold about 4 samples a site; plain-ground noise falls to about 0.3x in the finest band and about 0.5x overall across the whole picture, so single-shot planes appear to set the ground's noise everywhere today (DERIVED, winners not dumped); finest-band subject noise and signal both rise 12-19 % with a restoration refit (not isolated). One subject; CPU fold and timings not run. The 13 failing M194f/M194g `strehl-cli` lib tests need root-supplied fixtures and are not in changed code (not rerun on the old build). [Record](../q26-demoted-members-2026-11-28/README.md). |
| Q47 (`b46ac58bb`, delegated, report reviewed here) | `STREHL_TONE_BODY=on` (default off): when the subject's body median lies 5 stops or more under its diffuse top, the body is placed 4 stops under the top and the range above is compressed by a log curve so the top still lands at 0.85. Global only (the writer streams rows; a base-layer variant needs the whole frame). | Default and master byte-identical. MEASURED: the 2026-11-26 wing's body sits 6.3 stops under its top and is lifted 2.3 stops; the 2026-11-28 wing's 7.6 stops, lifted 3.6; the ground goes from 8-bit 2-3 to 10-22. Matched native crops for the owner in [the record](../q47-body-tone-2026-11-28/README.md); the look is the owner's call. |
| P3b (`1b065720f`) | Highlight fusion's "seconds" are each fused frame's time from preparation to staging or blend, summed over frames prepared concurrently on the decoder threads: not wall time, which is why it can exceed the pass (67.2 s beside 43.8 s). The log line and the field now say so. | DERIVED from `highlight-fusion.rs`. Its share of the critical path needs a fusion-on/off timing on an idle PC (held). |

The Pi ran the test builds only for these runs and is back on its original build
(`/root/strehl-before-impl-1795902940`, hashes checked; the two backups made today
deleted). The camera's shutter was put back to 2.5 s as found; camera and light off,
managed power on.

## The harness on a second subject

`scripts/second-subject.py` on the 2026-11-26 dragonfly (`stack-1795713444768-14989`, 151 four-shot planes), `STREHL_CA_COMPONENTS=on` against the default, GPU fold, installed engine: [report](results/harness-ca-components-dragonfly-2026-11-26.md). MEASURED, author-run, one stack. The flat-ground control passed in every channel (89 tiles). Red: shared detail 1.03 to 1.11 times the default's in the 0.08 to 0.45 cycles/px bands, subject noise 0.62 to 0.76 in the two coarsest bands and 1.06 to 1.10 in the two finest, plain-ground noise 1.23 to 1.27 in the middle bands. Green: shared detail 0.96 to 0.98, S/N about 4 % lower. Blue: unchanged within 1 %. The instrument scores each channel against itself, so it cannot see what the switch is for (red placed where green is): that needs a cross-channel registration measure before a default-on decision. Wall times are not evidence (the machine was 5 to 41 % busy before the renders).

## Fifth batch (later the same night)

| Item | Change | Evidence |
| --- | --- | --- |
| H1, H2 timing | None (measurement). `rig/h1h2-ab.py` sets highlight groups for one run of `rig/small-run.py` and puts the plan's highlight groups and step back afterwards. | MEASURED on the rig with the PC idle (CPU 2 %, GPU 0 % before the first arm; the owner was not gaming), 12 four-shot planes at step 14 from 57,300, base shutter 2.5 s, a 1/10 s four-shot highlight group every second plane (6 groups), the owner's receiver taking the RAWs. Old controller (the original build) one arm, new controller (`098883a6…`, `4e8340f8…`) two arms, in that order: exposure change median 0.645 s old against 0.284 and 0.306 s new; plane period without a highlight group 13.87 to 13.95 s against 13.06 to 13.16 s; with one 18.47 to 18.90 s against 18.13 to 18.35 s; run 199.3 s against 191.7 and 192.0 s (3.8 % shorter). About 1.3 s saved per highlight plane and the base plane after it. The closing old arm was not run (the owner started gaming; rule 51), so drift between arms is not excluded. RAWs deleted; `host-checks.jsonl`. |
| H3 | Not built. DERIVED from the H1 timing: with a shutter change at about 0.3 s, two passes instead of alternating shutters would save about 0.3 s per survey frame, about 20 s per calibration. Small beside its cost. | — |
| Q47 ground black | After the owner's look ("the grey background has bad banding/light gradient and should be pure black"): under `STREHL_TONE_BODY=on` the background is found over the whole frame (the largest connected region of dark flat blocks) and the black is placed 3 toe widths over its p99.5. Default off as before. | MEASURED on both wings: ground's brightest channel at 8-bit 0 over 99.41 % and 94.23 % of the background (median 10 and 22 in the lifted arm). Default photograph and master byte-identical to the recorded hashes, and the on-arm masters still equal the off arm's. Tests for the region (cells at the ground's level excluded; cells-only input fails) and the development. [Record](../q47-body-tone-2026-11-28/README.md#the-owners-look-and-the-ground-black-same-evening). |

The Pi now runs the new controller (installed for the timing; the owner asked for it to be
installed). Its backup of the original is `/root/strehl-before-impl-1795929682`. After the
runs: camera and light off, managed power on, shutter 2.5 s, step 1, no highlight groups.
The small runs left the host's start and end marks at 57,300 and 57,454; the next
calibration sets them.

## Owed

- **Timings (held while the owner may be gaming):** the closing old-controller arm of
  H1/H2 (needs a rollback and a reinstall).
- **Install:** the owner's desktop (the owner said yes; done at the end of the session).
- H22b's real cause.
- Why four-shot yield fell over 25 minutes at one position (H26 runs).
