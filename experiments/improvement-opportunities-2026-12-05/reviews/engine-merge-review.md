# Engine review, merge side (second survey, 2026-12-05)

Read-only code review of the merge: the streaming pyramid fold, its gates, the
side information it holds, the GPU fold, and the path from merged planes to the
master and `result.tiff`. Nothing was built, run or rendered for this review.

- Tree: `main` at `f4d89cf15` with another agent's uncommitted edits. Line
  numbers are those of that working tree on 2026-12-05 and will drift.
- Labels: **CODE** = lines read in the tree; **DOC** = a number or statement
  taken from a committed record or log; **DERIVED** = my arithmetic or inference
  from CODE and DOC; **ARGUED** = a hypothesis with a stated test. No claim here
  is MEASURED by me.
- How it was read: `pyramid.rs`, `pyramid-depth-guide.rs`, `noise.rs`,
  `merge_cmd/depth-guide.rs`, `merge_cmd/surface-depth.rs`, the gate-floor and
  colour-carry modules and the relevant parts of `merge_cmd.rs` by me. Three
  read-only helper passes collected the citations for the GPU fold and region
  repair (A5, A6), the output path (A7, A8) and inference, metadata and
  denoising (A4, A9, A10). I spot-checked the load-bearing ones:
  `strict.rs:83-90`, `region-only.rs:9-13, 47-85`, `strehl-gpu/src/lib.rs:236-261`,
  `merge_cmd.rs:5094-5127, 13258-13289, 13388-13396`, `pixel-shift.rs:1028-1066`,
  `fusion-calibrated.rs:70-76`, `optical-restore.rs:1137-1142`, `profile.rs:416-434`.
- Not duplicated: the November survey (sections 4.3, 4.6, 4.7, 10, 11, 14), the
  first engine review (70 items) and the specular-subject plan (GA, GS, GH, GR,
  GT, GC, GL, GU). Where an item below touches one of theirs it says
  "extends Qn".
- Ids: Part B uses E1, E2, ... as asked. The first review used E1-E6 for its
  Highlights group; those are cited here as "first review E n".

Paths are relative to the repository root. `pyramid.rs` is
`crates/strehl-core/src/pyramid.rs`; `merge_cmd.rs` is
`crates/strehl-cli/src/merge_cmd.rs`; `mc/` is `crates/strehl-cli/src/merge_cmd/`;
`gpu/` is `crates/strehl-gpu/src/`.

## Part A. Facts

### A1. The decomposition, the energy, the winners, the gate

- **Decomposition (CODE).** A Burt-Adelson Laplacian pyramid on the half
  resolution site planes: 5-tap binomial `[1,4,6,4,1]/16`, separable
  (`pyramid.rs:216`), blur and decimate with replicated borders (`:288-333`),
  expand with even phase `[1,6,1]/8` and odd phase `[1,1]/2` (`:368-410`).
  Seven Laplacian bands plus a base (`DEFAULT_BANDS = 7`, `:273`; smallest level
  extent 8, `:264`). Isotropic: one band per octave, no orientation split, no
  phase.
- **Election signal (CODE).** One luma per frame, `0.5 * (G1 + G2)` from the two
  native green site planes (`merge_cmd.rs:8858-8875`). Its Laplacian pyramid and
  a Gaussian pyramid of its modelled variance are built per frame
  (`pyramid.rs:3196-3211`); variance is the injected model evaluated at the
  frame's own luma (`pyramid.rs:868-874`, `merge_cmd.rs:7950`), replaced at
  highlight-fused sites (`highlight-fusion.rs:3251-3275`).
- **Energy (CODE).** The squared luma coefficient smoothed by the same 5-tap
  binomial in both directions, at every level (`band_energy`, `:5203-5206`;
  `smooth5`, `:5209-5239`). The centre tap carries (6/16)^2 = 14.1 % of it. The
  parametric degrees of freedom are 13.37 (`NU_SMOOTH`, `:5277`), which the
  comment says is an upper bound.
- **Pooled evidence (CODE, default on, ratio 2).** Each band selects on its own
  energy plus every finer band's, all in noise units, the finer ones reduced
  onto its grid and counted twice per octave (`:3331-3368`, `:4698-4718`). Per
  coefficient (`fused_pooled_level`, `:5107-5116`):
  `unit = max(beta_k * v, 1.0)`; `ev_k = e_k / unit + 2 * reduce(ev_{k-1})`;
  `eff = unit * ev_k / (2^(k+1) - 1)`; `floor = gate * beta_k * v`.
- **Gate (CODE).** `gate = 2.0` (`:1716`). `beta_k` is the band's noise gain,
  measured per frame through the real warp by the gate-floor probe for the four
  finest bands and the white-noise value otherwise (`mc/gatefloor.rs:1-46`;
  `merge_cmd.rs:7964-7966`; `BandGain`, `pyramid.rs:746-860`). DOC: on the
  A7CR stacks read here beta is 0.8898, 0.0529, 0.0101, 0.0024, 0.0006, 0.0001
  from band 0 up
  (`experiments/green-scarab-quality-2026-12-04/results/engine-log-base.txt:286`).
- **Winners (CODE).** Soft weights, no argmax: `r = (eff - floor) /
  max(floor, 1.0) / 64` and `w = r^p`, with `p * ln r` clamped to +-80
  (`select_weight`, `:5386-5415`; `SNR_REF = 64`, `:5248`). The exponent is 4.0 at
  the coarsest band and grows by 1.4 per finer octave, capped at 8: 4.0, 5.6,
  7.84, 8, 8, 8, 8 from coarsest to finest (`:1681-1710`, `:1738`). The comment at
  `:1718-1724` still lists the exponent-2 ladder. The fold accumulates
  `num += w * L / 65536`, `usum += L` per plane and `den += w` per level
  (`:3724`, `:3739-3740`). The base band takes the coarsest band's weights
  reduced once (`:3569-3585`).
- **Below the gate (CODE).** Where no frame cleared the floor (`den <= 0`) the
  coefficient is the plain mean of every folded frame, `usum / N` (`:4300`,
  `:4307-4320`; `Fallback::Mean` is the default, `:1767`).
- **Ensemble gate (CODE, default on).** Above the gate the selection is blended
  toward that same plain mean by `max(dominance, coherent, wide)`
  (`:2451-2492`): dominance is the strongest frame's noise-unit energy over the
  mean of the others, or 1 where that mean is 2 to 4 noise units
  (`:4900-4911`); coherent is `smooth5((sum L)^2) / sum smooth5(L^2)`; wide is
  the same ratio over a 15 x 15 box (`:4975`). Thresholds are the 99th and
  99.9th percentiles of a null measured in a window centred in each level
  (`:1960-1961`, `:2358-2423`).
- **Finish (CODE).** Resolve, collapse, then clamp each plane to its own
  per-pixel input range (`:4251-4383`, clamp at `:4369-4374`).

### A2. Shared between the twelve planes, and per plane

- **Shared (CODE).** One election for all twelve: the luma pyramid, the
  variance pyramid, the weights and `den` per level, the four ensemble sums per
  level and the blend they give, the null windows, the base-band weights, the
  depth tap (`pyramid.rs:1786-1929`; `mc/colour-carry.rs:1-37`). The four native
  planes come out as in a render without colour carry.
- **Per plane (CODE).** `num` and `usum` per level (`[level * planes + plane]`),
  the hull `lo`/`hi` at level 0 (`pyramid.rs:3616-3631`), and the clamp at the
  finish (`:4369-4374`), so a clamp on one plane can shift colour (November Q16).
- **After the merge (CODE).** With carry, red and blue are rebuilt as green plus
  a colour difference smoothed at sigma 1.0 px (`mc/colour-carry.rs:49, 98-110`).

### A3. Side information per pixel

- **Held in the fold (CODE).** `den` per level; the ensemble sums `zmax`, `zsum`,
  `lsum`, `esum` per level; the hull per plane. All are dropped at the finish.
- **Diagnostic only (CODE).** The frame of largest weight, its share and the
  participation ratio (`dmax`, `darg`, `dsq`) exist only under
  `STREHL_PYRAMID_WEIGHT_DUMP`, which forces the CPU fold
  (`pyramid.rs:1786-1929`, `:4107-4238`).
- **Depth (CODE).** The tap records band 0 and band 1 energy (Gaussian
  differences at sigma 0-1 and 1-2 plane px) per frame on cells of 8 plane px,
  16 sensor px (`mc/depth-guide.rs:71, 204-241, 986-996`). The peak is a
  weighted parabola in log energy over the contiguous run above 30 % of the
  maximum, in fractional frame index (`mc/axial-colour.rs:275-337`); cells
  without contrast are filled from their neighbours (`mc/depth-guide.rs:581-658`).
- **Is a depth map written by default? No (CODE).** `STREHL_DEPTH_MAP` is off by
  default (`mc/depth-guide.rs:1304-1325`). When on it writes `<stem>.depth.tif`
  (two 32-bit float pages: focus in fractional frame index, and peak contrast,
  0 where filled) and `<stem>.depth.json` (`strehl-depth-map-v1`: cell size,
  analysis rectangle, frame names) (`:1342-1393`). Nothing reads it back. It has
  no spread or confidence page beyond the contrast.
- **Effective frame count, variance (CODE).** None on the pyramid path.
  `--index-map` and `--n-eff-map` are the old estimator's and are refused here
  (`crates/strehl-cli/src/lib.rs:1366-1378`). `--confidence-map` is a rank
  statistic that needs a second decode and warp of every frame
  (`merge_cmd.rs:11549-11616`).

### A4. Focus position, timestamps, flux gain

- **Commanded focus position: not in the merge (CODE).** The election, the depth
  guide, the surface map and the prior all work in plane index
  (`pyramid-depth-guide.rs:10-24`; `mc/surface-depth.rs:44-57, 79-80`;
  `mc/depth-guide.rs:117-119`). Positions are read
  (`crates/strehl-cli/src/guide-frames.rs:197-250`) and used by the in-focus
  alignment as the spacing of its priors
  (`crates/strehl-cli/src/align-infocus.rs:1466-1527`) and, as a median only, as
  the key of the stored restoration cutoff (`mc/optical-cutoffs.rs:228-247`).
- **Timestamps: no (CODE).** No capture time reaches alignment, group checks or
  the merge; "Groups are never inferred from file counts or timestamps"
  (`crates/strehl-cli/src/pixel-shift-cmd.rs:7-8`).
- **Per-plane flux gain: no (CODE).** "No photometric normalisation"
  (`merge_cmd.rs:9623-9624`); the process record says
  `"photometric_correction_applied":false` (`merge_cmd.rs:11731`). The
  estimator's gain (`crates/strehl-core/src/photometric.rs`) is refused on this
  backend (`crates/strehl-cli/src/lib.rs:1379-1386`). Inside a four-shot group
  each member is divided by its flux relative to member 1
  (`crates/strehl-core/src/pixel-shift.rs:1028-1066`), so groups are normalised
  to themselves, never to the stack. The `frame_beta` argument of the fold is a
  noise gain, not a flux gain (`pyramid.rs:3052-3088`).
- **Per-frame EXIF (CODE).** Camera, ISO, levels, white balance and matrix come
  from frame 0 (`merge_cmd.rs:9766-9777`); per frame only the levels are
  compared (`merge_cmd.rs:6992-7000`).

### A5. A fold on a sub-rectangle

- **Not possible today (CODE).** The only rectangle is `--cover crop`
  (`merge_cmd.rs:4890-4916`); on the device the rectangle must equal level 0
  (`gpu/lib.rs:1319-1334`). Region repair is not a crop: it folds a frame range
  on the full domain on the CPU and blends by shape (`mc/region-repair.rs:120-294`).
  Its module says why: "A cropped domain would be cheaper but cannot be exact:
  the ensemble gate measures its null on a window centred in the domain"
  (`mc/region-only.rs:9-13`).
- **It refuses every default A7CR render (CODE):** colour carry, optical
  restoration, calibrated fusion, the depth guide, axial colour, frame
  refinement, the self flat and a gain cap each refuse it (`mc/region-only.rs:47-85`).
- **What assumes full frames (CODE).** Whole files are decoded and uploaded;
  `assemble` runs over the whole frame (`gpu/lib.rs:2699, 2711`); chunk planning
  uses the full plane (`merge_cmd.rs:10589-10604`); the null windows are centred
  per level (`pyramid.rs:2196-2220`); depth cells cover level 0. A windowed
  gather with partial row decode exists only for the restoration's reference
  tiles (`merge_cmd.rs:7970-8190`).
- **Share that scales with area (DERIVED from DOC).** In the 196-plane trace,
  10.22 s of fold has 2.33 s waiting for decodes and 4.86 s of upload
  (`experiments/a7cr-stacking-performance-2026-11-19/evidence/engine-traces.txt:24-53`):
  70 % is independent of the rectangle as coded, about 30 % (submit, probe,
  readback, kernels) scales with area. With highlight groups the fixed share is
  82 % (`experiments/specular-subject-impl-2026-12-04/results/perf-traces.txt:24-39`).
  The finish, restoration, tone and write scale with area; their split was not
  in the traces I read.

### A6. The GPU fold

- **On the device (CODE).** Assembly (`gpu/fold.wgsl:1271`), highlight blend and
  variance (`:1506-1690`), gather (`:793`), the probe's noise fill and exact sums
  (`:845-1124`), luma and variance pyramids, energy and weights, accumulate
  (`:527`), hull (`:354`), depth energies (`:1336-1370`), null windows, and the
  finish (`:1425-1485`); the restoration's convolution (`gpu/convolve.wgsl:29`).
- **On the CPU (CODE).** Decoding on `(cores/2).clamp(4,16)` threads
  (`mc/decode-ahead.rs:59-72`), group checks, highlight planning and companion
  decode, composing the pulls, the blend maps of the finish, chroma smoothing,
  tone and the write.
- **Per-frame critical path (CODE).** Wait for the decoded plane
  (`merge_cmd.rs:6986`); copy member 1 and the group's members as u16 into one
  of two mapped upload buffers and one buffer copy (`gpu/lib.rs:1089-1150,
  2352-2434`); record the kernels; collect the probe's sums (`gpu/lib.rs:3042-3062`).
  One frame is in flight ahead (`merge_cmd.rs:7373-7412`).
- **Memory (CODE, DOC).** A work arena and up to two accumulator banks, both
  f32: `num` and `usum` per level per plane, `den` and four ensemble sums per
  level, `lo`/`hi` per plane (`gpu/lib.rs:167-308`). DOC: 5121 MB for the main
  pass with half-stacks, 2364 MB for the preview (`engine-traces.txt:3-17`). The
  raw and colour buffers are not counted in that figure (`gpu/lib.rs:1619-1621`).
  The only limit checked is the per-binding size (`gpu/lib.rs:1373-1399`); there
  is no adapter-memory budget.
- **Precision (CODE).** f64 for division, ln/exp fallbacks, the pulls and exact
  sums; every float result decorated NoContraction and every entry point
  DenormPreserve (`gpu/strict.rs:35-134`), because the numerator "is routinely
  subnormal where every frame's weight sits at the exp(-80) clamp"
  (`gpu/strict.rs:83-90`).
- **What limits throughput (DOC).** Not the device. Trace above: upload 4.86 s,
  decode wait 2.33 s, submit 1.27 s, readback 1.17 s of 10.22 s; decoders
  112.7 s of thread time. With highlight groups: fold 17.48 s, decode wait
  7.29 s, upload 6.96 s, highlight planning 50.3 s of thread time
  (`perf-traces.txt:24-39`); "The main pass is CPU-bound"
  (`experiments/highlight-rebuild-perf-2026-12-04/README.md:126-152`).

### A7. Tone and colour to the master and `result.tiff`

- **Order (CODE, `merge_cmd.rs:12971-13667`, `image_out.rs:1750-1853`).**
  Negative clamp per merged plane (`merge_cmd.rs:5094-5127`); black-subtracted
  normalisation, frame-0 white balance and any commanded exposure in one
  multiply, not clamped above (`:13266-13272`); colour by carried planes or
  Malvar (`:13376-13409`); optical restoration on white-balanced camera RGB in a
  square-root domain; chroma smoothing; then per pixel highlight clip, chroma
  roll-off from 0.60 and the matrix (`crates/strehl-core/src/color.rs:372-399`).
- **Working primaries (CODE).** Linear BT.709 / D65, rows of the matrix
  normalised to sum 1, no chromatic adaptation (`color.rs:140-215`). There is
  no wider working space.
- **Master (CODE).** Only with `--linear-master`: RGB 32-bit float, uncompressed,
  no clamp after the matrix, tone numbers as a `DisplayBaseline` JSON in the
  description (`crates/strehl-edit/src/image.rs:30-55, 573-603`). Baked in: black,
  the negative clamp, frame-0 white balance, commanded exposure, restoration,
  chroma smoothing, the highlight clip and roll-off, the matrix. Metadata only:
  black, white, contrast, shoulder.
- **Photograph (CODE, `image_out.rs:1378-1445`).** One luminance gain, optional
  body curve, shoulder, a gamut map toward same-luma grey (only here), sRGB
  encoding, an S-curve at contrast 0.55, `(x * 65535 + 0.5) as u16`. Then the
  ground key multiplies the encoded samples (`tone-ground.rs:244-259`). RGB16,
  uncompressed strips, sRGB v2 ICC, no EXIF, no dither (`image_out.rs:128-259,
  653-707`).
- **Develop and export (CODE).** `strehl-edit` works on the BT.709 master; SDR
  exports are gamut-mapped into sRGB before conversion to P3 or Rec.2020
  (`image.rs:407-411`; `export-pipeline.rs:176-190`); AVIF is 10-bit 4:4:4.

### A8. What a render writes beside the picture

- **No receipt (CODE, DERIVED).** A default render writes the `--out` TIFF, and
  the master when asked. Under the desktop it also writes `evidence.strehl` and
  `live.strehl` (`ui-evidence.rs:1-97`); the desktop itself writes `render.log`
  from stdout and stderr (`crates/strehl-ui/src/jobs.rs:671-742`). A process
  JSON exists only with a sensor master (`merge_cmd.rs:11715-11741`).
- **Caches (CODE).** Warp map, edge journal, in-focus surveys, group journals,
  `optical-cutoffs.json`, the device self-test record, under the cache root
  (`align_cmd.rs:2410-2424`).
- **Stderr only (CODE).** The sub-gate fraction per band
  (`merge_cmd.rs:11388-11401`), the ensemble gate report (`:11457-11474`), the
  measured floor and band gains (`:11341-11387`), the noise model, demoted
  groups, refused highlight planes, restoration skipped and the cutoff's source,
  refused frames and the held-out error, coverage, tone and ground-key numbers,
  timings. The clamped fraction is never computed in a render
  (`pyramid.rs:4501-4530`).
- **Desktop channel (CODE).** The same stderr: `STREHL_UI_PROGRESS key=value`
  lines (`ui-progress.rs:41, 266, 494-496`) and human lines parsed by text prefix
  (`crates/strehl-ui/src/pipeline.rs:566-835`).

### A9. Denoising, half-stacks, variance

- **Denoising: none (CODE, by search).** Only chroma smoothing, or the measured
  per-frequency chroma filter under `STREHL_CHROMA_FILTER=measured`
  (`mc/optical-restore.rs:1707-1739`).
- **Half-stacks at render time: yes (CODE).** When restoration is active (the
  desktop's four-shot render) or calibrated fusion is asked for
  (`merge_cmd.rs:9666-9668`), alternate folded frames go to two accumulators,
  each is finished to planes on its own election, then absorbed
  (`merge_cmd.rs:11276-11319`). They are handed to the restoration
  (`mc/fusion-calibrated.rs:70-76`), which reduces them to radial spectra over
  at most 200 in-focus tiles: cross-spectrum as signal, the rest as noise
  (`mc/optical-restore.rs:1362-1363, 1434-1440, 1545`). Nothing per pixel comes
  out of them and they are not written.
- **Variance map: none (CODE).** The noise model is `g * S + (RN * g)^2` per
  plane, temporal only (`crates/strehl-core/src/noise.rs:94-118, 225-232`);
  PRNU is not attached. By default an assembled plane is gated with the single
  exposure's model (`crates/strehl-cli/src/demoted-noise.rs:4-14`;
  `STREHL_DEMOTED_NOISE` is off).

### A10. `crates/strehl-inference`

- **Contents (CODE).** A standalone crate outside the workspace
  (`crates/strehl-inference/Cargo.toml:1-21`; root `Cargo.toml:4-15`): a fixed
  `[1,5,384,512]` input tensor and ten output heads
  (`crates/strehl-inference/src/fields.rs:7-20`), a hashed NNEF package format
  (`package.rs:41-186`), a tract backend behind a feature, a one-thread worker
  with cancellation (`worker.rs:103-332`). No model file is tracked.
- **Users: none (CODE, by search).** No crate depends on it. The
  `learned-*.rs` modules in `strehl-edit` are a frozen-profile container and
  its pixel application, declared at `crates/strehl-edit/src/lib.rs:18-29` and
  referenced only inside that crate and its tests. Both are unreachable from the
  CLI and the desktop (November T9 already lists the crate).

## Part B. Opportunities not in the earlier documents

Ranked roughly by what I would test first. Effort: S under a day, M days,
L a week or more. Confidence is given separately for "the mechanism exists" and
"fixing it improves the picture" where they differ. Every test starts with the
flat-ROI control the house rules ask for.

### E1. The 1 DN^2 clamp on the noise unit opens the gate on dark tone from band 1 up

- **What.** The noise unit is `max(beta_k * v, 1.0)` DN^2 (`pyramid.rs:5107`,
  `:5156`; `floor.max(1.0)` at `:5393`). Pooled evidence divides each band's
  energy by its unit and multiplies the pooled sum by this band's unit
  (`:5110-5115`), while the floor is the unclamped `gate * beta_k * v` (`:5116`,
  `:5200-5202`). Where `beta_k * v < 1` the two no longer cancel: on pure noise
  the pooled energy sits at about `0.5 / (beta_k * v)` of the floor instead of
  0.5.
- **Evidence (DERIVED).** With the logged gains (0.8898, 0.0529, 0.0101, 0.0024,
  0.0006, 0.0001) and the A7CR profile (0.404 DN/e-, 1.334 DN read noise,
  `profile.rs:420, 432`; luma variance `(0.404 * S + 1.78) / 2`), pure noise
  reaches its floor wherever `beta_k * v < 0.5`:

  | Band | Luma variance below | Signal below | Of the range |
  | --- | --- | --- | --- |
  | 1 | 9.5 DN^2 | 42 DN | 0.3 % |
  | 2 | 50 DN^2 | 240 DN | 1.6 % |
  | 3 | 208 DN^2 | 1030 DN | 6.9 % |
  | 4 | 833 DN^2 | 4100 DN | 28 % |
  | 5, 6 | always | always | 100 % |

  The table takes the model at its word. An assembled plane's measured noise is
  about 0.27 of the model (E3), which partly cancels the clamp: for those planes
  divide the variance column by about 3.7, so band 1 opens only on the ground
  (under about 8 DN), band 2 under about 60 DN, band 3 under about 270 DN,
  band 4 under about 1100 DN. Demoted planes sit near the table as printed.

  DOC: the green scarab's main pass reports the sub-gate share as 67.2 %, 1.0 %,
  0.0 %, ... (`engine-log-base.txt:295`) on a picture whose subject is 30.1 % of
  the frame (`:328`); the gate-floor module records the same shape ("bands 1..6
  average 0.0 %", `mc/gatefloor.rs:123-142`). The Q26 record states the clamp as
  a limit, "untouched here"
  (`experiments/q26-demoted-noise-2026-11-28/README.md:186-190, 304`), and the
  ensemble record notes a parity test that needed it
  (`experiments/image-quality-2026-11-02/results.md:262-268`). No item tracks it.
- **Why it matters.** On a dark subject or ground, bands 1 and up are not gated;
  their weights are raw band-0 noise energy to the power 5.6 to 8, so the
  noisiest frame wins there. A per-frame noise model cannot act on those bands
  (the Q26 record measured exactly that). The ensemble gate's "typical level"
  test (`:4905-4909`) reads the same clamped units, so structure on a dark body
  is under-read by `1 / (beta_k * v)` and loses the protection that test was
  added for (dark legs lifted, `results.md:97-104`).
- **Test.** CPU fold, clamp at 1e-6 instead of 1, on a 23-plane subset of the
  scarab. Flat-ROI first: ground noise per band on the key's ground region.
  Then the half-stack shared signal on dark body tiles. Prediction that can
  fail: the sub-gate share at bands 1 to 3 rises from the preview's 16.4 %,
  0.0 %, 0.0 % (`engine-log-base.txt:94`) to at least the ground's share, and
  ground noise at 4 to 32 px falls. Control: a noise-only
  unit fold at `v = 2 DN^2` must report about the same sub-gate share in every
  band; today it will not.
- **Effort** S (one constant, CPU and shader; bytes change wherever tone is
  dark). **Confidence:** mechanism high; benefit medium, because the exponent
  ladder and the ensemble thresholds were commissioned with the clamp in place.

### E2. The ensemble gate keeps almost nothing averaged in a deep stack: the coherence tests grow more sensitive with frame count

- **What.** Coherence is `smooth5((sum L)^2) / sum smooth5(L^2)` and its wide
  form (`pyramid.rs:2465-2488`). For a component `s` common to all `N` frames
  under noise `sigma` the ratio is about `1 + N * s^2 / sigma^2`, while the
  thresholds are fixed percentiles of a noise null (2.4 to 3.1; wide 1.27 to
  1.44, `engine-log-base.txt:301-307`). At 182 frames the wide test fires on
  static structure of about 0.2 % of one frame's noise power (4 % of sigma); at
  23 frames it needs about 1.5 %.
- **Evidence (DOC, ARGUED).** Same stack, same build: the 23-frame preview
  averages 54.6 %, 38.0 %, 10.7 % of bands 1 to 3; the 182-frame main pass
  1.0 %, 0.0 %, 0.0 % (`engine-log-base.txt:100-106, 301-307`), although the
  ground key finds 37 to 40 % of the frame to be dark flat ground
  (`experiments/specular-subject-impl-2026-12-04/README.md`, GT1 guards). The
  record knows that static content fires coherence and keeps the selection
  "although averaging equal frames would be optimal" (`results.md:158-162`); it
  does not state the dependence on N. Not separated here: which of the three
  tests passes the ground, and the preview's wider plane spacing.
- **Why it matters.** Where frames cannot be told apart, selection at exponent
  5.6 to 8 returns one frame's noise or worse (the gate's own record: "not
  merely single-frame noise but amplified", `results.md:63-66`) where the mean
  would return 1/N of it. With E1 this leaves the plain ground of a deep stack
  selecting at every band above 0: coarse mottle that the ground key then has
  to hide, and it gets worse as stacks deepen.
- **Test.** The blend maps are computed on the CPU at the finish, so this is a
  finish-only experiment. First measure: `STREHL_PYRAMID_WEIGHT_DUMP` blend
  maps over the ground region for random subsets of 23, 46, 91 and 182 planes
  (random, not strided, to keep spacing out of it). Prediction that can fail:
  the averaged share on the ground falls steadily with N. Then try a threshold
  on `(ratio - 1) / N`, a per-frame signal-to-noise, calibrated to today's
  behaviour at N near 23. Control: half-stack shared signal on weak-texture
  subject tiles must not fall, and the unit test "weak detail in 12 of 60
  frames kept" must still pass.
- **Effort** S to measure, M to change. **Confidence:** medium.
- **Remedy worth a second arm.** Where dominance is at its null and only
  coherence fires, neither exponent-8 selection nor the all-frame mean is
  right; a mean over the planes near the local depth is (extends Q14, Q17 and
  the plan's GS2, which supply the window).

### E3. Report the stack's measured noise unit per band in every render, and scale the floor by it

- **What.** `zsum / N` is each coefficient's mean band energy in model noise
  units, already accumulated per level for the ensemble gate
  (`pyramid.rs:5156-5158`). On coefficients where all three ensemble statistics
  sit at their null it should read 1.0. The Q26 record read it from a dump: 0.27
  for assembled planes and 0.7 for demoted ones at band 0
  (`README.md:181-185`); the first review's S2 argues the gate runs near four
  times the true noise power for the same reason.
- **Why it matters.** The gate, the "typical level" test and every fused or
  demoted variance are in units that are off by a factor of about 3.7 on the
  default four-shot path, and no render says so. This is an independent check
  (temporal energy across frames against the injected model), not a fitted
  constant validating itself.
- **Test.** At the finish, take the median of `zsum / N` per band over null-like
  coefficients and print it; on a first render the preview pass gives it before
  the main pass, so the main pass can scale its floor. Plant: a unit fold with
  the model's variance doubled must read 0.5. Control: on subject tiles the
  statistic must exceed 1 and be excluded. Needs E1 first or it reads clamped
  units above band 0.
- **Effort** S to report, M to apply. **Confidence:** high for the report,
  medium for the scaling. Extends first review C10 and S2, and Q24.

### E4. The green pair is a noise-only twin of the election luma, and assembly discards it

- **What.** Every site of an assembled plane has two green samples from two
  exposures; assembly keeps their mean (`pixel-shift.rs:1063`; the device's
  `assemble`, `gpu/fold.wgsl:1271`). Their half-difference has the same
  variance and, through the same gather, the same correlation as the mean's
  noise, with no scene in it. Carried through the gather and one Laplacian
  pyramid, its band energy is the measured noise floor of that plane at that
  place and band: no model, no probe gain, no clamp.
- **Why it matters.** It replaces the constant the Q26 record asked the probe
  for ("gate a folded plane at its measured noise"). It makes frames
  exchangeable again for the dominance test, which noisier planes win today
  (demoted planes held the largest weight on 90 to 99 % of selecting ground
  coefficients, Q26 record). Excess energy in the twin marks member motion per
  tile, which is the per-tile demotion Q26 wants. A demoted plane has no pair
  and falls back to the model.
- **Test.** Offline, no engine change: form the twin for a few groups from
  their RAWs and compare its band energies with the model and with temporal
  variance on flat ground. Prediction that can fail: twin over model is 0.27 to
  0.35 at band 0. Control: on a group that failed its check the twin must rise
  above the model on the tiles that moved.
- **Effort** M (a thirteenth plane through the gather, or a tile lattice).
  **Confidence:** medium-high. Extends Q34 (the pair as an outlier test).

### E5. The weight is computed from the coefficient it multiplies

- **What.** Band energy is a 5 x 5 binomial of squares whose centre tap is
  14.1 % (`pyramid.rs:5203-5239`), raised to a power up to 8, and it multiplies
  that same coefficient (`:3739`). A frame's own noise raises its own weight, so
  the output is biased toward large coefficients.
- **Evidence.** The project measured this on the old focus operator: the
  noise excess tracks the centre-tap fraction (0.918 correlation) and a zero
  centre tap shows none (`docs/research/SYNTHESIS.md:592, 797-801`); the
  pointwise-normalised bracket found there was 0.10 to 0.18. The pyramid's
  energy sits at 0.14 by construction, and I found no record that tests it.
- **Test.** In the existing noise-only fold tests, ensemble gate off: output
  variance over single-frame variance per band, binomial against a punctured
  window (centre tap zero, renormalised). Control: a weak texture planted in a
  subset of frames must keep its amplitude. On four-shot data a stronger arm is
  cross-fitting: elect on one green of each pair and apply to the other, so the
  weights' noise is independent of the data's.
- **Effort** S in the unit harness, M to ship (shader kernel). **Confidence:**
  mechanism medium-high, size unknown; the resampler's correlation leaves some
  bias after puncturing.

### E6. A per-pixel reliability map from the half-stacks the render already finishes

- **What.** Both half-stacks are finished to full planes in every four-shot
  render and reduced to radial spectra (A9). Their per-pixel half-difference,
  smoothed locally, is the empirical noise and instability of the result at
  that place: selection flip-flop, a moving speck, a misplaced plane.
- **Why it matters.** The only confidence output today costs a second decode
  and warp of every frame (P11) and is not a noise estimate. This costs one
  subtraction and gives Q45's noise-aware finishing its map, a restoration
  strength mask (Q36 wants one) and retouch hints.
- **Test.** Flat-ROI: its RMS on plain patches must match the half-stack noise
  the harness measures. Control: shift one plane with the existing plant; the
  map must rise there and nowhere else.
- **Effort** S to M. **Confidence:** high that it works, medium on use.
  Extends Q45 and P11.

### E7. Write the in-render half-stacks for the harness

- **What.** `scripts/second-subject.py` renders full, odd and even as three
  renders per arm (`:327-330`, `STREHL_FRAME_PARITY`). The default four-shot
  render already holds both finished halves before restoration
  (`merge_cmd.rs:11276-11319`). A default-off dump of those planes makes every
  merge-side measurement (E1, E2, E5) one render per arm instead of three.
- **Test.** Dumped halves against `STREHL_FRAME_PARITY` renders with
  restoration off: identical planes, or the difference explained by which
  frames each half received.
- **Effort** S. **Confidence:** high.

### E8. Depth, priors and peak fits use plane index where positions are known

- **What.** The depth map, the guide's `j = frame - D`, the surface map's
  widths and the log-parabola peak are all in frames (A3, A4). Normalised
  positions are already computed for alignment
  (`align-infocus.rs:1466-1485`). A refused frame, a retake at another position
  or a ladder with uneven steps breaks uniform spacing, and the fit, the prior
  window `exp(-j^2 / 2 (s^2 + u^2))` (`pyramid.rs:3511-3516`) and the written
  depth all inherit the error.
- **Test.** Remove every third plane from the middle third of a copy of the
  calibration slide stack. The depth of the tilted flat must stay a plane;
  with index it kinks at both ends of the thinned section.
- **Effort** S to M. **Confidence:** code high; impact low on uniform captures.
  Extends O1 and O2 (O2 covers the metric scale, not the spacing).

### E9. Make a cropped fold exact by keeping what the full render measured

- **What.** The stated reason a crop cannot be exact is that thresholds come
  from a window in the domain (`mc/region-only.rs:9-13`). Those are a few
  numbers per band: three threshold pairs, the per-frame band gains and floors,
  the degrees of freedom. Stored with the render (the receipt of Q40), a
  cropped fold reads them instead of measuring. Decode and upload are 70 to
  82 % of the fold and do not shrink with the rectangle (A5); the partial row
  decode used for reference tiles (`merge_cmd.rs:7970-8190`) is the piece to
  reuse.
- **Test.** Crop against full on one stack: bands 0 to 3 identical inside a
  margin of the pyramid's reach, coarse bands taken from the original. Control:
  place the crop where the old centred window would have differed.
- **Effort** L. **Confidence:** medium. Extends P7 and Q40.

### E10. The weight clamp makes the numerator subnormal by design

- **What.** `exp(-80)` is 1.8e-35; times `L / 65536` it is below the smallest
  normal f32 for every coefficient under 43 DN (`pyramid.rs:1997-2003, 3739,
  5413`). The device must therefore honour DenormPreserve, which cannot be
  queried; flushed, 3.5 % of samples changed by up to 6213 DN
  (`gpu/strict.rs:83-90`). The crate doc still says subnormals are "not
  expected to occur" (`gpu/lib.rs:21-23`).
- **Why it matters.** Robustness on any device that is not the measured one,
  and possibly CPU-fold time (subnormal operands are slow on x86; not measured).
  f32 sums resolve weights over 2^24 only, so a clamp of +-60 without the
  65536 scale keeps `den` and `num` normal and in range for 1000 frames and
  loses no selectivity.
- **Test.** CPU fold both ways on one stack: count differing samples and the
  largest difference; prediction that can fail: differences only where every
  frame's weight was under exp(-60), all under 1 DN. Control: the device
  equivalence test must then pass with the DenormPreserve decoration removed.
- **Effort** S. **Confidence:** medium.

### E11. The device self-test covers a third of the kernels the default path runs

- **What.** The cached self-test exercises `GpuFold::new`, `add_frame` and
  `finish_chunk` (`gpu/selftest.rs:91-110`). The default four-shot render also
  runs assembly, the highlight kernels, depth energies, null windows and the
  device finish; their equivalence tests are all `#[ignore]`
  (`crates/strehl-gpu/tests/fold.rs:71-369`), and the verdict is cached per
  adapter, driver and shader (`selftest.rs:139-151`). A failed device
  convolution falls back to the CPU without a line
  (`mc/optical-restore.rs:1104-1122`); the first allocations have no
  out-of-memory scope (`gpu/lib.rs:1400-1416`); `device_bytes` omits the raw and
  colour buffers (`:1619-1621`).
- **Test.** Mutation check: change one constant in each kernel on a
  development build; the self-test must fail for each.
- **Effort** S to M. **Confidence:** high. Extends P9.

### E12. Compress `result.tiff`

- **What.** The photograph is written as uncompressed 16-bit strips
  (`image_out.rs:128-138, 653-707`), 361 MB at 9504 x 6336. With the ground key
  on by default 68.4 % of the scarab photograph is exactly black (the plan's
  record). Deflate with the horizontal predictor on parallel strips should
  remove most of that; the float master gains little.
- **Test.** Size and write time on both stacks; decoded pixels identical; the
  desktop's open time unchanged (rule 51 applies to the write).
- **Effort** S. **Confidence:** high on size, write time unmeasured.

### E13. Merge facts for the receipt that exist nowhere else

Extends Q40, which lists the fallbacks. The merge also knows, and only prints:
the sub-gate share and the ensemble blend per band, the thresholds and whether
the null was measured, the per-frame band gains and floors, the half-stack
noise, the memory plan and fold identity, and (never computed) the clamped
fraction. The desktop reads the human lines by prefix
(`crates/strehl-ui/src/pipeline.rs:566-835`), so a wording change breaks a
check silently. E3 and E9 need these numbers stored. **Effort** S.

### Checked and not proposed

- **Black rectification.** Each gathered sample is clamped at black
  (`gpu/fold.wgsl:782-786`; `merge_cmd.rs:5014`), a bias of about 0.4 sigma at
  zero signal (DERIVED: 0.5 DN for one exposure). Tried in September as
  `experiments/native-signed-black`: shadow bias fell, texture error rose, not
  promoted. Not re-run on four-shot data with a black ground.
- **A variance-stabilised election** is `experiments/variance-stabilized-guide`,
  closed. **Orientation-split or complex-wavelet election** (astigmatism,
  directional blur) is `experiments/complex-wavelet-merge`, rejected, with
  sway measured at 0.06 to 0.10 px. **Temporal smoothing of energy** is in the
  November rejected list.
- **An inverse-variance sub-gate mean.** DERIVED: with 10 demoted planes of 216
  at three times the variance it gains 6 % in noise power. Not worth a switch.
- **f32 accumulation.** DERIVED: at 182 frames the running sums stay within
  about 0.005 DN of the exact mean. No change needed.
- **A tighter hull.** The min and max over N noisy frames widen with N, so the
  clamp never binds on noise; the plan's GS2 already proposes a hull from the
  frames near the surface.
- **Tone-side hazards from the output pass**, for the lane that owns them: the
  ground key multiplies display-encoded samples on the quad grid in the engine
  and linear samples at full resolution in Develop, and is recorded in neither
  the baseline nor the description; SDR wide-gamut exports pass through an sRGB
  gamut map first (the plan's GT3); a region-only composite may apply the key
  twice (`image_out.rs:1733-1736`, not verified).

### Small things seen on the way

- `pyramid.rs:1718-1724` lists the exponent-2 ladder (first review J6).
- `pyramid.rs:4898` carries its doc comment twice on one line.
- `align-infocus.rs:49-51` says "default off"; the code is default on (`:208-219`).
- `gpu/lib.rs:21-23` contradicts `gpu/strict.rs:83-90` (see E10).
- The "half-stacks" log line has a run of spaces mid-sentence
  (`merge_cmd.rs:11316`).
