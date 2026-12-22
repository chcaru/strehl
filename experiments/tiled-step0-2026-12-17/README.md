# Tiled capture step 0: what the close-up gives (rig night 9, analysis)

Lane `step0-analysis`, 2026-12-17, 03:53 to about 07:30. Worktree `C:\strehl-scratch\impl\wt\step0-analysis`,
branch `impl/step0-analysis`, from main c060682c0. Ledger row `frontier-tiled-step0-analysis-2026-12-17`.
Scoping: [docs/proposals/2026-12-tiled-capture-scoping.md](../../docs/proposals/2026-12-tiled-capture-scoping.md),
section 4.1. Author-run; **not yet reviewed**. No product code changed. Labels: MEASURED, VERIFIED, DERIVED,
ARGUED, UNVERIFIED.

## The answer

1. **Image scale.** The close-up is **2.849 times** the night 7 whole-body picture (fit standard error 0.002 on 9
   patch correspondences; SIFT alone 2.850 on 205 inliers), turned 9.8 degrees against it. MEASURED. The 2026-11-23
   pair reads 2.897 by the same fit (2.83 by its scale lattice then).
2. **Detail.** At a signal over noise power of 10, the close-up's detail reaches **2.10 times** finer on the subject
   than F1's [1.97, 2.21] and **1.95 times** F2's [1.82, 2.04] (5 to 95 % by bootstrap over 46 and 42 matched tile
   pairs). MEASURED. The close-up got 2.6 to 2.9 times more light per area of subject than the 1x stacks (DERIVED
   from the measured level); read at equal light per area of subject it is **1.81 and 1.70** (DERIVED). The pass line
   is 1.4; the scoping predicted 1.74 to 1.88 (DERIVED). Every arm is over the line.
   - Null: F1 against F2, both 1x, the same settings: **0.953** [0.946, 0.961]. Two 1x captures differ by about
     5 % on F1's field and by 7 % on the tile's area (2.10 against 1.95): that is the reference's own spread.
   - Failing input: each close-up half reduced 2.85 times and enlarged again with Lanczos reads **1.24** (F1) and
     **1.12** (F2): under 1.4, as it must be. It is not 1.0: the reduced close-up keeps more light per pixel and its
     optics' transfer up to the 1x Nyquist, so a pixel-limited copy of it still reads 1.1 to 1.2.
   - Blur before the noise reads lower (sigma 0.8 px: 1.53; 1.6 px: 0.91); added noise reads lower (1.59, 1.26);
     blur, sharpening and a level change applied after the noise read 1.000 of the unplanted. MEASURED.
   - Positive control first: the same estimator reads the 2026-11-23 f/5.6 pair at **1.75** [1.66, 1.84] (all
     tiles) and **1.80** [1.60, 1.95] (that day's selection, the most textured third). The 1.96 of then (DERIVED by
     the scoping review from a table) is not reproduced: this estimator reads that data 8 to 11 % lower.
3. **Single shot against four-shot** (the band both cover, base exposures only, equal light: one 10 s shot against
   four 2.5 s shots): four-shot's detail limit is **1.47 times** the single shot's [1.33, 1.59], on only 14 tile
   pairs. The single shot's half-stack noise power is 1.7 to 4.5 times four-shot's in every band, and it carries
   less signal from 0.05 cycles/px up. MEASURED. At native size the single shot is a little softer and less
   colourful, and its glints are clipped (no ladder in these base-only renders). **The engine refuses the single-shot
   capture as captured, with its highlight groups:** "Error: the in-focus solve is singular" (it reads each group as
   its own plane, 83 frames). MEASURED, one render; the night 7 survey arms failed the same way.
4. **The finished pictures** show the gain plainly at native scale on surfaces sharp in both (the crops below): scale
   outlines, glint points and spines are crisp in the close-up and soft in the 1x picture enlarged to the same subject
   scale. At the owner's Web size (2 546 px) the two look the same on the leg. ARGUED (my eye); the owner's look is
   the pass line's second half and is owed.
5. **Facts for the next decision**: below, "Depth, time and disk".

**What would make the answer "tiling is not worth building".** The number is not the risk: every arm passes 1.4 with
room, and the failing input cannot reach it. These would:
- the owner does not see the difference in the native crops, or does not look at pictures beyond Web size: at Web
  size there is no gain (crop 3, and DERIVED: the 1x picture is already reduced 3.7 times for the Web);
- the cost: a whole-depth tile is about 236 planes, 59 GB and 70 minutes of capture (DERIVED from this tile), so a
  whole weevil of 14 to 16 tiles is at most about 0.8 to 0.9 TB and 16 to 19 hours of capture;
- the reference band overlapped the tile only on the raised leg and the head; the pronotum top was not compared
  (night 7's band did not reach it).

## For the owner, first

All 384 px at native scale, one display transform per strip after one level match (`lin`), or each picture's own
finished `result.tiff` (`photo`). Left: the close-up; right: the 1x picture enlarged 2.85 times with Lanczos.
1. [crops/tile-vs-1x-detail-both-lin-x4928-y1408-384px.png](crops/tile-vs-1x-detail-both-lin-x4928-y1408-384px.png)
   (and its `photo` twin): the femur's scales, sharp in both stacks.
2. [crops/tile-vs-1x-detail-both-lin-x1920-y3200-384px.png](crops/tile-vs-1x-detail-both-lin-x1920-y3200-384px.png):
   the other leg segment.
3. [crops/tile-vs-1x-web-2546px-preset-x2112-y3392.png](crops/tile-vs-1x-web-2546px-preset-x2112-y3392.png): the
   same place at the Web preset: no gain on the leg (the pronotum differs only because F1 is out of its band there).
4. [crops/four-vs-single-detail-both-lin-x2624-y1664-384px.png](crops/four-vs-single-detail-both-lin-x2624-y1664-384px.png):
   four-shot against single shot, base exposures only.

## Inputs (all read only)

| What | Identity |
| --- | --- |
| Tile | `C:\strehl-scratch\impl\rig\caps\night9\stack-1797504313105-91147`: 120 planes, 58197 to 60220 step 17, f/8, ISO 100, four-shot, 2.5 s with 1/8 s and 1/80 s groups every 2 planes, 960 RAWs |
| Single-shot arm | `...\night9\stack-1797507535283-91147`: 41 planes, 59404 to 60084 step 17 (the tile's planes 72 to 112), 10 s, 0.5 s and 1/20 s groups, 83 RAWs |
| 1x reference | night 7 F1 and F2, the rig lane's arms `C:\strehl-scratch\impl\rig-night7\arms\F1`, `F2` (hard links to `...\caps\night7\stack-1797418181422-52011` and `stack-1797422515933-52011`): band 24023 to 24503 step 8, 61 planes, f/8, 5 s with 0.5 s groups |
| Positive control | the owner's library, copied half by half to scratch and each copy deleted after its renders: `D:\StrehlCaptures\stack-1795476520452-8651` (close tile, 153 planes, f/5.6, 1/4 s) and `stack-1795460665629-8651` (life size, 199 planes) |
| Restoration store seed | the owner's store as the rig lanes backed it up: `optical-cutoffs.json` `e5fb843603eee9d1…`, choices `c67b6a05ea3015dd…` (taken from `rig-night7\render\store`: the same hashes the night 9 record gives; the night 9 backup folder was gone at 06:19) |
| Build | candidate 17 CLI copied to `C:\strehl-scratch\impl\step0-analysis\bin\strehl-cli.exe`, SHA-256 `80cdec7490dcde606a85577436623c20b2f412e7ca208475306627cb9b5450f1` (VERIFIED equal to the root's); every log reads `strehl 0.1.0-alpha.6 (desktop-fc8611a18cf28ab6)` |

## Renders (MEASURED; [results/renders.txt](results/renders.txt))

[scripts/render.py](scripts/render.py) (lane c4-pair's, adapted): the desktop's four-shot environment as candidate
17's `jobs.rs` builds it, every setting at its default, `STREHL_DECODE_THREADS=4 STREHL_READ_AHEAD_MB=1024
STREHL_PYRAMID_WORKERS=2`, GPU fold, an empty private cache per render, a scratch `LOCALAPPDATA`, `gpu.lock` held,
33 GB available at the start, a watchdog at 10 GB, idle 300 s or more and no Wow. `STREHL_WARPMAP` was not set: in
`stack` it names a sidecar to load (lane c4-pair's finding); the private cache isolates the solve. Every input listing
was unchanged. Arms are hard links ([scripts/arm.py](scripts/arm.py)); halves are odd and even planes, base groups
only, restoration off. Wall times are rough facts on a shared machine, not timings.

| Render | RAWs | Lowest available / peak private (GB) | Wall | Master SHA-256 |
| --- | --- | --- | --- | --- |
| T-full, the tile, product defaults | 960 | 20.9 / 31.9 | 76 s | `4ed79fb0…` |
| T-odd, T-even | 240, 240 | 25.6, 24.2 / 21.7, 21.6 | 32, 36 s | `67bd6ebd…`, `06de3200…` |
| F1-full, product defaults | 368 | 20.6 / 31.0 | 54 s | `24537c2e…` |
| F1-odd, F1-even, F2-odd, F2-even | 124, 120, 124, 120 | 26.6 to 28.4 / 20.8 to 21.3 | 22 to 24 s | `7e5636f3…`, `27f0b19f…`, `47dfb323…`, `074db785…` |
| W-base (tile planes 72 to 112, base only, defaults); W-odd, W-even | 164; 84, 80 | 24.6; 26.7, 29.0 | 32; 18, 18 s | `c42b62b3…`; `8c03cc52…`, `133a9c68…` |
| W-grp (planes 71 to 112 with their groups, defaults) | 336 | 19.9 / 30.1 | 42 s | `36766d4c…` |
| S-base (single arm, base only); S-odd, S-even | 41; 21, 20 | 26.2; 28.1, 27.8 | 12; 8, 8 s | `79cb0704…`; `f488bbe9…`, `5a971aa2…` |
| S-full (single arm as captured, with groups) | 83 | | | **exit 1**: "the in-focus solve is singular" |
| X-odd, X-even (2026-11-23 close, off); X-odd-r (restoration on, for its depth map) | 390, 370; 390 | 25.0 to 25.9 | 40 to 46 s | `3d363478…`, `c7cb0ec4…`; `0c9f1468…` |
| Y-odd, Y-even (life size, off); Y-odd-r | 412, 408; 412 | 22.2 to 24.7 | 48 to 52 s | `6c08db35…`, `f4768031…`; `bb878f27…` |

- **The whole tile rendered** within the rule: 960 RAWs, peak private 31.9 GB, lowest available 20.9 GB from 33.6.
- **F1-full is byte-identical to night 7's F1 master** (`24537c2e…`, rendered then by candidate 15). VERIFIED.
- Four first attempts failed at the seed copy (the night 9 backup folder was gone) and five were refused for memory
  just under 33 GB; all were rerun. The tile's own restoration: green cutoff 0.452 (fitted 0.440) from 34 tiles,
  target 0.70 px; stillness 0.186 / 0.174 px rms (base members, across / down). F1: green 0.724, 0.61 px,
  0.115 / 0.055 px. [results/render-restoration-lines.txt](results/render-restoration-lines.txt).

## Method, with every choice

[scripts/detail.py](scripts/detail.py). The 2026-11-23 C1 method (`object-detail.py`): signal S(f) is the real part
of the cross-spectrum of the odd and even half-stacks, noise N(f) the auto-spectrum minus S (one half's noise), luma
of the linear masters, each tile over its own mean (contrast units), Hann window. Changes, each a reviewer's target:
- **Matched areas.** Each 512 px close-up tile is paired with the 1x tile of the same subject area (180 px) through a
  fitted similarity (SIFT, then phase correlation of rotated and scaled patches). Frequencies are in the subject's
  units: cycles per close-up pixel; the 1x picture's divided by m, so its Nyquist is 0.5 / m = 0.175.
- **Tiles by depth, not by texture.** A pair is kept when both pictures' depth maps (`result.depth.tif` of the full
  render) put a confident peak strictly inside their bands over at least half the cells. Dropped: clipped tiles (luma
  within 2 % of the half's maximum; and, per channel, any channel within 2 % of its maximum in either half: a
  pinned glint loses modulation and reads as lost detail), and dark tiles. The pairs lie on the raised leg and the
  head ([crops/orientation-overlay-tile-pairs-and-F1-warped.png](crops/orientation-overlay-tile-pairs-and-F1-warped.png));
  F1's focus index at them is 43 to 54 of 61, not at its band's end ([results/pair-depths.txt](results/pair-depths.txt)).
- **The halves re-registered per tile.** Halves are separate renders; their anchors differ by 120 to 400 ppm in
  scale ([results/halves-geometry.txt](results/halves-geometry.txt)), so the tile's halves sit 0.9 px apart (median).
  Each tile's even half is shifted onto the odd by a phase ramp (no resampling), fitted on the cross-spectrum's
  phase below 0.2 cycles/px. Without it the reading is 1.40 [1.10, 2.08] and the null 0.59: a misregistration trap.
  Left in: the scale's change across one tile, at most 0.2 px end to end.
- **The reading**: S and N are medians over the pairs per bin; f10 is where S / N falls to 10 (log-linear between
  bins); the ratio is f10 close-up over f10 1x. Interval: 400 bootstrap draws of the pairs.
- **Fooled up** by anything that adds coherent structure to both halves of the close-up but not the 1x (shared
  sensor pattern; the flat controls bound it) and by more light per subject area (stated, and read at equal light).
  **Fooled down** by misregistration inside a tile and by 1x tiles that are partly out of focus. **Blind** to any
  linear filter after the noise (blur, sharpening, the restoration): it measures detail above noise, not crispness.
- **Level.** Contrast units make the reading independent of a gain (planted x0.5: 1.000). The light itself differs:
  the close-up's level per pixel is 0.36 of F1's and 0.32 of F2's on the pairs, so 2.93 and 2.59 times the light per
  area of subject (x m squared). At equal light per area the close-up's S / N falls by that factor; the same curve
  read at a threshold of 29.3 and 25.9 gives 1.81 and 1.70. DERIVED, [results/levels.txt](results/levels.txt).

## Controls first (MEASURED)

| Control | Reading | Expected |
| --- | --- | --- |
| Flat: ground tiles, S / N above 0.3 of Nyquist (close-up, 1x) | median 0.011, 0.022; max 0.038, 0.091 | far under 10 |
| Flat: defocused subject tiles (close-up, 1x) | median 0.011, 0.495; max 0.079, 2.8 | under 10 |
| Synthetic shift of 0.37 / -0.21 px between halves ([results/selftest.txt](results/selftest.txt)) | found 0.367 / -0.204 | the plant |
| Synthetic pair: level x0.5, blur after the noise, sharpening | 1.000, 1.001, 0.998 of base | 1 |
| Synthetic pair: blur sigma 1 px before the noise | f10 0.0833 | predicted 0.0836 |
| Synthetic registration: 2.8 x, 0.5 degrees | 2.8000, 0.499 degrees | the plant |
| Tile: each half reduced 2.85 x and enlarged (Lanczos) | 1.24 (F1), 1.12 (F2) | under 1.4 |
| Tile: blur sigma 0.8 / 1.6 px before the noise | 1.53 / 0.91 | lower; predicted 1.67 / 1.14 |
| Tile: blur 1 px after the noise; sharpening; level x0.5 | 2.107, 2.105, 2.104 (none 2.104) | unchanged |
| Tile: white noise of 1 % / 2 % of the 99th percentile | 1.59 / 1.26 | lower |

The real blur plant reads lower than predicted because the halves' 0.9 px offset puts some signal into their
difference, which the plant keeps unblurred; on registered synthetic halves it matches the prediction.

## Results

Full tables: [results/summary-main.txt](results/summary-main.txt) (F1), [summary-main-F2.txt](results/summary-main-F2.txt),
[summary-null.txt](results/summary-null.txt), [summary-positive.txt](results/summary-positive.txt),
[summary-positive-top3.txt](results/summary-positive-top3.txt), [summary-single.txt](results/summary-single.txt).

| Reading (f10 in cycles per close-up px) | f10 close-up | f10 1x | Ratio [5 %, 95 %] |
| --- | --- | --- | --- |
| Tile against F1 (46 pairs) | 0.308 | 0.146 | **2.10** [1.97, 2.21] |
| Tile against F2 (42 pairs) | 0.307 | 0.158 | **1.95** [1.82, 2.04] |
| The same, at equal light per area of subject (DERIVED) | 0.265, 0.268 | | 1.81, 1.70 |
| Null: F1 against F2 on F1's field (723 pairs of 181 px) | 0.432 | 0.453 | 0.953 [0.946, 0.961] |
| 2026-11-23 f/5.6 pair, all tiles (227) | 0.247 | 0.141 | 1.75 [1.66, 1.84] |
| The same, the most textured third (75) | 0.248 | 0.138 | 1.80 [1.60, 1.95] |
| Four-shot against single shot, tile planes 72 to 112 (14), m = 1 | 0.301 | 0.205 | 1.47 [1.33, 1.59] |

S / N power at one subject frequency (tile against F1): at 0.131 cycles/close px (0.374 cycles/1x px) 366 against
19.6; at 0.156 (0.445) 218 against 6.0; the 1x picture has nothing past 0.175; the close-up falls to 10 at 0.31 and
to about 1 at 0.39. Its restoration fit puts the green cutoff at 0.44 to 0.45, so detail above noise ends at about
0.7 of the optics' cutoff.

Four-shot against single shot by band ([results/single-bands.txt](results/single-bands.txt)): signal power 1.6 to 2.3
times the single shot's in 0.05 to 0.35 cycles/px, noise power 0.58 to 0.24 of it; S / N 2.8 to 7 times. Why the
single shot carries less signal even at 0.05 to 0.15 cycles/px is not traced (candidates: demosaicking, 10 s of
sway against 2.5 s, glints clipped in the base exposure that the clip mask did not catch).

## Depth, time and disk (for the next decision)

- **Depth left out** (DERIVED, from the rig lane's unreviewed sweep: in focus 56225 to 60153): 56225 to 58180,
  about 116 planes at step 17, about 1.7 to 1.9 mm at 0.88 to 0.96 um per focus unit (the scoping's DERIVED scale).
  The tile itself spans 2023 units, about 1.8 to 1.9 mm. On the pictures: the far legs and the tarsus are soft.
- **Per tile, measured** ([results/facts-tile.txt](results/facts-tile.txt), [facts-single.txt](results/facts-single.txt)):
  120 planes, 35.3 minutes from the first capture to the last group (17.7 s a plane) after a 15-minute hold settle,
  960 RAWs, 29.83 GB (0.249 GB a plane). The single-shot arm: 14.4 s a plane, 0.075 GB a plane.
- **A whole-depth tile at these settings** (DERIVED): 56225 to 60220 at step 17 is 236 planes, about 70 minutes of
  capture (15 + 70 minutes fits one hold's 90-minute cap, barely) and 59 GB; single shot 57 minutes and 18 GB.
- **A whole weevil** (DERIVED, 14 to 16 tiles each of at most the whole depth): 0.8 to 0.9 TB and 16 to 19 hours of
  capture, an upper bound; the scoping's middle figure was 0.8 TB and 15 hours.
- **Render**: the 960-RAW tile peaked at 31.9 GB private with 20.9 GB still available; a 236-plane tile (about 1 900
  RAWs) is not tested (UNVERIFIED).

## What is not checked

- One tile, one weevil, one night. The comparison covers the raised leg and the head, where night 7's band and the
  tile's band overlap; the pronotum top was out of night 7's band.
- No second close-up capture, so the close-up's own capture-to-capture spread is unknown; the 1x side's is about
  5 to 7 %.
- The halves are separate renders; a per-tile shift is removed, the scale's change across a tile is not.
- The single-shot comparison rests on 14 pairs and base exposures only; the product could not render the single-shot
  arm as captured. The owner's look and the HDR export were not applied: the crops use the CLI's default finished
  picture and one linear transform.
- The 2026-11-23 reading of 1.96 is not reproduced (1.75 to 1.80 here). Later (2026-12-21): the measure's limits,
  and where 1.96 came from, are in the quality hunt's log, Q80
  ([section 11.8](../../docs/proposals/2026-12-quality-hunt-log.md#118-found-by-the-close-ups-preflight-on-the-pc-and-its-review-2026-12-21)).
- Not independently reviewed.

## Isolation, disk and machine

- Nothing written into any capture folder or the owner's library; the D: captures were read once each into scratch
  and the copies deleted after their renders. No desktop, receiver, rig or Pi touched. Every render under `gpu.lock`.
- Scratch kept for the review (rule 58): `C:\strehl-scratch\impl\step0-analysis\render\` (about 18 GB: every master,
  depth map and log, the full renders' finished pictures). The arms are hard links (`...\arms\`); the half-stacks'
  sRGB pictures were deleted. C: 127.7 GB free at 06:55.

## Files

- [scripts/](scripts/): `arm.py`, `render.py`, `batch.py`, `queue1.txt`, `queue3.txt`, `run-1123.ps1`,
  `make-arms.ps1`, `detail.py` (the estimator), `selftest.py`, `summary.py`, `halves_geometry.py`,
  `levels_and_equal_light.py`, `single_bands.py`, `crops.py`, `make-crop-cfgs.py`, `web.py`, `check_overlay.py`,
  `preview.py`, `facts.py`, `inspect_events.py`, `list_caps.py`, the `cfg-*.json` configs.
- [results/](results/): every reading's JSON and log, the summaries, renders, levels, geometry, facts, self-tests.
- [crops/](crops/): 384 px strips (`lin` and `photo`) at five places for the tile and four for the single-shot
  arm, the Web strip, the orientation overlay, and `*-crops.json` with origins and gains.

Reproduce: `make-arms.ps1`; `python -I batch.py queue1.txt`; `run-1123.ps1`; `python -I batch.py queue3.txt`; then
`python detail.py cfg-<name>.json ../results/detail-<name>.json` for `main`, `main-F2`, `null`, `positive`,
`positive-top3`, `single`; `summary.py`; `make-crop-cfgs.py`; `crops.py`; `web.py`.
