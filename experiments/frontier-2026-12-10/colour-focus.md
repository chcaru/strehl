# Frontier 2026-12-10, colour-focus lane: axial colour on four-shot stacks

Ledger row `frontier-colour-focus-2026-12-10`. Owned paths: this file and
[colour-focus/](colour-focus/). Author-run; not independently reviewed. Nothing was implemented in
the engine and no engine source was changed; every arm below is a Python prototype on crops.

## Question

The fold elects on green luma and replays one weight map per band into all twelve planes of a
four-shot frame (red, green and blue at each of the four sites;
[site-lift spec](../../docs/proposals/2026-12-site-lift-fold-spec.md) section 1.2; `fold.wgsl`
`level` and `accum`, one shared `den` per level; `pyramid.rs` "Elect on GREEN alone"). The lens has
axial colour, so red and blue are sharpest in other planes than green. How much red and blue detail
does the green election cost on today's stacks, and what does a per-channel election return?

Root's hypothesis: with red 5.5 planes from green and a fine-band through-focus width of 5.4-6.5
planes, red taken at green's focus keeps about 8 % of its finest-band power and 20-40 % of the band
below.

## Answer in short

- **The offset is a property of the focus distance, and it is large only near the lens's closest
  focus.** MEASURED, red against green: +51 units at 62,700 (f/8), +47 at 61,700 (f/5.6),
  +33..+37 at 56,500 (f/8; +34..+37 at f/5.6), +6..7 at 22,600 (f/8 and f/5.6 alike), +4 at 20,200. Blue: +13.5,
  +12..15, +6..+9 (f/8; +4..+9 at f/5.6), +8..10, +6..8. Positive means the colour is sharp at larger lens units.
- **Cost of the green election, at the frames:** at closest focus red keeps 0.77 of its B1 power and
  0.65 of B2 at f/8 (amplitude 0.88 and 0.81), 0.76 / 0.61 / 0.69 of B1 / B2 / B3 at f/5.6; blue keeps
  0.96-0.98 (0.82 of B3 at f/5.6). The engine's fold-only master of M1 pays exactly that: red at 0.75 / 0.68
  of green's delivery in B1 / B2 (MEASURED, `master_rgb.py`). At 20,000-23,000 red keeps
  0.95-0.99 and blue 0.91-0.97. The hypothesis's 8 % paired an offset measured at closest focus with
  band widths measured at 22,000; at closest focus the bands are twice as wide in lens units (and at
  f/8 there red has no B3 signal at all: diffraction).
- **What a per-colour election returns (emulated fold on crops, closest focus):** red signal amplitude
  x 1.11-1.17 in B1 and x 1.19-1.27 in B2 (f/8 and f/5.6 crops alike), at no more noise, with green's
  weights shifted along the plane axis by the measured offset; the offset reversed gives x 0.67-0.72
  and x 0.52-0.56. After the carried-colour finish (which lends red green's finest detail) x 1.08-1.13,
  and the false colour around fine detail on the neutral targets falls by 6-31 %. Electing red on its own energy reads higher
  still but at 1.8-2.7 times the B3 noise power, and part of its reading is the selector's own bias.
- At 20,000-23,000 there is nothing to return (x 0.98-1.00 on the butterfly wing).
- **A lens offset applied blindly is not safe.** On one of two crops of tonight's green scarab head the fixed
  shift lost 12-16 % of red amplitude (it gained 9-10 % on the other). Blending the shared and the shifted
  fold per cell on the colour's own pooled evidence kept 60-100 % of the gain where there is one (by how sharply it chooses) and lost
  nothing on the scarab. That is the form specified.
- Specification below: CF1 the election (a ring of green weight maps in the device fold, two candidates for
  red), CF2 the
  offset record, CF3 the stages that must follow the election, CF4 capture, CF5 two side findings.

## Method

Scripts in [colour-focus/](colour-focus/); scratch `C:\strehl-scratch\frontier\colour-focus`;
captures read only (RAWs restored into scratch, decoded with rawpy, deleted at once, by the audit
capture lane's `common.decode`).

- `measure_rgb.py`: per base group, the four members assembled with the camera's fixed sequence
  into full-resolution **R, Ga, Gb, B** (Ga is green from the member whose photosite at the site is
  G1, Gb from the G2 one; red and blue have one member per site; nominal assembly). On the audit's
  256 px tiles and bands (B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/photosite; axis bins out):
  - **pair power**: the real cross-power of a channel in plane k and in plane k-1, after the tile's
    translation between the two planes (measured on green: band-passed cross-correlation, phase-slope
    refinement; the plane pair's robust similarity stands in where a tile has no peak) is removed as a
    phase ramp. Two planes have independent noise, so this is signal only, **the same estimator for
    red, green and blue**. Through focus it follows the power curve, centred between the two planes.
  - the red-green and blue-green cross terms across the pair (`pairx`), from which the pair power of
    an **own band** `c - s G` follows for any green-band share s without a second run;
  - the audit's in-group Ga x Gb cross-power, each channel's auto power, the in-plane displacement of
    red and blue against green, levels and clipped share.
- `analyse_rgb.py`: per tile, band and channel a fit `A exp(-4 ln2 (z - z0)^2 / W^2) + C` of the pair
  power against the pair's mid focus (W is the full width at half maximum of the POWER curve, lens
  units); pairs with a clipped sample in the tile are left out. Subject tiles: green's fit valid (peak
  inside the run by two pairs, W 1.5-40 steps, A at least 8 x the fit residual's scatter, an unclipped
  pair within W/4 of the peak); a colour's fit is kept under the same rules. `d_c = z0_c - z0_G`.
  The cost of the green election: `kept = exp(-4 ln2 d^2 / W_c^2)` (fit) and the colour's curve read
  at green's focus over its fitted peak (data).
- Why not the audit's in-group cross-power for green: on M1's plane 15 the in-group Ga x Gb
  cross-power in B3 is 2.5 DN^2 where the adjacent-plane pair power of the same green is 40-45 DN^2.
  Inside a group Ga and Gb at one site come from different members, and member misplacement turns
  their cross-power near Nyquist negative (the audit's zipper signature); between planes that pattern
  is not shared. The audit's B3 "signal" is a lower bound by a large factor at closest focus.
- `extract_crops.py`, `register_crops.py`, `cube_offsets.py`, `fold_arms.py`, `view_arms.py`: the
  prototype (section "What a per-colour election returns").
- `render.py`, `master_rgb.py`: engine masters and their red and blue against the frames.

### Controls (run before the numbers were read)

| Control | Expect | Read |
| --- | --- | --- |
| Planted translation between two synthetic tile sets, (0.3, -0.2), (2.4, 1.1), (-3.7, 0.45) px | read back; pair/auto about 1 with the ramp | (0.298, -0.198), (2.398, 1.098), (-3.699, 0.449); pair/auto 1.00 / 0.99 / 0.93-0.96 with the ramp, 0.38 / -0.27 / -0.05 without at 2.4 px (the B3 shortfall is the plant's own cubic resampling) |
| Half-spectrum band sums against the audit's `bands.pair_powers` | identical | ratio 1.00000 in every tile and band |
| Assembly against a synthetic scene with a distinct image per colour | exact | max error 0.0 for R, Ga, Gb, B; Ga, Gb equal the audit's `assemble_greens` |
| **Ga against Gb** (same estimator, independent sites) | d = 0 | M1 B1 0.00 units (16-84 %: -0.11..+0.11), B2 +0.02 (-0.18..+0.26), B3 -0.1 (-2.3..+2.1); every other stack within 0.04 units in every band |
| **Planted plane shift**: red's series re-indexed by 3 planes (39 units; M1) | d moves by -39 | B1 51.0 -> 9.8 (-41.2), B2 51.9 -> 10.6 (-41.3): 6 % over, from the three pairs the plant removes at the end of the run where red peaks |
| Tile colour (`by_colour.py`): neutral tiles against coloured ones | same offset if it is the lens | butterfly f/8 red +6.3 (neutral, 70 tiles) against +7.2 (red-rich, 117); blue +8.5 against +7.8 |

What fools it. (1) A tile whose red comes from another kind of surface than its green (glints on a
coloured body focus at the lamp's mirror image); neutral subjects and the neutral-tile split guard
it. (2) A run that ends near a colour's peak pulls the fit (the plant's 6 %). (3) Member misplacement
lowers every colour's fine-band pair power alike and does not move a peak. (4) A channel is a mixture
of light of several wavelengths; its offset is the mixture's (see "Own bands").

## Results

### The lens table

Offsets in lens units, medians over subject tiles; W is green's power FWHM; "kept" is the share of the
colour's band power left at green's focus (fit; the data column of `summarise.py` agrees within
0.02). Positive: the colour is sharp at larger lens units, that is with the lens set nearer its
closest focus.

| Stack | f-number | Focus position | Step | Red d, B1 / B2 | Blue d, B1 / B2 | W_G B1 / B2 / B3 | Red kept B1 / B2 | Blue kept B1 / B2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M1, PLA print and razor (`stack-1796815577662-6379`) | 8 | 62,706 | 13 | +51.1 / +52.0 | +13.5 / +13.5 | 148 / 109 / 141 | 0.77 / 0.65 | 0.98 / 0.96 |
| coin cell, capture 3 (`stack-1794689780304-11226`, every second plane) | 5.6 | 61,742 | 8 | +46.9 / +46.6 | +14.7 / +12.4 | 144 / 107 / 83 | 0.76 / 0.61 | 0.97 / 0.96 |
| dense, green scarab head (tonight, four chunks, every third plane) | 8 | 56,582 | 6 | +37.4 / +32.6 | +8.6 / +5.7 | 187 / 149 / 165 (tiles; slope-broadened) | 0.87 / 0.88 (overstated, see below) | 1.00 / 0.99 |
| dense, green scarab head (tonight, four chunks, every third plane) | 5.6 | 56,601 | 6 | +37.2 / +33.6 | +8.5 / +4.5 | 181 / 142 / 141 (tiles; slope-broadened) | 0.87 / 0.90 (overstated, see below) | 0.99 / 0.99 |
| butterfly (`stack-1796648455445-2293`) | 8 | 22,572 | 8 | +6.9 / +7.3 | +8.1 / +7.2 | 82 / 52 / 45 | 0.98 / 0.95 | 0.97 / 0.95 |
| the same butterfly (`stack-1796590004308-2293`) | 5.6 | 22,580 | 8 | +6.3 / +7.4 | +9.8 / +8.2 | 79 / 61 / 50 | 0.98 / 0.96 | 0.95 / 0.95 |
| green scarab (`stack-1796268703331-23913`, every second plane) | 5.6 | 20,163 | 7 | +3.7 / +4.3 | +8.5 / +6.2 | 65 / 50 / 39 | 0.99 / 0.97 | 0.95 / 0.95 |

All MEASURED. B3: coin f/5.6 red +35.8 units (kept 0.69 fit, 0.69 data), blue +26.4 (0.82);
butterfly f/8 red +6.2 (0.96), blue +8.5 (0.92); butterfly f/5.6 red +6.4 (0.95), blue +9.6 (0.91);
scarab red +4.2 (0.96), blue +5.7 (0.94). M1 has no usable red B3: at f/8 and closest focus red's B3
pair power is 0.5 DN^2 against green's 40 (red's diffraction cutoff is near 0.33 cy/px there), 186
tiles fit and they scatter from +10 to +113 units; blue B3 +20 (0.92). So the worst red figure on
today's stacks is 0.61 of B2 power at f/5.6 and closest focus, and where red has B3 signal at all it
keeps 0.69 of it, not 0.08.

- **By aperture:** the same butterfly at f/8 and f/5.6 differs by less than 2 units in either colour. At 56,500 the dense stacks read red +37.4 / +32.6 units at f/8 and +37.2 / +33.6 at f/5.6 (standard errors 3.4 and 3.4 units in B1, 38 and 38 tiles), blue +8.6 / +5.7 and +8.5 / +4.5.
- **By field position (M1):** red is uniform (B1 by radius 50.6 / 50.0 / 51.4 / 51.3 / 51.6 / 50.5
  from centre to corner; a fitted field's tilts are 4-7 units across the frame, which is the target's
  own slope leaking in at the 10 % level). Blue rises from 10.5 at the centre to 16.2 at the edge.
  On the coin cell at f/5.6 red reads 47.7 / 48.7 / 43.9 units by radius (thirds of the half-diagonal)
  and blue 11.7 / 13.5 / 20.4: the earlier report of red falling from 5.9 planes at the centre to 1.9
  at the corner (demosaiced single-shot planes, 64 px tiles) is not there in the four-shot run.
- **By focus distance:** the table. Red: +4 at 20,200, +7 at 22,600, +33..+37 at 56,500, +47 at 61,700, +51 at
  62,700 units: about 0.8 units per 1,000 units of focus position up to 56,500 and about 2.7 per 1,000 beyond.
  The dense stacks' tile widths and kept figures are not comparable with the other rows: the cuticle slopes
  about 1.3 units per px, so a 256 px tile spans 330 units and its curve is that much wider. On 128 px blocks
  of the two crops green's widths are 135-152 / 103-126 units, with which red keeps about 0.84 / 0.80 at f/8. In units of the B2 band width the red offset is 0.39-0.48 at
  closest focus and 0.09-0.13 at 20,000-23,000.
- The earlier figure (capture 3, +5.5 frames = 42-44 units) holds; it was taken at 61,050-61,898.

### Own bands

A red photosite also passes green-band light, which the lens focuses where it focuses green
(`optics.rs` `ColourComponents`, written for lateral colour: share 0.18 of green's raw signal in red's,
0.17 in blue's). The red channel's curve is then a mixture and the table's offsets are the mixture's.
On M1 (`m/m1x`, the rerun with cross terms):

- The share, measured three ways on this neutral target under tonight's lamp: (a) the red-green
  cross term over twice green's pair power at green's focus falls with radius as lateral colour
  decorrelates red's own band from green and settles at **0.09-0.11 in B2** beyond 0.4 of the
  half-diagonal (0.06-0.08 in B3); (b) on the outer tiles, where the two parts add in power, the
  own-band offset is largest at s about 0.08 (50.2, 51.7, 52.0, 51.5 units at s = 0, 0.04, 0.08,
  0.12); (c) the false colour of the by-component fold (below) is least at s 0.09 (0.53 of today's)
  and rises again at 0.18 (0.64) and 0.30 (1.16). So **s_R is about 0.10 here, not 0.18** (MEASURED,
  one target, one lamp). Blue cannot be read this way (its lateral colour is too small to
  decorrelate); 0.09 is used for both below.
- With s = 0.09: red's own band +57.1 / +54.7 units (B1 / B2), keeping 0.71 / 0.62 at green's focus;
  blue's +16.9 / +16.5, keeping 0.97 / 0.94. On a neutral subject the own band is 6 units further out
  than the channel: the split matters little there. It matters on a saturated subject, where a
  channel can be mostly the other band's light (tonight's green scarab: raw R/G 0.27 against a neutral 0.475. Its tiles' red energy still peaks +37 / +33
  units from green's, own band +42 / +40 with s 0.09, like a neutral subject at that focus distance, so the
  channel's energy there is not green-band light. But the energy peak did not predict where the fold should
  take red on one of two crops; see "On the green scarab's head").

### In the engine's master

One master of M1 ran: fold only (`STREHL_OPTICAL_RESTORE=off STREHL_CARRY_RGB=raw`, `--demosaic`, full
resolution, camera-native channels; engine 3fa3a84c3, device fold, 55 s; `render.py m1-foldraw`).
`master_rgb.py` takes, per subject tile and band, the master's band power in contrast units over the frames'
pair power at the colour's own focus (T2), and red's and blue's T2 over green's, which is what the green
election costs them; `kept` is the same cost predicted from the frames:

| Band | Tiles | T2 green | Red T2 / T2 green | Red kept (frames) | Blue T2 / T2 green | Blue kept (frames) |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | 645 | 0.995 | 0.745 (se 0.002, 510 tiles) | 0.765 | 0.961 (630 tiles) | 0.981 |
| B2 | 648 | 0.912 | 0.676 (se 0.002, 519 tiles) | 0.646 | 0.949 (636 tiles) | 0.961 |
| B3 | 641 | 0.786 | 0.54 (se 0.05, 139 tiles; noise, not read) | n/a | 0.782 (626 tiles) | 0.915 |

MEASURED. **The engine's fold delivers red at 0.75 (B1) and 0.68 (B2) of what it delivers of green, measured
against what the frames hold at each colour's own focus; the frames predicted 0.77 and 0.65.** Blue 0.96 and
0.95 against 0.98 and 0.96. Noise bias: the master's auto power includes its own noise, which is negligible in
B1 and B2 on this target and not in B3; red's B3 row is noise, and blue's B3 (0.78 against 0.92) was not chased.
Fooled by a wrong tile correspondence (the master's lattice against the frames': the tile mean and the window
make band power insensitive to a few px; the outer two rings of tiles are left out).

The master with current defaults (restoration and the carried-colour smoothing on) waited on the shared
render lock and did not run. Its red is green plus the 1 px-smoothed difference, so on a neutral subject
its deficit above about 0.15 cy/px is covered by green's detail (the emulation's carried rows); UNVERIFIED
on the engine.

### Lateral colour through focus

In-plane displacement of red and blue against green, fitted over the frame with translation + scale,
at the plane nearest green's focus and at the plane nearest the colour's own (`lateral.py`):

| Stack | Colour | At green's focus | At the colour's own focus | Own minus green, per tile |
| --- | --- | --- | --- | --- |
| M1, 62,706 | red | -825 ppm, t (-0.42, +0.10) px | -857 ppm, t (-0.28, +0.15) px | median (+0.12, +0.08) px, rms 0.26 px |
| M1 | blue | +240 ppm, t (+0.23, -0.13) | +236 ppm, t (+0.26, -0.13) | (+0.03, 0.00), rms 0.04 |
| coin f/5.6, 61,742 | red | -719 ppm, t (-0.38, +0.11) | -785 ppm, t (+0.20, +0.24) | (+0.51, +0.19), rms 0.68 |
| coin f/5.6 | blue | +246 ppm, t (+0.13, -0.09) | +242 ppm, t (+0.22, -0.08) | (+0.09, 0.00), rms 0.13 |
| butterfly f/8, 22,572 | red | -162 ppm, t (-0.14, +0.02) | -163 ppm, t (-0.14, +0.03) | (0.00, 0.00), rms 0.09 |
| butterfly f/8 | blue | -36 ppm | -42 ppm | (+0.01, 0.00), rms 0.05 |
| green scarab f/5.6, 20,163 | red | -114 ppm | -114 ppm | (0.00, 0.00), rms 0.09 |

MEASURED. At closest focus red read at its own focus sits 0.15 px (and 32 ppm, 0.18 px at the
corner) from where the defocused red read at green's focus sits at f/8, and 0.5 px (and 66 ppm) at
f/5.6, where the defocused red's blur is larger and lopsided; blue moves under 0.1 px. In the fused
crops (next section) the similarity that places red on green differs between today's rule and the
shifted one by 0.2-0.5 px of translation, which also contains the registration chain's drift over
four planes. Either way: **a lateral-colour correction measured on a picture elected the old way is
0.2-0.7 px wrong for red elected the new way at closest focus**; measured on the new picture it is one
smooth field as before (residual after the fit 0.07-0.13 px against 0.10-0.18 today on the two
textured M1 crops). Lateral colour itself changes fivefold with focus distance (-825 against -162 ppm
red), which is the per-capture refinement's job already.

### What a per-colour election returns (prototype)

`extract_crops.py` cuts 512 px crops of every plane; `register_crops.py` registers them on green
(adjacent-plane block shifts, translation + scale + rotation per pair, composed, one cubic B-spline
resample per channel; residual between adjacent registered planes 0.04-0.12 px on M1, 0.08 px on the
butterfly wing, 0.26 px on the coin); `fold_arms.py` folds them with an emulation of the pyramid fold
(Laplacian pyramid at full resolution, smoothed squared green coefficient, floor 2 x modelled noise,
soft-power exponents 8 / 5.6 / 4, mean fallback; no pooled evidence, ensemble gate, hull clamp or
site lift). Arms share everything but the weights of red and blue:

- **shared**: today's rule.
- **shifted**: colour c of plane k takes green's weight of plane k - D_c (linear between planes; at
  the stack's ends the weights go to the end plane).
- **placebo**: shifted with the offsets reversed.
- **own**: each colour elects on its own band energy and noise floor.
- **component0 / component**: the channel is split into own band `c - s G` and `s G`; the own band is
  folded with green's weights unshifted (component0) or shifted by the own band's offset (component),
  placed on green by its own similarity, and `s x` fused green is added back.

Each arm's red and blue are placed on its green by one similarity measured on that arm (what the
per-capture refinement does). Scores come from two independent folds, of the even and of the odd
planes with the offsets halved: signal = their cross-power, noise = mean auto-power minus signal.
False colour is the signal amplitude of (c / mean - G / mean) in 0.05-0.25 cy/px; its control, red
moved 0.5 px in the shared arm, reads +4 to +16 %, so it is a blunt instrument for misplacement and a
fair one for a blur mismatch. The half folds sample focus at twice the cube's step, so a fractional
shift is handicapped against the full stack.

Red signal amplitude against shared, B1 / B2, and noise power in B3 (M1: f/8, closest focus, offsets
3.96 / 1.04 planes, own bands 4.3 / 1.28, s 0.09):

| Crop | shifted | placebo | own | component0 | component | Noise B3: shifted / own |
| --- | --- | --- | --- | --- | --- | --- |
| M1 PLA layers (neutral, matte) | 1.14 / 1.19 | 0.67 / 0.54 | 1.22 / 1.27 | 1.06 / 1.16 | 1.24 / 1.40 | see note / 2.7 |
| M1 blade lettering | 1.15 / 1.23 | 0.70 / 0.56 | 1.24 / 1.37 | 1.12 / 1.18 | 1.30 / 1.42 | 1.3 / 2.6 |
| M1 blade bevel (edge) | 1.17 / 1.27 | 0.68 / 0.55 | 1.25 / 1.36 | n/a | 1.22 / 1.36 | 1.3 / 1.8 |
| coin dimples, f/5.6 (every plane; 5.6 / 1.5 planes, own bands 6.6 / 2.1) | 1.14 / 1.25 | 0.70 / 0.52 | 1.30 / 1.41 | 1.00 / 1.01 | 1.19 / 1.35 | 0.6 / 1.3 |
| coin rim, f/5.6 | 1.11 / 1.22 | 0.72 / 0.54 | 1.33 / 1.47 | 1.02 / 1.10 | 1.17 / 1.35 | 0.75 / 1.8 |
| butterfly wing, f/8 (0.86 / 1.0 planes) | 0.99 / 0.98 | 0.96 / 0.92 | 1.00 / 1.02 | n/a | n/a | 0.8 / 1.1 |

MEASURED on the emulation. Blue: shifted 0.99-1.00 / 0.97-1.00, own 1.07-1.18 / 1.08-1.18 with 1.7-2.5
times the B3 noise power. After the carried-colour finish (red and blue = green plus their difference
from green smoothed at 1 px, `colour-carry.rs` `smooth_chroma`): shifted 1.09-1.13 / 1.08-1.09,
component 1.14-1.25 / 1.14-1.19, placebo 0.73-0.76 / 0.78-0.83; false colour against shared: PLA 0.69
(shifted), 0.53 (component), 1.84 (placebo); lettering 0.93, 0.80, 1.30; coin dimples 0.83, 0.80, 1.57;
coin rim 0.94, 0.88, 1.61; bevel 1.11, 1.06, 1.14 (the bevel's grind marks are diffraction-coloured, so
its "false colour" is mostly real colour getting sharper).

How to read it:

- shifted matches what the frames promised: kept 0.77 / 0.65 predicts 1.14 / 1.24.
- The placebo falls as far as it should (red then sits 8 planes from its focus).
- **own** reads above shifted by 6-8 % in red and by 7-12 % in blue, where the offset is one plane and
  there is nothing to fetch. That excess is the selector's bias: a colour electing on its own noisy
  coefficients picks, per coefficient, the frames whose noise adds to the signal, and its noise power
  rises 1.8-2.7 times. It is the reason the fold elects on green (`pyramid.rs`: "chroma noise elect
  itself into structure") and it rules the own election out.
- **component0** is not an axial effect: it is lateral colour by component (the engine's
  `STREHL_CA_COMPONENTS`, off by default). Red's own band is displaced against the green-band light in
  the same channel by the lens's lateral colour (2 px on the M1 crops and the coin's rim, under 0.5 px
  on the coin's central crop); placed as one channel the two parts interfere. Registering the own band
  by itself returns 1.06-1.12 / 1.16-1.18 on M1, 1.02 / 1.10 on the rim and nothing at the centre.
  component over component0, the election alone under that handling, is 1.14-1.19 / 1.20-1.33.
- The component arm's score rises without bound as s is overstated (s 0.18: 1.37 / 1.65; 0.30: 1.58 /
  2.00): an overstated share adds green's sharp detail to red. On a neutral target that looks like
  detail; on a coloured one it is cross-talk. The false-colour minimum, not the amplitude, picks s.
- Noise. The share of one frame's noise variance left in a fused coefficient is `sum w^2 / (sum w)^2`,
  and a shift of the same weights cannot raise it except at the stack's ends. Computed from the
  weights on the lettering crop (full stack, finest two levels): shared 0.420 / 0.193, shifted 0.407 /
  0.204, component 0.314 / 0.193 (its fractional offset spreads each weight over two planes), own
  0.607 / 0.272 (DERIVED from the emulation's weights). The half-fold estimate agrees where red has B3
  signal (coin, f/5.6: shifted 0.6-0.75 of shared) and misreads where it has none: on the M1 crops
  red's B3 signal over noise is 0.2-0.7 and the estimator books any difference between the two half
  folds as noise (1.3 on two crops, 2.2 on the PLA).

Viewed (native crops, one display transform, `experiments/frontier-2026-12-10/pictures/colour-focus/`):
`m1-pla-arms-x3.png` (120 px at 3x, shared | shifted | placebo): the PLA's bright specks are
cyan-cored with a red haze in shared, neutral in shifted, more cyan and redder in the placebo.
`coin-dimple-arms-x2.png` (170 px at 2x, shared | component | placebo; f/5.6): the same on the coin's
specks, and the red fringe along a bright scratch shrinks. `m1-letter-arms-x2.png`,
`m1-edge-arms.png` (400 px): no visible harm on the blade's lettering or the bevel.


### On the green scarab's head (tonight's dense f/8 stack)

Two 512 px crops of the cuticle from the dense f/8 stack (61 planes 12 units apart, joined from the four
chunks with `merge_chunks.py`; registration residual 0.27 px between adjacent planes, the worst of the
night). By 128 px block the crops read red +30..37 units (B1 / B2), blue +6..10. A sixth arm was added:

- **adaptive**: red and blue are a blend, per place, of the shared and the shifted fold, by which of the two
  holds more detail energy over a cell (`alpha = E_shifted^p / (E_shared^p + E_shifted^p)`, Gaussian cell of
  16 px, p = 4). The colour's own evidence, but one number per cell between two candidates, not one election
  per coefficient.

Red signal amplitude against shared, B1 / B2 (offsets 2.7 / 0.55 planes, own bands 3.2 / 0.95, s 0.09):

| Crop | shifted | placebo | own | component0 | component | adaptive (mean alpha) |
| --- | --- | --- | --- | --- | --- | --- |
| scarab head, y 2560 | **0.88 / 0.84** | 0.95 / 0.91 | 1.06 / 1.08 | 1.03 / 1.12 | 0.92 / 1.00 | 1.00 / 0.99 (0.29) |
| scarab head, y 3584 | 1.09 / 1.10 | 0.76 / 0.66 | 1.16 / 1.20 | 1.06 / 1.21 | 1.17 / 1.31 | 1.06 / 1.06 (0.63) |
| M1 blade lettering | 1.15 / 1.23 | 0.70 / 0.56 | 1.24 / 1.37 | 1.12 / 1.18 | 1.30 / 1.42 | 1.11 / 1.17 (0.75) |
| M1 PLA layers | 1.14 / 1.19 | 0.67 / 0.54 | 1.22 / 1.27 | 1.06 / 1.16 | 1.24 / 1.40 | 1.11 / 1.14 (0.74) |
| coin dimples, f/5.6 | 1.14 / 1.25 | 0.70 / 0.52 | 1.30 / 1.41 | 1.00 / 1.01 | 1.19 / 1.35 | 1.10 / 1.18 (0.79) |

MEASURED on the emulation. **On the upper scarab crop the fixed shift loses 12-16 % of red amplitude**, and the
by-component shift loses against its own unshifted control, although the tiles' red energy peaks 33-37 units
from green's. On the lower crop, 1,000 px away on the same head, the shift gains 9-10 % and the placebo loses
24-34 %, like the neutral targets. The cause on the upper crop is not established. Candidates: its red detail
is the red-brown furrows between the green cells (`dense-f8-head-arms.png`, 300 px, shared | shifted |
adaptive), which may lie at another depth than the green cells whose weights they inherit; green-band light in
the red channel of a green subject; the crop's 0.27 px registration; and the right third of that crop is out
of the stack's range. What is established is narrower and enough for the design: **a lens offset applied
blindly is not safe on this subject, and the colour's own evidence pooled over a cell chose correctly on all
five crops**: it kept 60-75 % of the shift's gain where the shift gains and lost nothing where it loses (p = 4; all of the
gain at p = 16, below).
Cell and power (red B1 / B2 on M1 lettering, scarab upper, scarab lower): cell 16 px, power 16: 1.148 / 1.226, 1.022 / 1.022, 1.087 / 1.090; cell 32 px, power 8: 1.136 / 1.207, 1.011 / 1.004, 1.072 / 1.072.
A sharper choice is better on all three crops: at p = 16 the blend keeps all of the shift's gain on the
lettering and on the lower scarab crop (alpha 0.98 and 0.86) and reads 2 % above shared on the upper one
(alpha 0.31). p = 16 with a 16 px cell is the value specified; neither was tuned further.

## What could not be settled

- **Nothing was built.** Every "returns" figure is from an emulated fold on 512 px crops registered
  by a chain of adjacent-plane fits. The emulation has no pooled evidence, ensemble gate, hull clamp
  or site lift, and its weights are not the engine's. Acceptance 2 is the real test.
- **Red against green registration after the shift, with the engine's own alignment.** The engine's
  frames a few planes apart did not sit on each other in November (0.32-0.48 px at four planes). The
  prototype removes one similarity per crop and arm, which hides exactly the part the lateral
  refinement would have to absorb. Not measured on today's build.
- **The share.** About 0.10 for red on one neutral target under tonight's lamp against 0.18 in the
  profile; blue's could not be measured; whether it is a camera constant or depends on the light is
  open. The by-component form waits on it.
- **Between 23,000 and 56,000 lens units** there is no stack; the record cannot be interpolated
  there.
- **Red's B3 at closest focus and f/8:** below the estimator's reach (diffraction leaves 0.5 DN^2).
- **Device details:** whether the device fold consumes frames strictly in index order; the ring's
  cost; the decimated ring for dense stacks. All UNVERIFIED until built.
- **The engine's master with current defaults** (restoration, carried-colour smoothing): see "In the
  engine's master"; the fold-only master is measured.
- **Why the scarab's upper crop prefers the unshifted red.** One crop, poorly registered. The design does
  not depend on the cause, but the acceptance on that subject does: it needs the engine's own alignment.
- **The adaptive rule's cell and power** were not tuned, and the blend mixes two candidates whose red sits
  0.15-0.5 px apart at closest focus; whether that softens B3 where alpha is near one half was not isolated.
- **Not measured for time:** the dense f/7.1 stack, `stack-1795860804269-14989` (56,870-59,880, f/5.6) and
  E1; the chain was stopped for the dense stacks. `run_dense.py dense-f71 3` and `run-measure2.sh` do them.

## Specification

Four items. CF1 is the change to the fold; CF2 feeds it; CF3 lists the stages that must change with
it or it will fringe and mis-restore; CF4 is the capture side. Labels as in the record; nothing here
is built.

### CF1. The election: red and blue take green's weights from the plane where green stood at their focus

**Form to build (amended after the scarab crops): two candidates and a pooled choice.** Red is accumulated
twice: with green's weights as today (candidate 0) and with green's weights shifted by D (candidate D, the
mechanism below). At the finish, per level and per cell of about 16 level px, `alpha = E_D^p / (E_0^p +
E_D^p)` with E the cell's sum of squared fused coefficients of each candidate and p = 16 (p = 4 kept only
60-75 % of the gain), and the fused red
is `(1 - alpha) candidate 0 + alpha candidate D`. Both candidates carry the same weights' noise, so the
comparison is between their signals; one number per cell cannot elect noise into structure the way a
per-coefficient election does. Blue stays as today: it had nothing to gain at any measured position. The
shift alone is the arm `fixed`. Extra cost over the ring: four red numerator pyramids and one den per
accumulator (0.4 GB at 4752 x 3168, twice that with the restoration's halves).

**Mechanism.** The election does not change: evidence from green luma, the injected noise model, the
gate, pooled evidence, the ensemble gate, the exponent ladder and both fallbacks stay as they are,
one weight map per level and frame. What changes is which frame's weight multiplies a colour's
coefficient. With `D_c(x)` the offset of colour c in planes of this stack at field position x,
positive when the colour focuses later in fold order, and `n = floor(D_c)`, `f = D_c - n`:

    w_c(j, x) = (1 - f) w_G(j - n, x) + f w_G(j - n - 1, x)        (green: D = 0, today's weight)
    num_c += w_c l_c      den_c += w_c      fused_c = num_c / den_c

and the same substitution in the power fallback's key and value sums. The unweighted fallback
(`usum / n` where no frame cleared the gate) is untouched.

- *Ends.* At the last frame the green weights that have not yet been read by a colour (those of the
  last `n + 1` frames) are added to the last frame's colour planes, so a subject at the far end of
  the stack takes red from the last plane, which is nearer red's focus than green's plane is. The
  first `ceil(D)` frames' colour planes take what weight exists. Never worse than today at either end.
- *Why green's weights shifted, and not the colour's own election.* A colour's through-focus series
  is green's series displaced along the plane axis: same scene, same occlusions, same order of blur
  (MEASURED: the offset is the same in B1 and B2, 51.1 and 52.0 units; widths differ by 10-20 %). So
  the shifted weights are the right ones wherever green's are, including at depth edges, and they
  stay independent of the colour's own noise. The own election is biased and noisy (above).
- *Why not borrow samples* (`STREHL_AXIAL_CA`, which reads red of frame k + d into frame k before
  the fold): that needs frames several planes apart registered pairwise (0.53 px rms at five planes
  on the coin, `axial-colour.rs`), a second gather of every frame, and a 1 px split to protect a
  demosaic. Here each frame is gathered once at its own placement and four-shot groups carry
  measured red at every site.
- *By component* (arm `component`): the folded
  red and blue planes are the own bands `C - s_c G` at the same site (both are in hand in a four-shot
  group and the transform is linear, so it can be applied to the level coefficients inside `accum`),
  shifted by the own band's offset; at the finish `C = fused(C - s_c G) + s_c fused(G)`. The
  green-band light a red photosite records then keeps green's weights, which is where it is sharp.
  On a neutral subject this differs little from the whole-channel shift (own band 6 units further
  out). On a subject whose red channel is mostly green-band light it is the difference between
  sharpening and defocusing that channel. On tonight's scarab crops it gained on one and lost on the other
  against its unshifted control, with the share unsettled (CF5): a research arm, not the form to ship.

**Data flow, device fold** (`strehl-gpu/src/fold.wgsl`, `strehl-gpu/src/lib.rs`):

1. Before the fold: `D_R`, `D_B` in planes as four coefficients each (`a + b u + c v + e r^2`,
   normalised plane coordinates, as `axial-colour.rs` already fits) from CF2. `K = ceil(max D) + 2`.
   If CF2 says both colours are under its threshold the mechanism is off and the fold is today's,
   byte for byte.
2. A ring of K weight pyramids (one f32 plane-equivalent per level each) in the work bank. Frame j's
   `level` dispatch writes its weight into slot `j mod K` instead of the per-frame slot it uses now.
3. `accum`, green's four planes: weight from slot `j mod K`, shared `den`, as now. Red's four and
   blue's four: per element evaluate `D_c` at the element's position, read slots `(j - n) mod K` and
   `(j - n - 1) mod K`, interpolate, add to `num` and `usum` as now and to that colour's `den`
   (the dispatch's `0x100` flag, pointed at `den_R` or `den_B`). Slots not yet written count as zero.
4. After the last frame: one small dispatch sums, per element, the ring slots a colour has not read,
   and one more `accum` per colour adds the last frame's planes with that weight.
5. Finish with a den per colour. Site lift and the green pair lift act inside one colour and are
   unchanged; the hull bounds are per plane over all frames and still bound any convex combination.

*Order.* The ring needs frames in index order inside an accumulator. The frame source "serves each
planned index once and in order" (`merge_cmd.rs`, `FrameSource::decode_direct` doc; VERIFIED by
reading); that the device fold consumes strictly in that order is UNVERIFIED and is the first thing
to check. If a capture runs from large lens units to small, `D` is negative in fold order: fold that
stack in reverse order under this switch (the sums are order-free up to rounding, and the switch
already changes bytes) instead of delaying eight colour planes a frame.

*The restoration's alternate-frame halves.* The ring is one (all frames' weights); each frame's
colour planes go to their own half with that half's `den_c`. This is why a den per colour is needed
even though, on a complete stack with the end rule, the sum of a colour's weights equals green's.

*CPU fold* (`strehl-core/src/pyramid.rs` `BandMerge::add_frame*`, `absorb`, `finish`;
`merge_cmd.rs` `BandWorker`): the canonical reduction chunks are contiguous runs absorbed left to
right, so each chunk keeps a ring and begins by computing the weights of the `ceil(max D) + 1` frames
before it (prepare, green pyramid and `level` only; no accumulation).

**Cost.**

- Memory: K slots of 4/3 of a plane. At 4752 x 3168 planes a slot is 80 MB. M1 (own band 4.3 planes at
  step 13): K 7, 0.56 GB. Coin (6.6 planes at step 8): K 9, 0.72 GB. Plus `den_R`, `den_B`: 0.16 GB,
  0.32 GB with the halves. Against today's accumulators (`accumulator_floats`: 2 x 12 + 1 and more
  plane-equivalents per accumulator) about +10-15 % (DERIVED).
- A dense stack makes D large in planes (step 6 at 56,500: 5.4-7.1 planes, K 8-9, inside the bound; the same step at closest focus, 9.5 planes, is not). Bound K at 10: write
  only every q-th frame's weights into the ring, `q = ceil(D / 8)`, and interpolate along the plane
  axis. The weight curve along that axis is about `W / sqrt(p)` wide (p the exponent, 8: 40-50 units
  at closest focus), so samples up to about 10 units apart lose nothing (ARGUED; to be shown on the
  dense stacks by folding them at q = 1 and q = 2).
- Option if the device is short: the ring as log2-encoded u16 (1/256 octave, 0.14 % on a weight),
  green's own weight exact. Halves the ring.
- Time: `accum` reads two weights instead of one for eight of twelve planes and adds two more dens
  a frame (25 accumulations become 27). ARGUED: a few per cent of the accumulate stage. Rule 51
  applies: both passes, device and CPU fold, on a closest-focus stack (triggers everywhere) and a
  far one (self-disables: must cost nothing), against the same build with the switch off.

**Switch and arms.** `STREHL_COLOUR_FOCUS` = `off` (default, bytes identical to today) | `on` (two candidates and the pooled choice) | `fixed` (the shift alone, whole channels)
| `component` | `placebo` (offsets reversed; must lose) | `own` (CPU fold only: each
colour's own evidence; exists to reproduce the noise finding, not to ship). `STREHL_COLOUR_FOCUS_D`
= `r,b` in lens units overrides the record (experiments, plants). Refused where the twelve-plane
carry is off. `STREHL_AXIAL_CA` stays as it is for single-shot stacks and stays refused with
pixel-shift assembly.

**Controls and acceptance** (each with the input that makes it fail):

1. *Offsets first.* Green site against green site reads 0 +/- 0.1 plane and a planted 3-plane
   re-indexing of red reads back within 10 % (CF2's measurement; fails on a stack with fewer than
   about 20 textured cells).
2. *Red detail at the fold* (restoration off, `STREHL_CARRY_RGB=raw`), closest-focus neutral target
   (M1) and tonight's dense f/8 stack: the master's red band power over the frames' red at its own
   focus, divided by the same for green (`master_rgb.py`), rises from 0.75 / 0.68 (B1 / B2, MEASURED on M1 tonight) to
   at least 0.93 / 0.90 with `on`; `placebo` falls below `off`. Fooled by: noise in the master (read
   B1 and B2 only), a wrong tile correspondence (the Ga against Gb ratio must stay 1).
3. *False colour.* On the neutral target the signal amplitude of (R / mean - G / mean) in 0.05-0.25
   cy/px, from two half-stack renders, falls by at least 20 % against `off`; the planted control (red
   moved 0.5 px) must read at least +4 %; `placebo` must rise. Native crops of specks and of an
   occlusion edge viewed for all arms with one transform.
4. *Registration.* The lateral refinement's fit on the elected preview stays inside its bounds and
   its residual is no worse than `off` + 0.03 px rms; red against green in the final master, per
   tile, no worse than `off` + 0.05 px at the 84th percentile. This is the check on the alignment's
   lag-D error (risk 1).
5. *Noise.* Red and blue noise power in 0.30-0.50 cy/px from the half-stack difference within 5 % of
   `off` (`own` is expected to fail this at 1.8-2.7 times).
6. *Far focus.* A 20,000-23,000 stack: the switch self-disables and the output is byte-identical.
7. *Saturated subject.* Tonight's dense scarab stacks, the two crops above and the whole head: red band
   power from two half-stack renders with `on` not below `off` by more than 2 % in B1 or B2 on any tile,
   and above it on the lower crop; `fixed` is expected to lose 12-16 % on the upper crop (if it does not,
   the emulation's loss was its registration, and `fixed` may be enough).
8. *Glints and highlights.* On the dense stacks and a ladder capture: clipped red samples per plane
   at j + D against the highlight groups that exist; glint cores' red over green against `off`.
9. *Performance* (rule 51) as under Cost; desktop interaction unchanged.

**Risks.**

1. *Placement becomes colour registration.* Red now comes from frames D planes from green's.
   Gathered frames four planes apart sat 0.32-0.48 px rms from each other on the scarab
   (`frame-refine.rs`, 2026-11-16), nearly all of it one similarity per pair, linear in the plane
   distance (the alignment's magnification step about 8 % short). Linear in lag means red is offset
   from green by one constant similarity, which the lateral refinement absorbs if it measures the
   elected preview (CF3a). The part that is not linear in lag would show as fringing that varies
   with depth. UNVERIFIED on today's alignment; acceptance 4 is the test, `STREHL_REFINE_FRAMES` the
   fallback.
2. *A wrong offset.* An error of 0.1 W (11 units in B2 at closest focus) costs under 3 % of power; the
   placebo shows what a gross error costs (amplitude 0.54-0.70). Offsets come from a record (CF2);
   a stack far from any record runs with the switch off.
3. *Saturated subjects* under the whole-channel form (above); the component form depends on the
   share (CF5).
4. *Stack ends:* covered by the end rule; CF4 for the planes that do not exist.
5. *Memory on the device,* above.
6. *Depth-dependent offsets inside one stack:* the offset moves about 1 unit per 1,000 units of focus
   position, a stack spans a few hundred: ignored.

**What would falsify it.** Acceptance 2 failing on the device fold with the offsets confirmed by
control 1 (the emulation's weights are not the engine's: pooled evidence and the ensemble gate
could make the shifted weights wrong where the emulation's were right); or acceptance 4 failing with
refinement and `STREHL_REFINE_FRAMES` both on (the alignment's lag-D error is not a similarity); or
false colour rising on real specimens' occlusion edges (the "same series displaced" premise failing
where the lens's blur is colour-dependent in shape, not only in position).

### CF2. The offset record

**What is stored.** Per body, lens and converter (`LensType3`), f-number and focus position: red's
and blue's offsets in lens units, for the whole channels and for the own bands; the field term
(centre value and r^2 coefficient; tilts are the scene's slope leaking in and are not stored); green's
B2 through-focus width in lens units; the shares used; source capture and date. A JSON file beside
`optical-cutoffs.json` in the engine cache (`colour-focus.json`, schema `strehl.colour-focus.v1`),
seeded in code from this lane's lens table as `optical-cutoffs.rs` seeds its fits. The offset in lens
units belongs to the lens; planes are this stack's: `D = d / step`, signed by the fold order.

**Lookup.** Same body, lens and converter; f-number within a third of a stop of a record (f/8 and
f/5.6 agree within 2 units at 22,600 and within 1 unit at 56,600); linear in focus position between the
two nearest records, refused when the nearest is more than 5,000 units away. Tonight's table leaves
23,000-56,000 empty: stacks there run with the switch off until one of them has been measured.

**Threshold.** The mechanism is on for a colour when `|d| > 0.15 W_B2` (kept under 0.94). On
tonight's table that is red at closest focus only (0.39-0.48); red at 20,000-23,000 (0.09-0.13) and
blue everywhere (0.12-0.15) are off. Blue rides along for free when red is on (same ring).

**Measurement in the engine**, per stack, during any render, for the record and for later renders:

- The depth measurement that already runs during the fold (`depth_guide`, `STREHL_DEPTH_PASS=fused`)
  keeps, per frame and per 64-plane-px cell, the energy of green luma's finest band. Add the same
  for red, blue and the two own bands at pyramid levels 0 and 1 of the site planes (B2 and B1): ten
  floats a cell and frame, accumulated on the device and read once.
- After the fold, per cell and colour, a peak fit of energy against focus position (Gaussian plus
  constant: the energy carries a noise floor that is constant along the stack and does not move the
  peak). Cells accepted as in `analyse_rgb.py`. Offset = median over cells of the colour's peak less
  green's, in lens units, with the r^2 term fitted robustly. The two green sites are measured the
  same way and must read 0 +/- 0.1 plane, else nothing is stored.
- Which value a render uses: the capture's stored value if it has one, so later renders equal each
  other; else the record interpolated from other captures. When a capture's own measurement differs
  from what its first render used by more than 0.1 W_B2, the log says so and the stored value takes
  over for later renders.
- `strehl colour-focus <capture>` runs the measurement alone (calibration from a tilted flat target;
  later the Setup page's job).

**Cost.** Ten small reductions a frame on the device, one readback, a few thousand curve fits on
the CPU (milliseconds). The existing module's separate decode pass (19.3 s on 107 frames) is not
needed.

**Risks, falsifiers.** A subject whose red and green come from different surfaces biases a
per-stack measurement (glints on a coloured body): hence a lens record with a per-stack check rather
than a per-stack fit alone, and the neutral-tile split as the record's quality gate. Falsified if
two neutral stacks at one focus position and aperture disagree by more than 0.1 W.

### CF3. What must follow the election

a. **Lateral-colour refinement** (`merge_cmd.rs` `ca_refine`): its preview folds every stride-th
   frame with shared weights and measures red and blue against green on the result. Under CF1 the
   preview must take each colour where the full render will: for each stride frame j also decode
   frames `j + round(D_R)` and `j + round(D_B)`, fold green from the stride frames only, and give the
   partner frames' colour planes the stride frame's weight (a ring keyed by true frame index). Cost:
   up to three times the preview's frames when the switch is on. Without this the correction is
   0.2-0.5 px off for red at closest focus (MEASURED above) and it would not absorb the alignment's
   lag error (CF1 risk 1). `colour-components.rs`' preview rule (measure the own band alone) carries
   over unchanged.
b. **Optical restoration** (`optical-restore.rs`): its reference is two folded frames at green's focus
   per in-focus tile (`observe`, `gather_restoration_references`), from which it fits the cutoff per
   channel and the blend transfer. Red in those frames is defocused: today that makes the reference
   and the fused red equally soft, so the blend transfer is right and the cutoff is read from a
   defocused red (the root's suspicion; not checked, no default render of a closest-focus stack ran in this lane). Under
   CF1 the fused red is sharper than that reference and the blend transfer would read above one.
   The reference for red and blue must be the frames at focus + D_c. Then the model's premise (each
   colour in focus, softened by diffraction, the photosite and the blend) holds for all three.
c. **Glint layer** (`glint-layer.rs`): the layer `G = sum w_k x_k / sum w_k` uses one weight per
   frame and place for every folded plane, from green luma's finest-band energy, so glints carry
   red from green's focus too (the cyan cores and red haze on the M1 and coin specks are this defect
   at small scale). The same shift applies: its weights are per 8 px cell, so a ring of them costs
   nothing; a den per colour for the layer.
d. **Highlight fusion and its plan:** companions replace clipped samples per frame before the fold, so
   the mechanism is untouched, but the fold now reads red from frames j + D, where a red glint is in
   focus and more concentrated than in frame j. The plan must cover those planes (it plans from
   per-plane clipping, which already includes them if any channel's clipping counts; to be checked
   on a ladder capture, acceptance 8).
e. **Unchanged:** site lift, green pair lift, hull, the depth guide, confidence map and placement
   check (all green), the colour carry's 1 px chroma smoothing (it hides part of the gain on neutral
   detail and none of it on coloured detail).

### CF4. Capture: at close focus the stack must reach red's focus

Red of the subject's last in-focus green plane is sharp `d_R` lens units further on (towards the
lens's closest-focus end, larger units). If the stack ends where green's focus leaves the subject,
those planes do not exist and CF1's end rule can only give the last one. When the record says the
mechanism is on, the planner extends the stack by `ceil(d_R / step)` planes at the large-units end:
4-5 planes on a 31-plane closest-focus stack at step 13 (+14 % capture time), and only where the
subject, not the ground, occupies that end. DERIVED from the table; not captured. Acceptance: on a
stack shot with and without the extension, red band power of the tiles focused in green's last three
planes.

### CF5. Side findings for other lanes

1. **Lateral colour by component** (`STREHL_CA_COMPONENTS`, off by default) returned 1.06-1.12 (B1)
   and 1.16-1.18 (B2) of red signal amplitude on the two off-axis M1 crops in the emulation and
   nothing on the coin's central crop (MEASURED on the emulation, arm component0): where lateral
   colour is 2 px, red's own band and the green-band light in the red channel interfere when placed
   as one channel. Worth its own measurement in the engine at closest focus, where lateral colour is
   five times what it is at 22,000.
2. **The share** in `optics.rs` `ColourComponents` (0.18 red, 0.17 blue; scarab, 2026-11-16) reads
   about 0.10 for red on tonight's neutral target and lamp, three ways. An overstated share moves
   green's detail into red. Before either by-component switch ships: measure the share per lamp with
   the decorrelation plateau (`pairx / (2 pair_G)` on outer tiles of a flat neutral target) and by the
   false-colour minimum, and decide whether it is a camera constant or a lighting property.
3. The audit's in-group B3 signal is a lower bound by more than tenfold at closest focus (2.5 against
   40-45 DN^2 on M1); the adjacent-plane pair estimator is the unbiased one for that band.

### Not proposed

- **Each colour's own election:** biased and 1.8-2.7 times the B3 noise power (MEASURED on the
  emulation); `pyramid.rs` already records why.
- **Restoring red's defocus in the restoration** instead of fetching it: the same B2 amplitude costs
  1 / 0.65 = 1.5 times red's noise power, and the planes that hold the signal are in the stack.
- **Pooling red's and blue's evidence, shifted, into green's election** (three looks at each depth):
  needs look-ahead, that is every plane of D frames held (twelve plane-equivalents a frame against
  one for the ring). Unmeasured; a later research arm once the ring exists.
