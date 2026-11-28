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

## The harness on a second subject

`scripts/second-subject.py` on the 2026-11-26 dragonfly (`stack-1795713444768-14989`, 151 four-shot planes), `STREHL_CA_COMPONENTS=on` against the default, GPU fold, installed engine: [report](results/harness-ca-components-dragonfly-2026-11-26.md). MEASURED, author-run, one stack. The flat-ground control passed in every channel (89 tiles). Red: shared detail 1.03 to 1.11 times the default's in the 0.08 to 0.45 cycles/px bands, subject noise 0.62 to 0.76 in the two coarsest bands and 1.06 to 1.10 in the two finest, plain-ground noise 1.23 to 1.27 in the middle bands. Green: shared detail 0.96 to 0.98, S/N about 4 % lower. Blue: unchanged within 1 %. The instrument scores each channel against itself, so it cannot see what the switch is for (red placed where green is): that needs a cross-channel registration measure before a default-on decision. Wall times are not evidence (the machine was 5 to 41 % busy before the renders).

## Owed

- **Timings (held while the owner may be gaming):** the H1/H2 before-and-after on the old
  and new controller under an idle PC (the old build's drain waits on the PC's receiver,
  so PC load biases the comparison); H3 (survey in two passes) decided from it.
- **Install:** the owner's desktop and the Pi controller. The Pi currently runs the test
  build; roll back with `rig/deploy.py rollback /root/strehl-before-impl-1795902940`.
- H22b's real cause.
