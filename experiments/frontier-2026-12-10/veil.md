# Frontier 2026-12-10, veil lane: light that is not the in-focus subject, and sensor structure

Ledger row `frontier-veil-2026-12-10`. Owned paths: this file and [veil/](veil/). Status: **done**
(author-run, not independently reviewed). Nothing built, no engine source touched, nothing committed.

**Outcome in one paragraph.** The hypothesis this lane was opened on (a lens veil of 5-20 % of the
dark body's light, visible as the 5-7 DN ground pedestal) does not hold. The ground's light is the
velvet's own, the lens's tail beside a lit edge sits at the diffraction level, and the skirt around
glints is the surface's own light, not the lens. The sensor's structured errors are all under
about a tenth of the pixel noise, except one: 1.1 % of photosites carry 27 % of the read-noise
variance and draw dotted trails on the master's ground. No correction in this lane is large enough
to move the picture. Two things are worth doing and both are cheap: a by-hand lamp test for the
glint skirt, and (lowest priority) a noisy-site map.

## Inputs and build

| What | Where | Facts (MEASURED from `events.jsonl`) |
| --- | --- | --- |
| Scarab, f/5.6 | `D:\StrehlCaptures\stack-1796268703331-23913` | 281 groups, 182 planes, base 2.5 s ISO 100, 1/30 s tier on 91 planes |
| Butterfly, f/8 | `D:\StrehlCaptures\stack-1796648455445-2293` | 99 planes, 1 s + 0.1 s + 0.01 s |
| B (PLA + razor), as named in the lane brief | `D:\StrehlCaptures\stack-1796854665711-8919` | 16 planes, 1.6 / 0.4 / 0.025 s ISO 800 |
| E1, as named in the lane brief | `D:\StrehlCaptures\stack-1796817766087-6379` | 16 planes, 0.4 / 0.1 / 0.00625 s ISO 3200 |
| Tonight, new scarab, f/8, lens far from focus ("flat") | `C:\strehl-scratch\frontier\caps\stack-1796895967525-8919` (ISO 100), `-1796896020243-` (320), `-1796896057000-` (800), `-1796896089615-` (3200) | six rounds of long / short single RAWs each (ISO 100: 3.2 s, 0.8 s) |
| Tonight, lamp off | `...\caps\stack-1796896119709-8919` (ISO 100: 4 frames each at 0.4, 1, 3.2 s), `-1796896172320-` (320), `-1796896193388-` (800), `-1796896212181-` (3200), 4 frames each | single RAWs |

Engine for the one render: `C:\strehl-scratch\frontier\bin\strehl.exe` (3fa3a84c3), the desktop's
settings as in [veil/render.py](veil/render.py), under `render.lock`, private cache, plan journal
off; scarab default linear master, wall 106.5 s, exit 0, sha256 `7b7dcaf4...57fe2`. RAWs decoded
with the capture lane's `audit-2026-12-08/capture/common.py` (rawpy, visible area copied inside the
context, active crop 9504 x 6336 at left 32, top 20, black 512 removed). DN below are over black at
the stack's base exposure unless said.

## Part 1. Veiling glare and defocus haze

### 1.1 What develop does with the ground (VERIFIED by reading)

`strehl-edit/src/ground-key.rs`, `neighbourhood.rs` and `strehl-cli/src/tone-ground.rs`: the ground
key is a matte only. Luminance over the background's median, blurred, widened over a disc,
thresholded one stop over the background's 99.9th percentile, feathered over one stop; the output is
`v * (1 - membership)`. Nothing subtracts a pedestal from the subject. The linear master is not
keyed (its far ground reads 6-15 DN); the developed result is (68.2 % of its pixels are zero).
Master values are given in DN at 5.56e-5 master green units per DN, set by matching ground levels
(the top ground strip reads 5.35e-4 against 10.0 DN in plane 131, so the scale is good to about
5 %).

### 1.2 The ground's light is the ground's (MEASURED, colour test)

A veil is the scene's light spread out, so it carries the scene's colour. `veil/ground_colour.py`
on half-resolution HDR planes (`veil/extract.py`), plane 91, raw channel ratios:

| Region | R / G / B, DN | R/G | B/G |
| --- | --- | --- | --- |
| Whole frame's flux (HDR) | 188.8 / 319.6 / 47.6 | 0.591 | 0.149 |
| Ground 64-128 photosites from the silhouette | 4.59 / 11.57 / 6.64 | 0.396 | 0.574 |
| Ground 256-512 | | 0.389 | 0.594 |
| Ground 1024-2048 | | 0.391 | 0.613 |
| Ground 2048-6400 | 2.88 / 7.17 / 4.43 | 0.401 | 0.618 |

Planes 11 and 171 read the same to 1-2 %. The ground is four times bluer than the scene: it is the
velvet reflecting the lamp (daylight-neutral in raw is 0.376 / 0.667), plus out-of-focus specks on
the velvet (discs about 1000 photosites across in `shared/veil/scarab-p091-ground.png`). Taking the
far ring as pure velvet, the scene-coloured share of the ground is 9 % at 64-128 photosites
(1.1 DN), 5 % at 256-512 (about 0.5 DN), 1 % at 1024-2048 (0.1 DN) (DERIVED): a glow that falls
about as 1/distance, which is what a diffraction tail from a body of 300-1000 DN gives
(0.119 / d of the level inside, section 1.3) (ARGUED).

Direction the measure can be fooled: a veil exactly velvet-coloured would hide in it. The lamp's
own colour is not known independently (glints are structurally coloured: R/G 0.23-0.61,
B/G 0.07-0.26), so "velvet colour" is the far ring's by assumption. The butterfly's ground
(7.9-12.3 DN, R/G 0.44-0.47, B/G 0.38-0.42, scene 0.653 / 0.277, subject over 88 % of the frame)
lies nearer its scene's colour; there all ground is near the subject. B and E1 fill the frame and
have no ground.

### 1.3 The lens's tail beside a lit edge is at the diffraction level (MEASURED)

`veil/edge_spread.py`, full-resolution four-shot planes (`veil/fullres.py`): profiles along the
outward normal of the silhouette where the edge is sharp (20-80 % rise at most 3 px), the outside is
open ground for 100 px, and no source over 8x the inside level lies within 40 px inside. Ground
beyond the edge's 20 % point as a fraction of the body level 4-12 px inside, far ground removed:

| Distance | 2 px | 3 | 5 | 7 | 10 | 14 | 20 | 28 | 40 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Plane 131, n 214, median % | 3.74 | 2.47 | 1.39 | 0.90 | 0.50 | 0.31 | 0.21 | 0.10 | 0.06 |
| Plane 91, n 277, median % | 3.54 | 2.29 | 1.23 | 0.88 | 0.59 | 0.41 | 0.29 | 0.21 | 0.14 |
| Perfect circular aperture, N_eff 13.1, green: 11.9 % / (d + 1) | 4.0 | 3.0 | 2.0 | 1.5 | 1.1 | 0.8 | 0.57 | 0.41 | 0.29 |

(The edge response's tail of an Airy pattern is 2 lambda N / (pi^3 d) = 0.119 / d of the level, for
lambda N = 1.846 px; d + 1 because the 20 % point sits about a pixel outside the geometric edge.)
The lens is at or under the diffraction tail from 5 px outward. Controls, same script:
- **Plant** (`--halo 0.3 12`: 30 % of the light moved into a 12 px disc): reads 5.0 % at 5 px
  (about 5.5 expected), 2.6 % at 7 px, back to the unplanted level beyond 12 px. The estimator sees
  a halo of this size.
- **Defocus control**: edges with a 5-10 px rise read 6.4-6.5 % at 5 px (n 408, 477).
- Sharp edges with a glint inside read 2.6-2.9 % at 5 px and 1.5-1.7 % at 10 px: the glint's own
  skirt (1.4).

Direction it can be fooled: the body is not a half plane (a limb darker than the interior reads the
tail low; a brighter interior reads it high); the selection keeps the sharpest edges.

### 1.4 The skirt around glints is the surface's light, not the lens (MEASURED; cause ARGUED)

`veil/glints.py` + `veil/skirt.py`: ring levels around compact glints regressed on the glint's core
energy E (sum within 3 px, HDR from the 1/30 s tier), planes 71-151 pooled, 561 glints, robust fit,
ring medians, 80-112 px ring as reference:

| Ring, px | 3.5-5 | 5-7 | 7-10 | 10-14 | 14-20 | 20-28 |
| --- | --- | --- | --- | --- | --- | --- |
| Share of core energy, green | 0.047 | 0.058 | 0.077 | 0.065 | 0.042 | 0.012 (interval holds 0) |
| Perfect lens (diffraction) | 0.032 | 0.021 | 0.016 | 0.011 | 0.008 | 0.005 |

Sum 3.5-20 px: 0.29 of the core's energy in green, 0.34 red, 0.20 blue, 3.3 times the diffraction
skirt (0.088). The skirt has the glint's colour (R/G 0.60-0.70, B/G 0.02-0.05; glint 0.61 / 0.07;
body 0.69 / 0.18). Controls: **plant** (plane 131, 600 sources with a 0.06 E / r^3 tail) recovered
0.0356 / 0.0228 / 0.0167 / 0.0114 / 0.0086 / 0.0058 against 0.0323 / 0.0215 / 0.0162 / 0.0108 /
0.0081 / 0.0054 planted (5-10 % high; blind beyond about 28 px because the reference ring holds
tail); **placebo** (glint-free body positions with borrowed energies) -0.0003 to -0.004.

Three tests say this is not the lens and not movement:
1. **Edges.** A lens halo with these shares would put 6.8 % of the body's level 5 px outside a
   sharp silhouette. The silhouettes show 1.2-1.4 % (1.3). This holds for a one-sided halo too: for
   edges across its direction the spill equals the ring mean's.
2. **Direction.** `veil/glint_stack.py`: the median of the 561 glint patches, each divided by its
   E, is one-sided. First angular harmonic as a fraction of the ring mean: 1.00 at 3.5-5 px, 0.94 at
   5-7 px, 0.56 at 7-10 px, all toward -80 degrees (up the frame), 0.2 beyond 10 px. Control (each
   patch turned by a random quarter turn): 0.11-0.13. Crop: `shared/veil/scarab-glint-stack-skirt.png`
   (65 x 65 px shown 6x, nearest neighbour, linear).
3. **Exposure time.** The same stack from the 1/30 s tier alone and from the 2.5 s base alone
   (planes 131, 151, 401 glints): 0.93 / 0.80 / 0.46 against 0.88 / 0.80 / 0.52, both toward
   -85 degrees. Not movement during the long exposure.

So each glint sits beside a lit crescent on one fixed side: the wall of its pit mirroring the lamp
and the lamp's surround (ARGUED; the elytra are punctate, a pit of 20-40 um is 15-30 px here). This
is the "faint grey disc" of `decisions-2026-12-07/gs4.md` (in the single frame at the glint's own
focus, not growing through focus). It is subject, lit that way. Subtracting it would remove real
relief; the capture can change it (specification V-1).

### 1.5 A uniform veil: bound (MEASURED bound, transfer ARGUED)

Tonight's defocused frames (f/8): the far ground is 0.24 % of the frame's mean signal (6.3 DN of
2610 DN at 3.2 s; `veil/lit_offset.py`), and that figure holds the velvet's own light and the
defocused subject's spill. On the old scarab (frame mean 219 DN over the four sites) the same share
is 0.5 DN. A uniform veil is therefore at most about 0.5 DN at 2.5 s: 2 % of the darkest third of
the body (24 DN), under 1 % at 65 DN. The transfer from f/8 to f/5.6 is ARGUED.

### 1.6 Defocus haze: the forward model and its size (DERIVED; sized by GS4's measurement)

Frame k, surface S with height z(x), blur disc of radius rho(dz) = NA_obj * |dz| in object space:

    I_k(x) = sum over x' of S(x') * V_k(x, x') * D(x - x'; rho(z_k - z(x')))

with D the unit disc and V the share of the cone from x' that other parts do not block. Light from
x' reaches x in the frame focused on x only when |x - x'| <= NA_obj * |z(x') - z(x)|: a slope over
1 / NA_obj. With N_eff 13.1 at about 1.2x, NA_obj = m / (2 N_eff) = 0.046: slopes over 22 (87
degrees). On a continuous surface that never happens; it happens only across a step or an overhang
(a leg over the body, the limb). There the band is NA_obj * step wide: a 2 mm step gives 92 um,
29 px. Inside that band the lower surface's own detail is dimmed by the blocked share of its cone
(up to half at the edge) and the upper part's light lies over it as a smooth pedestal.

What the fold keeps: the pedestal is smooth over the band's width, so it lives in bands coarser
than the band; the fold takes those bands near an edge from the frame where the edge is sharp, where
the pedestal is absent (ARGUED from the fold's design; the magnification of 1.2x is an estimate from
the beetle's size in the frame). The dimming of fine detail by the blocked cone stays (it is in
every frame). The audit measured no added halo at silhouettes under the default; GS4 measured the
veil of glints focused elsewhere at 0-2.4 % of the body (model median) against noise 0.5-2.8 %. A
layered inversion (solve S and the heights jointly on a coarse grid, subtract the predicted
pedestal) would act on bands of some tens of pixels beside overlaps only; on this dorsal scarab
that is the leg bases. Not sized on tonight's head and neck subject, which has more overlap; the
fusion lane owns depth edges.

### 1.7 Sum over the dark body

| Term at 2.5 s, ISO 100 | Size | Label |
| --- | --- | --- |
| Uniform veil | at most 0.5 DN | MEASURED bound, transfer ARGUED |
| Diffraction tail from the surrounding body, 100 px away | about 0.1 % of that body's level (0.4-1 DN) | MEASURED at silhouettes |
| Black error of a lit frame | -0.49 +- 0.06 DN (2.1) | MEASURED, model-dependent |
| Ground pedestal 7-12 DN | not over the subject (velvet light) | MEASURED |

Against the darkest third of the body (24 DN) the non-subject light is about 1-1.5 DN, 4-6 %, and
part of it (diffraction) is the restoration's to handle, not a veil's. Not 5-20 %.

## Part 2. Structured sensor error

### 2.1 Black level (MEASURED)

- **Lamp off** (`veil/sensor_dark.py`): the frame reads above 512. ISO 100: +0.40 DN mean over 12
  frames (frame means +0.28 to +0.56), the same at 0.4, 1 and 3.2 s (not dark current). Greens
  against red and blue within a frame: -0.16 to +0.34 DN. ISO 320: +0.07 (-0.27 to +0.77); ISO 800:
  +0.16 (-0.08 to +0.44); ISO 3200: +0.35 (-0.06 to +0.78), greens against red/blue up to 0.87.
- **Lamp on** (`veil/lit_offset.py`, six long/short pairs, ISO 100, the dim ground extrapolated to
  zero exposure): -0.49 +- 0.06 DN (R -0.53, G -0.44, B -0.56). The sign differs from the darks; the
  estimate assumes both frames carry the same error and a linear response at 0.5-10 DN.
- The engine takes black from the decoder's header (512, `strehl-raw/src/lib.rs`).
- **There is no optical black in the RAW.** rawpy's 36 columns beyond "visible" and the 28 beyond
  the crop are ordinary lit photosites (a first reading of them as masked was wrong: that scene's
  right edge is ground; see the note at the top of `veil/sensor_rows.py`).

Size: 0.5 DN is 2 % of the darkest third of the body, and moves a highlight tier read at 50 DN by
1 %. Too small to see.

### 2.2 Rows and columns (MEASURED)

Temporal row offsets per CFA lattice row, lamp off: ISO 100 0.12 DN (red, blue) and 0.16 DN (greens)
against pixel noise 1.31-1.33 (9-12 %); ISO 320 0.33 / 0.45; ISO 800 0.26 / 0.38; ISO 3200 0.71 /
1.17 of 8.8. Whole physical row, ISO 100: 0.12 DN; left and right halves of a row correlate 0.90,
even and odd columns 0.40, adjacent rows 0.40-0.55 (`veil/sensor_rows.py`). Fixed rows at most
0.035 DN; fixed columns 0.011-0.041 DN (ISO 100), 0.13 (ISO 3200). In the master's far ground, row
means and column means of 600 x 600 blocks have the same spread (ratio 0.91-1.44 over four corners
and three channels, median about 1.05): nothing of the rows survives. Too small to see.

### 2.3 The sensor-halves step (MEASURED: not found)

- Lamp off, left half less right half: +0.02 to +0.03 DN (red, blue), -0.004 to -0.016 (greens) at
  ISO 100; +0.10 to +0.12 at ISO 320 and 800; 0.08-0.22 at ISO 3200.
- Lit, identical exposures seconds apart (`veil/sensor_flat.py`; 30 pairs each at ISO 100, 320,
  800, 15 at ISO 3200): the two halves' ratio agrees within 0.13 % at ISO 100 (greens 0.06 %) and
  0.19 % at worst (ISO 320); across the middle column (640 photosites either side) within 0.036 %
  at ISO 100, 0.053 % at 320, 0.061 % at 800 and 3200; the middle boundary's step is at most 0.99
  of the spread of every other block boundary's step (median 0.1-0.4). Long against short across
  the middle: -0.02 % (red, blue; greens 0.00) at ISO 100; -0.03 to -0.08 % at ISO 320 and 800,
  where the long frames clip inside the subject.
- Members of product base groups (same exposure, half-resolution block means): halves within
  0.43 % (B, 1.6 s ISO 800), 0.31 % (scarab), 0.22 % (E1); across the middle within 0.22 %; the
  middle is not special. These are gradients, not a step.
- Master, top ground strip across the middle column: 9.6, 9.6, 9.5, 9.5, 9.4 DN in 8-column bins,
  no step over 0.1 DN; the same in one RAW plane. (The bottom strip holds a defocused leg and reads
  nothing either way.)

The 2.7 % of `fixes2-2026-12-09/longbase.md` came from frames that had moved 4-6 photosites with the
household awake, compared by half medians; those RAWs are deleted and cannot be re-read. Read as a
scene difference between the frames (ARGUED), not a property of the sensor. No correction.

### 2.4 Noisy sites and the trails on the master's ground (MEASURED; reach onto the subject UNVERIFIED)

`veil/rts_sites.py`, 12 lamp-off frames, ISO 100: the median site's temporal sd is 1.107 DN. 1.13 %
of sites have an sd over 3.5 DN and carry 26.7 % of all temporal variance; 0.49 % over 5 DN carry
20.8 %; 0.16 % over 7 DN carry 14.7 %. In one frame 151 598 samples lie beyond +-8 DN (0.25 %;
Gaussian read noise would give under one), 43 264 beyond +-12 DN, 1 860 beyond +-20 DN. So the
1.33 DN read figure is a bulk of 1.11 DN plus a heavy tail of sites that swing. They are not steady:
a site high in one four-frame mean is not high at the next shutter (median ratio 0.06-0.08,
`veil/hot_sites.py`). The sd is taken over frames of three shutters, so the few sites with real dark
current (18 over 25 DN) count as swinging too.

Steady hot sites (over the level in all four 3.2 s frames): 43 over 20 DN and 11 over 100 DN in the
whole frame at ISO 100; 476 / 13 at ISO 320 (1 s); 2 113 / 14 at ISO 800 (0.4 s); 13 400 / 312 at
ISO 3200 (0.1 s). The engine has no defect handling (no code found in `crates/`).

The master's far ground is smooth (robust sigma 0.17 DN) with 2.0-2.6 % of pixels per channel beyond
ten sigma (1.7 DN), up to +94 and -22 DN, laid out as parallel dotted lines
(`shared/veil/scarab-master-ground-trails.png`, native 400 x 400 at y 600, x 240, white = 30 DN,
gamma 2.2). `veil/trail_xcorr.py`: the sites with sd over 7 DN in tonight's darks (a week after the
stack) have a master outlier at lag (-6, -10) px in 8.2 % (red sites), 7.8 % (blue), 8.3 % (green)
of cases, against an outlier density of 2.0-2.6 %; the same sites mirrored left to right peak at
4.1-4.2 % at unrelated lags. So sensor-fixed swinging sites draw at least part of the trails: a
site lands on a different master pixel in each frame, and the fold keeps its excursions as detail.
The colour control I planned (red sites against the blue channel) does not discriminate: the colour
matrix spreads one site's impulse into all three channels (and makes the negative outliers).

Where it shows: on the ground, which the key removes. Over the subject an 8-12 DN excursion is
under three sigma of the local noise once the level passes about 25 DN; I found no smooth dark
subject area on this beetle to test. Lowest-priority specification V-2.

### 2.5 Neighbour correlation of read noise (MEASURED)

Difference of two lamp-off single RAWs: horizontal and vertical neighbours 0.00-0.03, diagonal
0.03-0.05 (ISO 100), 0.007-0.025 (ISO 320-3200); same-colour neighbours two apart 0.05-0.09
(ISO 100). The audit's 0.31 was a fit to a cross-spectrum on a lit four-shot ground, not a direct
measure; single-shot darks do not show it. Four-shot dark members were not captured, so whether the
members differ is UNVERIFIED.

## How each measure can be fooled, and its control

| Measure | Fooled by | Control run |
| --- | --- | --- |
| Ground colour | a veil of the velvet's colour; unknown lamp white | three planes agree; bound from 1.5 is independent |
| Edge spread | limb darker or brighter than a half plane; selection of sharp edges | planted halo read at 5.0 against 5.5 %; soft edges read wide |
| Glint skirt regression | E correlated with a brighter bead; tail in the reference ring | plant within 10 %; placebo zero to 0.004 |
| Glint direction | centring on the peak of a lopsided core | random quarter turns: 0.11; tier and base agree |
| Row structure | lamp colour drift in lit frames (alternates by CFA row) | darks only; frame i against frame j placebo 0.00-0.03 |
| Halves step | scene motion, clipping on the bright side, black error | identical exposures; the middle against every other boundary |
| Trail link | chance coincidence at 2-3 % density | mirrored sites; three colour classes give the same lag |

## Specification V-1: lamp surround test for the glint skirt (rig, by hand, no code)

- **Mechanism.** 29 % of a glint's core energy lies 3.5-20 px to one side of it, in the tier as in
  the base. If that is the pit wall mirroring the lamp's bright surround, the surround sets it.
- **Test.** One in-focus plane of the elytra, four-shot base + tier as the product shoots it,
  three lamp states: as now; a black card with an opening just larger than the diffuser's lit
  centre in front of the lamp (and any white surface near the subject covered in black); the lamp
  moved a quarter turn around the lens axis. Six four-shot groups in all (24 frames).
- **Instrument.** `fullres.py` then `glints.py`, `skirt.py --m2 2.4 --iso 1e9`, `glint_stack.py
  --iso 1e9` per state (commands below).
- **Acceptance.** Masked lamp: the 3.5-20 px share falls by a third or more (from 0.29) with the
  glint count within 20 %. Moved lamp: the first harmonic's direction turns with the lamp.
- **What it buys.** Darker ground between glints on the elytra and crisper pits, at capture, for
  free. Where glints carry most of the local light, a 0.29 skirt is a large part of what lies
  between them.
- **Risk.** A smaller source raises glint peaks against the body (more highlight tiers) and changes
  the look the owner chose; the owner decides by eye.
- **Falsified if** the share and direction do not change: then the skirt is the pit's own gloss
  lobe and nothing at capture or in software should touch it.
- By hand only (the lamp has no driver for its surround); nothing to automate.

## Specification V-2 (lowest priority): noisy-site map

- **Mechanism.** 1.1 % of sites carry 27 % of read variance; their excursions pass the fold as
  detail where the level is under about 15 DN. Give the engine the per-site read variance it lacks.
- **Measurement.** Setup page: twelve or more lamp-off single RAWs at each ISO in use (managed
  power turns the lamp off; by hand, a lens cap); per site the temporal sd after each CFA lattice's
  frame mean is removed (`rts_sites.py`). Store per body and ISO a u8 map: sd in quarter DN,
  saturating. No extra capture per stack. A map from the stack itself (variance of a site's
  disagreement with the other green sample of the same scene point, accumulated over all groups) is
  the route with no dark frames; not prototyped.
- **Where.** `strehl-raw` hands the map beside the decoded CFA; the injected noise model
  (`strehl-core`) adds it to the read term per site, so every consumer (assembly, noise gate, fold
  weights) sees it. No private estimates. A second switch value substitutes a flagged site's sample
  at four-shot assembly (the other green sample; for red and blue the same-colour neighbours).
- **Switch.** `STREHL_SITE_NOISE=off|weight|drop`, default off, off byte-identical.
- **Controls and acceptance.** Plant: add +-12 DN to 0.1 % of sites of every frame at fixed sensor
  positions, map them, and require the master's ground outlier share to return to the unplanted
  value. Placebo: the map mirrored left to right must change nothing beyond noise. Accept: ground
  pixels beyond ten robust sigma fall from 2.0-2.6 % to under 0.5 % per channel; pixels over 100 DN
  change by under 1e-3 relative; glint peaks unchanged (a flagged site inside a glint core is the
  failure to look for under `drop`).
- **Cost.** One byte per photosite per ISO on disk (61 MB raw, far less packed); one table lookup
  per sample in kernels that already read the noise model; `drop` touches 1.1 % of samples on the
  decoder threads. Shipping needs the rule 51 timings on both folds.
- **Risks.** Site identity may change with temperature or after the camera's own pixel mapping (the
  link above held over a week at 8 % of sites, four times chance, not more); the map is per ISO.
- **Falsified if** down-weighting the mapped sites leaves the trails: then they are drawn by
  something else and the map buys only the 14 % of read noise that matters under 5 DN.

## Not to build, with the number

- **Veil subtraction** (a fitted glare kernel over the HDR picture, survey 2 A14): the uniform veil
  is at most 0.5 DN and the lens's tail is diffraction (1.3 % at 5 px, 0.5 % at 10 px). Reopen only
  if a black trap in the frame reads over 1 % of the frame mean.
- **Glint skirt subtraction** (GS4's open idea): the skirt is the surface. See V-1.
- **Layered defocus inversion**: acts on bands of about 29 px per 2 mm of overlap; the fold already
  takes the coarse bands there from the sharp-edge frame.
- **Black correction**: +0.40 DN (dark), -0.49 DN (lit), 2 % of the darkest third; no masked
  columns to track it per frame.
- **Row correction from the ground**: 0.12-0.16 DN per row, a tenth of pixel noise; the ground's
  own noise in a row is as large as the thing to estimate; nothing survives into the master.
- **Halves correction** (`longbase.md` item 2): no step found (under 0.04 % gain, 0.03 DN offset
  at ISO 100).
- **Hot-site repair**: 43 sites over 20 DN in 60 million at ISO 100, 2.5 s class.

## Could not settle

- Whether a lit frame's black really sits 0.9 DN under a dark frame's, or the response bends below
  10 DN. Needs a masked patch in the frame (a light trap), not available tonight.
- The lamp's white, so the velvet-against-veil split of the ground rests on the far ring.
- The skirt's cause between "mirrored surround" and "the pit's own gloss lobe": V-1 decides.
- The skirt at f/8 and on tonight's scarab: not measured (the bracket request was withdrawn once
  the skirt proved to be surface light).
- Noisy sites over the subject, and in four-shot members; ISO 320-3200 site statistics (four frames
  each tonight, too few for a per-site sd).
- Defocus haze on tonight's head and neck subject (more overlap than the dorsal scarab).

## Commands (run from `experiments/frontier-2026-12-10/veil`)

```text
S=D:/StrehlCaptures/stack-1796268703331-23913   V=C:/strehl-scratch/frontier/veil   C=C:/strehl-scratch/frontier/caps
python extract.py $S $V/scarab 11 41 71 91 111 131 151 171 --workers 4
python look.py $V/scarab 91 experiments/frontier-2026-12-10/pictures/veil/scarab-p091
python ground_colour.py $V/scarab 11 91 171
python fullres.py $S $V/scarab-full <plane>            (31 51 71 91 111 131 151; 131 and 151 again with --save-tier)
python glints.py $V/scarab-full <plane> $V/scarab-full/g<plane>.npz      (131 also with --plant 0.06, --placebo)
python skirt.py g071.npz g091.npz g111.npz g131.npz g151.npz --m2 2.4 --iso 1e9 [--colour 0|2]
python skirt.py g131-plant.npz --m2 9 --planted ;  python skirt.py g131-placebo.npz --m2 9 --iso 1e9
python edge_spread.py $V/scarab-full 91|131 out.npz ;  python edge_spread.py $V/scarab-full 131 out.npz --halo 0.3 12
python glint_stack.py $V/scarab-full <prefix> 71 91 111 131 151 --iso 1e9 ;  ... 131 151 --iso 1e9 --source base|tier
python render.py scarab-def $S --master
python sensor_dark.py $C/stack-1796896119709-8919 out.json          (and the ISO 320, 800, 3200 dark folders)
python sensor_flat.py $C/stack-1796895967525-8919 out.json          (and the ISO 320, 800, 3200 flat folders)
python sensor_rows.py $C/stack-1796896119709-8919 out.json --frames 1,4,7,10
python lit_offset.py $C/stack-1796895967525-8919
python hot_sites.py $C/stack-1796896119709-8919 hot.npz --master master.tiff
python rts_sites.py $C/stack-1796896119709-8919 rts.npz --master master.tiff
python trail_xcorr.py rts.npz $C/stack-1796896119709-8919 master.tiff --sd 7
```

The halves check on product members and the master's row, seam and outlier statistics were run
inline on `p<plane>-members.npy` and `master.tiff`; their numbers are in 2.2-2.4. Host: other lanes
rendering throughout; nothing here is a timing.

## Kept and deleted

Kept: the scripts in [veil/](veil/); in `experiments/frontier-2026-12-10/pictures/veil/`:
`scarab-p091-tone.png` and `scarab-p091-ground.png` (block-8 overviews, orientation only),
`scarab-glint-stack.png`, `scarab-glint-stack-skirt.png`, `scarab-master-ground-trails.png` (native).
Deleted: every restored RAW, the extracted planes, the render and its cache, the site maps and JSON
under `C:\strehl-scratch\frontier\veil\`. One shared file changed that this lane did not create:
`experiments/frontier-2026-12-10/pictures/requests.txt` (three requests at 01:55; at 02:30 two withdrawn and
one optional dark series added).
