# Specular-subject plan: implementation, first pass (2026-12-04)

Implementation record for
[the specular-subject quality plan](../../docs/proposals/2026-12-specular-subject-quality-plan.md)
(investigation: [green-scarab-quality-2026-12-04](../green-scarab-quality-2026-12-04/README.md)).
Everything was first built behind a default-off switch. In the second round (same day,
[Performance and defaults](#performance-and-defaults-second-round)) GA, GH1 and GT1 were
timed under rule 51, optimised, and made the defaults. Nothing is installed, committed or
pushed. Not independently reviewed: every number is the author's, from the commands named
here.

Labels: MEASURED (computed here, script named), VERIFIED (read in a log or checked against
an independent instrument), READ (read in the source, not run), DERIVED, ARGUED,
UNVERIFIED.

## Result in one table

| Stage | Switch | Outcome |
| --- | --- | --- |
| GA alignment on in-focus tiles | `STREHL_ALIGN_TILES=infocus` | **Built; gates pass on both stacks; on by default since the second round** (closing render about +11 s on the scarab and +13 s on the wing with the follower's journal, DERIVED as the defaults' total less GH1; later renders +0).  Census span 4: scarab 0.26 px against 0.42, wing 0.17 against 0.31. Placement-check median frame rms: scarab 0.131 (engine map 0.282, hand-built 0.127), wing 0.144 against 0.184. Coverage up on both. |
| GH1 shift fallback | `STREHL_HIGHLIGHT_SHIFT=fallback` | **Built; gate passes; on by default since the second round** (+4.6 s scarab, +1.0 s wing, GPU fold; raises the scarab's placement median 0.129 to 0.148, open).  Scarab: 182 of 182 planes fused (before: 94 fused, 88 the base exposure alone); the tarsus plateau resolves. |
| GT1 ground key | `STREHL_TONE_GROUND=key` | **Built, rebuilt from the plan; on by default since the second round** for a dark ground (about 0 s; not carried by the desktop's Develop).  The plan's outline matte would cut off claws and setae, so the key is measured on the picture. 68.3 % of the scarab's photograph is exactly 0; setae and claws kept. |
| GS2 surface prior | `STREHL_FUSION=prior` | **Built; gates fail.** Elytra p99 2.32 to 3.26 (gate 4.0); tarsus haze up 16 %; the wing's two layers break it. Needs GS1 (uncertainty, ground label) first. |
| GR2 glint tiles in the response | `STREHL_RESTORE_TILES=capped` | **Built; gates fail.** Scarab 30 to 50 tiles, still on a stored fit; the wing loses its own cutoff fit. Do not use. |
| GR1 glints carried around restoration | `STREHL_RESTORE_GLINTS=carry` | **Built; on by default since the third round** (cap 4; about +0.3 s). Scarab detail far from glints 2.80 x the unrestored against the guard's 2.10; wing 1.23 against 1.00. Fewer dark samples beside glints. |
| GS1 surface map | `STREHL_FUSION=surface` | **Built; GS2 on it still fails** (elytra p99 at most 3.4 against 4.0; haze beside the legs up). Control only. |
| GT1 in Develop | Develop's backdrop | **Built** as a measured, editable key (record `gt1-develop.md`). |
| GT3 matrix check (Q44) | `STREHL_COLOUR_MATRIX=interpolate` | **Checked; control, off.** The daylight matrix is about an eighth of the out-of-gamut blue; the glints' hue turns 13 degrees. A colour target decides. |
| GH2 / GH3 | `STREHL_HIGHLIGHT_CEILING=guarded` | GH2's premise refuted (the ring is at most about 8 % more noise, not 16 x); GH3 a warning and a switch. |
| GT2, GT3 knee and wide gamut, GU | desktop | With the Develop agent this round; see below. |
| GS3, GS4, GR3, GC, GL; GA5 | none | Not built (rig, capture or GS2). |

## Inputs and builds

| Thing | Identity |
| --- | --- |
| Scarab (read-only) | `D:\StrehlCaptures\stack-1796268703331-23913`, 182 four-shot planes, a highlight group every second plane |
| Wing, the non-specular second subject (read-only) | `D:\StrehlCaptures\stack-1795860804269-14989`, 216 four-shot planes of the re-staged dragonfly wing (2026-11-28) |
| Owner's scarab render (read-only) | `C:\Users\chris\Pictures\Strehl\strehl-1796271674418-97020-0` |
| Engine | release builds of this working tree at `f4d89cf15` plus the changes below (`strehl 0.1.0-alpha.6 (f4d89cf15b69-dirty)`); the final binary's sha256 `bf595dd3766b5fb341ccc3bc584809abcfc74f0bc48720f11960b509ef625282`; HEAD built from a clean worktree, sha256 `c8057ed8e0e3d0c44f108926c41efed9077cd3050ca9b1d7153855c3a2dde85b` |
| Environment | every `STREHL_*` removed, then `STREHL_PIXEL_SHIFT=remosaic`, a private `STREHL_CACHE_DIR` seeded with the owner's ordinary sidecar, `RAYON_NUM_THREADS=32`, `STREHL_PYRAMID_WORKERS=32`; `strehl stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff` (`analysis/bench.py`); one switch per arm |
| Host load | not controlled in the first round: **no first-round timing is a performance claim**; the rule 51 timings are in [Performance and defaults](#performance-and-defaults-second-round) |

The scripts in `analysis/` ran from a scratch folder (`C:\strehl-scratch\ga-impl`, deleted
afterwards); their paths name it. Views are in `outputs/` (git-ignored).

## Off path: byte identity

MEASURED twice (`analysis/identity.sh`, then `identity2.sh` with the final binary; output in
`results/identity-off-path.txt`): HEAD and the working tree, every new switch unset, each
in its own fresh cache seeded with the same ordinary sidecar. `result.tiff` and
`master.tiff` are byte-identical; neither run wrote a new sidecar (the ordinary key is
unchanged); the logs differ only in build id, timestamps, file-read counts and paths.
The last edits after that binary are behaviour-identical rewrites in
`tone-ground.rs` (clippy) and a test, both off the default path.

## GA. Alignment on in-focus tiles

`crates/strehl-cli/src/align-infocus.rs` (tests in `align-infocus-tests.rs`), wired in
`align_cmd.rs` `load_or_solve_observed` and `infocus_map`. With the switch on, the ordinary
map is solved (or read) under its own key, then:

1. **Survey.** Every frame's green alignment plane, variance-stabilised with the injected
   noise model (`2 sqrt((L + b/a)/a)`), capped at 8 times the outlined subject's median
   (manifest `plan.subject.rings`; not below 0.02 of full scale), banded (DoG 1-3), energy
   on 8 px cells placed by the ordinary map.
2. **Masks.** A cell is in focus in a frame when its energy is at least 0.3 of its best
   through focus; samples at the cap are glints and get zero weight within 6 px.
3. **Tiles.** 192 px tiles on pairs one to eight planes apart that share in-focus cover;
   a weighted Lucas-Kanade translation per tile from the ordinary map's prediction.
4. **Solve.** Information-weighted (each tile's inverse covariance, not equal weights: a
   leg measures across itself only), Huber 2, second-difference priors in commanded focus
   position, scale as a track or a Chebyshev degree 3 (kept if within 5 % on held-out
   tiles), rotation zero.
5. **Choose.** A census on held-out tiles (odd parity) scores both maps at spans 1, 2, 4
   and 8; the lower score wins, and the map is refit on all tiles.

| | Scarab | Wing |
| --- | --- | --- |
| Pairs, tiles measured / kept | 1287; 396689 / 28988 | 1593; 233253 / 33684 |
| Cap; kappa; model | 3212 DN (0.216 FS; subject median 402 DN); 152; poly3 (0.498 against track 0.501) | 464 DN (0.031 FS); 82.7; poly3 (0.338 = track) |
| Census span 4, in-focus against ordinary | **0.26 against 0.42 px** | **0.17 against 0.31 px** |
| Census span 4 median by third of the stack | 0.224 / 0.261 / 0.261 against 0.754 / 0.485 / 0.302 | 0.156 / 0.166 / 0.243 against 0.386 / 0.221 / 0.317 |
| Census score | 0.498 against 0.675 | 0.338 against 0.497 |
| Coverage | 0.9905 (owner's render 0.9815) | 0.9717 against 0.9599 |
| Placement check (`STREHL_PLACEMENT_CHECK=on`), median frame rms | 0.131 (engine map 0.282; hand-built 0.127) | 0.144 against 0.184 |
| Placement check, median / p95 tile residual | 0.128 / 0.733 | 0.077 / 0.591 against 0.139 / 0.728 |

Plan GA6 gates on this stack: census span 4 at most 0.45 px in every third (MEASURED, see
`results/render-log-excerpts.txt`), placement median frame rms at most 0.15, coverage at
least 0.990, a non-specular stack not worse: **all met.**

**Controls.**

- Census plant (`STREHL_ALIGN_CENSUS_PLANT=60:0.5:0`, alignment only): frame 60 moved
  0.5 px in the census reads back on its two edges as x -0.019 to -0.519 and -0.009 to
  +0.491 px, y unchanged (MEASURED, `results/ga-controls.txt`).
- Unit tests (10, `cargo test -p strehl-cli --lib infocus`): a planted subpixel shift
  recovered within 0.01 px from 1.5 px away; nothing in focus is not a measurement; a
  stripe measures across itself only; information weighting recovers a scale rate that
  equal weights read low; a planted track recovered and a wrong map's census p90 more than
  ten times a good one's; the stabiliser has unit noise.
- Variants (`analysis/variants.sh`, alignment only, scarab score): subject-outline cap
  with glint mask 0.501 (track), cap 0.25 with glints kept 0.726, cap 0.25 masked 0.507,
  cap 0.08 0.521. The mask matters; the subject rule is the default.
- First run's failure, kept as a trap: a cap from "samples over 10 sigma" took the ground's
  median, capped at 297 DN, and produced a -88 ppm/plane scale track. The outline fixed it.
- Scale tracks (`analysis/tracks.py`): 79 to 92 ppm per plane, about 70 at the end; the
  ordinary map runs -31 to +135. The hand-built map's 27-91-42 hump reads as contamination.

**Crops** (`analysis/cmp.py`, owner's render against GA on a common plane grid, aligned by
phase correlation because the maps place out-of-reference-focus content differently, same
transform, gain 16): the tarsus setae are crisper under the in-focus map; mid-leg, tibia
and hind-leg comparable. By eye only.

## GH1. A shift for every highlight plane

`strehl_core::pixel_shift::Fit::se` (new: the residual variance through the inverse normal
matrix, divided by the attenuation like the remainder, inflated by the window overlap
`2 BLOCK / step`; infinite when unmeasured). `highlight-fusion.rs` `measure_shift`: under
`STREHL_HIGHLIGHT_SHIFT=fallback`, a companion that fails the structure test takes its
measured shift when `se <= 0.15` and the shift is at most 0.5 photosite, else zero; each
decision is logged and the summary counts both.

- MEASURED (scarab, in-focus map): 182 of 182 planes fused, 0 the base exposure alone
  (before: 94 and 88). Sites replaced or blended 38.4 M to 116.5 M; with a pinned sample in
  the footprint 14.3 M to 43.1 M; none not fully replaced.
- The 0.5 photosite cap (MEASURED, `analysis/shifts.py`, `results/gh1-shift-sizes.txt`):
  the 94 shifts that pass the structure test measure at most 0.456 photosite (median
  0.161, p99 0.456); four that failed it read 0.61 to 1.47 at standard errors of 0.03 to
  0.12. A standard error assumes the model holds, which a structure near zero denies.
  With the cap: 12 by standard error, 32 at zero.
- The plan's middle fallback (the median of the four nearest accepted planes) is not built:
  it would differ from zero by about the accepted median, 0.16 photosite (ARGUED).
- The hand-over gate on borrowed pairs is not built (the ladder lane's code; coordinate).
- Picture (`analysis/cropcmp.py`, gain 1 and 2): the tarsus's white plateau becomes a
  structured glint; the tibia streak gains defined sparkle. The elytra p99.9 rises 8.20 to
  8.31; elsewhere only highlights change.
- Unit test: the standard error grows about fourfold with fourfold noise and stays under
  0.05 photosite on a textured member; a flat member is never accepted.

## GT1. The ground keyed to black

The plan said to matte the ground with the subject outline grown 4 px. **That is wrong
for these captures** (VERIFIED by overlay, `analysis/outline.py`,
`outputs/outline-ga2.png`, `outputs/outline-wing-ga.png`): the scarab's 226-point outline
leaves out claws, leg tips and the setae on every leg, and the wing's outline is a region
of interest drawn across the wing. A matte from either deletes subject.

Built instead (`crates/strehl-cli/src/tone-ground.rs`, prototyped in `analysis/gt1.py`):
the background region from `tone_subject::measure_ground_region` (the largest region of
dark flat blocks, independent of the outline); per quad the developed luminance less the
background's median, blurred sigma 1.5 quads, then its maximum over a disc of 4 quads (a
one-quad seta keeps its light); threshold one stop over the background's p99.9, read only
in blocks whose eight neighbours are background (a unit test caught the subject's own
light setting the threshold on a small subject); feather one stop. The developed
photograph is multiplied by one minus the membership in both writers; the linear master is
untouched.

- MEASURED (scarab, with `STREHL_TONE_BODY=on`): 68.3 % of the frame developed exactly 0,
  0.59 % feathered; `outputs/photo-gt1.png` against `outputs/photo-gh1.png` (default tone).
  Native crops: setae and claws whole (`photo-gt1-setae.png`, `photo-gt1-claw.png`).
- Left: isolated dust or hot specks above the key stay; flare beside the subject's lower
  right (in the prototype) is not keyed; the body is placed by Q47's 0.0531, not the
  plan's 0.12 (the prototype at 0.12 reads better; a control for the owner).
- Unit tests: membership at the threshold and a feather above; the disc reaches exactly
  its radius; a noisy ground goes to exactly 0 while a one-quad line and a dim disc stay.
- The desktop's Develop already has a manual dark backdrop (`Backdrop`, dark key); this
  key is the automatic version for the writer. Carrying it to Develop is GU2.

## GS2. A surface prior on the election: does not pass

`STREHL_FUSION=prior` reuses the depth map `STREHL_FUSION=depth` measures and multiplies
each level's election weights by `exp(-j^2 / 2 a^2)`, `a` the level's transfer width
capped at 6 frames (3.7, 6, 6 ... on the scarab); averaged levels stay a plain mean; the
ensemble gate is kept. CPU fold only (the depth guide is refused on the GPU).

MEASURED (`analysis/gs.sh`, `analysis/gsmeas.py`, `results/gs-instruments.txt`; both arms
on the CPU fold, in-focus map; the CPU baseline reads the same as the GPU render on every
instrument):

| Instrument | Scarab election | Scarab prior | Wing election | Wing prior |
| --- | --- | --- | --- | --- |
| Elytra crop green p99 / share over 1 | 2.318 / 2.71 % | 3.263 / 3.79 % | | |
| Elytra detail (top-quartile block Laplacian, capped) | 0.0931 | 0.0906 | 0.0024 | 0.0028 |
| Haze, darkest blocks (tarsus crop / hind-leg crop) | 0.000553 / 0.000411 | 0.000644 / 0.000371 | 0.001187 / 0.001013 | 0.001299 / 0.001041 |
| Flat noise (tarsus / hind-leg crop) | 0.000077 / 0.000060 | 0.000063 / 0.000053 | 0.000222 / 0.000107 | 0.000297 / 0.000083 |

The crop names are the scarab's coordinates; on the wing they are just two fixed crops.
Gates (plan GS5): elytra p99 at least 4.0, not met; tarsus no hazier, failed (+16 %; a soft
veil under the leg, `outputs/crop-tarsus-g16-gs-base_gs-prior.png`). On the wing the prior
renders the other layer of the overlapping wings, with a smooth dark blob and a colour
fringe (`outputs/crop-tarsus-g8-wing-gs-base_wing-gs-prior.png`): one depth per cell
cannot hold a transparent two-layer subject.

Both failures are what GS1's missing parts are for: an uncertainty that relaxes the prior
to 1 where two surfaces compete, and a ground label so ground cells do not take a veil
plane. **Build GS1 before revisiting; the switch stays a research arm.**

## GR2. Glinting tiles in the response: does not pass

`STREHL_RESTORE_TILES=capped` keeps a tile whose near-clip mask (all four images and the
merge, grown 4 px) covers at most 5 %, the masked samples replaced by each plane's median in
every image alike. MEASURED (`analysis/gr2.sh`): scarab 30 to 50 usable tiles, the cutoff
still not measurable, still the stored fit of another stack (gate: 150 tiles and its own
fit, failed). Wing 146 to 170 tiles, and the wing **loses** its own fitted cutoff (the
one-aperture fit runs to its ceiling; a stored fit is used and the detail budget breaks,
designed rise 8.45 against 1.63). Median-filled glints make spectra the cutoff fit cannot
use. Do not use; GR1's split (restore the capped layer, carry the excess) is the better
direction for both.

## Combined

`all` arm (in-focus map, GH1, GR2, GT1 with Q47 body): renders; GH1 and GT1 as above.
GR2 should be dropped from any combination.

## Performance and defaults (second round)

Owner, 2026-12-04: "please measure the performance changes and optimize so we can default
them on. keep track of work to do next, to keep improving the image quality here."

GA, GH1 and GT1 are now on by default (`STREHL_ALIGN_TILES`, `STREHL_HIGHLIGHT_SHIFT`,
`STREHL_TONE_GROUND` unset). `off` (GA also `ladder`, GH1 also `refuse`) is the old
behaviour, byte for byte. Not installed: the owner's desktop still runs the build before
this work.

### How it was measured

- Host: Ryzen 9 9950X3D (16 cores, 32 threads), 61.6 GB, RTX 5090. Idle during every run
  (CPU 0.4 to 5.8 % and GPU 0 to 2 % sampled before and after each run; recorded per run in
  `results/perf-runs.jsonl`). Default thread counts (no `RAYON_NUM_THREADS`).
- Harness `analysis/perf/run.py` (it ran from `C:\strehl-scratch\perf`, since deleted):
  every `STREHL_*` removed, then `STREHL_PIXEL_SHIFT=remosaic`, `STREHL_FOLD_TRACE=1` and a
  private `STREHL_CACHE_DIR` seeded from the owner's edge, group, verified and GPU journals
  for the stack; `strehl stack <capture> --merge pyramid --srgb --out result.tiff
  --linear-master master.tiff`; wall time of the process; process peak working set (psutil)
  in the last runs.
- Scenarios. **Closing**: journals but no warp map, which is the desktop's render after a
  followed capture. **Journal**: closing plus the in-focus surveys that `strehl follow` made
  (`analysis/perf/follow.py` ran the follower over the finished capture into its own cache).
  **Later**: the warp map is cached, which is every render after the first.
- Stacks: the green scarab (182 four-shot planes, highlight group every second plane) and
  the 2026-11-28 wing (216 planes), both read-only on D:.
- Builds (all `f4d89cf15-dirty`): `cli-q` the switches before the defaults (sha256
  `551ff36a…`); `cli-d` the defaults (`b6d47dc0…`); `cli-p` plus preparation on the decoding
  threads (`e21d6f49…`); the final binary `340e4fc2…` (clippy rewrites only; it reproduces
  `cli-p`'s map and `result.tiff` byte for byte, `results/identity-defaults.txt`).
- Fold traces of the runs cited: `results/perf-traces.txt`.

### Off is the build before (MEASURED)

`cli-d` with all three switches off against `cli-q` with all unset, later render:
`result.tiff` and `master.tiff` byte-identical on both stacks
(`results/identity-defaults.txt`, `analysis/perf/batch2.sh`).

### GA: what the in-focus solve cost and what was done about it

Scarab closing render, the in-focus solve's own phases, each row adding to the one above
(MEASURED; one run each unless two are given):

| Build | Wall | Survey | Tile pass | Thread-seconds: decode, prepare, tile fits |
| --- | --- | --- | --- | --- |
| Off (no in-focus solve) | 35.4 s | | | |
| First pass, as built | 75.0 s | 11.1 s | 28.5 s | 60.5, 105.6, 526.5 |
| Content floor (below) | 56.4 s | 10.2 s | 12.4 s | 57.3, 93.9, 53.6 |
| Spans capped at 32; decode pipelined with preparation | 60.9 s | 10.2 s | 13.4 s | 91.1, 21.2, 52.2 |
| Quarter-resolution energy, reused buffers | 53.2 s | 6.1 s | 9.2 s | 93.0, 12.7, 62.0 |
| Strided survey, per-frame survey caps (GH1, GT1 now on too) | 58.4, 52.9 s | 4.1 s | 9.2 s | 105.6 to 114.8, 11, 71 |
| Surveys from the follower's journal | 49.8, 47.9 s | 0.2 s | 9.3 s | 48.3 to 49.5, 6.8, 71 |
| Frames prepared on their decoding threads | 50.1, 47.8, 47.2 s | 0.2 s | 8.1 s | 51 to 57, 43 to 45, 70 |

1. **Content floor** (`STREHL_ALIGN_INFOCUS_FLOOR`, default 4). A cell is in focus only
   when its survey energy is over 4 times the band's energy for unit noise, computed
   analytically from the band kernel (0.0566; the reference plane's quietest 5 % of cells
   read 0.0598 to 0.0602, which checks the injected noise model). Without it a cell of noise
   was in focus at its own best: 92.6 % of the scarab's tiles were fitted and then failed
   significance (`analysis/perf/reasons.py`; their weight sum against the largest term was
   about 0.013, kept tiles 0.79 or more). Tile fits 526 to 54 thread-seconds. Census span 4
   0.26 px against 0.42, score 0.498 to 0.492 (unchanged within 0.01 px).
2. **Spans at most 32.** Spans 64, 96 and 128 kept 0 tiles of their pairs on the scarab.
3. **Pipelining and quarter-resolution energy.** A batch of 16 frames decodes, one thread
   per file, while the last batch is prepared and measured. The energy field (a 6 px blur of
   the squared band) is built on 4 px blocks and read bilinearly; the glint mask stays at
   full resolution. Prepared frames held at most 3.8 GB (5.8 GB before).
4. **Strided survey.** The survey reads the band every 4 px, half a stride in: each sample
   is the full band's value to the bit (test `the_survey_samples_are_the_full_band_to_the_bit`),
   a cell's energy is the mean square of its four samples.
5. **The survey journal** (`align-infocus-journal.rs`). A plane's survey now uses a
   stabiliser capped on its own frame (8 times its outlined subject's median), so it depends
   on the file alone. `strehl follow` surveys each base plane's alignment frame as it
   arrives and keeps it under the cache root, keyed by the archive SHA-256 and the survey's
   identity; the closing render reads it. The follower's surveys cost a median 28 ms per
   plane (scarab, maximum 149 ms; wing 30 ms, maximum 195 ms) against 5.65 s per plane of
   capture. About 0.94 MB per plane; removed once a finished run's in-focus map is cached.
   The map from journalled surveys is byte-identical to the map surveyed in the render
   (MEASURED, `results/identity-defaults.txt`).
6. **Preparation on the decoding threads.** Tile pass 9.3 to 8.1 s (scarab), 11.0 to 9.6 s
   (wing); maps byte-identical; process peak working set 22.34 to 22.72 GB (the fold, not
   the solve, sets the peak).

**What remains (DERIVED from the rows above).** On a closing render with the follower's
journal the in-focus solve costs the tile pass (8 to 10 s: every plane decoded again, then
about 30 000 tiles fitted) plus about 2 s of census and solve. That is the work the stage
must do once per stack; a later render reads the cached map and pays nothing. Not
reducible without keeping each plane's band from the follower (about 60 MB per plane) or
fitting tiles during capture, which the survey's relative mask (a cell's best through the
whole stack) does not allow as built. **For the owner to accept** under rule 51.

Census with the defaults (the survey's masks changed with steps 4 and 5, so these tiles
are not the earlier ones): scarab span 4 0.29 px against the ordinary map's 0.45 (score
0.532 against 0.692), wing 0.17 against 0.30. Placement check, median frame rms: scarab
0.129 with GH1 off (0.131 before this round), wing 0.149 with the defaults (0.144 with GA
alone before). MEASURED.

### GH1: cost, and one finding

Later renders (map cached), `cli-q` with the switch set (MEASURED):

| Stack, fold | Off | GH1 | GT1 | Both |
| --- | --- | --- | --- | --- |
| Scarab, GPU (2 runs) | 32.18, 31.99 s | 36.95, 36.40 s | 31.96, 32.29 s | 36.34, 37.58 s |
| Wing, GPU (2 runs) | 60.85, 59.49 s | | | 61.51, 60.93 s |
| Scarab, CPU fold (1 run) | 198.29 s | | | 212.18 s |
| Wing, CPU fold (1 run) | 273.52 s | | | 280.42 s |

GH1 fuses the planes the default left on the base exposure: scarab 94 to 182 fused (88
added), wing 180 to 216 (36 added). The fold trace (scarab, GPU) shows where it goes:
highlight planning on the decoder threads 50.3 to 79.2 thread-seconds, the fold thread
waiting for decodes 7.3 to 10.0 s, upload 6.96 to 8.02 s. Per added plane: 52 ms of wall
on the GPU fold (wing 28 ms), 158 ms on the CPU fold (wing 192 ms). Highlight planning per
fused plane falls from 535 to 435 thread-ms, so the cost is the fusion of the planes it
adds at no more than the per-plane cost the default already paid: proportional, DERIVED.
No optimisation was attempted beyond that.

**Finding (MEASURED, cause UNVERIFIED).** With GH1 the scarab's placement-check median
frame rms rises from 0.129 to 0.148 px. Per frame the median change is 0.000; the rise is
ten of the 88 newly fused planes, each 0.19 to 0.57 px worse (planes 15, 17, 52, 53, 59,
69, 78, 79, 84, 86). Shifts are at most 0.5 photosite, a quarter of a plane pixel, so a
misplaced companion alone does not explain 0.5 px; the likelier cause is unclipped glints
(which move through focus on their own) entering in-focus tiles that used to hold flat
plateaus, ARGUED. Next work item 1 below.

### GT1: cost and the guards added for a default

About 0 s on both folds and stacks (table above; the key is measured once on quads). As a
default it now keys only a dark ground: the background region's median developed luminance
must be at most 1/128 of display white (scarab 0.00047, wing 0.00089) and the region must
cover at least 10 % of the frame (scarab 37.5 to 39.9 %, wing 25.5 %); otherwise the log
says why and the photograph is unchanged. Failing inputs in
`a_light_ground_or_a_small_dark_patch_is_not_keyed` (a grey card ground; a dark flat patch
inside a frame-filling subject). With the default tone (no body lift) 68.4 % of the scarab
photograph is exactly black and the setae are kept (native crops, `analysis/perf/crops.py`).

**Not carried by the desktop.** The key is applied to `result.tiff` only. Develop and
export start from the linear master, so they show the ground as before; the by-hand route
there is the Develop backdrop "Clean to black". See next work.

### Combined cost of the defaults (MEASURED)

| Render | Scarab off | Scarab defaults | Wing off | Wing defaults |
| --- | --- | --- | --- | --- |
| Closing, surveys made in the render (`cli-d`) | 32.68, 32.64 s | 58.38, 52.85 s | 59.55, 59.11 s | 79.66, 78.48 s |
| Closing, follower's journal (`cli-d`) | | 49.78, 47.86 s | | 74.57, 73.66 s |
| Closing, follower's journal (`cli-p`) | | 50.14, 47.79, 47.24 s | | 73.64 s |
| Later, GPU fold (`cli-q`, switches set) | 32.18, 31.99 s | 36.34, 37.58 s | 60.85, 59.49 s | 61.51, 60.93 s |
| Later, CPU fold | 198.29 s | 212.18 s | 273.52 s | 280.42 s |

The first pass of a closing render varies between runs (7 to 12 s on the scarab, the same
build and inputs), which is most of the spread above. The final binary ran the scarab
journal scenario in 54.39 s with a 12.0 s first pass.

### Checks

- `cargo test --locked -p strehl-cli --lib`: 448 passed, 8 failed, 23 ignored; the 8 need
  private harness variables (`STREHL_M194G_BRIDGE_PRIVATE_OUTPUT`,
  `STREHL_GREEN_PROBE_OUTPUT`) and are not in the changed paths. Then the changed modules
  again after the last edits: 37 passed (`infocus tone_ground highlight follow`), 5
  (`journal`, including `a_survey_reads_back_to_the_bit_and_only_for_its_own_key`).
- `cargo clippy --locked -p strehl-cli --lib --tests --no-deps`: no warning in a changed
  hunk (`--all-targets` stops at the example `native-cfa-develop`, which does not compile at
  HEAD).
- `rustfmt --check` clean on the new files; the edited files' hunks are formatted.
- `python scripts/check-defaults.py`: the three switches declared `quality`, default on,
  `verified='measured'`; `STREHL_ALIGN_INFOCUS_FLOOR` declared. The one failure
  (`STREHL_RESTORE`) predates this work.

## Next work for image quality (tracked)

**Owner's decisions, 2026-12-05.**

1. GA's remaining closing-render cost (the tile pass, about 11 s on the scarab and 13 s on
   the wing) is **accepted for now**, to be revisited later: item 7 stays on the list.
2. GT1 in the desktop is **measured** from the master in Develop, **not baked** into the
   master.
3. Install only once this list is done.

In order. Each item says what would show it worked. The plan's stage labels are kept.

1. **GH1's placement rise.** Decide whether the ten worse planes are an instrument effect
   (glints in the check's tiles) or misregistration: rerun the placement check with
   near-clip sites excluded from its tiles in both arms; if the rise stays, take the
   nearest planes' median shift instead of zero (the plan's unbuilt half of GH1) and
   compare per plane.
2. **GT1 in the desktop.** Develop and export start from the linear master and do not
   carry the key. Measure the key from the master in Develop as a seeded, editable
   backdrop (owner, 2026-12-05: measured, not baked).
3. **GS1, then GS2 again.** The regularised depth map with uncertainty and a ground label;
   GS2 failed on the existing depth map (elytra p99 3.26 against 4.0, tarsus haze +16 %).
4. **GR1.** Restore the capped layer and carry the glints; GR2 (`STREHL_RESTORE_TILES`)
   failed and stays off.
5. **GH2** (replace at the tap, both folds) after measuring the noise ring it targets, then
   **GH3** (the image-wide ceiling).
6. **GA5.** An independent magnification truth (the breathing sweep on the rig,
   `rig/breathing-sweep.py` in the investigation record, not yet run).
7. **GA tile pass at capture time.** The last 8 to 10 s of a closing render; needs a mask
   that does not depend on the whole stack, or the band kept per plane. The cost is
   accepted for now (owner, 2026-12-05); this is the later revisit.
8. **GT2** (Glints dial) and the rest of **GT3** (soft knee, Display P3 / Rec.2020 export,
   the matrix check).
9. **GU** (desktop rows and controls for the switches now on by default), **GC** and **GL**
   (owner at the rig).
10. A **second specular subject** for every gate above: everything here is one scarab and
    one wing.

**Status after the third round (2026-12-05).**
- Done: 1, 2, 3 (GS fails), 4 (default), 5 (GH2 refuted, GH3 warning), 8 and 9's desktop
  half.
- Not done: 6 and 9's rig half (owner at the rig), 7 (deferred by the owner), 10 (needs a
  capture).
- The list that remains is below, under "Next work after the third round".

## Third round: the tracked list (2026-12-05)

Owner, 2026-12-05: "continue to the next work and finish it." Builds: this working tree
(`f4d89cf15-dirty`); harness `analysis/next/run.py` (as `analysis/perf/run.py`, from
`C:\strehl-scratch\next`, deleted afterwards); results in `results/next-*.txt`.

### Item 1. GH1's placement rise is the instrument, not misregistration (MEASURED)

New control in the placement check (`merge_cmd/placement-check.rs`, diagnostic only, no
pixel changes): `STREHL_PLACEMENT_CHECK_GLINTS=exclude` skips a tile when the merged result
or the gathered frame reaches 0.75 of the pin within 9 px of it (the band-pass's reach).
Clipped and fused glints both reach that level, so the same tiles are excluded whether or not
GH1 fused the plane. Unit test `placement_check_glints_exclude_only_their_reach`.

Scarab, later render, in-focus map cached (`analysis/next/gh1-glints.sh`,
`analysis/next/perframe.py`; binary sha256 `6a1ff78e…`; output in
`results/next-gh1-placement.txt`):

| Check's tiles | GH1 off (`refuse`) | GH1 on (`fallback`, default) |
| --- | --- | --- |
| Glints kept (as before) | median frame rms 0.129; 1384 tiles; tile median 0.125 | 0.148; 1383 tiles; tile median 0.130 |
| Glints excluded | **0.077**; 590 tiles; tile median 0.054 | **0.080**; 587 tiles; tile median 0.054 |

- With glints kept, the frames that rise do so on **new tiles**: fusion gives a plane's
  glint its real contrast, which makes that plane the sharpest at the glint's tile, and the
  tile's fit then follows the glint, which moves through focus on its own. Frame 52: 3 tiles
  at 0.060 px without GH1, 5 tiles at 0.511 with it; with glints excluded, 3 tiles at 0.060
  in both arms. Frames 53, 59, 78, 84 and 86 read the same to three decimals in both arms once
  glints are excluded; per-frame median change 0.000.
- Conclusion: GH1 does not misregister; the rise was glints scored as placement. The
  plan's nearest-planes median shift is not needed and is not built.
- For specular subjects, read the check with `STREHL_PLACEMENT_CHECK_GLINTS=exclude`. The
  default stays `keep`, so earlier readings stay comparable. With glints excluded, the
  scarab under the in-focus map reads 0.08 px.
- Seen on the way: frame 14 reads 3.6 to 5.0 px rms in every arm (3 tiles; the worst tile,
  8.7 px at (3052, 812), is frame 8's). A plane the in-focus solve places badly or an
  instrument edge case; listed below as open.

### Item 4. GR1: restoration carries glints around the filter (built; default)

`STREHL_RESTORE_GLINTS` (`merge_cmd/optical-restore.rs`; default `carry` since this round,
`guard` the old behaviour). Per channel in the square-root domain the samples split at the
root of `k` times the local body level, the body level being the channel's median over
32 px blocks, then the largest of each 3 x 3 neighbourhood, interpolated. The capped part
is filtered, the excess added back unfiltered, and the highlight guard goes. `k` is
`STREHL_RESTORE_GLINTS_CAP`, default 4. Unit test: with nothing over the cap the split is
the identity; a glint is carried only where it exceeds the cap; the parts add back exactly.

Scarab and wing, later renders, in-focus map, against restoration off
(`analysis/next/gr1.sh`, `gs1.sh`, `grgate.py`; `results/next-gr1.txt`). MEASURED.
Glint cores are green at 16 or more times the local body level. The annulus is 3 to 8 px
outside the cores. Detail is band-pass (DoG 0.7 to 2 px) energy over the subject more
than 40 px from any core.

| Scarab | Guard (old) | Carry, cap 8 | **Carry, cap 4** | Carry, cap 2.5 |
| --- | --- | --- | --- | --- |
| Annulus mean / unrestored (gate at least 0.97) | 1.012 | 1.112 | **1.110** | 1.088 |
| Annulus samples darkened below half the unrestored | 20.0 % | 20.1 % | **13.5 %** | 8.7 % |
| Glint cores, median change | 37.5 % | 20.6 % | **7.4 %** | 3.2 % |
| Detail far from glints / unrestored | 2.10 | 3.47 | **2.80** | 2.18 |
| Samples carried (G) | | 0.43 % | **1.15 %** | 2.08 % |

- The guard is the larger loss: it kept restoration off within about ten photosites of
  every pinned sample (5.7 % of the scarab's frame, 1.5 % of the wing's), and those are the
  brightest, most detailed places. On the wing it was the whole of restoration's measured
  gain far from glints: 1.004 under the guard, 1.231 with carry (cap 8). The two outputs
  differ only in the guard's discs (`diffwhere.py`, `outputs/next/diff-wing-guard-carry.png`).
- Cap 4 was chosen on these readings and on native crops (`outputs/next/gr1c4-*.png`,
  `gr1-zoom-margin.png`): yellow ridges beside glints come out sharper than under the guard,
  with no dark rings. Cap 8 darkens as many samples beside glints as the guard; cap 2.5
  leaves bright body texture unrestored.
- The black pits beside small cyan glints on the tibia (`gr1-zoom-tibia-caps.png`) are
  already in the unrestored render: the merge makes them, not restoration (GS's job).
- The noise budget line and the filter design do not change (identical strength lines).
  The scarab's cutoff is still another stack's stored fit (36 of 200 tiles usable, as
  before); GR1 does not change which tiles measure the response.
- Cost: the split adds 60 to 130 ms per channel (restore trace, 370 to 415 ms guard against
  422 to 493 ms carry): about 0.2 to 0.3 s per render. Rule 51 round below.

### Item 5. GH2's premise does not hold; GH3 warns

**GH2 not built (MEASURED).** The plan derived a noise ring of about 16 times the base's
around glints, from the window replacement. Measured on one plane alone
(`STREHL_FRAME_PARITY=80-80`, restoration off, fusion on against
`STREHL_HIGHLIGHT_FUSION=off`; `analysis/next/ring1.py`, `results/next-gh2-ring.txt`):
ratio 80.3, 22 601 sites replaced, 4 290 with a pinned sample in their footprint. Within
8 px of the pinned plateau (3 204 px, the plateau 279 px) the fused-minus-base difference
has a high-pass MAD of 0.0107 at a level of 0.174, against the base arm's own high-pass of
0.0266 there (texture included, so an upper bound on its noise). The added noise is at most
about 0.4 of the base's, about 8 % in quadrature, not 16 times: the ring sits at about a
fifth of white, where the companion's shot noise is small beside the base's. GH2 would
replace a window that costs little. A whole-stack comparison (`ring.py`) could not separate
noise from the glint's own edge and is kept only as a record of that.

Seen on the way, unexplained: with fusion off, 5.8 M dark-ground pixels of that one-plane
render differ by about 1.7 % of their level (3e-5 absolute). Small, far from any glint.

**GH3: a warning, and a switch.** `ceiling_factor` (`highlight-fusion.rs`) raises the develop
ceiling for the whole picture by the smallest fused ratio. Under GH1 a plane is left on the
base exposure only when its ratio is refused, and then its pins would not be neutralised.
The log now says so whenever that happens. `STREHL_HIGHLIGHT_CEILING=guarded` keeps the
ceiling at the base pin in that case. Nothing changes otherwise: the default is
byte-identical, and on the scarab (182 of 182 fused) and the wing (216 of 216) neither
fires. A per-pixel ceiling needs the gather to mark an unfused plane's pinned sites. It is
not built: no stack in hand exercises it.

### Item 3. GS1 built; GS2 on it still fails (MEASURED)

`STREHL_FUSION=surface` (`merge_cmd/surface-depth.rs`, fed in the depth pre-pass; the prior
in `pyramid-depth-guide.rs` gains a per-cell uncertainty `u`, `exp(-j^2 / 2 (a^2 + u^2))`,
bit-identical to `prior` at `u = 0`, unit test `uncertainty_relaxes_the_prior`).

The map works as follows:
- **Capped contrast.** Each frame's luma is capped at 8 x its subject median, so a glint
  cannot make the peak. The cell's two-band energy is divided by its mean squared plus the
  model's noise energy.
- **Candidates.** Each cell keeps up to two maxima on a 1-2-1-smoothed curve.
- **Confidence.** A cell is confident when its peak is at least 2 x the curve's median and
  its band energy at least 4 x the noise's.
- **Regularisation.** Iterated conditional modes choose between the two candidates, with
  a truncated-linear smoothness term.
- **Fill and ground.** An unconfident cell takes the nearest confident cell's depth, with
  uncertainty 3 + 0.25 per cell. A dark unconfident cell is ground: the nearest subject
  depth with no extra uncertainty.
- **Test.** `the_surface_map_finds_both_surfaces_and_labels_the_ground` covers a leg over a
  wing case, a veil, a texture-free patch and a dark ground.

CPU fold, later renders, in-focus map cached, restoration at the old guard in every arm
(`analysis/next/gs1.sh`, `gs2.sh`; `gsmeas.py` on the linear masters; the gate is the
plan's).

| Scarab | p99 elytra (at least 4.0) | Haze tarsus / hind leg (not above base) | Flat noise tarsus / hind leg | Detail |
| --- | --- | --- | --- | --- |
| Base (election) | 2.29 | 0.000557 / 0.000407 | 0.000077 / 0.000060 | 0.0959 |
| `prior` (GS2 alone) | 3.23 | 0.000647 / 0.000369 | 0.000076 / 0.000064 | 0.0940 |
| `surface`, first map | 3.23 | 0.000609 / 0.000368 | 0.000078 / 0.000065 | 0.0947 |
| `surface`, noise test on peaks | 3.08 | 0.000669 / 0.000482 | 0.000075 / 0.000064 | 0.0947 |
| the same, prior capped at 3 frames | 3.44 | 0.000678 / 0.000482 | 0.000069 / 0.000064 | 0.0918 |
| `surface`, subject level from confident cells | 3.08 | 0.000669 / 0.000483 | 0.000075 / 0.000065 | 0.0947 |

Wing (no ground; the crops are the scarab's coordinates, so "tarsus" and "hind leg" are two
regions of the wing): detail far from glints 1.06 to 1.07 times the base (`grgate.py`), but
flat noise rises 3 to 28 % (gate at most +3 %).

What the maps show (`surfmap.py`, `outputs/next/surface-scarab*.png`):
- The first map's subject depth is a smooth surface: the elytra a gentle gradient, the legs
  their own depths. Its ground was speckled with peaks the noise made, at random depths and
  small uncertainty.
- The noise test removes the speckle (26 % of cells confident, against 36 %). But the
  ground label did not fire (0.1 %), so the ground fell back to the plain election at
  uncertainty up to 12 frames, and the haze beside the legs rose.
- With the subject level taken from the confident cells, 39.6 % of cells are ground: the
  darker, left half of the ground (`surface-scarab3.png`). The brighter right half is still
  filled. Every measure is the same as the previous arm, including the hind-leg crop,
  whose ground is now labelled: haze 0.000483 against the base's 0.000407.
- So the ground label is not what costs the haze. The prior itself, pulling the merge
  towards the mapped surface beside a leg, admits more of the out-of-focus light there than
  the election does (ARGUED from the unchanged readings). Three maps fail the same way. The
  next thing to try is not a better map but a different use of it (GS3/GS4 in the plan),
  and that waits for a second subject.

GS2 stays off; GS1 stays a control (`STREHL_FUSION=surface`, with
`STREHL_FUSION_PRIOR_CAP` as its knob). GR3 (after GS2) is not started.

### GT3's matrix check (survey Q44): the daylight matrix is a small part (MEASURED)

The decoder offers the A7CR two characterisations, illuminant A and D65 (printed from
frame 1 of the scarab by a one-off example, since deleted). The render takes D65. The
as-shot white (R 1.7842, B 2.5732) is halogen, about 3400 K.

`analysis/next/q44.py` takes the scarab's linear master (D65 matrix), returns it to camera
RGB, and re-renders it through the two matrices interpolated to the as-shot white in inverse
colour temperature, the DNG specification's method. They meet at 3390 K, weight of A 0.719.

| Elytra crop (4600, 2700, 900 x 600) | D65 (as rendered) | Interpolated | A alone |
| --- | --- | --- | --- |
| Blue samples below zero | 40.5 % | 35.6 % | 33.9 % |
| Brighter half with any channel below zero | 58.6 % | 52.4 % | 50.3 % |
| Hue of the brightest 1 % | 60.0 deg | 47.3 deg | 43.5 deg |

- About an eighth of the out-of-gamut blue is the matrix. The rest is colour outside sRGB,
  so the soft knee and wide-gamut export (GT3) are still needed.
- The hue of the glints turns by 13 degrees, a visible change. Which is closer needs a
  colour target under the rig's lamps (the by-hand path).
- Built as a control, off: `STREHL_COLOUR_MATRIX=interpolate` (`strehl-raw`
  `Frame::interpolated_matrix`, chosen inside `xyz_to_cam_rgb_with_source`, so every render
  path takes it). The source line in the log names both matrices, the temperature and the
  weight. Unit test `the_matrices_interpolate_to_the_as_shot_white` reproduces 3390 K and
  0.719; a daylight white takes D65 alone; off is D65 as before.

### Item 9, engine side: the checks rows' facts (GU1)

The desktop's Stack station reads `STREHL_UI_PROGRESS` lines. New facts:
- `event=alignment-census span4= ordinary_span4= score= ordinary_score= chosen=infocus|ordinary`,
  from the in-focus solve.
- `event=optical-restore` gains `tiles= planned= hot= glints=carried|guarded`.
- `event=highlights` gains `ceiling=raised|held` when some planes were fused and others
  left on the base exposure (GH3).

Unit test `the_checks_lines_are_tokens`. The desktop side (rows, parsing, controls), GT2 and
the rest of GT3 are with the Develop agent; see `gt2-gt3-gu.md` or `gt1-develop.md`.

### Item 2. GT1 in Develop (built; record `gt1-develop.md`)

Built as a measured, editable backdrop (`BackdropKey::Ground`), not baked into the master,
as the owner decided. It is seeded when a master has no sidecar, and "Measure again" sits
in the Backdrop strip. Old sidecars rewrite byte-identically. Measurement takes about 0.5 s
on the loading thread.

On the scarab's master, 68.48 % of the exported photograph is exactly 0, against the CLI's
68.39 %. No lit pixel of setae, claw or tarsus is darkened. Develop drag latency p50 is
13.3 to 13.8 ms with the key against 16.8 to 17.8 ms without. All MEASURED by the Develop
agent; details and the three open decisions are in `gt1-develop.md`.

### Items 8 and 9: GT2, GT3 and GU in the desktop (built; record `gt2-gt3-gu.md`)

Built by the Develop agent in `strehl-edit` and `strehl-ui`; all MEASURED there unless
marked. Short form:

- **GT2, a Glints dial** (0 to 1.5, absent at 1, so old sidecars are byte-identical).
  It is GR1's split ported into Develop's neighbourhood stage. 2.5 % of the scarab's pixels
  sit above the cap. In the SDR view the dial barely shows: the brightest 1 % goes 243 to
  235 at 0, because the highlight shoulder already holds glints near white. It matters
  mostly for HDR (ARGUED). The stage takes 5 to 11 ms per preview.
- **GT3, the knee.** Develop used to blend every out-of-gamut colour toward grey until its
  weakest channel was exactly 0, and its P3 and Rec.2020 exports were converted from that
  clipped sRGB. Now:
  - a hue-keeping knee (threshold 0.8, limit the picture's own 99.9th-percentile
    distance) runs before the grey blend;
  - P3 and Rec.2020 are developed in their own primaries;
  - a linear SDR TIFF is offered.
  - The plan's per-channel knee turned OKLab hue 5 to 17 degrees in a probe, so one ratio
    is used for all channels.
  - Gates on the scarab's elytra crop:
    - clipped channel codes in the exported sRGB 0.55 % (gate under 1 %; before 13.7 %);
    - hue of the brightest 1 % moved 0.23 degrees (gate 3).
    - 20 % of the crop's pixels in the P3 file are outside sRGB.
  - Cost: Exposure drag p95 +1.3 ms latency and +1.2 ms frame time. **For the owner to
    accept under rule 51.**
- **GU1 rows:** census, restoration tiles, glints carried or guarded, the ceiling warning,
  the knee's share. All parsed from the engine's lines; older engines still parse.
- **GU2 controls:** four switches in the Render settings panel:
  - in-focus alignment (off passes `ladder`);
  - fuse failing highlight groups (shown only when highlight groups were planned);
  - carry glints around restoration;
  - key the ground to black.
  The desktop always passes each switch, on or off.
- Tests: strehl-edit and strehl-ui 1846 passed, 0 failed, on the merged main tree
  (VERIFIED here).

**The engine's half of GT3 (this round, `image_out.rs`).** `STREHL_GAMUT_KNEE` (default `on`,
`off` the grey blend alone).
- The engine's toned photograph applies the same knee, `strehl_edit::GamutKnee`, before its
  grey blend.
- The limit comes from `strehl_edit::lattice_limit`, the function Develop's own limit now
  calls, over the same lattice of the developed full-resolution samples and the master's
  baseline. So a neutral Develop edit of the master draws the same picture as `result.tiff`.
  The existing test `linear_master_is_observational_and_neutral_edit_matches_legacy_pixels`
  failed with a quad-based limit and passes with this one.
- On the mosaic path only the lattice's rows are demosaiced, about one in eight on a 60 MP
  frame, and none when the knee is off.
- The log line and `event=gamut-knee share= limit=` report the knee.
- Measurement renders keep their per-channel clamp.
- Unit test `the_gamut_knee_keeps_gradation_the_grey_blend_pins`.
- Rule 51 below.

### Rule 51 for the third round's defaults (GR1, the knee)

Later renders, warp maps cached, idle host (no game; CPU load 1 to 25 % before runs). The
build is `cli-k`. "Off" is `STREHL_RESTORE_GLINTS=guard STREHL_GAMUT_KNEE=off` on the same
build. Script `analysis/next/t51.sh` plus wing CPU reruns; numbers in
`results/next-rule51.txt`. All MEASURED.

| | Off | Defaults |
| --- | --- | --- |
| Scarab, GPU fold, wall (2 runs each) | 43.4, 41.1 s | 41.2, 42.2 s |
| Wing, GPU fold, wall (2 each) | 68.7, 66.7 s | 67.0, 65.7 s |
| Scarab, CPU fold, wall | 237.0 s | 237.8 s |
| Wing, CPU fold, wall (3 each, alternating order) | 307.1, 318.6, 313.0 s | 324.1, 325.0, 293.2 s |
| Restoration, three channels summed | 1.15 to 1.85 s | 1.32 to 2.15 s |
| Knee measurement (its own timer) | none | 0.00 to 0.01 s |

- **Off is the build before.** Both outputs, `result.tiff` and the master, are pixel-identical
  to the second round's build (`cli-g`) on the scarab (`samepix.py`; VERIFIED).
- **The cost is the irreducible work.**
  - GR1's split adds 0.1 to 0.4 s per render in the restoration stage.
  - The knee's limit reads a lattice of about a million samples, and on these full-RGB
    renders that takes under 0.01 s. A mosaic render also demosaics one row in eight for
    it (ARGUED, not timed: no mosaic stack in hand).
  - The per-pixel knee is a few operations on the pixels past the threshold (53 % of the
    scarab's visible samples, 21 % of the wing's). It costs nothing measurable inside the
    develop pass.
  - No wall difference exceeds run-to-run variation. The wing's CPU fold varies by 30 s
    between runs, all of it inside the fold (decode and planning thread time), which neither
    change touches (`phases.py`).
- Nothing is added to the fold's critical path. Both run after the fold, once per render.

**The knee against Develop (VERIFIED).** Develop's own limit on the default render's master
is 2.9845; the engine logged 2.985. A temporary example opened the master with a neutral
recipe and compared it with `result.tiff` on the pixels the ground key left lit.
- With the engine's knee: 97.3 % of samples identical, p99 difference 115 codes of 65535.
- With it off: 60.7 % identical, p99 7 032 codes.
- What remains is the ground key's soft edge (linear in Develop, encoded in the engine; the
  Develop agent's decision 3) and similar small differences.
- The whole frame does not match: a neutral recipe has no ground key, which the engine's
  photograph has.

### Items 6, 7 and 10: not done

- **6, GA5:** the rig controller (10.0.0.178:8787) did not answer on 2026-12-05. The
  breathing sweep needs the owner at the rig.
- **7, GA's tile pass at capture time:** deferred by the owner's decision (cost accepted
  for now).
- **10, a second specular subject:** needs a capture.
- **GC, GL** (item 9's rig half): owner at the rig.

## Next work after the third round (tracked)

1. **Owner decisions (answered 2026-12-05).**
   - The Develop knee's cost (+1.2 ms frame time p95 on a drag): **accepted** ("yes added
     time is ok"); strength kept.
   - The Glints dial: left to the root ("i would go with what you think is best"). **Kept
     as built.** It already acts on the master before exposure and the shoulder. At 0 a glint
     comes down only to 4 x its surface, which an SDR view of this exposure still draws near
     white. Pulling it lower would make the curve fold back at the cap (halos), so SDR
     roll-off stays with Highlights and Whites. Revisit with HDR on screen.
   - Seeding for photos that already have a sidecar: **yes**. Built: the loader seeds a
     recipe that has no backdrop; `ground_key_seeded` in the recipe (omitted when false)
     keeps a removed key from returning. Nothing is written on opening. Test
     `a_first_opening_on_a_dark_ground_seeds_the_measured_key_and_writes_nothing` covers
     it. On the installed build the owner's scarab (`strehl-1796271674418-97020-0`, Exposure
     0.5) seeded in 0.30 s with 39.4 % background, and its sidecar stayed byte-identical
     (VERIFIED, offscreen Develop screenshot).
   - Saving the seed on open and the key's soft edge: unchanged (written with the first
     edit; linear in Develop).
   - Install: **yes**. Installed 2026-12-05 as `desktop-589fd3971b953348`.
2. **A second specular subject**, for every gate here. Everything above is one scarab and
   one wing.
3. **At the rig:** GA5 (the breathing sweep), GL1 (a dome), GL2 (circular polarisation),
   GC1 and GC2. Also one frame of a colour target under the lamps, to settle the matrix
   (Q44, `STREHL_COLOUR_MATRIX`).
4. **GA's tile pass at capture time** (the owner's later revisit).
5. **GS:** three maps fail the same way, with more haze beside the legs. Next is a
   different use of the map, GS3 or GS4, on the second subject.
6. **Frame 14** of the scarab reads 3.6 to 5.0 px in the placement check in every arm.
7. **The wing's CPU fold** varies by 30 s between identical runs (decode and planning
   thread time). Worth understanding before the next CPU-fold timing.

## Not built

As of the third round (2026-12-05):

- **GS3**, **GS4**; **GR3** (the mesh bisect, after GS2, which fails).
- **GH2**: its premise is refuted (item 5). **GH3**'s per-pixel ceiling: nothing in hand
  exercises it. Only the warning and the `guarded` switch are built.
- **GA5** (an independent magnification truth): rig. The follower now journals the in-focus
  survey; `strehl align` does not run the in-focus solve.
- **GA's tile pass at capture time**: deferred (owner).
- **GC**, **GL**: owner at the rig. GU3 (the capture's "specular" mark) waits for GC2.
- The nearest-planes median shift (GH1's unbuilt half): not needed (item 1).

## Checks run

- `cargo test --locked -p strehl-cli --lib infocus` (10 passed), `... tone_ground` (3),
  `... capped_tile` (1); `cargo test --locked -p strehl-core --lib pixel_shift` (13),
  `... depth_guide` (4).
- `cargo clippy --locked -p strehl-core -p strehl-cli --all-targets --no-deps`: no warning
  in a changed file. The crates do not pass `-D warnings` at HEAD (pre-existing warnings in
  strehl-core), and the example `native-cfa-develop` does not compile at HEAD (a missing
  `body` field, unrelated).
- `rustfmt --check` clean on every changed hunk; pre-existing unformatted hunks in
  `image_out.rs`, `merge_cmd.rs`, `pyramid.rs` and one in `highlight-fusion.rs` left as found.
- `python scripts/check-defaults.py`: every new switch declared; the one remaining failure
  (`STREHL_RESTORE`'s gain cap, a dark quality switch) predates this work.

Third round (2026-12-05, on the merged main tree):
- `cargo test --locked -p strehl-cli --lib`: 454 passed, 8 failed. The 8 are the known tests
  that need private harness variables (six M194g private controls, two gatefloor independent
  controls).
- `cargo test --locked -p strehl-edit -p strehl-ui`: 1846 passed, 0 failed.
- `cargo test --locked -p strehl-raw --lib`: 55 passed. `-p strehl-core --lib depth_guide`:
  5 passed.
- `cargo clippy --locked -p strehl-edit -p strehl-ui --all-targets --no-deps -- -D warnings`:
  clean.
- `cargo clippy -p strehl-cli -p strehl-raw --lib --tests`: no warning in a changed hunk.
- `cargo fmt --check` clean for strehl-edit and strehl-ui. rustfmt is clean on every changed
  hunk in strehl-cli, strehl-core and strehl-raw; pre-existing hunks are left as found.
- `scripts/check-defaults.py`: `STREHL_RESTORE_GLINTS`, `STREHL_RESTORE_GLINTS_CAP`,
  `STREHL_GAMUT_KNEE`, `STREHL_COLOUR_MATRIX`, `STREHL_HIGHLIGHT_CEILING`,
  `STREHL_PLACEMENT_CHECK_GLINTS`, `STREHL_FUSION_PRIOR_CAP` and `STREHL_FUSION=surface`
  are declared. The same single pre-existing failure remains.
