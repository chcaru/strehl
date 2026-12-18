# Quality hunt 2026-12-18, lane qh-code: static analysis of every stage that touches a pixel

**Status:** reported. First pass (entries 01-05) under independent review; second pass added
below (section 1.6, entries 06-07, the second-pass negatives, the ideas settled). Author-run.
Nothing in product code changed by default: the tests are `#[cfg(test)]` and `#[ignore]` on the
lane's branch, and the one prototype switch (`STREHL_GLINT_LAYER_SCALE_LOG2`) is off unless set.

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

### 1.6 Second pass: the stages traced since (paths under `crates/`)

**Optical restoration at the write** (`strehl-cli/src/merge_cmd/optical-restore.rs`, CLI; core
`strehl-core/src/optical-restore.rs`, core):
1. Tiles planned during the fold (CLI `plan_tiles` 1357-1452): 128 plane px, border tiles skipped, half
   their depth cells confident, at most 200; refused when any sample passes 0.80 of `white - black`
   (`CLIP_FRACTION`, with fused ceilings under `STREHL_RESTORE_CLIP=step`). Odd and even frames fold
   into two half-stacks.
2. At the write (`restore`, CLI 2306-3185): per tile and channel the halves' cross-spectrum (signal)
   and auto minus cross (noise), and the two reference frames' (core `pair_terms` 230-259, Hann window,
   256^2 FFT, 72 radial bins).
3. Cutoffs: one joint fit of green's diffraction cutoff with red and blue tied by nominal wavelength,
   `fc_c = fc_g x 0.535 / lambda_c` (core 427, 437-481; every branch through `from_green`, CLI
   3240-3242): blue is assumed 1.15x sharper than green, red 0.89x. Stored fits, given cutoffs
   (`STREHL_OPTICAL_RESTORE_CUTOFF=r,g,b`) or green's own fit when the joint fit fails.
4. Per channel: blend transfer `M` from its own halves against its own references (core 566-597),
   signal model, noise = half a half's; target sigma chosen on **green only** by the noise budget
   (core 878-900; SAFE 1.7x noise power in 0.30-0.50 cycles/px) and shared.
5. Filter `G = max(T S/(S+N), H)/H`, capped at 8, tapered to zero at `fc` (core 752-776); a windowed
   kernel of radius 4-32 (core 937-1025).
6. Applied per channel in the square-root domain, `sqrt(max(v,0) + 25 DN)`, mirror borders (core
   1083-1093), on the device when the GPU fold is on (`strehl-gpu/src/convolve.rs`, bit-identical);
   glints carried (`split_glints`, the excess over 4x the local body level added back unfiltered);
   a per-sample noise gate `k = clamp(1 - lambda E_n/E_d)` from the injected model (CLI 395-527);
   output `(y.max(0) + s)^2 - off`. No clamp to a local range: ringing is controlled only by the
   Gaussian target, the taper and the window.

**Glint layer** (`strehl-cli/src/merge_cmd/glint-layer.rs`, GL): every folded frame's level-0 planes
after highlight fusion, weighted per 8 px cell by `min((max(s - kv v, 0) x 2^-10)^4, 1e30)` from the
depth tap's band-0 energies (GL 544-582, device `gl_cells` `fold.wgsl:1811`), bilinear between cells,
`num/den` in f32; a core mask where the layer or the election reaches 4-8x the local body level and the
election 2-4x, light conservation (refused at 2-2.5x the election's light within 6 px), dilated and
blurred; at the write the layer's rows are split (peaks over 4x body), restored like the picture,
chroma-smoothed, and blended `p += m (t - p)` with the excess added back (merge_cmd.rs 14028-14116).

**Highlight fusion and the ladder** (`strehl-cli/src/highlight-fusion.rs`, HF): the hand-over ramp on
the brightest raw code in a window grown by 2 photosites, smoothstep from 0.75 to 0.90 of
`16383 - black` (HF 195-196, 1847-1851), `x (1-w) + k v w` (HF 3988); variance
`(1-w)^2 m(s) + w^2 k^2 m(s/k)` per green with `k` the longest rung's ratio (HF 2647-2660; a shorter
rung's shot noise under-counted by the rung ratio, said at HF 3752-3755); a pinned base without a
companion keeps its plateau (HF 2946-2954, 4000-4004).

**Ground key** (`strehl-edit/src/neighbourhood.rs`, `ground-key.rs`, `recipe-finishing.rs`; the engine's
`tone-ground.rs` at quad scale): pedestal = the ground region's median (robust pockets of 32 px blocks);
key light = `max(luma - pedestal, 0)`, Gaussian sigma 3/9504 of the long edge, then its maximum over a
disc of radius 8/9504 (neighbourhood.rs 394-536); threshold = the 99.9th percentile of the key on blocks
whose eight neighbours are ground, times 2^1; membership smoothstep over `softness` stops; output
`v (1 - m)` on the sample including the pedestal (546-563).

**Archives** (`strehl-raw-codec`): formats 1 and 2 lossless (reversible CFA predictor, Zstd; format 2
adds per-chunk CRC and the original's SHA-256, checked on store and restore); format 3, "calibrated",
quantises each raw value to odd-width bins with `w^2 - 1 <= (k sigma(mid))^2` from the profile's G1
model and drops the embedded JPEG (`calibrated.rs:107-130`), written only by `strehl compact --apply`.

## 2. Entries, ranked by cost to the picture

Ranked by cost to the picture the owner exports (the Web and HDR presets, four-shot captures):

| rank | entry | where | what | label | confidence |
| --- | --- | --- | --- | --- | --- |
| 1 | qh-code-01 | export | HDR sharpening cored in PQ units: the Web export gets about half to three quarters of the sharpening the same preset gives SDR | VERIFIED, MEASURED | high |
| 2 | qh-code-05 | develop | HDR display curve passes negative channels untouched: colour outside sRGB over-saturated in HDR exports against their SDR rendition (8 % of the moth's pixels) | VERIFIED, MEASURED | medium |
| 3 | qh-code-02 | engine | 1 px colour-difference smoothing moves colour across sharp shading edges (about one JND, 1-2 px); a guided version removes 4-10x of it at equal noise | VERIFIED, MEASURED (render pair) | high (exists), low (visible) |
| 4 | qh-code-03 | desktop | zoomed-out view develops a mean, the export reduces what it developed: the view shows more sparkle than the Web file holds | VERIFIED, MEASURED | medium |
| 5 | qh-code-04 | engine | ladder rung samples resampled twice | VERIFIED, DERIVED | high (happens), low (visible) |

Second pass (2026-12-18, later in the night): entries 06 and 07 are added below the first pass's five.
Ranked across both passes:

| rank | entry | where | what | label | confidence |
| --- | --- | --- | --- | --- | --- |
| 1 | qh-code-01 | export | HDR sharpening cored in PQ units (first pass) | VERIFIED, MEASURED | high |
| 2 | qh-code-06 | develop | the ground key keeps a grey collar 10-20 px wide (0.1-0.4 nits) around every outline on the black ground; softness cannot move it | VERIFIED, MEASURED | high (mechanism), medium (fix's look) |
| 3 | qh-code-05 | develop | HDR display curve and negative channels (first pass) | VERIFIED, MEASURED | medium |
| 4 | qh-code-02 | engine | colour-difference smoothing at shading edges (first pass) | VERIFIED, MEASURED | high (exists), low (visible) |
| 5 | qh-code-03 | desktop | zoomed-out view against the export (first pass) | VERIFIED, MEASURED | medium |
| 6 | qh-code-07 | export | a straightened crop resamples a second time with Catmull-Rom: 0.69-0.90 of the power at 0.35-0.45 cycles/px | VERIFIED, MEASURED | high (when used), low (use unknown) |
| 7 | qh-code-04 | engine | ladder rungs resampled twice (first pass) | VERIFIED, DERIVED | high (happens), low (visible) |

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
    the move in ln Y:

    | crop | SDR (sRGB coding) | HDR today (PQ) | HDR prototype |
    | --- | --- | --- | --- |
    | sunset moth, origin (2400, 1000), 1492 px -> 400 px | 62.4 % / 0.142 | 47.8 % / 0.106 | 61.9 % / 0.148 |
    | green scarab, `strehl-1796517716087-30520-0`, origin (4320, 2560), 1492 px -> 400 px | 31.5 % / 0.075 | 15.7 % / 0.055 | 31.8 % / 0.077 |

    So the Web export gets 0.50-0.77 of the pixels and 0.73-0.75 of the effect the same preset gives
    SDR. Effect panels (400 x 400, the whole output, 0.5 + 5 x d ln Y, mid-grey = untouched):
    moth [HDR today](qh-code/moth-x2400-y1000-s1492-web-effect-hdr-today.png),
    [HDR prototype](qh-code/moth-x2400-y1000-s1492-web-effect-hdr-proto.png),
    [SDR](qh-code/moth-x2400-y1000-s1492-web-effect-sdr.png); scarab
    [HDR today](qh-code/scarab-x4320-y2560-s1492-web-effect-hdr-today.png),
    [HDR prototype](qh-code/scarab-x4320-y2560-s1492-web-effect-hdr-proto.png),
    [SDR](qh-code/scarab-x4320-y2560-s1492-web-effect-sdr.png). Test outputs:
    [edit-tests-moth-x2400-y1000-s1492.txt](qh-code/edit-tests-moth-x2400-y1000-s1492.txt),
    [edit-tests-scarab-x4320-y2560-s1492.txt](qh-code/edit-tests-scarab-x4320-y2560-s1492.txt).
- Cause: VERIFIED to the line: the coring threshold and the amount act on PQ-coded luminance, whose
  slope per stop is 1.3 to 4 times flatter than sRGB coding's over the picture's range.
- Proposed fix: measure detail for HDR on the SDR coding of the same picture: code `Y / white`
  (reference white, 203 nits) with the sRGB curve continued above 1 (the prototype
  `sharpen_srgb_equivalent` in the test file), decode the target the same way. A `Coding::SrgbOfWhite(f32)`
  variant chosen in `run_stages` for `Domain::Hdr(_, white)`. Switch `STREHL_HDR_SHARPEN_CODING=srgb`
  (default `pq`, today's bytes; `pq` must equal today bit for bit). Below white the prototype gives
  exactly the SDR sharpening (the synthetic table's prototype column equals the SDR column in every row).
- Expected gain: the Web export's sharpening as the owner set it: pixels touched 62 % against 48 %
  (moth) and 32 % against 16 % (scarab); rms effect +40 % on both. At native scale only via the HDR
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
    (owner's library, read only); outputs
    [edit-tests-moth-x2400-y1000-s1492.txt](qh-code/edit-tests-moth-x2400-y1000-s1492.txt),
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

### qh-code-02: the colour-difference smoothing moves colour at shading edges

- Where: engine (four-shot stacks: colour carry with `STREHL_CHROMA_FILTER=smooth`, the default;
  `colour-carry.rs:98-109`, called at `merge_cmd.rs:14090`).
- What is lost today: within one to two pixels of every sharp edge where a saturated surface meets a
  much darker one (a silhouette on the black ground, the scarab's dark stripes, the moth's black spots),
  the brighter side's colour is pulled toward the darker side's and the darker side takes colour, down to
  negative red or blue. Specular glints are not harmed: a white highlight adds to the body's light and
  leaves the colour difference unchanged.
- Evidence:
  - VERIFIED, failing input on the product function:
    `qh_code_chroma_smoothing_keeps_colour_beside_a_glint_and_a_silhouette`
    (`crates/strehl-cli/src/merge_cmd/colour-carry.rs`, tests; `cargo test --locked -p strehl-cli
    --release --lib qh_code -- --ignored --nocapture`; output [qh-code/qh02-test.txt](qh-code/qh02-test.txt)).
    A green body (camera RGB after white balance 0.05 / 0.25 / 0.04) beside a black ground with a hard
    edge: R/G on the rim 0.200 -> 0.440 (1 px), 0.247 (2 px); the ground beside it R -0.060, B -0.063
    (1 px). A 2 x 2 patch that replaces the body by white: R/G beside it 0.200 -> 0.352. Fails.
  - VERIFIED, the Python mirror (`chroma.py`, the same taps) reproduces those digits, and on realistic
    edges ([qh-code/chroma-soft.txt](qh-code/chroma-soft.txt)): an additive white glint (body plus a
    Gaussian core) is exact (R/G 0.747 / 0.904 / 0.935 beside it, unchanged); a shading edge to the black
    ground blurred by sigma 0.7 / 1.5 / 3.0 px moves the rim's R/G from 0.200 to 0.312 / 0.240 / 0.208
    one pixel inside and to 0.205 / 0.221 / 0.212 three pixels inside, and puts negative red one to
    three pixels outside. So the defect is confined to edges sharper than about 2 px (ARGUED: the
    master's in-focus silhouettes, stripe and spot edges are that sharp; the render pair measures it).
  - MEASURED in two finished masters (owner's library, read only), taken back to camera RGB with the
    inverse of the render's own matrix (`chroma_master.py`, rebuilt from the log's XYZ->cam rows):
    before the smoothing every carried channel is clamped at zero and the restoration can reach at most
    -25 raw DN, so a channel under -0.0098 of the range can only come from the smoothing. Such pixels are
    0.00 % of the subject 8 px from bright edges and the ground, 0.00 % of the ground, and 1.41 %
    (scarab, `strehl-1796517716087-30520-0`, crop (2800, 2400), 2048 px) and 0.38 % (moth,
    `strehl-1796662060204-26336-0`, crop (1500, 500), 2048 px) of the pixels within 2 px of the
    brightest features, least values -0.29 and -0.20:
    [qh-code/chroma-master-scarab.txt](qh-code/chroma-master-scarab.txt),
    [qh-code/chroma-master-moth.txt](qh-code/chroma-master-moth.txt).
  - MEASURED, render pair, reference build `C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe`,
    the desktop's environment (`qh-code/render.py`; GPU fold; `STREHL_DECODE_THREADS=4`,
    `STREHL_READ_AHEAD_MB=1024`, `STREHL_PYRAMID_WORKERS=2` in both arms; a fresh cache each), green
    scarab capture `D:\StrehlCaptures\stack-1796516720085-650` (read only): default (89.5 s) against
    `STREHL_CARRY_RGB=raw` (74.4 s; peak working set 14.1 GB, peak commit 29.9 GB, lowest available
    17.8 GB), which differ only by the smoothing (`colour-carry.rs:99`, and the glint layer's copy,
    `glint-layer.rs:1555`). Control first: the Python mirror of the product run on the raw arm's master
    (taken to camera RGB and back) equals the default arm's master, median relative difference 7e-8 to
    7e-9, 97.2-97.6 % of samples within 1e-3 (the rest are the glint layer's and the highlight roll-off's
    pixels). Classes by the raw arm's luminance; the raw arm is unbiased but noisy, so the signed means
    carry the bias and the noise averages out (standard errors beside them). `chroma.py pair`:

    | crop (origin, size) | class | pixels | default: mean dOKLab x100 (L / a / b), chroma ratio | guided prototype |
    | --- | --- | --- | --- | --- |
    | elytra (4320, 2560), 1492 | bright side of a strong edge | 28 368 | -0.09 / +1.05 / -1.15, 0.669 | -0.03 / +0.22 / -0.27, 0.912 |
    | | dark side | 28 124 | +0.33 / -1.54 / +2.00, 1.288 | +0.11 / -0.17 / +0.39, 0.859 |
    | | flat (control) | 24 953 | +0.00 / +0.00 / -0.00, 0.997 | +0.00 / +0.00 / -0.00, 0.997 |
    | pronotum (3800, 900), 1500 | bright side | 22 717 | -0.11 / +0.92 / -1.15, 0.750 | -0.02 / +0.19 / -0.21, 0.941 |
    | | dark side | 19 465 | +0.32 / -1.35 / +1.84, 1.478 | +0.07 / -0.14 / +0.29, 0.973 |
    | leg on the ground (1900, 2900), 1500 | bright side | 16 324 | -0.04 / +0.55 / -0.62, 0.796 | +0.00 / +0.08 / -0.06, 0.967 |
    | | dark side | 12 703 | +0.29 / -1.17 / +1.21, 1.397 | +0.02 / -0.11 / +0.14, 0.989 |

    Standard errors 0.002-0.015. Colour noise on the flat class (OKLab a / b minus their 5 x 5 mean, x100):
    raw 0.31 / 0.29, default 0.095 / 0.091, guided 0.092 / 0.090 (elytra); the other crops alike. A third
    arm, smoothing ln(R/G) (`ratio`), removes about half the bias and smooths less. Camera R or B under
    -0.01: 0.4-1.5 % of dark-side pixels in the default, 0 in the guided arm. Outputs:
    [pair-scarab-elytra.txt](qh-code/pair-scarab-elytra.txt),
    [pair-scarab-pronotum.txt](qh-code/pair-scarab-pronotum.txt),
    [pair-scarab-leg.txt](qh-code/pair-scarab-leg.txt). Crops, 300 x 300 at master origin (5020, 3410)
    (the window of the elytra crop with the largest mean difference), linear master / 0.4357 (the
    master's display white), clipped, sRGB-coded; `-sat3`: colour differences from luminance tripled
    before that: [default](qh-code/scarab-x5020-y3410-s300-default-sat3.png),
    [raw](qh-code/scarab-x5020-y3410-s300-carryraw-sat3.png),
    [guided](qh-code/scarab-x5020-y3410-s300-guided-sat3.png) and the same without `-sat3`. By eye at
    native scale the difference is slight even with colour tripled: the bias is a 1-2 px rim of about
    one OKLab JND (2 x100) at most, averaged over the rim.
- Cause: VERIFIED to the line: red and blue are rebuilt as green plus a Gaussian of their difference
  from green. Under shading the three channels scale together, so the difference scales with the light
  and the Gaussian carries the bright side's difference across the edge.
- Proposed fix: smooth the colour difference only among neighbours of like brightness: the same
  Gaussian with each neighbour weighted by `exp(-(ln G_n - ln G)^2 / (2 * 0.25^2))` (cross-bilateral on
  green, the prototype `guided` in `chroma.py`), in `colour_carry::smooth_chroma` and
  `smooth_chroma_where`. Switch `STREHL_CHROMA_FILTER=guided`, default `smooth` (today's bytes). The
  measured filter (`STREHL_CHROMA_FILTER=measured`, built, off) is the other road and keeps colour where
  the half-stacks agree; it was not measured at edges.
- Expected gain: MEASURED on the render pair, the edge bias falls 4-10x (bright side chroma kept 0.91-0.97
  of the raw arm's against 0.67-0.80 today; the dark side's lent colour 0.86-0.99 against 1.29-1.48)
  while flat colour noise stays where it is (0.092 against 0.095). On the synthetic shading edge of
  sigma 0.7 px the rim's R/G error falls from +56 % to -10 %. Invisible at 2546 px (a 3.7x reduction
  puts the 1-2 px rim inside one output pixel); at native scale and in the full-size HDR export it is
  about one JND of colour along every sharp edge of the subject.
- Cost and risks: a 7 x 7 weighted sum instead of a separable one on two planes at the write: a few
  seconds on a 60 MP master on the CPU (not timed; rule 51 applies). Where green is noisy (deep
  shadow) the weights follow noise and smooth less.
- Control: the mirror of the product equals the product (synthetic digits, and the render pair's own
  control below); the flat-region noise is the control for the fix; the 0.00 % in the ground and far
  subject is the census's control.
- Known ground: the smoothing's loss of fine colour is recorded (DI A9: keeps 0.62 / 0.28 / 0.08 of
  colour signal; 4S item 3: the measured filter, red error 82 % -> 12 %, built, off; "residual coloured
  rim, coloured glint specks" at 3.5-10 px, DI A19, open). The edge bias at 1-2 px, its sign, the
  negative channels it writes, and that glints are exact are not recorded. New.
- Confidence: high that the bias exists and that the guided filter removes most of it without losing
  noise reduction (render pair with its mirror control, three crops). Low that the owner sees it: about
  one JND, 1-2 px wide, native scale only. A blind native-scale pair on the owner's display, and the
  same pair on a second subject (the moth), would settle whether it is worth a default.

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

### qh-code-06: the ground key keeps a grey collar the width of its protecting disc

- Where: develop (the ground key, `BackdropKey::Ground`, the desktop's default key on a dark ground),
  and the engine's photograph (`tone-ground.rs`, the same construction at quad scale).
- What is lost today: around every outline on the black ground there is a band about 10-20 px wide
  (at 9504 px) that keeps the ground's own level and the subject's glow, then a fast fade to pure
  black: a grey collar that hugs the silhouette. On the dragonfly it reads 0.36 nits at 3-6 px, 0.27 at
  6-10 px and 0.11 at 10-16 px, against 0 a little further out. Widening the key's softness cannot
  move it.
- Evidence:
  - VERIFIED to the line. The key's light is the healed luminance over the pedestal, blurred (sigma
    3/9504 of the long edge), then its maximum over a disc of radius 8/9504 of the long edge
    (`neighbourhood.rs:394-451`, supports `:19-24`, `:58-68`): a fixed dilation of the subject's light by
    up to 17 px. Membership `m` (`recipe-finishing.rs:324-347`) is 0 wherever that light is above
    `T * 2^softness`, and the output is `v * (1 - m)` on the sample **including the pedestal**
    (`neighbourhood.rs:546-563`). So every ground pixel within the disc's reach of the subject keeps its
    whole value, the pedestal included, whatever the softness (softness only spreads `m` between T and
    T x 2^s, and the dilated light there is many stops over both). The threshold itself is read only on
    blocks whose eight neighbours are ground (`ground-key.rs:372-427`), 32 px or more from the subject.
  - MEASURED, `qh_code_ground_key_collar` (`crates/strehl-edit/src/qh-code-tests.rs`; `cargo test
    --locked -p strehl-edit --release --lib qh_code_ground_key_collar -- --ignored --nocapture`, with
    `QH_FULL_MASTER` and `QH_REGION`): the whole master loaded (the key's supports scale with the long
    edge), the key measured as the desktop measures it (`measure_ground_key`), a region developed with
    it, default recipe; developed light in nits (203 = white) of open-ground pixels (not enclosed by the
    subject) by distance from the outline (pixels over 4 T above the pedestal):

    | master, region | distance px | unkeyed | today | of it the pedestal | proto 1 | proto 2 |
    | --- | --- | --- | --- | --- | --- | --- |
    | dragonfly `strehl-1795715293316-42828-0`, (1000, 2000) 2000 px | 3-6 | 0.368 | 0.365 | 0.139 | 0.211 | 0.165 |
    | | 6-10 | 0.274 | 0.266 | 0.135 | 0.117 | 0.021 |
    | | 10-16 | 0.226 | 0.114 | 0.065 | 0.043 | 0.007 |
    | | 16-24 | 0.198 | 0.013 | 0.004 | 0.008 | 0.003 |
    | | 48-96 | 0.158 | 0.000 | 0.000 | 0.000 | 0.000 |
    | library `strehl-1796501579584-8236-0`, whole frame | 3-6 | 0.116 | 0.115 | 0.039 | 0.074 | 0.070 |
    | | 6-10 | 0.089 | 0.087 | 0.038 | 0.046 | 0.034 |
    | | 10-16 | 0.068 | 0.045 | 0.022 | 0.021 | 0.012 |
    | green scarab `strehl-1796517716087-30520-0`, (1900, 2900) 1500 px | 6-10 | 0.029 | 0.026 | 0.010 | 0.014 | 0.011 |
    | | 10-16 | 0.015 | 0.008 | 0.004 | 0.004 | 0.002 |

    Proto 1: the same key, the pedestal subtracted from the sample before `(1 - m)`. Proto 2: the
    membership from each pixel's own blurred light (no disc maximum), applied to the sample less the
    pedestal. Control, what each takes from the subject's own edge (subject pixels within 3 px of
    ground): dragonfly 1.964 unkeyed, 1.964 today, 1.808 proto 2 nits (-8 %, the pedestal); library
    6.924 / 6.924 / 6.875 (-0.7 %); scarab 0.400 / 0.400 / 0.383. Outputs
    [p2-collar-dragonfly.txt](qh-code/p2-collar-dragonfly.txt),
    [p2-collar-lib8236.txt](qh-code/p2-collar-lib8236.txt),
    [p2-collar-scarab.txt](qh-code/p2-collar-scarab.txt). Crops, 400 x 400 at master origin (2450, 2750),
    developed light / 2 nits, clipped, gamma 1/2.2 (a lifted view, the same for all three; the collar is
    near black on a normal display and visible in a dark room and on an HDR display):
    [unkeyed](qh-code/dragonfly-x2450-y2750-s400-collar-unkeyed.png),
    [today](qh-code/dragonfly-x2450-y2750-s400-collar-today.png),
    [proto 2](qh-code/dragonfly-x2450-y2750-s400-collar-proto2.png).
- Cause: VERIFIED to the line and by the prototypes: about a third of the collar is the ground's own
  level (the pedestal, kept because the key multiplies the sample, not the sample over the pedestal),
  two thirds the subject's glow inside the disc's reach (kept because the disc protects it whatever its
  level). Part of the pedestal itself is the per-frame zero clamp (section 4, A20).
- Proposed fix: two changes, each behind its own switch.
  1. Key the light over the ground: `o = (v - pedestal) * (1 - m) + ...` with the pedestal removed as a
     neutral offset everywhere the key acts (`GROUND_KEY_PEDESTAL=subtract`, default `keep`). On the
     subject it is a black-point shift of the ground's level (0.14 nits on the dragonfly).
  2. Let the disc protect only the subject's outline: membership from the pixel's own blurred light
     where the disc's light exceeds it by more than the softness, i.e. `m = max(m(disc), m(own) * g)`
     with `g` easing in a few pixels past the outline (`GROUND_KEY_DISC=outline`, default `full`).
     Proto 2 is the extreme form (no disc at all). The engine's `tone-ground.rs` has the same
     construction and takes the same switches.
- Expected gain: the collar at 6-16 px falls 3-10x (dragonfly 0.27 -> 0.02 and 0.11 -> 0.007 nits with
  both); the far ground stays exactly black (unchanged).
- Cost and risks: none in time. The disc exists to keep faint subject edges (hairs, a translucent wing
  edge) from being keyed out: proto 2 takes 8 % of the dragonfly's edge light, mostly the pedestal; the
  outline form keeps the disc's protection on the subject's own pixels. Enclosed ground seen through a
  wing (membrane cells) is subject light at the ground's level: neither prototype is evaluated there
  (left out of the table), and the known proposal "key off on clear wing membranes" applies.
- Control: the far ground (48-96 px), 0.000 in every arm; the subject's edge light (above); a crop
  inside the wing first chosen by the window search showed proto 2 darkening the membrane, which is why
  enclosed pockets are excluded and why the outline form is proposed rather than proto 2.
- Known ground: the ground key (FX1, FR spec finish.md D1/D2), "ground key only where connected to
  measured ground" (proposed, 0-13 % of keyed pixels unconnected), "key off on clear wing membranes"
  (proposed). The collar's mechanism (the disc keeps the pedestal and the glow, softness cannot reach
  it) is new; the other lane's observation (0.1-0.4 nits at 3-32 px) is reproduced.
- Confidence: high on the mechanism and the numbers; medium on the fix's look (an owner's pair on the
  dragonfly and the moth at native scale, HDR, would settle the outline form's width).

### qh-code-07: a straightened crop resamples the picture a second time with Catmull-Rom

- Where: export (any export with a crop turned by a non-zero angle).
- What is lost today: a straightened crop loses fine detail that a straight crop keeps: on the scarab
  0.87 / 0.69 / 0.56 of the luminance power at 0.25-0.35 / 0.35-0.45 / 0.45-0.5 cycles/px, on the
  moth 0.93 / 0.90 / 0.84.
- Evidence:
  - VERIFIED to the line: `Geometry::Turned` samples the scene-linear master with `catmull_rom`
    (`export-pipeline.rs:104-129`, `resample.rs`) at every output pixel: a second interpolation after the
    engine's placement pull, which is not composed with it.
  - MEASURED, `qh_code_dump_full_size_renditions` (`qh-code-tests.rs`) then `ideas.py` part 4: the
    central 80 % of each 1492 px crop exported straight and turned by 0.5 degree, sRGB SDR, default
    recipe; radial power spectrum of the luminance (Hann window), turned over straight by band:

    | crop | 0.05-0.15 | 0.15-0.25 | 0.25-0.35 | 0.35-0.45 | 0.45-0.50 cycles/px |
    | --- | --- | --- | --- | --- | --- |
    | green scarab (4320, 2560) | 1.010 | 0.981 | 0.869 | 0.686 | 0.563 |
    | sunset moth (2400, 1000) | 1.007 | 0.989 | 0.933 | 0.902 | 0.842 |

    Outputs [ideas-scarab.txt](qh-code/ideas-scarab.txt), [ideas-moth.txt](qh-code/ideas-moth.txt).
  - DERIVED: Catmull-Rom's power transfer averaged over sub-pixel offsets in both axes is 0.898 /
    0.635 / 0.346 at 0.2 / 0.3 / 0.4 cycles/px; Lanczos 3's 1.051 / 0.956 / 0.503.
- Cause: VERIFIED to the line; the measured loss is milder than the derived average because real
  content's power within each band sits at its low end.
- Proposed fix: sample the turned crop with the clamped Lanczos 3 the resize already has
  (`resample.rs`, `STREHL_LANCZOS_CLAMP`), switch `STREHL_TURN_RESAMPLER=lanczos3`, default
  `catmull-rom` (today's bytes); or, better, hand the angle to the engine so that the rotation is
  composed into the placement pull and there is one resample (a re-render).
- Expected gain: at 0.3 cycles/px about 0.96 against 0.64 of the power (DERIVED); not measured on a
  real export.
- Cost and risks: Lanczos 3 rings a little more beside glints (the clamp exists for that); negligible
  time.
- Control: the straight crop of the same window is the reference; the 0.05-0.15 band reads 1.007-1.010
  (no loss where none is expected).
- Known ground: the export's resize filters (FX1) and the engine's "one resampling pass" rule
  (ARCHITECTURE 7); the straightened crop's second pass is not recorded. New.
- Confidence: high that it loses detail when used; low on its cost to the owner: no straightened crop
  was found in the library's edit files (`result.strehl-edits.json`, 19 photographs). Ask whether the
  owner straightens.

## 3. Negatives: looked at and found clean

- **Pyramid phase and borders** (`pyramid.rs:288-519`). REDUCE samples at `2x` with the 5-tap kernel,
  EXPAND's even phase is `[1,6,1]/8` and its odd phase `[1,1]/2`, both unit DC and exact on a ramp;
  borders replicate in both. No half-pixel offset between levels: VERIFIED by reading, and pinned by
  `reduce_and_expand_preserve_a_constant_exactly` and `expand_reproduces_a_linear_ramp`.
- **f32 accumulation over a stack** (`fold.wgsl:528-543`, `pyramid.rs:2201-2229`). One f32 add per frame
  per element; with the restoration's two half-stacks there is a single chunk, so a half-stack of up to
  about 200 planes sums into one accumulator. Worst-case relative rounding N x 2^-24 = 1.2e-5, typical
  sqrt(N) x 2^-24 = 8e-7, against a per-coefficient noise of several per cent: DERIVED negligible.
- **Highlight companion variance** (`highlight-fusion.rs:2647-2660`). The injected model on the
  companion's own sample times k^2, blended by the squared weights; pinned by
  `the_variance_is_the_injected_model_on_each_sample`. Clean. (Ladder rungs' shot noise is under-counted
  by the rung ratio, which the code says at `:3752-3755`; known ground, FX2 review.)
- **u16 rounding of gathered samples** (`align_cmd.rs:3794-3797`, `:4951`, `fold.wgsl:742-749`). Rounding
  to one raw DN with read noise of one to a few DN per frame is self-dithered; its error (0.29 DN rms per
  frame) averages over the frames. DERIVED negligible. (The zero clamp that follows it is A20, below.)
- **Resampling count in the engine.** Placement, cover scale, lateral colour and its per-capture
  refinement are one composed transform and one Catmull-Rom pull per site (`align_cmd.rs:4458`, `:4860`,
  `optics.rs:358`); four-shot assembly reads integer offsets and compensates sub-photosite residuals to
  first order (`pixel-shift.rs:1215-1252`), no resample; site lift is an exact Haar step; the
  restoration and the chroma step are filters, not resamples. VERIFIED by reading. Exceptions: ladder
  rungs (qh-code-04) and a straightened crop at export (ideas, below).
- **Restoration in the square-root domain** (`optical-restore.rs:2895`, `:2924`). A linear filter
  between `sqrt(v + 25)` and its square shifts the mean by the change in the square-root-domain noise
  variance, `sigma^2 / (4 (S + 25))` before against after. At S = 4000 DN with sigma^2 = 1000 DN^2 and a
  noise rise of 2x: +0.06 DN; on the ground under +0.01 DN. DERIVED negligible.
- **AVIF signalling** (`avif.rs:120-306`, `:355-379`). Kr/Kb match the signalled matrix (BT.709 for sRGB
  and P3, BT.2020 NCL for Rec.2020), full range in the AV1 header and in `nclx`, 4:4:4 flags, H.273
  full-range chroma centre 512; PQ constants are ST 2084's (m1 2610/16384, m2 2523/32, c1 3424/4096,
  c2 2413/128, c3 2392/128); the gain map uses the identity matrix with 4:4:4. VERIFIED by reading.
- **Mitchell resize** (`resample.rs`). Taps renormalised per output (a constant stays constant), support
  widened by the ratio (anti-aliased), unclamped, HDR in linear nits. Clean; its order against the tone
  is finish.md D5's question (stopped), not re-opened here.
- **Device against host arithmetic.** No kernel admits a tolerance; the gather's `quantize` mirrors the
  host's round-half-away and clamp; the device's black handling equals the host's at every stage
  (`fold.wgsl:787`, `:812`, `:1253` against `align_cmd.rs:4569`, `:4951`, `merge_cmd.rs:5022`). What
  is not pinned by its own device test (`assemble`, `mhc`, `gather`, `extract`, `variance`, fusion)
  rests on the end-to-end byte comparisons in ARCHITECTURE.md 9. No defect found; a coverage gap noted.

### Second-pass negatives

- **The site lift's prediction (item 3).** Forward Haar over each colour's four site planes
  (`pyramid.rs:949-956`), prediction from the 3-tap gradient of the merged `LL` (`:996-1014`,
  `lh -= gx/4`, `hl -= gy/4`, `hh -= gxy/64`), inverse from the merged `LL` (`:1079-1098`), the hull
  clamp after the inverse per site plane (`:4932-4955`); all twelve lifted planes folded under the one
  green-luma weight map. Exact for a bilinear field (test T3) and pinned against the two-pass form
  (`pyramid-site-lift-tests.rs:124`). Its known failure, the glint's foot mispredicted (+28.7 % against
  +7.4 % on glint A), and the faint grid at extreme gain are recorded in its spec (section 8) and were
  accepted. Nothing new found; no failing input beyond the spec's.
- **Relief (item 4).** A local Laplacian on log2 of the hue-preserving norm (`relief.rs:790-834`), off by
  default (`recipe.relief` 0; the owner's presets do not set it). Its view and export agree within one
  code by test (`relief-tests.rs:388-463`); the downsampled overview builds its own field with fewer
  levels (a view-only difference, like qh-code-03). Not used by the owner; not pursued.
- **The engine's photograph and the stored photograph (item 5).** `result.tiff` is RGB16 with a
  horizontal predictor and Deflate (`image_out.rs:751-816`, lossless, pinned by
  `the_compressed_photograph_is_the_same_pixels_and_tags`); its codes are `(x*65535 + 0.5)` with no
  dither (16 bit: no banding at any level a display shows). The master stays RGB32Float uncompressed
  (`strehl-edit/src/image.rs:666-696`); no path replaces it with a narrower one; the desktop develops and
  exports from the master and falls back to the photograph only when the master is missing
  (`strehl-ui/src/edit-workspace.rs:487-493`), in which case HDR export is refused. A reload loses
  nothing.
- **The gain map's mathematics (item 6).** `g = log2((h/203 + k)/(s + k))`, k = 1/64 stored as the
  rational 262144/2^24 and the map computed from the rounded value; per-channel min/max placing 0 stops on
  an integer code; gamma 1; 10-bit codes; ISO 21496-1 offsets equal to k and the alternate headroom from
  the content's maximum (`avif-gainmap.rs:137-299`). The forward formula matches the standard's decode;
  `the_map_gives_back_the_hdr_rendition` holds it to half a code. The map is computed against the
  unquantised SDR base, so the base's own coding error reaches the HDR reconstruction; recorded
  (`:28-29`; known ground "gain map closed loop", proposed). Nothing new.
- **JPEG (item 6).** `image` 0.25.10's `JpegEncoder` at the export's quality (`export.rs:652-655`);
  VERIFIED on a written file (`strehl-cli develop` of the scarab crop to JPEG at quality 90, SOF0 parsed):
  baseline, 8 bit, every component sampled 1 x 1, i.e. 4:4:4, no chroma subsampling. The 16 -> 8 step
  rounds (`dither.rs:66-71`; TPDF only with `STREHL_DITHER=tpdf`, refused on evidence earlier). Clean.
- **The lossless archive (item 8).** Five frames of the scarab capture restored from their `.straw`
  archives into scratch: each restored ARW's SHA-256 equals the hash the receiver recorded at capture
  time in the capture's `events.jsonl` (an independent record), and `strehl-raw-archive verify` on the
  whole capture (812 archives) reports every original byte verified
  ([verify-scarab.txt](qh-code/verify-scarab.txt)).
  VERIFIED exact.
- **The calibrated compact format "half a step of the noise" (item 8).** Its bins rebuilt from the code
  (`calibrated.rs:107-130`, k = 1, the profile's G1 model: 0.404 DN/e, read 1.334 DN): exact (width 1)
  up to 15 DN over black, width 3 to about 60 DN; the largest error is 0.32 sd at 20 DN, 0.24 at 40,
  0.31 at 100, 0.39 at 400, 0.46 at 2000. On real frames' black ground (`raw_dark.py`, three frames of
  the scarab capture, 11.2 M ground photosites a colour) the temporal noise is 1.28 / 1.35 / 1.46 DN
  (blue / red / green), the model with the ground's own light (about 1 DN, so +0.4 DN^2 of shot noise)
  1.47: the model does not overstate the shadows' noise, and the claim holds there; under 15 DN it is
  exact. Not measured: the 520 filled blue rows (variance 0.59 of the model, `profile` data), where the
  largest error would reach about 0.46 / 0.77 = 0.60 of their own noise near the top (ARGUED).
  [raw-dark-scarab.txt](qh-code/raw-dark-scarab.txt).
- **The white level (item 2).** The engine normalises by `white - black` (15360 - 512) and every
  highlight-fusion and ladder test is against the container (16383): the hand-over ramp runs 0.75-0.90
  of `16383 - black` (`highlight-fusion.rs:195-196`, `:1847-1851`), so on a fused stack (every owner
  capture with highlight groups) raw values between 15360 and 16383 are already replaced by the
  companion's and never reach the picture. What does rely on 15360: the picture's scale (a pin lands at
  1.069, a pure scale), the chroma roll-off's end `top = (white - black)/(16383 - black) = 0.9355` of the
  ceiling (`color.rs:291-306`; on a fused stack that is 0.9355 of the fused ceiling, the shortest
  rung's pin), the restoration's near-clip tile test at 0.80 of `white - black`
  (`optical-restore.rs:172`), the pixel-shift register's clip fraction (`pixel-shift-windows.rs:328`)
  and the noise model's range. If the sensor is linear to 16383, the cost is that the last 6.5 % under
  the ceiling is fully neutralised instead of none of it, and on an unfused stack a little more of the
  near-clipped highlights is treated as clipped: DERIVED small, and nil for fused pixels below the
  fused ceiling. Raising `white` to 16383 would move the picture's scale and every tile test; not
  proposed without a rig measurement of linearity per channel.
- **A20, the per-frame zero clamp (first pass idea).** On the real black ground (`raw_dark.py`) the
  ground's signed level is +0.8 to +1.2 DN over black at the base exposure (lamp spill), so the clamp
  adds only 0.15-0.20 DN (0.09-0.14 sd), and 0.30-0.34 DN on a shorter frame whose ground sits at
  +0.3 DN. Against the scarab's key pedestal (about 1 DN in green) that is up to a fifth of it, and the key
  removes it from the far ground; it survives only inside the collar (qh-code-06, proto 1 removes it).
  Dropped as its own entry.
- **The restoration's blue cutoff (item 1).** Every branch ties red and blue to green's cutoff by
  nominal wavelength (`optical-restore.rs:3240-3242`, core 427): blue is assumed 1.15x sharper than
  green, where the known measurement (4S item 9, S1 Q38: blue 0.78-0.87 of green's contrast against the
  model's 1.04-1.20) says it is not. MEASURED, render pair on the green scarab (reference build c19, the
  desktop's environment, `qh-code/render.py`; cutoffs given as `0.685,0.768,0.884`, today's rule,
  against `0.685,0.768,0.768`, blue at green's; 72.1 s and 74.1 s, peak working set 13.3 and 13.9 GB):
  the second arm's design gives blue more gain (system MTF assumed 0.64 against 0.68 at 0.2 cycles/px,
  the same target), yet in the finished master blue's band power moves by +0.6 / +0.5 / -0.4 / -0.8 %
  at 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.45 cycles/px (elytra crop (4320, 2560) 1492 px; the
  pronotum crop (3800, 900) 1500 px within 0.2-0.9 %), green within 0.4 %, flat blue noise 1.002x
  (`cutoff.py`, [cutoff-scarab.txt](qh-code/cutoff-scarab.txt)). The reason is downstream: the 1 px
  colour-difference smoothing rebuilds blue as green plus its blurred difference, so above about
  0.15 cycles/px blue's detail is green's whatever blue's own filter did. So the model's blue error
  costs nothing measurable in today's default; it would matter under `STREHL_CHROMA_FILTER=measured` or
  `STREHL_CARRY_RGB=raw`, which keep blue's own detail, and the measured per-channel transfer (item 9)
  should be built with those, not before. Other parts of the stage, traced (section 1.6): the noise
  gate is per sample from the injected model; there is no clamp to a local range, ringing is held only
  by the Gaussian target, the taper and the kernel window; glints are carried (the recorded cost, 13.5 %
  of the samples 3-8 px outside glints darkened by half, is in the code's own comment,
  `optical-restore.rs:365-379`); the convolution on the device is bit-identical to the CPU's.
- **The glint layer's weight cap (item 2).** The weight `min((max(s - kv v, 0) x 2^-10)^4, 1e30)`
  (`glint-layer.rs:136-139`, `:544-582`; device `fold.wgsl:1811-1840`) does saturate on a synthetic
  glint once its band-0 cell energy passes about 3e10 DN^2: failing input
  `qh_code_glint_weights_do_not_saturate_on_bright_glints` (strehl-cli, ignored): the in-focus frame's
  share falls from 0.88 to 0.16 between 1e5 and 1.5e6 DN, and passes at every amplitude with the scale
  2^-24 (default-off prototype switch `STREHL_GLINT_LAYER_SCALE_LOG2` on the branch;
  [p2-glint.txt](qh-code/p2-glint.txt), [p2-glint-proto.txt](qh-code/p2-glint-proto.txt)). But on a real
  ladder stack it does not happen: render pair of the sunset moth
  (`D:\StrehlCaptures\stack-1796648455445-2293`, 99 planes, two-rung ladder, fused ceiling 102x;
  branch build c08fb3400, the desktop's environment, 105.1 s and 104.4 s, peak working set 16.4 and
  16.8 GB) with the switch unset and at -24: the two masters are identical in every sample (0 of 60.2 M
  differ; 5 848 glints over 32x the median visible light, peaks and widths unchanged;
  [glint-pair-moth.txt](qh-code/glint-pair-moth.txt)). The reason, VERIFIED: the energies the layer
  reads are the depth tap's, and by default (`STREHL_DEPTH_PASS` unset, windows-first) the tap measures
  member 1's green luma before highlight fusion (`merge_cmd.rs:8199-8202`; the log's "depth map:
  measured from member 1 of every group"), which cannot exceed the container. Under
  `STREHL_DEPTH_PASS=fused` the tap reads the fused luma and the cap would bind; the prototype scale is
  the fix if that pass is ever made the default. Not tested: what the layer does inside a glint whose
  member-1 core is a pinned plateau (no fine-band energy inside it, so its weight comes from its rim);
  the agent trace argues a darker interior, unshown.

## 4. Ideas not tested, with the test that would settle each

- **A20, the per-frame zero clamp after black** (known ground, S2 A20, never tested). Every plane is
  clamped at zero after black in every frame (`merge_cmd.rs:5022`, `align_cmd.rs:4952`,
  `fold.wgsl:787`) except the four-shot assembly (`align_cmd.rs:4569`), so a signal-free photosite
  reads about 0.4 sigma high and the merge averages that bias in rather than out. The masters' baseline
  black (0.00023 of the normalised range on the moth, about 3.7 raw DN) absorbs it on the ground; in the
  deep shadows of a subject it compresses the toe. Test as written in survey 2: mean of a dark patch
  per channel in a one-plane render against the signed mean of the same photosites from the RAW, flat
  control first; then the same through a 99-plane render with `native-signed-black` compiled in.
- **10-bit PQ without dither** (`avif.rs:263-274`). A smooth defocused gradient at 5 to 50 nits has a PQ
  code step of 1.0 to 1.4 % of luminance; quantizer 1 keeps the treads. Test: export a defocused crop
  as HDR AVIF, decode, count 8 px treads; repeat with a one-code TPDF before the rounding.
- **YCbCr against identity coding for 4:4:4 AVIF.** Rounding Cb and Cr to integers moves B' by up to
  0.94 code and R' by up to 0.74 code (Rec.2020), no dither; the identity matrix (GBR) codes R'G'B'
  directly. Test: encode and decode a master crop both ways at quality 100, dE ITP against the source,
  and the file sizes.
- **The HDR view is not the HDR export.** The desktop scales by the largest channel to the display's
  peak (`hdr-display.wgsl:60-66`); the export blends toward grey at the recipe's peak and codes PQ
  (`avif.rs:232-242`). Test: a glint field above the display's peak, screen capture of the view against
  the decoded export at the same zoom.
- **A straightened crop is a second resample** (`export-pipeline.rs:104-129`, Catmull-Rom on the master,
  after the engine's placement pull). Test: slanted-edge MTF of an export at 1 degree against 0 degrees
  on the same crop; a windowed sinc or composing the rotation into the engine's placement would remove it.
- **SDR sharpening near white** (`sharpen.rs:141-146`, then `export.rs:480`). The one gain per pixel can
  reach 2x and the encoder then clamps channels one by one, so a sharpened pale highlight loses its hue.
  The owner's presets sharpen only HDR exports. Test: an SDR Web export of a glint field, the share of
  sharpened pixels with a channel at 1.0 and their hue change in OKLab.

### Second pass: the ideas above, settled

- **SDR sharpening near white: dropped, measured small.** `qh_code_sdr_sharpening_near_white`
  (`qh-code-tests.rs`): the Web preset's sharpening on an SDR export pushes 0.73 % (moth) and 0.13 %
  (scarab) of visible pixels over 1 in some channel; the encoder's per-channel clamp then turns their
  hue by OKLab dH x100 median 0.45 / 0.14, p95 1.73 / 1.14, max 3.2 / 2.7 (about one just-noticeable
  difference at the p95). The owner's presets sharpen only HDR exports, where the grey blend
  (`hdr_gamut`) follows instead of a clamp.
  [p2-sharpwhite-moth-x2400-y1000-s1492.txt](qh-code/p2-sharpwhite-moth-x2400-y1000-s1492.txt),
  [p2-sharpwhite-scarab-x4320-y2560-s1492.txt](qh-code/p2-sharpwhite-scarab-x4320-y2560-s1492.txt).
- **10-bit PQ without dither: dropped, measured nil on these subjects.** `ideas.py` part 1 on the
  full-size HDR renditions of both crops: no visible pixel is both on a gradient under 1/8 code per
  pixel and quieter than 0.3 code (0.00 % of visible pixels; the SDR 8-bit export, 0.00 % too). These
  stacks are in focus and textured over the whole subject; a subject with large smooth defocused areas
  would need the test again (the same script).
- **YCbCr against identity coding in AVIF: dropped, measured under one JND.** `ideas.py` part 2: the
  product's BT.2020 YCbCr rounding at 10 bit gives dE ITP median 0.54 / 0.50, p99 0.98 / 0.87, max
  1.51 / 1.31 against the unrounded HDR light (moth / scarab); identity (GBR) rounding 0.34 / 0.32,
  0.78 / 0.66, 0.94 / 0.90. The difference, about 0.2 dE ITP, is under a just-noticeable difference and
  would cost file size (identity codes compress worse). Rav1e's own coding at quantizer 1 is not
  included.
- **The HDR view against the HDR export: dropped for these pictures, kept as a note.** The view scales a
  pixel by `min(1, peak / max channel)` where the export blends toward grey at the recipe's peak; they
  differ only where a channel exceeds the peak: 0.000 % (moth crop) and 0.048 % (scarab crop) of pixels
  at the 1000-nit peak (`ideas.py` part 3). Glints only.
- **The second resample of a straightened crop: confirmed,** entry qh-code-07.
- **A20, the per-frame zero clamp after black: measured, dropped as its own entry:** 0.15-0.20 DN on the
  real ground at the base exposure; it survives only inside the ground key's collar (section 3,
  second-pass negatives, and qh-code-06).

## 5. Not reached

- The glint layer's own arithmetic (`merge_cmd/glint-layer.rs`: weights, ring, light conservation,
  blend) beyond its order in the write; the site lift's prediction step; the ensemble gate and the
  gate floor (examined in earlier rounds).
- The restoration's design (spectra, cutoff fit, target choice, taper) beyond the square-root domain's
  bias; the stored-fit and member-plan logic.
- The neighbourhood stage (heals, ground key matte, ground spots, Relief), regions and spatial
  treatments, the learned development; the engine's own photograph path (`image_out.rs`
  `develop_pixel`, `tone-ground.rs`), which the desktop does not export from.
- The gain-map export's mathematics beyond reading (`avif-gainmap.rs`); JPEG chroma subsampling of the
  `image` crate (not verified in this tree).
- `strehl-capture` (the host's exposure, the archive codecs `strehl-raw-codec`), the session paths, the
  estimator backend, axial colour and depth-guided fusion (off by default).

### After the second pass
- The glint layer inside a glint whose member-1 core is pinned (its weight from the rim only; argued
  darker interior, unshown), and its NaN propagation at gather edges (a test asserts it).
- The restoration's ringing at sharp silhouettes measured against restoration off (the stage has no
  local clamp; the known cost beside glints is in its comment), and its tile plan and stored-fit logic.
- The ladder's under-counted rung shot noise (said in the code, FX2 review) as a picture cost.
- The engine's own tone placement (`tone-subject.rs`) and its black point against the ground key's
  pedestal; regions and spatial treatments; the learned development.
- The calibrated format on the filled blue rows (argued 0.60 of their noise at the top) and on real
  frames end to end (`strehl compact --apply` on a scratch copy of a finished capture: not run, it
  needs a copy of a whole capture).
- `strehl-capture`'s own exposure and timing, the sessions, the estimator backend, axial colour and
  depth-guided fusion (off by default).

## 6. Kept on disk and how to rerun

- Scratch `C:\strehl-scratch\impl\qh-code\` holds only test logs and drafts (81 KB). Deleted once their
  numbers were recorded: the cargo target (2.4 GB), the render pair (1.6 GB: both masters, photographs
  and caches), the master crops and the test buffers. To rebuild a crop, read the master with
  `tifffile.memmap` at the origin and size given in the entry and write it with the master's
  `ImageDescription` (as done here); to rebuild the pair, `render.py scarab-default <capture>` and
  `render.py scarab-carryraw <capture> STREHL_CARRY_RGB=raw`.
- Tests on the branch, run by hand (all `#[ignore]`; the real-crop ones read `QH_MASTER_CROP`, a crop
  written as in section 2's evidence, and `QH_OUT`):
  `cargo test --locked -p strehl-edit --release qh_code -- --ignored --nocapture --test-threads=1` and
  `cargo test --locked -p strehl-cli --release --lib qh_code -- --ignored --nocapture`
  (NASM on `PATH` or in `NASM`; the lean environment of the brief).
- Scripts in [qh-code/](qh-code/): `chroma.py` (synthetic, soft, pair), `chroma_master.py`, `ladder.py`,
  `sharpen_crops.py`, `render.py`.

### Second pass: kept and rerun

- Renders of the second pass (scarab cutoff pair with c19; moth glint pair with the branch build
  c08fb3400, which adds only the default-off switch `STREHL_GLINT_LAYER_SCALE_LOG2`), the restored RAWs,
  the master crops, the dumps and the branch build were deleted once their numbers were recorded.
  Scratch keeps logs and drafts only.
- New scripts in [qh-code/](qh-code/): `crop.py`, `ideas.py`, `cutoff.py`, `glint_pair.py`,
  `raw_dark.py`; `render.py` now takes `QH_CLI` for the build and the coordinator's floors (27 GB to
  start, stop under 5 GB or when the owner is back).
- New tests (ignored): in `qh-code-tests.rs` `qh_code_dump_full_size_renditions`,
  `qh_code_sdr_sharpening_near_white`, `qh_code_ground_key_collar` (`QH_FULL_MASTER`, `QH_REGION`,
  optional `QH_OUT`); in `glint-layer.rs` `qh_code_glint_weights_do_not_saturate_on_bright_glints`.

### Third pass: the coverage scale (`--cover=scale`, the default) against `--cover=crop`

**Verdict: a negative with a small residual. The default does not resample the finished picture a
second time; the coverage scale rides in the one gather resample every frame already pays. Against
the crop arm it costs 2-5 % of amplitude at 0.3-0.4 cycles per scene pixel at native scale, mostly
through the restoration's own choice of target, and nothing at the Web size. Keep `scale`; no fix
proposed.**

- **Mechanism, VERIFIED to the line.** `cover_or_explain` (`align_cmd.rs:3032-3112`) bisects the
  largest `k <= 1` for which every placed frame covers the reference grid with a 3 px margin
  (`COVER_MARGIN_PX`, `:3128`), then `fit_to_cover` composes `S_k` (a scale about the plane centre)
  into every frame's placement (`:5361-5390`). That placement is the one transform of the per-site
  Catmull-Rom pull (`align_cmd.rs:4458`, `:4860`; on the device the same f64 pulls), together with the
  lateral colour and its refinement: one resample per frame, in linear light, before the fold, the
  restoration, the chroma step and the ground key. The code says so (`:3033-3042`: "folded into one
  matrix and paid in one resample"). `--cover=crop` (`STREHL_COVER=crop`) composes nothing and windows
  the output to `k W x k H` (`:3057-3075`); `skip` is a measurement control. The desktop passes
  `--cover=crop` only when the "Shared coverage crop" box is ticked (`strehl-ui/src/jobs.rs:1056-1058`,
  `controls.rs:144`; default off, `jobs.rs:470`). The factor on the owner's stacks, from the library's
  render logs: 0.9907 (green scarab), 0.9932 (sunset moth), 0.9862 (dragonfly), 0.9905 (8236); the
  close-up of night 11: 0.9872.
- **What the ground says.** SYNTHESIS facts 1274, 1289, 1402, 1419, 1459, 1834 and
  `docs/research/cover-default.md` (CLOSED: keep `scale`): on single-shot A7C II stacks dropping the
  scale recovered nothing (M112, -0.0030 dex, 8 of 9 stacks), because any non-integer sampling phase
  pays nearly the full interpolation price and the warp is non-integer anyway; `crop` passed an exact
  identity test but failed the shipping gate on a boundary-local level excess of up to 2.61 % that
  needs a 256 px inset. New here: the first measurement on A7CR four-shot stacks, where assembly is
  integer and the restoration measures the result.
- **Render pairs, MEASURED** (reference build c19 in place, the desktop's environment,
  `qh-code/render.py`; the coordinator's floors; one arm `STREHL_COVER=crop`, nothing else different;
  the close-up with `STREHL_READ_AHEAD_MB=2048` in both arms):

  | pair | wall s (scale / crop) | peak working set GB | output | restoration target |
  | --- | --- | --- | --- | --- |
  | green scarab `D:\StrehlCaptures\stack-1796516720085-650` | 83.8 / 74.0 | 14.1 / 13.4 | 9504 x 6336 / 9412 x 6276 | 0.55 / 0.53 px |
  | close-up `night11\product\stack-1797591159745-115392` | 71.5 / 64.2 | 15.9 / 16.2 | 9504 x 6336 / 9380 x 6252 | 0.70 / 0.70 px |

  `cover.py` (luminance radial power spectra, Hann window, compared in scene units: the crop arm's
  pixels; each arm normalised by its own 0.05-0.15 band; three 1024 px squares on the subject chosen by
  texture, the flattest subject window, and a placebo that resamples the crop arm by `1/k` with
  Catmull-Rom onto the scale arm's grid). Scale over crop / placebo over crop:

  | pair, square (crop-arm origin) | 0.15-0.25 | 0.25-0.35 | 0.35-0.45 cycles per scene px |
  | --- | --- | --- | --- |
  | scarab (4096, 2176) | 1.010 / 0.967 | 0.966 / 0.858 | 0.821 / 0.673 |
  | scarab (3968, 3456) | 0.990 / 0.964 | 0.973 / 0.852 | 0.961 / 0.653 |
  | scarab (3968, 896) | 1.015 / 0.962 | 0.982 / 0.842 | 0.909 / 0.643 |
  | scarab, flattest subject window (noise) | 1.072 / 0.956 | 1.099 / 0.766 | 1.102 / 0.491 |
  | close-up (2816, 4864) | 1.042 / 0.965 | 0.973 / 0.848 | 0.855 / 0.662 |
  | close-up (1664, 4096) | 0.995 / 0.969 | 0.938 / 0.861 | 0.703 / 0.685 |
  | close-up (3968, 5120) | 1.069 / 0.965 | 0.907 / 0.837 | 0.674 / 0.642 |
  | close-up, flattest window (noise) | 1.140 / 0.964 | 0.986 / 0.858 | 0.978 / 0.700 |

  At the Web size (each master developed to 2546 px, Mitchell, sRGB, default recipe; both arms come out
  2546 wide over the same field of view; bands in the crop arm's Web pixels) scale over crop is 0.990 /
  1.001 / 1.026 and 1.004 / 1.004 / 0.997 (close-up), 1.040 / 1.065 / 1.093 and 1.043 / 1.064 / 1.099
  (scarab) at 0.15-0.25 / 0.25-0.35 / 0.35-0.45: no loss. Outputs
  [cover-scarab.txt](qh-code/cover-scarab.txt),
  [cover-close.txt](qh-code/cover-close.txt).
- **Reading.** The placebo, a real second resample, costs 0.84-0.86 of the power at 0.25-0.35 and
  0.64-0.69 at 0.35-0.45 everywhere and halves the noise's top band; the default costs far less on the
  scarab (0.97-0.98 and 0.82-0.96) and nothing on its noise (1.10), so it does not behave like a
  separate resample. On the scarab the remaining top-band difference matches the restoration's
  choice: the scale arm measured a softer system (green blend transfer 1.04 against 1.12) and the SAFE
  budget took a target of 0.55 against 0.53 px, which alone predicts 0.975 / 0.945 / 0.90 of the power
  at 0.2 / 0.3 / 0.4 (DERIVED). On the close-up, with equal targets, the difference sits above
  0.35 cycles per scene px, where its fitted diffraction cutoff is 0.45-0.47: there is almost no optical
  signal left to lose, and the noise windows read 0.98-1.14. Matched native crops (300 px of the crop
  arm, 303-304 px of the scale arm, the same display transform):
  [scarab crop](qh-code/cover-scarab-crop-x4458-y2538-s300.png),
  [scarab scale](qh-code/cover-scarab-scale-x4502-y2562-s303.png),
  [close-up crop](qh-code/cover-close-crop-x3178-y5226-s300.png),
  [close-up scale](qh-code/cover-close-scale-x3220-y5296-s304.png): I could see no difference.
- **Options and costs, if the residual were wanted back.** (1) `crop` as the default: 1-1.4 % fewer
  pixels a side (9412 or 9380 against 9504 wide; the Web preset's 2546 px and the site's derivatives are
  all smaller, so nothing downstream breaks), but the recorded border blocker (level excess within
  256 px of the edge, cover-default.md) has not been re-measured on four-shot stacks and would have to
  be first. (2) Folding the scale into the fusion's resample: already the case. (3) A sharper kernel for
  this step: there is no separate step to give one. Proposed: none; keep `scale`. "Off" is today.
- **Item 4, other whole-picture resamples between the fold and the master: none found.** After the
  collapse the write only interleaves the planes and filters them (restoration, chroma step, glint
  blend, matrix); lens geometry is not modelled beyond the similarity; rotation and the lateral colour
  ride in the same placement; the lateral-colour refinement is measured on a preview pass and installed
  into the placements, not applied to the picture. The export's straightened crop (qh-code-07) and
  resize are the only later resamples.
- **Confidence:** high that there is no second resample (code and placebo); medium on the size of the
  residual (two subjects, three squares each; the restoration's own response is part of it).
