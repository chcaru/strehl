# Frontier 2026-12-10, rendering lane: from the linear master to the picture

Ledger row `frontier-rendering-2026-12-10`. Status: **complete for this round** (author-run; no
independent review; nothing built in the product). Scripts in [rendering/](rendering/), numbers in
`rendering/results/`, pictures in `experiments/frontier-2026-12-10/pictures/rendering/` (native px unless the
name says `overview-box6`; one display transform per strip; variants left to right as the file name
lists them).

**Corrected 2026-12-10 03:40 after the veil lane's result** (veil.md 1.2-1.7: the ground's light is the
velvet's own and does not lie over the subject, which occludes it). The first version of this record
subtracted the ground's per-channel median from every pixel ("de-veil"). That is withdrawn for subject
pixels; section 3j gives both variants side by side. The headline numbers move by 6 % in one cell.

## Answer in one paragraph

The masters hold a far better picture than the default view shows. The engine places white on the
subject's 99th percentile, which on a glinting insect is the glints, so the body sits six to seven stops
under white, in the toe of the contrast curve; the HDR
export, which is what the owner delivers, shows the scarab's body at **0.77 nits** median. Placing the
*body* on a mid tone (one gain, black point left at zero), rolling the glints off on luminance toward
white, and doing the contrast and the gamut step at constant hue turns the same master into a lit
specimen (`scarab-t0.08-P-proposed-overview-box6.jpg` against `scarab-default-overview-box6.jpg`):
a planted fine texture becomes 4.2 times as visible on the dark 56 % of the scarab and 1.7 times on the
next 35 %, the hue no longer turns with exposure (worst drift 10.4 degrees today, 0 proposed), and the
HDR body moves to 12 nits with ten times as many pixels using the headroom. All of that is per-pixel
arithmetic. A local operator on top buys less than expected: the bilateral-lattice kind (which the
product's Adaptive treatment is) behaves like a global curve on glint fields; a local Laplacian step
returns 19 to 59 % more fine contrast in the brightest 9 % at a 5 to 7 % cost elsewhere.

## Material and identities

- Masters: the census lane's current-build renders (engine 3fa3a84c3, desktop settings), copied before
  it deleted them: butterfly f/8 `stack-1796648455445-2293` (baseline black 0.000238, white 1.845,
  contrast 0.55, shoulder 0.8), green scarab `stack-1796268703331-23913` (black -0.000114, white 1.315,
  contrast 0.55, shoulder 0.8), M1 `stack-1796815577662-6379` (noise and colour only); 9504 x 6336 float,
  linear BT.709. The product's key-off and key-on exports of the first two (the census lane's
  `ground-key-review` example) are the default view and the ground key (matte = key-on over key-off).
- **Python twin of the product's SDR path** (`rendering/rl.py`: placement with its toe, shoulder on the
  largest channel, gamut knee with the picture's lattice limit, grey blend, sRGB code, per-channel
  contrast). VERIFIED against the product's key-off export on every sample of both masters: largest
  difference 1 code of 65535 (`python rl.py twin <master> <key-off.tiff>`).
- The owner's recipes and presets (read only): every recipe carries the Adaptive treatment at its
  "signature" parameters, contrast +5 to +20, highlights +30, vibrance +5 to +50; exports are HDR AVIF
  (Rec.2020 PQ) at full size and at 2546 px (Mitchell, sharpening 0.5 / 0.8 px / 0.016). Developed with
  the product (`strehl develop --recipe`) on the current masters:
  `scarab-owner-recipe-overview-box6.jpg` is the same dark beetle as the default.
- Python 3.12, numpy 2.4.4, scipy 1.17.1, scikit-image 0.26.0, tifffile. No engine render was run by
  this lane (`strehl develop` only).

## 1. What the default rendering does to these subjects (MEASURED)

Subject = key matte over 0.5; "placed" = after the baseline placement, 1 = display white.

| | butterfly | green scarab |
| --- | --- | --- |
| subject median, placed luminance | 0.033 | 0.016 (box-6), 0.0076 native |
| 95th / 99th / 99.9th percentile | 0.24 / 0.67 / 1.9 | 0.37 / 1.28 / 3.4 |
| largest sample | 27.6 | 34.0 |
| subject samples over white | 1.1 % | 2.0 % |
| keyed-out ground, master R / G / B | 0.00041 / 0.00061 / 0.00062 | 0.00028 / 0.00056 / 0.00119 |

One mechanism flattens the dark body: **placement.** White is the glints; the body sits in the toe of the
display contrast curve (slope 0.45). A fine texture of one stop makes 7.1 display codes in the scarab's
dark zone and 25.5 in its mid zone (section 3's planted measure).

Two things the first version listed are withdrawn. (a) "The ground's light under the subject": the veil
lane measured that it is the velvet's own light and is not over the subject. (b) "The placement toe halves
contrast near black": the 0.47 of `measure_tone.py` compared the default with the pedestal-subtracted
master, so it measured that subtraction. Against the master as it is the placement keeps 1.000 of the
fine-band log contrast in every dark bin (`results/toe.json`): `DisplayBaseline::place` clamps its gain
at the plain scale, so with a black at or under zero (the scarab's is -0.000114) it is a plain scale.
The same function returns black for a colour whose luminance is not positive (image.rs:92-96); section
2 says what the proposed chain does instead.

Raising exposure by hand (what the owner can do today; +3.5 stops puts the scarab's body where the
proposal does) shows the body but (a) lifts a band beside the whole silhouette into view: median 17
codes, 99 % of it over 4 codes, ending at the key's contour (`rim.py`;
`scarab-t0.08-c0.60-x2900-y1050-s380-ABCD.png`, second tile; section 3d says what that light is), ARGUED
to be the mechanism behind the grey banded ground that got Q47 refused; (b) turns every glint into a flat saturated plateau (the shoulder acts on the
largest channel and keeps the chromaticity, so a gold glint ends at (1, 1, 0.1) however bright it is: a
planted texture inside glints keeps 0.14 of its default visibility).

## 2. The proposed chain (prototype: `rendering/pipe.py`)

Per pixel, in this order; every step is arithmetic on one pixel given a handful of per-picture numbers.

1. **Black point: zero on the subject.** Nothing is subtracted from subject pixels (veil.md: the
   non-subject light on the darkest third of the body is 4 to 6 %, mostly the surface's own skirt). The
   ground is taken to black by the key's matte, as today. A colour outside the gamut passes the product's
   knee first (largest channel kept) and a channel still negative is set to zero, so any colour with one
   positive channel has positive luminance and is toned at its own level: it is never returned as black
   (synthetic colours with luminance -0.006 and -0.026 render as (0, 166, 211) and (180, 0, 142) at twice
   white, `results/nonpositive.json`; the two masters here hold no such subject pixel).
2. **Body placement.** `p = v * g`, `g = target / median_subject(Y(v))`, target 0.08 by default (the
   "Body" control). Scarab +3.01 stops in master units, butterfly +0.62.
3. *(optional)* **Relief**: a local Laplacian step on log luminance (section 4).
4. **Shoulder on luminance, sized by the display's headroom H** (1 for SDR, peak / reference white for
   HDR): identity to the knee k_s (0.5 for SDR, 1.0 for HDR), then
   `Y' = k_s + (H - k_s) ln(1 + a (Y - k_s)) / ln(1 + a (T - k_s))`, `a` solving
   `(H - k_s) a = ln(1 + a (T - k_s))` (slope 1 at the knee), T the picture's brightest subject sample
   after step 2. Nothing clips; gradation is kept up the whole glint range.
5. **Contrast and gamut at constant hue (OKLab).** `x = srgb(Y')`, `T(x)` the display contrast curve,
   `Yd = srgb^-1(T(x))`; lightness and chroma of the pixel scaled by `(Yd / Y)^(1/3)` (exact for a
   neutral); chroma further by `1 + kappa (gamma - 1)`, `gamma = x T'(x) / T(x)` the curve's log-log
   slope (kappa 1 gives the saturation the per-channel curve gave, to first order); then chroma reduced
   at constant lightness and hue until the colour is inside the output gamut. A glint's core therefore
   goes to white as it gets brighter (yellow last: its gamut cusp is the lightest), and no hue turns.
6. Ground key as today (exact zero outside the matte).

## 3. Measurements

### 3a. Planted fine texture (`measure_plant.py`; the control an operator cannot fake)

A band-limited texture (periods 3-8 px, 0.05 stop rms) is multiplied into the master crop; each variant
renders with and without it. "Codes per stop": rms of the displayed coded-luma difference over the
plant's rms (display codes, 0-255, per stop of fine contrast). Zones from the default placement (dark
< 0.02, mid 0.02-0.25, bright 0.25-1, glint > 1), subject only. Identity control: log gain 1.000.

Green scarab, six 1024 px tiles (zone shares of the subject 56 / 35 / 7 / 2 %):

| variant | dark | mid | bright | glint |
| --- | --- | --- | --- | --- |
| A product default | 7.1 | 25.5 | 43.6 | 25.4 |
| B product, exposure raised to the body level | 30.4 (4.30x) | 43.8 (1.71x) | 17.8 (0.41x) | 3.4 (0.14x) |
| C first version: pedestal subtracted everywhere, then steps 2, 4, 5 | 31.4 (4.45x) | 42.7 (1.67x) | 18.3 (0.42x) | 6.3 (0.25x) |
| **N proposed, global: black point 0 (steps 1, 2, 4, 5)** | **29.7 (4.18x)** | **42.3 (1.66x)** | 18.6 (0.43x) | 6.5 (0.26x) |
| G C + a global gamma 0.6 above the body | 23.3 | 29.2 | 21.7 | 10.6 |
| D C + bilateral lattice, 0.6 (`tone.py`) | 25.4 | 32.7 | 21.5 | 10.2 |
| M C + glint law on the block-median body, 0.5 (`glintlaw.py`) | 30.9 | 43.0 | 19.4 | 6.2 |
| **E C + local Laplacian, sigma 1 stop, beta 0.6** | 29.3 (4.15x) | 40.6 (1.59x) | **21.7 (0.50x)** | **10.0 (0.39x)** |

Rows G, D, M and E were run on C's black point; N against C moves only the dark cell (section 3j), so
their order stands. Area-weighted over the subject: A 16.6, N 33.0, C 34.0, E 32.4 codes per stop.
Butterfly, four tiles (no glint zone in them): C 2.01x / 1.49x / 0.59x of default in dark / mid / bright; E 2.12x / 1.41x / 0.77x; lattice
1.98x / 1.16x / 0.79x.

Operator-level log gain (1 = the texture's ratio contrast kept), scarab mid / bright / glint: gamma 0.64
/ 0.61 / 0.60; lattice 0.72 / 0.64 / 0.62; Laplacian 0.88 / 0.78 / 0.76; glint law 0.93 / 0.64 / 0.53.

**Negative result, stated plainly.** A bilateral lattice over position and level (198 x 132 x 39 nodes
here; the product's Adaptive treatment is the same construction at 20 x 13 x 33 and at most 1 stop) is
not detail-preserving on these subjects: where glints and body interleave at a few pixels the base
follows the pixel's own level and the operator reduces to the global curve (0.72 against 0.64). The
owner's Adaptive recipes cannot open these pictures however they are tuned; the exposure of the body
can.

### 3b. Local Laplacian controls (`llf_test.py`)

Identity (beta 1): 1e-6 stops. Synthetic 5-stop step with a 0.1 stop texture on both sides, beta 0.5:
texture gain 0.990 / 0.997, step 2.99 stops (law: sigma + beta (5 - sigma) = 3.00), profile beside the
step flat to 0.1 stop over 64 px (no halo) once the pyramid runs to its coarsest level and the residual
follows the same law (a first version compressed the residual linearly and drew a 0.27 stop halo; the
control caught it). Global gamma 0.5 reads 0.500.

### 3c. Colour through the curve (`hue2.py`)

Thirteen real colours (patch means of the two masters) swept over 12 stops. Worst OKLab hue drift of the
output against the scene colour, taken where output chroma exceeds 0.02; median / maximum over the
colours:

| finish | hue drift, degrees |
| --- | --- |
| product (largest-channel shoulder, per-channel contrast) | 7.4 / 10.4 |
| luminance shoulder, per-channel contrast | 7.4 / 10.3 |
| luminance shoulder, contrast on luminance, linear grey blend | 6.0 / 19.7 |
| the same with the ratio power (`pipe.style_ratio`) | 2.4 / 10.0 |
| **OKLab finish (step 5, after the knee of step 1)** | **0.0 / 2.3**, constant with exposure |

The pedestal does not enter this measure (the colours are chromaticities scaled in exposure). The OKLab
row's 2.3 degrees is the knee's own move on the three colours outside the gamut, the same at every
exposure; the drift with exposure is 0.0 for all thirteen. The per-channel contrast curve is the larger source (golds run from -9 degrees in the shadows to +8 in
the highlights: redder below, greener above); a linear blend toward grey is not hue-constant either
(cyan -12.7 degrees at +2 stops). The per-channel curve also sets the picture's saturation: 1.20 to 1.33
times the scene's in the mid tones. The OKLab finish reproduces that (1.25 to 1.35 at -4 to -2 stops,
kappa 1) without the turn; with the contrast on luminance alone (kappa 0) the butterfly's orange goes
pale (`bfly8-t0.08-c0.60-C-overview-box6.jpg`), which the owner's vibrance +50 habit says they would not
accept. In the product chain chroma above white stays at its maximum at any brightness (the plateau).

### 3d. The band beside the silhouette (`rim.py`)

Band = 3 to 24 px outside the solid subject where the key matte is over 0.5; display codes of coded luma.

| | scarab median / p90 / share over 4 codes | butterfly |
| --- | --- | --- |
| A default | 1.65 / 3.1 / 2.7 % | 0.74 / 1.1 / 0.6 % |
| B exposure raised | 17.0 / 26.5 / 99.4 % | 2.29 / 3.5 / 4.6 % |
| C luminance finish, pedestal subtracted everywhere | 8.2 / 20.3 / 62 % | 0.41 / 1.6 / 1.4 % |
| N luminance finish, black point 0 | 15.9 / 25.2 / 99 % | 2.26 / 3.4 / 4.3 % |
| K pedestal only within 12 px of the matte's edge | 14.4 / 24.8 / 70 % | 0.70 / 2.7 / 2.2 % |

What the band's light is (C against N; veil.md 1.2, 1.4): about half of it on the scarab is the velvet's
own light, seen because the key's matte reaches well past the silhouette (its threshold sits one stop
over the ground, its widening 8 px more), and the other half is the subject's: the surface's skirt and
defocused edges. Subtracting the velvet's median inside the matte's outer 12 px alone does little (K):
the zone is wider than that. So the band is a matter for the **key**, not for the subject's black point:
where a pixel inside the matte shows velvet (no subject coverage), the velvet's median should come off
before the gain; where the subject covers, nothing should. Level alone cannot tell the two apart (the
darkest cuticle is about twice the velvet); the fold's focus evidence can (velvet never comes into focus).
**Not built or measured here.**

### 3j. Black point: the three variants side by side (`pedestal_ab.py`)

C = the first version (ground median subtracted from every pixel, shrink below 3 sigma); N = black point 0;
K = the subtraction only within 12 px of the matte's edge. Planted texture, codes per stop (operator log
gain); six tiles per subject:

| | dark | mid | bright | glint | dark zone median code |
| --- | --- | --- | --- | --- | --- |
| scarab C | 31.4 (1.255) | 42.7 (1.023) | 18.3 (1.005) | 6.3 (1.001) | 57.0 |
| scarab N | 29.7 (1.000) | 42.3 (1.000) | 18.6 (1.000) | 6.5 (1.000) | 57.2 |
| scarab K | 29.7 (1.041) | 42.3 (1.002) | 18.6 (1.001) | 6.5 (1.000) | 57.1 |
| butterfly C | 15.8 (1.056) | 40.5 (1.010) | 30.6 (1.001) | 5.4 (1.000) | 25.1 |
| butterfly N, K | 15.5 (1.000) | 40.2 (1.000) | 30.8 (1.000) | 5.4 (1.000) | 25.8 |

The subtraction bought 6 % in the scarab's dark zone by raising the ratio contrast of what was left
(log gain 1.255): the black-point shift on the darkest cuticle the veil lane warned of, on light that is
not there. Everything else is the same to 2 %. The pictures do not change at overview scale
(`scarab-t0.08-P-proposed-overview-box6.jpg` is rendered with N). Body gain: C +3.10 stops, N +3.01.
The HDR table (3e), the resize table (3f) and rows G, D, M, E of 3a were run with C; by the table above
they stand to within these differences.

### 3e. HDR (`hdr.py`; the owner's delivery format)

Present export path, read from `image.rs` / `avif.rs`: placement; per-channel contrast curve below white
and a straight line of slope 0.45 in coded units above it; x 203 nits; BT.2020; blended toward grey into
0 to 1000 nits; PQ 10 bit. No shoulder, the same placement as SDR. Subject luminance in nits:

| | median | p90 | p99 | p99.9 | over 203 nits |
| --- | --- | --- | --- | --- | --- |
| scarab, present | **0.77** | 14.7 | 195 | 413 | 0.9 % of the subject |
| scarab, proposed (H = 4.93, knee at reference white) | 12.0 | 208 | 578 | 767 | 10.2 % |
| butterfly, present | 3.1 | 26.2 | 142 | 315 | 0.5 % |
| butterfly, proposed | 11.9 | 96.7 | 330 | 581 | 2.5 % |

The HDR picture has the body where the SDR picture has it and gives the glints 2.3 more stops, with the
same function at another H. A gain map (SDR base plus log2 of HDR over SDR) is non-zero on 14 % of the
scarab (over one stop on 6 %), at most 2.28 stops; it must be stored at **full size**: at 8 bits full
size it reproduces the HDR rendition to 0.16 PQ codes rms (10-bit), at half size 8.1 rms and 46 at the
99.9th percentile, at quarter size 16 and 77, because glints are a pixel or two wide.

### 3f. Reduced output: the order of resize and tone (`resize_order.py`, `resize_mtf.py`)

The product develops at native size and resizes the display-linear result. Reducing in scene-linear light
first (what a coarser sensor would have recorded) keeps the glints' energy. Factor 4, same box filter both
ways, two 1520 px regions of the scarab:

| chain | order | mean display luminance | pixels over display 0.8 |
| --- | --- | --- | --- |
| default | tone then resize | 0.0321 / 0.114 | 0.24 % / 2.4 % |
| default | resize then tone | 0.0345 / 0.123 | 0.83 % / 4.9 % |
| proposed | tone then resize | 0.166 / 0.434 | 2.7 % / 11.6 % |
| proposed | resize then tone | 0.180 / 0.460 | 3.9 % / 15.0 % |

Tone-then-resize loses 6 to 8 % of mean luminance and a third to two thirds of the bright pixels in glint
fields (`scarab-resize-order-f4-x6600-y2200-s1520-AD-AS-CD-CS.jpg`): the reduced picture sparkles less
than the full one. A scene-linear resize must use a non-negative kernel: Mitchell's largest negative
weight is -0.035 of the kernel's scale (DERIVED), which beside a glint 30 times the body and at least an
output pixel wide is a hole as deep as the body is bright (Lanczos 3: -0.148). Transfer at reduction 4 (DERIVED, cycles per output px 0.125 / 0.25 / 0.375 /
0.5): Mitchell + the default sharpening 1.05 / 1.08 / 0.90 / 0.57; a tent of width two output pixels +
unsharp 0.6 at 0.8 px gives 1.05 / 1.07 / 0.91 / 0.62 with no negative weight (aliasing at 0.75 cycles
0.084 against Mitchell's 0.045).

### 3g. Noise in the lifted darks (`noise.py`, `chan_noise.py`, `denoise.py`)

- The dark body's fine-band floor on the scarab master is about 3 % of level, but the channels of a
  four-shot master come from different exposures of each site, so noise is independent between them and
  texture is common: in the smoothest tenth of dark blocks the channel-independent part is 1.8 % (R) to
  4.2 % (G) of level on the scarab, 3.2 to 3.6 % on the butterfly, 4.2 to 5.7 % on M1 (31 planes), and
  about 11 % in M1's darkest smooth windows.
- On screen after the proposed lift the scarab's floor is 0.6 to 1.6 codes rms at display codes 15 to 66
  (default: 0.07 to 0.33): at the edge of visibility at 100 %, nothing at a reduction. The lift does not
  need a denoiser on a deep stack.
- A finish denoise on M1's dark windows (plant at 1x and 2x the noise sigma; synthetic control first:
  white noise, texture at 1 sigma keeps 0.49 through a wavelet threshold and 0.51 through non-local
  means): wavelet (a trous, 3 scales, 1.5 sigma) keeps 0.37-0.39 of the fine-band power and 0.68-0.73 of
  the planted texture; non-local means 0.74-0.77 and 0.86-0.92. Useful on thin stacks, a trade
  everywhere; photons upstream are the better buy.
- No noise map exists on the default backend (`--n-eff-map` is estimator-only; `--confidence-map` is
  rank balance at the cost of a second pass). The fold could accumulate sum(w^2) beside its sum(w) at
  no extra pass; with the injected model that is a per-pixel sigma the finish, the restoration gate and
  the sharpening threshold could all read. (Specification item R7.)

### 3h. Camera colour (`colour.py`)

- As-shot white balance is one fixed preset on every stack (R 1.7842, B 2.5732, about 3400 K): consistent,
  not verified. The corpus holds no neutral reference: M1's brightest 0.02 % of samples read R/G 0.67
  [0.49, 0.86], B/G 1.08, not a white (the razor's streaks are coloured and the plastic's highlights only
  1.6x white). A specular on these insects is structurally coloured.
- **A cast that needs checking (MEASURED values, the inference ARGUED).** In M1's master the razor
  blade's steel face reads R/G 0.85-0.87 and B/G 1.28-1.35 in three regions, and the black printed
  plastic beside it 0.85 and 1.40. Steel and black plastic are near neutral, so either both carry the
  rig's surroundings or the fixed preset renders neutrals blue by about 0.2 stop in red and 0.4 in blue
  (the lamp cooler than 3400 K). The product's own white-balance pick on the blade would set temperature
  +58, tint -14. Applied to the scarab the gold deepens and the legs lose blue
  (`scarab-t0.08-P-proposed-blade-neutral-overview-box6.jpg` beside `scarab-t0.08-P-proposed-overview-box6.jpg`):
  a visible difference that only a grey card or the owner's eye on the specimen can decide.
- Share of visible subject samples with a negative channel: scarab 17.7 % in sRGB, 10.7 % in Display P3,
  **9.3 % in Rec.2020**; butterfly 2.5 / 1.0 / 0.8 %; M1 0.1 / 0 / 0 %. The scarab's glint cores read
  B/G = -0.18. Nearly a tenth of the scarab is outside every real gamut: that is the 3 x 3 matrix
  extrapolating on narrow-band structural colour, not colour a wider display could show. Wide-gamut
  export gains the 7 points between sRGB and P3; the rest is matrix error that the knee (SDR) and the
  grey blend (HDR) then desaturate.

### 3i. Dither and bit depth

The dither stays off for the reason the review gave (smooth areas already carry 0.2 to 0.5 code of
noise). The body lift removes the worst 8-bit case instead: at the default placement the scarab's legs
live on display codes 2 to 12, where one code is a 10 to 50 % step; after the lift they are on codes 15 to
100 with 0.6 to 1.6 codes of their own noise. Paths with more than 8 bits exist already (16-bit TIFF,
10-bit AVIF, the desktop's float surface on an HDR display); nothing further is proposed.

## 4. How it looks (author's judgement, from the pictures named)

- `scarab-t0.08-P-proposed-overview-box6.jpg`: a lit specimen. Legs red, violet, blue and green; elytra
  gold with green pits; scutellum brown; ground black. It reads as a photograph, not as tone mapping.
- Glints (`scarab-t0.08-x5888-y3072-s380-BCRO.jpg`, `...-x7150-y2600-s380-ABCD.png`): with the product
  shoulder, flat yellow slabs; with the luminance shoulder, hot cores inside golden rims, which reads as
  metal. The OKLab finish keeps the cores more golden than the linear one (yellow is light).
- Local Laplacian (`scarab-t0.08-E-laplacian-overview-box6.jpg`, `scarab-x7150-y2600-s500-A-P-E0.6.jpg`):
  a little more form in the elytra and more of the cuticle between the glints; slightly less brilliance.
  A refinement, a matter of taste; beta under about 0.5 starts to look processed.
- Lattice at c 0.55 with darks lifted too (`scarab-relief-c0.55-t0.10-overview-box6.jpg`): flat,
  over-saturated, the processed look to avoid.
- Butterfly (`bfly8-t0.08-P-proposed-overview-box6.jpg`): brighter and cleaner, hair and abdomen readable,
  colours held; the default is heavier and its orange a little deeper.
- What the lift reveals that the default hid: defocused legs, dust on the specimen, dark rims round some
  glints (restoration), the skirt beside the silhouette. The rendering makes the merge's remaining faults
  matter more.

## Specification

Ranked by how much better the picture looks. R1 to R3 belong together and should ship as one change of
the default rendering, behind one switch while it is measured; R1 needs R1b beside it on dark-ground
subjects.

### R1. Body placement ("Body")

- **Mechanism:** section 2, steps 1 and 2: one gain that puts the subject's median luminance on a target.
  No pedestal on subject pixels; the ground goes to black by the key's matte as today. (The census lane
  measured the default develop's subject median at codes 1 to 47 of 255 across the corpus; this is the
  step that moves it.)
- **Non-positive luminance.** The step replaces `DisplayBaseline::place`, which returns black for such a
  colour. Here the gain multiplies the three channels whatever their sign; the finish then passes the
  colour through the gamut knee (largest channel kept), sets a channel still negative to zero and tones it
  on the luminance it then has. Only a pixel with no positive channel is black.
- **Data:** `body_median: f32` (matte-weighted median of the master's luminance on the gamut limit's
  lattice; the whole frame when no ground was keyed), target.
- **Where:** a new optional recipe field `body: { target, median }`, seeded when the photograph opens
  exactly as `backdrop` is (`ground_key_seeded` pattern; `uses_finishing` then keeps old builds off the
  recipe). `LinearImage::display_linear` and `developed_sample` apply it in place of
  `DisplayBaseline::place` when present. The engine's photograph calls the same function. One uniform
  and one multiply per pixel in the preview.
- **Controls:** "Body" (stops about the automatic level, -2 to +3), on by default; the existing exposure
  stays a plain gain after it.
- **Guards:** automatic gain limited to -1 to +4.5 stops in master units; limited further so the darkest
  decile's noise stays under 1.5 display codes (from R7's map, or the channel-independence estimate of 3g
  until it exists).
- **Depends on the key (R1b), or the lift draws a band.** With the gain alone the band beside the
  scarab's silhouette reads 15.9 codes median (default 1.65; section 3d). R1b: inside the matte, where a
  pixel has no subject coverage (no focus evidence in the fold's depth pass), subtract the ground region's
  per-channel median and shrink what is left below 3 sigma of the ground's noise, before the gain; where
  the subject covers, nothing. Its upper bound is variant C's 8.2 codes (velvet removed everywhere); the
  rest is the subject's own skirt and defocus, which is picture. R1b is specified here, not prototyped:
  the coverage map is the fold's.
- **Acceptance (scarab and butterfly masters of this record, then two more subjects):** planted texture
  at least 3x the default in the dark zone and 1.4x in the mid zone (measured 4.18x and 1.66x); operator
  log gain 1.000 +- 0.01 on subject pixels (no black-point shift: N reads 1.000, C read 1.255); ground
  samples outside the matte exactly 0; with R1b the band's median at most 9 codes on the scarab and no
  step over 1 code across the key's contour; the butterfly's automatic gain under 1 stop (0.62); a planted
  colour of negative luminance and one positive channel renders above code 8 at white; preview drag p95
  within 1.2 ms of today's; with the Body field absent the bytes are today's.
- **Cost:** none measurable per pixel; one lattice pass when a photograph opens.
- **Risks:** shows what the merge left in the darks (ringing round glints, the skirt, defocused parts); a
  black beetle's median may sit in the noise (the guards); a subject meant to be dark (the owner turns
  Body down). **Falsified if** the owner prefers the present default at the automatic level on most of
  their subjects, or the band stays visible with R1b.

### R2. One highlight roll-off for SDR and HDR, on luminance, to white

- **Mechanism:** section 2, step 4; T from the subject's brightest sample (floor 1); H = 1 (SDR) or peak
  over reference white (HDR, also the desktop's measured headroom); knee 0.5 H for SDR, reference white
  for HDR.
- **Where:** replaces `highlight_shoulder` (SDR) and the straight line above white in `developed_sample`
  (HDR) with one function of (knee, T, H); `avif.rs` and `hdr-display.wgsl` take it with their H.
- **Controls:** "Highlights" (the knee, 0.3 to 0.9 of H); "Glint colour" (0 keeps chroma by holding
  lightness down, 1 lets cores go white; default 1).
- **Acceptance:** planted texture in the glint zone at least 1.5x the largest-channel shoulder's at equal
  body level (measured 6.3 against 3.4 codes per stop); no sample at the display maximum except T's
  neighbourhood (count under 0.01 %); HDR export of the scarab: subject median at least 8 nits, share
  over 203 nits at least 5 % (measured 12.0 and 10.2 %); SDR and HDR renditions equal below the HDR knee
  to 1 code.
- **Risks:** more of the picture under compression than today (knee 0.5 against 0.8): the butterfly's
  bright zone keeps 0.59x of its default fine contrast; the control is there for that. **Falsified if**
  cores going white read as clipping to the owner (Glint colour then defaults lower).

### R3. Contrast and gamut at constant hue

- **Mechanism:** section 2, step 5; kappa default 1 (today's saturation). The bisection of the prototype
  is replaced by the closed-form gamut intersection for OKLab (one polynomial root with one Halley step
  per out-of-gamut pixel); P3 and Rec.2020 use their own cusp tables.
- **Where:** `LinearImage::display_finish` (replacing knee + grey blend + per-channel encode and
  contrast) and the HDR finish; shader twin.
- **Acceptance:** hue drift with exposure over the 13 colours of `hue2.py` under 1 degree (measured 0.0;
  product up to 10.4; a constant offset of up to 2.3 degrees remains for colours the knee moves); mid-tone saturation within 5 % of the product's on those colours; neutral ramp
  unchanged to 1 code; preview p95 within 1.2 ms.
- **Risks:** blue-violet hues are where OKLab's hue lines are least exact; out-of-locus colours (3h) get
  a defined, not a correct, hue. **Falsified if** side-by-side crops of blues look more purple than
  today's.

### R4. "Relief": a local Laplacian step (optional, off by default)

- **Mechanism:** `rendering/llf.py`: log2 luminance; sigma 1 stop; alpha 1; beta the control (1 off,
  0.6 the look tested); levels to the coarsest; residual by the same law about the Body level; pyramids
  normalised by the matte so the ground carries no weight.
- **Where:** it is a neighbourhood operation: run once per (master, beta) on the GPU into a gain texture
  at native size (about 35 pyramid builds over the level samples; the fold's device already runs larger
  jobs), cached; the preview multiplies by it. While the control is dragged, a half-size gain texture
  upsampled is the stand-in.
- **Acceptance:** planted texture log gain at least 0.85 in the mid zone and 0.75 in bright and glint
  zones at beta 0.6 (measured 0.88 / 0.78 / 0.76); synthetic step control: profile flat to 0.1 stop;
  silhouette band not above R1's; ground exactly 0.
- **Cost:** UNVERIFIED on the device. The numpy prototype takes 8.3 s per megapixel (39 level samples,
  pyramids to the coarsest level), so about 8 minutes for a master on the CPU as written; a device version
  is 39 pyramid builds of a 60 MP plane. Interactive only through the cached gain texture.
- **Do not build** the lattice form of it: section 3a.

### R5. Reduced exports: resize in scene-linear light, then tone, then sharpen

- **Mechanism:** matte-premultiplied master reduced with a non-negative kernel (tent of width two output
  pixels), develop at the output size, unsharp 0.6 at 0.8 px in the coded domain with the result held
  inside the local 3 x 3 range of the unsharpened picture.
- **Where:** `export-pipeline.rs` stage order for resized exports (Web preset) and the desktop's
  zoomed-out view (which also cures its aliasing: the audit's item 6).
- **Acceptance:** transfer through the chain within 0.05 of Mitchell + default sharpening to 0.375
  cycles per output px (DERIVED equal); pixels over display 0.8 in the two scarab regions at least the
  resize-then-tone figures above; no sample under the local minimum (no holes); full-size exports
  byte-identical to before.
- **Risks:** small glints twinkle more (aliasing 0.084 against 0.045).

### R6. Gain-map export (one file right on SDR and HDR displays)

SDR base = the SDR rendition; map = log2(HDR / SDR) of luminance, 8 bit, **full size**, range 0 to
log2 H; ISO 21496-1 metadata; JPEG first (widest support), AVIF when the in-tree container gains the
derived item. Acceptance: reconstruction of the HDR rendition within 0.5 PQ codes rms; the SDR base
byte-equal to the SDR export. Size UNVERIFIED (the map is zero on 86 % of the scarab).

### R7. A noise map from the fold, and what reads it

The fold accumulates sum(w) per band for its output; one more accumulator, sum(w^2), for the finest band
gives with the injected model sigma per pixel (a plane the size of the half-resolution luma,
beside the master). Readers: R1's guard, the restoration gate, the output sharpening's threshold, and
an optional dark-tone denoise (non-local means on log luminance, strength from the map) for thin
stacks. Acceptance for the denoise: planted 1-sigma texture gain at least 0.85 with fine-band power
under 0.8 on M1's dark windows (measured 0.86-0.87 and 0.74-0.77).

### R8. Colour: a chart frame, and the matrix on narrow-band colour

- By hand, once: one four-shot frame of a grey card and a colour chart (24 patches with a grey row)
  under the rig's lamp at the working aperture. It gives the lamp's white (the fixed preset is unverified
  and M1's blade suggests a blue cast, section 3h) and a matrix for this lamp; the white then lives in the
  rig's profile and seeds every master, with the camera's as-shot value kept as the fallback. Until then
  the white-balance pick already in Develop, on a neutral placed in a test frame, is the manual route.
- The 9.3 % of the scarab outside Rec.2020 needs more than a chart: the camera's spectral sensitivities
  (published for this sensor family; UNVERIFIED for the A7CR) and the lamp's spectrum, to fit the matrix
  with the constraint that monochromatic light lands inside the locus, or a scene-referred gamut
  compression toward the locus before the tone curve. Research item; size unknown.

### Not proposed

Dither (3i); a larger Adaptive lattice (3a); Lanczos or Mitchell in scene-linear light (3f); a reduced
gain map (3e).

## What this lane could not settle

- The owner's taste: target 0.08, knee 0.5 and cores to white are the author's choices from two subjects.
- The band beside the silhouette under a Body lift: half velvet seen through the key's reach, half the
  subject's own skirt (3d); R1b's coverage-aware key is specified, not prototyped.
- Two more subjects for the automatic Body level (striped scarab, life-size weevil): their renders waited
  20 minutes behind other lanes' render lock and were withdrawn. M1 (no ground) was run from the master
  alone: +1.65 stops from the product's placement, a normally exposed picture
  (`m1-t0.08-P-proposed-overview-box6.jpg`, rendered with the first version's finish).
- Cost of R3 and R4 in the product (only numpy prototypes ran; no smoothness measurement).
- White balance and the matrix (no certain neutral in the corpus; the blade reading is an inference).
- The new scarab on the rig (its product stack had not appeared when this was written); weevils and the
  striped scarab were not rendered.
- No independent review. A reviewer should re-choose the zones, the plant's band and amplitude, the
  body-level statistic (median against a trimmed mean), and look at the pictures on an HDR display.

## Commands

```text
python rl.py twin <master.tiff> <product key-off.tiff>          # the twin check
python overview.py bfly8 scarab                                  # default overviews, tonal statistics
python look2.py <name> 0.08 0.6 x,y ...                          # scene pickle, overviews A-D, crops
python measure_tone.py <name> <scene.pkl> 0.6 0.8                # band transfer by zone
python measure_plant.py <name> <scene.pkl> 0.6 [tiles]           # planted texture, variants A-E
python glintlaw.py scarab <scene.pkl> 0.5                        # variant M
python llf_test.py                                               # local Laplacian controls
python hue2.py ; python rim.py <name> <scene.pkl> ; python hdr.py <name> <scene.pkl>
python resize_order.py scarab <scene.pkl> 4 6600,2200 4800,2600 ; python resize_mtf.py
python pedestal_ab.py <name> <scene.pkl>                         # black point: C, N, K side by side
python general.py <master.tiff> <tag>                            # the default from the master alone (emulated key)
python noise.py <name> <scene.pkl> ; python chan_noise.py <master.tiff> [lo hi] ; python denoise.py <m1 master> 3
python colour.py m1 scarab bfly8 ; python final_look.py <name> <scene.pkl> ; python llf_crops.py scarab <scene.pkl> 0.6 x,y,500
```

Inputs lived in `C:\strehl-scratch\frontier\rendering\m\<name>\` (master, key-on, key-off) and were
deleted when the numbers were written; the pictures in the shared folder stay.
