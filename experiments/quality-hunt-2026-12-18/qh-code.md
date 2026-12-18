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
