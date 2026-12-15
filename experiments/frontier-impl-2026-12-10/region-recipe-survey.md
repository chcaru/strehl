# Region-recipe survey: the owner's photographs stacked without colour carry and restoration

Asked by the root on 2026-12-14, after the spot-tool review (`reviews/spot-tool.md` on `impl/review-spot`, round 5,
head 65396feca) found that the desktop sends any carried recipe as `--region-recipe`
(`crates/strehl-ui/src/jobs.rs` `render_command`), and that on a pixel-shift stack the engine then turns colour carry
off ("region repair is on") and the optical restoration with it. Lane restore-short, branch `impl/restore-short`.
Scripts and results: [region-recipe-survey/](region-recipe-survey/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED,
UNVERIFIED.

## The answer

**Two of the owner's photographs are affected, both re-stacked from Develop on 2026-12-05, and both exported:**

- the weevil, `stack-1795460665629-8651`, run `strehl-1796502948836-8236-1` (12:35), exported as
  `D:\edited\macro\insects\glitter-weevil-result-Web (4).avif` and `glitter-weevil-result-HDR (3).avif`;
- the golden beetle (exported as "green scarab"), `stack-1796268703331-23913`, run `strehl-1796501579584-8236-0`
  (12:12), exported as `green-scarab-result-Web-2.avif` and `green-scarab-result-HDR-2.avif`.

Both runs were given `--region-recipe`, both had colour carry off ("region repair is on") and the optical
restoration off ("colour carry is off"), and neither recipe holds any region at all, so neither had anything to
repair. VERIFIED from each run's own `render.log` and `region-recipe.json`. No photograph in the library has a real
region repair (0 of 6 recipes). The other 14 four-shot runs had colour carry on; 17 runs are single-shot (no colour
carry or restoration to lose); 2 catalogued runs have no folder left.

**In the picture** (section 2, the weevil, MEASURED): with colour carry and the restoration, as a first stack gives
them, its finest scale detail carries 1.27 and 1.57 times the power in the two finest bands, and its scales are
visibly crisper at native size; at the owner's Web size the gain is 1.04 and 1.12. The ground stays black in both.
What the owner would do is a re-stack once the fix is installed; the photograph's edits carry over (section 3).

## 1. The survey (read only)

**What was read.** The desktop's catalog, `%LOCALAPPDATA%\strehl\projects.json` (35 runs; last written
2026-12-07, the last run the owner stacked), and, for every run, only its own folder: `render.log` and, when
present, `region-recipe.json`. Every result folder of the library's own directories (`C:\Users\chris\Pictures\Strehl`,
the old Downloads folder) is in the catalog; a search for `render.log` under the owner's Pictures, Documents, Downloads,
Desktop, `D:\edited`, `D:\personal` and `D:\StrehlCaptures` found no other. Nothing was written there or linked into
them; no desktop was opened. Script [survey.py](region-recipe-survey/survey.py) (output
[survey.json](region-recipe-survey/survey.json)), table [table.py](region-recipe-survey/table.py).

**Where each fact comes from**, with the weevil's run as the example (`strehl-1796502948836-8236-1\render.log`):

- the date and the stack: the catalog's `created` and `label`;
- `--region-recipe` given: line 3, the desktop's record of the engine's arguments, which ends
  `"--region-recipe", "\\?\C:\Users\chris\Pictures\Strehl\strehl-1796502948836-8236-1\region-recipe.json"`;
- colour carry: the last `colour carry    :` line, here line 194: "colour carry    : off for this render -- on by
  default for pixel-shift stacks, but region repair is on (STREHL_CARRY_RGB=on makes that an error)";
- the optical restoration: the last `optical restore :` line that says ON with a target, NOT APPLIED or off, here
  line 195: "optical restore : off for this render -- on by default for pixel-shift stacks, but colour carry is off
  (single-shot colour cannot show the lens's cutoff) (STREHL_OPTICAL_RESTORE=on makes that an error)";
- four-shot: a `pixel shift     : REMOSAIC` line;
- the recipe: `region-recipe.json`'s `regions` (a real repair is an enabled region with a `source_range`, as
  `strehl-edit` `image.rs` reads it). The weevil's holds `"regions": []`, two heals and a spatial look; the engine
  reads no heals (`heals` appears nowhere in `strehl-cli`), so nothing in it needed `--region-recipe`.

For contrast, the butterfly's run of 2026-12-07 (`strehl-1796662060204-26336-0`, no recipe) reads at lines 989 and
990 "colour carry    : ON (default for pixel-shift stacks; ...)" and "optical restore : ON by default for
pixel-shift stacks with colour carry".

### Every run (VERIFIED, from the files above)

| Date | Stack | Run folder | Status | Four-shot | `--region-recipe` (log line 3) | Colour carry (log line) | Optical restoration (log line) | Recipe: enabled region with a source range |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-07 08:47 | stack-1796648455445-2293 | strehl-1796662060204-26336-0 | Saved | yes | no | ON (989) | ON (4314) | - |
| 2026-12-06 13:04 | stack-1796590004308-2293 | strehl-1796591045375-41072-0 | Saved | yes | no | ON (981) | ON (4245) | - |
| 2026-12-05 16:41 | stack-1796516720085-650 | strehl-1796517716087-30520-0 | Saved | yes | no | ON (1063) | ON (5474) | - |
| 2026-12-05 12:35 | stack-1795460665629-8651 | strehl-1796502948836-8236-1 | Saved | yes | yes | off: region repair is on (194) | off: colour carry is off (195) | no regions: no |
| 2026-12-05 12:12 | stack-1796268703331-23913 | strehl-1796501579584-8236-0 | Saved | yes | yes | off: region repair is on (208) | off: colour carry is off (209) | no regions: no |
| 2026-12-02 20:21 | stack-1796268703331-23913 | strehl-1796271674418-97020-0 | Saved | yes | no | ON (1446) | ON (7448) | - |
| 2026-11-26 09:48 | stack-1795713444768-14989 | strehl-1795715293316-42828-0 | Saved | yes | no | ON (1527) | ON (6600) | - |
| 2026-11-25 15:43 | stack-1795649995211-14989 | strehl-1795650207416-25060-0 | Saved | yes | no | ON (243) | not applied: optical restoration: 0 usable in-focus tiles (0 planned, 0 missing a r (684) | - |
| 2026-11-25 13:10 | stack-1795640925619-14989 | strehl-1795641052866-16852-2 | Failed | yes | no | ON (193) | off: its depth measurement failed: STREHL_FUSION=depth: 5 placed frames; a  (230) | - |
| 2026-11-25 12:27 | stack-1795638138175-14989 | strehl-1795638461629-16852-1 | Failed | yes | no | ON (157) | off: its depth measurement failed: STREHL_FUSION=depth: 6 placed frames; a  (194) | - |
| 2026-11-25 12:27 | stack-1795638138175-14989 | strehl-1795638421194-16852-0 | Failed | yes | no | ON (197) | off: its depth measurement failed: STREHL_FUSION=depth: 6 placed frames; a  (234) | - |
| 2026-11-23 15:51 | stack-1795476520452-8651 | strehl-1795477911678-55588-0 | Saved | yes | no | ON (1188) | ON (6176) | - |
| 2026-11-23 11:26 | stack-1795460665629-8651 | strehl-1795462016034-76572-0 | Saved | yes | no | ON (1547) | not applied: optical restoration: the diffraction cutoff is not measurable on this  (8005) | - |
| 2026-11-23 04:14 | stack-1795433406862-8651 | strehl-1795436071822-21884-0 | Saved | yes | no | ON (1345) | ON (5847) | - |
| 2026-11-22 10:44 | stack-1795371396674-6430 | strehl-1795373067952-16708-0 | Saved | yes | no | ON (1259) | ON (6556) | - |
| 2026-11-21 15:04 | stack-1795300522964-6430 | strehl-1795302244937-97304-0 | Saved | yes | no | ON (1411) | ON (8275) | - |
| 2026-11-09 08:34 | 101MSDCF | strehl-1794242079224-12992-0 | Saved | no | no | - | - | - |
| 2026-11-08 01:47 | 100MSDCF | strehl-1794131223145-68328-2 | Saved | no | no | - | - | - |
| 2026-11-07 11:09 | high-res-calibration-slide-2-cpl | strehl-1794078562558-64292-0 | Saved | no | yes | - | - | no regions: no |
| 2026-11-04 00:36 | 107MSDCF | strehl-1793781369068-68052-3 | Saved | no | no | - | - | - |
| 2026-11-04 00:33 | 107MSDCF | strehl-1793781183053-68052-2 | Failed | no | no | - | - | - |
| 2026-10-25 22:42 | 107MSDCF | strehl-1792993378520-75592-2 | Cancelled | no | yes | - | - | no regions: no |
| 2026-10-25 22:11 | 107MSDCF | strehl-1792991515818-75592-0 | Saved | no | no | - | - | - |
| 2026-10-22 23:18 | uncapped-IC-chip-cpl | strehl-1792736312703-45856-3 | Saved | no | no | - | - | - |
| 2026-10-22 23:15 | coffee-bubbles | strehl-1792736158805-45856-2 | Saved | no | yes | - | - | no regions: no |
| 2026-10-22 23:15 | coffee-bubbles | strehl-1792736133019-45856-1 | Saved | no | no | - | - | - |
| 2026-10-22 22:51 | 119MSDCF | strehl-1792734691011-45856-0 | Saved | no | no | - | - | - |
| 2026-10-21 21:17 | chia-seeds-cpl | strehl-1792642635457-44012-1 | Saved | no | yes | - | - | no regions: no |
| 2026-10-19 00:39 | star-sand-cpl | (folder gone) | | | | | | |
| 2026-10-18 18:10 | high-res-calibration-slide-2-cpl | strehl-1792372201872-50536-0 | Saved | no | no | - | - | - |
| 2026-10-18 17:16 | 104MSDCF | strehl-1792368986586-22840-2 | Saved | no | no | - | - | - |
| 2026-10-18 17:09 | 104MSDCF | strehl-1792368598430-22840-1 | Saved | no | no | - | - | - |
| 2026-10-18 13:50 | 102MSDCF | (folder gone) | | | | | | |
| 2026-10-18 12:41 | chia-seeds-cpl | strehl-1792352467252-48388-0 | Saved | no | no | - | - | - |
| 2026-10-18 11:29 | chia-seeds-cpl | strehl-1792348162163-41152-1 | Saved | no | no | - | - | - |

### The counts

| Class | Runs | Which |
| --- | --- | --- |
| Four-shot, given `--region-recipe` with nothing to repair: **no colour carry, no restoration, for no reason** | **2** | the weevil and the golden beetle, 2026-12-05 (both saved and exported) |
| Given a real region repair (an enabled region with a source range) | 0 | |
| Four-shot, no recipe: unaffected | 14 (11 saved, 3 failed) | 2026-11-21 to 2026-12-07 |
| Single-shot runs (4 of them given a recipe with no regions; there is no colour carry or restoration to lose) | 17 | 2026-10-18 to 2026-11-09 |
| Catalogued, folder gone | 2 | 2026-10-18 and 10-19 |

- Both affected stacks have an earlier, unaffected run: the golden beetle on 2026-12-02 (`strehl-1796271674418-97020-0`,
  colour carry and restoration ON) and the weevil on 2026-11-23 (`strehl-1795462016034-76572-0`, colour carry ON,
  restoration not applied then: "the diffraction cutoff is not measurable on this stack", no stored f/5.6 value yet).
  The owner's latest exports of both come from the affected re-stacks.
- Both affected runs were rendered by `desktop-589fd3971b953348` (line 10, `build`), installed on 2026-12-05.

## 2. The picture: the weevil, as it was against as a first stack

**Why the weevil.** Of the two, it has the finer scale detail (sparkling scales), coloured edges (blue body, turquoise
and gold scales against black) and, as a first stack, both colour carry and the restoration: its whole stack is
restored on the stored f/5.6 value (lane record `restore-short.md`, section 1). It is also the smaller capture (25 GB
against 33 GB).

**How it was rendered** ([render.py](region-recipe-survey/render.py), [queue.sh](region-recipe-survey/queue.sh)).
The installed build's command line, `C:\strehl-scratch\impl\integration\c10\package\strehl-cli.exe` (candidate 10,
`8cb96750...`), the desktop's default render settings, a fresh private cache with a fresh copy of the owner's store
and choices (`e5fb8436...`, `c67b6a05...`, copied at the start of this job) for every render, never the product's
cache; the GPU lock and 35 GB free first (the queue waited for memory other processes held). The
capture was read **in place**, not copied: a copy of its 199 four-shot groups is 25 GB, the whole of this job's
scratch budget, before any output. The render writes nothing there: the capture's listing (names, sizes, times) was
equal before and after every render (VERIFIED, [renders.txt](region-recipe-survey/renders.txt)). That is a
deviation from "a copy of only its frames"; it is the way this lane rendered whole stacks all day.

| Arm | Engine arguments beyond the defaults | Colour carry (log) | Optical restoration (log) | Master | `result.tiff` |
| --- | --- | --- | --- | --- | --- |
| as it was | `--region-recipe <the run's own region-recipe.json, copied>` | off: "region repair is on" | off: "colour carry is off" | `c3f838d2` | `0f943163` |
| as a first stack | none | ON | ON, stored f/5.6 value 0.876 (98 of 200 tiles, target 0.50 px, designed rise x1.70) | `b5f74401` | `57ad7cd6` |
| the null: the first stack again | none | ON | ON, the same | `b5f74401` | `57ad7cd6` |

- **Does "as it was" reproduce the owner's own result?** Not byte for byte: the owner's run used the build installed
  on 2026-12-05 (`desktop-589fd3971b953348`, line 10 of its log), which no longer exists on the machine (the oldest
  kept build is 2026-12-09's); candidate 10 differs from it in the fold and the pixel-shift assembly. On the linear
  masters (same size, 6336 x 9504): rms difference 0.20 % of the picture's bright level, 99.9th percentile of the
  difference 1.3 %, mean level 0.99982, 11 % of pixels identical; the same state (no colour carry, no restoration).
  So close, and the same defect. MEASURED. The owner's `result.tiff` is `27b06bf3...`, its master `a679824d...`.
- **The null:** the first stack rendered twice gives the same bytes (master and result), so every difference below is
  the arms' and the measures' null is exactly zero. MEASURED.
- **Development:** both masters developed with the photograph's own saved edits (`result.strehl-edits.json` of the
  affected run, equal in size to its recipe) by `strehl develop --recipe`, SDR sRGB, full size. The owner's exports are
  HDR AVIF (Rec.2020 PQ) at full size and at the Web preset (long edge 2546 px, Mitchell, sharpen 0.5 at 0.8 px); the
  crops use the SDR development as the one display transform, and the Web size is checked by number below.

**Crops** (native, 384 px each, left as it was, right as a first stack; places chosen by rule on the first stack's
master before comparing, [measure.py](region-recipe-survey/measure.py); origins in the JSON beside each; the arms
share their frame to within 1 px, phase correlation):

- [1-weevil-detail.png](region-recipe-survey/pictures/1-weevil-detail.png), origin (y 2624, x 4928): the finest scale
  detail on the subject;
- [2-weevil-edge.png](region-recipe-survey/pictures/2-weevil-edge.png), origin (4224, 5696): the blue body's edge with
  hairs against the black ground, the strongest coloured edge;
- [3-weevil-ground.png](region-recipe-survey/pictures/3-weevil-ground.png), origin (4288, 1600): flat ground, the
  control.

By eye the right is crisper in the scales and their sparkle; the edge crops look alike at this size; the ground is
black in both. ARGUED (inspection).

**Numbers** (linear masters, Hann-windowed 384 px, first stack over as it was; [measures.json](region-recipe-survey/measures.json)):

| Place | Green power 0.15-0.30 / 0.30-0.41 cycles/px | Chroma power over luma power, 0.15-0.41 | Mean luma / its spread |
| --- | --- | --- | --- |
| detail | **1.27 / 1.57** | 0.64 (2.30 to 1.49) | 1.005 / 1.034 |
| edge | 0.38 / 0.26 | 7.71 (1.99 to 15.36) | 1.006 / 1.052 |
| ground | 0.85 / 0.60 | (no signal) | both 0.000006 below zero / spread 0.000158 and 0.000162 |

- **Detail:** the first stack carries 1.27 and 1.57 times the green power in the two finest bands, and less chroma
  relative to luma there (the single-shot colour adds colour that is not in the scales). MEASURED.
- **At the owner's Web size** ([web.py](region-recipe-survey/web.py), the same place reduced to a long edge of 2546 px
  with Lanczos; the preset's sharpening not applied): 1.04 and 1.12 in the two finest bands it keeps; control 1.000.
  So still visible in numbers at Web size, smaller. MEASURED.
- **Edge:** at the blue edge the first stack's fine detail sits in the blue channel where the colour is (chroma power
  7.7 times) and less in green (0.38, 0.26). That is colour resolution, not a fringe, so this measure cannot say which
  has less false colour. A fringe measure just outside the outline ([fringe.py](region-recipe-survey/fringe.py)):
  colour 1.27 (as it was) against 1.25 (first stack) of the edge's level; a planted control (the first stack's red
  moved 1 px) reads 1.28, so the measure moves only 2.6 % for a 1 px fringe and the 1.7 % between the arms is not a
  finding. No fringe difference is shown either way. MEASURED (numbers), UNVERIFIED (fringe).
- **Ground (the control):** black in both (mean within 0.00001 of zero), the spread equal to 2.5 %; the first stack's
  ground carries less fine-band power (0.85, 0.60). MEASURED; why (the restoration's noise gate, the measured colour)
  ARGUED.

## 3. What the owner would do

Once the fix is installed (send `--region-recipe` only when an enabled region has a source range), a re-stack of each
affected photograph (Start from Develop with it open, as before) renders it with colour carry and the restoration,
and the photograph's edits carry over: the desktop writes the open photograph's recipe into the new run as its
`result.strehl-edits.json`, with its cleared dust dots (`jobs.rs`, the request's recipe; VERIFIED by reading), and
neither recipe has a region the fix would stop sending. Then export again, since the existing exports are the
unrestored pictures.

## Scratch

`C:\strehl-scratch\impl\restore-short\`: kept for the review, the two masters `rr\out\asis\master.tiff` and
`rr\out\first\master.tiff` (0.72 GB each) with their logs; everything else deleted (the store copy, the inputs, the
results and developed pictures). The six crops (three side-by-side pictures) are in
[region-recipe-survey/pictures/](region-recipe-survey/pictures/).
