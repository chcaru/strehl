# Green scarab: what is wrong with the render, measured (2026-12-04)

Record of the investigation behind
[the specular-subject quality plan](../../docs/proposals/2026-12-specular-subject-quality-plan.md).
Nothing in the product was changed, built or installed. Not independently reviewed: every
number is the author's, from the commands named here.

Labels: MEASURED (a number computed here, script named), VERIFIED (read in a log or checked
against an independent instrument), READ (read in the source by a reviewing agent, not run),
DERIVED, ARGUED, UNVERIFIED.

## Inputs and builds

| Thing | Identity |
| --- | --- |
| Capture (read-only) | `D:\StrehlCaptures\stack-1796268703331-23913`: 182 planes, focus 19475 to 20742 in steps of 7, four-shot, base 2.5 s and a 1/30 s group on every second plane, f/5.6, ISO 100, FE 100 mm macro with the 2x converter; 1124 archived frames; warp sidecar digest `20893c75b9900e72` |
| Owner's render (read-only) | `C:\Users\chris\Pictures\Strehl\strehl-1796271674418-97020-0` (`master.tiff`, `result.tiff`, `render.log`) |
| Engine | a copy of the installed CLI, `strehl 0.1.0-alpha.6 (desktop-12d12ac35e727f88)`, sha256 `d3034808770d5a04317b611c9a90d80f33177210868803fdd8a767cfc601c969` |
| Engine environment | every `STREHL_*` variable removed, then `STREHL_PIXEL_SHIFT=remosaic`, a private `STREHL_CACHE_DIR` (a copy of the owner's cache entries for this stack), `RAYON_NUM_THREADS=32`, `STREHL_PYRAMID_WORKERS=32`; command `strehl-cli stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff` (`analysis/bench.py`) |
| Baseline check | the `base` arm's master equals the owner's master in the compared crop (rms difference 0); the capture folder was never written |
| Analysis | Python 3.12, numpy 2.4.4, scipy 1.17.1, OpenCV 4.13.0, rawpy 0.27.0, torch 2.11.0 on an RTX 5090; RAW frames restored with the receiver's `strehl-raw-archive.exe restore` and read with `raw_image_visible` copied inside the context |
| Host load | not controlled; no timing below is a performance claim |

Coordinates: rawpy visible frame 9564 x 6376 (RGGB, black 512); engine plane px = (visible
px - (30, 20)) / 2 on a 4752 x 3168 plane; master px = ((plane - centre) / coverage +
centre) x 2 with centre (2376, 1584). Coverage is 0.9815 for the engine's map and 0.9918 for
the corrected one, so crops are compared on a common plane grid (`analysis/cmp_plane.py`).

## Engine arms

Each arm is one switch against the baseline. Fixed 900 x 600 master crops are kept per arm
(`bench.py`: elytra 4600,2700; margin 6400,2400; tarsus 8000,1700; hindleg 1700,4700;
pronotum 7300,2900; tibia 2400,4500; midleg 5600,600; apex 2700,2900).

| Arm | Switch | What it showed |
| --- | --- | --- |
| `base` | none | reproduces the owner's render |
| `norestore` | `STREHL_OPTICAL_RESTORE=off` | the dark rings around glints go; mesh, fringes and specks stay |
| `nocarry` | `STREHL_CARRY_RGB=off`, restoration off | mesh and fringes stay; more red specks |
| `craw` | `STREHL_CARRY_RGB=raw` | negative master values stay (they are colour, see below) |
| `hfoff` | `STREHL_HIGHLIGHT_FUSION=off` | the white blob with a red rim on the tarsus is unchanged (that glint was never fused); the row-stripe mesh stays |
| `hull` | `STREHL_HULL=unclamped` | dark, red and blue blotches tens of pixels wide appear around glints: the pyramid collapse overshoots there and the clamp hides it |
| `m1` | `STREHL_PIXEL_SHIFT=member1` | the row-stripe mesh on bright defocused glare becomes a checker; it does not go |
| `fdepth`, `fdepth3` | `STREHL_FUSION=depth`, and with `STREHL_FUSION_WIDTH=0.3` | glints on the wing cases become chains of beads; dark legs beside glare turn hazy; CPU fold only (270 s against 34 s) |
| `fcal` | `STREHL_FUSION=calibrated` | beads, red rings, and the body between glints driven to or below zero (elytra crop green p5 -0.008, p25 -0.001) |
| `fixz` | `STREHL_WARPMAP=results/corrected.warpmap.txt` | legs sharp, ghost outlines gone; coverage 0.9918 |
| `pcbase`, `pcfix` | `STREHL_PLACEMENT_CHECK=on`, engine map and corrected map | the engine's own placement instrument, below |

## Findings

### 1. The alignment of planes 0 to 90 is wrong (legs, claws, underside)

- VERIFIED (owner's `render.log`): held-out error 5.249 px, coverage 0.9815.
- MEASURED (`analysis/align_measure.py`, then `align_solve2.py`; `results/alignment-solve-rot-zero.txt`):
  half-resolution green of member 1, square-root domain, glints capped at a quarter of the
  pin; Lucas-Kanade per 192 px tile for spans 1, 2, 4 and 8, weighted by the fine-band
  energy common to both planes and masked to places within 0.3 of their own through-focus
  maximum. 230,067 tile measurements, 34,411 kept. Residual of those in-focus tile shifts
  against a map, along each tile's best-measured direction, plane px, median:

  | Span | Engine map, planes 0-90 | Engine map, planes 91-181 | Corrected map, 0-90 | Corrected map, 91-181 |
  | --- | --- | --- | --- | --- |
  | 1 | 0.164 | 0.097 | 0.097 | 0.066 |
  | 2 | 0.336 | 0.207 | 0.212 | 0.148 |
  | 4 | 0.667 | 0.426 | 0.420 | 0.327 |
  | 8 | 1.345 | 0.934 | 0.725 | 0.731 |

  The corrected map's own columns are in-sample (the map was fitted to these
  measurements); the engine's columns are a fair test of the engine's map.
- MEASURED (same file): the engine's scale changes by -31, -56, +2, -5, +1, +36 ppm per
  plane over successive 15-plane ranges of the first half and +64 to +135 in the second;
  its vertical translation reaches -23.3 plane px at plane 0. The corrected solve
  (rotation held at zero) gives +27, +35, +47, +61, +68, +77 then +89, +91, +84, +64, +42,
  +43 ppm per plane and -3.2 px at plane 0.
- VERIFIED by an independent instrument (`results/engine-log-pcbase.txt`, `engine-log-pcfix.txt`):
  `STREHL_PLACEMENT_CHECK=on` scores each frame's in-focus tiles against the merged result.
  Engine map: rms 0.521 plane px, median 0.188, p95 0.876, median frame rms 0.282 (1406
  tiles). Corrected map: rms 0.396, median 0.120, p95 0.640, median frame rms 0.127 (1376
  tiles). The instrument reads short by construction (its own note).
- VERIFIED (same logs): with the corrected map the restoration's own measurement of the
  merged result improves: system response at 0.2 / 0.3 / 0.4 cycles/px, green, 0.23 / 0.16 /
  0.10 becomes 0.25 / 0.18 / 0.12, and the diffraction cutoff becomes measurable on this
  stack (the baseline had to use a stored fit from another stack).
- MEASURED by eye, same display transform (`outputs/cmp-claw-*.png`, `cmp-tarsus-*.png`):
  the tarsus and tibia show doubled outlines and smeared spines under the engine's map and
  single, crisp ones under the corrected map. One region family; the placement numbers above
  are the evidence, the pictures are the illustration.
- MEASURED (`analysis/align_pairfit.py`, `results/alignment-pairfit-unweighted.txt`): a fit
  that counts both shift components of every tile equally reads the scale rate of planes
  0-15 as +7 +- 7 ppm per plane; the direction-aware solve reads +27. Legs are long thin
  features that radiate from the body, so a tile on a leg measures the shift across the leg
  and not along it, and the along-leg (radial) component is what carries scale.
- READ (reviewing agent, `strehl-core/src/align.rs`, `strehl-cli/src/align_cmd.rs`): tiles
  are matched on linear data with no brightness cap; every accepted tile and every edge
  counts equally; the solve's prior accepts a flat scale track; `solve_poly` and the
  commanded focus positions are unused on the default path. These are the survey's Q7 to
  Q10.
- Not established: the true scale rate of the first planes. The corrected solve's rate rises
  from 27 to 91 ppm per plane and falls again; a lens's breathing over 2 % of its travel
  should be smoother. `rig/breathing-sweep.py` measures it directly (a stopped-down sweep);
  it was written and not run, because the capture controller stopped answering on the
  network at 02:30 on 2026-12-04 (the two power plugs still answered).

### 2. Glints outlast the surface's focus and move sideways through it

- MEASURED (`analysis/glint_tracks.py elytra 110 181`, `results/glint-tracks-elytra.txt`):
  1010 glints found in the short exposures of one wing-case tile, 758 with a fitted track.
  A glint stays compact for a median of 14 planes (quartiles 10 to 24) and above half its
  peak brightness for 10 (8 to 12); the engine's own measured through-focus widths of
  surface texture on this stack are 3.5, 5.7 and 9.0 frames for its three finest bands.
  Against the surface texture of the same tile a glint moves 0.094 half-resolution px per
  plane (median; quartiles 0.060 to 0.142, 90th percentile 0.229), in every direction (mean
  velocity 0.010, 0.011; scatter 0.11 per axis). Sideways travel while compact: median 2.8
  output px, quartiles 1.5 to 5.7, 90th percentile 13.6.
- Limits: one tile, one centroid tracker (track straightness 0.21 px rms), no synthetic
  control. The half-brightness figure agrees with the survey's weevil measurement (0.45 of
  peak at 5 planes).
- ARGUED: a glint is the lamp's image in a small curved mirror. That image lies in front of
  or behind the surface, and its light fills only part of the lens's pupil, so through
  focus it shifts instead of blurring symmetrically. Any rule that takes the sharpest plane
  per pixel then draws one glint many times along its path.

### 3. The election puts glints at the wrong depth

- MEASURED (`analysis/surface_proto.py elytra 110 181 elytra`): on the wing-case tile the
  sharpest plane per pixel lies more than 7 planes from a smooth surface through the
  texture's depth at 21.3 % of pixels (rms 8.3 planes). A composite held to the surface
  draws the glare as separate shaded beads; the engine's merge draws fat flat bands
  (`outputs/proto-elytra-*.png`: one frame, free selection, surface-held, engine).
- MEASURED (`analysis/haze_stats.py`, `results/glint-concentration.txt`): in the elytra
  crop the baseline's green reaches 2.18 at its 99th percentile and exceeds 1.0 (base full
  scale) on 3.0 % of the area; depth-guided fusion reaches 4.5 and 8.8 %. The election
  halves the peaks and spreads them.
- MEASURED by eye (`outputs/arms-tarsus-*-base_hfoff_hull_norestore.png`): with the hull
  clamp off, blotches of about the body's own level surround glints.

### 4. Highlights: half the stack was never fused

- VERIFIED (`render.log`): 94 planes fused, 88 "the base exposure alone" (planes 1 to 86,
  181, 182: "shift unmeasurable"); 117,400,733 sites replaced or blended, 43,679,108 of
  them with a pinned sample in their footprint.
- MEASURED by eye: the leg glints, in focus in those planes, are white with coloured rims,
  and identical with fusion off.
- READ (`strehl-cli/src/highlight-fusion.rs`, `strehl-core/src/pixel-shift.rs`): the pair
  registration is refused when `structure` is not above 0.8, a per-position signal-to-noise
  test written for equal exposures; there is no fallback and the refusal is shared with the
  borrowing plane. Replacement covers an 8 x 8 photosite window around any bright sample.
- DERIVED (from the model in `profile.rs`, not measured on output): on a body at 160 DN a
  base sample carries about 8 DN of noise and a replaced one about 130 DN.
- MEASURED (`analysis/cubes.py`, `master_stats.py`): base frames pin on 0.0002 to 0.24 % of
  green sites per plane; the short frame peaks at 0.32 of full scale; the exposure ratio is
  78.6 to 82.4.

### 5. Colour and tone

- MEASURED (`README` commands under "Negative values"): 28.2 % of samples in the elytra crop
  have blue below -0.01 and none have green below it; pixels with a negative channel have
  median luminance 0.228 against 0.063 for the crop; luminance is negative on 0.03 %. On
  the legs it is red that goes negative. The share barely moves with restoration, colour
  carry or highlight fusion off. The negative values are the glints' colours lying outside
  BT.709, not arithmetic damage. The most negative channel is 22 % of luminance at the
  median and 69 % at the 10th percentile.
- VERIFIED (`render.log`): tone white 1.20116, subject median luminance 0.01082: the body
  sits 6.8 stops under white.
- MEASURED by eye (`analysis/tone_proto.py fixz`, `outputs/tone-proto-fixz.jpg`): the same
  master with the body placed at 0.12, a logarithmic shoulder above 0.30 and the ground
  matted to black with the capture's own subject outline shows the legs, the margins and
  the pronotum, which the default tone leaves black. Ground pedestal just outside the
  outline: 0.00008, 0.00054, 0.00097 (red, green, blue).

### 6. Hypotheses tested and rejected

| Hypothesis | Test | Result |
| --- | --- | --- |
| The mesh comes from highlight fusion | `hfoff` | present without it |
| ... from the hull clamp | `hull` | present without it |
| ... from restoration or colour carry | `norestore`, `nocarry` | present without them |
| ... from members that disagree | `m1` | becomes a checker, stays |
| The lamp warms during a group | `analysis/member_flux.py` (`results/member-flux.txt`) | members' flux medians 0.9915 to 1.0065 of member 1 |
| The two green photosite types disagree on directional light | `analysis/green_split.py` (`results/green-split.txt`) | block imbalance within +-0.9 % on smooth areas |
| The existing depth fusion is already the remedy | `fdepth`, `fdepth3`, `fcal` | right on the glint field, wrong on dark legs beside glare, and CPU only |

The two-pixel mesh on bright defocused glare is still unattributed.

## Controls that were not run

No synthetic plant, no flat-ROI control and no second subject. The alignment census has no
held-out split. The glint tracker has no null. The pictures compare one region each. The
plan lists each of these as a gate for the implementation.

## Files

- `analysis/`: scripts as run, with the scratch paths they used (`C:/strehl-scratch/gs-quality`).
  `bench.py`, `arms.py`, `cmp_plane.py` (engine arms and crops); `index_run.py`,
  `restore.py`, `gsraw.py`, `cubes.py`, `tilelib.py` (frame index, RAW restore, tile
  cubes); `align_measure.py`, `align_solve2.py`, `align_pairfit.py`, `align_solve.py`
  (superseded first solve), `tile_shift.py`, `centroid_drift.py` (alignment);
  `glint_tracks.py`, `surface_proto.py`, `proto_view.py`, `haze_stats.py` (glints and the
  surface prototype); `member_flux.py`, `green_split.py`, `green_split2.py` (rejected
  hypotheses); `tone_proto.py`; the rest are viewers.
- `results/`: text outputs named above, the corrected sidecar as rendered
  (`corrected.warpmap.txt`, reproduced byte for byte by a second run of the solve), the
  frame index, and four engine logs.
- `rig/breathing-sweep.py`: the stopped-down sweep, not run.
- `outputs/` (not in Git): the pictures named above.

### Negative values

```text
python - <<'EOF'   # per crop of bench/out/base/crops.npz
neg = crop < -0.01; share per channel, luminance of pixels with a negative channel
EOF
elytra   R 2.21 %  G 0.00 %  B 28.22 %   median luminance 0.228 (all pixels 0.0634)
margin   R 1.35 %  G 0.00 %  B 13.62 %   0.156 (0.0214)
pronotum R 0.09 %  G 0.00 %  B  7.12 %   0.077 (0.0048)
tibia    R 3.06 %  G 0.01 %  B  0.68 %   0.183 (0.0016)
```
