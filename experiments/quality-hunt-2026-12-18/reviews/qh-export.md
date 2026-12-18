# Review of lane qh-export (quality hunt of 2026-12-18)

Reviewer's branch `impl/qh-review-export`, from the lane's head e1a2c15dc. Evidence:
[reviews/qh-export/](qh-export/) (scripts, `results/`, `crops/`, `owner-pairs/`). Research only: nothing in
product code changed, nothing installed. The site in the monorepo was read only (files and `git show`);
its scripts were not run, nothing in its tree, its staging folders, its manifest or any remote was
written, and the live site was not fetched. No key-holding file was opened: the only owner files read
were the two published photographs' folders in the library (`result-edited.avif`, `master.tiff`,
`result.strehl-edits.json`, read only).

## 0. What the review did differently

- **The published files themselves.** The lane measured two photographs that are not on the site (the
  moth and the green-gold scarab, 9504 px). The site's macro album publishes four Strehl photographs,
  each from a 7032 x 4688 original. Two of those originals are in the library and their sha256 prefixes
  equal the site's manifest (white scarab `71327eb8`, African longhorn `d8d94a89`). Running the site's
  own commands from main on them in scratch (`repro_site.py`) rebuilt all twelve published derivatives
  (HDR and SDR, thumb, medium and large) byte for byte: every sha256 prefix and byte count equals the
  manifest's (VERIFIED, `results/` and section 1). Every number below is on the files a visitor gets.
- **Independent encode path.** My Y'CbCr conversion (`rv.py`) was checked against libavif's decode
  (largest difference 0.5 code of 1023), so my arms do not rely on ffmpeg's colour negotiation.
- **Two references, three mappings, two metrics.** References: the published original reduced in
  linear light by Lanczos 3 (L3) and by Mitchell (M, a kernel neither arm uses). Mappings: M1, the
  lane's view203 (Rec.2020 nits to BT.709, 203 nits = white, clipped, sRGB); M2, the PQ code values
  shown as display codes (a perceptually uniform coding of absolute light that weights deep shadows far
  more than M1); and SSIM on PQ luma. Metrics: ssimulacra2 and butteraugli (the lane's binaries) and
  SSIM. Registration by phase correlation: every arm within 0.05 px.
- **A placebo for the resize space.** The same numpy Lanczos 3 as the reference, run on PQ codes:
  81.23 / 74.56 (white scarab, M1 / M2), equal to the site's own swscale resize (81.23 / 74.54). The
  gap is the coding space, not ffmpeg's implementation or alignment.
- **Equal bytes and display sizes.** The site's own command at crf 25 / 20 / 16 / 12 against the linear
  arm at the same rates; and every file reduced to a screen's width (1728 and 1170 px) before scoring.
- **The site-side fix as a command.** `zscale` to linear light, `zscale` Lanczos, back to PQ, then the
  site's libaom settings (`hdr_review.py`, `zlin_cmd`). It scores within 0.15 of the numpy linear arm at
  the same crf, so the fix needs no new tool.

Inputs: white scarab (`ws`, published as `white-scarab`) and African longhorn (`al`,
`african-longhorn`). Tools: ffmpeg 8.1.1 (gyan.dev full build: libaom, libdav1d, zimg), Pillow 12.2.0
with pillow-avif 1.5.5, imagecodecs 2026.3.6 (libavif 1.4.0), ssimulacra2_rs 0.5.2, butteraugli-cli
0.10.0, scikit-image 0.26.0. For entry 02 the lane's probe was rebuilt from this branch (`cargo build
--locked --release -p strehl-edit --example qh-export-probe`, lean environment, log showed Compiling
strehl-edit and Finished, exit 0) and run on the white scarab's master with its recorded edits (no
ground key: none can be measured on it). Candidate 19's development of those edits matches the
published November original (ssimulacra2 93.2 at 3200 px, light ratio 1.000).

## 1. The chain the pages really serve (VERIFIED by reading main and the branch)

- **Gallery tiles** (`MacroImmersiveGallery.tsx`, `PhotoImage`): `<picture>` with
  `<source media="(dynamic-range: high)" type="image/avif">` listing the HDR thumb / medium / large and
  an `<img>` srcset of the SDR sizes; `sizes` is `(max-width: 760px) 95vw, 90vw`, or
  `(max-width: 600px) 80vw, 32vw` on the contact sheet. A phone (390 CSS px at 3x, about 1112 device
  px) picks the medium (1600 px); a 1920 px desktop at 1x (1728 px) picks the large.
- **Lightbox** (`FullscreenPhoto`): the HDR large when `dynamic-range: high` matches, otherwise the SDR
  large; no srcset. Zoom is a CSS transform up to 6x the fitted size (`photo-zoom`), with no larger file,
  so a phone zoomed past about 2.7x, or a 1500 px desktop lightbox past about 2.1x, shows the 3200 px
  file magnified. Native crops of the 3200 px file are therefore a real viewing condition.
- **Download**: a byte copy of the PQ original (39 to 61 MB) for every browser.
- **SDR sizes on main**: the lane's description is right (Hable, Pillow Lanczos on 8-bit codes, quality
  84 / 80 / 72, speed 4). **On the branch**: the same, but from Strehl's SDR export when one exists
  from the same export batch; none exists yet for the published four (the branch's README asks the owner
  to export them).
- **HDR sizes**: `build_travel_assets.py --hdr-only`, unchanged on the branch: swscale Lanczos on the
  decoded PQ Y'CbCr, libaom crf 25, cpu-used 8. The same step builds the HDR sizes of the travel
  albums: 538 Spain photographs carry `hdrSizes` in the manifest, so entry 01 reaches beyond the macro
  album.

## 2. Verdicts

| Entry | Verdict | Lane | Reviewer (published files) |
| --- | --- | --- | --- |
| 01 HDR sizes | confirmed, cause re-attributed | site 54.7 / 64.4, crf 12 82.8 / 84.7; resize and encode of similar weight | site 59.1 / 71.3; crf 16 (zscale fix) 73.5 / 82.1; encoder is the main stage at the large size; resize space worth 0 to 2.6 at equal bytes under M1, 6 to 13 under M2; more at medium and thumb |
| 02 SDR tone map | confirmed, mostly known ground | bfly 7.0, band 2.55 to 0.68 | white scarab 10.2 against branch 83.4; light 0.646; band 2.70 to 0.62 |
| 03 Strehl web ladder | lowered | +20 to +28 HDR, +2 SDR | HDR gain is 01's and needs only a site change; SDR +2 not visible |
| 04 browser scaling | lowered | phone 67 against 94, 12 % light | code space costs 6.4 / 6.7 points and 2.0 / 4.7 % of the light (beyond the linear control) at the phone lightbox; the proposed srcset with today's medium is worse; a denser linear ladder gains about 3.5 on phones, nothing on desktops |
| 05 Mitchell against Lanczos | not checked (moot without 03) | +6 % contrast at 0.25 cy/px | not rerun |
| 06 PQ-domain sharpening | lowered | mismatch high, visibility low | mismatch VERIFIED in code; no ring seen; not on the site |
| 07 Web preset PQ only | re-scoped | Web file dark in Firefox | mechanism confirmed and still open upstream; the site does not use the Web file; the site's own exposure is larger (section 4, item 1) |
| 08 preset knee | confirmed (not re-timed) | speed 0: +0.16 for 41 s against 5.4 s | the lane's own sweep read; Strehl's full-size encode at speed 6 scores 94.9 to 95.4 |

### qh-export-01: the site's HDR sizes (confirmed; the encoder setting is the main stage)

Numbers (MEASURED, `hdr_review.py`, `results/{ws,al}-hdr-review.json`; ssimulacra2 under M1 against
L3 unless named; bytes of the large):

| arm (large, 3200 x 2134) | ws bytes | ws M1 | ws M2 | ws vs M | al bytes | al M1 | al M2 | al vs M |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| site today (published) | 364 K | 59.1 | 54.6 | 61.7 | 392 K | 71.3 | 71.9 | 73.5 |
| site's resize only, no encode | | 81.2 | 74.5 | 83.0 | | 84.7 | 80.2 | 86.4 |
| linear resize, crf 25 (encode only) | 435 K | 60.4 | 62.0 | 62.6 | 460 K | 73.6 | 80.8 | 74.8 |
| site's command, crf 16 | 803 K | 70.9 | 64.6 | 73.2 | 637 K | 78.8 | 75.9 | 80.4 |
| zscale fix, crf 16, cpu-used 8 | 990 K | 73.5 | 77.8 | 75.1 | 732 K | 82.1 | 85.8 | 82.2 |
| linear, crf 12, cpu-used 4 | 1597 K | 79.7 | 84.5 | 80.5 | 952 K | 86.4 | 87.8 | 85.4 |

- **The cause split.** At the large size the encoder setting is the main stage: the encode alone takes
  the white scarab from 100 to 60.4, the PQ-space resize alone to 81.2; on the longhorn 73.6 against
  84.7. The lane's "two stages of similar weight" holds for its moth, not for the published pictures at
  the large size. **At equal bytes** (`results/equal-bytes.txt`, interpolated in log bytes) the linear
  resize is worth -1.8 to +2.0 (ws) and -0.2 to +2.6 (al) under M1; +6.5 to +13.2 and +8.3 to +9.9
  under M2; +0.03 to +0.05 SSIM on PQ luma. So whether the resize space matters at the large size
  depends on how much weight the metric gives deep shadows. M1 is closer to a screen in a lit room;
  M2 counts differences below about 1 nit that a real display's black level and reflections hide.
- **Medium and thumb** (`medium_hdr.py`): the resize space matters more as the reduction grows. Medium
  (what an HDR phone's tile loads): site 55.9 / 67.1; the site's command at crf 16 67.2 / 72.6; zscale
  fix at crf 25 57.9 / 72.7 (+20 % / +23 % bytes); zscale fix at crf 16 72.4 / 82.1 (271 K / 224 K
  against 128 K / 121 K). Thumb: site 44.5 / 59.4; zscale fix at crf 25 57.5 / 72.8 for +8 % / +25 %
  bytes. At the thumb, the space is worth about 13 points at nearly equal bytes.
- **The rate curve.** No sharp knee: each doubling of bytes buys about 10 points (ws) and 9 (al) under
  M1. cpu-used 4 against 8 at crf 16: +0.6, same bytes (the lane's +0.5 to +1.5 holds).
- **Light.** Subject light (reference above 1 nit): site 0.993 (ws) and 0.983 (al); the PQ-space resize
  alone 0.999 and 0.994; brightest 1 %: 0.98 to 1.00. The lane's dimming of bright fine detail (its
  chart: -91 % on a 1 px hair; its moth: -3.5 %) is not measurable on these two pictures; it is
  subject-dependent (thin bright hair on black).
- **At a screen's size.** With the reduction to the screen done in linear light for every arm alike:
  phone width (1170) site 80.0 / 86.6, zscale crf 16 87.7 / 91.5; desktop tile (1728) 73.4 / 82.4
  against 83.6 / 88.9. If browsers reduce HDR images on PQ codes (UNVERIFIED, section 2, entry 04), every
  arm falls to 55 to 69 and the gap shrinks to 0 to 4 points.
- **What I saw** (native 1:1 crops, view203, `crops/`): at the large size the published file smears
  the white scarab's scale rows and bristles into soft patches (`ws-head-site-vs-pqcrf16.png`, origin
  (2380, 450), 300 px) and flattens the longhorn's tuft hairs (`al-antenna-site-vs-zlin16.png`,
  (1450, 20); `al-elytra-site-vs-zlin16.png`, (1300, 650)): visible at 1:1, subtle on the elytra,
  clear on the head. The PQ-space resize alone I could not see: crf 16 with the site's resize against
  crf 16 with the linear resize look the same to me (`ws-elytra-pqcrf16-vs-lincrf16.png`). At the
  medium size the difference is clear on both pictures (`ws-medium-site-vs-zlin16.png`, origin
  (1150, 180); `al-medium-site-vs-zlin16.png`, (600, 300); 250 px). On a 1728 px desktop tile, after a
  linear reduction of both, I can barely tell them apart (`ws-head-disp1728.png`).
- **Ground.** True ground (reference exactly 0 and at least 6 px from any lit pixel; only 1.4 % and
  0.25 % of these frames): the published file keeps code 0 on 35 % / 18 % and reaches PQ code 7 / 6 at
  most (about 0.001 nits); every proposed arm reaches 3 to 6. Black in every arm (`*-placebo.json`).
- **The metric's scale.** ssimulacra2 on these pictures is compressed by kernel choice alone: linear
  Mitchell against linear Lanczos 3 scores about 82 (the lane's moth), the same as the PQ-space resize.
  A score of 59 against 73 is a real, visible loss at 1:1; it does not mean "bad" against "good", and
  absolute values should not be read on the usual SDR scale.
- **Corrected fix.** In the site's `build_travel_assets.py`, one `-vf` and one `-crf` change: `zscale`
  to linear (`npl=10000`), `zscale=w:h:filter=lanczos`, back to PQ, `format=yuv444p10le`; crf 16 at
  cpu-used 8 (crf 20 if bytes matter: 68.2 / 78.6 at 1.9x / 1.5x the large's bytes). Applies to every
  HDR album. No Strehl change needed.
- **Corrected gain.** Large +14.4 (ws) / +10.8 (al) under M1 at 2.7x / 1.9x bytes; medium +16.5 / +15.0
  at 2.1x / 1.8x; thumb +27 / +23 at 1.6x / 1.8x. Visible at 1:1 and at the phone tile's size; barely at
  a desktop tile.
- **Cost and risks.** HDR bytes about 1.5 to 2.7x (white scarab large 0.36 to 0.99 MB; still under the
  SDR large's 1.5 MB). Encode time stays seconds. The ground stays black. It changes every HDR derivative's
  hash (a full re-upload). The view203 score does not see highlights over 203 nits (1 % of the white
  scarab's pixels); an HDR screen look is still owed.
- **Confidence.** High that the published HDR sizes lose visible texture and that the encoder rate is
  the main lever at the large size; medium on the resize space's share (metric-dependent at the large
  size, clear at medium and thumb). Seen with my own eyes.

### qh-export-02: SDR sizes are a tone map (confirmed; mostly known ground)

- MEASURED on a published photograph (`sdr_pair.py`, `results/ws-sdr-pair.json`; reference: candidate
  19's SDR export of the same edits, reduced to 3200 px in linear light). Published SDR large: ssimulacra2
  10.2, light 0.646; light by band of the reference's luminance 2.70 (0.0005 to 0.005), 1.61, 1.15,
  0.83, 0.62 (0.3 to 1). The site's main step on candidate 19's HDR export gives the same (11.5, 0.646):
  the defect is the step, not the November development. The branch's step on candidate 19's SDR export:
  83.4, light 1.004, bands 0.80, 1.03, 1.07, 1.02, 1.00, 1.27 MB against 1.50 MB.
- Seen: very visible at 1:1. Today the white scarab is grey and flat, the scale rows lose their
  contrast, and the ground beside the legs is lifted into visible grey noise; the branch is white, crisp
  and black on the ground (`crops/ws-sdr-elytra-published-vs-branch.png`, origin (1100, 900), and
  `ws-sdr-tarsus-published-vs-branch.png`, (760, 1760), 300 px, decoded sRGB codes).
- Known ground: `frontier-impl-2026-12-10/site-sdr.md` round 1 measured six photographs, three of them
  published (today's large 0.65 to 0.84 of the light; the white scarab 0.65) and described "dark parts
  no longer lifted towards grey". The lane's "FR row 55: 0.82-0.85" understates it. **New** here: the
  band shape (shadows lifted about 2.7x while the top is cut to about 0.62) and that the branch keeps
  only 0.80 of the light in its darkest band, from reading the 10-bit SDR export as 8 bits (small,
  below 0.5 % of white).
- Fix: merge the branch and export the SDR partners (the owner's open decision). Optional: read the
  SDR export at 16 bits in the branch. Gain: the desktop's picture on the site. Confidence: high.

### qh-export-03: a web ladder written by Strehl (lowered)

The HDR part of its gain is entry 01's and the site can have it with one ffmpeg change (the zscale arm
equals the numpy linear arm within 0.15). The SDR part is the lane's +1.9 (88.8 against 86.9), not
rerun: below what anyone sees at 1:1 at these levels. A new export kind, six encodes per photograph
and a manifest contract are not justified by that. Keep as an idea; not an opportunity on this evidence.

### qh-export-04: the browser's own reduction (lowered)

- Mechanism: ARGUED from documentation. Firefox averages encoded sRGB values when it downscales (Mozilla
  bug 1599336, open, reproduced by a triager); Chromium's Skia downscales through mipmaps on encoded
  values (a Chromium change switched software high-quality downscaling from Mitchell to mipmaps); WebKit
  has a similar open report for upsampling. Not measured in a browser; how any browser reduces a PQ
  image is undocumented in what I found.
- MEASURED on the published SDR files (`browser_scale.py`, `results/{ws,al}-browser-scale.json`; truth:
  the published large reduced in linear light; browser models: Mitchell and mipmaps plus bilinear on
  codes; control: Mitchell in linear light on the same file, so only the coding space differs):

  | view | today, code space | same file, linear control | light kept | today's medium | linear rung |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | phone lightbox 1170, ws | 77.9 | 84.3 | 0.976 | 75.4 | 81.3 (1280) |
  | phone lightbox 1170, al | 81.2 | 87.8 | 0.946 | 78.4 | 84.9 (1280) |
  | desktop tile 1728, ws | 82.5 (mip 85.2) | 85.8 | 0.986 | | 84.1 (2048) |
  | desktop tile 1728, al | 83.3 (mip 85.1) | 88.0 | 0.965 | | 85.5 (2048) |
  | laptop tile 2592 (2x), ws / al | 86.5 / 86.4 | 88.0 / 89.0 | 0.993 / 0.981 | | same file |

- So the code-space reduction costs about 6.5 points and 2.0 % (white scarab) to 4.7 % (longhorn) of
  the subject's light at a phone's lightbox, beyond what the linear control loses (0.4 % and 0.7 %).
  The lane's 12 % is its moth (bright hair on black), and its "94" control was a linear Mitchell from Strehl's rendition, which no page can deliver. **The proposed
  fix does not follow from the evidence as written:** a lightbox srcset with today's ladder sends phones
  the medium, which scores lower (75.4 / 78.4) because today's medium is itself a code-space reduction
  of an 8-bit frame. A denser ladder made in linear light (the branch's resize plus rungs at 1280 and
  2048) gains about 3.5 points on phones and 1 to 2 on a desktop tile (nothing under the mipmap model).
- Corrected fix: only after the branch is merged, add 1280 and 2048 rungs and a lightbox srcset that
  keeps the large for zoom. Gain small; storage about 1.3x. For HDR sizes nothing can be said until a
  browser's PQ scaling is measured. Confidence: low to medium.

### qh-export-05: Mitchell against clamped Lanczos 3 (not checked)

The lane proposes no change for today's presets; the switch only matters for 03's ladder, which this
review lowers. Not rerun.

### qh-export-06: HDR sharpening in PQ, preview in sRGB (lowered)

VERIFIED by reading: `export-pipeline.rs` picks `Coding::Pq` for an HDR domain (lines 359 to 362) and
`export-preview.rs` stages `Domain::Sdr` always (line 66). The lane's crop
(`q1-bfly-sharpen-rings.png`) compares the file with an SDR-toned preview, so tone and sharpening are
mixed; at its 3x zoom I see a crisper file than the unsharpened arm and no dark ring I could point to.
The Web preset's file is not used by the site. Keep as a preview mismatch with unshown visibility; low.

### qh-export-07: the Web preset writes PQ only (re-scoped)

- Mechanism confirmed upstream (read 2026-12-18): Mozilla bug 1793091 "HDR images are rendered extremely
  dark" is still ASSIGNED; its patch notes say qcms treats PQ 1.0 as 10,000 nits, so 203-nit content
  lands at 0.02 (about -5.6 stops; the lane's crop mean -5.1 agrees); tone-mapping patches are attached
  and under review, none shown as landed. Chrome tone-maps PQ images to the display; Safari's HDR image
  support has changed several times since 2025 and was not pinned down here.
- The site never serves the Web preset's file, so the entry as written touches only files the owner
  shares by hand. The site's own exposure is larger and is in section 4, item 1.
- Fix as proposed ("Both in one file" for the Web preset) is right for shared files (d6-gainmap's
  recommendation). Confidence medium; not run in a browser.

### qh-export-08: the Web preset's effort (confirmed, not re-timed)

Read from the lane's sweep (`qh-export/results/bfly-web-preset-knee.txt`): speed 0 against speed 6 at
quality 100: 96.0 against 95.9 and 7.37 MB against 7.50 MB; quality 95: 93.9 at 4.16 MB. Timings not
re-run (other lanes were running; a timing tonight would not be clean). Consistent with my own check:
the full-size HDR export at speed 6 scores 94.9 to 95.4 against its uncoded rendition (below). Small.

## 3. The lane's clean findings, tried once each

- **Ground black**: the lane checked SDR sizes only. The HDR sizes, on true ground: largest PQ code 7
  (about 0.001 nits) in the published files, 3 to 6 in the proposed. Holds.
- **No banding in 10-bit files**: the published HDR large at crf 25, +4 stops (view12), at a falloff and
  on the white scarab's dim ground (`crops/al-edge.png`, `crops/ws-ground.png`): no treads. The encoder
  flattens the faint ground noise into smoother, darker patches; at normal view invisible and, if
  anything, closer to black. Holds.
- **Strehl's own encode costs nothing measurable**: candidate 19's full-size HDR export of the white
  scarab (quality 100, speed 6) against its uncoded rendition on four 1024 px crops: 94.9 to 95.4 (M1),
  96.0 to 96.7 (M2), largest PQ error 6 to 9 codes (`results/ws-strehl-encode-cost.log`). Holds.
- **Dither gives no gain**: the published and branch SDR large of the white scarab at +4 stops on its dim
  ground (`crops/ws-sdr-ground-lift4.png`): blocky flattening of sub-code noise by the AV1 encoder, no
  treads; a dither would be flattened by the same encoder at quality 84. Invisible at normal view. The
  refusal stands.

## 4. What the lane missed in its territory

1. **Firefox on an HDR Mac loads the PQ sizes and shows them extremely dark.** Firefox has matched
   `(dynamic-range: high)` on HDR-capable Mac screens since version 100 (Mozilla bug 1751217), and the
   gallery's tiles and lightbox use exactly that query, so such a visitor gets the HDR sizes, which bug
   1793091 renders about 5.6 stops dark. The "Full resolution" link sends the PQ original to every
   browser, dark in Firefox on any platform. ARGUED from documentation and the site's code; not run in
   a browser. Settle with Firefox on an HDR MacBook. Fix options, untested: a gain-map AVIF (Firefox
   would show its SDR base) for the HDR sizes and the download, or an SDR download beside the HDR one.
2. **The medium HDR size is the worst file and the most viewed on HDR phones** (55.9 / 67.1), and there
   the resize space matters as much as the encoder.
3. **The HDR step serves the travel albums too** (538 Spain photographs with HDR sizes); 01's fix
   reaches them with the same change.
4. **The lightbox zooms the 3200 px file up to 6x the fitted size** and never loads more; past about
   2.1x (desktop) to 2.7x (phone) the viewer sees magnified 3200 px pixels while the original has
   7032. Idea, not tested: a larger file or tiles on deep zoom.
5. Evidence defect: the lane's `crops/q5-scarab-main-vs-ref-large.png` caption names three tiles; the
   image has two.

## 5. Not checked

Real browsers and a real HDR display (no browser was run); how Chrome and Safari scale PQ images; the
moth and green-gold scarab numbers (replaced by the published pictures, not rerun); the weevil and the
Madagascan beetle (its source folder is gone); entry 05; entry 08's timings; highlights above 203 nits
on an HDR screen.

## 6. Owner-ready pairs

`reviews/qh-export/owner-pairs/` with `captions.txt`: (1) HDR sizes, today against the zscale fix at
crf 16: white scarab large head, longhorn large antenna, white scarab medium head; (2) SDR sizes, today
against the branch: white scarab elytra, tarsus against the ground, head. Every tile 300 px (one pair
250 px), cut 1:1, transform stated.

## 7. Kept

In git: scripts, `results/` (JSON and logs), `crops/` and `owner-pairs/` (about 6.5 MB). On disk: none
of the renders, encodes, arrays or the probe build (deleted after their numbers were recorded; rebuild
with the scripts and the cargo command in section 0).
