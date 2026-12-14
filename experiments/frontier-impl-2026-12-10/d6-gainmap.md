# Lane d6-gainmap: one Web file for SDR and HDR screens

Research and a prototype, 2026-12-14. Brief: [briefs/d6-gainmap.md](briefs/d6-gainmap.md). Nothing in the
product was changed: no export default, no code, no install. Scripts, numbers and pictures are in
[d6-gainmap/](d6-gainmap/).

## The answer

Yes, with an AVIF. One AVIF whose primary image is Strehl's SDR rendition and which carries a gain map
(a `tmap` derived item, ISO 21496-1 metadata) is shown by Edge 159 on an SDR screen as the SDR rendition, to
the same codes as a plain SDR AVIF of the same quality (MEASURED, headless). Fully applying its gain map
gives back Strehl's HDR rendition: the light above reference white within 0.4 % on three pictures
(MEASURED, libavif decode). That the map is applied on an HDR screen is not verified: a headless screenshot
is SDR.

The cost is size: the gain-map file is 44 to 59 % larger than today's HDR Web file at the owner's quality.
The map must be full size and three-channel; smaller or single-channel maps lose the glints.

A JPEG with a gain map, written by libultrahdr, is the weaker container here. Its SDR side is right, but its
HDR side is decoded in BT.709 and misses the HDR rendition above white by 24 to 76 PQ codes rms, even at
quality 100 (MEASURED).

### Recommendation

1. **Today, with existing settings (the owner's decision).** Switch the Web preset to SDR: AVIF, sRGB, HDR
   off. Anyone sent the file then sees Strehl's SDR rendition in every browser, Firefox included. HDR
   screens lose the glints' headroom. Keep the HDR preset for the site and for HDR viewing. Separately,
   the Web preset's quality 100 makes a 6.4 MB file at 2546 px (the owner's real Web file). Quality 90
   would be a quarter to a third of that (DERIVED from the stand-ins below), but that is a second choice.
2. **What Strehl should build.** A gain-map AVIF export, as a new choice beside the existing ones, off by
   default:
   - an SDR base from the SDR export path;
   - a full-size, three-channel 8-bit gain map;
   - the HDR rendition's colour (PQ, Rec.2020) and `clli` on the `tmap` item.

   AVIF first, not JPEG as the plan said. Details, size and risks are under "What Strehl would build".
3. **What the site's build needs.**
   - Now, whatever Strehl does: make the SDR tiers from the owner's SDR rendition, not from a hable tone map
     of the HDR file (the review's fix 2).
   - If gain-map files are adopted, the build must gain a gain-map path. Today it would make good SDR tiers
     from such a file, but it would drop the HDR tiers and keep the map only in the download (see "The
     site").

## 1. Who honours a gain map today

The research pass (a sub-agent of this lane, web only, generic queries) read the sources below. Where it
read Chromium source at a release tag, the label is VERIFIED from that source. Its findings were not all
re-read by me; the links are given so a review can. "Base" means the primary image: the SDR rendition in
every file this lane proposes.

| Viewer | JPEG with gain map | AVIF with gain map (`tmap`) | PQ AVIF without a map (today's Web file) | Sources |
| --- | --- | --- | --- | --- |
| Chrome and Edge (Chromium), all desktop platforms and Android | HDR screen: map applied, on by default since Chrome 116 (2023-08; Adobe/Ultra HDR XMP form). ISO 21496-1 form parsed by Skia from the m127 branch (DERIVED). SDR screen: base | HDR screen: on by default from Chrome 129 (2024-09); off in 128. The flag is gone in current source (DERIVED). SDR screen: base (DERIVED) | Tone-mapped to the display (Reinhard unless the file carries tone-map metadata). On SDR about half the light on bright subjects (MEASURED by the review in Edge 159) | [1], [2], [3], [5] |
| Edge specifically | No Edge-specific note found. Edge 116 listed with Chrome 116 in a Mozilla bug comment (2023) | Assumed equal to Chromium (UNCONFIRMED) | As Chromium (MEASURED by the review) | [4] |
| Safari 26 (macOS 26, iOS 26) | HDR images on the web since Safari 26.0 (2025-09-15). A gain-map JPEG that rendered as SDR when positioned was fixed in 26.3 | Reported working by a secondary source. An AVIF gain-map distortion bug was moved to Apple's tracker (UNCONFIRMED) | Not checked | [6], [7], [8] |
| Firefox | No support: bug 1832622 open, unassigned. Shows the base | No support found. Shows the base (UNCONFIRMED) | Very dark: bug 1793091 assigned, patches in review, no milestone | [9], [10] |
| macOS 15+, iOS 18+ system viewers (Preview, Quick Look, Photos) | ISO and Apple gain maps ("Adaptive HDR"); SDR look by default | UNCONFIRMED | Not checked | [11] |
| Android 14+ | Ultra HDR JPEG (API 34); ISO 21496-1 JPEG from Android 15 (API 35). Legacy readers show the base | UNCONFIRMED | Not checked | [12], [13] |
| Windows 11 Photos | Not mentioned in release notes as late as 2026-10-23 (UNCONFIRMED) | UNCONFIRMED | Not checked | [14] |

Libraries and standard:
- libavif 1.2.0 (2025-02-25) turned the gain-map API on and installs `avifgainmaputil`. It is no longer
  experimental. The latest release is 1.4.2 (2026-05-26) [15].
- The AVIF specification v1.2.0 (AOM, posted 2025-12-09) defines the tone-map derived image item [16].
- ISO 21496-1:2025 was published in 2025-07 [17].
- libultrahdr v2.0.0 adds AVIF and HEIF output through libheif (LGPL; not built here) [18].
- libvips 8.18 (2025-12-04) handles Ultra HDR JPEG only [19].
- sharp 0.35.0 (2026-06-10) has opt-in, experimental gain-map handling [20].
- Cloudflare Images documents no gain-map handling (UNCONFIRMED; assume it is dropped) [21].

What this means for the owner's visitors:
- Chromium on any screen sees the right picture from a gain-map file (DERIVED from [3]; the HDR side is
  not seen here).
- Firefox sees the SDR base, which is the right SDR picture. That is better than the dark PQ file it shows
  today.
- Safari on HDR screens probably sees the HDR picture (UNCONFIRMED for AVIF).

## 2. What Strehl has

Read in the code at f145f1923 (VERIFIED by reading; nothing changed).

- **AVIF** (`crates/strehl-edit/src/avif.rs`, `export_avif_job`). One rav1e 0.8.1 encode, 10-bit 4:4:4,
  full range, in a container from `avif-serialize` 0.8.9 (BSD-3).
  - HDR: PQ, Rec.2020 by default, with a `clli` box.
  - SDR: the sRGB transfer, in sRGB, Display P3 or Rec.2020 primaries.
  - `avif-serialize` 0.8.9 has no gain-map support: no `tmap`, `altr`, `grpl` or `dimg` in its source
    (VERIFIED, grep of the crate in the Cargo registry).
- **JPEG** (`export.rs`, `save_sdr`): the `image` crate's `JpegEncoder`, SDR only, with Exif and XMP
  segments inserted. `ExportSettings::validate` refuses HDR for anything but AVIF.
- **The two renditions** (`export-pipeline.rs`, `Domain`; `image.rs`). Both are computed per sample from
  the same developed value:
  - `Domain::Sdr`: the recipe, then the highlight shoulder, the gamut knee and grey blend, then the sRGB
    encode and the baseline's contrast S-curve. The values are display-coded, 0 to 1.
  - `Domain::Hdr`: the same recipe and contrast curve, extended above white by its tangent, decoded to
    linear and multiplied by the reference white (203 nits). The values are absolute nits in the output
    primaries, clamped at the recipe's peak (1000 nits for these pictures).
  - Each export develops its own staged buffer (`Job::staged_buffer(domain)`): resize, then sharpening
    (sRGB-coded luminance for SDR, PQ-coded for HDR), then any scale bar. Both renditions therefore exist
    as pixels only in separate exports today. A gain-map export would develop both buffers in one job.
- **What a gain map needs from Strehl**:
  - both staged buffers at the output size;
  - a per-channel log2 ratio of the HDR light to the SDR light (decoded and times 203 nits), each in its
    own primaries, with small offsets;
  - an 8-bit map encoded by rav1e, a second time;
  - the ISO 21496-1 metadata;
  - a container with three items (base `av01`, map `av01`, `tmap`), a `dimg` reference and an `altr`
    group.

## 3. The prototype

### Inputs

- Three of the owner's pictures (harlequin, moth, scarab), read only, developed with their saved recipes by
  candidate 10's command line (`strehl-cli.exe` SHA-256 `8cb96750...`, copied to scratch):
  - once as a 16-bit SDR TIFF;
  - once as an HDR AVIF (`--hdr --quality 100 --speed 10`).
  - The output hashes equal the screen-rest lane's (`results/identities.txt`), so the develop is
    deterministic.
- Both reduced to 2546 px with lane screen-rest's emulation of the product's reduced export (Mitchell in
  linear light, then the product's output sharpening; `scripts/proto.py web`). Everything below is at the
  owner's Web size and is DERIVED from that emulation, not from the desktop's own Web export.
- HDR peaks: harlequin 221 nits, moth 1000, scarab 1000 (`results/<tag>-web-info.json`).

### Tools installed, all in scratch, removed at the end

- **libavif 1.4.2** prebuilt Windows binaries (`avifenc`, `avifgainmaputil`, `avifdec`; BSD-2; aom
  3.14.1 encoder, dav1d 1.5.3 decoder). From the project's GitHub release `windows-artifacts.zip`, SHA-256
  `cb2d9fea...`.
- **libultrahdr v2.0.2** (Apache-2.0 / MIT), built from source with Visual Studio's CMake
  (`scripts/build-uhdr.sh`). Its libjpeg-turbo was fetched and built by its CMake.
  - libheif (LGPL) and SMPTE 2094-50 were switched off.
  - It writes both ISO 21496-1 and Ultra HDR XMP metadata.
- Already present and used: imagecodecs 2026.3.6 (libavif 1.4.0 decode), Pillow 12.2.0, Edge 159.0.4402.55.

### Files written per picture (`scripts/proto.py encode`)

| File | What it is |
| --- | --- |
| `today-hdr-q99.avif` | Stand-in for today's Web file: PQ, Rec.2020, 10-bit 4:4:4, with Strehl's `clli` values. libavif quality 99 is aom quantizer 1, the nearest to Strehl's quality 100 (rav1e quantizer 1) |
| `sdr-q99.avif` | The SDR rendition as a plain 10-bit sRGB AVIF |
| `gm-q99.avif` | **The candidate.** SDR base (10-bit sRGB) plus a full-size 4:4:4 8-bit gain map, both at quality 99. Alternate image PQ, Rec.2020, with `clli` (`avifgainmaputil combine`) |
| `gm-q90.avif`, `today-hdr-q90.avif`, `sdr-q90.avif` | The same at quality 90 |
| `gm-q90-g1.avif` | Single-channel (luminance) gain map |
| `gm-q90-ds2.avif` | Gain map at half size |
| `gm-lossless.avif` | Lossless base and map: the arithmetic alone |
| `control-flat-gm-q90.avif` | **Control**: the SDR rendition as its own alternate, so the map carries nothing |
| `gm-q100.jpg`, `gm-q95.jpg`, `gm-q90.jpg` | libultrahdr JPEG: SDR base from the 8-bit SDR rendition, HDR intent PQ Rec.2020, multichannel map at full size, target peak 1000 nits |

The candidate's structure (`results/boxes.txt`, VERIFIED by parsing the file):
- `ftyp` brands `avif mif1 miaf MA1A tmap`;
- items 1 `av01` (primary, colr nclx 1/13/1), 2 `tmap` (colr 9/16/9 and `clli`), 3 `av01` (the map);
- a `dimg` reference and an `altr` group.

### The SDR side in Edge 159

Method: the review's (`scripts/shoot.py`).
- Headless, local files, a fresh profile in scratch, the network closed, device scale 1.
- Five 400 px native windows per page: the SDR rendition as an 8-bit PNG, `sdr-q99.avif`,
  `today-hdr-q99.avif`, `gm-q99.avif` and `gm-q95.jpg`.
- Two regions per picture, picked by script (`results/edge-picks.json`): the most pixels above reference
  white, and the most colour.
- 12 runs, each exit 0, no process left (`results/edge-runs.txt`). The owner's Edge was not touched.

Controls (MEASURED):
- The PNG panel equals the SDR rendition to 0 codes in every default shot, so the screenshot path is
  faithful.
- With `--force-color-profile=hdr10`, the shots change by 1 to 6 codes for every panel, the PNG included.
  The gain-map panel stays identical to the plain SDR AVIF panel there too. So headless Edge applies no
  headroom, and the HDR side cannot be photographed this way.

Results (MEASURED, default shots; `results/edge-summary.txt`). Each panel against the SDR rendition:
light is the ratio of mean display-linear light, codes are 8-bit, dE is OKLab x 100 at the 99th
percentile of lit pixels.

| Region | today's HDR Web file (stand-in) | gain-map AVIF q99 | plain SDR AVIF q99 | gain-map JPEG q95 |
| --- | --- | --- | --- | --- |
| harlequin, colour | light 0.967, dE 2.25 | light 1.000, mean 0.56, max 4, dE 0.67 | identical to the gain-map AVIF | light 1.000, mean 2.29, dE 2.34 |
| moth, highlights | light 0.613, dE 16.6 | light 1.000, mean 0.58, max 6, dE 0.71 | identical | light 0.999, mean 2.40, dE 2.96 |
| moth, colour | light 0.533, dE 16.1 | light 0.998, mean 0.60, max 6, dE 0.59 | identical | light 0.999, mean 2.91, dE 2.56 |
| scarab, highlights (the colour pick is the same window) | light 0.543, dE 19.3 | light 1.000, mean 0.62, max 7, dE 0.66 | identical | light 1.000, mean 2.81, dE 2.71 |

- The stand-in for today's file reproduces the review's finding on Strehl's own files (0.97 on the
  harlequin, 0.51 to 0.53 on the moth and scarab). Without the `clli` box a first run gave 0.50 on the
  harlequin too: Chromium reads the content peak from it (MEASURED, first run, not kept).
- In Edge, the gain-map AVIF draws exactly the codes of a plain SDR AVIF of the same quality. Its distance
  from the rendition is the coding alone: mean 0.47 to 0.62 codes, at most 7.
- The JPEG is further off: 4:2:0 chroma at quality 95.

Pictures (native, 400 px panels cut from the Edge screenshots; left to right: SDR rendition, today's HDR Web
file, gain-map AVIF):
- [moth, highlights](d6-gainmap/pictures/d6g-edge159-moth-highlights-x1950-y0-s400-sdr-vs-today-vs-gainmap.png)
- [scarab, highlights](d6-gainmap/pictures/d6g-edge159-scarab-highlights-x1350-y650-s400-sdr-vs-today-vs-gainmap.png)
- [moth, colour](d6-gainmap/pictures/d6g-edge159-moth-colour-x200-y750-s400-sdr-vs-today-vs-gainmap.png)
- [harlequin, colour](d6-gainmap/pictures/d6g-edge159-harl-colour-x1600-y550-s400-sdr-vs-today-vs-gainmap.png)

The origins are in the file names: x and y of the window in the 2546 px picture. To the eye, today's file
is about a stop darker on the moth and scarab, and the gain-map AVIF cannot be told from the SDR rendition
(ARGUED).

### The HDR side, decoded

The gain map was applied by libavif's `avifgainmaputil tonemap` at the file's alternate headroom (2.31 for
the moth, 2.30 for the scarab, 0.12 for the harlequin). For the JPEG, `ultrahdr_app -m 1` gave PQ output.
Each result was compared with the HDR rendition (`scripts/proto.py check`). The figures are 10-bit PQ code
errors (rms), and light as ratios. The full tables are in `results/<tag>-table.txt`.

| File | harlequin: rms where lum > 1 nit / above white; light above white | moth | scarab |
| --- | --- | --- | --- |
| today's HDR file q99 (coding alone) | 1.65 / 1.93; 1.002 | 1.84 / 2.09; 1.000 | 1.93 / 2.10; 1.000 |
| gain-map AVIF q99 | 1.35 / 1.40; 1.002 | 3.00 / 5.07; 0.999 | 5.02 / 4.70; 0.996 |
| gain-map AVIF lossless (8-bit map) | 0.62 / 0.45; 1.002 | 1.83 / 3.79; 0.999 | 2.59 / 4.25; 0.997 |
| gain-map AVIF q90 | 5.52 / 16.2; 0.979 | 10.1 / 11.8; 0.990 | 13.3 / 9.50; 0.989 |
| today's HDR file q90 | 6.97 / 16.5; 0.991 | 10.4 / 15.7; 0.999 | 10.5 / 16.0; 0.998 |
| **control**: flat map q90 | 6.45 / 14.4; 0.932 | 21.9 / 91.4; 0.500 | 26.2 / 66.8; 0.532 |
| half-size map q90 | 6.05 / 19.8; 0.925 | 17.0 / 47.7; 0.721 | 19.8 / 48.6; 0.727 |
| single-channel map q90 | 5.87 / 10.3; 0.977 | 20.8 / 79.4; 0.991 | 24.7 / 35.8; 0.992 |
| gain-map JPEG q100 (libultrahdr) | 3.54 / 2.34; 1.006 | 15.9 / 70.5; 1.010 | 17.2 / 24.3; 1.001 |
| gain-map JPEG q95 | 8.45 / 7.03; 0.987 | 20.0 / 72.5; 1.016 | 20.9 / 28.3; 1.012 |

The measure, and its control:
- The control shows the measure can fail. With a map that carries nothing, the moth's and scarab's
  brightest 0.1 % come back at 0.32 and 0.50 of their light, and the error above white is 67 to 91 codes.
- The harlequin is a weak test: its picture barely leaves SDR (2 in 10 million pixels above white).

What it shows:
- **The gain-map AVIF reconstructs the HDR rendition.** At q99, the light above white is within 0.4 % on
  all three, and the brightest 0.1 % within 0.5 %. Its code error where the HDR rendition lies above white
  is 4.7 to 5.1 on the moth and scarab, against 2.1 for today's HDR file at the same quality. At quality
  90 the two files are alike (9.5 to 16 against 15.7 to 16).
- **The plan's acceptance (0.5 PQ codes rms) is not met** by libavif's map, even lossless:
  - The lossless file gives 3.8 to 4.3 above white on the moth and scarab.
  - A 10-bit lossless map gives 2.7 and 4.1 (`results/gainmap-depth10-test.txt`).
  - The light stays within 0.3 %, so this is probably hue and quantisation detail in the glints, not light.
  - Whether 4 PQ codes above 203 nits can be seen on an HDR screen is UNVERIFIED. Whether a map that Strehl
    computes itself (its own range, gamma and offsets) would do better is UNVERIFIED.
- **The map must be full size and three-channel.** Half size loses 28 % of the light above white on the
  moth and scarab. A single channel keeps the light but errs by 36 to 79 codes there, because glint hues
  differ between the renditions. This confirms the plan's "not proposed: a reduced gain map".
- **The JPEG's HDR side is poor.**
  - libultrahdr made the map in the base's colour space and decodes into BT.709. Its output read as
    BT.709 matches each channel to 1 % on the harlequin; read as Rec.2020 it is off by 9 to 14 % in red
    and blue (`results/jpeg-decode-gamut.txt`, MEASURED).
  - So Rec.2020 colour beyond BT.709 is lost, and the moth's error above white is 70 codes even at quality
    100.
  - Its metadata range is also very wide: minimum boost 5e-5, maximum 4.92 (`results/<tag>-gainmap-metadata.txt`).
  - A JPEG writer that keeps the alternate's primaries might do better (UNVERIFIED).

### Sizes and times

The renditions are 2546 x 1697. The times are the rough wall times of single runs of libavif (aom speed 6,
all threads) and libultrahdr on this PC. They are not Strehl's encoder: the owner's Web preset uses rav1e at
speed 0.

| Picture | today's HDR q99 | SDR AVIF q99 | **gain-map AVIF q99** | today's HDR q90 | gain-map AVIF q90 | gain-map JPEG q95 | SDR JPEG q90 (Pillow) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| harlequin | 4 119 KB, 0.7 s | 3 606 KB | **6 544 KB (+59 %), 1.2 s** | 974 KB | 2 197 KB | 3 566 KB, 0.2 s | 942 KB |
| moth | 5 940 KB, 0.4 s | 7 067 KB | **9 226 KB (+55 %), 1.4 s** | 1 781 KB | 3 069 KB | 5 519 KB | 1 698 KB |
| scarab | 1 850 KB, 0.3 s | 2 029 KB | **2 667 KB (+44 %), 0.8 s** | 567 KB | 869 KB | 2 339 KB | 581 KB |

- The owner's one real Web file is 6 352 KB at 2546 x 1697 (another subject).
- A gain-map file at q99 is smaller than the HDR and SDR files together (6.5 against 7.7 MB on the
  harlequin).
- The base inside the gain-map AVIF is byte-for-byte the plain SDR AVIF's coding: Pillow and libavif decode
  identical pixels from both (`results/pillow-read.txt`).
- The map is not small on these recipes. The HDR rendition is brighter than the SDR one by more than 1 % on
  4 % (scarab) to 19 % (moth) of pixels, and the harlequin's map adds 59 % although only its glints differ.
  The difference between the two renditions is spread thinly across the body (median log2 ratio near 0,
  5th to 95th percentile -0.06 to +0.12 on the harlequin; `scripts/ratio.py`), and the coder pays for it. D2 (one roll-off for
  both renditions) would shrink this. The size it would save is UNVERIFIED.

## 4. The site

Read only: `tools/photos/build_photos.py` and `build_travel_assets.py`.

- The macro album's sources are the full-size HDR exports (`result-edited.avif`).
  - SDR tiers: `source_is_hdr` sees PQ in the first `colr nclx` before `mdat`, so the file is tone-mapped
    with ffmpeg (hable) and the tiers encoded by Pillow.
  - HDR tiers (640, 1600, 3200 px): ffmpeg with libaom re-encodes PQ AVIFs, for photos flagged `hdr`.
  - The download is a byte copy.
- **Fed a gain-map AVIF**, the build would do this:
  - `source_is_hdr` returns False. The first `colr` is the base's 1/13/1 (VERIFIED with the same logic,
    `scripts/inspect_boxes.py`, `results/boxes.txt`).
  - So the SDR tiers are made from the base, which is the owner's SDR rendition. Pillow 12.2 reads the base
    exactly (VERIFIED). That the site's `pillow_avif` plugin does the same is ARGUED.
  - The photo is flagged not HDR, so no HDR tiers are built. The resized tiers carry no map, so HDR
    visitors in the gallery lose the headroom. The download keeps the whole file and its map.
- **What the build needs.**
  - Now, independent of D6: take the SDR tiers from the owner's SDR rendition (an SDR export, or the base
    of a gain-map file) instead of hable.
  - For gain-map tiers: split the file, resize both images and recombine per tier. For example:
    `avifgainmaputil tonemap --headroom 0` and `--headroom <alternate>`, resize each, then `combine`. That
    costs about a second per tier at these sizes (DERIVED from the times above).
  - Then serve one `<img>` for both screens. Or keep the present two-tier `<picture>` and build the HDR
    tiers from the alternate.
  - Its HDR test must look for the `tmap` brand, not only the first `colr`.
  - Cloudflare R2 serves bytes as stored. Nothing on the delivery path is known to strip the map
    (ARGUED).

## 5. What Strehl would build (a proposal; nothing built)

- **Container.** AVIF with a `tmap` item.
  - JPEG is not first, contrary to the plan:
    - Firefox ignores both, so the base shows either way.
    - Chromium and Safari 26 read both.
    - The JPEG measured here loses the HDR rendition's colour.
    - Strehl's JPEG path is 8-bit SDR and would need a second encode and MPF/ISO segments anyway.
  - A JPEG option can follow if a viewer that matters reads only JPEG (Android before 15 and Windows Photos
    are UNCONFIRMED for AVIF).
- **Where.** A new export choice in `export.rs` / `avif.rs` (for example `ExportSettings.gain_map`, omitted
  when false so old readers are unaffected).
  - One job develops both staged buffers at the output size: the SDR domain in sRGB, the HDR domain in
    Rec.2020.
  - The base goes through the existing SDR path unchanged.
  - The map is a per-channel log2((HDR + o) / (SDR x 203 + o)) in linear light, quantised to 8 bits between
    its measured minimum and maximum, full size, encoded 4:4:4 by rav1e as a second still.
  - The ISO 21496-1 metadata (version, minimum, maximum, gamma, offsets, base headroom 0, alternate headroom
    log2(peak / 203)) is written into the `tmap` item.
  - The container needs boxes that `avif-serialize` 0.8.9 lacks. Extend it in-tree (BSD-3), or write the
    `meta` with Strehl's own writer:
    - `ftyp` brand `tmap`;
    - three items, `iref dimg` (tmap to base, map);
    - `grpl altr` (tmap, base);
    - `colr` and `clli` on the `tmap`;
    - the item data.
- **Size of the work** (ARGUED): a few hundred lines for the map, the metadata and the boxes, plus tests:
  - a round trip through libavif's decoder in CI or a fixture;
  - the base byte-equal to the SDR export;
  - the flat-map control.
  - Export time: a second develop of the same picture and a second rav1e encode. Not measured in the product
    (rule 51 applies before it ships).
- **Risks.**
  - HDR-screen behaviour is unverified on any real screen here.
  - Safari's AVIF gain maps are UNCONFIRMED.
  - Size grows 44 to 59 % at the owner's quality.
  - The site's tiers drop the map until its build changes.
  - Libraries that re-encode (Pillow, ffmpeg, most CDNs) drop the map silently.
  - `altr` and `grpl` rules changed in libavif 1.3.0, so the writer must follow AVIF 1.2.0 exactly and be
    checked against libavif and Chromium.

## Acceptance lines of the brief

| Line | Result |
| --- | --- |
| Support table with a source per cell | Done, with UNCONFIRMED cells marked (section 1) |
| What Strehl has (code read, no default changed) | Done (section 2) |
| Prototype from three pictures with permissive tools | Done: libavif 1.4.2 and libultrahdr 2.0.2 |
| SDR viewer of the new file sees the SDR export, in Edge, native | Pass for the gain-map AVIF: same codes as a plain SDR AVIF; within 0.47 to 0.62 codes mean and 7 max of the rendition (MEASURED) |
| HDR side by decoding with the gain applied | Light above white within 0.4 % (MEASURED). The plan's 0.5 PQ codes rms: fail (3.8 to 4.3 lossless). On-screen HDR look: not verified |
| Sizes and times | Done (rough, libavif, not rav1e) |
| What the site needs | Done (section 4) |

## What is not verified

- Any HDR screen: headless Edge composites for SDR, and `hdr10` does not apply headroom (MEASURED). Whether
  Edge 159 on the owner's HDR display applies the map, and how it looks, is not known.
- Safari, Firefox, Windows Photos and Android were not run. Their rows rest on the sources.
- The files are not the product's: the reduction is lane screen-rest's emulation, and the encoder is
  libavif with aom, not rav1e. Strehl's own quality 100 at speed 0 will give other sizes.
- Whether a Strehl-computed map meets 0.5 PQ codes, and what D2 saves in size.

## Scratch

`C:\strehl-scratch\impl\d6-gainmap\` held the developed pictures, the reduced renditions, the files, the
tools, the Edge profile and the screenshots. It was deleted at the end, one `Remove-Item -LiteralPath` per
subfolder. Under rule 58 the renders are replaced by:
- their commands (`scripts/develop.py`, `scripts/proto.py`);
- the build identity (`results/identities.txt`);
- the hashes of the inputs and key outputs (`results/outputs-sha256.txt`).

No review of them is scheduled. The libavif binaries and the libultrahdr build were removed with it. Nothing
was installed system-wide. The owner's library, exports and browser were read only or untouched.

## Sources

Dates are those of the page or the release.

1. Chromium `third_party/blink/common/features.cc`, `kGainmapHdrImages`: disabled at tag 115.0.5790.98,
   enabled at 116.0.5845.96. https://chromium.googlesource.com/chromium/src/+/refs/tags/116.0.5845.96/third_party/blink/common/features.cc
2. Skia, "Reland: Decode and encode ISO 21496-1 JPEG images", 2024-05-21,
   https://skia.googlesource.com/skia/+/c6bb2106c13b23d67f95562c99ade38d4b0e2eb1 ; branch `chrome/m127`
   `src/codec/SkJpegMetadataDecoderImpl.cpp`.
3. Chromium `features.cc`, `kAvifGainmapHdrImages`: disabled at 125.0.6422.60 and 128.0.6613.84, enabled at
   129.0.6668.58 and 130.0.6723.58. The current `avif_image_decoder.cc` decodes the gain map without a
   feature check:
   https://chromium.googlesource.com/chromium/src/+/main/third_party/blink/renderer/platform/image-decoders/avif/avif_image_decoder.cc
4. Mozilla bug 1832622, comment 3 (2023): "Chrome v116+, MS Edge v116+",
   https://bugzilla.mozilla.org/show_bug.cgi?id=1832622
5. Chromium `cc/paint/tone_map_util.cc` (PQ and HLG tone map, Reinhard by default),
   https://chromium.googlesource.com/chromium/src/+/aa6dc33d901b79097eb7440d2e201ecdf56db341/cc/paint/tone_map_util.cc
6. WebKit Features in Safari 26.0, 2025-09-15, https://webkit.org/?p=17333
7. WebKit Features for Safari 26.3, https://webkit.org/blog/17798/webkit-features-for-safari-26-3/ ; WebKit
   bug 301398, fixed 2025-10-27, https://bugs.webkit.org/show_bug.cgi?id=301398
8. WebKit bug 295354 (AVIF gain map distorted), resolved moved,
   https://bugs.webkit.org/show_bug.cgi?id=295354 ; secondary report 2025-06-12,
   https://gregbenzphotography.com/photography-reviews/apple-safari-now-supports-hdr-photography/
9. Mozilla bug 1832622 (JPEG gain maps), open as of 2026-11.
10. Mozilla bug 1793091 (HDR images rendered extremely dark), assigned, no milestone, as of 2026-12,
    https://bugzilla.mozilla.org/show_bug.cgi?id=1793091
11. Apple WWDC24 session 10177, https://developer.apple.com/videos/play/wwdc2024/10177/
12. Android, Ultra HDR image format v1.1, https://developer.android.com/media/platform/hdr-image-format
13. Android, display Ultra HDR (API 34), https://developer.android.com/media/grow/ultra-hdr/display
14. Windows Photos release notes, 2026-10-23,
    https://learn.microsoft.com/en-us/windows-insider/release-notes/apps/photos
15. libavif CHANGELOG (1.1.0 2024-07-11; 1.2.0 2025-02-25; 1.3.0 2025-05-09; 1.4.0 2026-03-04), release
    1.4.2 2026-05-26, https://github.com/AOMediaCodec/libavif/blob/main/CHANGELOG.md
16. AOM, AVIF v1.2.0, posted 2025-12-09,
    https://aomedia.org/docs/AV1%20Image%20File%20Format%20(AVIF)%20v1.2.0.pdf
17. ISO 21496-1:2025, https://www.iso.org/standard/86775.html (date from the indexed entry; the page
    refused the fetch).
18. libultrahdr releases, https://github.com/google/libultrahdr/releases (v2.0.2 tagged 2026-08-13 per
    the GitHub API).
19. libvips 8.18, 2025-12-04, https://www.libvips.org/2025/12/04/What's-new-in-8.18.html
20. sharp issue 4314 (v0.35.0, 2026-06-10), https://github.com/lovell/sharp/issues/4314
21. Cloudflare Images documentation, https://developers.cloudflare.com/images/llms-full.txt
