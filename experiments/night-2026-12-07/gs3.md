# GS3 lane: the glints as their own layer (night of 2026-12-07)

Owner, 2026-12-07 (5.5): "glints as their own layer ... would be good to tackle this tonight". The
glints lane ([glints.md](glints.md)) refuted E14's premise and found the defect: on the green scarab
the default render draws compact glints at about twice the area of the single short frame at their
own focus (2.12 in the 0-1 plane bin), as defocused discs with rims, at every depth offset alike.
This lane confirms the cause on the merge's own choices, builds GS3 (the specular plan's glint layer,
in the form the cause points to) behind a default-off switch, and gates it.

Captures (read only): green scarab `D:\StrehlCaptures\stack-1796268703331-23913` (S1, 182 planes,
1/30 s highlight group against 2.5 s); butterfly `D:\StrehlCaptures\stack-1796590004308-2293` (S2,
99 planes, ladder 1/20 and 1/200 s). Renders: [gs3/render.py](gs3/render.py) (the 2026-12-05
harness with this lane's CLI and scratch: `STREHL_PIXEL_SHIFT=remosaic`, private
`STREHL_CACHE_DIR`, 32 workers, defaults otherwise), CLI built from `night/gs3`.

## 1. The cause, on the merge's own choices

`STREHL_PYRAMID_WEIGHT_DUMP` on the CPU fold with `STREHL_OPTICAL_RESTORE=off` (one merge, no
half-stacks; the restoration does not touch glints anyway, GR1) writes, per band and coefficient, the
frame holding the largest weight and its share. Glints: 4,564 compact cores of the master (local
maxima at least 8 times the local body level, above 4 times the subject's level). Each glint's
"own" frame is the finest band's winner at its core. Control: 4,564 textured, glint-free points
(finest-band weight concentrated, luminance 1-2 times the body, no glint within 24 px).
[gs3/cause.py](gs3/cause.py) pools a 2-6 px ring; [gs3/cause2.py](gs3/cause2.py) resolves it by radius.
Only coefficients whose winner holds at least half the weight (a selection, not an average) count.

MEASURED, share of selected coefficients won by a frame more than 10 planes from the glint's own:

| Where | Glint | Control |
| --- | --- | --- |
| Band 1 at the core (r = 1 px) | 0.446 | 0.310 |
| Band 2 at the core (r = 1 px) | 0.458 | 0.406 |
| Band 0, ring r = 5-8 px | 0.20-0.26 | 0.19-0.20 |
| Band 1, ring r = 2-10 px | 0.27-0.41 | 0.31 |

Verdict: **confirmed in part.** The coarse bands are chosen from frames far from focus everywhere:
at textured points 31-41 % of band 1-2 selections come from more than 10 planes away. Texture is
almost indifferent to that choice. A glint is not, because a far frame carries the glint's bright
defocused disc, and that disc enters through the coarse coefficients at the core. At the glint's
own core, band 1 comes from more than 10 planes away 45 % of the time against 31 % at the control.
The specific "the rim outscores the point" signature (the winner's distance growing with radius) is
weak: band 0 rises from 0 to 5-6 planes by r = 5-7 px against a flat 4 at the control, and bands
1-2 do not rise. So the mechanism is not one rim winning. The election holds the coarse bands to
nothing in particular, and at a glint that freedom imports a disc. The cure is to take the glint
and its disc area from the frames at the glint's own focus, which the fold can measure locally.
GS3's split of every sample before the pyramid is not needed. The causal test is section 3: drawn
from its own focus, the glint comes back to its single-frame size.

## 2. What was built

`STREHL_GLINT_LAYER=depth` (default off), [`merge_cmd/glint-layer.rs`](../../crates/strehl-cli/src/merge_cmd/glint-layer.rs):

1. **During the fold**, every placed frame is also accumulated into a layer
   `G = sum_k w_k x_k / sum_k w_k`, per folded plane (all 12 of the colour carry), at level 0. The
   weight is the frame's measured focus at that place: the band-0 cell energies the fold already
   measures for the optical restoration (`depth_guide`'s tap, 8 px cells), summed over each cell's
   3 x 3 neighbourhood, over 1024, to the 4th power (`STREHL_GLINT_LAYER_POWER`), read bilinearly
   between cell centres. On the GPU fold two kernels (`gl_cells`, `gl_accum`, `fold.wgsl`) run
   right after the depth energies, on the planes as supplied. They do the same arithmetic in the
   same order into a new storage binding (`fold-glint`, (planes + 1) x pixels x 4 bytes, 780 MB on
   S1), which the host reads back once.
2. **After the fold**, a soft mask from the data: a core where the election's green or the layer's
   is at least 8 times (`STREHL_GLINT_LAYER_CORE`) the local body level (16 px block medians, the
   largest of each block's 3 x 3 neighbourhood, never below half the subject's level), ramping in
   from 4 times; grown 4 plane px (`STREHL_GLINT_LAYER_RADIUS`) and feathered by a 2 px box.
3. **After the restoration and the chroma smoothing**, which see the election exactly as without the
   layer, the layer is blended into the full-resolution picture: `p + m (t - p)` where `m > 0`.
   `t` is the layer at the cores (grown 1 px). In the ring around them `t` is the darker of the
   layer and the picture (`STREHL_GLINT_LAYER_RING=min`): the ring removes the election's disc and
   adds no light. Every sample where `m = 0` keeps its bits.

The layer refuses, with a line saying why, without the fold's depth energies (it needs the default
four-shot render's restoration tap), in the lateral-colour preview, and with the temporal consumer.
Cost of memory: one f32 per plane and pixel plus the denominator (780 MB on S1), on the device for
the GPU fold.

## 3. Gates

### The failing control first: identity outside the mask

The first build blended the layer into the folded planes before the optical restoration. The
identity gate ([gs3/gates.py](gs3/gates.py): samples of the linear master whose bits differ,
counted where the arm's own dumped mask is zero) caught it. **149,898,315 samples outside the mask
differed** (99.99 % of the picture) because the restoration measures its tiles and its target on
the merged planes, and the layer moved them (target 0.70 to 0.53 px, 37 to 13 tiles), and filters
32 px around every changed sample. Moving the blend after the restoration
and the chroma smoothing (section 2, step 3) gives **0 samples outside the mask** on every arm since,
on both stacks. The masters of the switched-off build reproduce the pre-branch build's bit for bit
(S1 and S2, `cmp`).

### Green scarab (S1)

Per-glint size: [glints lane instrument](glints.md#the-render-against-the-single-frame-green-scarab)
rebuilt in this lane's scratch ([gs3/instrument-s1.sh](gs3/instrument-s1.sh),
[gs3/measure-s1.sh](gs3/measure-s1.sh)); placement fitted again on the base render (six crops,
residuals within 1.2 px, -0.90 % scale, (20.8, 32.8) px, the glints lane's own fit). 1,469 glints
with both frames, 1,463 placed. The base reads exactly the glints lane's numbers, so the instrument
was rebuilt faithfully.

| Arm | Render over own-focus frame, all | 0-1 / 1-2 / 2-4 / over 4 planes | Isolated | Planted 1 px^2 blur reads |
| --- | --- | --- | --- | --- |
| Default render (base) | 1.921 | **2.118** / 1.758 / 1.968 / 1.724 | 1.608 | +1.62 |
| Layer, power 2, ring = layer | 1.124 | 1.118 / 1.130 / 1.133 / 1.131 | 1.164 | +1.94 |
| Layer, power 4, ring = layer | 1.049 | 1.051 / 1.044 / 1.050 / 1.054 | 1.080 | +1.92 |
| **Layer, power 4, ring = min (the defaults)** | **1.043** | **1.043** / 1.033 / 1.043 / 1.053 | 1.070 | +1.87 |

MEASURED: **the 0-1 bin falls from 2.12 to 1.04.** Median size 4.86 px^2 against the own-focus
frame's 4.89. The planted blur control still reads about +1.9 px^2 on the arm's windows, so the
estimator can see a soft glint there.

Image gates (`gates.py`, linear master, crops as the specular plan's `gsmeas.py`):

| | Base | Layer (defaults) |
| --- | --- | --- |
| Samples differing outside the mask | | 0 |
| Picture under the mask | | 17.15 % |
| Elytra crop green p99 (GS5: at least 4.0) | 2.909 | **4.338** |
| Elytra share above 1.0 | 4.12 % | 6.86 % |
| Haze, tarsus / hind leg (GS5: not higher) | 0.000560 / 0.000412 | 0.000560 / 0.000412 (identical: outside the mask) |
| Flat-ROI noise, tarsus / hind leg | | x1.000 / x1.000 (identical) |
| Darkest decile of ground blocks: median | 0.000360 | unchanged (27 of the decile's blocks touched by a mask edge) |
| Elytra "detail" (top quartile of 16 px |Laplacian| of green capped at 0.5) | 0.1088 | 0.0858 (x0.79) |

The detail figure is the specular plan's non-specular-stack gate. Applied to the scarab's elytra,
it reads the base's speckled, blotched disc rims as detail; the witness strip below shows the
short frames have none. Inside the mask, on body samples (neither picture above twice the crop's
median, eroded 2 px), the layer's level is x0.92-0.98 of the base's
([gs3/body-in-mask.py](gs3/body-in-mask.py)). With the ring taking the layer itself it was
x1.4-1.7, a lifted veil. That veil is why the ring takes the darker of the two.

Witness strips (native 1:1, one display transform: luminance, white at the base master's 99.5th
percentile, sRGB curve; RAW panels 2x2-binned and replicated; the long frame matched to the
master's body by its median, the short frames by that times the measured ratio 80; placement as
above, offset checks within 1.3 px; [gs3/witness-pair.py](gs3/witness-pair.py)):

- `C:\strehl-scratch\night\shared\gs3\scarab-pronotum-x7350-y3050-200px.png` (origin 7350, 3050,
  200 px): the base draws rimmed, blotched discs; the layer draws the compact points the short frame
  at the glints' focus (plane 111) shows. Faint grey discs remain around some points, as they do in
  the single frames (other glints' defocused light).
- `...\scarab-pronotum-x7300-y2900-400px.png` (7300, 2900, 400 px): the same over the glints lane's
  crop.
- `...\scarab-elytra-x4600-y2700-400px.png` (4600, 2700, 400 px): the base's ridge glints are
  speckled with dark holes (the collapse overshoot under the hull clamp, plan finding 4); the
  layer's are the beaded sparkle of the short frames at planes 147/149.

### Butterfly (S2)

PENDING (instrument rebuilding).

### Fold identity

CPU fold (`STREHL_GPU_FOLD=off`) and GPU fold with the layer on: masters, results and masks
identical (`cmp`), S1 (VERIFIED, 243.8 s against 39.7 s, not timings).

## 4. Rule 51 timings

PENDING.

## 5. Default

PENDING.

## Parameter search (S1, all MEASURED on the GPU fold)

| Radius / core / power / ring | Mask | 0-1 bin | Elytra p99 | Elytra detail | Body in mask, level |
| --- | --- | --- | --- | --- | --- |
| 0 / 8 / 2 / layer | 1.79 % | | 4.134 | x0.978 | |
| 1 / 8 / 2 / layer | 3.92 % | | 4.145 | x0.859 | |
| 2 / 8 / 2 / layer | 9.15 % | | 4.149 | x0.702 | x2.57 / x1.70 |
| 4 / 8 / 2 / layer | 17.02 % | 1.118 | 4.150 | x0.665 | x1.44 / x1.45 |
| 1 / 4 / 2 / layer | 7.14 % | | 4.156 | x0.792 | |
| 1 / 8 / 4 / layer | 3.95 % | | 4.340 | x0.913 | |
| 2 / 8 / 4 / layer | 9.23 % | | 4.340 | x0.760 | x2.68 / x1.72 |
| 3 / 8 / 4 / layer | 11.99 % | 1.053 | 4.340 | x0.750 | x1.69 / x1.56 |
| 4 / 8 / 4 / layer | 17.15 % | 1.051 | 4.341 | x0.745 | x1.40 / x1.41 |
| 3 / 8 / 4 / min | 11.99 % | 1.041 | 4.338 | x0.794 | x0.94 / x0.98 |
| **4 / 8 / 4 / min** | 17.15 % | **1.043** | 4.338 | x0.789 | x0.92 / x0.98 |

Body level is elytra / pronotum. Radii 0-2 leave the election's disc rims at 1:1 (crops in scratch,
deleted); 3 and 4 remove them; 4 was kept because a 4-px ring covers the larger discs of the
pronotum. Power 4 concentrates the layer on the sharpest one to three frames (p99 4.34 against 4.15).
