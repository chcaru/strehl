# Quality hunt of 2026-12-18: the log of opportunities

**Status:** Investigation. Nothing in this document is implemented.

**Date:** 2026-12-18, written from 06:40 by lane `qh-log` from the lanes' and the reviews' records; lane
qh-shadow and its review folded in at 07:30.

**Update 2026-12-22:** the quality fixes of 2026-12-18 built Q7, Q12 and Q13 into candidate 20 and
Q16 behind a switch that is off. Q17's fix is chosen by the engine per frame and is on by default since
candidate 22. All five published pictures of Q1 are replaced in the owner's library. On the owner's
"agree." of 07:20 on 2026-12-20 the depth window (Q59) is stopped and today's HDR curve (Q57) kept.
Q15's CPU prototype was built and reviewed, and stays a patch on record; Q10's step 34 holds with
limits; Q21 was a stage zero; Q14 is closed; Q66's light steps were measured and reviewed, and a
warning, not a correction, is ready for the next candidate; Q67's retry in the host is parked. Q20 was
built and reviewed, not a gain. Candidate 23, on main as `6bd8cc821` and installed on the PC at 15:51 on
2026-12-21, brings Q53 and the small fixes Q19, Q25, Q45, Q52, Q58, Q60, Q62, Q63, Q64,
Q65 and Q70, in part where the entry says so. Each outcome is under its entry, and the round's new
findings are Q34 to Q85 in section 11.

The owner asked for a hunt for image quality that Strehl loses or could gain, end to end, and for "a log
of opportunities and proposed solutions/fixes ... you should be confident of the opportunities" (the
brief: [README](../../experiments/quality-hunt-2026-12-18/README.md)). Eleven lanes hunted overnight on
candidate 19 (`desktop-ba170de2daa14c26`, equal to main e7a794dee): known ground, the finished pictures,
the RAWs, the code, export and the site, computation, capture, the desktop, depth products, the
close-up's open computation tests (qh-shadow) and one rig night. A fresh reviewer then ruled on each
lane's claims with its own inputs and estimators. Nothing was built into the product. How to read this
log:

- **Confirmed** means an independent review re-measured or re-derived the claim. **Lowered** means the
  review kept a smaller core, stated in the entry. Only confirmed or lowered entries are in section 2.
  Where a lane and its review disagree, the review's number is the one given. Where two reviews
  disagree, the entry says so and takes the better-evidenced reading.
- Every number carries its label: **MEASURED** (run and read), **VERIFIED** (read in code or a log, or
  reproduced exactly), **DERIVED** (computed from measured inputs), **ARGUED** (reasoned, not shown),
  **UNVERIFIED** (not checked). "Not checked" means a review said it did not check that point.
- Paths in code spans are relative to `experiments/quality-hunt-2026-12-18/` unless they begin with
  `crates/`, `docs/` or a drive. Records, scripts, tables, owner pairs and products are on this branch;
  crops outside owner pairs stayed on the lane branches (see
  [INDEX](../../experiments/quality-hunt-2026-12-18/INDEX.md)).
- "T1" is the atlas's fixed display transform (PQ to linear over 203 nits, Rec.2020 to Rec.709, a knee,
  sRGB); "+4 stops" is T1 lifted by 16 to show the ground. "B2" is the mid-band green cross power of
  `stillness compare`. "Web size" is the owner's Web preset, 2546 px on the long edge.

## 1. The short list

Ranked by confidence times gain. The first four need no code.

1. **Q1** Re-stack and export again the published pictures: black pits (79 and 934 in two files, 0
   after), the period-2 zipper (dragonfly peak 25.8 to 1.39) and unkeyed grounds are all fixed in
   today's build.
2. **Q2** Turn on Windows' automatic colour management for the AW3423DW (or check its preset): today
   Strehl's view and colour-managed programs must disagree, by up to 7 CIEDE2000 on saturated green.
3. **Q3** Set the Web preset's sharpening threshold to 0.009: the HDR Web file gets 0.79 to 0.81 of the
   sharpening an SDR export gets at 0.016; 0.009 matches SDR with no code.
4. **Q4** Publish the green-gold scarab from its ladder capture of 2026-12-06: the 142 px violet patch
   of the 12-05 capture is gone there.
5. **Q12** Fix the read-ahead shelf in `preload.rs`: a latent deadlock hangs a render after its last
   frame when the budget is small (six of six runs at 512 MB); the desktop's 3072 MB is out of reach,
   barely.
6. **Q13** Give the four-shot group check a gain term: a 10 % light change between members makes it
   refuse good groups as "offsets unmeasurable"; the emulated fix passes all 12 arms and still refuses
   motion.
7. **Q14** The 1 px colour-difference smoothing lends colour across sharp edges (about two OKLab JNDs on
   the moth's dark sides); a guided filter removes it but keeps 1.4 to 2.1 times the colour noise: a
   trade.
8. **Q15** The close-up's dark eye carries a light veil where it stands in front of the bright pronotum
   (+79 to +108 % of its level at 16 to 24 px from the edge, against +21 to +29 % in its own sharp
   plane): seen at native scale, faintly at the Web size; no fix built, the known-ground route is now
   open.
9. **Q7** Make the close-up calibration finish: the survey's cluster is never recognised, its grid uses
   a 45-unit default where the width is 126, and 300 frames (816 s) overrun the 720 s limit.
10. **Q8** Size the highlight reaction to the overflow, with a cap: on 12-05 green sat 5.2 times the
    1/15 s rung's full scale, so one two-stop reaction would still have left violet.
11. **Q9** Keep the lamp steady and say when it is not: never cut the lamp inside a session, turn the
    calibration's lamp check on, and report member-gain spread (up to 12 to 17 % inside groups on night
    11).
12. **Q10** Plan the close-up to fit the night: a whole close-up is 350 to 470 planes and 245 to 330
    minutes against 170 minutes of heating budget; more light first, step 34 only after two conditions.

Dropped from the list when the veil came in: Q22 (Export cannot proof the HDR Web file), the weakest
line once the Web file was found to go only to files the owner shares by hand.

## 2. Opportunities

### 2.1 The owner's actions, with no code

#### Q1: re-stack and export again the published pictures

- Where: develop, export and the engine's past builds; the loss is in the owner's files on disk.
- What is lost today: the published files carry three faults today's build no longer makes: black cores
  in saturated blue and violet glints, a one-pixel column zipper or pixel grid from the fold before site
  lift, and a lifted navy ground on pictures never keyed. Nothing has been exported since 2026-12-07
  08:53.
- Evidence: MEASURED by the review with its own counters. Pits (every ring pixel bright, planted 9 px
  pit found): published butterfly HDR-2 79 pits (230 px), green scarab HDR-2 934 (1122 px); fresh
  exports 0 and 0. Zipper (a blur-proof peak against its neighbours, controls in
  `reviews/qh-atlas/tables/zippeak.txt`): green-gold scarab x 9.76 to 0.95, green scarab y 3.06 to 1.21,
  weevil 3.75 / 3.38 to 0.85 / 0.83, dragonfly 25.8 / 15.7 to 1.39 / 1.34 after a re-stack. Regression
  hunt on six subjects, old master against fresh, per 256 px tile: no lit tile got softer; the dragonfly
  and green scarab dark tiles gained. Ground corners: harlequin 0.016 to 0.022 nits, green-gold scarab
  0.007 to 0.008; keyed files 0.000. Newest of 32 dated exports 2026-12-07 08:53 (VERIFIED from a
  scratch copy of `projects.json`).
- Cause: pits VERIFIED as the develop's old rule (frontier D1 fixed it; a develop of the unchanged old
  master removes them). Zipper VERIFIED as the fold before site lift on the green-gold scarab (site-lift
  spec, same box) and confirmed gone on all four subjects after a re-stack. Ground VERIFIED as recipes
  without a `backdrop` (harlequin, green-gold scarab, butterfly); that today's Develop seeds the key on
  opening is ARGUED from `edit-workspace.rs` `seed_ground_key`, not run.
- Proposed fix: no code. Export again: butterfly, green scarab, glitter weevil, green-gold scarab,
  dragonfly. Re-stack first: green-gold scarab, green scarab, glitter weevil, dragonfly. Open the
  harlequin, lycorma, green-gold scarab and butterfly in Develop, check the seeded key, then export.
- Expected gain: pits from 15 to 2300 per file to 0 or 1 at native scale (the largest is a dark dot at
  the Web size); the zipper gone at native scale (not visible at the Web size); ground 0 instead of
  0.009 to 0.055 nits over 43 to 71 % of the picture (visible only at +4 stops).
- Cost and risks: minutes per picture. A re-stack also brings in every change since (glint layer,
  Lanczos clamp, restoration gate, gamut knee): look before replacing a published file. A seeded key
  brings the key's collar with it (Q21). The review's regression indicator is fooled upward by
  recovered highlights, so a loss inside a highlight tile would be missed.
- Control: harlequin and lycorma (no saturated blue glints) read 0 pits in both arms; the harlequin's
  hair reads higher on the zipper indicator because it is crisper (seen in the high-pass view, no grid).
- Known ground: frontier D1, site lift W1 to W7, the ground key (12-05 to 12-09). New: the count in the
  files the owner published, and that none has been exported again.
- Confidence: high (both reviews' counters, fresh renders of six subjects, crops seen).
- Sources: qh-atlas-01, -02, -03, -05; `reviews/qh-atlas.md` sections 01 to 05. Owner pairs: [r1
  butterfly](../../experiments/quality-hunt-2026-12-18/reviews/qh-atlas/owner-pairs/r1-butterfly-published-vs-restacked-6219-1659-200-T1z2.png),
  [r2
  dragonfly](../../experiments/quality-hunt-2026-12-18/reviews/qh-atlas/owner-pairs/r2-dragonfly-published-vs-restacked-5960-2640-96-T1z4.png),
  `qh-atlas/owner-pairs/e1-*`, `e2-*` with `captions.txt`.
- Outcome (quality fixes of 2026-12-18): **waits for candidate 20's install.** The owner said yes, after
  the fixes ([round README](../../experiments/quality-fixes-2026-12-18/README.md), "The owner's words").
  Candidate 20 (`desktop-0af176782e80c7dc`) is packaged and not installed.
- Outcome, later on 2026-12-19: **re-stacked and exported again outside the library, reviewed; nothing
  replaced, the owner asked.** Candidate 20 was installed at 01:51. Lane `qf-restack` made fresh files
  with candidate 20's package: no black pits in any, no zipper or grid in any re-stacked one (MEASURED).
  The review's verdicts: butterfly (export again), green scarab and glitter weevil safe to replace;
  dragonfly safe with a caveat (a multicoloured cluster inside one fused glint, Q50; its glints are now
  the cyan the camera measured, the published white a clip); green-gold scarab safe from its 12-05
  capture. Its ground is still not black and the Web size and artist tags were not made: the desktop
  only (Q53). Records: [qf-restack.md](../../experiments/quality-fixes-2026-12-18/qf-restack.md),
  [reviews/qf-restack.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-restack.md).
- Outcome, replacement (2026-12-19): **two pictures replaced, three waiting.** The green scarab and the
  glitter weevil were re-stacked and exported in the owner's library through the installed desktop,
  04:00 to 04:31 (exports written 04:19 to 04:30); each master equals the desktop master the review
  passed (MEASURED); nothing was overwritten (new run folders, new export names beside the old files).
  The desktop's masters differ from the first reviewed ones only by the restoration's stored cutoff (Q60).
  Waiting for the owner's word: the green-gold scarab and the butterfly (opening them seeds a ground key
  that the export would use) and the dragonfly (a re-stack with one heal spot over its cluster, tested in
  scratch, Q50). Records: [qf-restack.md](../../experiments/quality-fixes-2026-12-18/qf-restack.md) "The
  replacement", [reviews/qf-restack.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-restack.md)
  section 6.
- Outcome, afternoon of 2026-12-19: **four of five pictures replaced; the green-gold scarab waits for
  candidate 21.** On the owner's yes of about 14:10 the dragonfly was re-stacked, given its one heal
  spot and exported (run 14:18 to 14:27; master equal to the reviewed `754588422a1482eb`), and the
  butterfly was exported again with the accepted seeded ground key (14:32 to 14:37); nothing was
  overwritten (MEASURED, [qf-restack.md](../../experiments/quality-fixes-2026-12-18/qf-restack.md) "The
  dragonfly and the butterfly"). The green-gold scarab is to be re-stacked with `lift` (Q17) once
  candidate 21 is installed (the root's account).
- Outcome, 2026-12-20: **all five published pictures replaced.** The green-gold scarab's 12-05 capture
  was re-stacked and exported in the owner's library through candidate 22's installed desktop, 03:51 to
  04:05 by the lane's record (exports written 04:00 and 04:01), with the flame fix as the engine's
  default and no switch set. The library master equals the lane's scratch prediction bit for bit
  (`3f079b9d...`, MEASURED). It is not the session's `704a43aa...`: the run took the restoration's
  stored fit of the butterfly's capture (focus 22,667) from the owner's store, as the product does (Q60).
  Judged by the lane's measures fixed before the master existed: the flames nearer the fix in 97.1 % of
  103 tiles, the ground corners equal, no speck tile (MEASURED). The HDR export's ground corners read
  zero. One violet place of about 91 px remains at (4318, 4682), which no arm of the pinned lane
  changes; the two violet patches inside the white specular are gone. Nothing was overwritten (new run
  folder, new export names beside the old files). Not reviewed by a second lane. Record:
  [qf-restack.md](../../experiments/quality-fixes-2026-12-18/qf-restack.md) "The green-gold scarab
  replaced".

#### Q2: colour-manage the monitor before judging colour

- Where: the owner's PC (Windows display settings or the monitor's menu); then the desktop (Q24).
- What is lost today: every colour decision in Develop may have been made on oversaturated colour. The
  desktop sends sRGB-coded values to a wide-gamut QD-OLED panel with Windows' colour management off.
- Evidence: MEASURED, read only: one display, Dell AW3423DW, advanced colour supported and not active,
  HDR off, automatic colour management supported and off, 8 bits, SDR; its profile `AW3423DW.icm`
  describes a native wide gamut (R 0.692, 0.304; G 0.261, 0.699; B 0.149, 0.065). VERIFIED in code: the
  desktop presents an FP16 scRGB swapchain and reads no ICC profile (`hdr-display.rs` 145-172). DERIVED
  if the panel runs in a native mode: CIEDE2000 7.2 for sRGB green, 5.4 red, 6.4 a scarab green, 4.5
  gold, 0 for neutrals. Microsoft's documentation: with HDR or automatic colour management on, the
  compositor maps scRGB into the panel's gamut.
- Cause: VERIFIED as far as the state goes; which view is wrong depends on the monitor's own preset,
  which software cannot read (UNVERIFIED).
- Proposed fix: no code. Turn on "Automatically manage colour for apps" for this display, or set an sRGB
  preset on the monitor. One-minute check first: open one exported sRGB JPEG of a green subject in
  Strehl's Export preview and in Edge side by side; if Strehl's green is visibly stronger, the view is
  off.
- Expected gain: Strehl's view correct with no change to Strehl, because it already presents FP16 scRGB.
- Cost and risks: other programs on the PC change their look too. Games may behave differently.
- Control: the side-by-side check above; neutrals must not move.
- Known ground: none on display colour management; gap noted in qh-ground section 7.
- Confidence: high that the two views disagree today; medium that Strehl is the one that is off.
- Sources: qh-ux-05; `reviews/qh-ux.md` "qh-ux-05" (`reviews/qh-ux/r05-*`).

#### Q3: set the Web preset's sharpening threshold to 0.009

- Where: export (the owner's Web preset: HDR AVIF, Rec.2020, 2546 px Mitchell, sharpen 0.5 / 0.8 px /
  0.016).
- What is lost today: the HDR Web file is sharpened less than the same preset sharpens an SDR export:
  the threshold 0.016 was calibrated on sRGB coding and cores more texture in PQ coding.
- Evidence: MEASURED on whole pictures with the owner's recipes through the export's own staged path
  (harness reproduces the delivered Web files: rms ln Y 0.0097 and 0.0067). Rms effect and share of
  pixels moved over 0.5 %: moth SDR 0.144 / 48.8 %, HDR today 0.116 / 38.7 %, HDR at 0.009 0.139 / 57.3
  %; scarab 0.081 / 34.1 %, 0.064 / 19.2 %, 0.080 / 37.3 %. Ring beside highlights darkened by over 20
  %: SDR 7.8 % / 2.5 %, today 5.3 % / 1.5 %, 0.009 6.6 % / 2.0 %. A second review (qh-ux) on four
  pictures: 0.009 gives 0.080 to 0.153 against SDR's 0.079 to 0.153; the per-pixel conversion is no
  closer. Seen: no rings in any arm; the sharper arm reads slightly crisper side by side only.
- Cause: VERIFIED: `run_stages` picks `Coding::Pq` for every HDR domain (`export-pipeline.rs` 359-362),
  and `sharpen` cores in those units (`sharpen.rs` 123-146).
- Proposed fix: no code: set the Web preset's threshold to 0.009 after looking at the pair. Do not build
  the lane's `STREHL_HDR_SHARPEN_CODING=srgb` (it darkens the ring beside bright scales in 14.5 % of
  ring pixels, twice SDR's rate) or the per-pixel conversion (no gain over 0.009).
- Expected gain: SDR-equivalent sharpening strength in the Web file; visible side by side only.
- Cost and risks: a look. The Web file is the file the owner shares by hand; the site builds its sizes
  from the full-size export, not from the Web file (qh-export review, section 1). The qh-ux review
  called the Web file "the file the site receives"; the export review read the site's code and rebuilt
  its files byte for byte, so its reading is taken.
- Control: flat-decile gradient energy (rule 9 control first): SDR x1.172 / x1.105, 0.010 x1.179 /
  x1.065.
- Known ground: rule 9 (sharpening controls). New: the PQ coring and the measured threshold.
- Confidence: high on the mechanism and the value; medium that the owner wants it (a look).
- Sources: qh-code-01, qh-export-06, qh-ux-16; `reviews/qh-code.md` "qh-code-01", `reviews/qh-ux.md`
  "qh-ux-16", `reviews/qh-export.md` "qh-export-06". Owner pairs:
  [moth](../../experiments/quality-hunt-2026-12-18/reviews/qh-code/owner-pairs/qh-code-01-moth-web-x400-y320-s300-today-vs-threshold0.009.png),
  [scarab](../../experiments/quality-hunt-2026-12-18/reviews/qh-code/owner-pairs/qh-code-01-scarab-web-x1040-y760-s300-today-vs-threshold0.009.png).

#### Q4: publish the green-gold scarab from its ladder capture

- Where: the library (which capture is published).
- What is lost today: the published green-gold scarab (capture of 2026-12-05) has pink-violet patches
  inside its white speculars, the largest 142 px at (4849, 4809), seen at T3 at native scale and as a
  faint pink dot at the Web size.
- Evidence: MEASURED. The 12-05 fresh master holds a neutral plateau at 6.725 and 196 px whose green is
  under 0.85 of red and blue (median R 3.82, G 2.84, B 5.09): the hue is wrong before the develop. The
  owner's ladder capture of the same subject (`stack-1796555766941-2293`, a 1/125 s rung added, never
  stacked into the library), rendered today: no plateau there, green above red and blue (R 8.58, G
  15.49, B 13.25); 52 patches of 9 px or more remain, the largest 47 px. RAW values (qh-raw review): in
  the 1/15 s rung 353 to 370 quads have green alone pinned; the 1/125 s rung pins none.
- Cause: VERIFIED: green over the shortest rung's full scale while red and blue are not; the hand-over
  takes the companion's sample pinned or not (`highlight-fusion.rs` 3986-3988).
- Proposed fix: no code: stack the ladder capture with the published recipe and publish it.
- Expected gain: the largest patches gone; small lavender edges remain (Q8 and Q17 address the class).
- Cost and risks: one render; compare the whole picture before replacing (another capture, other
  planes).
- Control: the fusion-off and knee-off arms bracket the effect (lane); the weevil and harlequin read 0.
- Known ground: the exposure ladder N13 ("clipping gone" on this subject, 12-06). New: that the ladder
  capture was never stacked into the library.
- Confidence: high.
- Sources: qh-atlas-06, qh-raw-03; `reviews/qh-atlas.md` "qh-atlas-06", `reviews/qh-raw.md` section 3.
  Owner pairs:
  [r6](../../experiments/quality-hunt-2026-12-18/reviews/qh-atlas/owner-pairs/r6-ggs-fresh-vs-laddercapture-4800-4760-96-T3z4.png),
  `qh-atlas/owner-pairs/e6-*`.
- Outcome (quality fixes of 2026-12-18, re-stack of 2026-12-19): **the ladder arm is not ready.** With
  candidate 20 the ladder capture's plateau is gone (the pink-violet patch fixed), but a band of bright
  green speckle runs beside the specular stripe, visible at T1 (MEASURED: 171 points per 10 000 pixels
  at the band edge against 14 in the 12-05 capture). It is in candidate 19 too and needs highlight
  fusion, though no site there is fused in any frame (Q49). Until it is fixed, publish from the 12-05
  capture (safe to replace). Records:
  [qf-restack.md](../../experiments/quality-fixes-2026-12-18/qf-restack.md),
  [reviews/qf-restack.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-restack.md) section 3.
- Outcome, later on 2026-12-19: **the ladder version is not fit to publish.** Lane `qf-fusion` built a
  fold knee for fused highlights against the speckle; its review found it a mask, not a repair (it trades
  the speckle for violet in the stripe and dims glints elsewhere), and with fusion off the pink patch
  returns (MEASURED). Publish from the 12-05 capture. Records:
  [qf-fusion.md](../../experiments/quality-fixes-2026-12-18/qf-fusion.md),
  [reviews/qf-fusion.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-fusion.md).

#### Q5: write the Web preset as "Both in one file" for files shared by hand

- Where: export (the owner's Web preset).
- What is lost today: the Web preset writes PQ only. Shared, it shows Strehl's picture only on
  colour-managed HDR-aware viewers; Firefox renders PQ images about 5.6 stops dark.
- Evidence: ARGUED from the browsers' documentation, read on 2026-12-18: Mozilla bug 1793091 ("HDR
  images are rendered extremely dark") still assigned; qcms treats PQ 1.0 as 10,000 nits, so 203-nit
  white lands at 0.02. The lane's DERIVED crop: mean light 0.0016 against 0.0568 (-5.1 stops). Not run
  in a browser.
- Cause: the browser, not Strehl.
- Proposed fix: no code: mark the Web preset "Both in one file" (the gain-map AVIF, offered since
  2026-12-16); its SDR base is what Firefox and tag-ignoring viewers show.
- Expected gain: the right SDR picture everywhere, HDR where supported.
- Cost and risks: 1.2 to 1.7 times the bytes; shadows under 1 nit coarser (d6-gainmap record).
- Control: none run in a browser. Settle with Firefox and Chrome on the same file.
- Known ground: d6-gainmap section 1 recommends this for files sent to others.
- Confidence: medium.
- Sources: qh-export-07; `reviews/qh-export.md` "qh-export-07".

#### Q6: Web preset at speed 6 (time only)

- Where: export. What is lost: 35 s per Web export, no picture.
- Evidence: MEASURED by the lane, read by the review, not re-timed: speed 0 against 6 at quality 100,
  ssimulacra2 96.0 against 95.9, 41 s against 5.4 s. The review's own check: Strehl's full-size encode
  at speed 6 scores 94.9 to 95.4 against its uncoded rendition.
- Proposed fix: speed 6 in the Web preset (owner's choice). Confidence: high, small.
- Sources: qh-export-08; `reviews/qh-export.md` "qh-export-08".

### 2.2 Capture and the rig

#### Q7: make the close-up calibration survey finish

- Where: desktop (calibration's survey), with the host.
- What is lost today: the first calibration at the close-up failed ("The survey did not finish in time",
  rig night 11 at 02:49), so no Accept was possible and the stack used day 10's plan.
- Evidence: MEASURED from the survey's journal and VERIFIED in code (review reproduced the grid
  exactly): 183 grid longs, 25 cluster longs and 92 shorts, **300 frames**, 816 to 817 s of frames. The
  grid's spacing is the lens memory's width, else `DEFAULT_DEPTH` 45 units (`capture-measure.rs` 29);
  the close-up's measured width is 121 to 133 units. The limit is 360 s plus warm-up, doubled for a
  two-shutter survey: **720 s plus warm-up** (`capture-workspace.rs` 1361, 1410-1415). The survey never
  recognises its own cluster (`survey-cmd.rs` `dense_run`: the grid's long frames fall inside the
  cluster's window and break the run); day 10's passing survey says "every long position (no dense
  cluster)". `plan_survey` fits only the long shutter and only when `plan.exposure` is `ByCaptureTime`.
- Cause: shown as above. The plan already knows before Start that the survey cannot fit (its own
  per-frame model gives at least about 465 s before any exposure) and says so only in `left_out`.
- Proposed fix: (a) make the cluster count (exclude grid frames inside the cluster window from the run
  test, or offset the cluster between grid positions), so the width comes from frames 0.2 w0 apart; (b)
  seed w0 for an unknown magnification from the sweep, and keep at least four long frames a measured
  width; (c) fit the frame count to the real limit whatever the exposure switch; (d) set the deadline
  from the plan's own `single_run_seconds` x 1.5 plus warm-up, keep a stall timer (no new position for
  max(60 s, 5 intervals)), show "Survey: 142 of 300 RAWs, about 7 min left", price it beside Calibrate.
  No setting.
- Expected gain: at w0 126 with a working cluster about 129 frames, about 320 s (DERIVED); the
  calibration finishes at the close-up on the first try.
- Cost and risks: a wrong sweep bound under-samples the depth census. A wait bounded only by frames x
  gap could leave the camera on for hours, against the owner's rule; the stall timer prevents it.
- Control: replay night 11's sweep through `survey_grid` with w0 45 (must give 300) and 126 (about 129)
  as a unit test; then one close-up pass on the rig.
- Known ground: the calibration spec 4.2; the review of day 10. New: the cluster that never counts.
- Confidence: high on the cause; medium on the fix until the rig pass.
- Sources: qh-capture-08, qh-ux-18; `reviews/qh-capture.md` "08", `reviews/qh-ux.md` "qh-ux-18";
  `rig-night11.md` part 3.
- Outcome (quality fixes of 2026-12-18): **fixed in candidate 20, no setting; not installed.** The
  cluster counts (a run grown by its own median gap), the width is seeded from the sweep, the frame
  count fits the limit, the deadline follows the plan with a stall timer and a progress line, and a
  sparse fall-back is never remembered and never coarsens the step. Rig day 12 (MEASURED): part 1
  passed; part 3 refuted the lens-memory path (the cluster split, 146.3 then 167.0 remembered); part 4,
  after the fix, read every survey from its dense cluster (111.0, 108.6 and 118.9 units), accepted by
  the root as fixed. Found on the way: Q37 to Q43. Records:
  [qf-survey.md](../../experiments/quality-fixes-2026-12-18/qf-survey.md),
  [reviews/qf-survey.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-survey.md),
  [rig-day12.md](../../experiments/quality-fixes-2026-12-18/rig-day12.md).

#### Q8: size the highlight reaction to the overflow, with a cap

- Where: host (the ladder's reactive rung) and the PC's follow check.
- What is lost today: a specular that clips green even in the shortest rung renders violet inside white
  (Q4). Today's reaction takes one group about two stops shorter, once a plane, when the PC's verdict
  counts 64 or more pinned quads (`worker.rs` `REACT_MIN_SITES`, `react_shutter`).
- Evidence: MEASURED on the RAWs (qh-raw review): on 2026-12-05 green reached about 82,000 DN at 1/15 s,
  5.2 times the rung's full scale (lane 5.8 from the window maximum); a two-stop reaction (1/60 s) would
  leave green at 1.3 times full scale with red and blue under it: the violet case. Across eight rendered
  owner stacks only the 12-05 capture pins its shortest rung (152 of 155 frames); every capture with a
  rung 10 times or more shorter caught it. Ripple under the lamp (three readings, see below): 1/8 s flat
  (0.02 to 0.04 %), 1/250 s 3.1 %; 1/25 to 1/125 s carry 0.3 to 0.8 %.
- Two reviews disagree on 1/125 s: 0.37 % at the 120 Hz line (qh-capture review, planted 0.500 % read
  0.499 %; its strongest line 0.59 % is other structure) against 1.13 % (qh-raw review, planted 0.500 %
  read 0.554 %). The capture review's reading is taken (its control is closer and it separates the
  line); either way 1/125 s carries about a ninth to a third of 1/250 s's band.
- Cause: VERIFIED: the reaction is one fixed step; the hand-over takes a pinned companion sample.
- Proposed fix: behind `highlight.react_rule = overflow` (default today's rule): estimate the clipped
  colour from the unpinned colours at the pinned quads and take the offered shutter that puts it under
  0.8 of full scale, or react again on the next plane while 64 (or fewer, see open point) quads still
  pin. Required with either: a cap (a shortest shutter, 1/125 s while the lamp ripples, and at most one
  or two reactions a plane) and a plain line when the cap is hit ("highlights still clipped at the
  shortest exposure on planes N..M").
- Expected gain: the violet class gone where one more rung brings green under the pin (the 12-06 ladder
  shows the true green-white there). With a cap either rule would have caught the 12-05 spot.
- Cost and risks: about 3.2 s a reactive group at 1/60 s, only on planes that pin. A mirror reflection
  of the lamp would walk the shutter list to its shortest (ARGUED); hence the cap. A fused glint core
  carries the rung's ripple band (up to the band's amplitude, DERIVED); not looked for in a picture.
- Control: replay a stack's verdicts through the rule (must react on 12-05's planes and not on calm
  ones); a planted clipped specular must fire the second step. Open: whether 64 quads is too high for a
  35-quad specular like 12-05's (not checked).
- Known ground: survey N16 (the reaction), C5's rung rule (off), SH X5. New: the RAW overflow and that
  one step would not have been enough.
- Confidence: high on the mechanism; medium on the rule (one subject).
- Sources: qh-raw-03, qh-capture-05, qh-capture-09 (refuted as stated; its iterated rung survives);
  `reviews/qh-raw.md` sections 3 and 5, `reviews/qh-capture.md` "05" and "09".

#### Q9: keep the lamp steady, and say when it is not

- Where: rig (the lamp), calibration, the PC's follow check, the Checks.
- What is lost today: within a four-shot group the members can receive light up to 12 % apart (17 % in
  one set), and single planes sit 5 to 7 % off their neighbours. The engine divides a scalar member gain
  out; the colour moves with the level (brighter is bluer), which a scalar does not remove.
- Evidence: MEASURED twice, independently. Night 11 hold 2 (after the lamp was cut and re-lit for
  darks): member spread medians 2.15 to 7.0 %, maxima 9.5 to 17.6 %; hold 1 median 0.98 %, 11 to 13 of
  64 base groups over 2 % (two estimators), worst 9.7 %. The light follows the lamp's plug power (r
  0.92; 0.95 against the nearest reading), not the mains (r 0.10). Colour slope d ln(R/G) / d ln G
  -0.096, d ln(B/G) +0.103: a filament's signature. Owner stacks: the 12-06 ladder (1.50 % rms, planes
  to -7.1 %) and the harlequin (10 of 162 groups over 2 %, planes 70 to 82). Not seen in a picture: a
  planted level step on smooth cuticle is faint at 11 %, marginal at 5 %, invisible at 2 %; the real
  worst plane reaches the master at about 2.4 %; planes 7 and 8 of night 11 show no capped or coloured
  glint.
- Cause: inside the lamp unit (regulation or the lamp itself), ARGUED from the colour slope and the
  plug correlation; a re-light preceded the unsteady hour (one event).
- Proposed fix, in order of cost: (a) never cut the lamp inside a session that will shoot again (darks
  with a lens cap, or with managed power switching the output); (b) turn on the calibration's lamp check
  (`capture-lamp.json` `check_in_calibration`, false today; about 20 frames, 40 s; "not steady" over
  0.5 % rms); (c) a line from the follower, which already journals member gains: "planes N..M: light
  changed by X %"; (d) the Checks' "Light steady" row (a permanent "Not measured" today,
  `run-record.rs` 434-443) from `result.four-shot-groups.json`, marked Look over 2 % with the words
  "light changed between shots" (2 % separates the seven renders measured); (e) log the plug's power at
  each exposure's start and end. The lane's retake rule (retake once over 5 %) was not checked.
- Expected gain: members within about 2 % instead of up to 12 to 17 %; the owner told when a stack was
  shot in an unsteady hour. Picture gain not shown (P1 stays stopped).
- Cost and risks: 40 s a calibration; nothing during a stack.
- Control: the whole-area mean is shift-invariant (the 1 s set in the same hold reads 0.92 %); mains
  voltage is the placebo for the plug.
- Known ground: frontier C5 (lamp check, built, off), P1 (plane level, stopped). New: the light follows
  the lamp's own power; the unsteady hour after a re-light; the owner's harlequin episode.
- Confidence: high that the light moves; medium on the cause; low that it shows in a picture today.
- Sources: qh-capture-07, qh-raw-01, qh-ux-12; `reviews/qh-capture.md` "07", `reviews/qh-raw.md` section
  2, `reviews/qh-ux.md` "qh-ux-12". Pair: `qh-raw/owner-pairs/q09-plane-level-n11-4112-5216-400-T1.png`
  (no seam seen).
- Outcome, 2026-12-20: **the light steps by up to a fifth, then the lamp failed; see Q66.** Rig session 2
  of lane `qf-rigsessions` measured steps between groups up to 19.5 % and inside one group up to 24 %,
  following the lamp plug's power (r = 0.98), against the plan's line of 2 %; the desktop's lamp check
  read 3.37 and 3.74 % rms against its 0.5 % (MEASURED). In session 2B the lamp, not the mains, made the
  steps, and it stopped giving light at 14:23:23 (MEASURED). Record:
  [qf-rigsessions.md](../../experiments/quality-fixes-2026-12-18/qf-rigsessions.md) sections 9 to 11.
- Outcome, 2026-12-22: the owner is to be told when the light moves: Q66's warning is built and closed,
  ready for the next candidate.

#### Q10: plan the close-up to fit the night

- Where: capture (planner and host), rig (light).
- What is lost today: most of a close-up subject lies outside what one night can shoot. Night 11's
  64-plane slab covers about 18 % of the weevil's depth; outside it the femur, far legs and a foreground
  part with onion-ring bokeh are out of focus. Depth coverage, not the render, limits the close-up.
- Evidence: MEASURED: 41.92 s a plane (journal, 76 % of it the 4 x 8 s base exposure); the subject spans
  from about 56,200 (or as low as 54,082) to 62,100, so 350 to 470 planes at step 17, **245 to 330
  minutes**; a hold shoots at most 75 minutes; the night allows 170 minutes of heating off. Step 34 with
  the placement pinned (frame parity, the full stack's warp map): unrestored, 0.999 and 0.987 of the
  finest band, no dependence on depth phase; restored, 0.95 / 0.92 of detail power; noise power in
  smooth tones x1.87 to 1.90 (finest band), x1.37 (next band), not visible at native scale or at the Web
  size. The self-aligned step-34 subset that first looked softer at the antenna club: alignment is
  cleared as the cause (qh-shadow review: its map moves planes 0.18 to 0.30 plane px rms against the
  full stack's, but restored the two subset maps read the same at the club, and by eye no stable call
  could be made). The gap to the pinned renders is the restoration's strength: the pinned renders
  restore the finest band with a gain of 2.19 to 2.25, the full stack and both self-aligned subsets 1.79
  to 1.94, because each render fits its own cutoff (Q16). The self-aligned step 34 against step 17 at
  matched restoration was not compared. Step 51 untested.
- Cause: 8 s at f/8 and 2.83x times a step of 17 (about a seventh of the through-focus width).
- Proposed fix: (a) the plan view states coverage against the night ("350 planes, 4 h 5 min, needs 4
  holds; tonight's heating budget covers 2") in `crates/strehl-ui/src/capture-plan*.rs`; (b) offer the
  levers in order: more light (session S1: guides at 0.7 of their distance, or a second source; DERIVED
  146 minutes at 4 s), then step 34 once its two conditions are met (a self-aligned step-34 render
  compared with step 17 at matched restoration, off or one pinned cutoff for both, shows no loss at a
  detached part such as the club; and the restoration's cutoff is pinned or stored, Q16), then rungs on
  every fourth plane; (c) held chunks (Q11) or two nights with lens and stage
  untouched, after the seam test.
- Expected gain: the whole subject in focus instead of a fifth of it; with twice the light and step 34,
  one held night (73 to 88 minutes of shooting, DERIVED).
- Cost and risks: step 34 costs x1.9 noise power in smooth tones; more light needs the owner's hands or
  money; chunks carry seams.
- Control: the pinned parity arms share no plane yet correlate 0.985 in the finest band (restoration
  off); a 0.7 px blur reads 0.73.
- Known ground: C2 (the step from the through-focus width), night 7's step pair at life size, tiled
  capture (parked). New: the close-up's own budget, and that depth, not noise, limits it.
- Confidence: high on the arithmetic; medium on step 34 (one subject, one slab).
- Sources: qh-capture-06, qh-capture section 10.9; `reviews/qh-capture.md` "06" and "Third look";
  `reviews/qh-shadow.md` "The every-2nd subset and its alignment"; `reviews/qh-atlas.md` "What limits
  the close-up". Owner pairs: `reviews/qh-capture/owner-pairs/`
  (step 17 | 34 | 51, self-aligned), `qh-capture/owner-pairs/pinned/` (pinned), with captions.
- Outcome, 2026-12-20: **step 34 at the close-up holds with limits** (lane `qf-step34`, renders only,
  and its independent review). Across the whole frame step 34 keeps 99 % of step 17's B1 detail in phase
  and 96 to 97 % of the finest band (B0), the same on a kept plane as midway between two; banding larger
  than a 0.2 px blur is excluded; noise is not visible in the owner's exports and the ground is as black
  as step 17's (MEASURED by the review). The limits: in 2 to 6 % of in-focus 128 px tiles (4 to 11 of
  189) one step-34 arm loses detail (B1 0.87 to 0.92 of step 17), a shade softer at 1:1 at the worst
  place and not visible at Web size; the two alignment map kinds place the same RAWs 1 to 4 px apart
  (Q71), so the map kind decides more than the step; the lane's "0.96" is mostly its measure. The
  capture figures are VERIFIED: 177 to 186 planes, 144 to 151 minutes and 76 to 80 GB with highlight
  rungs on every plane, more than D: holds today. The review's advice: shoot step 34 with rungs on every
  plane, treat a soft patch at one depth as the known cost, and render with both map kinds if a patch
  looks soft. Records: [qf-step34.md](../../experiments/quality-fixes-2026-12-18/qf-step34.md),
  [reviews/qf-step34.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-step34.md).
- Outcome, 2026-12-21: **a whole-depth close-up already exists on disk.** The preflight on the PC (lane
  `qf-closeupp0`, reviewed as sound with changes) stacked it from 141 single test shots of night 11's
  survey, and the alignment holds over that range (scale change 11.2 %, MEASURED). At the owner's Web size
  neither the lane nor the review could tell it from night 11's four-shot close-up where both are sharp;
  at full size night 11 is a little cleaner and crisper. The four-shot capture is not scheduled, and
  whether to make it is the owner's open decision. Findings: Q76 to Q82.

#### Q11: shoot a long close-up in held chunks (lowered)

- Where: host (the heating hold), planner.
- What is lost today: planes shot while the furnace runs lose some fine detail; a furnace start ruins
  the one or two groups that catch it.
- Evidence: MEASURED by the review per group: five running-furnace groups keep 0.87 to 0.91 of B2
  against the held trend (x1.10), the start group 0.55 (n = 1); B1 0.97 to 0.98; the furnace ran about 7
  minutes in 24. Held detail itself drifts: -0.18 % a minute, a slow focus drift of -0.11 to -0.16 lens
  units a minute (sign confirmed, few tiles). The lane's "x1.18" is replaced by these.
- Cause: house vibration and heat (ARGUED); the start is a different disturbance from the running.
- Proposed fix: spread a stack over holds (release, reheat, fresh hold with its settle, continue at the
  next plane) only after the seam test: one 64-plane slab shot as two chunks against one hold, lamp
  never cut; compare placement across the seam (`STREHL_PLACEMENT_CHECK`), the per-plane level step and
  native crops.
- Expected gain: a few per cent of B2 averaged over an unheld stack; the start-up planes avoided.
- Cost and risks: a seam (placement, a level step after a re-light of +20 %, focus drift).
- Confidence: medium on the loss; the no-seam claim is ARGUED and needs its test.
- Sources: qh-capture-01, sections 10.5 and 10.9; `reviews/qh-capture.md` "01", "The confounds",
  "Third look" section 3.

### 2.3 The engine

#### Q12: the read-ahead shelf can deadlock at the end of the fold

- Where: engine (`crates/strehl-raw-codec/src/preload.rs`, the fold's end in `merge_cmd.rs`
  11469-11727).
- What is lost today: no picture. A render with a small read-ahead budget folds every plane and then
  waits forever: six of six attempts on two reactive-highlight captures at 512 MB. The desktop's fixed
  3072 MB is out of reach today, with little margin (DERIVED: worst case after `clear` about 2.8 GB).
- Evidence: MEASURED: the stalls (fold trace never printed); the same capture finishes at 2048 MB with
  identical masters; one discriminating render at 512 MB with `--refine-ca=off` (no preview hand-off
  thread) finished in 73.7 s. VERIFIED by reading: `take` removes the entry, so a file fetched twice
  (the preview's hand-off thread and the main prefetchers fetch the same first planes) is read again and
  never taken; `clear` empties the shelf but woken prefetchers and the hand-off thread fetch into it
  again; the last `fetch` waits on `CHANGED` forever and the scope's join waits on it.
- Cause: the mechanism is ARGUED from code with one discriminating run; no stack trace could be taken.
- Proposed fix: `take` leaves a `Gone` mark (no file read twice in a pass) and notifies `CHANGED`;
  `clear` closes the shelf for the rest of the pass (a pass generation passed to `fetch`); prefetchers
  check `stop` before each file; the hand-off thread carries the pass generation or is joined. Tests: a
  two-file budget, fetch-take-fetch of one path reads it once; `clear` then three fetches from another
  thread all return; night 11's product stack at 512 MB with the preview on must finish. Also an engine
  watchdog line after 60 s at the fold's end naming what it waits on. No switch: scheduling only; the
  output bytes must equal today's.
- Expected gain: a small budget costs speed, not a hang.
- Cost and risks: none in pixels; rule 50 (bytes identical, GPU and CPU fold).
- Known ground: none.
- Confidence: high that it hangs; medium on the exact wait.
- Sources: qh-atlas-08; `reviews/qh-atlas.md` "qh-atlas-08"
  (`reviews/qh-atlas/tables/n11-ra512-caoff-render.txt`).
- Outcome (quality fixes of 2026-12-18): **fixed in candidate 20, no switch; not installed.** A taken
  file leaves a `Gone` mark, the shelf closes at the fold's end for the rest of the pass, the budget
  counts files at their admitted size, and only files a decode takes are read ahead (the review's
  addition: camera RAWs are not). Night 11's product at 512 MiB now finishes with candidate 19's master,
  and the rule 51 timings show no loss (MEASURED). Two older hangs outside the shelf: Q45. Records:
  [qf-preload.md](../../experiments/quality-fixes-2026-12-18/qf-preload.md),
  [reviews/qf-preload.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-preload.md).

#### Q13: give the four-shot group check a gain term

- Where: engine (`crates/strehl-core/src/pixel-shift.rs` `normal` and `Terms::normal`; the device mirror
  in `strehl-gpu`'s group check).
- What is lost today: a change of light between a group's members makes the gate refuse a good group as
  "offsets unmeasurable"; the plane is folded as one shot (1.04 to 3.3 times an assembled plane's noise
  there) and, because "unmeasurable" says a retake cannot help, it is not retaken. The detail lost is
  large: on tiles in focus at the plane, against the neighbouring four-shot group, night 11's group 9
  keeps 0.81 / 0.73 / 0.68 and group 10 keeps 0.87 / 0.82 / 0.86 at 0.15-0.25 / 0.25-0.30 / 0.30-0.35
  cycles/px (MEASURED, qh-shadow review; the lane's 0.92 / 0.84 was too small).
- Evidence: MEASURED with an `#[ignore]` test on real members (`qhr_gain_fallback`, branch
  `impl/qh-review-raw` 5ad8e0c77, `crates/strehl-cli/src/pixel-shift-offsets.rs`): member 3 scaled on
  three clean groups is refused at 0.95 (1 of 3) and 0.90 (2 of 3); witness structure 0.98 to 0.0. With
  members divided by the gain the check itself measures, all 12 arms and both real fall-backs pass
  (structure 0.998 to 0.999); a planted 0.5-photosite move is still refused (at the local test's limit).
  Frequency: 2 of 1,127 groups in the renders in hand; 2 of 16 in night 11's unsteady repeat set.
- Cause: VERIFIED: the Lucas-Kanade fit solves the shift with no gain term (`e = kk - c`); the windows'
  per-window start uses the same fit.
- Proposed fix: `e = kk / g - c` with `g` from the same sums (`Fit::gain`, `a[5] / a[6]`) in both users
  of the fit; the device mirror bit for bit and `GROUP_CHECK_VERSION` bumped; plant a 10 % gain step in
  the windows estimator's sweep. Behind a default-off switch until timed (one division per position, no
  extra read). Even a 1 to 3 % gain moves `structure` (0.977 to 0.999), which `measured_assembly` reads
  (`structure > 0.9`), so check the rebuilt path.
- Expected gain: correct verdicts in unsteady light (the two real fall-backs keep all four members, so
  the loss above is recovered); a refusal says the true reason, so a retake follows. A three-member
  assembly (qh-shadow's idea) is not the fix: these members did not move, their light changed.
- Cost and risks: rule 51 (one division); `structure` changes on passing groups too.
- Control: the planted moving subject (refused in both arms); a larger planted move was not run.
- Known ground: P4 (one-shot planes' noise), lane gate-windows' planted controls. New: the cause shown.
- Confidence: high (real frames, fix emulated by pre-division; the in-loop form not run).
- Sources: qh-raw second pass "The repeat set"; `reviews/qh-raw.md` section 1
  (`reviews/qh-raw/fallback-test-*.txt`); qh-shadow test 6, `reviews/qh-shadow.md` verdict 6 and "6.
  Fall-backs" (`reviews/qh-shadow/results/xs-read2.json`).
- Outcome (quality fixes of 2026-12-18): **in candidate 20, on by default; not installed.** The gain
  term is formed in the same pass without a division, on the CPU and the device alike; a member outside
  0.870 to 1.15 of member 1's light is refused as a change of light, with a retake; `off` gives the fit
  of before. On 514 base groups 2 verdicts change, each right; on the scarab's ladder four changed groups
  are right and one rung is doubtful; no cost in the rule 51 timings (MEASURED). Open: Q46. Records:
  [qf-gate.md](../../experiments/quality-fixes-2026-12-18/qf-gate.md),
  [reviews/qf-gate.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-gate.md),
  [integration.md](../../experiments/quality-fixes-2026-12-18/integration.md) sections 11 and 12.

#### Q14: the colour-difference smoothing lends colour across sharp edges

- Where: engine (colour carry: `crates/strehl-cli/src/merge_cmd/colour-carry.rs` `smooth_chroma` and
  `smooth_chroma_where`, run once at the write; the glint layer's copy in `glint-layer.rs` 1555-1566).
- What is lost today: within one or two pixels of an edge between a saturated surface and a darker one,
  the dark side takes the bright side's colour (down to negative red or blue) and the bright side loses
  some. On the moth: green put into the dark gaps between scales, the scale centres' yellow evened.
- Evidence: MEASURED on a render pair of the moth with the desktop's settings (default against
  `STREHL_CARRY_RGB=raw`), five native 400 px windows, OKLab x100 against the raw arm: dark side lent
  chroma x1.31 to x1.59 (shifts up to 3.7 / 3.9 in a and b, about two JNDs), bright side x0.82 to x0.91;
  the guided prototype x0.94 to x1.00. Its cost: colour noise on the bright side of edges and in hair
  1.4 to 2.1 times the default's (2.79 / 2.32 against 1.98 / 1.63 in one window). Ground stays black;
  real glint cores unaffected (the glint layer decides them). Seen at 1:1 slightly, plainly tripled.
- Cause: VERIFIED: red and blue are green plus a 1 px Gaussian of their difference; the record chose
  1 px for noise and accepted the edge cost (`colour-carry.rs` 85-97).
- Proposed fix: `STREHL_CHROMA_FILTER=guided` (default `smooth`, byte-identical): the same Gaussian with
  neighbours weighted by likeness of ln G, the range taken from the injected noise model (variance of
  ln G is sigma^2 / G^2), not the prototype's constant 0.25. A narrower variant to test: guided weights
  only where the neighbour is much darker.
- Expected gain: about two JNDs along every sharp scale edge at native scale; invisible at the Web size.
- Cost and risks: a trade, not a clean gain (the noise above). About one second at the write (DERIVED,
  not timed; rule 51 on a typical and a glint-heavy stack).
- Control: the lane's flat-region noise (equal in both arms); the mirror of the product equals the
  product.
- Known ground: 4S item 3 (`STREHL_CHROMA_FILTER=measured`, built, off). New: the edge bias measured on
  two subjects.
- Confidence: high on the bias; medium that a noise-model range makes the filter a net gain.
- Sources: qh-code-02; `reviews/qh-code.md` "qh-code-02". Crops on branch `impl/qh-review-code`
  (`reviews/qh-code/c2/`).
- Outcome (2026-12-19, interim): **built behind a switch, stopped at the PC's restart, not reviewed; a
  negative on its own lines so far.** Lane `qf-chroma` built `STREHL_CHROMA_FILTER=guided` (the range
  from the injected noise model) and `guided-dark`; off is byte-identical on three captures on the GPU
  fold (MEASURED). `guided` removes the lent colour (dark side x0.93 to x0.99 of the raw arm) but raises
  the temporal colour noise x1.5 to x2.2 and the colour speckle (x3.6 on the moth, x12.4 on the
  weevil, whole frame), and moves glint cores (MEASURED by the author). `guided-dark` fails by
  construction (chroma x0.54 to x0.79). No k and no variant measured met lines 1 to 3 together. No
  exports and no owner pairs were made; a CPU-fold off identity is owed. The owner's decision to close
  it or not is open. The code is kept as
  [a patch](../../experiments/quality-fixes-2026-12-18/qf-chroma/chroma-filter-code.patch). Record:
  [qf-chroma.md](../../experiments/quality-fixes-2026-12-18/qf-chroma.md).
- Outcome, 2026-12-20: **closed.** The root closed lane `qf-chroma`, the owner leaving the choice to the
  root. No exports or owner pairs were made; the patch stays on record.

#### Q15: a light veil on a near dark surface in front of a bright deeper one (the close-up's eye)

- Where: engine (the fold's choice at a depth step; restoration does not cause it).
- What is lost today: in the finished close-up, where the weevil's dark eye stands 25 to 40 planes in
  front of the bright pronotum, the eye side of the edge carries a light grey band 20 to 30 px wide that
  the eye does not have: its dark edge is washed out.
- Evidence: MEASURED by the qh-shadow review (`scripts/veil_profile.py`; rows 4100 to 4250 across the
  eye's edge over the pronotum, the edge found per row in each master, the baseline 100 to 150 px into
  the eye). Excess over the eye's own level at 48 / 32 / 24 / 16 px from the edge: today +0.37 / +0.41 /
  +0.79 / +1.08; unrestored +0.37 / +0.48 / +0.79 / +1.14; plane 47 alone (the eye sharp) +0.03 / +0.07
  / +0.29 / +0.21; plane 12 alone (the pronotum sharp) +0.17 / +0.37 / +0.85 / +1.36. The depth map
  gives the cells 30 to 60 px from the edge planes 23 to 41, between the two surfaces. Seen at native
  scale with the picture's own transform, absent from plane 47; faint at the Web size. The lane's "no
  veil past 4 to 8 px" is refuted: its baseline, 40 to 60 px in, sat inside the glow.
- Cause: ARGUED: the fold takes the band from planes where the eye is out of focus and the pronotum's
  light spills over it. Present before restoration (the unrestored master carries the same band).
- Proposed fix: none built. The route is the depth-aware treatment of known ground: E16 (halo
  suppression of weak nearer picks, stopped for "no visible halo at 1:1"; reopen line "a subject with a
  visible rim") and F5 (the veil behind a defocused foreground, proposed): both reopen lines are now
  met. A prototype behind a default-off switch, off byte-identical; rule 51 timings before it ships.
- Expected gain: the eye's edge dark up to the outline at native scale (the band is 0.8 to 1.1 times the
  eye's level at 16 to 24 px today, 0.2 to 0.3 in its own plane).
- Cost and risks: the known risk of this family: the halo correction stage erased real hairs (SYNTHESIS
  facts 1300, 1334, 1352). A fix must keep hairs and setae in front of deeper surfaces.
- Control: this place in the night 11 product stack (`stack-1797591159745-115392`, the eye over the
  pronotum: the review's rows 4100 to 4250, its owner pair at origin (640, 4040), 224 px): the profile
  above against plane 47's must fall; hairs over deeper surfaces elsewhere must keep their contrast.
- Known ground: E16 (S2, OI5), F5 (frontier), F4 (closed, not visible on two subjects); the occlusion
  halo measured as made by the fold (SYNTHESIS facts 1298, 1310). New: a visible rim, measured, at 2.8x.
- Confidence: high that the defect is in today's picture (profile against single planes, seen); medium
  on the cause; no fix tested.
- Sources: qh-shadow test 3 (refuted); `reviews/qh-shadow.md` verdict 3 and "3. The veil". Owner pairs:
  [native](../../experiments/quality-hunt-2026-12-18/reviews/qh-shadow/owner-pairs/t3-eye-edge-veil-today-unrestored-plane47-plane30-plane12-x640-y4040-224px.png),
  [Web
  size](../../experiments/quality-hunt-2026-12-18/reviews/qh-shadow/owner-pairs/t3-eye-edge-veil-web-today-vs-plane47-x560-y3960-448master.png),
  with `reviews/qh-shadow/owner-pairs/captions.txt`.
- Outcome (quality fixes of 2026-12-18): **negative; record only, nothing merged.** Four arms behind
  `STREHL_DEPTH_STEP` either barely moved the band or harmed the glittering weevil (MEASURED). The
  review corrected the cause: on common edges the fold lifts the eye's margin by +0.4 to +0.7 of its
  level over 16 to 48 px, from frames 0 to 23, about two thirds through the base level; plane 47's own
  lift is light in the scene. The arms failed on their near-surface map, which takes glint bokeh for a
  surface. Next: a front layer on a coherent depth surface (about 6 to 9 days); its step 0 runs as lane
  `qf-veil-surface`. Records: [qf-veil.md](../../experiments/quality-fixes-2026-12-18/qf-veil.md) (the
  code as `qf-veil/prototype.patch`),
  [reviews/qf-veil.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-veil.md).
- Outcome, later on 2026-12-19: **parked pending the owner's answer.** Three further steps (lane
  `qf-veil-surface`). Step 0 (a depth surface, a matte and a composite, outside the engine) reported
  its lines met; a fresh review refuted it (over the close-up's whole frame the composite acts in 53
  wrong regions, black voids at glints in 11; the engine design undersized; build not funded). One
  bounded round 2 failed its lines narrowly: no void and nothing outside the targets on five subjects,
  hairs kept, but the eye still 16 / 10 / 8 % above its own frames at 8 / 16 / 24 px from the edge
  (line 8 %), from today's +38 to +46 % (MEASURED). Routes priced (DERIVED): automatic, depth-bin sums
  on the device, 12 to 18 days plus 2 for the criterion; by hand, a Develop brush with a region
  re-fold, 7 to 9 days. Records:
  [qf-veil-surface.md](../../experiments/quality-fixes-2026-12-18/qf-veil-surface.md),
  [reviews/qf-veil-surface.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-veil-surface.md).
- Outcome, depth window (2026-12-19): **parked as the priced main candidate for the next round** (the
  root's decision on the owner's yes). The fusion review's global plane window, a diagnostic, read the
  ladder's band edge at 1.00 to 1.02 of a flat control at +-5 to +-10 planes against 1.33 with all
  planes, and took the dragonfly's cluster from 1.53 to 0.28 (MEASURED); it argues one cause in the input
  for the speckle, the cluster and the veil (ARGUED for the veil). Lane `qf-depthwin`'s per-place window
  met two of its six lines and failed four (MEASURED by the author, **not reviewed**); the eye's veil
  was not rendered; by its design no change at the eye is expected (ARGUED). A product version: about
  10 to 13 days after a step 0 that passes two fixes, no guarantee (ARGUED). Records:
  [reviews/qf-fusion.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-fusion.md) "A depth
  window", [qf-depthwin.md](../../experiments/quality-fixes-2026-12-18/qf-depthwin.md).
- Outcome, 2026-12-20: **the veil: a model study done; a default-off CPU prototype agreed.** The
  picture is night 11's close-up weevil (`stack-1797591159745-115392`, its eye beside the pronotum),
  never published. The root's brief to the veil lane and one ledger row first named the dragonfly in
  error; the row was corrected on main at `29bbf1cb1`. The depth window is not the veil's cure: on that
  eye it removes about a seventh of the veil (MEASURED), and the rest comes through the pyramid's join
  across the depth step, which no windowed path carries (ARGUED from a model;
  [reviews/qf-depthwin.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-depthwin.md) section
  6). The earlier reading of one cause in the input for the veil (above, and Q59) does not hold for the
  veil. Lane `qf-veilseam` (merged as `9992e4f5f`, records only) found a post-fold rule: the eye side's
  level-2 coarse level replaced by the mean of the frames near that side's depth removes the lift beyond
  about 16 px from the edge (MEASURED with a stand-in for the near bin); in the finished picture, as an
  upper bound, it takes 38 to 60 % of today's light off the eye at 16 to 48 px, the bright side 0.13 %
  lower and the ground black (MEASURED, rule 57 pairs). The independent check (the depth window's review,
  section 9) found it not circular when judged against frames the form did not use, holes beside bright
  granules without the median and floor, and a default-off CPU prototype justified, not a GPU form or a
  default. The owner agreed ("agree.", 07:20 on 2026-12-20); the build runs as
  `quality-fixes-qf-veilbuild-2026-12-20`. Record:
  [qf-veilseam.md](../../experiments/quality-fixes-2026-12-18/qf-veilseam.md).
- Outcome, 2026-12-20: **the CPU prototype built and reviewed; a patch on record, not on main.** Lane
  `qf-veilbuild` built six forms; form 6 (`f80aee115`, `STREHL_VEIL_SEAM`, CPU fold only) is off
  identical on both folds (VERIFIED by the review). On night 11's close-up eye the finished HDR export
  falls from 2.75 / 2.50 / 2.31 to 1.82 / 1.66 / 1.63 nits at 16 / 24 / 32 px, and the bright side keeps
  its 20.05 nits (MEASURED by the review). The review found the capture's pronotum planes lit 1.24 times
  brighter than the eye's (1.232 to 1.286 by area, MEASURED): the failing lamp (Q66). In the model, with
  the gains equalised, the join's excess falls from 0.0118 to 0.0042 against a truth of 0.0037 (DERIVED;
  the real share is smaller by an amount not known). None of the five published pictures is clearly
  better at the owner's sizes, and the plan cuts notches into smooth glow: four visible harms of one
  class. The root's earlier idea that the cure would remove the dragonfly's glare is refuted: 0.899 of
  today against the line of 0.60 (MEASURED by the lane). Next only after a gate: an evenly lit capture
  with a dark near surface in front of a bright far one; if today's veil there is under a third of the
  close-up's at 16 to 32 px, the lamp was the cause and a per-plane gain is the cure instead. The code
  is kept as [a patch](../../experiments/quality-fixes-2026-12-18/qf-veilbuild/veil-seam-code.patch)
  against `9992e4f5f`. Records:
  [qf-veilbuild.md](../../experiments/quality-fixes-2026-12-18/qf-veilbuild.md),
  [reviews/qf-veilbuild.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-veilbuild.md) and
  section 9b of
  [reviews/qf-depthwin.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-depthwin.md).
- Outcome, the evenly lit gate (2026-12-20): the gate the veil's review asked for was run and reviewed
  (Q66): the light step carries 66 to 85 % of the eye's veil on night 11, and the residual at 16 to 24 px
  (0.16 against the 0.10 line) is most likely the fold electing the pronotum's defocus spill (ARGUED),
  which is what the shelved seam patch removes.

#### Q16: the restoration's cutoff is fitted afresh in every render and moves

- Where: engine (the restoration's cutoff fit and its stored-fit screen, `optical-restore.rs`) and the
  Checks (Q25).
- What is lost today: renders of the same capture restore the finest band by different amounts, so a
  comparison between renders (step 34 against step 17, a re-stack against the old picture) measures the
  fit, not the change; and a stack whose fit fails borrows a cutoff from another magnification.
- Evidence, measured and argued kept apart:
  - MEASURED (qh-shadow review): in renders of night 11's close-up, green's cutoff fitted 0.424 in the
    pinned even step-34 render and 0.452 to 0.460 in the others; the restoration's finest-band gain at
    the club is 2.19 to 2.25 in the pinned renders against 1.79 to 1.94 in the full stack and both
    self-aligned subsets (pronotum 2.22 to 2.48 against 1.73 to 1.90).
  - VERIFIED from the logs (qh-capture review): green's own fits 0.428 / 0.440 / 0.428 (full, even,
    odd); the full render's joint cutoff 0.460 is lifted by a blue fit of 0.764; none of the three
    passes the store's screen (2.5 to 4.9 effective tiles, fewer than 8). The restored step-34 arms
    carry 5 to 8 % less detail power than step 17 while the unrestored arms are equal (MEASURED); that
    this is the cutoff is ARGUED.
  - VERIFIED from the logs (qh-ux review): the green-gold scarab's own fits all stopped at the 0.900
    limit and it used the harlequin's stored cutoff from focus 16120 against its 23023; the close-up's
    log reads "SAFE" with a designed rise of 4.15 times against a budget of 1.70 while Checks says Fine.
  - Which fit is right is NOT shown. Not seen at native scale (the pinned and full renders cannot be
    told apart there; slightly at 2x).
- Cause: the fit runs per render on the render's own tiles, which at the close-up are few and near
  clipping (9 of 75 tiles measured, 66 near clipping); a joint fit takes in a poorly determined blue.
- Proposed fix: pin the cutoff from the gear and focus: a fit that fails the store's screen uses the
  stored fit for this lens, converter, aperture and focus band (the stored fit for short stacks exists),
  not one from another magnification, and not a joint fit lifted by a channel that failed its own
  screen. Behind a switch, off byte-identical, until a pair shows it. Report which cutoff was used in
  the Checks (Q25).
- Expected gain: the same capture restores the same way every time; comparisons between renders become
  honest. Picture gain not shown.
- Cost and risks: a stored fit from a different subject may be wrong for this one (its own failure
  mode); the store's coverage of focus bands is thin (one lens, one subject).
- Control: render the same capture as two disjoint halves and in full: the fitted or stored cutoffs must
  agree within a few per cent; then the close-up and the green-gold scarab with stored against fitted
  cutoffs, native crops judged.
- Known ground: the stored fit for short stacks (owner yes, 2026-12-11); restoration lens model gaps
  (qh-ground section 7: one lens, one subject, no screened f/5.6 fit).
- Confidence: medium that the fit is unstable (two reviews, three renders of one capture plus one other
  stack); low on what it costs in a single picture.
- Sources: `reviews/qh-shadow.md` "The every-2nd subset" (`reviews/qh-shadow/results/restore-gain.txt`),
  `reviews/qh-capture.md` "Third look" section 1, `reviews/qh-ux.md` "The two notes without entries".
- Outcome (quality fixes of 2026-12-18): **in candidate 20 behind `STREHL_RESTORE_STEADY_CUTOFF`, off,
  not offered in the desktop.** Switched on, green's cutoff over one capture's renders moves 2.8 %
  instead of 10.6 %, but the close-up is restored harder and the green-gold scarab is written
  unrestored (MEASURED). The review: safe to merge as off; as built, not to be turned on. What it would
  need: Q47. Records: [qf-cutoff.md](../../experiments/quality-fixes-2026-12-18/qf-cutoff.md),
  [reviews/qf-cutoff.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-cutoff.md).

#### Q17: highlights pinned in the shortest rung: name them, and optionally neutralise

- Where: engine (`crates/strehl-cli/src/highlight-fusion.rs`, the replacement step) and the Checks.
- What is lost today: where every rung pins a channel, the fusion only counts it (`c[4]`,
  `companion_near_pin`); develop's clip keeps the wrong hue ("keeps its hue direction"), and averaging
  leaves many such sites under the ceiling where the clip does not act. The owner is not told.
- Evidence: VERIFIED by reading (`highlight-fusion.rs` 3979-3993, `strehl-core/src/color.rs`
  `clip_highlights`). MEASURED: on every render in hand but the 12-05 capture, 0 or 1 such site.
- Proposed fix: a Checks line "highlights still clipped in the shortest exposure at N sites; colour
  there is not true"; behind `STREHL_HIGHLIGHT_PINNED_HUE` (default `off`, byte-identical; the lanes
  proposed this name and `STREHL_HIGHLIGHT_PINNED_CHROMA`), `white` sets those sites to the companion's
  pin in every colour. The hue rebuild the lanes proposed is lowered: unproven until a rendered pair
  beats white.
- Expected gain: the owner told; on 12-05-like captures white nearer the true green-white than violet.
- Cost and risks: one comparison the gather already makes. Real violet glints (the butterfly) must not
  grey: the control must include them and the dragonfly's blue eye.
- Confidence: high on the mechanism; low on the picture gain (not rendered).
- Sources: qh-atlas-06 fix (b), qh-raw-03 engine arm; `reviews/qh-raw.md` section 3 "The engine arm".
- Outcome (2026-12-19): **built, in review.** Lane `qf-pinned` built it at `2036fe231`; its record is
  not on main until its review is done.
- Outcome (2026-12-19): **built as `STREHL_HIGHLIGHT_PINNED_HUE=lift`, reviewed, in candidate 21, off by
  default.** Lane `qf-pinned` first drew such sites white; after the review, `lift` raises a colour
  clipped in every rung only to the level of the site's unclipped colours. On the 12-05 green-gold
  scarab it removes the pink-violet patches and the green flames along the specular stripes, at the cost
  of thin blue-violet rims at a few stripe edges; the review found that render fit to replace the
  published file (MEASURED). Off is byte-identical; the Checks sentence names such captures. Not offered
  in the desktop: the measured cost (the later render 16.4 s off against 18.7 s with `lift`, main fold
  +0.6 s, `integration.md` section 26) is not shipped. Candidate 21 is not installed. Records:
  [qf-pinned.md](../../experiments/quality-fixes-2026-12-18/qf-pinned.md),
  [reviews/qf-pinned.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-pinned.md).
- Outcome (2026-12-20): **the engine chooses the fix per frame; on by default in candidate 22,
  installed.** Lane `qf-pinned-auto` added `STREHL_HIGHLIGHT_PINNED_HUE=auto`, now the default: a fused
  frame takes the lift path when its companion holds one or more photosites at its pin in its shortest
  fused rung, and the off path exactly otherwise. The desktop removes inherited `STREHL_*` variables,
  so `lift` could not be used from it; the owner said yes to the fix being automatic on such stacks.
  Candidate 22 (`desktop-524da95a7efa3939`): every identity equal, a desktop re-stack on the lift path
  included (12-05 scarab `704a43aa...`; the 12-06 ladder `6816d8d2...` with 8 planes lifted; the
  dragonfly 0 lifted); rule 51: the typical stack equal within the noise, the 12-05 scarab +0.8 s later
  render (16.1 against 16.9 s) and +0.9 s main fold, as `lift` cost; smoothness 5 of 5 capture pairs, 4
  of 5 develop pairs, no regression shown (MEASURED; ARGUED for the one pair). Installed on the PC at
  03:49 on 2026-12-20 under the owner's standing word; the root checked the installed programs against
  the package by SHA-256. The review (`qf-review-pinned-auto`) ruled per frame at one photosite; it read
  the lane's threshold commit and did not build or render it, and its third cache-history arm and its
  renders at the lane's final head are owed (the session proved those identities on the package). Its
  two minor points are Q63 and Q64. Records:
  [qf-pinned-auto.md](../../experiments/quality-fixes-2026-12-18/qf-pinned-auto.md),
  [reviews/qf-pinned.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-pinned.md) "The auto
  value", [integration.md](../../experiments/quality-fixes-2026-12-18/integration.md) sections 27 to 32.
- Outcome, the review's closing renders (04:04 to 04:22 on 2026-12-20, MEASURED): the third
  cache-history arm gives `3e15e96f` (off, unset, off: `3e15e96f`, `704a43aa`, `3e15e96f`), and the
  lane's final head `7bf9dd1db` gives `704a43aa` on the 12-05 scarab. The verdict stands. Open: the lift's
  scratch against a smaller GPU's binding limit.

#### Q18: the restoration's square-root domain adds light to textured areas (lowered)

- Where: engine (`crates/strehl-cli/src/merge_cmd/optical-restore.rs` `channel`).
- What is lost today: where the restoration acts, green rises 2 to 4 % (light added, not moved); on the
  scarab the head is a touch more vivid green, on screen a slight deepening of the gaps between scales.
- Evidence: MEASURED by the review (128 px tiles, its own variance split): strongest tiles' mean G 1.034
  (scarab) and 1.039 (close-up) while the pixel median falls to 0.96; the surrounding ring 1.0012 and
  1.0034 (so not moved from neighbours); 80 to 97 % of the rise is the root's variance. A plant of known
  mean: linear arm 1.0000, square-root arm +0.12 to +1.45 %. Seen: side by side just visible on the
  scarab; not told apart on the close-up.
- Cause: a unit-DC filter on `sqrt(x + o)` keeps the root's mean, not the light's (VERIFIED in green;
  red and blue are moved by another stage, not shown).
- Proposed fix: `STREHL_RESTORE_LEVEL=keep` (default `as-is`, byte-identical): subtract a 4 px Gaussian,
  over non-glint samples, of restored minus the same kernel applied linearly, **weighted by the gate's
  own weight** so gated samples keep their unrestored value. The lane's ungated prototype must not be
  used as the measure (it moves unrestored dark gradients by up to 12 codes). Restoring in linear light,
  which the compute review preferred, is closed as built (section 4: below-black overshoot beside
  glints; a hybrid inherits the dark surround because the kernel reaches 32 px); the qh-shadow review
  names this level-keeping correction in today's domain as the cheaper route.
- Expected gain: gate-weighted, green -1.3 to -2.0 codes on texture on average, up to -5.5 to -7.3 at
  the 1st percentile; at the edge of visibility side by side.
- Cost and risks: the owner may prefer the brighter texture (it reads as glitter): show, do not ship
  unasked. Rule 51 timings owed.
- Known ground: S2 A16 and qh-ground row 238 (the same root cause, proposed, never built).
- Confidence: high on the defect; low on its worth.
- Sources: qh-compute-02; `reviews/qh-compute.md` "qh-compute-02"; `reviews/qh-shadow.md` "5. Linear
  restoration". Owner pair: [scarab
  head](../../experiments/quality-hunt-2026-12-18/reviews/qh-compute/owner-pairs/entry02-today-left-levelkept-right-x7350-y2600-384px.png)
  (left today, right gate-weighted), controls beside it in the same folder.

#### Q19: the depth sidecar should record the cover scale and the disparity scale

- Where: engine (`depth-guide.rs` `write_map`, `result.depth.json`).
- What is lost today: no picture. A consumer combining `result.depth.tif` with the RAWs or the aligned
  frames is off by about 1 % of the distance from the centre (20 to 30 plane px at the edges).
- Evidence: VERIFIED by the review: the offset is exactly `fit_to_cover`'s k (render logs 0.9872,
  0.9907, 0.9905, 0.9908; the lane's fits agree to 0.001).
- Proposed fix: write k and its centre, the disparity scale (the stack's disc growth per frame in plane
  px, or NA and um a frame) and the sign convention (index increases toward the camera) into
  `result.depth.json`. No switch: an added field.
- Expected gain: depth products (stereo, measurement) line up. Cost: none. Confidence: high.
- Sources: qh-depth-03; `reviews/qh-depth.md` verdicts and "What the engine would need to write".
- Outcome, 2026-12-21: **the cover scale and its centre are recorded** (candidate 23, on main as
  `6bd8cc821`, installed). The disparity scale and the sign are left open.

### 2.4 Develop and export

#### Q20: the HDR display curve passes negative channels untouched

- Where: develop (`strehl-edit/src/image.rs` `developed_sample` 446-460; the desktop's HDR view uses the
  same function, `display-region.rs` 231).
- What is lost today: colours outside sRGB come out more saturated in the HDR export than the same
  picture's SDR rendition, most along silhouette rims and in dark gaps.
- Evidence: MEASURED on whole pictures with the owner's recipes: pixels with a negative sRGB channel
  moth 7.7 %, scarab 6.6 %; dE OKLab x100 against the SDR Rec.2020 rendition, p95: moth 4.86 today, 2.81
  with the odd extension; scarab 15.68 and 3.38; chroma at p95 x1.34 and x2.58 today. Where dense, the
  change is p50 0.6 to 1.1 and p95 2.4 to 4.3 (about one to two JNDs).
- Cause: VERIFIED: a negative channel is returned as is; the S-curve's slope is 0.45 above zero and 1.0
  below.
- Proposed fix: `STREHL_HDR_CURVE_NEGATIVE=odd` (default `pass`, byte-identical): curve the magnitude
  and keep the sign. SDR path untouched.
- Expected gain: HDR exports of saturated subjects agree with their SDR rendition; visibility UNVERIFIED
  (no wide-gamut viewing was possible).
- Cost and risks: the HDR look of saturated colour changes; the owner judges a pair (moth and scarab HDR
  exports, `pass` against `odd`) on his HDR display. It meets Q14 at the rims.
- Confidence: medium.
- Sources: qh-code-05; `reviews/qh-code.md` "qh-code-05".
- Outcome (2026-12-19): **built behind a switch, reviewed, not a gain; not merged.** Lane `qf-hdrneg`
  built `STREHL_HDR_CURVE_NEGATIVE=odd` (off by default, off byte-identical). The review: correct as code,
  but against a reference that keeps hue and chroma `odd` is farther than today in the mid-tones on all
  seven pictures measured, and it whitens the re-stacked dragonfly's real cyan glint cores (MEASURED);
  the glints' hue turn comes from elsewhere (Q57). Not offered to the owner; the code is kept as a patch.
  Records: [qf-hdrneg.md](../../experiments/quality-fixes-2026-12-18/qf-hdrneg.md),
  [reviews/qf-hdrneg.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-hdrneg.md).

#### Q21: the ground key's disc keeps a grey collar (lowered)

- Where: develop (the ground key, `neighbourhood.rs` 394-451; `recipe-finishing.rs` 324-347).
- What is lost today: around every outline on a ground-keyed picture a band of 15 to 30 px keeps the
  glow and is then cut to black, a dim grey bubble round each claw and seta. Invisible at normal
  brightness; plain at +4 stops; 0.04 to 0.16 nits on an HDR screen; not at the Web size.
- Evidence: MEASURED on the one ground-keyed photograph (`strehl-1796501579584-8236-0`) with its own
  recipe: 0.111 / 0.081 / 0.043 nits at 3-6 / 6-10 / 10-16 px; removing the disc takes the 6-16 px
  collar down about 40 % with the subject's light whole; taking the pedestal off as well darkens the
  subject's dark parts by the ground's level (a black-point shift, the lane's "8 % of the edge light").
- The reviews differ on how often: the atlas review saw it "at every keyed edge" (green scarab, weevil,
  dragonfly); the code review found the ground key on 1 of the owner's 19 edit files and the older dark
  key, which has no disc, on 3 (the dragonfly among them). Both agree on visibility. The code review
  read the edit files, so its count is taken. Today's Develop seeds the ground key on opening, so Q1
  will put this collar on more pictures.
- Proposed fix: `GROUND_KEY_DISC=outline` (default `full`): the disc protects only the outline; the
  pedestal taken off in proportion to the membership (untested). Not urgent.
- Risks: faint translucent hair or wing membrane (untested; none in the owner's keyed pictures).
- Confidence: high on the measurement; low on the worth.
- Sources: qh-atlas-04, qh-code-06; `reviews/qh-code.md` "qh-code-06", `reviews/qh-atlas.md` "04". Owner
  pairs: `reviews/qh-code/owner-pairs/qh-code-06-*` (lift 4 and lift 0), `qh-atlas/owner-pairs/e4-*`.
- Outcome, 2026-12-20: **a stage zero, with the review's limits** (lane `qf-clidevelop`). On the
  butterfly the collar is real under every outline: 8 px out, the ground under the key's threshold reads
  0.0292 nits today, 0.0297 unkeyed and 0.0000 without the disc. On the green-gold scarab most of the
  light the lane called collar is not keyed ground; the key keeps about 40 % of the ground's own glow at
  0.004 nits (MEASURED by the review). At normal brightness on an SDR screen the arms are equal by
  quantisation, so "nothing differs" there is not a viewing result; an HDR display in a dark room is not
  checked. The disc switch (`STREHL_GROUND_KEY_DISC`) was built and reverted; nothing is proposed for the
  product. Review:
  [reviews/qf-clidevelop.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-clidevelop.md) "Claim
  4".

### 2.5 The desktop's guidance

#### Q22: let Export proof the HDR Web file; one order for the zoomed-out view

- Where: desktop (`photo-export.rs` 268-273; `display-region.rs` 163-194 and 231).
- What is lost today: the owner cannot see the Web file's pixels before export, because `unsupported()`
  returns "HDR exports show the development" for any HDR preset. Zoomed out, the view develops a box
  mean, so it shows more light and more sparkle than the export at the same size.
- Evidence: VERIFIED in code (both). MEASURED on whole pictures with the owner's recipes (the moth): SDR
  view +3.9 % light and 4.7 times the pixels over 0.8 (2.8 times from the order, 1.7 times from the box
  filter); against the HDR Web file +2.1 % and 1.5 times the pixels over white. The scarab: no
  difference. Seen side by side on the moth.
- Proposed fix: render HDR presets in Export's Actual pixels through the export's own staged path; a
  link in Develop's footer "see the Web file's pixels". Do not add an export-size zoom stop (duplicates
  the fixed Export view) and do not switch the view's order in general (a full-size develop per slider
  move, about 1.5 s for 60 MP, fails rule 51).
- Expected gain: the owner judges sharpening (Q3) and sparkle on the file's own pixels.
- Cost and risks: an HDR preview render per Export visit; measure smoothness before and after.
- Confidence: high on the code; medium on how often it misled a choice (ARGUED).
- Sources: qh-ux-10, qh-ux-15, qh-code-03; `reviews/qh-ux.md` second look, `reviews/qh-code.md`
  "qh-code-03". Owner pairs: `reviews/qh-code/owner-pairs/qh-code-03-*`.

#### Q23: push the fresh stack's checks while the specimen is still on the stage (lowered)

- Where: desktop (`studio-shell.rs` 516-526, `studio-shell-bars.rs` 1016-1029).
- What is lost today: on completion the desktop says "Stacked X" (Done) and opens Develop, and the Stack
  station's mark reads Fine whatever the checks say, while the checks themselves sit one click away on
  the Stack station's default tab and again before export.
- Evidence: VERIFIED in code and in an offscreen c19 screenshot (green Stack mark beside 2 Looks).
  Frequency lowered: the owner's two newest renders replayed under c19 give 0 Looks.
- Proposed fix: compute the record once on completion (`RunRecord::of`); with any Look or Failed row, a
  Warning "Stacked X: N of M checks need a look (titles)" that opens the Stack station; the Stack mark
  Look; the finished capture's "Highlight groups" line widened to the same tally. No modal, no sound, no
  setting, no notice on a clean stack, no delay of "Power the rig down". Also the Library's "To check"
  counts only failed renders (`catalog-subjects.rs` 1039-1046): count Looks too.
- Expected gain: a Look that matters can be acted on while a re-shoot is cheap. Low to medium.
- Confidence: high on the mechanism; low on frequency.
- Sources: qh-ux-01, qh-ux-11; `reviews/qh-ux.md` "qh-ux-01", "qh-ux-10, 11".

#### Q24: one line that says the view may not be colour managed

- Where: desktop (`hdr-display.rs` 251-306, the DXGI worker that already polls every 750 ms).
- What is lost today: nothing in the desktop knows the panel is wider than sRGB and unmanaged (Q2).
- Proposed fix: read `activeColorMode` and the advanced colour info from `DisplayConfigGetDeviceInfo`
  (DXGI alone reports an SDR display with automatic colour management the same as a plain one) and the
  output's primaries; when the panel is wider than sRGB and unmanaged, one line in Preferences and in
  Develop's display row: "colours may look stronger than in your files". Shown once, dismissible per
  display. Keep the preset summary's colour fact ("sRGB: 13 % compressed into sRGB"); do not say "this
  display cannot show them" (false here) and do not hatch the knee's samples (13 to 19 % of samples).
- Cost: one call in an existing worker. Confidence: high on the need, medium on the words.
- Sources: qh-ux-14, qh-ux-17; `reviews/qh-ux.md` "qh-ux-14", "qh-ux-17", first-look missed item 3.

#### Q25: mark the restoration Look when it exceeds its noise budget or borrows a fit

- Where: desktop Checks row for the restoration (fed by the render log).
- What is lost today: the close-up's log reads "detail: SAFE (budget ... at most 1.70 x) ... designed
  rise x4.15, even the widest target exceeds the budget, so it is used" and the row says Fine (fit on 9
  tiles, 66 near clipping). The green-gold scarab restored from the harlequin's stored cutoff (another
  magnification) because its own fits all stopped at the 0.900 limit; the row says "could not measure
  its own" but not why.
- Evidence: VERIFIED from the logs (`n11-decode8/log.txt` 3319-3325, `ggs/log.txt` 6004-6018). Size in
  the picture not measured.
- Proposed fix: mark Look when the designed rise exceeds the budget (a threshold already in the engine);
  say "its own fits reached the limit" when that is why a stored fit was used.
- Confidence: high on the facts; the instability behind them is Q16.
- Sources: `reviews/qh-ux.md` "The two notes without entries", qh-ux section 9.3.
- Outcome, 2026-12-21: **fixed** in candidate 23 (`6bd8cc821`, installed): the restoration row says when
  the rise is over the budget and why a fit was borrowed.

#### Q26: compute "Range covers the subject" from the depth map, and mark it

- Where: desktop (`app-station-stack.rs` 1341-1347 `checks_of`; `run-record.rs` 416-433).
- What is lost today: the row reads whatever the rail last painted: headless it always says "No recorded
  detail to place"; windowed it can lag a frame or follow the Lens's chosen detail size. It carries no
  mark, so a stack that ran past its subject is never flagged.
- Evidence: VERIFIED in code; seen twice on replayed renders. Measure tested by the review on 112
  simulated cuts of 8 owner stacks: the share of subject tiles sharpest at the end plane, end planes
  read densely, at 0.005 caught 32 of 36 real losses with 0 of 53 false alarms (the lane's ratio: 25 of
  36 and 2 false alarms). No ordinary owner stack was cut; the calibration already finds the ends.
- Proposed fix: compute the row once per render, off the paint path, from `result.partial.depth.tif`
  (with a floor on the cell's peak contrast, not yet validated); mark Look over 0.5 % with "N % of the
  subject is sharpest at the last plane: it may go on past End". Let the calibration's in-focus Warn
  reach the pre-flight strip (Q28). No setting.
- Expected gain: low; a backstop for a hand-narrowed range or a skipped calibration.
- Confidence: medium on the corrected measure (8 runs, simulated cuts; thin structures invisible to it).
- Sources: qh-ux-02, qh-ux-08; `reviews/qh-ux.md` "qh-ux-02", "qh-ux-08".

#### Q27: build the clip marks from the view's own tiles

- Where: desktop (`edit-workspace.rs` 1294-1327; `image.rs` `render_region_sdr8`).
- What is lost today: the clip mask point-samples one master pixel per 1024 px output cell: its area is
  right on average but it shows 10 to 20 % of clipped spots (1.9 to 2.6 % of those of 1 to 4 px), and
  the marks alias with the crop. The keyed ground floods the shadow mark by design.
- Evidence: MEASURED with the coded rule on three fresh renders (`reviews/qh-ux/s09-mask-as-coded.txt`).
- Proposed fix: marks from the view's tiles, exact at the zoom shown, computed on a task off the paint
  path; leave the keyed ground out of the shadow mark. Confidence: medium; loss not shown on a picture.
- Sources: qh-ux-06, qh-ux-09; `reviews/qh-ux.md` "qh-ux-06", "qh-ux-09".

#### Q28: pre-flight should carry the in-focus warning, and the step line's tone should follow its rule

- Where: desktop (`capture-preflight.rs` 300-340, 405-475; the review card).
- What is lost today: the chips report readiness only; the calibration's "the marks leave part of it
  out" warning stops at the plan view; the review card's step line is amber for a step the tool's own
  table calls safe (step 7 against 6, width / 5 rule), which trains the owner to accept by habit.
- Proposed fix: the in-focus Warn as a non-blocking Look on the Bounds chip; the step line amber only
  past width / 5. No chip for differences the tool calls harmless. Confidence: high on the code; gain
  low.
- Sources: qh-ux-03; `reviews/qh-ux.md` "qh-ux-03" and missed item 5.

#### Q29: say when a picture was rendered with an older engine

- Where: desktop (library state line).
- What is lost today: the owner's published set has not caught up with the product (Q1) and nothing says
  so. Fix tags per fix were lowered: almost every predicate is true of almost every picture, so they
  would become wallpaper.
- Proposed fix: a dated fact in the existing state line: "Rendered with the engine of 2026-12-07; the
  engine has changed since", with Render again; tags only for fixes whose release showed a visible
  change at the owner's export size. Confidence: high that the files are stale; the mark is the owner's
  call.
- Sources: qh-atlas-05, qh-ux-13; `reviews/qh-atlas.md` "05", `reviews/qh-ux.md` "qh-ux-13".

#### Q30: the phone page says less than the host knows (low)

- Where: `crates/strehl-capture/web/app.js` and `index.html`.
- What is lost today: no exposure problem shown, a cap release shown as "{name} released", only
  `retakes.off`, a step field that takes any value. VERIFIED in code; not exercised in a browser.
- Proposed fix: as the lane's (page weight only). Worth depends on whether the owner watches long
  captures from the phone (open question). Confidence: high on the code; gain low.
- Sources: qh-ux-04; `reviews/qh-ux.md` "qh-ux-04".

### 2.6 The site's delivery (outside this project's delegation: a proposal for the owner)

The site lives in the monorepo; nothing there was written. These are offered to the owner only.

#### Q31: the site's HDR sizes lose visible texture

- Where: the monorepo's `build_travel_assets.py --hdr-only` (swscale Lanczos on PQ codes, libaom crf 25,
  cpu-used 8); it builds the HDR sizes of the macro album and of 538 travel photographs.
- What is lost today: at 1:1 the published large file smears the white scarab's scale rows and bristles
  and flattens the longhorn's tufts; at the medium size (an HDR phone's tile) the loss is clear.
- Evidence: MEASURED on the published files (the site's commands rebuilt all twelve derivatives byte for
  byte): ssimulacra2 under view203 against a linear Lanczos reference, large: site 59.1 (white scarab)
  and 71.3 (longhorn); a zscale linear resize at crf 16 73.5 and 82.1 at 2.7 and 1.9 times the bytes;
  medium site 55.9 / 67.1 against 72.4 / 82.1; thumb +27 / +23. At the large size the encoder rate is
  the main stage; the resize space is worth 0 to 2.6 at equal bytes under view203 and 6 to 13 under a
  PQ-weighted mapping, more at the medium and thumb. Ground stays black in every arm.
- Proposed fix: one `-vf` and one `-crf` change: zscale to linear (`npl=10000`), zscale Lanczos, back to
  PQ, `yuv444p10le`; crf 16 at cpu-used 8 (crf 20 if bytes matter). No Strehl change.
- Cost and risks: HDR bytes 1.5 to 2.7 times (the white scarab's large 0.36 to 0.99 MB, still under the
  SDR large's 1.5 MB); every HDR derivative's hash changes (a full re-upload). Highlights over 203 nits
  are not seen by view203: an HDR screen look is owed.
- Confidence: high that texture is lost and the rate is the main lever; medium on the resize share.
- Sources: qh-export-01; `reviews/qh-export.md` "qh-export-01". Owner pairs:
  `reviews/qh-export/owner-pairs/1-hdr-sizes/` with `captions.txt`.

#### Q32: the site's SDR sizes are a tone map, not the desktop's picture

- Evidence: MEASURED on the published white scarab: ssimulacra2 10.2, light 0.646; shadows lifted about
  2.7 times while the top is cut to about 0.62; the site branch on candidate 19's SDR export: 83.4,
  light 1.004. Seen: very visible at 1:1 (grey and flat today; white, crisp and black on the branch).
- Proposed fix: merge the site's SDR branch and export the SDR partners (the owner's open decision);
  optionally read the 10-bit SDR export at 16 bits in the branch (its darkest band keeps 0.80 of the
  light).
- Known ground: `experiments/frontier-impl-2026-12-10/site-sdr.md` round 1. Confidence: high.
- Sources: qh-export-02; `reviews/qh-export.md` "qh-export-02";
  `reviews/qh-export/owner-pairs/2-sdr-sizes/`.

#### Q33: a denser linear ladder for phones, after Q32 (low)

- Evidence: MEASURED on models of a browser's reduction (Mitchell, and mipmaps with bilinear, on code
  values; that browsers reduce on code values is ARGUED from their documentation): about 6.5 points and
  2 to 4.7 % of the subject's light lost at a phone's lightbox beyond a linear control; a lightbox
  srcset with today's medium is worse (75.4 / 78.4); rungs at 1280 and 2048 made in linear light gain
  about 3.5 points on phones, nothing under the mipmap model on a desktop.
- Proposed fix: only after Q32: add 1280 and 2048 rungs and a lightbox srcset that keeps the large for
  zoom. Storage about 1.3 times. Confidence: low to medium.
- Sources: qh-export-04; `reviews/qh-export.md` "qh-export-04".

## 3. Candidates

Real leads that are not confirmed. Each says what would settle it.

- **C1. An LED fibre source.** Confirmed only as an argued case: the steadiness half is strengthened by
  Q9 (the wander is inside the lamp unit), the quantity half rests on maker figures (1.83 times the
  light; 8 s to 4.4 s; colour changes luminance noise only 2 %). Settle: session S1 first, then a loan
  unit's ripple and wander measured as in night 11's `F` and `C` sets.
- **C2. A lateral-colour residual near the frame's edges.** qh-atlas-07 was lowered: its indicator reads
  1.23 on a neutral blur; split by side, blue is displaced toward the centre at both edges (1.39 to 2.46
  inward against 0.82 to 0.87 outward), visible at +4 stops and at T1 x6 only. Settle: lateral colour
  measured per focal plane near the edges against the global profile.
- **C3. Cleaning the band past the optical cutoff.** Safe and invisible (compute-01 lowered). Its
  content is made by the squaring, so a kernel-side stopband cannot remove it; only a filter after the
  squaring. Gain: an HDR export 1.7 % smaller (lane). Settle only if bytes matter.
- **C4. A per-window, per-frequency restoration.** -32 % fine-band noise power on texture, invisible;
  part of the "noise" is plane differences between the half-stacks. Low worth. Settle: a pair at native
  scale on a glint-heavy subject (it may shrink the ring beside glints).
- **C5. The gate withholds some signal.** About 10 % of subject tiles (faint 8 %, middle 2 %) carry
  signal the noise gate withholds (S/N 0.88 per half-stack at 0.15 to 0.30); whether restoring it shows
  is not measured; lambda 0.33 put grain on the ground. Settle: a gate driven by the half-stack S/N on
  faint tiles.
- **C6. Gates that judge texture with the photon model alone.** On textured tiles two RAWs of one plane
  differ by 1.27 to 1.6 times the photon model, growing with detail and time apart (sway, slow change).
  The restoration's and the fold's gates read that as signal. Settle: the gate's decisions on the repeat
  set with the model against with the measured excess.
- **C7. A stereo pair or wiggle from the depth page.** Geometry confirmed (sign right, vertical
  disparity p95 0.16 to 0.29 Web px, far ground black); faults: wells push glossy stripes 8 frames deep
  as pocks (2.35 % of the green-gold scarab's interior cells; clamped in the review's x2 pairs), glints
  glued to the surface. Half the natural stereo angle at the lens's scale. Settle: the owner's look at
  x1 against x2 (`reviews/qh-depth/products/`, `qh-depth/products/`).
- **C8. Views from inside the aperture.** Lowered: the parallax test is circular; on smooth surfaces the
  views are a depth-implicit warp; on a ray-exact synthetic they recover about half the contrast of
  hidden ground and about 40 % of a one-sided glint; on real data softer and noisier (0.79 and 0.58 of
  the two finest Web bands), ground not black. Settle: a hair over a deeper textured surface, the side
  view checked against a capture from a tilted camera.
- **C9. Hot-site trails.** Lowered from a negative: 13.9 % of the close-up's ground specks lie on the
  radial trails of 781 hot sites over 20 DN (placebo 1.1 %), drawn by the coverage scale and per-plane
  placement; at the keyed develop and the export sizes they reach the picture only in a few places of
  glow. Settle: reopen a stored hot map by shutter time (P5) if the owner lifts or keys less of the
  ground.
- **C10. Insurance for the glint layer's weight cap.** The cap holds on the owner's pictures, but the
  moth reaches 0.76 of it; a glint about 15 % brighter would bind it. The prototype scale 2^-24
  (`STREHL_GLINT_LAYER_SCALE_LOG2`, branch `impl/qh-code`) left the moth's master identical. Settle: a
  render of the brightest ladder stack with the scale, bytes compared.
- **C11. A straightened crop resamples twice.** Confirmed mechanism; at full size 0.705 / 0.585 of the
  power at 0.35 to 0.5 cycles/px; at the Web size 0.99 to 1.02; no photograph in the library is
  straightened. Settle: only if the owner straightens; clamped Lanczos 3 for the turn is cheap.
- **C12. Coloured specks on fine hairs and on the close-up's unkeyed ground.** Seen by the atlas review
  (single green or red points along the butterfly's dark hairs; red and green dots on the close-up's
  ground at +4 stops); cause not tested. Settle: two single four-shot planes at that depth, same crop;
  real colour is in both, noise is not.
  Outcome for the hairs, 2026-12-22, not reviewed: **real colour, no fix** (lane `qf-hairspeckle`). It
  is in single planes decoded without the engine (they agree at 0.88 to 0.94) and in another capture of
  the same animal (0.71 to 0.78; about 0 for a wrong place). The engine's colour smoothing takes it from
  1.43 to 0.56, hard to see at 100 %; an open point, not a proposal. The ground's dots were not in that
  lane: see Q78. Record:
  [qf-hairspeckle.md](../../experiments/quality-fixes-2026-12-18/qf-hairspeckle.md).
- **C13. A residual grid on glints and in smooth defocus.** MEASURED (68 to 156 times the box median on
  a green scarab glint; 210 times in the close-up's defocus), not visible at T1. Settle: `period2.py`
  with `STREHL_SITE_LIFT` on against off on those boxes.
- **C14. Firefox on an HDR Mac shows the site's HDR sizes dark.** ARGUED (export review, from Mozilla
  bugs 1751217 and 1793091 and the site's `(dynamic-range: high)` query); the PQ download is dark in
  Firefox everywhere. Settle: Firefox on an HDR MacBook. Fix options: gain-map sizes, or an SDR
  download.
- **C15. The whole stack against its best single group.** qh-shadow read the close-up's whole base stack
  at 0.91 to 0.97 of its best group; the review could not settle it: on 34 in-focus tiles with glints
  in, 0.94 / 0.84 / 0.68 / 0.51 of plane 41's group alone from 0.15-0.25 to 0.30-0.35 cycles/px, while
  the engine's three-plane mean keeps 0.97 to 1.00 of a local average of the same planes; glint-free
  in-focus tiles too few (11). The specimen drifts about 0.4 px a minute and the fold blends 1.5 to 2.5
  minutes of capture, so placement must follow about 1 px between blended planes. Nothing shown at 2x.
  Settle: the same reading on a close-up with enough glint-free in-focus texture (or glints clipped),
  the stack against its best group and against a locally registered average, native crops.
- **C16. Motion inside a four-shot group at 2.8x.** qh-shadow measured members moving 0.1 to 0.9
  photosite inside a 35 s group, and the first six repeat groups (most motion) reading 0.80 of the last
  six at 0.35-0.45 cycles/px with glints in; the review did not re-measure the motion figures and read
  0.98 / 0.96 against a local average on in-focus tiles for the early six. Settle: per group, fine-band
  signal on in-focus tiles against the members' measured motion; then, if it bites, a fold weight from
  that motion (qh-shadow idea O1). Shorter groups (Q10's light lever) shrink it either way.

## 4. Negatives

Doors closed with evidence. "Lane only" means the review did not re-check it.

Capture and the sensor:

- True 14-bit at every exposure the owner uses, including the electronic shutter's short rungs: every
  code between the 1st and 99th percentile used (lane only). Reopen: a firmware change.
- Camera RAW settings clean in all 146 stacks (uncompressed 14-bit, every NR, SteadyShot and lens
  correction off; the mechanical shutter never fires) (lane only). Reopen: a by-hand change on the body.
- No long-exposure spatial filter up to 8 s; the 8 s readout's extra dark variance (+46 %) is 1.5 % of
  the variance at 100 DN (lane, not contested). Reopen: shutters over 8 s.
- Dark level does not drift with heat (0.20 to 0.44 DN); warmth adds about 1,757 sites just over 20 DN.
- The injected noise model holds in like quantities: 0.90 to 0.99 (review) and within 1.5 % in sigma
  above 500 DN at 1, 3.2 and 8 s (lane). Reopen: a new body or ISO.
- Linear to the container maximum within 0.4 % for red and green (review); blue within 0.6 % on two
  other runs (lane, not checked). Moving the white level from 15360 is not worth it: on fused stacks the
  hand-over completes at 14796 raw; it would shift every saved master-unit value by 6.9 %.
- ISO 400 or a shorter shutter at the close-up buys only time: SNR 21.0 at 8 s against 10.8 (2 s ISO
  400) and 10.7 (2 s ISO 100), ratio about 1.92 to 2.0 (confirmed); the second conversion gain buys
  about a tenth of a stop in the darkest 1 to 5 % of the subject, a fifth in its darkest red and blue,
  at two stops of headroom. Reopen: tones under about 50 e- that matter.
- A bluer light changes luminance noise by 2 % (DERIVED, lane). Not worth a session for noise.
- Plane-level steps from lamp dips do not show: a planted step is faint at 11 %, marginal at 5 %,
  invisible at 2 %; the real stack's worst reaches the master at about 2.4 %. P1 stays stopped. Reopen:
  a render pair on smooth tone that shows a step.
- Member colour from a lamp gain after colour carry: about 0.014 % (review; the lane's 0.007 % halved
  the sampled kernel's passage). Nothing.
- Member off-grid placement is motion during the group (0.24 / 0.32 / 0.43 photosite at 8 s grows with
  member order), not a fixed-pattern lock.
- No ring-down after an approach or a move at 2.83x (qh-capture-04 withdrawn; not re-measured).
- Placement at one plane over an hour under 0.3 photosite; a running furnace moves it 0.15 (lane).
- Lucky selection at 2.83x: per-group B2 varies 1.4 % and follows time, not the lamp (r -0.06).
- Sixteen shots, dither or super-resolution add nothing at the close-up: no green signal past 0.43
  cycles/px in single RAWs (confirmed). Mid focus is open: green signal reaches 0.50 there.
- Processing the close-up at reduced resolution frees 18 to 23 % of pixels at most (confirmed).
- Averaging several groups per plane through today's engine keeps the detail where the specimen is in
  focus: on 95 tiles in focus at the repeat set's plane, six groups keep 0.99 to 1.02 of two groups'
  signal from 0.15 to 0.40 cycles/px, and 0.96 to 1.03 of a locally registered average of the same six
  (qh-shadow review, its own estimator with planted-shift controls). The compute review's 0.35 to 0.43
  is real only on its own tiles: a bright defocused field that does not move with the specimen, which
  the in-focus map (registered on the specimen) smears. Noise falls like a plain mean (1/k, lane).
  Reopen: a loss on in-focus tiles of another close-up.
- More groups per plane against a finer step: at equal capture time a finer step buys about what repeats
  buy in noise and also samples depth; today's policy stands (qh-shadow; conclusion confirmed, its
  policy arithmetic and swap experiment not checked by the review).
- Rungs that caught nothing cost 0 to 3 % of capture time (lane). Not worth a rule.
- Ends of the owner's ordinary stacks: none was cut (review, 8 stacks); the five flagged runs were rig
  or test runs at the close-up.

The engine:

- The coverage scale is not a second resample: it rides in the one gather pull (`align_cmd.rs`
  3033-3042, VERIFIED to the line). Against `--cover=crop` it costs 2 to 5 % of amplitude at 0.3 to 0.4
  cycles per scene px at native scale, mostly through the restoration's choice of target, and nothing at
  the Web size; crops not told apart. Keep `scale`. **Lane only: qh-code's third pass was not
  reviewed.**
- A ladder rung's double pull is real and not visible: cores sit above the export's peak; the touched
  2-photosite ring shows no difference at 1:1 or 4x. Reopen: an export peak over about 10 times white.
- The restoration's blue cutoff costs nothing visible: on the moth dE OKLab x100 p99 0.23 to 0.63, no
  pixel over 2, although blue's band power moves up to 8.6 %.
- The glint layer's weight cap does not bind on the owner's pictures (moth 0.76 of it; see C10).
- Pyramid phase and borders, f32 accumulation, companion variance, u16 rounding, device against host
  arithmetic (a test-coverage gap noted) (lane only). The lane's square-root-domain negative is about
  the noise's variance (+0.06 DN); Q18 is a different, larger effect of the signal's variance.
- The per-frame zero clamp after black (A20): 0.15 to 0.20 DN on the real ground; survives only inside
  the key's collar (lane only).
- The lossless archive restores exactly (812 archives verified; hashes equal the receiver's); the
  calibrated compact format's largest error is 0.46 sd at 2000 DN (lane only).
- Site lift's prediction: nothing beyond its spec's known glint-foot misprediction (lane only).
- Leads closed by known ground, a fair reading (review): F3 colour focus (three acceptance lines
  failed), F4 (not visible at native scale), the halo correction erases hairs. F5 and E16 are reopened
  by Q15.
- Colour focus at 2.8x: red keeps 0.94 of its fine amplitude at green's plane, so the most any
  colour-focus build can return is about 6 % of red's finest band, about 1.3 % of luminance there
  (qh-shadow review, from the ceiling alone); red sits 2.3 to 2.6 planes behind green, 0.22 of green's
  band width against M1's 0.43, and F3 on gave red +2 % at the median with 88 of 233 tiles losing more
  than 2 % (lane). This closes the axial-colour lead in the four-shot path (qh-raw-02's measurement
  stands). Reopen: a lens or magnification where red keeps much less than 0.9 of its amplitude.
- Restoration in linear light as built (`STREHL_RESTORE_DOMAIN=linear`, branch `impl/qh-shadow`): it
  removes Q18's level shift (rich-tile green 1.029 to 1.005) but overshoots beside glints: 8.1 % of the
  samples 3 to 8 px from a glint fall under half their unrestored level against 0.64 % today, and 1.7 to
  2.4 % of the samples 4 to 7 px out go below black against 0.16 to 0.24 % today (0.14 to 0.30 %
  unrestored, noise); dark ripples seen at 4x. An emulated hybrid (today within 10 px of a glint core,
  linear beyond 18 px) keeps most of the level fix (green 1.0065) but inherits the dark surround past
  its switch (2.5 to 2.9 % at 18 to 20 px), because the kernel's radius is 32 px. Reopen: a switch wider
  than the kernel, or the glint's excess removed before a linear filter (qh-shadow idea 2: a lower glint
  cap in linear light).
- A denoiser told the local variance, in the deep body tones: it beats the same denoiser blind (the
  blind one takes 6 to 40 % of the real fine detail from dark areas, lane), but on the review's own
  darkest in-focus windows it changes the picture by 0.18 to 0.30 codes rms (0.32 to 0.67 with a 4x
  lift) and cannot be told from today at native scale or 2x, with or without a two-stop lift. The
  restoration multiplies the past-cutoff grain there by 1.5 to 2.6, still under a code. Reopen: dark
  grain seen on the owner's HDR display; then the place is the restoration's own gate in dark tones, not
  a new denoiser.
- Ringing beside edges, lateral colour fringes per tile (median 0.00 to 0.05 px), clipped plateaus at
  the export's peak, banding in 10-bit exports, specks on the keyed ground, doubled edges, soft islands:
  none at the owner's sizes on five subjects (atlas lane; the atlas review found the same on its crops).
- A ground matte from focus evidence cannot replace the level key (confirmed): evidence alone zeroes
  140,912 to 149,720 lit pixels; the union with a level cut is today's key nearly; the collar claim is
  lowered to the prototype's reach. Relief and relighting from depth: blotches where the depth fails
  (confirmed). A coverage map from depth peaks: does not separate out-of-range from untextured (not
  checked).

Develop, export and the desktop:

- AVIF signalling (Kr/Kb, full range, PQ constants) survives a decode by libavif (VERIFIED, review).
- Mitchell resize: no negative samples after `hdr_gamut`; no dark rings at the Web size (review).
- Strehl's own encode costs nothing measurable: 94.9 to 95.4 ssimulacra2 against its uncoded rendition.
- No banding in 10-bit files; a dither before 8-bit gives no gain (88.6 against 88.8); the refused
  dither item stays refused (review). 10-bit PQ without dither: nil on these subjects (lane).
- YCbCr against identity coding: about 0.2 dE ITP, under one JND (lane). JPEG is 4:4:4 (lane).
- SDR sharpening near white: p95 hue change 1.1 to 1.7 OKLab x100 (lane); the owner sharpens only HDR.
- The HDR view against the HDR export: differ only where a channel exceeds the peak (lane).
- The ground stays black in every chain, Strehl's and the site's (both reviews).
- Not built, on evidence: a web ladder written by Strehl (SDR +1.9, not visible); the per-pixel HDR
  sharpening conversion (no closer to SDR than 0.009); the lane's sRGB-of-white sharpening coding (rings
  twice SDR's); a general switch of the view's order (rule 51); an export-size zoom stop (duplicates
  Export); fix tags per release (wallpaper); a gamut hatch (13 to 19 % of samples).
- Develop at 100 % is the engine's photograph (MEASURED on a real master, lane).
- `Need::Checking` is part of an unused enum, not a dropped promise (review).

## 5. Ideas not tested

Each with the test that would settle it.

Capture and light:

- An iterated reactive rung (a second reaction while the first still pins): replay verdicts; a planted
  clipped specular must fire the second step (part of Q8).
- The strip outside the camera's crop (about 1 % more width): decode a flat and a stack with the margin;
  check CFA phase, vignetting and response against the crop's edge.
- The filled blue rows at 8 s: the 0.59 factor on noise-only blocks or a defocused flat at 8 s (matters
  only with `STREHL_FILLED_SITES=noise`).
- The dark pattern at 8 s: night 11's 8 s darks give the P5 map's scale at the close-up's shutter.
- A stored axial-colour table per lens set-up: the close-up's offset field against the 11-29 and 12-10
  close-ups at the same focus.
- Plug power as a light meter: frame level against the plug at 1 Hz in C5's off-on series.
- A source polariser on a servo (after S2); direction channels and relighting (after S5).
- A flat field made by the rig: S3's bare-ground frames plus a defocused white card per aperture.
- Focus dither between passes: two passes at a half-step offset against one at the half step, rendered.
- An objective at the close-up (NA 0.14 at 2.8x): needs a rail; parked with tiling.
- Sixteen shots against moiré on butterfly scales at mid focus: look for moiré in the owner's butterfly
  masters first; only then one sixteen-shot group.
- A veil where there is one: a seta or the antenna across a sharp deeper surface at the close-up, its
  profile against the plane-by-plane panels (qh-shadow idea 4; the control for Q15's fix on hairs).

Engine and computation:

- A spatial ground key from distance to the in-focus silhouette (the depth map): the outline at +4
  stops, dim setae at T1, on the green scarab and the weevil.
- The local restoration design near glints: R3's reading 2 on a stack with glints 40 to 50 times the
  body.
- Depth-dependent restoration strength: delivered gain against distance to the nearest frame's focus.
- Edge-aware regularisation of a per-pixel depth for a warp: cracks under 2 % with silhouettes on setae.
- Aperture views of a whole full-body picture (a streamed sum, not a 12 GB volume), shown beside C7's
  pair.
- A matte from the aperture views' parallax: hair pixels cut on the harlequin.
- True measurements and a 3-D scale bar: a ball or stage micrometer stacked on the rig; needs um per
  lens unit (the Setup page's open item). The disc growth as a calibration of um a frame: a target of
  known depth.
- The 15 % parallax shortfall: views at u 0.9 and 0.5 on a tilted flat textured target.
- Depth-of-field re-rendering for separation: one picture shown to the owner.
- Seeing behind thin structures from a side view: a hair over a deeper surface at the close-up.
- A sharper gather kernel for the four-shot assembly: members 2 to 4 sit 0.2 to 0.6 photosite off the
  grid and are pulled by Catmull-Rom, whose transfer at 0.30 to 0.40 cycles/px is about 0.63 to 0.77 at
  phase 0.5 (DERIVED); Lanczos 3 is refused with the assembly today. Test: a windowed-sinc gather behind
  a switch, one group against today on in-focus tiles with glints clipped (known ground M118: +0.09 to
  0.11 dex end to end at 2.9 to 3.9 times the merge's time).
- A far-field term in the alignment census: in the full close-up's own census the in-focus map's first
  third reaches p90 3.67 px at span 8 against 3.28 for the ordinary map (from its log, not tied to a
  picture). Test: the two maps' placement residuals at depth seams, native crops across them.
- The swap experiment with a pinned warp map (one `STREHL_WARPMAP` sidecar for both renders), to sharpen
  qh-shadow's policy figures, which the review did not check.

Develop, export, desktop and site:

- "Soft spots" from the depth map's peak contrast: plant a blurred plane in a copy of a stack.
- Power-down ordering (camera off about 30 s before the verdict): time it on a replayed run; ask the
  owner.
- A/B of two renders at the same viewport (S1 U24).
- Codec loss in the Export preview for lossy presets: time one tile's encode-decode round trip.
- Exposure level on the phone page: one line from `exposure.problem`.
- An in-flight near-end reading after about 10 planes (Q26 part c), after the depth-map version has run.
- One gain-map AVIF per size for the site; an SDR or gain-map "Full resolution" download; 10-bit SDR
  sizes or libaom `tune=iq`; real browser rescale kernels at DPR 1 to 3; a larger file or tiles on deep
  lightbox zoom (past about 2.1x on a desktop it magnifies the 3200 px file); the HDR sizes on a real
  HDR screen.
- An "export again" count: a script over `projects.json` of exports older than D1, site lift and the
  ground-key seeding.
- The read-ahead stall in the owner's desktop on the butterfly (a test instance with copied settings and
  about 45 GB free).

## 6. Sessions that need the owner or the rig

In order; each says what it decides.

1. **The monitor, one minute (owner).** Read the AW3423DW's preset and colour space, or compare one JPEG
   in Strehl's Export preview and in Edge. Decides Q2 and whether past colour choices need a second
   look.
2. **The pairs, on the owner's HDR display (owner).** Q1's re-stacks before replacing files; Q3
   (threshold 0.009); Q4 (ladder capture); Q15 (the eye's veil, today against plane 47); Q18 (level
   kept); Q20 (odd curve, once built); Q21 (no disc, lifted); C7 (stereo at x1 and x2). Decides each
   default.
3. **S1, the light as it stands (owner, 15 min).** The lamp's step and aperture, each guide's distance,
   a survey at 0.7 of the distance. Decides Q10's light lever and how old the lamp is (Q9, C1).
4. **A close-up calibration pass after Q7's fix (rig).** Decides whether calibration finishes at 2.83x.
5. **The seam test (rig, about 2 x 45 min).** One 64-plane slab in two held chunks against one hold,
   lamp never cut. Decides Q11 and any stack across holds or nights.
6. **Step 34 at matched restoration (render first, then rig).** The self-aligned step-34 subset of night
   11 against step 17 with the restoration off or one pinned cutoff for both, judged at the antenna club
   (no capture needed); then a real step-34 capture. Decides Q10's step lever.
7. **An aperture compare at the close-up that judges f/11 (rig).** Decides the aperture at 2.83x (day 10
   judged f/8 over f/5.6; f/11 had one tile).
8. **Render pairs (no hands):** Q13's fix in the loop on the repeat set; a planted ripple band through
   the hand-over (Q8); Q16's stored cutoff on the close-up and two disjoint halves of one capture; a
   prototype of Q15's depth-aware treatment on the eye's edge, with hairs over deeper surfaces as the
   control. Decide those fixes.
9. **S3 stray light, S2 the sheen pair, S4 a colour target, S5 a second direction (owner, 15 to 20 min
   each).** Decide the ground's own light and glare, a sheen control, the colour matrix for this lamp,
   and direction channels.
10. **Firefox on an HDR Mac (owner's device).** Decides C14.
11. **A tilted-camera capture as ground truth (rig, later).** Decides whether C8's views are more than a
    warp on real data.

## 7. Corrections made during the round

Claims relayed or recorded and later overturned. Do not resurrect them.

- "The reactive highlight rung never fired in the owner's stacks because the PC was not checking": the
  four "not checking" stacks were agents' scripted rig runs; the owner's react stack (12-06) was checked
  and took no reaction because no check reached 64 pinned quads.
- "The reactive 1/8 s fired on 32 of 32 ladder planes on night 11" (rig record's "reactive 1/8 s"): it
  was the plan's fixed second rung (`shorter`); the journal has no `highlight_reaction` event. The
  owner's "reactive 1/200 s" is also the fixed `shorter` rung.
- "Views from inside the aperture are true second viewpoints, with no depth map": the parallax test
  reads the shear applied, not the lens; the products used a per-pixel depth; on smooth surfaces they
  are a depth-implicit warp.
- "Every render upsamples the whole picture by about 1.3 %": the coverage scale rides in the one gather
  resample (qh-code third pass, lane only).
- "Step 34 keeps 0.91 of the finest band, step 51 0.87": the subsets' own alignment and restoration, not
  the step; pinned, unrestored, step 34 keeps 0.999 / 0.987.
- "Moving the white level gives 0.09 stop more before a rung takes over": the hand-over completes at
  14796 raw, below 15360; the white level does not move it.
- "The heating hold is worth x1.18 at 2.83x": x1.10 for a running furnace, 0.55 at a start (n = 1). The
  first cut's scaled prediction (0.43) was refuted by measurement (0.85).
- "Per-group detail follows the lamp (r 0.76)": it follows time (focus drift); r -0.06 with the lamp.
- "The survey's limit is 360 s" (720 s plus warm-up for two shutters); "the cluster still measures the
  width" (it is never recognised).
- "1/125 s carries 0.63 % of ripple": 0.37 % at the 120 Hz line (one review), 1.13 % (another); Q8.
- "The close-up's ground specks are not the hot sites": they lie on the sites' radial trails (13.9 %
  against 1.1 %).
- "ISO 400 buys 0.005 stop": the statistic was each tile's brightest level; about a tenth of a stop in
  the darkest 1 to 5 %.
- "Member gains leave 0.007 % of colour after carry": 0.014 % (the sampled kernel passes twice as much).
- qh-raw's first drift reading (phase correlation locked on the fixed pattern): withdrawn.
- qh-atlas first pass's "share of blocks over 1 %" as a zipper measure: fooled by fine structure.
- "A magenta or blue halo from axial colour" (qh-atlas-07): the indicator reads 1.23 on a neutral blur;
  where tested the halo is a lateral residual.
- "The fold stalls on reactive-highlight captures": a correlation; the trigger is the read-ahead budget.
- "The Web export gets 0.73 to 0.75 of SDR's sharpening": 0.79 to 0.81 on whole pictures with the
  owner's recipes; the lane's coding switch is the wrong fix.
- "The zoomed-out view shows six times the sparkle": 4.7 times in SDR (2.8 order, 1.7 filter), 1.5 in
  HDR.
- "Ladder cores take the rung's value": cores and a 2-photosite ring; the cores sit above the export
  peak.
- "The ground key's collar costs 8 % of the edge light": that is the pedestal; the dragonfly was
  measured with a key the owner did not use.
- "The glint cap never binds because the tap reads member 1": the tap reads the fold's fused energies;
  the cap holds with a 0.76 margin.
- "The blue cutoff moves blue's band power under 1 %": up to 8.6 % on the moth; still not visible.
- "Noise past the cutoff is today's noise doubled": it is made by the squaring; a kernel stopband would
  not remove it.
- "No known ground for the square-root level": S2 A16 and qh-ground row 238.
- "The gate holds only classes with no signal above 0.15": faint tiles hold S/N 0.88 per half-stack.
- "6 of 8 renders carry a Look": old builds; the owner's two newest renders give 0.
- "Five owner runs ran past an end": all five were rig or test runs at the close-up.
- "The clip mask shows a box mean (kept 48 %)": it point-samples; 80 to 90 % of small spots never shown.
- "The owner's subjects have at most one group over 2 %": the harlequin has 10.
- "Rec.2020 keeps them; this display cannot show them": false on this PC.
- "The site's HDR loss is two stages of similar weight": the encoder rate dominates at the large size.
- "Phones see 67 against 94, 12 % of light lost": the moth only; the "94" was a rendition no page
  delivers.
- "The Web file is what the site receives" (qh-ux review): the site builds from the full-size export.
- "The aperture views agree 82 to 96 % with the disc": that checks the implementation, not the physics.
- "Averaging six groups per plane through today's engine gives up green fine detail (0.35 to 0.43 of
  two)" (qh-compute review): real only on a defocused bright field that does not move with the specimen;
  on in-focus tiles six keep 0.99 to 1.02 of two.
- "Glints fooled the averaging measure" (qh-shadow): refuted; leaving glints out lowers that figure
  (0.46 / 0.42).
- "The averaging result may be the most important lead of the night" (the coordinator to the owner,
  about 05:35): closed as above.
- "The whole stack keeps 0.91 to 0.97 of its best group" (qh-shadow): not settled (too few tiles); C15.
- "No veil past the edge's 4 to 8 px at the close-up's depth step" (qh-shadow test 3): refuted; its
  baseline sat inside the glow (Q15).
- "The self-aligned step-34 subset softened the antenna club through its own alignment" (qh-capture
  third pass, and this log's first version): alignment cleared; the gap is the per-render restoration
  fit (Q16).
- "A fall-back plane keeps 0.92 / 0.84 of its neighbour" (qh-shadow): 0.68 to 0.87; and a three-member
  assembly is not the fix (Q13).
- "The 15 to 18 % parallax shortfall is the pupil's edge": it moves with the kernel and the estimator;
  the hypothesis is not needed.

## 8. Faults in candidate 19 and in the test set-up

Candidate 19:

- The close-up calibration survey cannot finish (Q7): the cluster never counts, the 45-unit default
  width, the frame count not fitted, a 720 s limit the plan already knows it will exceed.
- The latent read-ahead deadlock (Q12): out of reach at the desktop's 3072 MB, with little margin.
- "Range covers the subject" reads the painted rail (Q26); "Stacked X" and the Stack mark read Fine with
  Looks (Q23); the restoration row reads Fine over its noise budget (Q25); Export cannot proof HDR
  presets (Q22); the Library's "To check" counts only failed renders (Q23).
- "Offsets unmeasurable" names a lamp-dip refusal wrongly, so no retake follows (Q13).
- The restoration fits its cutoff afresh in every render; renders of one capture restore the finest band
  15 to 25 % differently, and a failed fit borrows another magnification's cutoff (Q16).
- Cosmetic: the Stack station's "100 %" is one pixel per logical point, not per screen pixel
  (`app-station-stack.rs` 386-407; no effect at this PC's 96 dpi); the rail's START and END labels drawn
  over each other at 61,000; the host's "256 RAWs on PC" against 512 files written (which count it is:
  UNVERIFIED).
- Not a defect shown: the butterfly with the desktop's own resources (32 workers, default decode and
  read-ahead) reached 45.4 GB private and 3.7 GB available in 59 s and was stopped by the round's
  watchdog; whether the owner's desktop completes it was not tested.

The test set-up:

- An offscreen screenshot instance took a hold request: the host gives a hold to the longest-connected
  desktop that called within 15 s (`crates/strehl-capture/src/hold.rs` `Holds::desktop_for`, VERIFIED);
  the instance had exited, the request failed as "desktop lost", the heating never changed. Rule: no new
  desktop asks for a hold within 15 s of another instance's last call.
- Managed power lit the lamp for every run of the first dark set (those "darks" are lit repeats, kept
  and marked); the next dark set left the lamp's plug cut, so the first close-up pass found nothing in
  focus. The rig scripts now switch managed power off for darks and put the plug back.
- The round's lean read-ahead (512 MB) is what exposed Q12; the brief's 1024 MB was not tried.
- The qh-shadow reviewer's PowerShell variable clash briefly created seven folders of hard links in the
  main checkout; they were moved to scratch within minutes, the checkout's status is as before and no
  capture file was touched (its record). A reminder to build scratch paths in full.
- An offscreen screenshot of the plan view cut off the cap line (the panel's visible part ends above
  it); the line was read through the control interface instead (pass).

## 9. Open questions for the owner

One word each, with the recommended default.

- **Restack?** Re-stack and export again the published pictures, looking before replacing (Q1). Default:
  yes.
- **Manage?** Turn on automatic colour management for the monitor (Q2). Default: yes, after the
  one-minute check.
- **Threshold?** Web preset threshold 0.009 (Q3). Default: yes, after the pair.
- **Ladder?** Publish the green-gold scarab from its ladder capture (Q4). Default: yes.
- **Both?** Web preset as "Both in one file" for files shared by hand (Q5). Default: yes.
- **Speed?** Web preset at speed 6 (Q6). Default: yes.
- **Lamp?** Never cut the lamp inside a session, and turn on the calibration's lamp check (Q9). Default:
  yes.
- **Step?** Step 34 at the close-up (Q10). Default: not yet; light first, then the two conditions.
- **Chunks?** Spread a close-up over holds (Q11). Default: not before the seam test.
- **Veil?** Prototype a depth-aware treatment of the eye's veil, keeping hairs (Q15). Default: yes,
  behind a default-off switch.
- **Pin?** Use a stored restoration cutoff when the render's own fit fails its screen (Q16). Default:
  yes, behind a switch, after the halves test.
- **Guided?** The guided colour filter (Q14), a trade of edge colour for colour noise. Default: no until
  the noise-model version and a pair.
- **Level?** Take back the restoration's added light (Q18). Default: no; it reads as glitter.
- **Collar?** Remove the ground key's disc (Q21). Default: no; invisible at normal brightness.
- **Mark?** A dated "engine changed since" line on older pictures (Q29). Default: yes, the dated fact
  only.
- **Phone?** Do you watch long captures from the phone (Q30)? Default: assume the desktop.
- **Site?** Linear resize and crf 16 for the site's HDR sizes, and merge the SDR branch (Q31, Q32).
  Default: yes.
- **Stereo?** A stereo pair at the lens's scale or twice it (C7). Default: look at twice first.

## 10. Records

Branches are pushed to the public remote as `frontier-impl/<lane>`. Heads read with `git rev-parse
--short impl/<name>` again at about 07:35 on 2026-12-18 (only the two qh-shadow branches had moved).
Records are on this branch under `experiments/quality-hunt-2026-12-18/`.

| Lane or review | Branch | Head | Record |
| --- | --- | --- | --- |
| Brief | main | f7079ec1a | [README.md](../../experiments/quality-hunt-2026-12-18/README.md) |
| Known ground | `impl/qh-ground` | 5e434d258 | [qh-ground.md](../../experiments/quality-hunt-2026-12-18/qh-ground.md) |
| Atlas | `impl/qh-atlas` | bbd9f8ffa | [qh-atlas.md](../../experiments/quality-hunt-2026-12-18/qh-atlas.md) |
| Review of atlas | `impl/qh-review-atlas` | b7fa7a7bc | [reviews/qh-atlas.md](../../experiments/quality-hunt-2026-12-18/reviews/qh-atlas.md) |
| RAWs | `impl/qh-raw` | aafb59bad | [qh-raw.md](../../experiments/quality-hunt-2026-12-18/qh-raw.md) |
| Review of RAWs | `impl/qh-review-raw` | 5ad8e0c77 | [reviews/qh-raw.md](../../experiments/quality-hunt-2026-12-18/reviews/qh-raw.md) |
| Code | `impl/qh-code` | 1a57b0bde | [qh-code.md](../../experiments/quality-hunt-2026-12-18/qh-code.md) |
| Review of code (two looks; third pass not reviewed) | `impl/qh-review-code` | 5c4ef91d8 | [reviews/qh-code.md](../../experiments/quality-hunt-2026-12-18/reviews/qh-code.md) |
| Export and site | `impl/qh-export` | e1a2c15dc | [qh-export.md](../../experiments/quality-hunt-2026-12-18/qh-export.md) |
| Review of export | `impl/qh-review-export` | 4ca1e3895 | [reviews/qh-export.md](../../experiments/quality-hunt-2026-12-18/reviews/qh-export.md) |
| Computation | `impl/qh-compute` | b26f5b6cc | [qh-compute.md](../../experiments/quality-hunt-2026-12-18/qh-compute.md) |
| Review of computation | `impl/qh-review-compute` | bad988424 | [reviews/qh-compute.md](../../experiments/quality-hunt-2026-12-18/reviews/qh-compute.md) |
| Capture | `impl/qh-capture` | 6010b3569 | [qh-capture.md](../../experiments/quality-hunt-2026-12-18/qh-capture.md) |
| Review of capture (three looks) | `impl/qh-review-capture` | 49fb31238 | [reviews/qh-capture.md](../../experiments/quality-hunt-2026-12-18/reviews/qh-capture.md) |
| Desktop guidance | `impl/qh-ux` | 9430fc233 | [qh-ux.md](../../experiments/quality-hunt-2026-12-18/qh-ux.md) |
| Review of desktop (two looks) | `impl/qh-review-ux` | 03006e1a5 | [reviews/qh-ux.md](../../experiments/quality-hunt-2026-12-18/reviews/qh-ux.md) |
| Depth products | `impl/qh-depth` | 31c279efe | [qh-depth.md](../../experiments/quality-hunt-2026-12-18/qh-depth.md) |
| Review of depth | `impl/qh-review-depth` | e7ca59543 | [reviews/qh-depth.md](../../experiments/quality-hunt-2026-12-18/reviews/qh-depth.md) |
| Rig night 11 | `impl/rig-night11` | 338cd8535 | [rig-night11.md](../../experiments/quality-hunt-2026-12-18/rig-night11.md) |
| The close-up's open computation tests | `impl/qh-shadow` | cfa6b28fd | [qh-shadow.md](../../experiments/quality-hunt-2026-12-18/qh-shadow.md) |
| Review of the close-up tests | `impl/qh-review-shadow` | 7521e8964 | [reviews/qh-shadow.md](../../experiments/quality-hunt-2026-12-18/reviews/qh-shadow.md) |
| This log | `impl/qh-log` | see its last commit | this file; [INDEX.md](../../experiments/quality-hunt-2026-12-18/INDEX.md) |

Prototypes and tests in product code stay on their branches (none is merged):

- `impl/qh-code` 1a57b0bde: ignored failing-input tests in `crates/strehl-edit/src/qh-code-tests.rs` and
  `colour-carry.rs`; the default-off `STREHL_GLINT_LAYER_SCALE_LOG2` in `glint-layer.rs` (C10).
- `impl/qh-review-code` 5c4ef91d8: the review harness `crates/strehl-edit/src/qh-review-code-tests.rs`.
- `impl/qh-review-raw` 5ad8e0c77: `qhr_gain_fallback` in `crates/strehl-cli/src/pixel-shift-offsets.rs`
  (Q13).
- `impl/qh-export` e1a2c15dc (and its review): `crates/strehl-edit/examples/qh-export-probe.rs`.
- `impl/qh-shadow` cfa6b28fd (and its review's branch, 7521e8964, which carries it): the default-off
  experiment switch `STREHL_RESTORE_DOMAIN` (`root` today, `linear` the closed arm) in
  `crates/strehl-cli/src/merge_cmd/optical-restore.rs`.
- `impl/rig-night11` 338cd8535: the night's rig scripts under
  `experiments/frontier-impl-2026-12-10/rig-night/`.

## 11. Found during the quality fixes of 2026-12-18

Added on 2026-12-19 by lane `qf-records` from the round's records, in this log's form. Paths in code
spans here are relative to `experiments/quality-fixes-2026-12-18/` unless they begin with `crates/` or
`experiments/`. "PC only" means the desktop or the engine; "Pi payload" means the camera host's
programs change. Nothing here is built unless the entry says so.

### 11.1 Fixed or answered in the round

#### Q34: the calibration's aperture comparison flipped at the close-up and wrote its pick to the host

- Status: **fixed in candidate 20** (lane `qf-apcompare`), not installed.
- What was seen: on rig day 12 part 1 three passes read f/8 x1.14 over f/5.6, then f/5.6 x1.17 over
  f/8, then a tie broken for f/5.6; passes 2 and 3 restated the width to f/5.6 (109 and 110 units, step
  15) beside a summary that said 116 and 118, step 16, and left f/5.6 in the host's plan.
- Evidence: MEASURED on the rig (`rig-day12.md` section 6, items 1 and 4); cause VERIFIED by reading
  (`qf-apcompare.md` section 1): nine sparse frames an arm with a free ring width, a tie broken for the
  widest aperture, words that did not follow the rule, an error blind to the sampling.
- Fix built: 17 RAWs an arm, a frame jackknife in the error, the standing aperture kept within the
  error, words that follow the rule. On the rig (part 3) and again in part 4 every pass kept f/8 and the
  readout, the summary and the Plan row agreed (MEASURED); 337 replays never chose f/5.6 or f/11 on real
  frames (`reviews/qf-apcompare.md`).
- Needs: PC only (no Pi payload, `qf-apcompare.md`).
- Open: the reading drifts 7 to 9 % across captures 35 to 60 minutes apart, inside the 10 % floor, and
  the error does not carry drift; the reference's control passes on nonsense when its own error is huge
  (`reviews/qf-apcompare.md` section 12).

#### Q35: which aperture at the close-up

- Status: **answered; no code.** f/8 stays the standing aperture.
- What was seen: rig day 12 part 2 shot one slab of the weevil at f/5.6, f/6.3, f/7.1, f/8 and f/11 at
  equal light, two rounds in mirrored order (330 single RAWs; `rig-day12.md` part 2).
- Evidence: MEASURED (`aperture-closeup.md`, "The answer"; `reviews/qf-aperture.md`, "The answer" and
  part 3). In the frames f/7.1 carries more fine detail than f/8 (1.19 and 1.48 at 0.25 and 0.30
  cycles/px); in a finished single-shot picture it is equal (+3 to 20 % in the fine bands with the
  restoration off, 3 % behind in the middle bands, invisible at native and Web size). f/5.6 and f/6.3
  lose 10 to 18 % of the middle bands, and f/5.6 keeps the loss in the finished picture (0.80 to 0.88
  of f/8, restoration off), visibly softer on the glints and scale edges (ARGUED, the reviewer's eye).
  f/11 is plainly softer.
- Proposed fix: none. A four-shot night pair (f/8 against f/7.1) only to learn whether f/7.1's smaller
  restoration lift is worth having; low priority (`reviews/qf-aperture.md` part 3).
- Needs: nothing; the optional pair needs a rig night.

### 11.2 Open

#### Q36: after a calibration the camera, and a lamp on managed power, stay on with no time limit

- What was seen: by the code, after a calibration (finished, failed or stopped) with nobody at the
  desk, the camera and, with managed power, the lamp stay on until something else cuts them: the
  owner's Shut down camera, a clean host exit, the end of the next stack with managed power, or a
  fault.
- Evidence: VERIFIED by reading (`reviews/qf-survey.md` section 5: the survey is sent with
  `keep_power_on`; neither the host nor the desktop has an idle power-down); `qf-survey.md` section 7.
  The architect left it to the owner; nothing was built (`reviews/qf-survey.md` section 12).
- Proposed fix: an idle switch-off: camera and managed lamp off after a set idle time once no capture,
  survey or plan is running, also when no desktop is connected. ARGUED.
- Size: small to medium (a timer, its words, and its tests on every end of a pass).
- Needs: a Pi payload change for the case of a closed desktop; a desktop-only timer cannot cover it.

#### Q37: a finished calibration pass writes its plan and aperture to the host without Accept

- What was seen: after rig day 12 part 1's pass 3 the host held the pass's Start and End with both
  marks set, its step, its ladder and f/5.6, although no Accept was pressed; each later rig part with a
  desktop had to send the owner's plan back (`rig-day12.md` section 6 item 4, section 10; part 3's
  "Host after the pass" row).
- Evidence: MEASURED on the rig.
- Proposed fix: keep a pass's result in the desktop until Accept, and send the plan, marks and aperture
  only then. ARGUED.
- Size: small. Needs: PC only (`plan_fill` is in `crates/strehl-ui/src/capture-measure.rs`).

#### Q38: every calibration pass asks the host for a heating hold

- What was seen: each pass sends a stand request whenever the host has an enabled hold that can stand,
  whatever the desktop's own holds; there is no switch against it. With no desktop that runs the hold
  connected, the host failed each request at once (rig day 12, no alert, nothing run). With a desktop
  that runs it connected, a pass's request was held and the program ran (rig night 11, A2).
- Evidence: VERIFIED by reading and MEASURED on the rig (`rig-day12.md` section 3;
  `experiments/quality-hunt-2026-12-18/rig-night11.md` part 1, A1 and A2;
  `crates/strehl-ui/src/capture-pass-requests.rs` `stand_for_pass`). That it would switch the heating
  from a test desktop while the owner's desktop is open is ARGUED from these.
- Proposed fix: a pass asks for a stand only when the desktop that runs the pass also runs an enabled
  hold program, so a test instance with none never asks. ARGUED; no new setting.
- Size: small. Needs: PC only.

#### Q39: the lens memory is stored under one position bin and looked up under another

- What was seen: a pass records its width in the 2,000-unit bin of its busiest position and looks it up
  in the bin of its sweep seed; a pass started where the previous one started missed the remembered
  width and seeded from the sweep again (rig day 12, pass 2).
- Evidence: MEASURED on the rig and VERIFIED by reading (`rig-day12.md` section 5, pass 2, and section 6
  item 2); the behaviour dates from `1cf40c51f`.
- Proposed fix: look the memory up after the sweep, at its busiest position's bin, the bin it is
  written to. ARGUED.
- Size: small. Needs: PC only.

#### Q40: the busiest position moves between passes, and the remembered width with it

- What was seen: the sweep's busiest position flips between the antenna club (about 56,600) and the
  body (about 60,100) from pass to pass, so the cluster reads different parts of the subject: 116 to 118
  units at the club, 120 at the body (part 1); in part 4 pass 3 planned from 108.6 and read 118.9
  because it moved to the body.
- Evidence: MEASURED (`rig-day12.md` section 6 item 3, part 4 "Verdict" and its table). Across the rig's
  passes the width repeats to about 5 % without a heating hold (part 1 -3.4 % and -2.1 %; part 4 -2.2 %
  and +7.1 % with the move).
- Proposed fix: remember a smoothed width per bin (for example the median of its last readings) rather
  than the last one, and prefer the previous busiest position when two are close. ARGUED; an idea.
- Size: small. Needs: PC only.

#### Q41: one missing cluster frame can split the survey's cluster

- What was seen: in a sweep of 1,182 plans with one cluster frame removed in turn (50,508 cases), the
  cluster was always found, but in 246 cases (0.5 %) the missing frame beside a grid pair left a triple
  gap that split it; on the real journals the worst place costs 15 to 18 frames.
- Evidence: MEASURED by the review's port (`reviews/qf-survey.md` section 15, item 1). The reader then
  keeps the larger piece, and a piece too short falls back and is held: the cost is precision, not a
  coarser step.
- Proposed fix: bridge one missing frame (grow the run by up to three median gaps). Not built: a choice
  for the architect.
- Size: small. Needs: PC only (`dense_run` in `crates/strehl-cli/src/survey-cmd.rs`).

#### Q42: Stop before the host has named a survey was not reached on the rig

- What was seen: on rig day 12 part 3 the host named the survey before the desktop's first look, so the
  unnamed path (`stop_unnamed`) was not exercised; a Stop before the first RAW stopped it with 0 RAWs.
- Evidence: MEASURED (`rig-day12.md` part 3, "Stop on the real host"); the path is covered by unit tests
  only (`reviews/qf-survey.md` section 13).
- Proposed fix: a test that holds the host before it names the run (a stand-in host, or a rig run while
  the host waits for upload room), then Stop. No product change.
- Size: small. Needs: nothing in the payload.

#### Q43: closing the desktop while it watches can leave a survey running on the host

- What was seen: if the desktop is closed during a survey, or while it watches an unnamed one, nothing
  can be sent, and the survey runs to its end on the host with nobody reading it.
- Evidence: VERIFIED by reading (`reviews/qf-survey.md` section 4 table, "Desktop closed", and section
  13, "Desktop closed during the watch").
- Proposed fix: a Stop by request id that the desktop sends as it closes, or a host rule that stops a
  survey whose requesting desktop has gone. ARGUED.
- Size: small to medium. Needs: a Pi payload change (the review: "a Pi change, not built").

#### Q44: small faults seen on the rig nights

- What was seen: (a) an offscreen screenshot instance counts as a desktop for holds, and the host gives a
  hold request to the longest-connected desktop that called within 15 s; (b) the host's line "64 planes
  / 256 RAWs on PC" against 512 RAWs written; (c) the rail's START and END labels drawn over each other
  at 61,000. All three are also in section 8 above, from rig night 11.
- Evidence: (a) VERIFIED by reading and MEASURED
  (`experiments/quality-hunt-2026-12-18/rig-night11.md` part 1, A1's cause;
  `crates/strehl-capture/src/hold.rs` `Holds::desktop_for`); (b) MEASURED, which count it is
  UNVERIFIED (part 4 of that record; the line is formed in `crates/strehl-capture/src/worker.rs`); (c)
  seen in a screenshot (part 4 of that record).
- Proposed fix: (a) an offscreen or screenshot instance does not announce itself as a hold desktop;
  (b) the line counts files written, or says what it counts; (c) lay the labels out apart. ARGUED.
- Size: small each. Needs: (a) and (c) PC only; (b) a Pi payload change.

#### Q45: two older hangs outside the read-ahead shelf

- What was seen: (a) a panic on the fold's own thread inside the scope skips `ahead.stop()` and
  `clear`, and the scope then waits for decoders that wait for room in the decode window forever; (b) a
  reader that panics while a file is `Reading` leaves a decode waiting on it.
- Evidence: VERIFIED by reading (`reviews/qf-preload.md` section 2, last item). Neither is reachable from
  a decode error; both predate the round and are unchanged by it.
- Proposed fix: a guard that runs `stop` and `clear` on unwind, and a reader that marks its file failed
  when it panics. ARGUED.
- Size: small. Needs: PC only (the host's programs did not change when `preload.rs` did:
  `integration.md` section 1).
- Outcome, 2026-12-21: **both hangs fixed** in candidate 23 (`6bd8cc821`, installed), with the review's
  change: the unwind guard also ends the highlight pass. Shown by tests that fail without the fix
  (MEASURED); a planted panic in a real render was not tried.

#### Q46: a gain term for the highlight companion groups

- What was seen: highlight fusion registers a companion against the base after capping both at 0.6 of
  full scale, with no gain term; with the gain term on, one ladder rung (plane 57, frames 453 to 456, no
  change of light) was read a whole photosite off and assembled on a thin witness where the rebuild was
  the safer handling (doubtful).
- Evidence: ARGUED from the code for the companion (`reviews/qf-gate.md` section 9); MEASURED for the
  rung (`reviews/qf-gate.md`, "Follow-up", item 2). The root decided no gain term for the companion in
  this round.
- Proposed fix: a measured trial on a ladder stack: a gain term in the companion's fit that leaves
  capped positions out of its sums, counting fall-backs and shifts in both arms; and for rungs like
  plane 57, the local test on a thin witness, or the rebuild. Known limit kept: dim groups at the
  structure limit (set F).
- Size: medium. Needs: PC only.

#### Q47: what the steady restoration cutoff would need before it could go on

- What was seen: the steady cutoff (Q16) picks a better cutoff at the close-up but restores harder than
  today and writes stacks with no screened fit in their band unrestored.
- Evidence: MEASURED and ARGUED (`reviews/qf-cutoff.md`, "What would have to be true to turn it on").
  Needed: the cutoff shown nearer the truth on a second subject; the owner's strength kept (or his word
  on a pair); a better outcome than unrestored; the CPU-fold identity on a four-shot stack; a test for
  the short-stack guard.
- Proposed fix (the review's rule, behind its own switch): never borrow across focus bands and never
  read an unscreened record; never let a channel that fails its own test lift the joint fit; hold
  today's strength, so a better cutoff moves where the lift ends, not how much there is; where nothing
  stands, scale a screened fit of the same lens at another aperture by the f-number ratio. ARGUED.
- Size: medium. Needs: PC only.

#### Q48: the four-shot CPU fold does not fit here at the product's limits; the smoothness control fails

- What was seen: (a) at the product's own limits the four-shot CPU fold and the ladder's first render
  took available memory under the watchdog's line on this PC (about 32 GB available when idle); the
  integration ran them at lean limits (read-ahead 512 MiB, 3 decoders, 1 pyramid worker), which give
  the same bytes, and `qf-gate` with its review, `qf-preload`, `qf-cutoff` and `qf-veil` could not
  run a four-shot CPU fold under the round's 10 GB stop; (b) in the desktop's smoothness cells the
  pair of candidate 19 against itself failed in every one of four runs, by up to 5 ms at p99, more
  than any candidate 20 pair.
- Evidence: MEASURED (`integration.md` section 11, "The identity proofs, first", "The desktop" and
  "Incomplete and owed"; section 15; `qf-veil.md`: six CPU-fold attempts stopped at 25.6 to 27.4 GB
  held).
- Proposed fix: (a) measure the CPU fold's peak at the product's limits and let it choose lean limits
  from the memory available (same bytes); (b) set the smoothness limits from the same-against-same
  spread, or take more runs per cell. ARGUED.
- Size: (a) medium, (b) small. Needs: PC only.

### 11.3 Found later on 2026-12-19 (the install, the re-stack and its review)

Paths in code spans are relative to `experiments/quality-fixes-2026-12-18/`, as above.

#### Q49: green speckle beside a fused specular stripe (the green-gold scarab's ladder capture)

- What was seen: a band of bright green points along the edge of the specular stripe, 70 to 150 px from
  it, plainly visible at T1, in the ladder capture's master with candidate 19 and candidate 20 alike;
  the 12-05 capture of the same subject shows about a twelfth as much.
- Evidence: MEASURED (`reviews/qf-restack.md` section 3; `qf-restack.md`, "What improved"). 171 points
  per 10 000 pixels at the band edge, 66 with highlight fusion off, 104 with the restoration off, 371
  with the input-range hull clamp off; the glint layer, the shift fallback and the ensemble gate leave it
  bit for bit. No site at the band edge is fused in any of 1,084 frames: fused light reaches it through
  the fold. Where in the fold: the pyramid's reconstruction beside a stripe at 40 times white, with the
  clamp deciding what is left (ARGUED; the per-band winners were not read).
- Proposed fix (the review's, ARGUED, not built): keep the fused excess out of the pyramid: fold each
  fused sample cut at a small multiple of the base pin and add the excess back at the fused sites after
  the collapse, as the glint layer already carries glints round the restoration. Controls first: the
  12-05 capture unchanged, the ladder's violet-patch gain kept.
- Size: medium (the fused values enter the fold on the device). Needs: PC only. Lane `qf-fusion` works
  on it.
- Outcome (lane `qf-fusion` and its review, 2026-12-19): **mechanism corrected; no repair.** The lane
  traced the speckle to coarse bands that do not cancel beside the stripe. The review refuted that as
  what fusion adds and showed the cause: the input-range clamp half engaged. Every arm gives the speckle
  when its reconstruction sits just under the per-pixel floor over the frames, and none when it is far
  under; fusion only moves where the reconstruction sits (MEASURED, what-if on the finish dumps). The
  lane's knee (`STREHL_HIGHLIGHT_FOLD_KNEE=4`) is a mask with costs, and averaging the coarse bands is not
  a repair either (MEASURED). Not merged. Common ground with Q50: Q59. Records:
  [qf-fusion.md](../../experiments/quality-fixes-2026-12-18/qf-fusion.md),
  [reviews/qf-fusion.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-fusion.md) section A.
- Outcome, depth window (2026-12-19): with only the planes near the band's focus (+-5 to +-10 of 135)
  the reconstruction no longer falls under the frames' floor, the clamp stops acting and the speckle band
  is gone (MEASURED, the fusion review's global windows). Lane `qf-depthwin`'s per-place window removed
  it too (its line 1, MEASURED by the author, not reviewed) but brought back the pink patch (line 3).
  Parked with Q15.

#### Q50: a multicoloured cluster inside a fused glint (the dragonfly)

- What was seen: at about (5765, 2750) the re-stacked dragonfly has red, magenta, blue and yellow pixels
  in blocks of two or three, about 10 x 12 px, inside a glint the published file draws as a white blob.
- Evidence: MEASURED (`reviews/qf-restack.md` section 2, "The dragonfly's multicoloured cluster";
  `crops/dfly-colour-cluster-*`). It is in the master. The highlight frames hold a near-white glint
  there, no sample pinned in any of 304. Highlight fusion off removes it; the refused groups not
  rebuilt, the witness's member offsets, the glint layer off and the restoration off leave it. Which part
  of the fusion makes it is UNVERIFIED (a companion borrowed from another plane, or the placement of a
  three-pixel glint's colours).
- Proposed fix: none yet; find the fusion step first. Lane `qf-fusion` works on it.
- Size: unknown until the step is found. Needs: PC only.
- Outcome (lane `qf-fusion` and its review, 2026-12-19): **mechanism found, no repair; a heal spot is
  the by-hand route.** In the RAWs the glint's colour changes with focus (optical: axial colour or the
  specular angle; no member holds the cluster's colours), and the fold makes the cluster where fine
  coefficients from frames at different focus are summed (MEASURED). No narrow repair was found: an
  offline prototype of wider chroma smoothing in fused glints was unsafe in both its forms
  (MEASURED). By hand: one Develop heal (a tight ellipse, source 22 px right) removes the colour and
  leaves a smooth oval seen at three times, hard to see at real size; nothing outside the spot
  changes (MEASURED, in scratch); kept
  as `qf-restack/tables/dfly-dust-spot-heal.json` for the owner's word. Records:
  [reviews/qf-fusion.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-fusion.md) section D,
  [qf-restack.md](../../experiments/quality-fixes-2026-12-18/qf-restack.md) "A dust spot on the
  dragonfly's cluster".
- Outcome, depth window (2026-12-19): a global window of +-5 planes about the glint's focus took the
  cluster from 1.53 to 0.28 (MEASURED, the fusion review). The per-place window only reduced it, to 0.63
  (its line 4 failed; MEASURED by the author, not reviewed). In the owner's library the dragonfly was
  replaced with the heal spot instead (Q1).

#### Q51: red dots near the dragonfly's glint glow (unverified)

- What was seen: five dim red dots at the lower edge of the brightest glint's glow in the re-stacked
  dragonfly, where the published file had blue and green ones; one is reddish in the published file too.
- Evidence: UNVERIFIED (`reviews/qf-restack.md` section 4, "The red dots"). No frame pins any colour
  there; the reddest quad near each dot is 1.3 to 2.3 times redder than its surround in all four members,
  but ten places chosen at random read 1.2 to 3.4, one a genuinely red quad: the RAW test cannot tell
  these dots from the wing's own warm specks. They are not clipping artefacts.
- Proposed fix: none; a finer test only if the owner sees them.
- Size: small to look. Needs: nothing yet.

#### Q52: `strehl align` makes only the ordinary map, silently

- What was seen: `strehl align <capture> --out` solves only the ordinary map even with
  `STREHL_ALIGN_TILES=infocus` set, and says nothing; a render solves both and keeps the in-focus map by
  its census. A render given the `align` map through `STREHL_WARPMAP` therefore differs from the
  render's own (the ladder: `f500cc48...` against `6816d8d2...`).
- Evidence: MEASURED and VERIFIED (`qf-restack.md`, "Alignment isolation"; `reviews/qf-restack.md`
  section 5: `run_with_frames` in `align_cmd.rs` never calls the in-focus solve; with `STREHL_WARPMAP`
  naming the render's own in-focus map, two masters were reproduced bit for bit).
- Proposed fix: `align` runs the in-focus solve when asked (or refuses the variable); until then the
  rule for agents: `STREHL_WARPMAP` isolates a render only when it names the map the render would solve.
  Check with `grep ^strategy <map>` (`S4-infocus-information-v1` wanted), or take the map from a first
  render's private `STREHL_CACHE_DIR`.
- Size: small. Needs: PC only.
- Outcome, 2026-12-21: **fixed when asked by name** in candidate 23 (`6bd8cc821`, installed):
  `strehl align` makes the in-focus map when `STREHL_ALIGN_TILES` is set to an on value. Unset, it makes
  the ordinary map as before.

#### Q53: no Web size or artist tags from the command line; only the desktop seeds the ground key

- What was seen: the re-stack could not make Web-size files (no resize or output sharpening on the
  command line), the fresh files lack the artist and copyright tags, and the green-gold scarab's ground
  stays unkeyed, because only the desktop's Develop seeds the ground key when a photograph opens.
- Evidence: VERIFIED by reading (`qf-restack.md`, "The ground key" and "Not done, and why":
  `seed_ground_key` in `crates/strehl-ui/src/edit-workspace.rs` is called only from the desktop's loader;
  `develop_cmd.rs` exports the recipe as saved).
- Proposed fix: give `strehl-cli develop` the export's resize, output sharpening and tags, and a
  `--seed-ground-key` that calls the same function, so an agent can finish a picture as the desktop
  does. ARGUED. Meanwhile the owner opens the four unkeyed pictures in Develop and exports from there.
- Size: small to medium. Needs: PC only.
- Outcome, 2026-12-20: **built; reviewed FIT FOR THE NEXT CANDIDATE at `fb8c0703b`.** `strehl develop`
  takes the export's resize, output sharpening, tags and the seeded ground key; it gives four published
  files byte for byte with their presets and is identical to main without the new options (MEASURED by
  the review). It stops when a dots or Relief file sits beside the recipe and neither `--side-files` nor
  `--without-side-files` is given. Limit: not for a photograph with a coverage mask or a gain-map mark.
  The violet place on the green-gold scarab was a stage zero: seen at native
  size and barely at Web size; the heal trades a coloured fleck for a pale disc (ARGUED by the
  reviewer's eye). The lane's record and code come to main with the next candidate
  (`experiments/quality-fixes-2026-12-18/qf-clidevelop.md`). Review:
  [reviews/qf-clidevelop.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-clidevelop.md).
- Outcome, 2026-12-21: **on main and installed** with candidate 23 (`6bd8cc821`,
  `desktop-86ea3d4578ae6eba`). The command line's Web and HDR exports of the green-gold scarab are
  byte-equal to the candidate desktop's (MEASURED). Record:
  [qf-clidevelop.md](../../experiments/quality-fixes-2026-12-18/qf-clidevelop.md).

#### Q54: a receiver started from an agent's tool sits inside that tool's job object

- What was seen: during the install the receiver started from the install agent's PowerShell tool ran
  inside that tool's job object (`IsProcessInJob` true) and held the tool's call open; the end of the
  job could have taken the owner's receiver with it.
- Evidence: MEASURED (`install-candidate-20-record.md`, "Differences from the steps"). It was stopped by
  its id and started again from a shell outside any job (`IsProcessInJob` false).
- Proposed fix: the install steps start the receiver outside the agent's job (as that record did) and
  check `IsProcessInJob` after the start; or the start script detaches the receiver itself. ARGUED.
- Size: small. Needs: PC only (steps or the start script).

#### Q55: a disconnected host takes no plan, so restoring the plan after a restart powers the camera

- What was seen: after the key renewal's service restart the host held an empty plan; a disconnected
  host takes no settings, so putting the owner's plan back needed the camera powered (about 13 s, no
  lamp, no capture, no live view). The restart also made the host forget its run counter and the runs it
  had named, which cannot be put back.
- Evidence: MEASURED (`install-candidate-20-record.md` section C.4 and "Differences from the steps").
- Proposed fix: the host keeps the plan across a restart (on its own disk), or accepts a plan while
  disconnected and applies it at the next connect. ARGUED.
- Size: small to medium. Needs: a Pi payload change.

#### Q56: the camera wakes at its last capture's exposure, not the one set before power-off

- What was seen: at rig day 12 part 3 the camera woke at part 2's last exposure (ISO 100, 0.5 s, f/5.6),
  not at the f/8 and 1 s that part 2's restore had set and read back before power-off.
- Evidence: MEASURED (`rig-day12.md` part 3, "Build and set-up"). Known ground: the
  [setup page spec](2026-11-setup-page-spec.md)'s rig traps (the camera keeps its last capture's
  exposure).
- Proposed fix: after every power-on the host sets the plan's exposure and reads it back before any
  capture, and a restore ends with one setting the camera keeps. ARGUED.
- Size: small. Needs: a Pi payload change for the host's check; the restore scripts are PC only.

### 11.4 Found by the replacement, the fusion lane and the HDR curve lane (2026-12-19)

Paths in code spans are relative to `experiments/quality-fixes-2026-12-18/`, as above.

#### Q57: the HDR curve's per-channel shoulder above white turns glint hue toward green

- What was seen: in every arm of the HDR curve (today's `pass`, `odd` and the alternatives) the
  re-stacked dragonfly's cyan glints turn 8 to 14 degrees toward green; in-gamut highlights over 203 nits
  turn 3.6 to 8 degrees and lose saturation (x0.57 to x0.96, by picture).
- Evidence: MEASURED (`reviews/qf-hdrneg.md` section C, "What turns the glints"). Cause VERIFIED by
  reading there: the shoulder above white, `1 + (x - 1)(1 - contrast)`, applied per channel compresses
  the larger channel (blue here) more than green; the peak's gamut map adds to it. Q20 cannot fix it.
- Proposed fix (the review's direction, ARGUED): a hue-keeping treatment above white (the shoulder on a
  luminance norm, the ratios kept) and a look at the 1000-nit peak's gamut map. It changes in-gamut
  highlights too, so the owner judges a pair on his HDR display.
- Size: small to medium. Needs: PC only.
- Outcome (2026-12-20): **built, reviewed, shown to the owner; today's curve kept, lane closed.** Lane
  `qf-huekeep` built `STREHL_HDR_SHOULDER=hue`, `hue-lum` and, in round 3, `hue-light` capped at the
  peak (off by default). Capped `hue-light` turns the dragonfly's glint cores 0.50 degrees (today 12.78),
  changes no pixel under white and no SDR file, and keeps the over-peak count at today's (33 870 against
  33 873) (MEASURED). The review (`qf-review-huekeep`) found round 3's build and pairs fit to show, form A
  (one file, side by side) first and form B for flipping, with two costs: the brightest glint cores are
  paler than today's, and the dragonfly's cores are about a tenth brighter (median 1.10, p95 1.34)
  (MEASURED). Not verified: anything on a display, and which hue is the specimen's own colour. The owner
  saw the pairs and keeps today's curve ("agree.", 07:20 on 2026-12-20). Round 4's signed light target
  was checked in numpy and not built (it brings back falls in order). The code is not on main; it is kept
  as [a patch](../../experiments/quality-fixes-2026-12-18/qf-huekeep/hue-light-code.patch). Records:
  [qf-huekeep.md](../../experiments/quality-fixes-2026-12-18/qf-huekeep.md),
  [reviews/qf-huekeep.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-huekeep.md).

#### Q58: a race in the relief field cache makes a relief test fail in a share of full test runs

- What was seen: `relief::tests::a_look_edit_keeps_the_field` fails in parallel runs of the
  `strehl-edit` library tests, on main as on the lane's head; never alone, never serially.
- Evidence: MEASURED (`reviews/qf-hdrneg.md` section B): full library binary, 200 parallel runs: main 27
  failed (13.5 %), the lane's head 19 (9.5 %); the 13 relief tests only, 300 runs: 16 and 19; the test
  alone, 300 runs, and the binary serially, 100 runs: 0. Cause VERIFIED by reading: the test asserts two
  `relief()` calls share one field, and the process-wide cache keeps eight (`REMEMBERED = 8`,
  `relief.rs`); parallel relief tests make about twenty fields, so the first can be evicted between the
  calls. One more timing-dependent test showed once in 100 serial runs on main,
  `display_region::tests::cancellation_during_development_publishes_no_partial_pixels` (not
  investigated).
- Proposed fix (the review's): hold the first field and assert on content, or run the relief tests
  serially. A test fix only; no product change.
- Size: small. Needs: PC only (tests).
- Outcome (2026-12-19): **fixed in test code** (lane `qf-reliefrace`, merged as `ddf0decfb`). The test
  pins its field; the cache's `slot()` puts a pinned slot back only under `#[cfg(test)]`, so a non-test
  build compiles the same code (ARGUED from the diff). Cause VERIFIED by a deterministic control. The
  lane's counts: base 19 of 300 and 12 of 150 full runs failed, fixed 0 of 400 (MEASURED). The root
  re-ran the lane's binaries: base 7 of 100, fixed 0 of 250 (the root's account). The other test named
  above did not fail in those runs and was not investigated. Found and not fixed: Q65. Record:
  [qf-reliefrace.md](../../experiments/quality-fixes-2026-12-18/qf-reliefrace.md).
- Outcome, 2026-12-21: the other timing-dependent test named above
  (`cancellation_during_development_publishes_no_partial_pixels`) was a race in the test and is
  **fixed in test code** in candidate 23 (`6bd8cc821`).

#### Q59: the fold's per-band consistency beside large edges, the common ground of Q49 and Q50 (argued)

- What was seen: both fusion faults are made by the fold, not by the fused values. The ladder's speckle
  is the input-range clamp half engaged beside a very bright stripe; the dragonfly's cluster is fine
  coefficients from frames at different focus summed at a glint whose colour changes with focus.
- Evidence: ARGUED (`reviews/qf-fusion.md` section A, "What this says": free of the clamp the dim band's
  fine bands carry per-coefficient selection texture, clamped it is the frames' minimum, so "a repair
  belongs to the fold's per-band consistency beside large edges ... not to the fused values"; section D
  for the cluster). The review states this for the speckle explicitly; that the cluster shares it is
  this log's reading of section D, not the review's words.
- Proposed fix: none built. A treatment of band-wise selection consistency beside large edges in the
  fold, judged on both faults and on captures without them; the lane's knee and averaging the coarse
  bands are refuted as repairs (Q49).
- Size: large (the fold, on the device and the CPU). Needs: PC only.
- Outcome, depth window (2026-12-19): the fusion review's windows support one cause in the input for the
  speckle and the cluster: frames far from the local focus admitted into a fold that sums bands across
  frames, through different paths in the fold (DERIVED for those two, ARGUED for the veil by analogy).
  The per-place prototype met two of its six lines (MEASURED by the author, not reviewed): sound for
  smooth surfaces, failing at fused saturated highlights and at thin structures across a depth step.
  Parked with Q15.
- Outcome, 2026-12-20: **the depth window in the fold: a reviewed negative, stopped** on the owner's
  "agree." of 07:20. On the dragonfly's glare near glints, against a line of 0.60: with the fused-cell
  rule at every level, no split, extent or depth source takes the in-fold window below about 0.86 (0.859
  to 0.942), so the depth source was not the crux; without the rule at the coarse levels it reaches 0.315
  with 96 blue and 87 magenta components (MEASURED by lane `qf-depthwin2` and the review alike). The
  review: not sound as a per-coefficient fold window in any form measured. A blend of two folds in pixel
  space, with a mask made before the fold, reaches 0.515 with 3 blue and 0 magenta components but does
  not pass line 7b (+2.99 codes) or the noise tail (MEASURED), and costs a second GPU fold and a 723 MB
  master (DERIVED). It stays on record as a priced option, not built. The code is kept as
  [a patch](../../experiments/quality-fixes-2026-12-18/qf-depthwin2/depth-window-stage-one-code.patch).
  Records: [qf-depthwin2.md](../../experiments/quality-fixes-2026-12-18/qf-depthwin2.md) section 7,
  [reviews/qf-depthwin.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-depthwin.md) sections
  5.7 and 7.

#### Q60: the restoration's stored cutoff depends on the history of the owner's engine cache

- What was seen: a stack that cannot measure its own cutoff takes the nearest stored fit. The desktop's
  re-stacks of the green scarab and the weevil took a fit measured on the butterfly's capture of 12-06,
  while renders with a private cache took the built-in seeds, so the masters differ in every restored
  pixel (57 and 68 million samples, by up to 0.086 and 0.442). Candidate 20 rendering that butterfly
  capture into a fresh store does not measure the fit again: the owner's record was written by an older
  build and cannot be remade with today's.
- Evidence: MEASURED (`reviews/qf-restack.md` section 6, item 1: two renders with a store holding only
  that record reproduce both desktop masters bit for bit; `qf-restack.md`, "The stored fits"). The class
  of Q16, now shown to make a re-stack depend on the cache and on which builds rendered what.
- Proposed fix: Q47's rule (lane `qf-cutoff`'s switch with the review's changes), or record in the
  picture which stored fit it used and refuse a fit no current build could make. ARGUED.
- Size: medium. Needs: PC only.
- Outcome, 2026-12-21: **the record half is fixed** in candidate 23 (`6bd8cc821`, installed): a picture
  records which stored fit it used. Refusing a fit no current build could make is left open. See Q72 for
  what a roll-back loses.

#### Q61: a desktop re-stack runs with the stack's recorded 32 workers, near this PC's memory floor

- What was seen: a rehearsal re-stack of the green scarab in the desktop took available memory from
  29.9 GB to 9.4 GB in 29 s, and the watchdog cancelled it; the desktop renders with the stack's recorded
  32 workers and the engine's default decode threads and read-ahead.
- Evidence: MEASURED (`qf-restack.md` "The replacement", condition 2); with the owner's own window the
  later re-stacks reached 10.7 to 20.8 GB lowest available and finished. The hunt's atlas saw 45 GB
  private on the butterfly.
- Proposed fix: choose workers, decode threads and read-ahead from the memory available at the start,
  as the CPU fold's lean limits give the same bytes (Q48). ARGUED.
- Size: small to medium. Needs: PC only.

#### Q62: a queued re-stack carries no recipe, and two control-interface traps

- What was seen: `queue_stack` starts the new run with no recipe (`queue_stack_with(id, None)`); only
  the idle Start with the photograph open writes its edits beside the new run. A GUI session started
  with `--agent` refuses the control interface's `shutdown`; a headless session refuses the owner's
  `projects.json`.
- Evidence: VERIFIED by reading (`qf-restack.md` "The replacement", "Also learnt"). Whether a queued
  re-stack loses an owner's edits in practice is UNVERIFIED.
- Proposed fix: a queued re-stack carries the photograph's saved recipe as the idle Start does; the
  traps go into `docs/desktop-control.md`. ARGUED.
- Size: small. Needs: PC only.
- Outcome, 2026-12-21: **fixed** in candidate 23 (`6bd8cc821`, installed): a queued re-stack carries the
  photograph's saved recipe. The click's time inside the program is not shown.

### 11.5 Found by the auto value's review and the relief lane (2026-12-20)

Paths in code spans are relative to `experiments/quality-fixes-2026-12-18/`, as above.

#### Q63: the auto value's count reads member 1 of a four-shot group only

- What was seen: `auto` decides from the count of photosites at the pin in the companion's member 1,
  but the lift acts on the assembled group. On the 12-06 ladder, planes 113 and 114 hold a companion
  sample near the pin with a count of 0, so they take the off path.
- Evidence: ARGUED (`reviews/qf-pinned.md` "The auto value", section 3, "A count blind spot"): lift there
  would change nothing that the threshold-1 render shows, so no effect is seen. A glint pinned only in
  members 2 to 4 could be missed; a matter of one or two photosites.
- Proposed fix: count over the assembled group's members. ARGUED.
- Size: small. Needs: PC only.
- Outcome, 2026-12-21: **fixed** in candidate 23 (`6bd8cc821`, installed): the count reads every member.
  On the ladder 12 of 135 planes take the lift path instead of 8, and the master is the same (MEASURED).

#### Q64: under `auto` the highlights line still names `lift`

- What was seen: when `auto` takes the lift path, the engine's highlights line ends "(clipped colours
  lifted, STREHL_HIGHLIGHT_PINNED_HUE=lift)". The setting in force is `auto`.
- Evidence: VERIFIED by reading (`reviews/qf-pinned.md` "The auto value", section 4; the string is in
  `crates/strehl-cli/src/highlight-fusion.rs` at main `0a8c6eb6e`). The desktop's Checks row names no
  setting.
- Proposed fix: name the setting in force. A wording fix and its test.
- Size: small. Needs: PC only.
- Outcome, 2026-12-21: **fixed** in candidate 23 (`6bd8cc821`, installed): the line names the setting in
  force.

#### Q65: an empty slot in the relief field cache can be evicted before it is built

- What was seen: `slot()` may forget a slot that is still empty: between `slot()` returning it and its
  caller marking it as building, another caller's `slot()` can evict it. Two callers can then build
  the same field at once.
- Evidence: ARGUED (`qf-reliefrace.md` "Seen in the product, not fixed"). The cost a user would see is a
  slower Relief update in that rare case (more than eight field requests in flight), not different
  pixels, if a field build is deterministic; whether it is bit for bit under rayon's scheduling is not
  verified.
- Proposed fix: do not evict a slot that is empty or building. ARGUED.
- Size: small. Needs: PC only.
- Outcome, 2026-12-21: **fixed** in candidate 23 (`6bd8cc821`, installed): a held empty slot is never
  forgotten. Relief pictures are equal between candidates 22 and 23 over 51 steps (MEASURED).

### 11.6 Found by the rig sessions and the lanes of 2026-12-20

Paths in code spans are relative to `experiments/quality-fixes-2026-12-18/`, as above.

#### Q66: the light steps between planes, and the engine corrects it only inside a group

- What was seen: in rig session 2 the light moved in steps, between about 1.10 and 0.82 to 0.95 of the
  median, following the lamp plug's power: steps between consecutive groups median 5.7 %, largest
  19.5 %; inside one group up to 24 %; r = 0.98 with the plug's watts. Session 2B then found the lamp,
  not the mains, behind the steps, and the lamp stopped giving light at 14:23:23.
- Evidence: MEASURED (`qf-rigsessions.md` sections 9 and 10). The veil's review read night 11's
  close-up pronotum planes 1.24 times brighter than the eye's (`reviews/qf-veilbuild.md` section 6,
  MEASURED), the likely source of most of Q15's veil there (DERIVED from a model). Lane `qf-lampsteps`
  is still running; its interim, UNREVIEWED, finds the five published captures clean and the 12-06
  ladder and night 11 not. From the code (ARGUED): the engine corrects a step between a group's members
  (the four-shot gate and its gain term) and nothing between planes.
- Proposed fix: none yet. The next result is the evenly lit gate: an evenly lit capture with a dark near
  surface in front of a bright far one, once the lamp works. If the veil there is under a third of the
  close-up's, a per-plane photometric gain is the cure to price, not the veil seam. Q9's lamp check and
  its words for the owner still apply.
- Status: open. Size: not known. Needs: the rig with a working lamp, then PC only.
- Outcome, 2026-12-20: **the gate holds; build the warning, not the correction.** Lane `qf-lampsteps`
  re-rendered night 11 from a copy with the light between planes evened out (same build, settings and
  map). Its independent review, with the review's figures where the two differ:
  - Against judges at each arm's own light the evenly lit eye keeps 30 / 34 / 22 / 15 % of today's
    lift at 16 / 24 / 32 / 48 px: the light step carries 66 to 85 % of the veil (MEASURED).
  - A placebo with one uniform gain of 0.78 keeps today's lift (0.564 against 0.534 at 16 px), and an
    arm with the noise restored to the model moves by at most 0.001 from the lane's: the noise mismatch
    did not make the fall (MEASURED).
  - Read strictly, the line "under a third" misses at 24 px by 0.004 (0.338).
  - The residual of 0.16 at 16 px is not light left between the two sides; it is most likely the fold
    electing the pronotum's defocus spill (ARGUED).
  - The correction as proposed is not sound: one gain per plane leaves a 3.7 % red-to-blue step on night
    11; the dead band acts on single steps, so a 10.5 % drift in 0.5 % steps passes, and it switches the
    whole chain on and off; the carrier should be the per-frame white-balance gains the fold already
    uploads; the noise scale needs a shot term and a read term; and the gauge must be causal while
    stacking during capture. Its gain is not visible at the owner's display or Web size (ARGUED by eye).
  - The lane found the five published captures' plane steps at most 1.70 % (2.14 % on member 1, by the
    review), and night 11 and the 12-06 ladder up to 9 to 10 % (MEASURED).

  The verdict: build the warning (a Checks sentence and a live line during capture, on member 1, on
  abrupt steps), allocated as `quality-fixes-qf-lightwarn-2026-12-20`; not the correction. The review's
  four conditions stand for a later correction behind a switch that is off. Records:
  [qf-lampsteps.md](../../experiments/quality-fixes-2026-12-18/qf-lampsteps.md),
  [reviews/qf-lampsteps.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-lampsteps.md).
- Outcome, 2026-12-22: **the warning is built and closed, ready for the next candidate.** Lane
  `qf-lightwarn` changes no pixel. It warns on a step of 4 % from one plane to the next, 6 % within 16
  planes (more when the lens moved far), 6 % between the shots of a plane, or 3 % in colour. Of 99
  captures that could be read, 27 warn (MEASURED). The desktop also shows the host's power messages, a
  wait for the PC, and a host that does not answer. Reviewed twice, fit with changes both times; the
  changes are made, and the last round has not been reviewed. Not tried on the rig (UNVERIFIED).
  Records: [qf-lightwarn.md](../../experiments/quality-fixes-2026-12-18/qf-lightwarn.md) (section 14
  holds over section 13, and 13 over the rest),
  [reviews/qf-lightwarn.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-lightwarn.md).

#### Q67: the host cuts the lamp after one failed identity check of its plug, with no retry

- What was seen: in session 2 the host ended two runs with "Could not verify the configured Light
  Shelly on the LAN" and its fault path switched the lamp off. The lamp's plug left 8.9 % of reads
  unanswered while lit and 4.6 % with the lamp off, mostly one read at a time, the longest gap 6.1 s
  (MEASURED, `qf-rigsessions.md` sections 9, 10 and 11.2).
- Evidence: ARGUED from the code (`qf-rigsessions.md` section 11.2). Every `set` and `read` finds the
  plug through `address` (`crates/strehl-capture/src/power.rs` 277-299): one `Shelly.GetDeviceInfo`
  request with a 3 s wait, then one try by `.local` name, no retry; the error at line 298 ends the run.
  `warm_light` (`worker.rs` 2681-2685 for a capture, 4652-4656 for a follow-up) calls the set (4225) and
  the read (4236) with `?`; the fault path then cuts the lamp (`worker.rs` 3094-3103 and 4848-4856).
- Proposed fix: retry the identity check and the status read a few times before failing a run, or
  tolerate a short gap while the lamp is known to be on. Not changed. ARGUED.
- Size: small. Needs: Pi payload.
- Outcome, 2026-12-20: allocated as `quality-fixes-qf-plugretry-2026-12-20` (a bounded retry in the
  host).
- Outcome, 2026-12-22: **built, parked, not merged.** Lane `qf-plugretry` asks a silent plug six times,
  1 s apart, starts no try more than 30 s after the first, and tries an owed switch-off again every 15
  s. It waits for an absent PC for up to 180 s, and switches the camera off 10 minutes after a fault.
  Reviewed three times, fit with changes each time; the last fixes have not been reviewed. Owed before a
  merge: that review on a quiet PC with ten full runs of the tests, then seven checks on the rig and the
  owner's word for the Pi. Until then the Pi behaves as described above. Records:
  [qf-plugretry.md](../../experiments/quality-fixes-2026-12-18/qf-plugretry.md),
  [reviews/qf-plugretry.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-plugretry.md).

#### Q68: the host's timed release of a kept heating hold is untested

- What was seen: since 2026-12-15 the product keeps a hold after a completed stack for its own settle,
  then the host releases it. In session 1 the hold was released by hand 32 s after the stack; in
  session 2 no plan stack ran, so no hold was kept.
- Evidence: VERIFIED by the session logs (`qf-rigsessions.md` sections 8, 9 and 11.3). The heating hold
  program itself was rewritten, reviewed, installed and proven on 2026-12-20 (section 7 there;
  `reviews/qf-holdrestore.md`).
- Proposed fix: exercise the timed release in the next rig session with a plan stack, reading the
  thermostat before and after. ARGUED.
- Size: small. Needs: the rig.

#### Q69: the command line stops on a short real stack with "the in-focus solve is singular"

- What was seen: candidate 22's CLI, run bare (every `STREHL_*` variable removed, then a scratch cache
  and the batch variables set) on session 1's stack, exits 1 after about 5 s with "Error: the in-focus
  solve is singular". The desktop rendered the same stack with `STREHL_PIXEL_SHIFT=remosaic`, which it
  sets for four-shot captures, and aligned 8 frames; the command line saw 64 planes.
- Evidence: MEASURED (`qf-rigsessions.md` section 11.3). The missing pixel-shift setting is the likely
  cause (UNVERIFIED; not run with it).
- Proposed fix: run it again with the setting; whatever the cause, the command line should refuse with
  a plain sentence or fall back, not end in a singular solve. ARGUED.
- Size: small. Needs: PC only (the stack is kept in the rig lane's scratch).

#### Q70: `scripts/check-defaults.py` exits 1 on main with 14 undeclared switches

- What was seen: run from the repository root on main at `37f7d9307` and on the veil lane's head, the
  check exits 1 with the same 14 undeclared switches (`STREHL_ALIGN_INFOCUS_MASK`,
  `STREHL_ALIGN_INFOCUS_PASSES`, `STREHL_BAND_NOISE_SCALE`, `STREHL_ENERGY_LOO`,
  `STREHL_ENSEMBLE_N_REF`, `STREHL_GROUP_CHECK_DEVICE`, `STREHL_GROUP_CHECK_PROFILE`,
  `STREHL_GROUP_CHECK_VERIFY`, `STREHL_HALVES_DUMP`, `STREHL_NOISE_UNIT_MIN`, `STREHL_PERF_OUT`,
  `STREHL_THUMB_TIMING`, `STREHL_TIFF_COMPRESS`, `STREHL_UI`) and the bookkeeping failure "partition does
  not sum".
- Evidence: MEASURED (`qf-veilbuild.md` section 8, `qf-veilbuild/tables/check-defaults-*.txt`); the
  root reports a second lane's run with the same result, whose record is not on main. The failure is
  main's, not a lane's.
- Proposed fix: declare each switch with its default and evidence, and mend the partition. A records
  task with a code read per switch. ARGUED.
- Size: small. Needs: PC only.
- Outcome, 2026-12-21: **the 14 switches are declared** in candidate 23 (`6bd8cc821`). The check still
  exits 1, now on `STREHL_RESTORE` alone: Q73.

#### Q71: the two alignment map kinds place the same frames 1 to 4 px apart

- What was seen: in the step test the ordinary map (S3) and the in-focus map (S4) place the same RAW 1
  to 4 px apart (rms over planes), up to 10 px at the corners, while maps of one kind at steps 17 and 34
  agree to 0.1 to 0.2 px. The map change alone costs as much coherence (in-phase agreement) as halving
  the planes; at one map kind step 34 keeps 99 % of B1.
- Evidence: MEASURED (`reviews/qf-step34.md` section 1, `reviews/qf-step34/tables/mapdiff.txt`). Step
  17 on the in-focus map reads 1.033 of the ordinary map's finest-band power, with coherence 0.974: a
  difference in placement, not a loss of detail. Scoping reading (ARGUED, not reviewed): the desktop
  keeps the census's pick, and the in-focus map has slightly more fine power, not less.
- Proposed fix: none for now. When a close-up looks soft in one patch, render it with both map kinds
  (the review's advice); a measure of which kind places a given stack better would need a known plant.
- Size: not known. Needs: PC only.

### 11.7 Left open by candidate 23 (2026-12-21)

Section numbers are those of `integration.md` in `experiments/quality-fixes-2026-12-18/`. None of these
changes a picture.

#### Q72: a roll-back from candidate 23 to 22 drops Q60's two fields

- What was seen: when candidate 22 rewrites `depth-signatures.json` it drops `restore_from` and
  `restore_fit`, which say which stored fit a picture was restored with.
- Evidence: MEASURED between the real desktops (section 39). The picture's own `render.log` keeps the
  line, and candidate 23 reads it again when it replays that log; an entry it does not replay stays
  without them (section 40).
- Proposed fix: none needed; nothing has to be saved before a roll-back.
- Size: none. Needs: nothing.

#### Q73: `scripts/check-defaults.py` still exits 1, on `STREHL_RESTORE`

- What was seen: the check objects that `STREHL_RESTORE` is declared a quality switch and is off when
  unset. Main fails the same way; before candidate 23 the undeclared switches (Q70) hid it.
- Evidence: MEASURED on main at `58c083483` (exit 1, one switch, none undeclared) and section 40. The
  switch is the gain cap of the older per-band restoration, not the lens restoration
  (`STREHL_OPTICAL_RESTORE`).
- Proposed fix: a decision: retire the stage, or file the switch as a control. The row's own note says
  not to flip it to clear the check.
- Size: small. Needs: a decision, then PC only.

#### Q74: frame times while a pointer drags the Relief slider were not shown

- What was seen: the control interface has no slider gesture. Zoom, pan and scrub with Relief held, and
  Relief in 51 steps, were measured on candidates 22 and 23; a drag in a window was not.
- Evidence: section 38 (what was measured, MEASURED; the drag, not shown).
- Proposed fix: a slider gesture in the control interface, then the drag measured on both builds. ARGUED.
- Size: small. Needs: PC only.

#### Q75: a strehl-cli test fails on one side only, and passes alone

- What was seen: 14 research tests of `m194` fail on candidate 23 and on main, 13 of them the same. The
  fourteenth differs: `independent_actual_writer_layout_and_power` on the candidate,
  `independent_candidate_layout_and_source_power` on main.
- Evidence: MEASURED (section 35): run alone, each passes 3 of 3 on both sides, so they depend on what
  runs beside them. The cause was not found.
- Proposed fix: find what they share with the tests beside them. ARGUED.
- Size: small. Needs: PC only (tests).

### 11.8 Found by the close-up's preflight on the PC and its review (2026-12-21)

The lane is [qf-closeupp0.md](../../experiments/quality-fixes-2026-12-18/qf-closeupp0.md), its independent
review [reviews/qf-closeupp0.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-closeupp0.md)
(sound with changes; the lane made them). Where the two differ the review is followed, and the entry says
so. Plane px are half-resolution green px, 2 native px each. None of the fixes below is decided.

#### Q76: a failed alignment solve is reported as every plane placed and none refused

- What was seen: on a planted scale change of 234 % over 141 real frames the solve fails, yet the engine
  reports 141 of 141 frames placed and 0 refused. The map it chose, the ordinary one, is 49.8 plane px
  off (rms) and up to 160 at the end.
- Evidence: MEASURED by the lane; the review ran it again and got the same score, the same count on the
  prior alone and no refusal (section e). Failing input: `qf-closeupp0/tables/plant/target-10.json`, built
  by `qf-closeupp0/scripts/plant.py`. The log does show signs: an in-focus score of 0.892 and 45 planes
  on the prior alone. Neither can serve as a limit. Night 11's sound four-shot stack scores 0.899, and
  the published weevil has 24.1 % of its planes on the prior alone
  (`reviews/qf-closeupp0/tables/stoprule-scan.txt`). The lane's stop rule on these two numbers is
  withdrawn.
- How likely: a change of 234 % is far beyond any capture planned. At the close-up's own range (11.2 % on
  real frames, 12.8 % planted) the alignment holds (MEASURED). Q77 is the likelier way to meet the same
  silence.
- Proposed fix: do not read "placed" as a pass, and print the two figures of Q77. ARGUED.
- Size: small for the report. Needs: PC only.

#### Q77: after a knock of the subject the engine can choose the map that smoothed it over

- What was seen: the review moved the animal once, between planes 75 and 76 of the 141 survey frames. The
  ordinary map followed the knock and the in-focus map did not, and the engine chose the in-focus map. It
  reports 141 placed and 0 refused, with 4 planes on the prior alone, as without a knock. In the picture
  the near and far parts sit 26 native px apart, and scales are doubled where they meet.
- Evidence: MEASURED by the review on planted knocks (`reviews/qf-closeupp0/scripts/knock.py`,
  `tables/knock.txt`, `tables/knock-picture.txt`, picture `crops/knock/knock.png`, all under
  `reviews/qf-closeupp0/`). Error of the step from plane 75 to 76, in plane px:

  | Knock | In-focus map (chosen) | Ordinary map | Score (0.334 without) |
  | --- | --- | --- | --- |
  | Move (12, -7) plane px, turn 6 mrad | 16.0 | under 0.5 | 0.367 |
  | Move (12, -7) | 11.4 | 0.74 | 0.374 |
  | Move (3, -2), turn 1 mrad | 2.7 | 0.51 | 0.363 |

- Proposed fix (the review's): report the largest disagreement between the two maps from one plane to the
  next, and the plane where it is. Over the solves on disk (`reviews/qf-closeupp0/tables/stepgap.txt`,
  MEASURED), in plane px: sound real captures 0.3 to 1.75; sound plants 2.3 and 2.5; the knocks 15.6,
  10.8 and 2.3; plants of four and ten times the planned range 2.75 and 6.3. A second figure is the share
  of in-focus tiles kept: 0.7 % on the ten-times plant, 14 % or more on sound solves.
- Its limit: a gap over 3 finds the two large knocks and the ten-times plant. It misses the small knock,
  which reads the same as a sound plant, and the four-times plant. The share of tiles kept does not show a
  knock (about 70 % with and without one). So these are figures to print and look at, not tested limits.
- Not known: how often a knock like this happens on the rig, and how the engine behaves with several small
  ones.
- Size: small for the report; choosing the right map after a knock is not sized. Needs: PC only.

#### Q78: one-frame bright specks on single sensor sites reach the picture

- What was seen: a dot on the black ground at (2690, 128) of the single-shot close-up is light in one
  frame of 141 only: 633 DN on one site (632 by the review), 4 DN or less there in the frames before and
  after. So it is neither dust nor a fixed hot site.
- Evidence: MEASURED (`qf-closeupp0/scripts/dots.py`, `tables/dots.txt`; review section g). The lane
  estimated about 16 [3, 48] over the picture, from three dots. The review counted the raw frames instead:
  33 [18, 57] over 60 DN and 20 [9, 40] over 100 DN over the 141 frames; the lane's figure stands. A
  particle striking the sensor is the likely cause (ARGUED).
- The lane's first version blamed the single shot a plane; the review found that four shots do not remove
  them either. Planted in one of four members, a speck keeps 40 to 47 % of its single-shot rise on green
  sites and about 1 % on red and blue
  (`reviews/qf-closeupp0/tables/specks-planted-read.txt`, MEASURED).
- Proposed fix: none yet. Allocated as ledger row `quality-fixes-qf-specks-2026-12-21`, in progress.
- Size: not known. Needs: PC only.
- Outcome, 2026-12-22, **not reviewed**: lane `qf-specks` finds that they are particle strikes: 0.149 a
  second over 60 DN on the whole sensor, growing with shutter time and not with frames or heat
  (MEASURED). The published weevil has 3 on its black ground and the green scarab 12, one or two px each
  and 30 nits at most at full size, 6 at Web size. `STREHL_SITE_HITS=reject`, off by default, takes all
  15 to black, and took no glint on eight captures by the lane's own judge. Strikes on lit surfaces stay
  in, and single shots are not covered. Owed: a review on the jewel beetle's capture, timings (rule 51),
  the CPU fold. Not explained: a third kind of site, lit in several shots of one plane. Record:
  [qf-specks.md](../../experiments/quality-fixes-2026-12-18/qf-specks.md).
- Reviewed later on 2026-12-22 on the jewel beetle's capture, **fit**, off by default: 66 repairs, none on a
  real point of light (95 % interval 0 to 5.4 %). Timings and the CPU fold are still owed. Review:
  [reviews/qf-specks.md](../../experiments/quality-fixes-2026-12-18/reviews/qf-specks.md).

#### Q79: four shots of 1.3 s read 97 % of the detail of four shots of 8 s

- What was seen: on night 11's slab of 32 planes, restoration off, signal over noise falls to 10 at 0.291
  cycles/px with four shots of 1.3 s and at 0.301 with four shots of 8 s, at the same contrast.
- Evidence: MEASURED by the review (`reviews/qf-closeupp0/scripts/twobytwo.py`, `tables/twobytwo.txt`), on
  one subject, one slab and 146 bright textured tiles. **Dark parts were not read.** On the same slab,
  four sensor positions raise the reading by 25 to 36 %, and 6.2 times the light by 3 to 12 %.
- Expected gain: 84 minutes less exposure over 187 planes (DERIVED by the review: 6.7 s
  less a shot, four shots).
- Proposed fix: before any capture relies on it, read the dark parts and the smooth tones at both
  exposures and look at them in a finished picture; the noise there is what 8 s pays for. ARGUED.
- Size: small. Needs: PC only for night 11's slab, whose 1.3 s shots are on disk; the rig for a second
  subject.

#### Q80: the detail measure does not say how much more detail is drawn

- What was seen: the measure behind "about twice the real detail" (the frequency at which signal over
  noise falls to 10, close-up over published capture) moves with noise, region and render settings. On
  its own control, the close tile over the published capture:

  | Input | Reading |
  | --- | --- |
  | As shot | 1.76 (1.65 to 1.84) |
  | A copy with 2 % noise added | 1.40 |
  | A copy with 5 % noise added | 1.07 |
  | By region of the animal | 1.21 to 1.90, median 1.75 |
  | The engine's default restoration left on | 1.93 |

- Evidence: MEASURED by the lane (`qf-closeupp0.md` section D, with
  `experiments/tiled-step0-2026-12-17/scripts/detail.py`).
  **The 1.96 of 2026-11-23 is not reproduced.** It came from one hand-drawn region in each picture; moving
  such regions about gives 1.0 to 3.1, median 1.76 (`qf-closeupp0/tables/regions-d.txt`, by the lane; the
  review did not repeat that).
- What it means for the close-up: night 11 reads 2.07 and the single-shot survey 1.55, but at equal noise
  the two differ by 6 % [5, 7] in drawn detail (review, MEASURED). One shot of 8 s a plane would read
  about 1.76 (DERIVED by the review), so neither the plan's line of 1.4 nor the lane's of 1.6 tests for
  four shots. The lane withdrew its 1.6, and its first conclusion that the gain comes from light.
- Use it for: showing that a capture lost signal over noise or sharpness against another read the same
  way, with the restoration off on both sides.
- Proposed fix (the review's): read contrast against a single member of the same stack, at 0.24 and 0.29
  cycles/px. Four shots read 1.11 and 1.27 there and one shot reads 1. It needs its own test on a second
  subject first.
- Size: small. Needs: PC only.

#### Q81: orange and blue rims a few pixels wide at full size (a lead, not traced)

- What was seen: rims on edges at full size in both close-ups, the single-shot survey and night 11's
  four-shot stack.
- Evidence: seen by the review's eye on crops (section b). Whole tiles of the single-shot picture are in
  register to 0.05 px at the median (`reviews/qf-closeupp0/tables/fringe.txt`, MEASURED), so it is not a
  shift of one colour over the picture. The cause is UNVERIFIED.
- Proposed fix: none. First step: the same edges in single raw frames at, before and behind focus, to tell
  the lens from the fold. ARGUED.
- Size: not known. Needs: PC only.
- Outcome, 2026-12-22, **not reviewed: closed, nothing built.** Lane `qf-fringes` finds that the rims
  are the lens's sideways colour error. They are in the raw frames: red 2.08 px off at the median and
  2.74 at the 90 % point, blue 0.73 and 1.10 (night 11, MEASURED). The engine's one shift and one scale
  a colour leave 0.37 and 0.93 in red, 0.26 and 0.49 in blue. The published pictures are clean (medians
  0.08 to 0.11). A red in two parts (`STREHL_CA_COMPONENTS`, off) is the right model, but its fit today
  makes the median worse (0.49). Nobody sees the rims at Web size, so they are left until a close-up is
  to be printed large. Record:
  [qf-fringes.md](../../experiments/quality-fixes-2026-12-18/qf-fringes.md).

#### Q82: the red plane of the unrestored four-shot arm sits off green in some tiles (a lead, not traced)

- What was seen: on night 11's slab rendered with the restoration off, red against green is 0.16 px at the
  median tile, and a tenth of the tiles are off by about 0.8 px or more.
- Evidence: MEASURED by the review on 89 tiles (`reviews/qf-closeupp0/tables/fringe.txt`; a known shift of
  (0.6, -0.4) reads back exactly). The 90 % figure is 0.79 px there, 0.44 in the finished four-shot
  picture and 0.07 in single shots; blue against green reads 0.11 in the same arm. The review's text says
  "up to 0.8 px"; its table gives 0.79 as the 90 % point, so some tiles are further off. The cause is
  UNVERIFIED.
- Proposed fix: none. First step: the four members one at a time against the group, to see whether the
  offset comes from the assembly or from the subject moving between shots. ARGUED.
- Size: not known. Needs: PC only.
- Outcome, 2026-12-22, **not reviewed: the same error as Q81, closed.** It comes neither from the
  assembly nor from movement between shots. Lane `qf-fringes` says the figures above should not be used:
  they were read after the camera's colour matrix, which mixes the colours. Its own, read in the
  camera's colours, are under Q81.

### 11.9 Found by the picture lanes of 2026-12-21

The lanes are [qf-glintsquares.md](../../experiments/quality-fixes-2026-12-18/qf-glintsquares.md)
(reviewed: [fit with changes](../../experiments/quality-fixes-2026-12-18/reviews/qf-glintsquares.md)),
[qf-closeupfinish.md](../../experiments/quality-fixes-2026-12-18/qf-closeupfinish.md) and
[qf-hairspeckle.md](../../experiments/quality-fixes-2026-12-18/qf-hairspeckle.md) (both not reviewed).
The hair lane's result is under C12.

#### Q83: thin square outlines round bright glints in four-shot pictures

- What was seen: a pale or dark outline 1 to 2 px wide round a glint's core, in the glint's weak colour
  (red on night 11, blue on the green scarab). One was found by eye in each of the published green
  scarab and dragonfly, at full size. Hard to find at 100 %, and not seen at Web size.
- Evidence: MEASURED. The glint layer's split and the colour smoothing draw it together; take either
  away and it goes. The detector outlines 43 glints on night 11 and 135 on the green scarab. The review
  confirms the cause.
- Built: `STREHL_GLINT_LAYER_RIM=measured`, off by default. The counts fall to 3 and 16. The price is
  4.0 % and 7.9 % of the weak colour's light over 31 px, and a purple or red edge on some glints, seen
  at 8 times.
- Status: parked, not for the next candidate unless the owner sees a gain. The code is on branch
  `impl/qf-glintsquares`. The changes made after the review had no further review; timings (rule 51) are
  owed. Nobody has looked on an HDR display.
- Size: small. Needs: PC only.

#### Q84: the highlight colour roll-off turns burnt glints white on single shots

- What was seen: on the single-shot close-up a clipped blue or yellow glint has a white middle and a
  coloured rim. At full size it is a small white dot in a coloured scale.
- Evidence: MEASURED by the review of `qf-glintsquares` (its section h): with
  `STREHL_HIGHLIGHT_KNEE=off` the neutral middles go from 8 of 8 places to 0 of 8. The step is
  `highlight::desaturate`, not `clip_highlights` as the lane first said. Lane `qf-closeupfinish`
  (section 7, not reviewed) tried it on the finished picture: 581 of 757 burnt spots change, and the
  brightest pixel is neutral in 11 spots, not 246. At 21 of the 29 places that could be read the hue
  stays within 15 degrees of the unburnt shot. The lane calls the picture with the roll-off off the
  better one.
- Highlight frames cure it on four-shot stacks: 0 of night 11's 903 glints have a neutral middle, and 37
  of 207 have one with the fusion off (MEASURED).
- Limits: one stack only. Yellow-green glints turn about 20 degrees towards yellow, and three places
  turn by more than 30 degrees. The desktop drops the switch, so the owner cannot use it there.
- Proposed fix: none yet. The next step is the same test on other single-shot stacks. ARGUED.
- Size: small to try, not known to ship. Needs: PC only.

#### Q85: highlight frames cannot be used with a single-shot stack

- What was seen: 92 single shots at 1/25 s, on disk beside the close-up's 141 at 1.3 s, hold real values
  at the eleven burnt glints that were read. The program cannot use them (lane `qf-closeupfinish`,
  section 4, not reviewed).
- Evidence: VERIFIED by the lane from the source: `highlight-fusion.rs` and `pixel-shift-cmd.rs` take
  only complete four-shot groups. MEASURED on 16 planes: the four-shot path refuses such a folder, and
  the ordinary path ignores the highlight mark.
- What is missing: highlight fusion for a single-shot base with single-shot highlight frames.
- Size: not known. Needs: PC only.
