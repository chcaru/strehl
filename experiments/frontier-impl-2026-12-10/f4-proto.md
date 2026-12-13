# Lane f4-proto: hairs that cross detail behind them (plan rank 8, F4), on pictures

**Closed on 2026-12-13, about 15:30. The architect's decision: F4 is not built.** The defect is not visible at
native scale on two subjects, the prototype's worst fault is, and an engine version needs F1's two-peak
product, which is stopped. The owner was sent `owner-1` and `owner-4` so that the owner's eye has the last word
on "not visible". The scratch folder was deleted at closing (see "Rebuilding what was measured").

Brief: [briefs/f4-proto.md](briefs/f4-proto.md). Base: main `ebebedd52` (candidate 7's code). Python only; no
engine code; no cargo build. Scripts and small results in [f4-proto/](f4-proto/); pictures in
[f4-proto/pictures/](f4-proto/pictures/).

## The plain answer

**No. The owner would not see the change** in the places looked at, on two subjects.

- The defect exists and can be measured. The census exhibit (a moth hair over a tuft, master (8540, 5288)) is
  still broken in candidate 7's picture: over about 16 px where it crosses the tuft, today's master follows
  the hair's own plane at 0.51 to 0.64 correlation and half its contrast, against 0.9 or more elsewhere on the
  hair (MEASURED). It shows at 3x with a gain of 4. At 1x in the photograph's own tone the place is dark (mean
  28 of 255) and the break is not seen (ARGUED: my eye, not the owner's).
- A visibility control makes the point. At the same place a break of the worst kind was planted (24 px of the
  hair replaced by the plane focused on the tuft). At 1x it is hard to tell from today; at 3x it is plain
  (`pictures/control-*`). Today's real breaks are milder than the plant.
- On the harlequin beetle the master draws 87 to 100 % of the crossing hair pixels whole (MEASURED, counter
  validated there).
- The prototype repairs a planted defect against a known truth (fine-band error on the hairs 4 to 22 % lower,
  9 of 9 cases) but is 1 to 6 % worse than the stand-in fold where nothing is broken (9 of 9). On the real
  crops it adds dark specks, blotches at glints and notches along edges that are visible at 1x
  (`pictures/owner-4-*`, `owner-3-*`). Its worst fault is more visible than the defect it removes.

**Recommendation:** do not build F4 in the engine now. Reopen it only if the owner points at a broken hair in
a picture. The stop the brief allows ("if you cannot find the defect at native scale, say so and stop") applies
to visibility; steps 2 to 4 were run as well because they were cheap and they confirm it.

## What was run

Every command was run from `experiments/frontier-impl-2026-12-10/f4-proto/` in this worktree, Python 3.12.10,
numpy 2.4.4, scipy 1.17.1, scikit-image 0.26.0, rawpy 0.27.0. Scratch: `C:\strehl-scratch\impl\f4-proto\`.

**The renders (MEASURED).** The packaged candidate 7 CLI, copied to scratch:
`strehl-cli.exe` SHA-256 `a25a492891da8aee08861d8a84d606359cd70828ad2a6f986f0621771f04d2ed` (equal to
`C:\strehl-scratch\impl\integration\c7\package\strehl-cli.exe`). `render.py <tag> <capture>`: the desktop's
environment from `crates/strehl-ui/src/jobs.rs` with default settings (GPU fold auto, temporal energy off,
depth map on, in-focus tiles, highlight shift fallback, ground key, robust ground region, remosaic, refused
groups rebuilt, glints carried), `stack --merge pyramid --srgb --out result.tiff --linear-master master.tiff`,
a fresh private `STREHL_CACHE_DIR` deleted afterwards, `gpu.lock` held, 35 GB free checked first.

| Tag | Capture (read in place) | Subject | Planes | Free before | Wall, exit | master.tiff / result.tiff SHA-256 |
| --- | --- | --- | --- | --- | --- | --- |
| bfly8 | `D:\StrehlCaptures\stack-1796648455445-2293` | sunset moth, f/8 | 99 | 35.7 GB | 98.0 s, 0 | `128a5203...` / `05573d3b...` |
| harl | `D:\StrehlCaptures\stack-1795371396674-6430` | harlequin beetle | 162 | 36.4 GB | 67.5 s, 0 | `399b2d5b...` / `3b6515fd...` |

Full hashes in `f4-proto/results/renders/<tag>/sha256.txt`; the log heads and the warp maps beside them. GPU fold
on, RTX 5090. The first bfly8 attempt named an isolated `STREHL_WARPMAP` and stopped at once (exit 1 in 0.3 s:
a named map must already exist). The desktop names none, so the renders isolate alignment by the private cache
alone; the cache's warp maps were copied out before it was deleted.

**Crop stacks (MEASURED).** `nominate.py` ranked 400 px tiles by depth steps in the render's depth map times
fine detail; `sheet.py` showed them; hairy ones were chosen by eye. `crops.py <tag> <capture> <boxes.json> 6`
restored each plane's base four-shot group into scratch (capture read only), decoded with rawpy
(`raw_image_visible` copied inside the context) and resampled every plane onto the master's lattice through the
render's own map: the census lane's `frames.py` method, one decode per group for all boxes. 99 planes in about
90 s, 162 in about 150 s, exit 0. bfly8: 10 hairy crops, the census exhibit's leg crop and hair-over-wing crop
(found again by normalised cross-correlation of the census pictures with today's master, 0.832 at (8400, 5200)
and 0.808 at (6540, 3220)), and two control crops (hair fringe over the black ground; wing scales with no
hair). harl: 8 crops of legs, antennae and setae over the elytra. The planes are unrestored and nominally
assembled, so they are softer than the master; the colour fit to the master is 3x3 per crop.

## Step 1: the defect and the counter

**The counter took five versions; each earlier one failed a control or a look** (all MEASURED):

1. Two-peak blobs (`survey.py`): its "broken hairs" were noise in dark gaps between scales (bfly8 n06) and glints
   on orange scales (n08), seen at 3x (`pictures/bfly8-n06-*`, `bfly8-n08-*`). Dropped.
2. Hairs as in-focus ridges, the layer behind as the strongest plane 6 or more planes back: a planted break was
   found 0 times in 4. The "layer behind" was the hair's own defocus tail.
3. The layer behind as a separate peak with a valley: no crossing at the exhibit. At a hair's own pixels the
   hair's energy hides the tuft; every exhibit hair pixel had one peak. Fixed by pooling the energy over 4 px.
4. Hair threshold 4 x the crop median: it missed the exhibit hair (2 to 3.4 x). Lowered to 1.5 x.
5. Segments split at branch points removed exactly the crossing. Replaced by per-pixel clusters.

The final counter (`hairs.py`): hair = thin ridge in focus at plane kr (twice as strong as 6 planes either side),
skeleton pieces of 20 px or more spanning 15 px or more; it CROSSES detail when a separate layer at least 6
planes behind holds a quarter of its energy; a crossing pixel is LOST when today's master correlates with plane
kr's band under 0.6, or draws it at under 0.6 of the crop's usual hair contrast, and follows the back or fades;
a BREAK is 5 or more connected LOST skeleton pixels. Traced along the exhibit hair: correlation 0.91 to 0.99 and
relative contrast 0.88 to 0.99 away from the tuft, 0.51 to 0.64 and 0.45 to 0.58 across it (MEASURED).

**Controls** (`step1.py`, `results/step1-final-log.txt`, exit 0). A planted break: 16 px of a whole crossing hair
replaced by its back plane; must be found. A planted whole hair: a break's pixels replaced by the front plane;
must clear. The truth of the synthetic control (step 2) is a third: an unbroken hair by construction.

| Crop | Crossings | Breaks | Crossing px lost | Planted break found | Planted whole still flagged | Counter valid |
| --- | --- | --- | --- | --- | --- | --- |
| bfly8 leg (census exhibit) | 29 | 8 | 29 % | 6 / 7 | 0 / 8 | yes |
| bfly8 n05, n13, n14 (hairs over abdomen scales) | 13, 7, 13 | 1, 0, 2 | 14, 14, 11 % | 2/2, 1/1, 0/1 | 0/1, 0/0, 0/2 | yes |
| bfly8 fringe over black (control) | 3 | 0 | 5 % | 1 / 2 | 0 / 0 | yes |
| bfly8 n00, n08, n11 (hairs over orange and green scales) | 60, 40, 52 | 25, 26, 22 | 46, 49, 43 % | 6/6, 5/5, 6/6 | 6/25, 7/26, 8/22 | partly |
| bfly8 n01, n02, n03, hair-over-wing, n06 | 7 to 97 | 2 to 53 | 28 to 57 % | 6/7, 4/4, 5/8, 1/3, 0/0 | 17/34, 30/45, 28/53, 17/39, 2/2 | **no** |
| bfly8 wing with no hair (control) | 59 | 17 | 29 % | 1 / 7 | 16 / 17 | **no** |
| harl, 8 crops | 0 to 69 | 0 to 6 | 0 to 13 % | 32 / 34 in all | 2 / 11 in all | yes |

Where the crop is iridescent wing or thorax scales with glints, the counter fails its whole-hair control and
finds 17 "breaks" on a wing with no hair: there the per-pixel focus plane is incoherent and glints focus at a
virtual depth. Its counts there are not evidence. Where it is valid the defect is real and modest: 8 breaks in
29 crossings at the exhibit, 0 to 2 elsewhere on the moth, 0 to 6 per crop on the beetle (MEASURED).

**The eye** (ARGUED; my eye, the owner has not looked). Today's photograph at 1x at the exhibit, at the 12
largest breaks the counter names (`pictures/bfly8-largest-breaks-today-vs-frontplane-s96-x2view.png`) and at
the densest break windows of six crops: no hair is seen in pieces with the background drawn through the gap.
The exhibit's break needs 3x and a gain of 4 (`pictures/bfly8-leg-photo-planes-72-79-84-87-...-gain4.png`,
`bfly8-today-photo-x8540-y5288-s96-x4view.png`). The planted-break control at 1x
(`pictures/control-bfly8-leg-today-plantedbreak-rule-x8500-y5240-s200.png`) is hard to tell from today; at 3x
(`control-...-s120-x3view.png`) it is plain.

## Step 2: a control with a known truth

`synth.py <gap> <background>` (`results/synth/`, `results/synth-sweep-log.txt`, exit 0). Real hairs from the
fringe over the black ground (every plane as recorded is the hair's own through-focus picture) laid `gap` planes
in front of a real single-layer texture from the same stack, composited by the occlusion model of census 4.1
with the measured law (0.742 px per plane); hair light scaled so the hairs read against the background (gain
1.5 to 4.4, recorded). Truth = the hair at its sharp plane plus (1 - matte) times the background at its sharp
plane. "Today" here is a stand-in pyramid fold (seven levels, energy to the fourth), not the engine: with that
power it did not break the planted hairs (0 to 2 breaks), so a fourth arm plants the defect: BROKEN = the truth
with every crossing hair replaced by the plane focused behind. Rms error against the truth on hair pixels
(matte over 0.3), plain / fine band, in units of the truth:

| Gap, background | Stand-in | Rule on it | Broken | Rule on broken | Placebo on broken (8 planes off) |
| --- | --- | --- | --- | --- | --- |
| 8, abdomen n13 | 0.243 / 0.489 | 0.247 / 0.493 | 0.132 / 0.272 | 0.126 / 0.234 | 0.129 / 0.250 |
| 12, abdomen n13 | 0.266 / 0.541 | 0.283 / 0.555 | 0.223 / 0.435 | 0.210 / 0.392 | 0.226 / 0.459 |
| 20, abdomen n13 | 0.281 / 0.571 | 0.284 / 0.574 | 0.125 / 0.263 | 0.120 / 0.233 | 0.131 / 0.278 |
| 8, abdomen n05 | 0.273 / 0.463 | 0.278 / 0.468 | 0.165 / 0.310 | 0.155 / 0.269 | 0.164 / 0.310 |
| 12, abdomen n05 | 0.301 / 0.522 | 0.308 / 0.531 | 0.243 / 0.462 | 0.226 / 0.414 | 0.253 / 0.479 |
| 20, abdomen n05 | 0.328 / 0.578 | 0.331 / 0.584 | 0.140 / 0.266 | 0.129 / 0.208 | 0.144 / 0.272 |
| 8, wing | 0.325 / 0.488 | 0.327 / 0.490 | 0.187 / 0.388 | 0.180 / 0.356 | 0.205 / 0.414 |
| 12, wing | 0.354 / 0.547 | 0.366 / 0.566 | 0.242 / 0.514 | 0.249 / 0.492 | 0.265 / 0.539 |
| 20, wing | 0.371 / 0.621 | 0.375 / 0.642 | 0.233 / 0.466 | 0.210 / 0.364 | 0.270 / 0.516 |

MEASURED: on a planted defect the rule lowers the fine-band error in 9 of 9 (4 to 22 %) and the plain error in 8
of 9; the placebo is worse than doing nothing in 7 of 9 (equal once, better once). Where nothing is broken the
rule is worse than the stand-in in 9 of 9 (by 1 to 6 %). The counter on the truth: 0 breaks over n13, 0 to 2
over n05, 0 to 6 over the wing (its false positives again); planted breaks in the truth found 37 of 49. Limits: the truth comes from the same model that made the planes; the stand-in is not the engine;
one hair window. Picture: `pictures/synth-gap12-n13-truth-standin-rule-broken-ruleonbroken-placeboonbroken-s200.png`.

## Step 3: the prototype on the real crops

`proto.py` (the rule) and `step3.py` (`results/step3/`, `results/step-all-log.txt`, exit 0). Where a hair crosses a
separate layer, the composite is `C = master + W [ g (F - U) - M (master - U) ]`: F the hair's own front plane
(one plane per piece of hair), U that plane's background under the hair by normalised convolution, M the matte
on the hair's core colour, W a 2 px feather. With full gates this is `M Fh + (1 - M) master`. Outside the feather
the composite equals today's master bit for bit on every crop (MEASURED: largest difference 0).

- Breaks, today -> rule -> placebo: leg 8 -> 1 -> 20; n05 1 -> 0 -> 3; n14 2 -> 0 -> 2; harl n00 6 -> 3 -> 13,
  n10 2 -> 0 -> 2, n15 2 -> 0 -> 5 (MEASURED; partly circular, because the rule inserts the plane the counter
  reads; the synthetic truth above is the independent test).
- The specification's continuity line on the exhibit hair (`exhibit.py`, `results/exhibit-log.txt`, exit 0;
  plane 87 where the specification says 86): share with correlation 0.6 or more, today 0.81, rule 0.91,
  placebo 0.81. Passes the specification's 0.9 narrowly, with the same circularity.
- Display change inside the feather through the crop's fitted photograph curve: up to 23 to 177 8-bit steps,
  99th percentile 7 to 75. The large values are the faults below, not hairs made whole.

## Step 4: its faults, shown

All at 1x unless named; one transform per picture (the photograph's own curve fitted per crop, residual stated).

- **Blotches at glints** (worst; `pictures/owner-4-harm-bfly8-hairs-over-orange-glints-today-vs-rule-x1152-y4576-s200.png`,
  curve residual 3.32): the orange glints under dark hairs break up into speckled patches. The planes carry
  no highlight or glint treatment, so the rule pastes clipped, untreated plane content.
- **Dark specks and fringes at scale edges** (`owner-2-*`, `bfly8-n05-today-plantedbreak-rule-...-x3view.png`, third
  panel): a front layer invented where there is none; scale edges read as hairs.
- **Dark notches along an edge** (`owner-3-harl-leg-over-elytron-...`, lower edge of the leg): matte errors where
  a thick body, not a hair, stands over the elytron.
- **Texture lost behind the hair:** not measured separately (UNVERIFIED).
- The counter's own false positives on glinting scales (step 1) are also where the rule changes most.

## For the owner: four crops (native, 200 px, today left, prototype right)

| Crop | Master origin | What to look at |
| --- | --- | --- |
| `owner-1-bfly8-leg-exhibit-today-vs-rule-x8500-y5240-s200.png` | (8500, 5240) | The best case: the long faint hair running down from the top right. Any difference? |
| `owner-2-bfly8-hair-over-wing-today-vs-rule-x6670-y3420-s200.png` | (6670, 3420) | Hairs over green wing scales: today's hairs already read whole; the right adds dark specks. |
| `owner-3-harl-leg-over-elytron-today-vs-rule-x1920-y1878-s200.png` | (1920, 1878) | Beetle leg over the elytron: same picture, except dark notches on the leg's lower edge at right. |
| `owner-4-harm-bfly8-hairs-over-orange-glints-today-vs-rule-x1152-y4576-s200.png` | (1152, 4576) | The harm: the orange glints under the hairs turn blotchy on the right. |

Both panels go through the same curve (the photograph's own, fitted master -> photograph per crop); its rms
residual against the real photograph is 0.31, 4.39, 0.40 and 3.32 8-bit steps.

## Step 5: what an engine version would need and cost (ARGUED)

- A per-pixel front and back depth: the second peak of the depth product (F1, stopped), or the pooled two-layer
  search used here, inside each candidate tile; a hair detector that does not take scale edges and glints for
  hairs (this lane's counter could not, on iridescent scales).
- The occlusion test of the specification (step 4) to refuse glints, and the glint layer's mask: without it the
  worst fault above is guaranteed.
- The front layer drawn by the fold itself (a second fold of the tile with a plane mask, as the specification
  says), so restoration, glint handling and the colour carry apply. Pasting planes, as here, is what makes the
  blotches.
- Cost: kept CFA crops of candidate tiles (about 360 MB by the specification's estimate), a second fold per
  candidate tile, the specification's own +5 % on a hairy subject (not measured here). Build: the specification's
  steps 1 to 9 with F1's product, about two to three weeks of lane work by this lane's estimate, plus a review and
  rule 51 timings. Not worth it on this evidence.

## The specification's acceptance lines (fold.md, F4)

| Line | Result |
| --- | --- |
| Flat control on the PLA print | not run (no engine version) |
| Must-fail: front planes removed; striped scarab reflection bit-identical | not run (no engine version) |
| Planted occlusion through the engine | not run; a Python planted control instead (step 2) |
| Continuity on the RAWs, exhibit hair, 0.9 or more | prototype 0.91 against today 0.81 (circular; step 3) |
| The count to 5 % or less | not run on the specification's definition; this lane's counter instead |
| Eye: native crops off and on at the exhibit and ten nominated tiles | exhibit and 12 largest breaks looked at by this lane; owner crops above |
| With F2 on | not run (F2 not built) |

## Files

- Scripts: `render.py`, `nominate.py`, `sheet.py`, `crops.py`, `f4lib.py`, `survey.py` (the first counter, kept
  because the record cites its failure), `view.py`, `hairs.py`, `step1.py`, `proto.py`, `step3.py`, `synth.py`,
  `compare.py`, `planes.py`, `lostview.py`, `breaksheet.py`, `plantview.py`, `exhibit.py`.
- Results: `f4-proto/results/` (per-crop JSON of the counter, the prototype and the control; logs; render
  identities, warp maps and box lists). Pictures: `f4-proto/pictures/` (added with `git add -f`).
- Scratch: `C:\strehl-scratch\impl\f4-proto\` (two renders 2.1 GB, crop stacks 5.3 GB, maps 0.3 GB) was deleted
  at closing with one `Remove-Item -LiteralPath`. **This departs from rule 55 on the coordinator's word:** no
  review is scheduled for an item that is not being built. What was measured is rebuildable instead (next
  section).

## Rebuilding what was measured

All from `experiments/frontier-impl-2026-12-10/f4-proto/`, with the scripts as committed. The scripts write to
`C:\strehl-scratch\impl\f4-proto\`; take the GPU lock rules of the contract for the two renders.

1. The CLI: copy `C:\strehl-scratch\impl\integration\c7\package\strehl-cli.exe` to
   `C:\strehl-scratch\impl\f4-proto\bin\strehl-cli.exe`; SHA-256
   `a25a492891da8aee08861d8a84d606359cd70828ad2a6f986f0621771f04d2ed`.
2. The renders (expected hashes in `results/renders/<tag>/sha256.txt`):
   - `python -X faulthandler render.py bfly8 D:/StrehlCaptures/stack-1796648455445-2293`: master.tiff
     `128a52033a6c437bf7de9e311525124edaa2512eac53a850f032b63d8a61cd06`, result.tiff
     `05573d3bffbb1362c609b9258fa4de07ecd5f7cc7c9f89a686271c400b7ae727`.
   - `python -X faulthandler render.py harl D:/StrehlCaptures/stack-1795371396674-6430`: master.tiff
     `399b2d5b639d9c5a2fb367b0f17ea39a5443cb0560cd8bea3df458ceee20c0f7`, result.tiff
     `3b6515fdb0d4b881d2e333cb754a0bcea1f4c83a0f016215e2edef6d2543348d`.
   - Then `python nominate.py bfly8 16 4` and `python nominate.py harl 16 4` (their output is committed as
     `results/renders/<tag>/nominated.json`).
3. The crop stacks: copy `results/renders/<tag>/boxes*.json` to `C:\strehl-scratch\impl\f4-proto\out\<tag>\`, then
   - `python -X faulthandler crops.py bfly8 D:/StrehlCaptures/stack-1796648455445-2293 <out>/bfly8/boxes.json 6`
   - `python -X faulthandler crops.py bfly8 D:/StrehlCaptures/stack-1796648455445-2293 <out>/bfly8/boxes2.json 6`
   - `python -X faulthandler crops.py harl D:/StrehlCaptures/stack-1795371396674-6430 <out>/harl/boxes.json 6`
   The 22 stacks' SHA-256 are in `results/crop-stacks-sha256.txt` (the npz container's bytes; the arrays are what
   the steps read). The plane placement reads the render's own warp map, so a crop rebuilds only on a render of
   the same master hash.
4. The steps: `python step1.py <tag> <crop names>` and `python step3.py <tag> <crop names>` (the crop names are
   the box names; logs in `results/step1-final-log.txt` and `results/step-all-log.txt`); `python synth.py <gap>
   <background>` for gaps 8, 12, 20 and backgrounds n13-x4992-y5760, n05-x4032-y5376, c-wing-x800-y1600
   (`results/synth-sweep-log.txt`); `python exhibit.py` (`results/exhibit-log.txt`). The owner crops:
   `compare.py` and `plantview.py` with the origins in their file names (commands in the sections above).

## Risks and limits

- The visibility answer is one person's eye on two subjects; the owner may brighten hairy regions in Develop,
  where the exhibit's break would be easier to see.
- The counter is valid only away from iridescent, glinting scales; the moth's wing and thorax crops are not
  evidence either way.
- The planes are unrestored and nominally assembled; the prototype inherits that softness and the lack of glint
  treatment, so its faults overstate what an engine version would make, and its benefit may understate it.
- The synthetic truth and the planes share one model; the stand-in fold is not the engine.
