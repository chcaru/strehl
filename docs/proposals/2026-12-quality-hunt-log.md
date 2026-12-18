# Quality hunt of 2026-12-18: the log of opportunities

**Status:** Investigation. Nothing in this document is implemented.

**Date:** 2026-12-18, written from 06:40 by lane `qh-log` from the lanes' and the reviews' records.

The owner asked for a hunt for image quality that Strehl loses or could gain, end to end, and for "a log of
opportunities and proposed solutions/fixes ... you should be confident of the opportunities" (the brief:
[README](../../experiments/quality-hunt-2026-12-18/README.md)). Ten lanes hunted overnight on candidate 19
(`desktop-ba170de2daa14c26`, equal to main e7a794dee): known ground, the finished pictures, the RAWs, the
code, export and the site, computation, capture, the desktop, depth products and one rig night. A fresh
reviewer then ruled on each lane's claims with its own inputs and estimators. Nothing was built into the
product. How to read this log:

- **Confirmed** means an independent review re-measured or re-derived the claim. **Lowered** means the
  review kept a smaller core, stated in the entry. Only confirmed or lowered entries are in section 2.
  Where a lane and its review disagree, the review's number is the one given. Where two reviews disagree,
  the entry says so and takes the better-evidenced reading.
- Every number carries its label: **MEASURED** (run and read), **VERIFIED** (read in code or a log, or
  reproduced exactly), **DERIVED** (computed from measured inputs), **ARGUED** (reasoned, not shown),
  **UNVERIFIED** (not checked). "Not checked" means a review said it did not check that point.
- Paths in code spans are relative to `experiments/quality-hunt-2026-12-18/` unless they begin with
  `crates/`, `docs/` or a drive. Records, scripts, tables, owner pairs and products are on this branch;
  crops outside owner pairs stayed on the lane branches (see [INDEX](../../experiments/quality-hunt-2026-12-18/INDEX.md)).
- "T1" is the atlas's fixed display transform (PQ to linear over 203 nits, Rec.2020 to Rec.709, a knee,
  sRGB); "+4 stops" is T1 lifted by 16 to show the ground. "B2" is the mid-band green cross power of
  `stillness compare`. "Web size" is the owner's Web preset, 2546 px on the long edge.
- Lane qh-shadow was still running when this was written: see section 2.7.

## 1. The short list

Ranked by confidence times gain. The first four need no code.

1. **Q1** Re-stack and export again the published pictures: black pits (79 and 934 in two files, 0 after),
   the period-2 zipper (dragonfly peak 25.8 to 1.39) and unkeyed grounds are all fixed in today's build.
2. **Q2** Turn on Windows' automatic colour management for the AW3423DW (or check its preset): today
   Strehl's view and colour-managed programs must disagree, by up to 7 CIEDE2000 on saturated green.
3. **Q3** Set the Web preset's sharpening threshold to 0.009: the HDR Web file gets 0.79 to 0.81 of the
   sharpening an SDR export gets at 0.016; 0.009 matches SDR with no code.
4. **Q4** Publish the green-gold scarab from its ladder capture of 2026-12-06: the 142 px violet patch of
   the 12-05 capture is gone there.
5. **Q12** Fix the read-ahead shelf in `preload.rs`: a latent deadlock hangs a render after its last frame
   when the budget is small (six of six runs at 512 MB); the desktop's 3072 MB is out of reach, barely.
6. **Q13** Give the four-shot group check a gain term: a 10 % light change between members makes it refuse
   good groups as "offsets unmeasurable"; the emulated fix passes all 12 arms and still refuses motion.
7. **Q14** The 1 px colour-difference smoothing lends colour across sharp edges (about two OKLab JNDs on
   the moth's dark sides); a guided filter removes it but keeps 1.4 to 2.1 times the colour noise: a trade.
8. **Q7** Make the close-up calibration finish: the survey's cluster is never recognised, its grid uses a
   45-unit default where the width is 126, and 300 frames (816 s) overrun the 720 s limit.
9. **Q8** Size the highlight reaction to the overflow, with a cap: on 12-05 green sat 5.2 times the 1/15 s
   rung's full scale, so one two-stop reaction would still have left violet.
10. **Q9** Keep the lamp steady and say when it is not: never cut the lamp inside a session, turn the
    calibration's lamp check on, and report member-gain spread (up to 12 to 17 % inside groups on night 11).
11. **Q10** Plan the close-up to fit the night: a whole close-up is 350 to 470 planes and 245 to 330
    minutes against 170 minutes of heating budget; more light first, step 34 only after two conditions.
12. **Q20** Let Export proof the HDR Web file at its own pixels: today any HDR preset returns "HDR exports
    show the development", so the Web file's resize and sharpening cannot be seen before export.

## 2. Opportunities

### 2.1 The owner's actions, with no code

#### Q1: re-stack and export again the published pictures

- Where: develop, export and the engine's past builds; the loss is in the owner's files on disk.
- What is lost today: the published files carry three faults today's build no longer makes: black cores in
  saturated blue and violet glints, a one-pixel column zipper or pixel grid from the fold before site lift,
  and a lifted navy ground on pictures never keyed. Nothing has been exported since 2026-12-07 08:53.
- Evidence: MEASURED by the review with its own counters. Pits (every ring pixel bright, planted 9 px pit
  found): published butterfly HDR-2 79 pits (230 px), green scarab HDR-2 934 (1122 px); fresh exports 0
  and 0. Zipper (a blur-proof peak against its neighbours, controls in `reviews/qh-atlas/tables/zippeak.txt`):
  green-gold scarab x 9.76 to 0.95, green scarab y 3.06 to 1.21, weevil 3.75 / 3.38 to 0.85 / 0.83,
  dragonfly 25.8 / 15.7 to 1.39 / 1.34 after a re-stack. Regression hunt on six subjects, old master
  against fresh, per 256 px tile: no lit tile got softer; the dragonfly and green scarab dark tiles gained.
  Ground corners: harlequin 0.016 to 0.022 nits, green-gold scarab 0.007 to 0.008; keyed files 0.000.
  Newest of 32 dated exports 2026-12-07 08:53 (VERIFIED from a scratch copy of `projects.json`).
- Cause: pits VERIFIED as the develop's old rule (frontier D1 fixed it; a develop of the unchanged old
  master removes them). Zipper VERIFIED as the fold before site lift on the green-gold scarab (site-lift
  spec, same box) and confirmed gone on all four subjects after a re-stack. Ground VERIFIED as recipes
  without a `backdrop` (harlequin, green-gold scarab, butterfly); that today's Develop seeds the key on
  opening is ARGUED from `edit-workspace.rs` `seed_ground_key`, not run.
- Proposed fix: no code. Export again: butterfly, green scarab, glitter weevil, green-gold scarab,
  dragonfly. Re-stack first: green-gold scarab, green scarab, glitter weevil, dragonfly. Open the
  harlequin, lycorma, green-gold scarab and butterfly in Develop, check the seeded key, then export.
- Expected gain: pits from 15 to 2300 per file to 0 or 1 at native scale (the largest is a dark dot at
  the Web size); the zipper gone at native scale (not visible at the Web size); ground 0 instead of 0.009
  to 0.055 nits over 43 to 71 % of the picture (visible only at +4 stops).
- Cost and risks: minutes per picture. A re-stack also brings in every change since (glint layer,
  Lanczos clamp, restoration gate, gamut knee): look before replacing a published file. A seeded key
  brings the key's collar with it (Q19). The review's regression indicator is fooled upward by
  recovered highlights, so a loss inside a highlight tile would be missed.
- Control: harlequin and lycorma (no saturated blue glints) read 0 pits in both arms; the harlequin's hair
  reads higher on the zipper indicator because it is crisper (seen in the high-pass view, no grid).
- Known ground: frontier D1, site lift W1 to W7, the ground key (12-05 to 12-09). New: the count in the
  files the owner published, and that none has been exported again.
- Confidence: high (both reviews' counters, fresh renders of six subjects, crops seen).
- Sources: qh-atlas-01, -02, -03, -05; `reviews/qh-atlas.md` sections 01 to 05. Owner pairs:
  [r1 butterfly](../../experiments/quality-hunt-2026-12-18/reviews/qh-atlas/owner-pairs/r1-butterfly-published-vs-restacked-6219-1659-200-T1z2.png),
  [r2 dragonfly](../../experiments/quality-hunt-2026-12-18/reviews/qh-atlas/owner-pairs/r2-dragonfly-published-vs-restacked-5960-2640-96-T1z4.png),
  `qh-atlas/owner-pairs/e1-*`, `e2-*` with `captions.txt`.

#### Q2: colour-manage the monitor before judging colour

- Where: the owner's PC (Windows display settings or the monitor's menu); then the desktop (Q22).
- What is lost today: every colour decision in Develop may have been made on oversaturated colour. The
  desktop sends sRGB-coded values to a wide-gamut QD-OLED panel with Windows' colour management off.
- Evidence: MEASURED, read only: one display, Dell AW3423DW, advanced colour supported and not active,
  HDR off, automatic colour management supported and off, 8 bits, SDR; its profile `AW3423DW.icm`
  describes a native wide gamut (R 0.692, 0.304; G 0.261, 0.699; B 0.149, 0.065). VERIFIED in code: the
  desktop presents an FP16 scRGB swapchain and reads no ICC profile (`hdr-display.rs` 145-172). DERIVED
  if the panel runs in a native mode: CIEDE2000 7.2 for sRGB green, 5.4 red, 6.4 a scarab green, 4.5 gold,
  0 for neutrals. Microsoft's documentation: with HDR or automatic colour management on, the compositor
  maps scRGB into the panel's gamut.
- Cause: VERIFIED as far as the state goes; which view is wrong depends on the monitor's own preset,
  which software cannot read (UNVERIFIED).
- Proposed fix: no code. Turn on "Automatically manage colour for apps" for this display, or set an sRGB
  preset on the monitor. One-minute check first: open one exported sRGB JPEG of a green subject in
  Strehl's Export preview and in Edge side by side; if Strehl's green is visibly stronger, the view is off.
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
  pixels moved over 0.5 %: moth SDR 0.144 / 48.8 %, HDR today 0.116 / 38.7 %, HDR at 0.009 0.139 /
  57.3 %; scarab 0.081 / 34.1 %, 0.064 / 19.2 %, 0.080 / 37.3 %. Ring beside highlights darkened by
  over 20 %: SDR 7.8 % / 2.5 %, today 5.3 % / 1.5 %, 0.009 6.6 % / 2.0 %. A second review (qh-ux) on four
  pictures: 0.009 gives 0.080 to 0.153 against SDR's 0.079 to 0.153; the per-pixel conversion is no
  closer. Seen: no rings in any arm; the sharper arm reads slightly crisper side by side only.
- Cause: VERIFIED: `run_stages` picks `Coding::Pq` for every HDR domain (`export-pipeline.rs` 359-362),
  and `sharpen` cores in those units (`sharpen.rs` 123-146).
- Proposed fix: no code: set the Web preset's threshold to 0.009 after looking at the pair. Do not build
  the lane's `STREHL_HDR_SHARPEN_CODING=srgb` (it darkens the ring beside bright scales in 14.5 % of ring
  pixels, twice SDR's rate) or the per-pixel conversion (no gain over 0.009).
- Expected gain: SDR-equivalent sharpening strength in the Web file; visible side by side only.
- Cost and risks: a look. The Web file is the file the owner shares by hand; the site builds its sizes
  from the full-size export, not from the Web file (qh-export review, section 1). The qh-ux review called
  the Web file "the file the site receives"; the export review read the site's code and rebuilt its files
  byte for byte, so its reading is taken.
- Control: flat-decile gradient energy (rule 9 control first): SDR x1.172 / x1.105, 0.010 x1.179 / x1.065.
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
  stacked into the library), rendered today: no plateau there, green above red and blue (R 8.58, G 15.49,
  B 13.25); 52 patches of 9 px or more remain, the largest 47 px. RAW values (qh-raw review): in the
  1/15 s rung 353 to 370 quads have green alone pinned; the 1/125 s rung pins none.
- Cause: VERIFIED: green over the shortest rung's full scale while red and blue are not; the hand-over
  takes the companion's sample pinned or not (`highlight-fusion.rs` 3986-3988).
- Proposed fix: no code: stack the ladder capture with the published recipe and publish it.
- Expected gain: the largest patches gone; small lavender edges remain (Q8 and Q15 address the class).
- Cost and risks: one render; compare the whole picture before replacing (another capture, other planes).
- Control: the fusion-off and knee-off arms bracket the effect (lane); the weevil and harlequin read 0.
- Known ground: the exposure ladder N13 ("clipping gone" on this subject, 12-06). New: that the ladder
  capture was never stacked into the library.
- Confidence: high.
- Sources: qh-atlas-06, qh-raw-03; `reviews/qh-atlas.md` "qh-atlas-06", `reviews/qh-raw.md` section 3.
  Owner pairs: [r6](../../experiments/quality-hunt-2026-12-18/reviews/qh-atlas/owner-pairs/r6-ggs-fresh-vs-laddercapture-4800-4760-96-T3z4.png),
  `qh-atlas/owner-pairs/e6-*`.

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
  ssimulacra2 96.0 against 95.9, 41 s against 5.4 s. The review's own check: Strehl's full-size encode at
  speed 6 scores 94.9 to 95.4 against its uncoded rendition.
- Proposed fix: speed 6 in the Web preset (owner's choice). Confidence: high, small.
- Sources: qh-export-08; `reviews/qh-export.md` "qh-export-08".

### 2.2 Capture and the rig

#### Q7: make the close-up calibration survey finish

- Where: desktop (calibration's survey), with the host.
- What is lost today: the first calibration at the close-up failed ("The survey did not finish in time",
  rig night 11 at 02:49), so no Accept was possible and the stack used day 10's plan.
- Evidence: MEASURED from the survey's journal and VERIFIED in code (review reproduced the grid exactly):
  183 grid longs, 25 cluster longs and 92 shorts, **300 frames**, 816 to 817 s of frames. The grid's
  spacing is the lens memory's width, else `DEFAULT_DEPTH` 45 units (`capture-measure.rs` 29); the
  close-up's measured width is 121 to 133 units. The limit is 360 s plus warm-up, doubled for a
  two-shutter survey: **720 s plus warm-up** (`capture-workspace.rs` 1361, 1410-1415). The survey never
  recognises its own cluster (`survey-cmd.rs` `dense_run`: the grid's long frames fall inside the
  cluster's window and break the run); day 10's passing survey says "every long position (no dense
  cluster)". `plan_survey` fits only the long shutter and only when `plan.exposure` is `ByCaptureTime`.
- Cause: shown as above. The plan already knows before Start that the survey cannot fit (its own
  per-frame model gives at least about 465 s before any exposure) and says so only in `left_out`.
- Proposed fix: (a) make the cluster count (exclude grid frames inside the cluster window from the run
  test, or offset the cluster between grid positions), so the width comes from frames 0.2 w0 apart;
  (b) seed w0 for an unknown magnification from the sweep, and keep at least four long frames a measured
  width; (c) fit the frame count to the real limit whatever the exposure switch; (d) set the deadline from
  the plan's own `single_run_seconds` x 1.5 plus warm-up, keep a stall timer (no new position for
  max(60 s, 5 intervals)), show "Survey: 142 of 300 RAWs, about 7 min left", price it beside Calibrate.
  No setting.
- Expected gain: at w0 126 with a working cluster about 129 frames, about 320 s (DERIVED); the
  calibration finishes at the close-up on the first try.
- Cost and risks: a wrong sweep bound under-samples the depth census. A wait bounded only by frames x gap
  could leave the camera on for hours, against the owner's rule; the stall timer prevents it.
- Control: replay night 11's sweep through `survey_grid` with w0 45 (must give 300) and 126 (about 129)
  as a unit test; then one close-up pass on the rig.
- Known ground: the calibration spec 4.2; the review of day 10. New: the cluster that never counts.
- Confidence: high on the cause; medium on the fix until the rig pass.
- Sources: qh-capture-08, qh-ux-18; `reviews/qh-capture.md` "08", `reviews/qh-ux.md` "qh-ux-18";
  `rig-night11.md` part 3.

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
  read 0.554 %). The capture review's reading is taken (its control is closer and it separates the line);
  either way 1/125 s carries about a ninth to a third of 1/250 s's band.
- Cause: VERIFIED: the reaction is one fixed step; the hand-over takes a pinned companion sample.
- Proposed fix: behind `highlight.react_rule = overflow` (default today's rule): estimate the clipped
  colour from the unpinned colours at the pinned quads and take the offered shutter that puts it under 0.8
  of full scale, or react again on the next plane while 64 (or fewer, see open point) quads still pin.
  Required with either: a cap (a shortest shutter, 1/125 s while the lamp ripples, and at most one or two
  reactions a plane) and a plain line when the cap is hit ("highlights still clipped at the shortest
  exposure on planes N..M").
- Expected gain: the violet class gone where one more rung brings green under the pin (the 12-06 ladder
  shows the true green-white there). With a cap either rule would have caught the 12-05 spot.
- Cost and risks: about 3.2 s a reactive group at 1/60 s, only on planes that pin. A mirror reflection
  of the lamp would walk the shutter list to its shortest (ARGUED); hence the cap. A fused glint core
  carries the rung's ripple band (up to the band's amplitude, DERIVED); not looked for in a picture.
- Control: replay a stack's verdicts through the rule (must react on 12-05's planes and not on calm ones);
  a planted clipped specular must fire the second step. Open: whether 64 quads is too high for a 35-quad
  specular like 12-05's (not checked).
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
  64 base groups over 2 % (two estimators), worst 9.7 %. The light follows the lamp's plug power (r 0.92;
  0.95 against the nearest reading), not the mains (r 0.10). Colour slope d ln(R/G) / d ln G -0.096,
  d ln(B/G) +0.103: a filament's signature. Owner stacks: the 12-06 ladder (1.50 % rms, planes to
  -7.1 %) and the harlequin (10 of 162 groups over 2 %, planes 70 to 82). Not seen in a picture: a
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

#### Q10: plan the close-up to fit the night

- Where: capture (planner and host), rig (light).
- What is lost today: most of a close-up subject lies outside what one night can shoot. Night 11's
  64-plane slab covers about 18 % of the weevil's depth; outside it the femur, far legs and a foreground
  part with onion-ring bokeh are out of focus. Depth coverage, not the render, limits the close-up.
- Evidence: MEASURED: 41.92 s a plane (journal, 76 % of it the 4 x 8 s base exposure); the subject spans
  from about 56,200 (or as low as 54,082) to 62,100, so 350 to 470 planes at step 17, **245 to 330
  minutes**; a hold shoots at most 75 minutes; the night allows 170 minutes of heating off. Step 34
  with the placement pinned (frame parity, the full stack's warp map): unrestored, 0.999 and 0.987 of
  the finest band, no dependence on depth phase; restored, 0.95 / 0.92 of detail power, traced to a
  restoration cutoff that moves 10 % between renders (ARGUED from the logs, Candidate C4); noise power
  in smooth tones x1.87 to 1.90 (finest band), x1.37 (next band), not visible at native scale or at the
  Web size. A self-aligned step-34 subset was visibly softer at the antenna club (seen); step 51
  untested.
- Cause: 8 s at f/8 and 2.83x times a step of 17 (about a seventh of the through-focus width).
- Proposed fix: (a) the plan view states coverage against the night ("350 planes, 4 h 5 min, needs 4
  holds; tonight's heating budget covers 2") in `crates/strehl-ui/src/capture-plan*.rs`; (b) offer the
  levers in order: more light (session S1: guides at 0.7 of their distance, or a second source; DERIVED
  146 minutes at 4 s), then step 34 once its two conditions are met (a real step-34 capture shows no
  softening at a detached part such as the club, and the restoration uses a cutoff pinned from the gear
  and focus), then rungs on every fourth plane; (c) held chunks (Q11) or two nights with lens and stage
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
  `reviews/qh-atlas.md` "What limits the close-up". Owner pairs: `reviews/qh-capture/owner-pairs/`
  (step 17 | 34 | 51, self-aligned), `qh-capture/owner-pairs/pinned/` (pinned), with captions.

#### Q11: shoot a long close-up in held chunks (lowered)

- Where: host (the heating hold), planner.
- What is lost today: planes shot while the furnace runs lose some fine detail; a furnace start ruins the
  one or two groups that catch it.
- Evidence: MEASURED by the review per group: five running-furnace groups keep 0.87 to 0.91 of B2
  against the held trend (x1.10), the start group 0.55 (n = 1); B1 0.97 to 0.98; the furnace ran about
  7 minutes in 24. Held detail itself drifts: -0.18 % a minute, a slow focus drift of -0.11 to -0.16 lens
  units a minute (sign confirmed, few tiles). The lane's "x1.18" is replaced by these.
- Cause: house vibration and heat (ARGUED); the start is a different disturbance from the running.
- Proposed fix: spread a stack over holds (release, reheat, fresh hold with its settle, continue at the
  next plane) only after the seam test: one 64-plane slab shot as two chunks against one hold, lamp never
  cut; compare placement across the seam (`STREHL_PLACEMENT_CHECK`), the per-plane level step and native
  crops.
- Expected gain: a few per cent of B2 averaged over an unheld stack; the start-up planes avoided.
- Cost and risks: a seam (placement, a level step after a re-light of +20 %, focus drift).
- Confidence: medium on the loss; the no-seam claim is ARGUED and needs its test.
- Sources: qh-capture-01, sections 10.5 and 10.9; `reviews/qh-capture.md` "01", "The confounds",
  "Third look" section 3.

### 2.3 The engine

#### Q12: the read-ahead shelf can deadlock at the end of the fold

- Where: engine (`crates/strehl-raw-codec/src/preload.rs`, the fold's end in `merge_cmd.rs` 11469-11727).
- What is lost today: no picture. A render with a small read-ahead budget folds every plane and then
  waits forever: six of six attempts on two reactive-highlight captures at 512 MB. The desktop's fixed
  3072 MB is out of reach today, with little margin (DERIVED: worst case after `clear` about 2.8 GB).
- Evidence: MEASURED: the stalls (fold trace never printed); the same capture finishes at 2048 MB with
  identical masters; one discriminating render at 512 MB with `--refine-ca=off` (no preview hand-off
  thread) finished in 73.7 s. VERIFIED by reading: `take` removes the entry, so a file fetched twice (the
  preview's hand-off thread and the main prefetchers fetch the same first planes) is read again and never
  taken; `clear` empties the shelf but woken prefetchers and the hand-off thread fetch into it again;
  the last `fetch` waits on `CHANGED` forever and the scope's join waits on it.
- Cause: the mechanism is ARGUED from code with one discriminating run; no stack trace could be taken.
- Proposed fix: `take` leaves a `Gone` mark (no file read twice in a pass) and notifies `CHANGED`; `clear`
  closes the shelf for the rest of the pass (a pass generation passed to `fetch`); prefetchers check
  `stop` before each file; the hand-off thread carries the pass generation or is joined. Tests: a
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

#### Q13: give the four-shot group check a gain term

- Where: engine (`crates/strehl-core/src/pixel-shift.rs` `normal` and `Terms::normal`; the device mirror
  in `strehl-gpu`'s group check).
- What is lost today: a change of light between a group's members makes the gate refuse a good group as
  "offsets unmeasurable"; the plane is folded as one shot (1.04 to 3.3 times an assembled plane's noise
  there) and, because "unmeasurable" says a retake cannot help, it is not retaken.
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
- Expected gain: correct verdicts in unsteady light; a refusal says the true reason, so a retake follows.
- Cost and risks: rule 51 (one division); `structure` changes on passing groups too.
- Control: the planted moving subject (refused in both arms); a larger planted move was not run.
- Known ground: P4 (one-shot planes' noise), lane gate-windows' planted controls. New: the cause shown.
- Confidence: high (real frames, fix emulated by pre-division; the in-loop form not run).
- Sources: qh-raw second pass "The repeat set"; `reviews/qh-raw.md` section 1
  (`reviews/qh-raw/fallback-test-*.txt`).

#### Q14: the colour-difference smoothing lends colour across sharp edges

- Where: engine (colour carry: `crates/strehl-cli/src/merge_cmd/colour-carry.rs` `smooth_chroma` and
  `smooth_chroma_where`, run once at the write; the glint layer's copy in `glint-layer.rs` 1555-1566).
- What is lost today: within one or two pixels of an edge between a saturated surface and a darker one,
  the dark side takes the bright side's colour (down to negative red or blue) and the bright side loses
  some. On the moth: green put into the dark gaps between scales, the scale centres' yellow evened.
- Evidence: MEASURED on a render pair of the moth with the desktop's settings (default against
  `STREHL_CARRY_RGB=raw`), five native 400 px windows, OKLab x100 against the raw arm: dark side lent
  chroma x1.31 to x1.59 (shifts up to 3.7 / 3.9 in a and b, about two JNDs), bright side x0.82 to x0.91;
  the guided prototype x0.94 to x1.00. Its cost: colour noise on the bright side of edges and in hair 1.4
  to 2.1 times the default's (2.79 / 2.32 against 1.98 / 1.63 in one window). Ground stays black; real
  glint cores unaffected (the glint layer decides them). Seen at 1:1 slightly, plainly tripled.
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

#### Q15: highlights pinned in the shortest rung: name them, and optionally neutralise

- Where: engine (`crates/strehl-cli/src/highlight-fusion.rs`, the replacement step) and the Checks.
- What is lost today: where every rung pins a channel, the fusion only counts it (`c[4]`,
  `companion_near_pin`); develop's clip keeps the wrong hue ("keeps its hue direction"), and averaging
  leaves many such sites under the ceiling where the clip does not act. The owner is not told.
- Evidence: VERIFIED by reading (`highlight-fusion.rs` 3979-3993, `strehl-core/src/color.rs`
  `clip_highlights`). MEASURED: on every render in hand but the 12-05 capture, 0 or 1 such site.
- Proposed fix: a Checks line "highlights still clipped in the shortest exposure at N sites; colour there
  is not true"; behind `STREHL_HIGHLIGHT_PINNED_HUE` (default `off`, byte-identical; the lanes proposed
  this name and `STREHL_HIGHLIGHT_PINNED_CHROMA`), `white` sets those sites to the companion's pin in every
  colour. The hue rebuild the lanes proposed is lowered: unproven until a rendered pair beats white.
- Expected gain: the owner told; on 12-05-like captures white nearer the true green-white than violet.
- Cost and risks: one comparison the gather already makes. Real violet glints (the butterfly) must not
  grey: the control must include them and the dragonfly's blue eye.
- Confidence: high on the mechanism; low on the picture gain (not rendered).
- Sources: qh-atlas-06 fix (b), qh-raw-03 engine arm; `reviews/qh-raw.md` section 3 "The engine arm".

#### Q16: the restoration's square-root domain adds light to textured areas (lowered)

- Where: engine (`crates/strehl-cli/src/merge_cmd/optical-restore.rs` `channel`).
- What is lost today: where the restoration acts, green rises 2 to 4 % (light added, not moved); on the
  scarab the head is a touch more vivid green, on screen a slight deepening of the gaps between scales.
- Evidence: MEASURED by the review (128 px tiles, its own variance split): strongest tiles' mean G 1.034
  (scarab) and 1.039 (close-up) while the pixel median falls to 0.96; the surrounding ring 1.0012 and
  1.0034 (so not moved from neighbours); 80 to 97 % of the rise is the root's variance. A plant of known
  mean: linear arm 1.0000, square-root arm +0.12 to +1.45 %. Seen: side by side just visible on the
  scarab; not told apart on the close-up.
- Cause: a unit-DC filter on `sqrt(x + o)` keeps the root's mean, not the light's (VERIFIED in green; red
  and blue are moved by another stage, not shown).
- Proposed fix: `STREHL_RESTORE_LEVEL=keep` (default `as-is`, byte-identical): subtract a 4 px Gaussian,
  over non-glint samples, of restored minus the same kernel applied linearly, **weighted by the gate's
  own weight** so gated samples keep their unrestored value. The lane's ungated prototype must not be used
  as the measure (it moves unrestored dark gradients by up to 12 codes). The review preferred restoring in
  linear light; lane qh-shadow's draft (unreviewed) reports that a linear arm rings beside glints 13 times
  as often: do not build the linear domain until that is reviewed (section 2.7).
- Expected gain: gate-weighted, green -1.3 to -2.0 codes on texture on average, up to -5.5 to -7.3 at the
  1st percentile; at the edge of visibility side by side.
- Cost and risks: the owner may prefer the brighter texture (it reads as glitter): show, do not ship
  unasked. Rule 51 timings owed.
- Known ground: S2 A16 and qh-ground row 238 (the same root cause, proposed, never built).
- Confidence: high on the defect; low on its worth.
- Sources: qh-compute-02; `reviews/qh-compute.md` "qh-compute-02". Owner pair:
  [scarab head](../../experiments/quality-hunt-2026-12-18/reviews/qh-compute/owner-pairs/entry02-today-left-levelkept-right-x7350-y2600-384px.png)
  (left today, right gate-weighted), controls beside it in the same folder.

#### Q17: the depth sidecar should record the cover scale and the disparity scale

- Where: engine (`depth-guide.rs` `write_map`, `result.depth.json`).
- What is lost today: no picture. A consumer combining `result.depth.tif` with the RAWs or the aligned
  frames is off by about 1 % of the distance from the centre (20 to 30 plane px at the edges).
- Evidence: VERIFIED by the review: the offset is exactly `fit_to_cover`'s k (render logs 0.9872, 0.9907,
  0.9905, 0.9908; the lane's fits agree to 0.001).
- Proposed fix: write k and its centre, the disparity scale (the stack's disc growth per frame in plane
  px, or NA and um a frame) and the sign convention (index increases toward the camera) into
  `result.depth.json`. No switch: an added field.
- Expected gain: depth products (stereo, measurement) line up. Cost: none. Confidence: high.
- Sources: qh-depth-03; `reviews/qh-depth.md` verdicts and "What the engine would need to write".

### 2.4 Develop and export

#### Q18: the HDR display curve passes negative channels untouched

- Where: develop (`strehl-edit/src/image.rs` `developed_sample` 446-460; the desktop's HDR view uses the
  same function, `display-region.rs` 231).
- What is lost today: colours outside sRGB come out more saturated in the HDR export than the same
  picture's SDR rendition, most along silhouette rims and in dark gaps.
- Evidence: MEASURED on whole pictures with the owner's recipes: pixels with a negative sRGB channel moth
  7.7 %, scarab 6.6 %; dE OKLab x100 against the SDR Rec.2020 rendition, p95: moth 4.86 today, 2.81 with
  the odd extension; scarab 15.68 and 3.38; chroma at p95 x1.34 and x2.58 today. Where dense, the change
  is p50 0.6 to 1.1 and p95 2.4 to 4.3 (about one to two JNDs).
- Cause: VERIFIED: a negative channel is returned as is; the S-curve's slope is 0.45 above zero and 1.0
  below.
- Proposed fix: `STREHL_HDR_CURVE_NEGATIVE=odd` (default `pass`, byte-identical): curve the magnitude and
  keep the sign. SDR path untouched.
- Expected gain: HDR exports of saturated subjects agree with their SDR rendition; visibility UNVERIFIED
  (no wide-gamut viewing was possible).
- Cost and risks: the HDR look of saturated colour changes; the owner judges a pair (moth and scarab HDR
  exports, `pass` against `odd`) on his HDR display. It meets Q14 at the rims.
- Confidence: medium.
- Sources: qh-code-05; `reviews/qh-code.md` "qh-code-05".

#### Q19: the ground key's disc keeps a grey collar (lowered)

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
  key, which has no disc, on 3 (the dragonfly among them). Both agree on visibility. The code review read
  the edit files, so its count is taken. Today's Develop seeds the ground key on opening, so Q1 will put
  this collar on more pictures.
- Proposed fix: `GROUND_KEY_DISC=outline` (default `full`): the disc protects only the outline; the
  pedestal taken off in proportion to the membership (untested). Not urgent.
- Risks: faint translucent hair or wing membrane (untested; none in the owner's keyed pictures).
- Confidence: high on the measurement; low on the worth.
- Sources: qh-atlas-04, qh-code-06; `reviews/qh-code.md` "qh-code-06", `reviews/qh-atlas.md` "04".
  Owner pairs: `reviews/qh-code/owner-pairs/qh-code-06-*` (lift 4 and lift 0), `qh-atlas/owner-pairs/e4-*`.

### 2.5 The desktop's guidance

#### Q20: let Export proof the HDR Web file; one order for the zoomed-out view

- Where: desktop (`photo-export.rs` 268-273; `display-region.rs` 163-194 and 231).
- What is lost today: the owner cannot see the Web file's pixels before export, because `unsupported()`
  returns "HDR exports show the development" for any HDR preset. Zoomed out, the view develops a box
  mean, so it shows more light and more sparkle than the export at the same size.
- Evidence: VERIFIED in code (both). MEASURED on whole pictures with the owner's recipes (the moth): SDR
  view +3.9 % light and 4.7 times the pixels over 0.8 (2.8 times from the order, 1.7 times from the box
  filter); against the HDR Web file +2.1 % and 1.5 times the pixels over white. The scarab: no
  difference. Seen side by side on the moth.
- Proposed fix: render HDR presets in Export's Actual pixels through the export's own staged path; a link
  in Develop's footer "see the Web file's pixels". Do not add an export-size zoom stop (duplicates the
  fixed Export view) and do not switch the view's order in general (a full-size develop per slider move,
  about 1.5 s for 60 MP, fails rule 51).
- Expected gain: the owner judges sharpening (Q3) and sparkle on the file's own pixels.
- Cost and risks: an HDR preview render per Export visit; measure smoothness before and after.
- Confidence: high on the code; medium on how often it misled a choice (ARGUED).
- Sources: qh-ux-10, qh-ux-15, qh-code-03; `reviews/qh-ux.md` second look, `reviews/qh-code.md`
  "qh-code-03". Owner pairs: `reviews/qh-code/owner-pairs/qh-code-03-*`.

#### Q21: push the fresh stack's checks while the specimen is still on the stage (lowered)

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

#### Q22: one line that says the view may not be colour managed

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

#### Q23: mark the restoration Look when it exceeds its noise budget or borrows a fit

- Where: desktop Checks row for the restoration (fed by the render log).
- What is lost today: the close-up's log reads "detail: SAFE (budget ... at most 1.70 x) ... designed rise
  x4.15, even the widest target exceeds the budget, so it is used" and the row says Fine (fit on 9 tiles,
  66 near clipping). The green-gold scarab restored from the harlequin's stored cutoff (another
  magnification) because its own fits all stopped at the 0.900 limit; the row says "could not measure its
  own" but not why.
- Evidence: VERIFIED from the logs (`n11-decode8/log.txt` 3319-3325, `ggs/log.txt` 6004-6018). Size in
  the picture not measured.
- Proposed fix: mark Look when the designed rise exceeds the budget (a threshold already in the engine);
  say "its own fits reached the limit" when that is why a stored fit was used.
- Confidence: high on the facts; the picture cost is Candidate C4.
- Sources: `reviews/qh-ux.md` "The two notes without entries", qh-ux section 9.3.

#### Q24: compute "Range covers the subject" from the depth map, and mark it

- Where: desktop (`app-station-stack.rs` 1341-1347 `checks_of`; `run-record.rs` 416-433).
- What is lost today: the row reads whatever the rail last painted: headless it always says "No recorded
  detail to place"; windowed it can lag a frame or follow the Lens's chosen detail size. It carries no
  mark, so a stack that ran past its subject is never flagged.
- Evidence: VERIFIED in code; seen twice on replayed renders. Measure tested by the review on 112
  simulated cuts of 8 owner stacks: the share of subject tiles sharpest at the end plane, end planes read
  densely, at 0.005 caught 32 of 36 real losses with 0 of 53 false alarms (the lane's ratio: 25 of 36
  and 2 false alarms). No ordinary owner stack was cut; the calibration already finds the ends.
- Proposed fix: compute the row once per render, off the paint path, from `result.partial.depth.tif`
  (with a floor on the cell's peak contrast, not yet validated); mark Look over 0.5 % with "N % of the
  subject is sharpest at the last plane: it may go on past End". Let the calibration's in-focus Warn
  reach the pre-flight strip (Q26). No setting.
- Expected gain: low; a backstop for a hand-narrowed range or a skipped calibration.
- Confidence: medium on the corrected measure (8 runs, simulated cuts; thin structures invisible to it).
- Sources: qh-ux-02, qh-ux-08; `reviews/qh-ux.md` "qh-ux-02", "qh-ux-08".

#### Q25: build the clip marks from the view's own tiles

- Where: desktop (`edit-workspace.rs` 1294-1327; `image.rs` `render_region_sdr8`).
- What is lost today: the clip mask point-samples one master pixel per 1024 px output cell: its area is
  right on average but it shows 10 to 20 % of clipped spots (1.9 to 2.6 % of those of 1 to 4 px), and the
  marks alias with the crop. The keyed ground floods the shadow mark by design.
- Evidence: MEASURED with the coded rule on three fresh renders (`reviews/qh-ux/s09-mask-as-coded.txt`).
- Proposed fix: marks from the view's tiles, exact at the zoom shown, computed on a task off the paint
  path; leave the keyed ground out of the shadow mark. Confidence: medium; loss not shown on a picture.
- Sources: qh-ux-06, qh-ux-09; `reviews/qh-ux.md` "qh-ux-06", "qh-ux-09".

#### Q26: pre-flight should carry the in-focus warning, and the step line's tone should follow its rule

- Where: desktop (`capture-preflight.rs` 300-340, 405-475; the review card).
- What is lost today: the chips report readiness only; the calibration's "the marks leave part of it out"
  warning stops at the plan view; the review card's step line is amber for a step the tool's own table
  calls safe (step 7 against 6, width / 5 rule), which trains the owner to accept by habit.
- Proposed fix: the in-focus Warn as a non-blocking Look on the Bounds chip; the step line amber only past
  width / 5. No chip for differences the tool calls harmless. Confidence: high on the code; gain low.
- Sources: qh-ux-03; `reviews/qh-ux.md` "qh-ux-03" and missed item 5.

#### Q27: say when a picture was rendered with an older engine

- Where: desktop (library state line).
- What is lost today: the owner's published set has not caught up with the product (Q1) and nothing says
  so. Fix tags per fix were lowered: almost every predicate is true of almost every picture, so they
  would become wallpaper.
- Proposed fix: a dated fact in the existing state line: "Rendered with the engine of 2026-12-07; the
  engine has changed since", with Render again; tags only for fixes whose release showed a visible change
  at the owner's export size. Confidence: high that the files are stale; the mark is the owner's call.
- Sources: qh-atlas-05, qh-ux-13; `reviews/qh-atlas.md` "05", `reviews/qh-ux.md` "qh-ux-13".

#### Q28: the phone page says less than the host knows (low)

- Where: `crates/strehl-capture/web/app.js` and `index.html`.
- What is lost today: no exposure problem shown, a cap release shown as "{name} released", only
  `retakes.off`, a step field that takes any value. VERIFIED in code; not exercised in a browser.
- Proposed fix: as the lane's (page weight only). Worth depends on whether the owner watches long captures
  from the phone (open question). Confidence: high on the code; gain low.
- Sources: qh-ux-04; `reviews/qh-ux.md` "qh-ux-04".

### 2.6 The site's delivery (outside this project's delegation: a proposal for the owner)

The site lives in the monorepo; nothing there was written. These are offered to the owner only.

#### Q29: the site's HDR sizes lose visible texture

- Where: the monorepo's `build_travel_assets.py --hdr-only` (swscale Lanczos on PQ codes, libaom crf 25,
  cpu-used 8); it builds the HDR sizes of the macro album and of 538 travel photographs.
- What is lost today: at 1:1 the published large file smears the white scarab's scale rows and bristles
  and flattens the longhorn's tufts; at the medium size (an HDR phone's tile) the loss is clear.
- Evidence: MEASURED on the published files (the site's commands rebuilt all twelve derivatives byte for
  byte): ssimulacra2 under view203 against a linear Lanczos reference, large: site 59.1 (white scarab) and
  71.3 (longhorn); a zscale linear resize at crf 16 73.5 and 82.1 at 2.7 and 1.9 times the bytes; medium
  site 55.9 / 67.1 against 72.4 / 82.1; thumb +27 / +23. At the large size the encoder rate is the main
  stage; the resize space is worth 0 to 2.6 at equal bytes under view203 and 6 to 13 under a PQ-weighted
  mapping, more at the medium and thumb. Ground stays black in every arm.
- Proposed fix: one `-vf` and one `-crf` change: zscale to linear (`npl=10000`), zscale Lanczos, back to
  PQ, `yuv444p10le`; crf 16 at cpu-used 8 (crf 20 if bytes matter). No Strehl change.
- Cost and risks: HDR bytes 1.5 to 2.7 times (the white scarab's large 0.36 to 0.99 MB, still under the SDR
  large's 1.5 MB); every HDR derivative's hash changes (a full re-upload). Highlights over 203 nits are not
  seen by view203: an HDR screen look is owed.
- Confidence: high that texture is lost and the rate is the main lever; medium on the resize share.
- Sources: qh-export-01; `reviews/qh-export.md` "qh-export-01". Owner pairs:
  `reviews/qh-export/owner-pairs/1-hdr-sizes/` with `captions.txt`.

#### Q30: the site's SDR sizes are a tone map, not the desktop's picture

- Evidence: MEASURED on the published white scarab: ssimulacra2 10.2, light 0.646; shadows lifted about
  2.7 times while the top is cut to about 0.62; the site branch on candidate 19's SDR export: 83.4, light
  1.004. Seen: very visible at 1:1 (grey and flat today; white, crisp and black on the branch).
- Proposed fix: merge the site's SDR branch and export the SDR partners (the owner's open decision);
  optionally read the 10-bit SDR export at 16 bits in the branch (its darkest band keeps 0.80 of the light).
- Known ground: `experiments/frontier-impl-2026-12-10/site-sdr.md` round 1. Confidence: high.
- Sources: qh-export-02; `reviews/qh-export.md` "qh-export-02"; `reviews/qh-export/owner-pairs/2-sdr-sizes/`.

#### Q31: a denser linear ladder for phones, after Q30 (low)

- Evidence: MEASURED on models of a browser's reduction (Mitchell, and mipmaps with bilinear, on code
  values; that browsers reduce on code values is ARGUED from their documentation): about 6.5 points and 2
  to 4.7 % of the subject's light lost at a phone's lightbox beyond a linear control; a lightbox srcset
  with today's medium is worse (75.4 / 78.4); rungs at 1280 and 2048 made in linear light gain about 3.5
  points on phones, nothing under the mipmap model on a desktop.
- Proposed fix: only after Q30: add 1280 and 2048 rungs and a lightbox srcset that keeps the large for
  zoom. Storage about 1.3 times. Confidence: low to medium.
- Sources: qh-export-04; `reviews/qh-export.md` "qh-export-04".

### 2.7 Pending: lane qh-shadow

Lane `qh-shadow` (branch `impl/qh-shadow`, b38b20e12 at the time of writing, still working, not reviewed)
runs qh-compute's open tests on the night 11 close-up. Nothing from it is in sections 1 to 6. Its open
questions, for the coordinator to fold in once it and its review land:

1. Deep body tones: is grain visible at native scale or at the Web size, and does a denoiser told the
   local variance beat a blind one without taking fine detail from dark areas?
2. Averaging and placement: does the fold average repeat groups at one plane like a plain mean, and is a
   finer step worth as much as more groups per plane at equal time? This bears on the compute review's
   finding that averaging six groups through today's engine gave up green fine detail (section 4).
3. The veil beside hairs: is there a veil at the close-up's depth steps that the fold keeps?
4. Red's own focus at 2.8x: is red's offset in B2 widths above M1's 0.39 to 0.48 (F3's reopen line)?
   This settles Candidate C2.
5. The restoration in linear light (`STREHL_RESTORE_DOMAIN`, a default-off switch on its branch): does it
   remove Q16's level shift without ringing beside glints? Its draft reports ringing 13 times as often;
   until reviewed, Q16's gate-weighted correction is the only fix to consider.
6. The repeat, settle and dark sets: motion inside a four-shot group at 2.8x, and whether the groups that
   moved most are softer.

## 3. Candidates

Real leads that are not confirmed. Each says what would settle it.

- **C1. An LED fibre source.** Confirmed only as an argued case: the steadiness half is strengthened by Q9
  (the wander is inside the lamp unit), the quantity half rests on maker figures (1.83 times the light;
  8 s to 4.4 s; colour changes luminance noise only 2 %). Settle: session S1 first, then a loan unit's
  ripple and wander measured as in night 11's `F` and `C` sets.
- **C2. Axial colour in the four-shot path.** Measurement confirmed (qh-raw review: red +2.14 planes
  behind green on the close-up, IQR +1.35 to +2.85, null +0.02; red keeps 0.941 of its amplitude at green's
  plane); `STREHL_AXIAL_CA` is refused with colour carry. Gain not rendered. Settle: qh-shadow test 4, then
  a carry-path prototype pair on the close-up with the R-G fringe measure.
- **C3. A lateral-colour residual near the frame's edges.** qh-atlas-07 was lowered: its indicator reads
  1.23 on a neutral blur; split by side, blue is displaced toward the centre at both edges (1.39 to 2.46
  inward against 0.82 to 0.87 outward), visible at +4 stops and at T1 x6 only. Settle: lateral colour
  measured per focal plane near the edges against the global profile.
- **C4. A restoration cutoff pinned from the gear and focus.** The close-up's cutoff moves 10 % between
  renders of the same capture (joint fit 0.460 lifted by a blue fit of 0.764 in the full render; 0.424
  and 0.416 in the step arms), none passing the store's screen; the green-gold scarab's own fits sat at
  the 0.900 limit. ARGUED from logs. Settle: restore the close-up with a stored cutoff against today, and
  the green-gold scarab with its own capped fits against the borrowed one, native crops judged.
- **C5. Cleaning the band past the optical cutoff.** Safe and invisible (compute-01 lowered). Its content
  is made by the squaring, so a kernel-side stopband cannot remove it; only a filter after the squaring.
  Gain: an HDR export 1.7 % smaller (lane). Settle only if bytes matter.
- **C6. A per-window, per-frequency restoration.** -32 % fine-band noise power on texture, invisible;
  part of the "noise" is plane differences between the half-stacks. Low worth. Settle: a pair at native
  scale on a glint-heavy subject (it may shrink the ring beside glints).
- **C7. The gate withholds some signal.** About 10 % of subject tiles (faint 8 %, middle 2 %) carry signal
  the noise gate withholds (S/N 0.88 per half-stack at 0.15 to 0.30); whether restoring it shows is not
  measured; lambda 0.33 put grain on the ground. Settle: a gate driven by the half-stack S/N on faint tiles.
- **C8. Gates that judge texture with the photon model alone.** On textured tiles two RAWs of one plane
  differ by 1.27 to 1.6 times the photon model, growing with detail and time apart (sway, slow change).
  The restoration's and the fold's gates read that as signal. Settle: the gate's decisions on the repeat
  set with the model against with the measured excess.
- **C9. A stereo pair or wiggle from the depth page.** Geometry confirmed (sign right, vertical disparity
  p95 0.16 to 0.29 Web px, far ground black); faults: wells push glossy stripes 8 frames deep as pocks
  (2.35 % of the green-gold scarab's interior cells; clamped in the review's x2 pairs), glints glued to the
  surface. Half the natural stereo angle at the lens's scale. Settle: the owner's look at x1 against x2
  (`reviews/qh-depth/products/`, `qh-depth/products/`).
- **C10. Views from inside the aperture.** Lowered: the parallax test is circular; on smooth surfaces the
  views are a depth-implicit warp; on a ray-exact synthetic they recover about half the contrast of hidden
  ground and about 40 % of a one-sided glint; on real data softer and noisier (0.79 and 0.58 of the two
  finest Web bands), ground not black. Settle: a hair over a deeper textured surface, the side view
  checked against a capture from a tilted camera.
- **C11. Hot-site trails.** Lowered from a negative: 13.9 % of the close-up's ground specks lie on the
  radial trails of 781 hot sites over 20 DN (placebo 1.1 %), drawn by the coverage scale and per-plane
  placement; at the keyed develop and the export sizes they reach the picture only in a few places of glow.
  Settle: reopen a stored hot map by shutter time (P5) if the owner lifts or keys less of the ground.
- **C12. Insurance for the glint layer's weight cap.** The cap holds on the owner's pictures, but the moth
  reaches 0.76 of it; a glint about 15 % brighter would bind it. The prototype scale 2^-24
  (`STREHL_GLINT_LAYER_SCALE_LOG2`, branch `impl/qh-code`) left the moth's master identical. Settle: a
  render of the brightest ladder stack with the scale, bytes compared.
- **C13. A straightened crop resamples twice.** Confirmed mechanism; at full size 0.705 / 0.585 of the
  power at 0.35 to 0.5 cycles/px; at the Web size 0.99 to 1.02; no photograph in the library is
  straightened. Settle: only if the owner straightens; clamped Lanczos 3 for the turn is cheap.
- **C14. Coloured specks on fine hairs and on the close-up's unkeyed ground.** Seen by the atlas review
  (single green or red points along the butterfly's dark hairs; red and green dots on the close-up's
  ground at +4 stops); cause not tested. Settle: two single four-shot planes at that depth, same crop;
  real colour is in both, noise is not.
- **C15. A residual grid on glints and in smooth defocus.** MEASURED (68 to 156 times the box median on a
  green scarab glint; 210 times in the close-up's defocus), not visible at T1. Settle: `period2.py` with
  `STREHL_SITE_LIFT` on against off on those boxes.
- **C16. Firefox on an HDR Mac shows the site's HDR sizes dark.** ARGUED (export review, from Mozilla bugs
  1751217 and 1793091 and the site's `(dynamic-range: high)` query); the PQ download is dark in Firefox
  everywhere. Settle: Firefox on an HDR MacBook. Fix options: gain-map sizes, or an SDR download.

## 4. Negatives

Doors closed with evidence. "Lane only" means the review did not re-check it.

Capture and the sensor:

- True 14-bit at every exposure the owner uses, including the electronic shutter's short rungs: every code
  between the 1st and 99th percentile used (lane only). Reopen: a firmware change.
- Camera RAW settings clean in all 146 stacks (uncompressed 14-bit, every NR, SteadyShot and lens
  correction off; the mechanical shutter never fires) (lane only). Reopen: a by-hand change on the body.
- No long-exposure spatial filter up to 8 s; the 8 s readout's extra dark variance (+46 %) is 1.5 % of
  the variance at 100 DN (lane, not contested). Reopen: shutters over 8 s.
- Dark level does not drift with heat (0.20 to 0.44 DN); warmth adds about 1,757 sites just over 20 DN.
- The injected noise model holds in like quantities: 0.90 to 0.99 (review) and within 1.5 % in sigma
  above 500 DN at 1, 3.2 and 8 s (lane). Reopen: a new body or ISO.
- Linear to the container maximum within 0.4 % for red and green (review); blue within 0.6 % on two other
  runs (lane, not checked). Moving the white level from 15360 is not worth it: on fused stacks the
  hand-over completes at 14796 raw; it would shift every saved master-unit value by 6.9 %.
- ISO 400 or a shorter shutter at the close-up buys only time: SNR 21.0 at 8 s against 10.8 (2 s ISO 400)
  and 10.7 (2 s ISO 100), ratio about 1.92 to 2.0 (confirmed); the second conversion gain buys about a
  tenth of a stop in the darkest 1 to 5 % of the subject, a fifth in its darkest red and blue, at two stops
  of headroom. Reopen: tones under about 50 e- that matter.
- A bluer light changes luminance noise by 2 % (DERIVED, lane). Not worth a session for noise.
- Plane-level steps from lamp dips do not show: a planted step is faint at 11 %, marginal at 5 %,
  invisible at 2 %; the real stack's worst reaches the master at about 2.4 %. P1 stays stopped. Reopen: a
  render pair on smooth tone that shows a step.
- Member colour from a lamp gain after colour carry: about 0.014 % (review; the lane's 0.007 % halved the
  sampled kernel's passage). Nothing.
- Member off-grid placement is motion during the group (0.24 / 0.32 / 0.43 photosite at 8 s grows with
  member order), not a fixed-pattern lock.
- No ring-down after an approach or a move at 2.83x (qh-capture-04 withdrawn; not re-measured).
- Placement at one plane over an hour under 0.3 photosite; a running furnace moves it 0.15 (lane).
- Lucky selection at 2.83x: per-group B2 varies 1.4 % and follows time, not the lamp (r -0.06).
- Sixteen shots, dither or super-resolution add nothing at the close-up: no green signal past 0.43
  cycles/px in single RAWs (confirmed). Mid focus is open: green signal reaches 0.50 there.
- Processing the close-up at reduced resolution frees 18 to 23 % of pixels at most (confirmed).
- Averaging several groups per plane through today's engine lowers noise (0.34 to 0.48 for three times the
  frames) but gives up green fine detail (0.30 to 0.40 cycles/px signal 0.35 to 0.43 of two groups'); cause
  UNVERIFIED (drift over minutes, or the fold's choice). Reopen: a within-plane average registered group by
  group over seconds; qh-shadow test 2.
- Rungs that caught nothing cost 0 to 3 % of capture time (lane). Not worth a rule.
- Ends of the owner's ordinary stacks: none was cut (review, 8 stacks); the five flagged runs were rig or
  test runs at the close-up.

The engine:

- The coverage scale is not a second resample: it rides in the one gather pull (`align_cmd.rs` 3033-3042,
  VERIFIED to the line). Against `--cover=crop` it costs 2 to 5 % of amplitude at 0.3 to 0.4 cycles per
  scene px at native scale, mostly through the restoration's choice of target, and nothing at the Web size;
  crops not told apart. Keep `scale`. **Lane only: qh-code's third pass was not reviewed.**
- A ladder rung's double pull is real and not visible: cores sit above the export's peak; the touched
  2-photosite ring shows no difference at 1:1 or 4x. Reopen: an export peak over about 10 times white.
- The restoration's blue cutoff costs nothing visible: on the moth dE OKLab x100 p99 0.23 to 0.63, no
  pixel over 2, although blue's band power moves up to 8.6 %.
- The glint layer's weight cap does not bind on the owner's pictures (moth 0.76 of it; see C12).
- Pyramid phase and borders, f32 accumulation, companion variance, u16 rounding, device against host
  arithmetic (a test-coverage gap noted) (lane only). The lane's square-root-domain negative is about the
  noise's variance (+0.06 DN); Q16 is a different, larger effect of the signal's variance.
- The per-frame zero clamp after black (A20): 0.15 to 0.20 DN on the real ground; survives only inside the
  key's collar (lane only).
- The lossless archive restores exactly (812 archives verified; hashes equal the receiver's); the
  calibrated compact format's largest error is 0.46 sd at 2000 DN (lane only).
- Site lift's prediction: nothing beyond its spec's known glint-foot misprediction (lane only).
- Leads closed by known ground, a fair reading (review): F3 colour focus (three acceptance lines failed),
  F4 (not visible at native scale), F5 (about 6 % of a hair's contrast), the halo correction erases hairs.
- Ringing beside edges, lateral colour fringes per tile (median 0.00 to 0.05 px), clipped plateaus at the
  export's peak, banding in 10-bit exports, specks on the keyed ground, doubled edges, soft islands: none
  at the owner's sizes on five subjects (atlas lane; the atlas review found the same on its crops).
- A ground matte from focus evidence cannot replace the level key (confirmed): evidence alone zeroes
  140,912 to 149,720 lit pixels; the union with a level cut is today's key nearly; the collar claim is
  lowered to the prototype's reach. Relief and relighting from depth: blotches where the depth fails
  (confirmed). A coverage map from depth peaks: does not separate out-of-range from untextured (not
  checked).

Develop, export and the desktop:

- AVIF signalling (Kr/Kb, full range, PQ constants) survives a decode by libavif (VERIFIED, review).
- Mitchell resize: no negative samples after `hdr_gamut`; no dark rings at the Web size (review).
- Strehl's own encode costs nothing measurable: 94.9 to 95.4 ssimulacra2 against its uncoded rendition.
- No banding in 10-bit files; a dither before 8-bit gives no gain (88.6 against 88.8); the refused dither
  item stays refused (review). 10-bit PQ without dither: nil on these subjects (lane).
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
- A within-plane average registered group by group over seconds (see the averaging negative).

Engine and computation:

- A spatial ground key from distance to the in-focus silhouette (the depth map): the outline at +4 stops,
  dim setae at T1, on the green scarab and the weevil.
- The local restoration design near glints: R3's reading 2 on a stack with glints 40 to 50 times the body.
- Depth-dependent restoration strength: delivered gain against distance to the nearest frame's focus.
- Edge-aware regularisation of a per-pixel depth for a warp: cracks under 2 % with silhouettes on setae.
- Aperture views of a whole full-body picture (a streamed sum, not a 12 GB volume), shown beside C9's pair.
- A matte from the aperture views' parallax: hair pixels cut on the harlequin.
- True measurements and a 3-D scale bar: a ball or stage micrometer stacked on the rig; needs um per lens
  unit (the Setup page's open item). The disc growth as a calibration of um a frame: a target of known depth.
- The 15 % parallax shortfall: views at u 0.9 and 0.5 on a tilted flat textured target.
- Depth-of-field re-rendering for separation: one picture shown to the owner.
- Seeing behind thin structures from a side view: a hair over a deeper surface at the close-up.

Develop, export, desktop and site:

- "Soft spots" from the depth map's peak contrast: plant a blurred plane in a copy of a stack.
- Power-down ordering (camera off about 30 s before the verdict): time it on a replayed run; ask the owner.
- A/B of two renders at the same viewport (S1 U24).
- Codec loss in the Export preview for lossy presets: time one tile's encode-decode round trip.
- Exposure level on the phone page: one line from `exposure.problem`.
- An in-flight near-end reading after about 10 planes (Q24 part c), after the depth-map version has run.
- One gain-map AVIF per size for the site; an SDR or gain-map "Full resolution" download; 10-bit SDR
  sizes or libaom `tune=iq`; real browser rescale kernels at DPR 1 to 3; a larger file or tiles on deep
  lightbox zoom (past about 2.1x on a desktop it magnifies the 3200 px file); the HDR sizes on a real HDR
  screen.
- An "export again" count: a script over `projects.json` of exports older than D1, site lift and the
  ground-key seeding.
- The read-ahead stall in the owner's desktop on the butterfly (a test instance with copied settings and
  about 45 GB free).

## 6. Sessions that need the owner or the rig

In order; each says what it decides.

1. **The monitor, one minute (owner).** Read the AW3423DW's preset and colour space, or compare one JPEG in
   Strehl's Export preview and in Edge. Decides Q2 and whether past colour choices need a second look.
2. **The pairs, on the owner's HDR display (owner).** Q1's re-stacks before replacing files; Q3 (threshold
   0.009); Q4 (ladder capture); Q16 (level kept); Q18 (odd curve, once built); Q19 (no disc, lifted);
   C9 (stereo at x1 and x2). Decides each default.
3. **S1, the light as it stands (owner, 15 min).** The lamp's step and aperture, each guide's distance,
   a survey at 0.7 of the distance. Decides Q10's light lever and how old the lamp is (Q9, C1).
4. **A close-up calibration pass after Q7's fix (rig).** Decides whether calibration finishes at 2.83x.
5. **The seam test (rig, about 2 x 45 min).** One 64-plane slab in two held chunks against one hold, lamp
   never cut. Decides Q11 and any stack across holds or nights.
6. **A real step-34 capture (rig)** with a pinned restoration cutoff, judged at a detached part like the
   antenna club. Decides Q10's step lever.
7. **An aperture compare at the close-up that judges f/11 (rig).** Decides the aperture at 2.83x (day 10
   judged f/8 over f/5.6; f/11 had one tile).
8. **Render pairs (no hands):** Q13's fix in the loop on the repeat set; a planted ripple band through
   the hand-over (Q8); C4's stored cutoff on the close-up. Decide those fixes.
9. **S3 stray light, S2 the sheen pair, S4 a colour target, S5 a second direction (owner, 15 to 20 min
   each).** Decide the ground's own light and glare, a sheen control, the colour matrix for this lamp, and
   direction channels.
10. **Firefox on an HDR Mac (owner's device).** Decides C16.
11. **A tilted-camera capture as ground truth (rig, later).** Decides whether C10's views are more than a
    warp on real data.

## 7. Corrections made during the round

Claims relayed or recorded and later overturned. Do not resurrect them.

- "The reactive highlight rung never fired in the owner's stacks because the PC was not checking": the
  four "not checking" stacks were agents' scripted rig runs; the owner's react stack (12-06) was checked
  and took no reaction because no check reached 64 pinned quads.
- "The reactive 1/8 s fired on 32 of 32 ladder planes on night 11" (rig record's "reactive 1/8 s"): it was
  the plan's fixed second rung (`shorter`); the journal has no `highlight_reaction` event. The owner's
  "reactive 1/200 s" is also the fixed `shorter` rung.
- "Views from inside the aperture are true second viewpoints, with no depth map": the parallax test reads
  the shear applied, not the lens; the products used a per-pixel depth; on smooth surfaces they are a
  depth-implicit warp.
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
- "The Web export gets 0.73 to 0.75 of SDR's sharpening": 0.79 to 0.81 on whole pictures with the owner's
  recipes; the lane's coding switch is the wrong fix.
- "The zoomed-out view shows six times the sparkle": 4.7 times in SDR (2.8 order, 1.7 filter), 1.5 in HDR.
- "Ladder cores take the rung's value": cores and a 2-photosite ring; the cores sit above the export peak.
- "The ground key's collar costs 8 % of the edge light": that is the pedestal; the dragonfly was measured
  with a key the owner did not use.
- "The glint cap never binds because the tap reads member 1": the tap reads the fold's fused energies; the
  cap holds with a 0.76 margin.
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
- "Phones see 67 against 94, 12 % of light lost": the moth only; the "94" was a rendition no page delivers.
- "The Web file is what the site receives" (qh-ux review): the site builds from the full-size export.
- "The aperture views agree 82 to 96 % with the disc": that checks the implementation, not the physics.
- "The 15 to 18 % parallax shortfall is the pupil's edge": it moves with the kernel and the estimator; the
  hypothesis is not needed.

## 8. Faults in candidate 19 and in the test set-up

Candidate 19:

- The close-up calibration survey cannot finish (Q7): the cluster never counts, the 45-unit default
  width, the frame count not fitted, a 720 s limit the plan already knows it will exceed.
- The latent read-ahead deadlock (Q12): out of reach at the desktop's 3072 MB, with little margin.
- "Range covers the subject" reads the painted rail (Q24); "Stacked X" and the Stack mark read Fine with
  Looks (Q21); the restoration row reads Fine over its noise budget (Q23); Export cannot proof HDR
  presets (Q20); the Library's "To check" counts only failed renders (Q21).
- "Offsets unmeasurable" names a lamp-dip refusal wrongly, so no retake follows (Q13).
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
- Managed power lit the lamp for every run of the first dark set (those "darks" are lit repeats, kept and
  marked); the next dark set left the lamp's plug cut, so the first close-up pass found nothing in focus.
  The rig scripts now switch managed power off for darks and put the plug back.
- The round's lean read-ahead (512 MB) is what exposed Q12; the brief's 1024 MB was not tried.
- An offscreen screenshot of the plan view cut off the cap line (the panel's visible part ends above it);
  the line was read through the control interface instead (pass).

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
- **Guided?** The guided colour filter (Q14), a trade of edge colour for colour noise. Default: no until
  the noise-model version and a pair.
- **Level?** Take back the restoration's added light (Q16). Default: no; it reads as glitter.
- **Collar?** Remove the ground key's disc (Q19). Default: no; invisible at normal brightness.
- **Mark?** A dated "engine changed since" line on older pictures (Q27). Default: yes, the dated fact only.
- **Phone?** Do you watch long captures from the phone (Q28)? Default: assume the desktop.
- **Site?** Linear resize and crf 16 for the site's HDR sizes, and merge the SDR branch (Q29, Q30).
  Default: yes.
- **Stereo?** A stereo pair at the lens's scale or twice it (C9). Default: look at twice first.

## 10. Records

Branches are pushed to the public remote as `frontier-impl/<lane>`. Heads read with `git rev-parse
--short impl/<name>` at about 06:45 on 2026-12-18. Records are on this branch under
`experiments/quality-hunt-2026-12-18/`.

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
| Shadow (running) | `impl/qh-shadow` | b38b20e12 | not on this branch |
| This log | `impl/qh-log` | see its last commit | this file; [INDEX.md](../../experiments/quality-hunt-2026-12-18/INDEX.md) |

Prototypes and tests in product code stay on their branches (none is merged):

- `impl/qh-code` 1a57b0bde: ignored failing-input tests in `crates/strehl-edit/src/qh-code-tests.rs` and
  `colour-carry.rs`; the default-off `STREHL_GLINT_LAYER_SCALE_LOG2` in `glint-layer.rs` (C12).
- `impl/qh-review-code` 5c4ef91d8: the review harness `crates/strehl-edit/src/qh-review-code-tests.rs`.
- `impl/qh-review-raw` 5ad8e0c77: `qhr_gain_fallback` in `crates/strehl-cli/src/pixel-shift-offsets.rs`
  (Q13).
- `impl/qh-export` e1a2c15dc (and its review): `crates/strehl-edit/examples/qh-export-probe.rs`.
- `impl/qh-shadow` b38b20e12: `STREHL_RESTORE_DOMAIN` in `optical-restore.rs` (section 2.7).
- `impl/rig-night11` 338cd8535: the night's rig scripts under
  `experiments/frontier-impl-2026-12-10/rig-night/`.
