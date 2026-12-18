# Known ground: the image-quality frontier (2026-12-10) and its implementation (to 2026-12-18)

Sources mined (all paths relative to the repository `C:\strehl-scratch\impl\wt\qh-ground`):
- `docs/proposals/2026-12-image-quality-frontier.md` ("plan"; ranked table, sections 8 to 14; 14.5 is the item-state table, last updated 2026-12-16).
- `docs/proposals/2026-12-image-quality-frontier/{capture,before-the-fold,fold,restoration,finish,open-points}.md` ("spec").
- `experiments/frontier-impl-2026-12-10/README.md` ("impl README"; newest dated block 2026-12-16 evening) and its lane records `<lane>.md` ("impl/<lane>"), reviews `reviews/<lane>.md`.
- Later than the README: `integration.md` (candidates 17 to 19; c17 installed 2026-12-17 06:23, c19 installed 2026-12-18 00:29), `rig-day8.md`, `rig-night9.md`, `rig-day10.md`, `c4-pair.md`, `step-pair.md`, `experiments/tiled-step0-2026-12-17/` and the milestone ledger rows for them.
- Defaults checked in `C:\strehl-scratch\impl\qh-ground\registry.md` ("(default: check-defaults)"). Config-file keys (`plan.*`, `capture-lamp.json`, `capture-step-offer.json`, `holds.json`) are not in the registry; for those the plan's 14.5 or code is cited.

The 33 items: C1 to C8, P1 to P6, F1 to F5, R1 to R5, D1 to D9. X1 (lost GPU device) is a 34th, outside the numbering.

## capture and rig

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| Step from the measured through-focus width, set by the planner | plan C2; spec capture.md C2; impl/step-thin, step-gap | built, off by default | `plan.step` off (plan 14.5; impl README 12-16 "Stays off"); final form 0.6 W, 5-frame rule on W/sqrt2, offered only over 20 widths; every 2nd plane keeps 0.989-0.996 of B2 MEASURED, every 3rd a small real loss | review's list: glossy subject, second null, full-band restoration-off renders, blind A/B (step-pair "After the review") |
| Offer the measured step after a calibration (Use / Keep mine) | impl README 12-16 (candidate 17); plan 14.5 C2 row | built, off by default | `capture-step-offer.json` `offer` false; installed with c17 (integration.md "Installed 2026-12-17 06:23") | owner turns the row on |
| Step 12 against step 8 on the weevil (rig night 7) | impl/step-pair.md, "After the review" | built, off by default (the offer) | restoration off, step 12 loses 1.2-2.0 % of B2 and about 4.3 % of B3 MEASURED (review); invisible at native and Web size; 30 % fewer planes | a subject where the loss shows at 100 % |
| Stillness from RAWs: long/short probe per exposure | plan C3; impl/c3c2, c1 | built, off by default | `plan.stillness_probe` off (plan 14.5); one probe carries about +-0.025 in B2, resolves blur only from about 0.18 px MEASURED (plan 14 row 2); ratio cannot see disturbances faster than its short exposure (row 13) | none stated |
| Aperture: f/7.1 instead of f/8 | plan C4, 9.1 last row; impl/c4-pair.md; rig-day8.md part B | refuted by measurement | reviewed: f/7.1 finished picture B2 0.961 [0.956, 0.966] (null 1.002), B3 1.001 (null 0.992), invisible at native and Web size MEASURED; f/8 stays | review's session: lamp lit 30 min, f/8, f/7.1, f/7.1, f/8, RAW level matched within 1 %; or after R1-R3 |
| Lamp steadiness check in every calibration | plan C5; impl/c5.md | built, off by default | `capture-lamp.json` `check_in_calibration` false (plan 14.5; code test app-agent-capture-tests.rs:672); adds twenty frames | an unsettled-lamp episode seen in a stack |
| Lamp on for the whole session (power mode) | plan 10 "Decided" 1 | decided by the owner | "Lamp on for the session (C5): not built"; nothing about lamp power is codified | owner changes his mind |
| Lamp cause series (40 min, three off-on cycles, plug power logged) | plan 8.6 (C5 optional) | proposed, never built | not shot; cause of the 01:46-03:19 episode not established | owner's choice of regulated supply or flash |
| Storage admission that matches what is stored | plan C6; impl/c6.md | default on | bug fix, no switch (plan 14.5); bound 168 MB a frame against 44-53 MB stored MEASURED | none |
| The 0.78 s between shots (camera overhead) | plan C7; spec capture.md C7; rig-night9.md part 3 | stopped | (a) measured night 9: overhead 3.86 / 3.18 / 3.13 s a group at 0.1 / 0.4 / 1 s MEASURED; (b) compressed RAW not run (lab frames would reach the owner's receiver); (c) needs bridge code | a way to keep lab frames off the receiver; bridge work for (c) |
| Holds: quiet what shakes the stand during capture (generic) | plan C8; impl/c8a, c8b, c8c | default on (where a rig defines a hold) | `holds.json` absent means no holds (plan 14.5); owner's Heating hold used for every capture | none |
| Heating hold settle 900 s | plan 14 rows 46, 57; impl README 12-15 | decided by the owner | settle 120 -> 900 s on owner's "1. yes" (2026-12-13 11:46); 13 min proposal overturned by review (night 6) | a rule "after the machine stops" that the product could see |
| "Measure this hold": held against released phases at one shutter | plan 14 row 14; impl/c8b, c8c | default on (a desktop action) | runs held first, judged against settled held phases only | none |
| Stillness trace along every stack | spec capture.md C8; impl/c8b.md step 7 | default on | built as `strehl stillness trace` and a desktop drawing, no switch named (state unconfirmed); drawing not rendered in the lane; trace cannot see blur inside a 3.2 s exposure (reviews/c8b.md s6) | none |
| Hold kept between a session's stacks | plan 14 rows 60, 64; impl/session-hold | default on | installed with candidate 16 (impl README 12-16); rig-day8 part A passed except the 90-min cap | none |
| A clean desktop close gives holds back | impl README 12-16; registry | default on | `STREHL_HOLD_CLOSE` on (default: check-defaults); c17 installed | none |
| Flash instead of the lamp | plan 10 "Capture" 1; spec C8 | deferred by the owner | about 3x faster, removes motion inside an exposure, not between shots DERIVED; "the flash decision stays with the owner's earlier research"; needs P1 first | owner buys a flash |
| "Moved while shooting" smear report | plan 14 rows 34, 47, 54; impl/frame-blur | default on (from 16 judged planes) | `STREHL_FOLLOW_SMEAR` auto (default: check-defaults); report only; +0.011-0.013 s a plane on the checker MEASURED | none |
| Leave smeared frames out of the fold | impl/frame-blur rounds 1, 3; plan row 47 | refuted by measurement | lifts y-detail by 14-36 % of the loss (random -16 to +23 %) at 1.1-2.2x the noise power MEASURED | a still stand gives 1.5-2.4x; a detector with better recall |
| Retake the better of two whole groups | impl/frame-blur round 3; plan row 34 | refuted by measurement | recovers 0.10 / 0.03 of the loss, as a random pick does MEASURED | discrete events instead of continuous vibration |
| Close-up calibration: sweep grows its window at the lens end | integration.md c18; registry | default on | `STREHL_SWEEP_EXTEND` on, bug fix (default: check-defaults); rig day 10 passed on the real lens | none |
| Tiled capture at closest focus (step 0) | experiments/tiled-step0-2026-12-17; ledger row frontier-tiled-step0-analysis | deferred by the owner | close-up 1.9-2.1x detail as shot, about 1.6-1.85x at equal light DERIVED (review); "yes, park the tiling for now" until the XY stage | the XY stage is built |
| Sixteen-shot pixel shift at close focus | plan 9.2 | refused on evidence | optics end at 0.38 c/px (f/8) and 0.43 (f/7.1) below four-shot Nyquist 0.5 DERIVED; 4x frames | a lens state whose cutoff passes 0.5 c/px |
| Third-stop apertures in the calibration's comparison | plan 9.2; plan 10 Restoration "Aperture (C4)" | refused on evidence | tie rule would choose f/7.1, the softer picture today | after R1-R3 |
| Calibration sets base ISO itself (inherits the camera's ISO now) | impl README 12-15 "To build next" 4; reviews/expose-long.md | proposed, never built | ARGUED; carried | owner's word |
| Settle series after the focus move (member 2 off 0.30 photosite in stacks) | plan 8.6 (P4, C1); open-points Before the fold | proposed, never built | not shot | P4 work on displaced first shots |
| Approach first plane from the stack's direction, wait 45 s after long moves | plan 8.3 | proposed, never built? | procedure stated; host already refuses reversing runs (state unconfirmed) | none |
| Block R: rigid surface to tell stand from specimen | impl README 12-13 open 5, 12-15 "Needs a rig night" 6 | proposed, never built | not shot (needs the owner's hands) | owner swaps a slide |

## exposure and highlights

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| Expose by capture time: longest shutter, light per capture second | plan C1, 14.1; impl/c1.md | built, off by default | `plan.exposure` as-today (default: code, strehl-ui capture-control.rs:53); as built a stillness guard: never lengthens at base ISO VERIFIED by code read | a survey at raised ISO; or option 1 below |
| Base past the full exposure with a covering rung (Body first as C1's ceiling) | plan 14.1, row 36; impl/expose-long | stopped | review "fit to merge behind `plan.exposure` (off)", not merged on the root's word; code on `impl/expose-long`; on the scarab it keeps today's exposure | owner wants more light per second on dark subjects |
| 3.2 s at step 20 against 1 s at step 9, equal capture time | plan 14.2, rows 16, 22, 36; impl/pair, expose-long | refuted by measurement (the "third" gain) | today's build: detail 0.99-1.01, noise power 0.68-0.71, the light's share MEASURED (review); the old 0.32-0.36 was the old gate's one-shot folding | none |
| Optional pair: full plan at ISO 100 against ISO 400 at a quarter shutter | impl README 12-15 "Needs a rig night" 6; reviews/expose-long.md | proposed, never built | not shot | owner's wish |
| Rung rule: highlight rungs on whole periods of the lamp ripple | plan C5; plan 14 row 9; impl/c5.md | built, off by default | `rung_rule` false (plan 14.5); bands 0.2-1 % in rungs off the ripple MEASURED; ripple frequency a rig setting (100/120 Hz) | short rungs seen banding |
| Restoration refused near clipping on full exposures: evidence gate of mass 12 | plan 14 rows 17, 25; impl/restore-bright | stopped | finding, round 2 not reviewed, code not merged; scarab 1 s stacks 11.1-11.4, 3.2 s stacks 4.5 MEASURED | a default that lengthens exposure |

## alignment and placement

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| Four-shot gate measures every group from its own windows first | plan P4, rows 21, 30; impl/gate-windows | default on | `STREHL_PIXEL_SHIFT_OFFSETS` windows-first (default: check-defaults); noise power halved on 1 s stacks (0.48-0.54) MEASURED; owner's yes 2026-12-12 | none |
| Old gate's witness reads pair shifts too high | plan 14 row 10; impl/p4a | refuted by measurement (the witness) | reads 1.28-1.32x too high, factor `2 pi f / sin(2 pi f)`, refuses 4 of 52 good groups MEASURED; superseded by windows-first | none |
| Calibration's member offsets from the windows measurement | plan 14 row 19; integration.md round 3 | default on | old one-step block fit biased by lateral colour 0.007-0.015 photosite; windows measurement within 0.0023 of plant truth MEASURED | none |
| Lateral-colour refinement measured on assembled planes (`band`) | plan 14 rows 29, 35; impl/gate-windows round 3 | default on (with the gate) | under the old path the refinement cancelled the profile's red (-465 ppm, net -36 ppm) MEASURED; now better in camera colour, red worse in output colour on four stacks; refinement takes about half of what it should MEASURED | the refinement's owner (open point) |
| Gather: cubic O-MOMS on prefiltered planes | plan P3; impl/p2-hits "P3 step 0" | proposed, never built | step 0: 14 % B3 phase pattern on the butterfly, none on a scarab master MEASURED; rule 57 screen: not visible | the owner accepts +3 % GPU / +5 % CPU on engine numbers |
| Sharper kernel of the same family (Keys -1), Lanczos-3, exact Fourier | plan 9.2 | refused on evidence | Keys -1 over-boosts B2 7-11 %, 271-936 glint notches; sinc rings from glints | none |
| Phase-aware gains on Catmull-Rom | plan 9.2 | refuted by measurement | B3 fidelity 0.22-0.66 against 0.30-0.76 for plain Catmull-Rom | none |
| Finer working lattice for the fold | plan 9.2 | refused on evidence | 2-2.25x pixels, memory, time | with F2 |
| Placement field finer than the global fit | plan 9.2 | refused on evidence | closed 2026-12-09 at under 0.5 % of B2 | none |
| Accumulation without interpolation (kernel regression) | plan 9.2 | refused on evidence | about 1.2 sharp planes per coefficient; splat worse | burst capture of one plane |

## fusion and the fold

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| P1 one level per plane (lamp wander divided out) | plan P1; impl/matched-fusion | stopped | `STREHL_PLANE_LEVEL` prototyped on both folds, not merged (absent from registry); a plane's level reaches the master at 1/3 to 1/30 MEASURED; screen: does nothing to today's pictures | a flash, or F2 |
| F1 the depth product (second layer, uncertainties) | plan F1; spec fold.md F1 | stopped | lane closed "not now" (plan 14.5) | F4 or depth-guided F2 wanted |
| F2 matched-filter fusion of the finest band | plan F2, row 26; impl/matched-fusion | stopped | ideal takes about a third of B3 noise power, not half; full arm fails criterion 0 (flat 0.95 vs bar 0.85; rough 1.34; dim 1.09; unequal 3.11) MEASURED on plant | depth product and true plane variances exist and a subject shows noise-limited fine detail |
| A8: softer exponent on fine levels only | plan row 26; impl/matched-fusion | stopped | dropped; needs a second weight map and normaliser | as F2 |
| `STREHL_FUSION=depth` as it stands | plan 9.2; registry | built, off by default | 0.53x fine-band noise but 0.78x finest detail; glint peaks +14-17 % (default: check-defaults, off) | F1/F2 done right |
| Fusion in the frequency domain, weights per ring | plan 9.2 | refuted by measurement | ring weights 0.49/0.55/0.46 vs per band 0.49/0.54/0.47 MEASURED | none |
| Each colour's own election | plan 9.2 | refuted by measurement | biased, 1.8-2.7x B3 noise power MEASURED (emulation) | none |
| F4 front layer at depth edges (hairs over wings) | plan F4, row 42; impl/f4-proto | refused on evidence | defect real (corr 0.51-0.64) but not seen at native scale; prototype's own faults visible at 1x; needs F1 | owner's look at crops owner-1, owner-4 (no answer recorded) |
| F5 veil behind a defocused foreground | plan F5 | proposed, never built | 6 % of a hair's contrast, master keeps half MEASURED one crop; accepted: not until F4 | F4 accepted and a veil still seen |
| Election reads only about two planes, so density is wasted | plan 9.1 | refuted by measurement | each halving of step buys 1.5-1.85x SNR power from 48 to 6 units MEASURED | none |

## four-shot assembly and demosaic

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| P4 exact assembly at measured positions | plan P4, rows 6, 7, 11, 12; impl/p4b, p4-proto | built, off by default | `STREHL_PIXEL_SHIFT_ASSEMBLY` default `refused`, `exact` off (default: check-defaults); green 1.04-1.21x vs nominal 1.18-1.92 MEASURED; softer after restoration (0.70-0.96) because restoration gates on one frame's noise; 2.3x render pass | a restoration gate keyed on the master's own noise (no item specifies it) |
| Per-group four-shot report (`<out>.four-shot-groups.json`) | plan 14 rows 18, 20; impl/p4a, p4c | default on | written on a default run, about 2.6 KB a group (accept.md) | none |
| Rebuilt red half a pixel off (red fringe) | plan row 5; impl/p4a step 6 | refuted by measurement | 0.47 px was the research script; shared fit gives 0.07 px MEASURED, VERIFIED; nothing to fix | none |
| Default path copies green detail into red and blue at 0.15-0.25 c/px | plan row 11; reviews/p4b.md bar 6 | proposed, never built? | finding: first-order compensation overshoots a plant by 12-15 % in power MEASURED; no fix item | exact assembly as default |
| Cubic pull inside the group (P3 inside P4) | plan 11.2; open-points Before the fold | proposed, never built | ARGUED from size and Python; not tested in engine | P3 kernel through `fusion/member.py` |
| Demoted single-exposure planes under one noise model | registry STREHL_DEMOTED_NOISE; plan row 20 | built, off by default | process-wide map `demoted_noise::folded` left behind it (default: check-defaults, off) | none |
| Single-shot capture instead of four-shot at the close-up | tiled-step0 README; ledger row | refuted by measurement | four-shot carries about 1.4-1.5x single-shot detail (one band, one capture) MEASURED; single-shot arm with highlight groups fails "in-focus solve is singular" (ARGUED a bug, not traced) | none |

## noise

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| P6 filled blue rows in the noise model | plan P6, row 8; impl/p6 | built, off by default | `STREHL_FILLED_SITES` off, not offered (default: check-defaults); 520 of 3168 blue rows, variance factor 0.59 at ISO 100, about 0.537 from ISO 400 MEASURED; screen: no effect on today's pictures | a stage that reads per-site noise (P2, F2) |
| P2 part 1: reject single-frame photosite hits | plan P2, row 39; impl/p2-hits | stopped | `STREHL_SITE_HITS=reject` off, code on `impl/p2-hits`, not on main, not reviewed; ground specks 11 -> 7 on scarab MEASURED; too small to see | the owner's lifts or F2 showing trails |
| P2 part 2: stored noisy-site map (12 lamp-off RAWs per ISO) | plan 10 Before the fold 1 | deferred by the owner | accepted "leave it until F2, or the owner's own lifts, show the trails" | as stated |
| P5 stored dark map with fitted scale, flat field on device | plan P5 | proposed, never built | dark pattern 0.30-0.36 DN rms, same shape after 2.7 h, 15 % larger MEASURED; screen: no effect today | after F2; second-day darks (owed) |
| D7 noise map from the fold | plan D7; spec finish.md D7 | proposed, never built | not started (plan 14.5) | a reader needs it |
| Injected noise model reads about 2x high for lifted planes | plan row 28; impl/matched-fusion round 3 | proposed, never built? | lifted coefficients 0.43-0.61 of F-A's unit MEASURED by lane, not reviewed; may affect the restoration's gate ARGUED | open point for P2, F2, restoration |
| ISO 320 as a free low-noise stop | plan 9.1 | refuted by measurement | read noise 3.3 / 3.0 / 1.4 / 1.3 e- at ISO 100/320/400/800; switch between 320 and 400 MEASURED | none |
| Row noise and steady hot sites reach the picture | plan 9.1 | refuted by measurement | rows 0.12-0.16 DN, nothing in the master; 43 hot sites over 20 DN in 60 M MEASURED | none |
| Hot-site repair, row correction from the ground, halves correction | plan 9.2 | refused on evidence | each under 2 % of the darkest third | none |
| D9 learned restoration (Noise2Noise on half-stacks) | plan D9, 9.2 | refused on evidence | removes 23-35 % of fine noise power, invisible at native scale MEASURED; accepted not to build | after F2 ships, if dark-tone grain is still the complaint |

## restoration and sharpening

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| R1 short stacks (1-7 usable tiles) restored on a stored, screened fit | plan R1, row 32; impl/restore-gear | default on | `STREHL_RESTORE_STORED_WHEN_SHORT` on (default: check-defaults); stored value 8-13 % above the DERIVED cutoff (gentler side); one subject, one lens; f/5.6 not screened | none |
| Member-1 fallback: judge tiles on merged planes | plan row 44; impl/restore-plan | default on | `STREHL_RESTORE_MEMBER_FALLBACK` on (default: check-defaults); E1 restored again (83 usable tiles) MEASURED | none |
| Skipped restoration says why in plain words | plan row 52; impl/restore-short | default on | `STREHL_RESTORE_SAY_WHY` on (default: check-defaults); no pixel change | none |
| Stand-in that reads unscreened stored fits | impl/restore-short; registry | refused on evidence | `STREHL_RESTORE_SHORT_STAND_IN` off, NOT OFFERED: planted unscreened 0.55 taken silently (default: check-defaults) | none |
| Focus-peak test in focus distance for coarse steps | impl/restore-short; registry | built, off by default | `STREHL_DEPTH_PEAK_FOCUS` off, an experiment (default: check-defaults) | coarser steps offered |
| R1 lens-state rows from a sweep; sweeps S1, S2 | plan R1; 14.5 | proposed, never built | not done; screen: R2 does nothing to today's pictures | transfer ladder session |
| R2 lens's measured transfer in the model (transfer ladder) | plan R2, 8.6 | proposed, never built | no ladder run; owner's matte paper and razor edge owed | owner puts the target on the stage |
| R3 target tied to the aperture | plan R3, row 43; impl/restore-gear R11 | decided by the owner | `STREHL_RESTORE_TARGET=aperture` on branch only; halves glint ring (4.4 -> 2.2 %) MEASURED; "i prefer today's in both crops." | Detail with real steps; owner asks for less grit |
| Detail control: safe and crisp give the same file | plan item 5, row 43 | decided by the owner | today's strength kept; VERIFIED: both `dbbd6f27` on the product stack; designed rise 5.5 vs budget 1.7 MEASURED | Detail with real steps |
| Detail with today's strength as top step, softer steps below | plan row 43; impl README 12-13 open 4 | proposed, never built | ARGUED, nothing built | owner's word |
| Restoration round 7: joint channels | impl README 12-13 open 8; impl/restore-gear | stopped | `STREHL_RESTORE_JOINT_CHANNELS` off, branch only, outcome "change nothing" | none |
| R4 field map | plan R4 | proposed, never built | field flat to 1.2 % at f/7.1 vs f/8 MEASURED; screen: no effect | converter-off pair |
| R5 two gauges (coherent power past cutoff; aberration gauge) | plan R5 | proposed, never built | not started | aperture comparison reopened |
| Free-form least-noise restoration response | plan 9.2 | refused on evidence | lifts 0.05-0.15 c/px, line spread 2.68 vs 2.42 px | none |
| Restore red's defocus instead of fetching red planes | plan 9.2 | refused on evidence | 1.5x red's noise power for the same B2 amplitude | none |
| "Same sharpness at a third of the grain" from an aperture target | plan 9.1, 13 claim 6 | refuted by measurement | design arithmetic, ring bound rejects the designs; withdrawn | none |

## colour, tone and the ground

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| D2 one roll-off for SDR and HDR, white cores under a lift | plan D2, row 38; impl/finish-export | refused on evidence | the Glints control already grades cores; owner wants no control for what an existing one does; measured only | owner raises Exposure by hand on most dark subjects |
| Body control / body median placed by a default rule | plan 9.1, 10 "Decided" 4 | decided by the owner | darkens scarab 2.3 stops; lifted, ground beside silhouette 15.9 codes vs 1.65; "left to the round, and not built" | owner finds Exposure raised by hand on most dark subjects |
| D3 contrast and gamut at constant hue | plan D3, row 62 | decided by the owner | owner keeps today's hue (relayed by the root) | none |
| D4 Relief, local Laplacian step | plan D4, row 62; impl/relief | built, off by default | option in Develop, per photograph, `<name>.strehl-relief.json`; at 1.00 the weevil's black band turns to blue-grey grain (1.75-3.18 codes rms) MEASURED; off byte-identical | none (never a default: body-lift refusal stands) |
| D8 camera colour: chart frame, matrix on narrow-band colour | plan D8; 10 Finish 4 | proposed, never built | accepted "do it"; not started; colour not measured; `STREHL_COLOUR_MATRIX` daylight (default: check-defaults) | owner places grey card and chart |
| Veil, glint-skirt, black correction subtraction | plan 9.1, 9.2; spec finish.md "Smaller items" | refused on evidence | lens tail at diffraction from 5 px; smooth light 0.2-0.5 % of frame mean; refused on size | veil over 1 % of frame mean |
| Black trap beside a frame-filling subject (cause of the ground's light) | spec finish.md "Smaller items" | proposed, never built | one four-shot group; not shot; subject's black point open | owner's wish |
| D2 step 6: key off on clear wing membranes | spec finish.md "Smaller items" | proposed, never built | ground key is the wrong idea on membranes (census 3.7) | a wing subject |
| Lamp wander draws tone bands along depth | plan 9.1 | refuted by measurement | 2 % rms wander moves the master 0.77 % rms MEASURED | none |

## chromatic effects

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| F3 red and blue taken at their own focus | plan F3, row 41; impl/f3-focus | stopped | `STREHL_COLOUR_FOCUS` off, branch only, not reviewed; red +15/+22 % at fold on neutral subject, +4.5 % B1 on scarab MEASURED; three acceptance lines fail; "at the edge of what can be seen" | a neutral subject at closest focus judged by the owner |
| F3 capture extension (4-5 more planes at the near end) | plan 10 The fold | proposed, never built | accepted; +14 % capture time | F3 built |
| Lateral-colour refinement: see alignment table | plan rows 29, 35 | default on | - | - |

## defects, dust and specks

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| D1 black holes inside saturated lights | plan D1, row 18; impl/d1, accept | default on | bug fix, no switch; 209-10,255 hole pixels a picture to 0; floor pixels move at most one 8-bit code MEASURED | none |
| D1 level ramp arm for an unkeyed ground | plan 10 Finish 1 | proposed, never built | about 17 faint pixels per million over 4 codes, mean unmoved MEASURED by reviewer | owner sees them |
| Ground key by connection (dim violet glints) | impl README "Open" day 2, item 14 | proposed, never built | named as a new item | none recorded |
| P2 ground islands cleared automatically | plan row 39; impl/p2-hits | stopped | `STREHL_GROUND_ISLANDS=clear` off, branch only; remaining specks mostly dust, no safe automatic rule | none |
| By-hand dust tool: click clears a lit island of 48 px or less on the keyed ground | plan row 45; impl/spot-tool | default on (a Develop mode) | no switch; dots in `<name>.strehl-ground-spots.json`; master untouched; in c10, rounds 4-6 in c13 | none |
| Sensor halves differ by a step | plan 9.1 | refuted by measurement | 30 flat pairs agree to 2e-4 MEASURED | none |

## develop

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| Re-stack from Develop keeps colour carry and restoration | plan row 53; impl/region-recipe-survey, spot-tool round 6 | default on | `STREHL_REGION_RECIPE` repairs only (default: check-defaults); weevil first stack 1.23 / 1.60x power in two finest bands at 100 % MEASURED (review) | none |
| A real source-range repair still turns colour carry and restoration off | impl README 12-15 small fault 2 | proposed, never built? | said only in the Checks row; no library photograph has one | a repair used |

## export and encoders

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| D5 resize in scene-linear light, then tone, then sharpen | plan D5, row 37; impl/finish-export | stopped | `STREHL_RESIZE_ORDER=linear-first` off, branch only; 6-8 % luminance loss was wrong (today keeps mean light 1.000); linear-first glints dimmer (scarab 476 vs 558 nits) MEASURED | a reduced preset where it gains |
| D6 one AVIF: SDR base plus ISO 21496-1 gain map ("Both in one file") | plan D6, rows 50, 63; impl/d6-gainmap, gain-map-on | default on (the choice offered) | `STREHL_GAIN_MAP` on since gain-map-on 2026-12-16 (default: check-defaults); owner yes 2026-12-16 22:20; a preset not choosing it writes the same file; below 1 nit worse (dE ITP 1.4-3.5 vs 0.7-0.8) MEASURED | none |
| Gain-map closed loop on the encoder's reconstruction | impl README 12-15 "To build next" 3 | proposed, never built | cures shadows at about +78-111 % size DERIVED | owner sees the shadow defect |
| AVIF Exif item in one extent (ffmpeg readable) | plan row 56; impl/avif-exif | default on | `STREHL_AVIF_EXIF` one-extent (default: check-defaults); pixels and payload identical | none |
| Dither, larger Adaptive lattice, Lanczos/Mitchell in linear light, reduced gain map | plan 9.2; spec finish.md "Smaller items" | refused on evidence | smooth areas already carry 0.2-0.5 code noise | none |

## site delivery

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| Site's SDR sizes from Strehl's own SDR export | plan row 55; impl/site-sdr | built, off by default | owner's merge pending; local monorepo branch `site/sdr-from-strehl-export` 45575bb2, never pushed; today SDR visitors get 0.82-0.85 of the light and 16-27 % less chroma MEASURED | owner merges and exports with an SDR preset |

## desktop and UX (quality-relevant)

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| Plain "Not restored" line in Checks and log | plan row 52 | default on | see restoration table | - |
| Smear report line in Checks and render | plan row 54 | default on | see capture table | - |
| Capture minutes corrected in plan summary (highlight group 4.1 s) | impl README 12-15 candidate 12 | default on | no switch | none |
| Plan size priced from the newest same-ISO stack | integration.md c18; registry | default on | `STREHL_PLAN_BYTES` on (default: check-defaults); night 9 estimate 38.6 GB vs 29.8 stored left about 116 planes of depth out | none |

## storage and speed where they bound quality

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| X1 a lost graphics device retries | plan 8.5; impl/x1 | default on | `STREHL_GPU_LOST` retry, `STREHL_GPU_ROOM_WAIT` 30 (default: check-defaults); retried master equals undisturbed | none |
| Disk bounds the depth (340-plane subject about 65 GB) | plan 8.4, 10 Capture 2 | decided by the owner | accepted: compaction first or another disk | none |
| Windows-first render cost | plan row 30, 48 | default on | first render +3 % GPU vs 2026-12-09 build; CPU +11-18 % accepted by owner MEASURED | none |

## Never built, still about image quality

Capture and rig
- C7 (b), (c) (plan/spec capture.md C7): compressed RAW timing; deferred transfer; (a) measured only.
- C5 series (plan 8.6): 40-minute lamp series through three off-on cycles, plug power logged.
- C8 flash (plan 10 Capture 1): flash or regulated supply; owner's earlier research stands.
- P4/C1 settle series (plan 8.6): 3.2 s groups with today's and 2 s longer settle after a focus move.
- F2/F4 capture (plan 8.6): hairy subject at normal step and at twice shutter and step.
- Block R (impl README): rigid surface to tell stand from specimen.
- Same-night fan on/off test (plan row 58): only if the owner wants the fan on.
- Start ring-down cause test (plan row 59): rig day 7 session 2 not run.
- Lamp first minutes (plan rows 61, 65): first look on rig day 7 UNVERIFIED; open.
- Calibration sets base ISO itself (reviews/expose-long.md).
- Live-view stillness recorder on setae (impl README 12-13 open 4): registered 1 of about 125 frames.
- Late-retake seam check (impl README 12-13 open 6).
- 45 s wait after long focus moves; approach from the stack's direction (plan 8.3).

Exposure and highlights
- C1 option 2 (plan 14.1): restate C1 as a stillness guard with light per second as readout (root's and owner's choice; not acted on).
- ISO 100 against ISO 400 quarter-shutter pair (reviews/expose-long.md).

Alignment and placement
- P3 (plan): O-MOMS gather on prefiltered planes.
- Skip the witness rerun where offsets did not change (impl README 12-13 open 11).

Fusion and the fold
- F1 (plan): depth product with five new `.depth.tif` pages.
- F5 (plan): veil behind a defocused foreground.

Four-shot assembly
- Restoration gate keyed on the master's own noise (plan row 12): the condition for `exact` as a default; no item specifies it.
- P3 inside the group (plan 11.2).
- Fix for green copied into red/blue on the default path (plan row 11): finding only.

Noise
- P2 part 2 (plan): noisy-site map.
- P5 (plan): stored dark map, flat field on the device; second-day cold darks owed.
- D7 (plan): noise map from the fold.
- Noise model for lifted planes (plan row 28): which of model or unit is wrong.

Restoration
- R1 lens-state rows and sweeps S1, S2 (plan 14.5).
- R2 (plan): transfer ladder at closest and mid focus; slanted edge for R3.
- R4 (plan): field map; converter-off aperture pair.
- R5 (plan): two gauges.
- Detail with real steps (impl/restore-gear R11).
- A screened f/5.6 fit (impl README small fault 7): owner's store, his decision.

Colour, tone and the ground
- D8 (plan): chart frame and grey card.
- D1 level ramp for an unkeyed ground; ground key by connection.
- Black trap beside a frame-filling subject (spec finish.md).
- D2 step 6 key-off on membranes.

Export
- Gain-map closed loop (impl README 12-15).

## Refuted or refused

- C4 f/7.1: no gain over f/8 as a finished picture; B2 0.961, B3 1.001 at equal level, invisible (impl/c4-pair.md "After the review", reviewed). Single frames at best focus equal in B2, about 5 % ahead in B3.
- C1 "a third of the noise at equal time": was the old gate's one-shot folding; today 0.68-0.71, the light's share (plan row 36; reviews/expose-long.md).
- C1 as built cannot lengthen at base ISO (plan 14.1, VERIFIED by code, MEASURED by reviewer S1).
- Leaving smeared frames out; retaking the better of two groups: little or random (impl/frame-blur rounds 1, 3).
- F2 "about half the noise power": a third on a planted truth; full arm fails criterion 0 (plan row 26; reviews/matched-fusion.md).
- F4: real but not seen at native scale (impl/f4-proto.md).
- F3: three acceptance lines fail; at the edge of visible (impl/f3-focus.md, not reviewed).
- P2: specks 11 -> 7, too small to see for its cost (impl/p2-hits.md, not reviewed).
- D2: not built, Glints control grades cores (impl/finish-export.md; reviews/finish-export.md q7).
- D5: no gain at the owner's export size; luminance claim wrong (reviews/finish-export.md).
- D9: invisible at native scale (plan 9.2, learned.md).
- R3: parked on owner's preference (impl/restore-gear R11).
- Restore stand-in: unsafe (impl/restore-short; registry).
- Restoration joint channels (round 7): "change nothing" (impl README 12-13 open 8).
- Restore-bright evidence gate: finding only; round 1's widened plan (0.99-1.02) does not stand (plan row 25).
- Rebuilt red 0.47 px off: script artefact, 0.07 px (plan row 5).
- Witness verdicts all right: witness reads 1.28-1.32x high (plan row 10).
- P4 prototype "fails for a reason not found": the score's 1 px registration limit (plan row 6).
- Plan 9.1 list: veil of stray light, sensor halves step, ISO 320 free stop, in-focus photons independent of aperture, election reads two planes, row noise and hot sites, lamp wander bands, wander follows switch-on, people blur long exposures, overhead 4.0-4.7 s, 256 px tile width, `auto - cross` as plane noise, body median default rule.
- Plan 9.2 list: veil/skirt/black/row/halves/hot-site corrections, Keys -1, Lanczos-3, exact Fourier, phase-aware gains, accumulation without interpolation, finer working lattice, finer placement field, frequency-domain fusion, `STREHL_FUSION=depth` as is, each colour's own election, restoring red's defocus, free-form restoration response, third-stop apertures now, dither and friends, sixteen-shot at close focus, D9.
- Settle 13 min (night6-analysis): overturned, 15 min kept (reviews/night6-analysis.md s2).
- Bathroom fan: no sign it matters (reviews/night6-analysis.md s4).
- Lamp first minutes soften frames: suspected, unshown; rig day 7 cold lamp not softer (UNVERIFIED).

## Measured facts

Stand, room, sway
- Furnace blur: 0.25 px Gaussian equivalent; 3.2 s keeps 0.977 / 0.910 of B1 / B2 while it runs, 1 s 0.972 / 0.886; furnace off nearly flat in shutter time up to 4 s. MEASURED (plan 8.1, row 1).
- Furnace by day (C-hold series): 0.90 +- 0.03 of B2 at 3.2 s, 0.88 at 0.4 s; stand about 8 min to settle. MEASURED one stop (plan row 14).
- At night at 1 s: 0.935 +- 0.004, at 1/8 s 0.953 +- 0.009 against held; not back 14 min after stop. MEASURED (plan row 14).
- Single 1 s frames: furnace first 2 min cost 5-12 % mid-band; steady phase keeps 0.12-0.18; back within 5 % in 2-5 min, within 2 % only after 18-28 min. MEASURED (plan row 24; rig-day2 part 3).
- Beetle (night 4): furnace running smears every frame (Qa 0.37-0.40), image moves about 7 photosites near sensor y within an exposure; still again 10-12 min after stop; PC load and lamp no difference; 79 of 824 frames soft with furnace idle, unexplained. MEASURED; review "stands, with stated limits" (plan row 33).
- Night 6: frames soft at 7 and 9 min after a 5.3 min forced run, still from 11. MEASURED (plan row 57).
- Heating hold's worth in a finished picture: stack in the furnace's first 2.5 min keeps 0.958 of held B2 and 0.909 of B3, same noise; not visible at native size (ARGUED). MEASURED, not independently reviewed (impl/hold-picture.md).
- Beetle n2-n4: 358 of 392 frames softer along y than still n1; still stack keeps 1.5-2.4x y detail. MEASURED (plan row 34; impl/frame-blur).
- Start ring-down: plane 1 member 1 loses most, member 2 less, members 3-4 nothing; cause unknown. MEASURED by review (plan row 59).
- Fan: fan-off night within 0.5 % (y vs x) and 1.5 % overall of fan-on nights. MEASURED / ARGUED (plan row 58).
- Cold camera moves four-shot positions more: 0.22-0.26 px rms vs 0.11-0.16. UNVERIFIED, first look (rig-day7.md session 1).
- Four-shot members: shots 2-4 sit 0.12-0.47 photosite rms from place; past half a photosite in 5 % of groups at 1/4 s, 15-36 % at 2-3.2 s. MEASURED from RAWs (plan 1.1). Member 2 0.30 off in focus stacks, 0.17-0.25 in repeat series.
- Focus return within about one unit (sd 0.76); after 2000-unit excursion 1.3-1.9 units short, image shifted 1.4-1.8 px; first three groups after a 33,000-unit move 3-9 % less B2 (about 45 s settle); breathing 0.045 px per unit at 1050 px off centre. MEASURED (plan 8.3).

Lamp
- Settled 0.1-0.3 % rms frame to frame; 1.7 % after an off-on cycle for under 7.5 min; 1-2.6 % for 01:46-03:19 once, cause open; 120 Hz ripple 1.5-3 %; rungs off whole periods band 0.2-1 %. MEASURED (plan 1.1, 8.2).
- A plane's level reaches the master at 1/3 to 1/30 of its size. MEASURED in engine (plan 1.1).

Sensor and noise
- Read noise 3.3 / 3.0 / 1.4 / 1.3 e- at ISO 100 / 320 / 400 / 800; low-noise gain from ISO 400. MEASURED (plan 9.1).
- Filled blue rows 520 of 3168, variance factor 0.59 (ISO 100), about 0.537 from ISO 400. MEASURED (plan row 8).
- Dark pattern 0.30-0.36 DN rms; rows 0.12-0.16 DN; 43 hot sites over 20 DN in 60 M at ISO 100; dark signal at 3.2 s +0.15-0.45 DN. MEASURED (plan 1.1, 9.1).
- Photosite hits: 9-26 lone coloured pixels on a picture's ground; 1.1 % of sites carry 27 % of read variance. MEASURED (plan 1.1).

Optics, aperture, detail
- f/7.1 vs f/8 at sensor: 1.16-1.80x contrast power 0.27-0.33 c/px (calibration reading); single frames at best focus B2 0.992, B3 1.045 (null 0.999, 0.987). MEASURED (plan 9.1; impl/c4-pair review 6).
- f/7.1 finished picture at equal level: B2 0.961 [0.956, 0.966], B3 1.001; G2 received 4.7 % less light, unexplained. MEASURED, reviewed (impl/c4-pair.md).
- Earlier C4 finding at f/7.1: restoration models f/7.1 as 1.19x f/8 where it measures 0.92; gate refused 36 of 52 groups. MEASURED (plan 9.1).
- Optics cutoff at closest focus: 0.38 c/px (f/8), 0.43 (f/7.1), 0.54 on paper at f/5.6 (aberrated). DERIVED (plan 9.2).
- Restoration at close focus: cutoff about 10 % high; designed noise rise 5.5 vs budget 1.7; product stack fits 0.414 / 0.464 / 0.534 (R/G/B) where lens gives about 0.41 for green. MEASURED, VERIFIED (plan item 5, 1.4).
- Red focuses about 50 lens units from green at closest focus; red keeps 0.77 of B1 and 0.65 of B2 at f/8 on neutral targets; 3-6 % on the scarab at 56,500; nothing at 20,000-23,000. MEASURED (plan 1.1).
- Field flat to 1.2 % at f/7.1 vs f/8. MEASURED (plan ranked table 21).
- Close-up (2.85-2.90x) against 1x: 1.9-2.1x detail per unit of subject as shot (bootstrap 1.83-2.25); about 1.6-1.85x at equal light (light ratio 2.4-3.3) DERIVED; plain at 100 %, faint at 50 %, absent at Web 2546 px. Reviewed (tiled-step0 review.md; ledger row). The 2026-11-23 f/5.6 reading of 1.96 not reproduced (1.64-1.80).
- Four-shot carries about 1.4-1.5x single-shot detail at the close-up (one band, one capture). MEASURED (ledger row tiled-step0).
- Gather phase: B3 power 14 % lower at half phase on the butterfly master, none on a scarab master. MEASURED (plan row 40).
- Election: each halving of step buys 1.5-1.85x SNR power from 48 to 6 units. MEASURED (plan 9.1).
- Step: step 20 loses at most 3.4 % on thin structures (step 8: 1.8 %); 5 % crossed between 20 and 40 (40: 5.5 %, 60: 9.0 %, 80: 11.4 %). MEASURED, not reviewed (impl/step-gap). C2 width on owner's stacks 18-21 units. MEASURED (plan row 51).
- Hairy regions: 11-24 % of lit pixels hold two sharp layers; master follows the back one on 17-20 %. MEASURED, no validated control (plan F4).

Capture timing and storage
- Four-shot group costs 4T + 3.1 s; 3.2 s group 1.4x light per capture second of 1 s, 3.8x of 1/4 s. MEASURED (plan 1.1).
- C7 (a), night 9: overhead a group 3.86 / 3.18 / 3.13 s at 0.1 / 0.4 / 1 s; gap minus shutter 0.61 / 0.50 / 0.50 s. MEASURED (rig-night9.md part 3).
- Equal-time pair on today's build: detail 0.99-1.01, noise power 0.68-0.71. MEASURED (plan row 36).
- Windows-first on 1 s stacks: noise power 0.48-0.54 of before, restoration off. MEASURED (plan row 21).
- Exact assembly costs 2.3x the render pass (impl README "accept"). MEASURED.
- Product stack GPU render peaks about 42 GB private; first render 44.1 s (c7) vs 42.8 s (12-09 build). MEASURED (plan row 48).
- 340-plane scarab about 65 GB; RAW about 31 MB stored at the close-up; whole-depth close-up tile about 236 planes, 70 min, 59 GB DERIVED. (plan 8.4; ledger row tiled-step0).

## Owner decisions and taste

- Lamp on for the session: "not built. Shooting stack after stack is not a use to design for" (plan 10 Decided 1, owner's decision paraphrased in the plan).
- Holds: "wanted, built generically. Not for this house but for arbitrary set-ups" (plan 10 Decided 2; spec C8).
- "definitely hold heater during every capture" (impl README "Decided on 2026-12-11" 1, relayed by the root).
- C1 default: "as recommended": behind its switch; default only after P4 and a rendered pair on the rig (plan 10 Decided 3).
- Body control: "left to the round, and not built" (plan 10 Decided 4).
- Every other recommendation: "yes, go with your reco" (plan 10 Decided 5).
- Implementation scope steps 0-2: "yep"; access: "full access"; installs: "full permission to update install w/e on the computer and rig" (plan 12).
- Windows-first: owner preferred the all-four-shots render in A/B crops (relayed; impl README 2026-12-11 2); yes to the default 2026-12-12, accepting CPU-fold first renders 11-18 % slower.
- Settle 15 min: "1. yes. 2. yes, detect idle though." (impl README 12-13 Decided 1).
- R3: "i prefer today's in both crops." (impl README 12-13 Decided 2; plan row 43).
- Spot tool, hair prototype, rig session: "2. yep 3. yep 4. yep" (same).
- Relief: "I would make it an option in Develop. it's a tradeoff. but yes, my feedback still stands, but some other parts I do like. hence the optionality." (impl README 12-15 evening).
- D3 hue: stays as today (relayed by the root; no record holds his words) (impl README 12-15 evening 4).
- No control for what an existing control does (plan row 38).
- Gain map: yes on 2026-12-16 22:20 after the check page (impl README 12-16).
- Smear report on from 16 planes: yes (relayed) (impl README 12-15 Decided 1).
- Rig by day: "I'm at work, so you can go ahead with any rig use as you normally would at night" (impl README 12-15 evening 3).
- Subject ends: "i'd rather have the tool find the subject's ends. i think it's more precise at this point" (rig-night7.md).
- Tiling: "yes, park the tiling for now": parked until the XY stage, no hand-moved pilot (ledger row frontier-tiled-step0-analysis).
- Accepted on 2026-12-10: D2 knee 0.8 default with Highlights beside it; D4 only if wanted; D8 chart frame "do it"; D9 not to build; F3 capture extension on; F5 not before F4; P1 on once controls pass; P2 part 2 left until F2 or lifts; P3 decided on engine numbers; f/8 stays; converter pair only if willing (plan 10).
- Q47 body lift refused earlier; Relief therefore never a default (plan row 62).

## Contradictions

- D6 state: plan 14.5 (dated 2026-12-16) and impl README 12-15 say `STREHL_GAIN_MAP` off; registry says on since gain-map-on 2026-12-16 and c17 (installed 2026-12-17). The registry is later.
- Plan header "Nothing in this document is implemented" and Summary "No item was built" (2026-12-10) against 14.5 (2026-12-13 to 16). 14.5 is later.
- Furnace blur 0.23-0.24 px (plan 8.1, review) against 0.25 px (row 1, 2026-12-11).
- Blue rows 514 of 3088 (plan 1.1, item 14) against 520 of 3168 (row 8, 2026-12-11).
- F2 "about half" (Summary 4, ranked 5) against "a third" (row 26, 2026-12-11).
- Equal-time noise 0.32-0.36 (14.2, row 22) against 0.68-0.71 (row 36, 2026-12-13).
- D5 "6 to 8 % luminance loss" (ranked 17) against 1.000 kept (row 37, 2026-12-13).
- "The gate refuses good groups" refuted (9.1) against partly true: witness 1.28-1.32x high (row 10, 2026-12-11).
- C3 precision +-0.002 (C3, exposure.md 2c) against +-0.025 per probe (row 2).
- Windows-first detail 1.020 / 1.059 / 1.124 (row 21) against 1.07-1.80 with the stored fit, part of it the restoration's halo (row 31, 2026-12-13).
- expose-long lane detail 1.02-1.05 against review 0.99-1.01 (impl README lanes table).
- c4-pair lane 0.913 / 0.952 (less detail) against reviewed 0.961 / 1.001 (same record, "After the review", 2026-12-16).
- Calibration's f/7.1 sensor reading 1.16-1.80x against single frames 0.992 / 1.045 (c4-pair review 6): direction agrees, size not.
- Settle: night6-analysis proposed 13 min; its review keeps 15 (2026-12-15).
- Close-up detail: 2026-11-23 f/5.6 reading 1.96 against 1.64-1.80 on re-read (tiled-step0, 2026-12-17).
- Frame blur: "15 to 23 % of frames" (frame-blur brief) against every frame of n2-n4 softer (row 34).
- Install times: integration.md "installed at midnight" / "since 03:15" against rig records (impl README 12-13 notes it unreconciled).
- C7 overhead: plan "0.78 s a shot", "3.0-3.2 s a group" (2026-12-10) against night 9 3.13-3.86 s a group, 0.50-0.61 s gap minus shutter (2026-12-17; different quantity, includes transfer).
- Hold settle: hold-picture and day-2 open list "120 s covers the 5 % level only" against 900 s since 2026-12-13.

## Thin ground

- Chromatic effects: only F3 (parked) and the lateral-colour refinement; every fold and restoration measurement of the round is green (plan 11, item 5).
- Colour: no chart frame, matrix not measured under the rig's lamp (D8 never run).
- Demosaic beyond four-shot assembly: nothing in these sources.
- Site delivery: one local branch, unmerged.
- Restoration lens model: one lens, one subject for the stored fit; no screened f/5.6 fit; no transfer ladder.
- Noise in red and blue, and noise in the finished picture across apertures (c4-pair could not compare noise: f/8 repeats read 13-28 % apart).
- Second subjects: the equal-time pair, step-gap and hold-picture rest on one subject each.
- Stand against specimen: never separated (block R not shot).
