# qh-ground: known ground for the quality hunt of 2026-12-18

Lane `qh-ground`, documents and code reading only, on main a9f1e46c7. It maps what earlier rounds built,
refused, refuted or left proposed, so a hunter can check an idea before logging it.

## 1. How to use it

1. Grep this file for your idea's words (`flat field`, `glint`, `deconv`, `drift`, `gather`,
`dither`...).
2. Read the row's state and the "reopen if" column. A refuted idea needs that difference, or drop it.
3. Follow the pointer and quote the item id in your entry's "Known ground".
4. For more depth, grep the seven per-source notes in `qh-ground/` beside this file (next paragraph).
5. "Default on" and "built, off" were checked in `scripts/check-defaults.py` (`cd`) or code (`code:`).

Per-source notes, `qh-ground/by-source-<name>.md`: `survey1`, `survey2`, `frontier`, `proposals`,
`synthesis`, `ledgers`, `experiments`. Each holds per-territory tables, a never-built list, refutations,
facts, owner quotes and contradictions for its source, about 400 lines each. Helper readers mined
them and this lane spot-checked them. They were not re-verified line by line, so open the cited
record before you rely on a number.

Source keys. S1 = `docs/proposals/2026-11-improvement-opportunities.md` (ids Q, N, R, W, H, U, O, P, S).
S2 = `docs/proposals/2026-12-improvement-opportunities-2.md` (ids I, V, L, A, E, C, X, D, B, Z).
FR = `docs/proposals/2026-12-image-quality-frontier.md` (ids C1-C8, P1-P6, F1-F5, R1-R5, D1-D9; "FR
row n" is its state table, sections 14.5/14.6). FI = `experiments/frontier-impl-2026-12-10/<lane>.md`.
4S = `docs/proposals/2026-11-a7cr-four-shot-quality-improvements.md` (items 1-11); 4Si =
`experiments/a7cr-fourshot-impl-2026-11-17/results.md`. SH =
`...-subject-highlights-and-detail-plan.md`.
SP = `...-specular-subject-quality-plan.md` (GA, GS, GH, GR, GT, GC, GL, GU). SL = site-lift spec.
TC = tiled-capture scoping; TS0 = `experiments/tiled-step0-2026-12-17`. AV = libaom proposal.
Experiment folders: LAD exposure-ladder-2026-12-04, OI5 opportunities-impl-2026-12-05, N7
night-2026-12-07, DC7 decisions-2026-12-07, SW7 software-round-2026-12-07, R8 round-2026-12-08, AUD
audit-2026-12-08, FX1 fixes-2026-12-09, FX2 fixes2-2026-12-09, IL improvements-impl-2026-11-28, FP
a7cr-full-potential-2026-11-14, IQ image-quality-2026-11-02. DI = the 2026-11-28 docs inventory
(`experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md`, an earlier map of the
same kind; its List 3 is "measured harmful or null"). SYN Fn = fact row n of
`docs/research/SYNTHESIS.md`.
EL = engineering ledger, ML = milestone ledger. Item ids collide across documents (S2 C1 is not FR C1).

Read this before trusting a default:
- The desktop names many switches on every render (`crates/strehl-ui/src/jobs.rs`,
  `RenderSettings::default`
  and the environment it builds). For the owner's renders the desktop's value wins. Read from code:
  lateral
  CA on, CA refine on, rebuild refused groups on (`STREHL_PIXEL_SHIFT_ASSEMBLY=refused`), in-focus
  alignment on, highlight shift fallback on, carry glints on, ground key on, ground robust on, guide
  align off, temporal energy off, Detail safe, depth map on (`STREHL_DEPTH_MAP`), and
  `STREHL_PIXEL_SHIFT=remosaic` for any four-shot capture. The engine default of that last switch is
  off, so
  a bare `strehl stack` on a four-shot folder does not assemble groups.
- The desktop strips inherited `STREHL_*` variables, so an env-only switch never reaches a desktop
  render.
- SYN facts 1-1995 were measured on the A7C II corpus (no four-shot); only F1996-F2011 are A7CR rows.
  SYN sensor constants (white 15360, blue gain 0.84x, PRNU 0.31 %) are A7C II numbers.
- Almost every A7CR quality number before 2026-12-10 rests on one subject (white scarab) and is
  author-run; the "second subject" that gates several defaults was never recorded as measured.

## 2. Territory tables

Columns: idea | where | state | evidence (label where the source gives one) | reopen if.

### 2.1 Capture and rig

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Aperture f/8 by default; calibration compares f/5.6 and f/11 on the subject | S1 N9, S2 V1, DC7 | default on (code: focus_offset.rs) | f/8 1.37x f/5.6 fine detail (DC7); closest focus f/8 B2 x1.75, f/11 x0.71 (FX1 rig, MEASURED) | a lens or magnification where the compare picks otherwise |
| f/7.1 instead of f/8 | FR C4; FI c4-pair | refuted by measurement | finished picture B2 0.961, B3 1.001 at equal level, invisible (reviewed) | after R1-R3 restoration work |
| Third-stop apertures in the calibration compare | FR 9.2 | refused on evidence | tie rule would pick f/7.1, softer today | after R1-R3 |
| Converter-off aperture pair | S2 V1(a); FR R4 | deferred by the owner | "only if the owner is willing to change the set-up" | owner changes the set-up |
| Sixteen-shot pixel shift | S1 N10; SH 7; FR 9.2 | refused on evidence | optics end at 0.38 c/px (f/8), below four-shot Nyquist 0.5 (DERIVED); host refuses the capture | bare lens or a cutoff over 0.5 c/px |
| Pixel shift as extra resolution at this aperture | DI List 3 (AI14) | refuted by measurement | still group same as four averaged exposures; the gain is SNR (1.8x green fine SNR) | sharper optics |
| Tiled capture at the lens's closest focus | SH D5; TC; TS0 | deferred by the owner | close-up 1.9-2.1x detail as shot, 1.6-1.85x at equal light (DERIVED, reviewed); "yes, park the tiling for now" | XY stage built |
| Single-shot tiles or single-shot planes at the close-up | TS0 | refuted by measurement | four-shot detail limit 1.47x single shot [1.33, 1.59] | none |
| Heating hold during capture (holds generic, `holds.json`) | FR C8; FI c8a, c8b, session-hold | default on (where a rig defines a hold) | furnace costs about a tenth of mid-band at 1 s and 3.2 s (MEASURED) | none |
| Hold settle 900 s after the furnace | FR rows 46, 57 | decided by the owner ("1. yes", 2026-12-13) | 13-min proposal overturned by review (night 6) | a rule the product could see |
| Lamp on for the whole session | FR 10 decided 1 | decided by the owner | "Lamp on for the session (C5): not built" | owner's word |
| Lamp steadiness check in every calibration | FR C5; FI c5 | built, off by default (`capture-lamp.json`) | adds twenty frames | an unsettled lamp seen in a stack |
| Highlight rungs on whole lamp-ripple periods | FR C5; S2 I12 | built, off by default | off-period rungs band 0.2-1 % (MEASURED) | banded short rungs seen |
| Focus step from the measured through-focus width (planner, offer) | FR C2; S2 V8; FI step-* | built, off by default (`plan.step`, offer off) | every 2nd plane keeps 0.989-0.996 of B2; step 12 vs 8 loses 1.2-2.0 % B2, invisible | glossy subject; blind A/B |
| Finer focus step for detail or noise | SH 7; DI List 3 | refuted by measurement | stack keeps 1.13-1.59 of its sharpest plane's power; finer steps -21 to +19 % noise | none |
| Stillness probe from RAWs (long/short) | FR C3; FI c3c2 | built, off by default (`plan.stillness_probe`) | +-0.025 in B2 a probe; sees blur only from 0.18 px | none |
| Stillness check before Start (magnified live view) | SH Q7 | default on (display only) | 0.45 px rms at 2.6 Hz on the rig | a capture lost at an advised shutter |
| Smear report from four-shot groups | FI frame-blur | default on (cd STREHL_FOLLOW_SMEAR, from 16 planes) | report only, +0.011-0.013 s a plane | none |
| Leave smeared frames out of the fold | FI frame-blur r1 | refuted by measurement | 14-36 % of the loss back at 1.1-2.2x noise power | still stand; a better detector |
| Lucky members / retake the better of two groups | S1 N12; FI frame-blur r3 | refuted by measurement | recovers 0.10 / 0.03 of the loss, as a random pick | discrete events, not vibration |
| Camera warm-up rule (drift under 0.2 px/min) | S1 H34; S2 V2; N7 | default on (slider, DC7) | camera heat, not lamp, drives drift (S2 3.1) | warm-up not settled in 35 min at closest focus (FX1 rig) |
| Sentinel planes re-shot mid and end | S2 V3; N7 | built, off by default | changes within lens scatter (+-20 ppm, +-1.5 units) | cold start; finer step |
| Follow focus creep; store aperture offsets | S2 V4; DC7 3.1, 3.3 | refused on evidence | creep 0.864 vs 0.862 of peak; stored offset gains about 0.2 % | steps under ~3 units |
| Focus follows the aperture (fixed table) | S2 V5; N7 capture | default on (code: focus_offset.rs) | table f/8 -11.5 units at life size; closest focus measured -48 (FX1) | see section 8 |
| Settle time 100 ms to 2 s; longer pixel-shift interval | DI List 3; S1 H26 | refuted by measurement | no effect; 3 s interval 0/24 vs 0/24 passed, 64 % slower | none |
| Stiffer rig for member scatter | 4S 7 | refused on evidence | members at the static floor 0.05-0.08 px (life size) | closest-focus sway |
| Rigid frame v3 (no lamp shield) | S1 R11; S2 B4-B6 | decided by the owner (parts ordered) | no "before" commissioning run recorded | frame arrives |
| Flash instead of the lamp | S1 R1; FR 10 capture 1 | deferred by the owner | about 3x speed, removes motion inside an exposure (DERIVED) | owner buys a head |
| Camera overhead between shots | FR C7; FI rig-night9 | stopped | (a) measured 3.13-3.86 s a group; (b), (c) not run | lab frames kept off the receiver |
| Diffusion dome, polariser tests, lighting as data | S1 R5-R10; S2 L1-L27; SP GL1, GL2 | proposed, never built | no light idea tried on the rig in any later record | owner at the rig |
| Magenta gel to balance red and blue | 4S item 11 | proposed, never built | red/blue at 32/27 % of range; 0.71/0.65 shot noise (DERIVED) | light-balance pair |

### 2.2 Exposure and highlights

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Highlight groups fused at the gather | SH X4 | default on (cd STREHL_HIGHLIGHT_FUSION) | hand-over 0.975-1.005; 30-68 % of pinned sites restored (MEASURED) | none |
| Exposure ladder; ladder from census; react when still pinned | S1 N13, N15, N16; LAD | default on (cd STREHL_HIGHLIGHT_LADDER; desktop) | pinned sites 0.8 % from truth vs 25 % clipped (unit test) | none |
| Companion at measured shift when structure test fails | SP GH1 | default on (cd STREHL_HIGHLIGHT_SHIFT=fallback) | 182/182 planes fused (was 94) | none |
| Hand-over on 7x7 window sums | FX2 longbase 1 | default on (cd STREHL_HIGHLIGHT_HANDOVER=window) | robust to registration | none |
| Refused highlight groups rebuilt from member positions | LAD 2 | default on (N11 `refused`) | owner: "it's OK. ship it." | none |
| Rebuilt members placed by fields; 1.5 px field cap | LAD 2 | refuted by measurement | 0.9788 vs 0.9779 weight; cap 0.81 -> 0.78 | none |
| Row-time term for short members | S2 A23, A24; SW7 a23 | built, off by default (cd) | 0.13-0.21 px at glints, no image metric moved, +35 % wall | an image metric that moves |
| Long tier for the body | S1 N14; LAD | proposed, never built | about 3x capture time (ARGUED) | owner accepts the time |
| Expose by capture time (C1) | FR C1; FI c1 | built, off by default (`plan.exposure`) | as built a stillness guard: never lengthens at base ISO (VERIFIED by code) | survey at raised ISO |
| 3.2 s at step 20 vs 1 s at step 9 "a third of the noise" | FR 14.2, row 36 | refuted by measurement | today 0.68-0.71 noise power, the light's share; old figure was the old gate | none |
| Base past full exposure with a covering rung | FI expose-long | stopped (reviewed, not merged; `impl/expose-long`) | keeps today's exposure on the scarab | owner wants light per second on dark subjects |
| "Body first" exposure advice | FX1 exposure.md | built, off by default (switch not in cd) | E1: restoration refused, white +2.15 stops | fused-ceiling reads everywhere |
| Body 6-8 stops under (audit row 1) | AUD row 1; FX1 | refuted by measurement | tile-selection artefact; calibration exposes for the body since 2026-11-27 | none |
| Restoration near-clip test at fused ceiling | FX2 B | default on (cd STREHL_RESTORE_CLIP=step) | `fused` arm worse, blend 0.93 -> 0.79 | none |
| Tone pinned judged at the next ceiling | FX2 C | stopped (reverted; cd STREHL_TONE_PIN=base) | limit fitted on one stack; planted 3 % sheen moved white +3.06 stops | a limit validated on several stacks |
| Restoration evidence gate near clipping | FR rows 17, 25; FI restore-bright | stopped (finding, unreviewed) | scarab 1 s 11.1-11.4, 3.2 s 4.5 | a default that lengthens exposure |
| Develop ceiling per plane (GH3 `guarded`) | SP GH3 | built, off by default (cd `image`) | no stack leaves a pinned plane unfused | such a stack |
| Highlight chroma knee at 0.60 of ceiling | cd STREHL_HIGHLIGHT_KNEE | default on | defect fix | none |
| ISO in place of exposure; ISO 320 as a free stop | DI List 3; FR 9.1 | refuted by measurement | SNR 12.1 vs 11.0; read noise 3.3/3.0/1.4 e- at ISO 100/320/400 | shutter capped (flash, sway) |
| Highlight groups only where glints are | DI List 3 (GRND) | refuted by measurement | pins at every one of 76 positions | none |
| White level from the measured clip (16383, not 15360) | S1 S2; DI A42 | proposed, never built | 6.9 % of range treated as clipped; waits on Setup decision 3 | owner answers |
| Glint veil subtraction (A14, GS4) | S2 A14; SP GS4; DC7 gs4 | refuted by measurement | veil 0-4.6 % of body vs 10 % gate | a subject with a visible veil |

### 2.3 Alignment and placement

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Register on in-focus texture, glints masked, held-out census picks the map | SP GA1-GA4; S1 Q7, Q8 | default on (cd STREHL_ALIGN_TILES=infocus, _GLINTS=mask, _CHOICE=census) | census 0.29 vs 0.45 px scarab; `keep` 0.726 vs mask 0.507 px | none |
| In-focus mask read where frame j's band is | S2 A6 | default on (code: align-infocus.rs) | census 0.532 -> 0.523 px | none |
| Second in-focus pass | S2 A5 | built, off by default | census tie, +11.6 s | a census gain |
| Constrain rotation (zero, linear) | S1 Q2 | built, off by default (cd STREHL_ALIGN_ROTATION=free) | the V-rotation is in the pair data; no arm under 4 px | placement gain at the merge |
| Placement check against the merged result | S1 Q6 | built, off by default | reference moves with the frame: reads 0.01-0.22 of a true shift | a leave-one-out reference |
| Guide frames as alignment anchors (N3) | S1 N3 | built, off by default (desktop guide_align false) | cross-sweep 2.95 -> 1.84 px but long-span 3.63 -> 5.35 px worse | the engine estimator with sharp-tile weights |
| Frame registration refinement (item 10) | 4S 10; 4Si | refuted by measurement (built, off) | green fine 0.814 -> 0.783, SNR down every channel | v2 on sharp-in-both tiles |
| Local per-tile placement before the fold | AUD rows 2-4; FX1 placement | stopped | gain at most about 0.5 % of B2 | a cause other than placement |
| Capture-time law as a placement prior | S2 A1, A25, A26; N7 drift | refuted by measurement | held-out census unchanged on four stacks | a law fitted to sentinels |
| Breathing sweep as magnification truth (GA5) | SP GA5; N7 rig | refuted by measurement | gate fails on all four maps; lens linear 12.64 ppm/unit | linear prior as default (not built) |
| Magnification step 8 % short | DI A15; S1 Q9 | default on (in part: GA refits scale, cd STREHL_ALIGN_SCALE=auto) | 10 ppm a plane on 124; costs 6-9 % of fine power on a 17-frame average | independent truth |
| Lateral CA correction and per-capture refinement | cd STREHL_FIX_CA, STREHL_REFINE_CA | default on | corner fringing -61-67 %; owner 2026-11-03 | none |
| CA refinement measured on assembled planes (`band`) | FI gate-windows r3 | default on (windows-first) | "refinement takes about half of what it should" (open) | the refinement's owner |
| Drift against frame index; breathing prior in a profile | SYN 4.1 | refuted by measurement | per-frame fit 3.6x better (A7C II) | none |
| Chained alignment; one fixed reference on deep stacks | SYN F16, F43, F46 | refuted by measurement | 25 px corner error; 76/105 placed | none |
| Span 1-2 discard on deep stacks | EL rule 6; SYN F1408 | default on (known-harmful stopgap) | max per-frame error 628.1 px; M103 priced a gain-corrected solve at 19-32 % | calibrated short edges built |
| Per-frame photometric normalisation | cd STREHL_PHOTOMETRIC; DI A52 | built, off by default (estimator only, refused on the pyramid) | flux moves 8.2-36.9 % across a bracket (A7C II) | built on the pyramid |

### 2.4 Fusion and the fold

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Election with ensemble gate, pooled evidence (ratio 2.0), measured gate floor | IQ; cd | default on | truth error 0.922x; ratio 4.0 1.48x worse | none |
| Ensemble thresholds scale with depth (E2); weight floor exp(-60) (E10) | S2 E2, E10; OI5 | default on (code: pyramid.rs) | ground noise 0.35-0.98 at signal 1.000; 48 ppm moved over 1 DN | none |
| Remove the 1 DN^2 noise-unit clamp (E1) | S2 E1 | built, off by default (code `STREHL_NOISE_UNIT_MIN`) | bright detail on dark ground dimmer (bar error 8.6 -> 16.3 DN) | a pool-balanced version |
| Scale band floors by the measured unit (E3 apply) | S2 E3 | refused on evidence | 2-2.5x ground noise for at most 3 % detail; "the ground must stay black" | E4 as a true unit |
| Elect on neighbours only (E5) | S2 E5 | refused on evidence | cross power 0.67-0.95, localisation lost | none |
| Lower the gate for assembled planes | S1 Q1 | refuted by measurement | ground noise 1.13-1.85x, shared signal -5 to -8 % | per-plane-kind gate |
| Site lift; green-pair lift (zipper fix) | SL W1-W7 | default on (cd STREHL_SITE_LIFT, STREHL_GREEN_PAIR_LIFT) | column -2.31 % -> -0.02 %; pair offset -85.5 % -> +0.2 % | none |
| Zipper alternatives (per-site weights, notch, on-mc, on5, hull in lifted basis) | SL 7 | refuted by measurement | checker, detail loss or no better | none |
| Glint layer drawn from the glints' own focus (GS3) | SP GS3; N7; SW7 gs3b; R8 | default on (code: glint-layer.rs DEFAULT_ON) | glint size over own focus 2.12 -> 1.04 (scarab); cost +2.0-4.4 % | none |
| Glints focus at their own depth (E14 premise) | S2 E14; N7 glints | refuted by measurement | +1.16 / +0.39 planes, inside the null | compact glints far from a surface |
| Depth prior or surface depth on the election (GS1, GS2, Q17) | SP; S1 Q17 | built, off by default (cd STREHL_FUSION=prior, surface) | gates fail: elytra p99 3.26-3.44 vs 4.0; tarsus haze +16 % | two-layer depth that handles legs |
| Depth-guided fusion `depth` / `calibrated` | 4S item 2; FP | built, off by default (cd STREHL_FUSION) | calibrated: detail 1.09/1.01/1.01 at SNR 1.83/1.81/1.45x; dark level 3-4.5 % darker; CPU only, 847 s vs 341 s | blue focus (item 6); shadow reference |
| Matched-filter fusion of the finest band (F2, F-A) | FR F2; FI matched-fusion | stopped | a third of B3 noise, not half; full arm fails criterion 0 | depth product and plane variances |
| A true finest band (per-plane weights) | 4S item 4 | proposed, never built | fusion SNR 2.79x at 0.156 c/px falls to 0.74x at 0.494 | item 2 on by default |
| Depth product, second layer (F1) | FR F1 | stopped ("not now") | none | F4 or F2 wanted |
| Front layer at depth edges; see-through ghosting (F4, Q18) | FR F4; S1 Q18; IQ 3 | refused on evidence | real (corr 0.51-0.64) but not seen at native scale; four ordering rules failed | a visible case at native scale; an opacity estimate |
| Veil behind a defocused foreground (F5) | FR F5 | proposed, never built | 6 % of a hair's contrast, master keeps half (one crop) | F4 accepted |
| One level per plane (P1); per-plane flux gain (Q21) | FR P1; S1 Q21 | stopped (`STREHL_PLANE_LEVEL` on a branch) | a plane's level reaches the master at 1/3 to 1/30 | flash, or F2 |
| Frequency-domain fusion; each colour's own election | FR 9.2 | refuted by measurement | ring weights equal per-band; own election 1.8-2.7x B3 noise | none |
| Demoted groups fold all members; own noise model (Q26) | S1 Q26 | built, off by default (cd STREHL_DEMOTED_MEMBERS, _NOISE) | N11 `refused` better; mostly moot | none |
| Coarse bands from f/22 guide frames (N4) | S1 N4 | refuted by measurement (built, off) | no glow removed; f/22 reference glowier (172 vs 140 DN); haze on small brights | f/11-f/16 guide sweep; base band only |
| Temporal energy guidance | cd STREHL_TEMPORAL_ENERGY | refuted by measurement (built, off) | erases weak single-frame detail; placebo reproduces the gain | none |
| Average coarsest bands; band-0 significance; soft gate; robust election | cd; SYN F1750 | refuted by measurement (built, off) | robust election fires 21.5x harder on a still stack | none |
| Outlier masks; clip mask in the election (M54) | SYN F1189, F1770; DI List 3 | refuted by measurement | texture, not motion; killed five times | none |
| Halo suppression of weak nearer picks (E16) | S2 E16; OI5 | stopped | no visible halo at 1:1 on the owner's render | a subject with a visible rim |
| Halo correction stage; veil stage | cd STREHL_FIX_HALO, STREHL_VEIL; SYN F1275 | built, off by default (estimator only, absent on the pyramid) | FIX_HALO erases real hairs | veil built on the pyramid |
| Multi-frame Wiener deconvolution in the merge | SYN F1650, F1731 | refuted by measurement | headroom 1.0014 +- 0.018, rings (A7C II) | none |
| Fold loses detail against frames (audit row 2) | AUD row 2; FX1 | refuted by measurement | fold loss about 1.00 against the RAW reference | none |
| Fold seams on smooth curved surfaces (audit row 4) | AUD row 4 | proposed, never built | U 1.69/1.53/0.41; cause ARGUED, placement lever stopped | a cause shown |

### 2.5 Four-shot assembly and demosaic

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Residual compensation of member offsets | cd STREHL_PIXEL_SHIFT_RESIDUAL | default on | 1.43x fine SNR, from rescuing demoted groups; neutral on still groups (FP) | none |
| Gate measures each group from its own windows first | FR P4; FI gate-windows | default on (cd STREHL_PIXEL_SHIFT_OFFSETS) | noise power 0.48-0.54 on 1 s stacks; owner yes 2026-12-12 | none |
| Old witness reads pair shifts 1.28-1.32x high | FR row 10; FI p4a | refuted by measurement (superseded) | refused 4 of 52 good groups | none |
| Assembly at measured positions for refused groups (N11) | S1 N11 | default on (`refused`; desktop sets it) | s29 S/N 2.16-2.59 -> 3.29-3.61, ground noise halved | none |
| Exact assembly at measured positions (P4 `exact`) | FR P4; FI p4b | built, off by default | green 1.04-1.21x vs nominal 1.18-1.92; softer after restoration (0.70-0.96); 2.3x render pass | a restoration gate keyed on the master's own noise |
| Colour carry (measured RGB, no CFA round trip) | cd STREHL_CARRY_RGB | default on under remosaic | round trip cost 13-17 % (FP) | none |
| Green copied into red/blue at 0.15-0.25 c/px | FR row 11; reviews/p4b bar 6 | proposed, never built (finding) | first-order compensation overshoots a plant 12-15 % in power | exact assembly as default |
| Rebuilt red half a pixel off | FR row 5 | refuted by measurement | 0.47 px was the script; shared fit 0.07 px | none |
| Directional (Hamilton-Adams) demosaic | cd STREHL_DEMOSAIC | refuted by measurement (reverted) | HF power 1.50x in flattest 5 % tiles | none |
| Sharper gather than Catmull-Rom (Keys -1, Lanczos-3, glint-aware) | AUD row 5; FX1, FX2 gather; FR 9.2 | stopped | CR loses 15-21 % B3 before restoration; sharper kernels ring at glints; glint-aware -3.7 % B3 | a glint-safe kernel |
| Cubic O-MOMS gather on prefiltered planes (P3) | FR P3; FI p2-hits step 0 | proposed, never built | 14 % B3 phase pattern on the butterfly, none on a scarab; not visible | owner accepts +3 % GPU |
| Eight-tap Lanczos for four-shot gathers | 4S item 5 option; DI A23 | proposed, never built | under 6 % of SNR left (DERIVED) | none |
| Two-pixel member pattern; resampling grid | 4S 7 | refuted by measurement | 0.02 % of level; under 0.03 | none |
| Sub-pixel reconstruction from natural phase spread | 4S item 7 | refused on evidence | optics pass 2-7 % at 0.55 c/px | sharper lens state |
| Member sharpness, motion inside a member, pooled fits (A8-A11) | S2 A8-A11 | proposed, never built | A8 2-5 % at the sampling limit (DERIVED) | none |
| Four-shot yield drifts within a session | a7cr-status | proposed, never built (open) | 8 of 24 groups -> 0 of 24 in 25 min, cause not found | none |

### 2.6 Noise

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Self-built flat field from the stack's frames (item 1) | 4S item 1; S1 Q31 | built, off by default (cd STREHL_SELF_FLAT) | pattern share 0.485 -> 0.134 (MEASURED); 124-129 s CPU; one subject | second subject; rule 51 timing |
| Stored burst as response map | 4S 7 | refuted by measurement | worse than no correction | none |
| Filled blue rows in the noise model (P6) | FR P6 | built, off by default (cd STREHL_FILLED_SITES, not offered) | 520 of 3168 rows; no effect on today's pictures | a stage that reads per-site noise |
| Reject single-frame photosite hits (P2 part 1) | FR P2; S1 Q34 | stopped (`STREHL_SITE_HITS` on a branch) | ground specks 11 -> 7, too small to see | owner's lifts show trails |
| Stored noisy-site map (P2 part 2); dark map (P5) | FR P2, P5 | deferred by the owner (P2); proposed, never built (P5) | dark pattern 0.30-0.36 DN rms; no effect today | after F2 |
| Learned restoration (Noise2Noise, D9) | FR D9 | refused on evidence | 23-35 % of fine noise power, invisible at native scale | dark-tone grain a complaint after F2 |
| Row noise, hot sites, halves correction | FR 9.1, 9.2 | refuted by measurement | rows 0.12-0.16 DN, nothing in the master; each under 2 % of the darkest third | none |
| Defect map for four-shot stacks | 4S 7 | refuted by measurement | no photosite over 5 % off | none |
| Noise map, per-pixel variance (D7, Q45, E6) | FR D7; S1 Q45; S2 E6 | proposed, never built | none | a reader needs it |
| Noise model 2x high for lifted planes | FR row 28; FI matched-fusion r3 | proposed, never built (finding, unreviewed) | lifted coefficients 0.43-0.61 of the unit | P2, F2 or the restoration gate |
| Blue's own noise model; profile gaps | DI A43; CAL #4 | proposed, never built | green model over-predicts blue about 8 %; read noise +21 % at 8 s; compression above 9,500 DN | none |
| Spatial noise floor of bands 0-1 | cd STREHL_SPATIAL_NOISE_FLOOR | built, off by default (not compiled) | no quality claim | none |

### 2.7 Restoration and sharpening

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Optical restoration to a measured diffraction cutoff | cd STREHL_OPTICAL_RESTORE | default on under pixel shift with carry | owner 2026-11-16; second subject pending | none |
| Detail `safe` (noise 1.7x unrestored) | SH D2; cd STREHL_DETAIL | default on | owner decision | none |
| Safe and Crisp write the same file at close focus | FR item 5 | decided by the owner (today's strength kept) | VERIFIED both dbbd6f27; designed rise 5.5 vs budget 1.7 | Detail with real steps |
| Target tied to the aperture (R3) | FR R3; FI restore-gear | decided by the owner ("i prefer today's in both crops") | halves the glint ring 4.4 -> 2.2 % | owner asks for less grit |
| Restoration noise gate; glints carried; member fallback; say why | FX1; SP GR1; FI | default on (cd) | ground B1-B3 1.375/1.612/1.928 -> about 1.00 (FX1 edges) | none |
| Short stacks on a screened stored fit (R1) | FI restore-gear | default on (cd STREHL_RESTORE_STORED_WHEN_SHORT) | stored value 8-13 % above the derived cutoff; one lens | none |
| Unscreened stand-in for short stacks | FI restore-short | refused on evidence (cd off) | a planted 0.55 taken silently | screening |
| Restoration fit on glint-capped tiles (GR2) | SP GR2 | built, off by default (cd STREHL_RESTORE_TILES=whole) | wing loses its own fit | none |
| Gather kernel in the restoration model (item 5) | 4S item 5; 4Si | built, off by default | -2/+1/+6.5 % vs predicted +3/+12/+35 % | none |
| Measured per-channel transfer (item 9, Q38, R2) | 4S item 9; S1 Q38; FR R2 | proposed, never built | blue 0.78-0.87 of green vs model 1.04-1.20 | neutral target under the rig's lamp |
| Lens-state rows, field map, two gauges (R1 rows, R4, R5) | FR R1, R4, R5 | proposed, never built | field flat to 1.2 % | transfer ladder session |
| Joint channels (restoration round 7) | FI restore-gear | stopped | "change nothing" | none |
| Locally adaptive restoration; free-form response | 4S 7; FR 9.2 | refuted by measurement | 1-2 %; line spread 2.68 vs 2.42 px | none |
| Restore red's defocus instead of red's planes | FR 9.2 | refused on evidence | 1.5x red's noise for the same B2 | none |
| Cutoff split by direction and field (A15) | S2 A15; OI5 | stopped | estimator unstable; scarab at the 0.90 ceiling | a known target |
| Restoration loses B3 at depth edges (audit row 9) | AUD row 9; FX1 | refuted by measurement | halos untested | halo measurement |
| Spectra on linear data, filter on square root (A16) | S2 A16 | proposed, never built | dark side over-sharpened (ARGUED) | none |
| Older Wiener restore of the gather kernel | cd STREHL_RESTORE | built, off by default | gains 1.096/1.298 vs ideal 1.60 (A7C II) | read the cd note |

### 2.8 Colour, tone and the ground

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Ground keyed to exact black; robust ground region | SP GT1; FX1 | default on (cd STREHL_TONE_GROUND=key, STREHL_GROUND_REGION=robust) | outline is not a matte (VERIFIED) | owner rejects dashes in faint setae (look owed) |
| Black holes inside saturated lights (D1) | FR D1 | default on (bug fix, no switch) | 209-10,255 hole pixels a picture -> 0 | none |
| Body lift (Q47); Body control (D2) | S1 Q47; FR D2 | decided by the owner (never a default) | grey ground banded; body rule darkens some subjects 2.3 stops | Exposure raised by hand on most dark subjects |
| Relief, local Laplacian (D4) | FR D4; FI relief | built, off by default (Develop option) | at 1.00 the black band turns blue-grey grain 1.75-3.18 codes | none |
| Hue held through the finish (D3) | FR D3 | decided by the owner (today's hue) | relayed by the root | none |
| Gamut knee; HDR gamut blend | SP GT3; FX1 | default on (cd) | clipped channels 13.7 % -> 0.3 % on elytra | none |
| Colour matrix for the rig's lamp | S1 Q44; SP GT3 | built, off by default (cd daylight) | daylight matrix is about 1/8 of out-of-gamut blue | one chart frame |
| Chart frame and grey card (D8) | FR D8; S2 D8 | proposed, never built (accepted "do it") | colour never measured under the lamp | owner places the chart |
| Subject white from diffuse level with a shoulder | SH S4, X6 | default on (cd STREHL_SUBJECT) | scarab 1.44 stops brighter | none |
| Veil, glint-skirt and black-level subtraction | FR 9.1, 9.2 | refused on evidence | ground light 0.2-0.5 % of frame mean | veil over 1 % |
| Lamp wander draws tone bands along depth | FR 9.1 | refuted by measurement | 2 % rms wander moves the master 0.77 % rms | none |
| Ground key only where connected to measured ground | FX1; FI README day 2 item 14 | proposed, never built | 0-13 % of keyed pixels unconnected | owner's look at the x8 crops |
| Key off on clear wing membranes; D1 ramp arm | FR spec finish.md; FR 10 | proposed, never built | about 17 faint pixels a million over 4 codes | a wing subject |
| Detail-preserving tone shoulder (audit row 10) | AUD row 10 | proposed, never built | highlight b0 0.29-0.66, shadows 0.63-0.91 | none |
| Camera-native master; rebuild a lone pinned channel | S1 Q43 | proposed, never built | none | none |

### 2.9 Chromatic effects

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Colour differences smoothed at 1 px | cd STREHL_CHROMA_FILTER=smooth | default on | keeps 0.62/0.28/0.08 of colour signal at S/N 60/23/11 (DI A9) | none |
| Measured (Wiener) chroma filter | 4S item 3 | built, off by default | red error 82 % -> 12 %; needs CA components; streaks unexplained | streaks explained; second subject |
| Red and blue registered by component | 4S item 8; S1 Q30 | built, off by default (cd STREHL_CA_COMPONENTS) | fine red 1.026 -> 0.077 px; IL: default already within 0.03 px on the dragonfly | a stack where the default misses |
| Axial CA, red/blue from their own focus | FP; cd STREHL_AXIAL_CA | built, off by default | refused with pixel shift, GPU fold; first version -5 to -7 % detail | second subject |
| Red and blue at their own focus in the fold (F3, item 6) | FR F3; 4S item 6 | stopped (`STREHL_COLOUR_FOCUS` on a branch) | red +15/+22 % at fold on neutral, +4.5 % B1 scarab; three lines fail | neutral subject at closest focus |
| Per-channel focus offset on Bayer input; borrow detail across channels | IQ 3b; 4S 7 | refuted by measurement | fringing 2.965 -> 10.341 %; 1.00-1.07x | none |
| Glints as axial-colour calibration; CA as function of focus | S2 3.3, 16 | refuted by measurement | sign prediction failed; 0.02 px at corner | none |
| Razor bevel rainbow streaks | FX2 razor | refuted by measurement (real colour) | restoration adds about 10 % chroma | thin film vs diffraction capture |
| Residual coloured rim; coloured glint specks | DI A19; 4S 10 | proposed, never built (open) | +1.2 to +2.4 points 3.5-10 px from bright detail | neutral-target stack |
| Sony's own shading and CA tables; per-tile peak map | S2 A19, A21 | proposed, never built | none | none |

### 2.10 Defects, dust and specks

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| By-hand dust tool on the keyed ground | FR row 45; FI spot-tool | default on (Develop mode) | master untouched; dots in a sidecar | none |
| Ground islands cleared automatically (P2) | FR P2 | stopped (`STREHL_GROUND_ISLANDS` on a branch) | remaining specks mostly dust; no safe rule | none |
| Defect map correction (dust, hot) | cd STREHL_DEFECT | built, off by default | no A7CR map; hot arm a null; coordinate disputed | an A7CR map |
| Two-pixel mesh on bright defocused glare (GR3) | SP GR3 | proposed, never built | not started | mesh witness |
| Faint grey discs around glints | DC7 gs4 | refuted by measurement (not veil) | in a single frame at the glint's focus | none |
| Speckle 0/65535 at glints; coloured single-pixel specks | DI A33 | proposed, never built (open) | 159 samples change by over 30,000 | seen again |
| Stack-derived dust map; dust from guide frames | S1 Q33, N6 | proposed, never built | none | none |

### 2.11 Develop

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Re-stack from Develop keeps carry and restoration | FR row 53 | default on (cd STREHL_REGION_RECIPE) | weevil 1.23/1.60x power in two finest bands | none |
| A source-range repair still drops carry and restoration | FI README 12-15 fault 2 | proposed, never built | said only in the Checks row | a repair used |
| Glints dial, Body, wide-gamut develop | SP GT2, GU2 | default on | neutral at 1 | none |
| 8-bit dither in views and exports | S1 Q46; AUD row 8; FX1 | refused on evidence (cd STREHL_DITHER off) | treads 11-41 % -> 2-7 %, low-frequency error; review "DO NOT FLIP" | low-frequency error solved |
| Mipmaps for the zoomed-out view | AUD row 12 | proposed, never built | b0 0.69-0.88 | none |
| RAW-referred clipping view; per-channel histogram | SH X6; S1 U32 | proposed, never built | none | none |

### 2.12 Export and encoders

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Lanczos 3 resize clamped | FX1 | default on (cd) | Mitchell, the default filter, never clamps | none |
| One AVIF: SDR base plus gain map (D6) | FR D6; FI gain-map-on | default on (cd STREHL_GAIN_MAP, offered per preset) | below 1 nit worse (dE ITP 1.4-3.5 vs 0.7-0.8) | none |
| Gain map closed loop on the encoder's output | FI README 12-15 | proposed, never built | cures shadows at +78-111 % size (DERIVED) | shadow defect seen |
| Resize in linear light first (D5) | FR D5; FI finish-export | stopped (`STREHL_RESIZE_ORDER` on a branch) | luminance claim wrong; glints dimmer 476 vs 558 nits | a reduced preset where it gains |
| Exif in one extent | FI avif-exif | default on (cd) | container fix | none |
| rav1e tiles and threads; higher AVIF effort | AV; DI List 3 | default on; refused on evidence | 726 -> 164 s same PSNR; effort 172.5 vs 39.0 s for 2.6 % | none |
| libaom backend with true lossless | AV | proposed, never built | lossless 1.4 s vs 164 s at 73 dB | owner wants exact lossless |
| Encoding loss | AUD | refuted by measurement (not a loss) | under 0.1 % of finest-band energy | none |
| Lossless TIFF deflate | S2 E12 | default on (desktop only) | 361 -> 97 MB, pixels identical | none |
| Depth map as an output | S1 O1 | default on (desktop sets STREHL_DEPTH_MAP; engine default off) | none | none |

### 2.13 Site delivery

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Site SDR sizes from Strehl's own SDR export | FR row 55; FI site-sdr | built, off by default (local monorepo branch 45575bb2, unmerged) | today SDR visitors get 0.82-0.85 of the light, 16-27 % less chroma | owner merges |
| HDR web file on an SDR screen | FI screen-rest | proposed, never built (finding) | in Edge on SDR about half the light | none |
| Tiling's gain at web size | TC 2.4; TS0 | refuted by measurement | at 2,546 px the two look the same | prints or zoomable views |
| Deep-zoom tiles with a ruler (IIIF) | S1 O6 | proposed, never built | none | none |

### 2.14 Desktop and UX (quality-relevant)

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Checks rows, Why tab, rig log, four-shot yield | S1 Q29, Q40; S2 X1, X15, X17 | default on | none | none |
| Calibration's first lens move not lost (request queue) | FI no-drop | default on (cd STREHL_REQUEST_QUEUE) | lost 2 of 2 before, 0 of 20 after | none |
| Loss budget per stack; "what would improve this picture" | S2 X16, X21 | proposed, never built | AUD did one by hand | none |
| Compare two renders; leave planes out; checks that act | S1 U22, U24, U25 | proposed, never built | none | none |
| Depth lens in the Stack station | ML desktop-studio-2-p8 | proposed, never built | pending the evidence policy | cheaper focus evidence |
| Env-only quality switches unreachable from the desktop | DI List 1 | decided (by design: desktop strips STREHL_*) | promotion needs a desktop setting or default | none |

### 2.15 Storage and speed where they bound quality

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Device kernels for the off quality switches | S1 P1 | proposed, never built | self flat, CA components force CPU preparation | a switch worth shipping (rule 51) |
| Calibrated fusion cost | 4Si | built, off by default | 847 s vs 341 s, 26.7 GB peak | GPU port |
| Disk bounds the depth of a stack | FR 8.4 | decided by the owner (compaction first or another disk) | 340-plane subject about 65 GB | none |
| Product render memory | EL rule 53 | default on | GPU render peak about 42 GB private | none |

## 3. Proposed, never built, still about image quality

Not superseded as far as the records show. "(part)" = partly built. Grep the per-source notes for
detail.

Capture and rig
- FR C7 (b), (c): compressed RAW timing; deferred transfer.
- FR 8.6: lamp cause series (40 min, three off-on cycles, plug power logged).
- FR 8.6 / P4: settle series after a focus move (member 2 off 0.30 photosite in focus stacks).
- FR 8.3: approach the first plane from the stack's direction; 45 s after a long move.
- FI expose-long review: calibration sets base ISO itself (inherits the camera's ISO now).
- FI README: Block R, a rigid surface to tell stand from specimen; live-view stillness recorder on
  setae.
- SYN F2005: an absolute smear check (in-group check misses a smear alike in all members).
- S1 R2, S2 V16: light pulse inside the all-rows-open window (readout about 101 ms, DERIVED).
- S1 R4: per-frame light meter. S1 R5, R6: switched polarisation; cross-polarised highlight tier.
- S1 R7, R8, R9, R10: light directions; transmitted wing channel; UV fluorescence; diffusion dome.
- S2 L1-L27: light as data (none tried); L12 circular-polariser test; L27 lamps under-fill the cone.
- SP GL1, GL2: paper dome test; polariser test. SP GC1-GC3: short group every plane; specular plan
  mark; stopped-down alignment sweep.
- 4S item 11: magenta gel balance pair. 4S captures 1, 3, 4: flat series, shadow reference, neutral
  target.
- S1 W6, W7, W8, W14: tilt advice; draft stack; effort where the picture is; self-stopping capture.
- S1 H6: event-driven live view (live-to-RAW focus offset +27 to +34 units).
- S1 H16 (part), H29 (part), S3 (part): host re-applies intended settings; lens/converter/aperture keys
  on stores.
- S2 V6, V7, V11, V12, V14, V15: glint slide normals; interleaved states; moving parts; bracket; two
  apertures; warmth order.
- S2 C3, C4, C6, C7, C8, C19, C25: odd/even passes; matched darks; extend/infill; Pi photometry; pause
  on slip rate; lamp watch; stabiliser state.
- S2 B3, B4, B7-B11, B13, B15, B16: stabiliser zero; frame commissioning; witness camera; tilt shim;
  climate log; light trap; immersion; objectives.
- AUD M2, M3: companion on every plane; close weevil extended ten planes.
- SH S3, X5, R1, R2: outline brush and depth limit; pause highlight groups; probe group; infill planes.

Exposure and highlights
- S1 N14, LAD N14: long tier for the body. S1 N17: per-body shutter-ratio table. S1 N7: glint census
  from a guide frame.
- S1 S2, DI A42: white level from the measured clip (16143 to 16383 vs 15360).
- S1 Q19 (part): pinned samples censored in the energy for stacks without highlight groups.
- SP GH1 remainder: nearest-planes median shift; hand-over gate on borrowed pairs.
- S2 A12, A13, L19: per-colour ratio check; ratio series as lamp record; tiers by pulse width.
- FI expose-long: ISO 100 against ISO 400 at a quarter shutter, full plan.
- FX2 review: per-rung noise variance in the fold.

Alignment and placement
- 4Si item 10 v2: refinement on tiles sharp in both frames, per-segment rate, planted 40 ppm test.
- N7 rig: linear breathing prior (12.64 ppm/unit) as default after GA5's failure.
- AUD open lead: vertical offset growing with defocus (flat target M1 captured, not analysed).
- EL rule 6: calibrated short edges to replace span-1/2 discard.
- S1 Q11, Q12, Q13: align on all four members' green; journal tile residuals; flag a refused frame's
  gap.
- S2 A2, A4, A7, E8: retakes as twin pairs; scale track as encoder; residual field decomposition;
  priors by position.
- SYN F1221, F1180: coarse-to-fine scale ladder; a better pairwise edge estimator.
- FI gate-windows: CA refinement takes about half of what it should.

Fusion and the fold
- 4S item 4: a true finest band (per-plane weights in the core pyramid).
- FR F5: veil behind a defocused foreground. FR F1 (stopped): depth product.
- SYN F2002: depth-guided matched fusion (F-B) after a depth product and plane variances.
- AUD row 4: fold seams on smooth curved surfaces.
- SL 8: site-lift residual at point glints in near-black (invisible at normal white).
- IQ 1, DI A49: frame-agreement test so fixed-focus bursts average. SYN F1988: opacity estimate.
- S1 Q14, Q15, Q16, Q23, Q24, Q25: depth-windowed averaging; full-res green evidence; per-pixel clamp
  report; outline in merge; re-commission gate on four-shot; multi-channel energy.
- S1 N5, N8, O5: opacity cue from a guide frame; f/16 guide stack; two-layer output.
- S2 E5 strong arm, E9, E13, E17-E21: elect on one green of a pair; cropped re-render; front/back
  renders; exclusion masks; aperture consistency.
- `STREHL_VEIL` / halo stage: build on the pyramid (DI A51; cd note).

Four-shot assembly and demosaic
- FR row 12, SYN F2000: restoration gate keyed on the master's own noise (condition for exact assembly).
- FR row 11: fix green copied into red and blue on the default path.
- FR P3 and FR 11.2: O-MOMS gather; cubic pull inside the group. 4S item 5 option: eight-tap Lanczos.
- S2 A8-A11: motion inside a member; member sharpness weights; pooled fits; signed green difference.

Noise
- FR P5 (stored dark map), D7 (noise map), P2 part 2 (deferred by the owner).
- FR row 28: noise model about 2x high for lifted planes (which of model or unit is wrong).
- S1 Q45, S1 S1, S2 E4, I8, I13: variance map; witness photon transfer per render; green-pair noise
  twin; per-capture PTC; hot-site thermometer.
- 4S capture 1: stored flat field for short stacks. CAL #4, DI A43: blue noise model; profile gaps.
- AUD open lead: noise above the model in B2/B3 on high-contrast tiles.

Restoration and sharpening
- 4S item 9, S1 Q38, FR R2: measured per-channel transfer (transfer ladder; matte target owed).
- FR R1 rows, R4, R5: lens-state rows; field map with converter off; two gauges.
- FI restore-gear R11, SYN F2008: Detail with today's strength as the top step and softer steps below.
- SYN F1999: re-measure the old f/5.6 fit's source so it carries a screen.
- S1 Q5/P5, Q37: feasibility from the preview's depth tap; per-channel targets on delivered gain.
- S2 A16, A17, A18, A22: linear spectra; point sources through focus; blue as axial offset; one defocus
  number.
- DI A25: restoration for single-shot stacks (needs a cutoff from a four-shot run).

Colour, tone and the ground
- FR D8, S2 D8, D9: chart frame and grey card; uniformity figure per magnification.
- FX1: ground key only where connected to measured ground. FR spec: key off on membranes; D1 ramp arm.
- FR spec finish.md: black trap beside a frame-filling subject (what lights the ground).
- AUD row 10: detail-preserving tone shoulder. S1 Q43: camera-native master. S1 U34: iridescence tools.

Chromatic effects
- DI A19, 4S 10: origin of the residual coloured rim; coloured glint specks.
- S2 A19, A21: Sony's own correction tables; per-tile peak map. S1 Q3: CA preview folds a quarter.

Defects, dust and specks
- SP GR3: mesh bisect. DI A33: speckle at glints. S1 Q33, N6, U20, U36 (part): dust maps and proposals.

Develop, export, site, desktop
- AUD row 12: mipmaps. SH X6, S1 U32, U33, U35: clipping view; detail equaliser; depth retouch.
- FI README: gain map closed loop. AV: libaom lossless. S1 O2, O3, O4, O9, O10: depth, stereo, clips,
  provenance, print size.
- S1 O6: IIIF deep zoom. FI screen-rest: SDR view of the HDR web file.
- S2 X16, X21, X22, X23, X26: loss budget per stack; ranked improvements; optics explained; resume;
  time axis.
- S1 U22, U24, U25, U26, W11, W17: acting checks; compare; leave planes out; quick look; proof report;
  outline tools.

## 4. Refuted or refused: do not re-propose without new evidence

Engine (A7CR unless marked):
- Frame refinement v1 (4S item 10): green fine 0.814 -> 0.783, SNR down in every channel (4Si).
- Gather kernel in the restoration model: -2/+1/+6.5 % vs predicted +3/+12/+35 % (4Si).
- Sharper gathers: Lanczos-3 detail and noise both x1.11 (FP); Keys -1 over-boosts B2 7-11 %, glint
  notches (FR 9.2); glint-aware gather -3.7 % B3 at matched noise (FX2); phase-aware gains worse (FR
  9.2).
- `hard-max` selection: detail x1.13 at noise x1.85 (FP). Plain argmax 1.253x a frame's noise (SYN F19).
- Lowering the gate: ground noise 1.13-1.85x, shared signal -5 to -8 % (S1 3.9). E3 apply: 2-2.5x
  ground noise for at most 3 % detail (OI5). E5 leave-one-out: localisation lost (OI5). E1 as default:
  bright detail on dark ground dimmer (OI5).
- Depth priors GS1/GS2: gates fail (elytra p99 3.26-3.44 vs 4.0, haze +16 %) (SPi).
  `STREHL_FUSION=depth`
  as is: amplitude 0.77-0.81, glint peaks +14-17 % (FR 9.2). F2 matched fusion: a third, not half (FI).
- Fusion gated on agreement with the election; wider or signed weights; per-site-plane bands (4S 7,
  4Si).
- Frequency-domain fusion; each colour's own election (1.8-2.7x B3 noise) (FR 9.2).
- Zipper alternatives to site lift (SL 7). Zipper "in every frame" (f0f6f8eca): a metric artefact (SL).
- Glints at their own depth (E14): +1.16 / +0.39 planes, inside the null (N7 glints).
- Veil subtraction (GS4, A14): veil 0-4.6 % of body vs 10 % gate (DC7 gs4); ground light 0.2-0.5 % (FR
  9.1).
- Guide tone N4: no glow removed, f/22 reference glowier, haze on small brights (IL, N4 record).
- Guide align N3 as default: long-span holdout 3.63 -> 5.35 px worse (IL).
- Rotation arms (Q2), placement check against the merge (Q6), time-law prior (A25/A26), GA5 sweep as
  magnification truth, local placement correction (gain at most 0.5 % B2) (IL, N7, FX1).
- Temporal energy guidance: placebo reproduces the variance drop; erases weak detail
  (docs/temporal-energy.md).
- Outlier and robustness masks, clip mask in the election (M54), robust election (21.5x on a still
  stack), soft gate, fitted shrinkage across scenes (0 of 18 pairs) (SYN; DI List 3; EL rule 6).
- Deconvolution in the merge: headroom 1.0014 +- 0.018 (SYN F1650; A7C II).
- Occlusion ordering rules without an opacity estimate, four tries (IQ 3; SYN F1988). F4 front layer:
  real but not visible at native scale (FI f4-proto).
- Halo correction stage erases real hairs (cd STREHL_FIX_HALO). Halo as misregistration: 92 % predicted,
  6.6 % seen (SYN F1299). E16 halo suppression: no visible halo at 1:1 (OI5).
- Hamilton-Adams demosaic, reverted (cd). RGB fusion on Bayer input: chroma 1.48-1.57x (IQ 2).
- Axial colour on Bayer by borrowing frames: fringing 2.965 -> 10.341 % (IQ 3b); F3 at fold: three
  acceptance lines fail (FI f3-focus, unreviewed). Cross-channel detail borrowing 1.00-1.07x (4S 7).
- Locally adaptive restoration 1-2 % (4S 7); free-form restoration response (FR 9.2); unscreened
  stand-in (FI restore-short); R3 aperture target (owner preference).
- Rebuilt highlight members by fields; 1.5 px field cap (LAD). Row term A23/A24: no image gain, +35 %.
- Tone pin `step`: a planted 3 % sheen moved white +3.06 stops (FX2). Restore clip `fused`: 0.93 ->
  0.79.
- Learned restoration D9: invisible at native scale (FR). P2 site hits: 11 -> 7 specks (FI p2-hits).
- Defect map for four-shot; stored burst as flat map (worse than none) (4S 7). Hot-site and row
  corrections under 2 % of the darkest third (FR 9.2).
- 8-bit dither: review "DO NOT FLIP" (FX1). D5 linear-first resize: glints dimmer (FI finish-export).

Capture and optics:
- f/7.1 over f/8 (FI c4-pair, reviewed). Third-stop apertures now (FR 9.2). Sixteen-shot at close
  focus (FR 9.2). Sub-pixel reconstruction from phase spread (4S item 7). Breathing SR (SR01; rejection
  rested on 1-D diversity).
- Single-shot at the close-up: four-shot 1.47x detail (TS0). Pixel shift as resolution: SNR only (DI).
- Leaving smeared frames out; better-of-two retakes; lucky members (FI frame-blur).
- Sentinels by default; creep compensation; stored aperture offsets (N7, DC7).
- Settle 100 ms-2 s; longer pixel-shift interval; ISO instead of exposure; ISO 320 free stop; finer
  steps for noise; every fourth plane (0.943-0.967 detail) (DI List 3; FR 9.1; IL).
- Equal-time "a third of the noise" (FR row 36). C1 as built cannot lengthen at base ISO (FR 14.1).
- Highlight groups only where glints are; energy-against-noise and band-ratio focus measures (DI).
- Sony AF metadata as a focus prior (docs/sony-focus-metadata.md). Subject-weighted plane check (S4R).
- Stiffer rig for member scatter (4S 7). People walking as the sway source: the furnace reproduces the
  loss (FR 9.1). Lamp as the drift source: camera heat (S2 3.1). Fan: no sign (FR row 58).
- Body 6-8 stops under, fold loses detail, restoration loses B3 at edges (audit rows 1, 2, 9; FX1).
- Body lift as a default (owner). Body control D2 (owner). Lamp-on session mode (owner).

## 5. Measured facts not to re-measure

Label as the source gives it. Close focus = the lens's closest focus, 2.85-2.90x the 1x picture.

Optics and aperture
- N_eff 13.1 at marked f/5.6 with the 2x converter, from three channel cutoffs on a coin; scarab
  11.1-11.8 (FP, MEASURED; absolute value inherits assumed wavelengths). f/22 N_eff about 51 (N4
  record).
- f/8 vs f/5.6: 1.37x fine detail on the calibration (DC7); closest focus f/8 B2 x1.75, f/7.1 x1.63,
  f/11 x0.71 (FX1 rig 2, MEASURED). Life size: f/11 equals f/8 (S2 3.4).
- f/7.1 vs f/8 finished picture: B2 0.961 [0.956, 0.966], B3 1.001, f/7.1 arm got 4.7 % less light,
  unexplained (FI c4-pair, reviewed). Single frames at best focus B2 0.992, B3 1.045.
- Optics cutoff at close focus: 0.38 c/px f/8, 0.43 f/7.1 (DERIVED, FR 9.2); close tile green cutoff
  0.452 (TS0); butterfly f/8 0.632 (N7). Restoration cutoff about 10 % high at close focus (FR item 5).
- Best focus moves with aperture vs f/5.6: f/8 -10 to -13 units at life size, -48 at close focus
  (S2 3.4; FX1 rig 2). Lens breathes 12.64 ppm a focus unit, linear; move-to-move scatter +-20 ppm,
  +-1.5 units (N7 rig).
- Axial colour: red 3-3.5 planes after green, blue 2-2.5 (scarab); red about 50 units at close focus;
  at green's focus red keeps 0.93, blue 0.96 (4S item 6; FR 1.1). Blue contrast 0.78-0.87 of green
  where the model assumes 1.04-1.20 (4S 12). Field flat to 1.2 % (FR R4).
- Close-up detail per unit of subject: 1.9-2.1x as shot, 1.6-1.85x at equal light (TS0, DERIVED,
  reviewed); the older 1.96 at f/5.6 re-reads 1.64-1.80. Four-shot 1.4-1.5x single-shot detail there.
- Catmull-Rom gather passes 0.973/0.889/0.821/0.743 at 0.20/0.30/0.35/0.40 c/px (4S item 5); loses
  15-21 % of B3 before restoration (FX1 gather).

Sensor
- Read noise 3.3/3.0/1.4/1.3 e- at ISO 100/320/400/800; low-noise gain from ISO 400; ISO 50 a pull
  (FR 9.1; a7cr-calibration-2026-11-14, MEASURED). Gain 0.4040 DN/e- at ISO 100; full well about
  36,750 e-; response compresses above about 9,500 DN; sensor linear to 16,383, engine white 15,360.
- Black 512.2-512.4 DN; rows 0.12-0.17 DN; dark pattern 0.30-0.36 DN rms; 43 hot sites over 20 DN in
  60 M; dark signal at 3.2 s +0.15-0.45 DN (FR 1.1, 9.1; CAL). Hot sites rise x2.4-2.9 over warm-up.
- Response pattern 0.30/0.35/0.40 % (R/G/B), stable across days (r 0.95-0.97) (4S 2).
- 520 of 3168 blue rows filled by the camera; blue apparent gain 0.37-0.38 (FR row 8; CAL #4).
- Camera shoots electronically; ShutterCount stays 2 (S2 3.2; DC7).
- Red and blue raw levels at 32 % / 27 % of range when green is at the top (4S item 11).

Rig, sway, drift and heat
- Furnace: 0.25 px Gaussian-equivalent blur; costs about a tenth of mid-band at 1 s and 3.2 s; still
  again 10-12 min after it stops; heating hold settle 900 s (FR 8.1, rows 14, 33, 46; MEASURED).
- Hold's worth in a finished picture: first 2.5 min of furnace keeps 0.958 of held B2, 0.909 of B3,
  not visible at native size (FI hold-picture, MEASURED, not reviewed).
- Beetle nights n2-n4: 358 of 392 frames softer along y; a still stack keeps 1.5-2.4x y detail (FI
  frame-blur).
- Sway at close focus with no furnace: 1/8 s to 1 s keep B1 0.97-0.99, B2 0.94-1.02 of a frozen group
  (FX1 rig 3). Earlier: 0.45 px rms at 2.6 Hz (SH Q7); members 12 % of B3 at close focus (AUD).
- Members: static scatter 0.05-0.08 px; shots 2-4 sit 0.12-0.47 photosite rms from place; past half a
  photosite in 5 % of groups at 1/4 s, 15-36 % at 2-3.2 s (4S 7; FR 1.1).
- Camera heat drives drift: capturing walk -8.4 + 9.7 exp(-t/6.3 min) px; product law under
  0.2 px/min at 13.7 min; at close focus not settled in 35 min (N7 rig; FX1 rig 1).
- Focus creep 0.25-0.35 units/min at life size, 0.57-0.7 at close focus, unsettled at 40 min (S2 3.1;
  N7; FX1).
- Lamp: 0.1-0.3 % rms settled; 1.7 % after an off-on cycle; 120 Hz ripple 1.5-3 %; a plane's level
  reaches the master at 1/3 to 1/30 (FR 1.1, 8.2). Readout about 101 ms (DERIVED).
- Fan off within 0.5 % (y vs x) and 1.5 % overall of fan on (FR row 58).

Fold and pipeline
- Shipped merge loses nothing against its frames (0.98-1.01 fine detail, 0.67-0.69 noise vs best
  frame) (FP). Each halving of the step buys 1.5-1.85x SNR power (FR 9.1). Every second plane keeps
  0.989-0.996 of B2 (FI step-thin).
- In detail regions n_eff = 1 at every gate: the merge is a selector on detail (SYN F1393, A7C II).
- Fusion SNR gain 2.8x at 0.15 c/px falls to 0.74-1.0x near 0.5 c/px (4S, FQ Q5).
- Equal capture time 3.2 s vs 1 s: detail level, noise power 0.68-0.71 (FR row 36).
- Windows-first gate: noise power 0.48-0.54 on 1 s stacks (FR row 21).
- Hairy regions: 11-24 % of lit pixels hold two sharp layers; master follows the back one on 17-20 %
  (FR F4, no validated control).
- Encoding costs under 0.1 % of finest-band energy; 8-bit view puts 11-41 % of smooth pixels on 8 px
  treads (AUD). SDR visitors to the site get 0.82-0.85 of the light (FI site-sdr).
- Render memory: GPU peak about 42 GB private; exact assembly 2.3x the render pass (EL rule 53; FI
  accept).
- Instrument traps (SYN): gradient energy reads noise as sharpness (F1273); correlation metrics are
  blind to a self-low-passing merge (F617); PIL reads 16-bit RGB TIFF as uint8 (F1302); a 1:1 crop is
  illustration, not evidence (F1825); half-stack instrument counts sensor pattern as signal (4S 8).

## 6. Owner decisions and taste that bound a proposal

- Ground: "the grey background has bad banding/light gradient and should be pure black" (IL, Q47);
  Q47 never a default; E3 apply refused because "the ground must stay black" (OI5).
- No control for what an existing control already does (FR row 38, D2); D2 Body control "left to the
  round, and not built" (FR 10 decided 4); reopened only if Exposure is raised by hand on most dark
  subjects.
- Holds: "wanted, built generically. Not for this house but for arbitrary set-ups" (FR 10 decided 2).
- "no -- nothing that cossts shutter wear" (DC7). "Lamp on for the session (C5): not built" (FR 10).
- Aperture: "f/8 looks good as the default ... would be good for calibration to auto select correctly"
  (DC7); "f/8 stays; do not offer f/7.1 to the calibration yet" (FR 10).
- Restoration: Detail safe by default (cd); R3 "i prefer today's in both crops" (FI restore-gear).
- Relief: "I would make it an option in Develop. it's a tradeoff." (FI relief). D3: today's hue kept.
- Costs: defaults on within about 5 % cost, up to 15 % accepted, aim lower (FX1 protocol; DC7);
  windows-first
  accepted with CPU first renders 11-18 % slower; rebuild cost "it's OK. ship it." (LAD).
- Creep, offsets, GS4 only "if it's worth it and gives an image quality improvement" (DC7).
- Tiling: "yes, park the tiling for now" until the XY stage (ML frontier-tiled-step0-analysis);
  "I would make this last if there isn't a clear path without it" (TC).
- "i'd rather have the tool find the subject's ends" (FI rig-night7).
- Flash: "the flash decision stays with the owner's earlier research" (FR 10 capture 1).
- Smear report on from 16 planes; gain map yes 2026-12-16; stored fit for short stacks yes 2026-12-11;
  heating hold 900 s "1. yes. 2. yes, detect idle though." (FI README).
- Colour carry and restoration "on by default for pixel-shift stacks only" (2026-11-16, ML).
- Older, binding: "don't overfit to anything specific to my setup" (SYN header); "probably measure
  before
  building" (SYN 8).
- Project rules a proposal must meet: rule 57 (shown at native scale in a finished picture at the
  owner's sizes) and rule 51 (shipping performance) in `docs/agents/engineering-ledger.md`.

## 7. Gaps: little or no earlier work

- Colour accuracy: no chart frame ever shot under the rig's lamp; the matrix is D65 (FR D8 accepted,
  not done). Nothing measured on hue accuracy of iridescent or structural colour.
- Red and blue generally: every fold and restoration measurement of the frontier round is green
  (FR 11 item 5). Red/blue noise in the finished picture, per-channel restoration transfer (item 9),
  the residual coloured rim and coloured glint specks are all open.
- Second subjects: self flat, CA components, measured chroma filter, calibrated fusion, carry and
  restoration defaults, the equal-time pair, step-gap and hold-picture each rest on one subject.
- Demosaic beyond four-shot assembly: single-shot stacks (and demoted planes) still use Malvar; no
  A7CR work on that path. Single-shot capture with highlight groups fails ("in-focus solve is
  singular", TS0), not traced.
- Light: none of S1 R1-R10 or S2 L1-L27 tried on the rig (dome, polariser, directions, flash).
- Develop and finish: little measured beyond dither, Relief and the knee; no noise-reduction or
  detail-equaliser work; mipmapped view and tone shoulder (audit rows 10, 12) never built.
- Site delivery: one unmerged branch; nothing on the site's derivatives, encoders or viewer zoom.
- Restoration lens model: one lens, one subject for the stored fit; no transfer ladder; no screened
  f/5.6 fit; aperture focus-offset table not scaled to close focus.
- Stand against specimen: never separated (Block R not shot); rigid frame has no "before" run.
- Occlusion and two-layer regions: defect measured (11-24 % of hairy pixels), every fix stopped.
- What the owner's own settings and presets do to the picture: no record measures the installed
  develop and export presets end to end (qh-export's territory).

## 8. Where the documents disagree

Later document named last; trust it unless noted.
- Glint layer default: cd note says "still off by default"; cd default column, code (DEFAULT_ON = true)
  and R8 say on. On.
- Gain map D6: FR 14.5 (dated 2026-12-16) and FI README 12-15 say off; cd says on since 2026-12-16
  (candidate 17). On (offered per preset).
- `STREHL_GUIDE_TONE` cd note "pending the owner's look" vs the N4 record "not good enough to wire".
- `STREHL_FUSION` cd note "restoration not ported yet" vs FP (2026-11-15) porting it; both off.
- `STREHL_PIXEL_SHIFT` cd default off vs the desktop setting `remosaic` for every four-shot capture.
- Sensor-halves step: FR 9.1 (2026-12-10) "30 flat pairs agree to 2e-4" vs ML fix2-longbase (2026-12-09)
  "up to 2.7 %". Different quantities possible; unresolved.
- Sway at close focus: SH Q7 (11-23) 0.5 px keeps a third of fine detail; AUD (12-08) members 12 % of
  B3, 1 s keeps 0.53 of B3 vs 1/4 s; FX1 rig (12-09) nothing lost 1/8-1 s at f/8. Rig changed between.
- Body exposure: S1 W5 and the 12-05 status review say about seven stops under; FX1 (12-09) says the
  calibration exposes for the body since 2026-11-27 and the audit figure was an artefact.
- Warm-up law: S2 (5.5 min tau, 10.4 min) -> N7 (6.7 min, 13.7 min) -> FX1 (not settled in 35 min at
  close focus). N7's review says the idle law (about 7 min) suffices (by-source-experiments).
- Aperture focus offset: product table f/8 -11.5 units (life size) vs -48 at close focus (FX1).
- Sixteen-shot: SH 7 (11-23) "camera offers only 1 and 4 shots" vs S1 3.3 (11-28) sixteen RAWs in 19 s.
  The optics refusal (FR 9.2) stands on its own.
- Close-up detail ratio: TC (12-16) 1.96 vs TS0 (12-17) 1.64-1.80 on the same data.
- Colour registration: S1 Q30 / DI A9 default red 1.03 px rms off green vs IL harness same day within
  0.032 px on the dragonfly (different estimator and stack).
- Member offset precision: S1 "about 0.01 px" vs FR (12-11) witness 1.28-1.32x high.
- Equal-time gain: FR 14.2 0.32-0.36 vs FR row 36 (12-13) 0.68-0.71.
- SYN rulings overtaken by later code: "never demosaic" (Malvar ships); "do not model drift against
  frame index" (`STREHL_ALIGN_SCALE=auto`); lateral CA "stays off" (on); HDR co-bracketing "do not
  default" (highlight fusion on); SYN header "Nothing here is built".
- S2's ledger row says "nothing implemented"; OI5 (12-05/06) built E2, E10, A6, E3 report, E11, E12 and
  has no ledger row of its own.
- FR state table (12-15) says C4 "not started"; FI c4-pair (12-16) settled it.
