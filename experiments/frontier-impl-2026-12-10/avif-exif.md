# Lane avif-exif: AVIF exports that ffmpeg can open

Allocated as `frontier-impl-avif-exif-2026-12-14`. Brief: [briefs/avif-exif.md](briefs/avif-exif.md).
Worktree `C:\strehl-scratch\impl\wt\avif-exif`, branch `impl/avif-exif`, from main 3627c269e (candidate
13's code and the brief). Code commit 690303a3c. Scripts and results in [avif-exif/](avif-exif/). Labels:
MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. No timings were taken.

## In short

- **The cure.** `crates/strehl-edit/src/avif.rs`, `export_avif_job`, through a new `exif_item`: the Exif
  item is handed to `avif-serialize` already framed (4 zero bytes, then the TIFF block), so the crate stores
  it in one `iloc` extent. Before, it was handed the raw block and stored it in two.
- **Switch.** `STREHL_AVIF_EXIF`, on by default (a fault repair). `off` gives the bytes of candidate 13,
  shown byte for byte on real exports. Declared in `scripts/check-defaults.py` (quality, measured).
- **What changes in a file.** Only `iloc`: one extent fewer, so every plain AVIF export is 8 bytes smaller.
  The AV1 payload, the Exif item's bytes, every other box and the decoded pixels are identical to
  candidate 13's. ffmpeg 8.1.1 now opens the files (MEASURED, section 4).
- `Cargo.lock` is unchanged. The gain-map writer is unchanged; it always wrote one extent.

## 1. The fault, shown first

- **ffmpeg on a candidate 13 export** (MEASURED). `strehl-cli.exe develop` from the packaged candidate 13,
  on a scratch copy of the white scarab's master (the site-sdr review's run), into scratch. `ffmpeg -v
  verbose -i sdr-srgb.avif -frames:v 1 -f null -` fails: "iloc: extent_count > 1 is not implemented ...
  Error opening input: Not yet implemented in FFmpeg, patches welcome". The file's `iloc`: item 3 (Exif) in
  2 extents of 4 and 34 bytes, item 1 (av01) in 1. All 9 plain AVIF files candidate 13 wrote here (4 from
  the command line, 5 from the desktop) have the Exif item in 2 extents and fail the same way
  ([results/cli-decode.txt](avif-exif/results/cli-decode.txt),
  [results/desk-decode.txt](avif-exif/results/desk-decode.txt)). Its 2 gain-map files (one extent) open.
- **The test.** `crates/strehl-edit/tests/avif-container.rs` reads a written export's `iloc` through the
  tests' own reader (`tests/common`, which now also returns each item's extent count) and fails when any
  item has more than one extent. On main's writer it failed for all 14 plain AVIF kinds with "item 3 (Exif)
  in 2 extents" and passed the gain-map file (MEASURED, exit 101,
  [results/test-on-main.log](avif-exif/results/test-on-main.log)). For that run only, the line asserting
  the switch was taken out, since main has no switch.

## 2. The cure, found by reading

- **`avif-serialize` 0.8.9** (BSD-3-Clause), `src/lib.rs`: `set_exif` keeps its bytes; `make_boxes` gives
  the Exif item `exif_extents(exif_data)`. `exif_extents` returns one extent (the bytes as given) when
  `looks_like_heif_exif_item` is true, else two: the constant `EXIF_TIFF_OFFSET_ZERO` (four zero bytes),
  then the block. `looks_like_heif_exif_item` reads the first 4 bytes as a big-endian offset and asks for
  a TIFF header (`II*\0` or `MM\0*`) at 4 plus that offset. `src/boxes.rs`: `IlocBox::write` gives each
  extent 4 bytes of offset and 4 of length; `MdatBox::write` writes every extent's bytes back to back, in
  item order. So both forms put the same bytes in `mdat`, and the one-extent form's `iloc` is 8 bytes
  shorter (VERIFIED by reading). The crate's documentation says the same: "Already-framed AVIF/HEIF Exif
  item data is preserved." No newer version was read; this change leaves `Cargo.lock` alone.
- **The format's rule** for an Exif item in HEIF: a 4-byte big-endian offset to the TIFF header, then the
  Exif data. Strehl's `metadata::exif_block` always starts with `II*\0` (VERIFIED by reading), so 4 zero
  bytes in front give exactly one header, and the crate recognises the item as framed.
- **The reviewer's cure, checked.** The reviewer emulated it on copies (`one_extent.py`) by merging the two
  extents in `iloc`. The real writer gives exactly that: every new export equals the candidate 13 export of
  the same picture rewritten by this lane's own merge (`avifcheck.py`, `one_extent_rewrite`), byte for
  byte, on all 9 plain AVIF pairs (MEASURED, section 4).
- **Framed exactly once, proved by parsing.** `framed_once` (in `tests/common/avif-exif.rs` and in
  `avifcheck.py`) asks: offset 0; `II*\0` right after it; IFD0 at 8; one IFD of ASCII entries; no second
  IFD; the block ends where its last value (and pad byte) ends. Every new export passes. Failing inputs
  (MEASURED, in the Rust test and in [results/controls.txt](avif-exif/results/controls.txt)): the item
  framed twice, the raw block with no header, a byte after the block, and (Rust only) a non-zero offset
  all fail. Handed to the crate framed twice, an item is not recognised as framed and gets a third header
  in two extents; the test checks that both checks fail on that file.

## 3. Every writer

Found by searching the crates for `avif_serialize`, `Aviffy`, `set_exif` and every AVIF write (VERIFIED
by reading): only `strehl-edit` writes AVIF.

| Writer | Reached from | Change | Checked how |
| --- | --- | --- | --- |
| `avif.rs` `export_avif_job` (via `avif-serialize`) | every plain AVIF export: SDR and HDR; sRGB, Display P3, Rec.2020; full size and resized (the Web sizes), with or without sharpening; words on or off. Desktop presets, Export again, the agent's export, `strehl develop` | yes | Rust test on 14 kinds; real exports from the command line (4) and the desktop (5) |
| `avif-gainmap.rs` `write_file` (its own boxes) | the one-file gain map behind `STREHL_GAIN_MAP` | none needed: one extent per item already, Exif framed once (`0u32`, then the block) | Rust test (`gain-map` kind) on main and new; real exports from both builds identical but for the date |

Artist and Copyright from presets ride in the same Exif block (`exif_block`), as do the stamp (Software
"Strehl", always) and the date. Words on and off were both exported. The scale bar is a pixel stage before
the encoder and does not reach the container; it was not exported (it needs a calibrated subject). The
command line's `develop` writes no date and no words.

## 4. Only the container changed (item 5)

Exports: candidate 13's packaged `Strehl.exe` (`desktop-9a32c7ee14a2ed8f`) and `strehl-cli.exe`, against
this branch's release build (`cargo build --locked --release -p strehl-ui --bin strehl-ui -p strehl-cli
--bin strehl`, exit 0, "Compiling" seen for every Strehl crate; `strehl-ui.exe` sha256 5c50f567...,
`strehl.exe` 239e87ab...). The same scratch master and recipe for both builds.

- Desktop (`desk.py`): one batch per build from a headless instance driven by `strehl-control.py
  export-ticked`; scratch LOCALAPPDATA, catalog, presets, capture settings, and a `studio.json` with an
  Artist and a Copyright; `STREHL_GAIN_MAP=on`. Nine presets ticked: HDR (Rec.2020, q100, words on), SDR
  (sRGB, q100, words off), P3 (words on), WebSDR (2560 px, sharpened, words on), WebHDR (2048 px, words
  off), GM (gain map), JPEG, TIFF, PNG.
- Command line (`cli.sh`): SDR sRGB and P3, HDR Rec.2020 and P3, gain map, JPEG, PNG, TIFF. No date, no
  words.
- The desktop stamps the time of the export, so desktop pairs are compared after the old file takes the
  new file's time: 19 bytes in the AVIF Exif item (`avifcheck.py --date`); in JPEG, TIFF and PNG every time
  string in the forms Strehl writes, with PNG chunk CRCs recomputed (`nonavif.py`).

Each check, new against candidate 13 (MEASURED unless marked):

| Check | Result | Failing input shown first |
| --- | --- | --- |
| AV1 payloads byte-identical | all 9 plain AVIF pairs | a copy with one AV1 byte flipped: "av1 payloads equal: false" |
| Decoded pixels identical, every sample | libavif 1.4.0 (imagecodecs): all 9; Pillow's own libavif 1.4.1: all 9 | the payload check is the stronger one; see also the YUV control below |
| Exif block byte-identical as parsed from the file | all 9 (desktop: after the time) | one Exif byte changed: "exif equal: false"; a desktop pair without the time mask fails |
| Independent readers show the same fields | ExifTool 13.58 (the program): Software, ModifyDate, Artist, Copyright and size the same, only the time differs ([results/exiftool.txt](avif-exif/results/exiftool.txt)); Pillow `getexif`: the same fields | ExifTool on a planted broken item: not run (UNVERIFIED) |
| Colour tags, bit depth, size, every other box | `ftyp` and every `meta` child but `iloc` (`hdlr`, `pitm`, `iinf`, `iref`, `iprp` with `colr`, `pixi`, `ispe`, `av1C`, `clli`) byte-identical; `iloc`: the same items in the same order, one extent each; `mdat` payload identical | old against old: "one extent per item: false" |
| The whole file | new equals the candidate 13 file with its Exif item merged into one extent, byte for byte, all 9 | old against old, and the flipped and changed copies: false |
| File size | 8 bytes smaller, every plain AVIF; the gain map unchanged | |
| ffmpeg 8.1.1 opens the new file | all 9 open (exit 0); all 9 candidate 13 files refuse | candidate 13's files are the failing input |
| ffmpeg decodes to the pixels libavif gives | ffmpeg's YUV planes of each new file equal its YUV of the bare AV1 payload (raw OBU stream), all 9 and both gain maps. In RGB, ffmpeg's YUV-to-RGB conversion differs from libavif's by at most 1 code of 1023 on 0.4 to 2.1 % of samples; that comes from the conversion, not the container (DERIVED: the YUV is identical without it) | the YUV of the sRGB file against the P3 payload: not equal |
| Edge shows the new file as the old | headless Edge, network closed, scratch profile (`edge.py`): the whole picture at 1400 px and the top-left 1200 x 800 at natural size; screenshots pixel-identical for SDR, HDR, P3, WebSDR and WebHDR (10 of 10) | a copy of the new file cut to half: a different screenshot |
| JPEG, TIFF and PNG byte-identical | command line: byte-identical (sha256); desktop: identical but for the export time | a JPEG copy with one byte flipped: not identical (exit 1) |

An Edge note (MEASURED): in the first run the gain-map pair's corner shots differed by 1 code on 82 % of
pixels. The two gain-map files are the same bytes except the time; this lane does not touch that writer.
On a repeat, old against old, new against new and old against new were all equal, with the same hash as
the first run's new shot ([results/edge-gm-repeat.txt](avif-exif/results/edge-gm-repeat.txt)). So Edge's
gain-map rendering varied once between runs; the files did not.

**Off is today's bytes** (MEASURED, [results/cli-off-same.txt](avif-exif/results/cli-off-same.txt),
[results/desk-off.txt](avif-exif/results/desk-off.txt)). With `STREHL_AVIF_EXIF=off` the command line's 8
files are byte-identical to candidate 13's (sha256), and the desktop's 9 are identical but for the export
time. The same build without the switch writes the one-extent files above. Control: the default build's
file against candidate 13's is not identical (exit 1). Inside the crate, `tests/avif-exif-off.rs` sets
`off` in its own process and checks, for all 14 kinds, two extents and the raw block's container.

## 5. What reads these files back (item 6)

Every place found (VERIFIED by reading, on this branch and at candidates 7 `ad23627cc`, 10 `d3ac2903f` and
13 `4b25d1d6e`): no candidate links an AVIF decoder (`image` with `png`, `jpeg` and `tiff` only; no AVIF
parser in `Cargo.lock`). Strehl reads an AVIF export only as bytes:

- the export history, `photo-history.rs` `verify_export`: the file's size and SHA-256 against the record
  written with it (all three candidates);
- `gain-map-marks.rs` `is_gain_map_file` (candidate 13 and this branch): the first 64 bytes, for the
  `tmap` brand in `ftyp`, which this change does not touch;
- library tiles and the subject page skip AVIF files (no decoder) and show the version instead;
- the gain-map test that its base is the SDR export's coding
  (`the_base_is_the_plain_sdr_avif_exports_coding`) searches `mdat` for the payload; it passes.

The site branch `site/sdr-from-strehl-export` (4488f3ca, read with `git show`) opens a Strehl AVIF with
Pillow (libavif) and matches it to Strehl's history by size and SHA-256; its HDR sizes go through ffmpeg,
which now opens the file. Pillow reads both forms (section 4).

On the real desktops (MEASURED, `readback.py`, [results/readback.json](avif-exif/results/readback.json),
[pictures/readback-summaries.png](avif-exif/pictures/readback-summaries.png)): candidates 7, 10 and 13, each
rendering its Export station offscreen (`strehl-control.py screenshot --export`) over a copy of the catalog
that recorded the new build's 9 exports, read "9 files · all still where they were written". That line shows
only when every row's check reads unchanged (`export-station.rs`). The new build over candidate 13's 9
exports reads the same. Control: with one record's hash planted wrong, candidate 13 shows only "9 files"
([pictures/readback-control.png](avif-exif/pictures/readback-control.png)).

## 6. Cost (item 7)

ARGUED from the code: per AVIF export, one allocation and copy of the Exif block (66 to 134 bytes here)
with 4 bytes in front, and 8 fewer bytes of `iloc`. Nothing per pixel and nothing in the encoder. No wall
time was taken, not even a rough one.

## 7. The owner's existing exports (item 8)

Not touched and not read. To make an old export readable by ffmpeg, export it again from a build with this
change. A container-only repair without a re-encode is possible: the two extents sit next to each other, so
merging them in `iloc` and moving the later offsets back 8 bytes is enough. On 9 pairs that rewrite gave
exactly the new build's file (section 4). It changes the file's SHA-256, though, so Strehl's export history
would then mark the file "changed since it was written", and the site's guard would no longer find its
record. That tool was not built.

## Tests and checks

- `cargo test --locked -p strehl-edit`: exit 0, 242 passed, 4 ignored, over all its test binaries
  ("Compiling" seen). Re-run of `avif-container` (2 passed) and `avif-exif-off` (1 passed) at 690303a3c:
  exit 0.
- `cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings`: exit 0 ("Checking
  strehl-edit" seen), after one fix (a doc line that read as a quote).
- `cargo fmt -p strehl-edit -- --check`: exit 0.
- `python scripts/check-defaults.py`: exit 1, as on main (exit 1, the same 37 undeclared switches, none of
  them this lane's); `STREHL_AVIF_EXIF` counted under quality, reachable by default
  ([results/check-defaults.log](avif-exif/results/check-defaults.log)).

## New names

- Switch `STREHL_AVIF_EXIF` (`strehl_edit::finish_switches::AVIF_EXIF`, `avif_exif_one_extent()`): unset,
  empty, `one-extent` or `on` is on; `off` is off; anything else is reported once and read as on. It is
  read once per process. The desktop exports in its own process, so a desktop started with it set obeys
  it; renders it starts strip `STREHL_*`, but renders write no AVIF.
- `tests/common`: `Avif::extents` (each item's extent count); module `avif_exif` with `kinds`, `write`,
  `framed_once`, `one_piece` and `rebuilt`.

## Not done

- No newer `avif-serialize` was read, and no newer ffmpeg was tried.
- ExifTool on a planted broken item; a scale-bar export; an interactive desktop (all runs were headless).
- The owner's exports were not counted again (the review counted 22 of 22 failing).
