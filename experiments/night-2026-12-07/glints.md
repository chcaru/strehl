# Night of 2026-12-07, glints lane: E14 (glints as their own layer)

Item 5.5 of the night's list: survey item E14 (`docs/proposals/2026-12-improvement-opportunities-2.md`,
section 9.4), with the specular plan's GS4. The owner: "would be good to tackle this tonight". The
lane's rule: test the premise on the compact-glint subjects first and build an engine layer only if
it holds.

The premise was refuted once already, on the green-and-gold scarab
(`experiments/opportunities-impl-2026-12-05/README.md`, section E14). That record left the subject
E14 was written from unmeasured: the green scarab `D:\StrehlCaptures\stack-1796268703331-23913`.
This lane measures it and the butterfly `D:\StrehlCaptures\stack-1796590004308-2293`.

Scripts: [`glints/`](glints/). Scratch: `C:\strehl-scratch\night\glints` (deleted at the end).
Engine: worktree build of `6e5da304a` (`cargo build --release --locked -p strehl-cli`), rendered
through `glints/render.py` (the 2026-12-05 harness: `STREHL_PIXEL_SHIFT=remosaic`, a private
`STREHL_CACHE_DIR`, 32 workers, `--merge pyramid --srgb --linear-master`). Captures read only.

## What the premise predicts, in numbers that can fail

A glint on a convex bump of radius R is the lamp's image formed by the bump as a mirror: a virtual
image R/2 behind the surface. Its in-focus size is the lamp's angular size alpha times R/2. So the
image depth behind the surface is z = s / alpha, where s is the glint's own in-focus size in object
space (DERIVED, paraxial). At the surface's focus that image is defocused by z and blurs to a disc
of 2 NA z = s (2 NA / alpha), with NA the lens's object-side aperture. Three consequences:

1. The offset between a glint's focus and its surface's focus **grows in proportion to the glint's
   own size**. A test of the premise is a positive slope of offset against size.
2. Bumps of different radius give different offsets, so the offsets **spread beyond the
   measurement's own error** (the null).
3. All offsets on a convex surface have **one sign** (the image is behind).

Whether the effect is visible depends on 2 NA / alpha. A lamp that subtends more than the lens's
acceptance cone (about 0.2 rad full angle here, object-side NA about 0.1 at 2.8x, N_eff 13.1)
makes the disc at the surface's focus no larger than the glint itself.

## Premise test 1: the green scarab (stack-1796268703331-23913)

182 four-shot planes, 7 lens units apart; a 1/30 s highlight group on every second plane against
2.5 s (render log ratio 78.6-82.4).

```
python ../improvement-opportunities-2026-12-05/analysis/stack-index.py <stack> S1/index.json
python ../improvement-opportunities-2026-12-05/analysis/glint-cache.py <stack> S1/index.json S1/hl 1 highlight
python ../improvement-opportunities-2026-12-05/analysis/glint-cache.py <stack> S1/index.json S1/base 1 base
python ../improvement-opportunities-2026-12-05/analysis/glint-track.py S1/hl S1/glints.npz
python ../improvement-opportunities-2026-12-05/analysis/glint-remeasure.py S1/hl S1/glints.npz S1/glints-rg.npz
python glints/merge-rg.py S1
python ../opportunities-impl-2026-12-05/analysis/e14-glint-depth.py S1/hl S1/glints.npz S1/base S1/e14-depth-wide.json --s0max 25
python glints/e14-same-metric.py S1
python glints/e14-summary.py S1
```

The tracker's control read a synthetic 1.0/0.7/0.2 px^2 glint as 0.998/0.699/0.198 (all sites).
The all-site measure needs a blue gain, which 97 % of this beetle's glints do not have (blue over
green under 0.02); a first pass on it left 43 confident glints. `merge-rg.py` swaps in the
red-and-green re-measurement (`glint-remeasure.py`, blue at weight zero, its own control), as the
2026-12-05 survey did on this stack: 20,244 tracks, 2,253 with a compact parabola (in-focus size
under 25 px^2), 1,951 with a confident surface focus.

MEASURED (offsets in base planes, glint focus minus the focus of the surface texture around it in
a 12-60 px annulus of the long frames; positive is toward higher lens units):

| Quantity | n | Median (se) | Spread (MAD sigma) | Beyond 2 planes | Beyond 4 |
| --- | --- | --- | --- | --- | --- |
| Glint by smallest size minus surface | 1,949 | +2.04 (0.07) | 2.59 | 56 % | 25 % |
| **Glint by the same fine-band criterion minus surface** | 1,949 | **+1.16 (0.05)** | **1.73** | 37 % | 11 % |
| Null: one half-annulus estimate of the surface against the other, / sqrt 2 | 1,767 | +0.65 (0.05) | 1.79 | 35 % | 14 % |

By the glint's in-focus size (same criterion): +1.27 (se 0.08, n 888) under 3 px^2, +1.24 (0.09,
561) at 3-8, +0.94 (0.08, 498) at 8-25. Correlation of sqrt(size) with the offset -0.05 (by the
size criterion -0.14). By frame half: top +1.25, bottom +1.05, left +1.01, right +1.22.

Against the three predictions:

1. **No growth with size.** The offset falls slightly as glints get larger; mirror optics needs it
   to rise in proportion.
2. **No spread beyond the null.** 1.73 planes against the null's 1.79; the share beyond 2 and 4
   planes is the null's.
3. **One sign, but small and not glint-specific.** 77 % of offsets are positive, at +1.16 planes;
   the null, which contains no glint at all, is itself biased +0.65 planes with 65 % positive. A
   bias of this size is in the instrument. ARGUED candidates for the rest: a nearly one-colour
   glint (red and green sites) against broadband texture under the lens's axial colour (red
   focuses 4.8 units past green on glints, 21-42 on texture), and the 2.7-unit vertical/horizontal
   focus difference measured on glints. At 1.16 planes (8 units) the disc at the surface's focus is
   about 1.5 px (DERIVED: 0.18 px per unit, the median growth here).

### The render against the single frame (green scarab)

```
python glints/render.py s1-default <stack> --keep                                # 6e5da304a defaults
python glints/witness.py S1 <master> <warpmap> 1 <crop> <x> <y> 400 80            # six crops, no correction
python glints/fit-placement.py S1/placement.json S1/witness-*.json
python glints/e14-render-glints.py S1 <master> S1/render-glints.json <warpmap> 1 S1/placement.json
python glints/render-vs-travel.py S1
```

Placement (needed to find a frame's glint in the master): the engine's own warp sidecar (the
in-focus map the render chose, `...-61270763f2a1c311.warpmap.txt`) leaves one similarity across
the field, the same from plane 21 to plane 147: about -0.9 % scale and (20.7, 32.8) px, the
decoded area inside rawpy's visible area. MEASURED: five crops' phase-correlation offsets fit it
within 1.0 px (`fit-placement.py`; the hind-leg crop, with no texture in focus, failed its own
check and was left out). Each glint is then refined to the master's local maximum within 3 px;
the refinement's median is 1 px, 27 % reach the 3 px limit.

Per glint (1,469 with both frames, 1,342 placed in the master), the same Gaussian-matched size
estimator (`glint-track.py`'s, colour-normalised, blue at weight zero) on the short frame at the
glint's own focus, on the short frame at the surface's focus, and on the master's luminance:

| | Median size, px^2 | Render over own-focus frame, by glint offset from the surface: 0-1 / 1-2 / 2-4 / over 4 planes |
| --- | --- | --- |
| Short frame at the glint's own focus | 4.89 | |
| Short frame at the surface's focus | 6.13 (ratio 1.00 / 1.04 / 1.34 / 1.92) | |
| Render, 6e5da304a defaults | 10.0 (ratio 1.92; isolated glints 1.61) | 2.12 / 1.76 / 1.97 / 1.71 |
| Render, `STREHL_OPTICAL_RESTORE=off` | 10.4 (1.92; 1.63) | 2.13 / 1.73 / 1.93 / 1.66 |
| Render, `STREHL_FUSION=depth STREHL_GPU_FOLD=off` | 9.8 (1.60; 1.83) | 1.61 / 1.70 / 1.52 / 1.46 |

Control: a planted Gaussian blur of 1 px^2 on each master window reads +1.62 px^2 (median), so on
the render's windows the estimator over-reads by about 60 % (neighbouring glints and pedestals in an
all-in-focus picture); the arms and offset bins are compared like for like, the absolute ratio is
an upper bound. MEASURED, all on this stack:

- **The render draws glints about twice the area of the single frame at their own focus, and
  equally at every offset.** Glints within a plane of their surface are enlarged as much (2.12) as
  glints 4 or more planes away (1.71). Rank correlation of the enlargement with |offset| -0.05;
  with the glint's sideways travel through focus +0.11 (p 1e-4; terciles 1.78, 1.83, 2.15).
  Whatever widens the glints, it is not their depth.
- At the surface's focus, the short frame's glint is the size of its own-focus self for 67 % of
  glints (offset under 2 planes) and 1.3-1.9 times it for the rest. A merge held to the surface
  would draw this beetle's glints at most a little softer than their own focus, and smaller than
  today's render does.
- Optical restoration changes nothing here (the glints are carried around it, GR1). Depth-guided
  fusion narrows the enlargement (1.60 against 1.92) and keeps more glints isolated (722 against
  393); it runs on the CPU fold only (295 s against 62 s on this host, not a timing).
- **Witness at 1:1** (`witness.py`, one display transform: luminance, the long frame matched to the
  master's body by its median, the short frames by that times the measured ratio 80, white at the
  master's 99.5th percentile, 2x2-binned RAW panels). Pronotum crop x 7300, y 2900 (400 px; zoom of
  its rows 150-280, columns 0-130): the short frame at the glints' focus shows compact points of 3-4
  px; the default render draws many of the same glints as discs of 10-15 px with blotched interiors
  and bright rims, the size of the glints' defocused discs in the long frame 7 planes away; depth
  fusion draws them compact but hazed. Elytra crop x 4600, y 2700: the short frames at plane 147
  (texture focus) and 149 (glint focus) are indistinguishable; the ridge glints are sharp where the
  surface is. Texture and glint peaks per crop: elytra 147/149, margin 131/131, apex 107/107,
  pronotum 104/111 and tarsus 21/15 (both crops tilt through focus across 400 px, so a crop-wide
  texture peak and the brightest 3 % sit on different parts of the surface; the per-glint annulus
  measure above is the one that pairs a glint with its own surface).

**Verdict on this subject: E14's premise does not hold.** The glints come into focus with their
surface (within about a plane, inside the null), their offset does not grow with size, and the
render's glint defect at 1:1 (defocused discs elected in place of the compact glint) is the same
size at every offset, so a layer fused at the glint's own depth would not remove it. ARGUED: the
defect is the election's (the specular plan's finding 2 and section 4, GS: a bright disc's edge
outscores the in-focus point in the coarser bands); the remedy is a selection held to the surface
at glint sites, which needs no second depth because the glint's depth is the surface's.

## Premise test 2: the butterfly (stack-1796590004308-2293)

A sunset moth: iridescent wing scales, a scaled abdomen, hair. 99 four-shot planes, 8 lens units
apart, 0.5 s; an exposure ladder of 1/20 s and 1/200 s on every second plane. The 1/200 s rung is
used here (it never clips; the 1/20 s rung clips glint cores, 573 sites at plane 51), ratio to the
base about 245 (render log: 24.2-25.0 to the 1/20 s rung, rungs 9.93-10.1 apart).

```
stack-index.py <stack> S2/index.json, then keep tier base and shutter 65736 (1/200 s) -> S2/index-hl200.json
glint-cache.py <stack> S2/index-hl200.json S2/hl 1 highlight; glint-cache.py ... S2/base 1 base
glint-track.py; glint-remeasure.py; glints/merge-rg.py; e14-glint-depth.py --s0max 25;
glints/e14-same-metric.py; glints/e14-summary.py                       (as for the scarab)
python glints/render.py s2-default <stack> --keep
python glints/witness.py S2 <master> <in-focus warpmap> 1 <crop> <x> <y> 400 245   (six crops)
python glints/fit-placement.py S2/placement.json S2/witness-*.json
python glints/e14-render-glints.py S2 <master> S2/render-glints.json <warpmap> 1 S2/placement.json
python glints/render-vs-travel.py S2
```

42,559 tracks, 4,826 compact parabolas, 4,034 with a confident surface focus. MEASURED:

| Quantity | n | Median (se) | Spread (MAD sigma) | Beyond 2 planes | Beyond 4 |
| --- | --- | --- | --- | --- | --- |
| Glint by smallest size minus surface | 4,034 | +0.97 (0.05) | 2.29 | 44 % | 15 % |
| **Glint by the same criterion minus surface** | 4,034 | **+0.39 (0.02)** | **1.04** | 12 % | 2.0 % |
| Null (one half-annulus estimate) | 3,935 | -0.21 (0.01) | 0.68 | 8.6 % | 1.5 % |

By in-focus size: +0.49 (se 0.04, n 1,175) under 3 px^2, +0.46 (0.04, 969) at 3-8, +0.29 (0.03,
1,890) at 8-25; correlation with sqrt(size) -0.10. The spread exceeds the null's by
sqrt(1.04^2 - 0.68^2) = 0.79 planes (DERIVED), which the glint side's own estimate can carry: its
short frames are two planes apart and 1/245 of the base exposure; the tails are the null's (2 %
beyond 4 planes against 1.5 %). +0.39 planes is 3 units, a disc of 0.5 px at the surface's focus
(0.16 px per unit). No growth with size, again falling. ARGUED: wing scales are flat plates, which
reflect the lamp from the surface itself; nothing in mirror optics puts their glints elsewhere.

The render against the single frame (2,910 glints with both frames, 2,839 placed; placement fit
within 1.05 px at six crops, -0.74 % scale and (20.4, 31.7) px): own-focus 9.9 px^2, surface-focus
10.7 (ratio 1.00 for 90 % of glints), render 12.6 px^2, **1.24 times the own-focus frame**
(isolated 1.26), by offset 1.26 / 1.22 / 1.20 / 0.96 (0-1, 1-2, 2-4, over 4 planes); rank
correlation with |offset| -0.08, with travel -0.03. Planted blur control reads +1.92 px^2 for 1
(the render's windows are crowded with neighbouring scales' glints), so 1.24 is an upper bound.
Witness, wing crop x 5600, y 2400: the render's scale glints match the short frames at planes 47
and 51 in shape and size (the frames are 2x2-binned, the render full resolution; the render looks
the sharper). Texture and glint peaks per crop: wing 47/51, abdomen 76/79, orange wing 26/29,
thorax 89/89, upper wing 28/29, right wing 50/49 (short frames every second plane).

**Verdict on this subject: the premise does not hold either,** and here the render's glints are
already close to the single frame.

## What the glints do lack, then

**Not range, on these two stacks.** MEASURED (every third short and long cached frame): no short
frame clips (scarab 1/30 s at most 7,212 DN of 16,383; butterfly 1/200 s at most 7,159), while the
long frames clip on 53 of 61 (scarab, median 3,171 sites) and 33 of 33 (butterfly, median 53,092);
the render logs report every pinned long sample fully replaced and none near the companion's own
pin. The exposure ladder (N13, default on) runs on the butterfly's two rungs (99 planes whole). The
green-and-gold scarab's range shortfall (2026-12-05) was a capture with too shallow a highlight
group, which the ladder now captures.

**On the green scarab, selection.** The render draws compact glints as defocused discs with rims,
about twice their area, at every depth offset alike (table above; strip
`C:\strehl-scratch\night\shared\glints\scarab-pronotum-x7300-y2900.png`). Depth-guided fusion
draws them compact (1.60 against 1.92, visibly at 1:1) but is CPU-only and hazes dark legs, which is
why the specular plan's GS2 failed its gates.

## Recommendation

1. **Do not build E14 as written.** On both compact-glint subjects the glint is in focus where its
   surface is (scarab +1.16 planes inside a null of the same spread; butterfly +0.39), the offset
   does not grow with glint size as mirror curvature requires, and the render's glint defect does
   not depend on the offset. Paraxially a bump's glint lies s / alpha behind the surface for a glint
   of object size s under a lamp of angular size alpha (first section above); compact glints are small, so
   their depth is small. Together with 2026-12-05, three specular subjects now refute it.
2. **Build the specular plan's GS3 instead: the glint layer at the surface's depth.** GS3 splits
   each sample above about 8 times the local body level into a body part and a glint part, merges
   the body as now, and accumulates the glint part with the depth prior's weights alone, then adds.
   That is E14's additive layer with the one change tonight's measurements license: its depth is
   the surface's, which the render already measures (the in-focus alignment survey, GS1's map). It
   keeps the election everywhere else, so the legs keep their election and do not haze (GS2's
   failure). Gate it with this lane's instrument: on the green scarab, render glint size over
   own-focus size in the 0-1 plane bin from 2.12 toward the surface-focus frame's 1.00 (control:
   the planted blur), the pronotum and elytra witness strips, GS5's haze and flat-ROI gates, and the
   butterfly no worse than 1.24; rule 51 on both folds after.
3. The f/8 butterfly stack the rig lane may take tonight was not measured; at f/8 the depth of field
   grows, so any glint-surface offset shrinks further in planes. Not worth a run for E14.

## What was not done, and limits

- No engine code: the premise failed on both subjects, so nothing to time or default (rule 51
  does not arise). No byte-freeze change, no `check-defaults.py` row.
- The size estimator over-reads on render windows (planted 1 px^2 reads 1.6-1.9), so render sizes
  are upper bounds; comparisons are like for like. Surface focus is a texture energy over a 12-60
  px annulus; its null is biased +0.65 planes on the scarab and -0.21 on the butterfly (the
  half-annulus split is not symmetric on a curved, lit body), which bounds any claim of a sign.
- One render per arm; arms' wall times are from a shared host, not timings.
- Author-run, not independently reviewed.

Scratch (caches 51 GB, renders, warp maps) deleted at the end of the lane.
