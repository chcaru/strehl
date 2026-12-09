# Audit 2026-12-08, capture lane: what the RAWs carry, and what limits it

**Status:** in progress (lane audit-capture-2026-12-08). This first revision fixes the shared unit
so the merge and finish lanes can use it; results follow in later revisions.

## The shared unit (for the merge and finish lanes)

Defined in code in [`capture/bands.py`](capture/bands.py): import it rather than re-implementing.

- **Tiles:** 256 x 256 photosites of the active area (9504 x 6336), tile (j, i) = rows 256 j to
  256 j + 255, columns 256 i to 256 i + 255; 24 x 37 tiles. A frame's tile and the master's tile
  with the same index see the same patch to within breathing and drift (a few px against 256).
- **Bands** (radial, cycles per photosite): **B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50**; bins within
  1.5 bins of either axis are left out (row and column banding). A fine profile in 0.02 cy/px rings
  from 0.02 to 0.50 is kept beside them.
- **Contrast power:** tile mean removed, Hann window, power summed over the band, divided by window
  energy x samples x mean squared: the variance of (image / tile mean) in the band. Independent of
  exposure and gain.
- **Signal** = the real cross-spectrum of two images of the same sites with independent noise:
  for a four-shot group, green-from-the-G1-member against green-from-the-G2-member at every site
  (`assemble_greens`, `pair_powers`); for a single RAW, its two green lattices de-phased by their
  diagonal offset (`lattice_powers`, B1 and B2 below 0.25 only). **Noise** = mean auto power minus
  signal. A master has only its auto power (signal + noise): compare it with a frame's signal and
  signal + noise at the same tile and band.
- **Greens only.** Tiles with a clipped sample in any member are left out of detail statistics.

Estimator checks already run (MEASURED, butterfly `stack-1796648455445-2293`, group `ptp-4706-472`,
plane 31, 1 s, f/8; `capture/probe_group.py ... 60 --controls`, `capture/probe_ground.py ... 60`):

- planted Gaussian blur of 1 px read back per 0.02 cy/px ring within 0.0005 to 0.009 of
  exp(-(2 pi f)^2) (e.g. 0.7349 against 0.7263 at 0.09, 0.0578 against 0.0562 at 0.27);
- a planted 0.3 px vertical shift of one green costs 0.8 % of B1, 4.1 % of B2, 12.7 % of B3 cross
  power, and the loss sits in the vertical-detail wedge (B3: 0.80 vertical, 0.95 horizontal);
- pair and lattice estimators agree where both apply: B1 signal 2.50e-4 (pair) and 2.58e-4 (lattice);
- placebo (green_b taken one tile away): cross / auto within +-0.018 in every ring;
- **flat ground does not read zero, and how it fails:** on the 60 darkest tiles (about 10 DN) the
  two greens share +26 % of the power at 0.02 cy/px falling to 0 at 0.27 and -7 % from 0.34 to
  0.48, in both estimators. Low rings: faint real light on the ground (veil). High rings: a
  correlation between neighbouring photosites (fixed pattern shared by members, or read-out), which
  the cross-spectrum turns negative. It is a few percent of the *noise* power, so it matters only where
  the signal is a few percent of the noise: B3 in short or dark groups. B3 values below about 5 % of
  the noise power are reported as bounds, not measurements;
- noise power against the injected model (strehl-core A7CR profile, 0.404 DN/e, 1.334 DN read):
  0.84 to 0.93 on dark tiles, 1.12 to 1.26 on mid-level tiles (where member misregistration and
  unshared aliasing add to "noise").

## Method (in progress)

Every base and highlight group of four stacks is measured (`capture/measure_stack.py`): member
placement from the RAWs (`capture/register.py`: integer offsets by phase correlation, sub-photosite
residual by Lucas-Kanade on each green lattice against member 0's; a planted 0.30/-0.20 px shift
reads 0.313/-0.212), and the per-tile powers above. Losses are then expressed as fractions of
signal power per band, per tile.
