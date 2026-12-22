# qf-glintsquares: small square outlines round bright glints

> **Status, 2026-12-22: parked.** Reviewed: FIT WITH CHANGES; the changes of section 8 had no further
> review. The switch `STREHL_GLINT_LAYER_RIM` is off by default and its code is on branch
> `impl/qf-glintsquares`, not on main. It is not for the next candidate unless the owner sees a gain.
> Timings (rule 51) are owed.

Ledger row `quality-fixes-qf-glintsquares-2026-12-21`, main 58c083483. Branch
`impl/qf-glintsquares`. Reviewed: FIT WITH CHANGES
([reviews/qf-glintsquares.md](reviews/qf-glintsquares.md)). The changes are in section 8; they had no
further review. Evidence in
[qf-glintsquares/](qf-glintsquares/).

## In short

- **What draws them (MEASURED).** Two steps together: the glint layer's split, then the colour
  smoothing. Take either away and the outlines go. The restoration does not draw them.
- **Are they in the published pictures?** Yes, in the green scarab and the dragonfly, at full size.
  One was found by eye in each. None was seen at Web size at the places looked at.
- **What a person sees.** In night 11's close-up a tiny pale square or ring at 100 %, full size. In
  the green scarab the frame is just visible at 100 %. In the butterfly, before and after look the
  same at 100 %. At Web size nothing.
- **Fix.** `STREHL_GLINT_LAYER_RIM=measured`, off by default. On night 11 the detector's count goes from
  43 to 3. Its cost is some light in the glint's weak channel (4.0 % of red on night 11, 7.9 % of blue
  on the green scarab, over 31 px) and a purple or red edge on some glints, seen at 8 x.
- **A second, separate rim (finding B)** is on single shots: clipped blue glints. Nothing was built.

## 1. The defect

MEASURED. Night 11 (`caps/night11/product/stack-1797591159745-115392`), candidate 23
(`strehl-cli.exe` sha256 54092a1e55f27006; corrected on 2026-12-22, the first version gave the hash
of the superseded first package), GPU fold, cutoffs given as 0.414 / 0.464 / 0.534 as in
the original render. It gives the original master's bytes, 80ffc13ca3668992. Runner and resolved
environment: [run.py](qf-glintsquares/run.py), `BASE`.

- The outline is 1 to 2 px wide and 6 to 13 px a side. It sits in the glint's weak channel: red on
  the weevil and night 11, blue on the green scarab.
- It follows the edge of the glint's core. It is square where the core is. It does not follow the
  CFA period, a tile or a pyramid level.
- Fine dark and pale lines about 2 px apart lie outside some glints. They are a separate, fainter
  effect of the restoration (section 3).

## 2. The count

Detector: [detect.py](qf-glintsquares/detect.py), linear masters. Its controls pass: planted squares
of 7, 9 and 12 px are found within 1 px; a round glint, an edge, a hot pixel, a hot quad, a disc and
a filled square are not.

"By eye" is the author's reading of every crop, for the small counts only.

| Master | Build | Same bytes from candidate 23? | Glints | Outlined | By eye |
| --- | --- | --- | --- | --- | --- |
| night 11 | candidate 22 | yes, rendered here (80ffc13c) | 903 | 43 | worst 15 seen: rims |
| green scarab | candidate 20 | yes, reference hash af2f8af5 | 12925 | 135 | worst 20 seen: rims, some ragged |
| butterfly | this branch, switch unset (542524b1) | expected (note 1) | 23557 | 309 | mild pale edges, few squares |
| butterfly, owner's file of 12-07 | desktop-6daa4aee | no | 24603 | 217 | the same kind |
| glitter weevil | candidate 20 | yes, reference hash 20206763 | 2322 | 15 | 14 rims, 1 clipped core (finding B) |
| dragonfly | candidate 20 | yes, reference hash 75458842 | 6429 | 5 | 2 clear squares, 1 unsure, 2 not |
| 12-06 ladder | candidate 20 | yes, 6816d8d2 | 1906 | 4 | 1 clear, 1 weak, 2 not |
| green-gold scarab | this branch, switch unset (704a43aa) | yes, reference hash | 1976 | 2 | 1 clear, 1 weak |
| single-shot control | candidate 22 | not checked | 1813 | 8 | all 8 are finding B |

Note 1: 542524b15043f69c is also the base build's hash for this capture in
[qf-chroma.md](qf-chroma.md). Candidate 23 itself was not run on it.

- Peaks of the outlined glints: 3.0 to 24.8 x white on night 11, 0.17 to 15.6 on the green scarab. All
  are at least 8 x the local body level, because the detector looks at nothing less.
- **The counts give a direction, not a size (MEASURED by the review, by eye).** The detector finds about 1
  ring in 7 on night 11 (43 of about 320) and 1 in 33 on the green scarab (135 of about 4,400). Many of
  the missed rings do not show in the finished picture, because their channel is out of gamut.
- False alarms: 4 of the 11 boxes in the three smallest counts are not outlines. The first report to
  the root called the single-shot 0.44 % the detector's false-alarm rate. That was wrong: those 8 are
  real rims of another kind.

## 3. The cause

### Arms

MEASURED on night 11, one switch at a time ([arms.py](qf-glintsquares/arms.py)). "Rim height" is the
median height of the box's weakest side at the 43 places.

| Arm | Outlined, whole frame | Of the 43, still outlined | Rim height |
| --- | --- | --- | --- |
| default | 43 | 43 | +0.203 |
| `STREHL_GLINT_LAYER=off` (restoration on) | 0 | 0 | -0.297 |
| `STREHL_GLINT_LAYER_RESTORE=off` (layer not split) | 5 | 4 | -0.075 |
| `STREHL_CARRY_RGB=raw` (no colour smoothing) | 2 | 2 | -0.105 |
| `STREHL_OPTICAL_RESTORE=off` (also stops the split) | 1 | 0 | -0.305 |
| `STREHL_RESTORE_GLINTS=guard` | 30 | 25 | +0.126 |
| `STREHL_HULL=unclamped` (unrelated) | 44 | 40 | +0.191 |
| `STREHL_SITE_LIFT=off` (unrelated) | 45 | 39 | +0.187 |
| `STREHL_RESTORE_NOISE_GATE=off` (unrelated) | 43 | 43 | +0.203 |
| `STREHL_GLINT_LAYER_SPLIT_CAP=32` | 3 | 0 | -0.282 |
| `STREHL_GLINT_LAYER_RESTORE=on` (layer restored, not split) | 1 | 0 | -0.282 |
| `STREHL_HIGHLIGHT_FUSION=off` | 0 | 0 | -0.021 |
| `STREHL_PIXEL_SHIFT=member1` (one shot of each group) | 0 | 0 | -0.099 |
| the fix, `STREHL_GLINT_LAYER_RIM=measured` | 2 | 2 | -0.105 |

- With the restoration on and the layer off the outlines are gone, so the restoration alone does not
  draw them. With the restoration off the layer is not split either, so that arm does not blame it.
- The split is the first half: not splitting, or splitting at 32 x, removes the outlines while the
  layer and the smoothing still run.
- The three arms marked unrelated keep them. In-focus alignment and the CPU fold
  had no arm. The HDR blend, the Lanczos clamp and the export filter act after
  the linear master, where the outlines already are.
- With highlight fusion off, and on single shots, the glints are blown to flat white blobs
  (green light x0.34 in 7 px), so there is no coloured core to outline. Fusion does not draw them.
- The fine outer lines are still there with the layer off and gone with the restoration off. They
  are the restoration's ringing at the glint's own cut (MEASURED by eye on the eight places).

### Mechanism

VERIFIED by reading, and matched by a planted model ([plant.py](qf-glintsquares/plant.py)).

1. `split_peaks` (`glint-layer.rs` 1522) cuts each channel of the layer at 4 x its own local body
   level and keeps the excess for later. A bright glint's green becomes a flat plateau with a sharp
   edge. The weak channel is often under its own cap and is not cut.
2. `smooth_chroma` (`colour-carry.rs` 98 and 117, sigma 1 px) sets red to green plus the blurred
   difference (red - green). At the plateau's edge the blur rounds the difference and green keeps its
   edge, so red gains `green - blur(green)`. That is positive just inside the edge and negative just
   outside.
3. `blend` (`glint-layer.rs` 1683) adds green's excess back unsmoothed. The core is green again and
   the lifted red stays as a pale line inside the edge of the cut.

- **Why a square, why that size:** the line follows the edge of the cut, and the cut is 6 to 13 px wide.
- **Why only the brightest:** only glints over 4 x the body level are cut.
- **Why not on single shots:** the layer's split and this smoothing run on four-shot stacks only.
- **The restoration's part:** it sharpens the plateau's edge first, so there is more to lend. In the
  model red's ring is 0.54 with it and 0.35 without, against a true 0.18.

### Prior art

- The split became the default on 2026-12-08
  ([glint-ship.md](../round-2026-12-08/glint-ship.md)) because it keeps glints small (1.164 against
  1.230). [gs3c.md](../software-round-2026-12-07/gs3c.md) records that the excess goes round the
  colour smoothing. Neither looked at red and blue at the edge of the cut. The outlines are a side
  effect of that default.
- Before the split the butterfly had 217 mild outlines (the 12-07 file), so the split is not the only
  source of a pale edge. It is the source on night 11.
- Unrelated: the 2026-12-09 "outline" fix (the subject's polygon), the restoration clip (`step`,
  which tiles the restoration measures itself on), the Lanczos clamp and the HDR gamut blend (both
  after the linear master, where the outlines already are).
- [qf-chroma.md](qf-chroma.md) measured the same smoothing lending colour across every hard edge. Its
  whole-picture filter failed on noise. The fix here acts only near a cut.

## 4. The fix

**This section describes the first build. The zone is now 1 and 3 px: section 8.**

`STREHL_GLINT_LAYER_RIM=measured`; unset or `off` is the old path. In the layer, red and blue stay as
measured to 3 px from a cut sample (the smoothing's reach) and return to the smoothed values by 6 px.
Code: `near_cut` and `smooth_chroma` in `glint-layer.rs`.

MEASURED, GPU fold, build of 83261f0a5 (`strehl-rim1.exe` sha256 8b8792c407b594f5). Later commits
change only a test and the switch's declaration.

| Picture | Off, same bytes | Outlined before, after | Peak | Light in 31 px, R / G / B | Pixels changed |
| --- | --- | --- | --- | --- | --- |
| night 11 | yes, 80ffc13c | 43, 2 | x0.995 | 0.986 / 1.001 / 0.998 | 0.70 % |
| green scarab | yes, af2f8af5 | 135, 16 | x0.999 | 1.000 / 1.000 / 0.984 | 7.6 to 8.0 % |
| butterfly | yes, 542524b1 (note 1) | 309, 92 | x0.999 | 1.001 / 1.000 / 0.995 | 12.4 to 13.1 % |
| dragonfly | yes, 75458842 | 5, 1 | x1.000 | 0.995 / 1.001 / 0.998 | 6.4 % |
| glitter weevil | yes, 20206763 | 15, 1 | x0.996 | 0.989 / 1.001 / 1.000 | 1.6 % |
| green-gold scarab | yes, 704a43aa | 2, 0 | x0.993 | 0.999 / 1.001 / 0.995 | 1.1 % |
| 12-06 ladder | yes, 6816d8d2 | 4, 0 | x0.996 | 1.000 / 1.000 / 0.991 | 1.2 % |

- **The butterfly's 92 are not what is left of the 309** (MEASURED by the review). Only 14 are among the
  309. The other 78 are new to the count: dips in a blue that BT.709 cannot hold (below zero), on orange
  and yellow scales. They do not show in the finished picture. There is no second cause. With no colour
  smoothing at all the count is 101. Do not read 309 and 92 as before and after.
- **Glint light.** In the central 7 px the weak channel falls (red x0.87 on night 11, blue x0.78 on
  the green scarab). That is mostly the false rim going: the 31 px box, which holds the light the
  smoothing moved, stays within 1.6 %. Green's half-peak size is unchanged on six pictures and
  4.51 to 4.65 px on night 11.
- **Cost.** [fringe.py](qf-glintsquares/fringe.py), on the changed pixels only. Colour speckle moves by
  -21 to +31 % by picture and channel; the dragonfly is the worst (22.0 to 28.8 and 29.6 to 35.4).
  Purple pixels rise on every picture, night 11 from 0.31 to 0.53 % of the changed pixels, the green
  scarab from 0.09 to 0.20 %. They are a thin purple line where the restored green dips outside the
  cut. It shows at 8 x (night 11, place 1). It was not seen at 100 %.
- **What stays.** The restoration's fine outer lines.
- **Tried and dropped (6cf8e4db6, removed in 42324d5db):** also holding the restored layer to its
  local 3 x 3 range near the cut. It took 0.3 to 2.5 % of the glints' green light and left the purple line.

Tests: `red_and_blue_as_measured_near_the_cut_draw_no_outline` plants the defect, asserts that the
old path shows it, and that the new one does not. Targeted `strehl-cli` lib tests (`glint_layer`,
`colour_carry`, `optical_restore`): 72 passed. The full suite was not run. Clippy ends with exit 101
on other files' lints, none in `glint-layer.rs`. `check-defaults.py` exits 1 for `STREHL_RESTORE`,
which is not this lane's.

**CPU fold (MEASURED by the review, first build).** Night 11 gives the GPU fold's bytes with the switch
unset (80ffc13c) and on (e38a123b).

**Owed:** rule 51 timings, at integration. The review read about 0.1 to 0.15 s on an 80 s render of the
green scarab. Still open: the CPU fold with the trace, a typical stack, peak memory.

## 5. Finding B: clipped blue glints on single shots

- MEASURED. The single-shot close-up (master 8bfc410b) has 8 blue glints with a white or grey core
  and a saturated blue rim. All 8 cores are neutral: red, green and blue agree within 2 %
  ([neutral.py](qf-glintsquares/neutral.py)). Blue is 1.7 to 2.25 on the rim and as low as 0 to 0.6 inside.
- **Cause: the colour roll-off, `highlight::desaturate` (MEASURED by the review).** With
  `STREHL_HIGHLIGHT_KNEE=off` the neutral cores go from 8 of 8 to 0 of 8. The roll-off fades a glint's
  colour to grey as any channel goes from 0.60 to 0.94 of the sensor's ceiling. The grey is set by the
  pixel's luminance, and a deep blue has little. So blue rises to about 1.69 and then falls to that grey.
- This record first named `clip_highlights`, argued from the code. That was wrong. It adds only a
  smaller hollow of its own, seen with the roll-off off.
- **Do highlight frames cure it?** Yes for the clipped core (MEASURED, one switch). Night 11 has them:
  0 of its 903 glints have a neutral core, and 37 of 207 have one with `STREHL_HIGHLIGHT_FUSION=off`.
  Four of the 8 places also match in night 11's stack ([pairb.py](qf-glintsquares/pairb.py),
  correlation 0.92 to 0.96): no neutral core at any, and blue runs on to 18 to 49 x white. The other
  four places did not match, so they say nothing.
- **What a person sees** (weevil recipe of the survey lane): at full size a white dot in a deep blue
  scale, plus a pattern of dark dots at 2 px round it at 8 x. At Web size one bright pixel, no rim.

## 6. Unverified

- The cause was shown by arms on night 11 and, by the review, on the green scarab. On the other
  pictures the evidence is that the same fix removes the outlines.
- Visibility was judged by the author from SDR crops of HDR files, not on an HDR display.
- The butterfly's and the green-gold scarab's published files were not searched for outlines.
- Whether the audit's "colour-split rims on blown glints" (2026-12-08) is this defect.

## 7. Two mishaps

An analysis script of this lane held 6 GB outside the lock and took one of its own renders
(`gs-new-off`, 17:04) under the 10 GB stop line. The runner stopped it. It was rendered again and
gives the reference hash. The scripts now read crops, 1.6 to 3.9 GB.

The lane also started one CPU-fold render of night 11 (`n11-new-cpu`, 18:34), which the lane rules
forbid on this PC. It reached the 10 GB stop line after 83 s and the runner stopped it. It gave no
result. No other lane held the lock at that time.

## 8. The closing round after the review

The review found that the first build's zone was too wide: it left a purple edge where the restored green
dips outside the cut. Four things changed. Commit e58a05b0a.

- **The zone.** Red and blue stay as measured to 1 px from a cut sample and are back at the smoothed values
  by 3 px. They were 3 and 6.
- **Memory.** `along` in `near_cut` takes a byte a pixel, not eight: at most 60 MB on a 60 MP picture, not
  480 (DERIVED).
- **Tests.** See below.
- **This record.** Finding B's cause, the butterfly's 92, the meaning of the counts, the CPU fold.

### Numbers

MEASURED in the engine, GPU fold. Program `strehl-rim3.exe` sha256 949d8f573b60b8ae. It was built just before the
commit and reports 51297513726a-dirty; the later edits touch tests only. Inputs and environment as in
section 4. [arms.py](qf-glintsquares/arms.py), [light.py](qf-glintsquares/light.py),
[fringe.py](qf-glintsquares/fringe.py) on the pixels the first build changes; the last three rows with the
review's `nits.py` on the HDR files.

| | Night 11: unset | 3 and 6 px | **1 and 3 px** | Scarab: unset | 3 and 6 px | **1 and 3 px** |
| --- | --- | --- | --- | --- | --- | --- |
| Master | 80ffc13c | e38a123b | 6b95bfd7 | af2f8af5 | 24c601b0 | d6056002 |
| Outlined | 43 | 2 | **3** | 135 | 16 | **16** |
| Peak | 1 | 0.995 | 0.995 | 1 | 0.999 | 0.999 |
| Weak channel's light, 31 px | 1 | 0.986 | **0.960** | 1 | 0.984 | **0.921** |
| The same, 7 px | 1 | 0.869 | 0.866 | 1 | 0.781 | 0.765 |
| Purple per million, linear | 3069 | 5281 | 4039 | 916 | 1966 | 1441 |
| Speckle, R-G | 35.4 | 32.5 | 32.5 | 35.3 | 42.5 | 37.0 |
| Speckle, B-G | 32.1 | 37.3 | 33.1 | 53.2 | 42.2 | 45.5 |
| Finished: purple px new, gone | - | 1370, 181 | **584, 82** | - | 1675, 644 | **1466, 623** |
| Finished: rim in its weak channel, nits | 142 | 115 | 115 | 6.6 | 5.2 | 5.1 |
| Pixels changed | - | 421,684 | 220,008 | - | 4,577,506 | 2,408,786 |

- **Switch unset** still gives night 11's bytes, 80ffc13ca3668992. The green scarab was not rendered unset with
  this build.
- **Against the review's forecast.** The light lost is a little more than its prototype said: 4.0 % and 7.9 %, not
  3.5 % and 7.5 %. One more outline is left on night 11 (3, not 2) and on the scarab (16, not 15). The new purple
  pixels on night 11 agree (584 against 589).
- **On the green scarab the narrower zone gains little in the finished picture:** 1466 new purple pixels against 1675.
  The large gain is night 11's.
- **The review's three places** ([crop](qf-glintsquares/crops/night11-zones-32px-x12.png), by eye at 12 x). At
  (3435, 4678) the purple bar is blue again, as with the switch unset. At (3011, 4423) the purple arc is mostly
  blue, with a faint violet part left. At (3052, 5484) a short red edge is still
  there; only the dark notch beside it is gone.
- The butterfly, dragonfly, weevil, green-gold scarab and ladder were not rendered with the new zone. The
  CPU fold was not run with it.

### Tests

The planted glint now takes noise from the injected model (A7CR, ISO 100) and a green dip outside the cut.
MEASURED: 74 targeted tests pass (`glint_layer`, `colour_carry`, `optical_restore`). The three on the zone:

| Test | With 1 and 3 px | With the constants put back to 3 and 6 px |
| --- | --- | --- |
| purple edge, dips 2 to 4 px outside the cut | passes | **fails**: 24 purple pixels at the 2 px dip, 0 when smoothed |
| noise in the skirt over the smoothed noise, limit 1.6 | passes | **fails**: 2.6 |
| no outline | passes | passes: it is about the outline only |

- **What they cannot catch.** Their dip is at least 2 px outside the cut and one depth, and their glint is round. The
  purple still left on real glints lies nearer the cut (DERIVED: nothing beyond 3 px is kept). The noise is one frame's, not a stack's. No
  test judges the light lost.

### For an HDR screen

Two crops of night 11, the same 1200 x 900 px at full size from (2700, 4950), 19 of the 43 outlined glints in them.
They come from `strehl-cli develop` with the owner's recipe plus a crop, and the owner's HDR preset. MEASURED: they
match the full-size exports to 8 codes of 1023 at most.

- `C:/strehl-scratch/impl/qf-glintsquares/owner/night11-outlines-switch-off.avif` (sha256 89005501ccde7ae0)
- `C:/strehl-scratch/impl/qf-glintsquares/owner/night11-outlines-switch-on.avif` (sha256 2d576abe0dcbbc56)

The strongest outlines, in px from the crop's top left: (678, 56), (417, 807), (783, 168), (417, 119), (305, 238).
In an SDR view at 100 % the author saw no difference between the two. Nobody has judged them on an HDR screen.

## 9. Kept on disk

`C:/strehl-scratch/impl/qf-glintsquares/`: `owner/` with the two HDR crops; `bin/strehl-rim3.exe` (now) and
`bin/strehl-rim1.exe` (first build); `runs/` with night 11's master unset (`n11-base`), with the first build
(`n11-new-rim`) and now (`n11-z13`), the green scarab's now (`gs-z13`), the first build's other masters, and the
HDR and Web files; the single-shot master; batch files and ledgers. The build folder, the caches, the maps and
the arms' masters were deleted. Every render's hash is in
[renders-ledger.txt](qf-glintsquares/tables/renders-ledger.txt).
