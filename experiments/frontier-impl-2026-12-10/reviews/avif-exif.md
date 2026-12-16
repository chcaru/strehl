# Review: lane avif-exif (AVIF exports that ffmpeg can open)

Independent review of branch `impl/avif-exif`, head 8af1967c1 (code 690303a3c) on main 3627c269e. Brief:
[../briefs/avif-exif.md](../briefs/avif-exif.md). Lane record: [../avif-exif.md](../avif-exif.md). Review
branch `impl/review-avif`, worktree `C:\strehl-scratch\impl\wt\review-avif`, scratch
`C:\strehl-scratch\impl\review-avif\`. Scripts, results and pictures in [avif-exif/](avif-exif/). Labels:
MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. No timings were taken.

Every check below used the reviewer's own build, exports and parser. The lane's helpers (`avifcheck.py`,
`decode.py`, `desk.py`, `edge.py`, `readback.py`) were not run. Its kept exports were read only to try the
reviewer's parser before the reviewer's own exports existed.

## Verdict

**Fit to merge and to ship on by default.** No failing case was found in the change. The cure is one
call site, its framing cannot go wrong for any Exif block Strehl can write, the off value gives candidate
13's bytes, and only `iloc` (and the `meta` size that contains it) changes.

**The owner could build a newly exported photograph for the site with this change and the site's
scripts as they stand on main 7b211ee2** (MEASURED, section 5): an HDR and an SDR export from one desktop
batch of this build went through `build_photos.py` (all three SDR sizes and the original, for both) and
`build_travel_assets.py --hdr-only` (all three HDR sizes, tagged BT.2020, PQ, 10-bit 4:4:4). The same pair
from candidate 13, and from this build with `STREHL_AVIF_EXIF=off`, fails at the HDR file in ffmpeg.

One correction to the background: on main's site scripts only HDR sources go through ffmpeg. A candidate
13 SDR export built through Pillow alone (MEASURED). So the fault blocks the HDR photographs, not every
export.

## Builds and runs

- Release build of 8af1967c1 in the review worktree: `cargo build --locked --release -p strehl-ui --bin
  strehl-ui -p strehl-cli --bin strehl`, exit 0, "Compiling" seen for every Strehl crate including
  `strehl-edit`. `strehl-ui.exe` sha256 `ecfe0180...a815`, `strehl.exe` `a33f8645...ec57`. Copied to
  scratch `pkg\` as `Strehl.exe` and `strehl-cli.exe`.
- Candidate 13 is the packaged `C:\strehl-scratch\impl\integration\c13\package\`
  (`desktop-9a32c7ee14a2ed8f`).
- Input: a copy of the white scarab's master and edits from the site review's scratch run (read only;
  copied, not linked, into each desktop's scratch run folder).
- Command line (`cli.sh`): SDR in sRGB, Display P3 and Rec.2020; HDR in Rec.2020, Display P3 and sRGB;
  the gain map; JPEG, PNG and TIFF. Run with candidate 13, this build, this build with `off`, and this
  build with `STREHL_AVIF_EXIF=bogus`. The command line writes no words and no date.
- Desktop (`desk.py`): one headless batch per arm through `strehl-control.py export-ticked`, with scratch
  LOCALAPPDATA, catalog, presets, `studio.json` and dead-end capture settings. Ten presets: HDR, SDR,
  P3HDR, P3, R2020SDR (3000 px), WebSDR (1600 px, sharpened), WebHDR (1200 px, Lanczos, sharpened), Tiny
  (24 x 16 px, the smallest AVIF allowed), JPEG and PNG. Words at their limits: Artist 256 UTF-8 bytes,
  Copyright 512, a 2048-byte description with a newline, all with non-ASCII; three presets without words.
  Arms: candidate 13, this build, this build with `off`. All three batches wrote ten files and shut down
  cleanly (`results/desk-*-report.json`).

One false start, recorded for honesty: the first candidate 13 desktop got a catalog with
`photo_descriptions` in the wrong JSON shape. It said "Unreadable workspace is preserved" and refused to
shut down, so the reviewer stopped that process (its own, pid 97612) by id and deleted the folder. The
owner's capture receiver (pid 97672, installed copy) was seen and not touched.

## 1. The framing

**How the crate decides** (VERIFIED by reading `avif-serialize` 0.8.9 `src/lib.rs`, `exif_extents` and
`looks_like_heif_exif_item`). It reads the first 4 bytes as a big-endian offset and asks for `II*\0` or
`MM\0*` at 4 plus that offset. If found, the bytes are one extent; if not, it adds its own 4 zero bytes
as a second extent in front.

**Can a Strehl Exif block be misjudged?** No (ARGUED from the code, then shown on extremes).
`metadata::exif_block` writes `II`, 42 and offset 8 as constants before any field, whatever the words,
date or settings. So:

- On: the item is `00 00 00 00 49 49 2A 00 ...`; the crate finds the header at 4 for every input. It
  cannot be framed twice or left bare.
- Off: the raw block's first 4 bytes read as an offset of 0x49492A00 (1,229,531,648). The crate would
  take it as framed only if the block were longer than 1.15 GiB. Artist, Copyright and description are
  capped at 256, 512 and 2048 bytes by `ExportMetadata::validate`, so the block stays under 3 KB. Off is
  always two extents.
- The `debug_assert!(block.starts_with(b"II*\0"))` in `exif_item` is not in release builds. It cannot
  fire while `exif_block` keeps its constant header.

**Shown by parsing** (MEASURED). `heif.py` is the reviewer's own ISOBMFF/HEIF reader. It reads `iloc`
versions 0 to 2 with any field size, `iinf` with `infe` 2 and 3, `iref`, `iprp`/`ipma`, and walks the whole
TIFF block (IFD chain, every value). An Exif item passes only with offset 0, a TIFF header right after
it, no second header, every value inside the block and the block ending where its last value (and pad
byte) ends. It also checks that `iref` gives the Exif item a `cdsc` reference to the primary item and
that the extents cover the `mdat` payload exactly.

- All 6 new command-line AVIFs and all 8 new desktop AVIFs: one extent per item, the Exif item framed
  once, consistent (`results/cli-compare.txt`, `results/desk-new-show.jsonl`). Exif items of 38 bytes
  (stamp only), 70 (stamp and date) and 2334 (long words).
- Failing inputs (`badexif.py`, `results/badexif.txt`): the item framed twice, the bare block, offset 2,
  and one byte after the block each fail the parser (exit 1). Candidate 13's files fail "one extent per
  item" (exit 1 on `show`).

Readers on those broken items are worth knowing. Pillow refuses to open the image at all when the item
is framed twice or bare ("Invalid Exif payload"), and refuses offset 2. ffmpeg logs "invalid TIFF header
in EXIF data" but decodes. ExifTool shows nothing for the double header, with no warning, so a reader's
silence proves nothing here, as the brief said. The site opens every source with Pillow first, so a
framing slip would break the site build outright. The new files open in Pillow.

## 2. The off value

MEASURED (`results/cli-sha.txt`, `results/desk-off-sha.txt`):

- Command line: with `STREHL_AVIF_EXIF=off` all 10 files are byte-identical to candidate 13's (SHA-256).
  Without the switch the 6 plain AVIFs differ and the gain map, JPEG, PNG and TIFF are identical.
- Desktop: with `off` all 8 AVIFs equal candidate 13's once the old file takes the off file's export time
  (one 19-character DateTime string, unique in each file). JPEG and PNG decode to identical pixels and
  have the same sizes. Control: the default arm's AVIFs do not equal candidate 13's under the same date
  swap.
- `STREHL_AVIF_EXIF=bogus` prints "expected `one-extent` or `off`; using the default" and writes the
  default's bytes for all 10 files.

## 3. Only the container changed

MEASURED, `heif.py compare` on 6 command-line and 8 desktop pairs (desktop pairs after the date swap):

- `ftyp` identical; `meta` children in the same order; every `meta` child but `iloc` byte-identical
  (`hdlr`, `pitm`, `iinf`, `iref`, `iprp` with `ispe`, `av1C`, `colr`, `pixi`, `clli`).
- Every item's bytes identical (AV1 payload and Exif item), and the `mdat` payload identical.
- The 8 bytes are fully accounted for: `iloc` is 8 bytes shorter (one extent of a 4-byte offset and
  4-byte length), `meta` is 8 bytes shorter for that reason, the file is 8 bytes shorter, and every
  extent offset moves back 8. ExifTool shows the same as `MediaDataOffset` 331 to 323 (SDR) and 344 to 336
  (HDR).
- The reviewer's own rewrite of each candidate 13 file (merge adjacent extents, rewrite `iloc` as the
  crate does, move offsets back) equals the new file byte for byte, 14 of 14.
- Controls: candidate 13 against itself fails the "only `iloc` changed" verdict; candidate 13's sRGB
  against the new P3 fails on `iprp`, items and `mdat`; a desktop pair without the date swap fails.
- Decoded samples: libavif 1.4.0 (imagecodecs), every sample, and Pillow 12.2 with its libavif 1.4.1:
  identical, 14 of 14. Control: a copy of the new file with one AV1 byte flipped fails both.
- Colour tags and depth as read from the file: `colr` nclx, `pixi` (10, 10, 10) and `clli` identical.
- Exif fields by independent readers: ExifTool 13.58 (as a program) shows the same tags but
  `MediaDataOffset` and the export time; Pillow `getexif` shows the same fields but the time. Long
  non-ASCII words come out as the writer's ASCII forms (`?`, `(c)`, `um`), as before.

## 4. ffmpeg

MEASURED with ffmpeg 8.1.1 (`results/cli-decode.txt`, `results/desk-decode.txt`):

- All 14 new files open and decode (exit 0); all 14 candidate 13 files refuse ("Not yet implemented in
  FFmpeg, patches welcome").
- ffmpeg's `yuv444p10le` planes of each new file equal ffmpeg's decode of candidate 13's bare AV1 payload
  (as an OBU stream), 14 of 14. Its RGB differs from libavif's by at most 1 code of 1023. That is the two
  programs' YUV-to-RGB conversions; the share of samples that differ depends on how ffmpeg's 16-bit RGB is
  brought to 10 bits, so the lane's "0.4 to 2.1 %" is a property of its method, not of the files.
- `ffprobe` on every new file: `yuv444p10le`, full range, the right size, and the expected primaries,
  transfer and matrix (sRGB `bt709/iec61966-2-1/bt709`, P3 `smpte432`, Rec.2020 `bt2020/bt2020nc`, HDR
  `smpte2084`). Control: the SDR Rec.2020 file checked against the HDR expectation fails.

## 5. The real goal: the site's pipeline on a new pair

Site code: a detached worktree of the monorepo at 7b211ee2 (`C:\strehl-scratch\impl\wt\review-avif-site`).
`tools/photos/build_photos.py` and `build_travel_assets.py` were read first.

What keeps it local (VERIFIED by reading): neither script uploads or imports upload code; uploading is
`upload_r2.py`, which was not run. `build_photos.py` writes only `PHOTOS_STAGING_DIR` (set to scratch) and
the worktree's `app/src/data/photos.json`; `build_travel_assets.py` writes its `--output` (scratch) and the
same manifest. `site.py` asserts both paths are under `C:\strehl-scratch\` and removes every variable whose
name holds R2, AWS, CLOUDFLARE or RCLONE. `tools/.env` was not opened. Nothing was uploaded or published.

How it ran: `site.py` imports `build_photos.py` unmodified and replaces only its in-memory `ALBUMS` list
with one album holding the two files, then runs its `main()` for that album with `--force`. The owner's
album configuration is not read for paths or changed. Then `build_travel_assets.py ALBUM --hdr-only
--source <staging> --output <scratch>` runs unmodified as a program.

MEASURED (`results/site-*.json`):

| Pair | `build_photos.py` | `build_travel_assets.py --hdr-only` |
| --- | --- | --- |
| This build, HDR + SDR from one batch | ok: thumb, medium, large and the original for both; HDR flag right; date read from the Exif | exit 0: three HDR sizes (640, 1600, 3200), `yuv444p10le`, BT.2020, PQ |
| Candidate 13, same presets | fails at the HDR file: "ffmpeg tone-map failed ... Not yet implemented in FFmpeg" | not reached |
| This build with `off` | fails the same way | not reached |
| Candidate 13's SDR file alone | ok (Pillow only, no ffmpeg) | nothing to build |

The original copied into staging is byte-identical to the export. The SDR derivatives from candidate 13's
and this build's SDR files decode to identical pixels (they differ in bytes only by the export time,
which Pillow carries into them).

Not run: the travel album path without `--hdr-only` (sprite and travel metadata), the app build, and any
upload. The owner's own `macro` album entries were not used.

## 6. Other readers

- libavif and Pillow: section 3. Pillow also reads every candidate 13 file.
- Windows Imaging Component (Microsoft HEIF Decoder, as Photos and Explorer use): all 14 pairs open with
  identical decoded pixels old against new (`results/cli-wic.txt`, `results/desk-wic.txt`). Different
  pictures give different hashes; a non-image file is refused. WIC also opens the broken-Exif files, so it
  is not a framing check.
- Edge (headless, scratch profile, no network): the whole picture at 1200 px and the top-left 1000 x 700 at
  natural size. 8 of 8 desktop pairs and 6 of 6 command-line pairs identical, with one exception that was
  Edge's: in the first command-line run the candidate 13 P3 file's whole-picture shot differed (77 % of
  pixels). Repeated four times (old against new, old against old, new against new) all shots were the same
  hash as the first run's new shot (`results/cli-edge-p3-repeat.txt`). The lane saw the same once on its
  gain-map pair. Control: the new sRGB file against the new P3 file differs in both shots. Headless shots
  are an SDR rendering; HDR on an HDR display was not looked at.
- Strehl builds (MEASURED, `readback.py`, `pictures/readback-summary.png`): candidates 7, 10 and 13 each
  rendered their Export station offscreen over a copy of the catalog that recorded this build's 10
  exports, and each says "10 files · all still where they were written". This build over candidate 13's
  10 exports says the same. Control: with one record's SHA-256 planted wrong, candidate 13 says only "10
  files". No build decodes AVIF: the only AVIF crate in the lockfiles of candidates 7, 10, 13 and this
  branch is `avif-serialize` (VERIFIED). `gain-map-marks.rs` reads `ftyp` only, which is unchanged.

## 7. The new tests

- **On the old writer** (MEASURED, `results/test-old-writer.log`): the committed tests, with
  `crates/strehl-edit/src/avif.rs` put back to main's for the run. `avif-container` fails (exit 101):
  every plain AVIF kind, 14 of 14, reports "item 3 (Exif) in 2 extents", "the file is not the framed
  container" and the 8-byte size check; the gain-map kind is not listed. The planted-faults test fails at
  its first check that the export is one piece. That is the right reason. The file was restored and
  rebuilt ("Compiling strehl-edit" seen) before the runs below.
- The lane's `results/test-on-main.log` cites lines 287 and 300 of `avif-container.rs`; the committed file
  has 123 lines and fails at 82 and 95. The log is from an earlier layout of the same test. The failure is
  the same; the record should say so or carry the rerun.
- **Could the `iloc` reader be fooled?** (MEASURED, `plant.py`, the probe in `review-plant.rs.txt`, results
  in `results/plant-rust.txt`). From a candidate 13 file and a new file, planted forms with the same item
  bytes: `iloc` version 1, version 1 with a 4-byte extent index, version 0 with 8-byte offsets and
  lengths, version 2 (4-byte ids), a 4-byte base offset, and the new file's Exif cut into three extents.
  The lane's reader counted the true extents and read the right bytes in all 13 forms. With `infe`
  version 3 (4-byte item ids) it panics ("every located item is named"), so it fails loudly rather than
  being fooled. ffmpeg agreed with the plants: it refuses every two- and three-extent form, and also the
  one-extent form with an extent index.
- The tests' `rebuilt` check builds the expected file with the same crate, so it guards against change
  rather than proving the format; the independent proof is the parse above.
- `export-freeze.rs` strips the Exif item and re-wraps the payload before hashing, so it passes with or
  without this change and does not guard the container.
- `cargo test --locked -p strehl-edit`: exit 0, 243 passed, 4 ignored (the lane's 242 plus the reviewer's
  probe, since removed). `cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings`:
  exit 0 ("Checking strehl-edit"). `cargo fmt -p strehl-edit -- --check`: exit 0.

## 8. Anything else in the diff

- `avif.rs`: one call site; nothing else in the export changes (VERIFIED by reading). Only `strehl-edit`
  writes AVIF; the gain-map writer builds its own boxes and is unchanged.
- `finish-switches.rs`: one switch in the existing macro, read once per process; default on.
- `tests/common`: an `extents` field and a shared module, compiled into every test binary that uses
  `common`; no change to what the older tests check.
- `scripts/check-defaults.py`: run with main's script and with the branch's on the same tree, the only
  difference is `STREHL_AVIF_EXIF` moving from undeclared to "quality, reachable" (exit 1 both, as on main;
  `results/check-defaults-diff.txt`). The declaration's description of the off and bogus values matches
  what was measured in section 2.
- Cost (ARGUED): one allocation and copy of a block under 3 KB per AVIF export; nothing per pixel.

## The lane's claims

| Claim | Finding |
| --- | --- |
| The export hands `avif-serialize` 0.8.9 an Exif item already framed, kept whole in one extent | Stands (VERIFIED by reading, MEASURED by parsing) |
| `STREHL_AVIF_EXIF` on by default; `off` gives the old bytes | Stands (MEASURED, command line and desktop) |
| Against candidate 13 the AV1 payload, pixels, Exif block and every box but `iloc` are identical | Stands with a wording fix: `meta`'s size field also changes, by the same 8 bytes |
| The file is 8 bytes smaller | Stands; fully accounted for |
| ffmpeg opens every new file | Stands (14 of 14), with the right tags |
| The gain-map writer already wrote one extent | Stands (byte-identical across all arms) |
| No Strehl build decodes AVIF; they check size, SHA-256 and `ftyp` | Stands |
| ffmpeg RGB differs from libavif on 0.4 to 2.1 % of samples | Corrected: at most 1 code is shown; the share depends on the method |
| The test failed on main for the right reason | Stands, but the kept log is from an earlier layout of the test |
| (Background) no export since 2026-11-21 builds for the site | Corrected: only HDR exports fail on main's site scripts; SDR builds via Pillow |

## Failing cases found

None in the change. Failing inputs made and shown to fail: wrongly framed Exif items (four kinds),
two- and three-extent containers, a flipped AV1 byte, a wrong colour expectation, a planted export hash,
and the old and off containers in ffmpeg and the site build.

## What remains unshown

- An interactive desktop; a burnt-in scale bar export (needs a calibrated subject). The scale bar is a
  pixel stage and does not reach the Exif block (ARGUED by reading).
- Edge on an HDR display; newer ffmpeg or `avif-serialize` versions.
- The site's full travel path, the app build and anything past staging.
- The owner's existing exports were not touched or counted again. A container-only repair is possible
  (the reviewer's `heif.py merge` reproduces the new files exactly) but would change each file's SHA-256,
  so Strehl's history and the site's guard would no longer match; exporting again is the clean route.

## Kept and deleted

Kept for the record: this file and [avif-exif/](avif-exif/) (scripts, results, one picture). Scratch
deleted at the end, with the release and test `target`, the exports and the site worktree; see the
hand-back for the list.

## Addendum, 2026-12-15: end to end with the finished site script and candidate 14

Asked by the root: a new HDR and SDR pair built by the site branch `site/sdr-from-strehl-export` at
fe5e5c38 with this PC's own ffmpeg 8.1.1, following `tools/photos/README.md` on that branch. No new review
of either lane. Scripts and results in [avif-exif/e2e/](avif-exif/e2e/). MEASURED unless marked.

**Answer: yes.** A new photograph goes from Strehl's Export to finished site files with the README's
steps as written. Shown on two photographs exported by candidate 14 (`c14\package`,
`desktop-d8ec74bdbf584e08`; the package copy, not the installed one).

How it ran:

- Strehl: `e2e/desk.py`, headless candidate 14 with scratch LOCALAPPDATA, catalog, presets, cache and
  dead-end `--capture-settings`, driven only through `strehl-control.py` (launch `--open-run`,
  `export-ticked` once, shutdown accepted, process gone). Presets as README step 1: `HDR` (AVIF,
  Rec.2020, HDR, quality 100, full size, no sharpening, no scale bar) and `SDR` (AVIF, sRGB, SDR, quality
  100, the same size, sharpening and scale bar), both ticked, one batch. The control interface has no
  command to add a preset, so the two presets were written to the scratch presets file before launch.
  Photographs: two scratch rig renders (a wing close-up that fills the frame, `rig-night5`, and the green
  scarab on a black ground, `rig-day2`), copied into scratch; 9504 x 6336.
- Strehl's history: the site build reads `%LOCALAPPDATA%\Strehl\projects.json`. Headless Strehl refuses
  a catalog of that name ("Use a separate headless catalog, not the interactive desktop's
  projects.json"), so after the batch the scratch catalog was copied to `projects.json` beside it, and
  every build ran with `LOCALAPPDATA` set to that scratch state. The owner's history was never read.
- Site: a detached worktree at fe5e5c38 (`C:\strehl-scratch\impl\wt\e2e-site`). Step 3 was done in that
  worktree's copy of `build_photos.py`: two new curated albums, `e2e` and `e2e2`, one HDR file each
  (`results/albums-edit.diff`). The `macro` album was not used because it names the owner's files. Step
  4's two commands ran as written but for the album name (`e2e/site.sh`), with `PHOTOS_STAGING_DIR` in
  scratch, the default `--output` (the scratch worktree's ignored `.local-assets\photos`), ffmpeg from
  PATH, and every variable naming R2, AWS, CLOUDFLARE or RCLONE removed. Nothing was uploaded;
  `tools/.env` was not opened.

What the build did (`results/site-c14.log`, `site-c14b.log`):

- For each photograph it printed `uses run-result-SDR.avif, written by the same Strehl export as
  run-result-HDR.avif.` and `SDR sizes from Strehl's SDR export: <id>`; `build_travel_assets.py
  --hdr-only` printed `Built 3 HDR derivatives`. Both steps exited 0.
- The three SDR sizes exist (640 x 427, 1600 x 1067, 3200 x 2133). None has an Exif item and Pillow
  finds no Exif. Each is tagged sRGB (nclx primaries 1, transfer 13, matrix 6, full range; no ICC).
- Light, against the reviewer's own linear-light reduction (the SDR export decoded, taken to linear,
  area-averaged to each size; mean Rec.709 luminance, `e2e/measure.py`, `results/light-pillow.txt`):

| Photograph | thumb | medium | large |
| --- | --- | --- | --- |
| wing (`night5`), Pillow decode both sides | 1.003 | 1.002 | 1.003 |
| scarab (`scarab`), Pillow decode both sides | 1.004 | 1.004 | 1.004 |
| wing, export decoded by imagecodecs' libavif | 1.004 | 1.003 | 1.003 |
| scarab, export decoded by imagecodecs' libavif | 1.007 | 1.007 | 1.007 |

  Per channel the sizes sit within 1.7 % of the reduction with Pillow on both sides (red and blue a
  little lower, green a little higher). Two libavif front ends already disagree by up to 1.7 % per
  channel on the export itself, so the cause of that residue is not shown here.
- The ground: the scarab's two black corners are code 0 in the export and code 0 in all three sizes; its
  other two corners match the export to within one code. The wing fills the frame and has no ground.
- The three HDR sizes exist (640 x 426, 1600 x 1066, 3200 x 2134), and ffprobe reports `yuv444p10le`,
  full range, BT.2020, PQ, BT.2020 non-constant for each.
- The download `original.<hash>.avif` is a byte copy of the HDR export, for both photographs.
- The exports themselves: one extent per item and the Exif item framed once, for all four (`heif.py`).

The same photograph from candidate 13 (`c13\package`, same presets, one batch, `results/site-c13.log`):
`build_photos.py` printed one line naming the HDR file, "this PC's ffmpeg cannot open it (iloc:
extent_count > 1 is not implemented) ... Take it out of ALBUMS until it is exported again by a Strehl
build that writes one piece.", then `Stopped before writing anything: nothing was built or changed.`,
exit 1. The staging folder was not created and `git status` showed only the `ALBUMS` edit: the manifest
was untouched.

README step 5 as written (`results/diff-after-e2e*.txt`): the printed lines are as it says (`uses
...-SDR....avif, written by the same Strehl export as ...`, no `Stopped`, `Built ... HDR derivatives`).
`git diff app/src/data/photos.json` after the first build changed `generatedAt` and added the `e2e` album
only (65 lines in, 1 out); after the second, `e2e2` as well (129 in, 1 out). No other album changed. The
Madagascan flower beetle's removal is not seen because `macro` was not built. The local preview (section
2) was not run.

Where the README did not match what happened, or is now stale:

- The paragraph "HDR sizes for a new export need a Strehl build with the Exif fix ... is not yet
  installed" is stale now that candidate 14 is installed. The steps work with it as written.
- Step 1 ("in Strehl's Export, add a preset") was done by writing the scratch presets file, not through
  the preset form; the form was not exercised.
- The build prints a Pillow `DeprecationWarning` (`Image.getdata`, from `dominant_color`) among its lines.
  It is harmless, but the owner may read it as a problem when doing step 5.

Not shown: the owner's own `macro` album and history, the local preview, the app build, an HDR display,
and an upload. Scratch (`C:\strehl-scratch\impl\e2e-site\`) and the worktree `e2e-site` were removed
after the run.
