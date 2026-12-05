# Engine review: before and after the merge (2026-12-05)

Scope: alignment, the four-shot path, highlight fusion and the exposure ladder, optical
restoration, lateral and axial colour, noise profiles and RAW decode, and the `survey`,
`focus-step` and `follow` commands. Read-only. No cargo, no render, no rig or desktop
command was run. Nothing was committed.

## How to read this

Labels:

- **CODE**: read from source at the cited lines, working tree as of 2026-12-05 (it holds
  another agent's uncommitted edits, `align-infocus*.rs` among them).
- **JOURNAL**: read from one capture's `events.jsonl`, read-only:
  `D:\StrehlCaptures\stack-1796268703331-23913` (the green scarab, 182 planes).
- **RECORD**: quoted from an existing project document.
- **ARGUED / INFERRED / UNVERIFIED**: reasoning, not measurement. Nothing in Part B is
  measured on pixels; every item names the test that would do so.

Verification: I read the alignment code myself (`align.rs`, `align_cmd.rs`,
`align-infocus.rs`, `guide-frames.rs`). The other areas were located by delegated read-only
readers; I then re-read these lines myself: `pixel-shift.rs:233-252, 486-539, 676-745`;
`measured-assembly.rs:1196-1245`; `highlight-fusion.rs:1660-1734, 1905-1928, 2630-2659,
2750-2789, 3122-3161`; core `optical-restore.rs:1-60, 376-450`; `focus-step-cmd.rs:1-130,
217-376`; `survey-cmd.rs:1-70, 1530-1669`; `pixel-shift-cmd.rs:846-874, 1296-1331`;
`follow-cmd.rs:190-274`; `strehl-raw/src/lib.rs:120-177, 655-720`; `plane.rs:70-140`;
`align_cmd.rs:4008-4034, 4478-4519, 4860-4904`; `strehl-capture/src/ptp.rs:1040-1100`. Other
citations in sections 2 to 7 of Part A are the readers' and were not re-read.

Short paths used below. A bare file name not in this table (`merge_cmd.rs`,
`survey-cmd.rs`, `focus-step-cmd.rs`, `follow-cmd.rs`, `depth-contrast.rs`) is in
`crates/strehl-cli/src/`; other files are given in full where first cited.

| Short | Full |
| --- | --- |
| `align.rs` | `crates/strehl-core/src/align.rs` |
| `align_cmd.rs` | `crates/strehl-cli/src/align_cmd.rs` |
| `infocus` | `crates/strehl-cli/src/align-infocus.rs` |
| `ps-core` | `crates/strehl-core/src/pixel-shift.rs` |
| `ps-cmd` | `crates/strehl-cli/src/pixel-shift-cmd.rs` |
| `measured` | `crates/strehl-cli/src/measured-assembly.rs` |
| `HF` | `crates/strehl-cli/src/highlight-fusion.rs` |
| `ratio` | `crates/strehl-cli/src/exposure-ratio.rs` |
| `restore-core` | `crates/strehl-core/src/optical-restore.rs` |
| `restore-cli` | `crates/strehl-cli/src/merge_cmd/optical-restore.rs` |
| `cutoffs` | `crates/strehl-cli/src/merge_cmd/optical-cutoffs.rs` |
| `optics.rs` | `crates/strehl-core/src/optics.rs` |
| `raw-lib` | `crates/strehl-raw/src/lib.rs` |
| `profile.rs` | `crates/strehl-core/src/profile.rs` |

## Part A. Facts

### 1. Alignment as it runs by default

- **Transform (CODE).** One similarity per plane, `p' = a p + b` with complex `a` (scale and
  rotation) about the plane centre, in plane px (half resolution): `align.rs:13-19`.
  Measurement and solve are separate stages (`align.rs:21-37`).
- **What is registered (CODE).** Green luma of member 1 of each plane, active area, half
  resolution (`align_cmd.rs:731-739`). Members 2 to 4 are not used.
- **Two solves run (CODE).** The ordinary "ladder" solve runs first and is cached under its
  own key; the in-focus tile solve then runs on top and replaces it when it scores no worse.
  In-focus is the default since 2026-12-04: unset `STREHL_ALIGN_TILES` returns true
  (`infocus:208-220`); orchestration at `align_cmd.rs:2686-2833`, `infocus_map` at
  `align_cmd.rs:2891-2941`.
- **Ordinary solve: pair graph (CODE).** Spans `[1,2,4,8,16,32,64,96,128]`
  (`align_cmd.rs:181`, `ladder_pairs` `:583-593`). Reference plane `n/2`
  (`align_cmd.rs:2433-2435`). During `follow` the same pairs are measured live into the edge
  journal (`align_cmd.rs:808-904`).
- **Ordinary solve: estimator (CODE).** `AlignConfig::deep()`: coarse factor 8, fine tiles
  128 px on a 12 x 8 grid, search radius 6, ZNCC peak at least 0.5, at least 8 tiles, one
  outlier pass at 3 MAD, separable parabola for the sub-pixel peak, margin 96
  (`align.rs:672-706`, used at `align_cmd.rs:2479`). Each pair's tiles are fitted to one
  similarity, unweighted (`align.rs:1828-1973`).
- **Ordinary solve: global step (CODE).** Unit weights (`Weighting::Unit`,
  `align_cmd.rs:2626`), three IRLS passes with Huber 3 px on corner error
  (`align.rs:2698-2743, 3366-3383`), and second-difference smoothness rows **in frame
  order** with lambda 1 and Huber 1 px (`align_cmd.rs:2284-2290`, `align.rs:3297-3343,
  3392-3411`).
- **In-focus solve: what it adds (CODE).**
  - Signal: variance-stabilised green `2 sqrt((L + b/a)/a)` on `min(L, cap)`, cap 8 times the
    median and not below 2 % of full scale, then a DoG(1,3) band (`infocus:93-150, 317-384`).
  - Masks: a per-plane in-focus mask on 8 px cells (energy at least 0.30 of the cell's best
    through focus, best above a floor of 4.0) and a glint mask (`plane >= cap`, dilated 6 px)
    (`infocus:764-783, 808-865`).
  - Tiles: 192 px, weighted Lucas-Kanade with symmetric gradients, up to 6 iterations, steps
    clamped to 2 px, started from the ordinary map's prediction (`infocus:1196-1344`). Spans
    kept up to 32 (`infocus:2141`).
  - Rows: covariance `kappa^2 * resid * inverse(A) + 0.03^2`, with one global `kappa` from
    the span-1 whitened residuals (`infocus:1364-1395, 2259-2288`).
  - Solve: 8 Gauss-Newton passes, Huber 2.0 on data rows only; second-difference priors **in
    commanded focus position** (normalised to unit median step) on log-scale (3e-7),
    rotation (1e-6) and each translation axis (0.03 px), with no robust weight on prior rows
    (`infocus:1467-1485, 1710-1816`). A cubic Chebyshev model of scale against position is
    the alternative when it fits within 5 % (`infocus:1503-1609, 2289-2309`).
  - Acceptance: an odd-parity held-out tile census by span and by thirds of the stack; the
    new map is kept when it is not too sparse and its census score is not worse
    (`infocus:1017-1019, 1860-1912, 2337-2342`).
- **Commanded focus position (CODE).** Read per plane from `events.jsonl`
  (`capture_buffered` / `capture_complete` `data.target`), else the manifest's
  `focus_positions` (`crates/strehl-cli/src/guide-frames.rs:197-250`); if neither is usable
  the in-focus priors fall back to frame order with a message (`align_cmd.rs:2891-2899`).
  The ordinary solve never uses it.
- **Capture time (CODE).** Not used anywhere in alignment. Every journal event carries
  `sequence` and `unix_ms` (`crates/strehl-capture/src/journal.rs:117`); a grep of
  `crates/strehl-cli` finds no reader of `unix_ms`. "Groups are never inferred from file
  counts or timestamps" (`ps-cmd:7-8`).
- **Drift over time (CODE).** No model. Translation is a free track per plane, tied to its
  neighbours in focus position only.
- **Journalled (CODE).** Per pair `{t, rms, used, lever}` in the edge journal, never deleted
  (`crates/strehl-cli/src/align-edge-journal.rs:170-267`); the warp map with provenance
  (held-out px and cycle floor for the ordinary map; both `None` for the in-focus map, whose
  spans, `kappa`, model and census sit in a note string, `align_cmd.rs:2919-2941`); one
  `alignment_census` progress line (`infocus:2365-2370`).
- **Discarded (CODE).** The ordinary fit's per-tile residuals (`align.rs:1942-1948`); every
  in-focus tile row (17 fields each, `infocus:992-1013`) and the solved tracks unless
  `STREHL_ALIGN_INFOCUS_REPORT` is set (`infocus:2427-2429, 2470-2535`); the surveys
  (`infocus:2140`; the journalled copy is removed once the map is cached,
  `crates/strehl-cli/src/align-infocus-journal.rs:132-138`); the masks; the prior residuals.
- **Optional, default off (CODE).** Guide-frame edges (`STREHL_GUIDE_ALIGN`,
  `align_cmd.rs:2482-2501`); the per-frame placement check against the merged result
  (`crates/strehl-cli/src/merge_cmd/placement-check.rs:1-71`).

### 2. Four-shot groups

- **Measured per member (CODE).** Members 2 to 4 are registered to member 1 on block luma
  (9 x 9 from four 8 x 8 blocks, central half of the frame), Lucas-Kanade with up to 6
  integer moves. Kept per member: `offset`, sub-pixel `residual`, `structure`, `gain`, `se`
  (`ps-core:233-252, 419-421, 491-538`). The per-axis attenuation `lx, ly`, `var_e` and the
  normal matrix are reduced to the scalar `structure = min(lx, ly)`.
- **The two greens are compared (CODE).** The witness takes `d = ga - gb` per site and
  accumulates `d^2 / var` per tile (`ps-core:685-699`), a gradient regression on sites above
  5 sigma that yields a pair shift (`ps-core:713-731`) and photon-transfer bins
  (`ps-core:732-738`). The mean of `d` is never accumulated; `tile_local_px` is a magnitude
  only (`ps-core:965-975`).
- **Reduced to (CODE).** p99/p50 of tile `z^2`, p99 of local px and a tile count
  (`ps-cmd:1502-1552`). The journal keeps integer offsets, structure, sub-pixel residuals,
  gains, parities, the witness pair shift, tile ratio and local px (`ps-cmd:856-874`); `se`
  is not kept (`ps-cmd:357-401`); the render skips the photon-transfer bins
  (`ps-cmd:1462-1463`).
- **Gate (CODE).** Parity cover, structure above 0.8, witness pair shift within 0.2 px,
  local disagreement within 0.51 px, margins, levels (`ps-cmd:1643-1737`, constants at
  `:615, :694-697`).
- **Blur inside a member (CODE).** Not measured. `BLUR_WIDTH_PX = 1.7` is a constant
  (`ps-cmd:673-677`). A grep of `measured` for blur, sharp, energy, anisotrop, smear and psf
  finds nothing.
- **Canonical assembly (CODE).** Each site takes each colour from the member whose shifted
  photosite has it; green is the plain mean of two samples; each member is divided by its
  measured gain (`align_cmd.rs:4484-4519`); a first-order residual compensation follows
  (`ps-core:1070-1145`). No weights.
- **Measured assembly, N11 (CODE).** Default mode `refused`: only groups the gate refuses
  are rebuilt (`measured:61-123`). Kernel regression at measured positions (green sigma 0.7,
  degree 2; red and blue as colour differences, sigma 0.8, degree 1, `measured:511-523`;
  the module doc at `:15-16` still says green degree 1). An affine placement field per
  member on 4 x 3 tiles, kept when it improves rms by 0.02 px (`measured:261-424`).
  Robustness: per member, per 32 px tile, a chi of the member against the regression;
  weight `((RHO_HI - c/reference)/(RHO_HI - RHO_LO)).clamp(0,1)`, 3 x 3 minimum
  (`measured:919-1140, 1203-1257`). The loop is `for k in 1..chi.len()`, so **member 1 always
  has weight 1**. There is no sharpness term: a sharper and a blurrier member that agree
  with the regression are weighted alike. `mean_weight` and `refused_tiles` are printed only
  (`measured:1585-1592`).
- **Retakes (CODE).** A retaken plane uses its last complete group (`ps-cmd:163-176`); the
  superseded group stays on disk and is not read by the render.
- **Never used (CODE).** `PixelShiftInterval` (set at
  `crates/strehl-capture/src/backend.rs:72-75`); the per-member times in the journal. Nothing
  aggregates member residuals across groups.

### 3. Highlight fusion and the ladder

- **Hand-over (CODE).** A fixed smoothstep from 0.75 to 0.90 of the raw pin
  (`16383 - black`) on a window maximum (8 x 8 assembled, 12 x 12 demoted) of the brightest
  raw code over the four members, all colours (`HF:134-137, 1227-1318, 1388-1392,
  1963-1997`). Blend `x = x * keep + (k * v) * w` (`HF:3132-3141`); GPU twin at
  `crates/strehl-gpu/src/fold.wgsl:1622-1664`. The weight is not an inverse-variance weight.
- **Variance (CODE).** `fused_variance` evaluates both exposures' terms at the fused level,
  greens only, `0.25 (v1 + v2)` (`HF:1915-1928`); red and blue variance is not adjusted; the
  ladder's u16 rescale underestimates shot noise by its own comment (`HF:2905-2908`).
- **Exposure ratio (CODE).** Starts from the commanded shutter codes (`HF:354-359`); the
  measured ratio is the median over 8 x 8 cells of short/long where both are usable, at
  least 100 cells, split in halves (`HF:1753-1819`, `ratio:45-115`). Gates: within 0.25 EV
  of the commanded ratio, halves within 1 %, hand-over continuity 1 +- 0.03, the last
  relaxed for a borrowed companion (`HF:1687-1731`). A per-colour ratio is computed and
  ignored (`ratio:91-115`, `HF:1672-1674`). The ratio series is not modelled across planes
  and is persisted only under `STREHL_HIGHLIGHT_REPORT` (`HF:3598-3638`).
- **Registration of the short frames (CODE).** One global translation per companion:
  member 1 of the short group against member 1 of its anchor, capped at 0.6 of the pin and
  pre-scaled by `k`, `pixel_shift::register` (`HF:1569-1592`); structure above 0.8, else a
  fallback that accepts `se <= 0.15` and at most 0.5 photosite, else zero (`HF:1593-1622`);
  limit 2 px (`HF:2779-2785`). The companion is placed with its anchor's plane placement
  plus half that shift (`HF:2786-2789`). Assumed: no scale, rotation or field between the
  two exposures. A borrowed companion (a plane with no short group of its own) uses the
  neighbour's group with no correction for the focus difference (`HF:2637-2652,
  2753-2762`). Pairing is by plane number; neither focus target nor time is checked
  (`HF:337-352`).
- **Ladder (CODE).** Rungs are chained, each against the previous rung's member 1, and the
  ladder ends at the first rung that fails (`HF:891-1146`).
- **Other uses of the short frames (CODE).** None. They are blended before luma, so they
  reach the election, the depth record and the variance (`merge_cmd.rs:7939-7954,
  8837-8863`). They do not feed the alignment glint mask (`infocus:775-780`), the
  restoration guard (`restore-cli:1653-1656`), flux, the noise check, a point-spread
  estimate or the base group's registration. No mask of replaced or still-pinned sites
  reaches the output (`HF:3137-3158`); the ceiling is one image-wide factor
  (`HF:3808-3820`).

### 4. Optical restoration

- **Model (CODE).** `H = MTF_diffraction(f / fc) * sinc(fx) * sinc(fy) * M(f)`: a circular
  aperture at a fitted cutoff, the photosite, and a blend transfer
  `M = sqrt(S_out / S_ref)`. "Nothing else is modelled"; the file states the consequence:
  an omitted blur biases the cutoff low and over-restores, by up to 0.15 cycles/px on
  planted spectra (`restore-core:1-45`). Filter `G = max(T S/(S+N), H) / H`
  (`restore-core:34-38, 679-686`).
- **What the cutoff fit fits (CODE).** One parameter, green's cutoff, searched from 0.40 to
  0.90 in steps of 0.004; red and blue are tied to it by nominal wavelengths 0.600, 0.535,
  0.465 um; each channel also gets its own amplitude and its own slope `alpha` (0 to 4.0);
  the data are cube-root radial spectra over 0.20 to 0.49 cycles/px
  (`restore-core:387-443`). Ceiling 0.88 (`restore-cli:131, 1903`). The signal is the
  cross-spectrum of odd and even half-stacks; the reference is the two single frames nearest
  each tile's focus (`restore-core:17-19, 221-259`). Per-channel fits and model-free cutoffs
  are logged only (`restore-cli:1495-1507, 1611-1617`).
- **Field and depth (CODE).** Invariant. Up to 200 tiles of 128 plane px are pooled into one
  radial spectrum (`restore-core:262-326`, `restore-cli:161-165, 745-793`); one kernel per
  channel, one linear convolution (`restore-cli:1667-1695`, `restore-core:1010-1100`).
- **Kernel (CODE).** Radius 4 to 32, applied in a square-root domain
  `sqrt(v + 25 DN * scale)` (`restore-cli:34-36, 148, 1668-1670`); target a Gaussian, gain
  cap 8, taper from 0.85 of the cutoff (`restore-core:688-738`); Detail budgets chosen on
  green only (`restore-cli:66-82, 1562-1573`). The spectra are measured on linear data
  (`restore-cli:1173-1230`). INFERRED: fit and filter are in different domains.
- **Lens assumptions (CODE).** Diffraction-limited, rotationally symmetric, no aberration,
  no low-pass filter or cover glass term, no converter term, no motion term.
- **Measured point spread (CODE).** None on any default path.
  `crates/strehl-core/src/restore.rs` is the gather-kernel Wiener (opt-in). The effective
  f-number 13.1 is a constant (`crates/strehl-cli/src/guide-tone.rs:2086-2114`).
- **Stored cutoffs (CODE).** Keyed by model, LensType3, f-number and system model, seeds
  0.740, 0.768, 0.776 and 0.588 at closest focus, nearest within 16,000 focus units of the
  stack's median planned focus (`cutoffs:38-95, 160-247`).
- **Depth widths (CODE).** The depth guide measures a through-focus width per band (median
  over tiles) and prints it (`crates/strehl-cli/src/merge_cmd/depth-guide.rs:326-388,
  930-952`).
- **Glints (CODE).** `STREHL_RESTORE_GLINTS=carry` by default (`restore-cli:183-234`).

### 5. Lens-specific calibration, and what is fitted per stack

- **In profiles (CODE).**
  - Lateral colour: one radial scale per channel, A7CR with LensType3 33094: red -464.6 ppm,
    blue +205.6 ppm, about the plane centre; a recorded translation is zeroed on use; keyed
    by body and lens, deliberately not by f-number or focus
    (`optics.rs:262-279, 559-598, 899-961`). Composed into the gather
    (`optics.rs:358-399`).
  - Colour-component shares and own-band scales (-865 / +285 ppm), default off
    (`optics.rs:632-647`).
  - Diffraction cutoff seeds (section 4).
  - Noise: gain 0.4040 DN/e- at ISO 100, read noise low and high, second base ISO 400; gain
    assumed proportional to ISO (UNVERIFIED in the file); one set of coefficients for all
    four planes; no PRNU (`profile.rs:120-270, 309-319, 407-434`). Unknown bodies get unity
    gain (`profile.rs:450-466`).
- **Not in any profile (CODE, by grep).** Vignetting or a flat field, distortion, field
  curvature, astigmatism, axial colour, pupil position, a breathing law, focus units to
  micrometres. The manifest labels focus units `normalized-uint16-not-metric`
  (`crates/strehl-capture/src/journal.rs:66-75`).
- **Fitted per stack at run time (CODE).** Plane placements (section 1). Lateral-colour
  refinement, on by default with demosaic: one translation and one scale per channel from a
  preview merge of every Nth frame, 256 px tiles, bounded at 1000 ppm and 1.5 px; per-tile
  shifts are dropped (`merge_cmd.rs:9932-9973, 10020-10037`,
  `crates/strehl-core/src/ca-refine.rs:42-124, 651-731`). The restoration's cutoff,
  per-channel slopes and blend transfer (section 4). The depth map. Per pair: the exposure
  ratio and one companion shift (section 3). Per group: member fits and fields (section 2).
  At calibration: a magnification rate per focus unit, `plan.subject.rate_ppm`
  (`crates/strehl-core/src/subject-evidence.rs:136-154, 320, 351`).
- **Default off (CODE).** Axial colour (refused with assembly, the GPU fold and colour
  carry, `crates/strehl-cli/src/merge_cmd/axial-colour.rs:79-81, 1057-1065`); the self-built
  flat (`crates/strehl-cli/src/self-flat.rs:54-57`; its A7CR prior of 0.30 to 0.40 % at
  `:89-95` contradicts `profile.rs:412`, which says PRNU is not measured on this body);
  frame refinement.

### 6. `survey`, `focus-step`, `follow`

- **`survey` (CODE).** Reads member 1 of calibration planes with target and shutter
  (`survey-cmd.rs:204-283`). Writes histograms, an exposure ratio (halves dropped,
  `:684-734`), a glint census and ladder advice (`:1182-1527`), a focus-step width, a
  magnification rate and maps with per-tile peak focus (`:1705-1726`,
  `depth-contrast.rs:136-227`). Focus energy is a 4-neighbour Laplacian on one green plane
  (`:1535-1571`); width is the half-height span above a 10th-percentile floor, peak at least
  6 times the floor (`:1580-1606`); step = width / 7, edge = width / 3.6 (`:1635-1669`).
  Noise is injected, not measured (`:2047`).
- **`survey` does not measure.** Shift or sway between frames, lamp level against time,
  per-channel focus, the spread of light around glints, a plane count; per-position levels
  and glint maps are reduced to maxima (`:2106-2140`).
- **`focus-step` (CODE).** Tiles of 32 green samples, planes ordered by target; per tile a
  peak position and a width (`focus-step-cmd.rs:277-283`); output is the median width with
  p10 and p90, in focus units, green only (`:80-112, 356-369`). The per-tile peak position
  is used for subject mapping (`:302-311`) and then dropped; curves are never written.
- **`follow` (CODE).** Per group: integer offsets, structure, gains, witness pair shift and
  mean `z^2`, verdict, reason, retake decision, pinned-site count, processing seconds
  (`follow-cmd.rs:190-274`); retake commands to the host (`:535-541`); live ladder pairs
  into the edge journal. Its header still says live pair measurement is not built
  (`:18-20`).
- **`follow` does not measure.** Capture time, flux per plane, drift rate, whether the lens
  step happened (it holds the pair scales that would say), sub-pixel member residuals in
  its own line (they are in the group journal).
- **What the capture journal holds and the engine never reads (CODE, JOURNAL).** `unix_ms`
  on every event; `focus_complete.response` with `before`, `requested`, `readback`,
  `settle_ms`, `seconds`; per member a `seconds` stamp and a `progress` list of the camera's
  state at about 5 ms resolution; `camera_seconds` per group. `readback` is written as the
  commanded target on the pre-move path (`crates/strehl-capture/src/ptp.rs:1094`), and on
  the scarab it equals `requested` on 182 of 182 moves. No temperature and no light state
  are journalled.

### 7. RAW decode

- **Levels (CODE).** One black and one white per frame: the first entry of the decoder's
  black list and of its white list (`raw-lib:714-720`); `Levels {black, white}`
  (`crates/strehl-core/src/noise.rs:66-73`). Per-channel entries are dropped. A stack must
  share one pair (`merge_cmd.rs:6992-7000`). A7CR: black 512, white 15360 by a doc comment
  (`profile.rs:387-389`); the pin is 16383.
- **Zero clamps (CODE).** Green luma clamps each sample at zero after black subtraction
  (`crates/strehl-core/src/plane.rs:90-91, 135-136`). The four-shot gather does not
  (`align_cmd.rs:4031, 4513-4514`). The carried channels are rounded to u16 and then clamped
  (`align_cmd.rs:4895-4896`). A signed route exists behind a non-default feature
  (`crates/strehl-cli/Cargo.toml:61-62`).
- **Rows and columns (CODE, by grep).** No per-row or per-column offset, no banding or
  fixed-pattern correction, no use of masked pixels; the active area excludes them
  (`raw-lib:684-712`; A7CR 9504 x 6336 at (32, 20) of 9600 x 6376). A sensor-coordinate
  defect map exists and is off by default.
- **Compression (CODE).** Uncompressed strips (what the A7CR tether writes) are read as
  little-endian u16 (`raw-lib:606-626`); Sony lossless tiles by the project's own decoder;
  anything else by the linked decoder.
- **Embedded metadata (CODE).** `Frame` carries ISO, white balance and colour matrices
  (`raw-lib:124-177, 661-665`). Lens identity (model, LensType3, f-number) is read off the
  decode path (`crates/strehl-raw/src/identity.rs:92-131`) and selects the colour profile
  and the cutoff key. Not read by any engine path: capture time, exposure time (fusion uses
  the journal's commanded code), temperature, shutter type, stabiliser state. The two Sony
  maker-note readers (focus grid; shading, colour and distortion tables, four header black
  values) accept only the ILCE-7CM2 and return Unsupported on the A7CR
  (`crates/strehl-raw/src/sony-optical.rs:325-330`, `sony-focus.rs:148-150`).

### Facts read from the scarab journal (JOURNAL)

Read on 2026-12-05 with a throwaway inline script; nothing written.

- 182 planes at 7 focus units a plane, 2941 s from first to last base group; median 17.4 s
  between planes. 281 groups: 190 base (2.5 s, code `25 << 16 | 10`) and 91 highlight
  (1/30 s), commanded ratio 75.
- Base members arrive 3.0 s apart (group 13.1 s); highlight members about 0.7 s apart
  (group 4.0 s).
- 8 planes were retaken (ordinals 15, 19, 39, 72, 89, 116, 134, 139, counted from 0): four
  for a whole-photosite slip, four for local disagreement of 0.51 to 0.82 px. Each retake
  is **deferred**: plane 15 was taken at 262 s and refused, plane 16 at 275 s, then the lens
  went back (approach from below, 19452 then 19580) and plane 15 was retaken at 296 s. The
  two groups of a retaken plane are 21 to 34 s apart.
- The next plane's focus move is issued when the fourth image is buffered (12.10 s into a
  base group; the fourth exposure starts near 9.1 s), so the lens does not move during an
  exposure. Checked because it would have been a blur source; it is not.
- The record's badly placed "frame 14" is not a retaken plane under either numbering
  (ordinals 13 and 14 were taken once). My guess that it was a retake is refuted.

## Part B. Opportunities not in the earlier documents

Ids A1 to A22. "Extends" names the nearest earlier item. Effort S / M / L. None of these is
measured; each has a test with an input that should make it fail. Nothing here proposes
baking scale drift or its centre into a profile: where a lens property appears, it is
fitted per stack and used across stacks only as a check.

One thing is already under way and I do not claim it: `rig/twins.py` in this folder
photographs ten positions in repeated passes to separate time from focus position. A1 to A4
say what the engine has that could consume that result, and what every existing capture
already holds without a new exposure.

### Alignment

#### A1. Capture time in the placement model (extends Q10, N3)

- **What.** Give the in-focus solve the time of each plane. Model translation as a part
  smooth in time (drift) plus a part tied to scale (A3), in place of "smooth in focus
  position". Read `unix_ms` beside `target` where positions are read.
- **Evidence.** Priors are second differences in normalised focus position, with no robust
  weight (`infocus:1467-1485, 1768-1800`). `unix_ms` is on every event and has no reader
  (Part A.1). Retakes are deferred (JOURNAL), so a retaken plane sits 21 to 34 s out of time
  order against a 17.4 s cadence while its position is in order. Q10 said focus positions
  "handle retakes": they handle spacing; they do not handle time.
- **Why.** Drift is on record at 1 to 6 px a stack (RECORD, N3) and at 1.2 px in 4 minutes
  on the slide (RECORD, the 2026-11-25 slide analysis; units as stated there). Over the 35 s
  a deferred retake sits out of order, that is a kink between about 0.01 px (1 px over a
  49 minute stack) and 0.2 px (the slide's rate) in a track the prior holds to 0.03 px per
  step, and the prior has no outlier weight. ARGUED. More important, time
  is what makes A3 solvable.
- **Test.** With `STREHL_ALIGN_INFOCUS_REPORT` on the scarab, compare the second difference
  of the solved `tx, ty` at the 8 retaken planes with the other 174. Placebo: 8 planes drawn
  at random, 1000 draws. If the retaken planes do not stand out of the placebo
  distribution, drift across one cadence slot is below the solve's noise and the model
  change is not worth building (the journal read still is, for A2 to A4).
- **Effort / confidence.** S for the test, M for the model. Medium that the kink exists;
  low that it shows in a picture on its own.

#### A2. Superseded retake groups are free twin pairs (extends N3)

- **What.** Register each superseded group against the group that replaced it. Same focus
  target, so the same blur everywhere; 21 to 34 s apart; the lens went away and came back
  from below in between. Three numbers per pair: the shift (drift rate), the scale (focus
  repeatability, in focus units through the stack's own ppm per unit), and the tile scatter
  (the estimator's noise floor on this subject with no defocus difference).
- **Evidence.** The render reads only the last complete group (`ps-cmd:163-176`). The
  scarab has 8 such pairs (JOURNAL); the 2026-11-28 wing has 63 (RECORD). A refused group
  usually has one bad member; member 1 of each is enough.
- **Why.** It is the only place a stack holds two frames with identical blur, which is what
  the alignment estimator's error needs for a truth. It measures focus repeatability, which
  nothing else does: `readback` is the commanded number (Part A.6). And it gives a drift
  rate for every capture ever taken with error correction on.
- **Test.** Run the estimator of this folder's `analysis/twin-register.py` on member 1 of
  the 8 scarab pairs.
  Controls: its planted similarity must read back (already in the script); the pair's
  fitted scale must scatter about zero if the lens returns to the same place, and a scale
  offset common to all pairs is backlash (the approach is always from below, so expect
  none; a non-zero common offset falsifies "approach from below removes backlash"). If the
  shift per second differs between pairs by more than its error, drift is not a smooth
  function of time and A1's model is wrong.
- **Effort / confidence.** S. High that it measures; medium that it changes a default.

#### A3. Centre of magnification against drift: one closing group makes it identifiable (extends N3, GC3)

- **What.** A lens that refocuses scales the image about a fixed point `c` that need not be
  the frame centre. The solve writes placements about the frame centre, so its translation
  is `b_k = (1 - a_k) c + d(t_k)`: a lens term plus drift `d`. In a monotone sweep at a
  constant cadence `a_k` and `t_k` are both linear in `k`, so `c` and a constant drift
  velocity are the same column. Take the first plane again at the end of every stack (one
  group, 13 s): same position, the whole stack's time apart. It gives `d(T)` directly, and
  with A2's pairs along the way `c` falls out as two numbers per stack.
- **Evidence.** Similarity about the plane centre (`align.rs:13-19`); translation is a free
  track (`infocus:1790-1799`). Scale changes by about 1.5 % over the scarab (182 planes at
  79 to 92 ppm, RECORD), so a `c` 100 plane px off centre is 1.5 px of translation: the same
  size as the drift on record. GA5's sweep script already takes "the first position again"
  (RECORD); the stack itself does not.
- **Why.** With `c` and `d(t)` known, translation stops being a free track: every plane's
  shift is predicted from its scale and its time, which is the strong constraint a dark,
  glinting stack lacks (the ordinary map drifted 23 plane px on the scarab, RECORD). It also
  says where a borrowed highlight group or a guide frame taken at another time belongs.
  `c` is fitted per stack; whether it repeats across stacks is a check, not a profile entry.
- **Test.** On the twin passes: fit `c` from one pass (no drift inside a 46 s pass to
  first order), predict the translation of another pass's frames from their scales, and
  compare with the measured translations after removing that pass's mean shift. Fails if the
  predicted and measured translation differ by more than the tile scatter, or if `c` from
  the first half of the positions does not predict the second half (then translation is not
  `(1 - a) c` and something else, a tilt of the focusing group for instance, is moving the
  image).
- **Effort / confidence.** S for the test, S for the closing group in the capture plan, M
  for the solve. Medium.

#### A4. The fitted scale track is the only focus encoder (extends GA5, S4)

- **What.** Treat each plane's solved log-scale increment as a measurement of the focus
  step that was actually taken, and check it: against the commanded step during `follow`
  (a step of zero or of twice the size is a lens fault, today invisible), and against a
  repeatable scale-against-position curve once the twin passes give one.
- **Evidence.** `readback` is the target (`ptp.rs:1094`; 182 of 182 on the scarab,
  JOURNAL) and the engine never reads it. `follow` measures ladder pairs live
  (`align_cmd.rs:808-904`). The corrected solve's scale rate "climbs from 27 to 91 ppm per
  plane and falls to 42" at a constant commanded 7 units (RECORD, GA5): either estimator
  residue or steps that are not equal in the object.
- **Why.** If the steps are unequal, the plane spacing the depth map, `focus-step`'s width
  (in planes) and the surface prior assume is wrong by up to a factor of three along the
  stack, and the overlap of depth of field varies with it. At about 12 ppm per focus unit
  (RECORD: 79 to 92 ppm over 7 units) a per-plane scale good to 5 ppm resolves half a unit.
- **Test.** Twin passes: does scale against position repeat between passes within the tile
  scatter? Yes: the curve is a lens property for this session and the stack's increments
  can be compared with it; plane-wise departures are step errors. No: the scale estimate
  itself is not repeatable and this item ends. Control: twin frames at one position read
  zero scale; the planted +150 ppm reads back.
- **Effort / confidence.** S given the twin data; M for a live check in `follow`. Medium.

#### A5. The in-focus masks are built from the map being replaced (extends GA)

- **What.** After the in-focus solve, rebuild the masks with the new placements and solve
  once more; accept the second pass by the same census.
- **Evidence.** `in_focus_masks` is called with the ordinary map's placements
  (`infocus:2134`), which decide where each plane's energy lands when the through-focus
  maximum is taken (`infocus:820-836`). The surveys are dropped next (`infocus:2140`). Tile
  starts also come from the ordinary map and a tile that moves 4 px from its start is
  discarded (`infocus:1404-1409`).
- **Why.** Where the ordinary map is wrong by more than a cell (8 px; it was wrong by 23 on
  the scarab), a cell's "best through focus" mixes neighbouring cells, the mask moves, and
  the tiles that survive are the ones the old map already placed well. The census then
  compares old and new on tiles the old map chose.
- **Test.** Corrupt the starting map with a planted smooth 20 px drift and re-run: the
  solution must not move by more than 0.02 px if the masks are robust to the start. Then
  the second pass on the scarab and the wing: if under 1 % of kept tiles change and the
  census is equal, drop the item.
- **Effort / confidence.** S to M (the surveys are already journalled during `follow`).
  Medium-low.

#### A6. Frame j's mask and glint weight are read at frame i's coordinates

- **What.** In `measure_tile_with` sample frame j's in-focus mask and glint weight at the
  shifted position, as its band already is.
- **Evidence.** `mask_a[cr*sw+cc] && mask_b[cr*sw+cc]` and
  `a.weight_at(x, y, w).min(b.weight_at(x, y, w))` use one coordinate for both frames
  (`infocus:1237-1243`); each mask lives in its own plane's coordinates
  (`infocus:838-862`); the band of j is sampled at `(dx, dy)` (`infocus:1263`).
- **Why.** The glint mask is dilated 6 px. At span 32 the scale difference is about
  2700 ppm, 7.7 px at the corner of a 4752 x 3168 plane, so beyond about three quarters of
  the half-diagonal a glint of frame j falls outside its own mask. Corners and long spans
  only; the Huber weight may already absorb it.
- **Test.** Count tiles whose solution moves more than 0.05 px with the weight sampled at
  the shifted position; they must be at large radius and long span, and on a stack without
  glints the count must be zero.
- **Effort / confidence.** S. High that the indexing is as read; low that it matters.

#### A7. Explain kappa: the tile residual field (extends Q12)

- **What.** Keep the in-focus tile rows by default (they are small) and decompose the
  residuals. One global `kappa` hides the question it raises: the formal variance is about
  50 times too small on the scarab (RECORD), so residuals are about 7 times the measurement
  noise and are therefore structure, not noise.
- **Evidence.** Rows carry position, shift, normal matrix, residual and cover
  (`infocus:992-1013`) and are written only under a switch (`infocus:2427-2429`). `kappa`
  is one number from span 1 (`infocus:2259-2288`). The in-focus map's provenance has no
  error figure (`align_cmd.rs:2919-2941`).
- **Why.** Each candidate has its own signature and its own remedy. A term growing as
  radius cubed times span is distortion changing with focus. A term proportional to span
  alone at fixed radius is the wrong centre (A3). A term that follows time, not span, is
  drift or a moving part of the specimen. A term tied to glint cover is the estimator.
  Since in-focus tiles all sit at the focused distance, parallax should be absent; if a
  depth-correlated term appears anyway, the masks are admitting out-of-focus tiles (A5).
- **Test.** Regress the kept residuals on those four regressors. Placebo: shuffle tile
  positions within a pair; every coefficient must fall to zero. If no regressor explains
  more than the placebo, the excess is local (subject motion) and a per-tile variance, not
  a model, is the answer.
- **Effort / confidence.** S for the look. Medium.

### Four-shot

#### A8. Sway blur inside a member, from the two exposure tiers (new)

- **What.** Use the highlight group as a strobe. Its members are 1/30 s exposures about
  0.7 s apart: frozen samples of where the specimen is. Base members are 2.5 s averages
  3.0 s apart: the fast part of the sway is averaged out of their positions and into their
  blur. Per axis, the variance of short-member displacements minus that of base-member
  displacements, less each fit's `se^2`, estimates the variance of the motion inside a base
  exposure. That is a blur width in px, per axis, per stack, from data already measured.
- **Evidence.** Member fits exist for both tiers (`ps-core:233-252`); residuals are
  journalled, `se` is not (`ps-cmd:856-874, 357-401`); member times are in the journal and
  unread (JOURNAL). Nothing aggregates fits across groups (Part A.2). No blur measure
  exists (`ps-cmd:673-677`).
- **Why.** Member agreement of 0.06 to 0.16 px (RECORD) is taken as stillness, but a
  2.6 Hz sway (RECORD) completes six cycles inside a 2.5 s member and leaves its mean
  position almost unmoved. This would also account for an open observation: live view, a
  short exposure, "reads vertical motion twice the RAWs" (RECORD, H6). ARGUED. The retake
  gate, the restoration model (A15) and the case for flash (R1) all want this number, and
  the vertical-to-horizontal detail ratio is the only reading of it today.
- **Test.** Flat control first: on the calibration slide stack, which is nearly still
  (RECORD), the excess variance must be zero within error on both axes. On a closest-focus
  stack it must be positive and larger vertically, and
  `exp(-2 pi^2 (sy^2 - sx^2) f^2)` computed from it must match the measured
  vertical-to-horizontal detail ratio with no free parameter. If the short members' `se` is
  too large to resolve 0.1 px (dark subjects), say so and stop.
- **Effort / confidence.** S (journal `se` and time; a script). Medium.

#### A9. Member sharpness is never compared, and the reference member is exempt (extends N11, N12)

- **What.** (a) Measure each member's relative transfer against the group: same scene, same
  focus, same exposure, so the ratio of band energies after registration is blur and
  nothing else; keep it per axis. (b) In measured assembly, let member 1 be down-weighted
  like the others, and weight by sharpness as well as by agreement. (c) In canonical
  assembly, at least report the least sharp member.
- **Evidence.** `structure = min(lx, ly)` discards the per-axis attenuation
  (`ps-core:525-538`). Weights are chi only and start at `k = 1` (`measured:1203-1237`).
  Canonical assembly has no weights (`align_cmd.rs:4484-4519`). N11's text promised a gate
  "about blur inside a member"; as built there is none.
- **Why.** If member 1 is the smeared one, every other member is judged against it and it
  keeps full weight. In canonical assembly one blurred member blurs one colour at one site
  parity and half of green at alternate sites: a two-pixel pattern and a colour-dependent
  softness. The December bisect of the mesh (GR3) could take "which member" as an arm.
- **Test.** On 20 base groups compute the four members' finest-band energy in in-focus
  tiles after registration. Control: with two members' labels swapped the ranking must
  swap; on the slide stack all four must agree within noise. If the spread between members
  is under 2 % on a closest-focus stack, drop the item.
- **Effort / confidence.** S to measure, M to weight. Medium.

#### A10. Pool member fits across the stack: the shift pattern's fixed part

- **What.** Average each member's sub-pixel residual and affine field over all groups of a
  stack. What survives the average is the sensor-shift mechanism's own error (a step that
  is not exactly one photosite, a small roll between positions): a per-body constant.
  Subtract it before judging a group, and use it as the prior for a highlight group's
  field, which today is fitted from noise.
- **Evidence.** Fields are fitted per group and per member and kept or dropped one group at
  a time (`measured:261-424`). The ladder record reads base fields at 0.23 px median
  corner and highlight fields at 0.96 and 1.78 px, "read from noise" (RECORD).
- **Why.** 182 groups average a 0.01 px per-fit error to under 0.001 px. A fixed part
  inflates every group's residual toward the 0.2 px and 0.51 px gates; removing it leaves
  the sway alone to be judged. A pooled field is a far better guess for a short group than
  zero or its own noisy fit.
- **Test.** Split-half: the per-member mean from odd planes must agree with even planes
  within its standard error. Placebo: shuffle member labels inside each group; the mean
  must vanish. If the pooled mean is under 0.01 px and the pooled field under 0.05 px at
  the corner, there is no fixed part and the item ends.
- **Effort / confidence.** S. Medium-low on size; high that the test is decisive.

#### A11. The witness keeps z^2 and drops the signed green difference (extends Q34, Q21)

- **What.** Accumulate the mean of `d = ga - gb` (in sigma) per tile beside `d^2`.
- **Evidence.** `ps-core:685-699`.
- **Why.** A non-zero mean is systematic: a flux change between the two members that supply
  green at a site, or a response difference between the two green photosites. Either
  inflates `z^2` and pushes a clean group toward refusal, and the second one survives in
  every demoted plane as a maze pattern because there green is not a mean of both sites.
  Separating them is free: one follows the member, the other the photosite.
- **Test.** Offline on 20 groups, by site parity class. Control: a planted 1 % gain on one
  member must appear in the member term and not in the photosite term.
- **Effort / confidence.** S. Low-medium.

### Highlights

#### A12. The per-colour exposure ratio is computed and dropped

- **What.** Journal the three per-colour ratios per pair and test them for agreement; use a
  per-colour ratio in the blend only if they differ for a known reason.
- **Evidence.** `ratio:91-115` computes them; `HF:1672-1674` ignores them.
- **Why.** The three colours see the same shutter and the same lamp, so the ratios must
  agree. A difference is a level problem: a black offset `e` changes a ratio by about
  `e (1/S_short - 1/S_long)`, which differs by colour because the levels do; or the long
  exposure bends near the top of its range. Either puts a hue step exactly on the hand-over
  ring. It is also the only place the pipeline can check linearity and black level against
  each other without a dark frame.
- **Test.** Tabulate over the scarab's 91 pairs. Control: plant +2 DN on the short frame's
  red and the red ratio must move by the predicted amount. If the three medians agree
  within their split-half scatter, drop the item and keep the journal field.
- **Effort / confidence.** S. Low-medium.

#### A13. The ratio series is a lamp and shutter record, kept nowhere (extends N17, Q21)

- **What.** Keep `k`, the registration gain and its `se` for every pair by default, with
  the pair's times. Model `k(t)` as shutter error (a constant) times lamp level (smooth in
  time); use the smooth curve as the fallback when a pair's fit is refused, and as the
  per-plane flux gain Q21 asked for on the planes that have a short group.
- **Evidence.** Each pair is fitted alone; refused means base alone (`HF:2219-2221`); the
  series is persisted only under a switch (`HF:3598-3638`); register's `structure`, `se`
  and `gain` are dropped unless the fallback fires (`HF:1602-1627`).
- **Why.** The scarab's commanded ratio is 75 and one plane measured 80.3 (RECORD): 7 %
  from the nominal, in line with N17. A refused pair today falls back to nothing.
- **Test.** Leave one pair out, predict its ratio from the smooth curve, compare with its
  own fit: error must be under the 1 % halves gate. Placebo: shuffled times must predict
  worse; if they do not, the series is a constant and a per-body table (N17) is enough.
- **Effort / confidence.** S. Medium.

#### A14. The exposure pair measures how far light spreads from a glint (new)

- **What.** With short and long exposures of the same plane, the scene's bright sources are
  known in absolute terms (short) and the faint light around them is measured well (long).
  Fit a glare spread function: the ground's level against the short-exposure light
  convolved with a broad, slowly falling kernel. Subtract the predicted veil from the base
  exposure, or at least replace the constant ground pedestal by it.
- **Evidence.** Short frames are used only to replace pinned values (Part A.3). The tone
  step measures a per-channel pedestal on the ground, 0.00008, 0.00054 and 0.00097 on the
  scarab, and subtracts a constant (RECORD, GT1). Nothing asks where it comes from.
- **Why.** Glints at 8 to 40 times full scale (RECORD) over a body whose median is around
  half a per cent of it: a spread of one part in 10^4 of a glint's light is as bright as
  the body. A constant pedestal is right on the ground and wrong inside the subject, where
  the veil is stronger near glints and lowers contrast. This is in-plane scatter in the
  lens, converter and sensor stack; it is not GS4's veil, which is the defocused disc of a
  glint focused in another plane and stops at the disc's edge.
- **Test.** No capture needed. On one plane where the main glints are in focus, regress
  ground samples outside the subject outline on the short-exposure image convolved with
  `r^-n` kernels, `n` from 2 to 3, at low resolution. Placebos: glint positions shuffled
  (coefficient must be zero); the base-only image as the source, where glints are pinned
  (fit must be worse). If the ground is flat with distance from the glints, the pedestal is
  lamp spill or a level offset (A20) and this item ends. A direct capture is in A17.
- **Effort / confidence.** S for the regression, M for a correction. Medium.

### Restoration and detail

#### A15. Split the cutoff fit by direction and by field before trusting one number (extends Q35, Q36)

- **What.** The spectra are two-dimensional before they are pooled. Fit the same model on
  a horizontal and a vertical wedge, and on centre and edge tiles, and report the four
  cutoffs. If direction matters, add a Gaussian motion term whose two widths come from A8,
  not from the fit.
- **Evidence.** All tiles go into one radial spectrum (`restore-core:262-326`). The model
  has no motion term and the file says what an omitted blur does: cutoff biased low,
  over-restoration (`restore-core:1-45`). The fit has one cutoff but a free slope and
  amplitude per channel over 0.20 to 0.49 cycles/px (`restore-core:391-443`), which can
  absorb an omitted term without the cutoff showing it.
- **Why.** The rig's largest measured loss is vertical fine detail at closest focus
  (RECORD). A radially pooled fit restores both directions with the mean: the horizontal is
  over-restored and the vertical under-restored, and the stored cutoff (0.588 at closest
  focus against 0.74 to 0.78 elsewhere) may be recording sway, not the lens. The rejected
  list holds "locally adaptive restoration (1 to 2 %)"; this is direction, and a
  measurement before any design.
- **Test.** Flat control first: on the slide stack the two wedges must give one cutoff
  within the fit's step. On a closest-focus stack, the wedge ratio must equal the
  prediction from A8 with nothing fitted. If the wedges agree everywhere, the present model
  is confirmed and Q35's stored cutoffs can be trusted as lens data.
- **Effort / confidence.** S for the split (analysis on existing tiles), M for a
  two-direction kernel on both folds. Medium.

#### A16. Spectra measured on linear data, filter applied on its square root (INFERRED)

- **What.** Check what the kernel does to a high-contrast edge.
- **Evidence.** `restore-cli:1173-1230` against `restore-cli:1668-1670`. Reader-located;
  not re-read.
- **Why.** For small contrast the two domains agree to first order. Across a 10:1 edge they
  do not: the same kernel sharpens the dark side more than the bright side in linear terms.
  Bristles on bright cuticle and the borders of carried glints are such edges.
- **Test.** Synthetic: a linear-domain edge blurred by the model's `H`, contrasts 2:1 and
  10:1, restored by the shipped kernel in the square-root domain; compare rise and
  overshoot on each side with the same edge restored in the linear domain. Under 2 %
  difference at 10:1 ends it.
- **Effort / confidence.** S. Low-medium.

#### A17. Point sources through focus: one small capture for six unknowns (extends Q35, Q38)

- **What.** A sparse field of small bright points on black, shot as a normal stack with a
  short group on every plane: a strip of glass-bead retroreflective tape or one ball
  bearing under the lamp, by hand, no driver. Each point gives, per channel and per field
  position, the point spread through focus.
- **What it yields.** The lens's real transfer in both directions (A15); its change across
  the field (whether one kernel per channel is right); per-channel best focus (axial
  colour, Q32) and centroid (lateral colour and whether it is linear in radius);
  astigmatism as the split between the two directions' best focus; field curvature as best
  focus against radius; with the short group, the glare skirt out to hundreds of px (A14);
  and the centre the image scales about (A3).
- **Evidence.** No measured point spread on any path (Part A.4). The two earlier attempts
  used lines and edges on another body: astigmatism NOT ROBUST for want of valid outer
  sectors, curvature NARROWED at +0.32 frame with a failed placebo (RECORD, M-PHASE0-ASTIG
  and M-PHASE0-CURV). A point has every orientation at once and a known shape.
- **Why.** Each of those six is assumed zero or nominal today (Part A.4, A.5), and each has
  one visible symptom on record (coloured rims, blue's low contrast, soft corners, the
  ground pedestal).
- **Test.** The transfer from the points must match the existing slanted-edge instrument on
  the slide in the edge's direction. Points at different field positions and equal defocus
  must agree if the lens is field-invariant; if they do, the present one-kernel design is
  confirmed, which is also a result. Failing input for the analysis: a planted asymmetric
  kernel on one synthetic point must be recovered.
- **Effort / confidence.** S to capture, M to analyse. High that it measures; medium that
  it changes a default.

#### A18. Is blue's low contrast (Q38) the axial offset (Q32)? (extends Q32, Q38)

- **What.** Red and blue are carried from the frame green elects, and they focus 2 to 3.5
  planes away from green (RECORD). Predict each channel's contrast at green's best plane
  from that channel's own through-focus curve and compare with the restoration's measured
  deficit (blue 0.78 to 0.87 of green where the model expects 1.04 to 1.20, RECORD). If
  they match, give the restoration a defocus term per channel from the measured offset in
  place of a free slope.
- **Evidence.** The model ties channels by nominal wavelength with a free `alpha` each
  (`restore-core:387-443`). Axial colour is refused on the four-shot path (Part A.5). The
  rejected list holds "per-channel focus offset by borrowing frames"; this borrows nothing.
- **Why.** A free slope fits the deficit but cannot say where it is larger (it grows with
  the offset in units of the local depth of field). A physical term would.
- **Test.** Needs per-channel through-focus curves (A21). The prediction must land within
  0.05 of the measured blue/green ratio on two stacks; otherwise axial colour is not the
  cause and Q38 needs another explanation.
- **Effort / confidence.** S once A21 exists. Medium.

### Colour and calibration

#### A19. Read Sony's own tables from one A7CR file (extends S3)

- **What.** The ARW's shading, lateral-colour (32 samples) and distortion tables and its
  four header black values are parsed for the A7C II and refused for the A7CR. Read them
  once from the owner's files and compare: is the maker's colour curve linear in radius
  like the engine's one-scale model; how large is distortion; is the shading table non-zero
  with this lens and converter (it was all zeros on the older setup, RECORD).
- **Evidence.** `sony-optical.rs:325-330`, `:396-429`. The engine's lateral colour is one
  scale per channel and its per-tile shifts are dropped (`ca-refine.rs:651-731`).
- **Why.** A curve that bends leaves a mid-field residual one scale cannot remove.
  Distortion that changes with magnification is the radius-cubed term of A7. A shading
  table is a flat field for the exposure-ratio cells and the noise model across the field.
  Tag numbers are facts; no GPL source needs opening.
- **Test.** Evaluate the table at the tile radii of one render and compare with that
  render's per-tile colour shifts (kept for the purpose). If the table's departure from a
  straight line is under 0.05 px at every radius, the linear model is confirmed.
- **Effort / confidence.** S. Medium.

#### A20. One black level, three different zero clamps (extends the Setup spec's Dark step)

- **What.** Find where the dark ground is rectified. Green luma clamps each sample at zero,
  the four-shot gather keeps negatives, the carried channels round to u16 and clamp.
- **Evidence.** `plane.rs:90-91`, `align_cmd.rs:4513-4514`, `align_cmd.rs:4895-4896`; one
  scalar black (`raw-lib:714-720`). An earlier single-shot experiment found a fully signed
  path better in shadow bias and worse in texture and kept the clamp (RECORD,
  `experiments/native-signed-black/results.md`).
- **Why.** A clamp at zero lifts a signal-free sample by 0.40 sigma (about 0.5 DN at this
  read noise, about 3e-5 of the range), and differently per channel and per path, so
  assembled, demoted and carried data sit on different floors. The owner wants a ground
  that is exactly black. The December record has an unexplained difference of 3e-5 absolute
  on 5.8 M dark-ground pixels between two arms: that is half a 14-bit code, the size of a
  clamp or a round-against-truncate difference. ARGUED; I did not trace those two arms.
- **Test.** Flat ROI first. Mean of a dark-ground patch per channel in a one-plane render,
  assembled and demoted, against the signed mean of the same photosites computed
  independently from the RAW. Prediction: clamped paths read about 0.40 sigma high, signed
  paths agree. Failing input: a patch 50 DN above black must show no difference between
  arms.
- **Effort / confidence.** S. Medium that the floors differ; low that it is visible after
  the ground matte.

### Measurement commands

#### A21. `focus-step` computes a per-tile peak map and drops it (extends S4, O2)

- **What.** Write the per-tile best-focus position, per channel, and per gradient direction
  if cheap. On the flat slide that map is tilt plus field curvature; the per-channel
  difference is axial colour across the field; the direction split is astigmatism.
- **Evidence.** `focus-step-cmd.rs:277-283` computes `(at, width)` per tile; `at` is used
  only for subject mapping (`:302-311`); green only; nothing written but a median and two
  percentiles (`:80-112`).
- **Why.** The Calibrate step already takes this sweep. Tilt of the stage against the
  sensor is a setup fault the owner can shim. Curvature bounds any depth product. The
  per-channel curves are what A18 needs. The step is 7 units against a width of 114
  (RECORD), dense enough for a peak fit.
- **Test.** Rotate the slide half a turn by hand and repeat: the tilt term must change
  sign and the lens term must not. If the lens term is under a quarter of a plane at the
  edge, curvature is negligible here and that is the answer.
- **Effort / confidence.** S for the map, M for channels and direction. Medium-high.

#### A22. One defocus number should tie band widths, glint discs and step advice (extends W4, GS1)

- **What.** Three places measure how fast blur grows with focus and never compare:
  `focus-step`'s half-height width (one number, content-dependent), the depth guide's
  per-band widths (3.5, 5.7, 9.0 frames on the scarab, printed), and the growth of a glint's
  disc from plane to plane in the short exposures (unmeasured, unclipped, the cleanest of
  the three). Geometry predicts width in planes proportional to one over (band frequency
  times disc growth per plane). Fit that one slope and report where the three disagree.
- **Evidence.** `focus-step-cmd.rs:356-369`; `depth-guide.rs:326-388, 930-952`; the half
  height of a Laplacian energy curve depends on the tile's texture scale
  (`survey-cmd.rs:1535-1606`).
- **Why.** The advised step (width / 7) inherits the bias of whatever texture the median
  tile has: fine scales read narrow, coarse ridges wide. A slope in px per focus unit is a
  property of the aperture and does not depend on the subject; it is also the number the
  surface prior's widths and any veil model need.
- **Test.** On the scarab: disc diameter against plane offset for ten isolated glints in
  the short frames gives the slope; it must predict the three printed band widths within
  20 %. If the band widths do not scale as one over frequency, the geometric model is wrong
  at this aperture (diffraction dominates) and the item ends.
- **Effort / confidence.** S to M. Low-medium.

## Looked at and not proposed

- **Lucas-Kanade attenuation bias in the in-focus estimator.** The estimator iterates to a
  fixed point with symmetric gradients (`infocus:1262-1320`); to first order the noise in
  gradient and residual is uncorrelated there, so the classic one-step shrinkage does not
  apply. ARGUED from the code, not measured.
- **Lateral colour as a function of focus inside one stack.** A 1.5 % magnification change
  on a 465 ppm scale is about 7 ppm, 0.02 px at the corner. ARGUED negligible.
- **A stored breathing prior.** Retracted in the decision record (a direct per-frame fit
  beat every low-order model) and barred by the working contract. A3 and A4 fit per stack.
- **Speculars as images at another depth.** GS4 (glint tracks) and Q20 (brightest in the
  short group) hold the uses I found. A14, A17 and A22 use glints as point sources only.
- **Borrowed highlight companions.** The focus difference is uncorrected (Part A.3), and
  GC1 already asks the ladder lane to weigh a short group on every plane.
- **The witness's photon-transfer fit as a runtime noise check.** Already S1.
- **The lens moving during the fourth exposure, and "frame 14 was a retake".** Both
  checked against the journal and refuted (Part A, journal facts).
