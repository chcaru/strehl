# Specular subjects: a quality plan from the green scarab

**Status:** Proposal, mostly built (2026-12-05, installed as desktop-589fd3971b953348, not committed).
- Defaults: GA, GH1 and GT1 (2026-12-04); GR1 and the gamut knee (GT3) in the engine
  (2026-12-05).
- In the desktop: GT1 in Develop as a measured key, GT2, GT3 and GU1/GU2.
- Built, gates failed: GS1 with GS2 on it, and GR2.
- Refuted: GH2's premise. GH3 is a warning and a switch.
- Checked, kept as a control: the Q44 matrix.
- Not done: the rig and capture items (GA5, GC, GL, a second subject).

See [Implementation status](#implementation-status-2026-12-04) and the record's
[third round](../../experiments/specular-subject-impl-2026-12-04/README.md#third-round-the-tracked-list-2026-12-05).
Every further item ships behind a default-off switch until its gates pass.
**Date:** 2026-12-04.
**Owner's question:** the latest green-scarab stack is disappointing: "the detail simply
isn't there", "strange artifacts in highlight fusion i think", "other issues". Diagnose it,
and say what would improve image quality across the board, from the rig through the driver
and the engine to the desktop.
**Scope:** engine alignment, merge, highlight fusion, restoration, colour and tone; capture
host; light; desktop. Stage labels (GA, GS, GH, GR, GT, GC, GL, GU) are plan-local; allocate
milestone rows before dispatch.
**Not in scope (two other lanes own them):** the exposure ladder (N13 to N16) and the
four-shot path (Q27, Q28, the rebuild's plausibility cap and second subject). Where this
plan touches the same files it says so.
**Audience:** the owner, then an implementing agent.
**Evidence:** [`experiments/green-scarab-quality-2026-12-04/`](../../experiments/green-scarab-quality-2026-12-04/README.md)
(commands, scripts, numbers, the corrected warp map, pictures kept out of Git).

Labels: MEASURED, VERIFIED (read in a log, or checked against an independent instrument),
READ (read in the source by a reviewing agent, not run), DERIVED, ARGUED, UNVERIFIED. Every
number is from the record unless marked. The record was not independently reviewed.

Survey items named here (Q7, Q17, R10 and so on) are those of
[the improvement survey](2026-11-improvement-opportunities.md). This plan does not add to
that list. It ranks part of it on a subject that makes it matter, adds the mechanisms found
on the way, and turns it into a build order.

---

## Implementation status (2026-12-04)

Record: [`experiments/specular-subject-impl-2026-12-04/`](../../experiments/specular-subject-impl-2026-12-04/README.md).
GA, GH1 and GT1 are on by default since the second round of 2026-12-04 (rule 51 timings,
optimisations and the remaining cost in the record's "Performance and defaults"); `off` is
byte-identical to the build before (MEASURED). Nothing installed.

| Stage | Switch | State |
| --- | --- | --- |
| GA | `STREHL_ALIGN_TILES` (default `infocus`) | Built and default; GA6 gates met on this stack and the 2026-11-28 wing (census span 4: 0.29 against 0.45 px; wing 0.17 against 0.30). `strehl follow` journals the survey. A closing render pays the tile pass (about 11 s scarab, 13 s wing), a later render nothing; the owner to accept. Owed: GA5 |
| GH1 | `STREHL_HIGHLIGHT_SHIFT` (default `fallback`) | Built and default: 182 of 182 planes fused (was 94), +4.6 s on the scarab's GPU fold. Shift used by its standard error only up to 0.5 photosite; the nearest-planes median and the borrowed-pair hand-over gate not built. Open: placement median 0.129 to 0.148 px from ten newly fused planes |
| GT1 | `STREHL_TONE_GROUND` (default `key`) | Built on a key measured from the picture, **not** the outline matte below (see the correction in GT1); default for a dark ground covering 10 % or more of the frame; `result.tiff` only, not yet the desktop's Develop |
| GS2 | `STREHL_FUSION=prior` | Built on the existing depth map without GS1; **gates failed** (elytra p99 3.26 against 4.0; tarsus haze +16 %; the wing's two layers break it). Build GS1 first |
| GR2 | `STREHL_RESTORE_TILES=capped` | Built; **gates failed** (scarab 50 tiles, still a stored fit; the wing loses its own fit). Superseded by GR1's split |
| GT3 | `STREHL_GAMUT_KNEE` (default `on`); Develop's knee and wide-gamut export | Built 2026-12-05: a hue-keeping knee before the grey blend in Develop and the engine, one limit function shared; P3 and Rec.2020 developed in their own primaries. Elytra clipped channels 13.7 % to 0.55 %, hue 0.23 degrees. Develop drag p95 +1.2 ms for the owner to accept. Q44: `STREHL_COLOUR_MATRIX=interpolate`, a control; the daylight matrix is about an eighth of the out-of-gamut blue |
| GR1 | `STREHL_RESTORE_GLINTS` (default `carry`) | Built and default 2026-12-05 (cap 4): detail far from glints 2.80 x the unrestored against the guard's 2.10 on the scarab, 1.23 against 1.00 on the wing |
| GS1 | `STREHL_FUSION=surface` | Built 2026-12-05; GS2 on it still fails (elytra p99 at most 3.4; haze beside legs up). Control |
| GT1 in Develop, GT2, GU1, GU2 | desktop | Built 2026-12-05 (records `gt1-develop.md`, `gt2-gt3-gu.md`) |
| GH2, GH3 | `STREHL_HIGHLIGHT_CEILING` | GH2's premise measured and refuted; GH3 a warning and `guarded` |
| Others | none | Not built: GS3, GS4, GR3, GA5, GC, GL, GU3 |

## 1. Answers

**Most of what looks like highlight-fusion damage is not highlight fusion.** Five things
are wrong, and they stack. In order of how much each costs this photograph:

1. **Half the stack is misaligned.** Planes 0 to 90 hold the legs, claws and underside.
   Frames that are in focus together sit 0.67 plane px apart at four planes' distance
   (median over in-focus tiles; 1.3 output px) and 1.35 at eight, against 0.43 and 0.93 in
   the second half (MEASURED). The engine's map has the lens barely changing magnification
   through the first half and drifting 23 plane px vertically; neither is real. Rendering
   the same stack through a corrected map, with nothing else changed, turns doubled leg
   outlines and smeared spines into single, crisp ones, lifts the engine's own
   per-frame placement score from a median frame rms of 0.282 plane px to 0.127
   (VERIFIED, `STREHL_PLACEMENT_CHECK`), raises the merged result's measured response at
   0.4 cycles/px from 0.10 to 0.12, and recovers 1 % of the field of view (coverage 0.9815
   to 0.9918).
2. **The merge draws glints at the wrong depth.** A glint is the lamp's image in a small
   curved mirror. On this beetle a glint stays compact for a median of 14 planes while the
   surface texture under it stays sharp for about 3.5, and it moves sideways against that
   texture by a median of 2.8 output px while it does (a tenth of them more than 13.6)
   (MEASURED, one tile). The election takes the sharpest plane per coefficient, so it
   assembles each glint from many planes: on the wing cases the sharpest plane is more than
   7 planes from the surface at 21 % of pixels, and the result is fat flat bands where one
   frame shows chains of shaded beads. The existing depth-guided fusion draws the beads
   correctly but hazes the dark legs and runs on the CPU fold only.
3. **88 of 182 planes were never fused** (VERIFIED, render log: "shift unmeasurable"). The
   test that refuses them was written for equal exposures (READ). Those planes are where
   the legs are in focus, so every leg glint is a white blob with a coloured rim. Where
   fusion did run it replaces an 8 x 8 photosite window around any bright sample, so a ring
   of body around each glint is rebuilt from the short exposure at about 16 times the noise
   (READ and DERIVED, not measured on output); 63 % of the 117 million replaced sites had no
   pinned sample in their window (VERIFIED, log counts).
4. **The pyramid collapse overshoots around glints and the clamp hides it.** With the hull
   clamp off, blotches at about the body's own level surround every glint (MEASURED by
   eye). With it on, those places sit on the clamp, which is the "blotches and coloured
   rims" of survey item Q4. Restoration then rings the glints black (gone with restoration
   off).
5. **The tone and the colour space hide what is left.** White is placed at 1.2 and the
   body's median is 0.0108: the beetle sits 6.8 stops under white and renders as glare on
   black (VERIFIED). The glints' colours lie outside BT.709: 28 % of wing-case samples have
   negative blue, by 22 % of luminance at the median (MEASURED), and are clipped to a flat
   yellow on the way to sRGB. The same master with the body placed, the glints compressed
   and the ground matted to black shows the legs, margins and pronotum (prototype picture).

**What is not wrong** (MEASURED): the capture was steady (the four members of a group agree
in flux to 0.6 %); the base frames barely clip (0.0002 to 0.24 % of sites per plane); the
short frames have 1.6 stops of headroom left (a note for the ladder lane).

**One defect is still unexplained.** A two-pixel mesh (row stripes) on bright defocused
glare survives with highlight fusion, the hull clamp, restoration and colour carry each
switched off, turns into a checker when only member 1 is folded, and is explained neither
by members of unequal brightness nor by the two green photosite types disagreeing (both
measured and rejected). GR3 gives the bisect.

**The physical cause sits upstream of all of it.** Two small lamps and a mirror-like cuticle
make a scene whose glints are 8 to 40 times the base exposure's full scale over a body at
1 % of it. Software can render that scene well; only a larger light source makes it a
different scene (stage GL).

### What each stage should buy

| Stage | Change | Evidence that it helps | Effect on this stack |
| --- | --- | --- | --- |
| GA | Register on in-focus surface texture, direction-aware, glints excluded | MEASURED and VERIFIED end to end with a hand-built map | Legs, claws, underside sharp; the whole first half |
| GT | Body-placed tone with a matte, glints dial, wide gamut | Prototype picture; MEASURED gamut numbers | The beetle is visible; glints keep their hue |
| GH | Fuse every plane; replace per sample, not per window | VERIFIED counts; READ and DERIVED mechanism | Leg glints resolved; no noise ring around glints |
| GS | A surface prior on the election | MEASURED on a prototype tile and with the existing depth fusion | Glare bands become beads; fewer halos |
| GR | Restore the body and carry the glints around the filter | MEASURED by eye (rings go with restoration off) | No black rings; restoration everywhere |
| GL | A dome around the subject | ARGUED (R10) | The scene's range falls by an order of magnitude or two |

---

## 2. Rules for the implementer

1. **Stay out of the other two lanes.** Do not change the exposure tiers, their planning or
   their reaction, nor the group assembly, its measured-position rebuild or its gates. GH
   edits `crates/strehl-cli/src/highlight-fusion.rs`, which the ladder work also edits:
   land the ladder first or agree one owner for the file, and write GH2 for a list of
   exposure rungs, not one companion. Other agents have uncommitted work in
   `strehl-cli/src/` and `strehl-ui/src/`: scope every commit with `git commit -- <paths>`.
2. **Every stage starts with its instrument and the input that makes it fail.** The gates
   below name both. Run flat-ROI controls first for anything about sharpness or noise.
3. **Default-off switch first, declared in `scripts/check-defaults.py`.** With the switch
   off, output bytes equal the build before, on both folds. Shipping follows ledger rule 51:
   time both passes on the GPU and CPU folds, on this stack and on a plain one, against the
   same build with the switch off.
4. **A second subject before any default changes.** This plan's evidence is one stack. Use
   a non-specular stack (the dragonfly wing or the weevil) as the "do no harm" arm of every
   gate.
5. **Do not reopen closed branches without the changed premise.** This plan proposes no
   clip mask in the election (M54) and no value-admission gate; pinned samples are dealt
   with by fusing every plane (GH1). It discards no alignment span (ledger rule 6); edges
   enter with the information they carry. It stores no magnification track in a lens
   profile; scale is fitted per stack. It widens no election weights across focus; GS
   narrows them.
6. **Prior work to read before each stage:** alignment, M103 (and its retraction, section
   16), M6, Q6's record (`q6-placement-2026-11-28`), `q2-rotation-2026-11-28`,
   `n3-guide-align-2026-11-29`; merge, BUILD-ELECT (defocus veil scored as focus; the
   discriminating axis is spatial scale), ORCH-veiling, M93, M96, the depth-fusion records
   behind `STREHL_FUSION`; glints, `experiments/fine-support-guidance/charter.md` and
   `experiments/raw-affinity-support/next-motion-audit.md` (through-focus motion is not a
   cue for which frame owns a pixel; this plan does not use it as one).
7. **Capture corpora stay read-only.** Isolate every engine run with a private
   `STREHL_CACHE_DIR`; a warp map goes in with `STREHL_WARPMAP`.

---

## 3. GA. Alignment that follows the surface

Survey items Q7, Q8, Q9 and Q10, with two additions from this stack: glints must not vote,
and a tile must vote only along the directions its texture can measure.

**Why the present method fails here** (READ unless marked). Tiles are matched on linear
data with no brightness cap, so the brightest structure decides, and in the first half of
this stack that is the wing cases' defocused glare. Glare is not a surface: it moves through
focus on its own (MEASURED, 0.09 half-resolution px per plane on in-focus glints, in every
direction). Every tile and every edge counts equally. The legs, which are what is in focus,
are long thin features radiating from the body: a tile on a leg measures the shift across
the leg and not along it, and the along-leg component is the one that carries scale. An
equal-weight fit of the in-focus tiles reads the first planes' scale rate as +7 +- 7 ppm
per plane; weighting each tile by its structure tensor reads +27 (MEASURED).

### GA0. The instrument, first

An **in-focus pair census**, printed by `strehl align` and by the render, and written to the
alignment journal:

- For spans 1, 2, 4 and 8, for each third of the stack: the median and 90th percentile of
  the residual between measured tile shifts and the map's prediction, along each tile's
  best-measured direction, in plane px, over tiles in focus in both planes. Report the tile
  count beside each figure.
- Held out by tile parity: tiles with even (column + row) are fitted, odd ones are scored.
- It is the survey's Q6 between neighbours; `STREHL_PLACEMENT_CHECK` (frame against merged
  result, after the fold) stays as the second, independent score.

Controls, each run before the census is used:

| Control | Expected reading |
| --- | --- |
| Failing input: the present map on this stack | span 4, planes 0 to 90, at or above 0.6 px (MEASURED 0.667 without the parity split) |
| Plant: one plane's placement composed with (+0.5, 0) plane px | that plane's two span-1 edges read +0.5 +- 0.05 in x; the render's bytes do not change when the plant is in the instrument only |
| Plant: 40 ppm of scale per plane over 20 planes (Q9's control) | recovered within 5 ppm |
| Noise floor: members 1 and 2 of one four-shot group (same focus, known one-photosite step) | residual at or under 0.02 px |
| Synthetic stack with measured curvature (ledger rule 6, M103 amendment) **and planted glints that stay sharp 14 planes and slide 0.1 px per plane** | the new method's census stays under 0.1 px at span 4; the present method's does not |

The last row is new. A plant without sliding glints cannot express this failure.

### GA1. What is registered

- Member 1's green at half resolution, as today (Q11, four-shot data, is a later step).
- Variance-stabilise with the injected noise model (square root of gain x signal plus
  read noise squared), then cap at 8 times the median of the plane's samples inside the
  subject outline (the whole frame if there is none), not below 2 % of full scale. The cap
  is on the registration input only.
- A fine band: difference of Gaussians of 1 and 3 px.

### GA2. How a tile is measured

- Keep the integer ZNCC search for the coarse shift. Refine with weighted Lucas-Kanade on
  the band (Q8).
- Weight per pixel = the smaller of the two planes' pooled band energies (Gaussian of
  6 px), times an **in-focus mask** for each plane, times a **glint mask** for each plane.
  - In-focus mask: the cell's band energy is at least 0.3 of its own through-focus maximum.
    The maximum comes from one pass over all planes at one eighth scale, placed with a
    nominal magnification rate (the previous map's median rate, or 9e-5 per plane on the
    first run).
  - Glint mask: zero within 6 px of any sample above the cap in either plane.
- Per tile, keep the shift, the 2 x 2 weighted structure tensor **A**, the weighted residual
  variance, and the masked coverage. A tile with coverage under 5 % is not a measurement.
- Grid: 24 x 16 tiles of 192 px on the half-resolution plane (the guide registration's
  grid). All default spans stay. An edge whose tiles all fail is absent and counted; it is
  not discarded by span.

### GA3. The solve

- Unknowns per plane: log-scale, rotation, translation; reference plane fixed; gauge and
  pixel scale stated in the banner.
- Data term per tile: residual weighted by the inverse of
  `C = kappa^2 * variance * inverse(A) + (0.03 px)^2 * I`, Huber at 2. This is what lets a
  leg vote across itself and not along itself.
- `kappa` is measured per stack, not tuned: after a first solve, set it so that the median
  whitened span-1 residual equals the chi-square (2 degrees) median, and solve again. On
  this stack the formal Lucas-Kanade variance is about 50 times too small (MEASURED:
  whitened median 4.7 at `kappa` 12), because the misfit is model error, not noise.
- Priors, against **commanded focus position** from the manifest, not frame order (Q10):
  second differences of log-scale at 3e-7 per plane squared, of translation at 0.03 px.
  Rotation held at zero for a stack focused by the lens (the arm
  `q2-rotation-2026-11-28` built behind `STREHL_ALIGN_ROTATION`); a free arm stays for
  comparison.
- Then try the parsimonious model: log-scale as a low-order function of focus position
  through `solve_poly`, which exists and is unreachable today. Keep it if the held-out
  census is no more than 5 % worse than the free track.
- Fit nothing from a profile. A remembered magnification-against-focus curve (survey S4)
  may be reported beside the fit as a check; it is not an input.

### GA4. Never worse, and said out loud

Compute the held-out census for the new map and for the present method's map. Use the lower.
Print both ("in-focus census, span 4: 0.42 px; the previous method 0.67 px") and carry both
to the desktop (GU1). The coverage crop follows from the map and needs no change.

### GA5. An independent truth for magnification

The corrected solve on this stack gives a scale rate that climbs from 27 to 91 ppm per
plane and falls to 42. A lens's breathing over 2 % of its travel should be smoother, so
part of that shape is probably residue of the same contamination (ARGUED). Measure the
lens directly: `experiments/green-scarab-quality-2026-12-04/rig/breathing-sweep.py` takes
14 single shots at f/22 across the plan plus the first position again, as test captures,
and restores aperture, exposure, shot count and power. It was written and not run (the
controller was off the network). Register neighbouring sweep frames with GA2 and compare
scale against focus position with the stack's fitted track.

Gate: the fitted track agrees with the sweep within 10 ppm per plane over every 15-plane
range. If it does not, the low-order model of GA3 becomes the default and the sweep's curve
is the reference in the test, not a profile entry.

### GA6. Gates and cost

- On this stack: held-out census at span 4 at or under 0.45 px in every third (present
  0.67 in the first half); `STREHL_PLACEMENT_CHECK` median frame rms at or under 0.15 plane
  px (present 0.282; the hand-built map reached 0.127); coverage at or above 0.990.
- On a non-specular stack: census and placement score not worse than the present method's
  by more than their run-to-run spread.
- Native crops of the tarsus, a claw and a hind leg against the present render, same
  display transform, coordinates recorded. The pictures illustrate; the placement numbers
  decide (M103's retraction is the reason).
- Cost: the map is a pure result cached in the sidecar under a new strategy name, so later
  renders are unchanged. State the first render's added seconds against the present
  alignment on both stacks; the measurement runs on the device where the fold already
  does.
- Where: `crates/strehl-core/src/align.rs` (`ncc_tile`, `fit_similarity`, `fit_stage_impl`,
  the global solve, `solve_poly`), `crates/strehl-cli/src/align_cmd.rs` (`DEFAULT_SPANS`,
  the edge journal), `crates/strehl-cli/src/guide-align.rs` for the sharp-tile precedent.
  Switch: `STREHL_ALIGN_TILES=infocus`.

**Available today, with no code:** `STREHL_WARPMAP` pointed at
`experiments/green-scarab-quality-2026-12-04/results/corrected.warpmap.txt` re-renders this
one stack with the corrected map (it is a hand-built map for this stack only).

---

## 4. GS. A surface-first merge

Survey items Q17, Q14, Q19, Q20 and Q23 as one change: the election keeps choosing, but
only among planes near the surface.

**Why.** Per coefficient, the weight is a power (2 to 8) of signal over noise, with no
normalisation by brightness and no knowledge of depth (READ). A glint's edge beats body
texture by orders of magnitude in any plane where it is compact, and it is compact over four
times the texture's depth of field and in a different place in each plane. The same blind
choice lets coarse bands come from planes where a glint is a wide disc, which is what makes
the collapse overshoot.

### GS0. Instruments

| Instrument | Reading now | Failing input |
| --- | --- | --- |
| Flat-ROI noise, a dark ground patch and a smooth body patch | to be recorded first | a merge that elects single frames on flat ground reads higher than the mean |
| Off-surface share: fraction of finest-band winners (from `STREHL_PYRAMID_WEIGHT_DUMP`) farther from the depth map than twice that band's measured width | to be recorded; the prototype's equivalent is 21 % beyond 7 planes on the wing-case tile | the present render |
| Glint concentration in the fixed elytra crop: 99th percentile of green, and area above 1.0 | 2.18 and 3.0 % (depth fusion: 4.5 and 8.8 %) | the present render |
| Collapse overshoot: rms difference between `STREHL_HULL=unclamped` and clamped in the fixed tarsus crop | 0.0034 (body level there about 0.01) | the present render |
| One-frame witness: native crops against the in-focus single frame, same transform | fat bands against beads | the present render |
| Detail on a non-specular stack: the restoration's measured system response on in-focus tiles | to be recorded | default-width depth fusion (its own record: 0.78 to 0.80 of the election's detail) |

### GS1. The depth map the prior needs

The render already measures a depth map during the fold (594 x 396 cells of 8 plane px on
this stack, `merge_cmd/depth-guide.rs`), but only by the end of it. The prior needs it
before the first frame is weighted.

- Make it a pure per-stack result: one pass over member 1 of every plane at one eighth
  scale, cached in the cache directory beside the warp map and keyed by the map's digest.
  First render pays the pass (decode on the decoder threads, energies on the device); later
  renders pay nothing. Reuse the pass GA2 needs for its in-focus mask: one pass, two
  consumers.
- Per cell and plane, a **contrast energy**: energy of the two finest bands of the capped
  signal (GA1's cap, so glints do not enter) divided by local mean squared plus noise
  variance. A dim leg then competes with a bright veil, and a smooth ramp scores nothing
  (BUILD-ELECT's lesson).
- Candidates: maxima over planes whose width is within 0.5 to 2 times that band's measured
  through-focus width. Confidence: peak over median.
- Regularise among confident cells: keep the two best candidates per cell and choose with a
  truncated-linear smoothness term (a few sweeps at cell scale), so a leg over a wing case
  stays a step and is not smoothed into a ramp. Cells with no candidate inside the subject
  outline take the nearest confident depth; cells outside it are labelled ground.
- Output: depth in planes, its uncertainty in planes, and the ground label. Write it with
  `STREHL_DEPTH_MAP` for inspection.

### GS2. The prior

- At pyramid level `l` multiply frame `k`'s weight by
  `exp(-0.5 * (k - depth)^2 / (a_l^2 + uncertainty^2))`, with
  `a_l = min(width_l, 6 planes)` and `width_l` the level's measured transfer width (3.5,
  5.7, 9.0, 11.2, 14.0, 17.5, 21.9, 27.4 frames on this stack). The base band uses 6.
  The cap on coarse levels is the point: their own widths are what let a far plane's veil
  in.
- Where the uncertainty is large the factor tends to 1 and the merge is today's. The
  ensemble gate keeps working and now averages only planes in the window, which is Q14.
- Ground cells: plain mean of the planes within the window around the nearest subject
  depth (Q23); with a subject outline the tone mattes them to black anyway (GT1).
- Build the hull's minimum and maximum only from frames whose prior factor exceeds 0.05,
  and clamp and report per pixel, not per plane (Q16).
- Both folds: where the weight is formed in `crates/strehl-core/src/pyramid.rs` (the
  `(excess / floor / SNR_REF)^p` site) and in `crates/strehl-gpu/src/fold.wgsl`; depth and
  uncertainty as one two-channel texture at cell resolution, sampled bilinearly. Nothing is
  listed or uploaded per site.
- Switch: `STREHL_ELECTION_PRIOR=surface`.

### GS3. Contingency: carry the glints around the pyramid

Only if GS2's overshoot gate fails. Per sample split `x = d + s` with
`d = cap * g(x / cap)`, `g(u) = u` up to 1 and `1 + ln(u)` above, `cap` 8 times the local
body level. Merge `d` as now; accumulate `s` with the prior's weights alone (no bands);
add. One frame in, the same frame out, exactly. It bounds the contrast the pyramid sees
from about 4000:1 to about 60:1.

### GS4. Research, each with a way to fail

- **Glint tracks as data.** A glint's sideways velocity through focus says where in the
  lens's pupil its light passes, which constrains the facet's tilt. A per-glint slope map
  is a measured micro-relief of the cuticle and an input to relighting. First step: on the
  wing-case tile, does the slope direction correlate with the gradient of the depth map
  under the glint? No correlation above a shuffled null ends it.
- **Veil subtraction.** With depth and the glints' in-focus images known, predict the light
  each plane receives from glints focused elsewhere (a disc that grows with distance in
  planes) and subtract it before the merge. First step: measure the veil in the surface
  plane between beads against the through-focus minimum there. If it is under 10 % of the
  body level, stop.

### GS5. Gates

- This stack: elytra crop 99th percentile at or above 4.0; off-surface share under a third
  of the baseline's; collapse overshoot at or under 0.001; the tarsus and hind-leg crops no
  hazier than the baseline (median of a recorded dark-ground patch not higher), which is
  where the existing depth fusion fails.
- Non-specular stack: detail at or above 0.98 of the baseline's; flat-ROI noise not above
  the baseline's by more than 3 %.
- Cost per rule 51, both folds, both stacks; the first-render pass stated in seconds.

---

## 5. GH. Highlights on every plane, one sample at a time

Coordinate with the ladder lane (rule 1). Survey Q19 is answered here by leaving no pinned
sample in the fold, not by masking.

### GH1. A registration that does not refuse

- `measure_shift` in `highlight-fusion.rs` accepts a pair only when `structure` exceeds
  0.8. Replace the test with the shift's own standard error from the same fit (residual
  variance times the inverse normal matrix); accept at or under 0.15 photosite.
- When the measurement fails, in order: the median accepted shift of the four nearest
  highlight planes (the short group follows its base group within seconds, and members
  move 0.06 to 0.10 px rms on this rig); then zero. Never leave a plane with pinned base
  samples on the base exposure alone. Report which source each plane used.
- Apply the hand-over gate to borrowed pairs as well (they are ungated today; this stack's
  hand-over planes range 0.905 to 1.057).
- Gates: on this stack no plane with pinned sites is left unfused (present: 88 planes
  refused); the tarsus glint resolves; a planted half-photosite shift on a plane the old
  test refused is recovered within 0.1; with the switch off, bytes equal the build before.

### GH2. Replace at the tap, not in a window

- Today each output site looks up the brightest base sample in an 8 x 8 photosite window
  and blends the whole gathered value toward the short exposure. Instead, inside the
  gather kernel, test each of the 16 base taps on its own value: under the ramp, use it;
  on the ramp (0.75 to 0.90 of the pin), blend it with the short exposure's sample for
  that site, scaled by the measured ratio and placed by the measured shift; above, replace
  it. A dark site beside a glint then keeps its own low-noise samples and takes from the
  short exposure only what its kernel takes from the glint.
- Variance for the election: the sum over taps of weight squared times each tap's own
  modelled variance. Accumulate it in the same loop.
- Write it for a list of rungs: each rung's taps are tested against that rung's own pin.
- Both folds; the short exposure's mosaic is already on the device. No per-site lists.
- Gates: noise in the annulus 2 to 6 px outside glints on one fused plane, against the
  base-only gather where nothing is pinned (expected to fall to near the base's, from
  about 16 times it); replaced-site count near the pinned-footprint count (present 117
  million against 44 million); a one-frame stack with no bright sample unchanged in bytes.

### GH3. The image-wide ceiling

`ceiling_factor` raises the develop ceiling for the whole picture by the smallest fused
ratio (READ), so a pin on an unfused plane is never neutralised. Make it per plane. After
GH1 it should have nothing to do; keep it correct for stacks with no short group.

---

## 6. GR. Restoration and colour

### GR1. Restore the body, carry the glints

- The restoration kernel reaches 32 px and its guard about 10 to 18 (READ); glints ring
  black outside the guard (MEASURED: gone with restoration off), and the guard leaves
  5.9 % of the frame unrestored.
- In the square-root domain split the merged image into `min(y, cap)` and the excess, with
  `cap` the square root of 8 times the local body level. Filter the first, add the second
  back. Remove the guard.
- Gates: mean of the annulus 3 to 8 px outside glints at or above 0.97 of the unrestored
  image's; glint cores unchanged; the noise budget line unchanged; a stack with no glints
  unchanged within rounding.

### GR2. Measure the response on capped data

163 of the 200 tiles planned for measuring the system's response were set aside as near
clipping, and the baseline fell back to another stack's stored cutoffs (VERIFIED). Measure
on the capped signal so those tiles count. Gate: at least 150 usable tiles on this stack
and a cutoff fitted from this stack. (With the corrected map alone the fit already
succeeds on 33 tiles.)

### GR3. The mesh (survey Q4): a bisect

- Witness: master px x 8300 to 8430, y 1850 to 1950 of the baseline (plane px about 4117,
  937), bright defocused glare beside the tarsus. Row stripes of period 2.
- Already excluded, each by one arm or measurement: highlight fusion, hull clamp,
  restoration, colour carry, unequal members, green-site imbalance.
- Next: dump the winning frames there with `STREHL_PYRAMID_WEIGHT_DUMP`; render the single
  winning plane alone from an isolated input copy, assembled and member-1; if one plane
  shows the mesh, dump its twelve gathered planes and compare native against carried
  samples on that patch; if no single plane shows it, it is made between planes, and the
  suspect is noise-driven switching between planes of very different glare brightness.
  GS2 would then remove it; check after GS2 before building anything.

---

## 7. GT. Tone and gamut

### GT1. Place the body, matte the ground

> **Correction (2026-12-04, implementation):** the outline is not a matte. Overlaid on the
> renders, this stack's outline leaves out claws, leg tips and every leg's setae, and the
> 2026-11-28 wing's outline is a region of interest drawn across the wing (VERIFIED,
> `experiments/specular-subject-impl-2026-12-04/outputs/outline-*.png`). Built instead:
> a key on the picture (background region from the ground measurement, luminance over its
> median blurred and maximised over a 4-quad disc, threshold one stop over the
> background's p99.9, one-stop feather), with Q47's body placement. The bullets below are
> the original proposal.

- Successor to `STREHL_TONE_BODY` (Q47), whose lift left a grey banded ground. The ground
  must render pure black, so do not lift it: remove it.
- With a subject outline (the capture's, or the automatic one): measure a per-channel
  pedestal in a ring outside the outline (0.00008, 0.00054, 0.00097 on this stack) and
  subtract it; place the subject's median (after the highlight set-aside) at a target,
  default 0.12 linear; compress above a knee of 0.30 with a logarithmic shoulder that
  lands the brightest sample on 1; multiply by a matte that is the outline grown 4 output
  px at full size and feathered, so the ground is exactly zero.
- Without an outline: today's tone.
- Controls: "Body" (the target) and the existing contrast. Gates: ground samples outside
  the matte exactly 0 in the output; no banding inside the feather (the 8-bit export
  dithers, Q46); the picture against the prototype in the record.

### GT2. A glints control

Split the master as in GR1 (`min(x, cap)` and the excess) at Develop time and scale the
excess by a "Glints" value from 0 to 1.5 before the shoulder. At 0 the beetle is its body
colour; at 1 it is the capture. No merge change. It replaces the tone-only "tame glints"
shoulder as the way to quieten a specular subject.

### GT3. Colour outside sRGB

- Keep the linear master unclamped (it is). Add wide-gamut outputs: linear Rec.2020 for the
  master and prints, Display P3 for screens.
- For sRGB, compress instead of clipping: per pixel, each channel's distance below the
  largest channel is compressed above a threshold of 0.8 toward a limit taken from the
  picture's own 99.9th percentile distance, so an out-of-gamut glint keeps its hue and
  loses a little saturation.
- Survey Q44 belongs here: the log shows a daylight matrix applied under a halogen white
  balance (as-shot red 1.78, blue 2.57). Part of the measured out-of-gamut blue may be the
  matrix. Check it by repeating the negative-share measurement with a tungsten-interpolated
  matrix; the by-hand path is one frame of a colour target under the rig's lamps.
- Gates: share of clipped channels in the sRGB output of the elytra crop under 1 % (28 %
  of blue samples are negative before clipping now); hue of the brightest 1 % within 3
  degrees of the unclamped master's.

---

## 8. GC. Capture and driver

- **GC1, for the ladder lane to weigh:** on a specular subject take the short group on
  every plane. Borrowed companions are focused elsewhere and a glint moves 0.09 px per
  plane, so the borrowed sample is the wrong light. And the short tier here peaked at 0.32
  of full scale: a tier 1.6 stops longer would have a third of the noise in replaced
  samples.
- **GC2. Know a specular subject at calibration.** The survey histogram already exists.
  When the light above 20 times the subject's median carries more than a set share of the
  total, mark the plan "specular": that proposes GC1, proposes diffusion (GL1) in the
  guidance, and sets the Stack defaults GS and GT once they ship.
- **GC3. An alignment sweep, optional.** Fourteen stopped-down single shots across the
  plan before the stack, stored as guide frames (the `strehl-guide-v1` record exists).
  They give GA5's check on every capture and a deep-focus reference for registration. By
  hand: not applicable without a driver; skip. Cost on this rig: to be measured by the
  sweep script.

---

## 9. GL. Light

The glints are the lamps, mirrored. The lamps are two small heads, so each mirror shows two
points at 8 to 40 times full scale and nothing else. A source that fills most of the sphere
around the subject makes each mirror show a surface instead of a point (survey R10).

- **GL1. A dome, by hand, today.** A cone or cylinder of tracing paper, or a white foam
  cup, around the subject with the lens looking in the open end and both fibre heads aimed
  at the outside. Test on one plane (the outline's reference focus, 20468), base and short
  group, with and without: record the pinned-site count, the 99.9th percentile over the
  subject's median, and the body's median as a share of full scale. Expected (ARGUED): the
  range falls from thousands to tens, and exposure for the body rises by stops. Then one
  full stack. Automatic path later: a printed dome with switched LED sectors, which is also
  R7's direction channels.
- **GL2. Is this beetle a circular polariser?** Many scarab cuticles reflect one handedness
  of circular light. Hold each eyepiece of a pair of cinema 3-D glasses in front of the lens
  and take one frame through each. If the metallic reflection dims through one and not the
  other, a circular analyser on the lens is a physical glints control, and a pair of
  captures separates the structural colour from the body. Two frames by hand; optional
  equipment afterwards.
- Equipment rule: each of these has a by-hand path first and stays optional.

---

## 10. GU. Desktop

- **GU1. Checks rows** (Stack station): the in-focus census with the previous method's
  figure beside it; planes fused and planes with pinned light left unfused, with the source
  of each plane's shift; restoration tiles used of planned; share of output samples that
  needed gamut compression.
- **GU2. Develop:** "Body" and "Glints" beside contrast; a ground matte toggle; a
  wide-gamut export choice. The depth map as an inspectable layer.
- **GU3. Capture:** the "specular" mark from GC2, with what it proposes.
- Measure interaction smoothness before and after GT1 and GT2 in Develop (the split and
  the matte run per preview frame).

---

## 11. Order

1. **GA0 to GA6.** Largest measured gain, confined to the alignment files, independent of
   both other lanes.
2. **GT1 to GT3.** Develop and outputs only. The picture changes most for the least risk.
3. **GH1.** Small. After, or agreed with, the ladder lane.
4. **GS0 to GS2.** Needs the eighth-scale pass GA2 introduces.
5. **GR1, GR2, GH2, GH3.** GR3 after GS2.
6. **GL1 and GL2** whenever the owner has ten minutes at the rig; they change what the
   rest is worth.
7. **GC and GU** as their engine parts land.

After step 1, re-render this stack and record every instrument in this plan again: several
readings (restoration tiles, off-surface share, collapse overshoot) will move with the map
alone.

---

## 12. Risks and what was not verified

- **One stack.** No second subject, no synthetic control, no independent review.
- **The corrected map is fitted, not designed.** Its census columns are in-sample. The
  engine's own placement instrument and the restoration's response agree it is better; how
  much better a designed method is remains to be measured. The true magnification track is
  open until GA5 runs.
- **The glint measurement is one tile and one tracker**, with no null. It agrees with the
  survey's weevil figure for brightness against focus.
- **The noise ring around glints (GH2) is derived from the code and the noise model**, not
  measured on output. Measure it before building.
- **GS1's two-layer depth is the hard part.** A wrong depth on a dark leg is how the
  existing depth fusion hazes the tarsus. The prior's fallback to today's merge where depth
  is uncertain is the safety; the tarsus crop is the gate.
- **The mesh is unexplained.**
- **The rig sweep was not run** (controller off the network at 02:30).
- **Part of the out-of-gamut colour may be the matrix** (GT3).

---

## 13. Decisions for the owner

1. Build order as section 11, alignment first?
2. Body-placed tone as the default when a subject outline exists, with the ground matted
   to pure black?
3. On specular subjects, a short group on every plane (about 90 more groups on a stack
   like this one)?
4. Try the paper dome and the 3-D glasses on the scarab while it is on the rig?
5. Wide-gamut master and Display P3 export by default, sRGB compressed?
6. An optional stopped-down sweep before each stack?

---

## 14. Evidence

[`experiments/green-scarab-quality-2026-12-04/README.md`](../../experiments/green-scarab-quality-2026-12-04/README.md):
inputs and build identity, the arm table, findings with their commands, rejected
hypotheses, controls not run. `results/corrected.warpmap.txt` is the map rendered as
`fixz`. `rig/breathing-sweep.py` is GA5's capture. Pictures are in the folder's `outputs/`,
which Git ignores.
