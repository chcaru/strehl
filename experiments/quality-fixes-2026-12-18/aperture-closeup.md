# Lane qf-aperture (2026-12-18): which aperture carries the most fine detail at the close-up

Measurement lane of the round [README.md](README.md); brief: the root's message after rig day 12's part 2. No product code
changed. Worktree `C:\strehl-scratch\impl\wt\qf-aperture`, branch `impl/qf-aperture` from `impl/rig-day12`
`560a0788d`. Scripts and small tables in [qf-aperture/](qf-aperture/); crops in
[qf-aperture/crops/](qf-aperture/crops/). Data: rig day 12's aperture series
(`C:\strehl-scratch\impl\rig\caps\day12\aperture\`, read only; how it was shot: [rig-day12.md](rig-day12.md),
"Part 2"): 330 single-shot RAWs, five apertures at equal light (f/5.6 0.5 s, f/6.3 0.6 s, f/7.1 0.8 s, f/8 1 s,
f/11 2 s, ISO 100), 33 lens positions 15 units apart (59,902 to 60,382), two rounds in mirrored order.

## The answer

- **No aperture wins every band. f/8 is not the best at 2.8x in the fine bands; it is the best (with f/7.1) in
  the middle bands.** Each tile at its own best focus, single frames, round 1, amplitude against f/8
  (MEASURED, 288 tiles):

  | cycles/px | 0.05-0.10 | 0.10-0.15 | 0.15-0.20 | 0.20-0.25 | 0.25-0.30 | 0.30-0.35 | 0.35-0.40 |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | f/5.6 | 0.85 | 0.83 | 0.85 | 0.91 | 1.06 | 1.47 | 2.34 |
  | f/6.3 | 0.91 | 0.88 | 0.90 | 0.96 | 1.10 | 1.50 | 2.33 |
  | f/7.1 | 0.98 | 0.97 | 0.99 | 1.04 | 1.14 | 1.41 | 1.86 |
  | f/11 | 0.96 | 0.88 | 0.72 | 0.50 | 0.23 | 0.17 | (no signal) |
  | null: f/8 round 2 over round 1 | 1.00 | 0.99 | 0.98 | 0.96 | 0.92 | 0.88 | 0.84 |

  Round 2, the noise-free cross-spectrum between the rounds, the tiles that span least depth, and the middle
  and outer parts of the frame all give the same pattern within a few per cent (tables below).
- **f/5.6 (wide open)** loses 15 to 17 % of the contrast from 0.05 to 0.20 cycles/px, breaks even near 0.25,
  and carries more from about 0.27 up: 1.5 times f/8's at 0.30-0.35 and real signal out to 0.45 to 0.50,
  where f/8 has none. That is the signature of spherical aberration wide open: a lower contrast at middle
  frequencies, with the higher cutoff of the larger aperture. Its fine detail (0.30 to 0.40) also focuses 14
  to 27 lens units lower than its middle band (f/8: 3 to 5).
- **f/7.1** equals f/8 to 2 % up to 0.20 (0.97 to 0.99), and carries 4 % more at 0.20-0.25, 14 % more at
  0.25-0.30 and 41 % more at 0.30-0.35. It is the only aperture that loses nothing of note anywhere.
- **The differences are larger than the measure's repeatability where they are claimed.** The f/5.6 and f/7.1
  ratios agree between the rounds to 0.00 to 0.07 in every band to 0.30 (0.07 to 0.12 at 0.30-0.35),
  and their 5 to 95 % intervals are 0.01 to 0.17 wide. The same-aperture null (round 2 over round 1) falls from 1.00 to 0.84 with frequency, the
  same for every aperture (round 2 was softer for all; section 6), so it does not touch a comparison inside one
  round. The 2 % loss of f/7.1 below 0.15 is at the edge of what this can resolve.
- **In absolute terms the gain is small detail.** At f/8's best focus the signal per frame stands 13 times its
  noise at 0.25-0.30, 3 times at 0.30-0.35 and 0.5 times at 0.35-0.40; f/5.6's 6.0 and 2.4 times. The bands
  where the wider apertures gain (from 0.25 up) hold 3 % (f/8) to 6 % (f/5.6) of the detail power of the
  0.10-0.20 band. In native crops f/11 is
  visibly softer; f/5.6, f/7.1 and f/8 are hard to tell apart (section 9).

## Contents

1. Estimator, and why. 2. Controls first. 3. Levels. 4. Tiles. 5. Ratios by band, the null, the cross. 6. Rounds
and the furnace. 7. Where in the frame; tile size. 8. Focus shift, through-focus width, exposure (the cost side).
9. Crops. 10. Colour. 11. The product's comparison: why it flips. 12. The night pair. 13. What a reviewer should
attack. 14. Commands, files, disk.

## 1. The estimator, and why

All in [scan.py](qf-aperture/scan.py) (per frame and per pair) and [an.py](qf-aperture/an.py) (fits and
statistics); definitions fixed in their headers before any aperture was compared.

- **RAW route.** Each `.straw` restored by this worktree's own release `strehl-raw-archive` (SHA-256 starts
  `5f8a8e61`; `restore` verifies every original byte), read with rawpy with `raw_image_visible` copied inside the
  context, cut to the active area (9504 x 6336, RGGB, asserted), black 512 per site removed, the restored file
  deleted at once.
- **Green, one fixed linear development.** The quincunx as measured; red and blue sites filled with the mean of
  their four green neighbours. Tiles of 64 x 64 sensor px on a fixed grid (99 x 148), Hann window, the
  Hann-weighted mean m removed. Band power in radial bands 0.05 wide, kept inside the quincunx's alias-free
  diamond |fx| + |fy| < 0.5 and without the two axis lines (row and column pattern sits there).
- **Level is taken out by contrast:** every power is divided by m^2 (detail over the local mean). The levels
  differ by up to 8 % between apertures (section 3), and contrast is what a finished picture shows after its
  display placement.
- **Noise is taken out two independent ways.**
  - A: per frame, the band power less the temporal noise of this capture. The noise is measured like for like,
    with no model assumed: on flat tiles the two rounds at the same aperture and position give
    D = (P1 + P2) / 2 - C, with C their cross-spectrum (which holds no noise), and D is fitted as a + c m2 per
    band and aperture (m2 the Hann^2-weighted level). Each round then stands alone, so round 1 against round 2
    is a true null.
  - B: the cross-spectrum of the two rounds, C = Re sum F1 conj(F2) exp(-2 pi i f.d), with d the sub-pixel
    displacement of round 2 measured from the phase in 0.02 to 0.09 cycles/px only (disjoint from every measured
    band, so its error does not enter them), after a whole-pixel shift. B has no noise bias at all. It is fooled
    down by displacement left over and by focus that moved between rounds; it needs no noise model.
- **Best focus per tile, per aperture.** The through-focus curve of the focus band (0.10 to 0.20) is fitted
  with A exp(-(z - z0)^2 / 2 s^2) (z0 on a 1-unit grid, s on a grid from 6 units, A linear) over the 9
  positions around the smoothed curve's maximum; each band's height is then fitted at that z0 with its own
  width. So every tile is compared at each aperture's own best focus, which moves with the aperture.
- **The ratio** of an aperture to f/8 in a band is sqrt(sum over tiles of its heights / sum of f/8's), an
  amplitude ratio of the total detail, with a 5 to 95 % block bootstrap (512 px blocks, 400 draws).
- **Fooled up** by anything coherent that is not scene detail: pixel-tied pattern (equal at all apertures at
  equal level, so it cancels in a ratio of strong bands), aliasing past the diamond (section 13), and a tile on a
  slope keeping more of itself in focus at a deeper depth of field (favours the narrower aperture; checked by
  the thin tiles and by 32 px tiles, section 7). **Fooled down** by a noise model that is too high, by
  displacement left in B, and by a through-focus peak narrower than the 15-unit spacing (not the case: the
  narrowest median FWHM is 87 units).

## 2. Controls first (all MEASURED; [results/an.log](qf-aperture/results/an.log), [results/units.json](qf-aperture/results/units.json))

| Control | What must happen | Result | Pass |
| --- | --- | --- | --- |
| Synthetic: two independent white-noise frames through the whole pipeline and the cross | cross reads 0 | -0.0009 to +0.0007 of the noise in every band, within its standard error | yes |
| The measured noise against the review's per-site model (`0.404 m + 1.334^2` DN^2, [reviews/qh-compute.md](../quality-hunt-2026-12-18/reviews/qh-compute.md)) | slope per band 0.404 | 0.392 to 0.421 in every band from 0.10 up, every aperture: the noise is white and the same at every aperture, as equal light promises | yes |
| Held-out flat tiles (the odd squares of a checkerboard; the noise was fitted on the even ones), each round alone: sum(P - N) / sum(N) | 0 | -0.028 to +0.035 in every band from 0.05 up, all apertures, both rounds (the 0.02 to 0.05 band holds the tiles' slow shading and is not used) | yes |
| Past an aperture's band end: fitted height at best focus over the noise per frame | about 0 | f/11 from 0.30: 0.07 to 0.09; f/8 from 0.40: 0.10 and 0.17. The floor of the estimator is about 0.1 of one frame's noise | yes |
| f/11 against f/8, a known loss: must fall as diffraction predicts | 0.89, 0.78, 0.62, 0.40, 0.13, 0.00 (bands 0.05 to 0.35; circular pupil, N_w = N x 2.2 to 2.3, green 0.50 to 0.56 um) | 0.96, 0.88, 0.72, 0.50, 0.23, 0.17 (round 1; round 2 and B within 0.01); signal ends at 0.30 against 0.29 predicted | yes, shape and band end; the loss is 0.07 to 0.10 smaller than pure diffraction in every band, so f/8 is itself not quite diffraction limited |
| The product's estimator on the same f/11 data | | "f/11 not judged (0 tiles)" in every run: its fit's width grid ends at s 80 and f/11's s is 80 (FWHM 188) | not a control here, a finding (section 11) |

The measure therefore reads zero where nothing is, reads the noise where only noise is, and reads a known
optical loss at about its size. The product's own comparison read f/11 equal to f/8 at life size on 2026-12-07
([../decisions-2026-12-07/aperture.md](../decisions-2026-12-07/aperture.md), correction); this one does not.

## 3. Levels (MEASURED)

Green tile mean over all positions, median over 4,859 lit unclipped tiles, against f/8 of the same round:

| | f/5.6 | f/6.3 | f/7.1 | f/8 | f/11 |
| --- | --- | --- | --- | --- | --- |
| Expected from the settings, (8 / N)^2 t | 1.020 | 0.967 | 1.016 | 1 | 1.058 |
| Round 1 | 0.925 | 1.031 | 0.993 | 1 | 1.015 |
| Round 2 | 0.919 | 0.982 | 0.996 | 1 | 0.975 |

f/5.6 is 9 to 10 % under what its name promises, in both rounds: wide open, the 2x converter's aperture is a
little smaller than f/5.6 (or vignetted). f/6.3 moved 5 % between rounds and f/11 4 %; the cause is not known
(UNVERIFIED). Contrast takes level out of every ratio here. In a finished picture the display placement does
the same.

## 4. Tiles (MEASURED)

4,859 tiles are lit (green over 150 DN at their brightest in every run) and never clipped in any of the 330
frames. 2,562 hold focus-band signal over 10 times the noise per frame. 707 fit well (R^2 over 0.8) in all ten
curves, and 363 have their best focus inside positions 4 to 30 in all ten. **288 tiles pass all three**; they
are the subject's in-focus surface inside this 480-unit window. Their ratio to the window is the limit: the
series was centred on pass 1's busiest position (the body), and most of the subject focuses outside it.

## 5. Ratios by band, the null and the cross (MEASURED; [results/an.json](qf-aperture/results/an.json))

Amplitude against f/8 at each tile's own best focus, median of 288 tiles; [5-95 %] in the log.

| | 0.05 | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 | 0.35 | 0.40 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A r1 f/5.6 | 0.850 | 0.829 | 0.846 | 0.910 | 1.064 | 1.466 | 2.34 | 3.1 |
| A r2 f/5.6 | 0.845 | 0.817 | 0.834 | 0.909 | 1.079 | 1.536 | 2.56 | 2.7 |
| B f/5.6 | 0.849 | 0.826 | 0.846 | 0.913 | 1.073 | 1.473 | 2.57 | (6.5) |
| A r1 f/6.3 | 0.910 | 0.884 | 0.897 | 0.958 | 1.103 | 1.504 | 2.33 | 2.8 |
| A r2 f/6.3 | 0.919 | 0.892 | 0.906 | 0.982 | 1.152 | 1.598 | 2.57 | 2.4 |
| A r1 f/7.1 | 0.977 | 0.971 | 0.990 | 1.037 | 1.143 | 1.405 | 1.86 | 1.8 |
| A r2 f/7.1 | 0.979 | 0.978 | 1.005 | 1.075 | 1.212 | 1.521 | 2.04 | 1.6 |
| B f/7.1 | 0.980 | 0.977 | 1.001 | 1.056 | 1.179 | 1.467 | 2.13 | (3.5) |
| A r1 f/11 | 0.956 | 0.878 | 0.724 | 0.499 | 0.234 | 0.172 | (0.38) | |
| Null r2/r1, f/5.6 | 0.994 | 0.976 | 0.965 | 0.955 | 0.936 | 0.923 | 0.920 | |
| Null r2/r1, f/7.1 | 1.001 | 0.998 | 0.994 | 0.990 | 0.979 | 0.954 | 0.919 | |
| Null r2/r1, f/8 | 1.000 | 0.991 | 0.979 | 0.956 | 0.923 | 0.881 | 0.840 | |

The column heads are band starts (0.05 means 0.05 to 0.10). From 0.35 up f/8's own signal is under one noise
per frame, so ratios there are ratios of small numbers; read them with the heights over the noise:

| Height at best focus over one frame's noise, round 1 | 0.25 | 0.30 | 0.35 | 0.40 | 0.45 |
| --- | --- | --- | --- | --- | --- |
| f/5.6 | 14.1 | 6.0 | 2.4 | 0.91 | 0.41 |
| f/6.3 | 16.8 | 7.0 | 2.7 | 0.82 | 0.34 |
| f/7.1 | 17.2 | 5.9 | 1.6 | 0.32 | 0.17 |
| f/8 | 13.4 | 3.0 | 0.48 | 0.10 | 0.17 |
| f/11 | 0.74 | 0.09 | 0.07 | 0.07 | 0.09 |

- A and B agree to 0.01 in every band to 0.30 (B needs no noise model), so the noise debias is not making the
  result. MEASURED.
- **The repeatability that matters** is a ratio's change between rounds: 0.00 to 0.07 to 0.30 cycles/px, up to 0.12 at 0.30-0.35.
  f/5.6's 15 % loss below 0.20 and its 47 to 54 % gain at 0.30-0.35, and f/7.1's 14 to 21 % gain at 0.25-0.30,
  stand far outside it. f/7.1's 2 % loss below 0.15 (0.971 to 0.978) and its 0 to 2 % at 0.15 are at the edge.
- f/6.3 sits between f/5.6 and f/7.1 in every band: the trade grows smoothly as the aperture opens.

## 6. Rounds and the furnace (MEASURED)

- Round 2 is softer than round 1 at every aperture, by 1 to 2 % at 0.10 and 8 to 16 % at 0.30-0.40 (the null
  rows). The furnace ran during round 2's f/11 run and the first 16 frames of its f/8 run; f/5.6, f/6.3 and
  f/7.1 of round 2 came 2 to 6 minutes after it and lose as much. Split by where a tile focuses, f/8's round-2
  tiles focused on furnace frames read 0.992 / 0.960 / 0.898 (bands 0.10-0.20 / 0.20-0.30 / 0.30-0.40) and those
  on frames after it 0.985 / 0.937 / 0.857. So no extra loss shows on the furnace frames themselves; round 2 as a
  whole is softer, consistent with the hand-over's "about 8 to 9 minutes after" (ARGUED; drift and settling
  are not separated).
- Because each aperture is compared with f/8 **inside one round**, this does not enter the ratios; their change
  between rounds is the repeatability in section 5. Best focus also crept between rounds by +1 to +10 units
  (f/11 +1, f/8 +4, f/5.6 +10; round 2 ran in mirrored order, so f/5.6's gap was the longest, 14 minutes).

## 7. Where in the frame; tile size

No detail tile lies within 0.30 of the frame's centre (radius as a share of the half diagonal): the subject
there focuses outside this window (115 lit tiles within 0.15, none with signal in the window). So the
comparison is middle (0.30 to 0.60, 253 tiles) against outer (over 0.60, 35 tiles).

| Round 1, bands 0.10-0.20 / 0.20-0.30 / 0.30-0.40 | middle | outer |
| --- | --- | --- |
| f/5.6 | 0.827 / 0.942 / 1.554 | 0.891 / 0.992 / 1.441 |
| f/7.1 | 0.974 / 1.063 / 1.447 | 0.989 / 1.063 / 1.384 |
| f/11 | 0.843 / 0.452 / 0.185 | 0.842 / 0.449 / 0.276 |
| null f/8 r2/r1 | 0.988 / 0.948 / 0.879 | 0.988 / 0.952 / 0.873 |

The outer tiles are as good for f/5.6 as the middle ones, or a little better below 0.30 (35 tiles; intervals in
the log 0.80 to 0.93). No sign that the aberration wide open grows off axis over this range. MEASURED, few
outer tiles.

**The tile's own depth.** A tile on a slope keeps more of itself in focus at a deeper depth of field, which
favours the narrower aperture. On the third of tiles with the narrowest f/8 width (FWHM up to 106 units,
against 118 for all) the ratios are within 0.02 of all tiles' to 0.30 (f/5.6 0.844 / 0.831 / 0.849 / 0.908 /
1.058 / 1.469; f/7.1 0.978 / 0.975 / 0.995 / 1.040 / 1.144 / 1.412). 

**Tiles of 32 px** ([an32.py](qf-aperture/an32.py), [results/an32.log](qf-aperture/results/an32.log); 868
tiles; noise from the 64 px fit as per-site variance): f/5.6 0.873 / 0.840 / 0.847 / 0.920 / 1.040 / 1.417, f/7.1
0.984 / 0.978 / 0.991 / 1.039 / 1.132 / 1.370 (bands 0.05 to 0.35, round 1; round 2 within 0.02 to 0.09). Halving
the tile moves the ratios by 0.01 to 0.05, in no consistent direction for the wider apertures; f/11 reads 0.03
to 0.09 higher in 0.15-0.35 (coarser frequency bins). So the depth inside a tile does not make the result.
MEASURED.

## 8. Focus shift, through-focus width and exposure: the cost side (MEASURED)

| | f/5.6 | f/6.3 | f/7.1 | f/8 | f/11 |
| --- | --- | --- | --- | --- | --- |
| Best focus (0.10-0.20) minus f/8's, units, round 1 / round 2 | +30 / +36 | +11 / +15 | +6 / +7 | 0 | -20 / -22 |
| Fine detail (0.30-0.35) focuses, against the focus band | -14 | -13 | -9 | -5 | |
| FWHM through focus, 0.10-0.20, units | 106 | 106 | 106 | 118 | 188 |
| FWHM, 0.20-0.25 / 0.25-0.30 | 90 / 90 | 94 / 90 | 94 / 94 | 100 / 106 | (224 / 330, little signal) |
| Shutter per frame | 0.5 s | 0.6 s | 0.8 s | 1 s | 2 s |

- The focus shift is real and grows as the aperture opens (spherical aberration): f/5.6 focuses about a quarter
  of a width farther than f/8. The product's comparison read +23 to +29 for f/5.6 (section 11).
- **The width hardly changes between f/5.6 and f/8** (about 10 %; the fit's grid is 4.7 units at these widths),
  far less than the depth of field's N^2. So a stack at f/5.6 needs about 10 % more planes for the same depth,
  at half the shutter time per frame. f/7.1 needs about the same planes as f/8 at 0.8 of its shutter time.
  f/11 is 1.6 times as deep and twice as long.
- The product's survey reads f/8's sharp depth at the close-up as 116 to 120 units (rig day 12, part 1), against
  118 here: the same quantity.

## 9. The crops ([crops/](qf-aperture/crops/), [captions.txt](qf-aperture/crops/captions.txt), [crops.json](qf-aperture/crops/crops.json))

Places chosen by rule before any crop was made ([crops.py](qf-aperture/crops.py)): the two detail tiles with
the strongest focus-band signal nearest the centre (radius under 0.36; none lies under 0.30) and the two at
radius 0.6 or more. Each strip is f/5.6 | f/6.3 | f/7.1 | f/8 | f/11, round 1, each at the frame nearest its
own best focus for that tile, 384 px native, one simple development (bilinear demosaic, the camera's white
balance, no colour matrix, sRGB curve), placed on f/8's by whole even pixels. Two versions: `one` (one gain for
all five) and `level` (each panel's gain divided by its level ratio to f/8). The `aid2x` files enlarge the
central 192 px twice by pixel repetition, as an aid only.

- [nearest-centre-one-x3040-y4320-384px.png](qf-aperture/crops/nearest-centre-one-x3040-y4320-384px.png): body scales.
- [nearest-centre-one-x4128-y4768-384px.png](qf-aperture/crops/nearest-centre-one-x4128-y4768-384px.png)
- [off-axis-one-x992-y3872-384px.png](qf-aperture/crops/off-axis-one-x992-y3872-384px.png)
- [off-axis-one-x40-y3040-384px.png](qf-aperture/crops/off-axis-one-x40-y3040-384px.png): the body's outline.

What I see (ARGUED): f/11 is plainly softer at every place. f/5.6, f/7.1 and f/8 are hard to tell apart at
native size. In the 2x aids f/5.6 shows the finest sparkle inside the scales a little crisper, with a faint
haze around bright scales; f/7.1 and f/8 look the same. f/5.6 is a shade darker in `one` (its 7.5 % lower level).

## 10. Colour (indicative)

Red and blue on their own pitch-2 lattices, 0.05 to 0.25 cycles/px, aliased past 0.25 (more so for the sharper
aperture). Round 1, against f/8:

| | 0.05 | 0.10 | 0.15 | 0.20 | Focus minus green |
| --- | --- | --- | --- | --- | --- |
| Red f/5.6 / f/7.1 | 0.87 / 0.98 | 0.86 / 0.98 | 0.90 / 1.01 | 1.07 / 1.10 | +35 / +39 |
| Blue f/5.6 / f/7.1 | 0.82 / 0.96 | 0.78 / 0.94 | 0.80 / 0.95 | 0.83 / 0.99 | +11 / +10 |
| Red f/11 | 0.95 | 0.84 | 0.64 | 0.36 | +34 |

Blue loses most wide open (0.78 to 0.83 at f/5.6, 0.94 to 0.99 at f/7.1), as spherochromatism would. Red
focuses 34 to 39 units behind green and blue 10 to 12 at every aperture: the lens's longitudinal colour, not an
aperture effect. MEASURED, indicative.

## 11. The product's comparison: why it flips

**What it does** (`crates/strehl-cli/src/aperture-check-cmd.rs`, read; the pass's sampling in
`crates/strehl-ui/src/capture-measure.rs`, `arms`, `ARM_POSITIONS` 9, `ARM_SPACING_CLUSTERS` 3): per 128 px
tile, the cross-spectrum of the two green lattices over the squared level, in six rings to 0.25 cycles/px; per
tile and arm a Gaussian through focus fitted to 0.06-0.15 (z0 free, s from 10 to 80 units), then each ring's
height at that z0 **with its own s, again from 10**. The verdict compares the summed 0.10-0.25 rings. The
reference is the survey's dense f/8 cluster (19 to 26 frames, 26 to 30 units apart); each other aperture is 9
frames about 72 units apart. "Within the error" is a tie: within max(2 bootstrap SDs over tiles, 10 % of the
best), and of tied apertures the widest is chosen. The control is the reference's even frames against its odd
frames.

**Its own estimator on today's data** (this worktree's release `strehl` built `--locked` at 560a0788d, SHA-256
starts `fff07d53`; [product_check.py](qf-aperture/product_check.py),
[results/product-check.json](qf-aperture/results/product-check.json); MEASURED):

| Run | f/5.6 fine (0.10-0.25) | rings 0.10-0.15 / 0.15-0.20 / 0.20-0.25 | Verdict |
| --- | --- | --- | --- |
| Dense: all 33 frames each, round 1 | 0.803 +- 0.012 | 0.80 / 0.81 / 0.85 | f/7.1 (f/8 x1.03, within the error) |
| Dense, round 2 | 0.791 +- 0.011 | 0.78 / 0.80 / 0.84 | f/7.1 |
| Dense, arms of one round against f/8 of the other (two runs) | 0.814, 0.781 | | f/7.1, f/7.1 |
| As the calibration samples, round 1: f/8 every 2nd frame (30 units), f/5.6 every 5th (75 units) from offset 0 to 4 | 1.018, 1.645, 3.061, 2.186, 0.811 | ring 0.15-0.20 from 0.82 to 3.55, ring 0.20-0.25 0.93 to 3.69 | f/5.6 four times, f/8 once |
| The same, round 2 | 0.887, 1.223, 1.307, 0.938, 1.311 | | f/5.6 four times, f/8 once |
| Rig day 12's three calibration passes (D:, nine-frame arms) | 0.876, 1.167, 0.882 | ring 0.20-0.25 1.36, 2.78, 1.41 | f/8, f/5.6, f/5.6 |

- **Why it flips (VERIFIED by reading the code, MEASURED by the runs).** With frames 72 to 75 units apart and a
  fine ring's peak about 90 units wide (FWHM, section 8), a ring's own-width fit can choose s near 10 to 20 units
  and centre it between two frames; then A = sum(c g) / sum(g^2) is divided by a tiny sum(g^2) and grows to many
  times the data. Which offset the frames happen to have decides whether one f/5.6 frame lands near a tile's
  peak. The middle rings, which are wide, stay put (0.83 to 0.86 in every run). The bootstrap error over tiles
  does not see this sampling-phase spread, and the control (even against odd frames of the dense f/8 cluster,
  both 55 to 60 units apart, on f/8's wider peaks) passes at 1.00 +- 0.01 every time.
- **Measured densely, its estimator agrees with this record's direction** (f/5.6 0.79 to 0.81 in 0.10-0.25
  against 0.83 to 0.91 here) and chooses f/7.1 by its tie rule. Its lattice cross-spectrum folds content from
  0.25 to 0.42 into its rings with a negative sign (the two lattices sit half a sample apart), which penalises the
  sharper aperture a little more (DERIVED from the lattice geometry; not measured apart).
- **f/11 "not judged (0 tiles)"** in every run here and on the rig: its width at the close-up is s = 80, the top
  of the grid, so no tile passes `s < S_MAX`.

**Proposal only (not built): what would make it repeatable.**
1. Sample the arms as densely as the reference: frame spacing at most a third of the narrowest arm's fine-band
   FWHM (about 30 units at the close-up), so 15 to 19 frames over the same span, or a narrower span.
2. Never fit a ring's width freely below the spacing: fix each ring's s to the focus band's s (or bound it below
   by the spacing), so the height cannot exceed the data by more than the shape allows.
3. Let the error include the sampling: the spread over frame offsets (or a jackknife over frames), not tiles alone.
   Make the control see the arms' geometry: the reference subsampled at the arms' spacing, at every offset.
4. Report bands apart, with the middle band (0.06 to 0.15) as the guard: today's single "fine" number sums a
   band where f/5.6 loses (0.10-0.20) with one where it gains (0.20-0.25), so a small change of weight flips it.
5. Widen the width grid past 80 so f/11 can be judged at the close-up.

## 12. The night pair: is it worth the owner's rig time?

- **f/8 against f/7.1** (the aperture that loses nothing): the frames promise 4 to 21 % more at 0.20 to 0.35 and
  no loss below. At life size the same kind of frame gain (5 % in the fine band) did not reach the finished
  picture through the fold and the restoration ([../frontier-impl-2026-12-10/c4-pair.md](../frontier-impl-2026-12-10/c4-pair.md)).
  Expected here: a finished f/7.1 picture equal to f/8's in the middle band and a few per cent ahead in the fine
  band, inside what two captures at one aperture differ by (4 to 9 %). ARGUED. Low worth.
- **f/8 against f/5.6** is the informative pair: the trade is large in both directions (15 % less contrast below
  0.20, half again as much at 0.30, signal to 0.45 where f/8 has none), and only a finished picture shows
  whether the restoration lifts f/5.6's middle band back (its signal there is 90 to 300 times the noise, so the
  information is there) and keeps the reach. Expected: before restoration, f/5.6 a little flatter in the
  middle band; after it, equal or a few per cent ahead in fine detail if the restoration's fit follows f/5.6's
  higher cutoff (the c4 review found the per-capture fit moving 6 to 8 % between repeats, as large as the
  effect). ARGUED, UNVERIFIED.
- **My call:** worth one night only as f/8, f/5.6, f/5.6, f/8 (each with its own repeat), four-shot, heating
  held, the f/5.6 shutter set for equal RAW level (it is 9 % under at 0.5 s), read with the restoration off and on,
  at native size. If the owner's time is short, keep f/8: nothing here shows a visible gain at native size, and
  f/7.1 is the safe alternative with no loss. Neither changes the default by itself.

## 13. What a reviewer should attack

1. **The bands above 0.35.** f/5.6 at 0.40 to 0.50 may hold aliased power: content at radius 0.50 to 0.58 folds
   onto the axis bands from the quincunx's replicas at (0.5, 0.5); a diffraction-only estimate puts it near a
   third of the power at 0.45 for an ideal f/5.6. I make no claim from 0.40 up beyond "signal is there". From
   0.25 to 0.35 the alias source lies past 0.52 and is negligible (DERIVED).
2. **Tile depth.** 64 px tiles at 2.8x cover about 85 um of subject. The thin-tile subset and the 32 px run
   (section 7) are my checks; a per-pixel best-focus composite would be stronger.
3. **The noise model** is fitted on flat tiles that reach about 550 DN; detail tiles reach more. The model is
   linear, its slope equals the review's to 2 %, and B (which needs no model) agrees with A to 0.01 to 0.30
   cycles/px; above that B and A part (B is noisier and B's registration in 0.02-0.09 may err on fine detail).
4. **The fit.** A Gaussian through 9 positions; heights at the focus band's z0. f/5.6's fine detail focuses 14 to
   27 units lower, so its fine-band heights read slightly under their own peaks (the free fit; not used for the
   ratios). That would understate f/5.6, not overstate it.
5. **One subject, one window.** 288 tiles, all of them off axis (0.30 to 0.82), on one weevil's body and
   outline; the centre of the frame is not in this window's focus. Single frames, not stacks: the fold and the
   restoration are not measured.
6. **Level.** f/5.6 is 7.5 % darker. Contrast takes it out of the measure; the `one` crops show it. f/6.3 moved
   5 % between rounds for an unknown reason.

## 14. Commands, files and disk

Commands (exit codes captured; logs in scratch `C:\strehl-scratch\impl\qf-aperture\`):

- `cargo build --locked --release -p strehl-raw-codec --bin strehl-raw-archive` exit 0, "Compiling
  strehl-raw-codec". `cargo build --locked --release -p strehl-cli --bin strehl` (NASM on PATH) exit 0,
  "Compiling strehl-cli". No product code changed, so no tests, clippy or fmt were due.
- `python -I scan.py units` exit 0; `units32` exit 0; `python -I scan.py pairs 560` exit 0, then
  `pairs 800 1100 710 630` exit 0 (165 pairs, each a whole-pixel shift and a quadratic field whose per-tile
  residual SD is 0.02 to 0.25 px); `python -I scan.py frames32` exit 0.
- `python -I product_check.py run` exit 0 (14 runs, each exit 0; logs beside the JSON in scratch `check\`);
  `python -I product_check.py report` exit 0.
- `python -I an.py all` exit 0; `python -I an32.py` exit 0; `python -I crops.py` exit 0.

Files: [scan.py](qf-aperture/scan.py), [an.py](qf-aperture/an.py), [an32.py](qf-aperture/an32.py),
[product_check.py](qf-aperture/product_check.py), [show_check.py](qf-aperture/show_check.py),
[crops.py](qf-aperture/crops.py); results [an.log](qf-aperture/results/an.log), [an.json](qf-aperture/results/an.json),
[an32.log](qf-aperture/results/an32.log), [an32.json](qf-aperture/results/an32.json),
[units.json](qf-aperture/results/units.json), [product-check.json](qf-aperture/results/product-check.json),
[detail-tiles.npz](qf-aperture/results/detail-tiles.npz).

Nothing was written under the capture folder. No render, no GPU, no desktop, no timing. The tile tables in
scratch (1.7 GB; rebuilt by `scan.py pairs` and `frames32` in about 1.5 hours) were deleted after the first
commit; the product runs' JSON and logs and the build and scan logs (181 KB) stay in
`C:\strehl-scratch\impl\qf-aperture\` for the review. The worktree's `target` is left for the root.
