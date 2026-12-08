# rims lane: the glint layer's fine-band shortfall is the election's artefacts, not lost detail

The question ([README](README.md)): the glint layer (`STREHL_GLINT_LAYER=depth`, off by default)
reads 0.96-0.97 on the display-domain fine-band gate (layer over off, core and ring, threshold 0.98)
on the scarab's ring and the wing's core, for every restoration choice. gs3b and gs3c argued,
without proof, that the election's bright disc rims going explain it. This lane checks that
independently, by reading the code and the data, with methods that can fail both ways.

## Verdict

**Artefacts, not detail, on both failing subjects. The kind of artefact differs between them.**

- **Scarab S1, ring (0.969):** the shortfall is the **disc rims**. MEASURED over the whole frame:
  it sits in the 1.3 % of the frame within 2 px of the edge of the discs the layer removes. Those
  pixels read 0.877 and carry -2.9 of the -3.1 points. The texture pixels away from any disc read
  1.003.
- **Wing s26, core (0.963):** the shortfall is mostly **dark holes and mottling inside clipped
  glare**, an artefact of the election. Over the whole frame, the 0.27 % of core pixels within
  3 px of a hole carry -2.0 of the -3.7 points. No single frame out of 69 (frames 41-109) shows
  these holes, though the frames clip the same glare more widely.
- **Ground truth:** the single frame at each tile's own focus. Each arm's fine band is split into
  the part a 5 x 5 kernel can predict from that frame's fine band (`E_exp`, cross-validated) and
  the rest (`E_res`). Against off:
  - the layer keeps or gains the frame's detail: in the gate's classes `E_exp` is 0.998-1.79 on
    every subject and sample (table in section 3);
  - it loses unexplained energy: `E_res` is 0.31-0.93.
- **The measure can fail both ways.** A planted blur of off inside the mask, of about the observed
  shortfall's size, reads 0.934-0.973 on `E_exp` (fails 0.98). Planted rims at random points read
  1.001-1.026 on `E_exp`, while the old gate's energy rises by up to 23 %.
- **Residue.** Two subclasses on the wing may hold a small real loss (UNVERIFIED as detail, inside
  the 2 % tolerance or with an interval that reaches 1.0):
  - texture pixels of the ring away from discs: `E_exp` 0.989 [0.977, 0.998];
  - core pixels away from disc edges: 0.94 [0.88, 1.00].

  In the wing blocks chosen because the old gate drops most there (a selection biased towards
  loss), the ring's texture reads 0.93 [0.88, 0.98]. Sections 4 and 6 give the size.

**Proposed gate** (section 7): the frame-anchored `E_exp`, arm over off, at least 0.98 in core and
ring, and `E_res` at most 1.02. Each run must also show the planted blur failing and the random rims
passing. Under it the glint layer (`RESTORE=on`) passes on all four subjects:

| Subject (sample) | Core `E_exp` | Ring `E_exp` |
| --- | --- | --- |
| Scarab S1 (1,440 tiles) | 1.79 | 1.215 |
| Wing s26 (all 3,670 mask tiles) | 1.114 | 1.002 |
| Butterfly S2 | 1.106 | 1.114 |
| f/8 butterfly | 1.074 | 1.111 |

`split4` scores the same to within 0.02. The gate does not test glint size or the layer's cost;
those stand as gs3b and gs3c left them.

## Setup

- Worktree `C:\strehl-wt\rims` on `sw/rims` from `d05aaee05`. Release CLI built there:
  `cargo build --release --locked -j 8 -p strehl-cli`, "Compiling strehl-cli" seen, exit 0. Copied
  to `strehl-rims.exe`, sha256 `06b70b8bc934`.
- No source changes. Analysis scripts are in [rims/](rims/); small results are in
  [rims/results/](rims/results/).
- Renders: [rims/render.py](rims/render.py), the review's harness. Every `STREHL_*` cleared, then
  `STREHL_PIXEL_SHIFT=remosaic`, a private `STREHL_CACHE_DIR` per capture, and 32 rayon and
  pyramid workers. GPU fold.
  - Driven by [rims/batch.sh](rims/batch.sh): one render per hold of `render.lock`, and a wait
    while `host-quiet.lock` was held.
  - 151 renders, all exit 0. None ran while the owner was gaming (every log says `gaming: False`).
  - No timings taken.
- Arms:
  - `off`: `STREHL_GLINT_LAYER=off`, plus `STREHL_DEPTH_MAP=on`, which writes a sidecar and moves no
    pixel (VERIFIED: hashes below).
  - `on`: `=depth`, `RESTORE=on`.
  - `split4`: `=depth`, `RESTORE=split`, `SPLIT_CAP=4`.
- Single frames: `STREHL_ONLY_FRAME=k STREHL_OPTICAL_RESTORE=off STREHL_GLINT_LAYER=off`, which
  renders focal plane k of the 4-shot stack alone. 140 of these: S1 113-154, wing 41-109, S2 27-40,
  f/8 butterfly 28-41.
- Analysis: Python while `host-quiet.lock` was free, four processes at most, BLAS at 4 threads.

### Reproduction (VERIFIED)

| Capture | Arm | Master sha256 | Earlier lane |
| --- | --- | --- | --- |
| Scarab S1 `stack-1796268703331-23913` | off | `f60451b2f063` | review, gs3b, gs3c |
| | on | `1f5b2aefab62` | gs3b `s1-def2` |
| | split4 | `350c6dd9c412` | (gs3c did not publish it) |
| Wing s26 `stack-1795713444768-14989` | off | `10389f5ef050` | gs3b |
| | on | `1ec01d7f1217` | gs3b `s26-def2` |
| | split4 | `7344f92bdd88` | |
| Butterfly S2 `stack-1796590004308-2293` | off | `190b632f2753` | review |
| | on | `97d321595749` | gs3b `s2-def2` |
| | split4 | `d0d0c761d5fa` | |
| f/8 butterfly `stack-1796648455445-2293` | off / on / split4 | `3186746478f6` / `31f3766d0fe2` / `1ec38ca1bbcb` | |

`gs3b/fine-display.py` on these masters reproduces the gate the lanes reported, core / ring
(MEASURED):

| Subject | `on` | `split4` | Earlier lanes |
| --- | --- | --- | --- |
| S1 | 1.0886 / 0.9691 | 1.089 / 0.9616 | gs3b 1.089 / 0.969; gs3c 1.089 / 0.962 |
| Wing | 0.9629 / 0.9846 | | |
| S2 | 1.0169 / 1.0392 | | |
| f/8 butterfly | 1.0182 / 1.0535 | | |

## 1. Where the shortfall sits, over the whole frame (no frames needed)

[rims/rimgate.py](rims/rimgate.py) uses `fine-display.py`'s domain, band and classes. It splits
core and ring by the off render's discs:

- `D = gauss_1.5(off) - gauss_1.5(on)` on display green, and `S = D > 0.02`: the light the layer
  took away;
- `edge`: within 2 px of S's boundary (the disc's rim);
- `disc`: inside S, farther than 2 px;
- `clear`: outside S, farther than 2 px (texture).

MEASURED, `on` over off. "Part" is the subclass's share of the class's change, in points of the
class's off energy.

| Class | S1: share of frame | S1: off energy share | S1: on / off | S1: part | Wing: off energy share | Wing: on / off | Wing: part |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ring (all) | 13.3 % | | **0.969** | -3.1 | | **0.985** | -1.5 |
| ring edge | 1.26 % | 23.8 % | 0.877 | **-2.92** | 2.3 % | 0.923 | -0.17 |
| ring disc | 0.21 % | 3.8 % | 0.898 | -0.39 | 0.4 % | 1.121 | +0.04 |
| ring clear | 11.9 % | 72.5 % | **1.003** | +0.22 | 97.4 % | 0.986 | **-1.41** |
| core (all) | 3.1 % | | 1.089 | +8.9 | | **0.963** | -3.7 |
| core edge | 0.90 % | 34.3 % | 1.268 | +9.2 | 11.2 % | 1.237 | +2.65 |
| core clear | 1.94 % | 57.9 % | 0.970 | -1.76 | 86.9 % | **0.920** | **-6.93** |

- **S1's ring is the rims**: the disc-edge pixels carry the whole shortfall, and the texture is
  untouched. `split4` the same way: ring 0.962, edge 0.863, clear 0.999.
- **The wing has almost no discs to remove**: edges are 0.08 % of the frame. Its shortfall sits in
  "clear" pixels, mostly in the core.

[rims/holes.py](rims/holes.py) `split` finds what the wing's "clear" core loss is. A hole is green
below 0.3 x white where at least 40 % of the surrounding Gaussian (sigma 2 px) is at or above
white: a dark spot inside clipped glare. MEASURED, `on` over off, near = within 3 px of a hole of
the off render:

| Class | Wing: px | Wing: off energy share | Wing: on / off | Wing: part | S1: on / off | S1: part |
| --- | --- | --- | --- | --- | --- | --- |
| core near holes | 2,251 (0.27 % of core) | 2.7 % | 0.246 | **-2.04** | 0.261 | -1.52 |
| core rest | | 97.3 % | 0.983 | -1.66 | 1.106 | +10.4 |
| ring near holes | 1,841 | 1.1 % | 0.750 | -0.27 | 0.715 | -0.11 |
| ring rest | | 98.9 % | 0.987 | -1.27 | 0.970 | -2.98 |

Are the holes real? [holes.py](rims/holes.py) `frames` checks. It takes the 42 wing blocks (128 px)
that carry most of the core and ring loss (`blocks.py`, top 24 of each). It registers every frame
41-109 to off on each block and counts hole pixels inside the mask. MEASURED:

- Over the 42 blocks: off 155 hole pixels, on 79, split4 81.
- The **largest count in any single frame** summed over the blocks is 8. Each block has at most
  2 hole pixels in any frame, and 34 of the 42 blocks have none in any frame.
- **The control that could have failed:** the frames do clip there, so a hole would be detectable.
  The most clipped frame holds 695-4,889 clipped pixels per block, against off's 298-814.
- So the holes, and the dark mottling inside the glare around them, are the election's own
  artefacts. The layer removes about half of them. Crops: section 5.

## 2. Ground truth: the frame at the tile's own focus

The method is [rims/anchor.py](rims/anchor.py). It works on 64 px tiles of the mask (mask at
least 30 % of the tile; depth map from the off render's `STREHL_DEPTH_MAP=on`).

1. **Tiles.** [rims/tiles.py](rims/tiles.py) picks them by rule. In the `b` sample the depth map's
   cells inside the tile have an interquartile range of at most 1.5 frames; in `w`, at most 3
   frames; in `all`, any range.
2. **Own focus, chosen without the arms** (`sharp`): of the frames within +-3 of the map's focus,
   the one with the most fine-band energy of its own over the tile's non-core pixels. For the
   wing's `all` sample the choice is `joint` instead: of the frames within +-6, the one whose
   explained share, summed over off and on, is largest (symmetric in the two arms).
3. **Registration.** The frame is registered to off by integer phase correlation of the bands: the
   frame's global offset (outliers more than 64 px from the median replaced by the median), then a
   256 px window around the tile, then +-6 px on the tile.
4. **Fit.** Display green as `fine-display.py` (the off render's tone white), DoG 0.7-1.6 px. Per
   tile and class, the arm's band is fitted as `h * band(frame)`, with `h` 5 x 5 (a tiny ridge),
   by two-fold cross-validation over a 16 px checkerboard.
   - `E_exp` is the energy of that prediction; `E_res` is what is left.
   - The kernel absorbs gain, the MTF and sub-pixel shift. It is too small to build a 16 px
     defocus disc from a compact glint.
5. **Reading.** A real detail loss lowers `E_exp`. An artefact the frame does not hold, such as a
   rim, a hole or noise, lives in `E_res`.

**Controls, each able to fail** (MEASURED, on every run):

1. **Planted detail loss**: off with `0.1 m (gauss_1.0(off) - off)` inside the soft mask. It costs
   2.9-7.6 % of the old gate's energy. `E_exp` reads **0.934-0.973** in every run, subject and
   class: it fails 0.98.
2. **Planted artefact**: annuli (radius 8 px, sigma 0.8, peak 0.08 display) at random mask points,
   one per core component, added to off.
   - The old gate's energy rises by +0.3 % to +22.9 %.
   - `E_exp` moves +0.1 % to +2.6 %, so it passes.
   - The same annuli centred on the cores (`+rims`) are **not** uncorrelated on the wing: its glare
     blobs have edges near 8 px, and there `E_exp` rises 9-13 %. Hence the random version.
3. **Planted blur on the layer arm**, at 0.15: `E_exp` falls 4.0-4.9 % in the ring and 8.2-9.6 %
   in the core, about as much as the arm's own `E_tot`. The instrument stays sensitive at the arm's
   own level.
4. **Focus probe and shared noise.** The layer draws mostly from the frames near focus, so its
   noise is partly the anchor frame's, which could inflate its `E_exp`. If that mattered, on/off
   would fall away when the anchor moves to frame k+d, whose noise is independent. It does not:
   - S1 ring: on/off reads 1.205-1.210 for d = -1, +1 and 1.197 at +3, against 1.215 at d = 0.
   - Wing ring: 0.996-1.005 for every d.
   - On/off falls only at d = -6 (S1 1.07), where the frame is far out of focus and off's
     defocused content matches it relatively better. That is expected, and it shows the probe is
     sensitive.
5. **Outside the mask** the arms are bit-identical. Ratios there read 1.0000 (sanity).

**A trap, fixed before the final runs.** The first wing runs registered every frame with one global
offset. On the wing the placement drifts across the frame with scale, and some frames' global
correlation locked on a wrong peak (up to 504 px). The fit then explained only 22 % of off's band
(explained share), and the on/off ratios were noise-level copies of the old gate. After the
per-tile 256 px search and the outlier rule, the wing's explained share is 0.78-0.93. Every number
below is from the final script ([rims/run-anchor.sh](rims/run-anchor.sh)); the earlier runs were
deleted.

## 3. Results (MEASURED, [rims/results/](rims/results/) `*-final-*.txt`)

Ratios are `on` (`split4`) over off. Sums over tiles; 90 % bootstrap intervals over tiles (2,000
resamples). "Old" is the gate's own quantity (`E_tot`) on the same tiles.

| Subject, sample (tiles) | Class | Old (`E_tot`) | `E_exp` [90 % CI] | `E_res` | `split4` `E_exp` |
| --- | --- | --- | --- | --- | --- |
| S1, `b` IQR <= 1.5 (503) | ring | 0.991 | **1.240** [1.222, 1.258] | 0.676 | |
| | core | 1.015 | 1.721 [1.631, 1.823] | 0.307 | |
| S1, `w` IQR <= 3 (1,440) | ring | **0.978** | **1.215** [1.203, 1.228] | 0.688 | 1.196 |
| | ring edge (199) | 0.920 | 1.133 [1.093, 1.172] | 0.543 | 1.106 |
| | ring clear | 1.018 | 1.114 [1.106, 1.122] | 0.813 | 1.104 |
| | core | 1.051 | 1.794 [1.724, 1.864] | 0.388 | 1.787 |
| Wing, `b` (1,218) | ring | 0.992 | 0.998 [0.995, 1.004] | 0.932 | 1.000 |
| | core (79) | 1.011 | 1.028 [0.964, 1.127] | 0.751 | 1.026 |
| | core away from edges (74) | 0.952 | 0.961 [0.954, 0.968] | 0.901 | 0.961 |
| Wing, `w` (2,822) | ring | 0.991 | 1.004 [1.001, 1.007] | 0.888 | 1.005 |
| | core (194) | 1.018 | 1.138 [1.085, 1.194] | 0.478 | 1.144 |
| | core away from edges (162) | 0.925 | 0.998 [0.972, 1.025] | 0.603 | 1.006 |
| **Wing, `all`** (3,670; joint focus) | ring | **0.982** | **1.002** [0.997, 1.006] | 0.909 | 1.000 |
| | ring clear | 0.982 | 0.989 [0.977, 0.998] | 0.913 | 0.989 |
| | core (271) | **0.929** | **1.114** [1.058, 1.172] | 0.405 | 1.111 |
| | core away from edges (221) | 0.827 | 0.942 [0.880, 0.999] | 0.437 | 0.942 |
| S2 (1,041) | ring | 1.056 | 1.114 [1.107, 1.121] | 0.803 | 1.095 |
| | core (264) | 1.006 | 1.106 [1.084, 1.128] | 0.383 | 1.102 |
| f/8 butterfly (1,259) | ring | 1.076 | 1.111 [1.105, 1.117] | 0.824 | 1.087 |
| | core (403) | 1.017 | 1.074 [1.059, 1.091] | 0.666 | 1.053 |

Reading:

- **S1:** on the 1,440 tiles, where the old gate reads 0.978 (whole frame 0.969), the layer
  carries 1.2 times off's frame-explained ring detail and 0.69 times its unexplained energy. On
  the disc-edge pixels the old gate reads 0.920, yet `E_exp` is 1.13. What goes there is not in
  the frame at focus: it is the rims.
- **Wing:** the `all` sample is the whole mask. Its old-gate figures (0.929 / 0.982) are close to
  the whole frame's (0.963 / 0.985). The ring's explained detail is unchanged (1.002) and the
  core's rises (1.114). The core's unexplained energy falls to 0.41.
- **A residue on the wing**, on core pixels away from disc edges:
  - 0.942 [0.880, 0.999] on `all`, 0.961 on `b`, 0.998 on `w`;
  - ring texture 0.989 [0.977, 0.998].

  These may be a small real loss: averaging several frames near focus (power-4 weights) softens a
  little more than the election's per-coefficient choice. The samples disagree in size, so this is
  UNVERIFIED as detail. These are subclasses, fitted on their own; the gate's classes (core and
  ring as wholes) pass.
- **Butterflies:** the layer gains on every class. This agrees with the old gate, which they
  already passed.
- `split4` is within 0.02 of `on` everywhere. It does not change the verdict.

## 4. The blocks where the old gate drops most (selected; biased towards loss)

These are the 204 tiles of the 42 wing blocks of section 1 (joint focus). The blocks were chosen
*because* on's band is lowest there, so `E_exp`, which is part of that band, is biased down
(regression to the mean). DERIVED; the size of that bias is not measured.

| Class | Old | `E_exp` [90 % CI] | `E_res` |
| --- | --- | --- | --- |
| core (27 tiles) | 0.699 | 1.162 [1.011, 1.344] | 0.310 |
| ring (135) | 0.873 | 0.961 [0.910, 1.010] | 0.732 |
| ring clear | 0.874 | 0.928 [0.882, 0.979] | 0.748 |

- In the worst glare blocks, the core's loss is entirely unexplained energy.
- The ring there loses 4-7 % of explained detail beside 27 % of the rest.
- Upper bound on a real local loss (ARGUED): about 4-7 % of the ring's texture detail around the
  wing's worst glare. Those tiles hold 160,568 ring pixels, 1.8 % of the wing's ring.

## 5. Native crops (`C:\strehl-scratch\sw\shared\rims\`)

All are 1:1 and unresampled, with one display transform per image: the off render's tone white,
clip, sRGB curve. The script is [rims/crops.py](rims/crops.py). Single frames are read at the
integer offset printed in their label (`rims/offset.py`, phase correlation over 512 then 256 px).
Luminance, mask panel last.

- `s1-pits-x5530-y2930-200px-w1.31.png` (off, on, split4, frames 144 and 146) and
  `s1-pits-x5264-y2896-200px-w1.31.png` (frames 142, 146):
  - **off** draws grey, mottled discs with dark speckle around the pronotum's pits;
  - **on**, split4 and both frames draw compact bright points along the pit rims;
  - the texture between pits is the same in all of them.
- `s26-vein-x4828-y1884-200px-w0.72.png` (frames 55, 57, 59): off has a black hole in the vein's
  glare. On and every frame draw the glare filled.
- `s26-glare-x7772-y1372-200px-w0.72.png` (frames 60, 64, 68): off's glare blob has dark centres
  and black holes. On fills most of them; the frames are filled and smooth.
- `s26-glare-x7000-y1116-200px-w0.72.png` (frames 48, 52, 60): black slivers inside the clipped
  glare in **both** off and on. The frames are filled. The layer does not remove every hole.

## 6. What is lost, and where (the "detail" side, for completeness)

Nothing large in the gate's classes. The candidates:

- The wing's core pixels away from disc edges, most of the core: `E_exp` 0.94-1.00 by sample.
- The wing's ring texture: 0.989 on the whole mask.
- The wing's worst glare blocks: ring texture 0.93, a selected sample.

ARGUED mechanism: the layer is a power-4 weighted mean of frames near focus. Where several frames
are about equally sharp, the mean is slightly softer than any one of them, and softer than the
election's per-coefficient choice. On S1 and the butterflies it does not show, because the
election's discs dominate there. Not built or tested: a sharper weight power, or the layer
restricted to the core plus the disc annulus.

## 7. Proposed gate

**Frame-anchored detail** replaces "display fine band, core and ring, at least 0.98":

1. **Renders.** off and the arm with `STREHL_GLINT_LAYER_DUMP` and `STREHL_DEPTH_MAP=on`. Then the
   single frames (`STREHL_ONLY_FRAME=k STREHL_OPTICAL_RESTORE=off`, about 6 s each) at the own
   focus of the mask's tiles, plus or minus 3 (or 6).
2. **Tiles.** 64 px tiles of the mask, at least 30 % mask, own focus chosen without favouring an
   arm (`sharp` or `joint`).
3. **Pass:** in core and ring, `E_exp(arm) / E_exp(off) >= 0.98`, with the 90 % bootstrap lower
   bound reported, **and** `E_res(arm) / E_res(off) <= 1.02` (the arm adds no energy that the
   frame at focus does not hold).
4. **Instrument checks, the same run:**
   - `off+blur0.1` must read `E_exp < 0.98` in both classes;
   - `off+rims-rand` must read `E_exp` within 0.98-1.03 while its `E_tot` rises;
   - on/off must not fall by more than 0.02 between d = 0 and d = +-1 (no shared-noise artefact).

Why it is right where the old gate was not:

- The old gate counts every fine-band joule, so an arm that **removes** an artefact (rims, holes)
  fails it. An arm that **adds** one is rewarded: the random rims raise its ring by 4-23 %.
- The new gate reads only what the in-focus frame holds. It fails the planted 3-7 % detail loss
  (0.934-0.973) on all four subjects, ignores the planted artefact (+0.1 to +2.6 %), and refuses
  added artefacts through the `E_res` bound.

The glint layer under it, `on` (`split4`), all pass:

| Subject (sample) | Core `E_exp` | Ring `E_exp` | Core `E_res` | Ring `E_res` |
| --- | --- | --- | --- | --- |
| S1 (`w`) | 1.794 (1.787) | 1.215 (1.196) | 0.388 | 0.688 |
| Wing (`all`) | 1.114 (1.111) | 1.002 (1.000) | 0.405 | 0.909 |
| S2 | 1.106 (1.102) | 1.114 (1.095) | 0.383 | 0.803 |
| f/8 butterfly | 1.074 (1.053) | 1.111 (1.087) | 0.666 | 0.824 |

A cheaper, frame-free screen was also measured: [rims/cheapgate.py](rims/cheapgate.py), the old
gate on pixels farther than 2 px from off's disc edges and 3 px from its holes. It is **not**
proposed as the gate:

- It passes S1 (core / ring 1.019 / 0.999), S2 (1.006 / 1.041) and the f/8 butterfly
  (1.006 / 1.050).
- It still fails the wing's core (0.950), because the glare's mottling is not all holes; the
  frame-anchored measure shows that loss is unexplained energy.
- It is blind to artefacts an arm adds: the random rims raise its kept ring by 8-14 %.

## 8. Limits

- **Own focus is one frame per tile.** The depth map's choice is up to 1-3 frames off its peak (the
  probe's off curves peak at d = +1 to +3 on S1 and the wing). The on/off ratios hold within
  0.02 for d in [-1, +3] (S1 ring 1.197-1.215).
- **S1's sample** is limited to frames 113-154: 1,440 of the 2,337 tiles with depth IQR at most 3.
  Its old gate (0.978) is milder than the whole frame's (0.969). The whole-frame rim split
  (section 1) covers the rest.
- **Clipped glare.** Inside clipped glare, the display domain clips both the frame and the arms.
  There `E_exp` compares clipped shapes.
- **`E_exp` above 1 is not "more detail".** It means the layer's band is closer to the in-focus
  frame than the election's. That is partly the intended compaction. The gate needs only that it
  is not lower.
- **Selection bias** in section 4 is DERIVED, not measured.
- A wing-only `rims-glint` plant was also tried: each glint convolved with an annulus. It moves the
  old gate +0.2 to +0.5 % and lowers `E_exp` by 1-2 %, because the added light veils texture in
  the display domain. It is not a pure artefact plant, so it is not used as a control.

## Commands

From `C:\strehl-scratch\sw\rims`, with `R=experiments/round-2026-12-08/rims`:

- Renders: `bash $R/batch.sh list<N>.txt`, lines `<tag> <capture> KEY=VALUE ... [--keep|--master-only] [--dump]`
- Whole-frame split: `python $R/rimgate.py out/s1-off/master.tiff out/s1-off/log.txt out/s1-on/glint s1-rimgate.json on=out/s1-on/master.tiff split4=out/s1-split4/master.tiff` (and s26)
- Holes: `python $R/holes.py split <off> <off log> <on dump> <out> on=<on> split4=<split4>`; `python $R/holes.py frames <off> <off log> <on dump> <out> s26-blocks.json out/s26-f on=... split4=...`
- Loss blocks: `python $R/blocks.py <off> <on> <dump> <off log> s26-blocks.json [--kept]`
- Tiles: `python $R/tiles.py out/<s>-off/result.depth.tif out/<s>-on/glint <nframes> <out> --T=64 --iqr=1.5|3|1000`
- Configs: `python $R/mkcfg.py out <s> <tiles.json> <cfg.json>` (wide sets filtered to the rendered frame range; `all`: `focus: joint`, `plants: false`)
- Anchored runs: `bash $R/run-anchor.sh C:/strehl-scratch/sw/rims` (anchor.py + summarize.py)
- Screen: `python $R/cheapgate.py <off> <off log> <on dump> <out> on=<on> split4=<split4>`
- Crops: `python $R/crops.py <png> <x> <y> 200 <white> off=... on=... "f<k>=<frame master>@$(python $R/offset.py <off> <frame> <cx> <cy> <white>)" --mask=<on dump>`
