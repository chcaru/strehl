# Lane qh-export: delivery, from the developed photograph to the viewer's pixels (2026-12-18)

Brief: [README.md](README.md). Evidence: [qh-export/](qh-export/) (scripts, `results/`, `crops/`). Branch
`impl/qh-export` from main a9f1e46c7. Research only: nothing in product code changed, nothing installed.
The site in the monorepo was read only: its scripts were not run; their settings were re-implemented in
scratch (`qh-export/site_chain.py`) and every output went to `C:\strehl-scratch\impl\qh-export\`. Nothing
in the site's tree, its staging folders, its manifest or any remote was written. The site branch
`site/sdr-from-strehl-export` was read with `git show`, not checked out.

## 0. Method, inputs, tools

- **Build.** `crates/strehl-edit/examples/qh-export-probe.rs` on this branch (main a9f1e46c7 plus the
  example; the library is candidate 19's code). It runs a master or a synthetic chart through
  `export_image` with a preset's settings, and writes the uncoded renditions that path codes
  (`gain_map_renditions`: SDR sRGB-coded display values; HDR nits in the preset's primaries, after
  resize and sharpening). Built with `cargo build --locked --release -p strehl-edit --example
  qh-export-probe` (lean environment, NASM from `%LOCALAPPDATA%\bin\NASM`; log showed Compiling
  strehl-edit and Finished).
- **Inputs.** The owner's presets, copied: Web (AVIF, Rec.2020, HDR, quality 100, speed 0, Mitchell to
  2546 px, sharpening 0.5 / 0.8 px / 0.016), HDR (AVIF, Rec.2020, HDR, quality 100, speed 2, full size),
  Print (TIFF, Display P3, disabled), Archive (disabled). No gain-map marks file exists, so no preset is
  marked "Both in one file". Photographs (read only): the sunset moth `strehl-1796591045375-41072-0`
  ("bfly", the owner's `butterfly-result-*` exports) and the green-gold scarab
  `strehl-1796517716087-30520-0` ("scarab"), each `master.tiff` with its `result.strehl-edits.json`,
  seeded with the measured ground key as the desktop does on open. A synthetic chart (`synth`,
  9504 x 6336 scene-linear on black: zone plate, 5 degree slanted squares, 1 / 1.5 / 2.5 px hairs,
  one-pixel glints at 8x white on a 0.05 body, a 0 to 0.02 ramp and a Gaussian falloff).
- **Metrics.** `ssimulacra2_rs` 0.5.2 (BSD-2) and `butteraugli-cli` 0.10.0 (BSD-3), installed into
  scratch. Controls run first on a 400 px crop of the owner's dragonfly Web export: identical 100.0 /
  0.0; the same crop rounded to 8 bits 97.76 / 0.0 (butteraugli in this tool does not see sub-8-bit
  differences); JPEG quality 20: 30.3 / 5.36; a 1 px shift: -16.1 / 26.3. So both fail on known-bad
  inputs, and both are fooled by misregistration and by a change of resampling kernel (direction:
  any different kernel scores as loss). Every pair below was checked for registration by phase
  correlation (all shifts under 0.08 px), and the kernel's own share is measured separately where it
  matters. ssimulacra2 reads PNG as sRGB at about 80 nits; HDR is scored through one fixed view
  (`hdr_to_sdr_view`: Rec.2020 nits to BT.709, 203 nits = white, clipped), so highlight errors above
  203 nits are not in those scores.
- **Decoders.** Every AVIF is decoded with libavif 1.4.0 (imagecodecs), the library family browsers use
  for AVIF; ffprobe and exiftool for tags.
- **Crops.** 400 px or smaller, origin and size in each `crops/*.txt`; one transform per panel.
  Overviews were for orientation only.

## 1. The delivery chain as it is

Every resample (R) and encode (E), in order.

**A. Strehl's export** (`export.rs`, `export-pipeline.rs`, `resample.rs`, `sharpen.rs`, `avif.rs`)

1. Develop at full size into an f32 buffer: HDR as light in nits in the output primaries; SDR as
   sRGB-coded display values, decoded to display-linear before any stage.
2. R1, only with a long edge: separable Mitchell (B = C = 1/3) or clamped Lanczos 3, support widened by
   the ratio, centre-aligned, in linear light, unclamped (`resample.rs`). Web: 9504 -> 2546 (3.73x).
3. Output sharpening, if set: unsharp mask on luminance coded in PQ (HDR) or sRGB (SDR), threshold-cored,
   one gain per pixel clamped to 0.5..2.
4. HDR: blend into gamut and under the peak (1000 nits), PQ-code; SDR: sRGB-code.
5. E1: YCbCr 4:4:4, 10-bit, full range, rav1e at quantizer 1 for quality 100 (`encoder_config`);
   nclx and the AV1 header agree; `clli` written (bfly Web: 1000 / 11 nits). JPEG: 8-bit, no dither
   (`STREHL_DITHER` off); PNG and TIFF: 16-bit with an ICC v2 matrix/TRC profile.
6. The Export view's preview (`export-preview.rs`) always renders the SDR domain, whatever the preset.

**B. The site as published** (monorepo `tools/photos/build_photos.py` on main,
`build_travel_assets.py`, `app/src/components/photography/MacroImmersiveGallery.tsx`)

1. Source: Strehl's full-size HDR export (PQ, Rec.2020). The Web preset's file is not used by the site.
   E1 above is the first encode; the site's is the second.
2. SDR sizes: ffmpeg (dav1d) decode; zscale PQ to linear with `npl=100`; BT.2020 to BT.709 in linear;
   `tonemap=hable:desat=0`; BT.709 OETF; R2 swscale Lanczos to 3200 px; 8-bit `rgb24`, no dither.
   R3: Pillow LANCZOS on the 8-bit sRGB-coded frame to 1600 and 640. E2: Pillow (libavif, aom 3.13.2)
   8-bit 4:4:4, quality 84 / 80 / 72, speed 4; tagged BT.709 primaries, sRGB transfer, BT.601 matrix,
   full range (checked with ffprobe and exiftool on a test encode).
3. HDR sizes (`hdrSizes`, 640 / 1600 / 3200): R4 ffmpeg Lanczos on the decoded PQ YCbCr 4:4:4 planes
   (light coded by PQ, not linear); E3 libaom `-crf 25 -cpu-used 8`, 10-bit 4:4:4, BT.2020 / PQ tags.
4. Download: a byte copy of the full HDR export (published: 39 to 61 MB).
5. The page: tiles are `<picture>` with a `(dynamic-range: high)` source for the HDR sizes and an `<img>`
   srcset of the SDR sizes, `sizes="(max-width: 760px) 95vw, 90vw"`. The lightbox
   (`FullscreenPhoto`) requests `large` (3200 px) only, SDR or HDR, with no srcset. R5: the browser
   scales the chosen file to the layout in display code space (ARGUED from browser behaviour, not
   measured here).

**C. The local site branch** (`site/sdr-from-strehl-export`, unmerged): the SDR sizes come from
Strehl's full-size SDR export, read by Pillow as 8-bit (10-bit codes rounded), R2' Pillow BICUBIC in
linear light per size, rounded to 8 bits, then E2 as above. HDR sizes and download as in B.

## 2. Entries, ranked by what the viewer loses

### qh-export-01: The site's HDR sizes blur and flatten fine texture (PQ-space resize, then crf 25)
- Where: site
- What is lost today: every visitor on an HDR screen gets the weakest file on the site. Hair, scale
  microtexture and the scarab's green grain are smeared into soft patches; fine bright detail is
  dimmed against its dark gaps. The large size is 0.88 MB (bfly) and 0.19 MB (scarab).
- Evidence: MEASURED. `site_chain.py` (the site's exact ffmpeg arguments) on fresh full-size HDR
  exports of bfly (speed 2) and scarab (speed 6), then `site_compare.py` and `hdr_decompose.py`
  against hdr.f32 resized in linear light (Mitchell). ssimulacra2 / butteraugli, view203:

  | file (large, 3200 px) | bfly | scarab |
  | --- | ---: | ---: |
  | site today (PQ-space Lanczos, crf 25, cpu-used 8) | 54.7 / 7.68, 0.88 MB | 64.4 / 7.65, 0.19 MB |
  | PQ-space Lanczos only, no encode | 70.6 / 7.26 | 78.0 / 7.05 |
  | linear Mitchell, crf 25, cpu-used 8 (encode only) | 63.7 / 3.93, 0.77 MB | 67.8 / 4.80, 0.16 MB |
  | linear Mitchell, crf 12, cpu-used 4 | 82.8 / 2.17, 1.75 MB | 84.7 / 2.77, 0.40 MB |
  | linear Mitchell, crf 6, cpu-used 4 | 90.6 / 1.17, 3.35 MB | 91.8 / 1.56, 0.81 MB |

  Medium (1600) bfly: site 36.5, crf 12 82.0, crf 6 90.7; thumb (640) site -9.6. Kernel control:
  linear Lanczos 3 against linear Mitchell alone scores 82.6, so part of the "PQ only" row is the
  kernel; against a linear Lanczos 3 reference the PQ-space resize scores 66.8 (green scales 57.0)
  and the site file 49.7, and the subject's mean light falls 3.5 % (resize) and 5.4 % (file)
  (`results/bfly-hdr-vs-linear-lanczos.txt`). On the chart, Lanczos on PQ codes leaves a 1 px bright
  hair at 2.1 against 24.1 in linear light (-91 %) and puts a 43 % bright overshoot on a dark-to-light
  edge (`results/synth-resample.json`). cpu-used 4 against 8: +0.5 to +1.5 points only.
  Crops: `crops/q5-bfly-hdr-large-hairs.png` (origin 2560, 1500, 200 px, 2x, view203),
  `crops/q5-bfly-hdr-large-scales.png` (1784, 708), `crops/q5-scarab-hdr-large-elytra.png`
  (1596, 1223): reference, site today, linear + crf 12.
- Cause: VERIFIED for the split: two stages of similar weight, the resize in PQ code space and the
  encoder setting. Each was isolated with the other held off.
- Proposed fix: resize HDR in linear light (in Strehl, see 03, or in the site's step: `zscale` to
  linear, scale, back to PQ) and encode at crf 12 (or 6 for the large) with cpu-used 4. In the
  site's `build_travel_assets.py`: change the `-vf` and `-crf` / `-cpu-used`; or take the sizes from
  Strehl.
- Expected gain: large +28 (bfly) / +20 (scarab) ssimulacra2 at crf 12; medium +45 (bfly).
- Cost and risks: bytes about 2x at crf 12 (bfly large 0.88 -> 1.75 MB; scarab 0.19 -> 0.40 MB),
  about 4x at crf 6. Encode time small (seconds). The view203 score does not see highlights over
  203 nits; an HDR screen look is owed.
- Control: the encode-only and resize-only arms (each must account for part of the loss: they do);
  phase-correlation registration under 0.08 px; the metric controls in section 0.
- Known ground: qh-ground 2.13 says nothing was measured on the site's derivatives or encoders. New.
- Confidence: high. Two pictures, both stages isolated, visible in crops. Raise it with a look on an
  HDR screen and a third subject.

### qh-export-02: The published SDR sizes are a tone map, not the desktop's picture
- Where: site
- What is lost today: SDR visitors (most of them) see Hable's curve, not Strehl's development:
  shadows lifted about 2.5x, the brightest tones cut to about 0.7, the falloff into the black ground
  turned into a grey haze around hairs.
- Evidence: MEASURED, `site_compare.py`, against Strehl's SDR rendition resized in linear light:
  linear-light ratio (site / Strehl) in bands of Strehl's luminance, large size:

  | band (linear) | 0.0005-0.005 | 0.005-0.02 | 0.02-0.08 | 0.08-0.3 | 0.3-1 |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | bfly | 2.55 | 1.50 | 1.05 | 0.74 | 0.68 |
  | scarab | 2.59 | 1.52 | 1.05 | 0.86 | 0.72 |

  ssimulacra2 of the whole large: bfly 7.0, scarab 43.5 (the encode alone: 88.3 and 90.4). The
  branch's large: 86.9 (bfly), with band ratios 0.94 to 1.04. Crops: `crops/q5-bfly-scales-large.png`
  (1784, 708, 200 px, 2x), `crops/q2-bfly-falloff-lift4.png` (640, 1760, 260 px, +4 stops: main's
  grey haze around the hair tips), `crops/q5-scarab-main-vs-ref-large.png` (1300, 1000, 380 px).
- Cause: VERIFIED that the chain's tone map produces it (the pre-encode frame scores the same as the
  file: 7.6 against 7.0). The split between Hable and the BT.709 OETF tagged as sRGB was not measured.
- Proposed fix: merge the branch (owner's decision, open since 2026-12-14), or better, 03.
- Expected gain: ssimulacra2 7 -> 87 (bfly large), 43.5 -> about 87 (scarab, DERIVED from bfly's
  branch result); the desktop's tones on the site.
- Cost and risks: the branch's own costs are recorded in `frontier-impl-2026-12-10/site-sdr.md`
  (an SDR export per photograph, numpy).
- Control: black ground stays black in both (main: 98.2 % of the reference's black pixels code 0,
  max 6; branch 99.8 %, max 2); registration under 0.05 px.
- Known ground: site-sdr (FR row 55) measured "0.82-0.85 of the light, 16-27 % less chroma". New here:
  the tone curve by band (it lifts shadows as well as dimming), the metric gap, two pictures.
- Confidence: high on the defect; the fix exists and waits for the owner.

### qh-export-03: Strehl should write the web ladder itself, from the master
- Where: export, site
- What is lost today: every site size passes two encoders, and the branch reads Strehl's 10-bit SDR
  file as 8 bits before resizing; HDR sizes are resized in PQ space (01). A ladder exported by Strehl
  would resize once in linear light from the f32 development and encode once per size, SDR and HDR
  from the same development.
- Evidence: MEASURED on bfly. Branch path before its AVIF (8-bit read, linear BICUBIC, 8-bit round)
  against the float reference: 90.1 (large), 88.1 (medium), 88.5 (thumb); its files 86.9 / 84.4 /
  82.9. The same encoder from the float reference (`sdr_knee.py`): quality 84 gives 88.8 (2.76 MB),
  quality 90 gives 91.5 (3.77 MB), quality 100 94.5 (8.7 MB, the 8-bit ceiling); 10-bit libaom crf 12
  88.1 at 2.50 MB. HDR: 01. Strehl's own first encode is not the problem: the Web preset's file
  scores 96.0 against its uncoded rendition (`results/bfly-web-preset-knee.txt`).
- Cause: ARGUED from the measured stages: every avoidable stage is a resample or an encode the
  ladder would not have.
- Proposed fix: an export output kind "Web ladder" in `strehl-edit` (beside `export_image`): develop
  once, resize to each long edge in linear light (clamped Lanczos 3, see 05, or Mitchell), SDR sRGB and
  HDR PQ per size, encoder settings per size, plus a small manifest (sizes, hashes, the development's
  version) the site's build copies instead of decoding and re-encoding. Default off; offered as a
  preset kind. The site's build would then copy files and keep its own manifest logic.
- Expected gain: HDR sizes as in 01 (+20 to +28 at large); SDR +2 to +4 points at equal bytes over
  the branch (88.8 against 86.9 at large; DERIVED from the arms above); one development for both.
- Cost and risks: an encoder for 8-bit or 10-bit SDR at web quality inside Strehl (rav1e is slow at
  low quantizers per pixel; libaom is the existing proposal `docs/proposals/2026-12-avif-libaom-backend.md`);
  six encodes per photograph (seconds each at 3200 px); the site's build changes. Rule 51: export
  only, nothing on the fold.
- Control: the float-reference arms show what the same encoder gives without the extra stages.
- Known ground: site-sdr built the branch; D5 (linear-first resize order) was stopped for glint
  dimming and is not this: this keeps today's develop-then-resize order.
- Confidence: medium. The gain is DERIVED from stage measurements; the ladder was not built.

### qh-export-04: The browser rescales the site's files in display code space; the lightbox always loads 3200 px
- Where: site
- What is lost today: on a phone the lightbox shows the 3200 px file shrunk about 2.7x by the browser;
  on a 1920 px desktop the tile takes the 3200 px file shrunk 1.85x. Scaling coded values dims fine
  bright detail and adds aliasing.
- Evidence: DERIVED. `results/bfly-browser-downscale.txt`: the branch's large file scaled in sRGB code
  space with two stand-in browser kernels (Catmull-Rom; box) against the same size made directly in
  linear light from Strehl's rendition. Phone (1170 px): 67.2 (Catmull-Rom) / 54.5 (box), subject light
  0.88; control, linear Mitchell from the same 3200 file: 93.8. Desktop tile (1728 px): 79.1, light
  0.94; control 92.4. Laptop lightbox (2592 px): 86.0, light 0.97; control 89.2. On the chart, Lanczos
  on sRGB codes leaves a 1 px hair at 8.9 against 24.1 in linear light.
- Cause: ARGUED: browsers resample images without linearising; the exact kernels of Chromium, Safari
  and Firefox were not measured.
- Proposed fix: give the lightbox `<img>` and its HDR `<source>` a srcset with `sizes="100vw"`, and
  keep the 3200 px file for zoom; densify the ladder so the browser never scales by more than about
  1.25x (for example 640, 960, 1280, 1600, 2048, 2560, 3200). Site files only (`MacroImmersiveGallery.tsx`,
  `build_photos.py`, `build_travel_assets.py`).
- Expected gain: up to the control's score (phone 67 -> about 90, DERIVED); 6 to 12 % of the subject's
  light kept on phones and 1x desktops.
- Cost and risks: storage (about 1.6x the ladder's bytes), more objects; R2's free tier.
- Control: the linear-light control from the same file shows the loss is the code-space scaling,
  not the file.
- Known ground: qh-ground 2.13: "nothing on ... viewer zoom". New.
- Confidence: medium. Raise it by measuring a real browser: a page with a planted chart at DPR 1, 2
  and 3, captured losslessly.

### qh-export-05: The export resize kernel: Mitchell is soft; clamped Lanczos 3 keeps more without rings
- Where: export
- What is lost today: an unsharpened Mitchell reduction loses fine contrast: at 0.25 cycles per output
  pixel it keeps 0.80 against 0.85 (clamped Lanczos 3) and 0.96 (plain Lanczos 3); a 1 px hair keeps
  21.1 against 24.1, the area-correct value. Today the Web preset hides this with sharpening (06).
- Evidence: MEASURED on the chart through the real path (`synth_resample.py`; the Python Mitchell port
  matches `resample.rs` within 0.01 MTF and exactly on the hair):

  | arm (2546 px, HDR) | MTF 0.25 | MTF 0.4 | aliasing | edge overshoot | glint ring | 1 px hair |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: |
  | Mitchell | 0.80 | 0.53 | 3.2 % | 1.5 % | 0.76 | 21.1 |
  | Mitchell + PQ sharpening (Web today) | 0.96 | 0.78 | 3.3 % | 8.9 % | 0.64 | 37.1 |
  | Lanczos 3, clamped | 0.85 | 0.64 | 4.5 % | 0 | 1.00 | 24.1 |
  | Lanczos 3, unclamped (Python) | 0.96 | 0.73 | 4.5 % | 6.8 % | 0.10 | 24.1 |

  Aliasing is the zone plate's residual modulation beyond the output Nyquist, relative to its mean.
  Crop: `crops/q1-bfly-hairs-web.png`, `crops/q1-bfly-scales-web.png` (2546 px, 200 px, 2x, view203).
- Cause: VERIFIED by the chart: kernel response.
- Proposed fix: for an unsharpened output (03's ladder) default the filter to clamped Lanczos 3;
  keep Mitchell where sharpening follows. No product change for today's presets.
- Expected gain: +6 % contrast at 0.25 cy/px, +14 % hair light, no rings; aliasing +1.3 points.
- Cost and risks: aliasing on periodic scale rows (watch moire on butterflies); the clamp costs a
  little speed.
- Control: Python port against the product path; glint ring and overshoot as ring detectors.
- Known ground: fix-finish clamp (default on since 2026-12-09); D5 stopped. New: the chart's numbers.
- Confidence: medium; the visible gain at 2546 px is small on the moth (crops look alike).

### qh-export-06: The Web preset sharpens in PQ code; the Export view previews sRGB-domain sharpening
- Where: export, desktop
- What is lost today: the Web file is sharpened harder on bright thin detail than the preview shows,
  and dark rings form around glints.
- Evidence: MEASURED. Chart, same stage on the two renditions: 1 px hair +76 % (file) against +37 %
  (preview); the body around glints falls to 0.64 (file) against 0.97 (preview). Moth Web export,
  non-black pixels: the file's sharpening darkens 1.7 % by more than a quarter and brightens 2.5 % by
  more than a quarter; file and preview differ by more than a quarter stop on 2.5 % of pixels. Crop:
  `crops/q1-bfly-sharpen-rings.png` (1450, 150, 150 px, 3x; note that its second tile is the SDR
  rendition, whose tone differs by design).
- Cause: VERIFIED in code: `run_stages` picks `Coding::Pq` for HDR, `render_export_preview` renders
  `Domain::Sdr`; the same threshold 0.016 and amount act on different scales.
- Proposed fix: measure detail for HDR on light coded relative to the reference white with the sRGB
  curve (`Coding::Srgb` of nits / white), so file and preview agree; or preview HDR exports through
  the HDR stage. Default unchanged until a crop shows the rings at the owner's sizes.
- Expected gain: preview equal to file; fewer dark rings beside glints.
- Cost and risks: changes the Web file's look; re-tune the threshold.
- Control: the no-sharpening arm.
- Known ground: rule 9 and 48 (sharpening controls); not the subject of an earlier item. New.
- Confidence: low on visibility, high on the mismatch. Show the rings at native scale on a glint-heavy
  subject to raise it.

### qh-export-07: The Web preset's own file is dark in Firefox and washed out where tags are ignored
- Where: export
- What is lost today: the Web preset writes PQ only. Shared, it shows Strehl's picture only on
  colour-managed HDR-aware viewers.
- Evidence: DERIVED. `crops/q4-bfly-web-viewers.png` (1250, 500, 380 px): Strehl's SDR rendition; the
  file as Firefox maps PQ (10000 nits = SDR white, per Mozilla bugs 1993906 and 1793091): the crop's
  mean light 0.0016 against 0.0568 (-5.1 stops); the PQ codes shown as sRGB codes (a viewer that
  ignores `nclx`): flat and grey. Not run in Firefox.
- Cause: ARGUED from the browsers' documented behaviour.
- Proposed fix: mark the Web preset "Both in one file" (the gain-map AVIF, built and offered since
  2026-12-16): its base is the SDR rendition, which Firefox and tag-ignoring viewers show.
- Expected gain: the right SDR picture everywhere; HDR where supported.
- Cost and risks: 1.2 to 1.7x the bytes; shadows under 1 nit coarser (d6-gainmap record).
- Control: none run in a browser.
- Known ground: d6-gainmap section 1 recommends exactly this for files sent to others. New: the
  owner's presets carry no mark today, so the Web file is still PQ only.
- Confidence: medium.

### qh-export-08: The Web preset spends effort above the knee
- Where: export
- What is lost today: nothing in the picture; time. Speed 0 takes 41 s against 5.4 s at speed 6 for
  +0.16 ssimulacra2 (96.0 against 95.9); quality 100 writes 7.4 MB where 95 gives 93.9 at 4.2 MB and
  90 gives 90.0 at 2.6 MB.
- Evidence: MEASURED, `results/bfly-web-preset-knee.txt` (uncoded Web rendition as reference).
- Cause: VERIFIED by the sweep.
- Proposed fix: speed 6 in the Web preset (owner's choice); keep quality 100 if the file is a master
  for others, otherwise 95.
- Expected gain: 35 s per Web export; none in the picture.
- Cost and risks: none in the picture at speed 6.
- Control: the sweep includes quality 100 at both speeds.
- Known ground: avif-encoder-2026-12-05 (effort for full size). New for the Web preset.
- Confidence: high, small.

## 3. Looked at and found clean

- The black ground survives every chain: the site's main and branch SDR sizes code 0 on 98.2 % and
  99.8 % of the reference's black pixels (max 6 and 2); the chart's black areas code 0 everywhere.
- Strehl's 10-bit AVIF files band nowhere on the chart's dark ramp: light steps of 1.8 % per code;
  median tread 4 px (Web) to 13 px (full HDR). 8-bit files step 6 to 8 % per code in that ramp
  (site sizes, Strehl JPEG; `results/banding-synth.json`); on the moth's real falloff, at +4 stops, no
  tread bands show, only the encoder's small blocks (`crops/q2-bfly-falloff-lift4.png`). A
  triangular dither before the site's 8-bit encode scores no better (88.6 against 88.8). The refused
  dither item stays refused.
- Encoding twice costs little at Strehl's end: the Web file scores 96.0 against its uncoded rendition;
  the generation loss is the site's encode and resize.
- Tags are consistent: Strehl AVIF `nclx` and AV1 header (BT.2020 / PQ / BT.2020 NCL / full) with
  `clli`; Pillow's site files BT.709 / sRGB / BT.601 / full; ffmpeg's HDR sizes BT.2020 / PQ. The
  libaom path keeps colours within 3 codes of 1023 on a two-colour control. No Orientation tag is
  written or needed; the site's sizes carry no Exif.
- The site's SDR encoder setting (quality 84 at large) sits at the knee (88.8; quality 90: 91.5 for
  +36 % bytes). Not logged.
- Alpha and borders: the export refuses to resize transparent coverage; the black ground is the border.

## 4. Ideas not tested

- Firefox and the site's `(dynamic-range: high)` source: if Firefox reports `high` on an HDR screen it
  would load the PQ sizes and show them about 5 stops dark. Settle: `matchMedia` and a look in Firefox
  on an HDR display.
- One gain-map AVIF per size for the site (SDR and HDR in one ladder). Settle: Chrome, Safari and
  Firefox renders of a 3200 px gain-map file, and bytes against two files.
- The "Full resolution" download is the 55 to 79 MB PQ file; in Firefox it is dark (07). Settle: offer a
  gain-map or SDR download and compare sizes.
- 10-bit SDR sizes for the site at equal bytes (crf 12 scored 88.1 at 2.50 MB against 8-bit quality 84's
  88.8 at 2.76 MB); libaom `tune=iq`. Settle: a sweep on three subjects.
- Real browser rescale kernels and the zoomed lightbox at 100 % on a phone (does it upscale the
  3200 px file?). Settle: captures at DPR 1, 2 and 3 with a planted chart.
- HDR sizes on a real HDR screen, highlights above 203 nits. Settle: the owner's look.

## 5. Not looked at

Print preset (TIFF, Display P3, disabled) beyond tags; the gain-map files' own quality (d6-gainmap
measured it); the focus-stack demo frames (Zerene TIFFs); the illustrations pipeline; the phone page;
real browsers and a real HDR display.

## 6. Kept on disk

`C:\strehl-scratch\impl\qh-export\` (about 7 MB): the two metric tools (`tools\bin`), the copies of
the owner's three settings files and of the site's two `build_photos.py` versions (`owner`), the preset
files used (`cfg`, also in `qh-export/results/presets-used/`), build and run logs. Deleted after their
numbers were recorded: the renditions, exports and site re-builds of bfly, scarab and the chart
(5.5 GB) and the probe's build directory (405 MB; rebuild with the command in section 0).
