# Known ground mined from survey 1 (2026-11-28)

Source: `docs/proposals/2026-11-improvement-opportunities.md` (S1), about 250 items (Q engine, N camera,
R rig, W workflow, H host, U desktop, O outputs, P performance, S setup, T process). Only items that touch
image quality, or bound it, are listed. Repository read at `C:\strehl-scratch\impl\wt\qh-ground`.

Abbreviations. S1 = the survey (section numbers as "S1 3.7"). S2 = `docs/proposals/2026-12-improvement-opportunities-2.md`.
ST = `experiments/improvement-opportunities-2026-12-05/reviews/status-of-november-items.md` (row-by-row status of
S1 as of 2026-12-05). IL = `experiments/improvements-impl-2026-11-28/README.md` (S1 built 2026-11-28..30).
SP = `docs/proposals/2026-12-specular-subject-quality-plan.md`. FR = `docs/proposals/2026-12-image-quality-frontier.md`
(FR 14.5 = item states 2026-12-13..16). FI = `experiments/frontier-impl-2026-12-10/`. FX = `experiments/fixes-2026-12-09/`.
N7 = `experiments/night-2026-12-07/`. DC7 = `experiments/decisions-2026-12-07/`. cd = check-defaults registry
(`registry.md`). Desktop renders set some switches themselves (`crates/strehl-ui/src/jobs.rs`); where that
matters it is said. Survey-2 and frontier ids (E14, C1, P4, F2...) are their own, not S1's.

## Capture and rig

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Proof picture: one f/22 frame after calibration | S1 N1 | default on | button + `proof_picture`; rig-VERIFIED f/22 30 s, camera restored (IL 4th batch) (default: record IL) | n/a |
| Guide frames before and after a capture | S1 N1-N7, H24 | built, off by default | plan option "Guide frames before and after", rig-VERIFIED (IL 6th batch; guide-frames-2026-11-29) (default: unchecked) | a consumer that gains from them (N3, N5, N6) |
| Subject outline and depth prior from one guide frame | S1 N2 | proposed, never built | ST: no change | outline failures (SP GT1 found outlines are not mattes) |
| Aperture as a plan variable | S1 N9 | default on | calibration works at f/8 and compares f/5.6, f/11 on the subject; rig chose f/8 (f/8 1.37x f/5.6 fine detail), +52.5 s a calibration (DC7 README "aperture") (default: record DC7) | a lens or magnification where f/8 loses |
| Sixteen-shot pixel shift | S1 N10, H25 | refused on evidence | close focus: optics end at 0.38 c/px at f/8, under four-shot Nyquist 0.5, DERIVED (FR 9.2); host selects 16 and refuses the capture (ST) | bare lens (no 2x converter) or a cutoff above 0.5 c/px |
| Lucky members (extra members, keep the best) | S1 N12, R13 | refuted by measurement | retaking the better of two whole groups recovers 0.10/0.03 of the loss, as a random pick does, MEASURED (FR 14.6 row 47, frame-blur.md) | flash or short exposures where members differ by blur |
| Flash-lit pixel-shift groups | S1 R1, H27, H40 | deferred by the owner | "the flash decision stays with the owner's earlier research" (FR 10); nothing bought; H27 not built (ST) | owner buys a head; test one slide plane flash vs lamp |
| Light pulse as a global shutter; measure readout | S1 R2 | proposed, never built | ST: no record | flash or LED arrives |
| More continuous light (COB) | S1 R3 | deferred by the owner | S1 14.1 waits on owner; FX exposure: "at closest focus light, not time, is the lever" (DERIVED) | owner buys light |
| Per-frame light meter (photodiode or patch) | S1 R4 | proposed, never built | ST; FR C5 lamp check built off; FR P1 one level per plane prototyped, not merged | lamp wander shown in a picture |
| Switched polarisation banks; glare control | S1 R5 | proposed, never built | ST; SP GL2 by-hand test not run | a polariser test by hand |
| Cross-polarised group as highlight tier | S1 R6 | proposed, never built | ST | R5 hardware |
| Direction channels, several lamps, one depth index | S1 R7 | proposed, never built | ST | R1 or R3 first (capture time multiplies) |
| Wing mode: transmitted/dark-field channel | S1 R8 | proposed, never built | ST | owner shoots wings again |
| UV-induced fluorescence channel | S1 R9 | proposed, never built | ST | n/a |
| Diffusion dome | S1 R10 | proposed, never built | SP GL1 by-hand test named, not run; S2 4.1 calls it "the cheapest untested lever" | one comparison plane |
| Rigid frame (v3) | S1 R11 | decided by the owner | "Parts for the frame are ordered" (S2 4.1) | frame arrives: burst + V/H detail ratio acceptance |
| Find the sway source before building | S1 R12 | stopped (source found: the furnace; cure is the heating hold FR C8) | furnace blurs about a tenth of mid-band signal, MEASURED (FR 8.1); SteadyShot unreadable (ST); fan no sign (FR row 58) | stand still soft with furnace held |
| Measured settle gate before exposing | S1 R13 | proposed, never built? | settle is a fixed 900 s hold (FR row 46); nearest: FR C3 stillness probe built off (`plan.stillness_probe`) (state unconfirmed) | faster live view (H6) |
| Phase-gated exposure at oscillation turn | S1 R13 | proposed, never built | ST | a phase estimate from live view |
| Stillness log across captures | S1 R13 | default on | rig log (S2 X17, N7 desktop.md) and smear report `STREHL_FOLLOW_SMEAR` auto (cd) | n/a |
| XY stage for tiles | S1 R14 | deferred by the owner | tiling parked until the XY stage (2026-12-17; tiled-step0-2026-12-17) | stage bought |
| Stage metrology by image; rotation axis | S1 R15, R16 | proposed, never built | ST | new axis hardware |
| Find the subject by looking, not memory | S1 W1, W13 | default on | rig-checked: found wing at 56,895-59,791 from stale marks (IL W1, W13) | n/a |
| Stale marks refused at Start | S1 W2, H9 | default on | Start blocked when marks miss measured subject (IL W2); no look at Start (ST H9 partly) | a stale plan shot again |
| Tilt advice (level the subject) | S1 W6 | proposed, never built | ST: no change | n/a |
| Draft stack before the real one | S1 W7 | proposed, never built | ST | n/a |
| Effort where the picture is (per-position treatment) | S1 W8 | proposed, never built | ST; nearest FR C2 measured step built, offered off (FR 14.5) | n/a |
| Remember the staging; staleness causes | S1 W9, W12 | proposed, never built | ST: two of seven causes | n/a |
| Self-stopping capture, coverage advice | S1 W14 | proposed, never built | ST | n/a |
| Live view event pump with timestamps (RAW-vs-live focus offset) | S1 H6 | proposed, never built | ST: 120/160/200 ms loops remain | focus offset trouble |
| Controller owns ISO, shutter, aperture, shot count | S1 H16 | default on (in part) | base shutter restored on every exit; four-shot restored (IL C5, W3); intent not re-applied at connect (ST) | a capture at wrong settings |
| Aperture command over tether | S1 H24 | default on | f/8, f/5.6 read back; f/12 refused (IL 3rd batch) | n/a |
| Pixel-shift interval longer than shortest | S1 H26 | refuted by measurement | 3 s: 0/24 vs 0/24 passed, 64 % slower (IL 4th batch) | n/a |
| In-camera focus bracket as scout pass | S1 H28 | proposed, never built | ST | n/a |
| Read SteadyShot, shutter type, white balance, serial | S1 H29 | default on (in part) | lens name and firmware in every status (IL 4th, H29); no property found for SteadyShot or shutter type; white balance and serial not done (ST) | a property found |
| Warm-up by measurement, not a constant | S1 H34 | default on | camera warm-up rule 0.2 px/min on (N7 README); slider (DC7); cause is camera heat, not lamp (S2 3.1) | n/a |
| Keep the light warm between captures | S1 H35 | decided by the owner | lamp-on session mode "not built ... a user can switch Manage power off" (FR 10 item 1) | n/a |
| Pi 40-pin outputs for flash, LEDs, polarisers | S1 H37 | proposed, never built | ST; holds use plugs/commands (FR C8) | hardware of R1, R5, R7 |
| Optics identity on every store (lens, converter, aperture) | S1 S3, H29 | default on (in part) | Pi stores keyed by lens name; desktop lens memory and cutoff store unkeyed (ST S3) | second lens or converter off |

## Exposure and highlights

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Expose the body properly, let the short group hold glints | S1 Q39, W5 | built, off by default | "Body first" advice + switch off (FX exposure.md); C1 `plan.exposure` off (FR 14.5); FX: calibration already exposes for the body since 2026-11-27 | a validated hand-over with body clipped (FX e1m1) |
| Three exposure tiers (middle rung) | S1 N13 | default on | `STREHL_HIGHLIGHT_LADDER` on (cd); captured 2026-12-06 on the scarab 1/15 + 1/125 s (S2 4.1) | n/a |
| Long tier for the body | S1 N14 | proposed, never built | "roughly three times the capture time, not without the owner's choice" (ST N14) | owner accepts the time |
| Ladder chosen from the survey histogram | S1 N15 | default on | advice `ladder` and desktop histogram built (ST; exposure-ladder-2026-12-04) (default: record) | n/a |
| React when a short group still pins | S1 N16 | default on | `highlight.react` on where host takes it (ST); release rule shared with retakes (FI capture-fixes.md); rig run not recorded | n/a |
| Per-body table of measured shutter ratios | S1 N17 | proposed, never built | ST; ratio measured per pair | ratio fit refused often |
| Second gain stage / second base ISO | S1 N18, S6 | refuted by measurement | low-noise gain starts at ISO 400 not 320; ISO only helps tones under ~50 e- when shutter capped, MEASURED/DERIVED (FR 9.1; frontier-2026-12-10/exposure.md) | capped shutter (flash, sway) |
| Glint census from a guide frame | S1 N7 | proposed, never built | ST | n/a |
| Pinned samples censored in the energy | S1 Q19 | default on (in part) | GH1: with highlight groups every plane fused, pins replaced before election (`STREHL_HIGHLIGHT_SHIFT` fallback, cd); censoring itself not built (ST) | stacks without highlight groups |
| Glint-aware focus (brightest in short group) | S1 Q20 | proposed, never built | ST; aim taken by S2 E14 glint layer, `STREHL_GLINT_LAYER` on (cd) | n/a (superseded) |
| White level from the measured clip (16,383 vs 15,360) | S1 S2 | proposed, never built | waits on Setup decision 3 (S1 14.1; ST "owner decision pending") | owner answers decision 3 |

## Alignment and placement

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Surface the alignment error (4 px usable line) | S1 Q2, U23 | default on | Checks "Alignment" row (IL Q29, Q2) | n/a |
| Constrain rotation (zero, linear, drift) | S1 Q2 | built, off by default | dragonfly held-out 6.52 free, 7.10 zero, 6.21 linear; V-rotation is in pair data, MEASURED (IL; q2-rotation-2026-11-28); `STREHL_ALIGN_ROTATION` free (cd) | placement gain where the merge consumes it |
| Score placement per frame where merge consumes it | S1 Q6 | built, off by default | in-focus tiles read only 0.01-0.22 of a true shift (reference moves) (IL; q6-placement); `STREHL_PLACEMENT_CHECK` off (cd) | a leave-one-out reference |
| Weight registration by where pairs are sharp | S1 Q7 | default on | SP GA, `STREHL_ALIGN_TILES` infocus (cd); census 0.29 vs 0.45 px scarab (SP) | n/a |
| Gradient sub-pixel refinement (Lucas-Kanade) | S1 Q8 | default on | inside GA, weighted LK per 192 px tile (ST); ordinary solve unchanged | n/a |
| Magnification step 8 % short | S1 Q9 | default on (in part) | GA refits scale, degree-3 model (`STREHL_ALIGN_SCALE` auto, cd); GA5 breathing sweep "fails its gate" (N7 README) | an independent magnification truth |
| Smoothness against commanded focus positions | S1 Q10 | default on | inside GA's solve (ST); remembered prior (S4) not built | n/a |
| Align on all four members' green | S1 Q11 | proposed, never built | SP plan GA1: "a later step" (ST) | n/a |
| Journal tile residuals; look for non-similarity term | S1 Q12 | proposed, never built | ST; q2-rotation "Left open" asks the same | n/a |
| Refused frames leave a silent focus gap | S1 Q13 | proposed, never built | ST; X15 offers "Shoot these planes again" (N7 desktop.md) | n/a |
| Guide frames as alignment anchor | S1 N3 | built, off by default | cross-sweep 2.95 to 1.84 px but long-span holdout 3.63 to 5.35 px; crops unchanged, MEASURED (IL 6th; n3-guide-align); `STREHL_GUIDE_ALIGN` off (cd) | the engine's estimator with sharp-tile weights, several guide frames |

## Fusion and the fold

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Lower the noise gate for assembled planes | S1 Q1 | refuted by measurement | halving floor: ground noise x1.13-1.85, shared signal -5 to -8 %, MEASURED (S1 3.9) | per-plane-kind gate via T2 harness (Q24) |
| Per-plane-kind noise (single-shot vs assembled) | S1 Q1, Q26 | built, off by default | `STREHL_DEMOTED_NOISE` off (cd); ground 0.22-0.27x but -10 to -35 % S/N on own tiles (IL 5th) | owner decision; mostly moot after N11 |
| Average sub-gate coefficients only near local depth | S1 Q14 | proposed, never built | ST; SP GS2 would do it (gates failed); FR F2 matched fusion "stopped: not now" (FR 14.5) | a depth prior that passes gates |
| Elect on full-resolution green | S1 Q15 | proposed, never built | ST: no change | n/a |
| Clamp and report per pixel, not per plane | S1 Q16 | proposed, never built | `clamped_fraction` no caller (ST); SP GS2 bullet unbuilt; overshoot hidden by clamp (SP 1.4) | colour shifts traced to the clamp |
| Depth prior on the election | S1 Q17 | built, off by default | `STREHL_FUSION=prior|surface`, gates failed (elytra p99 3.44 vs 4.0; haze; wing flat noise +3-28 %) (ST; SP) | a depth map that handles two layers |
| Occlusion and see-through ghosting | S1 Q18 | refused on evidence | FR F4: defect real but not visible at native scale; needs F1 (FR 14.6 row 42) | a visible case at native scale |
| Calibrated depth-guided fusion | S1 Q22 | built, off by default | `STREHL_FUSION` off (cd); `depth` "not to build as it stands" (FR 9.2) | F1/F2 done correctly |
| Use the subject outline in the merge | S1 Q23 | proposed, never built | premise weakened: outlines are not mattes (SP GT1 correction) | a real matte |
| Re-commission gate 2.0 and exponent ladder on four-shot | S1 Q24 | proposed, never built | harness exists (T2), no run (ST) | n/a |
| Multi-channel election energy | S1 Q25 | proposed, never built | ST; related "each colour's own election" refuted (FR 9.2: 1.8-2.7x B3 noise) | n/a |
| Per-plane flux gain | S1 Q21 | proposed, never built | FR P1 prototyped on both folds, not merged (FR 14.5); lamp wander's effect tiny, MEASURED (FR 9.1) | flash (R1) or F2 |
| Coarse bands from guide frames (low-frequency truth) | S1 N4 | refuted by measurement | no less glow (140/70/49/36 vs 141/71/50/36 DN), haze on small bright features at f/22 (IL 6th; n4-guide-tone); `STREHL_GUIDE_TONE` off (cd) | f/11-f/16 guide sweep, base band alone |
| Opacity cue for occlusion from guide frame | S1 N5 | proposed, never built | ST | n/a |
| Stopped-down guide stack | S1 N8 | proposed, never built | ST; S2 V5 says stopped-down frames need a focus offset | N3-N5 shown first |
| Two-layer output for membranes | S1 O5 | proposed, never built | ST; FR F1/F2 two-layer solve stopped | n/a |

## Four-shot assembly and demosaic

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Demotion all-or-nothing: fold all members | S1 Q26 | default on | via N11 `refused` (cd `STREHL_PIXEL_SHIFT_ASSEMBLY`); first steps `STREHL_DEMOTED_MEMBERS` off (cd), N11 better (IL 6th) | n/a |
| Assemble groups with a whole-photosite slip | S1 Q27 | default on | N11 rebuilds them; capture no longer retakes them (ST) | n/a |
| Per-member residual by colour sub-lattice | S1 Q28 | built, off by default | `measured` (every group) no gain on a clean stack, not offered (ST); FR P4 exact assembly `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` off (FR 14.5); windows-first gate on (`STREHL_PIXEL_SHIFT_OFFSETS`, cd) | a change to the restoration (FR 11 item 2) |
| Count the four-shot yield | S1 Q29 | default on | Checks "Four-shot planes" (IL) | n/a |
| One assembly on measured positions for any burst | S1 N11 | default on | `refused` default since 2026-11-29; s29 S/N 2.16-2.59 to 3.29-3.61, ground noise halved, MEASURED (IL 6th, 7th) | n/a |
| Bare `strehl stack` on a four-shot folder warns | S1 Q42 | default on | prints "pixel shift : NOT ASSEMBLED" (IL 2nd) | n/a |

## Noise

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Sensor fixed pattern as a stored per-body flat | S1 Q31 | built, off by default | `STREHL_SELF_FLAT` off (cd); not with N11 (ST); FR P5 not started, "does nothing to today's pictures" (FR row 49) | dark-tone grain after F2 |
| Per-pixel variance map; noise-aware finishing | S1 Q45 | proposed, never built | ST; FR D7 noise map not started; D9 learned denoiser not to build (FR 9.2) | dark-tone grain a complaint |
| Photon-transfer from the witness as runtime profile check | S1 S1 | proposed, never built | witness bins "for reports only" (ST S1) | an unprofiled body |

## Restoration and sharpening

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Restoration fallback visible, not silent | S1 Q5 | default on | Checks row; `STREHL_RESTORE_SAY_WHY` on (cd) | n/a |
| Feasibility from preview's depth tap, no second fold | S1 Q5, P5 | proposed, never built | ST P5 | n/a |
| Lens response measured once per lens by focus position | S1 Q35 | default on (in part) | short stacks restored on a screened stored fit, `STREHL_RESTORE_STORED_WHEN_SHORT` on (cd); per-lens ladder FR R1/R2 not done (FR 14.5) | transfer ladder session (FR 10) |
| Restoration strength spatially modulated (not on flat ground) | S1 Q36 | default on | via `STREHL_RESTORE_NOISE_GATE` on: ground B1-B3 power 1.375/1.612/1.928 to 1.009/1.009/1.002 (FX edges.md 3); blend-map form not built | n/a |
| Per-channel targets; delivered-gain search | S1 Q37 | proposed, never built | ST; FR R3 aperture target parked: owner "i prefer today's in both crops" (FR row 43) | owner's eye on new crops |
| Measured per-channel transfer (blue 0.78-0.87 of green) | S1 Q38 | proposed, never built | ST; FR R2 ladder not started | neutral slide under stack lights |

## Colour, tone and the ground

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Camera-native master, matrix as metadata; rebuild a lone pinned channel | S1 Q43 | proposed, never built | ST; wide-gamut P3/Rec.2020 developing built (SP GT3) | n/a |
| Target-derived matrix and white for the studio light | S1 Q44 | built, off by default | `STREHL_COLOUR_MATRIX` daylight (cd); "a colour target decides"; FR D8 chart frame accepted, not done (FR 14.5) | the chart frame |
| Place the body, compress above (tone) | S1 Q47 | decided by the owner | "Q47 never default and ground must be pure black" (IL 3rd session; cd `STREHL_TONE_BODY` off); FR D2 Body control not built | owner raises Exposure by hand on most subjects (FR 10 item 4) |
| Backdrop to a clean black ground | S1 U37 | default on | `STREHL_TONE_GROUND` key, `STREHL_GROUND_REGION` robust (cd); white/grey/gradient grounds not built | n/a |
| Tone and colour tools for iridescence (curve, HSL) | S1 U34 | proposed, never built? | ST: no develop commit by 12-05; Glints control and gamut knee built (SP GT2, GT3) (state unconfirmed after 12-05) | n/a |

## Chromatic effects

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Lateral-colour preview folds a quarter of the planes | S1 Q3 | proposed, never built | byte-stability choice, waits for harness (IL 2nd) | thin preview failing its tile minimum |
| Colour by component; measured chroma filter | S1 Q30 | built, off by default | `STREHL_CA_COMPONENTS` off, `STREHL_CHROMA_FILTER` smooth (cd); default already within 0.032/0.027 px R/B on dragonfly, switch worse at corners (IL 4th) | a stack where the default misses |
| Axial colour (red 3-3.5 planes after green) | S1 Q32 | stopped (parked: gain "at the edge of what can be seen", three acceptance lines fail) | FR F3 `STREHL_COLOUR_FOCUS` off on branch (FR row 41); `STREHL_AXIAL_CA` off (cd) | neutral subjects at closest focus |

## Defects, dust and specks

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Specks, mesh, blotches at glints | S1 Q4 | default on (in part) | dark rings: GR1 `STREHL_RESTORE_GLINTS` carry (cd); zipper: `STREHL_SITE_LIFT`, `STREHL_GREEN_PAIR_LIFT` on (cd); mesh bisect GR3 not run (SP) | mesh seen again |
| Dust route on four-shot stacks (stack-derived map) | S1 Q33 | proposed, never built | ST; by-hand dust tool in Develop on (FR 14.5, spot-tool.md); P2 automatic islands parked | n/a |
| Green pair as per-site outlier test | S1 Q34 | stopped (parked: specks 11 to 7 on the scarab, too small for review and timings) | FR P2 `STREHL_SITE_HITS=reject` off, not merged (FR row 39) | F2 or owner lifts show trails |
| Dust frame from guide frames | S1 N6 | proposed, never built | ST | n/a |
| Dust lens on the proof plane | S1 U20 | proposed, never built | ST | n/a |
| Find dust automatically in Develop | S1 U36 | default on (in part) | click-to-black on keyed ground, by hand (FR row 45); automatic proposal not built | n/a |

## Develop

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Per-channel histogram, RAW-referred clipping view | S1 U32 | proposed, never built? | ST; X15 "Clipping" row per region (N7 desktop.md) (state unconfirmed) | n/a |
| Detail by size equaliser; NR from variance map | S1 U33 | proposed, never built | ST | Q45 |
| Depth-aware retouch from the depth map | S1 U35 | proposed, never built | ST; depth map now written by desktop renders (N7) | n/a |

## Export and encoders

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Dither on 8-bit export | S1 Q46 | built, off by default | `STREHL_DITHER` off, review "DO NOT FLIP", "NOT a candidate" (FX README; cd); FR 9.2 not proposed | banding seen on a smooth ground |
| Depth map as an output | S1 O1 | default on | desktop sets `STREHL_DEPTH_MAP=on` (code jobs.rs:1068; N7 desktop.md); engine default off (cd); FR F1 depth product stopped | n/a |
| Calibrated metric depth, relief export | S1 O2 | proposed, never built | ST; S2 D1 re-proposes | n/a |
| Stereo, anaglyph, rocking views | S1 O3 | proposed, never built | ST | n/a |
| Focus-through clips | S1 O4 | proposed, never built | ST | n/a |
| HDR stills that travel (gain map) | S1 O7 | default on | AVIF gain map `STREHL_GAIN_MAP` on since 2026-12-16 (cd; FR D6); gain-map JPEG not built | n/a |
| Provenance recipe in outputs | S1 O9 | proposed, never built | ST | n/a |
| Print size from measured sharpness; soft proof | S1 O10, U48 | proposed, never built | ST | n/a |

## Site delivery

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Deep-zoom IIIF tiles with a ruler | S1 O6 | proposed, never built | ST | n/a |

## Desktop and UX

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Render receipt; what the engine gave up | S1 Q40, U23 | default on | Checks rows from replayed `render.log`, no receipt file by decision (IL 4th) | n/a |
| Checks that act (leave out empty planes) | S1 U22 | proposed, never built | ST; S2 4.1 item 9 still first request | n/a |
| Compare two renders (flicker, split) | S1 U24 | proposed, never built | ST | n/a |
| Leave planes out (sneeze cure) | S1 U25 | proposed, never built | ST | n/a |
| Quick look render | S1 U26, P6 | proposed, never built | ST | n/a |
| Quality switches reachable in the recipe panel | S1 U27 | default on (in part) | "Rebuild refused groups", "Align to guide frames" added; other switches stripped (ST) | n/a |
| Proof plane reports ratio, pins, body level | S1 W11 | proposed, never built | ST | n/a |
| Outline tools (brush, depth limit) | S1 W17 | proposed, never built | ST; ground now keyed from the picture (SP GT1) | n/a |
| Scale bar and micrometres | S1 U15, U40, U51, S4 | proposed, never built | ST | n/a |

## Storage and speed where they bound quality

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Device kernels for the quality switches | S1 P1 | proposed, never built | ST: one 13-line gpu commit | a switch worth shipping |
| Highlight fusion cost | S1 P3b | default on (in part) | each companion decoded once, s29 46.6 to 34.2 s (IL 7th); rebuild cost accepted (ST); tile-only decode not built | n/a |
| Region re-render with carry and restoration | S1 P7 | proposed, never built | repairs still render without colour carry (FR row 53); re-stack fixed `STREHL_REGION_RECIPE` (cd) | n/a |
| Lost GPU device retry | S1 P9 | default on | FR X1 `STREHL_GPU_LOST` retry (cd) | n/a |
| Thinning, compact, admission by observed size | S1 P13, H22 | decided by the owner | thinning numbers-only by owner's decision (S1 11 P13); FR C6 admission fixed (FR 14.5) | disk full on deep stacks |

## Never built, still about image quality

Capture and rig
- N2 (S1): subject outline and depth prior from one stopped-down guide frame.
- R2 (S1): flash or LED pulse inside the all-rows window as a global shutter; measures readout time.
- R4 (S1): per-frame light meter (photodiode on a Pi input or white patch).
- R5 (S1): switched cross/parallel polarisation banks; glare control in Develop.
- R6 (S1): cross-polarised group as a highlight tier.
- R7 (S1): four to eight switched light directions fused with one depth index.
- R8 (S1): transmitted or dark-field back light as a wing channel.
- R9 (S1): UV-induced fluorescence channel.
- R10 (S1): diffusion dome (paper or foam), one comparison plane.
- R13 (S1): measured settle gate; phase-gated exposure at the oscillation's turning point.
- R15, R16 (S1): stage metrology by image; rotation axis for stereo.
- W6 (S1): tilt advice from the Depth lens fit.
- W7 (S1): draft single-shot coarse stack before the real one.
- W8 (S1): per-position treatment (four-shot, highlight group, step) where the picture is.
- W9, W12 (S1): remember the staging; five more staleness causes.
- W14 (S1): self-stopping capture and coverage advice.
- H6 (S1): event-driven live view with timestamps (live-to-RAW focus offset +27 to +34 units).
- H16 (S1, part): host keeps and re-applies intended ISO, shutter, aperture, shot count.
- H28 (S1): in-camera focus bracket as a fast scout pass.
- H29 (S1, part): white balance fixed for live-view measurements; body serial.
- H37 (S1): Pi outputs abstraction for light and flash hardware.
- S3 (S1, part): desktop lens memory and cutoff store keyed by lens, converter, aperture, body.

Exposure and highlights
- N7 (S1): glint census at every depth from one guide frame.
- N14 (S1): long tier for the body on every plane or every second (owner's cost choice).
- N17 (S1): per-body table of measured shutter ratios as fit fallback.
- Q19 (S1, part): treat pinned samples as censored in the energy for stacks without highlight groups.
- S2 (S1): one measured white level per body (Setup decision 3).

Alignment and placement
- Q11 (S1): register on all four members' green.
- Q12 (S1): journal tile residuals after each fit; look for radial or depth-correlated terms.
- Q13 (S1): flag a refused frame's focus gap for retake or interpolate with warning.
- Q9 (S1, part): independent magnification truth (GA5 failed its gate).
- Q10 (S1, part): magnification against focus position remembered as a lens prior (S4).

Fusion and the fold
- Q14 (S1): average sub-gate coefficients only within a depth window.
- Q15 (S1): an evidence level from all four green phases; bands at full resolution.
- Q16 (S1): per-pixel clamp and report.
- Q21 (S1): per-plane flux gain in the default backend (FR P1 prototype not merged).
- Q23 (S1): subject outline in the merge (plain mean outside it).
- Q24 (S1): re-commission gate 2.0 and exponent ladder on four-shot data.
- Q25 (S1): noise-weighted multi-channel election energy.
- N5 (S1): opacity cue for occlusion from a stopped-down frame.
- N8 (S1): interleaved coarse f/16 guide stack.
- O5 (S1): two-layer output where the focus profile is bimodal.

Four-shot assembly and demosaic
- (none left; Q28's exact form is built off as FR P4.)

Noise
- Q45 (S1): per-pixel variance map from the fold's weights.
- S1 (S1): aggregate the witness's photon-transfer line per render.

Restoration and sharpening
- Q5 / P5 (S1): decide restoration feasibility from the preview's depth tap.
- Q35 (S1, part): lens response measured once per lens from the slide, stored by focus position.
- Q37 (S1): per-channel restoration targets; search on delivered gain.
- Q38 (S1): measured per-channel transfer (blue 0.78-0.87 of green).

Colour, tone and the ground
- Q43 (S1): camera-native master with matrix as metadata; rebuild a lone pinned channel from local ratios.
- U34 (S1): point curve and per-hue HSL for interference colours (state unconfirmed).
- U37 (S1, part): white, grey, gradient grounds and edge defringe.

Chromatic effects
- Q3 (S1): lateral-colour preview folds the planes its comment promises.

Defects, dust and specks
- Q33 (S1): stack-derived multi-scale sensor dust map for four-shot stacks.
- N6 (S1): f/22 guide frame as the session's dust map.
- U20 (S1): Dust lens on the proof plane; ghost of last hero.
- U36 (S1, part): automatic dust proposals; heal with draggable source.

Develop
- U32 (S1): per-channel histogram; RAW-referred clipping view.
- U33 (S1): eight-band detail equaliser; noise reduction from the variance map.
- U35 (S1): depth-aware retouch brush.

Export and encoders
- O2 (S1): metric depth and relief export.
- O3 (S1): stereo, anaglyph and rocking views with real angles.
- O4 (S1): focus-through clips.
- O7 (S1, part): ISO 21496-1 gain-map JPEG.
- O9 (S1): capture recipe as provenance in outputs.
- O10, U48 (S1): print size from measured sharpness; ICC soft proof.

Site delivery
- O6 (S1): IIIF deep-zoom tiles with physical dimensions.

Desktop and UX
- U22 (S1): checks that act (leave out empty planes, hold range).
- U24 (S1): compare two renders.
- U25 (S1): leave planes out.
- U26 / P6 (S1): quick look and draft tier.
- W11 (S1): proof plane reports ratio, pins, body level against prediction.
- W17 (S1): outline brush and depth limit.
- U15, U40, U51, S4 (S1): measured scale, micrometres, scale bar.

Storage and speed
- P1 (S1): device kernels for self-flat, colour by component, guide weights.
- P3b (S1, part): decode only companion tiles near pins.
- P7 (S1): general region re-render keeping carry, restoration, fusion.

## Refuted or refused

- Q1 lower gate (S1 3.9): halving the floor raised ground noise 1.13-1.85x, subject 1.03-2.6x, lost 5-8 % shared signal. MEASURED.
- N4 guide tone (IL 6th; n4-guide-tone-2026-11-29): no less glow at f/22, haze on small bright features; f/22 frames 17-20 % brighter beside the wing (diffraction). MEASURED.
- N3 guide align as default (IL 6th): long-span holdout 3.63 to 5.35 px worse; crops unchanged. Built off. MEASURED.
- Q2 rotation arms (IL; q2-rotation): no arm brings dragonfly under 4 px; V-rotation is in the short-span pair data. MEASURED.
- Q6 placement against the merged result (IL; q6-placement): misplaced frame moves the reference, reads 0.01-0.22 of truth. MEASURED on synthetic.
- Q17 depth prior (SP; ST): gates failed on three depth maps (elytra p99 3.44 vs 4.0, haze, wing flat noise +3-28 %). MEASURED.
- Q18 occlusion (FR row 42): real but not visible at native scale; FR rule 57. MEASURED/ARGUED.
- Q22 `STREHL_FUSION=depth` (FR 9.2): amplitude 0.77-0.81, glint peaks +14-17 %, dark lift. MEASURED (prototype of its rule).
- Q26 step 1 `STREHL_DEMOTED_MEMBERS=fold` and `STREHL_DEMOTED_NOISE` (IL 6th): N11 `refused` better on S/N and ground. MEASURED.
- Q28 `measured` arm for every group (ST; FR 9.1): no gain on a clean stack; reads 1.87-2.54 vs 1.38-1.93x noise from 0.15-0.30 c/px. MEASURED.
- Q30 colour by component (IL 4th): default already within 0.03 px; switch worse at corners. MEASURED, one stack.
- Q32 axial colour via F3 (FR row 41): three acceptance lines fail; parked. MEASURED.
- Q34 site hits via P2 (FR row 39): specks 11 to 7; parked. MEASURED.
- Q37 via R3 target (FR row 43): owner "i prefer today's in both crops". Decision.
- Q46 dither (FX README): review "DO NOT FLIP"; FR 9.2 not proposed. Review verdict.
- Q47 body tone (IL 3rd session): owner refused as default, ground banded grey; FR 9.1 body rule darkens some pictures 2.3 stops, ground 15.9 codes. MEASURED + decision.
- N10 sixteen-shot at close focus (FR 9.2): optics cutoff 0.38 c/px at f/8 under four-shot Nyquist. DERIVED.
- N12 lucky members (FR row 47): better-of-two retake recovers 0.10/0.03, same as random. MEASURED.
- N18/S6 ISO 320 free stop (FR 9.1): switch is between 320 and 400; 3.3 e- at 100, 3.0 at 320, 1.4 at 400. MEASURED.
- H26 longer pixel-shift interval (IL 4th): 3 s 0/24 vs 0/24 passed, 64 % slower. MEASURED.
- R12 people walking as the sway source (FR 9.1): furnace alone reproduces the loss (0.977/0.910 B1/B2 at 3.2 s). MEASURED.
- H34 lamp as the drift source (S2 3.1): lamp off for ten minutes changed no trend; camera off moved the walk 6.5 px. MEASURED.
- S1 14.3 list (already rejected before the survey, do not repropose without new evidence): frame refinement v1 (0.814 to 0.783); fusion gated on agreement; locally adaptive restoration; wider/signed weights across focus; sharper resampler alone (detail and noise both 1.11); residual compensation as a gain in itself; clip mask in the election (M54); outlier mask (fires on 29.55 %); soft gate; fitted shrinkage across scenes; deconvolution on A7C II (M115); chroma smoothing at 2 px; finer focus step for detail or noise; temporal-energy guidance (placebo reproduces); occlusion rules without opacity; per-channel focus by borrowing frames; defect map for four-shot (no photosite 5 % off); breathing super-resolution; settle 100 ms to 2 s (no effect); ISO in place of exposure; every fourth plane; highlight groups only where glints are; Sony AF metadata as focus prior; raw per-pixel sharpest-frame depth (34 % speckle); higher AVIF effort (172.5 vs 39.0 s for 2.6 %).

## Measured facts

Rig and camera (S1 3, 2026-11-28, A7CR fw 2.01, FE 100 mm F2.8 GM + 2x TC, KL 1500; author-run, MEASURED unless noted)
- Glints on the dragonfly wing, one plane, f/5.6 ISO 100, units of 2.5 s full scale: median 0.0049; p90 0.023, p99 0.54, p99.9 5.0, p99.99 12.2; max 32.7 (62.8x the 1.3 s full scale; survey read 30.5) (S1 3.4).
- Sites above 1/2/4/8/16/32x full scale: 369,549 / 192,181 / 83,314 / 23,962 / 1,462 / 1; 93 % of over-clip sites within 8x (S1 3.4, N13).
- Glints are cyan: over-clip sites red 22,536, green 138,460 and 138,405, blue 70,148 (S1 3.4).
- Shutter step ratios measured 4.01, 4.00, 4.00, 3.98 vs nominal 4.17, 3.6, 4.17, 4.0 (up to 11 % off) (S1 3.4, N17).
- Aperture writes 0.12-0.33 s; light follows 1/N^2 within about 10 % (S1 3.3, 5.1).
- Aperture series detail energy vs f/5.6 (0.13/0.06/0.03 c/px, all tiles): f/8 0.87/1.36/1.46; f/11 1.55/2.83/2.80; f/16 3.43/6.76/4.41; f/22 6.81/10.8/6.61; f/32 5.92/22.5/11.5; on sharpest-fifth tiles f/8 0.93/1.12/1.05. Mixes diffraction with depth of field on a tilted subject (S1 3.5).
- Bright sites fall to 0.77/0.66/0.61/0.59 of wide-open level at f/8/11/16/22, dim stay 0.98-1.03; confounded with defocus, UNVERIFIED as selectivity (S1 3.5, 5.1).
- Full capture: 216 planes 47 min 34 s (13.2 s a plane), 279 base groups of which 63 retakes, 1,548 RAWs, 47 GB; base groups 69 % of time (7.01 s each), highlight groups 14.2 % (3.75 s), shutter changes 6.5 % (0.83 s median) (S1 3.6).
- Retakes 0.37 a plane walking vs 0.13 quiet; every retake reason "a shot slipped by a whole photosite"; 206/216 planes assembled, 10 single-shot (S1 3.6).
- Restoration fit on the wing: cutoffs 0.760/0.852/0.980 c/px R/G/B, target 0.55 px (S1 3.6).
- Lateral colour left by the profile: red scale -150.8 ppm, tile rms 0.535 px (0.205 px on the flat 2026-11-26 staging) (S1 3.6).
- Gate averaged 37.5 % of finest-band coefficients; subject median 0.0022 placed at 0.002; linear master x24 shows the whole wing (S1 3.6).
- Stillness, 16 groups at one position, 1 s: walking 4 whole-photosite slips, 7 gate fails; quiet 0 and 0; member residual rms 0.22/0.23 vs 0.14/0.19 px; local disagreement after compensation median 0.31 vs 0.25 px, max 1.03 vs 0.39 (limit 0.51) (S1 3.7).
- One 2.5 s group: members at (+1.12, -0.02), (+1.32, -0.89), (-0.51, -0.81) px vs ideal; up to half a pixel off within ten seconds (S1 3.7).
- Sway 0.2-0.6 px rms at closest focus, about 2.6 Hz or an alias; flat areas about 10 % of full scale at 0.6 s; close tile keeps a third of vertical fine detail; V/H detail ratio 0.32-0.51 at closest focus vs 0.74-0.86 at life size (S1 6, R11). Tripod 5-15 Hz, v3 frame estimated 300-400 Hz (ARGUED).
- Lens wakes at 51,048 after every camera power cycle (S1 3.7, H10).
- Body wakes with its last capture's exposure, not the found one (S1 3.7).
- Live-to-RAW focus offset +34.0 units (S1 3.2); live peak vs RAW +27 to +30 (S1 H6); live view reads vertical motion about twice the RAWs (S1 H6).
- Sixteen-shot: 16 RAWs at 0.6 s in 19 s (1.13 s a member); half-photosite lattice smeared 0.1-0.5 px over 50 s at 2.5 s (S1 3.3, 3.7).
- Dragonfly 2026-11-26 alignment held-out 6.5 plane px; rotation +4.1 mrad / 0 / +0.9 mrad V-shape, 12 plane px at the corner (S1 3.8); A7C II 1,321-frame stack 0.40 px, scarab 2.2/2.9, weevil 3.6/4.4 (S1 Q2).
- Guide frame vs planes: 18.5 ppm a focus unit (17.9 sharp tiles) vs 18.25 from the solve; quick estimator residuals 2-5 px within 600 units, 10-50 beyond (S1 3.10).
- Magnification step 8 % short (10 ppm a plane on 124 ppm); about -13 ppm a unit from the solve (S1 Q9, S4).
- Glints bright only near own focus: 0.45 of peak at 5 planes, 0.23 at 10 (weevil) (S1 Q20).
- Lamp falls 8-11 % in the first minutes of managed power; picture drifts 4-6 px; thermal walk 1-6 px on record (S1 H34, N3).
- Red focuses 3-3.5 planes after green, blue 2-2.5 (S1 Q32); fine red 1.03 px rms from green (2.4 px corners) by default, 1 px chroma blur keeps 0.62/0.28/0.08 (S1 Q30).
- Fixed pattern 0.30-0.40 % per photosite; self-flat removes 83-90 %, 125 s CPU (S1 Q31).
- Blue contrast 0.78-0.87 of green where the model assumes 1.04-1.20 (S1 Q38).
- Read noise 1.39 e- at ISO 400 vs 3.30 at ISO 100 (profile; S1 S6). White: sensor linear to 16,383, engine normalises by 15,360 (6.9 % treated as clipped) (S1 S2).
- Green cutoff 0.53-0.59 c/px at the owner's then aperture vs four-shot Nyquist 0.5; bare lens about f/6.5, green cutoff near 285 cycles/mm vs 133 sampled, DERIVED (S1 5.3).
- Dragonfly forewing 2-D scans read 1.6 % short (published study, S1 O2); depth of field about 55 um here (S1 O5).
- Render times (S1 11): scarab 196 planes later render 17.6-18.0 s, first 41-45 s, CPU about 180 s, peak 30 GB private, 14 GB device.

Later facts that bound survey-1 items
- f/8 is the best aperture at closest focus: B2 x1.75 over f/5.6, f/11 x0.71 (FX README rig row); f/8 1.37x f/5.6 fine detail on the calibration (DC7). MEASURED.
- Focus moves about 13 lens units (nearly two planes) between f/5.6 and f/8 (S2 4.1 item 4). MEASURED.
- Camera heat drives drift: walk -4.3 + 7.3 exp(-t/5.5 min) px after power-on, residual 0.12 px (S2 3.1). MEASURED.
- Four-shot positions 0.12-0.47 photosite rms off; gate witness reads pair shift 1.28-1.32x too high (FR summary, 9.1). MEASURED.
- Restoration at close focus: cutoff about 10 % high, designed rise 5.5x vs budget 1.7; safe and crisp give the same file (FR summary 5). MEASURED, VERIFIED.
- N11 `refused` render cost on the s29 wing: GPU later render 162 s to 63-67 s after the speed-up, against 35 s gated (IL 7th batch). MEASURED.

## Owner decisions and taste

- Q47: "the grey background has bad banding/light gradient and should be pure black"; Q47 never a default (IL 5th batch, 3rd session).
- N11: "once you get this down ... ready to be defaulted on" (IL 7th batch).
- Tiling (R14): parked until the XY stage, 2026-12-17 (tiled-step0-2026-12-17).
- Flash (R1): "the flash decision stays with the owner's earlier research" (FR 10, capture item 1).
- Lamp (H35): lamp-on session mode not built; Manage power off already allows it (FR 10 item 1).
- Body control (Q47 successor D2): not built; reopened only if Exposure is raised by hand on most dark subjects (FR 10 item 4).
- Restoration target (Q37 via R3): "i prefer today's in both crops" (FR row 43).
- Relief (Q47-adjacent D4): "I would make it an option in Develop. it's a tradeoff." (FR row 62).
- Aperture: f/8 stays; do not offer f/7.1 to the calibration yet (FR 10, restoration item).
- Waiting at S1 date (S1 14.1): default-on for self-flat, colour by component, measured chroma, calibrated fusion "after the second subject"; Setup decision 3 (white from measured clip); thin stacks; sharp depth at median or narrowest tenth; step at width/7 or /5; 2000 ms settle; Ethernet; more light or a strobe; rigid frame; converter off for one sixteen-shot stack; neutral slide; shadow reference.
- P13 thinning: numbers-only by the owner's decision (S1 11 P13).

## Contradictions

- Exposure of the body. S1 W5/Q39 (2026-11-28) and ST (2026-12-05): advice meters the top 0.1 %, the body sits about seven stops down (6.8 on the scarab). FX exposure.md (2026-12-09, later): the calibration's `accept` advice already places the body's brightest thousandth (highlights set aside) at 0.8 of full scale since 2026-11-27; the audit's "6-8 stops under" was a tile-selection artefact.
- Sway source. S1 3.7 (2026-11-28): walking in the house fails 7 of 16 groups, quiet 0. FR 9.1 (2026-12-10, later): "people moving about the house" refuted; the furnace alone reproduces the loss. S1 did not record the furnace.
- Drift source. S1 H34/R11 (2026-11-28): lamp warm-up 8-11 % and 4-6 px drift tied to the lamp. S2 3.1 (2026-12-05, later): camera heat, not the lamp; a shield would not help.
- Colour registration. S1 Q30 (2026-11-28): default leaves fine red 1.03 px rms from green. IL 4th batch harness (same day, later): default holds red and blue within 0.032/0.027 px of green on the 2026-11-26 dragonfly (different estimator and stack).
- Member offset precision. S1 1.2 item 6: engine measures each member's offset to about 0.01 px. FR 9.1 (2026-12-11, later): the witness reads a pair's shift 1.28-1.32x too high, content-dependent, refusing 4 of 52 groups on that alone.
- Optics cutoff for sixteen-shot. S1 5.3: green cutoff 0.53-0.59 c/px (above four-shot Nyquist 0.5). FR 9.2 (later): 0.38 c/px at f/8 at closest focus, 0.54 only at f/5.6 on paper. Different aperture and magnification; FR is later.
- Aperture. S1 treats f/5.6 as the owner's aperture and calls the cost of stopping down UNVERIFIED (N9). Later (FX 2026-12-09, DC7 2026-12-07, S2 3.4): f/8 gives more in-focus detail than f/5.6; f/8 default.
- Highlight fusion time. S1 3.8/P3b: 39.7 s of a 49.3 s pass. IL P3b (later): the timer is summed over concurrently prepared frames, not wall time.
- Demoted-plane noise factor. Q26 record derived about 2x; Q26 noise record (2026-11-29, later) measured 2.6-3.2x an assembled plane.
- ST (2026-12-05) lists Q7, Q8, Q10, Q17, Q44 as "WT only" (uncommitted); cd (later) shows GA default on and the switches on main.

## Thin ground

- Site delivery: only O6 (IIIF) and O7 (gain map) in S1; nothing on the site's own tone map (FR row 55 covers it, not S1).
- Develop: S1 lists UI tools (U31-U41) with little quality evidence; no measured item.
- Noise: S1 has Q31, Q45, S1, S6; no measurement of dark-tone grain in a finished picture.
- Export and encoders: Q46 and O-products only; no encoder quality item (AVIF effort is speed).
- Chromatic effects: three items; Q38's per-channel transfer awaits a slide stack under the stack lights.
- Rig light (R1-R10): nothing measured on this rig; all ARGUED from outside sources and sway figures (S1 6).
