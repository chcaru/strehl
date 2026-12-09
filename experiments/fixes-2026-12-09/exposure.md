# Fix round 2026-12-09, exposure lane: expose the base for the body

**RIG REQUEST (exposure lane, 01:05; for the root to relay to the rig lane): request E1 under
"Rig requests" below: one 16-plane stack at closest focus on the PLA part and the razor, every
plane carrying three groups: base at 4x the calibration's base (capped at 1/2 s), then the
calibration's base, then its short; ~24 GB on D:, ~5 min. Plus two notes on the planned R2/R3
exposure-time series (keep ISO 100 and the light fixed; record the calibration's advice).**

**Status:** in progress (lane fix-exposure-2026-12-09). Author-run; no independent review yet.
**Worktree:** `C:\strehl-wt\exposure` on `fix/exposure`; scratch `C:\strehl-scratch\sw\exposure`.

## Rig requests

### E1: one stack, two base exposures at the same focus (proves the strategy on one capture)

- **Subject and framing:** the owner's staging (matte black PLA part with print lines, razor
  blade on the right), closest focus, f/8 (the current default aperture) unless the rig lane's R1
  sweep shows another aperture is now the default. Camera warmed as for R2.
- **Calibration first** (the desktop's one-button calibration, as the rig lane runs it anyway):
  record its advice (`accept` / `highlight_pass` / `ladder` shutters, body levels, census top). Call
  its base shutter **T_cal** and its short (highlight) shutter **T_short**.
- **The stack:** 16 planes through the razor edge and the PLA surface at the calibration's step
  (or 13 units if none), four-shot, ISO 100, light unchanged. **Base shutter T_hi = the camera's
  setting nearest 4 x T_cal, capped at 1/2 s.** Highlight ladder on **every** plane
  (`highlight.every = 1`): rung 1 = **T_cal**, rung 2 = **T_short** (`shorter`/`shortest` as the
  host's N13 ladder takes them; react may stay on). Error correction on as usual.
  If T_cal is already 1/2 s or longer, use T_hi = T_cal and ask the root (the exposure is then
  already sway-bound at closest focus, which is itself the answer).
- **Why one stack:** every plane holds the old base (T_cal) and a base 2 stops brighter at the
  same focus within seconds, so the lane renders both arms from the same capture (arm A: T_cal as
  base, T_short as tier; arm B: T_hi base with the ladder), compares B3 signal and noise on the PLA
  print lines, and inspects the razor glint's hand-over, with sway inside the exposure measured
  by R2/R3 at the same session.
- **Disk and time:** 16 planes x 3 groups x 4 RAWs = 192 RAWs, about 24 GB on receipt (about 123
  MB a RAW); about 4-6 minutes. Desktop not stacking during it. Do not archive-delete; the lane
  reads it read-only.

### Notes on the planned R2/R3 exposure-time series

- Keep ISO 100 and the light fixed across 1/8, 1/4, 1/2 and 1 s, so the series measures signal
  against noise (2x photons per step) and sway inside the exposure together; the lane fits both.
- Record the calibration's advice for the same framing (T_cal, T_short, body top), so the series
  can be placed against what the planner would choose.

## Findings so far

See the sections below as they grow.
