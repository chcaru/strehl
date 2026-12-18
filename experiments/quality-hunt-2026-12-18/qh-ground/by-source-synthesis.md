# Known ground mined from SYNTHESIS (the decision record)

Source: `docs/research/SYNTHESIS.md` (5258 lines, fact rows 1 to 2011, disciplines in section 5,
open questions in section 10), read at `C:\strehl-scratch\impl\wt\qh-ground`. "SYN F123" = fact row
123 of section 4; "SYN s4.1" = section; "SYN q203" = open question 203. Reports named in a row
(M86, BUILD-CROP, IQ-2026-11-02, frontier-impl-2026-12-10) are the row's own source column.

Scope warning for hunters: facts 1 to 1995 were measured on the **A7C II (ILCE-7CM2) corpus**
(33 MP, 2x Viltrox converter, mostly f/5.6 wide open, in-camera focus bracketing, 22 to 299 frames,
no four-shot). Only facts 1996 to 2011 (frontier-impl-2026-12-10, December 2026) are about the
A7CR four-shot rig. Sensor constants below are A7C II constants unless marked otherwise. Many
early rows are about the old `estimator` backend, which is no longer the default
(`STREHL_MERGE=pyramid`, check-defaults).

Defaults checked against `C:\strehl-scratch\impl\qh-ground\registry.md` ("check-defaults") or code.

## capture and rig

| idea in plain words | where recorded | state | evidence, one line | what would reopen it |
| --- | --- | --- | --- | --- |
| Plan base exposure at the survey's full exposure (use the unused highlight headroom) | SYN F1257, F2001 | default on | Corpus: 19 of 23 stacks under-exposed, median +2.01 stops, "largest quality lever" (MEASURED); today base = survey full exposure (VERIFIED by reading, F2001) (default: SYN F2001, code not re-read) | A survey that under-reads the ceiling |
| C1 "expose by capture time" (plan.exposure) | SYN F2001 | built, off by default | A stillness guard: never lengthens; at equal time detail level 0.99-1.01, noise power 0.70 (MEASURED) (default: SYN F2001) | A stand that is still at long bases |
| Planner that may choose a base past the full exposure | SYN F2001 | stopped (parked on `impl/expose-long`; would almost never act) | Owner stacks already at ISO 100, bases 0.4-2.5 s (ARGUED) | Stacks shot well short of full exposure |
| Calibration should not inherit the camera's ISO | SYN F2001 "Open, not built" | proposed, never built | Survey left at ISO 800 planned three stops fewer photons than ISO 100 (MEASURED) | Any survey run at high ISO |
| Measured focus step (C2, `plan.step`, 0.6 W) | SYN F2011 | built, off by default | Every 2nd plane no visible loss; every 3rd a small real loss; every 6th visible at 2x (MEASURED) (default: SYN F2011) | Owner wants shorter captures |
| HDR co-bracketing: support, do not default, trigger per stack | SYN F240, F243, F434 | default on (superseded: highlight groups fuse when recorded) | SYN said "do not default"; now `STREHL_HIGHLIGHT_FUSION=on` (default: check-defaults) | - |
| Exposure split across exposures at fixed light | SYN F240 | refuted by measurement (no gain) | Neutral in shot-noise regime, confirmed by Monte Carlo (F434) | A read-noise-limited regime |
| Furnace hold before capture (settle, cap, release) | SYN F2003 | decided by owner (900 s settle since 2026-12-13) | Furnace smears every frame; still again 10-12.3 min after it stops (MEASURED); 13-min rule overturned by review | Cold-morning run; a way to see the blower stop |
| Household fan as a shake source | SYN F2004 | refuted by measurement | Fan-off within 0.5 % (y/x) and 1.5 % (overall) of fan-on nights; smears under ~0.01-0.02 not excluded | Same-night ABBA test |
| Retake or drop smeared frames on a shaking stand | SYN F2005 | refused on evidence | Leaving members out recovers 14-36 % at 1.1-2.2x noise; best-of-two groups same as random (MEASURED) | A rig session where a retake comes back better; single-member smear in still stack untested |
| "Moved while shooting" smear report | SYN F2005 | default on (`STREHL_FOLLOW_SMEAR=auto`, check-defaults) | Recall 0.44 vs absolute measure; blind to smear alike in every member | Absolute smear check (asked for, not built) |
| Reshoot/retouch split: per-pixel "resolved by <=1 sample" and hole detection | SYN s1 (4th idea), F210-F213 | proposed, never built? (state unconfirmed) | A missing best frame makes the curve look sharper; 38 % resolved by one frame at 27 frames (MEASURED) | Any capture-advice lane |
| Rail capture, MFSR for rail users, gate super-resolution on measured jitter | SYN s4.1, s9 | deferred by the owner | In-camera bracketing jitter 0.075 px < Wronski 0.3 px gate (F9); rail would be ~1 px | An XY stage or rail |
| Uniform focus step assumption | SYN F1154, F1181 | refuted by measurement | Step drifts 32.35-49.36 um/frame (1.53x); uniform model costs 18-108 % held-out accuracy | - |
| Polariser (CPL) state as a confound | SYN F832, F845, F849 | decided (date rule: CPL on from 25 May) | Corpus splits cleanly by date; foam "probably" (owner) | Any CPL-on vs off comparison |

## exposure and highlights

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Pre-matrix highlight clip (blown neutral highlights rendered magenta) | SYN F1432, F1455, F1747, F1748 | default on (no switch; "reaches the owner's renders without a switch", F1747) (default: SYN F1747; code `highlight.rs` has `clip_highlights`) | 2.002 % of a 33 MP render magenta before; exactly identity where nothing pinned (MEASURED) | - |
| Residual magenta after the clip | SYN F1495, F1502 | stopped (design limit of a post-merge equality guard) | 0.506 % still magenta vs LibRaw 0.0061 % (83x worse); 79 % of pinned sensels pinned in only some frames (MEASURED) | A per-frame censored treatment |
| Refuse any frame pinned at the pixel (fact 203 prescription) | SYN F203, F684-F686 | refuted by measurement | Moves the winner at 6.98 % / 2.72 % of pixels, collateral 30-238x; darkens real highlights | - |
| Censored sample averaged with uncensored ones (gated mean below the pin) | SYN F687, F688 | proposed, never built? (state unconfirmed) | Provably invalid arithmetic in the average, not the election (MEASURED, estimator era) | A highlight lane on the fold |
| "Argmax flees clipped frames" | SYN F242, F683 (rule 4) | refuted by measurement (conditional) | Flees 0.01x on large patches, seeks 13.05x on point saturation | - |
| Exposure guard against blown masters | SYN F1815, F1818, F1823 | default on? (state unconfirmed; SYN says 0/26 blown after the guard at 5f367a94) | 15 of 23 blown before, 0 of 26 after (MEASURED) | - |
| Two white levels: 15360 usable vs 16383 container | SYN F14, F202, F681, F879 | decided (both kept, different purposes) | coffee-bean clips at 16383, not 15360 (MEASURED) | A body with other levels |
| Merge output past the calibrated range | SYN F692 | stopped (recorded only) | Merged green to 15871, 6.9 % past the calibrated range (MEASURED) | - |

## alignment and placement

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Chain frame-to-previous alignment | SYN header rev 1, F16, F43 | refuted by measurement | 25 px corner error; coherent scale shrinkage of short edges, 104 edges -> 40.3 px (MEASURED) | - |
| One fixed reference for a deep stack | SYN F46 | refuted by measurement | Places 76/105, first failure at frame 73 (MEASURED) | - |
| Global least-squares solve over direct pairwise edges (sparse multiscale graph) | SYN F46, F47, F1180, F1234 | default on (`STREHL_ALIGN=on`, check-defaults) | 105/105 placed at 6.76 px held-out; floor set by edges, not solver (MEASURED) | Better pairwise edges |
| 4-parameter similarity, no affine/homography | SYN s3.1, F3, F17 | decided (by measurement) | Affine and quadratic buy <=6 %; homography adds nothing (MEASURED) | Rail capture with perspective |
| Model drift against frame index (low-order polynomial) | SYN s4.1 (M3) | refuted by measurement | Per-frame fit 3.6x more accurate | See contradictions (registry `STREHL_ALIGN_SCALE=auto`, Chebyshev 3) |
| Lens-profile breathing scale prior | SYN s4.1 | refuted by measurement (RETRACTED) | A free direct per-frame fit beats any prior; nothing needs seeding | - |
| Scale centre as an optics constant | SYN s4.1, F48 | refuted by measurement | (-176,-338) refuted; per stack (-22,-113) and (-27,-131) | - |
| Transfer a fitted shrinkage correction across scenes | SYN F51-F53 | refuted by measurement | Stable within a scene, no predictor across five stacks | - |
| R4 metacalibration of short edges | SYN F170-F178 | refuted by measurement | Response swings 0.53-0.99 with delta; no held-out gain (M23) | - |
| R5 blur-equalised short edges | SYN F1097 | refuted by measurement | Conservation fixed to ~truth, held-out 7.241 -> 7.266 px (worse) (M78) | - |
| Discard spans 1-2 (old rule 6) | SYN F1408, F1409 | refuted by measurement | Max per-frame placement error 628.1 px; per-span response is an inverted U, never 1.0 | - |
| Gate alignment on end-to-end (first-to-last) scores | SYN F1407 | refuted (the merge does not use that pair) | A 50-fold headline gain bought nothing per frame | - |
| Solve applies only half the drift (bee-3) | SYN F1271, F1295, F1303, F1331 | stopped (residual is geometry, not blur, F1280) | 54.3 % of drift applied, 150.2 plane px residual (MEASURED, three routes); synthetic linear plant 96.96 % | Per-frame placement work |
| Placement jitter matters for softness | SYN F1411, F1435 | refuted (ARGUED): detailed pixels take one frame | Track jitter median 0.48 px, 13.8 % of pairs >= 1 px (MEASURED) | Merges that average detailed pixels |
| Coarse-to-fine global ladder over scale, no edge graph | SYN F1221 | proposed, never built? (state unconfirmed) | Relocates the 192 px capture-range limit (MEASURED, ORCH) | Edge-refusal problems (20.1 %) |
| Stop the output enlargement (fit_to_cover) | SYN F1289, F1459, F1461 | refuted by measurement | +7.35 % enlargement; stopping it recovers -0.0030 dex (wrong sign) | - |
| Drop unplaceable/refused frames instead of failing | SYN F1556, F1557 | default on? (state unconfirmed) | Byte-exact on refusal-free data (MEASURED) | - |
| Manual `strehl align` default reference frame 0 | SYN F1370 | stopped (recorded defect; merge path uses the middle frame) | Manual step gives worse registration (MEASURED by reading) | - |

## fusion and the fold

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Plain per-pixel argmax selector | SYN s1, F19, F20, F343 | refuted by measurement (`ArgmaxBaseline` arm only) | 1.253x noisier than one frame, cause proven by placebo (MEASURED, M2-V) | - |
| Regularised selector (17x17) | SYN F23, F932 | refuted as sufficient: "a regularised selector is still a selector" | Noise 1.075x, still above 1.0 | - |
| Noise-gated averaging estimator (HDR+ Wiener gate, two passes) | SYN F947, F971, F1133 | built, off by default (`--merge estimator`; `STREHL_MERGE=pyramid`, check-defaults) | Certified sqrt(N): 5.43 vs 5.48 on a static burst (MEASURED, M62) | - |
| Laplacian pyramid SoftPower merge | SYN F1787, F1788, F1933 | default on (`STREHL_MERGE=pyramid`) | Exponent ladder 8,8,8,5,4,3,2; weight is an exponential over log-SNR deficit | - |
| Ensemble gate (blend to mean where every test reads noise) | SYN F1983 | default on (`STREHL_PYRAMID_ENSEMBLE=on`) | 150-frame half stack 1.11x one frame's noise before; error power down in 176/180 cells (MEASURED) | - |
| Pooled evidence plus weighted base; coarsest exponent 4, finer 2x per octave | SYN F1984, F1985 | default on (`STREHL_PYRAMID_POOLED_EVIDENCE=on`, ratio 2.0) | Halo beside bright bars +35 % -> +14.5 %; bug-4 glow 195 -> 100 (MEASURED) | - |
| Finer-only evidence | SYN F1984 | refuted by measurement | +11 % but coarse texture lost | - |
| Larger fixed exponent for N-invariance | SYN F1794, F1795, F1802 | refuted (ARGUED from falsifier's ringing) | Needed p 3.7 -> 7.7 (N 22 -> 299); "no fixed exponent satisfies three constraints" | Re-parameterise the merge |
| Confidence-dependent exponent | SYN F1844, F1974 | refuted by measurement | Removes 27 % of softening on one subject, harmful at depth; benefit not quotable | - |
| Per-band gate floor scale (`STREHL_GATE_FLOOR_SCALE`) | SYN F1809, F1824, F1963 | refuted by measurement ("default must not be flipped") | Band-0 4x cut grain 73 % for 9 % edge cost, but destroys reproducible edge content; 0/6 for N-scaling | - |
| Dilution: deep stacks average too much | SYN F1838, F1843 | refuted by measurement | N=299 textured tiles n_eff 1.19 (winner-take-all); softening is the selection premium | - |
| Soft admission kernel (`STREHL_SOFT_GATE`) | SYN F1504, F1869, F1917, F1936 | built, off by default (check-defaults); inert on pyramid | Changes zero pixels on the default backend; Gaussian kernel not streamable (2.2x) | - |
| Robust election | SYN F1750 | built, off by default (`STREHL_ROBUST_ELECTION=off`) | Fires 21.5x harder on a still stack than on the moving one: "DO NOT PROMOTE" | - |
| Outlier / robustness mask (Wronski HDR+ style), on average or election | SYN F1189, F1541-F1546, F1666-F1669, F1770, F1774 | refuted by measurement (killed five times); M97r built and unwired | Mask fires 4.3x less on the moving subject; texture, not motion | - |
| Multi-frame Wiener deconvolution as the core merge (R3) | SYN F141, F474, F1074, F1112, F1650, F1731 | refuted by measurement | Headroom 1.0014 +/- 0.0184; rings, 29.5-36.4 % outside the hull (M115) | Guarded RIF <= 1.05x flat noise (F474) |
| Matched fusion F2 (F-A, energy-read weights) | SYN F2002 | refused on evidence (for now) | Oracle removes ~1/3 of B3 noise; F-A B3 error 0.95-3.1x of the election (MEASURED) | F-B depth-guided form after F1 depth and variance scales |
| Two-layer occlusion unmixing via through-focus bimodality | SYN F968, F969, F1277, F1353, F1606 | refuted by measurement | Bimodality is a defocus side-lobe of one depth (fires on silhouettes on blank card) | An opacity estimate |
| Halo-correction stage (`STREHL_FIX_HALO`) | SYN F1275, F1300, F1334, F1352 | built, off by default (check-defaults) | Removes the veil and puts a worse artefact; erases fine structure | - |
| Veil stage on the pyramid (`STREHL_VEIL`) | registry note | proposed, never built (absent on the shipping backend) | Registry: "BUILD it on the pyramid, not flip a flag" | - |
| Halo is the focus window's length scale (radius 13) | SYN F1703, F1704, F1778 | default on? fix elsewhere: `STREHL_EDGE_AWARE=on` (Acuity), not in SYN | Rim w50 10.0 px vs radius 13; identical at gate 0 and gate 4 (MEASURED, M121) | - |
| Halo is misregistration | SYN F1299 | refuted by measurement | 92 % predicted vs 6.6 % observed | - |
| Halo is a resampler artefact | SYN F1375 | refuted by measurement | Veil unchanged across three gather kernels | - |
| Four occlusion rules for the bee-3 antenna see-through ghost | SYN F1988 | refuted by measurement | Coarse-consistency, depth-ordered prior, first-significant-frame, light-agreement: harm or no effect | An opacity estimate |
| Hull clamp to the input range (`STREHL_HULL=input-range`) | SYN F1803 | default on (check-defaults; SYN said "built, tested and unreachable") | Clipping 1.4043 % -> 0.0000 % (registry) | - |
| Merge manufactures patchwork in featureless background | SYN F1682-F1686, F1744 | default on fix: `STREHL_PHOTOMETRIC=on` (check-defaults) | Level drift is 60.9 % of the patchwork; 39.1 % survives (M120) | The remaining 39 % |
| Expose the selector-estimator trade as one knob | SYN F813, F848, F1176 | decided by owner ("ship BOTH ... one exposed knob"), knob never shown (F1176) | Near-selector sharper by 0.50-0.74 px on 6 of 8 cells (MEASURED) | - |
| Focus measure: Tenengrad magnitude, 27x27 window | SYN F41, F60, F65, F70 | default on (`STREHL_WINDOW_RADIUS=13`) | ring(1,3) ranked 26-27 of 36; w13 optimum (M13) | - |
| tenengrad-sq (squared energy) | SYN F103, F104, F584 | refused on evidence | Gain 15/30 cells, sign test p = 1.00 | - |
| Dual-radius focus; box max of focus | SYN F101, F106 | refuted by measurement | Noise +0.19-0.24; max +18.9 DN on occluding edges | - |
| Session (multi-stack) fusion with the new selection | SYN F1993, F1995 | refuted by measurement; sessions behind off build feature (owner decision) | Full selection raises black 11 % and glow 1.16x | - |
| Temporal detail smoothing (`STREHL_TEMPORAL_ENERGY`) | SYN F1994 | built, off by default | Accepts only the mean base band, so loses the halo reduction | - |
| Posterior over depth / confidence map | SYN F280-F284, F1798 | built, off by default (`STREHL_CONFIDENCE_MAP=off`) | Confidence must be a vector; union mask 14.3 % | - |
| Waxy blobs: absolute admission tolerance vs contrast-scaled response | SYN F1444, F1470 | proposed, never built? (state unconfirmed; estimator-era diagnosis) | Tolerance 0.086 against responses 0.43 to 84 | - |

## four-shot assembly and demosaic

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Windows-first four-shot offsets | SYN F1996 | default on (`STREHL_PIXEL_SHIFT_OFFSETS=windows-first`) | Old witness read shifts 1.28-1.37x high; noise power 0.48-0.54 of old gate, detail 1.02-1.09 (MEASURED) | - |
| Exact four-shot assembly | SYN F2000 | built, off by default (`STREHL_PIXEL_SHIFT_ASSEMBLY` default `refused`; `exact` off) | Right with restoration off; restoration makes it read softer; rebuilt 9/16 groups on a moved stack | Three restoration changes (see never built) |
| Fuse each source's RGB instead of re-mosaicing | SYN F1987 | refused on evidence | +1-4 dB synthetic, but high-frequency chroma 1.48-1.8x on real (second MHC acts as chroma low-pass) | - |
| Never demosaic; CFA-domain merge emits RGB | SYN s1 (2), s3.1 | stopped: the `--srgb` path demosaics (F1378); see contradictions | Default `STREHL_DEMOSAIC=malvar` (check-defaults) | - |
| Hamilton-Adams directional demosaic | registry `STREHL_DEMOSAIC` | refuted by measurement (landed, reverted) | HF power 1.50x in flattest tiles, 0.99x gradient at sharpest | - |
| CDIFF / CDIFF2 demosaic upgrade | SYN F1422 | refused on evidence | CDIFF2 +0.0675 dex signal, artefact share +0.0590 (fails B10) | - |
| Pick a demosaic by band-power ranking | SYN F1292, F1336 | refuted (ranks hallucination as resolution) | Six algorithms span 0.35 dex | - |
| MHC vs bilinear | SYN F1198 | decided (scene-dependent, a plugin axis) | +5.54 dB on one arm, -5.29 dB on the other | - |
| Binned default viewing render (8.24 MP) | SYN F1323, F1377, F1284 | default on fix: full-resolution gather (`STREHL_FULLRES_GATHER=on`) | Optics carry 44 % MTF at binned Nyquist; output carries detail to sensor Nyquist | - |

## noise

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| One injected photon-transfer model g.S + (RN g)^2 per plane, native raw DN | SYN F29, F201, F1330 | default on | Predicts per-frame noise on bee-3 to 0.54 % (MEASURED); WB first breaks it up to 2.86x | - |
| PRNU term (kappa 0.31 %) in the noise model | SYN F1062, F1063, F1191-F1193 | built, off by default (code: `profile.rs` `Corrections::SHIPPED` applies nothing) | Moves 0.0000 % of selections; confidences over-confident to +286 % after merge | A confidence product |
| Measured gain alone (gain_only) | SYN F1191 | refused on evidence ("worse than shipping nothing") | It removed an error that cancelled the missing PRNU | - |
| DSNU term | SYN F674 | refuted (0.05 % of variance; omit) | - | - |
| Row/column FPN or banding correction | SYN F93-F96, F676 | refuted by measurement | No banding; pixel-independent share 97-100 % | - |
| Dual-gain step 2.174x | SYN F920 | refuted by measurement | Gain at ISO 500/1000 matches profile to 1.03-1.04 | - |
| B plane conversion gain 0.84x of greens | SYN F921, F955, F992 | proposed, never built? (state unconfirmed) | Unmodelled 16 % gain error on one plane (MEASURED) | A colour or noise lane on blue |
| Selection inflation constant 1.074 | SYN F569 | refuted by measurement (set to 1.0) | - | - |
| "Bracket frames have correlated noise" | SYN s4.1 | refuted (RETRACTED: spatial vs temporal sigma) | - | - |
| Hot-pixel map from darks | SYN F160-F162, F808, F1317 | refuted (map not reproducible; darks 1/100 s vs 2.5 s stacks) | Only 3 pixels sensor-wide unambiguous | Darks at capture exposure |

## restoration and sharpening

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Deconvolution as a plugin, not the core merge | SYN F1074, F1112 | decided (by measurement) | Premise true (off-peak amplitude 0.88-0.97), inference false | - |
| OTF self-calibration from the through-focus curve | SYN F1652 | refuted by measurement | Over-estimates blur width 1.87-2.15x | - |
| Short stack (1-7 tiles) restored on a stored screened fit | SYN F1997 | default on (`STREHL_RESTORE_STORED_WHEN_SHORT=on`) | Noise rise x6.8-6.9 on B5/B6, rim 1.2-1.4x a passing stack's (MEASURED) | - |
| Restoration plan from member 1, merged-plane fallback | SYN F1998 | default on (`STREHL_RESTORE_MEMBER_FALLBACK=on`) | E1 ladder stack restored again, 83 tiles | - |
| Unscreened stored-fit stand-in for short stacks | SYN F1999 | refused on evidence (`STREHL_RESTORE_SHORT_STAND_IN=off`) | A planted wrong record is used without a word to the owner | - |
| Peak test in focus distance (`STREHL_DEPTH_PEAK_FOCUS`) | SYN F1999 | built, off by default | Alone restores a coarse slab harder than its whole | A cure for the cutoff's fall with step |
| R3: restoration target from the aperture's own transfer | SYN F2008 | decided by owner ("i prefer today's in both crops") | Safe/crisp would differ; R3 safe 0.71-0.80 of today's amplitude (UNVERIFIED) | - |
| Lanczos-3 gather kernel | SYN F1420, F1465, F1466, F1670, F1672, F1736, F1726 | built, off by default (`--resampler`; default Catmull-Rom per registry `STREHL_GPU_PREP` note) | +0.083-0.099 dex end to end; visibly crisper but worse fringing; M85 retracted its basis (band 87 % noise) | Owner preference at 1:1 |
| Total-variation deconvolution as default | SYN F405 | refuted (literature, MEASURED by others) | Worse than plain RL on non-piecewise scenes | - |
| Max-abs wavelet fusion | SYN F407 | refuted (literature) | ~30 % of pixels outside every input's range | - |

## colour, tone and the ground

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Camera colour matrix (was missing; rawler xyz_to_cam zeros) | SYN F1144, F1197, F1749 | default on (`STREHL_COLOUR_MATRIX=daylight`) | Flat grey-green cast traced to no matrix | A colour target under the lamps (registry) |
| White balance read per stack, never in a profile | SYN F200 | decided | R 2.13-2.86, B 1.41-1.88 across stacks | - |
| Glint taming judged against the lit subject (Otsu split) | SYN F1986 | default on? (state unconfirmed) | Rutile blades kept 0.999 of untreated; fade by colour, size share, lit-mean prior rejected | - |
| Relief (D4, body-tone lift) | SYN F2009 | built, off by default (owner: option in Develop) | Darkest fifth noise 1.75-3.18 codes rms (MEASURED); body lift as default refused (Q47) | - |
| D3 hue held through the finish | SYN F2009 | proposed, never built | - | - |
| D2 white glint cores | SYN F2006 | decided by owner (no control for what Glints already does) | Glints at 0 leaves 58 % of cores flat | - |
| Per-frame photometric normalisation | SYN F180-F182, F1201-F1204, F1259, F1675-F1678, F1686 | default on (`STREHL_PHOTOMETRIC=on`, check-defaults) | Drift 2.9-8.9 % ptp; tracks blotch (rho 0.70); must precede the focus measure | See contradictions (gain-only vs affine) |
| Whole-frame normalisation under auto exposure | SYN F1552 | refuted by measurement | AE holds total flux; defocus moves light core to surround | - |
| Low-frequency mottle in the background | SYN F1258, F1398 | stopped (recorded) | Merge removes grain, leaves mottle; background level falls 2.14 % as the gate falls | - |

## chromatic effects

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Lateral CA radial correction from a gear profile | SYN F1414, F1536, F1663, F1783, F1861-F1865, F1885, F1904 | default on (`STREHL_FIX_CA=on (gear-matched)`, check-defaults; SYN F1783 said off) | -704.5 ppm red was ~40 % too large, re-fit -508.4 ppm; sign once shipped inverted past 9/9 tests | - |
| Per-capture lateral-CA refinement (preview pass) | SYN F1989-F1991 | default on (`STREHL_REFINE_CA=on`; owner decision 2026-11-03) | Slide-2 red fringe 7.34 % -> 2.97 %; scalar constants wrong per capture (-258 to -611 ppm, 0.3 px translation) | - |
| A single scalar CA constant | SYN F1570, F1989 | refuted by measurement | Two scenes through the same glass differ 23.6 % | - |
| CA estimators: intensity matching, iterative LK, NCC tile gate | SYN F1991 | refuted by measurement | 10.0 % vs 3.15 %; LK reads 4-10 % high; NCC gate a wash | - |
| Axial CA: per-channel focus offset (red/blue from their own frame) | SYN F1413, F1417, F1992, F2007 (F3) | refused on evidence; `STREHL_AXIAL_CA=off` built | Slide-2 fringe 2.97 % -> 10.34 %; razor 3.78 -> 6.05 % (MEASURED) | Placement error equal across frames |
| Per-channel election | SYN F1417 | stopped (cost ~2.8x CPU, 4-4.5x wall) | - | - |
| CA measured with the CPL applied to CPL-free captures | SYN F1693 | proposed, never built (open question) | Load-bearing unknown for the CA profile key | - |

## defects, dust and specks

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| The merge dilutes dust and hot pixels for free | SYN F230, F798-F801 | refuted by measurement | D = 0.999 for dust; static defects amplified 1.23-1.44x | - |
| Dust map from flat fields (M71) | SYN F1067, F1856, F1857 | refuted by measurement | Mis-registered; M71 mask is a border artefact (99.93 % within 40 quads of an edge) | - |
| Dust found from the photographs (BUILD-DEFECT) | SYN F1856, F1953, F1958 | built, off by default (`STREHL_DEFECT=off`, arm `dust`; "coordinate disputed") | Effect local; the advertised 17x ratio compared two subjects | Agreed coordinates |
| Hot-pixel arm | SYN F1858 | built, off by default (null) | 14,626 candidates, 111 above an 8 e- floor; "trails" premise refuted | - |
| Dust undetectable from subject stacks | SYN F232 | refuted later (F1856: photographs find real motes) | Limit was a 32-50 % shadow vs 1-15 % dust | - |
| P2 single-frame photosite hits and ground islands | SYN F2007 | stopped (parked off on its branch; gain judged too small) | Ground specks 11 -> 7 on the scarab; 4 of 7 left were dust (UNVERIFIED) | Owner points at specks |

## develop

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| CLI `--exposure` / `--auto-exposure` on the shipping path | SYN F1793, F1796, F1837, F1968 | refuted by measurement (inert: <= 1 DN on 0.25 % of samples) | Banner announces +2.42 stops; positive `--exposure` saturates (tone anchors p99.9 at 0.90) | - |
| Render tonally faithful; dull look from dark capture | SYN F1253, F1293, F1341 | decided (cause is exposure, not stacking) | Capture 1.76 stops dark; four of seven stacks look good once exposed | - |
| A 1:1 crop as evidence | SYN F1825, F1846 | refuted (illustration, never evidence) | Orchestrator read one backwards | - |

## export and encoders

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| D5 resize in linear light before the tone curve | SYN F2006 | stopped (`STREHL_RESIZE_ORDER=linear-first` on a branch) | Glints dimmer (476 vs 558 nits); the 6-8 % loss did not exist (VERIFIED) | - |
| D6 one Web file for SDR and HDR (gain-map AVIF) | SYN F2010 | built, off by default per SYN; registry says `STREHL_GAIN_MAP=on` since 2026-12-16 (see contradictions) | HDR file on an SDR screen shows 0.51-0.53 of the light (MEASURED); shadows deltaE 1.4-3.5 | - |
| Closed-loop gain map on the encoder's reconstruction | SYN F2010 | proposed, never built | Estimated +78-111 % size (DERIVED) | - |
| Masters as print files (ICC, 300 dpi) | SYN F1893, F1916 | default on (blocker refuted: DELIVER-V6 masters carry both) | - | - |

## site delivery

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Site SDR visitors get the gallery's own tone map | SYN F2010 | stopped (recorded) | 0.82-0.85 of the light, 16-27 % less chroma (MEASURED by review) | D6 lane |

## desktop and UX

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Restoration says why it was skipped | SYN F1999 | default on (`STREHL_RESTORE_SAY_WHY=on`) | No pixel changes | - |
| Show the owner the gate knob's two ends | SYN F1176 | proposed, never built? (state unconfirmed) | "A continuum the owner cannot see is one he cannot choose on" | - |
| Quality switches off when the owner runs the tool | SYN F1741 | stopped (recorded; desktop strips `STREHL_*`, registry) | Five of six measured improvements were off by env default | - |

## storage and speed where they bound quality

| idea | where | state | evidence | reopen |
| --- | --- | --- | --- | --- |
| Store u16 CFA, never f16, never materialise aligned frames | SYN s3.1, s3.2 | default on (AGENTS invariant) | f16 gives ~8 LSB steps on 14-bit data | - |
| Warp cache keyed on filename and length only | SYN F1383, F1446, F1561, F1609 | stopped (repaired per SYN F1561/F1609; not re-checked) | Identical command lines produced different renders | - |
| Gaussian soft kernel (two passes) | SYN F1936 | refuted on cost (2.2x) | 56.3 -> 124.7 s at N=79 | - |

## Never built, still about image quality

capture and rig
- F2001 (SYN): calibration should not inherit the camera's ISO (survey at ISO 800 plans three stops fewer photons).
- F2003 (SYN): a hold rule "after the machine stops" (product cannot see the blower stop).
- F2005 (SYN): an absolute smear check (the in-group check cannot see a smear alike in every member).
- F2005 (SYN): retake as a cure for single-member smear in an otherwise still stack (untested).
- F210-F213 (SYN): blind hole/under-sampling detection and per-pixel reshoot criterion (state unconfirmed).
- s1 (SYN): "reshoot this" vs "retouch this" as a product output beyond the smear report.
alignment and placement
- F1221 (SYN): global coarse-to-fine scale ladder with no edge graph.
- F1180, F47 (SYN): better pairwise edge estimator (solver exhausted).
fusion and the fold
- F2002 (SYN): F-B depth-guided matched fusion after a depth product and plane variance scales.
- F1802 (SYN): re-parameterise the merge so no fixed exponent is needed (ARGUED).
- F985 (SYN): fixed null admission rule, candidate (ii), priced not built (estimator era).
- F1988 (SYN): an opacity estimate for see-through ghosts at thin occluders.
- F687 (SYN): treat censored (pinned) samples correctly in the average (state unconfirmed).
- registry `STREHL_VEIL`: build the veil stage on the pyramid backend.
- F1176/F848 (SYN): show the owner the selector-estimator knob.
four-shot assembly and demosaic
- F2000 (SYN): restoration gate keyed on the master's own noise; cutoff fitted once per gear (prerequisites for exact assembly).
noise
- F921 (SYN): model the blue plane's 0.84x conversion gain (state unconfirmed).
restoration and sharpening
- F2008 (SYN): Detail control with today's strength as its strongest step and softer steps below.
- F1999 (SYN): re-measure the old f/5.6 fit's source stack so it carries a screen (owner's store).
colour, tone and the ground
- F2009 (SYN): D3, hue held through the finish.
chromatic effects
- F1693 (SYN): whether CA measured with the CPL applies to captures without it.
export and encoders
- F2010 (SYN): closed-loop gain map on the encoder's own reconstruction (+78-111 % size).
defects
- F802 (SYN): pre-registered acceptance test for a defect subsystem (D_defect/D_control).

## Refuted or refused

- Chained alignment: 25 px corner error, coherent short-edge shrinkage (SYN F16, F43; M3, M10).
- Fixed single reference on deep stacks: 76/105 placed (SYN F46).
- Drift modelled against frame index; breathing scale prior in a lens profile: per-frame fit 3.6x better (SYN s4.1).
- R4 metacalibration and R5 blur-equalised edges: no held-out gain (SYN F177, F1097).
- Discard spans 1-2: max per-frame error 628.1 px (SYN F1408).
- Stopping the output enlargement: -0.0030 dex (SYN F1459).
- Plain argmax: 1.253x a single frame's noise, cause proven by placebo (SYN F19, M2-V).
- Multi-frame Wiener deconvolution core merge: headroom 1.0014 +/- 0.0184, rings (SYN F1650, F1731, F474).
- OTF self-calibration from the through-focus curve: 1.87-2.15x over (SYN F1652).
- Two-layer occlusion unmixing via bimodality: side-lobe of one depth (SYN F968, F969).
- Halo correction stage: removes veil, adds worse artefact, author recommends against (SYN F1275, F1352).
- Halo as misregistration or resampler artefact: 92 % predicted vs 6.6 % seen; unchanged across kernels (SYN F1299, F1375).
- Four occlusion rules for the antenna ghost: harm or no effect (SYN F1988).
- Outlier/robustness masks (average and election stages): texture, not motion; killed five times (SYN F1189, F1770, F1774).
- Robust election: 21.5x harder on a still stack (SYN F1750).
- Confidence-dependent exponent; per-band gate floor scale; larger fixed exponent (SYN F1844, F1963, F1795).
- Dilution hypothesis for deep stacks (SYN F1838, F1843).
- Matched fusion F-A: refused for now (SYN F2002).
- Session fusion with the new selection: black +11 %, glow 1.16x (SYN F1993).
- RGB-domain fusion instead of re-mosaic: chroma 1.48-1.8x (SYN F1987).
- Hamilton-Adams demosaic (landed, reverted); CDIFF2 (artefact clause) (registry; SYN F1422).
- Axial CA per-channel focus offset: fringes 2-3.5x worse on two targets (SYN F1992).
- Scalar CA constant; intensity-matching, LK and NCC CA estimators (SYN F1570, F1991).
- Refusing frames pinned at the pixel: 30-238x collateral (SYN F684).
- gain_only noise correction: worse than nothing (SYN F1191). DSNU term, row/column FPN: immaterial (SYN F674, F676).
- Flats dust map and M71 dust mask (border artefact); hot-pixel arm null (SYN F1856-F1858).
- Unscreened stored-fit stand-in for short stacks (SYN F1999). R3 aperture target (owner, SYN F2008).
- D5 linear-first resize: glints dimmer (SYN F2006).
- Retakes on a shaking stand (SYN F2005); fan as shake source (SYN F2004); exposure splitting at fixed light (SYN F240).
- tenengrad-sq, dual-radius focus, box max (SYN F104, F106, F101).
- Uniform focus step: costs 18-108 % held-out accuracy (SYN F1181).

## Measured facts

Optics and rig (A7C II corpus unless marked)
- Composed lens: FE 100mm F2.8 Macro GM + 2x Viltrox; LensType3 33094 names the +2x path (SYN F26, F1147; MEASURED).
- Magnification m = 2.7198 +/- 0.36 % (SYN F1151; MEASURED). Pupil magnification p in [1.31, 1.94] (SYN F1152; DERIVED). Bellows factor B 2.41-3.06 (SYN F27; MEASURED).
- At marked f/5.6 wide open: N_eff 13.5-17.2, cutoff 106-135 cy/mm above Nyquist 97.66, MTF at Nyquist 0.026-0.165 (SYN F1153; DERIVED). A7CR: N_eff 13.1 (docs/a7cr-status.md, not SYN; MEASURED).
- EXIF FNumber is the marked aperture, not bellows-corrected (SYN F28; VERIFIED).
- DoF 18.7-23.8 um at c = 1 px vs mean step 42.2 um; step drifts 32.35-49.36 um/frame (SYN F1154, F1159; MEASURED/DERIVED).
- Optical cutoff not identifiable from existing captures; no aperture bracket on a fixed subject (SYN F1182, F1183).
- Rig (A7CR): furnace smears frames; still again 10-12.3 min after stop; hold settle 900 s (SYN F2003; MEASURED/ARGUED). Fan: no sign (SYN F2004). Shaking night: 358/392 frames softer along y (SYN F2005).
Sensor (ILCE-7CM2)
- Gain g = max(ISO, base_iso)/436.8; measured 0.3273 at ISO 160 vs 0.3663 (-10.7 %) (SYN s4.1, F550, F585; MEASURED). ISO 50 is a pull at base-100 gain.
- Second base ISO 400: read noise 4.20 -> 1.47 e- (SYN F14); high mode measured ~1.24 e- (SYN F557). White level 15360 usable, 16383 container (SYN F14, F681).
- Shot-noise limited across the usable range; read noise binds below 0.014-0.044 % of full scale (SYN F241; MEASURED).
- Blue plane conversion gain 0.84x of greens at every ISO (SYN F921; MEASURED). PRNU kappa 0.3096 % (SYN F1062; MEASURED). DSNU 0.05 % of variance (SYN F674).
- No banding; FPN isotropic (SYN F93, F676). Defects 0.0414 %, 99.8 % singletons (SYN F785, F787). Dust 0.035 % of a plane, median depth -3.4 % (SYN F1067).
- Noise model predicts real per-frame noise to 0.54 % (SYN F1330); dark spread under-predicted 20-30 % (SYN F1320).
Stacks, drift and exposure
- Scale drift per stack: -1.012 %, -1.835 % (SYN F1, s4.1); bee-3 track 232.7 px over 299 frames (SYN F1177). Scale centre (-22, -113) px (M3).
- Alignment floor 6.76 px held-out on 105 frames; bee-3 11.56 px (SYN F46, F1180). Solve applied 54.3 % of drift on bee-3 (SYN F1295). Placement jitter median 0.48 px (SYN F1435).
- Photometric drift 2.88-8.93 % ptp, not predicted by EXIF (SYN F180, F181); 3.2-8.4 % on M93 (SYN F1633).
- 19 of 23 corpus stacks under-exposed, median +2.01 stops (SYN F1257). Reference stack 2.4x oversampled (SYN F13).
- Corpus noise-limited at 0.25-0.48 cyc/px on linear develops, real detail below 0.25 (SYN F1829).
Merge behaviour
- In detail regions n_eff = 1 at every gate (SYN F1393); textured tiles at N=299 n_eff 1.19 (SYN F1838); pyramid in selecting regime for nearly every mid-frequency coefficient (SYN F1849).
- Gate costs +0.104 px of blur over its whole range; not the softness (SYN F1196, F1290). Near-selector sharper by 0.50-0.74 px on 6/8 cells (SYN F813).
- Halo width = focus window: rim w50 10.0 px vs radius 13 (SYN F1703). Frames darkened -26.5 % in a 2-22 px annulus; the halo is a missing veil (SYN F1403).
- Resample: +7.35 % enlargement (SYN F1289); 97 % of the ruler's high-frequency deficit is the resample (SYN F1305); Lanczos-3 +0.083-0.099 dex at 2.5-3.5x wall (SYN F1466, F1474).
- Lateral CA red -258 to -611 ppm per capture, translation up to 0.3 px (SYN F1989); axial: red/blue focus 0.4-1.9 frames nearer than green (SYN F1992).
- Four-shot (A7CR): old witness read shifts 1.28-1.37x high on product stacks (SYN F1996).
- C1 at equal capture time (3.2 s vs 1 s): detail level, noise power 0.70 (SYN F2001).
- Speed: 22.58x faster than align_image_stack+enfuse, 4.21x than focus-stack on 105 frames (SYN F1792).
Instrument traps (bound every quality claim)
- Gradient energy and raw high-band energy read noise as sharpness at this magnification (SYN F1273, F1439, F1359).
- Every correlation metric is blind to a merge that low-passes itself (SYN F617); sigpow refuted (SYN F695-F706).
- Flat-ROI spatial-sd ratio under-reported a 6.3x noise explosion (SYN F469, F733); use `flat_ratio`.
- PIL silently reads 16-bit RGB TIFF as uint8 (SYN F1302, F1615); quantisation is correlated across frames (SYN F1733).
- A flat field is not a null subject (SYN F1827); a 1:1 crop is illustration, never evidence (SYN F1825).
- Byte-freeze suite did not cover the pyramid backend until F1982 (SYN F1909, F1977, F1982).

## Owner decisions and taste

- "don't overfit to anything specific to my setup" (binding) (SYN header rev 4, s4.1).
- "probably measure before building" (SYN s8).
- Rail capture deferred; MFSR out of v1 (SYN s9).
- On the selector-estimator trade: "ship BOTH, as an optional mode"; "one exposed knob" (SYN F848, F1176).
- "deciding this late means rewriting the merge once" (SYN F1133).
- Complaints: "those stacks don't look too good yet" (SYN F1297, F1344); halos made earlier output "entirely unusable" (SYN F1841); "horrible" verdict on correctly exposed masters (SYN F1819).
- CPL on foam: "probably. i doubt i would've removed it." (SYN F849).
- Multi-stack sessions behind an off-by-default build feature (SYN F1995).
- Per-capture CA refinement default on, owner decision 2026-11-03 (registry `STREHL_REFINE_CA`).
- Stored fit for short stacks: yes, night of 2026-12-11 (SYN F1997). Windows-first: yes, 2026-12-12 (SYN F1996). Heating hold 900 s: yes, 2026-12-13 (SYN F2003).
- R3: "i prefer today's in both crops." (SYN F2008).
- Relief: "I would make it an option in Develop. it's a tradeoff." (SYN F2009). Body lift never a default (Q47, SYN F2009).
- D2: no control for what an existing control already does (SYN F2006).

## Contradictions

- SYN header "Status: Proposal ... Nothing here is built" vs every later fact (built, shipped). The header is stale.
- Never demosaic (SYN s1 (2), s3.1) vs the shipped `--srgb` path demosaics with Malvar (SYN F1378, later) and `STREHL_DEMOSAIC=malvar` (registry).
- "Do not model drift against frame index at all" (SYN s4.1, M3) vs registry `STREHL_ALIGN_SCALE=auto` (Chebyshev degree 3 kept if held-out within 5 %), later code.
- Aperture: SYN F133 favours marked f/5.6 (modulation 0.35-0.54 vs f/11 0.00-0.17); F139 says do not advise f/5.6 without an aberration term. Later rig work (docs/a7cr-status.md, 2026-11-28 onward; frontier C4) makes f/8 the product default with more detail than wide open. SYN has no A7CR aperture row.
- HDR co-bracketing "do not default" (SYN F243, F434) vs highlight groups fused by default (`STREHL_HIGHLIGHT_FUSION=on`, registry, later).
- Lateral CA "stays off by default" (SYN F1663, F1783) vs per-capture refinement shipped default on (SYN F1990, later) and `STREHL_FIX_CA=on` (registry note says its old `off` entry was wrong).
- Photometric: M116 keep-off (SYN F1639) and open q203 (SYN s10) vs `STREHL_PHOTOMETRIC=on` (registry, later). Also SYN F1201 rules the correction gain-only (no offset) while the registry note calls it "per-frame affine".
- Deeper stack makes flat fields 17 % noisier (SYN F1820, pre-ensemble merge) vs halving the plane count raises defocused-area noise 1.6-2.0x (SYN F2011, later); F2011 itself notes the opposite direction.
- Reference stack 2.4x oversampled (SYN F13) vs owner stacks under-sample DoF 1.8-2.3x (SYN F1159, later; depends on the chosen c) vs every second plane holding on the A7CR (SYN F2011).
- D6 gain-map AVIF "built and off" (SYN F2010) vs `STREHL_GAIN_MAP=on` since 2026-12-16 (registry, later).
- SYN s8.1 item 6 still says R5 is "open and unrefuted" while SYN F1097 (M78) kills it; the same item notes R4 was corrected the same way.
- Dust undetectable from subject stacks (SYN F232) vs the photographs find real motes (SYN F1856, later).
- MTF at Nyquist "exactly zero" (SYN F12, F1149) vs 0.026-0.165 once p is measured (SYN F1153, later).
- Clipping-free stacks (SYN F202) vs 113MSDCF clips (SYN F680, later). `--exposure` works (SYN F1793) vs inert (SYN F1796, later).
- Lanczos-3 "largest single gain" (SYN F1420) vs +0.083-0.099 dex (SYN F1466) and M85's retraction of its basis (SYN F1736), all later.
- SYN s9 scopes the A7C II + SEL100M28GM; the owner now shoots an A7CR (a7cr-status). SYN sensor constants are not A7CR constants.

## Thin ground

- Four-shot assembly: only SYN F1996-F2000; nothing on site lift, green-pair lift, zipper, member motion compensation.
- Exposure and highlights on the A7CR: nothing on highlight ladders, handover, glint layer, highlight knee or gamut knee.
- Colour, tone and the ground: nothing on ground keying to black, tone pin, wide gamut; colour matrix only as "missing, then added".
- Restoration: only short-stack and plan facts (SYN F1997-F1999, F2008); nothing on the restoration's own design, noise gate or glint carry.
- Export and encoders, site delivery: SYN F2006 and F2010 only.
- Desktop and UX: almost nothing (say-why, knob not shown).
- Capture and rig on the A7CR: SYN F2001-F2005 and F2011 only; nothing on tiled capture, XY stage, flash, managed power, warm-up.
- Alignment on four-shot (member 1, half resolution) and the in-focus alignment switches (`STREHL_ALIGN_INFOCUS*`, `STREHL_ALIGN_TILES`): absent from SYN.
