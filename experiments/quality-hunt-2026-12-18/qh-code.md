# Quality hunt 2026-12-18, lane qh-code: static analysis of every stage that touches a pixel

**Status:** DRAFT (lane in progress).

Branch `impl/qh-code` (from main a9f1e46c7). Worktree `C:\strehl-scratch\impl\wt\qh-code`.
Scratch `C:\strehl-scratch\impl\qh-code\`. Evidence in [qh-code/](qh-code/). Paths below are under
`crates/` unless they say otherwise. Line numbers are those of a9f1e46c7.

## 1. The order of operations, as the code performs it

How this map was made: the owner's path (desktop render of an A7CR four-shot capture, then Develop and
the Web or HDR export preset) was traced from the code by three read-only tracing passes (engine CPU, GPU
fold, develop and export) and by reading the stages myself; every line cited in the entries was opened
and checked. The owner's settings were read from copies of `develop-presets.json` and
`export-presets.json`: Web = AVIF, Rec.2020, HDR, quality 100, speed 0, resize to a 2546 px long edge
(Mitchell), sharpen 0.5 / 0.8 px / 0.016; HDR = the same at full size, speed 2, no sharpening.

Two premises the map rests on:

- The bare CLI does not assemble four-shot groups: `STREHL_PIXEL_SHIFT` is `off` unless set
  (`strehl-cli/src/pixel-shift-cmd.rs:782-807`). The desktop sets `remosaic`, and only then are colour
  carry (`merge_cmd/colour-carry.rs:179`) and optical restoration (`merge_cmd/optical-restore.rs:1278`)
  on by default. The desktop's environment is the one in
  `experiments/frontier-impl-2026-12-10/accept/render.py`.
- The GPU fold is the default (`STREHL_GPU_FOLD=auto`); none of the defaults checked forces the CPU fold
  or CPU preparation (`merge_cmd.rs:5780-5827`, `pyramid.rs:3055-3087`, `merge_cmd.rs:6998-7047`).

### 1.1 Engine, CPU preparation and CPU fold (four-shot, carry, restoration, ladder)

1. Decode: `strehl-raw/src/lib.rs:423`, u16 kept as decoded; one scalar black,
   `blacklevel.levels[0]` (`:714-719`). Nothing subtracted.
2. Once per render: groups, injected noise model (`merge_cmd.rs:10090`), lateral-colour preview pass
   (writes nothing, `:9946-9955`), alignment. Cover mode Scale folds the cover scale into each frame's
   placement (`align_cmd.rs:3077-3086`): one matrix, one resample.
3. Per frame (`prepare_frame_into`, `merge_cmd.rs:8143`; load `:8804`; decode `:8842`; highlight plan
   `:8981`), then `warp_frame_in_place` (`:9047`) -> `warp_fullres_banded` (`align_cmd.rs:4383`):
   1. four-shot group: `measured_rows` `(raw - black) * flat * (1/gain_j) * wb`, green the mean of two
      members, no clamp (`align_cmd.rs:4567-4570`); first-order residual compensation from the channel's
      own central difference (`pixel-shift.rs:1215-1252`). A demoted single shot: mosaic
      `(raw - black) * wb`, no clamp (`align_cmd.rs:4776`), then Malvar (`:4814`).
   2. ladder (shorter highlight rungs): rung samples Catmull-Rom interpolated onto the longest rung's
      member grid at the measured rung shift and stored back as u16 (`highlight-fusion.rs:1456-1489`,
      `:1973`); the gather below then resamples them again (entry qh-code-04).
   3. one Catmull-Rom pull per site with `OpticalProfile::compose(ca, channel, t)`: placement, cover
      scale, lateral colour and its per-capture refinement in one transform (`align_cmd.rs:4458`, `:4860`,
      `optics.rs:358`). Unclamped kernel.
   4. quantisation: native sites written back as `(v*inv + black).round().clamp(0, 65535) as u16`
      (`align_cmd.rs:3794-3797`, uncovered = black), carried sites rounded the same way and then
      `(dn - black).max(0)` (`:4951-4952`). Catmull-Rom undershoot below black ends at exactly 0.
4. Extraction `(u16 - black).max(0)` (`merge_cmd.rs:5022`); carried planes copied (`:9128`); highlight
   companion blended at the replaced sites, `x*(1-w) + (k*v)*w` (`highlight-fusion.rs:3988`, applied
   `merge_cmd.rs:9133`); luma `(G1+G2)/2` (`:9156`); variance from the injected model (`:8214`,
   `pyramid.rs:1268`), replaced at fused greens by the model on the companion sample times `k^2`
   (`highlight-fusion.rs:2647-2660`, `:4102-4122`). The 12 planes carry no per-plane variance; the
   weight is computed on green luma and shared.
5. Fold (`merge_cmd.rs:7838`): two half-stack accumulators for the restoration (`:7855`);
   `add_frame_with_gain` (`:7965`): site-lift Haar forward (`pyramid.rs:5343-5364`), Laplacian pyramids
   (Burt-Adelson `[1,4,6,4,1]/16`, replicate borders, `pyramid.rs:288-519`), weights, input-range hull
   bookkeeping (`:4174-4188`); glint-layer accumulation (`merge_cmd.rs:7861`). Accumulators are f32.
6. Finish (`merge_cmd.rs:12008`, `pyramid.rs:4813`): resolve, collapse (`:4910`), site-lift inverse
   (`:4947`), clamp to the frames' range per pixel (`:4953`, `:4965`).
7. Write (`write_merged_observed_with_reconstruction`, `merge_cmd.rs:13559`):
   1. `Merged::value` `.max(0)` per native plane (`:5112`, green mean `:5131-5133`); carried planes
      `norm(v.max(0), gain)` (`:14001`); `norm = v * wb * exposure / range` (`:13863`).
   2. interleave the 12 planes into full-resolution camera RGB (`colour-carry.rs:330`, called `:14003`).
   3. glint layer's target built (`:14028`); optical restoration on each channel, a windowed Wiener
      kernel in the square-root domain (`optical-restore.rs:2895`, `:2924`, `:2935`; can return down to
      -25 DN); then the colour-difference smoothing, red and blue = green + Gaussian(1 px) of their
      difference (`colour-carry.rs:98-109`, called `merge_cmd.rs:14090`; entry qh-code-02); glint blend
      (`:14113`).
   4. master: `Render::develop` (highlight clip, chroma roll-off, row-normalised camera-to-sRGB matrix,
      `strehl-core/src/color.rs:391-398`), written unclamped as RGB32Float BT.709 linear with the
      `DisplayBaseline` (`image_out.rs:2088-2117`, `strehl-edit/src/image.rs:666-696`).
   5. photograph (`result.tiff`): `develop_pixel` (`image_out.rs:1505-1580`: tone gain, shoulder, knee,
      `gamut_map`, sRGB curve, S-curve, `(x*65535 + 0.5) as u16`, no dither), then the ground key
      (`tone-ground.rs:263`). The desktop develops from the master, not from this file.

### 1.2 Engine, GPU preparation and GPU fold (the default)

Same order, same arithmetic, operand for operand (`strehl-gpu/src/fold.wgsl`, driven from
`strehl-gpu/src/lib.rs:3560` `add_staged_impl`):
upload raw u16 of the four members (`lib.rs:1209`) -> probe (`noise`, green-only `mhc`, `gather`, `luma`,
f64 sums; `lib.rs:3140`) -> `assemble` (`fold.wgsl:1272`, black subtracted, no clamp, `:1253`) ->
`gather` x12 (`:794`; `quantize` = round half away, clamp 0..65535, `:742-749`; then
`max(f32(code) - black, 0)`, `:787`) -> highlight fusion -> `luma` (`:347`) -> `variance` (`:818`, luma
clamped at 0, `:821`) -> `hull` x12 -> site lift (`:1490`, `:1536`) -> Laplacian -> per band
`smooth_h/v`, `level` (`:469`), `accum` (`:528`, f32) -> chunk end: read back and CPU absorb, or device
finish (`resolve :1426`, collapse, inverse lift, `clamp_hull :1471`). No f16 anywhere. The write (1.1,
step 7) is the CPU's.

Parity is pinned for the fold from luma on (`strehl-gpu/tests/fold.rs`, self-test); `assemble`, `mhc`,
`gather`, `extract`, `variance` and fusion have no bit-for-bit device test of their own, and rest on the
end-to-end byte comparisons recorded in ARCHITECTURE.md section 9. Noted, not a defect found.

### 1.3 Develop (desktop and export share it; `strehl-edit`)

1. `load_tiff` (`image.rs:552`): f32 as stored.
2. Neighbourhood stage on scene-linear samples (heals, ground key `v*(1-m)`, spots, glints, Relief;
   `neighbourhood.rs:551-576`, `:780`).
3. `DisplayBaseline::place` (`image.rs:99`): one gain for all channels from `max(luma, 0.0722*max)`,
   soft toe.
4. Recipe in linear light (`recipe.rs:226-261`): exposure, temperature/tint gains, a luminance-mask
   tone curve as one scale, saturation/vibrance about luma; regions (`recipe-prepared.rs:324`).
5. SDR: `highlight_shoulder` (`image.rs:483`) -> output primaries -> gamut knee (`gamut.rs:88`) ->
   `gamut_map` grey blend (`gamut.rs:122`) -> `srgb_encode` with a per-channel clamp to 0..1
   (`image.rs:537`) -> the baseline's S-curve per channel on coded values (`image.rs:506`).
   HDR: `developed_sample` (`image.rs:433-461`): no shoulder, knee or grey blend; the S-curve per channel
   on sRGB-coded values, continued as a line above 1; x reference white (203 nits); output primaries.

### 1.4 Export (`strehl-edit/src/export.rs:256`, `export-pipeline.rs`)

1. Geometry: a straight crop is a window (no resample); a straightened crop is a Catmull-Rom resample of
   the scene-linear master before development (`export-pipeline.rs:104-129`), the picture's second
   resample.
2. No stage asked: development fused into the encoder loop. With resize, sharpening or a scale bar:
   develop to an f32 buffer (`export-pipeline.rs:271`), then `run_stages` (`:333`):
   1. resize: SDR values are sRGB-decoded (display-linear, after tone, knee and S-curve), HDR values are
      nits; separable Mitchell (B = C = 1/3) or Lanczos 3 (clamped by default), support widened by the
      ratio, unclamped (`resample.rs`). Per channel.
   2. sharpening (`sharpen.rs:109-147`): unsharp mask of the luminance coded with sRGB (SDR) or PQ
      (HDR), cored by `threshold` in those coded units, applied as one gain per pixel clamped to 0.5..2
      (entry qh-code-01).
   3. scale bar.
3. Encoders:
   - AVIF (`avif.rs:120-306`): rav1e, 10 bit, 4:4:4, full range, still picture, quantizer
     `max((100 - q) * 255 / 100, 1)`; YCbCr computed in house from the coded R'G'B' with the space's
     Kr/Kb (BT.709 for sRGB and P3, BT.2020 NCL for Rec.2020) and signalled consistently in the AV1
     header and `nclx`; round, no dither. HDR: `hdr_gamut` grey blend into 0..peak (default), PQ,
     `clli`.
   - Gain-map AVIF (`avif-gainmap.rs`): base = the plain SDR sRGB pass; map
     `log2((hdr/203 + 1/64) / (sdr_lin + 1/64))`, 10 bit 4:4:4, identity matrix.
   - TIFF/PNG 16 bit `(v*65535 + 0.5)` after a per-channel clamp (`export.rs:479-487`); JPEG
     16 -> 8 by `(v + 128)/257` (`export.rs:640-646`). Dither (`dither.rs`, TPDF) is off by default
     (`finish-switches.rs:73`).

### 1.5 Desktop preview (`strehl-edit/src/display-region.rs`, `strehl-ui`)

1. Zoomed out: a box mean of the **scene-linear master** over each display pixel's footprint
   (`display-region.rs:163-185`), then `display_sample` (`:194`), the export's own SDR function.
   Export instead develops each source pixel and then resizes in display-linear light (1.4, step 2.1):
   tone then resize in the export, resize then tone in the view (entry qh-code-03).
2. 8-bit codes (`display-region.rs:239`) to an `Rgba8Unorm` texture with linear filtering: the GPU
   interpolates sRGB-coded values when the view is scaled (`strehl-ui/src/hdr-display.rs:455`, `:523`,
   `:550-555`).
3. HDR view: `developed_sample` to `Rgba32Float`; the shader scales by the largest channel to
   `min(recipe peak, display peak)` (`hdr-display.wgsl:60-66`): not the export's `hdr_gamut` and PQ.

## 2. Entries, ranked by cost to the picture

### qh-code-01: the HDR export's sharpening is cored in PQ units, so the Web export is sharpened less

- Where: export (the owner's Web preset: HDR AVIF, Rec.2020, 2546 px, sharpen 0.5 / 0.8 px / 0.016).
- What is lost today: the Web export gets about a quarter less output sharpening than the same preset
  gives an SDR export of the same picture, and none at all on fine texture of moderate contrast that the
  SDR export does sharpen. The setting the owner chose (and the threshold's flat-field calibration) means
  something else on the HDR path.
- Evidence:
  - DERIVED. `sharpen` (`strehl-edit/src/sharpen.rs:109-147`) measures detail on `Coding::Pq` for HDR
    (`export-pipeline.rs:359-362`) and cores it by the same `threshold` in coded units. Per unit of
    ln-luminance, PQ coding of the HDR rendition moves 0.068 / 0.079 / 0.092 / 0.101 / 0.104 code at
    display-linear 0.02 / 0.05 / 0.18 / 0.5 / 0.9 of white (x203 nits), sRGB coding of the SDR
    rendition 0.086 / 0.126 / 0.215 / 0.329 / 0.421. So the threshold 0.016 cores detail under 7.4 % of
    luminance at 0.18 of white in SDR and under 17.3 % in HDR; at 0.5 of white 4.9 % against 15.9 %.
  - VERIFIED, failing input, `qh_code_hdr_sharpening_matches_sdr_on_the_same_texture`
    (`crates/strehl-edit/src/qh-code-tests.rs`; `cargo test --locked -p strehl-edit --release qh_code
    -- --ignored --nocapture`, branch build, lean environment): a grey sinusoid of period 4 px,
    ln-amplitude 0.25 at 0.18 of white: SDR log-amplitude gain 1.124, HDR 1.000 (unsharpened); 0.12 at
    0.5 of white: 1.070 against 1.000; 0.25 at 0.5: 1.176 against 1.000. Fails (worst difference 0.176).
    Output: [qh-code/qh01-tests.txt](qh-code/qh01-tests.txt).
  - MEASURED on a real crop, `qh_code_web_preset_sharpening_on_a_master_crop`, input the owner's
    sunset-moth master `C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0\master.tiff`
    (read only), crop origin (2400, 1000), 1492 x 1492 px, copied to scratch; default recipe; resize by
    2546 / 9504 to 400 x 400, Mitchell; renditions from `gain_map_renditions` (the export's own staged
    path). Share of visible output pixels whose luminance the sharpening moves by over 0.5 %, and rms of
    the move in ln Y: SDR 62.4 % / 0.142; HDR today 47.8 % / 0.106; HDR with the prototype 61.9 % /
    0.148. Crops (400 x 400, the whole output; HDR panels shown as nits / 203, Rec.2020 to sRGB, clipped,
    sRGB-coded; effect panels 0.5 + 5 x d ln Y):
    [today's HDR effect](qh-code/moth-x2400-y1000-s1492-web-effect-hdr-today.png),
    [prototype](qh-code/moth-x2400-y1000-s1492-web-effect-hdr-proto.png),
    [SDR](qh-code/moth-x2400-y1000-s1492-web-effect-sdr.png).
- Cause: VERIFIED to the line: the coring threshold and the amount act on PQ-coded luminance, whose
  slope per stop is 1.3 to 4 times flatter than sRGB coding's over the picture's range.
- Proposed fix: measure detail for HDR on the SDR coding of the same picture: code `Y / white`
  (reference white, 203 nits) with the sRGB curve continued above 1 (the prototype
  `sharpen_srgb_equivalent` in the test file), decode the target the same way. A `Coding::SrgbOfWhite(f32)`
  variant chosen in `run_stages` for `Domain::Hdr(_, white)`. Switch `STREHL_HDR_SHARPEN_CODING=srgb`
  (default `pq`, today's bytes; `pq` must equal today bit for bit). Below white the prototype gives
  exactly the SDR sharpening (the synthetic table's prototype column equals the SDR column in every row).
- Expected gain: the Web export's sharpening as the owner set it: on the moth crop 62 % of pixels
  touched against 48 %, rms effect 0.148 against 0.106 (+40 %). At native scale only via the HDR
  export with sharpening, which the owner's HDR preset does not ask for.
- Cost and risks: none in time (the same arithmetic). Above white the extended sRGB curve is steeper
  than PQ, so glints get a little more sharpening than today (the gain clamp 0.5..2 still holds). Noise
  in flat areas: the threshold then means what the SDR flat-field calibration measured; on the moth crop
  the flat black spots stay untouched in both arms (effect panels).
- Control: the prototype's SDR-equivalence (synthetic: identical columns) and the flat dark patches of
  the moth crop (untouched by both). What would falsify it: an HDR display showing the today and
  prototype Web exports equally sharp at the owner's viewing size; not run (no HDR viewing session).
- Known ground: the sharpening defaults were calibrated on sRGB coding (`sharpen.rs:30-33`, sweep of
  2026-11-21); finish.md D5 changes the resize order and keeps "unsharp 0.6 at 0.8 px in the coded
  domain" without naming the coding; no earlier record of the PQ threshold. New.
- Confidence: high that the HDR export sharpens less than the SDR export at the same setting (a direct
  property of the code, shown on a synthetic and a real crop). Medium on how much it matters to the
  eye: a pair viewed on the owner's HDR display at the export size would raise it.

### qh-code-04: a ladder rung's samples are resampled twice

- Where: engine (highlight ladder, `STREHL_HIGHLIGHT_LADDER`, default on).
- What is lost today: the brightest glint cores, the photosites that take the shortest rung's value,
  pass through two Catmull-Rom interpolations instead of one, so they are slightly softer and lower
  than the rest of the picture. Small, and confined to glint cores.
- Evidence:
  - VERIFIED by reading: `merge_ladder` takes a shorter rung's value at the longest rung's photosite by
    `Assembled::interpolate` (Catmull-Rom, `highlight-fusion.rs:1456-1489`, `:1973`, weights `cr`
    `:1997`) at the measured rung shift, stores it as u16 in the longest rung's members (`:1105-1110`),
    and the gather then pulls the companion through its own placement with Catmull-Rom again
    (`highlight-fusion.rs:4030`; ARCHITECTURE.md 7, "one resampling pass, ever").
  - MEASURED from a render's own record, `ladder.py` on the sunset moth's
    `highlight-report.jsonl` (library render `strehl-1796662060204-26336-0`, read only): 154 rung
    shifts, 6 183 952 photosites given a shorter rung's value over 99 planes; fractional part of the
    shift |x| median 0.084, p95 0.185; |y| median 0.215, p95 0.420.
  - DERIVED with the product's weights: the extra interpolation's transfer at 0.125 / 0.25 / 0.375 /
    0.5 cycles/px is 0.996 / 0.951 / 0.839 / 0.763 at the median vertical fraction and 0.992 / 0.890 /
    0.580 / 0.237 at the p95. A glint core (Gaussian, sigma 0.6 px) peaks +2.9 % (median) to -5.9 %
    (p95) against one interpolation. Output: [qh-code/ladder-moth.txt](qh-code/ladder-moth.txt).
- Cause: VERIFIED to the line.
- Proposed fix: do not store interpolated rung values. Carry each shorter rung's replaced sites to the
  gather as the companion's sparse list already travels (site, weight, value) with the rung's placement
  composed into the companion's (companion placement plus the rung shift and row term), so the gather
  pulls them once. Switch `STREHL_HIGHLIGHT_LADDER_PULL=composed`, default `stored` (today's bytes).
- Expected gain: up to 0.42 of extra blur at 0.375 cycles/px removed on the p95 glint core; nothing
  elsewhere. Not shown at native scale.
- Cost and risks: a second sparse list through the gather on the CPU and the device; rule 51 exposure on
  ladder stacks only. The stored u16 path also divides by `scale` (2.47 on the moth); that rounding
  goes too.
- Control: an integer rung shift must give identical bytes in both arms (fraction 0: transfer 1.000).
  Not run as a render.
- Known ground: the ladder (S1 N13, N15, N16; LAD) and its per-rung variance (FX2 review) are recorded;
  the double resample is not. New.
- Confidence: high that it happens; low that it is visible: glint cores sit at or above display white
  in SDR. A pair of HDR renders of a ladder stack at native scale (`composed` against `stored`) would
  settle it.

### qh-code-05: the HDR rendition's display curve skips negative channels

- Where: develop, HDR exports (both owner presets) and the HDR gain-map rendition.
- What is lost today: colours outside the sRGB gamut (saturated greens, blues and reds, 8 % of the moth
  crop's visible pixels) come out more saturated and shifted in the HDR export than the same picture's
  SDR rendition, because the per-channel display S-curve darkens the small positive channels and
  leaves the negative one at full strength.
- Evidence:
  - VERIFIED to the line: `developed_sample` (`strehl-edit/src/image.rs:444-461`) returns a negative
    channel untouched (`if linear < 0.0 { return linear; }`) and passes every other channel through the
    baseline's S-curve on sRGB-coded values; at the masters' contrast 0.55 a small positive channel is
    scaled by 0.47-0.52 and a negative one by 1.00 (slope 0.45 against 1.0 either side of zero).
    The SDR rendition brings the colour into the gamut first (knee, grey blend), so it never meets a
    negative channel.
  - VERIFIED, failing input, `qh_code_hdr_curve_treats_a_negative_channel_like_a_positive_one`
    (`qh-code-tests.rs`): green `[-0.02, 0.15, 0.03]` (linear sRGB) renders `[-0.0200, 0.1350, 0.0168]`
    today, `[-0.0104, 0.1350, 0.0168]` if the curve acts on the channel's magnitude (odd extension):
    dE OKLab x100 0.97.
  - MEASURED on two master crops (default recipe; pixels between 1/256 and 0.6 of white, where SDR and
    HDR are meant to be one rendition, `image.rs:441-443`): dE OKLab x100 between the HDR rendition
    (divided by reference white) and the SDR Rec.2020 rendition, median / p95:

    | crop | pixels with a negative sRGB channel | control, no negative channel | negative, today | negative, odd extension | today against odd |
    | --- | --- | --- | --- | --- | --- |
    | sunset moth (2400, 1000), 1492 px | 141 224 of 1 763 433 (8.0 %) | 0.27 / 0.95 | 0.76 / 3.95 | 0.72 / 1.85 | 0.48 / 2.48 |
    | green scarab (4320, 2560), 1492 px | 15 972 of 2 055 612 (0.8 %) | 0.14 / 0.69 | 1.10 / 17.70 | 0.49 / 3.58 | 0.67 / 8.79 |

    Crops: moth master `strehl-1796662060204-26336-0`, scarab master `strehl-1796517716087-30520-0`
    (owner's library, read only); outputs [edit-tests-moth-x2400-y1000-s1492.txt](qh-code/edit-tests-moth-x2400-y1000-s1492.txt),
    [edit-tests-scarab-x4320-y2560-s1492.txt](qh-code/edit-tests-scarab-x4320-y2560-s1492.txt).
- Cause: VERIFIED to the line. What the HDR export then does with the colour (Rec.2020 conversion,
  `hdr_gamut`) does not undo it: a colour outside sRGB is inside Rec.2020 and passes unchanged.
- Proposed fix: in `developed_sample`, curve the magnitude and keep the sign
  (`-styled(-linear)` for a negative channel), or better, apply the S-curve to a hue-preserving norm
  (the placement's `max(luma, 0.0722 * max)`) and scale the three channels by one ratio. Switch
  `STREHL_HDR_CURVE_NEGATIVE=odd`, default `pass` (today's bytes). The SDR path is untouched.
- Expected gain: HDR exports of saturated subjects agree with their SDR rendition: on the moth crop the
  p95 disagreement on the affected pixels halves (3.95 to 1.85), on the scarab crop 17.70 to 3.58.
  Not shown at native scale on a display.
- Cost and risks: none in time. The HDR look of saturated colour changes (less saturated where it was
  pushed): the owner should see a pair before it becomes a default.
- Control: pixels without a negative channel, where today and the odd extension are the same function,
  give the floor (0.27 / 0.95 and 0.14 / 0.69). What would falsify the claim that today is the outlier:
  the odd extension landing farther from the SDR rendition than today; it lands closer on both crops.
- Known ground: finish.md D1 (black holes from non-positive luminance) and D2 (one roll-off for SDR and
  HDR, proposed) touch the same function; neither names the negative-channel bypass. New.
- Confidence: medium. The mechanism and the disagreement are measured; which rendition the owner prefers
  for saturated colour is a matter of look. A pair of HDR exports of the moth on the owner's display
  would settle it.

### qh-code-03: the zoomed-out desktop view develops before it shrinks; the export shrinks after

- Where: desktop (view) against export (any resized export, the Web preset among them).
- What is lost today: at the Web size the desktop shows glint fields and bright scales brighter and
  more numerous than the export writes: the owner judges sparkle on a view the export does not give.
- Evidence:
  - VERIFIED to the line: the view averages the scene-linear master over each display pixel and then
    develops the mean (`display-region.rs:163-194`); the export develops every source pixel, then
    sRGB-decodes and resizes (Mitchell) in display-linear light (`export-pipeline.rs:340-353`). The
    tone curve and shoulder are not linear, so the two orders differ wherever a display pixel covers
    unequal light.
  - MEASURED, `qh_code_preview_matches_the_export_at_the_same_size` (`qh-code-tests.rs`; default recipe;
    view at stride 4 against the export resized to the same 373 x 373; sRGB SDR, no sharpening):

    | crop | mean display luminance, view / export | pixels over display 0.8, view / export | rms difference |
    | --- | --- | --- | --- |
    | sunset moth (2400, 1000), 1492 px | 0.0634 / 0.0607 (1.044) | 0.12 % / 0.02 % | 5.87 codes |
    | green scarab (4320, 2560), 1492 px | 0.1064 / 0.1060 (1.004) | 0.66 % / 0.44 % | 3.93 codes |

    Crops, whole 373 x 373 outputs, each its own 8-bit sRGB codes:
    [moth view](qh-code/moth-x2400-y1000-s1492-view-stride4.png),
    [moth export](qh-code/moth-x2400-y1000-s1492-export-373.png),
    [scarab view](qh-code/scarab-x4320-y2560-s1492-view-stride4.png),
    [scarab export](qh-code/scarab-x4320-y2560-s1492-export-373.png).
- Cause: VERIFIED to the line (order of operations). The rms difference also holds the two filters'
  different sharpness (box against Mitchell); the mean and the bright-pixel count do not depend on it.
- Proposed fix: one order for both. Either the view develops at full size and then reduces (in
  display-linear light, as the export), at a cost in interaction time (rule 51: measure smoothness), or
  the export takes the view's order, which is finish.md D5's proposal (stopped: in HDR it made glints
  dimmer, 476 against 558 nits). The cheapest honest step: develop the view's tiles from a source
  reduced by the export's own filter only when the view is at the export's size (an "export size"
  zoom stop), so the owner can see what the Web file will hold. Switch `STREHL_VIEW_ORDER=export` on
  the desktop, default `mean` (today).
- Expected gain: what the owner sees zoomed out is what the Web file holds; on the moth crop the view
  overstates mean light by 4.4 % and bright pixels six-fold.
- Cost and risks: a full-size develop per tile change for the view (the export's own cost); smoothness
  must be measured before and after (AGENTS.md, desktop changes).
- Control: a flat region gives the same value in both orders (a constant is preserved by both filters
  and by the tone curve applied to it); not run separately; the scarab crop, with smoother texture,
  shows the smaller difference, as the mechanism predicts.
- Known ground: finish.md D5 (resize order, stopped), audit row 12 (mipmaps for the zoomed-out view,
  proposed). That the view already runs D5's order and the export does not is not recorded. New.
- Confidence: medium. The difference is measured on two crops; that it misleads the owner's choices is
  ARGUED.

### qh-code-02: the colour-difference smoothing lends colour across glints and silhouettes

- Where: engine (four-shot stacks; colour carry, `STREHL_CHROMA_FILTER=smooth`, default).
- What is lost today: beside every glint the body's colour is washed toward the glint's white for one
  to two pixels (and the glint tinted by the body), and every silhouette against the black ground gets
  a pale inner rim and negative red and blue on the ground beside it.
- Evidence:
  - VERIFIED, failing input on the product function: `qh_code_chroma_smoothing_keeps_colour_beside_a_glint_and_a_silhouette`
    (`crates/strehl-cli/src/merge_cmd/colour-carry.rs`, tests; `cargo test --locked -p strehl-cli
    --release --lib qh_code -- --ignored --nocapture`): a green body (camera RGB 0.05 / 0.25 / 0.04)
    with a 2 x 2 white glint (4.0): R/G beside the glint 0.200 -> 0.352 (1 px), 0.230 (2 px); the glint
    1.000 -> 0.971. Body against a black ground: the rim R/G 0.200 -> 0.440 (1 px), 0.247 (2 px); the
    ground beside it R -0.060, B -0.063 (1 px), -0.012 (2 px). Fails (ln R/G moved by up to 0.789).
    Output: [qh-code/qh02-test.txt](qh-code/qh02-test.txt).
  - The Python mirror (`chroma.py`, the same kernel) gives the same numbers to the printed digits, and a
    guided prototype (the same Gaussian, neighbours weighted by likeness of ln G, range 0.25) leaves both
    cases exactly as they were while quieting flat red and blue noise as much as the product (sd 0.0100
    -> 0.0045 both): [qh-code/chroma-synthetic.txt](qh-code/chroma-synthetic.txt).
