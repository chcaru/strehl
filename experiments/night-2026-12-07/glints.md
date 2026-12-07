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

(RESULTS CONTINUE BELOW)
