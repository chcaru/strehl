# Review of lane qf-aperture (2026-12-18): which aperture at the close-up

Independent review of [aperture-closeup.md](../aperture-closeup.md) at `8f00f03b2`. Reviewer `qf-review-aperture`,
worktree `C:\strehl-scratch\impl\wt\qf-review-aperture`, branch `impl/qf-review-aperture`. No product code changed.
Scripts and tables in [qf-aperture/](qf-aperture/), crops in [qf-aperture/crops/](qf-aperture/crops/) with
[captions.txt](qf-aperture/crops/captions.txt). Data: rig day 12's aperture series (read only; nothing listed above
`day12\aperture`, nothing written under it).

## The answer

- **The lane's frame numbers are right, and the gain at f/7.1 is real detail.** A second estimator of another kind
  (a coherent transfer ratio through an independent probe frame, no noise model) gives f/7.1 over f/8 at each
  tile's best focus, round 1, amplitude: 0.98, 0.98, 1.01, 1.07, **1.19, 1.48** (band starts 0.05 to 0.30). The lane
  read 0.98, 0.97, 0.99, 1.04, 1.14, 1.41. The extra fine detail is in phase with f/8's own: read through an f/8
  probe it is still 1.16 at 0.25 and 1.40 at 0.30. MEASURED.
- **It does not reach a finished picture in a form anyone would see.** Rendered by this worktree's engine with the
  desktop's single-shot defaults (restoration off, which is the product's default for single-shot stacks):
  f/7.1 carries 3 % less in the middle bands and **+3 to 5 % at 0.20, +9 to 12 % at 0.25, +10 to 20 % at 0.30**,
  with equal grain; the null (f/8 round 2 over round 1) reads 0.97 to 1.00. With the restoration on, the result
  depends on the cutoff it is given: scaled to the aperture, f/7.1 ends with **8 % less detail** (22 % less at
  0.30) and **much less grain** (designed noise rise x2.5 against x5.3); given f/8's cutoff, it ends **equal within
  -6 to +4 %** with 4 to 7 % less grain. At native size the crops of f/8 and f/7.1 cannot be told apart; at Web
  size f/7.1 is 2 to 3 % flatter. MEASURED (numbers), ARGUED (the eye).
- **f/5.6 and f/6.3 are worse, not a trade worth a night.** Their frames lose 10 to 18 % of the middle bands
  (spherical aberration: 0.5 to 0.8 of diffraction), and the finished f/5.6 picture keeps the loss: 0.80 to 0.88
  restoration off, 0.72 to 0.80 on. The lane's call that only f/8 against f/5.6 is informative is refuted.
- **Keep f/8.** f/7.1 is an equal alternative, not an improvement. No night pair is needed to keep f/8. The lane's
  account of the product's flipping comparison is right; its cure needs its first item (denser arms), not the
  width rule alone (section 9).

## Limits (stated once, they hold for every number)

Single-shot, not four-shot: the fold resamples a Bayer mosaic, and four-shot's full green sampling may keep more of
the frames' fine-band gain. 33 planes of one slab about four sharp depths deep, one weevil, off-axis only (radius
0.33 to 0.60). No heating hold; round 2 ran during and after the furnace. The restoration-on arms need a cutoff a
single-shot stack cannot measure (section 6); the per-aperture ones are DERIVED. Detail tiles in the masters are
chosen on f/8's master; flat tiles lie out of focus.

## Part 1: the measurement

### 1.1 The estimator (verdict: CONFIRMED; f/5.6's fine-band gain LOWERED)

[rscan.py](qf-aperture/rscan.py), [ran.py](qf-aperture/ran.py), [rphys.py](qf-aperture/rphys.py). Each `.straw`
restored by this worktree's release `strehl-raw-archive` (SHA-256 `5c189af9…`), read by rawpy with
`raw_image_visible` copied inside the context; an independent reader (IFD walk, raw strip by hand) matches rawpy on
every sensor value of two frames ([r-decodecheck.json](qf-aperture/results/r-decodecheck.json), max difference 0).
Green quincunx filled as the lane did (one linear filter, it cancels in a ratio). Tiles chosen from f/8 round 1
alone (lit, never near clipping, focus-band power 30 times the noise floor, peak inside positions 3 to 29): 335
candidates, 303 kept after clipping and peak checks in all ten runs.

The estimator: for a tile, run X and a probe frame P from the other round, c_X = Re sum F_X conj F_P over the band
after a per-tile sub-pixel placement, over the levels. Its expectation is linear in X's transfer, so the ratio of
X to f/8 through the same probe is an **amplitude** ratio with no noise bias. Every ratio below is amplitude.

Controls first ([ran-refine.log](qf-aperture/results/ran-refine.log)):

| Control | Expected | Read (band starts 0.05 .. 0.30) | Pass |
| --- | --- | --- | --- |
| Probe tiles shuffled | 0 | 0.07, 0.06, 0.01, 0.00, 0.00, 0.00 | yes |
| f/8 planted 0.5 px Gaussian | 0.97, 0.93, 0.86, 0.78, 0.69, 0.59 | 0.97, 0.93, 0.86, 0.79, 0.70, 0.61 | yes |
| f/8 misplaced 0.25 px after placement | falls with frequency (0.94 at 0.30 for a uniform ring) | 1.00 .. 0.89; it fails as it should | yes |
| f/11 over f/8, a known loss | ends near 0.30 | 0.95, 0.87, 0.71, 0.46, 0.15, 0.02 | yes |

The first version placed tiles by the phase in 0.02 to 0.09 cycles/px only, as the lane's cross did. It left
0.1 to 0.3 px between apertures in the detail's own band (defocused content in a tile shifts with the aperture), and
the ratios then depended on the probe by up to 2.5 times at 0.30 ([ran-lowreg.log](qf-aperture/results/ran-lowreg.log)).
A second placement from the phase in 0.10 to 0.20 brings the residual to 0.03 to 0.13 px and the probe dependence
to the size of a real phase difference. Every number below uses it.

| Round 1, amplitude against f/8 | 0.05 | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 |
| --- | --- | --- | --- | --- | --- | --- |
| f/5.6 through f/6.3 r2 / through f/8 r2 | 0.84 / 0.83 | 0.83 / 0.81 | 0.86 / 0.83 | 0.95 / 0.87 | 1.13 / 0.97 | 1.61 / 1.18 |
| f/5.6 magnitude (geometric mean) | 0.837 | 0.819 | 0.843 | 0.907 | 1.044 | 1.376 |
| f/6.3 through f/7.1 r2 / through f/8 r2 | 0.90 / 0.90 | 0.88 / 0.88 | 0.91 / 0.89 | 0.97 / 0.94 | 1.12 / 1.05 | 1.46 / 1.32 |
| **f/6.3 magnitude** | 0.900 | 0.879 | 0.899 | 0.956 | 1.084 | 1.388 |
| f/7.1 through f/6.3 r2 / through f/8 r2 | 0.98 / 0.97 | 0.98 / 0.98 | 1.02 / 1.00 | 1.09 / 1.05 | 1.23 / 1.16 | 1.57 / 1.40 |
| **f/7.1 magnitude** | 0.976 | 0.978 | 1.009 | 1.069 | 1.194 | 1.481 |
| f/11 magnitude | 0.952 | 0.876 | 0.717 | 0.469 | 0.164 | 0.019 |
| Lane, A round 1: f/5.6 / f/6.3 / f/7.1 | 0.85 / 0.91 / 0.98 | 0.83 / 0.88 / 0.97 | 0.85 / 0.90 / 0.99 | 0.91 / 0.96 / 1.04 | 1.06 / 1.10 / 1.14 | 1.47 / 1.50 / 1.41 |

Round 2 agrees within 0.01 to 0.10 (f/7.1 magnitude 0.98, 0.98, 1.02, 1.09, 1.24, 1.55; f/6.3 0.91, 0.89, 0.90,
0.97, 1.12, 1.49). Intervals (5 to 95 %, 512 px blocks) are 0.01 to 0.10 wide to 0.25 and 0.07 to 0.18 at 0.30.
The like-aperture probe reads X high and the f/8 probe reads it low when their detail differs in phase; the
geometric mean is the magnitude and the ratio of the two readings is cos^2 of the phase difference
([rphys.log](qf-aperture/results/rphys.log)): at 0.30, cos 0.94 for f/7.1 and f/6.3, 0.85 for f/5.6. DERIVED.

- **f/7.1: CONFIRMED.** Same pattern and size as the lane's A and B, 0.03 to 0.08 above A at 0.20 to 0.30.
- **f/6.3 by band** (missing from the lane's summary): 0.90, 0.88, 0.90, 0.96, 1.08, 1.39, between f/5.6 and
  f/7.1 as the lane said.
- **f/5.6: LOWERED at 0.30.** Magnitude 1.38 against the lane's 1.47; the part in phase with f/8's detail is only
  1.18. Its middle-band loss (0.82 to 0.84) is confirmed.
- The lane's section 5 table says "median of 288 tiles"; [an.py](../qf-aperture/an.py) computes the ratio of sums.
  The medians of per-tile ratios here are within 0.05 of the ratios of sums to 0.25. CORRECTED (wording).

### 1.2 Noise and level (verdict: CONFIRMED to 0.35, LOWERED above it)

Signal power over one frame's noise power at each run's peak frame, summed over tiles, round 1 (white-noise floor of
the review's per-site model through this pipeline):

| Band start | 0.20 | 0.25 | 0.30 | 0.35 | 0.40 |
| --- | --- | --- | --- | --- | --- |
| f/5.6 | 72 | 29 | 12.5 | 4.8 | 1.6 |
| f/7.1 | 98 | 36 | 12.7 | 3.2 | 0.45 |
| f/8 | 87 | 26 | 5.9 | 0.75 | 0.06 |

The lane's kind of ratio (power, square root) with the noise taken off k times, f/7.1 over f/8: at 0.30, 1.36
(k 0), 1.43 (0.8), 1.46 (1), 1.49 (1.2); at 0.35, 1.39, 1.77, 2.04, 2.68. So to 0.35 a 20 % error in the noise
moves the ratio by 2 %; above 0.35 f/8 has less signal than noise and the ratio is set by the debias. The lane's
0.35-0.40 values (1.86 to 2.57) and everything above should not be quoted; it said as much for 0.40 up only.

Level: tile means over the 33 positions against f/8, by radius from 0 to 1 ([ran-refine.log](qf-aperture/results/ran-refine.log),
LEVELS). f/5.6 0.918 to 0.932 at every radius (so not vignetting at these radii), f/7.1 0.989 to 0.995, f/6.3
1.03 in round 1 and 0.98 in round 2, f/11 1.015 and 0.975. The lane divided each power by the tile's level squared,
so level does not enter its ratios. The c4-pair trap (a level read as detail) is not repeated. CONFIRMED. Read as
f-numbers from the light (f/8 taken as f/8): f/5.88, f/6.10 and f/6.25, f/7.18, f/11.2 and f/11.5. The aperture
blades do not land in the same place twice at f/6.3.

### 1.3 The peak (verdict: CONFIRMED)

Through-focus widths are 90 to 118 units (lane, section 8) against 15-unit spacing: six samples or more per width
for every aperture, so coarse sampling does not penalise the narrower curve. Four peak rules, round 1, f/7.1 over
f/8 at 0.20 / 0.25 / 0.30: at the focus band's peak 1.09 / 1.23 / 1.57; the band's own largest sample 1.08 / 1.21 /
1.52; a parabola through it 1.08 / 1.21 / 1.53; the lane's Gaussian at fixed z0 with free width from s = 6 1.09 /
1.25 / 1.59. f/5.6 and f/6.3 move by at most 0.03 to 0.30. The lane's free width could inflate a height (the flaw it
found in the product), but with 15-unit spacing it does not here; it diverges from 0.35 up, where noise rules.

### 1.4 The null, the furnace, the tiles, colour (verdict: CONFIRMED)

- Null, f/8 round 2 over round 1: 0.99, 0.99, 0.97, 0.94, 0.90 (bands 0.10 to 0.30) through a round-1 probe, 1.00,
  1.00, 0.98, 0.95, 0.92 through a round-2 probe. The lane's 0.99 to 0.88. A probe of the same round as the
  numerator reads it 1 to 7 % higher at 0.25 to 0.30 (f/7.1's null reads 0.97 or 0.99 at 0.25 by probe); in-round
  comparisons do not carry this.
- Furnace: f/8 round-2 tiles whose focus frame ran with the furnace on read 1.00 / 0.99 / 0.92 (bands 0.10-0.20 /
  0.20-0.30 / 0.30-0.40) against 0.98 / 0.93 / 0.85 for those after it. No extra loss on furnace frames; round 2 as
  a whole is softer. Same as the lane.
- Tiles: an independent rule on f/8 round 1 found 1 candidate within radius 0.3 (the lane none); 667 lit tiles lie
  there, out of focus in this window. Ratios do not trend with radius (f/7.1 under 0.45 / over 0.45: 0.99 / 0.99,
  1.13 / 1.11, 1.68 / 1.58 for 0.10-0.20, 0.20-0.30, 0.30-0.40), and diffraction and spherical aberration do not
  depend on field. The centre is UNVERIFIED.
- Colour, coherent, own lattices, bands 0.05 to 0.25, round 1: red f/7.1 0.98, 0.98, 1.03, 1.10; blue f/7.1 0.96,
  0.94, 0.95, 0.95; red f/5.6 0.87, 0.85, 0.92, 1.13; blue f/5.6 0.82, 0.77, 0.77, 0.80. Blue gains nothing at
  f/7.1 and loses most at f/5.6 (spherochromatism), as the lane found.

### 1.5 Physics: diffraction at the measured working aperture

Working f-number fitted on f/11 over f/8 (magnitude, bands to 0.30): N_w = 2.11 N, so f/8 works at about f/17 with
its green band end at 0.42 cycles/px, which matches f/8's own signal ending between 0.35 and 0.45. Measured magnitude
over diffraction's, round 1, f-number from the light (1 = as diffraction-limited as f/8):

| Band start | 0.05 | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 |
| --- | --- | --- | --- | --- | --- | --- |
| f/5.6 (as f/5.88): diffraction 1.07 .. 2.46 | 0.78 | 0.71 | 0.67 | 0.63 | 0.59 | 0.56 |
| f/6.3 (as f/6.10): diffraction 1.07 .. 2.29 | 0.85 | 0.78 | 0.73 | 0.69 | 0.65 | 0.61 |
| f/7.1 (as f/7.18): diffraction 1.03 .. 1.52 | 0.95 | 0.92 | 0.92 | 0.92 | 0.93 | 0.98 |

The aberration share is 2 to 8 % for f/7.1 (flat across bands, as from a little veiling light), 15 to 39 % for
f/6.3 and 22 to 44 % for f/5.6, growing with frequency: spherical aberration from f/6.3 down. f/11 reads 6 to 10 %
above diffraction against f/8 in the low bands, so f/8 itself carries a loss diffraction does not model (shared
aberration, its longer shutter, or both; not separated). The architect's 1.24 and 1.43 are point values; band means
by diffraction are 1.28 (0.25-0.30) and 1.52 (0.30-0.35). DERIVED from MEASURED.

## Part 2: the finished picture

### 2.1 What was rendered

[render.py](qf-aperture/render.py) (lane qh-compute's, adapted: the round's rules, a ticket in the queue, the lock,
33 GB at the start and the owner away, `STREHL_READ_AHEAD_MB=2048`, decode threads 4, pyramid workers 2, a private
`STREHL_CACHE_DIR` and scratch `LOCALAPPDATA`), engine `strehl.exe` built `--locked --release` at `8f00f03b2`
(SHA-256 `97a35cf5…`). The desktop's environment from `jobs.rs` at this head; the owner's render settings from a
scratch copy of `projects.json` are all at the defaults. `STREHL_WARPMAP` was not set: in `stack` it names a sidecar
to load (`merge_cmd.rs`, read); the private cache isolates the solve. Every render: exit 0, the input listing
unchanged, the GPU fold, 33.0 to 33.8 GB at the start, lowest 25.8 GB
([render-batches.txt](qf-aperture/results/render-batches.txt), [render-renders.txt](qf-aperture/results/render-renders.txt)).

**The single-shot default has no restoration.** `optical-restore.rs` restores by default only pixel-shift stacks with
colour carry; a single-shot stack is written unrestored. So the "off" arms are the owner's single-shot pictures. The
first three renders were queued as "on" and were the default; they were renamed "-off" (their log lines in
`render-batches.txt` keep the first names). Restoration on needs a cutoff a single-shot stack cannot measure:

| Arm | Cutoffs R/G/B given | Source | Designed noise rise (0.30-0.50) |
| --- | --- | --- | --- |
| f/8, both rounds | 0.403 / 0.452 / 0.520 | the product's own four-shot fit at the close-up, f/8 (tiled-step0, night 9) | x5.32, x5.47 |
| f/7.1, both rounds | 0.449 / 0.504 / 0.579 | f/8's scaled by 8 / 7.18 (light-derived); DERIVED | x2.50, x2.26 |
| f/5.6 | 0.524 / 0.588 / 0.677 | the product's built-in seed fit at f/5.6 near this focus (`optical-cutoffs.rs`) | x1.60 |
| f/7.1 round 1, "on8" | 0.403 / 0.452 / 0.520 | f/8's, so the restoration's input is f/8's | x5.27 |

The restoration lines are in [mas-restoration-lines.txt](qf-aperture/results/mas-restoration-lines.txt): target
0.70 px for f/8 and f/7.1 (the budget is exceeded even there), 0.63 px for f/5.6.

Development for the crops: the owner's GlitterWeevil preset (scratch copy of `develop-presets.json`), its spatial
look fitted once on f/8 round 1's master, exported by the product's export path (`step-pair-develop`, built here)
with one display placement for every arm. The backdrop key, which the desktop seeds when a picture is opened, was
left out; it acts on the ground only. Recipe: [dev-base-recipe.json](qf-aperture/results/dev-base-recipe.json).

### 2.2 Detail by band in the masters ([mas.py](qf-aperture/mas.py), [mas-off.log](qf-aperture/results/mas-off.log), [mas-on.log](qf-aperture/results/mas-on.log))

4,000 detail tiles and 3,000 flat tiles, 64 px, chosen on f/8 round 1's default master alone. Three measures, all
amplitude, all at equal level (each tile's power over its own level squared): **power** (registration-free, noise
from the flat tiles' temporal noise taken off), the **same-aperture cross** between the two rounds (noise-free), and
the coherent gain through a probe (it varies by probe as in part 1; [mas-off.log](qf-aperture/results/mas-off.log)).

| f/7.1 over f/8, band start | 0.05 | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 | 0.35 up |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Off, power, r1 / r2 | 0.98 / 0.97 | 0.97 / 0.97 | 0.99 / 1.00 | 1.03 / 1.05 | 1.09 / 1.11 | 1.10 / 1.11 | no signal |
| Off, same-aperture cross | 0.97 | 0.97 | 0.99 | 1.04 | 1.12 | 1.20 | no signal |
| Off, null f/8 r2 / r1 (power) | 1.00 | 1.00 | 0.99 | 0.97 | 0.97 | 0.97 | |
| On (own cutoffs), power r1 / r2 | 0.94 / 0.91 | 0.92 / 0.90 | 0.92 / 0.90 | 0.92 / 0.92 | 0.91 / 0.91 | 0.78 / 0.77 | |
| On, same-aperture cross | 0.93 | 0.91 | 0.91 | 0.92 | 0.92 | 0.77 | |
| On8 (f/8's cutoff), power r1 | 0.94 | 0.94 | 0.96 | 0.99 | 1.04 | 1.02 | |
| On, null f/8 r2 / r1 (power) | 1.02 | 1.01 | 1.00 | 0.99 | 0.98 | 0.99 | |
| f/5.6 r1, off / on (power) | 0.85 / 0.80 | 0.80 / 0.73 | 0.81 / 0.72 | 0.88 / 0.74 | 0.98 / 0.76 | 1.06 / 0.67 | |

- The fold keeps a part of the frames' fine-band gain: at 0.30, 1.48 in the frames becomes 1.10 to 1.20 in the
  default master; from 0.35 up neither master carries measurable signal (same-aperture cross per tile 2.6 times
  the noise for f/8, below zero for f/7.1). The master's power measure is pulled toward 1 by noise left in the
  detail tiles (the flat tiles lie out of focus, where the fold averages), so the cross is the better upper reading.
- With the restoration on, f/8 gets more gain: the restoration's model, given cutoffs in the ratio of diffraction,
  believes f/7.1's system is 14 to 30 % sharper at 0.2 to 0.3 (0.50 / 0.26 against 0.44 / 0.20), while the default
  masters show 4 to 20 %. It gives f/7.1 less lift and the finished f/7.1 is softer. Given f/8's cutoff, f/7.1
  comes out level with f/8 (-6 to +4 %).

### 2.3 Grain ([mgrain.log](qf-aperture/results/mgrain.log))

Flat tiles (out of focus) show the fold's noise, not the restoration's: f/7.1 over f/8 temporal noise 1.00 to 1.01
off and 0.98 to 1.01 on. On the detail tiles, past f/8's band end (0.40 to 0.50, where f/8 has no signal), f/7.1 over
f/8, amplitude:

| | 0.35-0.40 | 0.40-0.45 | 0.45-0.50 |
| --- | --- | --- | --- |
| Off, r1 / r2 | 1.02 / 1.04 | 0.98 / 0.99 | 0.98 / 0.97 |
| On (own cutoffs), r1 / r2 | 0.57 / 0.55 | 0.86 / 0.78 | 1.00 / 0.98 |
| On8 (f/8's cutoff) | 0.96 | 0.96 | 0.93 |
| Null f/8 on, r2 / r1 | 1.02 | 1.01 | 0.95 |

The restoration lifts f/8's 0.35-0.40 band 2.6 times in amplitude (on over off), f/7.1's 1.45 times: there f/8 has
almost no signal, so the lift is grain. MEASURED; DERIVED that it is grain.

### 2.4 What the owner would see

- Native crops, same places, one display transform (places by rule before looking; [rcrops.py](qf-aperture/rcrops.py)):
  [off-fine](qf-aperture/crops/off-fine-native-x1472-y1632-384px.png),
  [off-typical](qf-aperture/crops/off-typical-native-x928-y2528-384px.png),
  [on-glint](qf-aperture/crops/on-glint-native-x1696-y3872-384px.png),
  [on-typical 3x aid](qf-aperture/crops/on-typical-aid3x-x1056-y2656-128px.png), and the rest in the folder. At native
  size f/8 and f/7.1 of both rounds look the same to me at every place, off and on. f/5.6 is a shade darker (8 %
  less light, one transform) and visibly softer on the glints and scale edges, with a faint haze. At 3x the same.
  ARGUED.
- Web size (the owner's Web numbers: 2546 px, Mitchell, output sharpening; [mweb-off.log](qf-aperture/results/mweb-off.log)):
  f/7.1 over f/8 0.97 to 0.98 off and 0.93 to 0.98 on, null 0.99 to 1.00; f/5.6 0.87 to 0.96. One Web pixel is 3.7
  master pixels, so f/7.1's gain (0.20 cycles/px and up) lies past the Web picture's Nyquist; what remains is its
  3 % middle-band deficit. Nothing an owner would see. MEASURED / ARGUED.

## Part 3: the answers

### Which aperture for the close-up

**f/8, the standing choice.** f/7.1 is equal in a finished picture: a small fine-band gain with the restoration off,
spent by the restoration on less lift (or neither gained nor lost with f/8's cutoff), invisible at native and Web
size. Its other difference is a 0.8 s shutter against 1 s; its depth of field is about 10 %
shallower (FWHM 106 against 118 units, lane section 8). f/6.3 and f/5.6 lose 10 to 20 % of the middle bands in the
frames and keep the loss through the fold and the restoration. Confidence: high that f/5.6 and f/6.3 are worse; high
that f/7.1 shows no visible gain on this subject in single-shot; moderate for four-shot, which was not rendered.

### Is a four-shot night pair still needed

Not to keep f/8. Only if the root wants to know whether f/7.1's lower restoration lift (less grain at equal target)
is worth having in four-shot: then f/8, f/7.1, f/7.1, f/8, four-shot, heating held, f/7.1 at 0.8 s (its RAW level is
already 0.994 of f/8's), read restoration-off and as made, with each capture measuring its own cutoff (four-shot can),
which removes this review's derived f/7.1 cutoff. No f/5.6 arm: its loss is in the frames' middle bands and no
restoration here recovered it. Low priority.

### Why the product's comparison flips, and the cure ([rflip.py](qf-aperture/rflip.py), [rflip.log](qf-aperture/results/rflip.log))

- **The account is right. VERIFIED by reading:** `aperture-check-cmd.rs` `fit_arm` fits each ring's height at the
  focus band's z0 with `gauss_fit(.., Some(z0))`, its own width free on `S_MIN` 10 to `S_MAX` 80; `capture-measure.rs`
  `arms` spaces nine frames `ARM_SPACING_CLUSTERS` 3 cluster spacings apart (0.6 sharp depths, about 72 units here).
  A narrow width with z0 between frames divides by a small sum of g^2. `good` checks only the focus fit's width.
  The negative sign of content from 0.25 to 0.42 folded into the lattice cross is DERIVED (the lane's), not measured.
- **Imitated on this data** (coherent curves, f/8 every 2nd frame, the arm every 5th from each start offset, nine
  frames about each tile's focus, which is kinder than the product's fixed centre):

| Rule for a ring's width, arm every 75 units | f/7.1 over f/8, 0.25 / 0.30 | Spread over 5 offsets (max/min) |
| --- | --- | --- |
| free from s 10 (the product) | 1.81 to 23.8 / 5.1 to 25.9 | up to 13x |
| tied to the focus band's width (cure 2) | 1.13 to 1.16 / 1.38 to 1.43 | 1.02 to 1.03 (f/5.6: 1.3 to 1.7) |
| floored at the arm's spacing | 0.84 to 0.87 / 1.00 to 1.05 | 1.04, but biased low |
| arm every 30 units, free or tied (cure 1) | 1.13 to 1.20 / 1.39 to 1.52 | 1.01 to 1.03 for each rule |
| dense, every frame | 1.18 / 1.47 | |

- **The cure, corrected:** cure 1 (arms as dense as the reference, 30 units or less) is what makes it repeatable;
  free and tied widths then agree within 0.05 at 0.25 and 0.11 at 0.30. Cure 2 alone is not enough: tying the width fixes f/7.1 but not f/5.6, whose focus
  fit itself is unstable at 75 units; flooring the width at the spacing is stable but reads the sparse arm 10 to 31 %
  low (0.10 to 0.30), so it would always choose the reference. Cures 3 to 5 (sampling error, bands reported apart, a wider
  grid for f/11) stand as proposed. Dense arms cost frames: 15 to 17 a run instead of 9.

## Corrections to the lane's record

1. Section 12, *"f/8 against f/5.6 is the informative pair"*. Read: "f/5.6's middle-band loss (0.82 to 0.84 in the
   frames) stays in the finished picture (0.80 to 0.88 restoration off, 0.72 to 0.80 on, single-shot); no pair at
   f/5.6 is needed." MEASURED (review section 2.2).
2. Section 12, *"Expected here: a finished f/7.1 picture equal to f/8's in the middle band and a few per cent ahead
   in the fine band"*. Read: "Single-shot, default (restoration off): 3 % behind in the middle bands, 3 to 20 % ahead
   from 0.20 to 0.35, equal grain. Restoration on: 8 % behind with much less grain (cutoffs scaled to the aperture),
   or level (f/8's cutoff). Invisible at native and Web size." MEASURED.
3. The answer and section 5, f/5.6 at 0.30-0.35, *"1.5 times f/8's"*. Read: "1.38 in magnitude (1.18 of it in phase
   with f/8's detail)". MEASURED.
4. Section 5's caption *"median of 288 tiles"*. Read "ratio of sums over 288 tiles" (an.py `ratio`).
5. Sections 5 and the answer quote 0.35-0.40 ratios (1.86, 2.34). Add: "f/8's signal there is under its noise per
   frame; the ratio moves from 1.39 to 2.68 as the noise taken off moves by plus or minus 20 %. Not a measurement."
6. Section 11's cure item 2. Read: "Tying a ring's width to the focus band's helps but does not stop the spread for
   f/5.6; a floor at the spacing biases sparse arms low. Item 1 (denser arms) is required." MEASURED (rflip).

## What a reviewer of this review should attack

- The f/7.1 restoration cutoff is derived by diffraction scaling; a four-shot fit could differ, which moves the
  "on" arms' outcome between my two bounds (own scaled cutoff, f/8's cutoff).
- The master power measure keeps some noise on detail tiles; the same-aperture cross is noise-free but needs the two
  rounds placed alike (the f/8 masters place on each other within 0.06 px rms by the affine, the f/7.1 masters on
  f/8's within 1.2 to 1.9 px before the per-tile placement). Probe readings of the masters vary from 0.96 to 1.34 at 0.30.
- One subject, off-axis tiles only, single-shot only.

## Commands (exit codes captured; logs in scratch until deleted)

- `cargo build --locked --release -p strehl-cli --bin strehl -p strehl-raw-codec --bin strehl-raw-archive` exit 0
  ("Compiling strehl-cli", "Compiling strehl-raw-codec"); `cargo build --locked --release -p strehl-edit --example
  step-pair-develop` exit 0 ("Compiling strehl-edit"). No product code changed, so no tests, clippy or fmt.
- `python -I rscan.py units`, `selftest` (a planted (+6, -4) shift read back), `decodecheck`, `ref`, `spec` (all ten
  runs): exit 0 each. A first `spec` placed runs by the frame's central 2048 px and read shifts of 20 to 90 px that
  jumped between frames; it was stopped by its pid, its outputs deleted and the placement rebuilt on the detail
  windows (rscan.py header).
- `python -I ran.py all` (low-band placement, kept as ran-lowreg.*) and `ran.py all refine`: exit 0.
  `python -I rphys.py` exit 0. `python -I rflip.py refine` exit 0.
- Renders: 11 runs of `render.py` through `batch.sh` with [queue1.txt](qf-aperture/queue1.txt) and
  [queue2.txt](qf-aperture/queue2.txt), exit 0 each; the first batch was stopped by its shells' pids after three
  renders, when the default proved to be restoration off (its five "-off" lines would have repeated them).
- `python -I mas.py select`, `place` (11 masters), `report off`, `report on`, `restlines`; `mgrain.py`; `mweb.py off`,
  `on`; `rcrops.py off`, `on`: exit 0 each. `step-pair-develop fit` and 11 `export`s: exit 0.

## Rules kept, files kept and deleted

- Captures read only; every render's input listing unchanged. Under `%LOCALAPPDATA%\strehl` only `develop-presets.json`,
  `export-presets.json` and `projects.json` were copied to scratch and read. No speed measured or quoted. Python
  processes under 3 GB each. Processes stopped: my own scan (pid 71724) and my own batch shells (108784, 110044),
  by id.
- In git: scripts, results tables, crops (about 10 MB). Scratch `C:\strehl-scratch\impl\qf-review-aperture\`: the
  renders, developed pictures, tile spectra and the scratch copies of the owner's files were deleted after the numbers
  were recorded; nothing large is kept. The worktree's `target` is left for the root.
