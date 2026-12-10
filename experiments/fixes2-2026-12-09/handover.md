# A hand-over that movement cannot fail, and a cutoff fit that must fit (fix round 2, evening of 2026-12-09)

Owner, on the long-base test's proposals (`longbase.md`): "sure" to item 1, a hand-over test robust
to registration. Built with a second change that the first exposed.

## Changes (default on; switches restore the old behaviour)

1. **`STREHL_HIGHLIGHT_HANDOVER`** (`highlight-fusion.rs`; `window` default, `site` as before). The
   hand-over compares the scaled companion with the base as **sums over 7 x 7 photosite windows**, every
   6 photosites, only where the base's window is flat (largest sample at most 1.5 x its smallest) and its
   mean lies in the band (0.50-0.75 of the pin), the ramp guard widened by the window. A fraction of a
   photosite of movement or a softer frame barely changes a flat window's sum; a wrong ratio or a
   compressed response changes all of it. The window's brightness pre-check reads the 3 x 3 about its
   centre: at a step of six every centre falls on one CFA colour, and a lone (demoted) frame's
   brightness there is that colour's (found by the unit test: 0 sites before the fix). The plan
   journal's version is raised to 2 (the fit it stores changed).
2. **Joint cutoff fit residual limit** (`optical-restore.rs`, `JOINT_RESIDUAL_LIMIT` 0.05). The
   restoration's one-aperture fit of the three reference channels was accepted whenever its cutoff was
   under the ceiling, whatever its residual, and stored for later stacks. Over the limit it is now
   neither used nor stored, a stored fit over it does not stand in, and the **green channel's own fit**
   is used with diffraction ratios for red and blue (`event=optical-restore state=measured
   cutoff=... fit=green`; the desktop reads `state` and `cutoff` and ignores the new field). If green's
   own fit ran to the ceiling too, the stored stand-in path applies as before.

## Why the second change (MEASURED)

With the windowed hand-over the overexposed capture fuses all 16 planes, and the restoration's joint fit
came out green 0.568 with red fitted above green (0.548 against 0.428), relative residual 0.125: the
restoration took the lens for sharper than it is and boosted about half as much. The fit was poor on
this capture in **every** arm: B per-site 0.119 (cutoff 0.400 by luck), arm A (0.4 s base, same
capture) 0.176. Every residual in the records and in the other stacks rendered today is 0.0003-0.028
(E1 0.016, M1 0.011, the 99-plane stack 0.0003). Green's own fit is stable across the capture's arms:
0.428 in A, B per-site and B windowed; E1 and M1 (same lens, framing near) 0.404 and 0.408. The
owner's store holds one f/8 fit, at focus 22657 (0.632), too far from this capture's ~62700 to stand
in, so the limit alone would have turned the restoration off here (rendered: NOT APPLIED).

## Checks

**Unit tests** (`cargo test -p strehl-cli --lib`, highlight fusion / optical restore / plan journal: 40
passed):
- `a_soft_or_shifted_companion_is_not_an_exposure_disagreement`: a flat plateau at 0.6 of the pin plus
  dense specks; companion a third of a photosite off and softer. Per-site reads **0.862** (2674 sites;
  the gate fails a sound pair); windowed **0.9996** (494 sites). Controls: both read 1 within 1 % on a
  matched pair; windowed reads a planted 5 % ratio error as **1.0496** and a 4 % compressed base as
  **1.0412**.
- `a_joint_fit_that_does_not_fit_is_not_used`: residual 0.1247 -> green's own 0.428, nothing stored;
  green at the ceiling too -> the stored stand-in, with the residual named; residual 0.0161 -> measured
  and stored.

**Renders** (release CLI from this tree, `handover/render.py`: the desktop's settings, `--master`, the
plan journal off so every render measures, the fold trace on; `handover/batch.py`; summaries from
`handover/summarise.py`):

| stack | `site` master | `window` master | fusion, `window` | hand-over of fused planes |
| --- | --- | --- | --- | --- |
| B, 1.6 s overexposed, 16 planes | `ad7f9171` | `bd407280` | 16 fused (`site`: 11, 5 refused at 0.931-1.039, and a ladder rung at 1.053; `window` refuses none) | 0.985-1.013 (`site` 0.975-1.029) |
| 99-plane `stack-1796648455445-2293` | `3b5c42fe` | `3b5c42fe` (same) | 99 | 0.973-1.006 (`site` 0.970-1.006) |
| E1, 16 planes | `d53c9a0f` | `d53c9a0f` (same) | 16 | 0.997-1.002 (`site` 0.985-1.000) |
| M1, 31 planes | `38acf4f4` | `38acf4f4` (same) | as `site` | none (`site` at most 209 sites a plane, never gated either) |

- GPU and CPU folds give the same master in each arm (B and the 99-plane stack).
- Where no verdict changes, the master is byte-identical: the hand-over only gates.
- With change 2 as well (`b-win3`): B restores with cutoffs R/G/B **0.382/0.428/0.492** (E1's own joint
  fit on the same scene: 0.382/0.428/0.492), 93 tiles, G MTF at 0.3 cy/px 0.15 -> 0.38 (target 0.42).
  E1 re-rendered with the limit: master `d53c9a0f`, unchanged (its residual is under the limit, so the
  other stacks take the same branch as before).
- Native 400 px crops, installed behaviour (`site` + fix 1) against the new default, same transform,
  at (2500, 300), (5272, 1048), (7500, 5300): the new default's highlights are **neutral** where the
  five refused planes' base pins rendered magenta and green speckles; detail comparable; the whole
  picture renders about 0.45 stop darker (tone white 6.44 against 4.70: the automatic white point uses
  the headroom of all 16 fused planes).

**Timing (rule 51)**, host idle (no game running), same build, journal off, GPU fold then CPU fold:

| stack | fold | `site` wall / fold trace | `window` wall / fold trace |
| --- | --- | --- | --- |
| 99-plane | GPU | 52.2 s / 32.87 s | 53.9 s / 34.42 s |
| 99-plane | CPU | 176.2 s / 142.22 s | 177.3 s / 142.49 s |
| E1 | GPU | 29.2 s / 10.81 s | 24.8 s / 10.75 s |
| M1 | GPU | 28.4 s / 7.65 s | 20.1 s / 6.17 s |
| B (more planes fuse under `window`) | GPU | 34.9 s / 18.03 s | 37.4 s / 19.29 s |
| B | CPU | 53.7 s / 34.57 s | 64.1 s / 38.18 s |

Where the output is identical the differences are within run-to-run noise and go both ways; on B the
windowed render does more work (five more planes fused, 93 restoration tiles against 86). The
hand-over stage alone, per plane (`bench_planning_steps`, release, `STREHL_FUSION_BENCH=<capture>`,
best of 3 wall): B `site` 4.9 ms, `window` 5.3 ms; the 99-plane stack 1.4 ms and 4.3 ms; beside the
same plane's ratio cells, 238.7 ms and 137.3 ms. The added work is at most about 3 ms a plane on the
decoder threads, a pure result computed once per plane (and journaled for later renders).

**Side finding, fixed (owner: "fix that").** `STREHL_HIGHLIGHT_REPORT` lines interleaved character by
character when two planes' records were written at once (VERIFIED in `e1-site`'s report, lines 21-22;
the desktop sets this report for its region provenance). `writeln!` on an unbuffered `File` writes the
formatted line in pieces. `append_report()` now formats the line whole and writes it in one call under
a process-wide lock. Test `report_lines_written_together_stay_whole` (16 threads x 200 records): fails
on the old writer, temporarily restored (`line 1 is not one record ... {{{{{""{""{filler"...`), passes
on the fix. The plan journal and the group-check journals already write under their own record lock.
Pixels unaffected (the report is written beside the render).

Scratch `C:/strehl-scratch/sw/ho-render` (renders deleted after the summaries and crops).
