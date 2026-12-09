# Audit 2026-12-08, merge lane: the loss budget from aligned frames to the linear master

Ledger row `audit-merge-2026-12-08`. Owned paths: this file and [merge/](merge/). Status:
**complete for this round** (author-run; not independently reviewed).

## Summary (ranked)

Units: the capture lane's (B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cycles per photosite,
contrast power, 256 px grid tiles; [capture.md](capture.md)). **Detail transfer T** is the
master's in-focus detail against the detail the two focal planes bracketing the tile's focus
hold in common, as amplitude (1 = the frames' contrast kept; T^2 is the power ratio).

Ranked by size of the loss in the linear master. Pixel-shift assembly, the largest *gain*
the merge takes, is listed last for scale.

1. **The fold loses 4-7 % (butterfly) to 10-23 % (green scarab) of the frames' common detail
   amplitude before restoration.** Fold only (`STREHL_OPTICAL_RESTORE=off`, which also drops
   the glint layer): butterfly B1/B2/B3 0.952 / 0.934 / 0.961 (81 tiles); scarab 0.771 / 0.832
   / 0.903 (20 tiles); close weevil 0.977 / 0.973 / 0.820 (21 tiles of 128 px). On butterfly
   tiles whose depth stays inside the bracketing pair, B3 is 1.005 and B1/B2 keep a 4-5 % loss.
   The selection exponent does not move it (16: identical to 3 decimals); a noise gate of 0.5
   instead of 2.0 recovers 0.03-0.04 on the scarab and nothing on the butterfly, for 13-40 %
   more ground noise power. On the scarab the fold also holds the brightest content at under
   half the default's level (G 99.9th percentile 1.52 against 3.51). MEASURED.
2. **Gather kernel (Catmull-Rom), invisible to the fold comparison because frames and master
   share it**: DERIVED band means 0.997 / 0.952 / 0.746 for random sub-pixel positions, so about
   a quarter of B3 amplitude. Lanczos-3 would keep about 10 % more of B3 (DERIVED: 0.780 against
   0.858 over 0.25-0.5 cy/px) but cannot be tried on four-shot stacks: MEASURED, `--resampler
   lanczos3` exits 1 with "pixel-shift assembly is implemented on the default banded
   Catmull-Rom gather only".
3. **Placement residuals between frames**, small on the butterfly and three to four times larger
   on the scarab and the close weevil. Adjacent planes, each placed by the stack's map, disagree
   per tile by 0.11 / 0.42 / 0.21 master px rms (butterfly / scarab / weevil); the placement
   check reads in-focus robust rms 0.027 / 0.036, 0.064 / 0.145 and 0.078 / 0.161 plane px
   (across / down), vertical about twice horizontal everywhere. DERIVED cost where the fold
   blends adjacent planes equally: under 1 % (butterfly), up to 14 % of B3 (scarab).
   MEASURED residuals; cost DERIVED.
4. **Fold seams on smooth curved surfaces**: thin contour-like arcs across the close weevil's
   bead faces in the default and fold-only masters, absent from the single planes (6x native
   view). The fold alone adds B3 power beyond the frames' noise, U 1.69 (weevil), 1.53 (scarab),
   0.41 (butterfly), in the order of the pair misregistration; restoration amplifies it (U 2.47
   / 4.49 / 0.61). MEASURED; cause (selection boundaries across residual misregistration)
   ARGUED.
5. **Restoration subtracts at depth edges on the close weevil**: the default's pooled B3 (0.764,
   interval 0.69-1.02) is not above fold only (0.820); on tiles that straddle depth (bead rims)
   restoration and the glint layer lower it (pair 83: 0.70 against 0.82), on depth-pure tiles
   the default holds 1.46. Elsewhere the default more than recovers the fold's loss (butterfly
   1.08 / 1.16 / 1.22; scarab 1.37 / 1.74 / 1.63, at 2.5-3x the fold's ground noise power).
   MEASURED.
6. **Highlight companions every second plane** (butterfly, scarab): half the planes borrow the
   neighbouring plane's companion, taking highlights from one focal step away. A planted odd
   plane renders as the base exposure alone (0 planes fused), flat wherever the base clips.
   The cost in the full master is ARGUED small (planes two apart agree at 0.96-0.98 in the fine
   band on unclipped tiles).
7. **Noise**: on flat ground the default master holds 0.16-0.21 (butterfly), 0.26-0.79 (scarab)
   and 0.15-0.19 (weevil) of one plane's noise power; restoration raises it 1.3-1.5x, 1.5-3.1x and
   1.4-1.9x over fold only. Site lift lowers B3 subject excess (butterfly 0.84 -> 0.61); the
   ensemble gate lowers B1 ground noise (0.28 -> 0.18 butterfly, 0.81 -> 0.63 scarab). MEASURED.
8. **Halos**: none added by the default. Butterfly ground beside in-focus silhouettes is 1.0-1.3 %
   of the edge contrast *darker* than the in-focus plane (6 tiles); scarab default within the
   instrument's spread (9 tiles), fold only about +2 % within 6 px. MEASURED.
9. **Finish-lane suspects**: none is a merge-made defect. Hair speckle is scene colour in every
   frame, amplified 1.22x by restoration; the wing-tear "ghost" is in every single plane; the
   weevil's glint rims have no common colour offset and sit on defocused glints at the start of
   the stack; the 2-px pattern is gradient leakage in the statistic. MEASURED / VERIFIED as
   labelled in the table below.
10. **For scale, pixel-shift assembly**: folding member 1 alone (`STREHL_PIXEL_SHIFT=member1`)
   keeps B3 0.683 / 0.639 / 0.622 (butterfly / scarab / weevil) against fold only's 0.961 /
   0.903 / 0.820, with 5-13x fold only's ground noise power. 30 of 99 butterfly groups are refused by the
   gate and rebuilt from measured positions (red/blue variance 0.76-0.99 of a sample). Demosaic
   is not on the four-shot path (colour carry; `STREHL_DEMOSAIC=directional` is refused on it).
   MEASURED.

## Identities

- Build: `strehl 0.1.0-alpha.6 (50abbdbb91ff)`, origin/main at the start of the lane,
  `bin/strehl-audit-merge.exe` sha256 `3a3119e9...`. Planted single planes:
  `bin/strehl-audit-merge-cov.exe` sha256 `37259365...`, branch `audit/merge` (c7de294ab,
  pushed, not for main), which adds one default-off diagnostic, `STREHL_AUDIT_COVER_MAP`
  (coverage scale taken from a named full map; `crates/strehl-cli/src/align_cmd.rs` on the branch).
  VERIFIED non-perturbing: unset, that binary renders the butterfly default master
  bit-identical (`1ec38ca1bbcb...`, tag bfly-defcov).
- Settings: the desktop's render environment (`merge/render.py`, from the profiler's env_for):
  `STREHL_GPU_FOLD=auto`, `STREHL_TEMPORAL_ENERGY=off`, `STREHL_DEPTH_MAP=on`,
  `STREHL_ALIGN_TILES=infocus`, `STREHL_HIGHLIGHT_SHIFT=fallback`, `STREHL_TONE_GROUND=key`,
  `STREHL_PIXEL_SHIFT=remosaic`, `STREHL_PIXEL_SHIFT_ASSEMBLY=refused`,
  `STREHL_RESTORE_GLINTS=carry`, everything else default (glint layer on, restoration on,
  site lift and green-pair lift on), uncompressed float linear master
  (`--linear-master`), private `STREHL_CACHE_DIR` per capture under scratch.
- Subjects (read-only corpus `D:\StrehlCaptures`), default master sha256:
  butterfly f/8 `stack-1796648455445-2293` `1ec38ca1bbcb` (99 four-shot planes; equals the
  rims lane's split4 master); green scarab `stack-1796268703331-23913` `350c6dd9c412` (182
  planes; equals glint-ship split4); weevil close tile 2.83x `stack-1795476520452-8651`
  `1e6868780aaf` (153 planes); weevil life size `stack-1795460665629-8651` `3558eff305e1`
  (199 planes; log figures only).
- Host: renders at BelowNormal while the owner played; no timings are reported. Every render
  took `render.lock`; all outputs under `C:\strehl-scratch\sw\audit-merge`.

## Method

### The instrument (`merge/bt.py`)

Per subject tile and band, with `a = floor(focus)` from the default render's depth map and
planes `a`, `a+1` rendered **singly through the stack's own warp map** (`merge/mkmap.py`: every
other plane `refused`; `STREHL_AUDIT_COVER_MAP` = the full map so coverage scale is the
master's 0.9932; `STREHL_REUSE_CA_FROM` = the default render's log so the lateral-CA
refinement is the master's; restoration and glint layer off). A planted plane therefore goes
through the same decode, pixel-shift assembly, gather and lattice as the master and differs
only by the fold.

- `S = Re <F_a, F_b>`: the two planes' common detail (independent noise, so no noise bias).
- `T = Re <M, (F_a + F_b)/2> / S`: the master's detail coherent with the planes. A selector
  that copies plane a reads `1 + (P_a - S)/(2S)`; T below 1 needs blur, misplacement or
  content from planes further from focus. Bias bound `N/(2S)` printed beside T.
- `U = (P_M - T^2 S) / N`, `N = (P_a + P_b)/2 - S`: the master's power that is not the planes'
  detail, in one-plane noise units. Meaningful in B3 only (B1/B2 `N` is mostly focus
  difference, N/S 0.004-0.02).
- Pooled over tiles energy-weighted (sum C / sum S), 90 % bootstrap intervals over tiles.
- Each plane and arm is registered to the default master per tile (phase correlation 1/50 px,
  Fourier shift). Planes against the master: rms 0.075 (a) and 0.132 (b) master px, a-b
  0.113 px (butterfly), so the planes land on the master's lattice.
- **Base-only planes** (`merge/extras.py families`: on tiles with clipped highlights, planes
  20 and 22 agree at 0.95-0.97 in the fine band while either against plane 21 reads 0.50-0.55,
  and the master without highlight fusion against the default 0.33). These stacks carry a highlight companion every second plane; the other
  half borrow the nearest plane's, which a planted map leaves unplaced. Such a plane renders
  as the base exposure alone (`highlights : 0 planes fused ... 1 the base exposure alone`,
  bt.py detects it from the log; butterfly odd planes 15...35). Where a pair includes one, the
  region where any channel exceeds 0.7 of that plane's ceiling, grown 6 px, is windowed out of
  every arm and plane alike (one shared window). One butterfly tile fell under the 0.4
  window floor and was skipped.

Tiles (`merge/tiles.py`) are on the capture lane's 256 px grid: subject tiles where at least
80 % of depth cells hold a peak, focus IQR at most 1.5 planes and the level above 5 % of the
90th percentile of tile means; ground tiles below 0.5 % of it. Deviations, stated: scarab IQR
3 planes (few flat-depth tiles); close weevil 128 px tiles, IQR 2, peak share 0.6.

### Controls (each exercised; butterfly, 81 tiles)

| Control | Expected | Read | Verdict |
| --- | --- | --- | --- |
| planted Gaussian sigma 0.4 px (sampled kernel) on the default master | T ratio about 0.99 / 0.95 / 0.87 | 0.986 / 0.941 / 0.860 | passes |
| planted blend of +-0.25 px shifts (x) | J0(pi f/2): 0.99 / 0.97 / 0.90 | 0.994 / 0.975 / 0.927 | passes |
| planted white noise of one plane's B3 noise | U(B3) +1.00 | +1.00 (0.61 -> 1.61) | passes (after fixing the mean the plant used under the clip window) |
| plane a against itself (selector placebo) | 1 + bias, U about 0 | 1.013 / 1.040 / 1.120, U -0.07..-0.21 | passes |
| registration: plane b moved by (0.2, -0.3) read back | (0.2, -0.3) | within 0.02 px per tile | passes |
| flat ground: S / N | about 0 | 0.09 / 0.05 / 0.005 | B1 reads veil, as the capture lane found |
| halo: arm plus 0.02 x Gaussian(8) of the silhouette | positive in inner rings | +0.0034 / +0.0020 / +0.0001 | weak but right sign |
| planted map on a lattice | same lattice as the master | shift 0.00-0.06 px over 10 tiles, NCC 0.975-0.994 | passes |

**How the instrument can be fooled.** T is contrast (each tile's mean divided out): a master
3.5 % darker than plane a (median, butterfly noR) reads 3.5 % *higher*. T below 1 on tiles whose
depth leaves the bracketing pair partly reflects the reference, not the merge (table below). T
is blind to anything frames and master share: decode, assembly, gather kernel, CA correction.
Highlights in base-only planes are windowed out, so T says nothing about clipped regions.

### Scripts and crops

Run from `C:\strehl-scratch\sw\audit-merge` (renders under `out/<subject>-<arm>/`):
`merge/render.py` and `merge/batch.sh` (renders, lock-taking), `merge/tiles.py`, `merge/mkmap.py`,
`merge/mkcfg.py`, `merge/bt.py`, `merge/summarize.py`, `merge/halo.py`, `merge/placement.py`
(placement-check reports), `merge/suspects.py` (chroma, parity, channel registration),
`merge/glintsplit.py` and `merge/glints-frame.py` (per-glint colour offsets), `merge/extras.py`
(parity control, near-focus offset, depth purity, tile means, hair, tear, plane families),
`merge/derived.py` and `merge/kernel-mtf.py` (DERIVED transfers), `merge/crops.py`.
Saved outputs in [merge/results/](merge/results/): band-transfer summaries by pair, tiles, placement and near-focus summaries per subject, and every render's master sha256 and exit code.

Crops in `C:\strehl-scratch\sw\shared\audit-merge` (native px, linear master / the default's
tone white, sRGB curve, no other processing, identical per strip; strips left to right as
named): `bfly-fold-x1792-y1536-strip.png` (default, fold only, glint layer off, plane 22,
member 1; 256 px); `bfly-hair-x1024-y4352-strip.png` (default, fold only, planes 29, 30);
`bfly-tear-x1536-y3072-strip.png` and `bfly-tear-def-p20-p22-x1536-y3072-x2view.png` (2x
nearest); `scarab-fold-x4608-y2560-strip.png`; `wclose-b3drop-x5376-y2304-strip.png` (128 px;
default, glint layer off, fold only, plane 83) and its 3x view; `wclose-bead-x5390-y2310-x6view.png`
(72 px at 6x nearest: default, fold only, planes 83, 84).

## Results by subject

### Butterfly f/8 (81 subject tiles, 50 ground tiles)

`python merge/bt.py bfly-cfg.json bfly-bt.json; python merge/summarize.py bfly-bt.json`

| Arm (switch) | B1 T | B2 T | B3 T | B3 U | ground P_M/N B1/B2/B3 |
| --- | --- | --- | --- | --- | --- |
| default | 1.082 [1.071,1.092] | 1.157 [1.137,1.175] | 1.219 [1.189,1.254] | 0.61 | 0.18 / 0.21 / 0.16 |
| fold only (`STREHL_OPTICAL_RESTORE=off`, also no glint layer) | 0.952 [0.942,0.960] | 0.934 [0.916,0.951] | 0.961 [0.938,0.985] | 0.41 | 0.14 / 0.14 / 0.10 |
| fold only, `--pyramid-exponent=16` | 0.952 | 0.934 | 0.961 | 0.41 | 0.14 / 0.14 / 0.10 |
| fold only, `--pyramid-gate=0.5` | 0.954 | 0.935 | 0.961 | 0.41 | 0.18 / 0.19 / 0.14 |
| glint layer off | 1.079 | 1.148 | 1.204 | 0.70 | 0.18 / 0.21 / 0.16 |
| site lift off | 1.085 | 1.162 | 1.224 | 0.84 | 0.16 / 0.18 / 0.18 |
| ensemble gate off | 1.082 | 1.157 | 1.219 | 0.61 | 0.28 / 0.21 / 0.20 |
| member 1 only (`STREHL_PIXEL_SHIFT=member1`) | 0.964 | 0.996 | 0.683 | 5.49 | 1.25 / 1.20 / 0.56 |
| highlight fusion off | 1.046 | 1.129 | 1.168 | 0.39 | 0.19 / 0.21 / 0.17 |
| Detail = crisp | 1.106 | 1.255 | 1.500 | 1.27 | 0.19 / 0.25 / 0.30 |

Fold-only loss against how well the tile's depth sits inside the bracketing pair (share of
depth cells focused in [a-0.5, a+1.5]):

| share | tiles | B1 | B2 | B3 |
| --- | --- | --- | --- | --- |
| 0.50-0.75 | 23 | 0.943 | 0.918 | 0.922 |
| 0.75-0.90 | 36 | 0.958 | 0.932 | 0.965 |
| 0.90-1.00 | 22 | 0.955 | 0.957 | 1.005 |

By pair, fold only, B3: 0.893 (a=14), 0.844 (18), 1.006 (22), 0.901 (26), 0.947 (30), 1.065 (34).

Engine figures from the default log (MEASURED, same render): in-focus census span 1 median
0.027-0.037 plane px; 30 of 99 groups refused by the pixel-shift gate (26 by witness p99
0.52-1.06 px, 4 whole-photosite slips) and rebuilt from measured positions; ensemble averaged
9.4 / 7.4 / 2.6 / 0.0 % of coefficients in bands 0-3; restoration ran on 53 of 200 tiles (147
near clipping), G blend transfer 0.97 / 0.96 / 0.96, G noise x1.54 in 0.3-0.5; glint layer
blends 25.7 % of the picture; 13 planes fused highlights.

Placement where the merge consumes it (`STREHL_PLACEMENT_CHECK=on`, planted 0.30 / -0.20 on
frame 50; `merge/placement.py`; master bit-identical to default): in focus 3247 tiles over 92
frames, |d| median 0.040, p90 0.111, robust rms 0.027 / 0.036 plane px; near focus 70932
tiles, |d| median 0.170, p90 0.666, robust rms 0.090 / 0.193. Plant read back in focus
(+0.314, -0.196). Self-inclusion makes in-focus residuals read short (Q6); near-focus
residuals are frames against content they did not supply, and carry defocus asymmetry.

Lateral colour in the master (`merge/suspects.py chanreg`, R and B against G per subject tile,
phase correlation; planted R shift (0.5, -0.3) read back (0.48, -0.30)): R-G median 0.02 / 0.00
px, fold only and default alike. B-G spreads with the glint layer: radial median -0.164 px
(10-90 % -0.76..+0.14) default against -0.056 (-0.29..+0.06) with the layer off. MEASURED; the
blue shift sits where the layer paints glints from their own focus (25.7 % of this picture).

Halo (`merge/halo.py`, 6 edge tiles): master minus in-focus plane, rings 2-6 / 6-12 / 12-24 /
24-48 px: -0.013 / -0.010 / -0.013 / -0.010 of the edge contrast (default); fold only -0.008
/ -0.008 / -0.012 / -0.010; the two planes of the edge agree within 0.003 (control).

### Green scarab

`python merge/bt.py scarab-cfg.json scarab-bt.json` (20 subject tiles over pairs 112-146,
60 ground tiles; tiles at IQR <= 3 planes; the shared clip window keeps a median 0.70 of each
tile, minimum 0.49, because odd planes 113-147 are base-only). B3 carries a large bias bound
(0.31): read B1/B2 first.

| Arm (switch) | B1 T | B2 T | B3 T | ground P_M/N B1/B2/B3 |
| --- | --- | --- | --- | --- |
| default | 1.368 [1.313,1.423] | 1.737 [1.638,1.842] | 1.631 [1.484,1.816] | 0.63 / 0.79 / 0.26 |
| fold only (restoration and glint layer off) | 0.771 [0.717,0.821] | 0.832 [0.755,0.907] | 0.903 [0.822,0.986] | 0.25 / 0.26 / 0.18 |
| fold only, `--pyramid-exponent=16` | 0.771 | 0.831 | 0.902 | 0.24 / 0.25 / 0.18 |
| fold only, `--pyramid-gate=0.5` | 0.801 | 0.864 | 0.944 | 0.28 / 0.32 / 0.22 |
| glint layer off | 1.280 | 1.612 | 1.478 | 0.63 / 0.79 / 0.26 |
| site lift off | 1.354 | 1.725 | 1.593 | 0.53 / 0.64 / 0.28 |
| ensemble gate off | 1.368 | 1.737 | 1.631 | 0.81 / 0.83 / 0.30 |
| member 1 only | 0.803 | 0.860 | 0.639 | 2.19 / 1.92 / 0.96 |
| highlight fusion off | 0.862 | 1.067 | 1.346 | 0.28 / 0.36 / 0.30 |
| Detail = crisp | 1.394 | 1.841 | 1.876 | 0.65 / 0.92 / 0.40 |
| plant: Gaussian 0.4 / blend +-0.25 / self | 1.347 / 1.360 / 0.983 | 1.638 / 1.693 / 0.963 | 1.400 / 1.499 / 1.100 | |

Controls pass as on the butterfly (noise plant U(B3) +1.01; blur and blend plants in the
expected order). By pair, fold only, B1: 0.835 (136), 0.625 (141), 0.841 (144), 0.730 (146).

**The scarab's fold loses 10-23 % of the frames' amplitude, two to four times the butterfly's.**
MEASURED. Three measured contributors, none settled as the whole:

- *Placement.* The two planes of a pair, each placed by the stack's map, disagree per tile by
  0.42 master px rms (a 0.29, b 0.31 against the master; butterfly 0.11). The placement check
  agrees: in focus robust rms 0.064 / 0.145 plane px across / down (1320 tiles, 169 frames;
  planted (0.30, -0.20) on frame 140 read (+0.301, -0.062): the in-focus y reads a third of the
  plant, self-inclusion), near focus 0.198 / 0.501. DERIVED: two equal contributions 0.42 px
  apart keep cos(pi f d) = 0.99 / 0.97 / 0.86 at 0.1 / 0.2 / 0.4 cy/px, which covers part of
  B2/B3 and little of B1.
- *Averaging.* The engine reports 64.7 / 54.8 / 33.3 % of coefficients averaged in pyramid
  bands 0-2 (butterfly 9.4 / 7.4 / 2.6), mean selection 0.34 / 0.42 / 0.59. Neither the
  exponent (16) nor the ensemble gate (off) moves T; the noise gate is the remaining averaging
  switch: at `--pyramid-gate=0.5` (default 2.0), fold only, T rises to 0.801 / 0.864 / 0.944
  (+0.03 / +0.03 / +0.04) for ground noise power x1.13 / x1.23 / x1.24 (0.28 / 0.32 / 0.22).
  MEASURED: the gate is a real but minor share of the loss.
- *Highlights.* Fold only holds the brightest content at less than half of the default's
  level (G 99.9th percentile 1.52 against 3.51; glint layer off 1.87): the fold averages glints
  with frames where they are defocused, and the glint layer and restoration put the light
  back. Over the brighter half of the picture, fold-only G is 0.74 of the default's. MEASURED.
  The engine's own estimator (restoration diagnostics) reports G blend transfer 0.50 at
  0.2-0.4 cy/px on this stack; it measures halves of the stack at each tile's focus, a
  different reference, and points the same way.

Halo (`merge/halo.py`, 9 edge tiles): master minus the in-focus plane at 2-6 / 6-12 / 12-24 /
24-48 px from the silhouette, in edge-contrast units: default +0.006 / +0.002 / +0.003 / +0.001
(90 % intervals include 0); fold only +0.018 / +0.009 / +0.005 / +0.001; member 1 only +0.052 /
+0.049 / +0.024; highlight fusion off +0.035 / +0.024 / +0.009. Two planes of an edge agree
within 0.004 (control). MEASURED: no halo in the default beyond the instrument's spread; the
fold alone adds about 2 % of the edge contrast within 6 px, which the default's later stages
remove.

Default restoration then lifts B1/B2 to 1.37 / 1.74 (the engine notes the Detail budget is
exceeded even at the widest target: x1.68 delivered) and multiplies ground noise power by
2.5-3 against fold only (0.63 / 0.79 against 0.25 / 0.26). Crops
(`scarab-fold-x4608-y2560-strip.png`: default, glint layer off, fold only, plane 144; native
256 px, identical display transform, white 1.315 from the default's tone): fold only is
visibly softer and flatter than plane 144; glint layer off shows speckle in the yellow
granules that the default does not.

### Close-tile weevil 2.83x

`python merge/bt.py wclose-cfg.json wclose-bt.json` (128 px tiles, a deviation from the shared
unit: this tile has few flat-depth 256 px tiles; 28 subject tiles, 21 with signal in every band;
60 ground tiles; no highlight companions on this stack, so no clip window).

| Arm (switch) | B1 T | B2 T | B3 T | B3 U | ground P_M/N B1/B2/B3 |
| --- | --- | --- | --- | --- | --- |
| default | 1.063 [1.042,1.107] | 1.010 [0.953,1.165] | 0.764 [0.687,1.023] | 2.47 | 0.15 / 0.19 / 0.16 |
| fold only | 0.977 [0.919,1.023] | 0.973 [0.956,1.006] | 0.820 [0.713,0.890] | 1.69 | 0.11 / 0.12 / 0.08 |
| glint layer off | 1.044 | 1.027 | 0.831 | 2.36 | 0.15 / 0.19 / 0.16 |
| site lift off | 1.063 | 1.009 | 0.762 | 3.06 | 0.14 / 0.18 / 0.16 |
| ensemble gate off | 1.063 | 1.010 | 0.764 | 2.47 | 0.19 / 0.20 / 0.21 |
| member 1 only | 0.988 | 0.978 | 0.622 | 8.40 | 1.05 / 0.71 / 1.09 |
| Detail = crisp | 1.069 | 1.021 | 0.793 | 3.17 | 0.15 / 0.22 / 0.27 |
| plant: Gaussian 0.4 / blend +-0.25 / self | 1.048 / 1.057 / 1.020 | 0.951 / 0.981 / 1.074 | 0.658 / 0.704 / 1.058 | | |

Controls: noise plant U(B3) +0.99; blur and blend plants read 0.86 and 0.92 of the default in
B3, as on the other subjects. Planes against the master: rms 0.21 (a) and 0.27 (b) master px,
a-b 0.21 px. Placement check (`STREHL_PLACEMENT_CHECK=on`, plant 0.30 / -0.20 on frame 90,
master bit-identical to the default): in focus robust rms 0.078 / 0.161 plane px over 1848
tiles and 144 frames (plant read (+0.307, -0.165)); near focus 0.231 / 0.598.

By depth purity (`merge/extras.py purity wclose`): where at least 90 % of the tile's depth cells
sit in the pair (7 tiles) the default holds B3 1.46 and fold only 1.08; where 50-75 % do (17
tiles) the default holds 0.83 and fold only 0.86. **The weevil's low pooled B3 comes from tiles
that straddle depth (bead rims), where restoration and the glint layer do not add and can
subtract** (pair 83: default 0.70, glint layer off 0.80, fold only 0.82). MEASURED.

**Fold seams on smooth curved surfaces.** Native 6x view of a bead
(`wclose-bead-x5390-y2310-x6view.png`: default, fold only, planes 83 and 84; origin (5390,
2310), 72 px, identical transform, white 0.175 from the default's tone): the default and the
fold-only master both draw thin bright arcs across the bead's smooth face, which neither
single plane has. They follow the bead's curvature like contour lines: selection boundaries
between frames that are not exactly co-registered. The excess U(B3) agrees: the fold alone adds
power that is not in the frames on this weevil (1.69 one-plane noise units) and the scarab
(1.53), not on the butterfly (0.41), in the same order as the pair disagreement (0.21 and 0.42
against 0.11 px). MEASURED (U, crops); the cause (selection boundaries across residual
misregistration) is ARGUED.

## Finish-lane suspects (census #5-#8 of finish.md)

| # | Suspect | Verdict | Evidence |
| --- | --- | --- | --- |
| 5 | Butterfly grey hair (1024, 4352): multicolour single-pixel speckle | **Scene colour in every frame, amplified by restoration; not made by the merge.** MEASURED (ARGUED that it is the hair's own colour, not optics) | `merge/suspects.py chroma`, `merge/extras.py hair`: fine chroma (R/G minus its 2 px Gaussian, rms over lit px): default 0.095, fold only 0.078, single plane 29 0.083, member 1 only 0.085. It correlates 0.92-0.98 between independent single planes (29/30/31; shifted-by-3-px control 0.03), so it is fixed in the scene, not noise. No channel shift within +-0.6 px lowers it by more than 1 %, so it is not lateral colour. Channels peak at the same plane (29-31). Restoration multiplies it by 1.22 (correlation with fold only 0.995). |
| 6 | Butterfly wing tear (1536, 3072): translucent ghost of scales | **In the frames, not a fold blend.** MEASURED | `merge/extras.py tear`; the translucent layer is in single planes 20 and 22 alike (native 2x view, `bfly-tear-def-p20-p22-x1536-y3072-x2view.png`). Depth there spans 20.7-22.2 (no depth step). The fold-only master is explained by planes 20 + 22 as well as on three ordinary tiles (unexplained fine-band energy 0.26 against 0.22-0.30). |
| 7 | Close weevil glints (3072, 3328; 2560, 2816): red rim one side, blue the other | **Not a channel placement or lateral-CA residual.** MEASURED (cause ARGUED: defocused glints at the stack's end) | `merge/glints-frame.py wclose noR def`, `merge/glintsplit.py`: per glint (48 px patch, phase correlation; planted R shift (1.0, 0) read back 0.90, (0, -0.5) read -0.45), over 810-866 glints of the whole frame: median R-G vector within 0.15 px of zero, clipped and unclipped alike, so no common direction; per-glint R-G magnitude about 2 px, B-G magnitude 0.6-1.1 px. Field lateral colour per tile: median 0.03-0.10 px. The glint layer *reduces* the split on clipped glints (R-G 1.95 -> 0.87 px). The suspect tiles' glints are soft discs whose depth cells peak at planes 1.6-4 of 153 (2560, 2816) or have no peak (74 % of cells): content at or past the start of the stack, which no fold can draw sharp; a defocused highlight's colour blur is the lens's. |
| 8 | Close weevil smooth areas: 2-px row/column pattern | **Instrument artefact (gradient leakage), not a lattice pattern.** VERIFIED with a control | `merge/extras.py parity wclose`: a synthetic ramp plus white noise with no lattice reads 15,189x / 3,666x the spectral median at (pi,0) / (0,pi) in the finish lane's statistic (unwindowed FFT of a sloped window). Detrended (Gaussian 4 px removed, 24 px border dropped), the alternating row and column means are -1.4e-5..+2.1e-5 of the level in two tiles and -6.0e-5 in one (noise floor 1.3e-5; a planted 2e-4 row parity reads 1.1e-4), and single planes show the same at their own noise floor (1.4e-4). At most 1e-4 of a 0.016 level: about 1e-6 linear, far below one display code. |

## Fixes to try next (expected gain)

Ranked by expected gain on what this lane measured; each needs its own arm, controls and
rule-51 measurement before it ships.

1. **Local placement before the fold, then re-measure seams and the scarab's fold loss**
   (expected: the seams of item 4 and up to about 14 % of B3 where adjacent planes blend on
   stacks like the scarab, DERIVED; near zero on the butterfly). The map is a global fit per
   frame; the residual is local (0.42 px between adjacent scarab planes per tile). A per-tile
   residual field from the existing in-focus tiles, composed into the single resample, would
   be the arm; score it with this lane's T and U and the placement check. ARGUED.
2. **Find what else the fold averages on the scarab** (expected: up to 10-20 % B1/B2 amplitude on
   glint-heavy subjects before restoration, which would also let restoration work at a lower
   gain and lower noise). Next arms: the noise gate (`--pyramid-gate`, started here), pooled
   evidence off, and per-tile placement of the pair (rendering the pair through a map whose
   per-tile residual is removed) to split placement from averaging. ARGUED.
3. **Give every plane its own highlight companion, or render the odd planes' borrowed
   companion at their own focus** (expected: small on the butterfly; the planted renders show
   the odd planes are otherwise base-only where they clip). Capture-side alternative in rig
   requests. ARGUED.
4. **A sharper gather kernel for the four-shot path** (expected: about 10 % of B3 amplitude,
   DERIVED from kernel transfer; the shared kernel loss is invisible to the fold comparison).
   Today `--resampler lanczos3` refuses four-shot stacks; the assembly would need a Lanczos
   (or windowed-sinc) banded gather, with ringing checked at glints. ARGUED.
5. **Restoration at depth edges** (close weevil pair 83: default B3 0.70 against fold only
   0.82): find whether the restoration's refused near-clipping tiles (100 of 200 on this stack)
   or the glint layer's mask does it; expected to remove a B3 loss of up to 15 % on such tiles.
6. **Restoration noise budget** (expected: lower ground noise; scarab ground noise power x2.5-3
   from restoration, butterfly x1.3-1.5; hair chroma x1.22). Not a merge loss but the merge's
   biggest noise term. ARGUED.

## Rig requests

1. **Defocused-PSF symmetry through focus.** A short stack (about 30 planes, 1 plane per
   step, f/8 as usual) of a flat high-contrast target (printed dot grid or the calibration
   slide) filling the frame, so that far-from-focus planes of a known flat object can be
   placed against the in-focus ones. Settles whether the systematic near-focus vertical
   offset (below) is optical (asymmetric defocus blur: lens tilt, decentred converter) or an
   estimator effect of 3-D subjects. Medium priority.
2. **A highlight companion on every plane** for one butterfly-like stack (the ladder every
   plane instead of every second). Separates the cost of borrowed companions. Low priority.
3. **The close-weevil tile with the stack extended about 10 planes past its first plane.**
   The suspect glints peak at planes 1.6-4 of 153, at the start of the stack. Low priority.

## What this lane could not settle

- **Where the scarab's fold loss comes from**, in shares: placement, averaging, highlights.
  The arms run here bound each; none closes the gap alone.
- **A systematic near-focus vertical offset** on all three subjects: frames read against the
  merged result where they are defocused show dy negative and growing with defocus on both
  sides of focus (butterfly -0.28 / -0.34 plane px beyond 6 planes either side; scarab -0.53 /
  -0.33; close weevil -0.73 / -0.68; within +-3 planes 0.00-0.12), uniform from top to bottom
  of the frame, with dx near 0. Same sign on both sides of focus and across the field rules
  out a scale error and a radial cat's-eye; an asymmetric defocused PSF or shading on 3-D
  subjects remains. Its cost to the master depends on how much the fold blends content 3+
  planes from focus (DERIVED at most a few % where it does). Rig request 1.
- **The scarab's B3**: bias bounds of 0.3 make B3 differences under that unreadable there.
- **Glint layer blue shift on the butterfly** (B-G radial -0.16 px median with the layer, -0.06
  without): measured with a phase correlation that is unreliable where blue is weak (it fails
  on the green scarab: B-G spreads of +-3 px with the layer off); not visible in crops viewed.
- **Halos** rest on 6 butterfly and 9 scarab edge tiles (intervals span zero for the default);
  the close weevil was not scored.
- **Independent review.** Every number here is author-run. A reviewer should re-choose the
  reference (two bracketing planes vs the better one, vs the capture lane's member greens), the
  clip-window threshold (0.7) and the tile rule, and challenge the near-focus offset estimator.
