# Known ground from survey 2 (improvement opportunities, 2026-12-05)

Source: `docs/proposals/2026-12-improvement-opportunities-2.md` (here **S2**; section numbers are its own).
Item prefixes are S2's: I instruments, V capture, L light, A alignment and optics, E merge, C host, X desktop,
D outputs, B bench, Z process, F host defects. Beware: the frontier plan reuses C1-C8, D1-D9, F1-F5, R1-R5, P1-P6
with other meanings; here a frontier id is always written "frontier C5" and so on.

Short names for records (all under the repository):
- **impl-1205**: `experiments/opportunities-impl-2026-12-05/README.md` (S2's own implementation round, 12-05/06)
- **night-1207**: `experiments/night-2026-12-07/` (README, `rig.md`, `capture.md`, `drift.md`, `glints.md`, `gs3.md`, `desktop.md`)
- **dec-1207**: `experiments/decisions-2026-12-07/README.md` (+ `aperture.md`, `gs4.md`)
- **sw-1207**: `experiments/software-round-2026-12-07/` (`a23.md`, README)
- **audit-1208**: `experiments/audit-2026-12-08/README.md`; **fix-1209**: `experiments/fixes-2026-12-09/` (README, `rig.md`)
- **frontier**: `docs/proposals/2026-12-image-quality-frontier.md`; **fr-impl**: `experiments/frontier-impl-2026-12-10/`
- **reg**: `C:\strehl-scratch\impl\qh-ground\registry.md` (from `scripts/check-defaults.py`)

## capture and rig

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Choose the aperture by measurement; stop down to f/7.1-f/8 | S2 V1, 3.4, 15.2.1 | default on | f/8 default + calibration compares f/5.6/f/11 on the subject (`strehl aperture-check`), dec-1207 aperture lane, rig-verified (VERIFIED); V1(a) matte target run 12-09: f/8 B2 x1.75 (fix-1209 rig 2, MEASURED) (default: code, focus_offset.rs `AperturePreference`) | a lens or magnification where the compare picks otherwise |
| V1(a) converter-off aperture pair: is the wide-open loss the converter's? | S2 V1(a), 15.2.2; frontier 10 "The converter", R4 | deferred by the owner | frontier: "only if the owner is willing to change the set-up; not needed for R1 to R3" | owner changes the set-up |
| f/7.1 rather than f/8 | S2 V1 (f/7.1 = 4/5 of f/8's gain) | refuted by measurement | fr-impl `c4-pair.md`: as a finished picture f/7.1 not better than f/8 (MEASURED); frontier C4 "f/8 stays" | after frontier R1-R3 restoration work |
| Thermal protocol: warm the camera before plane 1 | S2 V2, B1, 15.2.3 | default on | warm-up rule "Drift" < 0.2 px/min (13.7 min after switch-on), night-1207 capture.md; slider dec-1207 ui (default: code + ledger night-capture-2026-12-07) | law at closest focus did not settle (fix-1209 rig 1) |
| Sentinel planes (first/mid/last re-shot mid and end) | S2 V3, C2, 15.2.4 | built, off by default | night-1207 rig: changes no larger than the lens's move-to-move scatter (+-20 ppm, +-1.5 units) (MEASURED); capture.md "Default: off" | a stack started cold, or a finer step |
| Follow the creeping focus (correct commands by measured rate) | S2 V4, A26 | refused on evidence | dec-1207 3.1: ~5 units per 19-min stack, 0.864 vs 0.862 of peak, no image gain (ARGUED from MEASURED/DERIVED) | steps under ~3 units or hours-long stacks |
| Focus offset per aperture for stopped-down frames (guide frames, marks) | S2 V5, A29 | default on | "Focus follows the aperture", table f/8 -11.5, f/11 -13.6 units (data from S2 3.4), night-1207 capture.md (default: code focus_offset.rs) | table measured at life size only; see Contradictions |
| Store the offset measured at calibration | dec-1207 3.3 (from V5) | refused on evidence | measured inside each compare, storing gains ~0.2 % (DERIVED) | n/a |
| Surface normals from how a glint slides with defocus | S2 V6, D7 | proposed, never built | pooled shear only (MEASURED); E14 premise refuted weakens D7 | a matte-free mirror subject with compact glints |
| Interleave lighting/polarisation states inside the plane | S2 V7, E20 | proposed, never built | 0.35 px non-similarity residue between passes 46 min apart (MEASURED S2 3.1) | switched lights (L17) |
| Plan the step from the measured defocus law | S2 V8, A22 | built, off by default | frontier C2 measured-step planner `plan.step` off; "Offer the measured step" option off (fr-impl README state 12-16) | owner's yes after rig night |
| Watch for parts of the specimen that move | S2 V11, I14 | proposed, never built | needs V3 sentinels (off) | sentinels on |
| Short symmetric bracket around a detected plane (levelled wing) | S2 V12 | proposed, never built | - | flat subjects |
| Two apertures in one stack, merged band by band | S2 V14 | proposed, never built | ARGUED only | f/8 gain small below 0.06 cy/px (4-7 %) |
| Capture that knows how warm it is, orders parts by temperature | S2 V15 | proposed, never built? | warm-up chip and wait are the warm-up rule (default on); ordering a multi-part job by warmth not found (state unconfirmed) | - |
| Pulsed light as global exposure inside the all-rows-open window | S2 V16, L19 | proposed, never built | readout ~101 ms DERIVED (frontier photometric.md 3) | flash or switched emitters |
| One capture program the host runs (shot list) | S2 C1 | default on | program layer (WarmUp, Plane, Sentinel), existing plans identical (VERIFIED), night-1207 capture.md | n/a (roles, reversals, ISO per step not built) |
| Interleaved odd/even passes | S2 C3 | proposed, never built | only sound after warm-up (DERIVED) | - |
| Matched dark frames at end of every run | S2 C4 | proposed, never built | frontier P2 noisy-site map parked off on branch; frontier 9.2 "hot-site repair: not to build" | lifts showing trails (frontier 10) |
| Magnifier raster in calibration (live vs RAW focus offset) | S2 C5 | proposed, never built? | (state unconfirmed) | - |
| Verdicts that extend/infill a run | S2 C6 | proposed, never built | - | - |
| Photometry per RAW on the Pi (clip counts, frame mean) | S2 C7 | proposed, never built | frontier C5 records lamp watts per group (`data.lamp`), not frame photometry | - |
| Wait for quiet (pause on slip rate) | S2 C8 | proposed, never built | different mechanism built: frontier C8 heating holds (on, owner's) and C3 stillness from RAWs | owner walking-about stacks |
| Exposure time of every member from camera events | S2 C13 | default on | found mostly present; only absolute start time missing (impl-1205 C17 section) | - |
| Minutes since camera power-on in journal | S2 C15, B1 | default on | `camera_power {on_for_s, known}` on the Pi 87ac9d425 (VERIFIED) | - |
| Watch the lamp for the whole run | S2 C19 | proposed, never built? | frontier C5 lamp history per group exists; a dark-group verdict not found (state unconfirmed) | - |
| Name camera properties by difference (stabiliser state) | S2 C25 | proposed, never built | - | B3 question |
| F1 retake with per-position shutters stops run | S2 F1 | default on | fixed c90626ba0, test (VERIFIED) | - |
| F2 highlight reaction dropped silently | S2 F2 | default on | fixed, journalled (VERIFIED) | - |
| Find which camera state makes the heat | S2 B2 | stopped (answered in part: being on is most of it) | idle with live view warms ~like capturing; capturing adds walk (night-1207 rig, MEASURED) | per-state runs (live view off, IBIS) |
| Is the walk the stabiliser's zero? | S2 B3 | proposed, never built | ARGUED only | B7 witness, rotated body |
| Commission the rigid frame before/after with a script | S2 B4, I11, Z8 | proposed, never built | no record of a "before" run | frame arrives |
| What the frame should/should not fix | S2 B5 | proposed, never built | DERIVED expectation only | frame built |
| No lamp shield for drift | S2 B6 | decided by the owner | v3 frame drops the shield; lamp-off interval changed no trend (MEASURED S2 3.1) | - |
| Global-shutter witness camera; laser speckle tilt | S2 B7, B8 | proposed, never built | - | - |
| Hang isolation, never a 1.5-3 Hz isolator | S2 B9 | proposed, never built | - | - |
| Act on tilt advice (shim; goniometer) | S2 B10 | proposed, never built | - | levelled wings |
| Temperature/humidity per stack | S2 B11, C17 | proposed, never built | maker-note temperature not found (impl-1205 C17) | - |
| Flocked light trap for the ground | S2 B13 | proposed, never built | frontier 9.1: "a black trap in the frame would settle" the ground's light | owner's taste for pure black |
| Immersed mode; objectives beyond this lens | S2 B15, B16 | proposed, never built | close-tile record: objectives only from 10x | tiling resumes (parked by owner 12-17) |
| Lighting kept as data: directional channels, scout, rim light, shadows as depth cue | S2 L1, L5, L10, L11 | proposed, never built | none tried on the rig (S2 7) | switched lights |
| Programmable screen as light (normals on mirror cuticle) | S2 L7, L9 | proposed, never built | - | - |
| Circular-polariser test on the scarab | S2 L12, 15.1 step 0 | proposed, never built | later rigs used crossed linear polarisers on the weevil (fr-impl rig-night7), not the L12 test | owner has film |
| LC rotator / turned polariser | S2 L13 | proposed, never built | - | - |
| Narrow-band channels (reflectance cube, blue detail, membrane thickness) | S2 L14, L15, L16 | proposed, never built | glints carry almost no blue (MEASURED) | - |
| DC switched emitters, flash-sync clock, segment light, coaxial and ring fill, patterned transmitted light | S2 L17, L18, L21-L24 | proposed, never built | flash decision stays with owner (frontier 10) | owner buys light |
| Emitters by measured CRI >= 95 | S2 L20 | proposed, never built | - | R3 lamp replacement |
| Log lamp spectrum | S2 L25 | proposed, never built | - | - |
| Fringe projection | S2 L26 | proposed, never built | - | smooth-surface depth |
| Lamps under-fill the lens cone (pupil fill) | S2 L27, I9 | proposed, never built | as a standing check; glints lose 44 %/69 % vs body 53 %/78 % at 1/2 stops (MEASURED) | dome or diffuser change |

## exposure and highlights

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Bounded row-time term for short highlight members | S2 A23 | built, off by default | `STREHL_HIGHLIGHT_ROW_TERM` off (reg); +0.13-0.21 px at held-out glints but glint cores 0.0 % / -4.7 % chroma; +35 % wall; premise stale (no free field by default) (sw-1207 a23.md, MEASURED) | an image metric that moves |
| Register short group to long partner knowing what differs | S2 A24 | built, off by default | "adds little beyond the row term" (sw-1207 a23.md) | with A23 |
| Per-colour exposure ratio kept and checked | S2 A12 | proposed, never built | - | hue step on hand-over ring seen |
| Ratio series as lamp/shutter record, fallback k(t) | S2 A13 | proposed, never built | lamp record built differently: frontier C5 `lamp-check` (calibration check off by default) | - |
| Glint veil spread from the exposure pair, subtract | S2 A14, I10 | refused on evidence | frontier 9.1/9.2: lens tail at diffraction from 5 px; "glint-skirt subtraction: not to build" (MEASURED by reviewer); GS4 veil 0-4.6 % of body, gate failed (dec-1207 gs4) | a subject with a visible veil |
| Rungs on whole lamp-ripple periods | S2 I12 | built, off by default | frontier C5 rung rule, "Short groups off the lamp's ripple" off (fr-impl c5.md, code) | banded short rungs seen |
| Exposure tiers by pulse width under one shutter | S2 L19 | proposed, never built | needs L17, L18, readout (I3) | more light |
| Exposure ladder (first-survey N13) met the camera | S2 4.1.3 status | default on | `STREHL_HIGHLIGHT_LADDER` on (reg); clipping gone on the scarab (impl-1205 N13) | - |
| Highlight clipping as the cause of glint damage | impl-1205 E14 section | default on | the ladder answers it; 1.45 % of subject pinned at 1/15 s (MEASURED) | - |

## alignment and placement

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Capture time / warm-up law as placement prior | S2 A1, A25 | refuted by measurement | night-1207 drift.md: held-out census unchanged on four stacks; time is a function of focus in a monotone sweep (MEASURED) | a law fitted to sentinels or a closing group |
| Scale drift read as focus creep, corrected | S2 A26 | refuted by measurement | 36 s retake ~3 ppm, 0.009 px at corner (DERIVED, drift.md) | long multi-pass captures |
| Superseded retakes as free twin pairs (instrument) | S2 A2, I1, Z5 | proposed, never built | C16 `strehl run-report` lists superseded groups (built, report only) | - |
| Closing group separates scaling centre from drift | S2 A3 | built, off by default | = sentinels (off) | - |
| Fitted scale track as focus encoder | S2 A4 | proposed, never built | lens breathes linearly 12.64 ppm/unit, fitted tracks fail GA5 gate (night-1207 rig, MEASURED) | - |
| In-focus masks rebuilt from the new map (second pass) | S2 A5 | built, off by default | `STREHL_ALIGN_INFOCUS_PASSES=2` (code); census 0.539 vs 0.539, +11.6 s (impl-1205, MEASURED) | frames > 1 cell apart and a census gain |
| Frame j's mask read where its band is | S2 A6 | default on | `STREHL_ALIGN_INFOCUS_MASK` shifted (code align-infocus.rs); census 0.532 -> 0.523 green scarab (MEASURED) | - |
| Decompose the tile residual field (kappa) | S2 A7 | proposed, never built | - | - |
| Glints out of every similarity fit | S2 A27 | default on | pre-existing GA glint mask `STREHL_ALIGN_GLINTS=mask` (reg); S2 adds the measured reason | alignment on highlight tier |
| Engine carries aperture offset for guide frames | S2 A29 | default on | `guide.json` keeps `position`, adds `lens_position`, `focus_offset_units` (night-1207 capture.md) | - |
| Depth/priors by position, not plane index | S2 E8 | proposed, never built | related `STREHL_DEPTH_PEAK_FOCUS` off (reg) | uneven ladders |
| Placement correction before the fold (not S2; audit row 3) | audit-1208, fix-1209 placement | stopped | gain at most ~0.5 % of B2 (fix-1209 README) | - |

## fusion and the fold

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Remove the 1 DN^2 clamp on the noise unit | S2 E1 | built, off by default | `STREHL_NOISE_UNIT_MIN` default 1.0 (code pyramid.rs); ground noise 0.51-0.99 but bright bars dimmer, subject 0.993 lowest ring (impl-1205, MEASURED) | a pool-balanced version (impl-1205 next step) |
| Ensemble gate thresholds scale with depth | S2 E2 | default on | `STREHL_ENSEMBLE_N_REF` 17 (code); ground noise 0.35-0.98, signal 1.000 (MEASURED) | - |
| Report measured noise unit per band | S2 E3 | default on | 734175c38; reads the clamp on dark ground, not a 4x model error (impl-1205, MEASURED) | - |
| Scale the floor by the measured unit (E3 apply) | S2 E3 | refused on evidence | `STREHL_BAND_NOISE_SCALE`: +0-3 % subject detail for 2-2.5x ground noise; "the ground must stay black" (MEASURED) | E4's green twin as a true unit |
| Elect on neighbours only (remove self-bias) | S2 E5 | refused on evidence | `STREHL_ENERGY_LOO` off (code); cross power 0.67-0.95, localisation lost (MEASURED) | - |
| Elect on one green of each pair, apply to other | S2 E5 (stronger arm) | proposed, never built | needs a second luma through the fold (impl-1205) | - |
| Per-pixel reliability map from half-stacks | S2 E6 | proposed, never built | frontier D7 noise map "not started" (frontier 14.5) | - |
| Write in-render half-stacks for the harness | S2 E7 | built, off by default | `STREHL_HALVES_DUMP` diagnostic, 9cd81f5f7 (impl-1205) | - |
| Exact cropped re-render | S2 E9 | proposed, never built | - | - |
| Weight clamp floor exp(-60) (no subnormals) | S2 E10 | default on | `WEIGHT_LN_MIN` -60; 48 ppm moved > 1 DN (MEASURED); byte-freeze re-baselined 63cd12cb7 | - |
| Device self-test covers device finish | S2 E11 | default on | mutation caught (VERIFIED, impl-1205) | - |
| Merge facts as stored events (E13 second half) | S2 E13 | proposed, never built | first half (log contract test) default on | - |
| Glints as own layer at own depth | S2 E14 | refuted by measurement | glint focus +1.1 planes (se 0.2), +1.16 (se 0.05), +0.39 (se 0.02), no growth with size (impl-1205, night-1207 glints, MEASURED) | a subject with compact glints far from surface |
| Glint layer drawn from own focus (successor, specular GS3) | night-1207 gs3, sw-1207 gs3b, round-1208 | default on | `STREHL_GLINT_LAYER` depth, RESTORE=split (reg); glint size 2.12 -> 1.04 scarab (MEASURED) | - |
| Layered fit at bristle crossings | S2 E15; frontier F4 | stopped | F4 closed: not visible at native scale (fr-impl f4-proto) | F1 lands |
| Suppress weakly supported nearer picks (halo) | S2 E16 | stopped | no visible halo at 1:1 on owner's render (impl-1205, OBSERVED) | a subject with a visible rim |
| Front- and back-priority renders | S2 E17 | proposed, never built | - | - |
| Merge settings by contact sheet on a region | S2 E18 | proposed, never built | needs E9 | - |
| Per-plane exclusion masks before fusion | S2 E19 | proposed, never built | - | - |
| One election replayed over several lightings | S2 E20 | proposed, never built | needs L1 | - |
| Aperture consistency as occlusion detector | S2 E21 | proposed, never built | - | - |

## four-shot assembly and demosaic

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Motion inside a base member from tier variance | S2 A8 | proposed, never built | small: 2-5 % contrast at sampling limit (DERIVED); fix-1209 R2: 1/8-1 s keep same B1/B2 (MEASURED) | - |
| Compare member sharpness, weight by it (ref member not exempt) | S2 A9 | proposed, never built | frontier frame-blur smear report on from 16 planes (`STREHL_FOLLOW_SMEAR` auto, reg) is a report, not a weight | - |
| Pool member fits: the shift mechanism's fixed part | S2 A10 | proposed, never built? | fixed roll 8-21 µrad (MEASURED pointer); frontier P4 offsets windows-first default on is per-group (reg) (state unconfirmed) | - |
| Keep the signed green difference in the witness | S2 A11 | proposed, never built | frontier: witness reads pair shift 1.28-1.32x too high (frontier 9.1) | - |
| Fold a colour's four site planes lifted (zipper fix) | S2 4.1.3 status note | default on | `STREHL_SITE_LIFT` on, `STREHL_GREEN_PAIR_LIFT` on (reg) | - |

## noise

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Green pair half-difference as a model-free noise twin | S2 E4 | proposed, never built | frontier 9.1 refutes only the single-RAW lattice version on in-focus planes | E3 apply revisited |
| Noise model checked on every capture (twin PTC) | S2 I8 | proposed, never built | - | - |
| Hot-site thermometer in every frame | S2 I13 | proposed, never built | rig scripts only (`hot.py`); 2.4x hot-site rise over warm-up (MEASURED) | - |
| What is in the ground (dark, scatter, veil) | S2 I10 | refused on evidence | frontier 9.1: ground light 0.2-0.5 % of frame mean, subtraction not built; hot sites/rows do not reach the master (MEASURED) | black trap capture |

## restoration and sharpening

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Split the cutoff fit by direction and field | S2 A15 | stopped | dump only (`STREHL_OPTICAL_RESTORE_DUMP`); one number does not hold by direction (0.096, 0.064), field softens outward; estimator unstable, scarab at ceiling (impl-1205, MEASURED) | a known target (A28) |
| Spectra on linear data, filter on square root | S2 A16 | proposed, never built | - | - |
| Point sources through focus (bead tape, ball bearing) | S2 A17 | proposed, never built | razor at closest focus failed edge gate (fix-1209 rig 2) | frontier transfer ladder session |
| Blue's low contrast = axial offset? | S2 A18 | proposed, never built | frontier F3 (red/blue at own focus) parked off on branch, not on main (fr-impl) | - |
| Measured blur field with aperture axis as lens profile | S2 A28 | stopped | from glints not possible: 0 isolated of 159 compact (impl-1205, MEASURED); re-proposed as frontier R1-R3 (R3 off on branch) | slanted edge at scarab set-up |
| One defocus number ties widths, discs, step advice | S2 A22 | proposed, never built | disc 0.17 px/unit predicts 60 vs 68 units (MEASURED) | with V8/frontier C2 |
| Short stacks restored from a screened stored fit (follows A15's f/8 gap) | impl-1205 A15; fr-impl restore-gear | default on | `STREHL_RESTORE_STORED_WHEN_SHORT` on (reg) | - |

## colour, tone and the ground

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| One black level, three zero clamps | S2 A20 | proposed, never built | frontier 9.2 "black correction: not to build" (under 2 % of darkest third) | - |
| Reflectance standards + scale in one frame per session | S2 D8; frontier D8 | proposed, never built | frontier D8 accepted "do it" (one chart frame); still "needs a capture" (fr-impl screen-rest) | owner shoots the chart |
| Uniformity figure per magnification | S2 D9 | proposed, never built | frontier R5 field flat to 1.2 % (MEASURED) | - |
| Black ground (the key) | owner taste; fix-1209 | default on | `STREHL_GROUND_REGION` robust, `STREHL_TONE_GROUND` on (reg) | - |

## chromatic effects

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Read Sony's shading/lateral colour/distortion tables from an A7CR file | S2 A19 | proposed, never built | - | - |
| Per-tile peak map from focus-step (axial colour, tilt, curvature) | S2 A21 | proposed, never built | - | - |
| Glints as axial-colour calibration | S2 3.3, 16 | refuted by measurement | red 4.8 units past green on glints vs 21-42 on texture; sign prediction failed (MEASURED) | - |
| Lateral colour as function of focus | S2 16 (earlier) | refuted by measurement | 0.02 px at corner (earlier record) | - |

## defects, dust and specks

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Pin and mount removal as a proposal | S2 D6 | proposed, never built | spot tool (dust dots by hand) is default on, dust only (fr-impl spot-tool) | - |
| Static and clean air between stacks | S2 B12 | proposed, never built | - | - |
| Preparation cards and timers | S2 B14 | proposed, never built | - | - |

## develop

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Light control in Develop from stored channels | S2 L1 | proposed, never built | needs L1 capture | switched lights |
| Relief plate (A-B)/(A+B); relit relief | S2 L2, L3 | proposed, never built | frontier D4 Relief (a local-contrast look) built off, different | two lit channels |
| Normals from lights fused with focus depth | S2 L4 | proposed, never built | - | - |
| Contact sheet of looks | S2 L6 | proposed, never built | - | - |
| Region recipes (sectional lighting) | S2 L8 | proposed, never built | - | - |
| Form removal on the depth map | S2 D3 | proposed, never built | depth map written by desktop renders (night-1207 desktop) | - |

## export and encoders

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Compress result.tiff losslessly | S2 E12 | default on | desktop only: `STREHL_TIFF_COMPRESS=deflate` set by desktop, CLI unchanged; 361 -> 97 MB, pixels identical (impl-1205, MEASURED) | - |
| Orthographic output and metric depth | S2 D1 | proposed, never built | ~3 % scale error near to far (DERIVED, pupil distance UNVERIFIED) | tilted ruled slide (µm per unit) |
| Sub-micron depth on textured surfaces | S2 D2 | proposed, never built | - | - |
| Masks and measurements as outputs | S2 D4 | proposed, never built | - | - |
| Glint curvature/normal map | S2 D7 | proposed, never built | E14 premise refuted | - |
| Resolution in cycles/mm per aperture on the slide | S2 D10 | proposed, never built | - | - |

## site delivery

Nothing in S2.

## desktop and UX

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| Checks outside the Stack inspector | S2 X1 | default on | night-1207 desktop.md | - |
| Capture events follow the stack | S2 X8 | default on | night-1207 desktop.md | - |
| "Why does this pixel look like this" | S2 X15 | default on | Why tab; desktop renders set `STREHL_DEPTH_MAP=on`, `STREHL_HIGHLIGHT_REPORT` (night-1207 desktop.md; engine default off per reg) | - |
| Rig log: quality across stacks | S2 X17 | default on | night-1207 desktop.md | - |
| Shoot again with that stack's settings | S2 X57 | default on | merged 7e6a01519 (impl-1205) | - |
| Failed render shows why; re-render on CPU | S2 X2, X61 | default on | merged 7e6a01519 | - |
| Loss budget per stack | S2 X16 | proposed, never built | audit-1208 did one by hand | - |
| "What would improve this picture" | S2 X21 | proposed, never built | - | - |
| Optics explained with this stack's numbers | S2 X22 | proposed, never built? | warm-up slider shows its trade-off (dec-1207 ui); no aperture figure (state unconfirmed) | - |
| Continue a stopped capture, re-register after power cycle | S2 X23 | proposed, never built | - | - |
| Capture on a time axis | S2 X26 | proposed, never built | - | - |
| Histogram on a black ground; ground as stated fact | S2 X33 | proposed, never built? | (state unconfirmed) | - |

## storage and speed where they bound quality

| idea in plain words | where recorded | state | evidence (label) | what would reopen it |
| --- | --- | --- | --- | --- |
| RAM spool size | S2 C12, F4 | refuted by measurement | live mount 2 GiB (impl-1205 C12, VERIFIED) | - |
| Saved long run cannot open | S2 X56 | default on | fixed, merged 7e6a01519 | - |
| Planted test inputs that carry the measured rig (glints, walk, readout shear) | S2 Z3, Z4 | proposed, never built | - | - |

## Never built, still about image quality

capture and rig
- V1(a)-converter (S2): one aperture pair with the 2x converter off (deferred by the owner; frontier R4).
- V6 (S2): surface normals from the glint slide through focus.
- V7 (S2): interleave lighting, polarisation and tiers inside each plane.
- V11 (S2): watch for specimen parts that move (needs V3, off).
- V12 (S2): short symmetric bracket around a detected plane.
- V14 (S2): two apertures in one stack, merged by band.
- V15 (S2): order a multi-part job by temperature (warm-up part built).
- V16 (S2): pulsed light inside the all-rows-open interval.
- C3 (S2): interleaved odd/even passes.
- C4 (S2): matched dark frames at the end of every run.
- C5 (S2): magnifier raster in calibration (unconfirmed).
- C6 (S2): verdicts that infill or extend a run.
- C7 (S2): photometry per RAW on the Pi.
- C8 (S2): pause on slip rate and resume when quiet (frontier C8 holds are a different mechanism).
- C19 (S2): lamp watched for the whole run, dark group caught (unconfirmed).
- C25 (S2): camera properties by difference (stabiliser state).
- B3 (S2): is the walk the stabiliser's zero (rotate body, B7).
- B4, I11, Z8 (S2): commissioning script, the rigid frame's "before".
- B7, B8 (S2): global-shutter witness camera; laser speckle tilt.
- B9 (S2): hung isolation if ever needed.
- B10 (S2): act on tilt advice (shim, goniometer).
- B11 (S2): temperature and humidity per stack.
- B13 (S2): flocked light trap for the ground.
- B15, B16 (S2): immersed mode; objectives/oblique mirror.
- I1, I2, I3, I4, I7, I9, I14 (S2): twin planes, row clock, LED readout time, glint star test per stack, focus repeatability/backlash, pupil fill, specimen stillness (rig scripts only; readout ~101 ms DERIVED by frontier).
- L1, L5, L10, L11 (S2): directional light channels, lighting scout, rim channel, small-lamp shadows as depth cue.
- L7, L9 (S2): programmable screen light; dark gaps.
- L12 (S2): circular-polariser test on the scarab.
- L13 (S2): LC rotator or turned polariser.
- L14, L15, L16 (S2): narrow-band reflectance cube; blue detail channel; membrane thickness.
- L17, L18, L21, L22, L23, L24 (S2): switched DC emitters, hot-shoe clock, segment light, coaxial, lit ring, patterned transmitted light.
- L20, L25, L26 (S2): CRI acceptance; lamp spectrum; fringe projection.

exposure and highlights
- A12 (S2): per-colour exposure ratio checked for black/linearity faults.
- A13 (S2): ratio series as lamp record and k(t) fallback.
- L19 (S2): exposure tiers by pulse width under one shutter.

alignment and placement
- A2 (S2): superseded retakes as twin pairs and estimator truth (with Z5).
- A4 (S2): fitted scale track as focus encoder.
- A7 (S2): decompose the in-focus tile residual field.
- E8 (S2): depth and priors by focus position, not plane index.

fusion and the fold
- E5-strong (S2): elect on one green of a pair, apply to the other.
- E6 (S2): per-pixel reliability map from half-stacks.
- E9 (S2): exact cropped re-render.
- E13-second (S2): merge facts stored as events with the render.
- E17 (S2): front- and back-priority renders.
- E18 (S2): merge settings by contact sheet.
- E19 (S2): per-plane exclusion masks.
- E20 (S2): one election replayed over lightings.
- E21 (S2): aperture consistency as occlusion detector.

four-shot assembly and demosaic
- A8 (S2): motion inside a base member from the tier variance difference.
- A9 (S2): member sharpness per axis compared and weighted.
- A10 (S2): pooled member fits, the mechanism's fixed part (unconfirmed).
- A11 (S2): signed green difference kept by the witness.

noise
- E4 (S2): green pair as a model-free noise twin.
- I8 (S2): noise model checked on every capture.
- I13 (S2): hot-site thermometer in every frame.

restoration and sharpening
- A16 (S2): spectra linear, filter on square root (dark side over-sharpened).
- A17 (S2): point sources through focus.
- A18 (S2): blue's low contrast as axial offset (frontier F3 parked).
- A22 (S2): one defocus number for widths, discs, step.

colour, tone and the ground
- A20 (S2): one black level, three zero clamps (frontier says black correction not worth it).
- D8 (S2; frontier D8 accepted): reflectance standards / chart frame.
- D9 (S2): uniformity figure per magnification.

chromatic effects
- A19 (S2): Sony's own shading, lateral colour, distortion tables from an A7CR file.
- A21 (S2): per-tile, per-channel peak map from focus-step.

defects, dust and specks
- D6 (S2): pin and mount removal proposal.
- B12, B14 (S2): clean air; preparation cards.

develop
- L2, L3, L4 (S2): relief plate, relit relief, normals fused with depth.
- L6, L8 (S2): contact sheet of looks; region recipes.
- D3 (S2): form removal on the depth map.

export and encoders
- D1 (S2): orthographic output and metric depth.
- D2, D4, D7, D10 (S2): sub-micron depth; masks and measurements; glint map; resolution per aperture.

desktop and UX
- X16, X21 (S2): loss budget per stack; ranked "what would improve this picture".
- X22 (S2): optics explained with this stack's numbers (unconfirmed).
- X23, X26 (S2): continue a stopped capture; capture on a time axis.
- X33 (S2): histogram on a black ground (unconfirmed).

storage and speed
- Z3, Z4 (S2): plants carrying measured rig behaviour; halo ground-truth stacks.

## Refuted or refused

- **E14 glints as own layer** (S2 9.4): refuted, glints focus +1.1 / +1.16 / +0.39 planes from the surface, spread at the null's, no size trend (impl-1205; night-1207 glints.md, MEASURED). The real fault (glints drawn ~2x area) went to GS3.
- **A1/A25 time law as placement prior** (S2 8.6): census unchanged on four stacks (night-1207 drift.md, MEASURED).
- **A26 creep in placement**: 0.009 px at the corner for a 36 s retake (drift.md, DERIVED).
- **V4 focus-creep compensation**: no image gain, ~5 units per stack, rate known to a factor of 2 (dec-1207 3.1, ARGUED from MEASURED).
- **E3 apply** (scale band floor by measured unit): ground noise x2-2.5 for <= 3 % detail; "the ground must stay black" (impl-1205, MEASURED). Also the "gate four times too noisy" reading is the clamp's artefact.
- **E5 leave-one-out election**: shared detail lost (cross power 0.67-0.95) (impl-1205, MEASURED).
- **E1 as default**: narrow bright detail on dark ground dimmer (8.6 -> 16.3 DN bar error) (impl-1205, MEASURED); kept as option.
- **A5 second in-focus pass**: census tie, +11.6 s (impl-1205, MEASURED); kept off.
- **A23/A24 row term as default**: no image gain, +35 % wall (sw-1207 a23.md, MEASURED).
- **A28 from glints**: 0 isolated compact glints on the green-and-gold scarab, 2 on the green scarab (impl-1205, MEASURED).
- **E16 halo suppression**: no visible halo at 1:1 (impl-1205, OBSERVED).
- **A14/I10 veil and ground subtraction**: lens tail at diffraction from 5 px; under 2 % of darkest third; GS4 gate 0-4.6 % (frontier 9.1-9.2; dec-1207 gs4).
- **Sentinels by default (V3)**: measure no more than lens scatter on a warm camera (night-1207 rig, MEASURED).
- **f/7.1 over f/8 (V1 follow-on)**: finished picture softer at f/7.1 (fr-impl c4-pair; frontier 9.1).
- **C17 temperature in the maker note**: not found; `Tag940e` 0x0b6b candidate unreliable (impl-1205, UNVERIFIED reading).
- **Lamp as drift cause; lamp shield; astigmatism; glints as axial colour; ripple from 1/1000 s frames** (S2 16, 3.5, MEASURED that day).
- **Ruled out by physics** (S2 16, DERIVED in external-techniques): Fourier ptychography on opaque subjects, sub-pixel super-resolution at 2.8x, burst accumulation at >= 1 s, structured illumination, confocal stereo, whole-stack inversion/radiance fields, colour-based highlight removal, coded apertures and kin, Hadamard lights, telecentric optics, coaxial deflectometry.
- **Ruled out by earlier measurement** (S2 16): variance-stabilised election, orientation-split/complex-wavelet election, temporal energy smoothing, inverse-variance sub-gate mean, tighter hull, stored breathing prior, longer settle, ISO for exposure, highlight groups only where glints are, Sony focus metadata prior, longer pixel-shift interval.
- **GA5 breathing sweep as magnification truth for the tracks**: gate fails on all four maps; lens breathes linearly 12.64 ppm/unit (night-1207 rig, MEASURED).

## Measured facts

Rig, camera, lens (S2 3, scarab, 2026-12-05, one evening, MEASURED unless marked):
- Picture walk after power-on: -4.3 + 7.3 exp(-t/5.5 min) px; tau ~6 min first warm-up; ~5 px total, almost purely vertical (S2 3.1).
- Camera off 10 min: walk +6.5 px, scale -54 ppm, returns 5.0 px in 7 min; lamp off 10 min changed no trend (S2 3.1).
- Scale rose 4.1-6 ppm/min for 46 min; residual after similarity 0.35 px rms at 46 min, 0.58 at far-defocus vs 0.24 in focus (S2 3.1).
- Focus creep 0.25 units/min with command unchanged (two methods, an hour apart); lens 16-18 ppm/unit (S2 3.1). Night-1207: 0.27-0.35 units/min, +13.1 (capturing) / +14.4 (idle) units in 40 min, unsettled (MEASURED). Fix-1209 closest focus: ~0.57-0.7 units/min, +25.7 units at 35 min (MEASURED).
- Hot photosites 5.2 -> 12.2 DN excess over warm-up (x2.4, ~8 K ARGUED); ground 5-7 DN above black at 2.5 s (S2 3.1, I10).
- Electronic shutter in all modes; ShutterCount stays 2 (S2 3.2; dec-1207 aperture).
- Fast motion 0.08-0.10 px rms, ~one cycle per readout; slow vertical wander 0.15 px at 1.6 s, 0.33 px at 8-13 s; costs 2-5 % contrast at sampling limit inside 2.5 s (DERIVED) (S2 3.2).
- Render stillness line: base members 0.057/0.051 px rms across/down, highlight 0.086/0.075 (impl-1205 I6).
- Readout ~101 ms, 16 µs a row (frontier photometric.md 3, DERIVED from 120 Hz ripple); ripple 1.5-3.2 % of light (DERIVED).
- Glints: in-focus variance 1.8 px² median (diffraction at f/13 ~0.7); disc grows 0.17 px/unit; no astigmatism to 0.65 half-diagonal; vertical focuses 2.7 units before horizontal (S2 3.3).
- Aperture, scarab body: f/8 1.12-1.35x amplitude 0.06-0.25 cy/px, f/7.1 1.10-1.27, f/6.3 1.05-1.10, f/11 = f/8; peak width f/8 1.11x (geometry 1.43) (S2 3.4).
- Best focus vs f/5.6: -5.5 (f/6.3), -7.5 (f/7.1), -10 to -13.3 (f/8), -13.5 to -13.8 (f/11) units, near life size (S2 3.4). At closest focus: -28, -42, -48, -61 to -66 (fix-1209 rig 2).
- Full stacks: f/8 subject signal 1.08-1.42 by ring, f/7.1 1.02-1.35, capture +19 % / +12 % (impl-1205 Aperture); butterfly f/8 fine rings x1.44-1.55 power after brightness correction (night-1207 rig); aperture-check on rig: f/8 1.37x f/5.6 fine detail, f/11 tie (dec-1207); closest focus matte PLA: f/8 B2 x1.75, f/7.1 x1.63, f/11 x0.71 (fix-1209 rig 2).
- Glint light per second at f/8, f/11: 0.56, 0.31 vs body 0.47, 0.22 (lamps under-fill the cone) (S2 3.4, L27).
- Idle vs capturing camera: walk -4.97 + 8.33 exp(-t/1.96) vs -8.36 + 9.66 exp(-t/6.3) px; dark current within ~10 % (night-1207 rig). Product warm-up law |walk| = 10.4 exp(-t/6.7 min) px, under 0.2 px/min at 13.7 min (night-1207 capture.md).
- Closest focus, heater off: warm-up did not settle in 35 min; scale ~10 ppm/min (fix-1209 rig 1; room cooling not separated, ARGUED).
- Lens move-to-move scatter ±20 ppm, ±1.5 units; breathing 12.64 ppm/unit linear (night-1207 rig).
- Sway: f/8 closest focus, 1/8 to 1 s keep B1 0.97-0.99, B2 0.94-1.02 of a frozen group (fix-1209 rig 3); furnace costs about a tenth of mid-band at 1 s and 3.2 s (frontier item 4, MEASURED).
- Read noise switches between ISO 320 and 400 (3.3 -> 1.4 e-) (frontier 9.1).

Merge (impl-1205, MEASURED):
- 135-frame pass averaged 19.6/0/0/0 % of bands 0-3 vs preview 69/59/29 %; E2 restores 64.6/54.8/12.5 %; ground noise ratio 0.55-0.98 at signal 1.000.
- Measured noise unit (default clamp): 0.27 band 0, 0.024-0.000 bands 1-5; unclamped 0.43-1.2.
- E10: 48 ppm of master samples moved > 1 DN.
- A6: in-focus census 0.532 -> 0.523 px (green scarab), 0.401 -> 0.403 (green-and-gold).
- A15: direction split 0.096 / 0.064 in cutoff; field softens 0.068-0.096 outward; scarab spectra at estimator ceiling 0.90.
- E14 / GS3: glint render size over own focus 2.12 -> 1.04 (scarab), 1.23 -> 1.04 (butterfly) with the layer.
- E12: result.tiff 361.3 -> 97.4 MB, pixels identical.

## Owner decisions and taste

- 2026-12-05: "make the aperture configurable" (impl-1205 Aperture).
- 2026-12-07 night: "warm up is fine if needed. should show in the UI/UX ... nine sentinel frames is fine -- should be an option, default on if results show it's worth it." (night-1207 README).
- 2026-12-07: "warm-up should be configurable with the tradeoff (information) shown ... continuous slider preferred"; "f/8 looks good as the default ... would be good for calibration to auto select correctly"; creep, stored offset, GS4 only "if it's worth it and gives an image quality improvement"; "no -- nothing that cossts shutter wear" (dec-1207).
- Ground must stay black: grounds for refusing E3 apply (impl-1205) and for the frontier's no Body control.
- 2026-12-10: "Aperture (C4). f/8 stays; do not offer f/7.1 to the calibration yet"; converter-off pair "only if the owner is willing to change the set-up"; lamp on for the session not built (frontier 10).
- v3 rigid frame drops the lamp shield (S2 B6).
- Tiled capture parked until an XY stage (2026-12-17, milestone ledger row frontier-tiled-step0-analysis; bears on B16, V13).

## Contradictions

- S2 ledger row (`docs/agents/milestone-ledger.md`, opportunities-2026-12-05) says "nothing implemented"; impl-1205 (12-05/06) built E2, E10, A6, E3 report, E11, E12, site lift and more, and has **no ledger row of its own**. Later.
- S2 A23 premise (short members get a free field) vs sw-1207 a23.md (12-07): already placed by translation by default. Later wins.
- S2 E3 "the gate runs near four times the true noise power" vs impl-1205 E3-apply (12-05/06): 0.265 measures the clamp. Later wins.
- S2 E10 prediction "all under 1 DN" vs impl-1205: 48 ppm over 1 DN. Later wins.
- S2 F4/C12 spool 1 GiB vs impl-1205: 2 GiB (deploy script printed the mount point). Later wins.
- Warm-up law: S2 (7.3 px, tau 5.5 min, 10.4 min to 0.2 px/min) replaced by night-1207 (10.4 px, 6.7 min, 13.7 min); fix-1209 at closest focus: no settling in 35 min (room cooling suspected). Latest is the least settled.
- Aperture focus offset: product table (from S2 3.4, life size) puts f/8 at -11.5 units; fix-1209 at closest focus measured -48. focus_offset.rs notes "measured near life size only"; the marks/guide-frame shift uses the fixed table (code). 12-09 is later.
- f/11: S2 3.4 "f/11 same contrast as f/8" (life size, scarab) vs fix-1209 closest focus f/11 B2 0.71 of f/5.6 and dec-1207 "f/11 a tie". Magnification differs.
- f/7.1: S2 "four fifths of f/8's gain"; frontier 9.1 (12-10) f/7.1 has more sensor detail at 0.27-0.33 cy/px than f/8 but finished picture is softer (c4-pair). Later decides for f/8.
- Stand as sharpness limit: S2 B5 "not the limit on a quiet night" vs audit-1208 row 6 (12 % of B3 between members at closest focus) vs fix-1209 R2 (nothing lost 1/8-1 s) vs frontier (furnace ~10 % mid-band). Different magnifications and disturbances; 12-10 latest.
- Fast motion: S2 0.08-0.10 px rms (single shots) vs render stillness line 0.051-0.057 px (base members, actuator term removed) (impl-1205). Different quantities.
- E4's idea in small form (two green lattices of one RAW as independent noise) used by S2 3.4's estimator; frontier 9.1 (12-10): lattice cross-difference holds scene content in focus, usable on defocused planes only.
- Registry note for `STREHL_GLINT_LAYER` still says "still off by default" while its default column says on (reg; round-1208 turned it on).

## Thin ground

- site delivery: nothing in S2.
- export and encoders: only lossless E12 and geometry products (D1-D10), none built.
- develop: only light-as-data ideas (L1-L8), none built.
- defects, dust and specks: D6, B12, B14 only; nothing measured.
- chromatic effects: A18, A19, A21 untested; only the glint axial-colour negative result.
- noise: E4, I8, I13 untested in product; the gate items sit under the fold.
- four-shot assembly: A8-A11 all unbuilt; frontier P4/gate-windows carry the later work.
- light (L1-L27): no item tried on the rig in any later record found.
