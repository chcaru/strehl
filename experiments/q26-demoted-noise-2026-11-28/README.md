# Q26 follow-up: single-exposure planes win plain ground under one noise model

The Q26 first step (`experiments/q26-demoted-members-2026-11-28/`) found that folding a
demoted group's members in (`STREHL_DEMOTED_MEMBERS=fold`) roughly halved plain-ground noise
across the whole 2026-11-28 dragonfly wing, not only near the ten demoted planes. That record
DERIVED, without a per-coefficient account, that in the default render the ten single-shot
(demoted) planes' noise wins the fold's selection on plain ground everywhere, because the
fold gates every plane against one injected noise model while a demoted plane (member 1
demosaiced) is noisier than an assembled four-shot plane. This record establishes the
mechanism with a winner diagnostic, builds a per-frame noise model behind a default-off
switch, and measures it. Ledger row: `q26-demoted-noise-2026-11-28` in
`docs/agents/milestone-ledger.md`.

## Summary

- **Mechanism confirmed (MEASURED, one stack).** In the default render, on the darkest fifth of
  the picture (178 of 888 tiles of 256 px), wherever the ensemble gate leaves a coefficient
  selecting, a demoted plane holds the largest weight at 90.5 / 96.5 / 99.1 / 98.8 % of them
  (pyramid bands 0-3), against 4.6 % for winners spread over the frames alike (10 of 216), and
  on every ground tile that selects at all. In its own noise units each demoted plane reads 2.6 (band 0) to 3.2
  (band 3) times an assembled plane on that ground; the ten demoted planes and the 206
  assembled ones do not overlap.
- **Why the ratio exceeds 2**, and where the model cannot act: the model is the single
  exposure's (luma variance and the probe's band floor), an assembled plane's green is the
  mean of two members' samples (DERIVED: half the variance before the gather), and the
  measured ratio is larger still. On this dark ground the fold's noise unit is clamped at
  1 DN^2 from band 1 on, so a per-frame model scale reaches band 0 (and coarser bands through
  pooled evidence) only.
- **Built:** `STREHL_DEMOTED_NOISE` (default off): `relative` (single exposures gated at twice
  the model's variance, assembled planes unchanged), `model` (assembled planes at half,
  single exposures at the model), `placebo:I,J,...`; the weight dump now names frames, writes
  the ensemble gate's blend and each frame's per-tile energy in noise units.
- **Default unchanged (VERIFIED):** photograph and linear master byte-identical to the
  reference build on both folds; the dump changes no byte; with the switch on, the CPU and GPU
  folds agree byte for byte in every arm.
- **Effect (MEASURED, GPU fold, one stack):** `relative` cuts ground noise power to 0.19-0.27 of
  the default (high-pass SD 0.505, the same far from any demoted plane), as much as folding the
  members in (0.511); `model` less (0.593). The placebo leaves the ground at 0.99. With the
  optical restoration off in both arms (so it cannot refit), `relative` leaves the subject's
  median signal at 1.000 and its noise at 0.99-1.03, but on the 90 tiles where a demoted plane
  is in focus it costs 1-7 % of the signal and 10-35 % of the S/N below 0.32 cycles/px
  (green): it down-weights those planes where they are the sharpest. The two
  switches do not combine as built (0.658: the folded planes' credit of one over samples per
  site is too large).

## What was built

### The diagnostic (`STREHL_PYRAMID_WEIGHT_DUMP`, existing, extended)

`crates/strehl-core/src/pyramid.rs`. The dump already wrote, per band, the frame of largest
weight (`arg`), its share of the weight (`conc`) and the participation ratio (`neff`), forcing
the CPU fold. Added, all empty and unread with the dump off (the vectors are allocated only
when `weight_dump_prefix()` is set, as `dmax` is):

- `labels` in `dims.json`: each folded frame's stack index, in the numbering `arg` uses
  (`BandMerge::label_next_frame`, called by the CPU fold before each add; appended by
  `absorb`). Under half-stacks and chunks `arg` numbers frames in absorption order (round 2's
  R5 decoded it by hand); `labels` makes it exact, or `null` when a fold did not label every
  frame.
- `-b<k>-blend.f32`: the ensemble gate's blend per coefficient (1 keeps the selection, 0 the
  plain mean), so a winner can be counted only where the render selects.
- `-b<k>-ztile.f32` for bands 0-3: each frame's mean band energy in its own noise units (the
  ensemble gate's `z = e / max(beta v, 1)`) over tiles of 128 level-0 coefficients (halved per
  band), one row per frame.

`winners.py` reads a dump with the render's linear master: ground and subject are the darkest
and brightest fifths of 256 px tiles (the harness's and `ground-noise.py`'s choice), mapped
proportionally onto each band's grid.

### The switch (`STREHL_DEMOTED_NOISE`, default off)

`crates/strehl-cli/src/demoted-noise.rs` (new); `NoiseModel::with_variance_scale`
(`crates/strehl-core/src/noise.rs`, gain times the scale, read noise in electrons over its
square root, as `with_added_variance` does for compacted stacks). Per frame, the fold derives
that frame's model from the stack's one model, and both the CPU preparation
(`prepare_frame_into`: `luma_variance` and the highlight-fusion variance) and the GPU fold
(`gpu_finish`: the `GreenNoise` the device computes variance from) use it. Whether a frame was
assembled is what its gather had: `WarpScratch::assembled` (CPU), `GpuStarted::Ready.assembled`
(GPU). `StackGroups::fold_demoted` records a folded demoted plane's samples per site.

- `off` (unset, empty, `0`): `frame_model` returns `None`; the stack's model reference is used
  exactly as before.
- `relative`: single exposures (demoted member 1, single-shot and incomplete planes) at 2 x the
  model's variance, assembled planes at the model, folded demoted planes at 2 / samples per
  site.
- `model`: the same ratios one factor lower: assembled planes at 0.5, single exposures at 1.
- `placebo:I,J,...`: the listed frames at 2, every other at the model.
- Nothing changes on a render that does not assemble four-shot groups
  (`pixel_shift_cmd::assembly_requested`).

The factor 2 is DERIVED (`pixel_shift::assemble` averages two members' greens per site; the
probe's band floor is a single exposure's gather for every frame), not fitted to this stack.

## Evidence

Builds, release, `STREHL_BUILD_ID=q26n-identity` for both: reference from `680f52502`
(sha256 `8f80d456...9773`, a detached worktree and its own target directory); new from
`680f52502` plus this change (`a8bf502e...79f5`; `demoted-noise.rs` was run through rustfmt
after this build, a formatting-only change). Engine `strehl-cli` depends on neither
`strehl-ui` nor the vendored egui another agent was editing (`cargo tree`). Host: RTX 5090
(GPU fold `auto`), 32 execution threads, 16 decoders. The owner was using the PC: the harness
sampled 14-29 % machine load before renders. **No timing here is evidence.**

Stack `D:\StrehlCaptures\stack-1795860804269-14989` (216 planes, 10 demoted: 7, 23, 26, 27,
74, 78, 134 for local disagreement, 76, 80, 92 for a slipped shot). Every render wrote under
`C:\strehl-scratch\q26n` with its own `STREHL_CACHE_DIR` (the stack path solves its map into
the cache; `STREHL_WARPMAP` names an existing sidecar and was not used). The capture folder's
listing and times were the same before and after.

### Unit tests (VERIFIED)

`cargo test --locked -p strehl-core --lib`: 837 passed, 0 failed, 6 ignored.
`cargo test --locked -p strehl-cli --lib`: 376 passed, 8 failed, 21 ignored; the 8 are the
known fixture-dependent M194g private controls and native-green-probe / parallel-writeback
independent controls ("root provides a fresh output directory", "bridge required
STREHL_DEFECT=off"), none in a module this change touches.

- `pyramid::tests::the_weight_dump_names_the_noisier_frames_that_win_plain_ground` (the
  diagnostic's failing input): 40 planes of flat ground gated against one model, 36 at half
  its variance and 4 at all of it, folded in two parts absorbed out of order. The dump reads
  the four at 1.002 against 0.504 in noise units and names them the winners of 0.971 of the
  selected coefficients. The null (every plane alike) gives them 0.064; the model change (each
  plane gated at its own noise) 0.068.
- `the_weight_dump_changes_no_pixel_and_writes_its_labels`: on/off bit-identical, labels in
  absorbed order, `null` for an unlabelled frame. `z_tile_means_average_each_tile_in_noise_units`.
- `noise::...::a_variance_scale_scales_every_level_both_ways` (0.5, 2, 1.25; luma included; 1 is
  the model bit for bit) and `a_variance_scale_of_zero_is_refused`.
- `demoted_noise::tests` (5): parsing with failing inputs (`on`, `Model`, `placebo:`,
  `placebo:3,x`, `placebo:-1`); off and non-assembling renders change nothing; the ratios per
  kind and mode; the placebo touches only its frames; the scale reaches `luma_variance` (an
  unscaled model fails the check).

Clippy (`-p strehl-core -p strehl-cli --lib --tests --no-deps`): no finding in the changed
lines. rustfmt: `demoted-noise.rs` formatted; `align_cmd.rs` and `pixel-shift-cmd.rs` were
clean and still are; `pyramid.rs`, `noise.rs`, `merge_cmd.rs`, `lib.rs` were not clean before
and were not formatted. `scripts/check-defaults.py` (on `34c3df1ca` plus this change): 0 undeclared; it fails only on
the quality switch `STREHL_RESTORE`, as before.

### Default path byte-identical (VERIFIED)

`python ../q26-demoted-members-2026-11-28/render-one.py CLI STACK OUT LABEL [STREHL_GPU_FOLD=off]`
(the harness's command and environment, fresh cache per render):

| Render | Photograph sha256 | Linear master sha256 |
| --- | --- | --- |
| reference, GPU fold | `ec91cc88...3203` | `1ea84c2f...6975` |
| new, GPU fold | `ec91cc88...3203` | `1ea84c2f...6975` |
| reference, CPU fold | `ec91cc88...3203` | `1ea84c2f...6975` |
| new, CPU fold | `ec91cc88...3203` | `1ea84c2f...6975` |
| new, weight dump on (CPU fold) | `ec91cc88...3203` | `1ea84c2f...6975` |
| new, `STREHL_DEPTH_MAP=on` | | `1ea84c2f...6975` |

The master is the Q26 record's default master. Every harness run's default arm reproduced it.
The dump's non-perturbation is the fifth row. Switch on, the switch works in both folds: each
arm's dump render (CPU fold) equals its GPU render byte for byte, photograph and master
(`relative`: `2ae0f21e...d65d` / `69b163ef...20e2`, the harness's `gpu-switch`; `model`:
`d760f836...7473` / `1efcb546...4db6`; placebo: `f6643957...3bb5` / `11da61d7...9ae6`, these two
by `render-one.py` on the GPU fold; members `fold`: master `542f54b9...e964`).

### The mechanism (MEASURED, default render, weight dump)

`python winners.py PREFIX MASTER 7,23,26,27,74,76,78,80,92,134` on the default render's dump
(`results/winners-default.json`). Ground: 178 tiles; null share 10 / 216 = 0.046.

| Band | Ground selecting | Demoted win (selecting) | Winner's weight share | n_eff | Ground tiles demoted win > half | Subject: demoted win | Ground z demoted / assembled |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 10.5 % | 0.905 | 1.00 | 1.0 | 1.00 | 0.112 | 0.706 / 0.271 = 2.61 |
| 1 | 70.1 % | 0.965 | 0.89 | 1.2 | 1.00 | 0.096 | 0.235 / 0.078 = 3.02 |
| 2 | 89.8 % | 0.991 | 0.48 | 3.2 | 1.00 | 0.083 | 0.052 / 0.016 = 3.19 |
| 3 | 99.6 % | 0.988 | 0.27 | 6.4 | 1.00 | 0.070 | 0.013 / 0.004 = 3.23 |

Per frame (z on ground, band 0): the ten demoted planes 0.695-0.712, the assembled planes
0.265-0.279 (5th-95th percentile). The positive control on real data: with the members folded
in (`STREHL_DEMOTED_MEMBERS=fold`, `winners-fold.json`) the same planes read 0.71-0.93 of an
assembled plane and win 0.067 / 0.046 / 0.013 of selecting ground at bands 1-3 (band 0: 0.398
of the 1.8 % still selecting). The instrument moves when their noise does; the placebo planes'
z halves at band 0 under the placebo (0.497 of an assembled plane) as the switch says it should.

So the record's derivation holds, with two corrections:

1. The ratio is not 2. The probe measures every frame's band floor through a single exposure's
   gather, and an assembled plane's gather (measured greens, no Malvar) leaves less band
   energy than the analytic half (MEASURED ratio 2.6-3.2). The demoted planes sit at 0.7 of
   the model at band 0, the assembled at 0.27: on this dark ground both carry less than the
   model says (ARGUED from z below 1; not separated from the probe's floor).
2. The fold's noise unit is clamped at 1 DN^2 (`unit(v) = (beta v).max(1.0)` in
   `fused_pooled_level`, `floor.max(1.0)` in `select_weight`), and on this ground `beta_k v`
   is under 1 DN^2 from band 1 on (DERIVED from the code; MEASURED: the z ratios at bands 1-3
   are identical, to the digit, with the model scaled in either direction). There the weights
   follow raw energy whatever the model says, and the noisiest frames win.

### The switch (MEASURED, GPU fold, one stack)

`python scripts/second-subject.py STACK --switch NAME=VALUE --out DIR --fold gpu --cli NEW --keep`
(`results/harness-*.md|json`; `python tables.py ARM` prints these tables). The flat-ground
control passed in every band and channel of every arm. Medians over tiles of switch/default
power, R / G / B:

| Arm | Ground noise, 0.03-0.08 .. 0.32-0.45 cycles/px (G) | Subject noise (G) | Subject signal (G) | Finest-band subject S/N R, G, B (default 6.47, 6.47, 6.54) |
| --- | --- | --- | --- | --- |
| `relative` | 0.215 0.271 0.248 0.227 0.220 | 1.046 1.052 1.063 1.046 0.963 | 0.992 0.988 0.973 0.956 0.936 | 6.59, 6.11, 6.32 |
| `model` | 0.293 0.426 0.435 0.410 0.387 | 1.151 1.129 1.113 1.079 0.981 | 0.996 0.992 0.976 0.958 0.934 | 6.39, 6.09, 6.25 |
| placebo | 0.991 0.986 0.992 0.997 0.991 | 1.094 1.134 1.119 1.098 1.046 | 0.987 0.988 0.994 0.999 1.007 | 6.17, 5.99, 6.19 |
| members `fold` | 0.109 0.227 0.276 0.280 0.309 | 0.889 0.946 1.060 1.124 1.193 | 1.030 1.057 1.070 1.082 1.125 | 6.20, 6.09, 6.28 |
| `fold` + `relative` | 0.154 0.355 0.491 0.534 0.475 | 0.936 1.040 1.275 1.475 1.340 | 0.993 1.031 1.047 1.063 1.014 | 4.79, 3.97, 4.03 |

Red and blue follow green on the ground (`relative`: 0.19-0.25 red, 0.19-0.21 blue). The
`fold` row reproduces the Q26 record's table to the digit.

`ground-noise.py` (the Q26 record's; high-pass SD of the darkest fifth of 256 px tiles,
switch/default, median; the like quantity the half-stacks' `(odd - even) / 2`; `far`: the 137
ground tiles 6 or more planes from any demoted plane by the depth map of a default render with
`STREHL_DEPTH_MAP=on`), `results/ground-*.json`:

| Arm | High-pass SD | Far | Half difference | Far |
| --- | --- | --- | --- | --- |
| `relative` | 0.505 | 0.505 | 0.492 | 0.492 |
| `model` | 0.593 | 0.594 | 0.631 | 0.631 |
| placebo | 0.992 | 0.992 | 0.997 | 0.996 |
| members `fold` | 0.511 | 0.511 | 0.506 | 0.506 |
| `fold` + `relative` | 0.658 | 0.660 | 0.658 | 0.659 |

What the dump says each arm did (`winners-*.json`, ground, bands 0-3):

- `relative`: demoted z at band 0 halves to 0.353 (1.30 x assembled); demoted planes win 0.363
  of the 1.7 % still selecting at band 0, 0.014 at band 1, 0.219 at band 2, and at band 3
  still 0.924, but with the weight spread (winner's share 0.14, n_eff 22, against 0.27 and 6.4).
  On the subject they now win 0.1-0.5 % (default 7-11 %).
- `model`: the assembled planes' z doubles to 0.541 (the scale reaches the gate as built);
  demoted planes win 0.334 / 0.121 / 0.444 / 0.912. A gate at half the floor for every
  assembled plane selects more noise on the subject (subject noise +8-15 % below 0.32
  cycles/px).
- placebo (`placebo:3,28,33,101,108,109,126,173,197,209`, drawn with
  `random.Random(20261128).sample` from the 206 assembled planes): the demoted planes win the
  ground exactly as in the default; the ten placebo planes win nothing on the ground before or
  after and lose the subject (0.01-0.2 % of it). Ground noise 0.99: **the ground effect is
  caused by the demoted planes' noise, not by down-weighting any ten planes.** The placebo does
  move the subject (noise +5-13 %, S/N -5 to -7 %): taking ten planes out of the subject's
  election moves the halves apart, so subject changes of that size are not attributable to
  either switch.

### Without the restoration's refit (MEASURED)

The optical restoration refits on each render (`relative`: target 0.55 -> 0.54 px, R kernel
radius 21 -> 25, designed rise 1.68 -> 1.65), so the subject columns above mix the fold's
change with a global one. The harness strips `STREHL_*` from its environment, so the six
renders were made with `render-one.py` and `STREHL_OPTICAL_RESTORE=off` in both arms (plus
`STREHL_FRAME_PARITY` for the halves) and scored by the harness (`--reuse`;
`run-norestore.sh`, `results/harness-relative-norestore.*`):

| Band, cycles/px | Ground noise R/G/B | Subject noise R/G/B | Subject signal R/G/B |
| --- | --- | --- | --- |
| 0.03-0.08 | 0.190 / 0.218 / 0.195 | 1.001 / 1.023 / 1.030 | 1.000 / 1.000 / 1.000 |
| 0.08-0.16 | 0.199 / 0.273 / 0.203 | 0.990 / 1.008 / 1.009 | 1.000 / 1.000 / 1.000 |
| 0.16-0.24 | 0.211 / 0.257 / 0.186 | 0.992 / 1.003 / 1.003 | 1.000 / 1.000 / 1.000 |
| 0.24-0.32 | 0.251 / 0.241 / 0.199 | 0.996 / 0.999 / 1.000 | 1.000 / 1.000 / 1.000 |
| 0.32-0.45 | 0.285 / 0.269 / 0.264 | 0.988 / 0.997 / 0.995 | 1.000 / 1.000 / 1.000 |

Flat-ground control passed; finest-band subject S/N 3.86 -> 4.04, 4.46 -> 4.43, 4.50 -> 4.58;
ground high-pass SD 0.530 (far 0.531), half difference 0.522. The median subject tile does not
move. Where the demoted planes are in focus it does: the Q26 record's `demoted-tiles.py` (the
harness's instrument on the 90 tiles whose median in-focus index is within one plane of a
demoted plane, against the 555 tiles 6 or more planes away; depth map from the default
render; `results/demoted-tiles-relative-norestore.json`), green, switch/default:

| Band, cycles/px | Demoted tiles: noise, signal, S/N default -> switch | Far tiles: noise, signal |
| --- | --- | --- |
| 0.03-0.08 | 1.057, 0.987, 234.6 -> 151.9 | 0.966, 1.000 |
| 0.08-0.16 | 1.128, 0.965, 47.7 -> 32.5 | 0.975, 1.000 |
| 0.16-0.24 | 1.034, 0.927, 12.8 -> 10.0 | 0.977, 1.000 |
| 0.24-0.32 | 0.985, 0.949, 4.78 -> 4.32 | 0.971, 1.000 |
| 0.32-0.45 | 0.879, 1.003, 1.20 -> 1.51 | 0.966, 1.000 |

Red and blue agree (demoted-tile S/N 199 -> 111 and 198 -> 139 at 0.03-0.08). Gated at twice
the model, a demoted plane loses its own in-focus tiles to slightly defocused assembled
neighbours (weights go as the eighth power of the excess over the floor in the fine bands), so
those tiles lose 1-7 % of their signal below 0.32 cycles/px and gain noise; only the finest band, where the
demoted plane's own noise dominated, gains. With the restoration on the same instrument reads
S/N 35.2 -> 21.7 and 11.7 -> 7.6 at 0.08-0.24 cycles/px (`demoted-tiles-relative.json`). This
is the cost `STREHL_DEMOTED_MEMBERS=fold` does not have: it adds light on those planes instead
of taking weight from them (the Q26 record: +4-10 % finest-band S/N there).

Native crops (`crops.py`, 384 px, the photographs, same transform): plain ground at x 4608,
y 1024 at 8x display gain shows the default's scattered coloured specks, fewer under
`relative`; the highest-energy subject tile (x 6912, y 1536) looks the same by eye (UNVERIFIED
beyond that inspection).

### Do the two switches combine?

No, as built. Folded in, a demoted plane reads 0.71-0.93 of an assembled plane (MEASURED,
above), but `relative` credits it with one over its samples per site (2 / 3.98 of the model),
so in its own noise units it reads about 1.4-1.9 x an assembled plane and wins again: ground
0.658, subject S/N 6.47 -> 3.97. The credit was ARGUED (members' Malvar estimates as
independent samples) and the measurement refutes it. Either switch alone brings the ground to
about half. `fold` also adds light on the demoted planes' own subject tiles (the Q26 record);
`relative` costs nothing to compute. A combination should gate a folded plane at its measured
noise, which is the probe's job (below), not a constant fitted to this stack.

## Limits

- One subject, one stack, dark plain ground. Every quality number above is from it.
- The factor 2 under-states the measured ratio (2.6-3.2), so under `relative` the demoted
  planes keep a residual edge at band 0 (1.3 x) and win band 3 on raw energy, at a lower weight.
- The 1 DN^2 clamp, not the model, decides the dark ground's coarse bands for every stack, with
  or without demoted planes; untouched here.
- `relative` takes weight from a demoted plane where it is the sharpest frame (above): a
  ground fix with a local detail cost, unlike folding the members in.
- The CPU fold was compared byte for byte on the full render of each arm, not run through the
  harness's halves.
- Highlight fusion: a fused site's variance is computed from the frame's scaled model, so a
  demoted base frame with an assembled companion (or the reverse) mis-states the companion's
  noise by the factor; highlights are bright and not on this ground.
- Author-run, not independently reviewed.

## What it would take to ship

1. Measure, not assume, each kind's band floor: run the gate-floor probe through an assembled
   group's gather (four white-noise members) for assembled planes and through the folded
   mosaic for folded ones, so the fold's one model carries each plane's transfer per band (the
   BUILD-GATE principle). That would also make the combination with `STREHL_DEMOTED_MEMBERS`
   right. Then decide `relative` against `model` on the gate's calibration.
2. A second subject with plain ground, and one with demoted planes inside the subject.
3. Rule 51 timings, owed (held: the owner was using the PC). Off, the switch is one
   `OnceLock` read per frame. On, it adds one `NoiseModel` clone per frame on the preparing
   thread; no extra file, decode or device work. Time both folds on a typical stack and this
   one, switch off and on, with `STREHL_FOLD_TRACE=1`.
4. The owner's decision, given the cost on the demoted planes' own tiles; where a demoted
   group's members can be placed, folding them in removes the same ground noise without it.

## Files

`winners.py` (the dump read), `tables.py` (harness tables), `crops.py`, `run-norestore.sh`
(the restoration-off pair); the Q26 record's `render-one.py`, `ground-noise.py` and
`demoted-tiles.py` were used as they are. `results/`: `harness-*.md|json`, `demoted-tiles-*.json`,
`ground-*.json`, `winners-*.json` (`winners-placebo-frames.json` counts the placebo planes as
the "demoted" set), `dump-default-dims.json`, the identity and switch logs. Renders, TIFFs,
dumps, caches, the reference worktree and both target directories were deleted.
