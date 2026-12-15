# Lane site-sdr: the site's SDR sizes from Strehl's own SDR export

Allocated 2026-12-14 as `frontier-impl-site-sdr-2026-12-14`; brief
[briefs/site-sdr.md](briefs/site-sdr.md). The owner's yes covers a local branch of the site and its
evidence. Nothing was uploaded, published, deployed or pushed.

- **Site branch:** `site/sdr-from-strehl-export` in the monorepo, worktree
  `C:\strehl-scratch\impl\wt\site-sdr`, from 7b211ee2. Local only.
- **This record:** branch `impl/site-sdr` of Strehl, from a38dff67b. Scripts in
  [site-sdr/scripts/](site-sdr/scripts/), measures in [site-sdr/results/](site-sdr/results/), crops in
  [site-sdr/pictures/](site-sdr/pictures/).

## 1. What changes for an SDR visitor

The three SDR sizes of a Strehl photograph (thumb 640 px, medium 1600 px, large 3200 px) become the
owner's own SDR rendition, resized, instead of the site's tone map of the HDR file. To the eye: more
contrast, deeper colour, brighter glints, dark parts no longer lifted towards grey. The harlequin's
orange gets its depth back, the weevil's and the scarab's scales sparkle, the white scarab is white
rather than grey-blue, the moth's colours are full. HDR visitors and the download do not change.

MEASURED on six photographs (`measure_tiers.py`, [results/tiers.json](site-sdr/results/tiers.json)):
each size as a ratio to Strehl's full-size SDR export of the same edits. "Today" is the site's tone map
of the HDR export; "new" is the size made from the SDR export. Light is mean display-linear luminance;
chroma is median OKLab chroma of lit pixels; ground is the per cent of the export's exactly black ground
(eroded) that is exactly black in the size.

| Photograph | Size | Light, today | Light, new | Chroma, today | Chroma, new | Ground black %, today / new | Bytes, today / new |
| --- | --- | --- | --- | --- | --- | --- | --- |
| harl | thumb 640 x 427 | 0.77 | 0.93 | 0.77 | 1.01 | 98.5 / 99.2 | 48,667 / 56,225 |
| harl | medium 1600 x 1066 | 0.79 | 0.96 | 0.79 | 1.03 | 99.5 / 100.0 | 355,539 / 404,372 |
| harl | large 3200 x 2133 | 0.81 | 0.99 | 0.80 | 1.05 | 99.5 / 100.0 | 1,487,093 / 1,676,123 |
| moth | thumb 640 x 427 | 0.73 | 0.78 | 0.83 | 1.15 | 98.0 / 99.2 | 109,785 / 121,601 |
| moth | medium 1600 x 1066 | 0.81 | 0.92 | 0.74 | 1.07 | 99.9 / 100.0 | 848,823 / 928,756 |
| moth | large 3200 x 2133 | 0.84 | 0.97 | 0.74 | 1.03 | 100.0 / 100.0 | 3,328,002 / 3,617,329 |
| scarab | thumb 640 x 427 | 0.72 | 0.78 | 0.89 | 1.18 | 99.4 / 99.6 | 38,305 / 39,510 |
| scarab | medium 1600 x 1066 | 0.80 | 0.93 | 0.82 | 1.08 | 100.0 / 100.0 | 223,898 / 232,414 |
| scarab | large 3200 x 2133 | 0.83 | 0.98 | 0.83 | 1.05 | 100.0 / 100.0 | 762,463 / 777,371 |
| weevil | thumb 640 x 427 | 0.66 | 0.86 | 0.88 | 1.03 | 84.6 / 98.1 | 55,714 / 57,379 |
| weevil | medium 1600 x 1066 | 0.71 | 0.95 | 0.88 | 1.05 | 99.8 / 100.0 | 392,467 / 415,086 |
| weevil | large 3200 x 2133 | 0.73 | 0.99 | 0.87 | 1.03 | 100.0 / 100.0 | 1,471,635 / 1,467,200 |
| white-scarab | thumb 640 x 427 | 0.63 | 0.96 | 0.76 | 0.93 | 84.2 / 88.4 | 49,374 / 59,212 |
| white-scarab | medium 1600 x 1066 | 0.64 | 1.00 | 0.79 | 0.98 | 99.7 / 100.0 | 327,220 / 389,804 |
| white-scarab | large 3200 x 2133 | 0.65 | 1.00 | 0.79 | 1.00 | 100.0 / 100.0 | 1,366,094 / 1,329,626 |
| longhorn | thumb 640 x 427 | 0.76 | 0.92 | 0.85 | 0.96 | 60.5 / 83.5 | 35,275 / 37,051 |
| longhorn | medium 1600 x 1066 | 0.79 | 0.97 | 0.87 | 1.00 | 99.5 / 100.0 | 257,783 / 253,761 |
| longhorn | large 3200 x 2133 | 0.81 | 1.00 | 0.88 | 1.01 | 100.0 / 100.0 | 1,024,535 / 987,527 |

- **The photographs.** `weevil`, `white-scarab` and `longhorn` are three of the macro album's four (the
  fourth, the Madagascan flower beetle, has no source on this PC: section 9). `harl`, `moth` and
  `scarab` are the review's three. Each pair was developed from the edits Strehl recorded with the HDR
  export now on the site or in the review, by candidate 10's code, with the ground key seeded where the
  desktop would seed it on opening (harlequin and moth; section 5). Both files of a pair come from one
  develop of the same edits, as one export batch makes them.
- **Ground first.** The ground stays black in both at medium and large: 99.5 to 100 % exactly black
  today, 99.99 to 100 % new; the largest code there is at most 4 today and at most 2 new. At the thumb
  both lose some exact black next to the subject (Lanczos ringing within two or three thumb pixels of an
  edge); new is blacker than today in every case. The weevil, white scarab and longhorn have little
  exactly black ground in their own export (no ground key could be measured on them), so their ground
  mask is small.
- **Per tier.** The large size is nearly the export itself: light 0.97 to 1.00, chroma 1.00 to 1.05.
  Today's large size carries 0.65 to 0.84 of the light and 0.74 to 0.88 of the chroma. The medium size
  keeps 0.92 to 1.00 of the light. The thumb keeps 0.78 to 0.96: the site's resize loses light on fine
  bright detail over black (section 6). No tier looks the same as today.
- **File sizes.** The new sizes are -4 to +20 % of today's bytes (the white scarab's thumb +20 %, its
  large -3 %).
- **Clipping.** Strehl's SDR export has 0.0 to 1.0 % of pixels with a channel at the top code (moth
  0.79, weevil 0.50, white scarab 1.04). The new large size carries most of them (0.0 to 0.90 %);
  today's has almost none, because the tone map rolls the highlights off. This is the owner's SDR
  rendition, not a new fault, but it is a visible difference on the brightest glints.
- **Controls, run first** (`controls` in `measure_tiers.py`, harlequin medium): the same size lifted by
  3 codes reads 0 % black with the largest code 5 (against 99.998 % and 2); a linear gain of 0.8 reads a
  light ratio of 0.800; a desaturation to 0.8 in linear RGB reads a chroma ratio of 0.774.

Crops, each size at its own scale, today on the left, new on the right, 6 grey pixels apart, at most 400
px, the decoded sRGB codes shown as they are. The file name gives the origin and size.

| Photograph | Thumb | Medium | Large |
| --- | --- | --- | --- |
| harl | [x240 y16](site-sdr/pictures/harl-thumb-x240-y16-s400-today-vs-strehl-sdr.png) | [x978 y339](site-sdr/pictures/harl-medium-x978-y339-s400-today-vs-strehl-sdr.png) | [x2157 y878](site-sdr/pictures/harl-large-x2157-y878-s400-today-vs-strehl-sdr.png) |
| moth | [x0 y0](site-sdr/pictures/moth-thumb-x0-y0-s400-today-vs-strehl-sdr.png) | [x102 y69](site-sdr/pictures/moth-medium-x102-y69-s400-today-vs-strehl-sdr.png) | [x405 y339](site-sdr/pictures/moth-large-x405-y339-s400-today-vs-strehl-sdr.png) |
| scarab | [x240 y16](site-sdr/pictures/scarab-thumb-x240-y16-s400-today-vs-strehl-sdr.png) | [x910 y339](site-sdr/pictures/scarab-medium-x910-y339-s400-today-vs-strehl-sdr.png) | [x2021 y878](site-sdr/pictures/scarab-large-x2021-y878-s400-today-vs-strehl-sdr.png) |
| weevil | [x235 y27](site-sdr/pictures/weevil-thumb-x235-y27-s400-today-vs-strehl-sdr.png) | [x888 y398](site-sdr/pictures/weevil-medium-x888-y398-s400-today-vs-strehl-sdr.png) | [x1976 y995](site-sdr/pictures/weevil-large-x1976-y995-s400-today-vs-strehl-sdr.png) |
| white-scarab | [x120 y0](site-sdr/pictures/white-scarab-thumb-x120-y0-s400-today-vs-strehl-sdr.png) | [x600 y280](site-sdr/pictures/white-scarab-medium-x600-y280-s400-today-vs-strehl-sdr.png) | [x1400 y760](site-sdr/pictures/white-scarab-large-x1400-y760-s400-today-vs-strehl-sdr.png) |
| longhorn | [x56 y0](site-sdr/pictures/longhorn-thumb-x56-y0-s400-today-vs-strehl-sdr.png) | [x440 y227](site-sdr/pictures/longhorn-medium-x440-y227-s400-today-vs-strehl-sdr.png) | [x1080 y654](site-sdr/pictures/longhorn-large-x1080-y654-s400-today-vs-strehl-sdr.png) |

**How "today" was made for these six.** This PC's ffmpeg (8.1.1) cannot open any Strehl export that
carries the Exif stamp, which includes every export made by candidate 10 (section 9). The site's tone
map of these HDR files was therefore run through a stand-in that decodes the file with libavif and hands
ffmpeg the samples with the file's colour tags (`ffshim.py`, after the review's `d6-sitemap.py`). On the
three macro sources ffmpeg can open, the stand-in's tone map against ffmpeg's own: mean difference 0.03
to 0.04 codes, at most 6 codes, 3.2 to 3.8 % of samples differ (MEASURED, `ffshim_check.py`; the native
command run twice differs by 0). So "today" is DERIVED: the site's filter chain within a code or so.
"New" needs no ffmpeg decode and is MEASURED as built.

## 2. Where each size comes from today

VERIFIED by reading the site at 7b211ee2.

| What | Made by | From |
| --- | --- | --- |
| SDR thumb, medium, large (`sizes` in `app/src/data/photos.json`) | `tools/photos/build_photos.py`: `build_album` calls `source_frame`, which for an HDR file calls `tonemap_to_srgb` (ffmpeg: PQ to linear with `npl=100`, BT.709 primaries, `tonemap=hable:desat=0`, BT.709 transfer, Lanczos to 3200 px, 8-bit); `encode_avif` resizes that frame with Pillow's LANCZOS and encodes AVIF 4:4:4 at quality 72 / 80 / 84, speed 4 | the HDR export named in `ALBUMS` |
| HDR thumb, medium, large (`hdrSizes`, `hdr-<size>.<hash>.avif`) | `tools/photos/build_travel_assets.py <album> --hdr-only`, `render`: ffmpeg Lanczos to 640 / 1600 / 3200 px, libaom, 10-bit 4:4:4 PQ BT.2020 | the staged `original` |
| The download (`original.<hash>.avif`) | `build_photos.py`, `copy_original`: a byte copy | the HDR export |

The app picks them in `app/src/components/photography/MacroImmersiveGallery.tsx`: `PhotoImage` puts the
HDR sizes in `<source media="(dynamic-range: high)" type="image/avif">` and the SDR sizes in the `<img>`
`srcSet` (`photoSrcSet`); `FullscreenPhoto` does the same with the large sizes; "Full resolution" links
`originalUrl`. URL builders: `app/src/lib/photoUrl.ts` (`photoUrl`, `hdrPhotoUrl`, `originalUrl`).

## 3. Where the SDR master comes from, and why

**Today Strehl writes no SDR export of the owner's photographs.** VERIFIED from the owner's export
presets and history, read only: both ticked presets are HDR AVIF (`Web`: Rec.2020 PQ, 2546 px, Mitchell,
output sharpening; `HDR`: Rec.2020 PQ, full size, quality 100, speed 2). Every one of the 32 export
records is HDR except one SDR JPEG in Rec.2020 primaries (`glitter-weevil-result-Web.jpg`).

**How Strehl names and places exports** (VERIFIED by reading `crates/strehl-ui/src/export-presets.rs`
and `export-station.rs`):
- A batch runs every ticked preset (`Library::ticked`, `run_batch`). The file name is the template
  `{subject}-{view}-{preset}` (`DEFAULT_TEMPLATE`, `expand_name`), so presets named `HDR` and `SDR`
  write `<subject>-<view>-HDR.avif` and `<subject>-<view>-SDR.avif`. The folder is the one remembered
  per subject (`remember_destination`). An existing name is never overwritten: the next free name gains
  ` (2)`, ` (3)` (`available_path`).
- Each image file of a batch is recorded against one version of the edits (`BatchContext::version`;
  `photo-history.rs`, `record_export`): path, bytes, SHA-256, settings. Versions and records live in
  `%LOCALAPPDATA%\Strehl\projects.json` (`photo_versions`, `photo_exports`; `workspace-history.rs`,
  `default_path`), each version's edits in `photo-history\<id>.json` (`save_version`).
- An AVIF export carries no recipe identity: its Exif block holds Software "Strehl" and a date at most
  (`metadata.rs`, `exif_block`). So the files alone cannot say which edits made them.

**Chosen: the owner adds one export preset; the site looks beside the HDR file.** ARGUED.
- In Strehl: an export preset named `SDR`, AVIF, sRGB, SDR, full size, quality 100, ticked beside `HDR`.
  This is an existing setting (export presets), not a new one, and it is a by-hand export in the
  desktop.
- On the site: the build looks for the HDR file's name with its last `HDR` changed to `SDR`, beside it
  (`-SDR` added when the name has no `HDR`). If the file is there and passes the guard (section 4), the
  SDR sizes come from it; otherwise the tone map stays and one line says why. The `ALBUMS` entry still
  names the HDR file; no new setting in the site either.
- Full size rather than a reduced SDR export, so the site keeps its own sizes and the guard can check
  the frame. Section 6 asks whether Strehl should do the resize instead.
- A known trap: Strehl numbers each name on its own. If an older `X-HDR.avif` exists, a new batch writes
  `X-HDR (2).avif` beside `X-SDR.avif`. The build then says it looked for `X-SDR (2).avif`; the README
  says to rename. A history-based search (find the SDR export recorded with the HDR file's version)
  would avoid the rename but would hash every HDR source of every album on every build; not built.

**Second choice, not built: the pipeline calls Strehl's command line.** It would need, per photograph,
the master and the version's edits (from the history), the CLI's path, and several minutes of develop
and encode per picture. It would also differ from the desktop: the desktop seeds a measured ground key
into edits that have no backdrop when it opens a photograph (`edit-workspace.rs`, `seed_ground_key`),
and `strehl develop` does not. For the harlequin and the moth the key is measured (39 % and 10 % of the
frame background), so the CLI's picture would not be the desktop's. ARGUED from the code; the seeding
was reproduced in this lane's export tool (section 5).

## 4. The guard against a stale pair

`check_sdr_twin` in `build_photos.py`. The SDR file is used only when all of these hold:
1. it is an SDR file (its `colr` transfer is not PQ or HLG);
2. it is the HDR file's frame (aspect within a pixel) and at least 3200 px (or the HDR file's size) on
   its long edge;
3. Strehl's history on this PC can be read;
4. Strehl recorded both files, as they are now, found by bytes and SHA-256 (a moved or renamed file is
   still found; an edited file is not);
5. Strehl recorded the SDR file as an sRGB SDR AVIF;
6. some record of the HDR file and some record of the SDR file share one version, that is, one export
   batch wrote both from one version of the edits.

Two separate exports are refused even when their saved edits are identical. MEASURED why
(`hdr_builds.py`, [results/hdr-builds.txt](site-sdr/results/hdr-builds.txt)): candidate 10's HDR export
of the same recorded edits against the November build's HDR file now on the site differs by a mean of
3.4 to 5.5 PQ codes (of 1023), 11 to 21 % of samples by more than 4 codes, the 99.9th percentile 71 to
95 codes, though the mean light agrees within 0.2 %. Strehl's development changes between builds, and
the history does not say which build wrote a file. A refused pair keeps today's tone map, so a refusal
never makes the site worse than today.

**The guard fired on planted pairs** (MEASURED,
[results/log-new-p-plants.txt](site-sdr/results/log-new-p-plants.txt)). `make_pairs.py` built a scratch
history the way the desktop's batch writes one (one version per batch, a record per file) and six plants
beside the weevil's HDR export. The build printed, one line each:

| Plant | What the build said |
| --- | --- |
| stale: an SDR export of older edits (exposure +0.5), recorded three days earlier | `weevil-result-SDR.avif and weevil-result-HDR.avif were exported from different edits (saved 2026-12-11 18:35 and 2026-12-14 18:35), so they may be different pictures. Export both again together. The site keeps the tone map of weevil-result-HDR.avif for now.` |
| separate: the same edits, recorded against a second version an hour later | `... were exported from the same edits, but in separate exports (saved 2026-12-14 19:35 and 2026-12-14 18:35), so they may be different pictures. Export both again together. ...` |
| unrecorded: an SDR file Strehl never recorded | `Strehl's export history has no record of weevil-result-SDR.avif as it is now, so the pair cannot be checked. ...` |
| hdr-twin: the HDR file under the SDR name | `weevil-result-SDR.avif is an HDR file, not an SDR one. ...` |
| small: a 2000 px SDR file, recorded | `weevil-result-SDR.avif (2000 x 1333) is not the frame of weevil-result-HDR.avif (7032 x 4688) at a size the site can use. ...` |
| other-photo: the white scarab's SDR export (same frame size), recorded against its own edits | `... were exported from different edits ...` |

- Every refused plant built byte for byte as today's tone map (MEASURED: the plants album, new script
  against old, 24 of 25 files identical, every size and original among them; the manifests equal apart
  from `generatedAt`; the one that differs is `.build-cache.json`, which now records the SDR file and
  the verdict).
- With no history at all (`LOCALAPPDATA` pointed at an empty folder), every pair and plant was refused
  and both albums built byte for byte as today (MEASURED, 48 of 50 files identical; the two that differ
  are the two caches).
- The reader parses the owner's real history, read only: 32 records, 21 versions; it finds each of the
  macro album's three HDR sources under the version the history names (`caa86055`, `2effdff7`,
  `4ac05954`) (MEASURED, `real_history.py`).
- The planted history and its plants are scratch files written by this lane, not records the desktop
  wrote. That the desktop writes the same shape is VERIFIED by reading the code (section 3), not by a
  desktop batch: candidate 10's control interface has no batch operation, and clicking was not allowed.

## 5. What was built, on the site branch

Commit `4488f3c` on `site/sdr-from-strehl-export` (two files):
- `tools/photos/build_photos.py`: `sdr_twin_path`, `sha256_file`, `strehl_history`, `strehl_edits`,
  `check_sdr_twin`; `source_frame` takes the checked SDR file and reads it as the SDR path already reads
  an SDR source (Pillow, EXIF orientation, LANCZOS to 3200 px); `build_album` finds the file, prints the
  verdict, caches it with the SDR file's time and size (a new or changed file rebuilds; `--force` checks
  again), leaves an SDR file out of a folder album's photographs, and prints per album which photographs
  use an SDR export and which are still tone-mapped (curated albums by name with the file it looked for,
  folder albums as a count). `PARAMS_VERSION` is unchanged; the manifest gains no field.
- `tools/photos/README.md`: "Strehl photographs: SDR sizes from Strehl's own SDR export".

**What the owner would do, per photograph** (once: add the `SDR` preset):
1. Open the photograph in Strehl and export with `HDR` and `SDR` ticked, in one go.
2. Point its `ALBUMS` entry at the new HDR file, as today.
3. Run `build_photos.py`, then `build_travel_assets.py macro --hdr-only` as today. The HDR file is new,
   so the download and the HDR sizes change too (new hashes); keeping the old HDR file with a new SDR
   one is refused (section 4). And see section 9: this PC's ffmpeg cannot make the HDR sizes of a new
   export.

**The exports used as evidence.** `site-sdr-export.rs` (in `site-sdr/scripts/`), built once as an
example of `strehl-edit` at a38dff67b, whose `crates/strehl-edit` equals candidate 10's payload
d3ac2903f (VERIFIED, `git diff` empty). It calls `export_image`, the function the desktop's Export
reaches, and seeds the ground key first as the desktop does on opening. Its full-size HDR and SDR files
equal candidate 10's `strehl-cli.exe develop` (SHA-256 `8cb96750...`) byte for byte on the weevil and
the white scarab (VERIFIED, [results/cli-export-weevil.log](site-sdr/results/cli-export-weevil.log)
against [results/export-weevil.log](site-sdr/results/export-weevil.log); those two have no measurable
ground, so seeding does not apply). Each library folder was listed (names, sizes, times) before and
after: unchanged in all seven runs that made the evidence. Two earlier runs were stopped by this lane
(the CLI run, once the seeding question arose, and the example's first build, which stopped on
photographs without a measurable ground); both programs write only their named output in scratch (ARGUED
from `develop_cmd.rs` and the example's source). The edits are the recorded version's; they equal
`result.strehl-edits.json` beside each master (VERIFIED in each `export-*.log`).

## 6. The resize

**Today** the SDR sizes are resized in sRGB-coded values: ffmpeg's Lanczos to 3200 px after the tone
map, then Pillow's LANCZOS on 8-bit RGB to 1600 and 640 px. **New**, the 10-bit SDR export is decoded by
Pillow to 8 bits and resized the same way, Pillow's LANCZOS on sRGB-coded 8-bit values, to 3200 px, then
from that frame to 1600 and 640 (VERIFIED by reading `source_frame` and `encode_avif`). Pillow's 8-bit
decode differs from a rounded libavif 10-bit decode by at most 3 codes (MEASURED, `tiers.json`).
Strehl's Web export resizes in display-linear light with Mitchell, then sharpens (`webcopy.py` describes
it; here the product's own code made it).

**Against Strehl's own Web-size SDR rendition at 1600 px** (MEASURED, `resize_check.py`,
[results/resize.json](site-sdr/results/resize.json)): Strehl's `export_image` with the owner's Web
preset's filter and sharpening at 1600 px ("Web"), and the same without sharpening ("plain"), against
the new medium size. Regions of 400 px; a 64 px flat ground region first.
- Flat ground: detail at most 0.00002 in all three, against 0.008 to 0.14 on the subject.
- Detail (mean squared Laplacian of coded luminance): the site's medium reads 1.4 to 2.0 times "plain"
  and 0.9 to 1.3 times "Web". A blurred copy of the site's crop (sigma 1 px) reads 2 to 6 % of it.
  Detail can be fooled by noise and halos and is not a quality score. To the eye the three are close;
  the site's is as crisp as the Web export ([moth
  glints](site-sdr/pictures/moth-medium-glints-x1048-y120-s400-site-vs-strehl-plain-vs-strehl-web.png),
  [weevil
  hairs](site-sdr/pictures/weevil-medium-hairs-x1064-y354-s400-site-vs-strehl-plain-vs-strehl-web.png),
  [scarab
  glints](site-sdr/pictures/scarab-medium-glints-x760-y280-s400-site-vs-strehl-plain-vs-strehl-web.png);
  site, plain, Web from left).
- Light: the whole medium size has 0.92 to 1.00 of "plain"'s mean light (moth 0.92, scarab 0.93, weevil
  0.95, harlequin 0.96, longhorn 0.97, white scarab 1.00). In glint and hair regions 0.88 to 1.00.

**At each size, against the same resize done in linear light** (DERIVED, an emulation with Pillow in
32-bit float, `thumb_check.py`, [results/linear-resize.json](site-sdr/results/linear-resize.json); its
control: the linear resize keeps 0.999 to 1.034 of the full-size light): the site's size keeps 0.97 to
1.00 of the light at 3200 px, 0.91 to 1.00 at 1600 px and 0.76 to 0.96 at 640 px (scarab 0.76, moth
0.77, weevil 0.86). The crops show it at the thumb: the scarab's punctures and the moth's scales are
dimmer ([scarab](site-sdr/pictures/scarab-thumb-x240-y16-s400-site-vs-linear-light-resize.png),
[moth](site-sdr/pictures/moth-thumb-x0-y0-s400-site-vs-linear-light-resize.png); site on the left).

So the site's resize is not worse than Strehl's for sharpness. It is darker on fine bright detail over
black, slightly at 1600 px and plainly at 640 px. Today's tone-map path has the same fault; this change
does not add it. **The smallest cure** (ARGUED, not built): for the SDR file only, decode to linear
light, resize each channel with Pillow in 32-bit float (`mode "F"`, LANCZOS), and encode back to 8-bit
sRGB, in `source_frame` and `encode_avif`; about fifteen lines, and the tone-map path untouched. It
changes what visitors see at the thumb, so it is the owner's call (hand-back).

## 7. Identity: what must not change

| What | Arms | Result |
| --- | --- | --- |
| Macro album, real sources | old 7b211ee2 script against the final script (`080c72b2...`) | 31 of 31 files identical; manifests equal apart from `generatedAt` (MEASURED) |
| SF album, real, 109 photographs | old against an earlier new script (`4e5a6d25...`) | 437 of 437 identical; manifests equal (MEASURED) |
| Stockholm album, real, 236 photographs | old against an earlier new script (`ecb4d84b...`) | 945 of 945 identical; manifests equal (MEASURED) |
| Spain album, every tenth photograph by file name (55 of 541) and the album's one SDR source (`DSC00861-654`), copied to scratch | old against the final script | 225 of 225 identical; manifests equal (MEASURED). The full album was started and stopped for time (about 2 hours more) |
| Macro HDR sizes (`build_travel_assets.py macro --hdr-only`, unchanged) | from the old and the final macro builds | 9 of 9 identical; manifests (with `hdrSizes`) equal (MEASURED) |
| The download | every arm above | `original.<hash>.avif` identical in every comparison, the pairs album included (6 of 6) (MEASURED) |
| Pairs whose check failed, or no history | old against final | byte for byte (section 4) (MEASURED) |

The two earlier new scripts were rebuilt from the final one by undoing this lane's later edits, and the
rebuilds hash to `4e5a6d25...` and `ecb4d84b...` exactly (VERIFIED, `reconstruct_4e5a6d25.py`,
`reconstruct_ecb4d84b.py`). Their differences from the final script
([results/diff-4e5a6d25-to-ecb4d84b.txt](site-sdr/results/diff-4e5a6d25-to-ecb4d84b.txt),
[results/diff-ecb4d84b-to-final.txt](site-sdr/results/diff-ecb4d84b-to-final.txt)) lie inside
`check_sdr_twin` and `strehl_history`, which run only when an SDR file exists, in comments, and in how
the album summary names the tone-mapped photographs, which changes printed lines only. So the SF and
Stockholm results hold for the final script (VERIFIED by reading the two diffs). The comparison tool
fails when it should: the pairs album, old against new, reports the 18 changed SDR sizes and the changed
cache (MEASURED).

No script here uploads. `build_photos.py` and `build_travel_assets.py` have no network code and import
nothing from `r2_env.py`; `upload_r2.py` was not run. `tools/.env` was not opened. Every build ran with
the R2, Cloudflare and AWS variables removed, `PHOTOS_STAGING_DIR` in scratch, and a scratch copy of the
repository's manifest (`run_build.py`). The real staging folder `D:\edited\_web` and the site's
`.local-assets` were not touched.

## 8. Checks

- `python -m py_compile tools/photos/build_photos.py`: exit 0.
- The tools have no tests of their own (none under `tools/`).
- The full local build of the macro album with the final script into scratch: exit 0
  ([results/log-new-final-macro.txt](site-sdr/results/log-new-final-macro.txt), the build's whole output
  with its exit code, unfiltered).
- The pairs album built with this PC's real ffmpeg: the old script exits 1 on the first photograph
  ("ffmpeg tone-map failed for weevil-result-HDR.avif ... Not yet implemented in FFmpeg"); the new
  script exits 0 and its files equal those built with the stand-in (25 of 25) (MEASURED,
  [results/log-native-old.txt](site-sdr/results/log-native-old.txt),
  [results/log-native-new.txt](site-sdr/results/log-native-new.txt)).

## 9. Found on the way, not changed

- **The site cannot take a new Strehl export on this PC today.** ffmpeg 8.1.1 refuses every Strehl AVIF
  that carries the Exif stamp ("Not yet implemented in FFmpeg"), MEASURED on four files including the
  owner's `harlequin-beetle-result-HDR.avif` of 2026-11-22. So `build_photos.py` fails on such an HDR
  file, and `build_travel_assets.py` fails to make its HDR sizes (MEASURED,
  [results/log-hdr-pairs-native.txt](site-sdr/results/log-hdr-pairs-native.txt)). The three macro
  sources on the site predate the stamp and open. That the stamp's `iref` item is the cause is ARGUED:
  it is the only container difference in the headers of the files that fail. With this change a paired
  photograph's SDR sizes and download build; its HDR sizes still do not. A fix is either an ffmpeg that
  reads them or a libavif decode in `build_travel_assets.py`; neither is in this lane.
- **The Madagascan flower beetle's source is gone**
  (`C:\Users\chris\Pictures\Strehl\strehl-1794113292153-63956-0` does not exist). Any build of the macro
  album on this PC drops it from the manifest, old script or new.
- **The site's medium size is 1066 px tall where Strehl's 1600 px export is 1067**: Python rounds 2133 x
  0.5 to even. Harmless.

## 10. Not done, not shown

- A desktop batch writing an SDR and HDR pair and its history records (the plants' records are written
  by this lane in the desktop's shape).
- The site in a browser. The app is unchanged; only the files behind `photoUrl` change.
- The Firefox and Edge questions of the review: not this lane's.
- The linear-light resize (section 6): not built.
- The Spain album in full: a tenth of it and its SDR source only (section 7).
- The Destin album: disabled in `ALBUMS`, not built.

## 11. Scratch

Kept in `C:\strehl-scratch\impl\site-sdr\` for the independent review, 2.6 GB on disk (3.6 GB counting
hard links twice), to be removed when the review is done:
- `dev\`: the six pairs of full-size exports, the 1600 px Web renditions, the stale plant's export and
  the edits used (0.7 GB);
- `pairs\`, `plants\`: hard links to `dev\` and the plants' small re-encodes;
- `appdata\`, `appdata-empty\`: the scratch history and the empty one;
- `repo-old-p`, `repo-new-p`, `repo-new-ph` and `staging-old-p`, `staging-new-p`, `staging-new-ph`: the
  three arms of the pair and plant builds and their output (0.6 GB each);
- `bin\`: the export tool built from `site-sdr-export.rs` and the ffmpeg stand-in;
- the build logs and run scripts (small).

Removed: the full-album staging trees (SF, Stockholm, macro, about 8 GB), the Spain sample, the
command-line exports, the HDR-size outputs, the native-ffmpeg arms and the scratch Rust target. The
worktrees stay for the root.
