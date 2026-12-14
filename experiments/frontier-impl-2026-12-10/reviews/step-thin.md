# Review of lane step-thin

Independent review of [step-thin.md](../step-thin.md) at 050a1d76e (branch `impl/step-thin`), against its brief
[briefs/step-thin.md](../briefs/step-thin.md). Worktree `C:\strehl-scratch\impl\wt\review-step`, branch
`impl/review-step`. No product code changed. Pictures, scripts and logs in [step-thin/](step-thin/).

Read: the brief, the record, its scripts and logs, Strehl's `AGENTS.md`, ledger rules 51 to 58, the expose-long
review (night 5 and the last pass), `c3c2.md`, `step-gap.md`, `coherent-width.rs` and the desktop's
`coherent_step`.

Re-run: the lane's kept extracts re-measured on small tiles at adversarial places; 12 new renders of the glossiest
stack (the scarab, `stack-1796516720085-650`), including the halved plan **at full depth with its highlight groups
placed as a real halved plan would place them**. The installed CLI, copied to scratch (SHA-256 `8cb96750786e...`,
equal to the lane's and to `integration\c10\package\strehl-cli.exe`). The whole scarab rendered here reproduces the
lane's `sWh-r` master byte for byte (`088a4d76...`, VERIFIED).

## Verdict

- **The direction stands, the margin does not.** Every second plane holds on the lane's rung-free windows, and
  I could not find a visible loss at native size in the places most likely to show one. But 0.7 is not a margin
  with room to spare: after rounding down it gives exactly the tested step on three of the four stacks, and the
  estimator falls back to a coarser band whenever its finest band lacks signal (two of the four stacks sit at
  signal-over-noise 1.3 against a floor of 1.0), which would plan 0.81 to 0.88 of the finest width: untested.
- **I would sign 0.6 of the finest band's width** (steps 10 to 12 on these stacks; 33 to 42 % fewer planes;
  capture about 19 to 13 min, 17 to 10, 49 to 29, 21 to 13). With the fallback band it still plans 0.72 to 0.77 of
  the finest width, inside what was tested. The first margin with a measured loss outside the phase spread is
  about 1.0 (every third plane); the first with a visible loss is about 2 (every sixth, at 2x).
- **Highlight groups at the coarser step cost something the lane's arms do not show.** At full depth, with
  highlight groups every second plane of the halved plan (every fourth plane of the capture), the scarab's subject
  keeps 0.975 of the whole's mid-band detail as installed (10th percentile 0.886), against 0.993 (0.940) with the
  groups left out. At native size the only difference I can see is a slightly crenellated green fringe along a
  clipped glint's edge; at Web size nothing. The loss sits in tiles with highlight-level samples (0.968 to
  0.976); tiles without them keep 0.991. In a window, highlight groups on every plane of the halved plan bring the
  glint tiles back (0.994 against 0.978, restoration off); that costs back part of the time saved.
- **Two of the lane's three owner crops should not be shown as they are**: they are rung-free, and the butterfly
  wing's look depends on its highlight groups (section 8). Replacement crops with highlight groups are below.

## Claim by claim

| # | Lane's claim | Review | Label |
| --- | --- | --- | --- |
| 1 | Every 2nd plane: nothing visible; B2 0.989 to 1.002 (median tile, restoration off) | Holds for rung-free windows, also on worst small tiles. Not the figure the owner gets: with highlight groups at full depth 0.975 installed, 0.958 off | MEASURED |
| 2 | Every 3rd loses 1 to 4 %, "within the null" | Loss confirmed; "within the null" overturned: the null used is set by noise the two arms do not share; the right spread is 0.3 to 1.1 %, and every third falls outside it on every stack | MEASURED / DERIVED |
| 2b | Every 6th first visible, only at 2x; nothing at Web size | Not contradicted; at Web size the halved scarab with highlight groups is also indistinguishable | MEASURED / ARGUED |
| 3 | Noise 1.6 to 2.0x in defocused areas at every 2nd, not visible | Confirmed in the product's own display: 0.35 to 0.45 levels rms high-pass in a defocused mid-tone | MEASURED |
| 4 | Windows stand for whole stacks | Medians agree; the window's ends do not (section 2); the record leaves out its own window-against-whole row for every 2nd (0.979) | MEASURED |
| 5 | Thinner arms get a crisper restoration | Confirmed (target 0.50 to 0.47 px at full depth); it hides about 1.7 % of the loss | MEASURED |
| 6 | Rungs at every 2nd unverified; whole-depth halved render not done | Both done here on the scarab (section 3) | MEASURED |
| 7 | Margin 0.7; times halve | 0.7 at the tested edge with no room; sign 0.6 | DERIVED / ARGUED |

## 1. Worst places, not median tiles

`small_tiles.py`: 64 px tiles on a 32 px grid of the lane's kept ROI extracts, green, the lane's placement, the
B2 transfer `T2 = Re sum C(W, X) / sum P(W)`. A tile counts when W's B2 power is over 100 times a level-dependent
noise floor (the 10th percentile of tile power in each of 20 level bins), and, for windows, its focus lies at
least 40 units inside. Logs: `step-thin/logs/small-*.log`.

Control first: a floor of 30 times the plain 5th percentile kept defocused dark tiles, whose "worst" transfers of
0.1 were noise (crops looked identical, black-green blur). The level floor removed them.

| Stack (window, as installed unless said) | Every 2nd: median, 1st percentile, worst | Every 3rd (a) | Every 6th |
| --- | --- | --- | --- |
| Scarab elytra | 1.003, 0.942, 0.831 | 1.007, 0.873, 0.626 | 0.774, 0.542, 0.318 |
| Scarab second ROI | 1.003, 0.645, 0.547 | 1.006, 0.473, 0.302 | 0.799, 0.327, 0.083 |
| Butterfly scales | 1.004, 0.761, 0.683 | 0.970, 0.841, 0.741 | |
| Butterfly hair | 1.006, 0.698, 0.630 | 0.959, 0.823, 0.761 | |
| Golden elytra | 0.999, 0.949, 0.810 | 0.998, 0.882, 0.841 | 0.880, 0.406, 0.078 |
| Golden legs | 1.001, 0.837, 0.772 | 1.001, 0.782, 0.726 | 0.978, 0.475, 0.320 |
| Weevil (restoration off, no depth filter) | 0.999, 0.693, 0.416 | 1.000, 0.918, 0.408 | 0.922, 0.190, 0.020 |

What the eye sees at the worst tiles, 2x by pixel repetition, one display transform (MEASURED places; ARGUED eye):
- **Scarab and golden beetle:** the worst every-second tiles are defocused dark leg areas or glint sparkle;
  whole and every second plane cannot be told apart at 2x.
- **Butterfly and weevil:** every second plane's tail is *worse* than every third's, which the step cannot
  explain. The worst butterfly tiles (hair ROI, rows 1296 to 1328) are visibly softer at 2x. They are a window
  artefact, not a step effect: their focus reads 22 686 to 22 692, against the window's last plane at 22 737. The
  window's own whole is soft there too, while the full-depth whole, every 3rd and every 4th planes are crisp
  ([1-butterfly-window-end-2x.png](step-thin/1-butterfly-window-end-2x.png): full-depth whole | window whole |
  window every 2nd | full-depth every 3rd | full-depth every 4th). Every third keeps the window's last plane on
  the butterfly (33 + 27 = 60) and the weevil (116 + 21 = 137); every second does not. On the scarab it is the
  other way round (79 + 40 = 119 kept by every second, not by every third), and there every second has the
  better tail. MEASURED (probe at those tiles: full-depth every 3rd 0.96 to 1.03, every 4th 0.93 to 1.00 against
  the full-depth whole; window every 2nd against window whole 0.63 to 0.69).

So the median tile did not hide a step loss in the windows; it hid a window-edge artefact that makes the worst
tiles meaningless there. The worst-tile question is answered only at full depth (section 3).

## 2. Windows against whole stacks

- The window's depth map can only report focus inside the window, so a tile focused beyond its end reads near
  the end, and the "40 units inside" filter does not remove it. The lane's medians are hardly moved by this; its
  worst-tile places and crops can be. ARGUED from section 1's picture.
- A window render is not the same picture as the whole stack's render of the same planes. The lane's own logs:
  every third, the same planes, window against full depth, B2 0.970 [0.948], B3 0.858 (`pairs.log`,
  `bK3a-nr vs bK3ah-nr`). And every 2nd over planes 27 to 66 against the full-depth whole reads B2 0.979 [0.939],
  B3 0.863 (`bK2-nr vs bW0-nr`), against 0.989 [0.969] window against window. That row is in the lane's log and
  not in its table. Window comparisons are therefore good for ordering arms, not for 1 to 2 % absolute figures.
  MEASURED.
- **Whole-depth halved render, done here** on the scarab (smallest stack, 20.8 GB; the arm 11.2 GB copied, rendered,
  deleted). Rung-free (both renders with highlight fusion off, restoration as installed), on one fixed set of 739
  non-glint subject tiles of 64 px: T2 0.993 [p10 0.940, p1 0.830], T3 0.952. The lane's window gave 1.004 on my
  small-tile measure. So for the step alone the window stood for the whole depth to about 1 %. MEASURED
  (`sameset.log`).

## 3. The halved plan at full depth, with its highlight groups

The question: in a real capture at twice the step the highlight groups thin too. The planner puts them on every
second plane of its own plan, so on every fourth plane of today's. The lane's arms have none.

Arm `sK2h`: planes 1, 3, ..., 135 of the scarab (step 12, 0.66 of its width), highlight groups kept on every second
arm plane (planes 1, 5, 9, ...: 34 of 68), `make_arm.py` rule `every2` as the lane wrote it. Three renders of the
arm and three of the whole stack in place: as installed, restoration off, highlight fusion off. One tile set fixed
on the whole as installed: 755 subject tiles of 64 px over the level floor; glint tiles are the 16 where the whole
with and without highlight fusion differ most (top 2 %). `sameset.py`, `sameset.log`.

| Reading | Glint tiles T2 [p10] | Other subject tiles T2 [p10, p1] | T3 other |
| --- | --- | --- | --- |
| As installed, highlight groups fused (what the owner gets) | 0.969 [0.937] | 0.975 [0.886, 0.720] | 0.921 |
| Restoration off, highlight groups fused | 0.962 [0.921] | 0.958 [0.781, 0.481] | 0.860 |
| As installed, highlight fusion off (the lane's setting) | 0.993 [0.950] | 0.993 [0.940, 0.830] | 0.952 |

- MEASURED: with highlight groups, the halved plan loses about 2.5 % of mid-band detail as installed and 4 % with
  restoration off, against 0.7 % without them; the 10th percentile drops from 0.94 to 0.89 (0.78 off). Placement
  between arm and whole 0.06 px rms.
- What the eye sees (ARGUED): at native size the whole and the halved plan are alike in detail areas
  ([4-scarab-halved-rungs-detail-native.png](step-thin/4-scarab-halved-rungs-detail-native.png)). At the worst
  glint the halved plan's green fringe along the clipped band is crenellated where the whole's is smooth
  ([2-scarab-halved-rungs-glint-native.png](step-thin/2-scarab-halved-rungs-glint-native.png), native;
  [3-scarab-halved-rungs-glint-2x.png](step-thin/3-scarab-halved-rungs-glint-2x.png), whole | halved | whole
  without highlight fusion, 2x). Restoration off, one saturated glint gains a thin blue-magenta ring at 2x. Both
  are visible only to someone looking for them at 100 % on the brightest glints. At Web size the two are
  indistinguishable ([5-scarab-halved-rungs-web.png](step-thin/5-scarab-halved-rungs-web.png), the lane's SDR
  emulation of the preset).
- The highlight groups matter far more than the step: without fusion the same glint is a flat white band with
  magenta fringes (third panel of picture 3). So a rung-free comparison is not a fair stand-in on glossy subjects.
- Part of the drop may be rung noise rather than lost detail: the short groups are noisy, and the whole fuses 17
  planes against the halved plan's 9 (`highlights` lines of the logs), so noise the whole carries and the arm does
  not lowers T. Not separated. UNVERIFIED.
- **Where the loss sits** (`by_bright.py`, `by-bright.log`, same tile set split by the tile's brightest green
  sample in the whole): as installed, tiles with no sample over 1 (relative units; the box's 99.5th percentile is
  0.40) keep 0.991 [0.906]; tiles with samples from 1 to 3 keep 0.976 [0.871]; over 3, 0.968 [0.898]. Restoration
  off: 0.990, 0.902, 0.961. Highlight fusion off: 1.003, 0.996, 0.990. So the cost is where highlight fusion acts.
  MEASURED.
- **The highlight groups' spacing is the cause, and putting them on every plane cures it** (window, planes 79 to
  119, 41 planes, three copied arms each rendered as installed and restoration off; `window_rungs.py`; tile set
  fixed on the whole, focus at least 40 units inside the window; glint tiles the 5 % with the brightest sample):

  | Window arm against the window's whole (groups every second plane, as captured) | Glint T2 [p10] off / installed | Other T2 off / installed |
  | --- | --- | --- |
  | Every 2nd plane, groups on every 2nd arm plane (as a halved plan places them) | 0.978 [0.941] / 0.990 [0.960] | 0.994 / 1.011 |
  | Every 2nd plane, groups on every arm plane | 0.994 [0.970] / 1.002 [0.981] | 0.995 / 1.011 |

  MEASURED. At the window's worst glint the three are alike at 2x
  ([7-scarab-window-glint-groups-2x.png](step-thin/7-scarab-window-glint-groups-2x.png): whole | groups every
  second arm plane | groups every arm plane). ARGUED (eye). The full-depth loss is larger than the window's
  (the window's whole carries only 21 groups); the cure was shown in the window only. UNVERIFIED at full depth.
- Cost of the cure: a halved plan with groups on every plane keeps today's number of highlight groups, so it saves
  less time; the lane's estimate for the butterfly is about 25 % instead of 45 % (its section 5, DERIVED there, not
  re-derived here).

## 4. The null

- The lane's null is two every-third arms against each other (phases a and b). They share no frames, so each
  carries noise the other does not, and the transfer is lowered by noise as well as by depth sampling. It ranks
  the stacks by noise: the weevil, 2.2 stops under, reads lowest (0.959), the scarab highest (0.990). Every arm
  against the whole shares frames with it and is not lowered that way. The two are not like quantities. ARGUED.
- The like quantity is the spread of the same estimator between phases: (3rd a against whole) minus (3rd b against
  whole), restoration off, median B2: butterfly 1.0 / 0.7 %, scarab 0.4 / 0.4 %, golden 1.1 %, weevil 0.3 %.
  MEASURED from the lane's `pairs.log`.
- Against that spread, every third plane's loss (butterfly 2.5 to 3.6 %, scarab 2.1 %, golden 2.0 %, weevil 1.0 %)
  is outside it on every stack: a small real loss, not noise. Every sixth (5.7 to 11.5 %) is far outside, not "at
  its edge" on the golden beetle and weevil. Every second (−0.2 to 1.1 %) is inside it. DERIVED.
- Claim 2 as written ("within the null") is overturned; the lane's other wording, "measurable", is right.

## 5. Noise in defocused areas

- Where they are: soft legs, antennae and body behind or before the focus range, and depth edges. On the weevil
  they are bright cyan mid-tones, not shadow (lane ROI 1).
- In the product's own display rendering (the lane's `result-roi1.png`, what the owner sees), a defocused mid-tone
  (level 136 of 255) carries 0.35 levels rms of 2 px high-pass noise in the whole, 0.45 at every second plane and
  0.49 at every third (restoration off: the same). Under half a level: invisible, also at 2x
  ([6-weevil-defocused-product-2x.png](step-thin/6-weevil-defocused-product-2x.png)). MEASURED (`pngcrop.py`).
- The Web export averages about 3.7 by 3.7 pixels into one, and its sharpening ignores detail under 0.016
  (about 4 levels), so the extra noise cannot show there. ARGUED. Deep shadow: the ground is keyed to black, and
  the lane's dark scarab leg area showed nothing at 2x in my crops. Claim 3 stands.

## 6. The restoration

- On the full-depth halved scarab the restoration chose target 0.47 px against 0.50 for the whole; the cutoff was
  the same stored fit for both (from the butterfly stack `...4308-2293`: the scarab, golden beetle and weevil
  cannot measure their own and all use it). So for these three stacks "at the whole's cutoff" is the installed
  reading. As installed hides about 1.7 % of the loss (0.958 to 0.975). The owner gets the installed picture:
  slightly crisper restoration of slightly less detail. MEASURED.
- The lane's scarab cutoff renders (`-c`) did not fail in the incident: the CLI refused the blue cutoff 1.008
  ("expected r,g,b cutoffs in 0.2-1.0"), `out\sK2w-c\log.txt`. The record attributes the lost strength renders to
  the incident. MEASURED.
- A risk the record dismisses: the weevil's halved window lost the restoration entirely (5 usable in-focus tiles,
  under the 8 needed, and no screened stored fit), reading 0.869 against its restored whole as installed. The lane
  calls it the window's fault. For a small subject at full depth, halving the planes could bring the count under 8
  the same way. Not tested at full depth. UNVERIFIED.

## 7. The margin

- **Where 0.45 comes from:** C2 spec 2, `coherent-width.rs`: the worst election error, half a step, keeps
  `exp(-(step / 2 s)^2 / 2)` = 98 % of the finest band's amplitude. A theoretical margin with no fold blending.
- **What the width is:** the through-focus sigma of the green 0.18 to 0.26 cycles/px band (W3), in lens units,
  measured from one RAW per plane at the subject's own focus positions. The unit is not uniform along the lens's
  travel (43 units near 56 500 on night 5, 18 to 21 near 19 500 to 25 400 here), but a Calibrate survey measures at
  the subject's own positions, so that is handled. The finer B2 and B3 bands the picture is judged on have
  narrower widths (the rings fall to 16.3 at 0.25 cycles/px on the scarab).
- **Tested range:** every second plane is 0.66 to 0.76 of W3 (scarab 12 / 18.2, golden 14 / 21.0, weevil 14 / 20.4,
  butterfly 16 / 21.1); every third is 0.99 to 1.14. Nothing between.
- **0.7 after rounding down** gives 12, 14, 14 and 14: exactly the tested step on three stacks, 2 units under it on
  the butterfly. No room for the width's own error. W3's signal over noise is 1.3 on the scarab and the golden
  beetle against a threshold of 1.0. When it fails, the step comes from W2 (22.6 to 27.0 units): 0.7 of it is 15 to
  18, which is 0.81 to 0.88 of W3. Untested. DERIVED.
- **0.6** gives 12, 10, 12, 12 (0.57 to 0.60 of W3), and on the W2 fallback 13 to 16 (0.72 to 0.77 of W3): inside
  the tested range either way. Capture: butterfly 66 planes, about 12.8 min (from 19.2, 33 % saved); scarab 81,
  about 10.0 (from 16.6, 40 %); golden 106, about 28.6 (from 49.3, 42 %); weevil 116, about 12.6 (from 21.4, 42 %).
  DERIVED, the lane's per-plane times.
- **The first margin that fails:** measured loss outside the phase spread at about 1.0 of W3 (every third); a
  visible loss at about 2 (every sixth, 2x). Between 0.76 and 0.99 nothing is measured.
- **I would sign 0.6, applied to whichever band the estimator uses.** 0.7 is defensible only with the finest band
  required (no fallback) and accepts the highlight-group cost of section 3 as it is.

## 8. The lane's three owner crops

- **owner-1 (butterfly scales) and owner-3 (scarab): not fair to show as they are.** Both are rung-free and from
  windows. The butterfly's glinting wing changes by 16 levels rms between highlight fusion on and off (the lane's
  own figure), so the owner would be judging a picture they never get, and the coarser plan's real cost sits
  exactly at the glints. Owner-1's place may also lie near the window's end (section 1).
- **owner-2 (butterfly hair): fair**, with the caveat that it too is rung-free (the hair changes by 0.9 levels
  with fusion, so little).
- **Replacements, with highlight groups, full depth, as installed:**
  [2-scarab-halved-rungs-glint-native.png](step-thin/2-scarab-halved-rungs-glint-native.png) (the worst glint) and
  [4-scarab-halved-rungs-detail-native.png](step-thin/4-scarab-halved-rungs-detail-native.png) (sculpted elytra),
  whole on the left. A butterfly with highlight groups at full depth needs about 17 GB of copied frames, over this
  review's budget; not done.

## 9. A rig night to confirm on a real capture (shortest version)

One glossy subject at f/8 with the owner's exposure and highlight groups, after the warm-up rule:
1. Calibrate once; keep the survey's `step.coherent` (W3, its signal over noise, and whether W2 was used).
2. Capture the same Start/End at the owner's step (6 to 8) and at 0.6 of W3, highlight groups every second plane of
   each plan, back to back.
3. If time allows, a second capture at the owner's step: the repeat is the only true null.
4. Render all as installed; compare native crops at the brightest glints and on hairs; record capture times.

## Method and disk

- Renders: `scripts/render.py` (the lane's with review paths; a fresh `STREHL_CACHE_DIR` per render seeded from the
  owner's store, SHA-256 equal to `%LOCALAPPDATA%\strehl\warpmaps` at the start; quiet flag, game check, GPU lock,
  35 GB memory floor; capture listing compared before and after: unchanged on every render). Masters kept as float16
  of the subject box (rows 256 to 6144, columns 1984 to 7344), master hashes in `logs/renders.txt`.
- Arms (`scripts/make_arm.py`, the lane's plus a rung rule `all`) copied one at a time and deleted after their
  renders. Free space stayed over 124 GB on C: throughout. Peak scratch about 11.5 GB (2^30 B) during the halved
  arm (10.5 for the arm). Scratch deleted at the end.
- No timings. No capture folder written; no links made.
- Every render exit 0 (`logs/renders.txt`).

## Capture list for rig night 6

The question: does a step of 0.6 of the measured width give the owner the same picture, highlights included?
Symbols: B the base shutter, R the highlight shutter (s); F the fine step; W the width; C the coarse step.
Time per plane 4B + 6 s; per highlight group 4R + 6 s (the rig lane's figures). Times are DERIVED from those.
Calibration time is assumed at 5 min (UNVERIFIED).

### Rules shared by both subjects

- **Calibrate** with the product (the owner's settings). Read and record: B, R and the highlight rule; the plan's
  Start, End and step with `plan.step` off (this is F, the owner's practice); then, with `plan.step` on, the
  readout's width W, its band (0.18 to 0.26 cycles/px, or the coarser fallback) and its signal over noise. If the
  readout shows only the step S, take W = (S + 0.5) / 0.45. Then **C = floor(0.6 W)**, whichever band W came from.
- **Bounds (the band):** Start L at the depth of the brightest glints and finest structure (from the calibration's
  frames; else the plan's midpoint minus half the band), End H = L + band. Every arm starts at L, steps upward
  with the same approach, and stops at the last plane at or under H.
- **Arms under the stand** (survey-kind: every frame kept, no error correction). Highlight groups as extra groups
  at the planes named.
- **Order:** F1, C1, F2, then the one product-path capture. F2 repeats F1 exactly: it is the null.
- **The three highlight cases come from one coarse arm.** C1 carries a highlight group on every plane. Rendering
  it with every second group dropped (a copied arm, the lane's `every2` rule) is exactly a coarse plan with groups
  on every second plane; rendering it with `STREHL_HIGHLIGHT_FUSION=off` is the plan with none (equal to leaving
  them out: the lane's control, T = 1.000). So the three cases cost one arm.

### Green scarab (glossy; worked at B = 2 s, R = 1/15 s, F = 6, W = 18, so C = 10)

| Arm | Step | Bounds | Planes | Highlight groups | Minutes |
| --- | --- | --- | --- | --- | --- |
| Calibrate | | | | | 5 (assumed) |
| F1 | F (6) | L to L + 300 | 51 | every second plane from L (26) | 14.6 |
| C1 | C (10) | L to L + 300 | 31 | every plane (31) | 10.5 |
| F2 | F (6) | as F1 | 51 | as F1 (26) | 14.6 |
| P (product Start, last) | C, set by hand | the plan's Start to End (801 units on 12-05) | 81 | the calibration's rule (every second plane: 41) | 23.2 |
| **Total** | | | | | **67.9 of 75** |

- At B = 2.5 s the same list is 75.0 min: then P is shot on the band only (L to L + 300, 31 planes, 16 groups,
  9.9 min at 2.5 s; total 59.0). At B = 1 s the full list is 53.6 min.
- P must show: the product's own plan at step C places the highlight groups as predicted (record where); the
  capture completes with error correction on and no more retakes or refused groups per plane than the owner's
  recent stacks; planned planes and minutes within 10 % of the formula; and, rendered as installed, a whole
  picture at the new step to show the owner.

### Harlequin beetle (matte; worked at B = 8 s, F = 7, W = 20, so C = 12; no highlight groups expected)

| Arm | Step | Bounds | Planes | Highlight groups | Minutes |
| --- | --- | --- | --- | --- | --- |
| Calibrate | | | | | 5 (assumed) |
| F1 | F (7) | L to L + 200 | 29 | as the calibration plans (none expected) | 18.4 |
| C1 | C (12) | L to L + 200 | 17 | every plane, only if the calibration plans any | 10.8 |
| F2 | F (7) | as F1 | 29 | as F1 | 18.4 |
| P (product Start, last) | C, set by hand | L to L + 200 | 17 | the calibration's rule | 10.8 |
| **Total** | | | | | **63.4 of 75** |

- L at the finest hairs or sculpture. With no highlight groups this subject tests detail and noise only; the
  highlight question then stays open until the scarab is shot.
- If the calibration does plan groups, each adds 4R + 6 s; drop P first if the total passes 75.

### Drop order (both subjects)

1. Shorten P to the band. 2. Drop P. 3. Shorten the scarab's band to 240 units (the harlequin's 200 is already the
least that leaves 120 units of tiles 40 units inside each end). Never drop F2 or C1. **The minimum that still
decides is F1, C1, F2 on one band:** about 40 min on the scarab at 2 s, 48 min on the harlequin, plus the
calibration.

### Analysis

1. Render every arm as installed in scratch (fresh store copy, isolated alignment); C1 also with alternate groups
   dropped (C1-g2, the owner's case) and with fusion off (C1-g0). Read only tiles focused at least 40 units inside
   the band.
2. Null: F2 against F1, T2 on 64 px subject tiles (level floor x 100), glint tiles (brightest 5 %) and others
   separately, median and 10th percentile; the same crops of F1 and F2 set the eye's null.
3. C1-g2, C1 and C1-g0 against F1 and against F2, same tiles; native crops (384 px, one display transform) at the
   worst glint, the finest hair or sculpture and the worst tile; the same places at Web size (the preset's SDR
   emulation). P against F1 in the band, and P's planes and minutes against the plan.
4. Keep the recommendation if C1-g2 sits inside the F1 to F2 spread on non-glint tiles and nothing distinguishes
   it from F1 at native size away from glints or anywhere at Web size.
5. **Withdraw it** if C1-g2's non-glint median or 10th percentile falls outside the F1 to F2 spread, or if a
   blind A/B at native size picks the coarse picture on fine structure. If only glint tiles fail and C1 (groups on
   every plane) recovers them, recommend 0.6 with groups on every plane of the coarse plan, and restate the time
   saved at that cost.

## Delta review: the planner behind `plan.step` (050a1d76e..9ddee522e)

Merged into this branch (b4b575463) and read: `capture-step-plan.rs`, its tests, the wiring in
`capture-measure.rs`, `capture-workspace.rs` and `capture-station.rs`, and the record's new sections and time table.

### Verdict

- **Fit to merge behind `plan.step`, off by default: yes.** No failing case on the off path.
- **Fit for the owner to switch on after a rig night: not yet.** Three things first. The minutes in the owner's
  line come from a timing model that counts a highlight group at nearly twice what it takes, so it understates the
  saving; on the butterfly it would say "about the same time" where about 12 % is saved. The fallback branch of
  the line contradicts itself. The 16-plane floor is below what the one failing case suggests.

### Checks

- **Builds and tests** on the merged head, the lane's target, lean settings: `cargo test --locked -p strehl-ui
  --bin strehl-ui`, "Compiling strehl-ui" seen, 1851 passed, 0 failed, 58 ignored, exit 0; `cargo clippy --locked
  -p strehl-ui --all-targets --no-deps -- -D warnings` exit 0 (re-run after touching the new file: "Checking
  strehl-ui" seen); `cargo fmt -p strehl-ui -- --check` exit 0. VERIFIED.
- **Off is unchanged where the desktop writes.** The plan's intents and words: with the switch off `plan_fill`
  returns `fill_with`'s result (nothing new is called; a test asserts equality). The readout: `Pass::rows` builds
  the coherent row with `planned = None`, the exact old string, and the view drops it as before; the step marker is
  replaced only inside `coherent_step()`. The only new work off is building `step_plan_pace`, which nothing reads.
  So the plan, its words and the journal's plan record are the same bytes. VERIFIED by tests (plan) and ARGUED from
  the code (rows, marker, journal).
- **No test reads the owner's store or settings.** The new unit tests build their JSON inline; the desktop test
  writes `capture-plan.json` into a `tempfile` folder and opens the workspace on it. ARGUED (read).
- **The step rule against its failing inputs.** On the owner's four widths floor(0.6 W) gives 12, 10, 12, 12. The
  two stacks whose finest band sits at signal over noise 1.3: had that band failed, the estimator would use W2
  (22.6 scarab, 25.5 golden), 0.6 of which is 13 and 15; the rule holds the step to 0.6 of the finest band's own
  fitted width (10 and 12), or to today's step when that band has no width. Either way the step stays inside the
  tested 0.57 to 0.77 of the finest width. DERIVED from the code and the estimator logs. One hardening: when only
  W1 has signal, the bound is 0.6 of W2, itself without signal; bounding by the finest band with any fitted width
  would be safer. Not a blocker.
- **The 16-plane floor** counts base planes from Start to End and binds only when the step is coarser than today's.
  On the owner's stacks it never binds (66 to 117 planes at 0.6). The one failing case, the halved weevil window,
  kept 5 usable tiles from 11 planes, about 0.45 a plane; at that rate 8 tiles need about 18 planes. So 16 has no
  evidence behind it and sits slightly under the only data point. DERIVED, from one case. I would raise it to 20,
  or not coarsen a plan whose span gives under 40 planes at today's step, until the rig counts usable tiles.
- **The time model against the owner's journals** (`journal_time.py`, read only, event to event):

  | Stack | Journal, first focus to last group | Model (lane) | Model error | Base plane, measured | Highlight group, measured | Highlight group, model |
  | --- | --- | --- | --- | --- | --- | --- |
  | Butterfly, 99 planes, 100 groups | 19.2 min | 23.4 | +22 % | 7.7 s | 3.8 s | 7.1 / 6.7 s |
  | Scarab, 135 planes, 68 groups | 16.6 | 18.7 | +13 % | 5.3 | 4.0 | 7.0 |
  | Golden beetle, 182 planes, 91 groups, 8 retakes | 49.3 | 50.4 | +2 % | 14.2 (retakes in) | 4.1 | 6.8 |
  | Weevil, 199 planes, no groups (11-23) | 21.4 | 14.3 | -33 % | 6.5 | | |

  The model fails the 10 % test on three of four. Base groups are modelled well (butterfly 7.2 s modelled, 7.2 s
  from intent to last RAW). The error is `timing::highlight_group`: 6 s of overhead a group, measured on
  2026-11-24; the owner's captures since 12-02 take 3.8 to 4.1 s a group. The weevil was shot on 11-23, before the
  capture's speed-ups of 11-24, so its journal cannot test today's model. MEASURED (journals); DERIVED (base plane
  plus groups a plane times group time reproduces each journal within 1 %). My capture list above used the same
  6 s figure, so its minutes are on the safe side.
- **The savings with measured costs** (0.6 of W3; DERIVED from each journal's own costs):

  | Stack | Today | Groups every 2nd plane | Groups every plane | Lane's figure, every plane |
  | --- | --- | --- | --- | --- |
  | Butterfly | 19.1 min | 12.7 (33 %) | 16.9 (12 %) | 1 % |
  | Scarab | 16.5 | 10.0 (39 %) | 12.7 (23 %) | 14 % |
  | Golden beetle | 49.3 | 29.0 (41 %) | 32.6 (34 %) | 29 % |
  | Weevil | 21.4 | 12.6 (41 %) | 12.6 (41 %) | 41 % |

  So "groups on every plane take back most of the saving" is overstated: they take back between a sixth and two
  thirds of it on these stacks.
- **The owner's line, branch by branch** (read from `line`):
  - Ordinary: "Step 10 instead of 6: 0.6 of the depth this subject's finest detail stays sharp over (18 units,
    measured); 82 planes instead of 135, about 3 minutes less; highlight groups on every plane". True in planes;
    the minutes understate (about 4 by the journal). "0.6 of the depth ... stays sharp over" is near enough true
    (the width is a sigma, not a sharp depth) but not plain: "Step 10 instead of 6, from how deep the finest detail
    stays sharp here (18 units)" would be plainer.
  - Fallback: the first clause gives the coarser band's width as "the depth this subject's finest detail stays
    sharp over", then says the finest detail had too little signal. Untrue, and it contradicts itself. The width
    named should be the one the step was held to.
  - Held to today's step: "Step 6 kept: ...; so held to the calibration's step". True.
  - Plane floor: "held to keep 16 planes". True.
  - Exposure held: "if it has highlight groups, put them on every plane". True and plain, but it asks the owner to
    do by hand what the planner otherwise does.
  - Minutes: on the butterfly the model gives 23.4 before and 23.1 after, so the line would say "about the same
    time"; by the journal's costs it is 19.1 against 16.9, about 2 minutes (12 %) less. Untrue for the owner.
- Not checked: C1's `depth_for` still reads the estimator's 0.45 step when both switches are on (the lane says
  so); two rules disagreeing, both off by default.

### The design question: a policy between every plane and every second

- **What the evidence supports.** What mattered was how far in focus a plane's borrowed group lies: groups every
  12 units (every plane of the coarse plan) kept 0.994 on glints, every 24 units 0.978 with a fringe (window).
  Today's plans put them every 12 to 16 units. Nothing between 12 and 24 was tested. So the supported rule is about
  spacing in lens units, not "every plane": keep the groups no further apart than today,
  `every = max(1, floor(2 x today's step / new step))`. On the owner's stacks that is still every plane (12/10,
  16/12, 14/12), so it saves nothing there; it stops the planner moving groups to every plane when the step is only
  a little coarser (7 to 8 would otherwise take longer than today).
- **A depth-banded policy is promising, not shown.** The renders say "17 planes fused" for the whole scarab's 68
  highlight groups, and 9 for the halved plan's 34: most groups seem to add nothing, because nothing clips where
  they are in focus. Groups only in the depth range where clipping is in focus, on every plane there, could keep
  the glints and most of the saving. ARGUED from the log lines; what "planes fused" counts is UNVERIFIED.
- **Does the fringe come with any thinning?** At 24 units yes, at 12 no, between unknown. It was visible only at
  the brightest clipped glint, at 100 %.
- **What rig night 6's C1, rendered three ways, can tell:** with identical frames, whether groups on every second
  plane of the coarse plan (C1-g2) differ from every plane (C1) beyond the F1 to F2 null, at glints and elsewhere,
  and how much the groups matter at all (C1-g0). Rendered a fourth way, with groups dropped where C1's highlight
  report shows nothing fused, it tests the depth-banded policy on the same frames. **What it cannot tell:** any
  spacing other than C and 2C (10 and 20 units on the scarab); whether a planner could predict the fused depth range
  from the calibration before the capture (that needs the survey's highlight map compared with the render's
  report); and the time of a plan with fewer groups (only C1's own capture is timed; the rest is derived from
  per-group costs, now measured at about 4 s).

## Last read: the lane's third round (9ddee522e..309ae0d64)

Merged into this branch (261070dde) and read: `ad1ac8d9c` (timing), `577fef680` (minutes, wording, floor, spacing),
`309ae0d64` (the 5 % rule), the record's newest sections and `journal-cadence.json`.

### Verdict

- **Fit to merge behind `plan.step`, off: yes.** One thing is not behind the switch, and is right: the timing fix
  and the ladder fix change the desktop's time estimates for everyone (below).
- **Fit for the owner to switch on after a rig night confirms the picture: yes, with two conditions.** Move the
  saving threshold from 5 % to 10 % (below), and have the rig night also time C1 and count the restoration's usable
  tiles on the coarse arm.

### Checks

- **Builds and tests** on the merged head, the lane's target, lean settings: `cargo test --locked -p strehl-capture
  --lib timing` 5 passed ("Compiling strehl-capture"); `cargo test --locked -p strehl-ui --bin strehl-ui` 1853
  passed, 0 failed, 58 ignored ("Compiling strehl-ui"); clippy on both crates with `-D warnings` exit 0; fmt exit
  0. VERIFIED. The switch-off row and marker are tested
  (`the_desktops_row_and_step_marker_follow_the_planner_behind_its_switch`, off and on). VERIFIED.
- **No host binary calls `timing::highlight_group`.** Callers: `strehl-ui` only (`capture-plan.rs`
  `stack_seconds_at` and the highlight row, `capture-step-plan.rs`). `strehl-capture`'s host side uses
  `timing::initial_plane`, `initial_setup`, `initial_cycle` and `RunTiming` (`worker.rs`, `session.rs`, `app.rs`);
  `worker.rs` has its own private `fn highlight_group`, a capture routine, not the timing one. So the Pi's estimates
  do not change and no deploy is needed. The Pi's initial estimate counts no highlight groups at all and is replaced
  by measured cycles; that is older than this change. VERIFIED (call graph, `git grep`).
- **Not behind the switch:** the 4.1 s overhead and the ladder fix (every group of a ladder counted, not the first)
  change every place the desktop estimates a stack's time: the plan summary's minutes, the guide's settle and
  warm-up rows, the rig settings' plan time and the schedule dialog's end time. They do not change plans or
  journals. They are corrections (the three journals now model within 6 %, against 13 to 22 % long before), but the
  coordinator should know the owner will see different minutes with the switch off. ARGUED (read).
- **Fallback:** bounded by the finest band above the band used that has a fitted width; wording one sentence per
  case, each true. **Floor:** 20 base planes from Start to End, above the one failing case's 18. **Spacing:**
  `max(1, floor(every_today x today / step))`. VERIFIED (read; tests pass).
- **A correction to my previous section:** I wrote that the spacing rule stops the planner moving groups to every
  plane when the step is only a little coarser (7 to 8). It does not: floor(2 x 7 / 8) is 1, so any coarser step
  puts the groups on every plane when today's are every second. What stops a longer capture is the lane's new
  saving rule. My error.

### Which savings are right

**The lane's.** I priced a highlight group at its intent-to-last-RAW time (3.8 to 4.1 s) and assumed the rest of
each plane, so my split of each journal into base and groups was circular: any group cost would have summed to the
total. The direct measure is the difference between planes with and without groups in the same journal. I re-ran
it myself from the journals (`cadence.py`, medians): 4.37 s a group on the butterfly (two-group ladder), 4.99 s on
the scarab, 4.74 s on the golden beetle (the lane's means: 4.43, 5.08, 5.69; the golden beetle's mean carries its
retakes). Base planes without groups: 7.20, 4.82, 13.16 s. These reproduce each journal's total. MEASURED.

**The one table for the owner.** Basis, in a sentence: each stack's own journal, with a plane costing what its
planes without highlight groups took and each group what it added to the planes that had one, at 0.6 of the
measured width and with the groups no further apart in focus than today's.

| Stack | Today | At 0.6 of the width | Saved |
| --- | --- | --- | --- |
| Butterfly (step 8 to 12, groups on every plane) | 19.2 min | 17.6 min | 8 % |
| Scarab (step 6 to 10, groups on every plane) | 16.6 min | 13.5 min | 18 % |
| Golden beetle (step 7 to 12, groups on every plane) | 49.3 min | 33.6 min | 31 % |
| Weevil (step 7 to 12, no groups; its 11-23 pace) | 21.4 min | 12.6 min | 41 % |

DERIVED. My earlier 12, 23, 34 % are withdrawn.

### The 5 % rule

- On the butterfly the fixed model reads 6 % against 8 % by the journal: the model charges each group of a ladder
  its full overhead, while the journal shows a two-group ladder costing 4.4 s a group against 5.1 s for a single
  group. So the decision there turns on a 2-point difference between model and capture. Not sound as a line: the
  choice should not flip on the model's own error, which the lane's test allows up to 10 % and measures up to 6 %.
- What is at stake at the line is small either way: about 1 to 1.5 minutes on a 19-minute capture, against a
  coarser step whose cost was measured as small but real (every third plane outside the null; glints held only by
  denser groups).
- **I would set it at 10 %.** On the four stacks that gives butterfly today's plan (model 6, journal 8), and the
  scarab (18 to 19), golden beetle (31) and weevil (41) the coarse plan, none of them within 2 points of the line by
  either model or journal. A change worth asking the owner to accept should be one the model can resolve. DERIVED.

### Still missing before the owner switches it on

1. The rig night's picture verdict (section "Capture list for rig night 6").
2. From the same night: C1's own capture time against the model with groups on every plane (the only measured
   capture of the planned group spacing), and the number of usable in-focus tiles the restoration finds on C1 and on
   P against 8.
3. The threshold at 10 %.

## Delta read: travel past the subject (e04b70bad..fbcb860a6)

Merged (e917a3ec6) and read: `capture-step-plan.rs`, `capture-measure.rs`, the tests, the record's new section,
and the engine's `merge_cmd/axial-colour.rs` `peak` and `capture-measure.rs` `measured_bounds`.

**Verdict: fit to merge behind `plan.step`, off: yes.** For the owner it is not yet a guard of the restoration: it
checks travel in steps, not the two other things the engine's test needs (below), so it would pass the night 5
beetle at 0.6 of its width.

- **Builds and tests:** `cargo test --locked -p strehl-ui --bin strehl-ui` 1854 passed, 0 failed ("Compiling
  strehl-ui"); clippy `-D warnings` exit 0; fmt exit 0. VERIFIED.
- **What the engine's test needs** (`peak`, read): at least 7 frames; after two passes of a 1-2-1 smoothing, the
  maximum at frame index 2 or later and at `n - 3` or earlier, so 2 frames each side of it; the peak at least twice
  the curve's lowest value (`amp >= floor`); at least 4 contiguous frames above 30 % of the peak (`hi - lo >= 3`);
  and a log-parabola whose vertex lies within 2.5 frames. So "2 frames past" is what the index test needs, and it
  is the bare minimum: a surface half a step inward of where the readout puts it, or a maximum the smoothing moves
  by one frame, puts the end cells at index 1. It also does nothing for the other two conditions. The contrast test
  needs the curve to fall by half within the travel, which is a matter of widths, not steps; the 30 % run needs the
  step small against the curve's width. VERIFIED (code); ARGUED (consequences).
- **Branches against failing inputs** (read; tests pass):
  - Subject reaching past the sweep, or no readout: today's plan kept. Right.
  - Owner's marks short of the needed ends: today's plan kept, the line gives the Start and End needed. Right.
  - Calibration-set bounds: widened. `ends` returns `(min(lo, needed lo), max(hi, needed hi))`, so it can never
    shorten. An owner's mark can sit inside the calibration's bounds (`measured_bounds` keeps a mark beyond the
    measured end on a side with no suggestion); the CLI leaves a suggestion out only when the subject reaches past
    the sweep (`depth-contrast.rs`), and that case is refused first, so no owner mark is moved today. It rests on that
    pairing; marking ownership per side would make it hold on its own. ARGUED.
  - The 10 % rule counts the widened plan: `times` takes today's span for today and the widened span for the plan.
    VERIFIED (read).
- **The floor of 7** is the engine's hard minimum and protects nothing else. The 20 planes over 171 units that
  planned no tiles had nearly three times that; a floor of 7 would let it through, and the travel check would pass
  it too whenever 2 steps of travel exist, because what failed there is travel short against the width, not frames.
- **The night 5 beetle at 0.6 of its width (about 45 units, step 27):** with calibration-set bounds the planner
  would widen to 54 units past each end and plan it; with the owner's marks that wide it would plan it too. The
  engine planned 4 tiles there. So the guard would have passed it. ARGUED (the beetle's span and readout are not in
  this record).
- **Wording.** Widened: "Start and End N units further out so the subject's ends are seen in focus". Kept with
  marks: "step N needs Start at or below L and End at or above H for the subject's ends to be seen in focus; set them
  further out to use it". No readout: "... so step N cannot be checked against the subject's ends". All true and
  plain enough; the second is long.
- **What would make it a guard:** travel past each end of at least 3 steps and at least about 1.5 widths (so the
  curve falls below half), and a step that leaves at least 5 frames above 30 % of the peak (the restore-short
  review's figure). Or the engine fix that review names: count the peak rule in widths, not frames.

## Delta read: the engine's whole focus test at the new step (fbcb860a6..aa0a35172)

Merged (7f57d79e5). `cargo test --locked -p strehl-ui --bin strehl-ui` 1858 passed, 0 failed ("Compiling
strehl-ui"); clippy `-D warnings` and fmt exit 0. VERIFIED.

**Fit to merge behind `plan.step`, off: yes.** **Does it protect the restoration: yes, against what the step itself
does, but by a model of the focus curve about twice too narrow, so the protection costs most of the saving.** The one
residual case is contrast on a thin subject, which today's plans share.

### The 5-frame rule

- **Derivation (checked):** the amplitude sigma `s` gives an energy sigma `s / sqrt 2`; two 1-2-1 passes add 1
  frame squared; above 30 % lies 3.10 smoothed sigmas; the worst phase holds floor(L) frames. 5 frames need a smoothed
  sigma of 1.61 frames, an energy sigma of 1.26 frames, so `step <= s / 1.787 = 0.559 s`. The arithmetic is right.
  DERIVED.
- **Against real curves it is too narrow.** The model takes the engine's curve to be as narrow as the finest ring
  (energy sigma 11.5 to 13.5 units on the owner's stacks). The stacks' own through-focus energy curves, fitted per
  tile by the estimator in 0.06 to 0.30 cycles/px (`tile_fits.energy_sigma`, lane logs), are 21.6 to 26.1 units at
  the narrowest tile and 26 to 32 at the median: 1.0 to 1.3 times W3 at the narrowest, about twice the model. The
  engine's own curve (band 0 of the depth guide, differences of Gaussians of sigma 0 to 1 plane pixel) covers about
  the same frequencies and is dominated by the lower ones, so it is wider than the finest ring too. ARGUED (band);
  MEASURED (widths, `runs.py`).
- **Frames above 30 % on those real curves, at the worst tile:**

  | Stack | Lane's step (0.559 of narrowest ring) | 0.6 of W3 | 0.7 of W3 |
  | --- | --- | --- | --- |
  | Butterfly | 10: 8 frames | 12: 7 | 14: 6 |
  | Scarab | 9: 8 | 10: 7 | 12: 6 |
  | Golden beetle | 10: 7 | 12: 6 | 14: 5 |
  | Weevil | 10: 8 | 12: 6 | 14: 6 |

  So 0.6 of the width already leaves 6 or 7 frames on every stack's narrowest real curve; the rule that holds the step
  to about 0.5 is buying margin nothing measured asks for. DERIVED from MEASURED widths (the tiles are 256 px with some
  relief; the narrowest is close to flat, kappa 1.0 to 1.3).
- **The fix needs no engine change:** the survey's coherent record already carries the tiles' energy widths
  (`tile_fits`). Basing the 5-frame rule on the narrowest measured energy width (or its low percentile) instead of
  the narrowest ring would plan 0.6 of W3 on all four stacks and give back 8, 18, 31 and 41 % (the butterfly then
  kept by the 10 % rule).

### The other conditions

- **Travel** of the larger of 3 steps and 1.5 widths covers the frame index test with a step to spare. The
  contrast test (peak at least twice the curve's lowest value) is set by the real curve's width: it halves 1.18 of
  its sigma from the peak, which is 1.2 to 2.0 W3 on the measured curves. A subject deep enough (about a width or
  more) passes on its far side; a thin one, within a width, could leave cells in the middle short of half on both
  sides. Today's plans have no more travel, so this is not the coarser step's doing. ARGUED.
- **Ownership** per side, and a missing suggested end treated as reaching past the sweep: read, tested. VERIFIED.

### The night 5 beetle at step 23 with full travel

On real curves the beetle's energy sigma is about 43 to 73 units (1.0 to 1.7 of its W3 of 43); at step 27 that is 5
frames or more above 30 % at the worst, at step 23 6 or more. So the drop from 19 tiles at step 18 to 4 at 27 on arms
without travel was not the 5-frame condition: on a 270-unit part with no travel, the frame index test (2 frames each
side) and the contrast test (a curve 45 to 75 units wide does not halve inside the part) remove most cells. With
full travel I expect step 23 to keep at least the 19 that step 18 kept without it. ARGUED; not rendered.

### The scarab on the line

10.5 % against a 10 % line rests on the run rule taking step 9 from a narrowest ring of 16.3 units, whose band
carries signal over noise 1.3. A ring 2 % narrower gives step 8 and today's plan. The model itself fits the scarab's
journal within 0.1 %, so the time is not the fragile part; the step is. With the run rule on measured energy widths
the scarab plans step 10 and saves 18 %, clear of the line. Fix the rule, not the line.

### Wording

The new branch: ", held to 9 so a sharp surface stays above 30 % of its peak over 5 frames (finest detail sharp over
16 units)". True but not plain. Suggest: ", held to 9 so the restoration can still find where each surface is
sharpest". The other branches as before.

### What remains for the owner

As built: butterfly nothing, scarab 10.5 % (fragile), golden beetle 17 %, weevil 30 %. That is worth offering only on
the golden beetle and weevil kind of stack. With the 5-frame rule read from the measured energy widths, `plan.step` is
worth offering on its own (18 to 41 % where it changes anything), with no engine change. The engine change (the
peak test in focus distance, not frames) would let the planner drop the 5-frame rule and the step-counted travel
altogether; it is the cleaner end state, not a precondition.

## Delta read: the five-frame rule on measured focus curves (aa0a35172..5101d7430)

Merged (c44230d1d). `cargo test --locked -p strehl-ui --bin strehl-ui` 1858 passed, 0 failed ("Compiling
strehl-ui"); clippy `-D warnings` and fmt exit 0. The switch-off tests are untouched (the diff adds only helpers,
`fits` and `owner_stacks`). VERIFIED.

**Fit to merge behind `plan.step`, off: yes. Sound as a guard: yes, on the owner's four stacks, conditional on one
ARGUED premise** (the engine's peak curve at least as wide as the estimator's tile curve), which restore-short is
measuring.

- **The quantity.** My earlier 6-or-7 frames were computed on the narrowest single tile, not the 10th percentile.
  The lane's 10th percentile is the third narrowest of 20 to 24 tiles, 0.3 to 4.5 units wider. On these stacks it
  does not matter: the rule caps the step at 18 to 22 units, above 0.6 of W3 (10 to 12), so 0.6 of the width plans
  every step. At the planned step the worst single tile has 7, 7, 6 and 6 frames above 30 % (butterfly, scarab,
  golden beetle, weevil); none of the 92 fitted tiles falls under 5. MEASURED widths, DERIVED frames
  (`p10.py`). These are 20 to 24 sampled tiles, not the restoration's own count; the restore-short review measured
  that count at every second plane, 15 to 117 against 8.
- **Fallback `W / sqrt 2`: cautious.** 12.9 to 14.9 units against measured tenth percentiles of 23.5 to 28.6, about
  half. It would cap the step at 10 to 11 (one unit under 0.6 W on three stacks). DERIVED.
- **Fewer than 10 fitted tiles:** the estimator offers no step below its own 10-tile floor, so the planner refuses
  earlier and today's plan stands; the branch is reachable only through a record without `tile_fits` (an older
  survey), where it falls back to the cautious width. Failing input it does not catch: a subject whose tiles are
  mostly steep relief, which broadens even the tenth percentile while the engine's small cells stay narrow. Then the
  0.6 W cap is the only guard, and on a curve as narrow as `W / sqrt 2` it leaves 4 frames at the worst phase, the
  engine's bare minimum. ARGUED.
- **Wording, as the owner reads it:** "held to 9 so the restoration can still find where each surface is sharpest"
  and "Step N kept: step M needs Start at L or lower and End at H or higher" (the template): plain, true, short.
- **The night 5 beetle at step 25.** That is 0.6 of its W3 of 43.1, rounded down, so the five-frame rule is not what
  sets it; last round's 23 came from the ring rule. It does worry me somewhat: 25 is close to the 27 at which the
  engine kept 4 tiles, and on the beetle nothing has measured the engine's own curve. With full travel I still expect
  it to keep enough (section on the sixth round), but it is the case to check, not to argue.
- **Before the owner is offered the switch, the rig night must show:** usable restoration tiles, counted by the
  engine, on a full-travel arm at 0.6 of the width, at least twice the 8 needed, on the owner's own staging and on
  one closest-focus subject like the night 5 beetle; and restore-short's measured engine curve widths at least as
  wide as the estimator's tenth percentile.

## Final delta read: W / sqrt 2 always, and a 20-width span (5101d7430..432c753d3)

Merged (96b511cad). `cargo test --locked -p strehl-ui --bin strehl-ui` 1859 passed, 0 failed ("Compiling
strehl-ui"); clippy `-D warnings` and fmt exit 0. VERIFIED.

**Correction to my sixth and seventh rounds above:** the engine's own curve, measured by restore-short, is narrower
than the estimator's tile fits, not wider (`reviews/restore-short-2.md`, section 1). My statements that the ring
model was "about twice too narrow" and that 0.6 of the width leaves 6 or 7 frames are withdrawn; `W / sqrt 2` is the
right model, and this round uses it.

**Fit to merge behind `plan.step`, off: yes.** No failing case found.

- **Five-frame rule:** `curve_width(width) = width / sqrt 2`, no tile fits, cap 0.559 W. Matches the second
  restore-short review. VERIFIED (read).
- **The span guard counts the right span:** `hi.abs_diff(lo)` after `ends`, so the final Start to End including any
  widening of the calibration's own bounds; owner marks that would need moving are refused before it. Measured in
  `c.width`, the width the step came from: on a fallback that is the coarser band's, wider, so the guard is stricter
  there. Placed before the 10 % rule, so a shallow stack is kept whatever it would save. VERIFIED (read; tests at 19
  and 20 widths, the beetle's slab and a part of it kept, the whole beetle planned).
- **Wording:** "Step N kept, with today's highlight groups: Start to End is too shallow for a coarser step". Plain
  and true. The readout row then ends "; today's plan kept". Fine.
- **Switch-off tests untouched:** the off parts of `the_readout_row_states_...` and
  `the_desktops_row_and_step_marker_...` still assert the exact old row and marker. The on part of the desktop test
  changed: its fixture spans under 20 widths, so it now checks that today's plan stands. No desktop-level test now
  plans a changed step end to end; the unit tests over `choose` and `decide` cover it. A small gap, not a blocker.
- **Plans** (the lane's, matching mine): butterfly kept, scarab 10 (18 %), golden beetle 11 (24 %), weevil 11 (36 %).

**For the owner, in one sentence:** before `plan.step` is offered, one rig night must shoot one of your usual
subjects over its whole depth twice, at today's step and at the planner's coarser step with highlight groups on every
plane, and show that the coarser stack still restores, cannot be told from today's picture at 100 % on its glints
and finest hairs, and really takes the shorter time.
