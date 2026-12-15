# Review of the region-recipe survey (impl/restore-short 3fee5fa7e..f35d26bf6)

Independent review of [region-recipe-survey.md](../region-recipe-survey.md) on `impl/restore-short` at f35d26bf6.
Reviewer's branch `impl/review-step`. Pictures, scripts and results in
[region-recipe-survey/](region-recipe-survey/).

Read only: the desktop's catalog `%LOCALAPPDATA%\strehl\projects.json` (last written 2026-12-07), every catalogued
run's `render.log` and `region-recipe.json`, the affected weevil run's folder, the weevil capture's listing and the
export files' sizes and times in `D:\edited\macro\insects`. Nothing written there, nothing linked, no desktop opened.
Re-measured: the lane's two kept masters (`C:\strehl-scratch\impl\restore-short\rr\out\asis` and `first`),
developed here with the photograph's own saved edits by candidate 10's `strehl develop --recipe` (a copy of
`result.strehl-edits.json`). No new render; no timings.

## Verdict

- **The survey is right.** Two photographs, the weevil and the golden beetle, both re-stacked from Develop on
  2026-12-05, both the latest run of their stack, and both the source of the latest exports of those photographs.
  No other photograph was stacked this way, and none was later stacked again cleanly. VERIFIED.
- **The capture was not touched.** No file in it was created or modified after 2026-12-05, and there is no sidecar
  or map in it. VERIFIED.
- **The gain is real at 100 % and gone at Web size.** The first stack carries 1.23 times the as-it-was power in
  0.15 to 0.30 cycles/px and 1.60 times in 0.30 to 0.41 (median of 115 textured tiles; the 10th percentile is
  0.91 and 0.86, so not every tile gains). Through the owner's Web
  preset the two are the same within 3 %. The lane's "1.04 and 1.12 at Web size" is not confirmed.
- **The restored arm brings no defect I can find.** No added rings (a measure that passes its planted control), no
  change in colour-edge sharpness, and the ground black in both. Red sits about 0.14 px further from green at strong
  edges, which is well below a planted 0.5 px and not visible at 2x.
- **What to send the owner:** my neutral pair (pictures 1 and 2 below), not the lane's detail pair, which was chosen
  on the arm under test.
- **The golden beetle:** I expect the same outcome. The owner already has a clean export of it from 2026-12-02.

## 1. The survey (VERIFIED, `scripts/survey_check.py`, `results/survey-check.txt`)

- **Counts.** 35 catalogued runs, 33 with a folder. 16 are four-shot: 14 unaffected and 2 given `--region-recipe`
  with colour carry off. 17 are single-shot. Recipes on all 6 runs that had one hold no regions; 0 real region
  repairs. The same as the lane.
- **The two runs.** `strehl-1796502948836-8236-1` (weevil, `stack-1795460665629-8651`, 12-05 12:35) and
  `strehl-1796501579584-8236-0` (golden beetle, `stack-1796268703331-23913`, 12-05 12:12). In each, line 3 carries
  `--region-recipe`, the last colour carry line is "off for this render ... region repair is on", the last
  restoration line is "off ... colour carry is off", and the recipe has 0 regions. Build `desktop-589fd3971b953348`.
- **Current result and latest exports** (`scripts/exports_all.py`, `results/exports.txt`). Each affected run is its
  stack's latest. The catalog ties the latest exports to them:
  - glitter-weevil `Web (4)` and `HDR (3)`, 12-05 12:38 and 12:53;
  - green-scarab `Web-2` and `HDR-2`, 12-05 12:17 and 12:32.

  The files on disk match the catalog's sizes and times.
- **Stacked again cleanly, or the reverse.** Neither stack was stacked again after 12-05. Each has an earlier clean
  run whose exports are still on disk:
  - the golden beetle on 12-02 (`green-scarab-result-Web/HDR.avif`, restored);
  - the weevil on 11-23 (`glitter-weevil-result-Web/HDR.avif`; colour carry on, restoration not applied then).

  Two more things the lane did not say, both in the catalog:
  - A second weevil capture, `stack-1795476520452-8651` (11-23 15:51), was restored and exported as
    `glitter-weevil-result-Web (3)` and `HDR (2)` on 11-24. It is not affected.
  - The 12-05 18:08 `green-gold-scarab-result-Web/HDR.avif` exports, from the unaffected scarab `stack-...650`, took
    the same file names as the 11-21 exports of another stack and replaced them on disk.

  Neither changes the finding.

## 2. Claim 4: the capture read in place

- `D:\StrehlCaptures\stack-1795460665629-8651` holds 824 files: the RAWs, `events.jsonl`, `manifest.json`,
  `result.json`, `transfer-receipts.jsonl`. No file has a creation or modification time after 2026-12-05; the newest
  non-RAW file was last written 2026-11-23 11:26. No warp map, journal or other sidecar is there. VERIFIED
  (listing).
- The lane's `render.py` gives every render a fresh private `STREHL_CACHE_DIR`, where the warp map, group journal and
  store land, and compares the capture's listing before and after (equal, `renders.txt`). It does not set
  `STREHL_WARPMAP`. The fresh cache is the same isolation every lane and review used today. ARGUED it is sufficient;
  VERIFIED nothing landed in the capture.

## 3. The picture (the weevil; MEASURED unless said)

Both masters developed with the photograph's saved edits (SDR sRGB, 16 bit, the one display transform). The frames
coincide: phase correlation 0 px at 6 windows.

| Measure | As it was | First stack | Control |
| --- | --- | --- | --- |
| Green power, first over as it was, 0.15-0.30 / 0.30-0.41 cycles/px, 64 px textured subject tiles (115), 10th / median / 90th | | 0.91 / 1.23 / 1.57 and 0.86 / 1.60 / 2.43 | |
| Web size (2546 px, Mitchell, the preset's sharpening, the saved edits), the same tiles, 0.06-0.15 / 0.15-0.30, median [10th, 90th] | | 0.97 [0.94, 0.99] / 1.01 [1.00, 1.03] | |
| Rings at the strongest edges (dark side 1 to 4 px out against 6 to 8 px out, over edge height), median / 10th / 1st | 0.014 / -0.64 / -8.0 | 0.017 / -0.52 / -6.1 | as it was with a strong unsharp mask: -0.16 / -2.31 / -22.3 |
| Colour edge sharpness, red / blue over green (4000 edge patches) | 1.52 / 0.86 | 1.57 / 0.85 | first with red blurred 1 px: 0.57 |
| Colour registration at edges, red / blue against green, median px | 0.20 / 0.15 | 0.34 / 0.19 | first with red moved 0.5 px: 0.94 |
| Ground (darkest 5 % of tiles), developed 8-bit mean / rms / 99.9th | 0 / 0 / 0 | 0 / 0 / 0 | |

- **Where the gain is:** in the scales' fine texture and sparkle, over most of the subject (the median textured
  tile gains 1.60 times in the finest band; a tenth gain nothing). At native size it is subtle ([1-weevil-texture-native.png](region-recipe-survey/1-weevil-texture-native.png));
  at 2x the first stack's scales have firmer edges ([2-weevil-texture-2x.png](region-recipe-survey/2-weevil-texture-2x.png)).
  At Web size I cannot tell them apart ([4-weevil-web.png](region-recipe-survey/4-weevil-web.png)). ARGUED (eye).
- **Defects:** none added.
  - No ring: the first stack's undershoot at strong edges is smaller than the as-it-was arm's, and the measure moves
    by a factor of 3 for a planted unsharp mask.
  - No colour-edge change: red and blue edges keep their sharpness relative to green in both arms; the measure
    drops to 0.57 for a 1 px red blur.
  - Red shifts against green by 0.14 px more in the first stack, a third of what a planted 0.5 px adds, and nothing
    shows at 2x on the edge with glints ([3-weevil-edge-glint-2x.png](region-recipe-survey/3-weevil-edge-glint-2x.png)).
    The cause is not separated (the restoration's per-channel cutoffs or the measured colour). MEASURED; ARGUED
    (invisible).
  - Ground pure black in both after the edits.
- **What colour carry changes on a coloured edge, here:** not the colour edge's sharpness relative to luma, which
  stays the same, and not the false colour this measure can see. The visible change is the luma detail, which the
  restoration (which needs colour carry) adds. The lane's fringe measure, which failed its own control, is replaced
  by these two, which pass theirs.
- **Is "first stack" what the fixed re-stack renders?**
  - The engine's arguments: the owner's run (log line 3) is `stack <capture> --merge pyramid --srgb --out ...
    --linear-master ... --region-recipe ...`. The lane's first stack is the same without the last flag.
  - The desktop's environment, as the lane's `render.py` sets it, is the one earlier reviews checked against
    `jobs.rs`.
  - Two things can still differ:
    1. The desktop runs on the owner's shared cache. Its stored lens values will be whatever they are on the day;
       today they give the stored f/5.6 value the first stack used.
    2. The installed build on that day.

  ARGUED: the same picture if the store and engine are unchanged.
- **The owner's own export will differ by more than this.** The 12-05 build is gone. A re-stack now also brings
  every engine change since 12-05. The lane's two arms, both on candidate 10, isolate colour carry and restoration
  alone.

## 4. Which crops to send

- Lane's pair 1 (detail): the right display transform, native 384 px, origins recorded. But its place was chosen on
  the first stack, as the window with the most power in the finest band, so it is where the first stack is best.
  Telling, not fair.
- Lane's pair 2 (edge): fair, and shows nothing.
- Lane's pair 3 (ground): all black; tells the owner nothing.
- **Send mine:** pictures 1 and 2. Their place is chosen on the as-it-was arm, by mid-band texture, which is neutral
  to the bands the arms differ in. Native 384 px and the same place at 2x by pixel repetition. Both developed with the
  photograph's own edits; origins in [crops.json](region-recipe-survey/crops.json). Add picture 4 with the plain
  statement that at Web size nothing changes.

## 5. The golden beetle

No reason found to expect a different outcome. Its whole stack is restored on the same stored f/5.6 value (21
usable tiles; `reviews/restore-short-2.md`), with colour carry on, in its own clean 12-02 run and in today's build.
Two differences:
- It is glossier: most of its tiles are near clipping, and its highlight groups are fused, so the gain may be
  smaller and concentrated away from the glints.
- The owner already has a clean export of it from 12-02, but made by that day's build.

UNVERIFIED by a render.

## Labels

| Claim | Label |
| --- | --- |
| Two affected runs, counts as the lane's, both the latest run and latest exports | VERIFIED |
| Capture untouched | VERIFIED (listing) |
| Native gain 1.23 / 1.60 (median, 115 tiles) | MEASURED |
| Web size: no gain (0.97 / 1.01) | MEASURED |
| No rings, no colour-edge change, ground black | MEASURED (controls pass) |
| Red-green registration +0.14 px, invisible | MEASURED / ARGUED |
| First stack equals the fixed re-stack, store and engine unchanged | ARGUED |
| Golden beetle: same outcome expected | ARGUED |
