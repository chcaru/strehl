# Improvement opportunities: rig session and reviews (2026-11-28)

Evidence for [the opportunities document](../../docs/proposals/2026-11-improvement-opportunities.md).
Ledger row `opportunities-2026-11-28`. Author-run; not independently reviewed. Nothing in
the product was changed: the only build made was an experimental copy of the PTP bridge
(`rig/make-lab.py` patches a copy of `crates/strehl-capture/src/ptp.rs`), which ran from
`/home/strehl/lab` on the Pi with the controller disconnected and was removed afterwards.

## What is here

| Path | What |
| --- | --- |
| `reviews/` | Five reviews written for the document, kept whole: `engine-review.md`, `capture-review.md`, `ui-review.md`, `docs-inventory.md` (what the project's own documents record as open), `external-research.md` (outside techniques and products, with sources). They carry the citations and the long tail the document summarises. |
| `rig/` | Scripts that drove the rig: `rig.py` (power, connect, focus, state), `lab.py` + `lab-fragment.rs` + `make-lab.py` + `build-lab.sh` (the lab bridge: property census, raw property writes, kept RAWs), `l1`..`l4` lab scripts, `find-focus.py` (live-view search of the travel), `desk.py` (the installed desktop, headless, through `scripts/strehl-control.py`), `stack.py`, `burst.py`, `power-cycle.py`, `finish.py` (leaves the rig as found). |
| `analysis/` | `ladder.py` (glint radiance from an exposure ladder), `aperture.py`, `shifts.py` (member offsets from RAWs, with a planted control), `burst-stats.py`, `render.py` (the installed engine with a private cache), `halfstack.py` (signal and noise from odd/even half-stacks), `guide-align.py` (planes against a guide frame, with a planted control), `rawview.py`. |
| `results/` | The numbers: exposure ladder, aperture series, member offsets, burst checker reports, the three calibration passes, the kept stack's render log, the noise-gate test, the guide-frame trial, the camera's property census, the session's series log. |
| `outputs/` | Pictures (ignored by git: they are the owner's captures): one frame at f/5.6 against one at f/22, native crops across apertures, the product's render of today's stack beside its linear master lifted 24 times, crops of the 2026-11-26 stack before and after fusion, the frame the calibration mistook for the subject, and the 72 offscreen renders of the desktop the UI review used. |

## The session, in order

Times are local, 2026-11-28. The owner was walking about the house until 02:48, then in bed.

1. **Found state** (recorded before anything else): camera off, light off, managed power
   on, error correction on, four-shot, ISO 100, 2.5 s, f/5.6, lens at 51,048 after
   power-on; host plan 32,332 to 33,169 step 8 with highlight groups every second plane.
2. **Lab bridge** (controller disconnected): `l1-census.txt` (428 properties);
   `l2-aperture.txt` at 32,750 (which turned out to be 25,000 units from the subject:
   those frames are pure blur and were discarded); `l3-sixteen.txt` (sixteen-shot accepted).
3. **Stale plan:** `stack.py prepare` + `start` on the host's plan; stopped after two
   planes when the first test frames showed blur. `find-focus.py` over 26,000 to 62,000
   (step 3,000), then 54,000 to 63,400 (step 400): the wing peaks from 56,800 to 59,600.
4. **The product's calibration**, installed desktop headless on scratch settings
   (`desk.py call calibrate`): passes 1 and 2 swept the old range and found the backdrop's
   dust; pass 3 (lens nudged) found the wing. `results/calibration-pass-*.jsonl`,
   `calibration-pass-3-result.json`.
5. **Lab bridge again**, in focus at 58,000 (`l4-focused.txt`): exposure ladder (5
   frames), aperture series (6 frames), one four-shot and one sixteen-shot group at 2.5 s.
6. **Stillness burst, owner walking** (`burst.py walking 58000 16`).
7. **The stack:** marks at the measured range (56,870 to 59,880), step 14, 1 s, highlight
   groups at 1/60 s, error correction on; `stack.py start`, the desktop following and
   relaying verdicts. 47 min 34 s. The owner went to bed at plane 148 of 216.
8. **Stillness burst, house quiet** (`burst.py quiet 58000 16`); the desktop rendered the
   stack (`import_capture`, `start_stack`); `power-cycle.py 58000 40000`.
9. **Finish:** `finish.py` set 2.5 s and four-shot, took one closing four-shot group (so
   the body wakes as found), switched managed power back on and the rig off.

On the PC meanwhile: the 2026-11-26 stack (`stack-1795713444768-14989`, read only)
rendered six times with `render.py` for the noise-gate test (default and
`STREHL_GATE_FLOOR_SCALE=0.5,0.5,0.5,0.5,0.5,0.5,0.5`, each full, `STREHL_FRAME_PARITY=odd`
and `even`), scored by `halfstack.py`; `guide-align.py` on today's stack against the f/22
frame.

## Identities

- Engine and desktop: the installed package `desktop-f88d128f907bcfba` (from `31e778bfb`);
  repository at `02e55ae4f`. Camera firmware 2.01. GPU fold on an RTX 5090, 32 threads.
- Renders for the noise-gate test ran at below-normal priority while a capture was
  running: their wall times are not evidence; the engine's own stage timers are quoted
  with that caveat.
- Today's stack is kept: `D:\StrehlCaptures\stack-1795860804269-14989` (216 planes, 1,548
  RAWs, 47 GB). Its manifest carries the previous staging's subject outline.
- The in-focus lab frames are kept: `D:\StrehlCaptures\opportunities-2026-11-28\` (31 RAWs,
  3.9 GB, `index.json`): the exposure ladder, the aperture series (`b-9.ARW` is the f/22
  guide frame), one four-shot and one sixteen-shot group. Both folders are the owner's to
  delete; the document's follow-up experiments (N4, N5, N11) can run on them.

## What was left changed, and what was cleaned up

- **Host plan:** now the calibrated one for the current staging (56,870 to 59,880, step
  14, highlight groups every second plane at 1/60 s, four shots). The subject outline in
  it is still the 2026-11-26 one. Marks clear at the next power cycle as always.
- **Shared engine cache** (`%LOCALAPPDATA%\strehl\warpmaps`): entries for the kept stack
  (alignment map, group and edge journals, follow log) and one stored restoration fit from
  it in `optical-cutoffs.json` (focus 58,375). Entries for the deleted test runs were
  removed.
- **Deleted:** six test runs under `D:\StrehlCaptures` (the two stale-plan planes, the
  kept calibration survey, a two-group probe, both bursts, the closing group: 9.6 GB);
  the lab bridge and its RAWs on the Pi; the scratch folder; the WSL build overlay.
- The owner's catalog, settings and installed files were not written: the desktop ran
  headless with a scratch catalog and a scratch copy of the capture settings.

## Limits

One subject in two stagings, one evening, one rig. The stillness comparison is two
16-group bursts and one stack whose quiet third also sits at the far end of the focus
range. The aperture measure mixes depth of field with diffraction on a tilted subject.
The guide-frame trial used a quick estimator that is not precise enough to judge the
engine. Section 6 of the document (flash, polarisation, light direction) is argued from
outside sources: none of that hardware was on the rig.
