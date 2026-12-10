# Why a 1.6 s base fails the hand-over gate (fix round 2, evening of 2026-12-09)

Owner, after fix 1 (`overexpose.md`): "you can probably run the rig test now. it's not very long and
maybe do a few samples". The overexposed capture's planes 1, 4, 6, 8 read 1.032-1.039 at the
hand-over and plane 7 0.931 (limit 1 +- 0.03); E1 (0.4 s base, ISO 3200) passed. The question: is
that a property of the 1.6 s exposure (an offset, a compressed response, the lamp) or of the frames
(movement)?

## Method

- Rig 21:27-21:34 (household awake; owner's explicit request). Camera cold-started, f/8, single RAWs
  (`kind survey`, product path `capture_positions`), exposures alternating at one focus position.
  Driver `longbase/lb.py`; each RAW's commanded shutter checked against the capture's `events.jsonl`.
- Arms: **A8** ISO 800 [1.6 s, 0.4 s] x 4 at plane 8 (62735); **A7** the same at plane 7 (62720);
  **E8** ISO 3200 [0.4 s, 0.1 s] x 4 at plane 8 (E1's passing condition, the same DN levels);
  **S8** ISO 800 [0.4 s, 0.1 s] x 3 at plane 8; **D8** ISO 800 [1.6 s, 0.4 s] x 2, lamp off.
- `longbase/analyse.py`, per pair, green half-resolution, black from the RAW: shift (phase
  correlation; the short frame resampled onto the long), ratio k (median over 4x4 cells well exposed
  in both), **hand-over** as the gate defines it (scaled short over long where the long is 0.50-0.75 of
  the pin and nothing within 2 px is over 0.75), and the ratio by level. Not the engine's code: single
  frames, no four-shot assembly, global placement only.
- **Plant first** (`longbase/plant.py`, a real 1.6 s frame, short = long / 4 + noise): control reads
  k 4.0000, hand-over 1.0000, flat curve; +0.004 pin offset in the long reads 1.013 with the curve
  1.15 at the lowest level; a 3 % compression at 0.6 pin reads 1.029 with the curve 0.94 at the top.
  Both defects raise the hand-over; the curve's shape tells them apart.

## Results (MEASURED; `longbase/results/*.json`)

Long against short:

| arm | hand-over per pair | shift per pair, half-res px |
| --- | --- | --- |
| A8, 1.6 / 0.4 s ISO 800 | 1.015, 0.922, 1.119, 0.934 | 0.39, 2.94, 0.02, 0.10 |
| A7, 1.6 / 0.4 s ISO 800 | 0.816, 0.935, 0.952, 0.936 | 0.69, 2.25, 0.04, 0.09 |
| E8, 0.4 / 0.1 s ISO 3200 | 0.986, 0.831, 1.000, 0.896 | 0.07, 0.68, 0.85, 1.89 |
| S8, 0.4 / 0.1 s ISO 800 | 1.024, 0.923, 0.898 | 0.14, 0.10, 0.12 |

Same exposure, consecutive frames (`same.py`):

| frames | hand-over | robust spread | overall brightness ratio |
| --- | --- | --- | --- |
| 1.6 s ISO 800 (A8) | 0.877, 0.930, 1.088 | 0.110, 0.171, 0.136 | 0.944, 0.982, 1.044 |
| 1.6 s ISO 800 (A7) | 0.869, 1.039, 1.002 | 0.113, 0.127, 0.025 | 0.991, 1.021, 1.028 |
| 0.4 s ISO 3200 (E8) | 1.005, 0.953, 0.973 | 0.047, 0.058, 0.042 | 1.011, 1.015, 1.007 |
| 0.1 s ISO 3200 (E8) | 0.775, 0.909, 0.944 | 0.120, 0.468, 0.061 | 1.016, 1.023, 1.020 |
| 0.4 s ISO 800 (A8) | 1.077, 0.945, 0.727 | 0.093, 0.042, 0.127 | 1.007, 1.007, 0.996 |

- **Not an offset.** Lamp-off frames read -0.17 / -0.25 DN (1.6 s) and +0.05 / +0.23 DN (0.4 s)
  black-subtracted; the room is dark. No pair's curve shows the plant's low-level rise.
- **Not a compressed response, and not the exposure ratio.** The curve bends up in some pairs and
  down in others at the same position and exposures. Two identical exposures disagree at the
  hand-over as much as 1.6 s against 0.4 s does.
- **Not lamp banding.** The ratio is flat by row to +-0.5 % in every pair (`bands.py`): no
  electronic-shutter x lamp effect.
- **The frames move.** In three of the four lit runs (not S8) one frame is displaced by about 2-3 half-res px (4-6 photosites)
  against its neighbours a few seconds apart; others differ locally without a rigid shift (A8 pair 2:
  shift 0.02 px, hand-over 1.119, spread 0.196). 1.6 s frames disagree locally two to three times as
  much as 0.4 s frames (spread 0.11-0.17 against 0.04-0.06).
- **The gate's measurement is pulled by sharpness and registration.** Even identical 0.4 s frames with
  under 0.1 px shift read 0.95-0.97: sites chosen by the long frame's level on steep bright edges read
  low in any other frame. So the hand-over carries a several-percent bias that depends on how well the
  two frames match locally, not on exposure.
- **Side finding: a sensor-halves step.** The ratio steps between the left and right halves at the
  middle column by up to 2.7 % (A8 1.6 s frames: 1.014 left, 0.987 right), changing shot to shot,
  largest between 1.6 s frames. It is not absorbed by the measured ratio (one number per pair), so it
  moves a plane's hand-over by about +-1.3 % depending on where its hand-over sites lie. 1.6 s frames
  also vary +-5 % in overall brightness (short ones 1-2 %), which the ratio does absorb.

## Conclusion

The 1.6 s base fails the gate through **movement and blur between and during the exposures**, which
the gate reads as disagreement (ARGUED from the table above, n = 3 to 4 pairs per condition): a
longer base gives more time for the subject or rig to move, and the gate's edge-heavy sites amplify
it. Nothing measured points to an offset or a non-linear response. The afternoon capture and this
test ran with the household awake; E1, which passed, ran at night (UNVERIFIED as the cause).

What would follow (not built, owner to choose):
1. Make the hand-over robust to registration: measure it on low-passed planes, or only at sites with a
   small local gradient, so a 0.1 px mismatch on a glint edge does not read as 5 %. Verify against the
   same-exposure pairs here (they should read 1.00).
2. Correct the sensor-halves step per frame (measure each half's ratio separately) before fusion.
3. Before raising base exposures again, a quiet-night series of 1.6 s and 0.4 s frames to count how
   often a frame moves, against tonight's one frame in each of three of the four lit runs.

Scratch `C:/strehl-scratch/sw/rig3` (logs only); the five test captures (2.87 GB) and restored RAWs
were deleted after the results were written. Host restored (all 16 settings OK), camera and lamp off.
