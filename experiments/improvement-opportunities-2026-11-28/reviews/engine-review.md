# Strehl stacking engine: read-only code review (tree at 02e55ae4f)

All paths are relative to `C:\dev\blog\death-of-software\projects\strehl\`. Nothing was built, run or modified.

**Coverage.** I could not delegate (the subagent limit was reached), so depth is uneven:
- Read properly: `pyramid.rs` merge core, `merge_cmd.rs` pyramid path, `pixel-shift.rs`, `pixel-shift-cmd.rs`, `align.rs` / `align_cmd.rs` estimator and solve, `frame-refine.rs`, `optical-restore.rs` (CLI), `highlight-fusion.rs` header and blend, `profile.rs`, `color.rs`, `image_out.rs` develop path.
- Module docs and greps only: `strehl-gpu` (no line-by-line shader read), `strehl-edit`, `strehl-raw`, `strehl-raw-codec`, `self-flat`, `colour-components`, `fusion-calibrated`, `depth-guide`, `axial-colour`, and the follow / survey / subject / focus-step / compact commands.
- Not reviewed: the multi-stack session path and `strehl-ui` (beyond how it launches the engine).

CODE-VERIFIED means I read the lines cited. INFERRED means the mechanism is reasoned from code I read but the effect is unmeasured.

---

## 1. The pipeline as the code implements it (A7CR four-shot, launched from the desktop)

0. **Launch.** The desktop strips every inherited `STREHL_*` variable, then sets `STREHL_PIXEL_SHIFT=remosaic` when the capture records four-shot groups, `STREHL_GPU_FOLD=auto` and `STREHL_TEMPORAL_ENERGY=on|off` (`crates/strehl-ui/src/jobs.rs:946-955, 972-996, 998-1011`). Env-only features are therefore unreachable from the desktop.
1. **Entry.** `run_pyramid` (`crates/strehl-cli/src/merge_cmd.rs:9485`). With a lateral-CA profile, `ca_refine::run_refined` (`:9891`) aligns, folds a preview of every Nth plane, measures the R/B residual on the mosaic, installs it, then renders in full.
2. **Planes.** `StackGroups::from_env` / `discover` (`crates/strehl-cli/src/pixel-shift-cmd.rs:1476, 1492`) reads the capture journal. One frame per focal plane is member 1 of each complete base group; an incomplete group contributes its first durable member (`:1447-1454`). Highlight groups are paired as companions (`crates/strehl-cli/src/highlight-fusion.rs:187`).
3. **Prologue.** Frame 0 is decoded for geometry, levels, ISO, white balance and matrix (`merge_cmd.rs:9618-9634`). The noise model is built once (`:9636`; A7CR profile at `crates/strehl-core/src/profile.rs:416`; unknown bodies get unity gain and 4 e- at `:450`).
4. **Alignment.** `load_or_solve` → `solve_map_observed` (`crates/strehl-cli/src/align_cmd.rs:2386, 2268`):
   - plane measured: member 1's half-resolution green luma (`:705-713`);
   - pairs at spans `[1,2,4,8,16,32,64,96,128]` (`:163`);
   - estimator `AlignConfig::deep()`: a 12×8 grid of 128 px tiles, ZNCC over ±6 px, separable parabola peak, one pass, no tile warping (`crates/strehl-core/src/align.rs:672-706, 918-934`);
   - unweighted similarity fit with one MAD pass (`align.rs:1828-1972`);
   - global solve with unit edge weights and a smoothness prior (λ=1, Huber 1 px) (`align_cmd.rs:2329-2372, 2099-2105`);
   - reference frame `n/2` (`:2245`); default cover mode Scale (`:1773`); result cached as a warp map.
5. **Per-render setup.** Colour carry and optical restoration switch on by default for pixel-shift (`merge_cmd/colour-carry.rs:132`, `merge_cmd/optical-restore.rs:422`). The depth tap starts (`merge_cmd.rs:10505`). Half-stacks force one canonical chunk (`:10454-10461`).
6. **Per plane** (`load_frame_impl_observed`, `merge_cmd.rs:8385`; on the GPU the `assemble`, gather and probe kernels mirror it):
   - decode-ahead of member 1; members 2-4 decoded;
   - the group is measured or read from the journal: global integer offset plus sub-photosite residual per member by Lucas-Kanade on 8×8 block luma over the central half (`crates/strehl-core/src/pixel-shift.rs:313-407`), then the green witness;
   - gate (`pixel-shift-cmd.rs:1315-1413`): a group is assembled or **demoted to member 1 alone** (`:1648-1654, 1697-1701`);
   - highlight plan (`merge_cmd.rs:8544`);
   - gather `warp_fullres_banded` (`align_cmd.rs:3889`): measured R / G (mean of two) / B rows (`:4052-4097`), first-order residual compensation (`pixel-shift.rs:954-1013`), Catmull-Rom per site through the CA-composed similarity, 4 native plus 8 carried site planes on the half-resolution quad grid;
   - gate-floor probe (`merge_cmd.rs:8635-8649`);
   - highlight companion blended (`:8694`);
   - election luma `0.5*(G1+G2)` (`:8713-8718`).
7. **Fold.** `BandMerge::add_frame_with_gain_impl` (`crates/strehl-core/src/pyramid.rs:3080`):
   - 7-band Laplacian pyramid of luma plus a Gaussian pyramid of modelled variance;
   - band energy smoothed 5×5, pooled with finer bands (`fused_pooled_level`, `:4864`);
   - `floor = gate·beta·var`; weight `((E−floor)/floor/64)^p`, with `p` running 4 → 8 from coarse to fine (`:5157`);
   - shared weights applied to all 12 plane pyramids (`:3537`);
   - base band weighted from the coarsest band (`:3424`); per-pixel min/max hull (`:3464`).
8. **Finish** (`pyramid.rs:4041`, or on the device). The ensemble gate blends selection toward the plain mean (`:2329`). Where no frame cleared the gate the output is the **mean of all frames** (`:4098-4109`). Collapse, then hull clamp (`:4159`). Both half-stacks are finished as well.
9. **Write** (`merge_cmd.rs:12755`): normalise, interleave the 12 planes to RGB, optical restoration (`optical-restore.rs:~1077-1410`), chroma smoothing at σ = 1 px (`colour-carry.rs:98`), then `write_rgb_full` (`crates/strehl-cli/src/image_out.rs:1634`). That writes a float BT.709 linear master and a 16-bit sRGB photograph with percentile or subject tone (`:1271-1332`).

**Default-on for these stacks:** assembly with residual compensation, group journal, colour carry with smoothed chroma, optical restoration (Detail = safe), in-fold depth tap, lateral-CA profile plus per-capture refinement, highlight fusion (when companions exist), ensemble gate, pooled evidence, measured gate floor, GPU fold / preparation / device finish, input-range hull.

**Off or unavailable:**
- Off by default: self-flat, CA by component, depth and calibrated fusion, frame refinement, measured chroma filter, gather kernel in the restoration model, significance, mean-coarse, per-level hull.
- Refused with assembly: axial colour, defect/dust correction (`merge_cmd.rs:8435-8438`).
- Not implemented on this backend: photometric gain, clip census, outlier rejection, halo fix (`:10378-10382`).

---

## 2. Opportunities

### A. Alignment

**A1. Weight registration by where each frame is sharp.** CODE-VERIFIED (weights); INFERRED (benefit).
- Now: every accepted tile of a fixed 12×8 grid counts equally (`align.rs:1847-1905`).
- Better: weight tiles by the pair's joint in-focus energy. The merge takes a frame only where it is sharp, and pupil shift makes out-of-focus regions move differently, which one similarity must average.
- Benefit: lower residual on in-focus content (docs: 0.13 px per plane, 0.53 px at five planes). Magnitude speculative.
- Effort M. Risk: less scale lever from fewer tiles.
- Measure: per-frame placement on in-focus tiles with the `STREHL_REFINE_FRAMES_DUMP` pair fits, before and after.

**A2. Gradient-based sub-pixel refinement.** CODE-VERIFIED.
- Now: integer ZNCC plus separable parabola (`align.rs:918-934`); the code's own estimate is "~0.1 px" (`:787`); `warp_tiles` is false and `fine_iters` is 1 in `deep()`.
- Better: a final Lucas-Kanade / ECC solve of the four parameters on band-passed data with noise-attenuation correction. The member registration already does this and reaches about 0.012 px (`pixel-shift.rs:351-407`, `pixel-shift-cmd.rs:565`).
- Benefit: pair noise several times lower; may shrink the scale bias in A3.
- Effort M. Risk: every sidecar changes; must be scored per frame (the M103 lesson, `align.rs:749-775`).

**A3. Fix the scale shortfall at its source.** CODE-VERIFIED (code); INFERRED (cause).
- Now: the alignment's magnification step is about 8 % short, with a residual linear in plane distance (`merge_cmd/frame-refine.rs:6-13`). The only remedy is the default-off global-rate patch.
- Candidates in the code:
  - unwarped 128 px tiles;
  - unit edge weights mixing long-span edges (`align_cmd.rs:2345`), though `Weighting::InverseVariance` exists (`align.rs:2655-2662`);
  - the λ=1 smoothness prior (`align_cmd.rs:2099`);
  - one free transform per frame, while `solve_poly` (`align.rs:3424`, options around `:3362-3385`) can fit scale as a low-order function across the stack and is unused on the default path.
- Benefit: removes the 0.3-0.5 px residual at four planes.
- Effort M. Risk: a fitted shrinkage must not be transferred between scenes.
- Measure: the frame-refine rates should go to about zero; held-out error.

**A4. Align on four-shot data, not member 1 at half resolution.** CODE-VERIFIED (now); INFERRED (benefit).
- Now: `alignment_plane` uses member 1's `(G1+G2)/2` only (`align_cmd.rs:705-713`).
- Better: the assembled full-resolution green, or at least all four members' green. That is four times the photons, and the top octave is where focus discriminates best.
- Effort M: group measurement must precede alignment, and `follow`'s `LiveLadder` (`align_cmd.rs:782-878`) pushes member 1.

**A5. Check whether a non-similarity term exists before building one.** CODE-VERIFIED (model).
- Now: similarity only (`align.rs:11-19`). Tile residuals after the fit are computed and discarded (`:1942`).
- Better, step 1 (S): journal the residual fields and look for a stable pattern. Radial means distortion breathing; depth-correlated means parallax.
- Step 2 (L): a per-frame radial term or coarse displacement grid, which touches the warp-map format, the CPU and GPU gathers and the probe.

**A6. Use commanded focus positions.** INFERRED (I did not read the triple-row code).
- Now: the manifest's `focus_positions` are read only to key cutoff fits (`merge_cmd/optical-cutoffs.rs:228`). The smoothness rows use adjacent triples in frame order (ARCHITECTURE §7).
- Better: second differences with respect to focus position, so retakes and non-uniform steps are handled correctly.
- Effort S-M.

**A7. Refused frames leave a silent focus gap.** CODE-VERIFIED.
- Now: a refused frame is dropped (`merge_cmd.rs:8654-8659`) and only counted in the banner.
- Better: flag the plane for retake during `follow`, or place it by interpolating neighbours with a visible warning.
- Effort S.

**A8. Subject motion is not detected in the default path.** CODE-VERIFIED (`merge_cmd.rs:10378`); INFERRED (remedy).
- Now: outlier rejection is listed as "not applied"; `outlier.rs` and `robust.rs` are not wired.
- Better: tiles whose residual departs from the fit consistently across spans give a local-motion map to show the user.
- Effort M.

**A9. Cover mode.** INFERRED.
- Now: default Scale upsamples the whole output (`align_cmd.rs:1773`; banner at `merge_cmd.rs:10420-10425`), so every frame is interpolated.
- Better: for four-shot stacks, where gather loss matters (D1), consider `crop` as the default.
- Effort S. Measure: fine-band signal on half-stacks.

### B. Merge

**B1. Elect on full-resolution green for four-shot stacks.** CODE-VERIFIED (now); INFERRED (benefit).
- Now: the election luma is `0.5*(G1+G2)` from two of the four green site planes on the quad grid (`merge_cmd.rs:8713-8718`), although the carry holds measured green at all four sites.
- Mechanism: the diagonal two-site mean attenuates axis-aligned detail above 0.25 cycles/px (amplitude factor cos(π·0.4) ≈ 0.31 at 0.4 cycles/px) and aliases the rest. The octave with the shallowest depth of field therefore barely votes. The project's own note says the finest detail "decorrelates between frames faster than the finest band this module can measure" (`merge_cmd/depth-guide.rs:44-49`).
- Better: an extra evidence level from all four green phases.
- Benefit: tighter plane selection for the finest detail; speculative until measured.
- Effort M (CPU plus the GPU kernel). Risk: noise in the new band, so its floor must be probed.
- Measure: half-stack fine-band signal-to-noise at 0.25-0.5 cycles/px; flat-ROI control first.

**B2. Bands are taken per polyphase site plane.** CODE-VERIFIED (structure); INFERRED (size of effect on the election merge).
- Now: each of the 12 planes gets its own half-resolution pyramid (`pyramid.rs:3537`). Extended texture at 0.375-0.5 cycles/px aliases into each plane's bands 1 through base.
- Evidence: the calibrated-fusion module found that splitting bands per plane left fine detail at 0.92 of the election's, fixed by taking bands at full resolution (`merge_cmd/fusion-calibrated.rs:21-27`).
- Better: a full-resolution pyramid (same memory: 3 full planes equal 12 quarter planes), or a per-quad Hadamard split with the three high-frequency sub-bands merged as a finest band.
- Effort L (bit-identical GPU twin). Measure as B1.

**B3. Sub-gate coefficients are averaged over all frames.** CODE-VERIFIED.
- Now: where no frame clears the floor the output is `usum/N` (`pyramid.rs:4098-4109`). The module doc states the cost: about `n_focus/N` of weak detail survives, worse as stacks deepen, "not yet measured" (`:1165-1179`). `Fallback::TopK`, `Best` and `Power` exist, but the GPU fold refuses any non-mean fallback (`:2422`).
- Better: average only frames within a window around the local depth, from the depth map the four-shot render already measures.
- Benefit: low-contrast texture (smooth cuticle, membranes) keeps focus.
- Effort M. Risk: selecting on noise.
- Measure: flat-ROI noise first, then half-stack detail on low-contrast tiles.

**B4. No depth consistency between coefficients.** CODE-VERIFIED (independence).
- Now: each coefficient weights frames independently; the only spatial regularisation is the 5×5 energy smoothing (`pyramid.rs:3129-3225`).
- Better: multiply weights by a broad window around a regularised depth. That suppresses far-off-depth winners: blurred foreground over background, defocus rims, dust trails. `STREHL_FUSION=depth` is a full replacement; a prior on the existing election is smaller and keeps the ensemble gate.
- Effort M-L.

**B5. Occlusion edges.** CODE-VERIFIED (absence).
- Now: the pyramid path has no edge-aware or layer handling. `edgeaware.rs` is estimator-only, and ARCHITECTURE §11 records 13 subjects failing a rim axis.
- Better: with a depth map, give the nearer layer priority within a few pixels of a depth step.
- Effort L. Risk: per-rig behaviour.

**B6. Pinned samples vote like ordinary values.** CODE-VERIFIED (no clip handling anywhere in `pyramid.rs`).
- Mechanism: an in-focus specular is a flat pinned plateau with no band energy, so defocused frames, where it is spread and unclipped, win. Highlights come out blurred and dim on planes without a companion.
- Better: treat samples within 2 DN of the pin as censored (the test highlight fusion uses, `highlight-fusion.rs:1964`): exclude them from the energy, and count a pinned frame as focus evidence or take the maximum there.
- Effort M.

**B7. Photometric gain is not applied on this backend.** CODE-VERIFIED.
- Now: banner at `merge_cmd.rs:10378-10382`. Only members within a group are gain-normalised (`pixel-shift.rs:913`).
- Better: a per-plane flux gain measured in the alignment pass, with the noise scaled.
- Benefit: removes tonal steps at election boundaries under flicker or flash. Probably small for continuous studio light; plot the plane flux series first (S).

**B8. Hull clamp is per plane.** CODE-VERIFIED.
- Now: each of the 12 planes is clamped independently to its own min/max (`pyramid.rs:4159-4164`), so a clamp on one channel shifts colour.
- Better: report the clamped fraction per render (`clamped_fraction` exists at `:4291` but needs a second finish), then decide.
- Effort S for the measurement.

**B9. Re-commission gate and exponent on four-shot data.** INFERRED.
- Now: gate 2.0, exponent 4, ×1.4 per octave capped at 8 (`pyramid.rs:1620-1646`). These were chosen on 33 MP single-shot stacks.
- Effort S: runs only, half-stack truth.

**B10. Election is green-only.** CODE-VERIFIED (now).
- Now: `merge_cmd.rs:8707-8718`.
- Better: with measured R and B at every site, a noise-weighted multi-channel energy would help red-only or blue-only detail.
- Speculative; interacts with axial colour (C9). Effort M.

**B11. The subject mask is used for tone only.** INFERRED (I read only the module header).
- Now: `tone-subject.rs` header.
- Better: outside the subject force the plain mean, removing background mottle, spill and dust trails; restrict alignment tiles and restoration statistics to the subject.
- Effort M.

### C. Four-shot path

**C1. Demotion is all-or-nothing.** CODE-VERIFIED.
- Now: a demoted group becomes member 1 Malvar-demosaiced; members 2-4 are not decoded (`pixel-shift-cmd.rs:1648-1654, 1697-1701`), so three quarters of the light is lost.
- Better, in rising effort:
  - fold all four members as four single-shot frames, each at its measured offset (S-M);
  - per-tile demotion using the witness's tile map, which already exists (`tile_local_px`, `:1227`) (M);
  - assemble three members when one is the outlier.
- Benefit: on stacks with motion in one corner, the rest keeps four-shot detail and noise.

**C2. Groups whose members slipped a whole photosite are demoted.** CODE-VERIFIED.
- Now: assembly requires the four canonical parities (`pixel-shift.rs:411-417, 908`; `pixel-shift-cmd.rs:1356-1368`). The code's own figure is 40 of 95 groups at 1 s on the close tile (`:1349-1350`).
- Better: assemble from any integer offsets. With three parities every site still gets at least two measured colours; interpolate only the missing one.
- Effort M-L (CPU and device kernel).
- Measure: demotion count and half-stack signal-to-noise on that capture.

**C3. Residual compensation is first order.** CODE-VERIFIED.
- Now: the gradient is taken from the assembled, mixed-member channel (`pixel-shift.rs:938-1012`). Fault-free groups read 0.5-0.6 px local disagreement at 0.8-1.0 px offsets (`pixel-shift-cmd.rs:636-639`).
- Better: shift each member's own colour sub-lattice by its residual before interleaving.
- Benefit: tolerances could rise above 0.2 px on a swaying rig.
- Effort M-L.

**C4. Chroma is smoothed at a fixed 1 px.** CODE-VERIFIED.
- Now: R and B become green plus the blurred difference (`colour-carry.rs:48, 98-110`). That removes most measured colour detail above about 0.2 cycles/px.
- Better: `STREHL_CHROMA_FILTER=measured` already builds a Wiener filter per colour difference (`optical-restore.rs:1411-1475`) and is off. Commission it on a second subject; a green-guided filter is the alternative.
- Effort S.

**C5. Self-flat is off and forces CPU preparation.** CODE-VERIFIED.
- Now: the doc says the pattern "carries about as much power as photon noise" at 0.08-0.30 cycles/px in green midtones, and is stable day to day (`merge_cmd/self-flat.rs:6-14`). It is rebuilt per stack and declines GPU preparation (`merge_cmd.rs:5564`).
- Better: build once per body, store as a profile, and apply as one multiply in the device `assemble` kernel through the existing per-sample hook (`align_cmd.rs:4074-4077`).
- Effort M. Measured by the prototype: 83-90 % of pattern power removed.

**C6. CA by component is off.** CODE-VERIFIED (switch); numbers are DOC.
- Now: fine red lies 1.03 px rms from green (2.4 px at the corners) and blue 0.43 px, hidden only by the chroma smoothing (`merge_cmd/colour-components.rs:8-13`). Also forces CPU preparation (`merge_cmd.rs:5567`).
- Needed as soon as C4 lands. Effort M (device gather).

**C7. Dust has no route on four-shot stacks.** CODE-VERIFIED (refusal); INFERRED (remedy).
- Now: defect correction is refused with assembly (`merge_cmd.rs:8435-8438`). The shipped dust map is for the A7C II (`crates/strehl-core/src/defect-map-ILCE-7CM2-dust.txt`). Self-flat's 2 px high-pass cannot see discs tens of quads wide.
- Better: a stack-derived multi-scale sensor-fixed map through the same per-sample hook.
- Effort M.

**C8. Use the green pair as a per-site outlier test.** INFERRED (benefit).
- Now: green is the plain mean of two photosites (`pixel-shift.rs:931`).
- Better: where the two differ by many sigma, keep the one consistent with its neighbours. That gives hot-pixel and single-photosite defect rejection for free.
- Effort S-M. Unknown whether hot pixels matter at 1-6 s on this body.

**C9. Axial colour is unavailable with assembly.** CODE-VERIFIED.
- Now: refused at `merge_cmd/axial-colour.rs:1058-1060`. Red's best focus measured +5.5 planes from green's (ARCHITECTURE §6).
- Matters once chroma is no longer smoothed. Effort L.

**C10. Turn the witness's photon-transfer fit into a runtime noise check.** CODE-VERIFIED (now).
- Now: the bins are "for reports only" (`pixel-shift-cmd.rs:1168-1169`; fit at `pixel-shift.rs:870`).
- Better: aggregate per render; warn when gain or read noise departs from the profile; use it as the model for unprofiled bodies.
- Effort S-M.

### D. Restoration and detail

**D1. The gather kernel is not in the restoration's model.** CODE-VERIFIED.
- Now: `STREHL_OPTICAL_RESTORE_GATHER` is off. The doc measures the shortfall against its own target as 3 / 11 / 26 % at 0.2 / 0.3 / 0.4 cycles/px (`optical-restore.rs:134-141`).
- Effort S (commission on a second subject).

**D2. One global kernel per channel.** CODE-VERIFIED (now); INFERRED (benefit).
- Now: one convolution over the whole image (`optical-restore.rs:1396-1410`), with one blend transfer.
- Better: modulate strength by the ensemble blend map so averaged flat ground is not sharpened; or two to three kernel classes by local blend width.
- Benefit: more crispness at the same visible grain. Effort M.

**D3. The model is diffraction, photosite aperture and blend only.** CODE-VERIFIED.
- Now: "any other blur is left in" (`optical-restore.rs:43-49`); channel wavelengths are nominal (`crates/strehl-core/src/optical-restore.rs:387-389`).
- Better: measure the system response per gear from the calibration slide's edges and store it.
- Effort M.

**D4. A defaulted restoration can cost a second fold, or vanish.** CODE-VERIFIED.
- Skip sites:
  - blockers at activation (`optical-restore.rs:433-453`);
  - depth measurement cannot run (`merge_cmd.rs:10513-10536`);
  - depth unusable after the fold, which **renders the whole stack again** (`:9542-9553`);
  - fewer than 8 usable tiles (`optical-restore.rs:1199-1204`);
  - no cutoff and no stored fit (`:~1630`);
  - failure at the write, "NOT APPLIED … writing the unrestored image" (`merge_cmd.rs:~13222-13228`).
- The user sees a stderr line and a progress event.
- Better: fall back to the last stored system for this gear; decide feasibility from the preview's depth tap before the main fold; record the state in the output.
- Effort S-M.

**D5. Calibrated fusion is the largest measured noise lever and cannot ship as built.** CODE-VERIFIED (now; numbers are the module's).
- Now: prototype numbers are 1.00-1.04 of the election's detail at 0.72-0.75 of its noise; it needs two folds (`merge_cmd/fusion-calibrated.rs:1-38`). Depth guidance is refused on the GPU fold (`merge_cmd/depth-guide.rs:52-57`).
- Better: a device kernel for guide weights (a depth-map lookup per level) folding into the second accumulator arena that half-stacks already use.
- Effort L.

### E. Highlights

**E1. Borrowed companions come from another focus.** CODE-VERIFIED.
- Now: with `every > 1`, a plane takes the nearest plane's highlight group (`highlight-fusion.rs:241-251`); the doc notes its hand-over sites move more (`:84-89`).
- Better: interpolate between the two bracketing groups, or plan highlight groups on the planes where clipped areas are in focus.
- Effort M.

**E2. Only two tiers.** CODE-VERIFIED.
- Now: other tiers are "recorded and not used" (`highlight-fusion.rs:200-206`). A companion sample that is itself pinned is counted but still used (`:1966-1975`).
- Better: N tiers; mark still-pinned sites for the roll-off.
- Effort S-M.

**E3. A refused pair leaves that plane base-only.** CODE-VERIFIED (refusal); INFERRED (remedy).
- Now: motion over 2 photosites or a refused ratio (`highlight-fusion.rs:94-100, 1660, 2329-2334`), so neighbouring planes disagree in their highlights.
- Better: borrow a neighbour's companion, as the `every > 1` route already does.
- Effort S.

**E4. No reconstruction of a clipped channel.** CODE-VERIFIED (now).
- Now: `clip_highlights` brings all channels to the neutral ceiling and discards unclipped headroom (`color.rs:372-379`).
- Better: where only green pins, estimate it from red and blue with local colour ratios.
- Effort M.

**E5. Two "white" levels, used inconsistently.** CODE-VERIFIED (constants).
- Now:
  - renders normalise by the decoder's 15360 (`profile.rs:388-389`), with the pin at 16383 (`crates/strehl-core/src/clip.rs:60`; `color.rs:405-430`);
  - the witness calls a sample clipped at 0.95 of white − black, about 14,618 DN (`pixel-shift.rs:66, 85`);
  - restoration excludes tiles at 0.80 of range (`optical-restore.rs:152`);
  - the highlight ramp uses 0.75-0.90 of the pin (`highlight-fusion.rs:74-75`).
- Better: measure linearity between 15360 and 16383 with the exposure-ratio estimator. If linear, one definition gains about 0.1 stop on single-exposure stacks and removes the mismatch.
- Effort S-M. Risk: byte-freeze movement.

**E6. The pin is hard-coded as 14-bit.** CODE-VERIFIED.
- Now: `clip.rs:60, 200`. Another body or bit depth would be silently wrong.
- Effort S.

### F. Noise model, profiles, defects

**F1. Unknown bodies get a guessed model.** CODE-VERIFIED.
- Now: unity gain and 4 e- (`profile.rs:450-457`); there is no runtime estimator. See C10.

**F2. A7CR profile gaps.** CODE-VERIFIED (statements in the doc comment).
- Now: gain above ISO 100 is assumed proportional (UNVERIFIED), blue's lower variance is not modelled, and PRNU is not in the profile (`profile.rs:407-412`), although self-flat quotes 0.30-0.40 %.
- Effort S-M: measurements.

**F3. Per-frame exposure consistency is not checked.** CODE-VERIFIED.
- Now: ISO comes from frame 0 (`merge_cmd.rs:9627`); only levels are compared per frame (`:8451-8459`). A frame at another shutter or ISO is merged as is.
- Effort S.

### G. Output and development

**G1. No depth or source map on the default path.** CODE-VERIFIED.
- Now: `--index-map` and `--n-eff-map` are estimator-only (`crates/strehl-cli/src/lib.rs:273`). `--confidence-map` is a rank-centrality map that needs a second decode and warp of every frame and is "neither calibrated confidence nor a source-contribution map" (`merge_cmd.rs:8802-8833`). The depth tap's 8-plane-px maps are computed on every four-shot render and never written, except as a raw dump (`depth-guide.rs:787-805`).
- Better: export the tap's map (S); or accumulate Σw·k and Σw·k² at the fine levels during the fold for a per-pixel depth and spread (M, plus GPU).
- Uses: retouching from source planes, focus-gap QA, depth-aware repair.

**G2. Highlight neutralisation is baked into the linear master.** CODE-VERIFIED.
- Now: the master is written through `matrix.develop`, which is clip + roll-off + matrix (`image_out.rs:1681-1688`; `color.rs:391-399`).
- Better: keep the master camera-native with the matrix as metadata, so development can re-decide.
- Effort M.

**G3. No noise reduction stage, and no per-pixel variance.** INFERRED (grep found no denoise in `strehl-edit`).
- Effective N varies between selected and averaged regions and demoted planes.
- Better: a variance map from the weights would allow noise-aware finishing.
- Effort M.

**G4. No dithering on 8-bit export.** INFERRED (grep found none in `crates/strehl-edit/src`).
- Risk of banding in smooth backdrops. Effort S.

**G5. One decoder matrix and frame 0's as-shot white balance.** CODE-VERIFIED (now).
- Now: `merge_cmd.rs:9628-9629`.
- Better: for a fixed studio light, a one-time target-derived matrix.
- Effort M.

**G6. Formats.** CODE-VERIFIED.
- Now: AVIF (10-bit, PQ), TIFF, PNG, JPEG; sRGB / Display P3 / Rec.2020 (`crates/strehl-edit/src/export.rs:24-29`, `color.rs:6-10`, `avif.rs:45, 115`). No EXR or JPEG XL. Low priority.

### H. Performance and memory

**H1. The CA preview pass runs on every render.** CODE-VERIFIED.
- Now: `merge_cmd.rs:9891-9926`; the only reuse is `--reuse-ca-from` for region repair.
- Better: cache the measured residual by stack digest, warp map, profile and code version.
- Effort S. Measure: later-render wall time with `STREHL_FOLD_TRACE=1`.

**H2. Second full fold when a defaulted restoration finds no depth.** CODE-VERIFIED. See D4.

**H3. Half-stacks double accumulator memory and force one chunk.** CODE-VERIFIED (structure); DERIVED (sizes).
- Now: `merge_cmd.rs:10454-10461`.
- My estimate from the accumulator layout: about 3.8 GB per 12-plane accumulator at 61 MP, of which 1.4 GB is the lo/hi hull.
- Better: share one hull across the halves; store hull bounds as conservatively rounded u16.
- Effort M. Measure: peak private bytes.

**H4. Extra full passes on the CPU.** CODE-VERIFIED.
- Now: the confidence map (`merge_cmd.rs:8830-8833`), frame refinement (`frame-refine.rs:135-183`), the depth pre-pass, and the self-flat build each gather every frame again.
- Precedent: moving depth into the fold saved 128 s of 346 s (`depth-guide.rs:837-846`).

**H5. Quality features that push preparation off the device.** CODE-VERIFIED.
- Now: self-flat, CA by component, defects, any non-Catmull-Rom resampler, directional demosaic (`merge_cmd.rs:5558-5605`).
- Under ledger rule 51 none can ship until it has a device kernel.

**H6. Decode-ahead memory at 61 MP four-shot.** INFERRED.
- Now: up to 16 decoders (`merge_cmd/decode-ahead.rs:70-71`), four members of 122 MB each per plane, read-ahead of 12 planes (`merge_cmd.rs:5355-5357`).
- Attribute the reported 21-27 GB peak before changing anything; a byte budget rather than a count would bound it.

**H7. No draft tier.** INFERRED (I found no such path).
- Now: `--binned` changes only the writer.
- Better: a half-resolution proxy fold (members binned, no carry or restoration) for previews during capture.
- Effort M.

**H8. Region re-render exists only for repair.** CODE-VERIFIED (existence).
- Now: `region_only` (`merge_cmd.rs:10573-10576`).
- Better: generalise to "re-render this rectangle with other merge settings" for A/B.
- Effort M.

### I. Robustness

**I1. Device errors panic.** CODE-VERIFIED.
- Now: map and poll results are `.expect(...)` (`crates/strehl-gpu/src/lib.rs:1121, 1140, 1942, 2845, 3024, 3157, 3217, 3490, 3859, 3872, 4013, 4026`). I found one out-of-memory scope (`:1627`) and no device-lost handler.
- Better: return errors and restart the chunk on the CPU; chunks are canonical, so the bytes match.
- Effort M.

**I2. Vulkan, discrete GPU and shader f64 only.** CODE-VERIFIED.
- Now: `crates/strehl-gpu/src/context.rs:102, 110-121`. Anything else gets the CPU fold.
- Effort L for a tolerance-tested f32 path.

**I3. The desktop strips all `STREHL_*`.** CODE-VERIFIED.
- Now: `jobs.rs:998-1011`; `capture-follow.rs:732`.
- Every env-only feature needs a recipe setting and a flag before the owner can try it from the desktop.

**I4. Lenient switch parsing.** CODE-VERIFIED for the first four.
- A typo silently does nothing in:
  - `STREHL_DEVICE_FINISH` (`merge_cmd.rs:5421-5425`);
  - `STREHL_FINISH_CHECK` (`:5415-5417`);
  - `STREHL_GPU_PREP` (`:5559`);
  - `STREHL_FOLD_TRACE` (`optical-restore.rs:1089`);
  - `STREHL_RESTORE_DEVICE` (`optical-restore.rs:~881`, inferred from the excerpt).
- The policy elsewhere is to error or panic (`pyramid.rs:1097-1107`).

**I5. Research knobs panic rather than error.** CODE-VERIFIED.
- Now: `pyramid.rs:1059-1066, 1103, 1568`. The desktop would see a crash.

**I6. Demotions live on stderr.** CODE-VERIFIED (the prints); UNVERIFIED (whether any reach output metadata).
- Now: demoted groups, refused highlight planes, restoration off (`optical-restore.rs:231-236`), CA refinement not applied (`merge_cmd.rs:~10139`), refused frames, "may contain black regions" (`:10426-10429`).
- Better: a render receipt beside the output listing every fallback.

**I7. Process-global render state.** CODE-VERIFIED.
- Now: 53 `static`s across the merge modules, for example `frame-refine.rs:79`, `optical-restore.rs:192, 205, 395`, `highlight-fusion.rs:160`, `merge_cmd.rs:9789-9793`.
- A render is not re-entrant; tests in one process share state.

**I8. The cache root is never pruned.** CODE-VERIFIED.
- Now: `align_cmd.rs:2222-2236`. Minor.

### J. Code health

**J1. CI does not test the engine.** CODE-VERIFIED.
- Now: it runs `strehl-ui` and `strehl-edit` tests plus two filters (`collapse_tests`, `source_repair`) (`.github/workflows/ci.yml:83-97`). Core, CLI, GPU and raw suites and all examples are outside CI.

**J2. Examples rot by construction.** CODE-VERIFIED structurally; not built.
- At least 12 examples textually include `../src/align_cmd.rs` (for example `crates/strehl-cli/examples/blend-render.rs:39-53`).
- `WarpScratch` now names `crate::highlight_fusion::Fusion` (`align_cmd.rs:2777`), which those example crates do not define. This is consistent with the reported break at c1ddc101d.

**J3. Giant functions.** CODE-VERIFIED.
- `merge_cmd.rs` is 15,582 lines: `run_estimator` 1,545, `run_pyramid_prepared_with_sensor` 1,401, the writer 711.
- `load_frame_impl_observed` is threaded with about ten research `cfg` features (`:8385-8737`).

**J4. Every merge change needs a bit-identical WGSL twin.** CODE-VERIFIED.
- The external fold implements exactly the default route (`pyramid.rs:2379-2432`).
- Consider a tolerance-tested experimental tier, keeping bit-identity for what ships.

**J5. Leaking test.** CODE-VERIFIED.
- `experiments/m194f-production-bridge/independent-reader-controls.rs:33-46` creates `independent-input-<label>-<pid>-<nanos>` in the repository tree and has no cleanup; it is included at `merge_cmd/joint-pupil-bridge.rs:1234`.
- 165 such directories are present.

**J6. Stale docs.** CODE-VERIFIED.
- `docs/ARCHITECTURE.md:1140-1145` says the GPU is unused and there is no SIMD, against §9 and `align.rs:1163`.
- `pyramid.rs:1626-1638` describes the exponent-2 ladder while the default is 4 (`:1602`).
- The `follow-cmd.rs` header says live pair measurement is not built; `LiveLadder` exists.
- ARCHITECTURE's `merge_cmd.rs` line references are off by thousands.

**J7. Unused or unreachable code.** CODE-VERIFIED (grep).
- `strehl-inference` is referenced by no other crate (only its own `Cargo.toml`); its header calls it "not an enabled AI editing profile".
- `strehl-plugin` cannot reach the default backend (`--focus` is refused there).
- `robust.rs`, `outlier.rs`, `softgate.rs` and `edgeaware.rs` are estimator-only or unwired.

**J8. The noise model is constructed in more than one place.** CODE-VERIFIED.
- `merge_cmd.rs:9636`, `pixel-shift-cmd.rs:1608-1617`, `depth-contrast.rs` (`frame_tiles`), against the "inject one" invariant. See S3.

---

## 3. Bugs and suspicious code

**S1. The gate floor for assembled four-shot planes is the single-shot model, about 2× high in variance (fairly confident).**
- `luma_variance` uses `green_luma_sigma`, the variance of the mean of two single samples (`pyramid.rs:868-874`; `crates/strehl-core/src/noise.rs:327-330`).
- The probe that measures the band transfer runs after the group has been consumed by the gather (`align_cmd.rs:3925, 4415`; `merge_cmd.rs:8643`), so it measures a Malvar single-shot gather (`merge_cmd/gatefloor.rs:276-292`).
- In an assembled plane each green site is already the mean of two members (`align_cmd.rs:4081`), so the true luma variance is about half the modelled one.
- I found no four-shot term in `gatefloor.rs`, `noise.rs` or `profile.rs`.
- Effect: the gate runs near 4× true noise power instead of 2×, and the ensemble gate's "typical level" ramp (`pyramid.rs:4680`) is shifted the same way. More weak detail falls to the all-frame mean (B3).
- Check: `STREHL_GATE_FLOOR=debug` on a four-shot stack; or `STREHL_GATE_FLOOR_SCALE` at 0.5 on every band, compared on half-stacks with flat-ROI noise first.
- A demoted plane in the same stack has the opposite relation, so the right fix is a per-frame factor through the existing `frame_beta`.

**S2. The CA preview folds four times fewer planes than documented on four-shot stacks.**
- `stride_for` promises "at least ~32 frames" (`merge_cmd.rs:9872-9877`). The stride is derived from the RAW file count (`:9892-9897`) but applied to plane indices (`:9913`).
- A 196-plane stack previews 25 planes; a 40-plane stack previews 8.
- The comment says this is deliberate, for byte stability. It is still a thin measurement that can fail its bounds or tile minimum on small stacks.

**S3. The group witness uses a noise model without the compact format's added variance.** `pixel-shift-cmd.rs:1608-1617` rebuilds from the profile, while the merge's model is `calibrated_noise(...)` (`merge_cmd.rs:9636, 15551-15569`). Low impact (the z² tile ratio is no longer judged), but it breaks the single-model rule and keys the group journal on the plain model.

**S4. Examples that include `align_cmd.rs` cannot compile** (J2; `align_cmd.rs:2777`).

**S5. The restoration dump is written twice** with identical content (`optical-restore.rs:1244-1251` and `:1373-1380`). Harmless.

**S6. Lenient environment parsing** at the sites in I4.

**S7. Duplicated doc line** at `pyramid.rs:4669`.

**S8. GPU `.expect` on mapping callbacks** (I1): a failed map panics inside the callback rather than failing the render.

---

## 4. Default-off (or not-default) quality and performance switches

All are environment variables; the desktop removes them.

| Switch | Values (default first) | What it does | Read at |
| --- | --- | --- | --- |
| `STREHL_SELF_FLAT` | off, on, placebo | Per-photosite response map from the stack, divided out at the gather | `crates/strehl-cli/src/merge_cmd/self-flat.rs:45` |
| `STREHL_CA_COMPONENTS` | off, on, placebo | Registers the green-band share of R/B with green, own band with own scale | `merge_cmd/colour-components.rs:34` |
| `STREHL_FUSION` | off/election, depth, calibrated | Depth-guided weights; calibrated = two folds with per-band gains | `merge_cmd/depth-guide.rs:64` |
| `STREHL_FUSION_WIDTH` | unset | Multiplier on measured transfer widths | `merge_cmd/depth-guide.rs:66` |
| `STREHL_FUSION_COARSE` | guide, election | Leaves coarse levels to the election | `merge_cmd/depth-guide.rs:104` |
| `STREHL_AXIAL_CA` | off, on, unregistered, placebo | Borrows coarse R/B from the frame at each channel's focus; refused with assembly | `merge_cmd/axial-colour.rs:87` |
| `STREHL_REFINE_FRAMES` | off, on, placebo | Second registration pass, one global per-plane rate | `merge_cmd/frame-refine.rs:44` |
| `STREHL_CHROMA_FILTER` | smooth, measured | Wiener filter per colour difference instead of 1 px smoothing | `merge_cmd/optical-restore.rs:145` |
| `STREHL_OPTICAL_RESTORE_GATHER` | off, on | Puts the Catmull-Rom response into the restoration's system model | `merge_cmd/optical-restore.rs:141` |
| `STREHL_OPTICAL_RESTORE_SIGMA` | unset | Fixed target width; bypasses the Detail budget | `merge_cmd/optical-restore.rs:61` |
| `STREHL_OPTICAL_RESTORE_CUTOFF` | unset | R,G,B cutoffs for stacks that cannot measure them | `merge_cmd/optical-restore.rs:129` |
| `STREHL_DETAIL` (`--detail`) | safe, natural, crisp, 1.0-6.0 | Noise budget for the restoration target | `merge_cmd/optical-restore.rs:64` |
| `STREHL_CARRY_RGB` | on for pixel-shift, else off; raw | `raw` skips chroma smoothing | `merge_cmd/colour-carry.rs:41` |
| `STREHL_PIXEL_SHIFT` | off (desktop sets remosaic), remosaic-ungated, member1 | Four-shot assembly and its comparison arms | `crates/strehl-cli/src/pixel-shift-cmd.rs:668` |
| `STREHL_PIXEL_SHIFT_RESIDUAL` | compensate, off, negate | Residual compensation mode | `pixel-shift-cmd.rs:585` |
| `STREHL_DEFECT`, `_MAP`, `_ARM`, `_HOT_FLOOR` | off | Hot-pixel and dust correction before the warp; refused with assembly | `crates/strehl-cli/src/stack.rs:869-900` |
| `STREHL_PYRAMID_SIGNIFICANCE` | 0, 1, multiplier | Per-coefficient significance scaling of the exponent | `crates/strehl-core/src/pyramid.rs:1578` |
| `STREHL_PYRAMID_MEAN_COARSE` | 0 | Coarsest N bands as plain mean | `pyramid.rs:1014` |
| `STREHL_HULL` | input-range, per-level, unclamped | Reconstruction bound | `pyramid.rs:1091` |
| `STREHL_PYRAMID_ENSEMBLE` | on; 0 disables | Ensemble gate | `pyramid.rs:4513` |
| `STREHL_PYRAMID_POOLED_EVIDENCE`, `_RATIO` | on, 2 | Pooled focus evidence | `pyramid.rs:4460, 4463` |
| `STREHL_GATE_FLOOR`, `_SCALE` | measured; white, debug; per-band scale | Gate floor source and experiment scale | `merge_cmd/gatefloor.rs:91, 142` |
| `STREHL_RESTORE`, `_SIGMA` | off; gain cap | Gather-kernel Wiener restore | `crates/strehl-core/src/restore.rs:1299, 1352` |
| `STREHL_TEMPORAL_ENERGY` | off (feature-gated; desktop sets it) | Temporal detail smoothing | `merge_cmd/temporal-cpu.rs:8` |
| `STREHL_SPATIAL_NOISE_FLOOR` | off (feature-gated) | Spatial floor transport | `crates/strehl-core/src/spatial-noise-floor.rs:27` |
| `STREHL_DEMOSAIC` | Malvar; directional | Demosaic arm | `crates/strehl-core/src/demosaic.rs:434` |
| `STREHL_CONFIDENCE_MAP` (`--confidence-map`) | unset | Rank-centrality map, second pass | `merge_cmd.rs:8786` |
| `STREHL_FOCUS_EVIDENCE` | off, on, placebo | Post-render focus pass | `merge_cmd/focus-evidence.rs:47` |
| `STREHL_SUBJECT` (`--subject`) | unset | Subject outline for tone placement | `crates/strehl-cli/src/tone-subject.rs:44` |
| `STREHL_REFINE_CA`, `STREHL_REUSE_CA_FROM` | on; log path | Per-capture CA refinement and its reuse | `merge_cmd.rs:9781, 9783` |
| `STREHL_HIGHLIGHT_FUSION` | on, off | Highlight companions | `crates/strehl-cli/src/highlight-fusion.rs:66` |
| `STREHL_DEPTH_PASS` | fused, prepass | Where restoration's depth is measured | `merge_cmd/depth-guide.rs:846` |
| `STREHL_GPU_FOLD`, `STREHL_GPU_PREP`, `STREHL_DEVICE_FINISH`, `STREHL_DEPTH_DEVICE`, `STREHL_RESTORE_DEVICE` | auto / on | Device stages; each has an off arm | `merge_cmd.rs:5616, 5608, 5408, 5366`; `optical-restore.rs:869` |
| `STREHL_DECODE_THREADS`, `STREHL_DECODE_PIN`, `STREHL_PYRAMID_WORKERS`, `STREHL_PYRAMID_LOOKAHEAD`, `STREHL_FOLD_POOL_THREADS`, `STREHL_GATHER_BANDS` | auto | Scheduling only | `merge_cmd/decode-ahead.rs:48, 76`; `merge_cmd.rs:8782, 9337, 5361`; `align_cmd.rs:3780` |
| `STREHL_SMOOTH`, `STREHL_SMOOTH_HUBER`, `STREHL_ALIGN`, `STREHL_COVER`, `STREHL_FULLRES_GATHER` | 1.0, 1.0 px, on, scale, on | Alignment solve and gather choices | `align_cmd.rs:1351, 1369, 1698, 1709, 1945` |
| `STREHL_RAW_DECODER`, `STREHL_ARCHIVE_VERIFY`, `STREHL_READ_MODE`, `STREHL_READ_AHEAD_MB` | in-house, trust, — | Decode route and verification | `crates/strehl-raw/src/lib.rs:636`; `crates/strehl-raw/src/trust.rs:38`; `crates/strehl-raw-codec/src/preload.rs:35, 38` |
| Estimator-only: `STREHL_SOFT_GATE`, `STREHL_ROBUST_ELECTION`, `STREHL_EDGE_AWARE` / `_TAU` / `_CONF` / `_FEATHER`, `STREHL_VEIL*`, `STREHL_FIX_HALO` / `_DELTA`, `STREHL_PHOTOMETRIC`, `STREHL_ACUITY`, `STREHL_WINDOW_RADIUS` | various | No effect on the default pyramid backend | `crates/strehl-core/src/merge.rs:530, 706`; `merge_cmd.rs:1887-1892, 2903-2957, 2701, 2089`; `merge_cmd/halo.rs:83`; `crates/strehl-core/src/focus.rs:101` |

I did not verify the defaults of `STREHL_ALIGN`, `STREHL_FULLRES_GATHER`, `STREHL_READ_MODE` or the estimator-only group beyond their doc comments.

Diagnostic and check switches are not tabled: the `*_DUMP` family, `STREHL_FOLD_TRACE`, `STREHL_GPU_PROFILE`, `STREHL_GPU_SYNC`, `STREHL_FINISH_CHECK`, `STREHL_RESTORE_CHECK`, `STREHL_DEPTH_CHECK`, `STREHL_REFERENCE_CHECK`, `STREHL_CAPTURE_CHECK`, `STREHL_HIGHLIGHT_REPORT`, `STREHL_HIGHLIGHT_RATIO_PLANT`.

---

## Where I would look first

1. **S1**: a one-variable experiment (`STREHL_GATE_FLOOR_SCALE`) tells whether four-shot stacks are gated twice as hard as intended.
2. **C1 and C2**: demoted and slipped groups currently lose three quarters of their light, and the code's own counts say this is common on a swaying rig.
3. **D1 and C4**: two built, measured, default-off switches that bear directly on fine detail and colour resolution.
4. **B1 and B3**: the two merge mechanisms most likely to limit the finest and the weakest detail.
5. **G1**: exporting the depth map that is already computed.
