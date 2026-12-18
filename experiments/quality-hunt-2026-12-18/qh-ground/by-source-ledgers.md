# qh-ground: what the ledgers say (engineering ledger, dispatch history, milestone ledger)

Sources mined: `docs/agents/engineering-ledger.md` (EL, rules 1-58, read whole),
`docs/agents/experiment-history.md` (EH, read whole; it is the 2026-09/10 research program),
`docs/agents/milestone-ledger.md` (ML; rows 657-1054 read whole, i.e. 2026-11-01 to 2026-12-18;
older M-rows and 2026-10 rows scanned for outcomes only). Defaults checked against
`C:\strehl-scratch\impl\qh-ground\registry.md` (REG, from `scripts/check-defaults.py`).
Where ML or REG left a state unclear, two records were read for the state only:
the frontier plan's state table and rank table (FP = `docs/proposals/2026-12-image-quality-frontier.md`,
lines ~115-140 and ~1520-1560, dated 2026-12-15) and `experiments/opportunities-impl-2026-12-05/README.md`
(OI5), plus `experiments/n4-guide-tone-2026-11-29/README.md` (N4R).
A switch named in ML that is absent from REG and from `crates/` lives on an unmerged branch only
(checked by grep of `crates/` and `scripts/` on main a9f1e46c7: COLOUR_FOCUS, SITE_HITS,
GROUND_ISLANDS, RESIZE_ORDER, RESTORE_TARGET, RESTORE_JOINT_CHANNELS are not on main).

## capture and rig

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| f/8 as the default aperture; calibration compares f/5.6 and f/11 on the subject and keeps the sharpest | ML decisions-aperture-2026-12-07 | default on | rig-verified 2026-12-07: pass chose f/8 as direct sweeps did, +52.5 s a calibration (MEASURED in ML) (default: ML "installed") | a subject or lens state where the pass picks otherwise |
| f/7.1 against f/8 (plan C4) | ML frontier-impl-c4-pair-2026-12-16; FP rank 22 | refuted by measurement | f/7.1 no gain as finished picture: B2 0.961 [0.956,0.966] vs null 1.002; nothing at native size, 1.5 % at Web (MEASURED, reviewed) | a fair repeat (lamp warm, f/8,f/7.1,f/7.1,f/8, levels within 1 %); FP says retest after R1-R3 |
| f/8 against f/5.6 on the butterfly | ML night-rig-2026-12-07 | refuted by measurement (f/5.6 loses) | f/8 finest detail x1.44-1.55 after brightness correction (MEASURED) | a different lens set-up |
| store per-aperture focus offsets (3.3) | ML decisions-aperture-2026-12-07 | refused on evidence | "3.3 offset measured inside the pass, not stored (no image gain)" | an image gain from a stored offset |
| focus follows the aperture (V5+A29 offsets as data) | ML night-capture-2026-12-07 | default on | DONE, Pi deployed (default: ML, not in REG: host-side) | n/a |
| warm-up rule: wait until drift < 0.2 px/min (13.7 min after switch-on) | ML night-capture-2026-12-07; decisions-ui-2026-12-07 | default on | rig law (MEASURED); slider added 2026-12-07 with trade-off shown | n/a |
| sentinel planes (V3: first and middle planes retaken) | ML night-rig / night-capture-2026-12-07 | built, off by default | "sentinels recommended default off" (rig), option off (capture lane) | evidence a sentinel catches drift the warm-up rule misses |
| focus-creep compensation (3.1) | ML decisions-creep-2026-12-07 | refused on evidence | about 5 units a stack; no image gain | a stack where creep is visible |
| time/drift law as a prior for per-frame placement (A25, A26) | ML night-drift-2026-12-07 | refuted by measurement | held-out census unchanged on four stacks; monotone sweeps make time a function of focus (MEASURED); nothing built | a non-monotone sweep order |
| GA5 breathing sweep as independent magnification truth | ML night-rig-2026-12-07; specular plan GA5 | refuted by measurement | sweep fails its gate: 12.64 ppm/unit linear, tracks bend locally (MEASURED) | a stage that moves the subject (no breathing) |
| heating hold (C8): quiet the furnace during a capture; settle 15 min | ML rig-day2/hold rows; FP C8; night6-analysis | default on (owner's rig defines it) | furnace costs about a tenth of mid-band signal at 1 s and 3.2 s (MEASURED); settle 120 -> 900 s on owner's yes 2026-12-13 | n/a |
| shorten settle to 13 min | ML frontier-impl-rig-night6-2026-12-14 | refuted by measurement | "the settle stays 15 minutes (the 13-minute proposal overturned)" (reviewed) | a new settle probe |
| hold kept across a session's stacks (only first stack waits) | ML frontier-impl-session-hold-2026-12-15 | default on (installed candidate 16) | owed: owner's short acceptance; 90-min cap passes rig day 10 | n/a |
| bathroom fan as a disturbance | ML rig-night6 | refuted by measurement | "no sign the fan matters (bounded)" | n/a |
| smear report: frames blurred along one axis during exposure | ML frontier-impl-frame-blur-2026-12-12 | default on (report only) | REG STREHL_FOLLOW_SMEAR auto, from 16 judged planes; review: furnace smears every frame (reviewed "stands, with stated limits") (default: check-defaults) | leaving smeared frames out of the fold (not built) |
| leave smeared frames out / retake them | ML frame-blur round 1 brief | proposed, never built? | only the report shipped; 8-15 plane band stays behind `=on` (state unconfirmed) | detector recall above 0.44 |
| stillness from RAWs per exposure (C3) | ML c3c2; FP | built, off by default | `plan.stillness_probe` off (FP) | n/a |
| measured step from through-focus width (C2) offered in Capture | ML step-thin, step-offer, rig-night7 step pair | built, off by default | offered as option off; step 12 vs 8 loses 1.2-2.0 % mid band, ~4.3 % next band, nothing visible (MEASURED, reviewed, one subject) | a rig night on a usual subject; owner's word |
| expose by capture time (C1, `plan.exposure`) | ML frontier-impl-c1, expose-long | built, off by default | as built it can only keep or shorten the shutter at base ISO (finding S1); planner not merged | owner choice to go past full exposure with a covering rung (parked) |
| lamp steadiness check, rungs on whole ripple periods (C5) | ML frontier-impl-c5; FP rank 10 | built, off by default | `capture-lamp.json` check_in_calibration, rung_rule false (FP); 0.1-0.3 % settled, 1.7 % after off-on (MEASURED) | bands seen in a short rung |
| lamp's first minutes soften frames | ML frontier-impl-rig-day7-2026-12-15 | stopped (first look only) | session 1 shot (14 blocks), UNVERIFIED, not reviewed; session 2 not run | analysis of day7 blocks |
| first group of a product Start rings for a few seconds | ML frame-blur round 17; rig-night6 | stopped (cause unknown) | "ring-down of a few seconds, cause unknown" | a separating rig test (day 7 session 2) |
| storage admission from stored sizes (C6) and plan byte estimate | ML frontier-impl-c6; closeup-cal | default on | bound 168 MB a frame vs 44-53 stored (MEASURED); STREHL_PLAN_BYTES on (default: check-defaults) | n/a |
| calibration sweep extends past the window at close-up | ML frontier-impl-closeup-cal-2026-12-17 | default on | STREHL_SWEEP_EXTEND on (default: check-defaults) | n/a |
| tiled capture (close-up tiles of the subject) | ML frontier-tiled-step0-analysis-2026-12-17; tiled scoping | deferred by the owner | close-up 1.9-2.1x detail per unit subject as shot, 1.6-1.85 at equal light (DERIVED, reviewed); "yes, park the tiling for now" | the XY stage built |
| time between shots, 0.78 s (C7) | FP rank 23; ML rig-night9 row | stopped (measured, no build) | 3.1 s of every group is camera overhead (MEASURED); C7 (a) measured on night 9 | a PTP route that shortens it |
| sixteen-shot pixel shift | ML sony-capture-ui-2026-11-07; opportunities-2026-11-28 | proposed, never built? | "sixteen-shot selection unresolved"; series taken in PTP lab only (state unconfirmed) | owner request |
| no shutter wear on dropped frames | memory / ML decisions-2026-12-07 header | decided by the owner | "nothing that costs shutter wear" | n/a |
| Setup page: camera/lens/rig/light parts for any camera (E1-E4, P1-P10) | ML setup-page-2026-11-27 | proposed, never built | rows unassigned; E3 noise model from a measured part, E4 lateral colour from nothing, P5 detail, P10 colour focus | owner asks to build |
| subject outline, auto mask, subject-driven bounds and metering (S1-S4) | ML shd-s, shd-s4-engine, shd-desk | default on | built 2026-11-23/24; not built: add/subtract brush, depth limit | n/a |
| RAW-referred clipping view, probe group, infill | ML shd-desk-2026-11-24 | proposed, never built | listed "not built" | n/a |
| stillness check before Start, light warm-up wait, per-colour test-shot levels (Q3,Q4,Q6,Q7) | ML shd-q-capture-2026-11-23 | default on | built, unit-tested, rig gates open | n/a |
| camera power cut when host dies | ML frontier-impl-camera-safe-2026-12-11 | default on | rig-proven | n/a |

## exposure and highlights

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| highlight tiers (shorter groups per plane) fused at the gather (X3, X4) | ML shd-x3-tiers, shd-x4-fusion | default on | REG STREHL_HIGHLIGHT_FUSION on; 17 of 21 rig planes fused; bytes identical without tiers (default: check-defaults) | n/a |
| dense highlight fusion (no per-site list) after 46.4 s vs 3.9 s incident | EL rule 51; ML capture-fixes-2026-11-25 | default on | 4.8 s, pixels identical (MEASURED) | n/a |
| exposure ladder: several highlight shutters per plane (N13), from survey (N15), shorter group where shortest pins (N16) | REG STREHL_HIGHLIGHT_LADDER; exposure-ladder-2026-12-04 | default on | unit test: pinned sites 0.8 % from truth fused, 25 % clipped (default: check-defaults) | n/a |
| N14: a long tier for the body | exposure-ladder README "N14 ... Not built" | proposed, never built | heading only | a dark-bodied subject losing shadow detail |
| refused highlight groups rebuilt from measured member positions | exposure-ladder README; memory | default on | owner 2026-12-04 "it's OK. ship it." | n/a |
| GH1: companion failing structure test fused at its measured shift | ML specular-subject-impl/defaults; REG STREHL_HIGHLIGHT_SHIFT | default on | fuses 182 of 182 planes (was 94) (MEASURED) (default: check-defaults) | n/a |
| GH2: replace at the tap, not in a window | ML specular-next-2026-12-05 | refuted by measurement | "GH2's premise refuted (ring at most about 8 % more noise)" | n/a |
| GH3: image-wide develop ceiling | REG STREHL_HIGHLIGHT_CEILING | built, off by default | default `image`; "No stack in hand leaves a pinned plane unfused under GH1" (default: check-defaults) | a stack with an unfused pinned plane |
| hand-over test robust to registration (7x7 window sums) | ML fix2-handover-2026-12-09 | default on | REG STREHL_HIGHLIGHT_HANDOVER window; 1.6 s capture fuses 16 planes, none refused (default: check-defaults) | n/a |
| highlight-plan journal (later renders read shifts back) | ML r8-plan-2026-12-08 | default on | REG on since 2026-12-08 by the owner's decision; pixels identical, 11-15 s saved (default: check-defaults) | n/a |
| A23/A24 short-member row term (fields) | ML sw-a23-2026-12-07 | built, off by default | +35 %, no image gain; removes 0.13-0.21 px at held-out glints, glint metrics barely moved (REG STREHL_HIGHLIGHT_ROW_TERM off) | a glint-core metric that moves |
| rebuilt highlight members placed with fields | REG STREHL_HIGHLIGHT_REBUILD_FIELDS | refuted by measurement | no difference: s29 0.9788 vs 0.9779 (MEASURED) | n/a |
| Body first: base exposure set for the body, tiers for glints | ML fix-exposure-2026-12-09, fix-e1m1 | stopped (off pending E1) | "Body first off pending E1"; "not a candidate yet" | E1 base-clipping fixes proven on a capture |
| longer exposure with wider step (3.2 s step 20 vs 1 s step 9) | ML frontier-impl-expose-long-2026-12-13; pair | built, off by default (planner) | keeps level detail at about 0.70 of noise power on today's build; "the old third was the old gate" (reviewed) | rung policy after rig night 5; owner choice |
| butterfly's logged highlight ratio 24 vs frames 10 and 100 | ML decisions-ratio-2026-12-07 | default on (log fix) | log-only bug, pixels unchanged | n/a |
| 1.6 s base fails hand-over: cause | ML fix2-longbase-2026-12-09 | refuted by measurement (not offset, response or lamp) | frames move and gate reads local mismatch; sensor-halves step up to 2.7 % (MEASURED) | n/a |
| ISO 100 against ISO 400 for the full plan | ML expose-long update 2026-12-15 | proposed, never built | "optional pair"; calibration inherits the camera's ISO | owner wants it |

## alignment and placement

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| direct sparse multiscale pairwise fits + global solve, no chaining, no fixed reference | EL rule 6 | default on | 105/105 frames at 6.76 px held-out end-to-end (MEASURED); "usable, not solved" | n/a |
| discard spans 1-2 from the solve | EL rule 6 M103 amendment | default on (known-harmful stopgap) | max per-frame placement error 628.1 px with discard (MEASURED fact 1408) | a calibrated short-edge replacement |
| fitted shrinkage correction transferred across scenes | EL rule 6 | refuted by measurement | transfers 0 of 18 cross-scene pairs, worst 83.4x worse | n/a |
| iterated_wide end-to-end improvement | EL rule 6 M103 | refuted by measurement (where merge consumes it) | end-to-end 150.3 -> 2.9 px, per-frame 36.4 -> 37.5 px | n/a |
| GA: in-focus alignment (variance-stabilised tiles, glint mask, held-out census chooses map) | ML specular-subject-impl/defaults-2026-12-04; REG STREHL_ALIGN_TILES | default on | census span 4 scarab 0.26 vs 0.42 px; placement median 0.131 vs 0.282 (MEASURED) (default: check-defaults) | n/a |
| GA tile pass at capture | ML specular-next-2026-12-05 | deferred by the owner | "GA tile pass at capture (deferred)"; owner "note down for a later time" | owner |
| A5: in-focus masks rebuilt in a second pass | OI5 A5 | refused on evidence | refused (OI5 heading) | n/a |
| A6: frame's in-focus mask read where its band is | OI5 A6 | default on | OI5 "(default)" | n/a |
| Q2: constrain global rotation (zero or linear) | ML q2-rotation-2026-11-28 | built, off by default | no arm improves both holdouts: zero 6.52 -> 7.10 px; REG STREHL_ALIGN_ROTATION free | per-frame placement measured at subject |
| Q6: placement check (each frame against merged result where it is in focus) | ML q6-placement-2026-11-28 | built, off by default | instrument; real-stack runs not done at first; used later by GA/specular work (REG off) | n/a (instrument) |
| N3: stopped-down guide frames as nodes of the solve | ML n3-guide-align-2026-11-29 | built, off by default | after sweep 2.95 -> 1.84 px but span-32 held-out 3.63 -> 5.35 px; crops unchanged (MEASURED); REG STREHL_GUIDE_ALIGN off | optional per-stack toggle (never wired?) |
| frame refinement after alignment (item 10) | ML a7cr-fourshot-impl-2026-11-17 | refuted by measurement | MEASURED harmful: fused green fine 0.814 -> 0.783 (REG keep off) | n/a |
| local correction of adjacent-plane placement residuals before fold | ML fix-placement-2026-12-09 | stopped (stop rule) | code on branch fix/placement 11e539bf6, not merged | n/a |
| GH1 placement rise | ML specular-next-2026-12-05 | refuted by measurement (artefact) | rise was glints in the check's tiles: 0.077 vs 0.080 excluded | n/a |
| blur-equalised edges (R5/M78), metacalibration (R4) | ML M78 row; EH "Post-transfer marigold" | refuted by measurement | M78 conservation improvement failed held-out; R4 killed by M23 three ways | n/a |
| RAFT learned translation, local placement in compact consumer | EH "Fixed learned-translation...", "Compact reconstruction with retained local placement" | refuted by measurement | photographic null / near-null (2026-10-17) | n/a |
| A7CR gathered frames 0.13 px per plane apart, magnification step 8 % short | ML a7cr-fourshot-quality-r2 | proposed, never built? | measured fact; no correction row found (state unconfirmed) | n/a |

## fusion and the fold

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| ensemble gate (average where stack shows no signal) | ML image-quality-2026-11-02 | default on | REG STREHL_PYRAMID_ENSEMBLE on (default: check-defaults) | n/a |
| pooled evidence across finer bands | REG STREHL_PYRAMID_POOLED_EVIDENCE | default on | better than per-band evidence against truth (per REG) | n/a |
| RGB-domain fusion | ML image-quality-2026-11-02 | refuted by measurement | "RGB-domain fusion rejected" | n/a |
| occlusion see-through ghosting; frame-agreement averaging | ML image-quality-2026-11-02 | proposed, never built | "recorded as open" | n/a |
| depth-guided fusion (STREHL_FUSION=depth) | ML a7cr-full-potential-2026-11-14 | built, off by default | SNR x2.15 but finest 0.78-0.80; lifts dark ~10 % (REG off) | restoration port; dark lift fix |
| calibrated fusion (item 2) | ML a7cr-fourshot-impl-2026-11-17 | built, off by default | fine 1.09/1.01/1.01 at SNR 1.83/1.81/1.45x; blue and dark-level bars missed | bars met |
| items 4 and 6 of four-shot proposal (need per-plane weights) | ML a7cr-fourshot-impl-2026-11-17 | proposed, never built | "not built (need per-plane weights in strehl_core::pyramid)" | per-plane weights |
| GS1 surface depth map / GS2 surface prior | ML specular-subject-impl, specular-next | refuted by measurement | GS2 failed gates; GS1 fails GS2's gates on three maps | n/a |
| GS4 veil subtraction | ML decisions-gs4-2026-12-07 | refuted by measurement | gate (veil between beads < 10 % of body) failed: 0-4.6 % | n/a |
| E14: glints as their own layer (premise: glints drawn too big) on compact glints | ML night-glints-2026-12-07 | refuted by measurement | +1.16 planes scarab, spread equal to null; butterfly +0.39 | n/a |
| GS3 glint layer (glints drawn from their own focus) | ML night-gs3, sw-gs3b/c, r8-rims, r8-glint-ship | default on | glint size over own focus 2.12 -> 1.04 scarab; on 2026-12-08 with RESTORE=split, +2.0 to +4.4 % (MEASURED) (default: check-defaults) | n/a |
| site lift: four site planes folded as mean plus predicted details (zipper fix) | REG STREHL_SITE_LIFT; OI5 "site lift"; spec 2026-12-site-lift-fold-spec | default on | column alternation -2.31 % -> -0.02 % (MEASURED); review: not visible on smooth body, default holds (ML sw-site-lift-look) | n/a |
| green pair lift (four-plane merges) | REG STREHL_GREEN_PAIR_LIFT | default on | pair offset -85.5 % -> +0.2 % (MEASURED) | n/a |
| zipper attributed to the frames (f0f6f8eca) | OI5 "The ladder zipper" | refuted by measurement (metric artefact) | withdrawn metric read a smooth ramp as alternation (+0.0798); fold makes it | n/a |
| E2: ensemble coherence thresholds scale with depth | OI5 E2 | default on | default on 9cd81f5f7; byte-freeze re-baselined | n/a |
| E10: selection weight lower bound exp(-60) | OI5 E10 | default on | default 241d486ff | n/a |
| E1: noise unit floor 1 DN^2 lowered (STREHL_NOISE_UNIT_MIN) | OI5 E1 | built, off by default | "an option, not the default" | n/a |
| E5: elect on neighbours only (energy leave-one-out) | OI5 E5 | refused on evidence | fine detail averaged with defocused frames; refused as default; option CPU only | n/a |
| P1 one level per plane; F1 depth product; F2 matched fusion of the finest band | ML frontier-impl-matched-fusion-2026-12-11; FP | stopped ("not now") | F1/F2: about half the election's noise power above 0.30 c/px (MEASURED, Python); prototyped, not merged | P1 needed under F2 or flash |
| F4 front layer at depth edges (hairs over wings) | ML frontier-impl-f4-proto-2026-12-13 | refused on evidence (rule 57) | measurable, not seen at native scale on two subjects (ARGUED); needs F1 | a visible broken hair at native scale |
| F5 veil behind a defocused foreground | FP rank 18 | proposed, never built | 6 % of a hair's contrast, master keeps half (MEASURED, one crop); "do not build until F4 accepted" | F4 accepted |
| optimal estimator vs pyramid fold; what a denser stack buys | ML frontier-fusion-2026-12-10 | stopped (research, fed F1/F2) | DONE 2026-12-10 | n/a |
| demoted single-shot planes win plain ground: per-plane noise (Q26 noise) | ML q26-demoted-noise-2026-11-28 | built, off by default | demoted planes take 90.5-99.1 % of ground coefficients; relative arm ground noise power 0.19-0.27, but 10-35 % S/N lost on their in-focus tiles (MEASURED); REG off | second subject, rule 51 timings, owner |
| demoted group folds all four members (Q26 members) | ML q26-demoted-members-2026-11-28 | built, off by default | ground noise about halves; does not combine with DEMOTED_NOISE (0.658) | superseded in practice by N11 refused-group assembly |
| E5 focus evidence for ordinary stacks (desktop depth lens) | ML desktop-studio-2-p8 | built, off by default | +215-319 s on a 9 s render; usable coverage 3.8 % (MEASURED) | cheaper evidence |
| learned focus selection (StackMFF), multisource seams, coherent estimator, membership pyramid, soft gate, spectral fusion, weevil fusion order (2026-09/10 program) | EH sections 42-1336; ML raw-quality-2026-10-27 rows | refuted by measurement | each rejected photographically or null; printer membership pyramid a qualified local gain, marigold transfer rejected, vitamin-C tradeoffs; native-spectral-fusion-pilot rejected; weevil-fusion-order null | a new subject class where these failures do not apply |
| soft (Gaussian) gate kernel | REG STREHL_SOFT_GATE | built, off by default | "None is the shipped top-hat Gate and must remain the default" | n/a |
| average coarse bands instead of selecting | REG STREHL_PYRAMID_MEAN_COARSE | refuted by measurement | deliberately left at 0 (measured) | n/a |
| significance weighting | REG STREHL_PYRAMID_SIGNIFICANCE | refuted by measurement | moves every byte while failing its criterion | n/a |
| robust election, outlier mask (M89, M123) | REG STREHL_ROBUST_ELECTION; EL rule 40 | refuted by measurement | M89 rejected on five bars; off | n/a |
| temporal energy guide | REG STREHL_TEMPORAL_ENERGY | built, off by default | "EXPERIMENTAL"; desktop sends off unless checked | n/a |
| deep-stack softening | ML stacking-improvements-2026-11-02 | refuted by measurement | "deep-stack softening absent on bug-4" | n/a |
| focus-breathing super-resolution | ML super-resolution-2026-11-01 | refuted by measurement | small local gain, no visible improvement; not integrated | n/a |

## four-shot assembly and demosaic

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| four-shot assembly in the stack | ML sony-a7cr-2026-11-13, a7cr-impl | default on (product path) | 1.8x green fine-detail SNR over one shot, same run (MEASURED); REG STREHL_PIXEL_SHIFT reads off (see Contradictions) | n/a |
| colour carry: 12-plane merge, native sites kept | ML a7cr-full-potential; REG STREHL_CARRY_RGB | default on (pixel-shift only) | SNR power 11.9/12.8/11.8 vs remosaic 6.6/8.3/5.9 (MEASURED); owner decision 2026-11-16 | second subject |
| member residual compensation (group rescue) | ML a7cr-full-potential 2026-11-16; REG STREHL_PIXEL_SHIFT_RESIDUAL | default on | 13 of 14 demoted groups assembled, 1.43x fine SNR; reversed placebo 10 % worse (MEASURED) | n/a |
| plane check judged in px against blur width (Q5) | ML shd-q-planecheck-2026-11-23 | default on? | reported on branch, not merged at the time (state unconfirmed) | n/a |
| CFA-parity-free registration luma in the four-shot check | ML capture-fixes-2026-11-25 | default on | GROUP_CHECK_VERSION 3; verdicts unchanged on scarab and weevil | n/a |
| N11: refused/incomplete groups rebuilt from measured member positions | ML n11-measured-assembly-2026-11-29; REG STREHL_PIXEL_SHIFT_ASSEMBLY | default on (`refused`) | s29 ground about halved, finest S/N about doubled (restoration off); no gain on clean stack (MEASURED) (default: check-defaults) | n/a |
| windows-first four-shot gate (each group judged at its own windows) | ML frontier-impl-gate-windows-2026-12-11; REG STREHL_PIXEL_SHIFT_OFFSETS | default on | owner's yes 2026-12-12; first render 44.1 vs 42.8 s (MEASURED) (default: check-defaults) | n/a |
| P4 exact assembly (every group used as four shots) | ML frontier-impl-p4b; FP | built, off by default | `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` off; "not a default before a restoration change"; engine refused 15-36 of 52 groups on product stacks, 107 of 121 on a 1 s stack (MEASURED, FP) | restoration change |
| P3 sharper gather for four-shot assembly | ML fix-gather, fix2-gather-2026-12-09, p2-hits P3 step 0; FP rank 9 | stopped (twice) / never built (P3) | fix2: scarab B3 -3.7 % at matched noise, no candidate; P3: B3 power 14 % lower at half phase (MEASURED), predicted fix not run in engine | P3 built and shown in a finished picture |
| glint-aware gather (sharper away from glints, Catmull-Rom beside) | ML fix2-gather-2026-12-09 | stopped (no candidate) | code on branch fix2/gather a48782ff4 | n/a |
| chroma difference filter `measured` instead of 1 px smoothing (item 3) | ML a7cr-fourshot-impl; REG STREHL_CHROMA_FILTER | built, off by default | red error 82 % -> 12 % of signal at 0.25-0.40 c/px (MEASURED); wants CA_COMPONENTS first | second subject |
| cross-channel borrowing for red/blue | ML a7cr-fourshot-quality-2026-11-16 | refuted by measurement | 1.00-1.07x | n/a |
| Hamilton-Adams directional demosaic | REG STREHL_DEMOSAIC | refuted by measurement (reverted) | landed d67fe13b, reverted 0c236d85: HF power 1.50x in flattest 5 %, 0.99x gradient at sharpest | n/a |
| MHC interpolation-range limiter; DDFAPD; joint CFA inverse; vectorial Huber | EH 2026-10 sections | refuted by measurement | rejected photographically / softer, non-converged | n/a |
| A7CR filled blue rows as a site map in the noise model (P6) | ML frontier-impl-p6; REG STREHL_FILLED_SITES | built, off by default | 520 of 3168 rows, noise factor ~0.537 (MEASURED); not offered | P2 or blue detail work |
| four-shot gate on device (Q13) | ML night-q13-2026-12-07 | default on | 472/472 groups bit-identical, first renders 16-30 % faster | n/a |

## noise

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| one injected noise model, never per-stage | EL rule 3 | default on | prior project's 2-5x defect | n/a |
| measured per-band gate floor per frame | REG STREHL_GATE_FLOOR | default on | constant 0.8898 exact only unwarped (default: check-defaults) | n/a |
| self-built flat field from the stack's own frames (item 1) | ML a7cr-fourshot-impl; REG STREHL_SELF_FLAT | built, off by default | pattern share green 0.288 -> 0.093, four-group 0.485 -> 0.134; rolled placebo 0.409 (MEASURED) | second subject; rule 57 visibility |
| stored 32-frame burst flat map | ML a7cr-fourshot-quality-r2 | refuted by measurement | "the stored 32-frame burst map is worse than none" | n/a |
| P2 photosite hits and ground islands (lone coloured specks) | ML frontier-impl-p2-hits-2026-12-13 | stopped (parked, rule 57) | specks 11 -> 7 on scarab (MEASURED); code on branch only | a picture where specks show at export size |
| P5 dark pattern shared by planes (stored dark map) | FP rank 20 | proposed, never built | 0.30-0.36 DN rms, same shape after 2.7 h (MEASURED); share in master not measured | measure share first |
| D7 noise map export | FP rank 17 | proposed, never built | "not started" (FP state) | n/a |
| E3 apply: scale band 0 noise model by measured unit | OI5 E3 apply | refused on evidence | up to 3 % subject detail for 2-2.5x ground noise; "the ground must stay black" | n/a |
| E3 measure: each band's noise in model units in every render | OI5 E3 | default on? | built 734175c38 (state unconfirmed) | n/a |
| averaged green rho = +0.073 (var 0.5365 sigma^2) | ML M72 row | proposed, never built? | ~3.6 % sigma error on averaged-green paths (question text; state unconfirmed) | n/a |
| PRNU kappa 0.3096 % into the model | ML M90 row | proposed, never built? | measured, "never put in the model" (2026-09; state unconfirmed) | n/a |
| signed black (no clamp) to output | EH "Signed RAW black-subtraction" | refuted by measurement | shadow bias down, texture RMSE worse; no default promotion | n/a |
| spatial noise floor of first two bands | REG STREHL_SPATIAL_NOISE_FLOOR | built, off by default | not compiled in default builds | n/a |

## restoration and sharpening

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| optical restoration of the measured in-focus OTF (pixel-shift stacks) | ML a7cr-full-potential 2026-11-15/16; REG STREHL_OPTICAL_RESTORE | default on (pixel-shift with carry) | owner decision 2026-11-16, second subject pending (default: check-defaults) | n/a |
| older estimator-era STREHL_RESTORE stage | REG STREHL_RESTORE | built, off by default | "DARK ... a finished stage nobody switched on" | do not confuse with OPTICAL_RESTORE |
| Detail control safe/crisp (D2/D3 of shd plan) | ML shd-d-detail-2026-11-24; REG STREHL_DETAIL safe | default on (safe) | Safe gated on four stacks; Crisp misses on two; FP: safe and crisp give the same file (VERIFIED) | R3 or a working Detail range |
| never skip restoration silently; target never below system (Q1, Q2) | ML shd-q-restore-2026-11-23 | default on | weevil fit failure cause open (MEASURED) | n/a |
| restoration models the gather kernel (item 5) | ML a7cr-fourshot-impl; REG STREHL_OPTICAL_RESTORE_GATHER | built, off by default | fitted cutoff absorbs most of it, SNR unchanged | n/a |
| locally adaptive restoration | ML a7cr-fourshot-quality-r2 | refuted by measurement | null, 1-2 % | n/a |
| GR1: carry glints through restoration (cap 4) | ML specular-next-2026-12-05; REG STREHL_RESTORE_GLINTS carry | default on | scarab detail far from glints 2.80x vs guard 2.10 | n/a |
| GR2: capped restoration tiles | ML specular-subject-impl; REG STREHL_RESTORE_TILES whole | refuted by measurement | GR2 breaks the wing's cutoff fit | n/a |
| restoration noise gate | ML fix-edges-2026-12-09; REG STREHL_RESTORE_NOISE_GATE | default on | on since 2026-12-09 (default: check-defaults) | n/a |
| restore clip `step` (next fused ceiling when base leaves < 8 tiles) | ML fix2-highlights; REG STREHL_RESTORE_CLIP | default on | `fused` measured worse (blend 0.93 -> 0.79) | n/a |
| restore clip `pass` (fix for few-tile level) | ML frontier-impl-restore-level-2026-12-16 | stopped (parked, rule 57) | bites 1 of 12 ladder captures; moves picture 0.19 display codes (MEASURED) | full-band render of the repeat capture |
| joint cutoff fit limited at residual 0.05, green fallback | ML fix2-handover-2026-12-09 | default on | joint fit was accepted at 0.12-0.18 | n/a |
| stored screened fit when stack has 1-7 usable tiles (R1) | ML frontier-impl-restore-gear; REG STREHL_RESTORE_STORED_WHEN_SHORT | default on | owner yes 2026-12-11; 8+ tile stacks byte-identical (VERIFIED) | n/a |
| member-1 plan fallback under windows-first | ML frontier-impl-restore-plan-2026-12-13 | default on | E1 restored again (default: check-defaults) | n/a |
| plain "Not restored" line | ML restore-short; REG STREHL_RESTORE_SAY_WHY | default on | n/a | n/a |
| unscreened stored stand-in for short stacks | REG STREHL_RESTORE_SHORT_STAND_IN | refused on evidence | review planted an unscreened 0.55, taken silently; not offered | n/a |
| depth peak test in focus distance | REG STREHL_DEPTH_PEAK_FOCUS | built, off by default | experiment | n/a |
| R3 restoration target from aperture | ML restore-gear update 2026-12-13 | decided by the owner (parked) | "i prefer today's in both crops"; code on branch | n/a |
| restore joint channels (round 7) | ML restore-gear | stopped ("change nothing") | branch a9954a254 only | n/a |
| refusal near clipping on well-exposed stacks (R) | ML frontier-impl-restore-bright-2026-12-11; FP | stopped (finding, not merged) | evidence gate mass 12, round 2 not reviewed | n/a |
| R2 transfer ladder; R4 field map (converter off); R5 two gauges | FP ranks 6, 21 | proposed, never built | R4/R5: field flat to 1.2 % f/7.1 vs f/8 (MEASURED) | owner changes set-up (R4) |
| D9 learned restoration (Noise2Noise on half-stacks) | ML frontier-learned-2026-12-10; FP | refused on evidence | 23-35 % fine noise power removed, invisible at native scale (MEASURED); "accepted: not to build" | n/a |
| deconvolution as the merge (M115) | EL rule 40 | refuted by measurement | M41 had already killed it on the noise axis | n/a |
| A15: one cutoff split by direction and field | OI5 A15 | stopped (dump only) | sector terms in the dump; nothing reaches image (state of verdict unconfirmed) | n/a |

## colour, tone and the ground

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| subject tone: white from subject's diffuse level, highlight shoulder (S4, X6) | ML shd-d-detail-2026-11-24; REG STREHL_SUBJECT | default on | n/a | n/a |
| Q47 body tone (body placed 4 stops under) | ML q47-body-tone-2026-11-28; REG STREHL_TONE_BODY | built, off by default | off "because the look is the owner's decision"; memory: grey ground banded, never a default | owner taste |
| GT1 ground key: dark ground keyed to exactly black | ML specular-*; REG STREHL_TONE_GROUND key | default on | keys 68.3 % of scarab to 0 with setae kept (MEASURED) | n/a |
| outline matte for the ground | ML specular-subject-impl-2026-12-04 | refuted by measurement | "after the outline matte was disproved" | n/a |
| ground region `robust` | ML fix-finish-2026-12-09; REG STREHL_GROUND_REGION | default on | since 2026-12-09 | n/a |
| GT3 gamut knee (engine and Develop share one limit) | ML specular-next; REG STREHL_GAMUT_KNEE | default on | elytra clipped channels 13.7 % -> 0.55 %, hue 0.23 deg (MEASURED) | n/a |
| HDR gamut blend | ML fix-finish; REG STREHL_HDR_GAMUT blend | default on | since 2026-12-09 | n/a |
| highlight knee (chroma roll-off near ceiling; magenta highlights M109) | REG STREHL_HIGHLIGHT_KNEE | default on | M109: 2.002 % magenta at default before | n/a |
| tone pin judged at next step ceiling | ML fix2-highlights; REG STREHL_TONE_PIN base | refuted by measurement (reverted) | root returned to `base` bbd3717c9; 2.5 % limit fitted on one stack | n/a |
| Q44 interpolated colour matrix | ML specular-next; REG STREHL_COLOUR_MATRIX daylight | built, off by default | daylight matrix about an eighth of out-of-gamut blue; needs a colour target | D8 chart frame |
| D8 camera colour from a grey card and chart | FP rank 19 | proposed, never built | colour not measured | one chart frame by hand |
| D1 non-positive luminance renders black (black holes in glints) | ML frontier-impl-d1; FP rank 1 | default on (bug fix) | 209-10,255 hole pixels to 0 (MEASURED) | n/a |
| D2 one roll-off for SDR and HDR, white cores | ML finish-export; FP | refused on evidence | "not built: the Glints control already grades cores" | n/a |
| D3 hue held through the finish | FP | decided by the owner | "the owner keeps today's hue" | n/a |
| GT2 Glints dial | ML specular-next | default on (desktop control) | kept as built | n/a |
| per-frame photometric normalisation (lamp wander) | REG STREHL_PHOTOMETRIC; ML frontier-photometric-2026-12-10 | default on (estimator backend) | REG note: three misreports of this default; ML M91/M99 drift 0.149 stops; frontier lane done, no default change row found | check whether the pyramid applies it (backend `estimator`) |
| N4 guide tone (coarse truth from stopped-down frames) | N4R; REG STREHL_GUIDE_TONE | refuted by measurement | "not good enough to wire": more light on ground, adds haze round bright features | n/a |
| Relief (local Laplacian, D4) | ML frontier-impl-relief-2026-12-15 | built, off by default (option) | black scale band turns blue-grey grain, fine noise 1.75-3.18 codes rms (MEASURED) | n/a |

## chromatic effects

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| A7CR lateral-CA profile (gear guard) | ML a7cr-full-potential 2026-11-15; REG STREHL_FIX_CA | default on | fringes -26 % R-G, -27 % B-G, detail within 2.5 % (MEASURED) | n/a |
| per-capture lateral-CA refinement | REG STREHL_REFINE_CA | default on | owner decision 2026-11-03 | n/a |
| axial CA (red/blue fetched from their own focus frames) | ML a7cr-full-potential; REG STREHL_AXIAL_CA | built, off by default | R-G fringe 0.673 vs 0.740; not a net win on capture 3, one subject | second subject |
| CA components (two-component register of red/blue) (item 8) | ML a7cr-fourshot-impl; REG STREHL_CA_COMPONENTS | built, off by default | fine red/blue 1.026/0.428 -> 0.077/0.048 px rms; red mid band 0.181 misses 0.15 bar | second subject |
| F3 red and blue at their own focus | ML frontier-impl-f3-focus-2026-12-13 | stopped (parked) | red +15/+22 % at fold neutral, +4.5 % B1 scarab; three acceptance lines fail; "at the edge of what can be seen" | visible gain at native scale |
| per-channel election (colour focus) | ML frontier-colour-focus-2026-12-10 | stopped (fed F3) | research done | n/a |
| razor bevel rainbow streaks | ML fix2-razor-2026-12-09 | refuted by measurement (real colour) | real colour, diffraction argued; no pipeline fix | n/a |
| fringing is optical, not algorithmic (M107) | ML M107 row | default on (CA profile) | -704.5 ppm, R^2 0.9969 | n/a |

## defects, dust and specks

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| by-hand dust tool on keyed ground | ML frontier-impl-spot-tool-2026-12-13 | default on (desktop tool) | 4-8 dust dots a picture remain where no automatic rule is safe (p2-hits finding) | n/a |
| automatic dust/hot-pixel defect map | REG STREHL_DEFECT | built, off by default | "must not default on while its coordinate is disputed"; hot arm weaker evidence | coordinate settled |
| defects in A7CR frames | ML a7cr-fourshot-quality-r2 | refuted by measurement | "defects (none over 5 %)" null | n/a |
| chip sensel (5075,1937) correction | EH "Chip sensel correction" | proposed, never built? | source-bound test only, no general map (2026-10) (state unconfirmed) | n/a |
| E16 halos at bright edges on black ground | OI5 E16 | proposed, never built | nothing to fix on this subject; needs a visible rim at 1:1 | a subject with a rim at 1:1 |
| veiling glare subtraction (FIX_HALO, VEIL) | REG STREHL_FIX_HALO, STREHL_VEIL; ML frontier-veil-2026-12-10 | built, off by default (estimator only) | VEIL absent on pyramid; instrument defects unresolved | build on pyramid with evidence |

## develop

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| re-stack from Develop keeps colour carry and restoration | ML spot-tool round 6; REG STREHL_REGION_RECIPE | default on (bug fix) | weevil and golden beetle re-stacked 2026-12-05 without carry/restoration; cure: re-stack and export | n/a |
| region-only depth repair (E4) | ML desktop-studio-2-p7 | default on | outside region bit-identical | n/a |
| stale subject outline read by tone and desktop (M1, E1 bugs) | ML fix2-outline-2026-12-09 | default on (fixed) | n/a | n/a |
| Detail control wrote one file at safe and crisp | ML restore-gear update | proposed, never built? | "the Detail control still writes one file at safe and crisp" | R3 decision |

## export and encoders

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| D5 reduced exports resized in linear light | ML frontier-impl-finish-export-2026-12-13 | stopped (rule 57) | at owner's Web preset glints dimmer than today; plan's 6-8 % luminance loss wrong (reviewed) | n/a |
| D6 one-file SDR+HDR gain-map AVIF | ML d6-gainmap, gain-map-on; REG STREHL_GAIN_MAP on | default on (offered as a choice) | costs 1.57-1.81x one SDR export, peak 6.3-6.5 GB vs 4.5-4.7 (DERIVED/MEASURED) | n/a |
| Exif item in one extent so ffmpeg opens AVIF | ML frontier-impl-avif-exif-2026-12-14; REG STREHL_AVIF_EXIF | default on | 22 of 22 owner exports failed before; old exports stay unreadable until re-exported | re-export old photos |
| dither in 8-bit views and exports | ML fix-finish; REG STREHL_DITHER off | refused on evidence | "NOT a candidate on current evidence" | n/a |
| Lanczos 3 resize clamped | ML fix-finish; REG STREHL_LANCZOS_CLAMP | default on | Mitchell default never clamps | n/a |
| downscale invents halos (viewer above 400 px) | EL rule 48 | default on (practice) | lead-1-cpl -2.85 DN at full res vs +33.21 DN through 5x Lanczos (MEASURED) | n/a |

## site delivery

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| site SDR sizes from Strehl's own SDR export | ML frontier-impl-site-sdr-2026-12-14 | decided by the owner (pending merge) | ffmpeg tone map gives SDR visitors 0.82-0.85 of light, 16-27 % less chroma (MEASURED); branch local, "waits for the owner" | owner merges |
| HDR Web file shown on an SDR screen | ML frontier-impl-screen-rest-2026-12-14 | default on (D6 offered) | in Edge on SDR about half the light (MEASURED) | n/a |

## desktop and UX

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| render honesty: Checks rows (four-shot yield, alignment line), Why tab | ML impl-render-honesty; night-desktop | default on | receipt file open | n/a |
| plane view, smear line, capture checks kept with capture | ML frame-blur, night-desktop | default on | n/a | n/a |
| request queue so calibration's first focus move is not lost | ML frontier-impl-no-drop-2026-12-17 | default on | lost 2 of 2 on main, 0 of 20 with queue (MEASURED) | n/a |
| depth lens | ML desktop-studio-2-p8 | proposed, never built | "NOT built pending a look at the evidence policy" | cheaper focus evidence |
| depth map output | ML impl-engine-outputs; REG STREHL_DEPTH_MAP | built, off by default (desktop sets it on) | night-desktop: desktop renders set STREHL_DEPTH_MAP=on | n/a |

## storage and speed where they bound quality

| idea in plain words | where recorded | state | evidence, one line, with label | what would reopen it |
| --- | --- | --- | --- | --- |
| GPU fold f32 subnormal flush | EL rule 50 GPU amendment | default on (fixed) | real stack differed by 6213 DN where weights sat at exp(-80) | n/a |
| caches keyed on running binary hash | EL rule 52 | default on | stale master 433ac528 vs 0fcceea8 before fix | n/a |
| deep stack memory: GPU render peak | EL rule 53 | default on (old behaviour) | ~42 GB private, 24 GB working set (MEASURED) | n/a |
| fewer decoders and pyramid workers cut peak | ML c4-pair side result | proposed, never built? | byte-identical master, peak 34.0 -> 28.6 GB (MEASURED, one run) | memory pressure |
| whole-depth close-up tile | ML tiled-step0 | deferred by the owner | ~236 planes, 70 min, 59 GB a tile; whole weevil to 0.94 TB, 20-23 h (DERIVED) | XY stage |
| lost graphics device retried (X1) | ML frontier-impl-x1 | default on | one render lost 380 s and its picture (MEASURED, FP) | n/a |

## Never built, still about image quality

capture and rig
- C7 (FP): shorten the 0.78 s between shots (3.1 s overhead a group); measured only.
- R2 (FP): transfer ladder on matte paper at closest focus, four apertures.
- R4 (FP): field map with the 2x converter off.
- GC, GL (specular plan, ML specular-next "Not done"): capture/driver and light stages.
- setup-e3/e4, setup-p5, setup-p10 (ML setup rows): noise model from a measured part, lateral colour from nothing, Detail from a stack, colour focus and level from a stack.
- shd-desk (ML): RAW-referred clipping view, probe group, infill.
- shd-s (ML): subject add/subtract brush, depth limit.
- frame-blur (ML): leave smeared frames out of the fold (only the report exists) (state unconfirmed).
- sixteen-shot capture (ML sony-capture-ui): unresolved.
- tiled capture (ML tiled-step0): parked until XY stage.
exposure and highlights
- N14 (ladder README): long tier for the body.
- ISO 100 vs ISO 400 pair of the full plan (ML expose-long).
- Body first (ML fix-exposure): waits on E1.
alignment and placement
- correction for 8 % short magnification step (ML a7cr r2) (state unconfirmed).
- calibrated short edges replacing span-1/2 discard (EL rule 6 amendment).
fusion and the fold
- items 4 and 6 of the four-shot proposal (ML a7cr-fourshot-impl): need per-plane weights.
- F5 (FP): veil behind a defocused foreground.
- occlusion see-through ghosting, frame-agreement averaging (ML image-quality-2026-11-02).
- final-cfa-color-pilot (ML 2026-10-27): source ready, unexecuted.
four-shot assembly and demosaic
- P3 (FP): sharper gather, step 0 only.
noise
- P5 (FP): stored dark pattern map.
- D7 (FP): noise map.
- M72 averaged-green correlation, M90 PRNU in the model (ML old rows; state unconfirmed).
restoration and sharpening
- R5 (FP): two gauges.
- GR3 (ML specular-subject-impl "Owed"): not done.
colour, tone and the ground
- D8 (FP): measured camera colour from a chart.
- Q47 local base-layer variant (ML q47): not built.
- GT3 export wide-gamut beyond knee: built (ML specular-next), not listed here.
defects, dust and specks
- E16 (OI5): halos at bright edges, waits for a subject.
desktop and UX
- depth lens (ML desktop-studio-2-p8).
- render receipt file Q40 (ML impl-render-honesty): open.

## Refuted or refused

- N4 guide tone (N4R, REG off): stopped-down reference carries more ground light, adds haze; "not good enough to wire".
- GH2 (ML specular-next): ring at most about 8 % more noise; premise refuted.
- GA5 (ML night-rig-2026-12-07): breathing sweep fails gate, 12.64 ppm/unit, tracks bend.
- GS1/GS2 (ML specular-subject-impl, specular-next): fail gates on three maps; GS2 needs GS1.
- GR2 (ML specular-subject-impl): breaks the wing's cutoff fit.
- GS4 veil (ML decisions-gs4-2026-12-07): veil between beads 0-4.6 % vs 10 % gate; nothing built.
- E14 glints premise (ML night-glints-2026-12-07): +1.16 planes, spread equal to null.
- Q44 (ML specular-next): a control; daylight matrix ~1/8 of out-of-gamut blue; needs a target.
- Drift prior A25/A26 (ML night-drift-2026-12-07): census unchanged on four stacks.
- Focus creep 3.1 (ML decisions-creep): ~5 units a stack, no image gain.
- Stored aperture offsets 3.3 (ML decisions-aperture): no image gain.
- Tone pin `step` (ML fix2-highlights; REG STREHL_TONE_PIN base): reverted bbd3717c9.
- Gather lanes (ML fix-gather, fix2-gather): stopped, no candidate; scarab B3 -3.7 % at matched noise.
- Placement correction before fold (ML fix-placement): stopped under stop rule.
- Q47 body lift (ML q47; REG off): grey ground banded per owner taste; never a default.
- f0f6f8eca zipper-in-frames (OI5): metric read a smooth exponential ramp as +0.0798 alternation; withdrawn.
- A23/A24 row term (ML sw-a23): +35 % cost, no image gain.
- Frame refinement item 10 (ML a7cr-fourshot-impl): green fine 0.814 -> 0.783.
- Hamilton-Adams demosaic (REG): reverted 0c236d85.
- Stored burst flat map (ML a7cr r2): worse than none.
- Cross-channel borrowing (ML a7cr r1): 1.00-1.07x.
- Locally adaptive restoration (ML a7cr r2): 1-2 %.
- E5 neighbour election (OI5): defocused frames averaged into fine detail.
- E3 apply (OI5): 2-2.5x ground noise for <= 3 % detail.
- A5 second-pass masks (OI5): refused.
- Unscreened short stand-in (REG): took a planted 0.55 silently.
- D2 (FP): Glints control already grades cores.
- D5 (ML finish-export): glints dimmer at Web preset.
- D9 learned restoration (FP): invisible at native scale.
- F4 (ML f4-proto): not visible at native scale; needs F1.
- P2 (ML p2-hits), F3 (ML f3-focus), restore-level `pass` (ML restore-level): parked under rule 57, measurable not visible.
- R3 (ML restore-gear): owner prefers today's strength.
- f/7.1 vs f/8 C4 (ML c4-pair): f/8 stays. 13-min settle (ML night6): overturned.
- Dither (REG): not a candidate.
- Shrinkage correction across scenes; iterated_wide headline (EL rule 6).
- 2026-09/10 reconstruction program (EH): learned bands, multisource seams, constrained matte, coarse coverage, brightness symmetry, footprint ownership, coherent estimator, Gaussian soft coherent, membership pyramid on marigold, spectral fusion pilot, weevil fusion order: each rejected photographically or a null; printer pyramid a qualified local gain only.

## Measured facts

Camera and sensor (A7CR unless stated)
- Second base ISO 400; ISO 50 is a pull (ML a7cr-calibration-2026-11-14; author-verified).
- N_eff 13.1 at marked f/5.6 with 2x converter (ML a7cr-full-potential; author-run).
- Sensor response pattern 0.30/0.35/0.40 % per R/G/B photosite; 25-29 % of a group's 0.08-0.30 c/px green power, 49 % after four-group merge (ML a7cr-fourshot-quality).
- Red/blue raw signal carries same-site green share: flat transfer 0.22 and 0.15-0.19 (ML a7cr r2).
- Green at top of linear range, red and blue at 32 % and 27 % (ML a7cr r2).
- 520 of 3168 blue rows filled by the camera, noise factor ~0.537 (ML p6; MEASURED twice).
- Dark pattern 0.30-0.36 DN rms, same shape after 2.7 h (FP rank 20; MEASURED).
- Sensor-halves step up to 2.7 % (ML fix2-longbase; MEASURED).
- A7C II active area 7032x4688 of 7168x5120 decoded (EL rule 7).
Lens and optics
- Lateral colour red -800 ppm, blue +259 ppm (capture 3); M107 -704.5 ppm R^2 0.9969 (older body) (ML).
- Red focus 5.3 planes from green (capture 3); round 2: red 3-3.5, blue 2-2.5 frames after green (ML a7cr; author-run).
- Blue contrast 0.78-0.87 of green at 0.14-0.33 c/px vs model 1.04-1.20 (ML a7cr r2).
- Restoration cutoff about 10 % high; designed rise 5.5 vs budget 1.7 (FP rank 6; MEASURED).
- Field flat to 1.2 % f/7.1 vs f/8 (FP; MEASURED).
- f/7.1 holds 1.16-1.80x f/8 at 0.27-0.33 c/px on the sensor, loses as finished picture (FP rank 22; MEASURED).
- Close-up (lens's nearest focus): 2.85-2.90x scale; 1.9-2.1x detail per unit subject as shot, 1.6-1.85 at equal light (ML tiled-step0; DERIVED, reviewed); 2026-11-23 f/5.6 pair re-read 1.64-1.80.
- Four-shot carries 1.4-1.5x single-shot detail (ML tiled-step0; one band); 1.8x green fine SNR (ML a7cr scarab).
Rig, sway, drift, heat
- Rig stability 0.05-0.08 px static floor (ML a7cr r2).
- Walk: idle -5.0+8.3exp(-t/2.0 min) px, capturing -8.4+9.7exp(-t/6.3 min); creep ~0.27 unit/min unsettled at 40 min (ML night-rig-2026-12-07; MEASURED).
- Warm-up: drift < 0.2 px/min 13.7 min after switch-on (ML night-capture).
- Furnace: about a tenth of mid-band signal lost at 1 s and 3.2 s; smears every frame (FP rank 4; ML frame-blur; MEASURED, reviewed with limits).
- 358 of 392 frames of beetle stacks n2-n4 under the still range smeared; detector recall 0.44 (ML frame-blur).
- Guide-frame walk 0.83 mrad, ~250 ppm, (-2.7,+1) px, 5 px corner (ML n3).
- Managed power: each stack pays ~13 min of camera warm-up (ML rig-day8; MEASURED).
- Settle stays 15 min after furnace (ML night6; reviewed).
Light and exposure
- Lamp 0.1-0.3 % settled; 1.7 % for minutes after off-on; 1-2.6 % for 1.5 h once; rung bands 0.2-1 % off whole ripple periods (FP rank 10; MEASURED).
- 3.2 s group: 1.4x light per capture second of 1 s, 3.8x of 1/4 s; contrast per plane 0.98-0.99 (FP rank 3; MEASURED).
- 3.2 s step 20 keeps level detail at ~0.70 of noise power (ML expose-long; reviewed).
- Background green drift 1.1091 (0.149 stops) over bee-3-cpl (ML M99, 2026-09).
- f/7.1 capture got 4.7 % less light, cause unknown; two f/8 captures 13-28 % apart on spatial noise measures (ML c4-pair).
Alignment and placement
- Deep alignment 6.76 px end-to-end held-out; per-frame 36.4/37.5 px; gauge swing 98.2 vs 37.5 px; span discard 628.1 px max (EL rule 6).
- Gathered frames 0.13 px per plane apart, magnification step 8 % short (ML a7cr r2).
- Member residuals predict witness shifts r 0.91-0.98 (ML a7cr).
- GA placement median 0.131 vs 0.282 px scarab (ML specular).
Fold and detail
- Argmax 1.95-2.61x single-frame noise; regularised 1.075x (EL rule 4).
- Fine band holds 7.6 best frames of S/N within 17 frames; election participation 6.9 textured, 5.6 smooth (ML a7cr r2).
- Shipped merge loses nothing vs its own best frame; four-shot loss is CFA round trip 13-17 % R/G (ML a7cr 2026-11-15).
- Fusion loses top octave: SNR gain 2.8x at 0.15 to 0.74x at 0.49 c/px (ML a7cr-fourshot-quality).
- Plane level reaches master at 1/3 to 1/30 (FP rank 15, P1).
- Two layers in 11-24 % of lit pixels in hairy regions; master follows back one on 17-20 % (FP rank 8; no validated control).
- Demoted planes take 90.5-99.1 % of ground coefficients; read 2.6-3.2x assembled noise (ML q26-demoted-noise).
- Engine refused 15-36 of 52 groups on four product stacks, 107 of 121 on a 1 s stack (FP rank 2).
- Step: every second plane not told apart at native size, every third a small loss (ML step-thin); step 12 vs 8: -1.2 to -2.0 % mid band, ~-4.3 % next (ML rig-night7).
- Capture-to-capture restoration spread 4.2 % with equal parameters (ML restore-level).
Finish and delivery
- D1 black holes 209-10,255 pixels a picture (FP rank 1).
- P2 specks 9-26 a picture (FP rank 13); 11 -> 7 with P2 (ML p2-hits).
- SDR visitors via ffmpeg tone map 0.82-0.85 of light, 16-27 % less chroma (ML site-sdr).
- Viewer resamples above ~400 px (EL rule 48).
Timings and memory bounding quality
- GPU render peak ~42 GB private, 24 GB working set (EL rule 53); carry+fusion+restore 21-23 GB (ML a7cr).
- E5 focus evidence +215-319 s on a 9 s render (ML p8).
- Glint layer +2.0 to +4.4 % (ML r8-glint-ship); GA closing render about +11 s (ML specular-defaults).
- First render, product stack, candidate 7: 44.1 s vs 42.8 s (ML gate-windows).

## Owner decisions and taste

- 2026-11-16: carry and restoration "on by default for pixel-shift stacks only" (ML a7cr-full-potential).
- 2026-11-16: "implement the ones you can without extra captures needed from me" (ML a7cr-fourshot-impl).
- 2026-11-18: GPU fold default; "verify at ingest, not at every render" (REG).
- 2026-11-24: Detail "safe by default (owner decision)" (REG STREHL_DETAIL).
- 2026-11-26/27: "the blur and highlights count as sharp when they're clearly visibly not"; one button runs the whole calibration, then review and confirm (ML capture calibration header).
- 2026-11-27: Setup page "support other cameras (Canon, Nikon, etc.)"; "without an agent" (ML setup page header).
- 2026-11-29: N11 `refused` default "on the owner's word once its cost came down" (REG).
- 2026-12-04: ladder rebuild "it's OK. ship it." (exposure-ladder README).
- 2026-12-05: "1. yes for now. note down for a later time though. 2. measured, not baked."; later "1. yes added time is ok" (knee cost accepted) (ML specular-next).
- 2026-12-07: warm-up slider, f/8 default with calibration choosing aperture, 3.1/3.3/3.4 "only if they improve image quality; nothing that costs shutter wear" (ML decisions header).
- 2026-12-07: "defaults on within 5-15 % cost" (ML night header).
- 2026-12-08: plan journal on by owner's decision (REG).
- 2026-12-09: "1. yes fix these. 4. yes. 6. yes." (ML fix round 2).
- 2026-12-10: "you shouldn't implement them. you should produce a detailed plan and spec" (ML frontier research).
- 2026-12-11: yes to stored fits for short stacks (REG STREHL_RESTORE_STORED_WHEN_SHORT).
- 2026-12-12: yes to windows-first gate (REG).
- 2026-12-13: R3 "i prefer today's in both crops"; heating settle 900 s on owner's yes (ML restore-gear, rig-day3).
- 2026-12-15: Relief "it's a tradeoff ... hence the optionality" (ML relief); D3 "the owner keeps today's hue" (FP).
- 2026-12-16: step offer "yes"; gain map "it looked good" (ML step-offer, gain-map-on).
- 2026-12-17: "yes, park the tiling for now" (ML tiled-step0).
- Taste, recorded in ledgers: ground must stay black (OI5 E3 refusal); Q47 off "because the look is the owner's decision" (REG); site SDR branch waits for the owner's merge (ML site-sdr).

## Contradictions

- STREHL_PIXEL_SHIFT: REG default "off (every RAW is an ordinary frame; four-shot groups are not assembled) ... Opt-in until ... an independent review"; ML rows from 2026-11-16 on (carry, restoration, N11, windows-first gate) treat four-shot assembly as the product path. How the desktop/follow turns it on was not checked. REG note is older text.
- FP state table (dated 2026-12-15) says "C4 aperture ... not started"; ML frontier-impl-c4-pair-2026-12-16 analysed and reviewed C4 (f/8 stays). ML is later.
- FP state table says D6 "built, off"; REG STREHL_GAIN_MAP "on (since lane gain-map-on, 2026-12-16)", installed with candidate 17 on 2026-12-17. REG/ML later.
- REG STREHL_GLINT_LAYER: default column "on", note text "still off by default" (gs3b, 2026-12-07). ML r8-glint-ship (2026-12-08) turned it on; GS3 went on (12-07 06:45), off by review (80fada102, 12-07), on again 12-08.
- REG STREHL_GUIDE_TONE note "Default off pending the owner's look"; N4R "not good enough to wire (recommendation (c))". N4R is the outcome; REG note reads as if open.
- Frame-blur brief: "15 to 23 % of frames smeared"; reviews replaced it with "every frame of n2 to n4 smeared (358 of 392)" (ML frame-blur, 2026-12-12 onward).
- Close-up detail ratio: 2026-11-23 close-tile result "about twice the real detail" (1.96 at f/5.6) vs tiled-step0 review 2026-12-17: that pair reads 1.64-1.80, 1.96 not reproduced. Later lowers it.
- Expose-long: earlier "the long arm loses a third" vs 2026-12-13 "the old 'third' was the old gate" (ML expose-long).
- a7cr-full-potential: cross-capture S0 baseline "flattered the prototype (coin noise figures about 3x)" (2026-11-15, same row corrects its own 2026-11-14 headline 2.1x at 0.15x noise).
- Zipper cause: OI5 f0f6f8eca (2026-12-05/06) "every single frame carries the alternation" withdrawn 2026-12-06: the fold makes it.
- EL rule 4: speckle "34.4 % -> 0.87 %" carried for months, retracted by M60c/M65 (no regularised-Tenengrad speckle measurement exists).
- EL rule 6: end-to-end acceptance bars superseded by M103 per-frame placement amendment.
- REG self-reported defaults that were wrong for a time: STREHL_FIX_CA (once `off`), STREHL_PHOTOMETRIC (misreported three times), STREHL_ALIGN (once `off`). Trust code over older declarations.
- STREHL_RESTORE (REG, off, "DARK") vs STREHL_OPTICAL_RESTORE (on for pixel-shift): two different stages with similar names.
- frontier-impl-step-offer (ML) says "not installed" in candidate 17; frontier-impl-candidate-17 says candidate 17 INSTALLED 2026-12-17 06:23. Later row wins: installed, the option off by default.

## Thin ground

- site delivery: only the SDR-branch and gain-map rows; nothing on the site's derivatives beyond them.
- develop: few ledger rows (outline bug, re-stack recipe, region repair, relief); develop defaults and look mostly unrecorded here.
- defects, dust and specks: P2 parked, dust tool, an old disputed defect map; no hot-pixel work since 2026-11.
- noise: little after the frontier round; P5, D7, PRNU in model never acted on.
- chromatic effects: all late items parked or off (AXIAL_CA, CA_COMPONENTS, CHROMA_FILTER, F3) on one or two subjects; second-subject checks never recorded.
- desktop and UX as it steers exposure: C1/C2 offered off; no record of what the owner actually uses.
- The 2026-09/10 dispatch history (EH) is research on a pre-A7CR corpus (printer, marigold, ore, vitamin-C, chip); its rejections bind only by subject class.
- Several 2026-11 rows are "author-run, not independently reviewed" (a7cr rounds, q2, q26, n3, n11, specular GA/GH1/GT1): their numbers carry that limit.
