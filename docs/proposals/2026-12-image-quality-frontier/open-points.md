# Strehl image-quality frontier: open points and known inconsistencies

Part of [the image-quality frontier plan](../2026-12-image-quality-frontier.md) (2026-12-10). What the
records leave unsettled, stage by stage, and where two records disagree and which figure the plan
follows. Written by the passes that turned each record into its specification file.

## Capture

### Open points

- C1: the equal-time pair was rendered once, with the gate as it is; the 3.2 s stack won by more than
  its light because the dim 1 s groups fail at the gate. The pair has to be rendered again once P4's
  offset measurement is in, and that render is the default's acceptance (agreed by the owner).
- C1 and P4: a longer group gives the stand more time to move between shots. What that costs after an
  exact assembly is bounded, not measured.
- C3: the probe reads the minute it runs in; a stand whose state changes (a furnace) needs C8's trace
  beside it. (2026-12-11: and as a ratio of a long exposure to a short one it cannot see a disturbance
  faster than its short exposure at all; capture.md C3, "Correction".)
- C5: the cause of the lamp's long unsettled episode (at least 01:46 to 03:19) is not established.
  Whether twenty frames in 40 s predict a stack's steadiness is not tested. No power rule is built
  (the owner's decision of 2026-12-10).
- C8: nothing of the holds is built. The furnace finding is one house, one stand, two starts, with
  no furnace stop inside a series; the mechanism is not known. Whether the member positions P4
  measures track the blur inside an exposure closely enough for the stillness trace rests on one
  pair of series (1 s, furnace on against off).
  (2026-12-11: the holds are built behind their settings; "Measure this hold" compares phases at one
  shutter; the stand took about eight minutes to settle after a furnace stop; capture.md C8,
  "Amended". The trace does not see the furnace at 3.2 s: positions averaged over an exposure cannot
  show blur inside it; reviews/c8b.md, section 6.)
- C8: the watchdog is specified for three platforms and tried on none. (2026-12-11: Windows tested;
  the Linux host compiled and its tests run on the Pi with the systemd timer, 179 passed; macOS not
  run. linux.md in experiments/frontier-impl-2026-12-10/.)
- The capture host's start and end marks were left set at 55760 and 56780; the driver has no command
  that unsets them.

## Before the fold

### Open points

- The lamp after an off-on cycle read 0.24, 0.18, 0.13 and 0.12 % at 7.5, 25, 40 and 60 minutes (lamp
  series 4 to 7). Whether a cold managed start is always milder than a warm re-light (corpus stacks
  0.26 to 0.74 % rms against 1.7 % on the night) rests on those stacks and one re-light.
- P4: the exact assembly's Python prototype passes on planted data and on the 19 real pairs where its
  inputs were sane, and reads tens of times the noise on the other pairs; the cause was not found and
  is the first thing to run down. Nothing of P4 has run in the engine. (2026-12-11: closed. The cause
  was the score's 1 px registration limit, not the estimator or its positions; the exact assembly is
  built behind `STREHL_PIXEL_SHIFT_ASSEMBLY=exact`; before-the-fold.md P4, "Amended".)
- P4: that the error two gate-assembled planes still carry is the cubic pull at the assembly (P3
  inside the group) is ARGUED from a derivation and a Python assembly; the engine test is P3's kernel
  through `fusion/member.py`.
- P4: whether the focus move adds to the first shot's displacement is not separated (member 2 sits
  0.30 photosite off in focus stacks, 0.17 to 0.25 in repeat series); the settle series is owed.
- P6: the filled blue rows are measured on flats of one body at two ISOs. What they do in a picture
  is not measured, and whether other bodies of the model share the rows is not known. (2026-12-11:
  520 of the 3168 blue rows, the same from ISO 100 to 6400; the variance factor changes at ISO 400;
  before-the-fold.md P6, "Amended". Other bodies: still not known.)
- P1: the diagnostic hook was rendered on the device fold only; the delta plant on one subject; a smooth
  glossy surface in focus and the colour term in a master were not measured.
- P1: level changes slower than about 15 planes cannot be split between lamp and through-focus trend
  without sentinel groups; `wander` leaves them in.
- P1 step 10: which frame the ladder's hook decodes for a four-shot group, and which exposure's level a
  rebuilt group carries, are not stated by the lane.
- P2: no hit and no trail was found on a subject; one of 26 specks was traced; neither test was run or
  timed; part 1's witness (adjacent planes, or the group's other three members) is undecided.
- P2: a fixed pattern common to the planes (fusion.md 3.6: about 10 / 7 / 2 % of one plane's noise power
  on the ground) is a different term. The fusion lane assigns it to dark and flat calibration; P5 now
  specifies that calibration and measures first.
- P3: no engine render of the arm; the pattern was measured on the restored butterfly master only; why
  Keys -1 lost 3.7 % of B3 on the scarab is not reproduced; glints were tested on a simulated coarser
  sensor.
- P3 and P4 both act on a plane's finest detail before the fold; each acceptance must hold the other
  fixed.
- P1's acceptance A3 lost its reference stack with the test captures; the row now gives the recapture
  (a dense f/8 chunk within ten minutes of an off-on cycle of the lamp) and uses the kept diagnostic
  patch as the reference render.

### Left inconsistent

- **The lamp's cause.** photometric.md (sections 2, 5, 9) reads the long episode as a disturbance on
  the supply until 03:19 (ARGUED, UNVERIFIED). exposure.md section 1 first read the wander as a
  switch-on effect and was corrected after the review: one episode began at a re-light, the other
  before any off-on cycle. The files follow the review and leave the long episode's cause open.
- **How visible a level step is.** fusion.md 5.9 rule 5: "6 % steps between groups are visible in flat
  tone". photometric.md section 7: a 5.8 % step moved the master by 0.073 % rms under the present fold
  (MEASURED). The file follows the measurement.
- **Why P1 precedes F2.** The photometric lane argues from a fold that takes its coarse bands from the
  in-focus planes; F2 as finally specified changes the two finest levels only and tolerates 2 % (DERIVED,
  fusion.md 5.4). The lane's priority is kept and the smaller reason stated.
- **P1's trend.** The level tables use a 15-plane running median (0.28 % rms on the scarab); the
  specified trend is a local line of sigma 8 planes (0.40 %). Acceptance is stated against the latter.
- **P2's hit count.** census R2 expects about 0.05 hits per frame; the test as written would flag the
  swinging sites too (43 264 samples beyond +-12 DN in one dark frame, veil.md 2.4). DERIVED in the item;
  neither lane ran the test. The item offers two ways out and settles neither.
- **Speck counts.** census.md's ranked table says "9 to 48 specks elsewhere"; its section 3.7 gives 9 and
  12.
- **Stale facts in a record, outside this file.** fusion.md 5.9 "Facts used" still carries read noise
  2.6 e- and 0.96 e- and a lamp that "wanders 2 % rms between frames" (corrections 1 and 3).

## The fold

### Open points

- Nothing of F1 to F5 was built or measured in the engine; F2's prototypes fuse a full-resolution
  green on a plain pyramid, the engine fuses twelve half-resolution site planes with one luma weight.
- F2's noise-limit gate and band scope are derived from the reviewer's plant and run in no prototype;
  the reviewer's own measurements are unchecked and its scripts are deleted (the plant is described
  in F2's acceptance so it can be rebuilt).
- No estimator has been scored against a scene on real data. The review's cheapest experiment
  (offset sub-stacks of a dense stack, the fidelity statistic) is F2's criterion 0b and runs on
  the kept dense f/8 stack.
- How much of a whole subject is bright single-surface texture of the kind every F2 tile was chosen
  for.
- Why the engine's fold reads noisier than the prototype election on the half-stack split (0.59 /
  0.74 / 0.87): unexplained, and largest where that split is not measuring noise.
- Planes of unequal noise in a matched sum (rebuilt and single-shot groups): specified by variance
  scale, not measured; how far today's fold uses a plane's variance scale is unverified.
- No red or blue matched estimate was measured; everything in F2 is green.
- Two layers at scale: two tiles (fusion), three crops of one stack (census); layers closer than 4 to
  8 planes; the share of a whole subject the width check hands back to the election. Not reviewed.
- On 51 to 81 % of the census lane's two-layered pixels the master follows neither layer; what it
  shows there is not known.
- The second-layer counts (11-24 %; 4-8 % and 26-29 %) predate the one definition; both are owed again.
- F3: red against green registration with the engine's own alignment after the shift; no stack
  between 23,000 and 56,000; the offset at 56,500 rests on one coloured subject; the end rule ran on
  three crops in the emulation; the share of green-band light in red (0.10 measured against 0.18 in
  the profile), which belongs to D8.
- F3's side finding on lateral colour by component has no item; it is meant for the plan's open
  questions.
- De-veiling (F5) under F2's two-layer solve is not worked out by either lane.
- Time and memory of everything (rule 51) are owed before any default.

### Left inconsistent

- **Two-layer detail, fusion.md 3.6 against 5.1** (same two tiles): 0.74-0.77 (energy-read) and 0.82
  (depth window), hair 15-19 planes off, in 3.6; 0.80, 0.95-0.97 and 1.04 (two-layer solve), hair
  15-16 planes off, in 5.1, which cites 3.6. The 1.04 has no table. Both sets are carried.
- **"The matched fold cannot ship without the offset"** (fusion.md 5.2, 3.8, 5.9). The lane pairs the
  close-focus offset (33-37 units) with the width and step measured near 22,600 (18 units, step 8).
  Near 56,500 its own width is 43-45 units at 0.19-0.25 cycles/px. On the Gaussian model a matched
  window centred on green keeps in power the square root of what the election keeps of red: 0.78-0.81
  in B2 against 0.61-0.65 (DERIVED by this fork, not measured). The rule "accepted together, neither
  a default alone" is written as directed, with three other grounds and a criterion 11 that tests the
  premise. After the review the coupling is weaker still in F2's first stage: it acts above 0.25
  cycles/px, where red has almost nothing at f/8 and closest focus.
- **The record against the review.** fusion.md keeps its headline (2.0 to 2.9 times; "planes are
  photons"; "1.7-2.8 of 5.7" in its brief) and colour-focus.md keeps "a lens offset applied blindly
  is not safe" and the blend as the form to build. fold.md follows the review; the records were not
  edited.
- **The engine pair against fusion.md 5.10.** 5.10 derives that past about 1 s a longer shutter buys
  nothing above 0.2 cycles/px on lit texture; the engine pair measures the 3.2 s stack ahead of the
  1 s stack in every band, mostly because the gate fails on the dim 1 s groups. Both are carried, in
  F2's evidence, as statements about different things; the capture items own the conclusion.
- **Which end the stack extends for red.** fusion.md 5.9: "beyond the far side". Colour-focus: red is
  sharp at larger lens units, and larger units focus closer, so beyond the nearest surface. The file
  follows the colour-focus lane. The review's losing crop is at the other end (the subject before the
  first plane), which is C2's span, not this extension.
- **The wiring test** `STREHL_FUSION_Q=8,8,8` cannot give the election's bytes as specified (the
  normaliser, floor and pooling differ); unchanged in the final record.
- **`u1`**: `s_E` and "samples" are still undefined in the lane's formula.
- **F3, blue.** The lane's data flow and threshold text shift both colours; under the threshold blue
  is off at every measured position. The file follows the threshold.
- **F3's threshold.** The lane's sentence turns red on at closest focus only; its own dense rows put
  red at 0.26-0.36 of the B2 width at 56,500, above the 0.15 threshold.
- **F3's switch names changed.** The earlier draft named the blend `on` and the plain shift `fixed`;
  now `on` is the shift with the end rule, `noend` the lane's shift, `blend` the fallback.
- **F5**: the clamp `max(A, 0.3)` and the bypass under 0.3 are redundant as written.
- **fusion.md 5.9 keeps stale figures** (overhead 3.1-3.8 s and 4.8 s at 1/4 s, read noise 2.6 and
  0.96 e-, the lamp's 2 %), and its aperture crossover disagrees with its 1.2. Corrected in
  `c-from-fusion.md`, which also lists these.
- **The span for red** ("about 55 units at f/8, 7 planes at step 8") adds an offset from 56,600 to a
  width from 22,600; matching pairs give about 25 units near 22,600 and 76-104 near 56,500.

## Restoration

### Open points

- R1 applies only near measured rows: one exists (62,700); 56,300 is DERIVED, 22,660 UNVERIFIED (three
  candidates 8.6 % apart).
- The fallback away from a row is this document's reading (today's fit, a log line); the lane leaves the
  estimator unnamed.
- How much of the transfer loss wider than f/8 is the lens: uncertain by 3-4 % at f/7.1, 15-26 % at
  f/5.6.
- Why the picture keeps gain past the cutoff (0.9-1.4 where the design is zero): not the square-root
  domain, not the noise gate; the glint carry's cap and the kernel's truncation remain.
- R2's acceptance (a) is not met by the prototype yet (0.98-1.21 against +-10 %).
- R2's ladder length: the specification asks +-1.2 B2 widths of the reference (468 units for f/11), the
  rig request 40 planes of 8 units (320 units).
- Red and blue: no aperture ratios, no tables, no designs.
- Edge overshoot has no measured baseline (the razor is no edge).
- Why the gate refused 36 of 52 groups at f/7.1 and 22 at f/8. At f/8 the RAWs agree with the gate
  (members more than half a photosite off). At f/7.1, 14 groups were "unmeasurable" and the rest were
  not tallied by kind before the stack was deleted (P4).
- The same aperture at a quarter of the exposure reads 1.03-1.07, not 1.00 (a level-dependent term in
  the reduction); it does not touch equal-level aperture ratios.
- R5's first gauge has no limit for blue and no band at mid focus; its second has no warning limit.
- Nothing in the optics record has had an independent review.

### Left inconsistent

- **R3's ring bound against its predicted designs.** Bound 1.5 % (O3) against ring 2.7 % at g 0.72 and
  1.5 % at g 0.85 (4.1 table), with safe predicted at g 0.77 and crisp at g 0.64. Not resolved in the
  final record. Kept as the lane wrote it, stated under Risks, tested by the new step 1.
- **R3's safe budget against the leak.** Designed x1.64 at g 0.77 (4.1) against an ARGUED x2.1-2.7 once
  the 65 % of the band past the cutoff is counted with a power gain near 1 (4.3: amplitude gain 0.9-1.4
  there). Not resolved; same treatment.
- **Summary's "today's sharpness at x1.6-2.1".** Two designs: equal line-spread width is g 0.72 at
  x2.11 (over the safe budget); the safe design is g 0.77 at x1.64 with a line spread 2 % wider.
- **Rebuilt groups' variance at f/8.** 1.09 median in the lane's gate table (3.6, unique groups) against
  1.07 in the rig record's count; the 22 logged values give 1.08. C4 carries the lane's table.
- **Capture-time saving at f/7.1.** 1-8 % for a stack whose step follows the width (3.5), 13 % for the
  product pair with equal planes (625 s against 721 s), "1-13 %" in the summary and O4. All three are
  carried with their conditions.
- **Per-second ratios on the print (3.2)** were computed with a 4.35 s overhead, now superseded by
  4 T + 3.1 s; not carried into C4. The scarab's table (measured plane times) is.
- **Mid-focus threshold of R1** ("the butterfly's f/8 cutoff moves by under 5 %") presupposes a row at
  22,660, whose three candidates are 0.632, 0.600 and 0.582.
- **Cross-links.** The files link to each other's item headings by anchor. Every link and anchor
  was checked by script on 2026-12-10, after the headings of C5, C8 and D2 changed with the owner's
  decisions. If a heading changes again, its anchor breaks.

## Finish

### Open points

- D1: the fix is not yet run in the engine on whole pictures; the blend edit is derived and not
  emulated; freeze rows holding such pixels will move; the unkeyed ground is measured on one picture
  with the knee active only; the key's feather is not measured.
- D1: two of the eight pictures read exactly 209 holes each; not checked (masters deleted).
- D2: the Body control is not built (decided on 2026-12-10). What stays open is whether the band
  beside the silhouette greys under a lift by the Exposure control as it did under the prototype's
  lift (15.9 codes); that is measured first.
- D2: the band has no remedy that reaches its unlifted level. R1b's best case is 8.2 codes; the
  coverage-following gain is proposed in the plan and not prototyped. Both need a "no confident peak"
  flag that F1's specification does not list as an output.
- D2: the roll-off was never rendered without the body lift, and its default knee (0.8 or 0.5) is
  not chosen.
- D2: the planted-texture measure sees gain only; the noise a lift raises is not measured by it.
- D2 and D3: "Glint colour" between 0 and 1 has no formula; the prototype ignores the parameter.
- D2: nothing was looked at on an HDR display; the HDR and resize tables and the gain-map figures were
  run on the lane's withdrawn black-point variant (within 2 % outside the dark zone, 6 % in it).
- The black point of the subject is open. The smooth light on the ground is 0.2 to 0.3 % of the frame's
  mean (0.4 to 0.5 % near the subject); on the old scarab it is the velvet's own, on tonight's
  frame-filling scarab it is mostly scene-coloured and its cause is not separated. A black trap in the
  frame would settle it.
- D3: gamuts other than sRGB, cost and smoothness in the product are unmeasured.
- D4, D5, D6, D7, D8: falsifiers and some acceptances are proposed by the plan because the lane names
  none; they are marked so in the text.
- D7: the map is a model; rebuilt groups (P4) and swinging sites (P2) are outside it.
- Reviewed: D1, D2 and the veil statement (review.md claims 8, 9, 11). Not reviewed: D3 to D9's
  evidence. No picture was judged by a reviewer beyond one hole crop.

### Left inconsistent

- **Count of pixels with non-positive luminance on the scarab and bfly8 masters.** census.md 3.2: 10 255
  and 1 875 (holes, each with negative luminance, in two renditions). rendering.md section 2 and
  `rendering/results/nonpositive.json`: 0 of 18 881 239 and 0 of 53 651 828 subject pixels. Two counts
  on a third master find such pixels (793). The reviewer names the cause: the rendering lane's matte is
  the ratio of two exports that are both black at those pixels, so it classes every hole as ground. The
  file follows the census, says the zero is set aside and why; the rendering record itself still
  carries it, and its proposal pictures keep the holes.
- **What the ground's light is.** veil.md 1.2 and rendering.md 3j: the velvet's own. review.md claim 11:
  true on the old scarab, not general; mostly scene-coloured on tonight's. The file states the size and
  leaves the cause open; the two records are not edited.
- **The white rule as the two records word it.** census.md cites the frame rule's line
  (`image_out.rs:1229`) for pictures on which the subject rule ran; rendering.md says "the subject's
  99th percentile". The source has 99.9 in both rules (`TONE_WHITE_PCT`, `SUBJECT_PCT`). The file states
  the source; the records are not edited.
- **D3's first step.** rendering.md's chain keeps the product's knee; its R3 "Where" line lists the knee
  among what is replaced. The file follows the prototype's code (knee kept) and names the other as an
  arm.
- **R2's measured glint figure.** rendering.md R2 quotes 6.3 codes per stop (the withdrawn variant);
  its table for the proposed variant reads 6.5. The file uses 6.5.
