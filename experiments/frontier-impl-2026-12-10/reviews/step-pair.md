# Review of lane step-pair: is step 12 free on the weevil?

Independent review of [step-pair.md](../step-pair.md) at 5384dbae2, rig night 7's matched set
([rig-night7.md](../rig-night7.md)). Worktree `C:\strehl-scratch\impl\wt\review-step-pair`, branch
`impl/review-step-pair`. No product code changed. Scripts, results and crops in [step-pair/](step-pair/).

## Verdict

- **`plan.step` can be offered as an option, off by default: yes.** Nothing I can find is visible at native
  size, and the measured cost is small. But the lane's "step 12 cost nothing" does not hold. With the
  restoration taken out (my window renders, restoration off), **both step-12 captures lose a little detail
  against the step-8 repeat: 1.2 to 2.0 % of the mid band (B2) and about 4.3 % of the fine band (B3)**, more in
  bright tiles (up to 2.5 % and 7 %). The two captures (C1 and P) agree. MEASURED.
- **The bright-tile tail is real in both step-12 captures and is not the highlight-group rule.** P sits with
  C1, not with the null. Dropping C1's groups to every second plane changes nothing; at step 32, groups on
  every plane bring bright tiles closer to F1, not further. The tail is consistent with the step. It cannot be
  pinned on it alone: bright tiles also move when the same step-8 frames are merged in a shorter window.
- **The lane's chosen measures could not have seen a step-12 loss.** As installed, the restoration differs by
  up to 9 % of B2 between two step-8 captures given the same cutoff and target, far more than the step costs.
  And rho2 moves as much between two step-12 captures (C1 against P) as between step 8 and step 24.
- **What to tell the owner:** about 30 % fewer planes on this subject (86 instead of 121, about 9 minutes);
  a measured loss of a few per cent of the finest detail, largest on glints; at 3x side by side, small glint
  cores are a shade dimmer; not seen at native size or at Web size. One subject, one band, crossed polarisers.

## What I ran (all in scratch, all deleted at the end)

- **Reproduction.** The lane's `an.py` re-run on the rig lane's four masters (read through hard links): F2, C1
  and P against F1 match the lane's lines digit for digit; its bright-tercile tail too (0.988 / 0.974 / 0.944,
  0.990 / 0.969 / 0.888). VERIFIED (`results/lane-repro.log`).
- **14 renders**, `C:\strehl-scratch\impl\integration\c16\package\strehl-cli.exe` in place, GPU fold, empty
  private cache each, one at a time under `gpu.lock`, arms of 48 to 128 RAWs built by hard link
  (`scripts/arm.py`, `scripts/armp.py`). Each started at 33.8 to 34.9 GB available with the owner away
  (idle 17 020 to 17 562 s) and no quiet flag. Lowest available 11.1 GB (F1k4-fit), peak private 26 to 39 GB;
  my watchdog (stop at 10 GB, by pid) never fired. No timings. `results/renders.txt`, `results/batch.log`.
- **Two of them repeat the lane's**: F1 thinned to step 24 (`cf60d87c...`) and to step 32 with F1's fit
  (`8eda6b59...`). Both masters are byte-identical to the lane's. VERIFIED.
- **Twelve are new**: F1 step 32 with groups on every second plane; and a **window** of the band, 24 215 to
  24 375, cut from F1, F2, C1 and P (P's base and 0.5 s groups only, made plan-form like the others), rendered
  with the restoration **off**, and F1, F2, C1 (groups every plane and every second plane) and F1 thinned to
  step 32 with **F1's cutoff and target given**. Tiles are read 48 units inside the window (24 263 to 24 327,
  633 tiles), the same rule as the lane's band margin.
- **My own tile selection** (`scripts/rv.py`, the rules in its header, fixed before any of my pairs was
  computed; two amendments, also before, both recorded there). Paired block bootstrap (512 px blocks) for medians.
- Isolation: listings of the six night-7 capture folders, `%LOCALAPPDATA%\strehl` (1 405 files) and
  `D:\StrehlCaptures` (17 658) before and after: UNCHANGED (`results/listing-diff.txt`). VERIFIED.

## 1. Can the metric see a too-coarse step at all?

| Against F1, my 4 174 tiles | rho2 median | rho2 p10 | Note |
| --- | --- | --- | --- |
| F2 (null, step 8) | 0.9946 | 0.967 | |
| C1 (step 12) | 0.9946 | 0.949 | |
| P (step 12, product route) | 0.9899 | 0.928 | as low as the lane's step-24 arm |
| F1 thinned to step 24 (shared frames, own restoration) | 0.9954 | 0.951 | above the null |
| F2 thinned to step 24 (lane) | 0.9898 | 0.925 | the lane's "known bad" |

- **rho2 does not measure the step.** The lane's 0.005 gap between "fine" and "bad" exists only between
  independent captures. P, an independent step-12 capture, reads 0.990 like step 24 from independent frames. So
  capture and route move rho2 as much as a step of 24 does. MEASURED. (The same frames thinned to step 24 read
  above the null, but they share F1's noise, so that row is not a like quantity with the null and is not part of
  the argument; see "Applied".)
- **Sampling resolution of the median:** C1 minus null, against F1, −0.00004 [5 to 95 %: −0.0007, +0.0006];
  against F2, −0.0013 [−0.0019, −0.0008] (`results/boot.jsonl`). Scaling the step-24 gap with step squared
  (the sampling model) predicts about −0.0008 for step 12: inside both intervals. rho2 cannot tell step 12 from
  step 8 on this data. DERIVED.
- **T as installed cannot either.** With F1's cutoff and target **given to both**, the F2 window restores
  8.9 % more of B2 than the F1 window (WF2-fit 1.092; restoration off 1.003). The engine still measures each
  capture's own blend transfer (0.89 against 0.92 at 0.2 cycles/px) and noise. So the lane's "-fit" arms were
  not restoration-equal. MEASURED. So the full-band null's +7 % is most likely this, not the 8-tile cutoff, and
  anything under about 9 % of B2 is hidden between captures as installed. ARGUED.
- **With the restoration off, T can.** Window, B2 and B3 medians against WF1-off:

  | Arm (window, restoration off) | T2 | T2 minus null [5 to 95 %] | T3 | T3 minus null |
  | --- | --- | --- | --- | --- |
  | F2 (null, step 8) | 1.003 | | 0.967 | |
  | C1 (step 12) | 0.984 | −0.020 [−0.025, −0.014] | 0.924 | −0.043 [−0.058, −0.029] |
  | P (step 12) | 0.991 | −0.012 [−0.018, −0.007] | 0.924 | −0.043 [−0.058, −0.031] |
  | F1 thinned to step 32 (shared frames) | 0.964 | −0.040 [−0.046, −0.034] | 0.895 | −0.072 |
  | F1, shorter window (24 247 to 24 343), same frames | 0.996 | | 0.948 | |

- **The smallest loss this data can see:** about 0.5 to 1 % of B2 with the restoration off (sampling only; one
  null, so the capture-to-capture spread is unknown); about 9 % of B2 as installed. Step 12 sits between: it is
  distinguishable from step 8 restoration-off (both captures), and from step 32 (about half of step 32's B2
  loss), but not as installed. MEASURED / DERIVED.
- The step-thin review's model predicts about 1 % of B2 for step 12 at W = 23.1 (worst phase 3 %); measured
  1.2 to 2.0 %. DERIVED.
- The shorter-window row is a check on the window ends: the same frames with ends 16 units from the read tiles
  lose 0.4 % of B2, so ends 48 units away do not explain C1 and P. Its B3 (0.948) shows B3 also moves for
  reasons other than the step. MEASURED / ARGUED.

## 2. The bright-tile tail, with P

| rho2 10th percentile by brightness third | Dim | Middle | Bright |
| --- | --- | --- | --- |
| Full band, lane's rule: null / C1 / P | 0.988 / 0.990 / 0.972 | 0.974 / 0.969 / 0.945 | 0.944 / 0.888 / 0.882 |
| Full band, my rule: null / C1 / P | 0.988 / 0.990 / 0.977 | 0.970 / 0.962 / 0.938 | 0.946 / 0.897 / 0.883 |
| Window, restoration off: null / C1 / P | 0.983 / 0.978 / 0.950 | 0.960 / 0.945 / 0.927 | 0.945 / 0.916 / 0.913 |
| Window, off: F1 frames, shorter window | 0.973 | 0.946 | 0.927 |

- **Placement.** T and rho2 are read on the linear masters, where P's display placement does not enter (P's
  power ratio against F1 is 1.03). So "placement matched" holds for every number here by construction.
- **P sits with C1, not with the null**, in the full band and with the restoration off. Plainly: on this
  evidence step 12 costs something in bright places. Size, window, restoration off: C1 loses 2.5 % of B2 and
  7.3 % of B3 in the bright third; P 1.7 % and 5.6 % (`results/window-terciles.txt`). MEASURED.
- **Not the highlight groups.** C1's window with groups on every plane against every second plane, same frames,
  F1's fit given: bright p10 0.928 against 0.926; median rho2 difference +0.00006 [−0.0005, +0.0007]; T2
  +0.0013 [−0.0006, +0.0037]. At step 32 on F1's frames, groups on every plane read closer to F1 in bright
  tiles than groups on every second plane (p10 0.895 against 0.857; glint T2 0.950 against 0.890). MEASURED.
- **Not registration.** C1's per-tile residual shift is no larger in bright tiles (p90 0.114 px; the null's
  0.132), and the field-only reading gives the same tail (0.893). MEASURED. P's registration is worse
  everywhere (p90 0.20 to 0.23 px), which is why P is also lower in the dim and middle thirds.
- **Not clipping or fusion alone, but not the step alone either.** Bright tiles (brightest sample over 1.23 in
  the linear master; glints reach 9, so fused samples) are the most sensitive to any change in which frames
  the fold draws on. F1's own frames in a shorter window show most of the same signature (0.927; B3 −7 %). So
  the tail fits the step and the data cannot apportion it further. ARGUED.

## 3. The null

- **How F2 differs from F1:** a second stand, 72 minutes of lamp age, its own restoration (8-tile cutoff, and
  as shown above a blend transfer and noise that add 8.9 % of B2 even with F1's cutoff given) and a **focus
  offset**: F2's depth map reads 13 units above F1's early in the band and 5 to 7 late; C1 8, then 3 to 4; P 16,
  then 7 (one bin near 24 360 reads near 0 for all three; `results/depth.txt`). All three agree in shape, so F1
  is the odd one out early in its run. MEASURED.
- **Was the null inflated enough to hide a C1 loss?** In T as installed, yes: +7 % against F1 is larger than
  anything step 12 does. In rho2 against F1, C1 equals the null; against F2, C1 is 0.0013 below it (interval
  −0.0019 to −0.0008). With the restoration off the null is clean (T2 1.003 [1.000, 1.007]) and C1's loss shows.
- **An honest interval for "no loss":** there is none to give; the restoration-off reading excludes zero.
  Step 12 against step 8 on this band: **B2 −0.7 to −2.5 %, B3 −2.9 to −5.8 %** (5 to 95 % over both step-12
  captures), from one null. As installed, that sits well inside the ±9 % the restoration adds between captures.

## 4. Tile selection fixed before looking

- My rules (`scripts/rv.py` header): both depth maps measured and agreeing within 8 units after removing their
  smooth offset; B2 power over 100 x the floor in **both** F1 and F2; subject level; no dark-key rule; terciles
  on the mean of F1's and F2's brightest sample, glints included. 4 174 tiles (the lane's 4 202).
- Two amendments, both before any of my pairs was computed (the lane's results had been read, as they must be),
  recorded in the script: the plain 8-unit agreement would have dropped most early-band tiles because of the
  focus offset in section 3; and the "far" rule found no tiles, because the depth map is empty past the band.
- **The answer does not move.** C1's median rho2 equals the null's; the bright tail stays (0.897 against
  0.946); the middle third shows a small gap the lane's selection did not (0.962 against 0.970). MEASURED.

## 5. The eye

Strips **F1 | C1 | F2 | P**, 256 px native and the centre 96 px at 3x by pixel repetition; one display transform
per place for all four (linear gain, sRGB curve, 8 bits; not the owner's look); whole-pixel placement by phase
correlation; places by rule, chosen before looking (`scripts/places.py`); origins in
[crops.json](step-pair/crops/crops.json).

| Place (rule) | Native | 3x |
| --- | --- | --- |
| Worst bright tile for C1 where the null is fine (x 7 600, y 3 568) | [subject gain](step-pair/crops/bright-worst-subject-native-x7600-y3568-256px.png), [peak gain](step-pair/crops/bright-worst-peak-native-x7600-y3568-256px.png) | [subject](step-pair/crops/bright-worst-subject-zoom3x-x7600-y3568-96px.png), [peak](step-pair/crops/bright-worst-peak-zoom3x-x7600-y3568-96px.png) |
| Worst glint tile for C1 (x 1 712, y 2 192) | [native](step-pair/crops/glint-worst-native-x1712-y2192-256px.png) | [3x](step-pair/crops/glint-worst-zoom3x-x1712-y2192-96px.png) |
| Worst dim or middle tile for C1 where the null is fine (x 3 728, y 848) | [native](step-pair/crops/detail-worst-native-x3728-y848-256px.png) | [3x](step-pair/crops/detail-worst-zoom3x-x3728-y848-96px.png) |
| Most detailed tile in F1 (x 7 984, y 4 784) | [native](step-pair/crops/texture-native-x7984-y4784-256px.png) | [3x](step-pair/crops/texture-zoom3x-x7984-y4784-96px.png) |

- At native size the four panels look alike to me at every place. I would not pick C1 out. ARGUED.
- At 3x, in the bright and glint strips, the small glint cores in C1 and in P are a shade dimmer and less white
  than in F1 and F2 (worst glint: F1 and F2 show a white core, C1 and P a cyan one). The two step-8 panels pair
  up, and so do the two step-12 panels. In the owner's look, glints this bright are compressed by the tone
  curve, which would hide most of it. ARGUED.
- Texture and hair edges: no difference at 3x. ARGUED.

## 6. The restoration clip rule

- **The lane's reading of the code is right.** `clip_level` under `ClipMode::Step` takes the first level, base
  range first, at which at least `MIN_TILES = 8` tiles are cool, and stops; it never compares with the next
  level. In `choose_cutoffs_short`, a measured fit that fails the screen is "not stored" but its cutoffs are
  returned and used for the stack. F2's log shows both: 8 tiles judged at the base range (no "fused exposure's
  ceiling" line), "3.8 effective tiles by power (fewer than 8)", "not stored: it fails the screen", and cutoffs
  0.599 / 0.672 / 0.773 applied. F1, C1 and P judged at about 9.9 x the base range and kept 59, 56 and 59
  tiles. VERIFIED (code read, four logs).
- **Two corrections.** The cliff is not limited to "8 to 15" tiles: any count from 8 upward at a lower level
  wins over a larger count at the next; 8 is the worst case. And F2's "about 59 at the next level" is inferred
  from F1, C1, P and F2's thinned arms (52, 53), not measured on F2. DERIVED.
- **Is it a fault worth a fix?** Yes, two small ones: the level should not stop at the bare minimum when the
  next level gives several times more tiles, and a fit the stack's own screen rejects should not restore that
  stack when a screened stored fit exists. But the fix will not remove the null's spread: most of F2's +7 % is
  the blend transfer and noise measured per capture (section 1), which the clip rule does not touch. The effect
  of F2's cutoff alone on its picture was not measured (a full F2 render is 368 RAWs). ARGUED.

## 7. Verdict, limits and what a default would need

- **Offer `plan.step` as an option, off by default: yes.** On this subject, step 12 against step 8 saves about
  30 % of the planes for a measured loss of 1 to 2.5 % of the mid band and 3 to 6 % of the fine band (more on
  glints), not visible at native or Web size, and smaller than what the restoration varies between two
  captures at the same step.
- **Say to the owner:** tested on one subject (the weevil), one band (24 023 to 24 503, 20.8 widths, the near
  part of the subject; the far end of the band lay inside it), crossed polarisers with few glints, 5 s base
  exposures, highlight groups every plane, f/8. The small loss is largest on glints. A glossier subject or no
  polarisers may cost more (the step-thin review saw its highlight cost on the scarab).
- **Before it could be a default:**
  1. A glossy subject without crossed polarisers (the scarab), F1, C1, F2 again, with a full-depth arm.
  2. A second null at the same step, so the capture-to-capture spread is measured rather than assumed.
  3. Full-band renders with the restoration off (C1, F1, F2 are 328 to 368 RAWs: they need the memory the rig
     lane had, not this review's 128-RAW limit), to confirm the window result without window ends.
  4. The restoration's per-capture spread understood or reduced first, since it is larger than the step's cost.
  5. A blind A/B at native size in the owner's look, glints included.

## Errors in the lane's record, with corrected text

1. *"490 subject tiles past the far end"* (Method, controls). They are tiles focused 24 455 to 24 487, inside
   the band's last 48 units (`results/lane-select-repro.json`; the depth map is empty past the band). Read:
   "490 subject tiles focused in the band's last 48 units". VERIFIED.
2. *"rho2 ... is shown to flag a coarse step and not to move with the restoration."* The second half stands.
   Read: "rho2 drops by about 0.005 between independent captures at step 24, but P, an independent step-12
   capture, reads as low as step 24: rho2 does not isolate the step." MEASURED. (Amended after the lane's
   remark: the shared-frame example first given here is not a like quantity; see "Applied".)
3. *"Step 12 cost nothing I can see, and the measure that ignores restoration strength puts C1 with the null."*
   Read: "Nothing is visible at native size. With the restoration off, step 12 loses 1.2 to 2.0 % of B2 and
   about 4 % of B3 against the repeat, on both step-12 captures." MEASURED.
4. *"F2 thinned ... with F1's own restoration given to them"* and the "-fit" rows as "restoration made
   equal". Read: "with F1's cutoff and target given; the blend transfer and Wiener noise are still each
   capture's, worth 8.9 % of B2 between the F1 and F2 windows." MEASURED.
5. *"By where a surface lies between C1's planes: flat."* Read: "not measurable here: C1's focus is offset from
   F1's by 3 to 8 units through the band, so F1's depth does not give C1's phase; the expected contrast at step
   12 is under 1 %." The same offset (F2 5 to 13 units) explains why the F2-thinned arms' phase bins rise away
   from their planes (the lane's `step-pair/results/phase.log`). MEASURED / DERIVED.
6. *"Either C1's highlight groups on every plane change bright places, or bright places are the most
   step-sensitive."* Read: "Not the groups (C1's window with groups every second plane reads the same); P, also
   step 12, has the same tail." MEASURED.
7. *"In the middle third C1 reads 0.969 like the null (0.973)."* Holds on the lane's tiles; with mine 0.962
   against 0.970, and restoration-off in the window 0.945 against 0.960. Read "slightly below the null".
8. *"A capture with 8 to 15 cool tiles at the base range"* (complication 2). Read "with 8 or more cool tiles at
   a lower level, however many the next would give". DERIVED (code).

## Applied

Read by diff, record only (5384dbae2..22f1b4fdc on `impl/step-pair`, `step-pair.md`; no renders).

- **All eight corrections are applied**, struck text kept beside each, and the lane's opinion is withdrawn in
  favour of this verdict in a new section "After the review". The numbers it quotes from this review match.
  VERIFIED.
- **Nothing wrong in substance.** One formatting slip: the corrected clip-rule sentence (complication 2) runs to
  156 columns and its bold opens before a struck phrase; worth wrapping, not worth a round.
- **The lane's remark on correction 2 is fair.** F1 thinned to step 24 shares F1's frames and so its noise; its
  rho2 is raised by that and is not a like quantity with the null, which shares nothing. That example does not
  show rho2 is blind to the step. The correction stands on P alone: an independent step-12 capture reading as
  low as step 24 from independent frames. Section 1 now says so.

## What remains unshown

- Full-band restoration-off renders of C1, F1 and F2 (over 128 RAWs). The window is 160 units of the band.
- A second step-8 null; any other subject; glare without polarisers; the far end of the subject.
- The eye in the owner's own look (my crops use a plain linear display); HDR.
- The cutoff-only effect of the clip rule on F2.

## Files

- [scripts/](step-pair/scripts/): `rv.py` (selection, pairs, bootstrap; imports the lane's `an.py`, copied
  unchanged), `arm.py` (the lane's, plus a plane window), `armp.py` (P's window), `render.py`, `batch.py`,
  `listing.py`, `depth.py`, `terc.py`, `ratio.py`, `places.py`, `crops.py`.
- [results/](step-pair/results/): `report.jsonl`, `boot.jsonl`, `select.json`, `window-terciles.txt`,
  `depth.txt`, `lane-repro.log`, `renders.txt`, `batch.log`, `render-lines.txt`, `listing-diff.txt`.
- [crops/](step-pair/crops/): ten strips and `crops.json`, `places.json`.
