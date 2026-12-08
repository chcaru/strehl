# gs3b lane: GS3's glint layer reworked after the review

The review ([review.md](review.md), section 1) found that the GS3 glint layer
(`STREHL_GLINT_LAYER`, built on the night of 2026-12-07, [gs3.md](../night-2026-12-07/gs3.md))
does three things wrong:

- It pastes defocused light where the election has none: 229 blocks on the green scarab and 156
  on a dragonfly wing are over 10x the `=off` render.
- It undoes the optical restoration inside its mask.
- Its `min()` ring darkens.

The root turned it off by default (80fada102). This lane's brief was to rework it so that it
keeps the glint compaction and loses every fault, or to say why it cannot. It stays off by
default (`DEFAULT_ON = false` in every commit); the default is the root's decision.

Worktree `C:\strehl-wt\gs3b` on `sw/gs3b`, scratch `C:\strehl-scratch\sw\gs3b`, native crops in
`C:\strehl-scratch\sw\shared\gs3b\`. Renders:

- [gs3b/render.py](gs3b/render.py), with the review's harness settings: every `STREHL_*` cleared,
  then `STREHL_PIXEL_SHIFT=remosaic`, a private `STREHL_CACHE_DIR` per capture, 32 rayon and
  pyramid workers, linear master and sRGB result kept.
- Driven by [gs3b/batch.sh](gs3b/batch.sh), one render per hold of `render.lock` (the root's rule
  of 19:20).
- Release CLI built in the worktree (`cargo build --release --locked -p strehl-cli`, "Compiling
  strehl-cli" seen).
- GPU fold unless stated otherwise.

## 1. What changed

| Review finding | Cause (review 1.2-1.4) | Change | Switch for the old behaviour |
| --- | --- | --- | --- |
| Ghosts: the brightest frame, not the sharpest, wins | The weight is the raw finest-band energy to the 4th power, and noise energy grows with the signal | The weight is the cell's band-0 energy **less 1.25 x the energy its noise would put there**, from the injected model (luma variance per cell, highlight fusion's ratio squared included, times the band's own noise gain), floored at 0, to the 4th power. Host: `var_cells`/`cell_weights`. Device: new kernel `gl_var` and `gl_cells` modes 1 and 2. | `STREHL_GLINT_LAYER_WEIGHT=energy` |
| Ghosts: a bad layer value qualifies itself | Core test `max(ye, yg)/body` | The core still takes the larger green, but **only where the election's own green holds at least half the core level** (`held`) | `..._CORE_TEST=either` |
| Ghosts: light the election does not hold | None | **Light conservation**: around each core the layer's box mean (radius + 2 plane px) may be at most 2x the election's; the core fades out by 2.5x | `..._CONSERVE=0` |
| Detail drops inside the mask | The layer is blended after the restoration, unrestored | The picture with the layer's target blended in is made **before the restoration** and developed with the picture. `optical_restore::restore` filters its rows with the same per-channel kernels and glint carry (an `extra` buffer), and `smooth_chroma` smooths it. The final blend `p + m (b - p)` touches only `m > 0`. | `..._RESTORE=off` |
| The ring darkens | `min(layer, picture)` of two noisy estimates | Ring target `p - max(0, blur_sigma(p - L))`: the picture less the low-pass part of its excess over the layer, sigma 0.6 master px. It removes the disc's light, keeps the picture's fine detail and adds none. | `..._RING=min` |
| (new, section 5) The delivered photograph moves everywhere | The tone's white, gamut knee and ground key are measured on the picture with the layer | `blend` keeps the samples it replaced, and `write_rgb_full` measures the development on the **picture without the layer** (`Layered::unlayered`) | none (a defect) |

Also:

- `..._BRIGHT` (a white fraction; default 0, off) and `..._RING_SIGMA` (0.5-8) are experiment
  arms.
- Every switch is declared in `scripts/check-defaults.py`.
- `glint-layer.rs` carries 11 unit tests, among them: the excess weight ignores noise and keeps
  signal; the core needs the election's own light; conservation refuses a layer brighter than
  the election; the rings only take light away; outside the mask nothing changes, and
  `unlayered` returns the original picture everywhere.

Two weights I tried and dropped (MEASURED on S1 dumps, `gs3b/core-stats.py`, `gs3b/dumpcrop.py`):

- **`snr`** (energy over noise variance) draws the scarab's glints as defocused discs. Fused
  glint pixels carry the ratio squared (about x6400) in their variance, which divides the
  in-focus frame's weight down.
- **A brightness test at 0.8 of white** kept the pronotum's glints out. Their election green has
  a median of 0.09 of white.

## 2. Controls: the instrument reproduces the review

- VERIFIED: `=off` reproduces the review's off masters bit for bit: S1 `f60451b2f063`, S2
  `190b632f2753`.
- VERIFIED: the first build's behaviour, through the switches, reproduces the review's on master
  of S1 bit for bit (`9e6f95f5cbe4`). The arm's switches are `WEIGHT=energy CORE_TEST=either
  BRIGHT=0 CONSERVE=0 RING=min RESTORE=off`, called "legacy" below. So the refactor is faithful,
  and every gate below has an input that makes it fail.

## 3. Gates

Renders of the rework's defaults (`STREHL_GLINT_LAYER=depth`, nothing else set) against `=off`
from the same build. "Legacy" is the first build through the switches.

| Gate (failing input) | S1 scarab | s26 wing | S2 butterfly | f/8 butterfly `stack-1796648455445-2293` | Weevil `stack-1795460665629-8651` (non-specular) |
| --- | --- | --- | --- | --- | --- |
| Mask share; cores (candidates; refused by conservation) | 16.24 %; 76,972 (213,708; 3,318) | 16.00 %; 24,168 (111,840; 536) | 22.86 %; 59,637 (201,531; 0) | 25.69 %; 70,167 (220,273; 0) | 4.07 %; 2,470 (14,760; 0) |
| `review/pasted.py`, 16 px blocks over 10x off and 0.02 (legacy: S1 229, wing 156) | **0** | **0** | **0** | **0** | **0** |
| Same, over 4x | 2 (512 px; glint-adjacent, 5x) | 0 | 0 | 0 | not run |
| Linear master samples differing outside the mask (`gs3b/identity.py`) | **0** | **0** | **0** | **0** | **0** |
| sRGB result pixels differing outside the mask (`gs3b/srgb-identity.py`; first gs3b build: S1 9.3 M, wing 24.6 M, S2 36.9 M) | **0** of 50.4 M | **0** of 50.6 M | **0** of 46.5 M | not rendered | not rendered |
| Tone white, off -> on (section 5) | 1.31467 -> 1.31467 | 0.72267 -> 0.72267 | 1.77658 -> 1.77658 | not rendered | not rendered |
| **Display fine band, core / ring** (`gs3b/fine-display.py` at the off render's tone white, deciding reading; legacy S1 0.906 / 0.825) | 1.089 / **0.969** | **0.963** / **0.985** | 1.017 / 1.039 | 1.018 / 1.054 | 0.989 / 0.998 |
| Display fine band, median of 128 px blocks (10th percentile) | 1.000 (0.908) | 0.987 (0.961) | 1.013 (0.946) | 1.023 (0.958) | 0.996 (0.988) |
| Linear fine band, core / ring (`review/region-stats.py`; legacy S1 1.91 / 0.88) | 1.48 / 1.38 | 0.78 / 0.95 | 1.11 / 1.08 | 1.03 / 1.08 | 1.009 / 0.993 |
| GS5 "detail", whole frame (non-specular gate: at least 0.98) | 0.897 (legacy 0.858) | not run | 0.961 | 0.971 | **0.997** |
| New / cleared negative-channel samples (`gs3b/negatives.py`; legacy S1 257 k / 469 k) | 190 k / 279 k | 8.4 k / 7.8 k | 184 k / 111 k | 170 k / 97 k | 3.7 k / 2.7 k |
| CPU fold master = GPU fold master | not run (S1 CPU render about 700 s) | **VERIFIED** `a11492a8bf07` | **VERIFIED** `3ca714763034` | not run | not run |
| Glint size, render over own-focus frame (section 6) | **1.230** (off 1.921, legacy 1.043; `RESTORE=off` 1.057) | no instrument | **1.129** (off 1.231; `RESTORE=ring` 1.119) | no instrument | no instrument |

Reading the gates:

- **Ghosts, identity, CPU = GPU, the weevil: pass.** The weevil is not glint-free: its mask
  covers 4 % of the picture. There the layer changes the display fine band by less than 1.2 %,
  and GS5 detail is 0.997.
- **The fine band in the display domain: fails narrowly** on the scarab's ring (0.969) and the
  wing's core and ring (0.963 / 0.985). It passes on both butterflies. Section 4 separates the
  causes.
- **The scarab's GS5 detail (0.897) is not the non-specular gate.** Its crop lies inside the
  mask, where the election's disc rims are the "detail" that goes (review 1.3; section 4).

## 4. The fine band: what moves it

The review's band (DoG 0.7-1.6 px of green, squared) is summed over linear samples in
`region-stats.py`. That makes glare at many times white the whole figure. On the wing, three
128 px blocks of glare at 3-6 linear (5-9x the tone white of 0.68) carry 68 % of the linear
loss (`gs3b/fine-blocks.py`). The crop `s26-glare-x5888-y2688-200px.png` shows those spots
compacted, not softened. The delivered picture clips them.

So the deciding reading is the display domain (`fine-display.py`): green clipped at the render's
own tone white, then the sRGB curve, as the root asked. ARGUED: the tone's contrast and shoulder
are monotone and equal for both arms, so they are left out.

Separating the causes on the wing (MEASURED, all arms on the default arm's mask; display
domain, core / ring against off):

| Arm | Core | Ring | Median block |
| --- | --- | --- | --- |
| Layer unrestored (`RESTORE=off`) | 0.913 | 0.933 | 0.935 |
| Layer restored (the default) | 0.963 | 0.985 | 0.987 |
| Restored, ring sigma 2 | 0.960 | 0.990 | 0.990 |

- **Restoring the layer** brings back 5.5 % of the band in both core and ring, measured directly
  (unrestored -> restored, 1.056 / 1.055, 10th percentile 1.026, at the first build's tone white 0.6805). The review's second fault is
  therefore fixed in the code path that produces the headline.
- **The ring rule** costs 0.5 % on the wing between sigma 2 and 0.6.
- **The rest is the layer's content**: compacted glints instead of the election's rimmed discs.

On the scarab's pronotum, the ring's figure rises with the rims left behind (MEASURED, display
ring): min 0.951 < sigma 0.6 0.969 < sigma 1 0.992 < sigma 2 1.015. The crops show the reverse
order of cleanliness:

- sigma 2 leaves dark rims and residual disc rings (`s1-pronotum-x7350-y3050-200px.png`, panel
  "ring-s2");
- sigma 1 keeps faint rings;
- sigma 0.6 and min are clean.

So the band can be fooled upward by rims, and a ring rule that passes the gate on the scarab
does so by keeping the artefact the layer exists to remove. ARGUED: the remaining 1.5-3.1 % ring
shortfall is the disc rims going, not detail. The only independent evidence is the glint-size
instrument (section 6) and the review's single-frame correlation, which I did not rerun.

I kept sigma 0.6.

## 5. The tone's white moved the whole photograph (fixed)

MEASURED on the first gs3b build:

- The layer is bit-identical outside its mask in the linear master, but it moved the tone's
  white. Scarab: 1.315 -> 1.207, about 0.12 stop brighter everywhere. Wing: 0.723 -> 0.681.
- The tone, the gamut knee and the ground key are measured on the whole picture. Compacting and
  brightening glints changes those statistics.
- The delivered sRGB result therefore differed outside the mask in 24.6 M of 50.6 M wing pixels
  (up to 1,533 codes) and in 36.9 M of 46.5 M on S2. S2's white moved only 1.77658 -> 1.77624,
  yet every pixel moved; the knee and key carry the rest.

Fix (`image_out.rs` `write_rgb_full`, new argument `measured`; `glint-layer.rs` `blend` and
`Layered::unlayered`):

- `blend` stores the samples it replaces in the layer's buffer.
- The write measures tone, knee and key on the picture without the layer. The linear master's
  stored display baseline is therefore the off render's too.

VERIFIED on the fixed build:

- Wing and S2: 0 sRGB pixels differ outside the mask. The tone line of the log equals off's
  exactly.
- The linear masters are pixel-identical to the first build's. Their file hashes differ only by
  the embedded baseline: `s26-def2` `1ec01d7f1217`, `s2-def2` `97d321595749`.

- Scarab: the first build changed 9.3 M sRGB pixels outside the mask (up to 2,024 codes); the
  fixed build changes 0 of 50.4 M, and its tone white is off's, 1.31467.
- VERIFIED that off is untouched by the fix: `=off` on the fixed build writes the same linear
  master (`10389f5ef050`) and a byte-identical sRGB result on the wing.

## 6. Glint size against the single frame at the glint's own focus

The glints lane's instrument, rebuilt in this lane's scratch with these files:

- [gs3b/instrument.sh](gs3b/instrument.sh): caches of the short and long frames, glint tracks,
  re-measured colours, each glint's own focus from `e14-glint-depth.py`, and the surface metric;
- [gs3b/measure.sh](gs3b/measure.sh): witness crops on the off render, `fit-placement.py`, and
  `e14-render-glints.py` per arm.

The measure is the render's glint size (adaptive Gaussian-matched variance) over the single short
frame's at the glint's own focus. Medians are over the placed glints, with the 25th-75th
percentiles in brackets.

VERIFIED that the instrument is the night's:

- `s1-off` reads 1.921 overall and 2.118 in the 0-1 plane bin, the glints lane's base exactly.
- `s1-legacy` reads 1.043, gs3's default exactly.

Scarab S1, 1,469 glints with both frames (MEASURED):

| Arm | Placed | Render px^2 | Render over own-focus | 0-1 / 1-2 / 2-4 / over 4 planes | Isolated | Planted 1 px^2 blur reads |
| --- | --- | --- | --- | --- | --- | --- |
| Off (the election) | 1,342 | 10.01 | 1.921 (0.93-3.96) | 2.118 / 1.758 / 1.968 / 1.724 | 1.608 | +1.62 |
| Legacy (the first build) | 1,463 | 4.86 | 1.043 (0.94-1.20) | 1.043 / 1.033 / 1.043 / 1.053 | 1.070 | +1.87 |
| **Rework, defaults** | 1,428 | 6.41 | **1.230** (1.06-1.60) | 1.232 / 1.205 / 1.251 / 1.230 | 1.237 | +1.87 |
| Defaults, `WEIGHT=energy` | 1,428 | 6.41 | 1.230 | 1.232 / 1.206 / 1.251 / 1.230 | 1.237 | +1.87 |
| Defaults, `CORE_TEST=either CONSERVE=0` | 1,460 | 5.71 | 1.205 | 1.201 / 1.198 / 1.221 / 1.188 | 1.245 | +1.79 |
| Defaults, `RING=layer` | 1,428 | 6.60 | 1.254 | 1.251 / 1.245 / 1.306 / 1.243 | 1.274 | +1.91 |
| Defaults, **`RESTORE=off`** | 1,431 | 5.46 | **1.057** (0.94-1.37) | 1.055 / 1.041 / 1.073 / 1.072 | 1.075 | +1.91 |
| Defaults, `RESTORE=ring` (new arm: restored, cores carried as drawn) | 1,430 | 6.24 | 1.164 (1.02-1.53) | 1.159 / 1.148 / 1.229 / 1.149 | 1.184 | +1.92 |

What this shows:

- **The rework keeps about four-fifths of the compaction.** Over own focus goes 1.92 -> 1.23,
  where the first build reached 1.04.
- **The cause is the restoration of the layer**, not the weight, the core test, conservation or
  the ring. Every other switch moves the figure by 0.03 or less, while unrestored the rework
  reads 1.057.
- So the optical restoration's filters, applied to compact glints, widen them by about 16 %
  (DERIVED). The restoration's kernels and its glint carry (GR1) were measured and built for the
  election's picture, where the same places hold discs. That is the point where the gate on fine
  band (wants the layer restored) and the gate on glint size (wants it unrestored) pull apart.

I tried the obvious middle: `STREHL_GLINT_LAYER_RESTORE=ring` (built here; the default is
unchanged, VERIFIED: the wing's default master `1ec01d7f1217` is the same before and after). The
layer is restored, then its cores (the samples it draws whole) take back the values it drew.

- Glint size: 1.23 -> 1.164 (MEASURED above). It helps, but does not reach the unrestored 1.06.
  Part of each glint's flank lies in the ring, which is restored.
- It costs the core's fine band, display domain against off (MEASURED, `fine-display.py`, the
  off render's white). Core: wing 0.963 -> 0.904, scarab 1.089 -> 0.968. Ring: unchanged (0.984,
  0.966). Median block: 0.987 -> 0.964 and 1.000 -> 0.953.
- The butterfly S2 the same way: core 1.017 -> 0.966, ring 1.039 (unchanged). On S2 it buys
  little glint size: 1.129 -> 1.119 (below).

Each setting of the restoration moves one gate the wrong way:

| `RESTORE` | Glint size, S1 | Display fine band, wing (core / ring) |
| --- | --- | --- |
| `on` | 1.23 | 0.963 / 0.985 |
| `ring` | 1.16 | 0.904 / 0.984 |
| `off` | 1.06 | 0.913 / 0.933 |

On this evidence the two gates cannot both be met by blending choices alone. ARGUED: what would
meet them is a restoration that knows the layer's glints are already compact. For example, the
glint carry (GR1) splitting the layer at its own compact peaks rather than at 4x the body level,
so that the filter never sees them. That was not built.

Butterfly S2: the same instrument, run in this lane for the first time on this capture (no earlier
base exists to reproduce). 2,910 glints with both frames, own-focus median 9.9 px^2 (MEASURED):

| Arm | Placed | Render px^2 | Render over own-focus | 0-1 / 1-2 / 2-4 / over 4 planes | Isolated | Planted 1 px^2 blur reads |
| --- | --- | --- | --- | --- | --- | --- |
| Off | 2,838 | 12.61 | 1.231 (0.95-1.88) | 1.254 / 1.221 / 1.199 / 0.956 | 1.260 | +1.92 |
| **Rework, defaults** | 2,846 | 11.54 | **1.129** (0.98-1.53) | 1.135 / 1.116 / 1.148 / 1.038 | 1.163 | +1.70 |
| `RESTORE=ring` | 2,845 | 11.59 | 1.119 (0.97-1.52) | 1.128 / 1.103 / 1.140 / 1.023 | 1.150 | +1.75 |

- The butterfly's election inflates its glints far less than the scarab's (1.23 against 1.92):
  its scales are small, and their glints mostly sit in their own focus.
- The layer still brings the median down by 0.10 and the upper quartile from 1.88 to 1.53.
- Glints more than 4 planes from their own focus grow (0.96 -> 1.04). They are a few per cent of
  the placed ones. ARGUED: where the election had drawn a defocused glint smaller than the frame
  at its own focus, the layer draws it from the frames around that focus.
- The planted-blur control reads lower on the layer (1.70 against 1.92). The instrument stays
  sensitive, but the size of the effect here is the less certain of the two subjects.

On the butterfly the gate ("near 1") is closer to met than on the scarab: 1.13 against 1.23.


## 7. Negative channels

The review counted 256,601 samples on the scarab that have a negative channel with the layer
and none without it. That figure is reproduced here (legacy arm).

The other half of the count: the layer also clears negatives. MEASURED (`gs3b/negatives.py`):

| Capture | New | Cleared | Net | New inside 64 px blocks where off already has at least 10 % negatives | New below -10 % of the pixel's largest channel |
| --- | --- | --- | --- | --- | --- |
| S1 (legacy) | 256,601 | 468,937 | -212 k | 234,032 | 100,368 |
| S1 | 189,889 | 279,426 | -90 k | 173,797 | 96,138 |
| Wing | 8,379 | 7,832 | +0.5 k | 4,122 | 2,414 |
| S2 | 183,993 | 111,138 | +73 k | 89,359 | 38,691 |
| f/8 butterfly | 170,273 | 96,741 | +74 k | 88,182 | 28,712 |
| Weevil | 3,658 | 2,658 | +1 k | 2,362 | 254 |

- Off already has 7.47 M negative samples on the scarab and 1.87 M on S2.
- The butterflies' new negatives are saturated orange scales with blue just below zero, the
  gamut edge off already reaches beside them (`s2-neg-x4600-y900-200px-rgb.png`). The scales'
  highlights are sharper with the layer and their colour is unchanged.
- ARGUED: these are the matrix's gamut edge, which the layer moves in both directions. It is not
  a new artefact. The first build's uncorrected red and blue (review 1.4) are now restored and
  chroma-smoothed with the picture.

## 8. Native crops

In `C:\strehl-scratch\sw\shared\gs3b\`: unresampled 1:1, one display transform per image
(`review/crops.py`), panels off / legacy / new and the mask; the sRGB curve on linear values over
the stated white.

- `s1-pronotum-x7350-y3050-200px.png`: glints. New and legacy draw compact points where off draws
  rimmed discs. The extra panel is ring sigma 2, with dark rims.
- `s1-ground-x2660-y4340-260px-rgb-w1.2.png`: the review's ghost on the black ground. Legacy pastes
  a broad green cell-edged ghost of the leg; new equals off. The mask there is a few small
  glints.
- `s1-edge-x520-y2720-260px-rgb.png`: the silhouette. Legacy's blob is gone.
- `s26-wing-x5880-y2780-260px-rgb-w07.png`, `s26-wing-x7620-y920-260px-rgb-w07.png`: dark wing
  membrane at the tone white. Legacy's cyan bands are gone, and the membrane equals off.
- `s26-wing-edge-x9304-y2340-200px-rgb.png`: the review's worst block (legacy x78).
- `s26-glare-x5888-y2688-200px.png`: the glare that dominates the linear fine band, compacted.
- `s2-neg-x4600-y900-200px-rgb.png`: butterfly scales, colour.

- `s1-pronotum-restore-arms-x7400-y3100-160px-w1.3.png`: off, legacy, the defaults (`on`),
  `RESTORE=ring` and `RESTORE=off` on the same glints, and the mask. Off's rimmed discs are gone
  in all four layer arms. At 1:1 the differences between them are slight; the instrument, not
  the eye, separates 1.04-1.23.

## 9. Build and test checks

- `cargo test --release --locked -j 8 -p strehl-cli --lib glint_layer`: 11 passed ("Compiling
  strehl-cli" seen). The brightness test now asks for 0.8 of white explicitly, because the
  default is 0.
- `cargo clippy --locked -j 8 -p strehl-cli -p strehl-gpu --all-targets --no-deps -- -D
  warnings` (rerun on the final tree `1ff756911`): no finding in the changed code (`glint-layer.rs`, `optical-restore.rs`, my lines of
  `image_out.rs` and `merge_cmd.rs`, strehl-gpu). The command still exits 101 on findings
  elsewhere in strehl-cli that were there before this lane (`image_out.rs` 405/1450/1935,
  `merge_cmd.rs` 2363/3833/5134, `focus-step-cmd.rs`, `gatefloor.rs`, experiments sources).
- `rustfmt --edition 2024 --check` on `glint-layer.rs`: clean. `fmt-mine.py` reports 0 hunks of
  mine in `merge_cmd.rs`, `optical-restore.rs` and `image_out.rs`; strehl-gpu is clean.
- `python scripts/check-defaults.py`: the new switches are declared. Its exit status is 1 on
  this tree and on origin/main for rows outside this lane (the restoration and quality-switch
  gates it prints).
- Byte-freeze: `cargo test --release --locked -j 8 -p strehl-cli --test byte-freeze` on the
  rebased tree (`28449542d`), under `render.lock`: 5 passed, the render arm included (82 s, no
  skip). Nothing moved and nothing was re-baselined. The layer is off by default, and the rows
  are not four-shot.
- After the rebase on `db05683f2`, and again with the `RESTORE=ring` arm (`1ff756911`, rebased
  on a23's `208a17988`): the 11 glint_layer tests pass ("Compiling strehl-cli" seen), and the
  rebased release build compiles. The default master is unchanged by the arm (`s26-def5` =
  `s26-def2`, `1ec01d7f1217`).
- New builds and tests after 21:09 ran at BelowNormal priority with `-j 8` (the root's rule for
  the owner's game).

## 10. Rule 51 timings

MEASURED under this lane's host-quiet lock, 20:52:39-21:04:49, with harness
[gs3b/time-gs3b.py](gs3b/time-gs3b.py) (after gs3's `time-gs3.py`). Conditions:

- Build: release `28449542d73b` (the rebased lane commit), copied out as `strehl-gs3b4.exe`.
- Every `STREHL_*` cleared, then `STREHL_PIXEL_SHIFT=remosaic`, `STREHL_FOLD_TRACE=1` and 32
  workers. A private cache warmed by one untimed render, so these are later renders.
- Arms alternate off/on, then on/off.
- Before every run: no cargo, rustc, other strehl process, working python or Wow.exe. CPU load
  over the 3 s before each run was 0.3-1.2 %, with 51 GB free.
- The owner started playing at 21:09 (`owner-gaming.txt`), after this window closed.
- The butterfly was not timed. The owner's game held the host from 21:09, and the root ruled
  the timing not needed for a switch that stays off by default.

| Capture, fold | Off (s) | On (s) | Engine total, off -> on | Fold trace, off -> on | Cost |
| --- | --- | --- | --- | --- | --- |
| Scarab, GPU | 35.76, 37.20 | 38.97, 38.38 | 28.9 / 30.2 -> 31.8 / 31.2 s | 20.88 / 21.22 -> 20.75 / 21.08 s | **+6.0 %** |
| Scarab, CPU | 213.69 | 234.27 | 195.8 -> 216.7 s | 181.94 -> 200.17 s | **+9.6 %** (one rep each) |
| Butterfly, GPU | not run | | | | |
| Butterfly, CPU | not run | | | | |

Masters were hashed in the harness. On = `1f5b2aefab62`, the gate render `s1-def2`; off =
`f60451b2f063`, the review's off.

Where the time goes (scarab):

- **GPU fold.** The fold itself is unchanged: the trace is within run-to-run spread, as in gs3.
  The cost is after the fold, about 2 s:
  - the restoration of the layer's rows, 3 x 0.31 s. The rows window is the whole frame, because
    the scarab has glints from top to bottom.
  - the layer's mask and target (0.4 s), its chroma smoothing, the blend, and the development
    measured through `unlayered`.
- **CPU fold.** The per-frame accumulation now also sums the noise variance per cell. It costs
  about 100 ms a frame against gs3's 36 ms, on one rep each (ARGUED: part of it may be spread).
  The layer's restoration adds 3 x 0.6 s.
- **Off**, the layer costs nothing: one environment read, and the off masters equal the
  review's.

The first build cost +0.5 % GPU and +3.0 % CPU (gs3.md). **The rework is above the 5 % target**
and within the owner's 15 %. Restoring the layer is most of the GPU difference.

ARGUED cut: restore only the 64 px tiles the mask touches (plus the kernels' 32 px radius)
instead of the whole rows window. That is about 16-26 % of the frame on these subjects, so about
-0.8 s on the GPU fold. It was not built in this lane.


## 11. Recommendation

**Keep `STREHL_GLINT_LAYER` off by default** (`DEFAULT_ON = false` in every commit). The root
decides.

What the rework fixed:

- **Ghosts** (review 1.2): 0 blocks over 10x off on four subjects, where the first build had 229
  on the scarab and 156 on the wing. The crops show the ghosts gone.
- **The picture outside the mask**, linear and delivered: 0 samples differ, on every subject
  measured. This includes the tone white the first build moved.
- **CPU and GPU folds agree** bit for bit.
- **The non-specular weevil**: detail 0.997, display fine band 0.99-1.00.
- **The restoration** (review 1.3) is applied to the layer, measured: +5.5 % of the display fine
  band over the unrestored layer.
- **The ring no longer darkens.** Ring level, scarab: 1.04 (first build 0.92). The new negatives
  are the gamut edge, moved both ways.

What does not pass:

1. **Glint size is 1.23 times the own-focus frame on the scarab, not "near 1"** (off 1.92, the
   first build 1.04). The restoration of the layer is the cause. Unrestored it reads 1.06, but
   then the fine band drops; carrying the cores reads 1.16 and drops the core's fine band.
   *(The butterfly: 1.23 -> 1.13; there the election inflated its glints much less to begin with.)*
2. **The display fine band is 1.5-3 % below off in the rings** of the scarab (0.969) and the
   wing (0.985), and 3.7 % below in the wing's cores (0.963). The butterflies gain. The fine band
   can be fooled upward by rims (section 4), so part of this is the rims going. The gate as
   written still fails.
3. **Cost: +6.0 % on the GPU fold and +9.6 % on the CPU fold** on the scarab. That is above the
   5 % target and within the owner's 15 %. The butterfly was not timed: the owner's game held
   the host, and the root ruled it not needed while the switch stays off by default.

The way forward, ARGUED, not built:

- A restoration that leaves the layer's compacted glints unfiltered: GR1 splitting the layer at
  its own peaks. That would aim at both gates 1 and 2.
- Restoring only the masked tiles would cut most of the GPU cost.

Until then the layer is a working, gated, opt-in switch for glossy subjects
(`STREHL_GLINT_LAYER=depth`), and no longer the review's hazard.


## Commands

- `gs3b/render.py <tag> <capture> STREHL_...=... --keep --dump [--cli=...]`, through
  `gs3b/batch.sh <list>`.
- Gates:
  - `python review/pasted.py <off> <on> 10 0.02 3` (and 4x)
  - `python gs3b/identity.py <off> <on> <dump>`
  - `python gs3b/srgb-identity.py <off result> <on result> <dump>`
  - `python gs3b/fine-display.py <off> <on> <dump> <off log>` (the tone white read from that log)
  - `python review/region-stats.py <off> <on> <dump>`
  - `python gs3b/negatives.py <off> <on>`
  - `python gs3b/fine-blocks.py <off> <on> <dump>`
- Glint size: `gs3b/instrument.sh <experiments> S1|S2`, then `gs3b/measure.sh <experiments> S1|S2
  place|arm <tags>` (the glints lane's `witness.py`, `fit-placement.py`, `e14-render-glints.py`).
- Timings: `python gs3b/time-gs3b.py --cli=<exe> scarab=<S1> butterfly=<S2>`.
