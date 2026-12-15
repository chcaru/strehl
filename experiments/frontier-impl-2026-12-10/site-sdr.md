# Lane site-sdr: the site's SDR sizes from Strehl's own SDR export

Allocated 2026-12-14 as `frontier-impl-site-sdr-2026-12-14`; brief
[briefs/site-sdr.md](briefs/site-sdr.md). The owner's yes covers a local branch of the site and its
evidence. Nothing was uploaded, published, deployed or pushed.

- **Site branch:** `site/sdr-from-strehl-export` in the monorepo, worktree
  `C:\strehl-scratch\impl\wt\site-sdr`, from 7b211ee2. Local only. Round 1: 4488f3c; round 2: 34038912;
  round 3: 1090475e; round 4: fe5e5c38.
- **This record:** branch `impl/site-sdr` of Strehl, from a38dff67b. Scripts in
  [site-sdr/scripts/](site-sdr/scripts/), measures in [site-sdr/results/](site-sdr/results/), crops in
  [site-sdr/pictures/](site-sdr/pictures/).

**Round 4 (README only, after "Round 3 delta review", `impl/review-site` 877c0a431).** Site branch
fe5e5c38 edits `tools/photos/README.md` alone: the Madagascan flower beetle's lost source, with its
surviving copy in `.local-assets` (61,333,069 bytes, SHA-256 beginning `23686d9e`, checked read only) as
the owner's option; the manifest diff before uploading; step 1's preset matched to the `HDR` preset. No
code changed.

## Round 3 (2026-12-14, after the delta review)

The delta review ("Round 2 delta review" in [reviews/site-sdr.md](reviews/site-sdr.md),
`impl/review-site` cb3eae081) found round 2 "fit to offer to the owner as it stands" and named five
small things. All are done on the site branch (1090475e, local). Round 3's scripts are beside the others
in [site-sdr/scripts/](site-sdr/scripts/); its results in [site-sdr/results-r3/](site-sdr/results-r3/).
No picture changes in round 3.

1. **The history is read without holding it.** `open_without_holding` opens `projects.json` with read,
   write and delete sharing (Windows `CreateFileW`); `strehl_history` reads it once per run and parses
   it; a read that fails to parse is tried again three times, then the build says why and keeps the tone
   map. Shown in scratch only (`history_sharing.py`,
   [results-r3/sharing.txt](site-sdr/results-r3/sharing.txt)). Strehl's save was reproduced exactly as
   `workspace-history.rs` does it (a temporary file, then `std::fs::rename`; `strehl_save.rs`, built
   with rustc 1.98, the toolchain of candidate 10), run while each script's own read held the file open.
   MEASURED:
   - round 2's read (`Path.read_text`): the save failed, "Access is denied. (os error 5)", and the file
     kept the old content; a delete failed too (WinError 32). This is the review's failing case;
   - round 3's read: the save succeeded, the file then held the new content, and the build had read the
     old file whole; a delete succeeded too;
   - round 3 meeting a half-written file once: two reads, history read; never a whole file: three reads,
     then "could not be read (Expecting ',' delimiter ...)". Python's own `os.replace` (an older Windows
     call than Rust's rename) is still refused over a file held this way, so the unit test uses a
     delete; Strehl's save is the Rust rename shown above. The owner's real file was never used for
     this.
2. **A bad record is skipped.** Records without a whole set of `bytes`, `sha256`, `version`, `path` and
   `settings` are left out, with one line ("Strehl's export history: 2 of 4 export records could not be
   read and were skipped; the others are used."), and the pair still forms (test
   `test_a_bad_record_is_skipped`: one record without `sha256` and one that is not a record).
3. **numpy is checked in the plan.** When a photograph will be resized from a Strehl SDR export with the
   linear resize, the plan imports numpy; without it the build stops before writing, with one line,
   rather than fall back to round 1's resize, which would publish a dimmer picture without anyone
   choosing it. Declared in the README's prerequisites, where the tools declare their packages (there is
   no requirements file under `tools/photos`). MEASURED with numpy blocked (`nonumpy.py`,
   [results-r3/nonumpy.txt](site-sdr/results-r3/nonumpy.txt)), candidate 13's batch-1 pair: round 2 made
   its staging folder and ended in `ImportError`; round 3 exited 1 with `[real] numpy is not installed,
   and the SDR sizes made from Strehl SDR exports need it. Install it (python -m pip install numpy) and
   build again.` and `Stopped before writing anything ...`, no staging folder, the manifest unchanged;
   round 3 with `PHOTOS_SDR_LINEAR=off` built without numpy (exit 0).
4. **"Came from another export" names only a usable file**: an SDR export of the photograph from another
   export is named only if its size, sharpening and scale bar match the HDR record's. Test
   `test_another_export_of_another_kind_is_not_named`: with only a sharpened SDR export from another
   export the line is "Strehl wrote no SDR export together with ..."; once a plain one exists it is
   named.
5. **README**, rewritten at the top of its section with the owner's steps from start to finish (below),
   and: the Exif fix needed for HDR sizes of new exports (reviewed, not installed); the extra ffmpeg
   open per HDR photograph on a full rebuild; numpy and the stop without it; that the history is read
   once, without holding it, with a retry, and that bad records are skipped.

Tests: 17 pass ([results-r3/tests.txt](site-sdr/results-r3/tests.txt)). Three broken copies of the
round-3 code each fail the new test meant for them (no record check, no settings filter on the named
export, a plain open) ([results-r3/tests-mutants.txt](site-sdr/results-r3/tests-mutants.txt)).

**Identity, rerun uncached with the round-3 script** (`make_identity_arms.py`, the same sample as round
2: the macro album's three real sources and its stack demo, every tenth photograph of SF (11), Stockholm
(24) and Spain (55), Spain's SDR source, all of Destin (9)), old script against round 3, each into an
empty staging folder: 103 of 103 photographs encoded in each arm, none cached; 435 of 435 files
identical, the caches included; manifests equal apart from `generatedAt` (MEASURED,
[results-r3/cmp-ident.txt](site-sdr/results-r3/cmp-ident.txt)). The round-3 script read the owner's real
history (read only, opened with sharing) and skipped no record. Not shown: the other nine tenths of the
three travel albums (the review's own sample covered a different tenth in round 2).

**The owner's steps** (as in the README):

1. Once, in Strehl's Export: add a preset `SDR` (AVIF, sRGB, SDR, quality 100, full size, no sharpening,
   no scale bar) and leave it ticked beside `HDR`.
2. Per photograph: export it with `HDR` and `SDR` ticked, in one go.
3. In `build_photos.py`, `ALBUMS`: change the photograph's line to the new HDR file. No rename.
4. `python tools/photos/build_photos.py macro`, then `python tools/photos/build_travel_assets.py macro
   --hdr-only`.
5. Before uploading (the owner's own step): the build printed `uses ...` for the photograph and not
   `Stopped before writing anything`; the HDR step printed `Built ... HDR derivatives`; `git diff
   app/src/data/photos.json` changes only the intended photographs; the local preview shows them.

HDR sizes of a new export need the Strehl build with the Exif fix (reviewed on 2026-12-14, not yet
installed). Until then step 4 stops before writing and changes nothing.

## Round 2 (2026-12-14, after the review)

The review ([reviews/site-sdr.md](reviews/site-sdr.md) on `impl/review-site` b5ee2f6d2) found the branch
"fit to offer after named changes". The root's change list had eight items; all are done on the site
branch (new commits on `site/sdr-from-strehl-export`, local). Round 2's scripts are beside round 1's in
[site-sdr/scripts/](site-sdr/scripts/), its measures in [site-sdr/results-r2/](site-sdr/results-r2/) and
its crops in [site-sdr/pictures-r2/](site-sdr/pictures-r2/). Round 1's sections below stand where this
section does not correct them.

### The thumb and the medium size, first

The SDR sizes from a Strehl SDR export are now resized in linear light (Pillow's `BICUBIC` on 32-bit
linear values per channel, each size straight from the full frame, then 8-bit sRGB). MEASURED by
`measure_resize2.py` ([results-r2/resize2.json](site-sdr/results-r2/resize2.json)) on the six pairs,
both arms built by the round-2 script (default, and `PHOTOS_SDR_LINEAR=off` for round 1's resize), each
a ratio to the review's reference: the 10-bit export reduced to the file's grid by an area average in
linear light. Light is mean luminance; mid the median per-pixel ratio where the reference is 0.01 to
0.7; bright the mean where it is above 0.35 (the review's estimators).

| Photograph | Size | Light, round 1 / new | Mid, round 1 / new | Bright, round 1 / new | Ground black %, round 1 / new | Bytes, round 1 / new |
| --- | --- | --- | --- | --- | --- | --- |
| harl | thumb 640 x 427 | 0.93 / 1.00 | 0.90 / 1.00 | 0.98 / 1.00 | 99.3 / 99.5 | 56,122 / 56,196 |
| harl | medium 1600 x 1067 | 0.96 / 1.00 | 0.95 / 1.00 | 1.00 / 1.00 | 99.9 / 99.9 | 404,269 / 391,939 |
| moth | thumb 640 x 427 | 0.78 / 1.00 | 0.80 / 0.99 | 0.86 / 0.97 | 99.3 / 99.1 | 121,498 / 135,638 |
| moth | medium 1600 x 1067 | 0.92 / 1.00 | 0.91 / 0.98 | 0.97 / 1.00 | 99.9 / 99.9 | 928,653 / 960,365 |
| scarab | thumb 640 x 427 | 0.78 / 1.01 | 0.75 / 1.00 | 0.90 / 0.98 | 99.7 / 99.6 | 39,407 / 44,756 |
| scarab | medium 1600 x 1067 | 0.94 / 1.00 | 0.90 / 0.96 | 1.00 / 1.01 | 100.0 / 100.0 | 232,311 / 244,043 |
| weevil | thumb 640 x 427 | 0.86 / 1.00 | 0.85 / 1.00 | 0.92 / 0.99 | 98.5 / 99.6 | 57,276 / 61,200 |
| weevil | medium 1600 x 1067 | 0.95 / 1.00 | 0.94 / 1.00 | 0.98 / 1.00 | 100.0 / 100.0 | 414,983 / 420,442 |
| white-scarab | thumb 640 x 427 | 0.96 / 1.00 | 0.94 / 1.01 | 0.98 / 1.00 | 88.8 / 90.5 | 59,109 / 54,777 |
| white-scarab | medium 1600 x 1067 | 1.00 / 1.00 | 0.98 / 1.00 | 1.01 / 1.00 | 99.7 / 99.6 | 389,701 / 371,865 |
| longhorn | thumb 640 x 427 | 0.92 / 1.01 | 0.88 / 1.00 | 1.02 / 1.00 | 85.0 / 85.7 | 36,948 / 37,523 |
| longhorn | medium 1600 x 1067 | 0.97 / 1.00 | 0.95 / 1.00 | 1.02 / 1.00 | 99.3 / 99.4 | 253,658 / 251,288 |

- **Ground first.** Over the export's exactly black ground (the review's mask), the new sizes are as
  black as round 1's: 85.7 to 99.6 % exactly black at the thumb, 99.4 to 99.99 % at medium, 99.7 to
  99.999 % at large; largest code 5 new and 4 round 1. The stray codes are the AVIF encoder's (the
  review). In the 3-pixel band of ground beside the subject the mean code is 0.001 to 0.19 new and 0.001
  to 0.22 round 1.
- **Light and texture.** New: light 1.00 to 1.01 at every size; mid 0.99 to 1.01 at the thumb and 0.96
  to 1.00 at medium; bright 0.97 to 1.01. Round 1: light 0.78 to 0.96 and mid 0.75 to 0.94 at the thumb.
  To the eye the new thumb has the export's light and the round-1 thumb is dimmer
  ([scarab](site-sdr/pictures-r2/scarab-thumb-glints-x184-y0-s400-area-vs-round1-vs-linbicubic.png),
  [moth](site-sdr/pictures-r2/moth-thumb-glints-x240-y0-s400-area-vs-round1-vs-linbicubic.png),
  [weevil](site-sdr/pictures-r2/weevil-thumb-hairs-x240-y22-s400-area-vs-round1-vs-linbicubic.png);
  panels: area reference, round 1, new).
- **Ringing.** A field of 1-pixel white dots on black, reduced 2.5 times: linear `LANCZOS` puts light on
  3.9 % of the ground between the dots (light 1.38 of the area average), linear `BICUBIC` on 0.85 %
  (1.16), `BOX` on none (the control). On the pictures no halo shows at native scale. At the worst
  ground pixel beside the subject, enlarged 4 times with codes x4, the new size is as clean as round 1
  ([longhorn
  large](site-sdr/pictures-r2/longhorn-large-halo-x399-y1931-s100-zoom4-codes-x4-area-vs-round1-vs-linbicubic.png),
  a dust dot also in the export; [scarab
  thumb](site-sdr/pictures-r2/scarab-thumb-halo-x194-y94-s100-zoom4-codes-x4-area-vs-round1-vs-linbicubic.png),
  [moth
  thumb](site-sdr/pictures-r2/moth-thumb-halo-x0-y0-s100-zoom4-codes-x4-area-vs-round1-vs-linbicubic.png),
  [weevil
  medium](site-sdr/pictures-r2/weevil-medium-halo-x209-y150-s100-zoom4-codes-x4-area-vs-round1-vs-linbicubic.png)).
  More lit pixels are 25 % brighter than the area reference (1.4 to 18.8 % against 0.3 to 4.2 %): a
  bicubic size keeps more texture contrast than an area average, which is soft. That count is not a halo
  measure.
- **Softness at medium.** In the glint and hair windows the new medium has 0.98 to 1.05 of the detail of
  Strehl's own 1600 px Web rendition (Mitchell in linear light with the Web preset's sharpening) and
  0.87 to 1.16 of the area reference's; round 1 has 0.87 to 1.25 of the new one's. To the eye it is not
  softer than the Web rendition ([weevil
  hairs](site-sdr/pictures-r2/weevil-medium-hairs-x1064-y355-s400-area-vs-round1-vs-linbicubic-vs-strehlweb-plain-vs-strehlweb.png),
  [harlequin](site-sdr/pictures-r2/harl-medium-hairs-x520-y280-s400-area-vs-round1-vs-linbicubic-vs-strehlweb-plain-vs-strehlweb.png),
  [moth](site-sdr/pictures-r2/moth-medium-glints-x1048-y120-s400-area-vs-round1-vs-linbicubic-vs-strehlweb-plain-vs-strehlweb.png);
  panels: area, round 1, new, Strehl Web unsharpened, Strehl Web). On the harlequin, white scarab and
  longhorn it reads 0.80 to 0.84 of round 1's Lanczos; I see no difference at native scale.
- **Bytes.** New against round 1: thumb -7 to +14 %, medium -5 to +5 %, large -4 to +1 %.
- **Dimensions.** Each size now comes straight from the full frame, so the medium size is 1600 x 1067
  (round 1: 1066, Python's even rounding of 2133 x 0.5); Strehl's own 1600 px export is 1067 too.
- **Off value.** `PHOTOS_SDR_LINEAR=off` gives round 1's resize: its 18 sizes decode to the same pixels
  as round 1's build (MEASURED, [results-r2/off-exif.txt](site-sdr/results-r2/off-exif.txt)). Their
  bytes differ only because they no longer carry Exif (item 5).
- The full crops: every photograph, thumb and medium, glints and hairs, in
  [pictures-r2/](site-sdr/pictures-r2/).

### The items

1. **The SDR partner comes from Strehl's history, not from its name** (`find_sdr_partner`). The HDR
   file's size is looked up among the recorded sizes first; only on a hit is it hashed and its records
   found. The partner is an SDR record of the same version (one batch), located beside the HDR file
   under any name, then where Strehl wrote it; only files of the recorded size are hashed. The name rule
   (`sdr_twin_path`) and the edits comparison through `photo-history` are gone. Tests
   (`tools/photos/test_sdr_partner.py`, 14 tests, exit 0,
   [results-r2/tests.txt](site-sdr/results-r2/tests.txt)): the review's twelve names, among them `HDR
   (4)` beside `SDR`, `hdr`/`sdr`, `Hdr`, `HDR full`, `result-edited.avif` and an upper-case extension,
   all pair; the next batch beside older numbered files; renamed and moved; the recorded place when
   nothing is beside; separate exports; another photograph's SDR export; other output settings; two HDR
   presets in one batch; P3 and JPEG; a missing or changed SDR file; another frame; a file Strehl never
   wrote; no history; a changed record. Three broken copies of the code fail them (4, 1 and 16 failures;
   [results-r2/tests-mutants.txt](site-sdr/results-r2/tests-mutants.txt)). MEASURED. On the review's
   real candidate 13 batches (copies; history with paths moved to the copies; `make_c13.py`;
   [results-r2/log-c13-new-shim.txt](site-sdr/results-r2/log-c13-new-shim.txt)): batch 1's pair under
   its own names, as `glitter-weevil-result-HDR (4).avif` beside `...-SDR.avif`, as `hdr`/`sdr`, under
   own names and as byte copies is used; batch 2's HDR file (exported alone) is refused in every pairing
   ("came from another export"), with batch 3's SDR, batch 1's renamed, or a counter; batch 1's HDR file
   beside batch 3's or batch 4's SDR file under batch 1's name uses batch 1's real SDR file at its
   recorded place, not the file beside it. The refused ones built byte for byte as the old script's tone
   map (12 sizes and all 11 downloads identical,
   [results-r2/cmp-c13-old-vs-new.txt](site-sdr/results-r2/cmp-c13-old-vs-new.txt)). MEASURED (tone map
   through the libavif stand-in; see item 3).
2. **The guard compares the picture settings and is keyed on the record.** The SDR record must match the
   HDR record in `resize`, `sharpen` and `scale_bar`, and be an sRGB SDR AVIF that is not `linear`
   (tested). The cache holds, for a used partner, a key made of the records' ids and the file's path,
   size and time, and the resize switch. A second build with nothing changed: 11 of 11 cached. With
   batch 1 recorded again by a later version, the next build re-encoded exactly the 7 photographs that
   use batch 1 and kept the 4 others cached, without `--force`
   ([results-r2/log-c13-new-again.txt](site-sdr/results-r2/log-c13-new-again.txt),
   [results-r2/log-c13-new-rerecord.txt](site-sdr/results-r2/log-c13-new-rerecord.txt)). MEASURED.
3. **Nothing is written before every file is known to be readable** (`plan_album`, `main`). The review's
   argued failure, planted first (`hdr_loss_plant.py`,
   [results-r2/plant-run.txt](site-sdr/results-r2/plant-run.txt)): the macro album as on the site plus
   candidate 13's batch-1 pair, the committed manifest (macro with HDR sizes on 4 of 4). Round 1's
   `build_photos.py` exits 0 and leaves 0 of 4 with HDR sizes; `build_travel_assets.py` then stops at
   the new export ("Error opening input ... Not yet implemented") before writing, so the album stays
   with 0 of 4. MEASURED: the review's argument holds. Round 2 on the same manifest exits 1 with one
   line, the manifest byte for byte as it was (4 of 4), no staging folder: `...\run-result-HDR.avif:
   this PC's ffmpeg cannot open it (iloc: extent_count > 1 is not implemented), so neither its HDR sizes
   nor a tone map can be made. Strehl's AVIF exports since 2026-11-21 store their Exif in two pieces,
   which this ffmpeg cannot read. Take it out of ALBUMS until it is exported again by a Strehl build
   that writes one piece.` then `Stopped before writing anything: nothing was built or changed.` The
   check runs Pillow on every source to be encoded and its partner, and ffmpeg (a stream-copy open,
   `ffmpeg_cannot_open`) on every HDR source to be encoded and every paired one; a source tone-mapped
   before is not probed again. So on this PC a paired new export cannot be built at all until the Strehl
   fix; the build says so instead of losing the album's HDR sizes. Every round-2 build of new exports
   used the libavif stand-in (`ffshim.py`, which now also answers the open check); with this PC's own
   ffmpeg the scenario album stops with 11 such lines
   ([results-r2/log-c13-new-native.txt](site-sdr/results-r2/log-c13-new-native.txt)). A probe took
   roughly 0.6 s on a Lightroom file and 2.7 s on an old Strehl file (rough, not a measurement), only
   for files about to be encoded.
4. **Linear-light bicubic** (`linear_sizes`), only for sizes from a Strehl SDR export; results above.
   Every other source takes the old path unchanged (item 8). It needs `numpy`, imported only there.
5. **No Exif in the new sizes.** Round 1's 18 sizes carried the export's Exif; the round-2 sizes, both
   resizes, carry none; the downloads keep theirs and are byte for byte round 1's (MEASURED,
   [results-r2/off-exif.txt](site-sdr/results-r2/off-exif.txt)). A choice the owner may reverse.
6. **The album line** names each tone-mapped photograph with its HDR file and the reason, for example
   `glitter-weevil (result-edited.avif: no SDR export from the same Strehl export)`; no file name is
   guessed.
7. **README**: the ffmpeg limit and what fails, the Strehl fix in preparation, that the download and the
   HDR sizes change with a new HDR file, that no rename is needed, what is printed when a pair is
   refused or the build stops, the Exif, the resize and its off value.
8. **Identity, really encoded**: 435 of 435 files over 103 photographs in five albums; see "Identity in
   round 2" below.

### Identity in round 2

The round-2 script (`b15f609f...` as built, committed in 34038912) against the old one (7b211ee2), each
into an empty staging folder, so every photograph was encoded in both arms (`make_identity_arms.py`,
logs `results-r2/ident-log-*.txt`): the macro album's three real sources and its focus-stack demo, every
tenth photograph of SF (11), Stockholm (24) and Spain (55) by file name, Spain's one SDR source
(`DSC00861-654`), and the whole disabled Destin album (9). Encoded: 103 of 103 photographs in each arm,
none cached. Result: 435 of 435 files identical, the caches included, and the manifests equal apart from
`generatedAt` (MEASURED, [results-r2/cmp-ident.txt](site-sdr/results-r2/cmp-ident.txt)). The new script
read the owner's real history (read only) and hashed the macro sources it records; it found no SDR
export with them and printed, for example, `glitter-weevil (result-edited.avif: no SDR export from the
same Strehl export)`.

Not shown: the other nine tenths of SF, Stockholm and Spain in round 2 (round 1's full SF and Stockholm
runs were encoded, by earlier scripts whose differences touch only the paired path; section 7), and the
HDR sizes of round 2's builds (`build_travel_assets.py` is unchanged and its input, the download, is
byte for byte the same in every comparison).

### Corrections to round 1, from the review

- Chroma today is 0.83 to 1.03 of the export on a fixed pixel set (round 1's estimator took each image's
  own lit pixels); the scarab loses no colour.
- ffmpeg's refusal is "iloc: extent_count > 1 is not implemented": the Exif item is stored in two
  pieces. The `iref` box is not the cause.
- The thumb's non-black ground comes from the AVIF encoder, not from Lanczos ringing.
- The resize darkened all fine texture, not only bright detail over black.
- Round 1's Spain sample compared cached files (55 of 56 "cached" in both arms) and showed almost
  nothing.
- "A refusal never makes the site worse than today" held only for exports made before 2026-11-21; on
  this PC a refused new export stopped the build. Round 2 stops before writing instead.

## 1. What changes for an SDR visitor (round 1)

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
  both lose some exact black next to the subject (round 2: the AVIF encoder's stray codes, not Lanczos
  ringing; the review); new is blacker than today in every case. The weevil, white scarab and longhorn
  have little exactly black ground in their own export (no ground key could be measured on them), so
  their ground mask is small.
- **Per tier.** The large size is nearly the export itself: light 0.97 to 1.00, chroma 1.00 to 1.05.
  Today's large size carries 0.65 to 0.84 of the light and 0.74 to 0.88 of the chroma (round 2: on a
  fixed pixel set today keeps 0.83 to 1.03 of the chroma, and the scarab loses none; the review). The
  medium size keeps 0.92 to 1.00 of the light. The thumb keeps 0.78 to 0.96: the site's resize loses
  light on fine texture (section 6; round 2 resizes in linear light). No tier looks the same as today.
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

So the site's resize is not worse than Strehl's for sharpness. It is darker on fine texture (round 2,
after the review: all fine texture, not only bright detail over black), slightly at 1600 px and plainly
at 640 px. Today's tone-map path has the same fault; this change does not add it. **The smallest cure**
(ARGUED, not built): for the SDR file only, decode to linear light, resize each channel with Pillow in
32-bit float (`mode "F"`, LANCZOS), and encode back to 8-bit sRGB, in `source_frame` and `encode_avif`;
about fifteen lines, and the tone-map path untouched. It changes what visitors see at the thumb, so it
is the owner's call (hand-back).

## 7. Identity: what must not change

| What | Arms | Result |
| --- | --- | --- |
| Macro album, real sources | old 7b211ee2 script against the final script (`080c72b2...`) | 31 of 31 files identical; manifests equal apart from `generatedAt` (MEASURED) |
| SF album, real, 109 photographs | old against an earlier new script (`4e5a6d25...`) | 437 of 437 identical; manifests equal (MEASURED) |
| Stockholm album, real, 236 photographs | old against an earlier new script (`ecb4d84b...`) | 945 of 945 identical; manifests equal (MEASURED) |
| Spain album, every tenth photograph by file name (55 of 541) and the album's one SDR source (`DSC00861-654`), copied to scratch | old against the final script | 225 of 225 identical; manifests equal (MEASURED). But 55 of the 56 were "cached" in both arms, so this showed almost nothing (the review); round 2 redid it encoded |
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
  sources on the site predate the stamp and open. Round 2, after the review: ffmpeg's own reason is
  "iloc: extent_count > 1 is not implemented" (the Exif item is stored in two pieces), not the `iref`
  box round 1 argued. With this change a paired photograph's SDR sizes and download build; its HDR sizes
  still do not. A fix is either an ffmpeg that reads them or a libavif decode in
  `build_travel_assets.py`; neither is in this lane.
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
