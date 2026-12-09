# Audit 2026-12-08, merge lane: the loss budget from aligned frames to the linear master

Ledger row `audit-merge-2026-12-08`. Owned paths: this file and [merge/](merge/). Status:
**in progress** (method fixed; numbers follow as the renders land).

## Proposed shared unit (for the capture and finish lanes)

At the time of writing `capture.md` did not exist, so this lane proposes the unit; it will
adopt the capture lane's if that differs and say so here.

- **Domain.** Linear green of the 16-bit linear master (`--linear-master`, channel 1), on the
  master's own lattice (full photosite pitch under four-shot pixel shift). No tone curve: tone
  belongs to the finish lane.
- **Tiles.** 128 x 128 master px, Hann-windowed. A tile is scored only if the depth map
  (`STREHL_DEPTH_MAP=on`, the default render's `focus` page) varies little across it
  (interquartile range of the focus index at most 1.5 planes) and it holds subject, not ground.
- **Bands.** Octave annuli of the tile's 2-D spectrum, in cycles per master px:
  `F` 0.25-0.5 (finest), `M1` 0.125-0.25, `M2` 0.0625-0.125, `C` 0.031-0.0625.
- **Best the frames hold.** The single focal plane at the tile's own focus, rendered through
  the same engine with no election (`STREHL_ONLY_FRAME=k`, `STREHL_OPTICAL_RESTORE=off`,
  `STREHL_GLINT_LAYER=off`: one four-shot plane, the same gather, assembly and lattice as the
  master). With `d` the depth map's fractional focus at the tile, the two planes `a = floor(d)`
  and `b = a + 1` are used. Their **common signal power** `S = Re <F_a, F_b>` (cross power,
  after sub-pixel registration of each to the master by Fourier shift) is the reference: the
  two planes' noise is independent, so `S` carries no noise bias. It is a slight underestimate
  of the better plane's signal when the focus step is large against the depth of field (the
  capture lane's question); `N = (P_a + P_b) / 2 - S` is the planes' noise power plus their
  focus difference, an upper bound on single-plane noise.
- **Two numbers per tile and band**, both unitless:
  - **Detail transfer** `T = Re <M, (F_a + F_b) / 2> / S`. 1 means the master carries the
    frames' in-focus detail at the frames' contrast; under 1 is loss (blur, misplacement,
    averaging in defocused content); over 1 is gain (restoration).
  - **Excess** `U = (P_M - T^2 S) / N`: the master's power that is not the frames' detail,
    in units of one plane's noise. Under 1 the master is cleaner than one plane (averaging);
    over 1 it carries amplified noise or artefacts.
- **Known bias, stated.** If the master copies a plane's noise (a selector at that spot), `T`
  reads high by at most `N / (2 S)` per band; that quantity is reported beside `T`.

## Method, controls and results

To follow.
