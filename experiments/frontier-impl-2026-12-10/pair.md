# Lane pair: the rendered equal-time pair (1 s at step 9 against 3.2 s at step 20)

A measurement lane: no product code changed. Scripts, logs and result files are in [pair/](pair/): `scripts/`,
`results/`, and the native crops in `crops/`. Worktree `C:\strehl-scratch\impl\wt\pair`, branch `impl/pair`.

## The answer

On this subject, at equal capture time, **the 3.2 s arm makes the cleaner picture and keeps as much detail, except that
the shipped restoration sharpens only the 1 s arm.**

- **Noise** (dark and smooth tiles, matched tone): the 3.2 s arm carries **0.33 to 0.36** of the 1 s arm's noise power
  in the 0.15 to 0.35 cycles/px rings. That is 0.58 to 0.60 in amplitude. The null reads 1.00 to 1.03 there. The light
  alone accounts for 0.70 to 0.73 of it (first shots only). The rest comes from today's four-shot handling at 1 s: 7 to
  10 of 32 planes fall back to one shot, and none do at 3.2 s. MEASURED.
- **Detail**, rings 0.15 to 0.35 cycles/px:
  - As shipped, the 3.2 s arm has **0.89 to 0.91** of the 1 s arm's amplitude. That fails the 0.97 line. The cause is
    one difference: the optical restoration runs on every 1 s render and is refused on every 3.2 s render ("1 usable
    in-focus tile ... 6 near clipping; at least 8 are needed").
  - With the restoration off on both arms, the 3.2 s arm has **1.02 to 1.03** (B7) and 0.96 to 0.98 (B2, against a
    session-gap null of 0.94 to 0.95).
  - With first shots only, it has 1.00 to 1.03.

  MEASURED.
- **Depth coverage:** I found no softness between the coarse arm's planes. On tiles 5 to 10 lens units from the
  nearest 3.2 s plane, the coarse arm's amplitude over the 1 s arm's is the same as on tiles 0 to 5 units away. The
  ratio of those two is 0.99 to 1.01, and the 95 % lower bound is 0.98 in the first two rings, in all three kinds of
  render. My own through-focus widths predicted 0.965. MEASURED (the bound); the prediction is DERIVED.
- **The replicate** (B2 against B1, the first session) tells the same story, number for number. **The longer arm**
  (3.2 s at step 14, 1.45 times the time) lowers the noise by about another fifth. It adds no detail over step 20.

- **The exact assembly** (off by default) does not change the winner. It does change the margin. All four renders are
  unrestored, and nearly every 1 s group assembles, so the noise ratio rises to **0.72 to 0.77**, which is about the
  light. Detail stays equal (1.02). Most of the long arm's noise advantage as shipped therefore comes from today's 1 s
  four-shot fallbacks, not from the exposure.

So the pair can decide noise by a wide margin. It can decide detail at about the 5 % level. That covers the
restoration's 9 to 11 % and the 2 to 3 % either way without it, but not a difference under about 4 %. It cannot see
any depth loss larger than 2 %.

## Inputs and identities

| Tag | Folder (`C:\strehl-scratch\impl\rig\caps\`) | Shutter, step | Planes / RAWs | Captured | Capture time |
| --- | --- | --- | --- | --- | --- |
| B1 | `stack-1796946742382-8919` | 1 s, 9 | 32 / 128 | 15:58-16:04 (session 1) | 340.5 s (host slowed) |
| B2 | `stack-1796947486220-8919` | 3.2 s, 20 | 15 / 60 | 16:04-16:08 (session 1) | 239.0 s |
| B3 | `stack-1796950545381-8919` | 3.2 s, 14 | 21 / 84 | 16:55-17:01 (session 1) | 333.2 s |
| B4 | `stack-1796951535639-8919` | 3.2 s, 14 | 21 / 84 | 17:20-17:26 (session 2) | 333.2 s |
| B5 | `stack-1796952361956-8919` | 1 s, 9 | 32 / 128 | 17:26-17:30 (session 2) | 229.4 s |
| B6 | `stack-1796952647213-8919` | 1 s, 9 | 32 / 128 | 17:30-17:35 (session 2) | 229.4 s |
| B7 | `stack-1796952883206-8919` | 3.2 s, 20 | 15 / 60 | 17:34-17:39 (session 2) | 238.1 s |

All are f/8, ISO 100, 56220..56500, with no highlight ladder. Times are from the rig record. Folder sizes and file
counts were the same before and after every render (`caps-before.txt`, checked at the end). Nothing was written into a
capture folder.

- **Build:** worktree head `71a2ada52`; `strehl 0.1.0-alpha.6 (71a2ada529cd)`; `strehl.exe` SHA-256
  `c9a073531f88bc19...` (`results/build.log`).
  - Command: `cargo build --release --locked -p strehl-cli` with `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0` and NASM
    on `PATH`.
  - Exit 0. "Compiling strehl-*" was seen for 7 crates.
- **Renders:** `scripts/render.py`, one per capture and arm, through the GPU queue (tickets `...-pair.txt`; the lock
  was held for one render at a time). The environment is the desktop's own for a four-shot capture with every
  `RenderSettings` field at its default. I read `jobs.rs` (`render_command`, `configure_render_environment`,
  `RenderSettings::default`) to get it:
  - `STREHL_GPU_FOLD=auto`, `STREHL_TEMPORAL_ENERGY=off`, `STREHL_DEPTH_MAP=on`, `STREHL_ALIGN_TILES=infocus`;
  - `STREHL_HIGHLIGHT_SHIFT=fallback`, `STREHL_TONE_GROUND=key`, `STREHL_GROUND_REGION=robust`;
  - `STREHL_PIXEL_SHIFT=remosaic`, `STREHL_PIXEL_SHIFT_ASSEMBLY=refused`, `STREHL_RESTORE_GLINTS=carry`;
  - `stack <capture> --merge pyramid --srgb --out ... --linear-master ...`.

  Each render had a fresh, private `STREHL_CACHE_DIR`, where the warp map, the group journal and the cutoff store were
  written; it was deleted afterwards. A desktop that shares its cache across renders could restore differently.
  Arms: `-nr` = `STREHL_OPTICAL_RESTORE=off`; `-m1` = `STREHL_PIXEL_SHIFT=member1` (first shots only; the restoration
  is off in that mode); `-ex` = `STREHL_PIXEL_SHIFT_ASSEMBLY=exact`. All renders were on the GPU fold. The CPU fold was
  not rendered: the lanes before me showed both folds give identical bytes, and this lane takes no timings.
- **Reproduction** (VERIFIED, consistency only): these masters are byte-identical to the p4b reviewer's renders of the
  same captures at an older head: B5 `5b975253...`, B6 `4fda7045...`, B5-nr `22ce54cb...`, B6-nr `c1c660e7...`,
  B5-ex `25f17ea1...`. Every master's SHA-256 and exit code is in `results/summary.json`.

What each render did with its groups and its restoration (`results/summary.json`):

| Render | Assembled / rebuilt / one shot | Restoration |
| --- | --- | --- |
| B5 | 4 / 18 / 10 | ON; R cutoff 0.510 |
| B6 | 5 / 20 / 7 | ON; R cutoff 0.428 |
| B1 | 8 / 15 / 9 | ON; R cutoff 0.457 |
| B7 | 10 / 5 / 0 | **NOT APPLIED**: 1 usable in-focus tile of 7 planned, 6 near clipping |
| B2 | 5 / 10 / 0 | **NOT APPLIED**: 1 usable of 5 planned, 4 near clipping |
| B3, B4 | 9 / 12 / 0 each | NOT APPLIED |
| `-ex` (exact) | B1 32 / 0 / 0, B5 31 / 1 / 0, B6 31 / 0 / 1, B7 15 / 0 / 0, B2 14 / 1 / 0 | applied to B6-ex only |
| `-m1` | all one shot | off |

## What was run, in order

1. `sh scripts/reduce_all.sh` reduced B1 to B7 for the fold-free unit (the audit's `measure_stack.py`, 6 workers).
   Exit 0 for each stack. The run was stopped by me at its first `dense-f8` chunk; see control (c). That partial output
   was deleted.
2. `sh scripts/queue.sh def m1`, then `sh scripts/queue.sh nr step exact`: 27 renders, each exit 0
   (`results/queue1.log`, `queue2.log`, `summary.json`).
3. `python photons.py` gave the fold-free controls, null and pair (`results/photons.log`).
4. `python masters.py select B5 B5 B6 B7 B2 B1` chose the tiles once, before any ratio was computed. Then
   `masters.py extract <tags>`, and `masters.py measure` (`results/measure1.log`, `measure2.log`, `measure3.log`).
5. `python depthtiles.py` on the default, `-nr` and `-m1` renders gave the depth readings (`results/depth-*.log`).
6. `python places.py`, then `python crops.py` for each place, gave the crops.

**Tiles** (`results/tiles.json`, `select.log`). They are 256 px on B5's grid. Every other render is mapped onto that
grid by a robust affine fit of per-tile shifts: residuals 0.29 to 0.45 px rms over 82 to 126 tiles. Each pair is then
registered once more per tile, sub-pixel. Every render is divided per channel by its exposure scale against B5: 3.17
to 3.22 for the 3.2 s stacks and 1.006 to 1.019 for B1. So all powers are at matched tone in 1 s units. The classes
were chosen on the mean of the five default renders (B5, B6, B7, B2, B1):

- **subject:** 655 tiles above 0.08 of the 99th-percentile level;
- **dark:** the darkest third (218);
- **smooth:** the lowest third of shared detail (218). Shared detail is the cross power of arm A's mean with arm B's
  mean at 0.15 to 0.35 cycles/px, which favours neither arm;
- **textured:** the top tenth of shared detail (66 tiles; named `lit_texture` in the files). On this subject the
  textured head is darker than the bright defocused pronotum, so it has no level floor;
- **in span:** textured tiles whose through-focus peak in the fine arm's reductions lies inside 56230..56490 (32
  tiles). The rest of the textured tiles are sharpest at an end of the slab, which both arms share.

Before any ratio was computed, I revised the class rules twice. The first gave 9 textured and 4 in-span tiles.

**Measures** (`masters.py`; rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px, R, G and B powers summed):

- noise = half the power of a repeat difference;
- detail = the cross power of the two repeats;
- the arm ratios per tile, as a median with a 95 % bootstrap over tiles;
- capture level: each capture X against the reference pair (B5, B6). Its band transfer is
  `sqrt(mean C(X, B5|B6) / C(B5, B6))` on textured tiles. Its own noise is `O_X - g C(X, ref)` on dark and smooth
  tiles, over the reference's.

The capture-level reading is the one that keeps the primary pair (B6 against B7, back to back in session 2) apart from
the replicate (B1 against B2, session 1).

## Controls, run first

| Control | Input that must fail | Reads | Verdict |
| --- | --- | --- | --- |
| (a) fold-free, every second plane of B5 over all (0.50 within 5 %) | - | 0.500 / 0.502 / 0.499 (B1 / B2 / B3 bands) | pass. MEASURED |
| (b) fold-free, odd over even planes of B5 (1.00 within 3 %) | odd planes at a quarter of the light: 0.243 / 0.242 / 0.244 | 1.000 / 0.994 / 1.005 | pass, and fails as it should. MEASURED |
| (c) `dense-f8` every fourth plane against `dense-f8-quarter` | - | **not run**: the quarter-shutter stack's RAWs are gone from `C:\strehl-scratch\frontier\caps` (only `dense-f8`, `dense-f8-long` and five others remain). The round's committed result is 0.96 / 0.97 / 1.00 with the modelled noise, and its `auto - cross` failed (1.07 / 1.38 / 1.35) | replaced by the light check below |
| Light check (replaces c): every group folded alike (`-m1`), noise B over A on dark and smooth tiles, which must follow the light | the duty cycles at equal time give about 0.69 (the round measured 0.72-0.75) | 0.69-0.74 in every ring, both pairings | pass. MEASURED |
| Noise operator: white noise added to B6 | expected rise | read 1.120 / 1.272 / 1.500 / 2.046 against expected 1.120 / 1.270 / 1.500 / 2.053 (smooth); cross power unchanged (1.000) on texture | pass. MEASURED |
| Detail operator: a [1 2 1] blur on both repeats | must fall | 0.867 / 0.465 / 0.180 / 0.034, against a ring-mean `|H|^2` of 0.78 / 0.42 / 0.14 / 0.01. Signal power is concentrated at each ring's low edge, as in p4b's control | pass. MEASURED |
| **Null, fold-free:** B6 over B5 per capture second | - | 0.993 / 0.973 / 0.995 [0.95-1.04] | pass. MEASURED |
| **Null on renders, "B6 against B5 as if it were the pair"** (A = (B5, B1), B = (B6, B1)) | - | see below | noise passes; detail passes to about 5 % |
| Null, the session gap: (B1, B6) over (B5, B6) | - | see below | **fails on texture and in the first ring** |

The render nulls, B over A (default renders; the `-nr` and `-m1` nulls read the same or closer):

| | 0.05-0.15 | 0.15-0.25 | 0.25-0.35 | 0.35-0.50 |
| --- | --- | --- | --- | --- |
| noise, dark | 1.025 [1.008, 1.045] | 1.028 [1.005, 1.050] | 1.031 [1.006, 1.046] | 1.077 [1.052, 1.101] |
| noise, smooth | 1.000 | 1.022 | 1.019 | 1.068 |
| detail amplitude, textured | 0.969 [0.954, 0.991] | 1.002 [0.946, 1.031] | 1.044 [0.947, 1.083] | 1.177 [1.043, 1.242] |
| detail amplitude, textured, `-nr` | 0.963 | 0.972 [0.917, 0.995] | 0.959 [0.904, 0.985] | 0.941 |
| detail amplitude, textured, `-m1` | 0.997 | 0.995 | 0.980 | (no signal) |
| session gap, noise dark | 1.269 | 1.116 | 1.046 | 1.062 |
| session gap, noise textured | 2.74 | 1.62 | 1.19 | 1.01 |

What the nulls allow (DERIVED from the table):

- The noise null sits within 3 % in rings 1 to 3. The pass margin is 0.85, so **noise can be decided**. Ring 4 reads
  1.07 to 1.08. That is B5 against B6: their restorations fitted different cutoffs (R 0.510 against 0.428), as p4b's
  finding B1 says.
- The amplitude null is within about 4 % (CIs to 5 to 9 %) in rings 1 to 3 and 18 % in ring 4. **The 0.97 line cannot
  be decided closer than about 4 %; ring 4 not at all on restored renders.**
- A repeat taken across the two sessions is not a noise measurement:
  - At low frequency and on texture, the difference holds the subject's 14 px shift between sessions, the lamp's level
    (B1 is 1 to 2 % brighter than B5 and B6 by the master scales) and focus repeatability.
  - So "detail over noise" on textured tiles (the plan's item 5, with its noise taken from repeat differences) is not
    usable. The null reads 0.69 to 0.84 on it, and the pair's reading flips with the choice of A's repeat partner
    (0.53 against 1.55 in ring 1).
  - I report noise only on dark and smooth tiles in rings 2 to 4, and detail as amplitude.
- Arm B's only repeat (B2, B7) spans the sessions. So the like-for-like arm-level comparison pairs it with a 1 s repeat
  that spans them too: (B1, B6) or (B1, B5). Capture level gives B7 against B5/B6 inside session 2, and B2 against
  B1's offset inside session 1.

**Fold-free noise check** (the planphotons check of the noise term against the light). On defocused planes, B over A
reads 0.33 / 0.49 / 0.50 (B1 / B2 / B3 bands) against the model's 0.31. In B1 it follows the light. In B2 and B3, one
member's `auto - cross` has a floor that does not fall with exposure, as the round found. So the fold-free pair below is
only as good as its modelled noise in B2. MEASURED.

## The pair

### Noise (dark and smooth tiles, matched tone; noise power B over A)

| Pairing | 0.05-0.15 | 0.15-0.25 | 0.25-0.35 | 0.35-0.50 |
| --- | --- | --- | --- | --- |
| Arm level, default, A = (B1, B6), B = (B2, B7); dark | 0.425 [0.414, 0.439] | 0.343 [0.333, 0.356] | 0.321 [0.309, 0.326] | 0.429 [0.420, 0.440] |
| the same, smooth | 0.451 | 0.353 | 0.326 | 0.440 |
| Arm level, default, A = (B1, B5); dark / smooth | 0.425 / 0.449 | 0.351 / 0.361 | 0.327 / 0.334 | 0.463 / 0.466 |
| Primary, capture level: B7 over (B5, B6); dark / smooth | 0.500 / 0.566 | 0.362 / 0.353 | 0.327 / 0.338 | 0.451 / 0.461 |
| Replicate, capture level: B2 over B1 (each against B5, B6); dark | 0.48 | 0.33 | 0.32 | 0.45 |
| Restoration off, A = (B1, B6), B = (B2, B7); dark | 0.425 | 0.345 | 0.328 | 0.440 |
| First shots only (the light), A = (B1, B6); dark / smooth | 0.693 / 0.725 | 0.701 / 0.722 | 0.703 / 0.726 | 0.702 / 0.723 |
| Exact assembly, A = (B1-ex, B5-ex), all four unrestored; dark | 0.771 | 0.757 | 0.730 | 0.737 |

- **The 3.2 s arm has about a third of the noise power in rings 2 and 3:** 0.32 to 0.36, with tile bootstrap ±0.01 and
  a null within 3 %. In ring 1 it has 0.43 to 0.57 (the session gap inflates ring 1). MEASURED.
- The restoration does not cause it: with the restoration off, the noise ratio is unchanged (it does not open on flat
  tiles).
- The light causes 0.70 to 0.73 of it. The other factor of about two is today's four-shot handling at 1 s. One-shot
  planes carry four times an assembled plane's variance; there are 7 to 10 of them in each 1 s stack and none at
  3.2 s, and the fold elects them on flat ground (engine-pair.md found the same). ARGUED from the group reports.

### Detail (textured tiles; amplitude B over A)

| Pairing | 0.05-0.15 | 0.15-0.25 | 0.25-0.35 | 0.35-0.50 |
| --- | --- | --- | --- | --- |
| Primary, capture level, default: B7 | 0.978 [0.958, 1.008] | **0.909** [0.892, 0.969] | **0.888** [0.855, 0.916] | 0.820 [0.775, 0.884] |
| Replicate, default: B2 over B1 (0.937 / 0.868 / 0.840 / 0.746 over 0.997 / 0.960 / 0.939 / 0.941) | 0.94 | 0.90 | 0.89 | 0.79 |
| Arm level, default, A = (B1, B6) | 1.023 [0.945, 1.101] | 0.880 [0.820, 1.036] | 0.782 [0.715, 0.867] | 0.784 |
| Primary, restoration off: B7-nr | 1.012 | **1.016** | **1.031** | 1.032 |
| Replicate, restoration off: B2-nr over B1-nr (0.998 / 0.963 / 0.976 / 0.959 over 0.997 / 0.950 / 0.940 / 0.959) | 1.00 | 1.01 | 1.04 | 1.00 |
| Arm level, restoration off, A = (B1, B6) | 1.087 [1.057, 1.112] | 1.092 [1.053, 1.129] | 1.130 [1.053, 1.220] | 1.312 |
| First shots only: B7-m1 / B2-m1 | 1.006 / 0.991 | 1.003 / 0.954 | 1.027 / 0.998 | (no signal) |

- **As shipped, the 3.2 s arm is about 10 % softer in rings 2 and 3** (0.89 to 0.91, both pairs). That is beyond the
  null's 4 to 5 %. MEASURED.
- **The whole deficit is the restoration's.** Off on both arms, the 3.2 s arm has 1.01 to 1.04, as much detail or a
  little more. The 1 s arm's one-shot and rebuilt planes are softer than the 3.2 s arm's assembled ones. MEASURED;
  the mechanism is ARGUED from the restoration's lines.
- The restoration refuses the 3.2 s stacks because it needs 8 in-focus tiles not near clipping. At 3.2 s the glinting
  head puts 4 to 6 of the 5 to 7 planned tiles near clipping. It is also planned on fewer planes. So on this subject the
  long arm loses the sharpening for a reason unrelated to its sharpness. This is finding B1 of reviews/p4b.md again,
  now deciding the pair's detail line. ARGUED from the restoration's own lines (`results/summary.json`).
- With first shots only (the light alone, no gate, no restoration) the arms are equal within 1 to 3 %.

### Detail over noise

Taken per band from the capture-level rows (amplitude squared over noise power, DERIVED; textured-tile noise from
repeats is not usable, see the nulls):

- as shipped, the 3.2 s arm's signal-to-noise power is about 2.3 to 2.4 times the 1 s arm's in rings 2 and 3;
- with the restoration off, 2.9 to 3.2 times;
- with first shots only, 1.4 to 1.5 times (the light).

### Depth coverage (`results/depth-*.log`)

For each in-span tile, d is the distance from the fine arm's through-focus peak to the coarse arm's nearest plane. The
peak comes from the reductions of B5 and B6 (bands B1 and B2 of one member's lattices, a Gaussian through the three
planes round the maximum). The tiles are split at d = 5: 15 near tiles, 17 far ones, with d up to 9.8. The amplitude of
B over A is pooled per group, and then far is taken over near:

| Renders | 0.05-0.15 | 0.15-0.25 | 0.25-0.35 |
| --- | --- | --- | --- |
| Default | 1.000 [0.981, 1.026] | 1.011 [0.988, 1.043] | 1.077 (wide) |
| Restoration off | 1.005 [0.988, 1.022] | 1.006 [0.982, 1.042] | 1.077 [0.983, 1.177] |
| First shots only | 0.990 [0.979, 1.003] | 0.998 [0.978, 1.010] | 1.006 [0.893, 1.101] |
| Null (B6 over B5, each with B1), first shots | 1.000 [0.998, 1.005] | 0.998 [0.992, 1.008] | 0.988 [0.979, 1.016] |
| Predicted from the measured widths (median power sigma 20.8 units) | 0.965 | 0.965 | |

**No measurable softness between the 3.2 s planes.** The far tiles keep, against the 1 s arm, the same amplitude as
the near ones: lower bound 0.98 in the first two rings in every kind of render. The coarse step therefore costs at most
about 2 % of amplitude at its worst depths here. The 3 % to 4 % that my width estimate predicted is not seen. Two
possible reasons: the three-point width is too narrow, or the fold's pyramid takes neighbouring planes at a mid-depth.
Both are UNVERIFIED. Ring 3 is too noisy per group to bound. In the crops at the farthest tile (`crops/default-far.png`,
`nr-far.png`, d = 9.8 units), the scale dots resolve alike in both arms. MEASURED (the bound); ARGUED (the reasons).

### The replicate and the longer arm

- **Replicate:**
  - B2 against B1 (session 1, B1 slowed to 340 s) reads, at capture level: noise 0.33 / 0.32 / 0.45 in rings 2 to 4;
    amplitude 0.90 / 0.89 as shipped and 1.01 / 1.04 restoration off.
  - The primary pair reads 0.36 / 0.32 / 0.42 and 0.91 / 0.89 / 1.02 / 1.03.
  - Fold-free: B2 over B1 is 1.46 / 1.44 / 1.48 in summed S/N for the same plan; B7 over B6 is 1.49 / 1.49 / 1.47.
  - **They agree.** MEASURED.
- **The longer arm** (B3/B4, 3.2 s at step 14, 333 s):
  - Against (B2, B7): noise 0.83 / 0.85 / 0.78 (dark) and 0.93 / 0.89 / 0.76 (smooth). Amplitude on texture 0.99 /
    1.01 / 1.01. MEASURED.
  - 1.4 times the planes buys 0.76 to 0.89 of the noise power, and no detail: step 14 is no sharper than step 20
    here, which fits the depth reading.
  - Against the 1 s arm, at 1.45 times its time: noise 0.24 to 0.31 (rings 2 and 3) and amplitude 0.84 to 0.91 as
    shipped (its restoration was refused too).
  - Fold-free per capture second, B3/B4 over B5/B6: 1.45 to 1.57, about the same as B7 over B6 (1.42 to 1.44).
- **Fold-free unit:** B7 over B6 per capture second is 1.439 / 1.436 / 1.420 [1.34-1.50]. That is the light: 1.5 times
  the shutter-open time in 1.04 times the capture time. It holds only as far as its B2 noise model holds (above).

### The exact assembly, for information (`STREHL_PIXEL_SHIFT_ASSEMBLY=exact`)

`results/measure3.log` and `measure3.json`, from `PAIR_ONLY=exact python masters.py measure`.

- With `exact`, nearly every group assembles in both arms:

  | Capture | 1 s arm (B1, B5, B6): assembled | 3.2 s arm (B7, B2): assembled |
  | --- | --- | --- |
  | Groups assembled | 32, 31 and 31 of 32 | 15 and 14 of 15 |

- The restoration was applied only to B6-ex. It was refused on B1-ex and B5-ex as on every 3.2 s render. That is the
  restoration deciding per render again (p4b finding B1). The like-for-like reading is therefore A = (B1-ex, B5-ex)
  against B = (B2-ex, B7-ex), all four unrestored.
- Its null (B6-ex against B5-ex, each with B1-ex) reads 1.03 to 1.09 in noise. It is not clean, because B6-ex alone
  is restored.

| Exact, A = (B1-ex, B5-ex), B = (B2-ex, B7-ex) | 0.05-0.15 | 0.15-0.25 | 0.25-0.35 | 0.35-0.50 |
| --- | --- | --- | --- | --- |
| noise, dark | 0.771 [0.762, 0.798] | 0.757 [0.745, 0.768] | 0.730 [0.713, 0.745] | 0.737 [0.721, 0.761] |
| noise, smooth | 0.770 | 0.756 | 0.729 | 0.719 |
| detail amplitude, textured | 1.017 [1.007, 1.048] | 1.020 [1.001, 1.052] | 1.021 [0.996, 1.066] | 1.051 [0.999, 1.100] |

**The cleaner assembly does not change which arm wins, but it removes most of the margin in noise.** Once the 1 s
groups assemble, the 3.2 s arm's noise power falls to 0.72 to 0.77 of the 1 s arm's. That is the light (0.69 to 0.74
with first shots only), where today's default reads 0.32 to 0.36. Detail is equal or 2 % better. MEASURED. So most of
the long arm's noise advantage as shipped is today's 1 s four-shot fallbacks. It is not a property of the exposure,
and P4's exact assembly, if it becomes the default, takes it away (ARGUED from the two readings).

## Native crops

`crops/<render kind>-<place>.png`: four crops of 384 px, unresized, joined left to right **B5 | B6 | B7 | B2**. The
first two are the 1 s arm and the last two the 3.2 s arm. Each crop's origin, size and exposure scale is in the `.json`
beside it, and each crop is cut at its render's own whole-pixel offset. There is one display transform for every crop:
linear value times the 1 s exposure scale, over 0.12, clipped, gamma 1/2.2. The dark place is shown at a gain of 4.
The places were chosen by rule (`scripts/places.py`, `results/places.json`), with centres in B5's grid:

| Place | Centre (y, x) | Why |
| --- | --- | --- |
| head | 1152, 6272 | the in-span tile with the most shared detail |
| b_worst | 1920, 7296 | the in-span tile where B's amplitude is lowest against A (0.70 in ring 2) |
| a_worst | 3968, 7808 | the in-span tile where A's is lowest against B |
| far | 3456, 8064 | the in-span tile farthest from B's planes (d = 9.8 units) |
| dark | 3968, 8576 | a dark subject tile (level rank 5 %) |
| smooth | 5248, 6272 | the brightest smooth tile |

What I see (ARGUED; at native size):

- The arms are hard to tell apart.
- In the defaults, the 1 s crops have more single-pixel grain on the dark ground beside the head (`default-head`) and
  slightly crisper scale dots.
- The restoration-off crops (`nr-*`) look alike in detail. At the farthest depth the dots are resolved equally.
- Even at `b_worst` I see no visible softening of the 3.2 s arm.

## What this pair cannot show

- **One subject** (the green scarab's head: glinting, iridescent, textured), one lamp level, one stand, one aperture
  (f/8), and one short slab (280 units, 15 against 32 planes).
- Where its in-focus band is narrow (32 in-span tiles), each detail reading rests on few tiles: the ±4 % above.
- **A second subject could overturn:**
  1. The restoration verdict. Its refusal at 3.2 s comes from clipping near glints, and on a matte subject it may run
     on both arms. That would remove the 10 % deficit as shipped, or, if it also lifts the long arm's noise, change
     the noise margin.
  2. The noise factor beyond the light. It comes from 1 s groups falling back to one shot. On a brighter or more
     textured subject the 1 s gate may pass more groups, and the noise ratio would move toward the light's 0.70.
  3. The depth bound. A subject with finer relief, or a wider aperture with a narrower through-focus curve, could
     show the step's cost that this one does not.
  4. Detail without restoration (1.01 to 1.04). It depends on the 1 s arm's one-shot planes being softer.
- Not separated here: stand motion during 3.2 s, which would show as lost amplitude at 3.2 s. None is seen beyond the
  null (`-m1` 1.00 to 1.03). On another stand, or another day, it could differ.
- The capture order was fixed (B4, B5, B6, B7 in session 2; B1, B2, B3 in session 1). The 3.2 s step 20 arm always
  followed a 1 s arm, so slow drift could favour one arm. The replicate across sessions agrees, which argues against a
  large effect (ARGUED).
- The arm was set by hand at 3.2 s, not chosen by C1's rule, which on a real survey cannot choose it (S1).
- Every render had a fresh cache. Whether a shared cutoff store would let the 3.2 s stacks be restored was not tested.

## Labels

| Claim | Label |
| --- | --- |
| Controls (a), (b) and the failing input; the noise and blur plants; the light check with first shots | MEASURED |
| Control (c) not runnable: the quarter-shutter RAWs are gone | VERIFIED (folder listing against captures.json) |
| Noise null within 3 % (rings 1 to 3); amplitude null within about 4 %; ring 4 unusable restored | MEASURED |
| Repeat differences across sessions are not noise on texture and ring 1 | MEASURED (session-gap null) |
| 3.2 s arm: 0.32 to 0.36 of the noise power, rings 2 and 3, dark and smooth | MEASURED |
| Light accounts for 0.70 to 0.73; the rest is 1 s groups falling back to one shot | MEASURED (the 0.70) / ARGUED (the rest) |
| As shipped, 0.89 to 0.91 of the amplitude in rings 2 and 3 | MEASURED |
| The deficit is the restoration refused at 3.2 s (near-clipping tiles) | MEASURED (amplitude with it off) / ARGUED (mechanism) |
| No softness between coarse planes: far over near at least 0.98 | MEASURED |
| Replicate agrees; step 14 adds no detail | MEASURED |
| Masters equal the p4b review's bytes | VERIFIED (consistency, not independent evidence) |
| Exact assembly: same winner; noise 0.72 to 0.77 (the light); detail 1.02 | MEASURED (all four renders unrestored; its own null is not clean, B6-ex alone restored) |
| The long arm's margin as shipped is mostly 1 s four-shot fallbacks | ARGUED from default against exact |

## Scratch, processes and the queue

Scratch was `C:\strehl-scratch\impl\pair\` (at most 17 GB). It was deleted at the end: one `Remove-Item -LiteralPath`.
No process of mine is left. While I was rendering, other lanes' renders interleaved through the queue. My Python
analysis ran on the CPU during their GPU work. I took no timings.
