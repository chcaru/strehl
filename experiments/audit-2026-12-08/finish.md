# Audit of 2026-12-08 — finish lane: from the master to what the owner sees and exports

Ledger row `audit-finish-2026-12-08`. Owned paths: this file and [`finish/`](finish/).
Scope per the [audit README](README.md): develop (tone, ground, colour, gamut knee), any
sharpening after the merge, the desktop's display path, export encoding, plus a defect census
at native crops. Nothing here changes a default; no rig, Pi, camera or network-device contact.

## Short answer

The finish stage is **not** where the picture loses most of its fine detail. Encoding is
essentially transparent: 8-bit, 10-bit PQ and AV1 at quality 100 each cost under 0.1 % of
finest-band energy. The measurable losses are tone choices, gaps in the display path, and two
requirement failures:

1. **The ground is not pure black unless a backdrop or ground key is in the recipe.** Without
   one, 13–18 % of ground pixels sit at codes 1–2 in the desktop view. The cause is the
   baseline toe. The engine photograph (`result.tiff`) is worse: 63–83 % of its ground is at
   codes 1–2 for three of four subjects. A key costs almost no detail: under 2.5 % of
   near-edge fine energy, and nothing on the subject.
2. **The desktop's 8-bit SDR view bands smooth out-of-focus gradients.** There is no dither,
   and the merged master is too clean to dither itself. 11–41 % of smooth-area pixels sit on
   one-code treads of 8 px or more, the regime BUILD-OUTPUT found visible. TPDF dither cuts
   this to 2–7 %. The HDR export (10-bit PQ) is at most 5 %.
3. **Highlight and shadow fine detail is compressed by the display tone curve.** In the
   brightest tone bin, the finest band (2–6 px periods) keeps 0.29× (butterfly) to 0.66×
   (scarab) of the contrast a neutral placement would show. The shoulder alone costs a
   further 14–21 %. In shadows, 0.63–0.91×. This is a tone-mapping choice, not a defect, but
   it is where the finish hides detail.
4. **Zoomed out, the desktop view is softer and aliased** compared with an antialiased
   resize. The finest output band keeps 0.69–0.88×, and aliasing reaches up to 25 % of band
   energy at a GPU minify near 2×. At 100 % the view is pixel-exact.
5. **Colour:** the SDR gamut knee moves 23–33 % of visible pixels that were already inside
   sRGB, but by a small amount (OKLab ΔE×100 p95 0.8–1.8). The HDR export has no gamut map
   at all. It clips negative BT.2020 channels, which affects 0.6–11 % of visible samples, with
   a p95 hue shift of 8–11° against a hue-keeping blend.
6. **The Web preset** (Mitchell + screen sharpening) keeps 0.77–0.84× of a Lanczos-3
   resize's finest band and 0.85–0.99× of a box resize. The optional Lanczos 3 filter rings
   to black next to glints (about 30× more dark-hole pixels than Mitchell). Mitchell is the right
   default.

Defects at native crops that point upstream are handed to the merge lane in
[Hand-offs](#hand-offs-to-the-merge-lane). The main ones:

- chroma speckle on grey hair; vibrance and saturation amplify it by 27 %;
- a translucent overlap of a defocused scale layer;
- colour-split rims on blown glints;
- a sub-code 2-px row/column pattern in smooth areas.

## Material and identities

| Role | Item |
| --- | --- |
| Owner masters + recipes (finish budget) | `C:\Users\chris\Pictures\Strehl\` (read-only): butterfly f/8 `strehl-1796662060204-26336-0` (build desktop-6daa4aee588b7990), green/gold scarab `strehl-1796501579584-8236-0` (desktop-589fd3971b953348, ground key), weevil life size `strehl-1796502948836-8236-1` (desktop-589fd397, dark backdrop key, heals), weevil close tile `strehl-1795477911678-55588-0` (desktop-c30cb075f79533d0), striped green scarab `strehl-1796517716087-30520-0` (capture `stack-1796516720085-650`, desktop-9b428726848fe99b). Each with its `result.strehl-edits.json`. |
| Current-build masters (census) | Installed CLI `strehl-cli.exe` **desktop-e3df43446295b963** (`%LOCALAPPDATA%\Programs\Strehl`, read-only use), `strehl stack <dir> --merge pyramid --srgb --out result.tiff --linear-master master.tiff`, the desktop render environment of `experiments/round-2026-12-08/plan/prof.py` `env_for` (GPU fold auto, `STREHL_TONE_GROUND=key`, `STREHL_PIXEL_SHIFT=remosaic`, `STREHL_RESTORE_GLINTS=carry`, `STREHL_ALIGN_TILES=infocus`, depth map on), private `STREHL_CACHE_DIR`. Captures `stack-1796648455445-2293` (butterfly), `stack-1796268703331-23913` (scarab), `stack-1795476520452-8651` (weevil close tile), `stack-1795460665629-8651` (weevil life size). Each render held `render.lock`; all exit 0; capture directory listings (name, size, mtime) identical before and after (VERIFIED, `finish/renders.jsonl`). Developed with the owner's recipe for the same capture. |
| Develop/export instrument | [`finish/finish-audit.rs`](finish/finish-audit.rs), public `strehl-edit` API only, built from origin/main `50abbdbb9` with a local, uncommitted `[[example]]` registration (shown in the file header), release, `finish-audit.exe` sha256 `511475300c3e7658…`. `dump` writes, per pixel, the neighbourhood-staged `recipe(place(x))`, `developed_sample` (the HDR export's value), `display_sample` (the SDR view's coded float) and the desktop's 8-bit code `(v*255+0.5) as u8`. `export` calls `export_image_with`. |
| Display path facts | Code map of `crates/strehl-ui` (photo-viewport.rs, hdr-display.rs/.wgsl, display-region.rs). See [Display path](#display-path). |
| Decoder | ffmpeg 8.1.1 (libdav1d) on the av01 OBU stream extracted with `experiments/avif-encoder-2026-12-05/avif-extract.py`. ffmpeg refuses the AVIF container itself ("Not yet implemented"). |

Host: Ryzen 9 9950X3D, 61.5 GB. The owner was playing (Wow.exe) throughout, so no timings
are reported. Other lanes rendered in between under `render.lock`.

## Method

Every comparison uses **coded luma** Y' = 0.2126R' + 0.7152G' + 0.0722B'. That is sRGB code
for the SDR view and PQ code for HDR, a perceptual domain in which one code step is roughly
uniform.

**Detail transfer per band.** [`finish/fa.py`](finish/fa.py) splits an image into
difference-of-Gaussians bands: b0 = I − G(1), bk = G(2^(k−1)) − G(2^k). Periods are about
2–6 px for b0, 4–12 for b1, 8–25 for b2, 16–50 for b3 and 32–100 for b4. For an input band
*a* and output band *b* over a mask:

- **gain** = Σab / Σa², the coherent transfer;
- **nsr** = Σ(b − gain·a)² / Σa², what the output carries that is not a scaled input.

How it can be fooled:

- A spatially varying gain (adaptive curves, vibrance) shows up as nsr, not as loss, and the
  mean gain can hide a local loss.
- Error correlated with the signal (rounding of a ramp) is partly absorbed into the gain.

**Stages, owner recipe** ([`finish/finish_loss.py`](finish/finish_loss.py)):

| Stage | What it is |
| --- | --- |
| R0 | neutral placement: sRGB code of (Y − black)/(white − black) |
| P | the baseline's placement with its soft toe |
| Rc | + recipe: global tone/colour, adaptive spatial curves, neighbourhood stage |
| D | + highlight shoulder, gamut knee, grey blend, sRGB code, display contrast (float) |
| D8 | the desktop's 8-bit codes |
| H | the HDR export value: dev × 203 nits in BT.2020, clipped to 0..1000 nits, PQ |
| H10 | H through 10-bit full-range Y'CbCr rounding |

Tone bins are taken from the R0 local mean inside the eroded subject: shadow < 0.25,
mid 0.25–0.7, high ≥ 0.7.

**Python twin.** The script reimplements D from Rc (shoulder, knee, `gamut_map`, encode,
contrast) and checks it against the product before running any ablation:

- max abs error 8.9e-7 (butterfly) and 1.3e-6 (scarab) in coded units;
- the 8-bit codes match the product's `(v*255+0.5) as u8` on every pixel (0 mismatches).

**Other instruments:**

| Script | What it measures |
| --- | --- |
| [`display_path.py`](finish/display_path.py) | Zoomed-out view against an antialiased Lanczos resize |
| [`exports.py`](finish/exports.py) + [`export_cmp.py`](finish/export_cmp.py) | The owner's HDR preset on a 2048 px crop and the Web preset (two variants) against float ideals |
| [`ground.py`](finish/ground.py) | Is the ground pure black? |
| [`banding.py`](finish/banding.py) | Contour treads in smooth areas |
| [`colour.py`](finish/colour.py) | Cost of the SDR gamut knee |
| [`hdr_clip.py`](finish/hdr_clip.py) | HDR negative-channel clip |
| [`census.py`](finish/census.py) | Defect candidates as native 256 px crops |

### Controls (run first)

| Control | Expected | Result |
| --- | --- | --- |
| Band transfer, identity ([`controls.py`](finish/controls.py), real 1024 px butterfly texture at y 0, x 1536) | gain 1, nsr 0 | 1.000 / 0.000 in all bands (MEASURED) |
| Positive: Gaussian blur σ 1 / σ 0.5 | b0 drops, coarse bands ≈ 1 | b0 0.374 / 0.781; b4 0.990 / 0.998 (MEASURED) |
| Failure direction: added white noise 0.02 | naive energy ratio fooled upward; coherent gain not | energy ratio b0 1.375; gain 1.001, nsr 0.373 (MEASURED) |
| Flat ROI: independent noise in and out | gain ≈ 0 (no invented detail) | −0.001…−0.010, nsr ≈ 1 (MEASURED) |
| Display path at z = 1 | identity | gain 1, nsr 0 (MEASURED) |
| Banding: noise-free ramp 1 code / 10 px; same with 0.6-code noise; with TPDF dither | treads ≈ 10; treads ≈ 1–2 | 9.95 px (99 % of pixels in treads ≥ 8); 1.73 px (2.4 %); 2.19 px (11 %) (MEASURED) |
| Ground census: all-zero image; planted 900 px code-1 square in 90 000 | 100 % zero; 1 % at codes 1–2 | passes (`assert` in `ground.py`) |
| HDR rounding floor | AV1 error must be measured against 10-bit rounding alone | floor 0.287–0.289 codes rms (MEASURED) |
| Web references | a reference must not share the product's filter | Lanczos arm vs PIL Lanczos reference: b0 gain 0.9994, nsr 0.0002. That is the **circular** case, so Mitchell is also reported against a box reference, which has no ringing (DERIVED) |

## Finish-stage loss table by step

Desktop SDR view, owner recipe, subject mask. The gain is the finest band b0 (2–6 px
periods), then b2 (8–25 px). Values above 1 mean the step adds contrast (the recipe's
contrast and adaptive curves). All MEASURED with `finish_loss.py` on the owner's master and
recipe.

| Step | Butterfly (bfly) shadow / mid / high | Scarab (23913) shadow / mid / high | Weevil life size (no shoulder) shadow / mid / high | Reading |
| --- | --- | --- | --- | --- |
| Placement toe (R0→P) | b0 1.00 / 0.93 / 0.82 | 0.99 / 0.95 / 0.88 | 1.02 / 0.98 / 0.89 | small; the toe matters for the ground, see below |
| Recipe (P→Rc): tone, vibrance, adaptive curves, key | b0 0.90 / 1.20 / 0.68; b2 0.94 / 1.21 / 0.96 | 0.85 / 1.09 / 1.04; b2 0.86 / 1.09 / 1.06 | 0.74 / 0.97 / 1.01 | owner's choice; highlights +30 flattens bright fine detail on the butterfly |
| Shoulder + knee + display contrast (Rc→D) | b0 0.98 / 1.02 / **0.66** | 0.90 / 0.98 / **0.72** | 0.81 / 1.07 / 0.90 (no shoulder in this baseline) | top and bottom of the display S-curve have slope 1 − 0.55 = 0.45 |
| Same chain without the shoulder (Rc→Dns, ablation) | b0 0.99 / 1.17 / 0.84 | 0.91 / 1.03 / 0.86 | same as above (nothing to remove) | the shoulder alone costs 14–21 % of fine highlight contrast |
| 8-bit codes (D→D8) | gain 1.000, nsr ≤ 0.004 | gain 1.000, nsr ≤ 0.0003 | gain 1.000, nsr ≤ 0.007 | detail-transparent; banding is the cost, see below |
| **Total to the desktop view (R0→D8)** | b0 **0.87 / 1.05 / 0.29** | **0.76 / 1.01 / 0.66** | **0.63 / 1.06 / 1.06** | shadows −13…−37 %; highlights −34…−71 % where a shoulder exists, none where the glints clip instead |
| HDR: 10-bit PQ rounding (H→H10) | gain 1.000, nsr ≤ 0.0008 | gain 1.000, nsr 0.000 | gain 1.000, nsr ≤ 0.0006 | transparent |
| HDR: AV1 q100 speed 2, 2048 px crop (decoded vs float) | PSNR 68.4 dB; 0.389 codes rms against a 0.289 floor; b0 nsr 0.0008 | 68.5 dB; 0.385; b0 nsr 0.0003 | 68.7 dB; 0.377; b0 nsr 0.0007 | transparent, as `experiments/avif-encoder-2026-12-05` found |
| HDR highlight clip > 1000 nits | 1946 px | 60 px | 0 px | negligible at 203-nit reference white |

Tone-bin shares of the image:

| | shadow | mid | high |
| --- | --- | --- | --- |
| Butterfly | 25 % | 32 % | 0.33 % |
| Scarab | 6.3 % | 6.2 % | 0.15 % |
| Weevil life size | 5.4 % | 19 % | 0.96 % |

By area, shadow compression costs more than highlight compression (DERIVED).

Highlight detail in the HDR export: the same R0→H comparison crosses domains (sRGB against
PQ), so only the shape across bands is meaningful. In the high bin, b0/b4 is 0.39
(butterfly) and 0.77 (scarab), against 1.0 in shadows. `developed_sample` applies the display
contrast curve also to the HDR value, so the HDR export flattens fine highlight detail as well,
though without a shoulder (DERIVED from the table, `image.rs` `developed_sample`).

The other two owner masters, same instrument (MEASURED; twin max error 3.3e-6 and 1.0e-6,
0 mismatches in the 8-bit codes):

| Step, b0 shadow / mid / high | Weevil close tile (no shoulder) | Striped scarab 650 (shoulder) |
| --- | --- | --- |
| Placement toe (R0→P) | 1.00 / 0.94 / 0.61 | 1.03 / 1.04 / 0.96 |
| Recipe (P→Rc) | 0.77 / 1.09 / 0.64 | 0.91 / 1.30 / 0.78 |
| Shoulder + knee + display contrast (Rc→D) | 0.88 / 1.12 / 0.55 (nsr 1.07: clipping) | 0.99 / 1.13 / **0.69** (without the shoulder 0.80) |
| 8-bit codes (D→D8) | gain 1.000; **nsr 0.045 in shadows** | gain 1.000; nsr ≤ 0.003 |
| **Total (R0→D8)** | **0.70 / 1.24 / 0.48** | **0.91 / 1.49 / 0.47** |
| HDR 10-bit PQ rounding | nsr ≤ 0.006 | nsr ≤ 0.0007 |
| Tone-bin share of image | 18 % / 43 % / 0.19 % | 4.7 % / 12 % / 0.33 % |

The close tile's 8-bit nsr of 0.045 in shadows is the quantisation of its very smooth dark
defocused surround, the same cause as the banding below.

## Display path

Facts from code (VERIFIED by reading; file:line in the lane's notes):

- **Develop.** Tiles develop from the full-resolution master with `display_sample` and
  quantise with `(v*255+0.5) as u8`, with no dither (`display-region.rs:202`). They are
  uploaded as `Rgba8Unorm` with no mipmaps.
- **Zoom.**
  - The CPU box-averages power-of-two bins in linear light (`target_stride`,
    `photo-viewport.rs:282-302`).
  - The GPU minifies the remaining 1–2× with one bilinear tap.
  - At 100 % and above the sampler is nearest.
  - The first paint is a 1600 px area-averaged proxy, and its neighbourhood stage (ground
    key) runs on the proxy.
- **Colour.** No colour management to the monitor profile; SDR output is assumed sRGB.
- **HDR display mode.** It uploads `Rgba32Float` scene-linear to an scRGB `Rgba16Float`
  swapchain, with no 8-bit step.
- **Sharpening.** Never applied on screen, except in the Export view's preview of a
  sharpening preset.

Zoomed-out loss, butterfly orange wing (crop origin x 1376, y 1776, 2048 px),
`display_path.py`:

| Screen scale z | CPU stride / GPU minify | b0 gain vs Lanczos | b0 nsr (aliasing + blur) |
| --- | --- | --- | --- |
| 1.0 | 1 / 1.00 | 1.000 | 0.000 |
| 0.75 | 1 / 1.33 | 0.881 | 0.016 |
| 0.55 | 1 / 1.82 | 0.827 | **0.158** |
| 0.5 | 2 / 1.00 | 0.874 | 0.037 |
| 0.4 | 2 / 1.25 | 0.726 | 0.076 |
| 0.3 | 2 / 1.67 | 0.723 | 0.191 |
| 0.26 | 2 / 1.92 | 0.693 | **0.255** |
| 0.25 | 4 / 1.00 | 0.783 | 0.076 |

All MEASURED, with the GPU tap modelled in linear light. The real shader samples
gamma-coded bytes, so the model is UNVERIFIED in that detail. The ideal is PIL Lanczos with
its support scaled (antialiased).

Consequence: at fit-to-window the owner sees about 0.7–0.9× of the finest displayable
contrast. When the GPU minifies by close to 2× without mipmaps, aliasing reaches 15–25 % of
band energy. A defect seen at fit-to-window can be a display artefact; verdicts must be made
at 100 % (ARGUED).

Interaction smoothness was not measured (not needed; the owner was gaming).

## Export

Owner presets, read from `%LOCALAPPDATA%\strehl\export-presets.json`:

- **HDR:** AVIF Rec.2020 PQ, quality 100, speed 2, full size.
- **Web:** the same at speed 0, long edge 2546, Mitchell, sharpening 0.5 / 0.8 px / 0.016.

Both are 10-bit 4:4:4 full range, with a 203-nit reference white and a 1000-nit peak.

- **HDR full size.** AV1 coding is transparent (table above). The colour clip is the cost,
  see [Colour](#colour).
- **Web preset**, `export_cmp.py`. The b0 gain is in output pixels; overshoot is the share of
  subject pixels that leave the box reference's 3×3 range by more than 4/1023.

| Subject | Mitchell + sharpen (owner) vs Lanczos / vs box | Mitchell, no sharpen | Overshoot owner / no sharpen | Lanczos-3 arm: overshoot |
| --- | --- | --- | --- | --- |
| butterfly | 0.79 / 0.94 | 0.70 / 0.84 | 2.1 % / 0.15 % | 7.9 % |
| scarab 23913 | 0.80 / 0.96 | 0.73 / 0.87 | 1.1 % / 0.05 % | 4.3 % |
| weevil life size | 0.80 / 0.97 | 0.70 / 0.86 | 3.2 % / 0.18 % | 8.9 % |
| weevil close tile | 0.84 / 0.99 | 0.78 / 0.92 | 0.5 % / 0.01 % | 1.2 % |
| striped scarab 650 | 0.77 / 0.85 | 0.71 / 0.77 | 0.9 % / 0.09 % | 5.5 % |

All MEASURED. Pixels within 3 px of any reference sample outside 0..1000 nits are excluded
(12–35 % of pixels; most are out-of-gamut colour, see below), so these figures describe the
unclipped majority only.

- **Dark holes next to glints.** On the butterfly, the pixels whose luma falls more than
  150/1023 below the box reference number:

  | Filter | Pixels |
  | --- | --- |
  | Mitchell, sharpened (owner) | 2906 |
  | Mitchell, no sharpening | 2601 |
  | **Lanczos 3** | **96 978** |

  The worst drop is 200 codes with Mitchell and 354 with Lanczos 3. Lanczos 3's negative lobe
  drives all three channels below 0 next to a glint, and the encoder clips that to black.
  Witnesses: `bfly-web-lanczos-worstdrop-x1740-y925-x4.png` against
  `bfly-web-owner-worstdrop-x1486-y709-x4.png` (output coordinates, ×4 nearest, PQ→sRGB
  view). Dark outlines are visible around the scales in the Lanczos arm and barely in
  Mitchell (MEASURED; visual verdict mine).
- **TIFF and the photograph.** An SDR TIFF is the D float quantised to 16 bits, so it is
  detail-transparent by construction (DERIVED, `export.rs` `save_sdr`). A JPEG is 8-bit
  through `(v+128)/257` with no dither, so it inherits the banding of the 8-bit view (ARGUED).

## Ground

Owner requirement: the ground must render pure black. `ground.py` takes as ground the pixels
at least ~48 px from any code above 26, with a 31 px mean below code 8. It reports the share
of ground pixels whose largest channel is exactly 0.

| Develop | Desktop 8-bit: zero / codes 1–2 / ≥ 3 | Engine photograph `result.tiff`: zero / 1–2 |
| --- | --- | --- |
| butterfly, owner (no key) | 82.1 % / 16.9 % / 1.0 % | 27.2 % / 71.7 % |
| butterfly, current master + owner recipe | 83.0 % / 15.9 % / 1.2 % | 35.4 % / 63.3 % |
| scarab 23913, owner (ground key) | 99.1 % / 0.4 % / 0.6 % | 99.0 % / 0.4 % |
| scarab, current | 99.1 % / 0.4 % / 0.5 % | 99.1 % / 0.4 % |
| weevil life size, owner (dark key) | 99.9 % / 0.04 % / 0.07 % | 16.9 % / 79.9 % |
| weevil life size, current | 99.9 % / 0.04 % / 0.07 % | 16.6 % / 82.5 % |
| striped scarab 650, owner (no key) | 86.8 % / 12.8 % / 0.4 % | 31.0 % / 68.5 % |
| weevil close tile (no real ground; defocused subject) | 40 % / 35 % / 24 % | not a ground test |

All MEASURED.

- **Cause (DERIVED from `image.rs` `DisplayBaseline::place`).** The soft toe
  `soft = ½(y + √(y² + 0.004²))` maps a sample at the black point to 0.002 placed units,
  which is code 3 after the display contrast. A sample 0.004 below black maps to about code 1.
  Ground noise around the black point therefore renders as codes 1–3 unless a key zeroes it.
  The striped-scarab witness (`s650-ground-lift-x5764-y5260-stretch32.png`, ×32) shows code 1
  in the **blue** channel: a faint blue-violet cast, not neutral.
- **The engine photograph's GT1 key** (`STREHL_TONE_GROUND=key`) leaves 63–83 % of the
  ground at codes 1–2 on the butterfly, the life-size weevil and the striped scarab. It is
  pure black only on the scarab 23913 (MEASURED).
- **Visibility.** Code 1–2 is L* ≈ 0.3–0.5. That is invisible on most LCDs, and visible as a
  lifted, slightly blue field on an OLED in a dark room or under a ×16 stretch (ARGUED).
- **A key costs almost no detail.** Ablation, `backdrop-key.json`, current masters, owner
  recipe with and without the key:

  | Key | Near-edge zone (0–64 px), b0 / b1 kept | Subject fine energy |
  | --- | --- | --- |
  | Dark key (weevil life size) | 97.6 % / 98.5 % | unchanged |
  | Ground key (scarab) | 99.97 % / 100 % | unchanged |

  Witnesses `wlife-backdrop-nokey-vs-key-x6534-y1280-stretch8.png` (faint seta glow trimmed)
  and `scarab-backdrop-nokey-vs-key-x2415-y4125*.png` (MEASURED).
- **No finish-stage halo at the subject edge.** The ratio of the desktop's mean code to the
  neutral reference's is flat with distance from the edge: 0.49, 0.46, 0.46, 0.45, 0.44, 0.37
  for the butterfly over rings 1–4 … 64–128 px, and 0.58 … 0.42 for the scarab. The edge glow
  is in the master (optics or merge), not created by the finish (MEASURED; ring table in
  `owner-*.json`).

## Banding in smooth areas

`banding.py` measures runs of one code along rows. Smooth means a float gradient below
0.5 code/px and fine noise below 0.5 code rms. On the current masters with the owner's recipe:

| Subject | Smooth area of image | Desktop 8-bit: tread mean / % px in treads ≥ 8 px | TPDF-dithered 8-bit | HDR 10-bit PQ |
| --- | --- | --- | --- | --- |
| weevil close tile | 31 % | 4.5 px / **41 %** | 2.0 / 6.5 % | 1.8 / 5.4 % |
| scarab 23913 | 1.3 % | 3.4 / **31 %** | 1.9 / 4.7 % | 1.2 / 0.4 % |
| butterfly | 0.9 % | 2.7 / 19 % | 1.8 / 2.9 % | 1.2 / 0.5 % |
| weevil life size | 0.08 % | 2.2 / 11 % | 1.7 / 2.2 % | 1.1 / 0.1 % |

All MEASURED.

The weevil close tile's defocused surround has float noise of only 0.12–0.15 codes rms and
gradients of 0.1–0.15 code/px, so rounding without dither draws contour lines. The witness is
`census/wclose-zipper-0-x9216-y4096-hp16-x4view.png`: diagonal treads about 6 px wide,
high-pass ×16. BUILD-OUTPUT §7.4 found treads of about 8 px visible and about 3 px invisible.

This hits the desktop SDR view (the owner's judgement surface, unless Windows HDR is on) and
JPEG exports. It does not hit the HDR export or the TIFF.

## Colour

All rows MEASURED; the out-of-gamut and HDR rows are relative to the alternatives named in
each row.

| Measure | Butterfly | Scarab 23913 | Weevil life size |
| --- | --- | --- | --- |
| Gamut-knee limit (99.9th-percentile distance) | 1.18 | 2.60 | 1.24 |
| Visible pixels the knee moves although already inside sRGB | 22.9 % | 31.8 % | 27.9 % |
| OKLab ΔE×100 of those (p50 / p95 / max); median chroma kept | 0.33 / 1.85 / 9.0; 0.96 | 0.33 / 1.25 / 12.7; 0.95 | 0.26 / 1.83 / 8.0; 0.97 |
| Visible pixels outside sRGB (knee + blend) | 6.8 %; ΔE vs blend alone p50 1.37 | 16.9 %; 1.18 | 12.0 %; 1.59 |
| HDR: visible samples with a negative BT.2020 channel (clipped by the export) | 2.4 % | 11.0 % | 1.0 % (`colour.py` count, luma > 0.01) |
| HDR clip vs hue-keeping blend toward equal-luminance grey: hue shift p50 / p95, ΔE p95 | 1.2° / 7.6°, 2.1 | 0.9° / 11.1°, 2.9 | not run |
| Per-channel display contrast vs one luma gain: luma difference p50 / p99 (coded) | 0.0006 / 0.029 | not reported | not reported |

- **The knee is cheap** where it acts in gamut (p95 below one OKLab JND, about 2).
- **The HDR export has no gamut mapping.** `avif.rs` clamps each channel to 0..peak, and the
  owner's main export is HDR. On the scarab, one visible sample in nine leaves Rec.2020 after
  the recipe's vibrance +50 / saturation +10 and is hard-clipped. The p95 hue shift is 11°.

## Defect census at native crops

Each crop is the owner's develop of the **current-build** master (disp8, the desktop's 100 %
view), 256 px, unresampled. The origin is in the file name, and the files are in
`C:\strehl-scratch\sw\shared\audit-finish\census\`. `sheet-<subject>-<detector>.png` puts the
top three tiles and a random control side by side. Detectors only nominate; verdicts are mine,
from looking at the native crops or ×2–×4 nearest enlargements.

The "How often" column is MEASURED for counts and areas and ARGUED for prevalence beyond the
crops viewed.

| # | Subject | Location (x, y) | Crop | Defect | Visibility | Most likely stage | Evidence | How often |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | all without a key: butterfly, striped scarab 650 (and every engine photograph except scarab 23913) | ground | `s650-ground-lift-x5764-y5260-stretch32.png`, `bfly-ground-*-stretch16.png` | ground lifted to codes 1–2, blue-tinted | invisible on LCD; faint on OLED in the dark; obvious ×16 | **finish**: baseline toe; key not seeded | toe arithmetic; key ablation removes it; table above | 13–18 % of ground (desktop), 63–83 % (photograph) |
| 2 | weevil close tile (most), scarab, butterfly | smooth defocused surround, e.g. 9216, 4096 | `census/wclose-zipper-0-x9216-y4096*.png` | contour banding, about 6 px treads | subtle at 100 % on a smooth gradient; clear ×16 | **finish**: 8-bit, no dither | float noise 0.12 codes; dither or 10-bit removes it | 41 % of smooth px (close tile, 31 % of image) |
| 3 | weevil close tile, weevil life size | glints, e.g. 1024, 2560 | `census/wclose-clip-0-x1024-y2560-x2view.png`, `sheet-wclose-glint.png` | blown white glint cores, 117 k px (close tile) / 55 k px (life size) with all three channels at 255 | visible at 100 % | **finish**: these baselines have **no shoulder** (white placed below the glints) | `clip_all3_px` in `census/*-census.json`; baselines in the master descriptions | every glint above white |
| 4 | scarab 23913 | elytral granules, 5888, 3072 | `census/scarab-clip-0-x5888-y3072-x2view.png` | flat saturated-yellow plateaus (R, G at 255) | visible at 100 % | **finish**: shoulder → display contrast at top; knee | 206 k px with a channel at 255; high-bin b0 0.66 | the bright granules |
| 5 | butterfly | grey thorax hair, 1024, 4352 | `bfly-hair-norecipe-vs-owner-x2view.png`, `census/sheet-bfly-zipper.png` | multicolour single-pixel speckle on grey hair | visible at 100 % | **merge/capture** (present with no recipe); finish amplifies | fine chroma rms 2.99 codes with no recipe, 3.10 without vibrance/saturation, 3.94 with the owner's recipe | all hair regions viewed |
| 6 | butterfly | wing tear / overlapping scales, 1536, 3072 | `census/bfly-depth-2-x1536-y3072-x2view.png` | translucent ghost layer: blurred scales over sharp ones | visible at 100 % | **merge** (fold blending across a depth step) or real loose scales (UNVERIFIED) | top depth-gradient tile; not a finish operator (no finish step is spatial at this scale) | 1 of 3 depth-edge tiles |
| 7 | weevil close tile | glints, e.g. 3072, 3328 | `census/sheet-wclose-glint.png`, `sheet-wclose-fringe.png` | glints with a red rim on one side and blue on the other; soft glint discs | visible at 100 % | **merge / optics**: lateral CA or per-channel glint placement | finish operators are per-pixel or luma-only, so they cannot split channels spatially | most bright glints in the tile crops |
| 8 | weevil close tile | flat defocused areas, e.g. 9216, 4096 | as #2 | 2-px row/column pattern ((π,0)/(0,π) energy 14–60× the spectral median) | not visible (total high-pass 0.12–0.15 codes) | **merge** (pixel-shift assembly / remosaic?) | present in master green before any finish; same ratio in the display float | the 3 flat tiles checked |
| 9 | butterfly | ground near hair, 2880, 5440 | `census/bfly-ground-1-x2880-y5440-redblob-x4view.png` | isolated orange particle with a faint greenish defocus disc beside it | visible at 100 % | real loose scale plus defocus, or a glint disc (UNVERIFIED) | single instance | 1 |
| 10 | all | subject edge against ground | `owner-*.json` ring profiles; `wlife-backdrop-*` | halo at the subject/ground edge | no finish-made halo | — | flat desktop/neutral ratio with distance | — |
| 11 | butterfly Web export (Lanczos option only) | scale edges | `bfly-web-lanczos-worstdrop-*` | dark rings and black holes next to glints | visible ×4; likely at 100 % on HDR | **finish**: Lanczos-3 negative lobe, clip at 0 | 97 k px against 2.9 k for Mitchell | anywhere glints sit next to dark gaps |

No visible zipper or maze survived on the current-build masters in the crops viewed (the site
lift of 2026-12-06 is in this build). Fringe-detector tops on the life-size weevil and the
butterfly are iridescent beads and scales whose colours look real. No seam was found by
looking. The census has no seam detector.

## Ranked conclusions

1. **Ground not pure black without a key** — MEASURED; mechanism DERIVED. Desktop 13–18 % and
   photograph 63–83 % of ground at codes 1–2. The owner requirement fails on the butterfly
   and the striped scarab in Develop, and on three of four engine photographs. Cheapest fix
   of all (below).
2. **8-bit display banding in smooth areas** — MEASURED. Up to 41 % of smooth pixels in
   visible-width treads on the close tile. It affects how the owner judges every smooth
   background.
3. **Highlight fine detail compressed in SDR** — MEASURED: b0 0.29–0.66 in the top tone bin.
   The shoulder alone costs 14–21 %, and the weevils' missing shoulder clips glints to flat
   white instead (#3). Area share is small (≤ 0.3 % of the subject), but glints are what
   catches the eye.
4. **Shadow fine detail compressed** — MEASURED: b0 0.63–0.91 over 5–25 % of the image. The
   bottom of the display S-curve has slope 0.45, plus the recipe's adaptive curves.
5. **HDR export has no gamut map** — MEASURED: 0.6–11 % of visible samples clipped per channel;
   hue p95 8–11°.
6. **Zoomed-out view aliasing and softness** — MEASURED: b0 0.69–0.88, nsr up to 0.25. Judge
   at 100 %.
7. **Encoding is transparent** — MEASURED. 8-bit, 10-bit PQ and AV1 q100 each cost under
   0.1 % of fine-band energy, with AV1 PSNR 68.4–68.9 dB across five subjects. Nothing to win
   here for detail.
8. **Web preset**: Mitchell + screen sharpening ≈ 0.8× of a Lanczos-3 finest band, 0.85–0.99×
   of a box; Lanczos 3 rings to black (MEASURED). Mitchell is the right default.

## Fixes I would try next (expected gain)

| Fix | Expected gain | Label |
| --- | --- | --- |
| Seed the ground key (or a dark key at the measured ground level) whenever Develop opens a master and the measurement succeeds. Find why the butterfly and the striped scarab have none (`ground_key_seeded` absent). | Ground 99 %+ exactly 0, as the scarab and the life-size weevil show, at ≤ 2.5 % near-edge fine-energy cost | MEASURED by ablation |
| Make the baseline toe reach exactly 0 a little below black (for example, subtract the toe's value at y = −k and clamp), or carry the engine's GT1 key into Develop by default. Make the engine photograph's key zero the ground on all subjects. | Pure black with no recipe action | ARGUED |
| Dither the desktop's 8-bit tiles: TPDF ±1 LSB before `as u8` in `display-region.rs`, or upload 16-bit / f16 tiles. Dither JPEG exports. | Treads ≥ 8 px from 11–41 % to 2–7 % of smooth pixels | MEASURED (simulated) |
| Highlight detail: a local-contrast-preserving shoulder (shoulder on a base layer, detail added back) or a gentler top of the display S-curve; a shoulder for baselines without one (weevils). | Up to +30–50 % finest-band contrast in the top tone bin; no flat white glint cores | ARGUED from the ablation (no-shoulder b0 0.80–0.86 vs 0.66–0.72) |
| HDR gamut map: the SDR knee in BT.2020 before the PQ clamp, or a hue-keeping blend. | p95 hue error 8–11° → about 0 relative to the blend | MEASURED relative |
| Display: mipmapped (or CPU area) minification for the remaining 1–2×, or always the next finer stride with an area filter. | b0 aliasing nsr 0.25 → < 0.05 at fit | ARGUED from the table (pure-box strides give 0.04–0.08) |
| Remove Lanczos 3 from the export choices, or clamp its result to the local range before the zero clip. | Removes dark rims (97 k px on the butterfly Web) | MEASURED |

## Hand-offs to the merge lane

These are noted here for the root's fold. The merge lane owns the verdicts.

- **Chroma speckle on grey hair** (butterfly; census #5). Present with no recipe: fine chroma
  2.99 codes rms against luma 5.68. Compare with the best single aligned frame at the same
  spot (1024..1280, 4352..4608) to separate demosaic, remosaic and the fold from real
  iridescence.
- **Translucent overlapping scale layer** at the butterfly wing tear (1536..1792,
  3072..3328). Is the fold blending a defocused foreground layer over the sharp background?
- **Colour-split glint rims** on the close-tile weevil (for example 3072, 3328; 2560, 2816):
  red one side, blue the other. Lateral CA residual or per-channel glint-layer placement?
- **Sub-code 2-px row/column pattern** in smooth defocused areas of the close-tile master
  (9216, 4096; 5632, 256; 7680, 5376). Energy at (π,0)/(0,π) is 14–60× the spectral median.
  Not visible in SDR; it could surface under HDR brightening or local contrast.

## Rig requests

- **Ground-only stack.** One short stack (about 10 planes) of the empty black ground at the
  owner's usual exposure, lamp and aperture, no subject, on any rig night. It separates
  sensor noise around the black point from flare or veil in the ground, which decides whether
  a toe-to-zero or a key is the right default for "pure black". Lowest priority; software
  work does not depend on it.

## What I could not settle

- **Which display path the owner actually uses.** SDR 8-bit, or HDR f16 if Windows HDR is
  active, which would remove the banding of #2. Monitor and OS colour processing are not
  determinable from code.
- **Whether the butterfly's and striped scarab's missing ground key** was the owner's
  removal or a failed measurement. `ground_key_seeded` is false in both recipes.
- **The exact GPU bilinear in gamma space**: modelled in linear light. Interaction smoothness
  was not measured.
- **Prevalence beyond the crops viewed**, for the merge-stage suspects #5–#9.
- **Independent review.** All numbers are author-run. A reviewer should re-choose the
  references (box vs Lanczos vs others for the Web preset; the neutral placement R0 as the
  detail reference) and the tone bins.
