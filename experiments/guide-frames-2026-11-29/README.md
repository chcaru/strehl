# Guide frames: capture and dataset (2026-11-29)

Survey items N3 and N4 ([improvement opportunities](../../docs/proposals/2026-11-improvement-opportunities.md),
section 5.1) need stopped-down guide frames of the same staging as a stack. This record covers
how they are taken (the desktop and the host) and the dataset taken for the engine work. The
engine work itself is recorded in `../n3-guide-align-2026-11-29/` and `../n4-guide-tone-2026-11-29/`.
Labels as in `AGENTS.md`. Author-run.

## What was built

- **Desktop** (`crates/strehl-ui/src/capture-guide-frames.rs`, commit `207a38fce`): the plan's
  "Guide frames before and after" option (off in each new desktop: a per-stack choice, it costs
  about three minutes on each side of the stack) and `start_capture` with `guide_frames` for
  agents ([desktop-control.md](../../docs/desktop-control.md)). Start runs a sweep of single
  frames at f/22 (the lens's nearest below), at the shutter that keeps the stack's exposure (30 s
  at most; the shortfall is said), every 36 plan steps across the marked range, ends included,
  at most 12, as a survey-kind run (never listed or followed as a stack). It puts the camera's
  shots, aperture and shutter back, starts the stack, moves the frames into the stack's `guide/`
  folder as soon as that folder exists, and repeats the sweep after a completed stack.
  `guide/guide.json` (schema `strehl-guide-v1`) lists each frame's file, focus position, `when`,
  f-number, ISO and shutter; each sweep's journal and manifest are kept beside the frames.
  A failed first sweep starts no stack; a stack that stops gets no second sweep.
- **Host** (`crates/strehl-capture/src/session.rs`): `start` takes `keep_power_on` (capability
  `start_keep_power`), as `capture_positions` already did. With "power the rig down" on, the
  desktop starts the stack with the power kept on and switches the light and camera off after
  the second sweep (or straight after a stack that did not complete).
- The 36-step spacing: the 2026-11-28 trial (survey section 3.10) found one f/22 frame sharp
  about 600 focus units either side on the owner's lens; at its step of 14 the spacing is 504
  units (DERIVED; other lenses scale with their step, not re-measured).

## Verified

- Tests (`capture-guide-frames-tests.rs`): positions over the range, the plan and its refusals
  (no aperture or survey capability, a powered-down rig on an old host, no marks), the whole
  sequence on a fake host (17 commands in order, both sweeps in the stack's folder, the sweep
  runs deleted, the rig powered down), a stopped stack, a refused first sweep. strehl-ui 1625
  passed, strehl-capture session tests 17 passed (a plain start still serialises as
  `{"op":"start"}`).
- **VERIFIED on the rig** (`rig/desk-guide-check.py`, `rig/desk-guide-check.jsonl`): a headless
  test desktop (release build of this tree, scratch `LOCALAPPDATA`), managed power on, marks
  57,300 and 57,454, step 14, `start_capture` with guide frames. Two frames at f/22 30 s ISO 100
  (0.4 stops under the 2.5 s base) at 57,300 and 57,454 (84 s), the stack's 12 planes (173 s),
  the same two frames after (84 s), the camera back at ISO 100, 2.5 s, f/5.6, four shots, then
  light and camera off; `guide.json` listed the four frames. The test stack was deleted.

## The dataset (kept on D:, read-only)

`D:\StrehlCaptures\stack-1795947971615-23060`: the re-staged dragonfly wing of 2026-11-28,
56,870 to 59,880 at step 14, 216 four-shot planes at 2.5 s ISO 100 f/5.6 plus a 1/60 s four-shot
highlight group every second plane (1,296 RAWs, 43.6 GB with the guide frames), error correction
off (no retakes: every group as the camera took it), the house quiet, captured 02:27 to 03:23
(55.6 min) through the product path (`rig/full-stack.py`). `guide/`: 14 frames at f/22 ISO 200
20 s (the base exposure exactly) at 56,900, 57,400, 57,900, 58,400, 58,900, 59,400 and 59,850,
taken just before the stack (02:23 to 02:25) and just after it (`rig/guide-sweep.py`, the
scripted form of the desktop's sweep, written before it). The sweep's first frame was moved by
hand after a bug in the script (its timestamp read after the move); `guide.json` was completed
from the same file.

## Rig state after

Pi on controller `fb685b6c…` with bridge `4e8340f8…` (backup of the original
`/root/strehl-before-impl-1795952165`); camera and light off, managed power on, shutter 2.5 s,
f/5.6, four shots, error correction off as found; plan marks 57,300 and 57,454 at step 14 with no
highlight groups (the next calibration sets the plan).
