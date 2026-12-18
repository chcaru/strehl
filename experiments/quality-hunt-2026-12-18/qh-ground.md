# qh-ground: known ground for the quality hunt of 2026-12-18

Lane `qh-ground`, documents only. Built from the decision record, the ledgers, the two surveys, the
frontier round and its implementation records, the targeted proposals, and `scripts/check-defaults.py`.
Status: FIRST CUT (switch map from the registry and code). Survey, frontier and SYNTHESIS rows are
being merged in; later commits fill sections 3 to 7.

## 1. How to use it

1. Grep this file for your idea's words (e.g. `glint`, `flat field`, `deconv`, `drift`, `dither`).
2. Find its row: the state column says how it ended; the last column says what would reopen it.
3. Follow the pointer (document and item id) before logging; quote the id in your entry's "Known ground".
4. "Default on" and "built, off" are checked against `scripts/check-defaults.py` (marked `cd`) or the
   code (marked `code:<file>`); anything else is the source's word. Section 3 lists ideas never built.
5. Abbreviations: S1 = `docs/proposals/2026-11-improvement-opportunities.md`; S2 =
   `docs/proposals/2026-12-improvement-opportunities-2.md`; FR = `docs/proposals/2026-12-image-quality-frontier.md`;
   FI = `experiments/frontier-impl-2026-12-10/`; 4S = `docs/proposals/2026-11-a7cr-four-shot-quality-improvements.md`;
   SH = `2026-11-subject-highlights-and-detail-plan.md`; SP = `2026-12-specular-subject-quality-plan.md`;
   SL = `2026-12-site-lift-fold-spec.md`; TC = `2026-12-tiled-capture-scoping.md`; SYN = SYNTHESIS;
   EL = engineering ledger; ML = milestone ledger; cd = check-defaults registry.

Note on defaults: the desktop names many switches explicitly on every render (`crates/strehl-ui/src/jobs.rs`,
`RenderSettings::default()` and `configure_render_environment`). For a desktop render the desktop's
setting wins over the engine default. Desktop defaults read from code: lateral CA on, refine CA on,
rebuild refused groups on (N11 `refused`), in-focus alignment on, highlight shift fallback on, carry
glints on, ground key on, ground robust on, guide align off, temporal energy off, Detail safe, binned off,
crop to coverage off. Four-shot captures always get `STREHL_PIXEL_SHIFT=remosaic` from the desktop
(engine default of that switch is off).

## 2. Territory tables

### Capture and rig

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Smear report from four-shot groups during capture | FI frame-blur; cd STREHL_FOLLOW_SMEAR | default on | cd: auto, line from 16 judged planes | n/a |
| Guide frames (stopped-down exposures) as alignment nodes | S1 N3; cd STREHL_GUIDE_ALIGN | built, off by default | cd off; desktop `guide_align: false` (code:jobs.rs) | a placement gain shown where the merge consumes it |
| Heating hold during capture | FR C8; FI hold-*.md | being merged | see section 5 for its measured effect | n/a |

### Exposure and highlights

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Highlight-tier groups fused into the base | SH X4; cd STREHL_HIGHLIGHT_FUSION | default on | cd on; 30-68 % per colour of pinned sites restored (fusion/results.md) | n/a |
| Exposure ladder: shorter rungs fused into longest | S1 N13; cd STREHL_HIGHLIGHT_LADDER | default on | cd on; unit test pinned sites 0.8 % from truth vs 25 % clipped | n/a |
| Highlight companion at measured shift when structure test fails | SP; cd STREHL_HIGHLIGHT_SHIFT | default on | cd `fallback` (measured); desktop sets fallback | n/a |
| Highlight hand-over by 7x7 window sums | fixes2-2026-12-09 longbase item 1; cd STREHL_HIGHLIGHT_HANDOVER | default on | cd `window`; `site` kept as arm | n/a |
| Row term for short members (rolling-shutter-like) | S2 A23/A24; cd STREHL_HIGHLIGHT_ROW_TERM | built, off by default | 0.13-0.21 px removed at glints but glint-core metrics barely moved (a23.md) | a picture-level gain at glints |
| Rebuilt highlight groups placed by fields | exposure-ladder-2026-12-04; cd STREHL_HIGHLIGHT_REBUILD_FIELDS | refuted by measurement | no difference: s29 0.9788 vs 0.9779, s28 0.9825 vs 0.9827; costs 15 s | n/a |
| Develop ceiling raised by fused ratio | SP GH3; cd STREHL_HIGHLIGHT_CEILING | default on (`image`) | "No stack in hand leaves a pinned plane unfused under GH1" | a stack with pinned planes unfused |
| Tone pin judged at the base ceiling (`step` arm) | fixes2-2026-12-09 review; cd STREHL_TONE_PIN | stopped (reverted to `base`) | 2.5 % limit fitted on one stack; planted 3 % sheen moved white +3.06 stops | a limit validated on several stacks |
| Highlight chroma knee at 0.60 of ceiling | cd STREHL_HIGHLIGHT_KNEE | default on | cd: defect fix, bit-identical on unsaturated stacks | n/a |

### Alignment and placement

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| In-focus alignment solve kept when it beats ordinary on held-out census | SP GA; cd STREHL_ALIGN_TILES | default on | cd `infocus` (measured); desktop sets it | n/a |
| Alignment sample cap and glint mask | SP GA; cd STREHL_ALIGN_CAP, _GLINTS | default on | `keep` 0.726 px vs mask 0.507 px (scarab); caps 0.08/0.25 worse than subject rule | n/a |
| Rotation constrained to zero or linear drift | S1 Q2; cd STREHL_ALIGN_ROTATION | built, off by default | "no arm shown to place frames better where the merge consumes them" | placement gain at the merge |
| Placement check instrument | S1 Q6; cd STREHL_PLACEMENT_CHECK | built, off by default | instrument; reachable by default only after rule 51 timings | n/a |
| Placement check ignoring glints | SP next-work 1; cd STREHL_PLACEMENT_CHECK_GLINTS | built, off by default (`keep`) | GH1's placement rise was glints scored as placement | n/a |
| Per-frame refinement of placements | 4S item 10; cd STREHL_REFINE_FRAMES | refuted by measurement | MEASURED harmful on scarab: green fine signal 0.814 -> 0.783, SNR down every channel | a new estimator, shown per-frame |
| Local per-frame source placement file | cd STREHL_LOCAL_PLACEMENT_FILE | built, off by default | research feature, no quality claim | n/a |
| Research nonlinear lens warp | cd STREHL_RESEARCH_LENS_MAP | built, off by default | feature-gated research consumer, no quality claim | n/a |
| Lateral CA correction | cd STREHL_FIX_CA | default on | 61-67 % of corner fringing removed; blue 0.363 -> 0.059 px | n/a |
| Per-capture lateral CA refinement | cd STREHL_REFINE_CA | default on | owner decision 2026-11-03; image-quality-2026-11-02 3c | n/a |

### Fusion and the fold

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Depth-guided fusion (`depth`, `calibrated`, `prior`, `surface`) | 4S item 2; SP GS1/GS2; cd STREHL_FUSION | built, off by default | scarab: 0.53x fine-band noise but 0.78x finest detail; "worthwhile with restoration, not ported" | restoration ported to fusion; detail kept |
| Ensemble gate (average where no frame shows signal) | cd STREHL_PYRAMID_ENSEMBLE | default on | image-quality-2026-11-02 | n/a |
| Pooled evidence across finer bands, ratio 2.0 | cd STREHL_PYRAMID_POOLED_EVIDENCE/_RATIO | default on | truth error 0.922x; glow beside bright edge halved; ratio 4.0 worse 1.48x | n/a |
| Average the coarsest Laplacian bands | cd STREHL_PYRAMID_MEAN_COARSE | refuted by measurement (left at 0) | measured on a 4-rung ladder, deliberately 0 | n/a |
| Band-0 significance test | cd STREHL_PYRAMID_SIGNIFICANCE | refuted by measurement | moves every byte while failing its criterion | n/a |
| Soft gate kernel | cd STREHL_SOFT_GATE | built, off by default | deliberate: freeze net; shape only | n/a |
| Robust election arms | cd STREHL_ROBUST_ELECTION | built, off by default | control arms | n/a |
| Measured per-band gate floor | cd STREHL_GATE_FLOOR | default on | constant 0.8898 exact only unwarped | n/a |
| Site lift (four site planes folded as mean + predicted details) | SL W1-W7; cd STREHL_SITE_LIFT | default on | zipper column -2.31/-2.02/-2.50 % -> -0.02/-0.02/-0.01 % | n/a |
| Green-pair lift for four-plane merges | cd STREHL_GREEN_PAIR_LIFT | default on | pair offset -85.5 % -> +0.2 % | n/a |
| Glint layer (glints from their own focus) | SP GS3; round-2026-12-08; cd STREHL_GLINT_LAYER | default on | code:glint-layer.rs DEFAULT_ON = true; glints 1.16x own-focus size vs 1.92x off; cost +2.0-4.4 % | n/a |
| Temporal energy guide | cd STREHL_TEMPORAL_ENERGY | built, off by default | banner: weak single-frame detail can be lost; desktop sends off unless ticked | n/a |
| Demoted four-shot group keeps all members' light | S1 Q26; cd STREHL_DEMOTED_MEMBERS | built, off by default | off pending rule 51 timings and a second subject | timings + second subject |
| Demoted planes gated by own noise model | S1 Q26 follow-up; cd STREHL_DEMOTED_NOISE | built, off by default | off until timings, second subject, owner | same |
| Guide tone (low frequencies from stopped-down guide frames) | S1 N4; cd STREHL_GUIDE_TONE | refuted by measurement (built, off) | MEASURED s29: no glow removed beside subject; f/22 ref carries more light (172 vs 140 DN at 4-8 px); haze around small bright features; "(c) do not wire" (experiments/n4-guide-tone-2026-11-29) | f/11-f/16 guide, denser sweep; or base band + band 6 only (`LEVEL=6`, unmeasured) |
| Hull clamp to input range | cd STREHL_HULL | default on | clipping 1.4043 % -> 0.0000 % | n/a |
| Focus window radius 13 | cd STREHL_WINDOW_RADIUS | default on | shipped constant | n/a |
| Acuity term | cd STREHL_ACUITY | default on | deletion cost -6.6 % gradient RMS over 26 subjects | n/a |
| Edge-aware support (halo fix, Acuity arm) | cd STREHL_EDGE_AWARE | default on | winner field displaced one window radius = halo | n/a |
| Veil (glare) correction | cd STREHL_VEIL, STREHL_FIX_HALO | built, off by default (estimator only; absent on the pyramid) | "remedy is to BUILD it on the pyramid" | build on pyramid |

### Four-shot assembly and demosaic

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Four-shot residual compensation | cd STREHL_PIXEL_SHIFT_RESIDUAL | default on | 1.43x fine-detail SNR on the scarab | n/a |
| Offsets measured from each group's own windows first | FI gate-windows; cd STREHL_PIXEL_SHIFT_OFFSETS | default on | owner yes 2026-12-12 | n/a |
| Measured-position assembly for refused groups | S1 N11; cd STREHL_PIXEL_SHIFT_ASSEMBLY | default on (`refused`) | refused at first on cost, default after s29 162 -> 65 s; desktop sets it | n/a |
| Colour carry (RGB from four-shot) | cd STREHL_CARRY_RGB | default on under pixel shift | owner decision 2026-11-16; second subject pending | n/a |
| Directional (Hamilton-Adams) demosaic | cd STREHL_DEMOSAIC | refuted by measurement (reverted) | HF power 1.50x in flattest 5 % tiles, 0.99x gradient at sharpest | n/a |
| Direct CFA gather | cd STREHL_DIRECT_CFA | built, off by default (feature-gated) | no quality claim | n/a |
| Filled blue rows in the noise model | FR P6; cd STREHL_FILLED_SITES | built, off by default | 520 of 3168 blue rows filled; "Built and off; not offered" | see FI p6.md |

### Noise

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Spatial noise-floor correction of first two bands | cd STREHL_SPATIAL_NOISE_FLOOR | built, off by default (not compiled by default) | no quality claim | n/a |
| Gate floor scale | cd STREHL_GATE_FLOOR_SCALE | built, off by default | experiment knob (BUILD-GATE-4) | n/a |

### Restoration and sharpening

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Optical restoration (measured diffraction cutoff) | cd STREHL_OPTICAL_RESTORE | default on under pixel shift with colour carry | owner decision 2026-11-16 | n/a |
| Detail budget `safe` (1.7x unrestored noise) | SH D2; cd STREHL_DETAIL | default on | owner decision; desktop Detail control | n/a |
| Restoration model includes gather kernel | 4S item 5; cd STREHL_OPTICAL_RESTORE_GATHER | built, off by default | raises detail and grain together | a noise-neutral gain |
| Restoration noise gate | fixes 2026-12-09; cd STREHL_RESTORE_NOISE_GATE | default on | cd measured, lambda 1 | n/a |
| Glints carried through restoration | SP GR1; cd STREHL_RESTORE_GLINTS | default on (`carry`) | cd measured | n/a |
| Restoration tiles with glints allowed | SP GR2; cd STREHL_RESTORE_TILES | built, off by default (`whole`) | 162-170 of 200 tiles held a glint on the green scarab | n/a |
| Restoration clip `step` | fixes2 2026-12-09; cd STREHL_RESTORE_CLIP | default on | `fused` worse: blend transfer 0.93 -> 0.79 | n/a |
| Stored cutoff for short stacks (1-7 tiles) | FI restore-gear; cd STREHL_RESTORE_STORED_WHEN_SHORT | default on | owner yes 2026-12-11 | n/a |
| Unscreened stand-in for short stacks | FI restore-short; cd STREHL_RESTORE_SHORT_STAND_IN | refused on evidence | planted unscreened 0.55 taken silently (x2.07 vs x1.61) | screening |
| Focus-peak test in focus distance | FI restore-short; cd STREHL_DEPTH_PEAK_FOCUS | built, off by default | experiment | n/a |
| Older Wiener restoration (STREHL_RESTORE) | cd STREHL_RESTORE | built, off by default | registry calls it "DARK" on the default backend | read cd note first |

### Colour, tone and the ground

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Ground keyed to exact black | cd STREHL_TONE_GROUND | default on (`key`) | desktop sets ground_key true | n/a |
| Robust ground region | fixes 2026-12-09; cd STREHL_GROUND_REGION | default on (`robust`) | since 2026-12-09 | n/a |
| Body lift (Q47) | S1 Q47; cd STREHL_TONE_BODY | decided by the owner | never a default: grey ground banded (owner) | owner |
| Gamut knee | SP GT3; cd STREHL_GAMUT_KNEE | default on | clipped channels 13.7 % -> 0.3 % on elytra; hue within 0.23 degrees | n/a |
| HDR gamut blend | cd STREHL_HDR_GAMUT | default on (`blend`) | since 2026-12-09 | n/a |
| Colour matrix for the rig's lamps | S1 Q44, SP GT3; cd STREHL_COLOUR_MATRIX | built, off by default (D65) | needs a colour target under the rig's lamps | a target shot |
| Subject white from diffuse level with shoulder | SH S4/X6; cd STREHL_SUBJECT | default on (from manifest) | owner-set subject | n/a |

### Chromatic effects

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Axial CA: red/blue read from their own focus | a7cr-full-potential; cd STREHL_AXIAL_CA | built, off by default | opt-in until measured on more than one subject | second subject |
| CA by component (shares, own-band scales) | 4S item 8; cd STREHL_CA_COMPONENTS | built, off by default | one subject, one light | second subject |
| Colour differences smoothed at 1 px | cd STREHL_CHROMA_FILTER | default on (`smooth`) | a7cr-status: "colour detail measured and then blurred" by it | n/a |
| Wiener filter of colour differences (`measured`) | 4S item 3; cd STREHL_CHROMA_FILTER | built, off by default | red error 82 % -> 12 % of signal (MEASURED); needs CA components; streaks unexplained | streaks explained; second subject |

### Defects, dust and specks

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Self-built flat field (response pattern) | 4S item 1; cd STREHL_SELF_FLAT | built, off by default | opt-in | n/a |
| Defect map correction (dust, hot) | cd STREHL_DEFECT | built, off by default | "control under protest": coordinate disputed (ORCH) | coordinate settled |

### Export and encoders

| idea | where | state | evidence | reopen if |
| --- | --- | --- | --- | --- |
| Dither 8-bit output | fix-finish-2026-12-09; cd STREHL_DITHER | refused on evidence | treads fall 17-41 % -> 2-6 % but low-frequency error; "NOT a candidate" | read cd note |
| Lanczos clamp | cd STREHL_LANCZOS_CLAMP | default on | since 2026-12-09; Mitchell default never clamps | n/a |
| SDR+HDR gain map in one AVIF | FR D6; cd STREHL_GAIN_MAP | default on (offered; per preset) | export format choice, no pixel change | n/a |
| Exif in one extent (ffmpeg could not open) | FI avif-exif; cd STREHL_AVIF_EXIF | default on | container fix | n/a |

## 4. Refuted or refused: do not re-propose without new evidence

Pre-2026-11-28 entries come from the docs inventory, `experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md`
("DI"), List 3; its own source aliases (QI, QR2, FP, IQ, SR01...) are defined in its "Conventions".

Merge, fusion, restoration:
- Frame registration refinement v1 (`STREHL_REFINE_FRAMES`): green fine detail 0.814 -> 0.783 (QI:191-253).
- Fusion gated on agreement with the election removes the gain; calibrated fusion with bands per site plane
  stuck at 0.92 detail (DI List 3).
- Joint three-channel filter to borrow detail 1.00-1.07x; locally adaptive restoration 1-2 %; wider or
  signed weights across focus: ceiling 7.6 best frames (QR2).
- Gather kernel in the restoration model: SNR unchanged (QI:255-279). Sharper resampler (Lanczos 3):
  detail and noise both x1.11. `hard-max` selection: detail x1.13, noise x1.85 (FP:613-615).
- Member-residual compensation at N_eff 12 is neutral on still groups; its 1.43x came from rescuing
  demoted groups (FP:885-904).
- Axial colour v1: fine detail -5 to -7 % (FP:295-318). Chroma smoothing at 2 px smears colour edges.
  Linear restoration on a specular subject: -259 DN beside a glint (FP:68).
- Pixel shift as resolution at this aperture: indistinguishable from four averaged exposures on a still
  group (AI14:147-152). Its measured gain is SNR (1.8x green fine-detail SNR, a7cr-status).
- Defect map for four-shot stacks: no photosite more than 5 % off. A stiffer rig for member scatter:
  already at the static floor 0.05-0.08 px (QR2:484-501).
- Cutoff-fit repairs (noise-spectrum subtraction, dropping near-pinned tiles, sub-ceiling tiles); fixed
  0.70 px target (amplitude 0.83/0.66) (DI List 3).
- Finer focus step for detail: the stack already keeps 1.13-1.59 of its sharpest plane's signal power
  (SHD:511-519).
- Clip mask in the election (M54); outlier mask (fires on 29.55 % of a still subject); soft gate (cuts a
  textured patch 30.5 %); fitted shrinkage correction transferred across scenes (0 of 18 pairs, worst
  83.4x worse); `GAIN_ONLY` PRNU; deconvolution (M115 R_SNR 1.0014, CI 0.965-1.038); crop-early;
  blur-equalised edges (DI List 3).
- Occlusion ordering rules without an opacity estimate (four attempts); per-channel focus offset on Bayer
  input (red fringing 2.965 % -> 10.341 %); RGB fusion on Bayer input (chroma 1.48-1.57x) (IQ).
- Breathing super-resolution: 19-28 % MSE in synthetic rows, nothing visible; rejection rested on 1-D
  diversity, so pixel shift changes the premise (SR01; DI J1).
- Temporal energy guidance: erases weak single-frame detail; the 5.40-12.43 % variance drop mostly
  appeared with the placebo too (docs/temporal-energy.md; independently verified).
- Directional (Hamilton-Adams) demosaic: reverted; HF power 1.50x in flattest tiles (cd STREHL_DEMOSAIC).
- Averaging coarsest pyramid bands; band-0 significance test (cd, both measured, both left off).
- Guide tone N4 (f/22 guide frames as coarse truth): no glow removed; f/22 reference glowier than the
  stack; haze around small bright features (experiments/n4-guide-tone-2026-11-29, "(c) do not wire").
- Unscreened stored cutoff for short stacks: a planted 0.55 taken silently (cd STREHL_RESTORE_SHORT_STAND_IN).
- Tone pin `step` arm: limit fitted on one stack; planted 3 % sheen moved white +3.06 stops (cd STREHL_TONE_PIN).
- Restoration clip `fused`: blend transfer 0.93 -> 0.79 (cd STREHL_RESTORE_CLIP).
- 8-bit dither: not a candidate on current evidence (cd STREHL_DITHER, fix-finish-2026-12-09).
- Rebuilt highlight groups placed by fields: no difference, 15 s cost (cd STREHL_HIGHLIGHT_REBUILD_FIELDS).
- Body lift as a default (Q47): refused by the owner; greys and bands the ground (FR section 10).

Capture (DI List 3, all before 2026-11-28):
- Settle time: no effect from 100 ms to 2 s. ISO in place of exposure: SNR 12.1 vs 11.0 (worse).
  Finer steps for noise: -21 to +19 %, no direction. Every fourth plane: detail 0.943-0.967.
- 1 s exposure at closest focus keeps 0.65-0.82 of fine signal; a shorter exposure is not the cure for a
  moved group (CT:69-79; GRND:321-327).
- Highlight groups only where the glints are (pins at every one of 76 positions); energy-against-noise
  and band-ratio focus measures; the half-height sweep rule (GRND).
- Subject-weighted plane check and `focus-step --subject` on dark backdrops: no change (S4R).
- Sony AF metadata as a focus prior: no improvement (docs/sony-focus-metadata.md:62-64).
- Raw per-pixel sharpest-frame depth: speckle 34.4 % vs 0.868 % (DS2).

Export: higher AVIF effort 172.5 s vs 39.0 s for 2.6 % (g-develop.md:120-124).
