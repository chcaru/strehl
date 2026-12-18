# Known ground from the quality proposals (four-shot, subject/highlights, specular, site lift, tiled, AVIF; ladder and fix rounds)

Sources (short names used below):
- **4S**: `docs/proposals/2026-11-a7cr-four-shot-quality-improvements.md` (items 1-11), results `experiments/a7cr-fourshot-impl-2026-11-17/results.md` (**4S-impl**).
- **SHD**: `docs/proposals/2026-11-subject-highlights-and-detail-plan.md` (Q1-Q7, S1-S5, X1-X7, R1-R5, D1-D5), log `experiments/subject-highlights-detail-2026-11-23/impl/README.md` (**SHD-impl**).
- **SPEC**: `docs/proposals/2026-12-specular-subject-quality-plan.md` (GA, GS, GH, GR, GT, GC, GL, GU), record `experiments/specular-subject-impl-2026-12-04/README.md` (**SPEC-impl**).
- **LIFT**: `docs/proposals/2026-12-site-lift-fold-spec.md` (W1-W7).
- **TILE**: `docs/proposals/2026-12-tiled-capture-scoping.md`; step 0 `experiments/tiled-step0-2026-12-17/README.md` (**TILE-0**).
- **AOM**: `docs/proposals/2026-12-avif-libaom-backend.md`.
- **LAD**: `experiments/exposure-ladder-2026-12-04/README.md` (N13-N16, rebuilt groups).
- **AUD**: `experiments/audit-2026-12-08/README.md` (loss budget rows 1-12).
- **FIX1**: `experiments/fixes-2026-12-09/README.md` (+ `exposure.md`); **FIX2**: `experiments/fixes2-2026-12-09/README.md`.
- **DEC7**: `experiments/decisions-2026-12-07/README.md`, `gs4.md`; **N7**: `experiments/night-2026-12-07/README.md`, `rig.md`.
- **LEDGER**: `docs/agents/milestone-ledger.md`. **REG**: `C:\strehl-scratch\impl\qh-ground\registry.md` (check-defaults).

## capture and rig

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Skip light warm-up when the light has already been on | SHD Q3 | default on | rig 2026-11-24: test shots 8-11 s with manage power on, MEASURED (SHD-impl) (default: code, no switch) | - |
| Plane check judges member offset in photosites against blur width, not by statistical clarity; whole-photosite slips retaken | SHD Q5 | default on | same verdict 1 s and 1/4 s; stopped 1 s capture keeps 20 of 24 planes four-shot (was 16), MEASURED (SHD-impl) (default: code, no switch) | - |
| Stillness check before Start (20 s magnified live view, sway, axis, longest exposure under 1/4 px blur) | SHD Q7 | default on | rig 0.45 px rms vertical at 2.6 Hz, "up to 1/43 s", MEASURED (SHD-impl); display only, no sway limit enforced (FIX1 exposure.md) | a capture lost to sway at an advised shutter |
| Subject outline kept with capture (S1), automatic from survey planes (S2), editable (S3) | SHD S1-S3 | default on | IoU 0.992/0.994 vs prototype masks from 13 planes, MEASURED (SHD-impl) | light or textured backdrops (untested, SHD sec 10) |
| Outline add/subtract brush and depth limit | SHD S3 | proposed, never built | "engine keeps no per-plane evidence" (SHD-impl Open) | per-plane evidence in evidence.strehl |
| Subject drives metering, bounds, focus step, plane checker, Develop region | SHD S4 | default on | weevil bounds save 33 planes; backdrop fault asks no retake, MEASURED (SHD-impl) | - |
| One Calibrate survey at two shutters, highlight census | SHD X1 | default on | rig: 49 RAWs in 179 s, ratio 0.2500 vs 0.2500, MEASURED (SHD-impl) | census one stop low (lower bound by design) |
| Advice shows three choices (highlight pass / protect / accept specks) | SHD X2 | default on | built in Exposure step (SHD-impl) | - |
| Host takes exposure tiers (highlight groups per plane) | SHD X3 | default on | rig: 19.0 s a plane with a group, 11.3 s without, MEASURED (SHD-impl) | - |
| During capture: pinned count, "Add a highlight pass", shorter group if still pinned | SHD X5 | default on | unit-tested only (SHD-impl) | - |
| Pause highlight groups when no base group pins | SHD X5 | proposed, never built | SHD-impl Open | capture time pressure on deep specular stacks |
| Re-shoot loop from Stack (rig continuity, highlight/shadow/retake pass, re-stack) | SHD R1-R4 | default on | unit-tested only (SHD-impl) | - |
| Re-shoot probe group, infill planes, RAW evidence kinds 10+ | SHD R1, R2 | proposed, never built | SHD-impl Open | - |
| Tiled capture for scale-level detail | SHD D5; TILE | deferred by the owner | 2026-11-23 deferred; 2026-12-17 "yes, park the tiling for now" until XY stage (LEDGER line 1015) | XY stage built (stage 2) |
| Tiling step 0: one f/8 closest-focus tile, no move (a measurement, done) | TILE 4.1, D1; TILE-0 | deferred by the owner | step 0 PASSED its 1.4 line: 2.10x [1.97,2.21] and 1.95x [1.82,2.04], MEASURED, not reviewed; tiling then parked | owner's look at native crops is owed |
| Tiling pilot (3 tiles by hand), insets in product, stage-driven mosaics | TILE 7 stages 1-3 | deferred by the owner | parked 2026-12-17 (LEDGER) | XY stage; answers on light, storage, capture time |
| Single-shot tiles at equal light | TILE D5 "Oneshot"; TILE-0 | refuted by measurement | four-shot detail limit 1.47x single shot [1.33,1.59] on 14 pairs, MEASURED (TILE-0) | - |
| Sixteen-shot capture | SHD sec 7 "not worth building now"; 4S sec 9 | refused on evidence | SHD: "camera offers only 1 and 4 shots over this connection"; lens passes ~0.15 at 0.5 cy/px | see Contradictions (16-shot accepted over PTP 2026-11-28) |
| Finer focus step | SHD sec 7 | refused on evidence | half a step from best focus keeps 0.84-0.88 of finest power, MEASURED | much deeper DoF loss model |
| Focus-creep compensation | DEC7 3.1 | refused on evidence | creep ~0.27 unit/min; 0.864 vs 0.862 of peak at worst depth, DERIVED; not built | steps under ~3 units or hours-long stacks |
| Sentinel planes (re-shoot planes 0/49/98) | N7 rig | built, off by default | "sentinels not worth it by default" (N7 outcome) (default: N7 README) | - |
| Short group on every plane for specular subjects | SPEC GC1; AUD row 12, M2/M3 | proposed, never built | setting `every` exists, default every second plane (owner 2026-11-23); glint moves 0.09 px a plane, ARGUED | measured cost of borrowed companions |
| Mark a plan "specular" at calibration, propose GC1/diffusion | SPEC GC2, GU3 | proposed, never built | SPEC-impl "GU3 waits for GC2" | - |
| Optional stopped-down alignment sweep before each stack | SPEC GC3 | proposed, never built | guide-frame record exists (N3, STREHL_GUIDE_ALIGN off, REG) | GA5-type truth per capture |
| Paper dome / diffusion around subject | SPEC GL1 | proposed, never built | ARGUED: range falls from thousands to tens; not tried (SPEC-impl) | owner at rig |
| Circular polariser test (3-D glasses) | SPEC GL2 | proposed, never built | not tried; TILE H2 notes owner's crossed polarisers leave "few" glints | owner at rig |
| Balance the light (magenta gel) so red/blue fill range | 4S item 11 | proposed, never built | red/blue at 32 %/27 % of range; 0.71/0.65 shot noise, DERIVED, UNVERIFIED | capture 5 (light-balance pair) |
| Stiffer rig | 4S sec 7 | refused on evidence | member scatter 0.05-0.08 px, static-target floor, MEASURED (life size) | closest-focus sway (AUD row 6) |
| Aperture f/8 default; calibration compares f/5.6 and f/11 | DEC7 item 2 | decided by the owner ("f/8 looks good as the default") | on rig f/8 1.37x f/5.6 fine detail, f/11 a tie, MEASURED | - |
| Store measured aperture offset | DEC7 3.3 | refused on evidence | storing gains ~0.2 %, DERIVED | - |

## exposure and highlights

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Test shot meters per colour, advises on most clipped colour | SHD Q4 | default on | unit-tested (SHD-impl) | - |
| Highlight groups fused at the gather (sparse patches, ratio measured per pair) | SHD X4 | default on | STREHL_HIGHLIGHT_FUSION on (default: check-defaults); hand-over 0.975-1.005, MEASURED | - |
| Restoration guard follows real pinning | SHD D3 | default on | unrestored share 1.81 % to 0.77 %, MEASURED (SHD-impl) (default: code, no switch) | - |
| More than one highlight shutter (ladder) | LAD N13 | default on | STREHL_HIGHLIGHT_LADDER on (default: check-defaults); pinned sites 25 % to 0.8 % error on known truth, VERIFIED | - |
| Ladder chosen from survey census | LAD N15 | default on | offered by desktop where host takes it; unit-tested | - |
| Shorter group where shortest still pins (react) | LAD N16 | default on | "on by default from the desktop" (LAD) | - |
| Long tier for the body | LAD N14 | proposed, never built | ARGUED: 16-32 s more a plane, triples a capture; light is same lever | owner accepts the time cost |
| Refused highlight groups rebuilt from measured member positions | LAD sec 2 | default on | STREHL_PIXEL_SHIFT_ASSEMBLY refused (default: check-defaults); owner "it's OK. ship it." | - |
| Place rebuilt highlight members by fields | LAD sec 2 | refuted by measurement | weight 0.9788 vs 0.9779, no difference, MEASURED; diagnostic STREHL_HIGHLIGHT_REBUILD_FIELDS | - |
| Field cap 1.5 px on members | LAD sec 2 | refuted by measurement | robustness weight fell 0.81 to 0.78, MEASURED; dropped | - |
| Highlight registration by standard error, not structure test | SPEC GH1 | default on | STREHL_HIGHLIGHT_SHIFT fallback (default: check-defaults); 182/182 planes fused (was 94), MEASURED | - |
| GH1 nearest-planes median shift and hand-over gate on borrowed pairs | SPEC GH1 | proposed, never built | SPEC status table "not built" | - |
| Replace per tap, not per 8x8 window | SPEC GH2 | refuted by measurement | ring at most ~8 % more noise, not 16x (SPEC-impl item 5) | - |
| Per-plane develop ceiling | SPEC GH3 | built, off by default | STREHL_HIGHLIGHT_CEILING image; `guarded` arm (default: check-defaults) | stack with pinned unfused plane |
| Base exposed "body first" (0.6-2 stops over accept) + stillness hold | FIX1 exposure.md | built, off by default | on main behind a default-off switch (switch not in REG; default: exposure.md); E1: restoration refused, white +2.15 stops | fused-ceiling reads in restoration and tone (partly done: restore clip) |
| Audit row 1: body 6-8 stops under | AUD row 1 | refuted by measurement | review: tile-selection artefact; calibration already exposes for body since 2026-11-27 (FIX1) | - |
| Restoration near-clip test reads fused ceiling ("step") | FIX2 highlights B | default on | STREHL_RESTORE_CLIP step (default: check-defaults); E1 arm B refused 200/200 tiles before | - |
| Tone pinned judged at next ceiling ("step") | FIX2 highlights C | built, off by default | STREHL_TONE_PIN base (default: check-defaults); planted sheen moves white +3.06 stops | - |
| Hand-over judged on 7x7 window sums (robust to registration) | FIX2 (evening), longbase.md | default on | STREHL_HIGHLIGHT_HANDOVER window (default: check-defaults) | - |
| Stale outline from another session dropped (>2000 focus units out) | FIX2 outline | default on | 32 of 56 outlined captures refused, all foreign, MEASURED (correctness fix) | - |
| RAW-referred clipping view in Develop | SHD X6 | proposed, never built | SHD-impl Open | - |

## alignment and placement

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Register on in-focus surface texture, glints masked | SPEC GA1-GA3 | default on | STREHL_ALIGN_TILES infocus (default: check-defaults); census span 4 0.29 vs 0.45 px, wing 0.17 vs 0.30, MEASURED | - |
| Keep the lower held-out census of new vs old map, print both | SPEC GA4 | default on | STREHL_ALIGN_CHOICE census (default: check-defaults) | - |
| Alignment cap and glint mask arms | SPEC GA | default on | cap 0.08/0.25 worse than subject rule; `keep` 0.726 vs mask 0.507 px, MEASURED (REG notes) | - |
| Independent magnification truth by f/22 breathing sweep | SPEC GA5; N7 rig.md | refuted by measurement | gate fails on all 4 maps; lens linear 12.64 ppm/unit, cubic bends locally, MEASURED | GA5 fallback "low-order model as default" not recorded as built (state unconfirmed) |
| GA tile pass during capture | SPEC-impl; LEDGER 833 | proposed, never built? | ledger: "GA tile pass at capture (deferred)"; who deferred not stated (state unconfirmed) | - |
| Frame registration refinement after alignment (one linear rate per plane) | 4S item 10 | built, off by default | STREHL_REFINE_FRAMES off; green fine signal 0.814 to 0.783, SNR down every channel, MEASURED | - |
| Item 10 second version: sharp-in-both tiles, per-segment/spline rate | 4S-impl item 10 | proposed, never built | ARGUED: rate changes sign along stack | planted 40 ppm/plane recovered first |
| Local per-tile placement correction before the fold | AUD rows 2-4; FIX1 placement | stopped (gain at most ~0.5 % of B2; branch fix/placement 11e539bf6) | FIX1 outcome | - |
| Time law for drift in placement | N7 drift lane | refuted by measurement | "a time law gains nothing in placement" (N7 outcome) | - |
| Vertical offset growing with defocus both sides of focus | AUD open leads | proposed, never built? | open lead (state unconfirmed) | M1 flat-target stack analysis |

## fusion and the fold

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Calibrated depth-guided fusion (coarse from election, fused bands at election amplitude) | 4S item 2 | built, off by default | STREHL_FUSION off (default: check-defaults); `calibrated` fine detail 1.09/1.01/1.01, SNR power 1.83x/1.81x/1.45x; dark level 3-4.5 % darker at 6-100 px, MEASURED | shadow reference capture (4S capture 3); blue focus (item 6) |
| True finest band (Haar split of site planes, own window) | 4S item 4 | proposed, never built | needs per-plane weights in core pyramid (4S-impl); later F2 "matched fusion of finest band" CLOSED "not now" (LEDGER 994) | item 2 on by default |
| Gate fusion on agreement with election | 4S sec 7 | refuted by measurement | removes lift and gain together, MEASURED | - |
| Weights wider than fusion's, or signed across focus | 4S sec 7 | refuted by measurement | fine band at ceiling inside 17 frames, MEASURED | - |
| Surface depth map (GS1) | SPEC GS1 | built, off by default | STREHL_FUSION=surface, control only (SPEC-impl) | - |
| Surface prior on the election (GS2) | SPEC GS2 | built, off by default | STREHL_FUSION=prior; gates fail: elytra p99 3.26-3.4 vs 4.0, tarsus haze +16 %, MEASURED | a two-layer depth that handles legs over wing cases |
| Glints as their own layer at surface depth (GS3) | SPEC GS3; N7 gs3; round-2026-12-08 | default on | STREHL_GLINT_LAYER on (depth, RESTORE=split) (default: check-defaults); glint area 2.12 to 1.04 scarab; on, off (review), reworked gs3b, on 2026-12-08 | - |
| Veil subtraction from glints focused elsewhere (GS4) | SPEC GS4; DEC7 gs4.md | refuted by measurement | veil 0-4.6 % of body, under 10 % gate on 3 stacks; planted 30 % read, MEASURED; nothing built | - |
| Glint tracks as micro-relief data (GS4) | SPEC GS4 | proposed, never built | first step (slope vs depth gradient) not run | - |
| Site lift: fold each colour's 4 site planes as mean + predicted details | LIFT W1-W7 | default on | STREHL_SITE_LIFT on (default: check-defaults); column -2.31 % to -0.02 %, MEASURED | - |
| Green-pair lift for four-plane (Bayer) merges | LIFT sec 8 | default on | STREHL_GREEN_PAIR_LIFT on (default: check-defaults); pair offset -85.5 % to +0.2 % | - |
| Zipper alternatives: per-site weights, wider fused variance, Nyquist notch, limited slope `on-mc`, 5-tap `on5`, hull in lifted basis | LIFT sec 7 | refuted by measurement | checker; detail loss; 28 % of next band; -0.5 %; no better under hull; staircase, MEASURED | - |
| Site-lift residual at point glints in near-black | LIFT sec 8 | proposed, never built | glint A +28.7 % vs +7.4 % at level 0.0012, invisible at normal white | visible at normal white on any stack |
| Audit row 2: fold keeps less than frames share | AUD row 2 | refuted by measurement | review: fold loss ~1.00 against RAW reference (FIX1) | - |
| Audit row 4: fold seams on smooth curved surfaces | AUD row 4 | stopped (its lever, placement correction, gained at most ~0.5 % B2) | U 1.69/1.53/0.41, cause ARGUED | a cause other than placement |
| Merge changes for detail | SHD sec 7 | refused on evidence | stack matches its sharpest plane (signal ratio 1.1-1.6), MEASURED | - |
| Sub-pixel reconstruction from natural phase spread | 4S item 7 | refused on evidence | lens passes 2-7 % contrast at 0.55 cy/px, DERIVED; "do not build" | sharper lens setting |

## four-shot assembly and demosaic

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Carry measured RGB under pixel shift | 4S intro; REG | default on | STREHL_CARRY_RGB on under remosaic (default: check-defaults); owner decision 2026-11-16 | - |
| Correct two-pixel pattern from member mismatch | 4S sec 7 | refuted by measurement | 0.02 % of level at worst, MEASURED | - |
| Remove resampling grid from output | 4S sec 7 | refuted by measurement | one frame depth 0.48; full merge excess under 0.03, MEASURED | - |
| Slips the assembly rebuilds are not retaken | LAD sec 1 | default on | s28: 42 of 67 old retakes were rebuildable slips, MEASURED | - |
| Sharper gather than Catmull-Rom for pixel-shift assembly | AUD row 5; FIX1 gather | stopped (no candidate; branch fix/gather-kernel) | CR loses 15-21 % of B3 before restoration, 0-8 % recoverable after, sharper kernels ring at glints, MEASURED | - |
| Glint-aware gather (keys-1.0 away from glints, CR beside) | FIX2 item 4 | stopped (scarab B3 -3.7 % at matched noise; branch fix2/gather) | FIX2 outcome | - |
| Eight-tap Lanczos for four-shot gathers | 4S item 5 (optional) | proposed, never built | under 6 % of SNR left once modelled, DERIVED | - |

## noise

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Self-built flat field from the stack's raw frames (sensor response pattern) | 4S item 1 | built, off by default | STREHL_SELF_FLAT off (default: check-defaults); green pattern share 0.288 to 0.093, four-group 0.485 to 0.134, placebo 0.409, MEASURED; 124-129 s | second subject; rule 51 timing |
| Stored flat-field series as fallback | 4S capture 1 | proposed, never built | optional since round 2 | short stacks that cannot build their own map |
| Existing 32-frame burst as stored response map | 4S sec 7 | refuted by measurement | worse than no correction, MEASURED | - |
| Noise above model in B2/B3 on high-contrast tiles | AUD open leads | proposed, never built? | open lead (misregistration or G1/G2), state unconfirmed | - |
| Per-rung noise variance in the fold | FIX2 review condition | proposed, never built? | "Open: per-rung noise variance in the fold" (FIX2) | raising bases (body first) |

## restoration and sharpening

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Gather kernel in the restoration's model | 4S item 5 | built, off by default | STREHL_OPTICAL_RESTORE_GATHER off; signal -2 %/+1 %/+6.5 % at 0.2/0.3/0.4 cy/px vs predicted +3/+12/+35 %, MEASURED | - |
| Measured per-channel transfer table in restoration | 4S item 9 | proposed, never built | blue measured 0.78-0.87 of green vs model 1.04-1.20, MEASURED (neutral slide); rim moved a quarter | neutral-target stack under the rig's light (4S capture 4) |
| Locally adaptive restoration | 4S sec 7 | refuted by measurement | noise and error move 1-2 %, MEASURED | - |
| Stored cutoff fit when stack's fit fails | SHD Q1/D1 | default on | weevil renders restored; later STREHL_RESTORE_STORED_WHEN_SHORT on (owner yes 2026-12-11) (default: check-defaults) | - |
| Target never below system response | SHD Q2/D1 | default on | "restored" equals "system" at 0.3/0.4 on 4 stacks, MEASURED (default: code) | - |
| Restoration strength from stack SNR ("Detail": natural/safe/crisp) | SHD D2 | default on | STREHL_DETAIL safe (default: check-defaults); weevil fine amplitude 1.27-1.29, noise rise 0.93-0.97 of B | - |
| Restore body, carry glints (no guard) | SPEC GR1 | default on | STREHL_RESTORE_GLINTS carry (default: check-defaults); far-from-glint detail 2.80x vs 2.10x scarab | - |
| Measure response on capped data | SPEC GR2 | built, off by default | STREHL_RESTORE_TILES whole; gates fail (50 tiles; wing loses own fit); superseded by GR1 | - |
| Restoration noise gate | FIX1 edges | default on | STREHL_RESTORE_NOISE_GATE lambda 1 (default: check-defaults); +0.7 to +3.6 % GPU time | dim surfaces flattened (try 0.5) |
| Audit row 9: restoration loses B3 at depth edges | AUD row 9; FIX1 edges | refuted by measurement | "row 9 refuted as a restoration loss (halos untested)" (FIX1) | halo measurement |
| Restoration skipped when every tile near clip (2 s pronotum) | SHD-impl Open | default on | read as fixed by STREHL_RESTORE_CLIP step (FIX2 B); link inferred, state unconfirmed | - |

## colour, tone and the ground

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| White from subject's diffuse level with shoulder | SHD X6/S4 | default on | STREHL_SUBJECT from manifest (default: check-defaults); scarab 1.44 stops brighter | - |
| Body lift (Q47) | SPEC GT1 (successor) | built, off by default | STREHL_TONE_BODY off; grey banded ground (owner: ground pure black) | - |
| Ground keyed to exact black (key from picture, not outline) | SPEC GT1 | default on | STREHL_TONE_GROUND key (default: check-defaults); outline is not a matte, VERIFIED | - |
| Robust ground region (no recipe key needed) | AUD row 7; FIX1 finish | default on | STREHL_GROUND_REGION robust (default: check-defaults) | owner rejects keyed dashes in faint setae (look owed) |
| Key acting only on regions connected to measured ground | FIX1 | proposed, never built | 0-13 % of keyed pixels unconnected | owner's look at the x8 crops |
| Glints dial in Develop | SPEC GT2 | default on | desktop control, neutral at 1 (SPEC-impl) | - |
| Hue-keeping gamut knee before grey blend | SPEC GT3 | default on | STREHL_GAMUT_KNEE on (default: check-defaults); clipped channels 13.7 % to 0.3-0.55 % | - |
| Tungsten-interpolated colour matrix | SPEC GT3 / survey Q44 | built, off by default | STREHL_COLOUR_MATRIX daylight; matrix is ~1/8 of out-of-gamut blue, hue turns 13 deg | one frame of a colour target under the lamps |
| Detail-preserving tone shoulder | AUD row 10 | proposed, never built? | highlight b0 0.29-0.66, shadows 0.63-0.91, MEASURED (state unconfirmed) | - |

## chromatic effects

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Register red/blue by component (green-band share out before lateral CA) | 4S item 8 | built, off by default | STREHL_CA_COMPONENTS off; fine red/blue 1.026/0.428 to 0.077/0.048 px rms; placebo 2.035/0.921, MEASURED | second subject, second light |
| Measured chroma filter in place of 1 px smoothing | 4S item 3 | built, off by default | STREHL_CHROMA_FILTER smooth (default: check-defaults); red fine error 82 % to 12 %, MEASURED | subject with little fine colour |
| Per-channel focus offsets in depth guide | 4S item 6; frontier f3 | stopped (parked 2026-12-13: three acceptance lines fail; STREHL_COLOUR_FOCUS on branch, not merged) | red +15/+22 % at fold neutral, +4.5 % B1 scarab, MEASURED (LEDGER 1001) | - |
| Borrow fine detail across channels | 4S sec 7 | refuted by measurement | 1.00-1.07x, MEASURED | - |
| Blue-lit exposure for detail | 4S sec 7 | refuted by measurement | blue softest: 0.78-0.87 of green at 0.14-0.33 cy/px, MEASURED | - |
| Razor bevel rainbow streaks as pipeline artefact | FIX2 razor | refuted by measurement | real colour in each exposure; restoration adds ~10 % chroma; no fix | thin-film vs diffraction capture |
| Blue vs green ~0.16 px in butterfly glint layer | AUD open leads | proposed, never built? | estimator unreliable (state unconfirmed) | - |
| Remaining rim +1.2-2.4 points after registration | 4S sec 10 | proposed, never built? | open question (item 9 territory) | neutral-target stack |

## defects, dust and specks

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Defect map for four-shot stacks | 4S sec 7 | refuted by measurement | no photosite >5 % off; 17/18/121 over 2 %; flat field covers them, MEASURED | - |
| Two-pixel mesh (row stripes) on bright defocused glare: bisect | SPEC GR3 | proposed, never built | not started; waits on GS2, which fails (SPEC-impl) | GS2 or a new mesh witness |
| Faint grey discs 6-12 px around glints as glint veil | DEC7 gs4.md | refuted by measurement | not the veil: in single frame at glint's own focus, ARGUED lens halo/lit bead | - |

## develop

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Body, Glints, ground matte, wide-gamut export in Develop | SPEC GU2 | default on | built 2026-12-05; knee drag p95 +1.2 ms for owner to accept (SPEC) | - |
| TPDF dither in 8-bit view and exports | AUD row 8; FIX1 finish | built, off by default | STREHL_DITHER off, review "DO NOT FLIP"; treads 11-41 % to 2-7 % | low-frequency quantisation error resolved |
| Mipmaps for zoomed-out view aliasing | AUD row 12 | proposed, never built? | b0 0.69-0.88, MEASURED (state unconfirmed) | - |

## export and encoders

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Hue-keeping gamut blend before HDR clamp | AUD row 12; FIX1 | default on | STREHL_HDR_GAMUT blend (default: check-defaults); +45 ms per 60 MP | - |
| Clamp Lanczos 3 resize (dark rims) | AUD row 12; FIX1 | default on | STREHL_LANCZOS_CLAMP on (default: check-defaults); Mitchell default never clamps | - |
| libaom AVIF backend with true lossless | AOM | proposed, never built | lossless 1.4 s vs rav1e q100 164 s at 73 dB PSNR, MEASURED; encoding loss under 0.1 % (AUD) | owner wants exact lossless exports |
| rav1e tiles/threads/SIMD (option 1) | AOM; avif-encoder-2026-12-05 | default on | 726 s to 164 s, PSNR 73.16 vs 73.15 dB (speed, same quality) | - |

## site delivery

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Tiling gain visible on the web | TILE 2.4; TILE-0 | refuted by measurement | at Web size 2,546 px the two look the same; 1x picture already reduced 3.7x, DERIVED/ARGUED | prints or zoomable views on the site |

## desktop and UX

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Checks rows: census vs old method, planes fused/unfused, restoration tiles, gamut share | SPEC GU1 | default on | built (SPEC-impl) | - |
| Stack-recipe "Detail" control | SHD D2 | default on | owner decision: safe default | - |

## storage and speed where they bound quality

| idea in plain words | where recorded | state | evidence | what would reopen it |
| --- | --- | --- | --- | --- |
| Calibrated fusion cost | 4S-impl | built, off by default | 847 s vs 341 s default, 26.7 GB peak, MEASURED | GPU port |
| Rebuilt highlight groups cost | LAD | default on | s28 43.1 to 58.2 s GPU; accepted by owner | - |
| Whole-weevil tiling budget | TILE 2.3; TILE-0 | deferred by the owner | 14-16 tiles, 16-19 h capture, 0.8-0.9 TB (DERIVED, TILE-0) | stage, storage, flash |

## Never built, still about image quality

capture and rig
- S3 brush/depth limit (SHD): outline add/subtract brush and per-plane depth limit.
- X5 pause (SHD): pause highlight groups when no base group pins in the subject.
- R1/R2 probe group, infill planes, RAW evidence kinds 10+ (SHD): re-shoot loop's missing parts.
- GC1 (SPEC): short group on every plane for specular subjects.
- GC2/GU3 (SPEC): "specular" plan mark at calibration and its proposals.
- GC3 (SPEC): optional stopped-down alignment sweep before each stack.
- GL1 (SPEC): paper dome / diffusion test on one plane, then a stack.
- GL2 (SPEC): circular-polariser test with 3-D glasses.
- Item 11 (4S): magenta-gel light balance pair (capture 5).
- 4S captures 1, 3, 4: flat-field series, shadow reference (white card over black flock), neutral-target stack under rig light (state of 3 and 4 unconfirmed).
- TILE stages 1-3: hand pilot, product insets, stage-driven mosaics (parked).
- AUD M2/M3: companion every plane; close weevil extended 10 planes past first plane.

exposure and highlights
- N14 (LAD): long tier for the body.
- GH1 remainder (SPEC): nearest-planes median shift; hand-over gate on borrowed pairs.
- X6 (SHD): RAW-referred clipping view.

alignment and placement
- Item 10 v2 (4S-impl): refinement on sharp-in-both tiles with a smooth per-segment rate.
- GA5 fallback (SPEC): low-order scale model as default after the sweep fails (state unconfirmed).
- AUD open lead: vertical offset growing with defocus.

fusion and the fold
- Item 4 (4S): true finest band (Haar split or full-res three-plane pyramid); the F2 descendant closed "not now".
- GS4 research (SPEC): glint tracks as micro-relief.
- LIFT sec 8: site-lift residual at point glints in near-black.

noise
- 4S capture 1 stored flat field fallback for short stacks.
- FIX2: per-rung noise variance in the fold.
- AUD open lead: noise above model in B2/B3 on high-contrast tiles.

restoration and sharpening
- Item 9 (4S): measured per-channel transfer table.
- Item 5 option (4S): eight-tap Lanczos for four-shot gathers.

colour, tone and the ground
- AUD row 10: detail-preserving tone shoulder (state unconfirmed).
- FIX1: ground key limited to areas connected to measured ground.

chromatic effects
- 4S sec 10: origin of the remaining +1.2-2.4 point rim.
- AUD: blue vs green 0.16 px in the glint layer.

defects
- GR3 (SPEC): mesh bisect.

develop
- AUD row 12: mipmaps for the zoomed-out view (state unconfirmed).

export
- AOM: libaom backend with true lossless.

## Refuted or refused

- 4S item 10 (frame refinement, linear rate): MEASURED harmful, green fine 0.814 to 0.783, SNR down every channel; placebo not worse in green (4S-impl).
- 4S item 5 gain: real gain -2/+1/+6.5 % against predicted +3/+12/+35 %; cutoff fit had absorbed the gather's roll-off (4S-impl).
- 4S item 7 sub-pixel reconstruction: refused, lens passes 2-7 % beyond grid (4S sec 6).
- 4S sec 7: cross-channel detail borrowing 1.00-1.07x; two-pixel member pattern 0.02 %; resampling grid none in full merge; agreement-gated fusion loses gain with lift; locally adaptive restoration 1-2 %; wider/signed weights nothing; four-shot defect map unneeded; 32-frame burst as map worse than none; blue-lit exposure (blue softest); stiffer rig (members at static floor). All MEASURED.
- SHD sec 7: sixteen-shot (connection offered 1 and 4 shots), finer focus step (0.84-0.88 kept), merge changes for detail (stack matches sharpest plane).
- SPEC GH2: noise ring at most ~8 %, not 16x (SPEC-impl item 5).
- SPEC GS2 (prior) and GS1 (surface): gates fail, elytra p99 3.26-3.4 vs 4.0, tarsus haze +16 % (SPEC-impl).
- SPEC GR2: 50 tiles, still a stored fit, wing loses its own fit (SPEC-impl).
- SPEC GA5: breathing sweep gate fails on all four maps; lens linear at 12.64 ppm/unit (N7 rig.md).
- SPEC GS4 veil subtraction: veil 0-4.6 % of body, gate 10 %; discs are single-frame (DEC7 gs4.md).
- LAD: rebuild placement fields (no difference) and 1.5 px field cap (fit was better with field).
- LIFT sec 7: per-site weights, wider variance, Nyquist notch, `on-mc`, `on5`, hull in lifted basis.
- AUD rows 1, 2, 9 refuted by the review/lanes; row 5 resized to 12-16 % (FIX1).
- FIX1 placement lane: gain at most ~0.5 % B2, stopped. FIX1 gather lane: no candidate, sharper kernels ring at glints.
- FIX2 glint-aware gather: -3.7 % B3 on scarab at matched noise. FIX2 tone pin `step`: planted sheen +3.06 stops, reverted. FIX2 razor: real colour.
- FIX1 dither: review "DO NOT FLIP" (low-frequency quantisation error).
- DEC7: focus-creep compensation (0.864 vs 0.862), stored aperture offset (~0.2 %), warm-up by shooting (shutter wear).
- N7: drift time law gains nothing in placement; sentinels not worth it by default.
- TILE-0: single-shot tiles (four-shot 1.47x detail limit).

## Measured facts

- Sensor response pattern 0.30/0.35/0.40 % (R/G/B), stable (0.95-0.97 correlation across days); in four-shot it lands on 2x2 blocks; pattern:noise green 0.33-0.41 one group, 0.94 four-group merge. MEASURED (4S sec 2).
- Lens magnification step 124 ppm per plane (white scarab); alignment's step ~8 % short; gathered frames 0.13 px rms at 1 plane, 0.32-0.48 at 4, 0.44-1.1 at 8. MEASURED (4S sec 13).
- Red focuses 3-3.5 frames after green, blue 2-2.5; at green's focus red keeps 0.93, blue 0.96 of peak. MEASURED (4S item 6).
- Red/blue raw levels 32 %/27 % of range when green at 9,360-9,390 DN of 14,848; PTC bends from 9,500. MEASURED (4S item 11).
- Catmull-Rom gather passes 0.973/0.889/0.821/0.743 at 0.20/0.30/0.35/0.40 cy/px; phase cycles every 59 px (cover scale 0.9827). MEASURED (4S item 5).
- Blue transfer 0.78-0.87 of green at 0.14-0.33 cy/px on neutral slide; model says 1.04-1.20. MEASURED (4S sec 12).
- White scarab run: N_eff about 12 wide open, ISO 100, 0.6 s; four-shot render peaks 22-24 GB. (4S sec 1, sec 10)
- Weevil: pinned samples 0.0004 % of frame; glints peak 1.3-5.2x the 1/4 s full scale; 10 planes away a glint reads 1/4 of peak; 5 planes before focus 0.45. MEASURED (SHD sec 1, X5).
- Lens PSF at most 1.9 px FWHM at 1x framing vs 1.5 px for a perfect lens; no motion blur; pronotum scale ~11 px (A7CR) vs 8 px (A7C II). MEASURED (SHD sec 1).
- Highlight group costs 3.6 s plus 0.2-0.5 s shutter change; switching shot count 0.23 s. MEASURED (SHD X3).
- Light moved 5 % between groups; members differed up to 7.5 %: ratios must be measured per pair. MEASURED (SHD sec 2).
- Revisits land within 0.3-0.8 px and ~2 focus units; 1.2, 2.7 px in the first minutes after light on. MEASURED (SHD R1).
- Close-tile sway 0.5 px along one axis (2026-11-23), keeps a third of fine detail; rig 2026-11-24 0.45 px rms at 2.6 Hz. MEASURED (SHD Q7, SHD-impl).
- Green scarab: frames 0.67 plane px apart at 4 planes in first half vs 0.43 second half; placement median 0.282 to 0.127 with corrected map; response at 0.4 cy/px 0.10 to 0.12. MEASURED/VERIFIED (SPEC sec 1).
- Glint stays compact median 14 planes vs texture 3.5; moves 2.8 output px sideways (one tile). MEASURED (SPEC sec 1).
- Scarab glints 8-40x base full scale over body at 1 % of it; body median 0.0108 with white at 1.2 (6.8 stops under); 28 % of wing-case samples negative blue. MEASURED/VERIFIED (SPEC sec 1).
- Members agree in flux to 0.6 %; base frames clip 0.0002-0.24 % of sites; short frames had 1.6 stops headroom. MEASURED (SPEC sec 1).
- Lens breathes linearly 12.64 ppm per focus unit (101 ppm per 8-unit plane), 25 ppm move-to-move scatter; thermal scale drift under 0.3 ppm/plane. MEASURED (N7 rig.md GA5).
- Focus creep ~0.27 unit/min, not settled at 40 min; lens move-to-move scatter about +-1.5 units. MEASURED (DEC7 3.1).
- f/8 on rig 1.37x f/5.6 fine detail, f/11 a tie (DEC7); closest focus f/8 B2 x1.75 over f/5.6, f/11 x0.71; 1/8 s to 1 s at f/8 nothing lost to sway; warm-up did not settle in 35 min. MEASURED (FIX1 rig).
- f/5.6 at closest focus delivers 0.32-0.62 of diffraction vs 0.83-0.93 at f/8. MEASURED (TILE 2.1, from frontier capture.md).
- Close-up 2.849x the 1x picture; 1.33 um per photosite at closest focus; 0.88-0.96 um subject depth per focus unit (DERIVED). (TILE-0, TILE 2.1)
- Close-up detail 2.10x/1.95x finer than 1x (1.81/1.70 at equal light, DERIVED); null 0.953; 2026-11-23 pair re-read 1.75-1.80. MEASURED (TILE-0).
- Single-shot vs four-shot detail limit 1.47x [1.33,1.59]; single-shot half-stack noise 1.7-4.5x. Engine refuses single-shot capture with highlight groups ("in-focus solve is singular"). MEASURED (TILE-0).
- One heating hold gives about 75 minutes of capture. MEASURED (TILE 2.3).
- Four-shot group costs 4T + 3.1 s; single-shot T + 1.6 s; 0.129 GB a four-shot group. MEASURED (TILE 2.3).
- Loss budget (AUD): one group keeps 0.77 of B3 at life size, 0.49 at closest focus; sway at closest focus 12 % of B3 between members; ground not black 63-83 % of engine photograph on 3 of 4 subjects; banding 11-41 % of smooth pixels; pixel-shift assembly is the merge's largest gain (member 1 alone 0.62-0.68 of B3 at 5-13x noise). MEASURED (AUD; rows 1, 2 later refuted).
- Not losses: focus sampling (0.976 of B3 worst), sway at life size (1-7 %), clipping outside glints, encoding (<0.1 %), halos (none added). MEASURED (AUD).
- Zipper: one frame -0.1 %; merge ladder on -2.31/-2.02/-2.50 %; unclamped -22.7/-17.1/-34.0 %; member residual median 0.062 px. MEASURED (LIFT sec 1).
- Site lift on whole frame: 1.6 % of green sites move >1 %, 0.2 % >5 %; one frame alone identical; W6 timing under its stop line (LIFT sec 3, status). MEASURED.
- Placement residuals between adjacent planes 0.11/0.42/0.21 px rms (butterfly/scarab/weevil), vertical about twice horizontal; confirmed by review. MEASURED (AUD row 3, FIX1).
- A 960-RAW close-up tile peaked at 31.9 GB private with 20.9 GB free; a whole-depth tile about 236 planes, 59 GB, 70 min capture (DERIVED). (TILE-0)
- s28 wing: 42 of 67 retakes were rebuildable slips (~7 min of a 48 min capture). MEASURED (LAD).
- At closest focus +1 stop of time keeps 0.35-0.46 of B3 vs 0.48-0.49 now; same stop from light 0.52-0.66. DERIVED (FIX1 exposure.md).
- Restore noise gate cost +0.7 % (close weevil GPU) to +3.6 % (butterfly GPU); restore clip +1.3 % GPU, +1.0 % CPU. MEASURED (FIX1, FIX2).
- libaom lossless 1.4 s, 39 MB on 60 MP; rav1e q100 effort 10 164 s at 73.15 dB. MEASURED (AOM).

## Owner decisions and taste

- 2026-11-16: "implement the ones you can without extra captures needed from me" (4S-impl); colour carry and restoration default for pixel-shift stacks (REG).
- 2026-11-23 (SHD sec 9): bounds offered not applied; highlight groups four shots; every second plane default (a setting); Detail safe default; "no highlights lost" = no pinned site in the subject; tiled capture deferred.
- 2026-12-04 rebuild cost: "it's OK. ship it." (LAD).
- 2026-12-07 (DEC7): warm-up "configurable ... continuous slider preferred"; "f/8 looks good as the default"; calibration should "auto select correctly"; GS4/creep/offset "if it's worth it and gives an image quality improvement, yes"; warm-up by shooting "no -- nothing that cossts shutter wear".
- 2026-12-08 audit: "yes. deep analysis into this." (AUD).
- 2026-12-09: "work through fixes to the issues you found, as you proposed." (FIX1); "1. yes fix these. 4. yes. 6. yes." (FIX2).
- Ground must render pure black: a "requirement failure" may ship on evidence (FIX1 protocol); Q47 lift refused for grey banded ground (SPEC GT1).
- Defaults on within 5 % cost (owner accepts up to 15 %, aim lower) (FIX1 protocol, DEC7).
- 2026-12-16 tiling: "I would make this last if there isn't a clear path without it." (TILE); "i'd rather have the tool find the subject's ends" (TILE 2.3, night 7).
- 2026-12-17: "yes, park the tiling for now" (LEDGER 1015).
- Owner's crossed polarisers leave "few" glints (TILE H2, night 7).
- 2026-12-13 restoration target R3 parked on "i prefer today's in both crops" (LEDGER 996).
- 2026-12-12 windows-first four-shot gate: owner yes (REG); 2026-12-11 stored cutoff for short stacks: owner yes (REG).

## Contradictions

- Sixteen-shot: SHD sec 7 (2026-11-23) "camera offers only 1 and 4 shots over this connection"; improvement survey 2026-11-28 sec 5.3: 0xd23a = 16 "accepted and read back", sixteen RAWs in 19 s. Later: 2026-11-28.
- Item 5 size: 4S (2026-11-16) predicted +3/+12/+35 %; 4S-impl (2026-11-17) measured -2/+1/+6.5 %. Later: impl.
- Item 10: 4S predicted 4-8 % fine signal back at no noise cost; 4S-impl measured a loss. Later: impl.
- Noise ring around glints: SPEC (2026-12-04) "about 16 times the noise" (DERIVED); SPEC-impl (2026-12-05) at most ~8 % more. Later: impl.
- Body exposure: AUD row 1 (2026-12-08) body 6-8 stops under; FIX1 exposure lane (2026-12-09) calibration already exposes for the body since 2026-11-27, figure a selection artefact. Later: FIX1.
- Gather loss: AUD row 5 "about a quarter of B3"; FIX1 review 12-16 %; FIX1 gather lane 15-21 % before restoration. Later: FIX1.
- Sway at closest focus: SHD Q7 (2026-11-23) 0.5 px keeps a third of fine detail; AUD row 6 (2026-12-08) 1 s group keeps 0.53 of B3 vs 1/4 s; FIX1 rig (2026-12-09) 1/8 s to 1 s at f/8 nothing lost. Later: FIX1 (after a rig change, cause not stated in sources).
- Close-tile detail ratio: TILE (2026-12-16) 1.96 (DERIVED from a table); TILE-0 (2026-12-17) re-reads the same data at 1.75-1.80. Later: TILE-0.
- Aperture: 4S and SHD work "wide open" f/5.6 (N_eff ~12); later DEC7 and FIX1 make f/8 best and default. Later: DEC7/FIX1.
- Zipper cause: commit f0f6f8eca said every single frame carries it; LIFT (2026-12-06) shows a metric artefact, the fold makes it. Later: LIFT.
- GS3 glint layer: on at N7 (2026-12-07), turned off by review (80fada102), on again 2026-12-08 (LEDGER 875/879; REG). Latest: on.
- Restoration fallback: SHD Q1 says nearest stored fit within 16,000 focus units; REG STREHL_RESTORE_SHORT_STAND_IN says unscreened stored values unsafe (screened only, within 1,000 units). Later: REG lanes (2026-12-11+).
- REG STREHL_FUSION note says fusion "not ported yet" with restoration; 4S-impl built `calibrated` with restoration off in its halves only. Not a conflict of state; both off.

## Thin ground

- site delivery: only the tiling-at-web-size remark; nothing on site encoding or SDR branch in these sources.
- defects, dust and specks: only the four-shot defect-map check, the mesh (unexplained) and the grey discs; dust tools are outside these sources.
- noise: beyond item 1 and audit leads, no source here tests denoising; per-rung variance is open.
- develop: little beyond GU2, dither and the mipmap lead.
- desktop and UX: quality-steering UX limited to stillness check, advice rows and Checks rows.
- chromatic effects: item 9 (per-channel transfer) and the residual rim wait on a neutral-target stack under the rig's light; no source shows that stack was used for it.
- Second-subject checks: 4S items 1, 2, 3, 8 and SPEC defaults rest on one subject each; no source records the second-subject re-measurement.
