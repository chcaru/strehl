# Known ground from experiment records (lane: mine-experiments)

Sources read (all under `experiments/` of `C:\strehl-scratch\impl\wt\qh-ground` unless stated). Short names used below:

- SR = `super-resolution-2026-11-01/results.md`
- IQ = `image-quality-2026-11-02/results.md` (sections §1 to §5)
- SI = `stacking-improvements-2026-11-02/results.md`
- CAL = `a7cr-calibration-2026-11-14/results.md`
- FP = `a7cr-full-potential-2026-11-14/results.md`
- FQ = `a7cr-fourshot-quality-2026-11-16/results.md` (Q1-Q8); FQ2 = `results-round2.md` (R1-R11); FQP = `docs/proposals/2026-11-a7cr-four-shot-quality-improvements.md` (items 1-11, §7 "checked, not worth building")
- FI = `a7cr-fourshot-impl-2026-11-17/results.md`
- GF = `guide-frames-2026-11-29/README.md`
- N7 = `night-2026-12-07/` (README, rig.md, capture.md, drift.md, glints.md, gs3.md, desktop.md)
- D7 = `decisions-2026-12-07/` (README, aperture.md, gs4.md, ratio.md)
- SW7 = `software-round-2026-12-07/` (README, review.md, a23.md, gs3b/gs3c)
- R8 = `round-2026-12-08/` (README, rims.md, glint-ship.md, plan.md)
- AU = `audit-2026-12-08/` (README loss budget rows 1-12, capture.md, merge.md, finish.md)
- FX9 = `fixes-2026-12-09/README.md` (read only to see whether audit rows were addressed)
- AV = `avif-encoder-2026-12-05/README.md`
- TS = `tiled-capture-scoping-2026-12-16/review.md` (+ tile-budget.txt)
- T0 = `tiled-step0-2026-12-17/README.md` + review.md

Defaults checked against `C:\strehl-scratch\impl\qh-ground\registry.md` ("check-defaults") unless the cell says otherwise. Note: check-defaults lists `STREHL_PIXEL_SHIFT` as off, but the desktop sets `remosaic` for every capture with four-shot groups (`crates/strehl-ui/src/jobs.rs:1111`), so "on under pixel-shift assembly" switches are on in desktop four-shot renders.

## capture and rig

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Stop down from wide open (f/5.6) to f/8 | D7 aperture.md; N7 rig.md "butterfly f/8"; FX9 rig | decided by the owner ("f/8 looks good as the default") | MEASURED: f/8 1.37x f/5.6 fine detail (dense, 33 tiles), f/11 a tie; butterfly f/8 fine rings x1.44-1.55 power at equal noise; closest focus B2 x1.75 over f/5.6, f/11 x0.71 | a sharper lens setting (converter off) or a subject where f/11 wins by >10 % |
| Calibration compares f/5.6 and f/11 against f/8 and keeps the sharpest | D7 aperture.md | default on | MEASURED on rig: chose f/8, +52.5 s per calibration; compare reads x1.21 where sweeps read x1.37; needs 10 % to switch (SW7 fixes) | compare disagreeing with direct sweeps |
| Best focus follows the aperture (stored offset table f/5.6 to f/22) | N7 capture.md §5.2 (V5 + A29) | default on | MEASURED table (scarab 2026-12-05): f/8 -11.5 units, f/11 -13.6; desktop "Focus follows the aperture" (default: N7 record, not in check-defaults) | offsets measured on another lens |
| Store the offset measured at each calibration | D7 README item 3.3 | refused on evidence | DERIVED: storing gains about 0.2 % | a lens with larger aperture focus shift |
| Camera warm-up wait before the first plane (drift rule, 0.2 px/min) | N7 capture.md §5.3; D7 ui.md (slider) | default on | MEASURED law |walk| = 10.4 exp(-t/6.7 min) px; wait up to 13.7 min from switch-on; review SW7: "holds with strong caveat", suggests idle law (~7 min) | warm-up not settling (FX9 rig: not settled in 35 min at closest focus, heater off) |
| Warm up by shooting | D7 README 3.2 | decided by the owner ("no -- nothing that costs shutter wear") | MEASURED N7: idle with live view warms sensor to within ~10 % of capturing | none (owner rule) |
| Sentinel planes re-shot mid and end of stack (V3) | N7 rig.md, capture.md | built, off by default | MEASURED: changes (1 px, 30 ppm, 1.5 units) no larger than lens move-to-move scatter; cost 26 s, 12 RAWs | cold-start stacks within 20 min of switch-on |
| Focus-creep compensation (rate x elapsed added to positions) | D7 README 3.1 | refused on evidence | ARGUED from MEASURED creep 0.27-0.35 units/min; 0.05 unit/plane, peak loss 0.864 vs 0.862 | planes under ~3 units apart or hours-long stacks |
| Guide frames at f/22 before and after the stack (N3/N4 inputs) | GF | built, off by default | VERIFIED on rig; per-stack desktop option off; engine STREHL_GUIDE_ALIGN off, STREHL_GUIDE_TONE off (check-defaults) | N3/N4 records (not in this lane) |
| A stiffer rig | FQ2 R8; FQP §7 | refuted by measurement | MEASURED: member scatter 0.05-0.08 px per axis, same as static slide, no growth across group (scarab, life size) | closest-focus sway (AU row 6) |
| Sway at closest focus limits B3 (AU row 6) | AU README row 6; capture.md | refuted by measurement | AU MEASURED 12 % of B3 between members, 1 s keeps 0.53 of B3 vs 1/4 s; FX9 rig (later): "from 1/8 s to 1 s at f/8 nothing is lost to sway" | the rigid frame (owner hardware) |
| Close-up capture (2.85x) for finer subject detail, single tile | T0; TS | deferred by the owner | MEASURED 2.10x (F1) / 1.95x (F2) finer detail; equal light 1.6-1.85 (review); no gain at Web size; owner's look owed | owner's look at the native crops; XY stage |
| Whole-animal tiling | TS review | deferred by the owner ("Whole-animal tiling waits, as the owner proposed") | DERIVED: whole weevil 14-16 tiles, up to 0.94 TB, 16-19 h | XY stage; owner |
| Bare lens + 16-shot pixel shift | FP "Next" 2 | proposed, never built | DERIVED N_eff ~6.5, cutoff ~285 cyc/mm vs 133 Nyquist; UNVERIFIED, 16-shot assembly not written | a capture |
| Balance the light so red and blue use the range (gel) | FQP item 11; FQ2 R2 | proposed, never built? | MEASURED red/blue reach 32 %/27 % of range; gain DERIVED, UNVERIFIED (state unconfirmed) | a gel and a test stack |
| More light on the body at closest focus | AU rig request R3; FX9 exposure | proposed, never built? | FX9: "at closest focus light, not time, is the lever" (state unconfirmed) | lamp/flash hardware |
| Pixel-shift pair-shift tolerance 0.1 to 0.2 photosite | CAL capture 2 #5 | default on | MEASURED: 5/16 static groups failed 0.1, all pass 0.2; walking failures caught (default: code const PAIR_SHIFT_TOLERANCE_PX, unchecked); later judged after residual compensation | stricter lens/rig |

## exposure and highlights

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Expose the base for the body, let highlight tiers carry glints ("Body first") | AU row 1; FX9 exposure | built, off by default | AU row 1 (6-8 stops under) REFUTED by FX9 review as a tile-selection artefact; calibration already exposes for the body; E1: restoration refused with body clipped, white +2.15 stops | tone/restoration reading the fused ceiling |
| Exposure ladder (shorter highlight groups fused into longest) | N7 glints.md "what the glints lack" | default on | MEASURED: no short frame clips (scarab 1/30 s max 7,212 DN; butterfly 1/200 s 7,159 DN); STREHL_HIGHLIGHT_LADDER on (check-defaults) | a capture with too shallow a highlight group |
| Highlight companion on every plane, not every second | AU row 12; rig request M2 | proposed, never built? | ARGUED/MEASURED "borrowed highlight companions every second plane" (state unconfirmed) | M2 capture |
| Row-time affine/row term for short highlight members (A23/A24) | SW7 a23.md | built, off by default | MEASURED: row term 0.11-0.17 px better at glints, moves no image metric, +35 % wall; STREHL_HIGHLIGHT_ROW_TERM off | a metric that sees 0.1 px at glints |
| Highlight ratio logged as 24 where frames read 10 and 100 | D7 ratio.md | default on (log fix) | VERIFIED: stored multiplier logged; masters unchanged | - |

## alignment and placement

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Refine frame registration after alignment (one linear rate per plane) | FQP item 10; FI item 10 | refuted by measurement | MEASURED: under fusion green fine 0.814 to 0.783, SNR down every channel; STREHL_REFINE_FRAMES off (check-defaults) | smooth/segmented rate on tiles sharp in both frames (unbuilt) |
| Local per-tile placement correction before the fold | AU rows 2-4; FX9 placement | stopped (gain at most ~0.5 % of B2) | branch `fix/placement` 11e539bf6, not merged | seams on curved surfaces re-measured |
| Time/drift law as a placement prior (A25/A26) | N7 drift.md | refuted by measurement | MEASURED: changes no frame's held-out census on four stacks; nothing built | featureless frames or cold-start stacks |
| Linear breathing prior (12.64 ppm/unit) in place of a cubic scale track | N7 rig.md GA5 | proposed, never built? | MEASURED: GA5 gate fails on all four maps; cubic bends at stack ends (-38 ppm/plane over 15 planes) (state unconfirmed) | drift lane follow-up |
| Vertical offset growing with defocus on both sides of focus | AU README "open leads"; rig M1 | proposed, never built? | MEASURED on every subject; optical or estimator unknown (state unconfirmed) | M1 flat target analysis |
| Placement residuals between adjacent planes (vertical ~2x horizontal) | AU row 3 | stopped (via placement lane) | MEASURED 0.11/0.42/0.21 px rms (butterfly/scarab/weevil); FX9 review confirmed row 3 | as above |
| Axial borrowed frames registered on green before reading | FP axial cause 1 | built, off by default | inside STREHL_AXIAL_CA (off); red 0.470 to 0.232 px residual | axial colour default |
| Alignment magnification step ~8 % short | FQ2 R3 | proposed, never built? | MEASURED 10 ppm/plane scale error; costs matched average over +-8 frames 6-9 % fine power, election nothing (state unconfirmed) | fusion becoming default |

## fusion and the fold

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Ensemble gate: average where the stack shows no signal | IQ §1 | default on | MEASURED: truth error lower in 176/180 cells; white bg 1.11x single-frame noise before; +5 % CPU, +0.38 GB | fixed-focus bursts (coherence keeps selection) |
| Pooled evidence + weighted base band | IQ §1b | default on | MEASURED: slide-2 glow +35 % to +14.5 %; linear glow closed; coffee-bean weak tiles +9 % noise power | - |
| Finer-only evidence | IQ §1b | refuted by measurement | MEASURED: worse in 40/120 synthetic cells (coarse texture up to 3.5x) | - |
| Coarse exponent 4 (was 2) | IQ §1d | default on | MEASURED geo-mean error 0.930; bee-3 dark tiles 0.63-0.85 (less haze) | - |
| Pooled ratio 2 (finer levels count more) | IQ §1e | default on | MEASURED geo-mean 0.922; bug-4 green glow at +8 px 170 to 100; STREHL_PYRAMID_POOLED_RATIO 2.0 | - |
| Frame-agreement test for fixed-focus bursts | IQ §1 "Not covered" | proposed, never built | ARGUED: coherence keeps selection where averaging equal frames is optimal | burst workloads |
| Gate/pooled/weighted/exponent 4 in Best-result sessions | IQ §1b, §1e | refuted by measurement | MEASURED bug-4 session: dark noise 0.842 to 0.863e-4, black +11 %, glow 1.16; gate port kept, off; sessions behind `multi-stack` feature | sessions re-enabled |
| See-through ghosting: coarse-consistency gate | IQ §3 | refuted by measurement | MEASURED: antenna streaks unchanged | opacity estimate |
| See-through ghosting: depth-ordered occlusion prior / streaming rule | IQ §3 | refuted by measurement | MEASURED: removes antenna ghost but softens porous hair; patches archived | opacity estimate |
| See-through ghosting: opacity cue from light agreement | IQ §3 | refuted by measurement | MEASURED: <=0.85 % pixels changed, antenna interior unchanged | - |
| Deep-stack softening fix | SI "Investigated" | refuted by measurement | MEASURED bug-4 299 vs 150 frames: fine ratio 0.986-1.035, not softer | softening on another subject |
| Depth-guided fusion (matched coherent weights) | FP "Merge diagnosis"; FQ Q4/Q5 | built, off by default | MEASURED scarab: 0.78 fine detail at 0.53 noise (SNR 11.2 vs 5.2); dark lift ~10 %; STREHL_FUSION off | calibrated version + shadow reference |
| Calibrated fusion (coarse from election, band gains) | FQP item 2; FI item 2 | built, off by default | MEASURED: fine 1.09/1.01/1.01 at noise 0.81/0.75/0.84; SNR 1.83x/1.81x/1.45x; dark level 3-4.5 % darker at 6-100 px (bar not met); 847 s vs 341 s | shadow reference capture; item 6 for blue |
| Coarse levels by election under fusion (FUSION_COARSE=election) | FP "fusion's glow" | built, off by default | MEASURED: near glow 0.94-0.99, far lift stays, 10 % less SNR | - |
| Gate fusion on agreement with the election | FQP §7 | refuted by measurement | MEASURED: removes lift and gain together | - |
| A true finest band in the merge | FQP item 4; FI "Not built" | proposed, never built | MEASURED loss: fusion gain 2.8x at 0.15 falls to 1.0x at 0.47 cyc/px; needs per-plane weights | fusion default |
| Weights wider than fusion's / signed across focus; adaptive window (R5) | FQ2 R4/R5; FQP §7 | refuted by measurement | MEASURED: fine band at ceiling inside 17 frames (7.6 vs 5.7 best frames) | - |
| Hard-max selection | FP "Where the shipped stack loses" | refuted by measurement | MEASURED: detail x1.13, noise x1.85 | - |
| Super-resolution from focus-breathing phase spread | SR | refused on evidence | MEASURED synthetic C arm -19-28 % MSE, real crops indistinguishable from sharpness-selected fusion; lattice texture risk | 2-D sub-pixel diversity at equal focus |
| Glint layer at the surface's depth (GS3) | N7 gs3.md; SW7 review/gs3b/gs3c; R8 glint-ship, rims | default on | MEASURED glint size 2.12 to ~1.04-1.16 (scarab); review once found pasted ghosts (turned off), gs3b fixed; split cap 4 +2.0-4.4 %; STREHL_GLINT_LAYER on (check-defaults) | rims/detail gate failing on a new subject |
| Glints at their own mirror depth (E14) | N7 glints.md | refuted by measurement | MEASURED: glint focus +1.16 planes (scarab), +0.39 (butterfly), within null; three subjects refute | - |
| Subtract veil from glints focused elsewhere (GS4) | D7 gs4.md | refuted by measurement | MEASURED veil 0-4.6 % of body (gate 10 %); grey discs are in the single frame (lens halo) | - |
| Fold keeps less than frames share (AU row 2) | AU row 2; merge.md | refuted by measurement | AU MEASURED 4-23 % amplitude; FX9 review: fold loss about 1.00 against the RAW reference | - |
| Fold seams on smooth curved surfaces (AU row 4) | AU row 4 | proposed, never built? | MEASURED U 1.69/1.53/0.41, restored 2.47/4.49/0.61; cause ARGUED; placement lane stopped (state unconfirmed) | a seam-specific fix |
| Noise gate 0.5 instead of 2.0 | AU merge.md row 1 | refuted by measurement | MEASURED +0.03-0.04 scarab, nothing butterfly, 13-40 % more ground noise | - |

## four-shot assembly and demosaic

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Fuse reconstructed RGB, skip second demosaic (single-shot gather) | IQ §2 | refuted by measurement | MEASURED razor HF chroma 1.48-1.57x, 109MSDCF chroma noise 1.8x; superseded for four-shot by colour carry | - |
| Colour carry: keep measured R,G,B through the merge (four-shot) | FP "Colour carry" | default on | owner decision 2026-11-16; MEASURED green fine 1.14, R/B noise 0.71/0.73; +8 GB; STREHL_CARRY_RGB on under remosaic | second subject (owed) |
| Compensate member motion, rescue demoted groups | FP "Group rescue" | default on | MEASURED 1.43x fine SNR (rescue); compensation itself neutral at N_eff ~12, placebo -10 %; STREHL_PIXEL_SHIFT_RESIDUAL compensate | sharper lens |
| Measured chroma filter in place of 1 px chroma smoothing | FQP item 3; FI item 3 | built, off by default | MEASURED red fine error 82 % to 12 %, blue 126 % to 20 %; STREHL_CHROMA_FILTER smooth (check-defaults) | second subject with little fine colour |
| Site lift / green-pair lift (zipper fix) | SW7 README "Site lift" | default on | MEASURED native crops indistinguishable on/off; 12-14 % linear mid-band noise rise not visible after restoration; review "holds with caveat" | identity gate without hull (owed) |
| Sharper gather kernel for four-shot | AU row 5; FX9 gather | stopped (sharper kernels ring at glints) | Catmull-Rom loses 15-21 % of B3, only 0-8 % recoverable after restoration; review: 12-16 % not 25 %; branch `fix/gather-kernel` | glint-safe kernel |
| Lanczos-3 resampler | FP; AU merge.md | refuted by measurement | MEASURED detail and noise both x1.11 (linear gain); refused on four-shot stacks (exit 1) | - |
| Remove a resampling grid from output | FQ Q3; FQP §7 | refuted by measurement | MEASURED 0.48 swing per frame on 59 px grid, under 0.03 in merges | - |
| Correct a two-photosite-period member mismatch pattern | FQ Q6; FQP §7 | refuted by measurement | MEASURED 0.02 % of level | - |
| Sub-pixel reconstruction from natural phase spread | FQP item 7; FQ Q7 | refused on evidence | MEASURED geometry good with 10 planes; optics pass 2-7 % beyond grid; "Not now" | sharper lens setting |
| Blend single shot vs four shots | T0 §3; FP scarab | decided by the owner (four-shot is the rig's mode) | MEASURED four-shot detail limit 1.42-1.47x single shot; single-shot noise 1.7-4.5x | - |

## noise

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| A7CR noise profile (gain, read noise, second base ISO 400) | CAL capture 1 #5 | default on | MEASURED gain 0.4040 DN/e-; 3.30 e- below ISO 400, 1.386 e- from 400; witness z^2 0.986-1.002 (default: code profile.rs, unchecked) | gain above ISO 100 (UNVERIFIED) |
| One green model for all four planes (blue over-predicted ~8 %) | CAL capture 1 #4 | proposed, never built? | MEASURED blue apparent gain 0.37-0.38, correlated neighbours (state unconfirmed) | blue-specific model |
| Self-built flat field (sensor response pattern) | FQP item 1; FQ2 R1; FI item 1 | built, off by default | MEASURED green pattern share 0.288 to 0.093 (one group), 0.485 to 0.134 (4-group merge); +125 s; STREHL_SELF_FLAT off | second subject; timings |
| Stored response map from the 32-frame calibration burst | FQ2 R1; FQP §7 | refuted by measurement | MEASURED worse than no correction | - |
| Defect map for four-shot stacks | FQ2 R9; FQP §7 | refused on evidence | MEASURED none >5 %; 17/18/121 sites >2 % of 47.6 M | - |
| Locally adaptive restoration (withhold where no detail) | FQ2 R6; FQP §7 | refuted by measurement | MEASURED noise/error move 1-2 % | - |
| Noise-limited finest band from exposure (AU row 1) | AU row 1 | refuted by measurement | FX9 review: tile-selection artefact | - |
| Noise above model in B2/B3 on high-contrast tiles | AU README open leads | proposed, never built? | MEASURED; misregistration or G1/G2 imbalance (state unconfirmed) | - |

## restoration and sharpening

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Optical restoration (measured diffraction cutoff, root domain, sigma 0.70) | FP "Optical restoration"; "Defaults" | default on | owner decision 2026-11-16 for four-shot with carry; MEASURED carry+restore fine 1.14/1.34/1.19 at noise 0.83/1.06/0.82; later Detail control `safe` (check-defaults) | second subject (owed) |
| Restoration on single-shot stacks | FP "Optical restoration" #1 | built, off by default | MEASURED: single shots cannot measure the lens (fit hits ceiling); needs given cutoffs STREHL_OPTICAL_RESTORE_CUTOFF | stored cutoffs (later lanes) |
| Linear (not root-domain) restoration | FP coin bars "Eye" | refuted by measurement | MEASURED: -259 DN beside a 10,000 DN glint; root-domain does not ring (scarab: identical) | matte-only subjects |
| Crisper target sigma 0.60 | FP coin + scarab | refused on evidence | MEASURED: visible grain on scarab | taste |
| Sharpen the shipped stack with a linear filter (C1) | FP bars | refuted by measurement | MEASURED noise 1.2-1.9x for its signal | - |
| Gather kernel in the restoration's model | FQP item 5; FI item 5 | built, off by default | MEASURED +6.5 % at 0.4 cyc/px, SNR unchanged; cutoff fit had absorbed it; STREHL_OPTICAL_RESTORE_GATHER off | - |
| Measured per-channel transfer in place of nominal wavelengths | FQP item 9; FQ2 R10 | proposed, never built | MEASURED blue 0.78-0.87 of green contrast at 0.14-0.33 cyc/px (model assumes 1.04-1.20); needs neutral-target stack | neutral-target capture under stack light |
| Restoration at depth edges (bead rims) | AU row 9; FX9 edges | refuted by measurement | AU B3 0.70 vs 0.82; FX9: "Row 9 refuted as a restoration loss (halos untested)" | halo test |
| Restoration noise gate | FX9 (from AU row 9) | default on | STREHL_RESTORE_NOISE_GATE on, lambda 1 (check-defaults); +0.7-3.6 % | dim surfaces looking flattened |
| Restore before chroma smoothing | FP "Optical restoration" #5 | default on | MEASURED one-aperture fit residual 0.0013 vs 0.0045 | - |

## colour, tone and the ground

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Ground pure black without a recipe key | AU row 7; FX9 finish | default on | AU MEASURED 13-18 % ground at codes 1-2 (desktop), 63-83 % (engine photo); FX9: STREHL_GROUND_REGION robust; review: mechanism refuted; key takes faint subject light at codes 1-3 | owner's look at x8 crops |
| TPDF dither before 8-bit | AU row 8; FX9 | built, off by default | AU MEASURED banding 11-41 % to 2-7 %; FX9 review "DO NOT FLIP"; STREHL_DITHER off | new evidence |
| Detail-preserving tone shoulder | AU row 10 | proposed, never built? | MEASURED highlight b0 0.29-0.66, shadows 0.63-0.91; shoulder alone 14-21 % (state unconfirmed) | - |
| Fusion's dark lift | FP; FQ Q4 | built, off by default (fusion off) | MEASURED +0.5-0.7 % of bright level everywhere dark, +2.4 % within 6 px | calibrated fusion + shadow reference |

## chromatic effects

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Per-capture lateral-CA refinement (preview pass) | IQ §3c | default on | owner decision 2026-11-03; MEASURED slide-2 fringe 7.3 %/5.4 % to 3.0 %/2.1 %; +18 % time; STREHL_REFINE_CA on | - |
| A7CR lateral profile (red -464, blue +206 ppm) | FP "Lateral colour" | default on | MEASURED fringe 0.739/0.732 of uncorrected; R^2 0.965/0.951 (default: FP record, optics.rs, unchecked) | - |
| Raw-frame CA estimates | IQ §3c | refuted by measurement | MEASURED partial field couples translation and scale | - |
| NCC tile gating in the CA refinement | IQ §3c | refuted by measurement | MEASURED summed error 199 to 188 ppm, opal clearly worse | - |
| Free-form lateral field | FP bars L1 | stopped (not adopted; residue cause unknown) | MEASURED 0.22/0.19 px held out vs 0.35/0.23 | - |
| Per-channel focus offset by frame delay (LoCA) | IQ §3b | refuted by measurement | MEASURED twice: fringe rises (slide-2 red 2.97 % to 10.3 %) | registration well below channel shift |
| Axial colour: red from its own focus frame (registered, coarse only) | FP "Axial colour investigation" | built, off by default | MEASURED 9 % less red fringe, fine detail within 0.3 %; 148 s vs 60 s; STREHL_AXIAL_CA off | a second subject; coarser step |
| Lateral colour by component (green-band share out first) | FQP item 8; FQ2 R7; FI item 8 | built, off by default | MEASURED red fine 1.026 to 0.077 px rms; red mid 0.181 (bar 0.15); STREHL_CA_COMPONENTS off | second subject |
| Per-channel focus in the depth guide | FQP item 6 | proposed, never built | MEASURED red 3-3.5, blue 2-2.5 frames after green; +7 %/+4 % amplitude DERIVED | fusion default |
| Borrow fine detail across channels (joint filter) | FQ Q1; FQP §7 | refuted by measurement | MEASURED 1.00-1.07x | - |
| Blue/short-wavelength exposure for detail | FQ2 R11; FQP §7 | refuted by measurement | MEASURED blue softest at mid frequencies | - |

## defects, dust and specks

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Faint grey discs beside glints | D7 gs4.md | refuted by measurement (as a veil) | MEASURED present in the single frame at the glint's focus, 0.4-0.85 of body, size constant through focus; ARGUED lens halo | - |
| Dark holes/mottle in clipped glare, disc rims | R8 rims.md | default on (glint layer removes rims) | MEASURED: layer's fine-band shortfall is election artefacts; E_exp 0.998-1.79 | - |
| Isolated single-pixel coloured dots in four-shot default | FI "Final renders" | built, off by default (self flat + components remove most) | observation by eye, not measured | - |

## develop

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Tame glints control (compress >2 stops over cell level) | IQ §1c | built, off by default | MEASURED peacock >95 % white 0.133 % to 0.001 %; a slider and "Gems and glints" preset (default: unchecked) | - |
| Lit-subject typical level for glint taming | IQ §1c "Fixed" | default on | MEASURED rutile blades kept (0.970-1.000 of untreated) | - |
| Fade taming by colour; size test by share above knee | IQ §1c | refuted by measurement | MEASURED no fade range or share separates the cases | - |

## export and encoders

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| rav1e with asm, all cores, area tiles (option 1) | AV "Implementation" | default on | MEASURED 729 to 167 s; +0.25 % bytes; PSNR -0.01 dB at q1 | - |
| libaom lossless backend for HDR masters | AV option 2; docs/proposals/2026-12-avif-libaom-backend.md | proposed, never built | MEASURED bit-exact lossless in 1.4 s (one frame) | - |
| HDR export gamut blend (negative BT.2020) | AU row 12; FX9 | default on | AU MEASURED p95 hue 8-11 degrees; STREHL_HDR_GAMUT blend | - |
| Clamp/drop Lanczos-3 export (dark rims) | AU row 12; FX9 | default on | STREHL_LANCZOS_CLAMP on; Mitchell default never clamps | - |

## site delivery

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| (nothing in these sources) | - | - | - | - |

## desktop and UX

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Antialiased/mipmapped zoomed-out view | AU row 12; finish.md #4 | proposed, never built? | MEASURED b0 0.69-0.88, aliasing up to 25 % (state unconfirmed) | - |
| Warm-up slider with trade-off shown | D7 ui.md | default on | owner asked "continuous slider preferred"; Drift 1 to 0.05 px/min | - |
| Checks leave the Stack inspector (X1), "N checks need a look" | N7 desktop.md | default on | VERIFIED by tests; steers owner to failed checks | - |
| Refine-fringing desktop control | IQ §3c | default on | headless setting reads true | - |

## storage and speed where they bound quality

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Ordinary stack parallel prep, session speed-ups | SI items 1-5 | default on | MEASURED pixels identical; "None of these is a photographic quality improvement" | - |
| Calibration's chosen shutter at 2.83x (13 s) makes tiles long | TS E1 | proposed, never built? | DERIVED 62 s/plane, 2.6-5.2 h a tile; longer groups land shots further off | stage + shorter shutter |
| Colour carry + restoration memory | FP "Defaults" | default on | MEASURED peak 22 GB vs 14 GB, extra depth gather ~2 min | - |

## Never built, still about image quality

capture and rig
- FP Next-2 (FP): bare lens with 16-shot pixel shift; 16-shot assembly not written.
- item 11 (FQP): gel to balance light so red/blue use the range.
- R3 (AU): more light on the body at closest focus (+1 to +2 stops).
- whole-animal tiling (TS): deferred; step 0 measured.

exposure and highlights
- M2 (AU): highlight companion on every plane.

alignment and placement
- item 10 v2 (FI): frame refinement on tiles sharp in both frames, spline rate, planted 40 ppm/plane test.
- GA5 follow-up (N7 rig): linear breathing prior 12.64 ppm/unit instead of a cubic track.
- open lead (AU): vertical offset growing with defocus; M1 flat target captured (FX9) but not analysed here.
- R3 (FQ2): alignment magnification step ~8 % short (10 ppm/plane).

fusion and the fold
- IQ §1 not covered: frame-agreement test so fixed-focus bursts average.
- IQ §3: occlusion ordering with an opacity estimate (all three tries failed for lack of it).
- item 4 (FQP): a true finest band in the merge (per-plane weights).
- AU row 4: fix for fold seams on smooth curved surfaces.

four-shot assembly and demosaic
- AU row 5 (FX9 gather): a glint-safe sharper gather kernel (stopped; branch kept).

noise
- CAL #4: blue's own noise model (one green model over-predicts blue ~8 %).
- AU open lead: noise above model in B2/B3 on high-contrast tiles.

restoration and sharpening
- item 9 (FQP): measured per-channel transfer in the restoration (needs neutral-target capture).

colour, tone and the ground
- AU row 10: detail-preserving tone shoulder.

chromatic effects
- item 6 (FQP): per-channel focus offsets inside the depth guide.

export and encoders
- AV option 2: libaom lossless backend.

desktop and UX
- AU row 12: mipmapped zoomed-out view.

## Refuted or refused

- SR: focus-breathing super-resolution. Real-data gain 10-20 % red/blue only with ideal registration, visually indistinguishable from sharpness-selected fusion, lattice texture risk. Rejected 2026-11-01.
- IQ §1 (a)/(b): dominance-only ensemble gate and moment-matched chi-square null; replaced by coherence and measured nulls.
- IQ §1b finer-only evidence: worse in 40/120 synthetic cells.
- IQ §1b/§1e sessions: full ordinary selection made session dark noise and black worse; port kept, off.
- IQ §2 RGB fusion without re-mosaic (single-shot gather): HF chroma 1.48-1.57x on the neutral razor.
- IQ §3 three occlusion rules (consistency gate, depth-ordered prior, streaming rule) and the light-agreement opacity cue: either no change or softened porous hair.
- IQ §3b LoCA frame delay: fringing rises on slide-2 and razor; borrowed frames carry 2-4 px placement error.
- IQ §3c raw-frame CA estimates; NCC tile gating (opal worse).
- IQ §1c colour fade and share test for glint taming.
- SI deep-stack softening: not present on bug-4 at HEAD (ratio 0.986-1.035).
- FP linear restoration: rings below zero at glints (coin). Crisp sigma 0.60: grain (scarab). C1 linear sharpening of shipped stack: noise 1.2-1.9x.
- FP hard-max selection: detail x1.13 at noise x1.85. Lanczos-3: x1.11 both (no information).
- FP axial colour first version: fine detail -5-7 %; fixed by three causes, still off.
- FQ/FQP §7: joint cross-channel filter (1.00-1.07x), two-pixel-period pattern (0.02 %), grid removal (<0.03), gating fusion on election agreement, wider or signed weights, locally adaptive restoration (1-2 %), four-shot defect map, stored burst response map (worse than none), blue-lit exposure (blue softest), stiffer rig (scatter as static).
- FI item 10 frame refinement: harmful under fusion (green 0.814 to 0.783).
- N7 drift A25/A26: time law changes no held-out census.
- N7 rig GA5: every runtime scale track fails the 10 ppm/plane window gate.
- N7 glints E14: glints focus at their surface (+1.16, +0.39 planes, inside null); three subjects refute.
- N7 sentinels: changes no larger than lens scatter; shipped off.
- D7 3.1 focus-creep compensation: 0.05 unit/plane, below lens scatter.
- D7 3.3 storing aperture offsets: gains ~0.2 %.
- D7 GS4 veil subtraction: veil 0-4.6 % of body, gate 10 %.
- SW7 A23/A24 row term: no image metric moves, +35 % wall.
- SW7 gs3c split caps 1-16 (first pass): fine band below 0.98 at every cap; later frame-anchored gate (R8 rims) passed split cap 4.
- AU merge.md noise gate 0.5: +0.03-0.04 scarab only, 13-40 % more ground noise.
- AU rows 1, 2, 9 (FX9 review): exposure size a tile-selection artefact; fold loss ~1.00 against RAW reference; depth-edge restoration loss refuted.
- FX9 placement and gather lanes stopped under their stop rules (0.5 % of B2; sharper kernels ring at glints). Dither not flipped.

## Measured facts

Camera and sensor (A7CR)
- Read noise 1.33 DN at ISO 100 (3.30 e-), dual conversion gain switches at ISO 400 (2.22 DN), ISO 50 is a pull of 100. CAL dark campaign, MEASURED.
- Gain 0.4040 DN/e- at ISO 100, full well ~36,750 e- (14,848 DN headroom); response compresses above ~9,500 DN. CAL capture 1, MEASURED.
- Black 512.2-512.4 DN, drift +-0.2 DN; row noise 0.17 DN, column 0.10 DN; per-site noise heavy-tailed (pooled 1.33 vs median 1.14 DN). CAL, MEASURED.
- Dark current negligible at 1/8-2.5 s ISO 100. Four-shot darks equal single-shot. Crop margins are light-sensitive photosites. CAL, MEASURED.
- Blue is processed in camera: apparent gain 0.37-0.38, correlated with neighbours. CAL #4, MEASURED.
- Sensor fixed pattern 0.30/0.35/0.40 % of level (R/G/B); 25-29 % of one group's 0.08-0.30 cyc/px green power, 49 % after a four-group merge; day-old flat predicts it at r 0.95-0.97. FQ Q2, MEASURED.
- No photosite >5 % off in response; 17/18/121 >2 %. FQ2 R9, MEASURED.
- Pixel-shift table (0,0),(0,-1),(1,-1),(1,0); members agree in exposure +-0.5 %; member misregistration 0.046-0.127 photosite static; x offset ~-0.05 and rotation ~1e-5 rad repeat (mechanism). CAL capture 2, MEASURED.
- Camera shoots electronically (ShutterCount stays 2). D7 README, MEASURED.

Lens and optics (FE 100 mm GM + 2x TC)
- N_eff 13.1 (coin, f/5.6 marked) from three channel cutoffs; scarab 11.1-11.8; joint fit green cutoff 0.616 cyc/px on scarab four-shot. FP, MEASURED (absolute N_eff inherits assumed wavelengths).
- f/8 butterfly measured own cutoff green 0.632 cyc/px, sigma 0.67 px; close-up tile (2.85x, f/8) green cutoff 0.452. N7 rig; T0. MEASURED.
- Lateral CA: red -464 / blue +206 ppm on the stacker's renders; at own focus red -800/-599, blue +259/+168 (coin/scarab). FP, MEASURED.
- Axial CA: red 5.3-5.5 planes (42 units) from green, blue 1.45-2.1 (coin, step 8); scarab red 3.2-4, blue 2.0-2.5; red keeps 93 %, blue 96 % of amplitude at green's focus. FP, FQ2 R4, MEASURED.
- Red/blue fine displacement depends on scale: coarse red -539 ppm, fine -16 ppm; green-band light leaks into red (0.22) and blue (0.15-0.19) at the same site. FQ2 R7, MEASURED.
- Blue contrast 0.78-0.87 of green at 0.14-0.33 cyc/px (neutral slide). FQ2 R10, MEASURED.
- Breathing linear 12.64 ppm/focus unit (101 ppm per 8-unit plane), lens move-to-move scatter ~2 units / +-20 ppm. N7 rig GA5, sentinels, MEASURED.
- Image rotates 1.34 mrad through the coin stack (0.38 mrad scarab); highlights walk with defocus (0.12 px/plane fixed field). FP, MEASURED.
- Coherent transfer: plane 2 from focus 0.93-0.97, 4 planes 0.81, 6 planes 0.54-0.60 (finest band). Focus curve sigma 5.1/6.1/7.6 planes; stack oversamples focus ~10x. FP, MEASURED.
- Perfect lens passes 2.8 % of B3 power at f/5.6, 0.1 % at f/8; f/8 butterfly signal ends near 0.44 cyc/px. AU row 11, DERIVED/MEASURED.
- Aperture focus offsets vs f/5.6: f/6.3 -5.5, f/7.1 -7.5, f/8 -11.5, f/11 -13.6 units. N7 capture §5.2, MEASURED (scarab).

Rig, sway, drift, heat
- Walking in adjacent rooms breaks pixel shift (2/6 groups pass); tapping the table does not (4/4). CAL capture 2 #7, MEASURED.
- Member positions scatter 0.05-0.08 px/axis about a 0.05 px mechanism offset; members drift a few tenths of a photosite over a ~35 s group. FQ2 R8; FP group rescue, MEASURED.
- Sway between members: butterfly 7 % of B3, closest focus 12 % (22 % worst quarter), life-size weevil 1 %. AU capture.md, MEASURED. FX9 rig (later): 1/8-1 s at f/8 nothing lost to sway, MEASURED.
- Warm-up walk: capturing |walk| -8.36 + 9.66 exp(-t/6.3 min) px down; idle -4.97 + 8.33 exp(-t/1.96 min); combined law 10.4 exp(-t/6.7 min). N7 rig/capture, MEASURED.
- Focus creep +13.1 (capturing) / +14.4 (idle) units in 40 min, not settled; 0.15 units/min at 41-60 min on. N7 rig, MEASURED.
- Scale drift +69 ppm (capturing, flat from 19 min) / +106 ppm (idle, still rising) at 40 min. N7 rig, MEASURED.
- Hot-site dark level rises x2.65-2.9 over 40 min (~5 K, ARGUED). Camera plug 3.9 W idle, 4.2 W capturing. N7 rig, MEASURED.
- Light drifts 0.3-1.2 % frame to frame (continuous room light). CAL capture 1 #2, MEASURED.
- Inter-frame residual after alignment 0.18 px between neighbours (coin); scarab frames 1 plane apart 0.13 px rms, 8 apart 0.4-1.1 px. FP; FQ2 R3, MEASURED.
- Adjacent-plane placement residual 0.11/0.42/0.21 px rms (butterfly/scarab/weevil). AU row 3, MEASURED.

Exposure and subjects
- Scarab green 99.999th percentile 9,360-9,390 DN (top of linear range); red/blue 32 %/27 % of range. FQ2 R2, MEASURED.
- Body 6-8 stops under the clip (AU row 1) was a tile-selection artefact per FX9 review. AU vs FX9.
- Short highlight frames do not clip (scarab 1/30 s max 7,212 DN; butterfly 1/200 s max 7,159), long frames clip on most planes. N7 glints, MEASURED.
- Calibration chose 5 s at ~1x on the weevil (13 s DERIVED at 2.83x). TS E1, MEASURED/DERIVED.
- Close-up scale 2.85-2.90x the life-size picture; detail 2.10x/1.95x finer (1.6-1.85x at equal light); four-shot detail limit 1.42-1.47x single shot; single-shot noise 1.7-4.5x. T0 + review, MEASURED.
- Close-tile whole-depth tile ~236 planes, 59 GB, 70 min. T0, DERIVED.

Pipeline measurements that bound quality
- Shipped merge loses nothing against the frames it is given (0.98-1.01 fine detail, 0.67-0.69 noise vs best single frame). FP merge diagnosis, MEASURED.
- Shipped gather's CFA round trip discards measured colour: four-shot prototype green 1.67 to 1.45, red 1.66 to 1.37 through it. FP, MEASURED (fixed by colour carry).
- Election participation ratio 6.9 frames textured, 5.6 smooth; 7-frame window keeps 0.90 amplitude. FQ2 R4, MEASURED.
- Election inflates elected planes: native green sites +10 % noise, +3 % shared power; merges share a floor beyond cutoff (~0.15 % of level). FQ side findings, MEASURED/ARGUED.
- Catmull-Rom gather mean loss 0.89/0.82/0.74 at 0.30/0.35/0.40 cyc/px; 15-21 % of B3 before restoration. FQ Q3; FX9 gather, MEASURED/DERIVED.
- Encoding (8-bit, 10-bit PQ, AV1 q100) costs under 0.1 % of finest-band energy. AU finish, MEASURED.
- 8-bit view: 11-41 % of smooth pixels on 8 px treads; HDR at most 5 %. AU finish, MEASURED.
- Fusion SNR gain 2.8x at 0.15 cyc/px falls to 1.0x at 0.47. FQ Q5, MEASURED.
- Half-stack instrument counts sensor pattern, election-made detail and channel-copied content as signal. FQ side 1; FQP §8.
- The engine refuses a single-shot capture with highlight groups ("the in-focus solve is singular"). T0 §3, MEASURED (one render; night 7 arms the same).

## Owner decisions and taste

- 2026-11-02: "try way harder to find image quality improvements ... think way outside the box"; standing rule "always ensure improvement and no regression". IQ header.
- 2026-11-01: super-resolution "integrate only if it is proven better". SR.
- 2026-11-03: per-capture CA refinement default on, with a desktop control. IQ §3c.
- 2026-11-04: multi-stack sessions "are not ready, and should not grow the executable" (behind a feature). IQ §5.
- 2026-11-16: colour carry and optical restoration on by default for four-shot stacks, "to be measured on a second subject later". FP "Defaults".
- 2026-11-16: "implement the ones you can without extra captures needed from me". FI.
- 2026-12-07 night: "default on once optimized if the increase is within a reasonable amount (5-15% increase, aim for lower ... more requires my sign off)"; warm-up "fine if needed", sentinels "default on if results show it's worth it". N7 README.
- 2026-12-07 day: "warm-up should be configurable with the tradeoff (information) shown ... continuous slider preferred"; "f/8 looks good as the default"; calibration should "auto select correctly"; 3.2 "no -- nothing that cossts shutter wear. it sounds like the live preview is sufficient"; 3.1/3.3/3.4 "if it's worth it and gives an image quality improvement, yes". D7 README.
- 2026-12-07: software round "sounds like a plan. go for it." SW7.
- 2026-12-08: audit "yes. deep analysis into this." AU.
- 2026-12-09: "work through fixes to the issues you found, as you proposed." FX9.
- Whole-animal tiling "waits, as the owner proposed". TS review verdict.
- Taste (N7 desktop): square, ruled rows; plane-region hover, region popover and bar-chart filmstrip kept; black ground; smoothness measured before and after.

## Contradictions

- Registry note on STREHL_FUSION says restoration "is not ported yet"; FP (2026-11-15) ported it and it is default for four-shot. Registry note is stale (record later).
- check-defaults says STREHL_PIXEL_SHIFT off; the desktop sets `remosaic` for four-shot captures (jobs.rs:1111), so carry and restoration are on in practice for the owner.
- FP coin table (2026-11-14) "restored ~2x signal at 0.15-0.28 noise" vs FP scarab section (2026-11-15): baseline paired two captures, inflating S0 noise ~3x; fairer reading ~1.8x at 0.5-0.8 noise. Later section corrects the earlier.
- FQ Q1 (round 1, 2026-11-16) "not displacement between channels" vs FQ2 (round 2, same day): fine red sits 1 px from green; round 2 corrects round 1.
- Lateral CA: product instrument and `lateral-profile.py` disagree on red's radial residual (+29 vs -145 ppm, 0.1-0.2 px at the corner). FP, unresolved.
- Warm-up: N7 capture (2026-12-07) uses the capturing law (13.7 min); SW7 review (2026-12-07 pm) says wait by the idle law (~7 min); FX9 rig (2026-12-09) found warm-up did not settle in 35 min at closest focus.
- Sway: AU (2026-12-08) 1 s groups keep 0.53 of B3 vs 1/4 s at closest focus; FX9 rig (2026-12-09) at f/8 from 1/8 s to 1 s nothing lost to sway. Later reading differs in aperture and subject.
- Aperture: AU row 11 (DERIVED) says f/8 trades B3 (0.1 % vs 2.8 % passed); measured comparisons (N7, D7, FX9) all favour f/8 over f/5.6. Calibration compare reads x1.21 where direct sweeps read x1.37 (D7).
- Gather kernel loss: AU merge (2026-12-08) "about a quarter of B3"; FX9 review "12-16 % not 25 %"; FX9 gather lane 15-21 % before restoration.
- AU rows 1 and 2 (2026-12-08) vs FX9 review (2026-12-09): both refuted. Row 7 confirmed but its mechanism refuted.
- Glint layer: on (N7, 2026-12-07 night) -> off after SW7 review (pasted ghosts) -> gs3b off -> on with split cap 4 (R8, 2026-12-08). Registry today: on.
- Deep-stack softening: SYNTHESIS facts 1789/1790/1794 (earlier builds) vs SI (2026-11-02): not present on bug-4.
- Super-resolution (SR, 2026-11-01) named sensor-shift multi-shot as what would reopen it; FQP item 7 (2026-11-16) re-examined with four-shot geometry and still said "not now".
- T0 positive control could not reproduce the 1.96 close-tile ratio of 2026-11-23 (reads 1.64-1.80).
- Interaction: depth-guided fusion is described CPU-only and hazing dark legs (N7 glints), while FI calibrated fusion removes most haze; neither is default.

## Thin ground

- site delivery: nothing in these sources.
- develop: only glint taming (IQ §1c) and the audit's tone shoulder row; no colour-grading or white-balance work here.
- defects, dust and specks: only response outliers, hot sites in darks, glint discs and election holes; no dust work in these sources.
- export and encoders: AVIF speed (quality-neutral) and the audit's HDR gamut and Lanczos rows only.
- desktop and UX: only items touching quality indirectly (warm-up slider, checks, zoomed-out view).
- noise per colour: blue's in-camera processing is measured but no model change was proposed.
- Second subject for the 2026-11-16 four-shot defaults (carry, restoration) and for items 1, 2, 3, 8 is owed in every record read; none of these sources holds it.
