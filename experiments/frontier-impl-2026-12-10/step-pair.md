# Lane step-pair: does step 12 cost anything visible on the weevil (rig night 7)

Analysis lane, 2026-12-16 (morning). Worktree `C:\strehl-scratch\impl\wt\step-pair`, branch `impl/step-pair`,
from main d7f7d4daf. No product code changed; one evidence tool added (`crates/strehl-edit/examples/
step-pair-develop.rs`). Scripts, logs, results and crops are in [step-pair/](step-pair/). **Reviewed:**
[reviews/step-pair.md](reviews/step-pair.md) (`impl/review-step-pair` d4afe60f6). Its eight corrections are applied
below; struck text is kept beside its correction. The reviewed answer is in "After the review" at the end.

## Status

- **First pass (commit 06bea2358): no renders.** The 35 GB floor was not met for 37 minutes (31.0 to 34.7 GB
  available, `results/batch-product-wait.log`); I did not lower it.
- **Second pass, on the root's amended rule** (05:58: start at 28 GB available, one render at a time on the GPU
  fold, smallest arm first, a larger arm only if the last left 12 GB at its worst, a watchdog of my own stopping
  the render under 10 GB, the owner-back rule): **eight renders of 128-RAW arms ran; the first 248-RAW arm (F1
  thinned to step 16) was stopped by the watchdog** (7.3 GB available, peak private 45.6 GB). By the rule nothing
  larger was tried. So C1, F1 and F2 could not be rendered again: no restoration-off or one-fit render of C1, no C1
  with groups on every second plane (248 RAWs), no clip-rule renders of F2 (368), no P rebuilt (492).
- What did run gives the brief's first item: **the known-bad arms (steps 24 and 32), as installed and with F1's
  cutoff and target given** (not restoration-equal; review), measured against the rig lane's F1, F2 and C1 masters.

## The answer (corrected after the review; the reviewed answer is in "After the review")

- ~~**Step 12 cost nothing I can see, and the measure that ignores restoration strength puts C1 with the
  null.**~~ **Nothing is visible at native size. With the restoration off, step 12 loses 1.2 to 2.0 % of B2 and
  about 4 % of B3 against the repeat, on both step-12 captures** (the review's window renders). MEASURED (review).
- ~~That measure (rho2) ... is shown to flag a coarse step and not to move with the restoration.~~ rho2 reads the
  null and C1 alike (0.9948, 0.9949) and the F2-thinned arms at 0.989 to 0.990. **rho2 drops by about 0.005
  between independent captures at step 24, but F1's own frames at step 24 read above the null and P, a step-12
  capture, reads as low as step 24: rho2 does not isolate the step.** It does not move with the cutoff and target
  given (0.9898 against 0.9896). MEASURED.
- The detail transfer T as installed: against F1, C1 keeps 0.975 with its own gentler restoration (target 0.69
  px against F1's 0.61); F2 thinned to step 24 keeps 0.904 and to step 32 0.853 ~~with F1's own restoration given
  to them~~ **with F1's cutoff and target given; the blend transfer and Wiener noise are still each capture's,
  worth 8.9 % of B2 between the F1 and F2 windows** (review). The null reads 1.074. So as installed, a loss under
  about 9 % of B2 is hidden between captures. MEASURED.
- **A tail in bright tiles.** In the brightest third C1's correlation at the 10th percentile is 0.888, like the
  known-bad arms (0.850 to 0.884) and unlike the null (0.944); in the middle third C1 reads 0.969, ~~like the null
  (0.973)~~ **slightly below the null** (0.973 here; 0.962 against 0.970 on the review's tiles, 0.945 against
  0.960 with the restoration off). ~~Either C1's highlight groups on every plane change bright places, or bright
  places are the most step-sensitive.~~ **Not the groups (C1's window with groups every second plane reads the
  same); P, also step 12, has the same tail** (review). At native size I see no difference in any bright place.
- ~~**Can `plan.step` be offered?** In my opinion yes ... step 12 is the null~~ **Can `plan.step` be offered?**
  As an option, off by default: yes (the review's verdict, which I share). Step 12 is not free: a few per cent of
  the finest detail, largest on glints, not visible at native or Web size, about 30 % fewer planes.

## Inputs

| What | Identity |
| --- | --- |
| Captures (read only) | `C:\strehl-scratch\impl\rig\caps\night7\`: F1 `stack-1797418181422-52011`, C1 `...419796505...`, F2 `...422515933...`, P `...424137435...` ([rig-night7.md](rig-night7.md)) |
| Rig lane's masters (read only, hard-linked into scratch for reading) | rendered 05:57 to 05:59 with the installed CLI and caches seeded with a copy of the owner's store: F1 `24537c2e...`, C1 `ec2cb8a9...`, F2 `61d9663d...`, P `14100517...` |
| This lane's renders | `C:\strehl-scratch\impl\integration\c16\package\strehl-cli.exe`, SHA-256 `1c788863...f94f`, "strehl 0.1.0-alpha.6 (desktop-273690463d57a228)" (the installed `strehl-cli.exe` has the same hash); empty private cache each; masters in `results/renders.txt` |
| Development | the owner's weevil look, copied to scratch from run `strehl-1796502948836-8236-1` (`result.strehl-edits.json`, SHA-256 `ed0d1cf7...`) |
| Tool | `step-pair-develop.exe`, release, `--locked`; clippy `-D warnings` and fmt check exit 0; an example only |

Exposure (MEASURED, journals): base groups ISO 100, 5 s, in every arm; highlight groups 0.5 s; P also 1/40 s.
F1, F2: 61 planes, groups on planes 1, 3, .... C1, P: 41 planes, groups on every plane.

**Known-bad arms** (`arm.py`, hard links, plan form as the rig lane built F1, C1, F2): F1 or F2 keeping planes
1, 1+K, ...: K = 3 is step 24 (21 planes, groups on every second arm plane: 48 units apart), K = 4 is step 32 (16
planes, groups on every plane). "-fit" renders give F1's cutoff and target to the arm
(`STREHL_OPTICAL_RESTORE_CUTOFF=0.646,0.724,0.833`, `STREHL_OPTICAL_RESTORE_SIGMA=0.61`; the log reads "GIVEN by
STREHL_OPTICAL_RESTORE_CUTOFF", target 0.61 px). **They are not restoration-equal:** the blend transfer and Wiener
noise are still each capture's, worth 8.9 % of B2 between the F1 and F2 windows (review, section 1).

## Renders and memory (rule 53; no timings)

Available memory by psutil, polled every 2 s; peak private bytes of `strehl-cli` (`peak_pagefile`). The idle
probe read 15 841 to 16 071 s idle throughout (owner away). All exit 0 except the stopped one; every capture
listing unchanged.

| Render | RAWs | Available at start (GB) | Lowest available (GB) | Peak private (GB) |
| --- | --- | --- | --- | --- |
| F1k4 (step 32) | 128 | 34.5 | 12.5 | 39.8 |
| F2k4 | 128 | 34.3 | 15.7 | 38.3 |
| F1k3 (step 24) | 128 | 34.1 | 16.8 | 37.4 |
| F2k3 | 128 | 34.0 | 13.3 | 37.4 |
| **F1k2 (step 16)** | 248 | 34.1 | **7.3: stopped by the watchdog** | 45.6 |
| F2k3-fit | 128 | 35.0 | 13.2 | 37.1 |
| F2k4-fit | 128 | 34.5 | 14.9 | 39.3 |
| F1k3-fit | 128 | 34.3 | 13.6 | 37.6 |
| F1k4-fit | 128 | 34.4 | 17.4 | 38.4 |

Peak private exceeds the available memory at start; part of it is paged or never touched (not separated).

## Method, with every choice

Unchanged from the first pass; scripts in [step-pair/scripts/](step-pair/scripts/).

- **Measure (`an.py`).** Green of the linear master; 64 px tiles on a 32 px grid, Hann window. T_b = Re sum C(R, X)
  / sum P(R) (the step-thin review's small-tile transfer; fooled upwards by X carrying more gain, as a stronger
  restoration does). rho_b = Re sum C / sqrt(sum P(R) sum P(X)) (ignores a gain across the band, so it misses a
  plain blur; lowered by noise in either picture and by any difference). Bands B1 0.06-0.15, B2 0.15-0.30, B3
  0.30-0.41 cycles/px. No gradient energy.
- **Places, chosen on F1 alone before any pair:** focus from F1's depth map at least 48 units inside the band
  (24 071 to 24 455); B2 power over 100 times a level-dependent floor; at least 75 % of the tile above the look's
  dark key (added after the first trial found its worst tile in keyed black: the only rule changed after looking).
  Glint: the 5 % of kept tiles with the brightest sample. 4 202 detail tiles, 223 glint tiles; controls: 5 372
  ground tiles and 490 subject tiles ~~past the far end~~ **focused in the band's last 48 units** (24 455 to
  24 487; the depth map is empty past the band, so the "beyond" class never held a tile past it; review).
- **Registration:** affine field from 256 px phase correlation, then a local field (128 px windows, phase slope
  in 0.02-0.15 cycles/px, median of 7 x 7 neighbours), then each tile's own residual, all as Fourier phases. Scatter
  about the field 0.045 px (C1 on F1) to 0.124 (F2k3 on F1).
- **Display:** the product's SDR export (`export_image`) with one recipe: the weevil look's global controls and dark
  key, its spatial look measured afresh on F1 with its own parameters, its heals and scale bar dropped; and **F1's
  display placement for every arm** (the engine writes each master's own; see complication 4). Full size and the
  Web preset's size (2546 px, Mitchell, sharpening 0.5 / 0.8 / 0.016). Ground: 67.6 % of F1's picture code 0.

## Controls (MEASURED)

| Control | Expected | Read |
| --- | --- | --- |
| F1 against itself shifted (0.37, -0.61) px | 1 | T2 0.999, rho2 0.999 |
| F1 blurred 0.3 px / 0.5 px (Fourier Gaussian) | T2 0.9305 / 0.8203 | 0.9317 / 0.8231; rho2 0.9996 / 0.997 |
| Ground tiles, disjoint pairs | near 0 | 0.004 to 0.056 |
| **Step 24 and 32 (F2 thinned) against F1, own restoration** | below the null | T2 0.942 / 0.916 (null 1.074); rho2 0.9898 / 0.9902 (null 0.9948) |
| **The same with F1's cutoff and target given** | below, and rho2 unmoved | T2 0.904 / 0.853; rho2 0.9896 / 0.9894 |
| **Shared frames, F1 thinned against F1, F1's cutoff and target** | below 1 | step 24 T2 0.931, T3 0.868; step 32 0.900, 0.816 |
| Step 32 (shared, one fit) by distance to its planes | lowest half a step out | 0.919, 0.910, 0.889, 0.880 (bins of 4 units) |

~~So T and rho both flag a too-coarse step on this subject, and rho does not move with the restoration.~~ T flags
a too-coarse step. **rho2 drops by about 0.005 between independent captures at step 24, but F1's own frames at
step 24 read above the null and P, a step-12 capture, reads as low as step 24: rho2 does not isolate the step**
(review, section 1). It does not move with the cutoff and target given (0.9898 against 0.9896). As installed, T
cannot see a step-12 loss either: the restoration differs by up to 8.9 % of B2 between two step-8 captures given
the same cutoff and target. The phase binning sees step 32 on shared frames; the other phase readings are not
measurable here (see Results).

## Results

**Full size, 4 202 detail tiles, B2. Median [10th percentile].** "own": the render's own restoration, as the product
does it; "F1 fit": F1's cutoffs and target given (not restoration-equal: see the known-bad arms above).

| X against F1 | Restoration | T2 | rho2 | T3 | T1 | Glint T2 |
| --- | --- | --- | --- | --- | --- | --- |
| F2 (null, step 8) | own (8-tile fit, 0.67 px) | 1.074 [1.008] | 0.9948 [0.967] | 1.032 | 1.043 | 1.016 |
| C1 (step 12) | own (0.69 px) | 0.975 [0.915] | 0.9949 [0.951] | 0.943 | 0.993 | 0.972 |
| F2 step 24 | own (0.55 px) | 0.942 [0.829] | 0.9898 [0.925] | 0.916 | 0.982 | 0.945 |
| F2 step 24 | F1 fit | 0.904 [0.798] | 0.9896 [0.926] | 0.816 | 0.972 | 0.924 |
| F2 step 32 | own (0.58 px) | 0.916 [0.823] | 0.9902 [0.914] | 0.878 | 0.973 | 0.958 |
| F2 step 32 | F1 fit | 0.853 [0.767] | 0.9894 [0.915] | 0.750 | 0.952 | 0.937 |

| X against F2 | Restoration | T2 | rho2 | T3 |
| --- | --- | --- | --- | --- |
| F1 (null) | own | 0.917 [0.873] | 0.9948 [0.967] | 0.896 |
| C1 | own | 0.900 [0.847] | 0.9936 [0.951] | 0.880 |
| F1 step 24 | own / F1 fit | 0.874 [0.780] / 0.853 [0.762] | 0.9911 [0.930] / 0.9909 [0.930] | 0.838 / 0.785 |
| F1 step 32 | own / F1 fit | 0.869 [0.776] / 0.826 [0.736] | 0.9894 [0.918] / 0.9889 [0.918] | 0.849 / 0.741 |

All MEASURED (`results/pairs.log`, `results/pair-*.json`).

- **Restoration made equal: not achieved in this record.** Only the known-bad arms could be given F1's cutoff and
  target, and that is not restoration-equal (8.9 % of B2 between captures, review). ~~Two readings stand in. (1)
  rho2 ... puts C1 at the null's median. (2) ... an equal restoration would raise C1's T2.~~ The restoration-equal
  reading is the review's: windows of the band rendered with the restoration off, where C1 loses 2.0 % of B2
  [-2.5, -1.4] and P 1.2 % [-1.8, -0.7] against the null, about 4.3 % of B3 for both. MEASURED (review).
- **The bright-tile tail.** rho2 10th percentile by the tile's brightest sample (terciles, `results/tail.log`):

  | Against F1 | Dim | Middle | Bright |
  | --- | --- | --- | --- |
  | F2 (null) | 0.988 | 0.973 | 0.944 |
  | C1 | 0.990 | 0.969 | 0.888 |
  | F2 step 24 (own / F1 fit) | 0.979 / 0.979 | 0.938 / 0.939 | 0.883 / 0.884 |
  | F2 step 32, F1 fit | 0.982 | 0.928 | 0.850 |

  A coarse step lowers the middle third clearly; C1 ~~does not~~ reads **slightly below the null** there (0.969
  against 0.973 here; 0.962 against 0.970 on the review's tiles; 0.945 against 0.960 with the restoration off).
  ~~Two causes fit it: its highlight groups ... or the sensitivity of sharp bright points to focus.~~ **Not the
  groups (C1's window with groups every second plane reads the same); P, also step 12, has the same tail**
  (review, section 2). The tail fits the step; the review could not apportion it further (bright tiles also move
  when the same step-8 frames are merged in a shorter window).
- **By where a surface lies between C1's planes:** C1 0.976, 0.974, 0.976, 0.976 (bins of 1.5 units). ~~Flat.~~
  **Not measurable here: C1's focus is offset from F1's by 3 to 8 units through the band, so F1's depth does not
  give C1's phase; the expected contrast at step 12 is under 1 %.** The same offset (F2 5 to 13 units) explains
  why the F2-thinned arms' phase bins rise away from their planes (`results/phase.log`). (review, error 5)

**Web size (273 Web tiles, F1's display placement), T2 [10th percentile].**

| X against F1 | T2 | T3 | X against F2 | T2 |
| --- | --- | --- | --- | --- |
| F2 (null) | 1.007 [0.993] | 1.030 | F1 (null) | 0.988 [0.972] |
| C1 | 0.998 [0.988] | 0.989 | C1 | 0.992 [0.979] |
| F2 step 24 | 0.993 [0.979] | 0.977 | F1 step 24 | 0.980 [0.961] |
| F1 step 24 (shared) | 0.992 [0.984] | 0.983 | F1 step 32 | 0.990 [0.970] |

At the owner's Web size even steps 24 and 32, restored as the product restores them, stay within 2 % of the null.
The Web size does not show step effects on this subject, step 12 included. MEASURED.

## What the eye sees (ARGUED; the crops)

One display transform for all panels. Strips at 384 px, native, labels burnt in, origins in
[crops.json](step-pair/crops/crops.json): **F1 | C1 | F2 | F1 thinned to step 24**, all as the product restores them.

| Place (rule) | Full size | Web size |
| --- | --- | --- |
| Scale texture (highest B2 power over floor, F1) | [texture-full](step-pair/crops/texture-full-x7952-y3408-384px.png) | [texture-web](step-pair/crops/texture-web-x1990-y772-384px.png) |
| Glint (brightest sample, F1) | [glint-full](step-pair/crops/glint-full-x6288-y2192-384px.png) | [glint-web](step-pair/crops/glint-web-x1544-y447-384px.png) |
| Worst detail tile (lowest T2, C1 against F1) | [worst-full](step-pair/crops/worst-full-x8208-y1616-384px.png) | [worst-web](step-pair/crops/worst-web-x2058-y292-384px.png) |
| Worst glint tile (lowest T2, C1 against F1) | [worst-glint-full](step-pair/crops/worst-glint-full-x4176-y976-384px.png) | [worst-glint-web](step-pair/crops/worst-glint-web-x978-y121-384px.png) |

Enlarged twice (192 px windows): [glint, F1 | C1 | F2 | step 24 | step 32](step-pair/crops/glint-2x-F1-C1-F2-step24-step32-x6384-y2288-192px.png),
[texture, the same](step-pair/crops/texture-2x-F1-C1-F2-step24-step32-x8048-y3504-192px.png), and
[F1 | step 32 with F1's restoration](step-pair/crops/glint-2x-F1-vs-step32-sameRestoration-x6384-y2288-192px.png)
(also [at the worst glint](step-pair/crops/worst-glint-2x-F1-vs-step32-sameRestoration-x4272-y1072-192px.png)).

- At native size the four panels of every strip look alike to me, the step-24 panel included.
- **What "too coarse" looks like here:** enlarged twice, step 32 with F1's cutoff and target has slightly softer scale
  edges and smaller sparkle than F1. As the product restores it (a crisper target is chosen for a thinner stack:
  0.55 to 0.58 px), step 24 and 32 are hard to tell from F1 even enlarged. So on this subject the visible margin
  is wide: the measure finds losses the eye barely sees (shared frames, F1's cutoff and target: 7 % of B2 and 13 %
  of B3 at step 24, 10 % and 18 % at step 32).
- C1 cannot be told from F1 or F2 at any place in my strips, at native size, twice enlarged or at Web size. The
  review's 3x strips at its own worst bright and glint places show the small glint cores of C1 and P a shade
  dimmer and less white than F1 and F2 (review, section 5).

## The worst place

- Worst detail tile for C1 against F1 (x 8 368, y 1 776, focus 24 122): T2 0.224; **the null reads 0.331 there**:
  a tarsus edge with hairs against black where the reference is unstable. Not a step loss.
- Worst glint tile (x 4 336, y 1 136, focus 24 453, at the band's inner margin): C1 0.556 against F1 and 0.619
  against F2; the null 1.008 and 0.979; P 0.946. C1's own. In the strips I see no difference at native size; three
  times enlarged C1's small glint dots may be a shade softer. It belongs to the bright-tile tail above.

## The complications, and how each was handled

1. **The null is not clean** (stand 2, 72 minutes later, an 8-tile restoration). Both F1 and F2 serve as
   references; ~~the gain-free rho carries the verdict~~ the known-bad arms are read against both. C1 sits at the
   null's median in rho2 against F1 (0.0013 below it against F2). As installed the null was inflated enough to
   hide a C1 loss (+7 % against F1, mostly the per-capture blend transfer and noise); with the restoration off
   the null is clean and C1's loss shows (review, section 3).
2. **F2's restoration kept 8 tiles where F1 kept 59.**
   - Not the capture (MEASURED): same exposure codes; RAW levels of the same planes F2 / F1 median 1.005 (p10 0.993,
     p90 1.028; `lamp-check`, member 1 of each base group); glint layer cores 994 against 1 067; sites replaced by
     the highlight groups 3.47 M against 3.57 M. **F2's own frames, thinned, keep 52 and 53 tiles** (F2k4, F2k3:
     both moved to the fused ceiling).
   - The rule (`merge_cmd/optical-restore.rs`, read): with windows-first, member 1 is judged first at 0.8 of the
     base exposure's range (`CLIP_FRACTION = 0.80`); if fewer than `MIN_TILES = 8` stay cool, the merged planes are
     judged by `near_clip` in `ClipMode::Step` (the default; `STREHL_RESTORE_CLIP` unset): the levels are the base
     range, then each fused exposure's ceiling in ascending order (here about 9.9 times the base), and the **first
     level at which at least 8 tiles are cool is taken**. `fused` would always take the highest; `base` always the
     base's.
   - So the two thresholds are 0.8 of a level's range for "near clipping" and 8 cool tiles for "enough". **A
     capture with ~~8 to 15 cool tiles at the base range~~ 8 or more cool tiles at a lower level, however many the
     next would give, is measured on those tiles**; 8 is the worst case. For F2 the next level's count (about 59)
     is inferred from F1, C1, P and F2's thinned arms (52, 53), not measured on F2. Its fit is then used for that stack even if it fails the screen (code at
     `Some(s) => "not stored: it fails the screen"`, then `cutoffs: from_green(joint)`): F2's 8 tiles gave 3.8
     effective tiles by power, under the screen's 8, so the fit was not stored but was applied (0.599/0.672/0.773
     against F1's 0.646/0.724/0.833). With fewer than 8 at every level, a stored fit stands in.
   - What a fix lane needs: the four render logs (`rig-night/results/night7/render-*.txt`; only F2's lacks "near
     clipping = over 0.8 of a fused exposure's ceiling"), the counts above, and the cliff: 8 tiles at the lower level
     beat 56 to 59 at the next. The two confirming renders (F2 forced to `fused`, F1 forced to `base`) need 368 RAWs
     and did not run. Status: DERIVED from the code and logs, consistent with F2's thinned arms; not VERIFIED.
   - Restoration per arm: F1 own fit (0.61 px), C1 own (0.556/0.624/0.718, 0.69 px), P own (0.564/0.632/0.727,
     0.67 px), F2 own 8-tile fit (0.67 px), thinned arms own (0.55 to 0.58 px) or F1's given.
3. **Groups every plane (C1) against every second (F1, F2).** This is one of the two candidate causes of the
   bright-tile tail; not separated (render too large).
4. **Plan-form arms against the product path.** Structure: the plan-form events carry the product's fields;
   both manifests are `capture_kind: plan` with `plan.highlight`. P's manifest also has the 1/40 s ladder, `react`
   and **`plan.subject`, the auto subject outline. That outline is why P's master has a different display
   placement:** with a recorded subject the engine places white on the subject's diffuse level instead of the
   frame's 99.9th percentile (`tone-subject.rs`): P's log reads "diffuse top 0.91549 -> 0.85; white 0.83812 ->
   1.07705 (-0.36 stops) ... shoulder from 0.8". The plan-form arms carry no outline, so they keep the frame rule
   (white 0.840 to 0.847). The outline also changes the alignment survey's cap (P: "cap 297 DN ... the outlined
   subject's median"; the arms: "cap 4 148 DN ... the lit samples' median"). Both are route differences, not step
   differences; a real step-8 capture with an outline gets the same placement. With F1's placement P matches F1 at
   Web size (T2 1.011). P rebuilt plan-form was not rendered (492 RAWs).
5. **Band only:** as in Method.
6. **Registration:** as in Method; scatter 0.045 to 0.137 px.

## Side reading: F1 (lamp 22.9 min) against F2 (95.1 min)

- **Level:** same planes' RAW level F2 / F1 median 1.005, mean 1.008, range 0.980 to 1.050. F1's first 10 planes
  (about the run's first 4 minutes, lamp lit 23 to 27 min) read 0 to 4.4 % under F1's median and jump between
  planes (largest step 4.2 %); later planes settle. Lamp rms over each run: F1 1.34 %, F2 0.72 %, C1 0.77 %.
  MEASURED.
- **Sharpness:** not separable on these renders (different restorations); the gain-free rho2 is 0.995 either way.

## Isolation

- Listings of the five capture folders, `%LOCALAPPDATA%\strehl` (1 405 files) and `D:\StrehlCaptures` (17 658)
  by name, size and write time: unchanged across both passes (`results/listing-diff.txt`, "UNCHANGED"). VERIFIED.
- Every render: an empty private `STREHL_CACHE_DIR` in scratch (no copy of the owner's store); `STREHL_WARPMAP`
  not set (in `stack` it names an existing sidecar to load). Outputs in scratch; arms are hard links in scratch,
  nothing written into a capture folder. The GPU lock was taken for each render and released, also for the
  stopped one; no process of mine was left. No desktop or receiver started. No timings.

## What is not shown

- C1 with the restoration made equal, C1 with groups on every second plane, F1 thinned to step 16, the clip-rule
  renders and P rebuilt plan-form: each needs 248 RAWs or more, and the first such render was stopped by the
  watchdog.
- Whether this lane's empty-cache renders of F1, C1 or F2 would reproduce the rig lane's masters.
- HDR: the crops and the Web measure are the SDR rendition.

## After the review

Review: [reviews/step-pair.md](reviews/step-pair.md), `impl/review-step-pair` d4afe60f6. It reproduced this
record's pair lines digit for digit and two of its masters byte for byte, then rendered windows of the band with
the restoration off, which this record could not.

**The reviewed answer.** `plan.step` can be offered as an option, off by default. Step 12 is not free: with the
restoration off, both step-12 captures lose against the step-8 repeat, C1 2.0 % of B2 [-2.5, -1.4] and P 1.2 %
[-1.8, -0.7], about 4.3 % of B3, more in the bright third (up to 2.5 % and 7 %). It is not visible at native size
or Web size; at 3x the small glint cores of C1 and P are a shade dimmer. The bright-tile tail is not the
highlight-group rule. About 30 % fewer planes (86 instead of 121). One subject, one band, crossed polarisers.
Before it could be a default, the review lists a glossy subject, a second null, full-band restoration-off
renders, the restoration's per-capture spread, and a blind A/B (its section 7).

**The eight corrections, all applied above** (struck text kept beside each): 1 the 490 tiles are in the band's
last 48 units; 2 rho2 does not isolate the step; 3 step 12 loses 1.2 to 2.0 % of B2 with the restoration off; 4
the "-fit" arms are not restoration-equal; 5 the phase bins are not measurable here; 6 not the highlight groups,
and P has the same tail; 7 the middle third is slightly below the null; 8 "8 or more cool tiles at a lower level".

**Where I would add a word, not disagree:**
- Correction 2 cites F1's own frames at step 24 reading above the null (0.9954 against 0.9946). Those are shared
  frames: F1 thinned shares its noise with F1, so its rho2 is raised by that and is not a like quantity with the
  null, which shares no frames (this record's own wording of T in Method applies to rho2 too). That one example
  does not show rho2 is blind to the step. The rest of the review's argument stands without it: P, an independent
  step-12 capture, reads 0.9899, as low as step 24 from independent frames, so capture and route move rho2 as much
  as the step. I accept the correction.
- My record's opinion before the review ("step 12 is the null") rested on rho2 and on T as installed. Both were
  blind at this size, as the review shows; the opinion is withdrawn.

## Files

- [scripts/](step-pair/scripts/): `arm.py`, `render.py` (the amended memory rule and watchdog), `batch.py`, `listing.py`,
  `an.py`, `phase.py`, `web.py`, `crops.py`; `crates/strehl-edit/examples/step-pair-develop.rs`.
- [results/](step-pair/results/): `renders.txt` and `batch.log` (masters, memory), each render's log
  (`render-*.txt`), `pairs.log`, `pair-*.json`, `phase.log`, `tail.log`, `web.log`, the selection, the lamp
  readings, the fitted look, F1's display placement, the first pass's wait log. The first pass's pairs (the plants,
  P against C1, P at Web size) are in `pairs-first-pass.log` and their `pair-*.json` (the same masters and tile
  set; the second pass named the rig lane's masters `rig<arm>`).
- [crops/](step-pair/crops/): eight strips and four enlargements.
