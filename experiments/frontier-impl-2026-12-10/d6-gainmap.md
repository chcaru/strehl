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

## 2026-12-14, afternoon: the review's corrections, accepted

The review ([reviews/d6-gainmap.md](reviews/d6-gainmap.md) on `impl/review-screen` d0d3653a9) was read in full. Its
four corrections are accepted. Where they disagree with the sections above, they replace them:

1. **The support table.** Read each cell as the review's section 2 has it.
   - Edge has no Microsoft source; its only source is a user comment in a Mozilla bug.
   - Safari's AVIF gain maps rest on a third-party review, and WebKit bug 295354 is not marked fixed.
   - Android's AVIF gain maps are secondary.
   - Apple's system viewers name gain maps in JPEG and HEIC, not AVIF.
   - Chromium's tone map for PQ without a map is Skia's reference-white curve (`ui/gfx/tone_map_util.cc`), not
     Reinhard.
   - Edge 159 applying an AVIF map is now VERIFIED (the review's fixture, and section B below).
2. **The JPEG finding** came from libultrahdr's settings (the map in BT.709, 1e-7 offsets, about 22 stops over
   8 bits), not from JPEG. For files sent to phones JPEG still reaches more viewers; "AVIF first" holds for the
   Web preset and the site only.
3. **The 0.5-code target was the wrong bar.** The bar is the review's: the HDR side as close to the HDR
   rendition as today's HDR Web file is, by deltaE ITP (BT.2124) per luminance band.
4. **The prototype lifted the black ground** on the HDR side (libavif's 1/64 offsets). The build below fixes
   that.

## 2026-12-14, afternoon: built in Strehl behind a switch

Branch `impl/d6-gainmap`, after merging main b3d76ea8c (d8c242053). Code commits:
- 74a81c453: the engine, the command line, tests and the switch's declaration;
- 87c1a9c1b: the ground's 24-stop gain with map gamma 4, and the map computed against the plain base.

Scratch `C:\strehl-scratch\impl\d6-gainmap\`. Scripts, numbers, fixtures and pictures of this section are in
[d6-gainmap/impl/](d6-gainmap/impl/). No GPU work was needed: exports run on the CPU, so the GPU lock was not
taken.

### What was built

- **`ExportSettings.gain_map: bool`** (`crates/strehl-edit/src/export.rs`). Off by default, and left out of the
  JSON when off. It is valid only with `format: avif` and `hdr: true`; `validate` refuses it otherwise.
  `ExportReport` gains `gain_map: Option<GainMapReport>`, also left out when absent. `GainMapReport` holds:
  - the base's and the map's AV1 bytes;
  - the alternate headroom;
  - the per-channel minimum and maximum gain;
  - the "no change" code.
- **`crates/strehl-edit/src/avif-gainmap.rs`** (new).
  - `export_gainmap_avif_job` develops both renditions in one job (`renditions`), computes the map
    (`compute_map`), codes it with rav1e (`encode_rgb`) and writes the container (`write_file`).
  - The plain AVIF export's pixel loop moved unchanged from `export_avif_job` into `avif::color_pass`, which
    both writers call. A pass can also keep its values and can skip coding.
- **The switch `STREHL_GAIN_MAP`** (`finish-switches.rs`, `gain_map_offered()`, default off). It is declared in
  `scripts/check-defaults.py` as a control switch. It gates the command line and, later, the desktop, not the
  engine: the engine writes a map only when the setting asks.
- **The command line.** `strehl-cli develop --gain-map` implies `--hdr`. It is refused with "--gain-map is
  behind STREHL_GAIN_MAP=on" unless the switch is on.
- **For reviews only:**
  - `gain_map_renditions()` (hidden, public) returns the two uncoded renditions at the output size. Experiments
    measure decoded files against it; the product does not call it.
  - `crates/strehl-edit/examples/gainmap-web.rs` runs one photograph through the owner's Web preset (AVIF,
    Rec.2020, HDR, quality 100, speed 0, Mitchell to 2546 px, sharpening 0.5 / 0.8 / 0.016) three ways (today's
    HDR file, the plain SDR AVIF, the gain-map AVIF). It also writes the renditions.

### The file

- **Primary item: the SDR base.** sRGB (nclx 1/13/1), 10-bit 4:4:4. It is made by `color_pass` with the plain
  SDR AVIF export's own settings (`hdr: false`, `color_space: srgb`, the photograph's sRGB knee taken from the
  master, the same quality, speed and tiles). So its AV1 bytes are the SDR export's, and it is pixel for pixel
  what that export decodes to.
- **The `tmap` item.** Its payload is ISO 21496-1 metadata (142 bytes: version 0, three channels,
  `use_base_colour_space` 0, offsets 0, base headroom 0, alternate headroom log2(MaxCLL / 203)). It carries:
  - nclx with the HDR export's primaries, PQ and its matrix (9/16/9 for Rec.2020);
  - `clli` from the HDR pass, computed as the HDR export computes it;
  - `pixi` 10.
- **The gain map.** A hidden `av01` item, full size, three channels, 10-bit 4:4:4, identity matrix (nclx
  2/2/0).
- **Exif item**, as in every AVIF export.
- **Links:** `dimg` 2 -> [1, 3], `cdsc` 4 -> [1], `altr` group [2, 1], brand `tmap`.

The map:
- **The gain.** Per pixel and channel, in the HDR primaries and linear light:
  `g = log2((hdr/203 + d) / (sdr + d))`, with `d` = 2^-14 used only in this computation. Each channel's range
  is its content, clamped at -8 stops, with "no change" an exact code.
- **The ground.** Where a channel of the HDR rendition is exactly 0 (the keyed ground), its gain is 24 stops
  down. Such a channel's map is stored with ISO gamma 4: codes crowd towards "no change" (a step near 0.01 stop
  there) and the long way down costs few codes. Other channels have gamma 1. With zero offsets, a viewer
  computes `sdr x 2^g`. The base's coding ringing and any SDR sharpening halo on the ground are therefore cut
  24 stops, so the ground decodes to black.
- **The map's quality** is the colour image's quality, the same rav1e quantizer. The review measured a map at
  quality 80 with three times the candidate's error (deltaE ITP median 5.2 against 1.8 above 203 nits on the
  moth), so a cheaper map is not offered.

### How it is written: Strehl's own boxes, not a fork

`avif-serialize` 0.8.9 (BSD-3) has no `tmap`, `altr`, `grpl` or `dimg` (VERIFIED, grep of the crate). Strehl
writes the gain-map file's boxes itself, in about 300 lines of `avif-gainmap.rs`. The reasons:
- **Licence.** No BSD code is copied, so the file stays MIT OR Apache-2.0 with no notice to carry. libavif's
  `write.c` (BSD-2) was read for the field order of the metadata only.
- **Size and upkeep.** A fork or patch would be the same new code inside someone else's single-image API,
  rebased on each upstream release.
- **Risk.** The layout follows libavif 1.4.2's own output, compared box by box (`impl/results/boxdump-*.txt`). It
  is checked by libavif's parser and by Edge (below).

No C library was added. The encoder is the export's rav1e.

### A. With the switch off, every export is byte-identical (requirement 1)

MEASURED (`impl/scripts/byteident.py`, `impl/results/byteident-74a81c453.txt`). The harlequin's master and saved recipe
went through `develop` in every format the command line writes: HDR AVIF (quality 90, speed 10), SDR AVIF,
TIFF, PNG and JPEG. Each format was run three times:
- candidate 10's installed command line (`8cb96750...`);
- this branch's (`5c063c59...`, built from 74a81c453);
- this branch's with `STREHL_GAIN_MAP=on` but no `--gain-map`.

All 15 runs exit 0, and the three hashes are equal in every format ("ALL IDENTICAL: True").
`tests/export-freeze.rs` (option-free exports frozen to the pre-P7 build) passes too.
87c1a9c1b changed only `avif-gainmap.rs` and its tests, which the off path does not call. The check was rerun on
its build (`a5dabcc7...`): all 15 runs exit 0, and all hashes are again equal
(`impl/results/byteident-87c1a9c1b.txt`; the first run is `byteident-74a81c453.txt`).

### B. The map is read and applied: fixtures in Edge 159 and libavif

The review's test, roles turned:
- the base is HDR (PQ, horizontal bars, 1000 and 20 nits, base headroom 2.3);
- the alternate is SDR (vertical bars, headroom 0).

At headroom 0, a viewer that applies the map shows vertical bars; one that ignores it shows horizontal bars.
Strehl's container was written by the ignored test `write_swapped_fixture` with three maps: 10-bit (as the
export writes it), 8-bit, and 10-bit with gamma 4 (as a channel with ground is stored). Green codes at four
points; the alternate is 231 / 63 / 231 / 63 (`impl/results/edge-fixtures.json`, MEASURED):

| File | libavif tonemap at headroom 0 | headless Edge 159 |
| --- | --- | --- |
| the review's libavif file | vertical | vertical, 231 / 63 / 232 / 63 |
| Strehl, 10-bit map | vertical, 231 / 63 / 231 / 63 | vertical, 231 / 63 / 231 / 63 |
| Strehl, 8-bit map | vertical | vertical, 232 / 63 / 231 / 63 |
| Strehl, 10-bit map, gamma 4 | vertical | vertical, 231 / 63 / 232 / 63 |
| plain PQ file of the base (control) | | horizontal |

Two controls:
- Read with gamma ignored, the gamma-4 file would give 255 / 63 / 232 / 212 (DERIVED from its extracted map).
  So Edge honours the gamma.
- The first version of this fixture stored the map with the wrong sign, and libavif showed horizontal bars
  (MEASURED). ISO 21496-1 stores log2(HDR / SDR) whichever image is the base, and a viewer applies it with
  weight -1 when the base is HDR (libavif `gainmap.c`). The fixture was corrected. The export's SDR-base map had
  the right sign throughout.

### C. The three pictures through the owner's Web preset (requirements 2 to 4, 8)

Run with `gainmap-web` built from the tree committed as 87c1a9c1b (its hash and the inputs' are in
`impl/results/web-identity.txt`). Masters and recipes were read only. Each file was decoded by libavif 1.4.2
(`avifgainmaputil`, `avifdec`) and by libavif 1.4.0 in imagecodecs (`impl/scripts/roundtrip.py`), and measured
against the uncoded renditions from `gain_map_renditions` (`impl/results/roundtrip-<tag>.json`). MEASURED
throughout.

**The base** (requirement 2):
- libavif decodes the gain-map file's primary image to arrays equal to the plain SDR AVIF export's, on all three
  pictures. The unit test `the_base_is_the_plain_sdr_avif_exports_coding` finds the same AV1 bytes.
- Against the uncoded SDR rendition: mean 0.05 to 0.16 8-bit codes, at most 2 to 4, light 1.000.
- libavif's own tone map at headroom 0 (an SDR screen) is the base to 0.14 to 0.41 codes mean.

**The ground** (requirement 3): where the HDR rendition is black in all three channels, here are the decoded
10-bit PQ codes. The scarab's keyed ground is 68 % of the picture; the harlequin and the moth have only scattered
black pixels beside the subject.

| Picture | gain-map file: max code, pixels not 0 | today's HDR Web file: max code, pixels not 0 |
| --- | --- | --- |
| harlequin | 0, none | 4 (0.0004 nits), 39 % of them |
| moth | 0, none | 3 (0.0003 nits), 41 % |
| scarab | 0, none | 5 (0.0006 nits), 0.14 % |

The gain-map file's ground is exactly black; today's file is not, quite. With an 8-stop cut and gamma 1 (the
build before 87c1a9c1b), five of the scarab's ground pixels decoded to up to 0.019 nits (code 30;
`impl/results/prev-ground8/roundtrip-scarab.stdout`), hence the 24 stops. Two unit tests guard this:
- `black_stays_black_whatever_the_map_code`: every map code on a black base decodes to 0;
- `the_ground_of_an_export_stays_black_on_the_hdr_side`: the export's renditions; map codes off by 3 still give
  0, and a base with 3 codes of ringing stays under 0.0005 nits.

**The HDR side** (requirement 4): libavif applies the map at the file's alternate headroom (2.30, or 0.13 for the
harlequin). Measured with the review's measure, deltaE ITP median / 99th percentile per band of the rendition's
luminance. Today's HDR Web file (the product's own, same preset) is the bar:

| Picture, band (share of pixels) | gain-map file | today's HDR Web file |
| --- | --- | --- |
| harlequin, 1 to 203 nits (34 %) | 0.77 / 1.90 | 0.81 / 2.58 |
| harlequin, above 203 nits (1 pixel) | 1.02 | 0.91 |
| moth, 1 to 203 nits (61 %) | 0.81 / 2.06 | 0.83 / 2.62 |
| moth, above 203 nits (0.9 %) | 0.64 / 1.70 | 0.77 / 2.49 |
| scarab, 1 to 203 nits (16 %) | 0.82 / 2.20 | 0.81 / 2.63 |
| scarab, above 203 nits (0.13 %) | 0.58 / 1.65 | 0.75 / 2.64 |
| harlequin, under 1 nit (67 %) | 3.51 / 8.92 | 0.67 / 2.14 |
| moth, under 1 nit (38 %) | 1.38 / 8.00 | 0.74 / 2.27 |
| scarab, under 1 nit (84 %, mostly the black ground) | 0.00 / 4.14 | 0.00 / 1.83 |

What this shows:
- **From 1 nit up, the HDR side is as close to the HDR rendition as today's HDR file is,** and closer in the
  glints. Light per band is within 0.1 % of the rendition.
- **Under 1 nit it is not.** The base is 10-bit sRGB: near black one code is about 0.015 nits, against about
  0.002 nits for PQ at 0.1 nit. The map multiplies the base's steps and does not refine them. The harlequin's
  dark background (67 % of its pixels, 0.1 to 1 nit) shows it most.
  - Computing the map against the base's rebuilt 10-bit codes corrects this before coding: under 1 nit the
    harlequin falls to 0.83 and the moth to 0.16 (`impl/scripts/mapvariants.py`, uncoded).
  - In a coded file most of that was lost (harlequin 2.35), and the map grew from 3.8 to 8.4 MB, so it was
    dropped.
  - Whether deltaE ITP 1.4 to 3.5 below 1 nit can be seen on an HDR screen is UNVERIFIED. The SDR export has the
    same steps on an SDR screen.
- The map is 10-bit, not 8-bit. Uncoded, 8 bits gave about 1.0 deltaE ITP above 203 nits on the moth and scarab
  against 0.3 for 10 bits (`impl/results/mapvariants-*.json`).

**Malformed input:**
- The gain-map file cut in half: `avifdec` exits 1 ("BMFF parsing failed").
- With the `tmap` version byte set to 1: `printmetadata` exits 1 ("does not contain a gain map"), and `avifdec`
  exits 0 and shows the base. A viewer that cannot read the metadata falls back to the SDR picture.
- In Strehl, `a_gain_map_is_refused_outside_hdr_avif_and_on_a_display_master`: JPEG, TIFF, SDR AVIF, a
  display-referred master and an image under 16 px are refused, and no file is left.

**The SDR side in Edge 159**, as the lane ran it (`impl/scripts/edge.py`; fresh profile, network closed, 7 runs,
each exit 0, no process left; `impl/results/edge-runs.txt`). Each panel against the SDR rendition at native
scale (`impl/results/edge-summary.txt`):

| Window | gain-map AVIF | plain SDR AVIF | today's HDR Web file |
| --- | --- | --- | --- |
| harlequin, glints / colour | light 0.999, mean 0.45 / 0.52, max 2 / 3 codes | identical | light 0.966 |
| moth, glints / colour | light 1.000 / 0.998, mean 0.52, max 2 / 3 | identical | light 0.614 / 0.533 |
| scarab, glints (the colour pick is the same window) | light 1.000, mean 0.52, max 3 | identical | light 0.544 |

The control is the SDR rendition as a PNG panel, which equals the rendition to 0 codes. The gain-map file draws
exactly the plain SDR AVIF's codes in Edge, within 3 codes of the rendition.

**Sizes and rough times** (requirement 8; single runs of `gainmap-web` at the owner's preset, rav1e speed 0, on a
machine also building; not timing runs):

| Picture | today's HDR Web file | plain SDR AVIF | gain-map AVIF (of which the map) | export time: today / gain-map |
| --- | --- | --- | --- | --- |
| harlequin | 5.64 MB | 4.81 MB | 8.89 MB (+58 %; map 4.08 MB) | 36 s / 70 s |
| moth | 7.85 MB | 8.80 MB | 13.18 MB (+68 %; map 4.38 MB) | 37 s / 71 s |
| scarab | 2.57 MB | 2.55 MB | 4.75 MB (+85 %; map 2.20 MB) | 32 s / 59 s |

The gain-map export costs about one more develop and two more encodes than today's: the base, which is the SDR
export's coding, and the map. Its size is about the SDR file plus a map of half to nine-tenths of it. Bytes saved
by D2 (one roll-off for both renditions) or by a smaller map are UNVERIFIED; the review measured that a map at
quality 80 triples the error.

Pictures (native 400 px panels; the origin is in the name; `impl/pictures/`):
- SDR rendition | today's HDR Web file | gain-map AVIF, as headless Edge drew them, for each picture's glint and
  colour windows (`d6g-impl-edge159-<tag>-<region>-x..-y..-s400-sdr-vs-today-vs-gainmap.png`);
- the HDR side as nits / 1000 (one transform): rendition | today's file | gain-map file with the map applied, at
  the scarab's glints (`d6g-impl-hdrside-scarab-x1350-y650-...`), and at its ground beside the subject with a
  gain of 64 (`d6g-impl-hdrside-scarab-ground-x1050-y150-...-gain64.png`). All three grounds are black.

### D. Tests, checks and the commands run

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-edit` | exit 0; 238 passed, 0 failed, 3 ignored, including the 9 `avif_gainmap` tests and `option_free_exports_are_byte_identical_to_the_pre_p7_build`; "Compiling strehl-edit" seen |
| `cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings` | exit 0; "Checking strehl-edit" seen |
| `cargo fmt -p strehl-edit -- --check` | exit 0 |
| `rustfmt --edition 2024 --check crates/strehl-cli/src/develop_cmd.rs` | exit 0 |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | exit 101 on lints in files this lane did not touch (8 in the library, 33 with the test targets) (`image_out.rs`, `merge_cmd.rs` and others, with toolchain 1.98); none in `develop_cmd.rs`. `cargo fmt -p strehl-cli` would also rewrite nine untouched files; they were restored |
| `strehl-cli` tests | not run; the change is the flag and its gate, exercised by `byteident.py` and the smoke test below |
| `python scripts/check-defaults.py` | exit 1 here and on main: 33 undeclared switches on this branch, 34 on main (the difference is `STREHL_GAIN_MAP`, declared here) |

Command-line smoke test of 87c1a9c1b's build (`impl/results/cli-smoke.txt`), on the harlequin at full size,
quality 90, speed 10:
- `develop --gain-map` without the switch exits 1 with the gate's message and leaves no file;
- with `STREHL_GAIN_MAP=on` it exits 0 and writes a gain-map AVIF that libavif's `printmetadata` reads.

At full size the map is 38.9 MB of the 51.2 MB file, about three times the base, against about nine-tenths at
the Web size. Why the full-size map codes so poorly (fine noise in the ratio, at quality 90) is UNVERIFIED.
The Web preset is the use this lane measured.

### E. Where the owner would choose it (a proposal; not built)

The desktop's export pane (`crates/strehl-ui/src/app-export.rs`) has a "Dynamic range" row with two buttons,
HDR and SDR, enabled for AVIF from a RAW-derived master. With `STREHL_GAIN_MAP=on` only, a third button
**"Both"** would sit beside them. Its hover text: "One file: SDR screens see the SDR picture, HDR screens the
HDR one." It sets `hdr: true` and `gain_map: true`.
- **No new setting.** Quality, speed, size, sharpening and the colour space (the HDR side's) are the existing
  rows. The base is always sRGB, and the map follows the quality.
- **The information rows** say "10-bit · full color (4:4:4) · gain map" and "sRGB base · PQ gain map".
- **Size.** The export station's size estimate adds the map.
- With the switch off, nothing new is shown.

Before it ships, rule 56 applies. `ExportSettings` refuses unknown fields, and the presets file and the export
history store it. A preset saved with `gain_map: true` would stop an older build from reading the presets file.
So the loaders must be made tolerant first, in a release that ships before the field is written, or the choice
must live in its own file. A round trip through the installed build is part of that acceptance. Rule 51 applies
too: the gain-map export is about twice today's export time here, and must be timed by the timing lane before it
is on by default or reachable from an installed build.

### Acceptance lines of the coordinator's request

| Line | Result |
| --- | --- |
| 1. Switch off, every export byte-identical, one photograph in each format | **Pass** (A) |
| 2. Base pixel for pixel the plain SDR AVIF export; full-size three-channel map; `tmap`, colour and light-level boxes; the map's quality stated | **Pass** (C, "The file") |
| 3. The ground black on the HDR side, with a test | **Pass**: decoded PQ code 0 on every black pixel of all three pictures; two unit tests |
| 4. HDR side as close to the HDR rendition as today's HDR Web file, review's measure, three pictures | **Pass from 1 nit up**, closer in the glints; **fail under 1 nit** (1.4 to 3.5 against 0.7 median, harlequin and moth); the cause is the sRGB base's steps |
| 5. Extend the crate or write the boxes, with reasons | Boxes written in Strehl (above) |
| 6. Independent round trip (base, HDR side); the review's fixture; malformed input; Edge on the three pictures | **Pass** (B, C) |
| 7. Engine and command line built; desktop proposed, not built | Done (E) |
| 8. Sizes and rough times against today's Web file | Done (C): +58 to +85 %, about twice the export time |

### Not verified

- Any HDR screen. Headless Edge composites for SDR; the fixtures show it reads and applies Strehl's map, but not
  how the HDR side looks on the owner's display.
- Safari, Firefox, Android and Windows Photos with Strehl's file.
- Whether a viewer other than libavif and Chromium honours map gamma 4 and a 10-bit identity-matrix map. ISO
  21496-1 allows both; libavif and Edge do.
- Timings (none were run) and the desktop.

### Scratch

`C:\strehl-scratch\impl\d6-gainmap\` held the copied command lines, libavif 1.4.2's binaries, the libavif
sources read for the field order, the exports, decodes, the Edge profile and screenshots. Its subfolders were
deleted at the end, one `Remove-Item -LiteralPath` each, except `for-owner\`, which the review keeps for the
owner. Under rule 58, the exports are replaced by:
- their command (`impl/scripts/run-web.sh` with `gainmap-web`);
- the build and input identities;
- the files' SHA-256 (`impl/results/web-identity.txt`).

The fixtures (a few kB) are kept in `impl/fixtures/`.

## 2026-12-14, evening: round 3, after the review of the build

The review of the build ([reviews/d6-gainmap.md](reviews/d6-gainmap.md) on `impl/review-screen` ddd1bf3eb,
"Review of the build") was read in full. Its verdict: fit to merge behind the switch; not yet fit to offer the
owner. Three reasons were given for one bounded round, plus a note on fuzzing.

Code: 6da67a993 (the design as a value, and the new default); 0b7ccb032 (module comment); 5941ecd10 (the fixture
can carry offsets). Scratch `C:\strehl-scratch\impl\d6-gainmap\`. Scripts and numbers are in
[d6-gainmap/round3/](d6-gainmap/round3/).

### The map's design, and the new default

The map is now made by a `GainMapDesign` value with three fields:
- `offset`: the ISO 21496-1 base and alternate offset, both equal;
- `ground_gain`: the lowest code of a channel whose HDR rendition is 0;
- `ground_gamma`.

The export uses `GainMapDesign::default()`. The hidden `export_image_with_gain_map_design` lets an experiment
compare designs through the product's own export; the example `gainmap-web` takes a design (`gm-only`).

**The new default: offsets 1/64, ground 6 stops down, gamma 1 on every channel.**
- The map is `g = log2((hdr/203 + k) / (sdr + k))`, with `k` = 1/64 (3.2 nits). A viewer computes
  `(sdr + k) 2^g - k`.
- On the ground, `(sdr + k) 2^-6 - k` is 0 or below for any base value up to 63 k. So the coder's ringing and an
  SDR sharpening halo on the ground decode to black, and no gamma is needed.
- The build the review checked (offsets 0, ground 24 stops down, gamma 4) is design d0 below.

### 1. Below 1 nit

**The offsets alone, on all three pictures** (MEASURED). The product's export at the owner's Web preset (rav1e
speed 0, quality 100) wrote four designs. libavif 1.4.2 applied each map at full headroom, measured as before
(`round3/scripts/run-designs.sh`, `roundtrip.py`, `designs-table.py`; `round3/results/designs-table.md`):

| Picture | Design | Size against today's HDR Web file (of which the map) | Under 1 nit: deltaE ITP median / p90 | 1 to 203 nits, median | Above 203 nits, median | Ground |
| --- | --- | --- | --- | --- | --- | --- |
| harlequin | d0, as reviewed | 8.89 MB, +58 % (4.08) | 3.51 / 5.60 | 0.77 | 1.02 | code 0 |
| harlequin | **d1, offsets 1/64** | **6.91 MB, +22 % (2.09)** | 3.54 / 5.76 | 0.77 | 0.91 | code 0 |
| harlequin | d2, offsets 1/256 | 7.24 MB, +28 % | 3.50 / 5.62 | 0.77 | 1.02 | code 0 |
| harlequin | d3, offsets 1/1024 | 7.80 MB, +38 % | 3.47 / 5.52 | 0.77 | 0.91 | code 0 |
| harlequin | today's HDR file | 5.64 MB | 0.67 / 1.36 | 0.81 | 0.91 | code 4 |
| moth | d0 | 13.18 MB, +68 % (4.38) | 1.38 / 4.47 | 0.81 | 0.64 | code 0 |
| moth | **d1** | **12.47 MB, +59 % (3.67)** | 1.43 / 4.50 | 0.84 | 0.64 | code 0 |
| moth | today's HDR file | 7.85 MB | 0.74 / 1.45 | 0.83 | 0.77 | code 3 |
| scarab | d0 | 4.75 MB, +85 % (2.20) | 0.00 / 1.26 | 0.82 | 0.58 | code 0 |
| scarab | **d1** | **4.29 MB, +67 % (1.74)** | 0.00 / 1.38 | 0.89 | 0.59 | code 0 |
| scarab | today's HDR file | 2.57 MB | 0.00 / 0.74 | 0.81 | 0.75 | code 5 |

(The d2 and d3 rows for the moth and scarab are in the results file; they sit between d0 and d1.)

What the table shows:
- **No offset closes the gap below 1 nit.** It stays at 3.5 (harlequin) and 1.4 (moth) whatever the offset.
  Bias and structure are unchanged too (`designs-table.md`).
- **The offsets shrink the map by a sixth to a half,** because with them the map stays smooth near black. The
  file falls from +58 / +68 / +85 % to +22 / +59 / +67 % against today's HDR file.
- **The ground stays at PQ code 0** on every pixel.
- **From 1 nit up nothing is lost.**
- So d1 is the new default. The review's libavif stand-in reading 1.95 came from a different encoder for base and
  map, not from the offsets.

**What the deep-shadow error is.** The error is the base's own coding loss in deep shadows (MEASURED,
`round3/scripts/closedloop.py`, harlequin):
- the base alone, scaled to 203 nits: deltaE ITP 3.0 under 1 nit;
- the open-loop map applied unquantised: 2.8;
- the same with the map computed against the decoded base: 0.0.

The map cannot correct what it does not see. It is computed from the uncoded SDR rendition, and the base it
multiplies is rav1e's coding of that rendition. This is the SDR export's own error, shown on an SDR screen too.

**A cure that closes the gap: a closed loop** (MEASURED, a stand-in). libavif decodes the base; the map is
computed against the decoded base, quantised to 10 bits, coded by libavif's aom at several qualities (Strehl's
coder would be rav1e), decoded and applied. `round3/results/closedloop-d1-<tag>.json`:

| Picture | Offset, map quality | Map (aom) | Under 1 nit median | 1 to 203 | Above 203 |
| --- | --- | --- | --- | --- | --- |
| harlequin | 1/4096, q99 | 7.08 MB | 0.22 | 0.41 | 0.38 |
| harlequin | 1/4096, q95 | 4.77 MB | 0.39 | 0.65 | 1.14 |
| harlequin | 1/64, q99 | 2.01 MB | 7.13 | 0.50 | 0.47 |
| moth | 1/4096, q99 | 5.18 MB | 0.39 | 0.57 | 0.80 |
| moth | 1/4096, q95 | 3.02 MB | 0.61 | 0.87 | 1.37 |
| today's HDR file (harlequin / moth) | | | 0.67 / 0.74 | 0.81 / 0.83 | 0.91 / 0.77 |

What it shows:
- **The best point meets today's file below 1 nit and stays as good above it:** a closed loop with offset 1/4096
  and the map at quality 99.
- **Its cost is a map of 5 to 7 MB in this stand-in,** about twice d1's: the file would be roughly +110 %
  (harlequin) and +78 % (moth) against today's.
- A large offset defeats the closed loop. With 1/64 the map's 10-bit step, multiplied by the offset, is coarser
  than the correction itself (7.1 below 1 nit).
- At map quality 95 the shadows still beat today's, but the glints fall behind (1.1 to 1.4 above 203 nits against
  0.8 to 0.9).

**What a closed loop would need:** an AV1 decoder inside Strehl to see the base as a viewer does.
- rav1e only encodes.
- dav1d is a C library, ruled out.
- rav1d is a Rust port of dav1d under BSD-2; it would be a new dependency, about the size of rav1e, with
  assembly by default.
- That is a dependency decision for the architect, not made here.
- The closed loop was not built, and not run on the scarab, whose shadows are mostly ground already at 0.

### 2. Gamma 1 on every channel

d1 keeps the ground at 0 with gamma 1, through the offsets and a ground gain inside the map's normal range.
Simulated readers on d1's own base and map, against the HDR rendition (DERIVED, `round3/scripts/readers.py`,
`round3/results/readers.json`):

| Reader | harlequin | moth | scarab |
| --- | --- | --- | --- |
| as specified | light 1.000; ground 0 | light 1.000; ground 0 | light 1.000; ground 0 |
| ignores gamma | the same as specified (gamma is 1) | the same | the same |
| ignores the offsets (reads 0) | light 0.999; ground up to code 9 (0.002 nit) | light 0.995; up to code 41 (0.04 nit, 45 px) | light 0.999; up to code 55 (0.07 nit, 34 px) |
| d0, the reviewed build, ignoring gamma (control) | | light 0.014 | |

So a gamma-ignoring reader now shows the HDR side right. One that ignores the offsets degrades gently: half a
percent of light, and a few ground pixels near the subject a few hundredths of a nit up.

Edge and libavif read Strehl's offsets (MEASURED). The fixture with roles turned was written with offsets of 1/64
(`strehl-swapped-map10-offset64.avif`). Both show the alternate at 231 / 63 / 231 / 63. Read with the offsets
ignored, the dark bars would be 72, not 63 (DERIVED).

### 3. Rule 56: where the choice is stored (a design; not built)

Where `ExportSettings` (with `deny_unknown_fields`) is written to disk, read from the code at 5941ecd10:
- **The presets file**: `%LOCALAPPDATA%\Strehl\export-presets.json`, `ExportPreset.output.settings`;
  `export-presets.rs` denies unknown fields at three levels.
- **The export history**: `Catalog.photo_exports: Vec<PhotoExport>` in `projects.json` / `workspace.json`
  (`workspace-history.rs`). `PhotoExport` denies unknown fields (`photo-history.rs`). One unknown field fails the
  whole catalog file in candidate 10, not one entry (the review, ARGUED from the types).
- **The catalog's recovery copies** (`projects-recovery-*.json`), which are the same type.
- Not on disk: the agent interface's replies, the export station's requests and the command line's report.

The design:
1. **`ExportSettings.gain_map` is never written.** It changes from `skip_serializing_if = "is_false"` to
   `#[serde(default, skip_serializing)]`.
   - Every file above is then exactly what candidate 10 writes, and candidate 10 and 11 read it unchanged.
   - A file that already holds `gain_map` (none exists outside scratch) is still read.
2. **The choice lives in a sidecar** beside each store, following the dust tool's `.strehl-ground-spots.json`
   (spot-tool.md, rounds 2 and 3):
   - `export-presets.gain-map.json` beside the presets: `{format: 1, presets: [<preset id>, ...]}`;
   - `projects.export-extras.json` beside the catalog: `{format: 1, gain_map_exports: [<PhotoExport id>, ...]}`.

   Both ignore unknown fields.
3. **Life of the sidecars:**
   - Written with every save, sidecar first and then the main file. Removed when empty.
   - Read after the main file, setting `gain_map` on the matching ids. An id whose entry no longer exists is
     dropped on the next save.
   - The recovery copies need no sidecar: a recovered entry loses only the mark, and re-exporting it gives a plain
     HDR AVIF, which is safe.
4. **An unreadable sidecar** (damaged, or a later format) is never deleted or replaced, as round 3 of the dust tool
   requires.
   - The presets open as plain HDR.
   - The pane says the gain-map choices could not be read and are kept.
   - Choosing "Both" is refused until a build that reads the sidecar opens it.
5. **What candidate 10 sees and does:**
   - A "Both" preset reads as HDR AVIF, `hdr: true`, the same colour space.
   - An export history entry of a gain-map file reads as an HDR export of that path.
   - Candidate 10 rewrites the presets and the catalog without the sidecars, and never touches them. When the new
     build opens again, every preset and export whose id survives keeps its mark.
6. **Acceptance when built:**
   - **The rollback round trip with the packaged candidate 10:** scratch `LOCALAPPDATA` and catalog, a "Both"
     preset and a gain-map export made by the new build, then candidate 10 opens, edits a preset and exports, and
     the new build reopens. Candidate 10 loads both files without an error; every unmarked field is byte-equal
     after its save; the new build finds the mark on the surviving ids.
   - **A unit test per store:** a file written with the mark is read by a copy of candidate 10's types.

### The review's fuzz result, and the tests

The review's fuzz found something the record had missed. A malformed `tmap` payload (gamma 0, a zero
denominator, a payload cut short) makes libavif 1.4.2 and Edge 159 refuse the whole image, with no fall back to
the base. So every path that writes a gain map must have its output checked by a parser that does not share the
writer's code:
- **In the tests:** `check_tmap`, written from ISO 21496-1's field list and not from the writer, runs on every
  payload the tests produce:
  - the export's file;
  - the payload layout test;
  - the browser fixtures (every depth, gamma and offset).

  Its control (`the_strict_tmap_check_refuses_what_readers_refuse`) shows it refuses the three payloads the
  review's readers refused.
- **In the experiment:** every file of every design went through libavif's own parser (`printmetadata`,
  `tonemap`, `avifdec`, exit 0) and through headless Edge (each shown).

The only path that writes a gain map is `export_gainmap_avif_job`, which the export test covers.

A side finding: libavif 1.4.2's `printmetadata` prints channel 0's min and max on all three channels of
Strehl's three-channel payload. The file holds three different ranges (`boxdump.py`), and libavif's tone map
applies them per channel, as the measured colour shows. So `readers.py` reads the metadata from the bytes. The
cause was not looked into (UNVERIFIED).

### Checks of round 3

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-edit` at 5941ecd10 | exit 0; 239 passed, 0 failed, 3 ignored |
| clippy (`-D warnings`) and `cargo fmt --check`, strehl-edit | exit 0, exit 0 |
| Off is byte-identical, 0b7ccb032's command line (`8c3713a8...`), harlequin, five formats, three arms | all 15 runs exit 0, all identical (`round3/results/byteident-0b7ccb032.txt`). 5941ecd10 changed only a test |
| The gate | `develop --gain-map` without the switch exits 1 and leaves no file; with it, exits 0, offsets 1/64 and gamma 1 in the file (`round3/results/cli-smoke.txt`) |
| Edge 159, d1 files | each shown; SDR side identical to the plain SDR AVIF; 8 runs, exit 0, no process left (`round3/results/edge-*.json`, `edge-runs.txt`) |

### Not done, and for the architect

- **The closed loop** needs an AV1 decoder in Strehl (rav1d, BSD-2, Rust). This is a dependency decision.
- **The rule 56 sidecars** are designed, not built.
- **No HDR screen** has seen any of this. The owner's check page still shows the reviewed build's files, not d1's.

## 2026-12-14, late: the architect's rulings, the owner's page, and the encoder's reconstruction

Rulings recorded:
- **No AV1 decoder is added now.** The closed loop's worth (+78 to +110 %) is decided after the owner has seen
  the open-loop file on a real HDR screen in a dark room. If they see nothing wrong below 1 nit, the open loop
  ships.
- **The rule 56 sidecar design stands.** It is built only when the desktop control is.

### The owner's page, refreshed

`C:\strehl-scratch\impl\d6-gainmap\for-owner\index.html`, kept by the review, now shows head 4782da4f7's gain-map
files at the export's default design (offsets 1/64, ground 6 stops down, gamma 1). Scripts and hashes are in
[d6-gainmap/round3b/](d6-gainmap/round3b/).

- **What was rewritten.** `owner-files.sh` ran the owner's Web preset through `gainmap-web` built at the head
  (`7a8e22a5...`). Today's HDR file and the SDR export came out byte-identical to the page's, so they stay
  (VERIFIED, `results/owner-files.txt`). The three `gain-map.avif` files were replaced.
- **What changed on the page.** Layout and labels are kept; the files line is updated. Under each picture is one
  plain line saying where its deepest shadows are, with a local link that moves the three windows there.
- **How the darkest place was chosen** (`darkest.py`, `results/darkest.json`): the 400 px window with the most
  pixels between 0.02 and 1 nit in the HDR rendition. The words describe what the window shows.

| Picture | Darkest place (2546 x 1697) | Median level there | deltaE ITP median there: new file / today's |
| --- | --- | --- | --- |
| harlequin | the dark backdrop at the top edge, above the beetle's left end (x 350 to 750, y 0 to 400) | 0.03 nit | 4.7 / 0.7 |
| moth | the dark hairy body along the bottom edge, left of the green patch (x 650 to 1050, y 1100 to 1500) | 0.50 nit | 1.1 / 0.8 |
| scarab | the right end of the body, where the head meets the wing cases (x 1800 to 2200, y 700 to 1100) | 0.45 nit | 1.3 / 0.8 |

Checks on the page:
- It has no network reference.
- It renders in headless Edge 159 with a fresh profile: exit 0, no process left (`results/edge-runs.txt`).
- Nothing was opened on the owner's screen.
- Hashes are in `results/for-owner-sha256.txt`.

### Does the encoder expose its own reconstruction? Yes

Read in rav1e 0.8.1's source (the version Strehl locks), VERIFIED by reading:
- `Packet<T>` (`src/api/util.rs`) has a public `rec: Option<Arc<Frame<T>>>`, documented as "The
  reconstruction of the shown frame". There is also `source`, the input.
- `receive_packet` fills it for every shown frame, without a configuration switch (`src/api/internal.rs`: `rec`
  is `Some(frame_data.fs.rec.clone())` when `show_frame`).
- A still picture is one shown key frame, so the packet that `color_pass` already receives carries the base's
  reconstruction.
- That buffer is the one the in-loop filters write: deblocking, CDEF and loop restoration are applied to
  `fs.rec` in `encode_tile_group` (`src/encoder.rs`). Film grain, which is applied after it, is not used.
- AV1 decoding is normative, so a conforming decoder rebuilds the same frame (ARGUED). The check, when it is
  built: compare `rec` with libavif's decode of the same base, sample for sample.

**How the closed loop would be wired, then.**
- `color_pass` keeps `packet.rec` beside `packet.data` when asked, then reads its visible area (the frame is
  padded) as 10-bit Y, Cb and Cr.
- `avif_gainmap` turns those planes into RGB with the same full-range BT.709 coefficients the pass used to make
  them.
- `compute_map` then takes those decoded values instead of the uncoded SDR rendition, with the closed loop's small
  offset (1/4096 in round 3).

No decoder and no new dependency is needed, and the base stays the SDR export's bytes.

**The cost.** Export time adds one pass over the output's pixels to convert the reconstruction (well under a
second at 2546 px, ARGUED; no timing run). rav1e already holds the frame, so the extra memory is one frame of
16-bit planes, about 26 MB at the Web size and 360 MB at full size (DERIVED). The larger cost is the map:
- its size: round 3 measured 5 to 7 MB against d1's 2 to 4 MB, a libavif stand-in, so the file is roughly +78 to
  +110 % against today's HDR file instead of +22 to +67 %;
- its encode time, which grows with the map's content (UNVERIFIED with rav1e).

Not built, per the ruling.

## 2026-12-14, night: the owner's page, and the desktop's one-file choice behind the switch

The delta review of round 3 (`impl/review-screen` 62e176b26) was read in full. Its verdict: fit to merge behind
`STREHL_GAIN_MAP`, off, and the design to finish if the owner sees no shadow defect. Two jobs followed. The branch
was first brought up to main 58123f626 (ff8fb0208), which holds candidate 10's code.

### 1. The owner's page: two more places to look

The review measured the largest differences from today's file at dark edges of the subject against the black
ground, not at the "darkest place" windows. For the moth that is (2000, 1250), deltaE ITP 4.21; for the scarab,
(150, 450), 2.89.

Looked at in the SDR export at native scale:
- the moth's window is the orange hairs and legs at the lower right, where they meet the black ground;
- the scarab's is the blue front leg on the left, where it meets the black ground.

One line was added under each, worded so, with a link that moves the three windows there. The existing lines
and links stay; nothing else changed.

The picture files keep their hashes (VERIFIED against `round3b/results/for-owner-sha256.txt`). The page's new hash
is in `round4/results/for-owner-sha256.txt`.

Check (MEASURED, `round4/scripts/check-links.py`): headless Edge 159, fresh scratch profile, local files only,
network closed, two runs, each exit 0, no process left. A scratch copy of the page (base href to the owner's
folder) clicked all five links in turn and read every window's scroll position. Each link moves all three windows
to its place. The moth's new link is clamped at the picture's corner: the window shows x 1986 to 2546 and y 1137
to 1697, which holds the place. A screenshot with the new links clicked shows the hairs and the leg.

### 2. The desktop's export choice, behind the switch

Code:
- f91d6e3d4: the choice, the marks files, the tests;
- a92f1d442: the history's label shortened to fit its column.

The design is the one reviewed in round 3 (rule 56), built.

**What the owner sees with `STREHL_GAIN_MAP=on`.** The Export station's preset editor has a third choice in the
"Range" row beside HDR and SDR: **Both in one file**. Under it is one plain line: "One AVIF: SDR screens show the
SDR picture, HDR screens the HDR one. Larger than the HDR file, and slower to write."
- **The preset's summary:** "AVIF · Rec.2020 PQ with SDR inside · 2546 px long edge · 10-bit".
- **The station's size and time estimates:** they count the one-file export as 1.5 times today's HDR file (round 3
  measured 1.22 to 1.67) and as an SDR plus an HDR export in time (round 3: about twice).
- **The export history:** it names such a file "AVIF · both in one file".
- **No new setting:** quality, effort, size, sharpening and colour space are the rows that were there. The base
  is always sRGB and the map follows the quality.

**With the switch unset**, nothing changes: two choices, no line, no marks file read or written.

**Where the choice is kept (rule 56).** `ExportSettings::gain_map` is never serialised (`#[serde(default,
skip_serializing)]`). It is still read if present.
- **The files that hold it:**
  - `export-presets.gain-map.json` beside the presets: the preset ids set to "Both in one file";
  - `<catalog>.gain-map.json` beside the projects catalog (`projects.gain-map.json` for the owner): the ids of
    recorded exports written that way.

  Each holds `{"format": 1, "ids": [...]}` and ignores unknown fields.
- **Their life:**
  - They are written before their main file on every save while the switch is on, and removed when empty.
  - They are read after their main file.
  - A marks file this build cannot read (damaged, or a later format) is never replaced or removed. The choice is
    then not offered, and a line under the Range row says so.
- **With the switch off**, nothing in them is read or written.
- **What an older build can lose.** It is only a mark whose id the old build changes: a preset it deletes and makes
  again, or an export entry it re-creates. A recovery copy keeps its ids, so its marks come back.
- **What the owner would see then, and why it is harmless:**
  - That preset shows as HDR and exports today's HDR AVIF.
  - A history entry whose mark is gone is still known by its file: its `ftyp` box names the `tmap` brand. Its label
    and "Export again" stay right (shown below with the mark removed).
  - Nothing of the photograph, its edits or its files depends on the mark.

**Exercised in a real desktop** (MEASURED, `round4/scripts/desk.py`, `desk2.py`, `desk3.py`;
`round4/results/report*.json`). The one-file export's picture: [history](d6-gainmap/round4/pictures/n1-history.png).
- **The setup:** headless desktops driven through `scripts/strehl-control.py`, never the installed desktop, its
  receiver, Computer Use or the owner's files. Each had:
  - a scratch `LOCALAPPDATA`;
  - a scratch catalog: the owner's record of the harlequin's run, read only, remapped onto a scratch copy of the run;
  - a scratch copy of the owner's presets, without their folders and names;
  - a dead-end `--capture-settings` (controller 127.0.0.1:9);
  - every `STREHL_*` variable stripped, and `STREHL_GAIN_MAP=on` only where named.
- **Builds:**
  - this branch's desktop, `46c2ff73...` (f91d6e3d4), then `01c03f81...` with the shortened label;
  - candidate 10, `04b27bf6...`;
  - candidate 7, `0ca9c8cf...`.
- **Shutdown:** every instance was shut down through the helper, and its process was gone.

| Step | Result |
| --- | --- |
| Offscreen Export station, switch off | the Range row shows HDR and SDR only; nothing else differs ([picture](d6-gainmap/round4/pictures/export-station-switch-off.png)) |
| The same, switch on, the Web preset marked | the Range row shows HDR, SDR and **Both in one file**, selected, with its line; the summary reads "Rec.2020 PQ with SDR inside" ([picture](d6-gainmap/round4/pictures/export-station-switch-on.png)) |
| This branch, switch on: an agent export with `gain_map: true`, and an ordinary HDR one | both exit 0. The one-file AVIF (19.9 MB, full size, quality 90) is recorded in the history. The catalog has no `gain_map` text; `catalog.gain-map.json` holds its id |
| This branch, switch off: the same request | refused ("One file for SDR and HDR is behind STREHL_GAIN_MAP=on"), nothing written |
| Off is byte-identical in the desktop | this branch (switch off) and candidate 10 exported the same edits: HDR AVIF identical (`d024b68b...`), TIFF identical (`a4f868ee...`). The switch-on HDR export without a map was identical too |
| A fresh workspace, switch unset | an export, and no marks file anywhere; the catalog never names the field |
| Candidate 10 opens the photograph | its snapshot reports no warning and no load error, the photograph ready; an edit (exposure +0.1) saved; a TIFF exported and recorded; shut down cleanly |
| Candidate 7, the same after it | the same |
| What they kept | every export entry, the one-file one included (8 after both); the presets file untouched; both marks files untouched (same hashes); every exported file and the master unchanged; the edits carry both builds' changes (exposure 0.2) |
| This branch again | opens with both edits, the history whole, the one-file mark back |
| The history's label, with the mark and with the mark removed | "AVIF · both in one file" both times (the file tells); a plain HDR export reads "AVIF Rec.2020" ([picture](d6-gainmap/round4/pictures/history-both.png)) |

**Not exercised in the desktop.** The Export station's own batch writing a "Both in one file" preset. The control
interface has no operation for the station's batch, and clicking was not allowed. What the batch runs:
- the preset's settings, with the choice set in memory from its marks;
- the same `export_image` the agent's export reaches;
- the same history and marks path.

Unit tests cover the presets' marks; the screenshot shows the choice set from them. A click test belongs to the
review, in a desktop it starts.

**CLI byte identity again**, the head's command line (`ac594c02...`) against candidate 10: five formats, three arms,
15 runs, all identical (`round4/results/byteident.txt`).

**Checks** (at the head):

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-edit` | exit 0; 239 passed, 3 ignored |
| `cargo test --locked -p strehl-ui` | exit 0; 1849 passed, 0 failed, 58 ignored ("Compiling strehl-ui" seen) |
| `cargo clippy ... -D warnings`, `cargo fmt --check`, both crates | exit 0 |

New tests in `gain-map-marks-tests.rs`:
- the marks file's life;
- an unreadable file kept;
- the brand check;
- the catalog never holding the field, and getting the mark back from its own file (also after a save with the
  switch off);
- an unreadable marks file beside the catalog kept;
- the presets never holding the field, and getting the mark back;
- the summary and estimates;
- the agent's gate.

In strehl-edit, `the_gain_map_setting_is_never_written_and_still_read`.

**The two costs the review named, recorded as known:**
- the scarab's mid tones, deltaE ITP median 0.89 against today's 0.81;
- a reader that ignores the offsets: deltaE ITP 1.79 from 1 to 203 nits on the scarab, and the ground lifted to
  at most about 0.06 nit.

### Not done, and for the architect

- **Clicking the station's batch with a "Both in one file" preset** is left to the review (see above).
- **The owner's decision on the shadows** stands as ruled. Nothing here ships on by default.
- **Rule 51** applies before the choice is reachable from an installed build: the timing lane measures the one-file
  export against today's HDR export.

### Scratch

`C:\strehl-scratch\impl\d6-gainmap\` held the scratch run copy (about 1 GB), the copied desktops and command
lines, the workspaces, the exports and the Edge profile. They were deleted at the end, one `Remove-Item
-LiteralPath` per subfolder, except `for-owner\`, the owner's page.

## 2026-12-14, late night: the desktop review's fixes, the station's batch, and the timing commands

The delta review of the desktop work (`impl/review-screen` b44742576) was read in full. Its verdict: fit to merge
behind `STREHL_GAIN_MAP`, off, with one rule 56 defect to fix before the switch is offered. Four fixes and one
more from its full report followed, each with a test. Evidence is in [round5/](d6-gainmap/round5/).

### 1. Rule 56: fields a newer build writes are kept

**The choice: carry them through, not refuse to rewrite.**
- `MarksFile` now has `#[serde(flatten)] extra`, read into `Marks::Read { ids, extra }` and written back unchanged
  with every rewrite. An emptied file that still holds such a field stays, with `"ids": []`.
- Why not refuse: refusing would leave the choice working from what was read but unable to save. Every one-file
  export, and every preset marked or unmarked, would then be lost at the next save. That is the loss rule 56
  forbids, moved to the owner's own choices.
- The limit, recorded in the module's notes: a later build that adds a field whose meaning depends on the ids must
  raise `format`. This build then keeps the whole file as it is (the unreadable path, unchanged).
- **VERIFIED:** `a_newer_builds_field_in_either_marks_file_survives_a_save` writes a format-1 file with an extra
  field beside the catalog and beside the presets, saves both through the product's paths, and finds the field
  byte for byte, with the new id. `unknown_fields_are_ignored` now also rewrites and empties the file.

### 2. The presets' marks under the presets' lock (from the review's full report)

- `export_presets::save_with_marks` writes `export-presets.gain-map.json` inside the presets file's lock, after
  its conflict check and before the presets file. A save refused on "changed in another window" no longer touches
  the marks.
- Under the lock it reads the marks file again and merges (`gain_map_marks::merge`). What this window added since
  it read the marks is added, what it removed is removed, and everything else is the file's. The window then shows
  the merged marks.
- **VERIFIED:** `two_windows_marking_different_presets_keep_both_marks`. Two sessions read the same presets and no
  marks; each marks a different preset and saves; both marks survive. One then unmarks its own and the other's
  stays. A presets file changed by another window is refused with the marks untouched.
- The catalog's marks were already written under the catalog's lock and conflict check (round 4).

### 3. A "Both" preset with the switch unset says what it wrote

- The batch's result gains one sentence, only when a ticked preset is marked and the switch is unset: "The Full
  preset asks for both in one file, which is switched off in this build; its HDR file was written". With two or
  more such presets it names them all. The history row of that export reads "AVIF HDR · one file off".
- The marks file is read (never written) with the switch unset, only for this. A session with no marked preset
  shows nothing new.
- The history row's words last for the window only. Keeping them would need a field in the catalog, or a write to
  the marks file with the switch unset. Both break what the review verified with the switch unset (ARGUED).
- **VERIFIED** (`a_one_file_preset_with_the_switch_off_says_it_wrote_hdr`): the same preset unmarked, then marked,
  through the station's button. The HDR files are equal byte for byte except the Exif time of writing (one second
  apart, MEASURED). The sentence and the row's words are drawn whole. The unmarked run shows neither.
- **MEASURED** in a demo desktop (`report-off.json`): the Full preset marked, the switch unset. The result line
  reads as above; the file's brands are `avif mif1 miaf` (no `tmap`); both marks files unchanged.

### 4. The preset summary fits

- "AVIF · Rec.2020 PQ with SDR inside · 2546 px long edge · 10-bit" became "AVIF · HDR + SDR · 2546 px long edge ·
  10-bit". It is no longer than the plain HDR summary, as a test asserts.
- Before and after, the same scratch workspace and offscreen size (1680 × 1050), switch on, native crops
  340 × 300 from (1340, 190):
  [before](d6-gainmap/round5/pictures/station-summary-before-x1340-y190-s340x300.png) (desktop `54c231a9...`,
  "2546 px long ed" cut), [after](d6-gainmap/round5/pictures/station-summary-after-x1340-y190-s340x300.png)
  (desktop `d6b7ea21...`, whole).

### 5. The station's batch from the control interface

- **The operation:** `export_ticked_presets`, with no fields, runs `start_export_batch` as the button does and is
  refused as it is.
  - It takes no folder or path. With no folder chosen for the subject it uses the photograph's export folder and
    remembers it, as choosing it in the station does.
  - The snapshot gains `export_capabilities.station`: `ticked` (id, name, summary), `running`, `result`, `error`
    and `one_file`.
  - The helper's command is `export-ticked`, documented in `docs/desktop-control.md` ("Export the ticked
    presets").
  - Test: `the_control_interface_runs_the_ticked_presets`.
- **The batch, MEASURED** (`round5/scripts/batch.py`, `report-batch.json`):
  - Setup: a demo desktop `d6b7ea21...` with the switch on, scratch `LOCALAPPDATA`, catalog, presets and a
    dead-end `--capture-settings`. The catalog is one Saved record on a scratch copy of the harlequin's run. The
    owner's catalog and presets were not read.
  - Four presets ticked: Web (the owner's recorded Web settings) and Full (the default HDR preset: quality 100,
    speed 6, full size), both marked "Both"; and an sRGB SDR twin of each.
  - `export-ticked` exit 0. The result read "Wrote 4 files". The catalog holds no `gain_map` text, and its marks
    file names the two one-file exports. The presets file holds no `gain_map` text either.

| File | Bytes | Its SDR twin | Map | `tmap` headroom |
| --- | --- | --- | --- | --- |
| Web, Both, 2546 px | 6,415,452 | 4,533,603 | 1,881,460 | 0 to 0.130 |
| Full, Both, 9504 px | 49,767,371 | 40,756,925 | 9,010,057 | 0 to 0.154 |

- **The checks, VERIFIED** (`check_written_files`, an ignored test in `avif-gainmap-tests.rs`, `results/check.txt`):
  - each one-file AVIF has the `tmap` brand and four items;
  - its payload passes the strict `check_tmap`, with offsets 1/64 and gamma 1 on three channels;
  - its primary image's AV1 bytes are found whole in its SDR twin's file. So it decodes to the SDR export's
    pixels, without a decoder.
- **Controls, run first-hand:** a Web file against the Full SDR twin fails ("the base's AV1 bytes are not ..."). A
  plain SDR file fails on the brand.

### 6. Rule 51: the timing commands, for the root (not run)

The lane ran no timings. The 146 s for the four-file batch above is one rough wall time of a demo, not a timing.

`round5/scripts/timing.py` times the desktop's export, the path the owner uses.
- **Arms:** "Both" against today's HDR file alone (the same preset unmarked).
- **Sizes:** Web and full.
- **Photographs:**
  - the harlequin, as the typical one;
  - the moth, as the largest. It is the largest Web export of the three (7.85 MB today). Every master here is
    9504 × 6336, so "largest" is by coded size, not by pixels.
- **Runs:** three of each, ABBA interleaved.
- **Each run:** a fresh headless desktop with one ticked preset, driven by `export-ticked`.
- **What it records:**
  - wall time, from the request to the written file's last-modified time, with a 0.25 s poll as a cross-check;
  - the desktop's private bytes and working set, sampled every 0.25 s by the script itself while the batch runs:
    the level just before the request, the maximum during the batch and its rise over that level (rule 53).
    Opening the photograph can set the process's lifetime peak and hide the export's own, so the lifetime peak is
    kept only as a cross-check. A control child process that allocated 300 MB for 0.6 s showed a rise of
    315,191,296 private bytes (MEASURED; not a timing);
  - bytes and SHA-256 of the file;
  - host CPU and free memory before each run;
  - the binary's SHA-256.

The command line has no resize or sharpening, so it cannot reach the Web size. The fold is not involved, so GPU
and CPU fold runs do not apply.

```powershell
# In the worktree at the head to merge; nothing else running (rule 51); not while the owner games.
$env:PATH += ';C:\Users\chris\AppData\Local\bin\NASM'
$env:CARGO_BUILD_JOBS = '8'; $env:CARGO_INCREMENTAL = '0'
cargo build --locked --release -p strehl-ui
$buildExit = $LASTEXITCODE; if ($buildExit -ne 0) { throw "build $buildExit" }
$exe = (Resolve-Path target\release\strehl-ui.exe).Path
$work = 'C:\strehl-scratch\impl\timing-d6'     # about 2 GB: two run copies
$t = 'experiments\frontier-impl-2026-12-10\d6-gainmap\round5\scripts\timing.py'
python -I $t $exe $work --dry-run              # the plan and the binary's hash; launches nothing
python -I $t $exe $work --runs 3               # 24 runs; writes $work\timing.json after each
$timingExit = $LASTEXITCODE
```

- **Expected length:** about 40 to 60 minutes, from this demo's 146 s for four files plus a photograph's opening
  per run (ARGUED).
- **What each cell reports:** median and spread of `wall_s` per photograph, size and arm, and "Both" over "hdr".
  Also `private_max` and `private_rise`, and `ws_max` and `ws_rise`. A run that stops early is recorded with
  `complete: false` and its error, never dropped, and its desktop is stopped by its process id. `summary` marks a
  cell complete only when all three runs are.
- **Clean-up:** `Remove-Item -LiteralPath $work -Recurse`.

### Checks of round 5

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-ui` | 1854 passed, 58 ignored |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0, "Checking strehl-ui" seen |
| `cargo fmt -p strehl-ui -- --check` | exit 0 |
| `cargo test --locked -p strehl-edit` | 126 + doc and example tests passed, 4 ignored |
| `cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo fmt -p strehl-edit -- --check` | exit 0 |
| `cargo build --locked --release -p strehl-ui` | "Compiling strehl-ui", desktop `d6b7ea21...` |

### Scratch

`C:\strehl-scratch\impl\d6-gainmap\r5\` held the two desktops, the demo workspace (a 1 GB run copy) and the
exports. It was deleted at the end with the worktree's `target`, except `for-owner\`.
