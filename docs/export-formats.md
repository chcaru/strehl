# Image export

Export settings are independent of the photograph's development recipe. The
default is AVIF, HDR, Rec.2020, quality 100. HDR requires the retained scene-linear
master; an imported SDR photograph can be exported as SDR but cannot acquire
missing highlight detail by changing a file tag.

The initial destination is beside the photograph's TIFF. A chosen alternate
folder is remembered for that photograph. Projects retains each successful
export, its format/color/encoding settings, and the exact named edit version
behind it. A preparation or encoding failure is shown in Export and does not
create a successful delivery record.

| Format | Stored samples | Delivery | Color description |
| --- | --- | --- | --- |
| AVIF | 10-bit, 4:4:4, full range | PQ HDR or SDR | Matching AV1 sequence header and AVIF `nclx` |
| TIFF | 16-bit RGB | SDR | Embedded ICC matrix/TRC profile |
| PNG | 16-bit RGB | SDR | Embedded ICC matrix/TRC profile |
| JPEG | 8-bit RGB | SDR | Embedded ICC profile; lossy |

All four formats offer sRGB/BT.709, Display P3 (D65), and Rec.2020 primaries.
HDR export converts developed linear BT.709 into the selected RGB primaries,
applies the recipe's reference-white and peak luminance, and encodes ST 2084 PQ.
The selected primaries therefore change the pixel values as well as the tags.
P3 and sRGB use a signaled BT.709 YCbCr transport matrix; Rec.2020 uses BT.2020
nonconstant luminance. P3 PQ is not the SDR Display P3 transfer curve.

SDR export preserves the existing SDR preview appearance and converts those
display colors into the chosen output space using the sRGB transfer curve.
A wider output container does not create colors missing from that SDR rendering.
Strehl recognizes its own generated wide-gamut TIFF profiles when reopening them
and converts their samples back into the linear working space. Arbitrary foreign
ICC profiles remain unsupported and are refused rather than silently relabeled.

AVIF quality 100 selects rav1e's lowest supported lossy quantizer, 1. It does
**not** mean lossless RGB storage. Encoder speed is a separate effort tradeoff
and can change both coding error and file size. The default speed remains 6;
faster settings are not presented as quality-neutral. These semantics follow
[rav1e's encoder configuration](https://docs.rs/rav1e/0.8.1/rav1e/struct.EncoderConfig.html).
The color signaling follows the
[AV1 specification](https://aomediacodec.github.io/av1-spec/#color-config-semantics)
and [AVIF specification](https://aomediacodec.github.io/av1-avif/latest-approved.html).

rav1e encodes a still picture in parallel only across AV1 tiles. Strehl asks
for one tile per 512 x 512 pixels, at most 256, and gives the encoder every
core. The tile count depends only on the image size, so an export encodes to
the same bytes on any machine. Builds for x86-64 include rav1e's SIMD kernels
(NASM; see [the build guide](desktop-build.md)); they do not change the output.
On a 60 MP HDR master at quality 100, effort 10 takes about 2.8 minutes
(12.2 before 2026-12-05), and effort 8 takes about 52 s for a file within
0.4 % of effort 10's at equal PSNR
([measurements](../experiments/avif-encoder-2026-12-05/README.md)). A
true-lossless AVIF would need another encoder;
[the libaom proposal](proposals/2026-12-avif-libaom-backend.md) records how.

An AVIF export stores its Exif item in one piece. Exports made before 2026-12-14 stored it
in two, which ffmpeg 8.1.1 refuses to open ("iloc: extent_count > 1 is not implemented");
export such a photograph again to get a file it opens. The pixels, the AV1 data and the Exif
bytes are the same either way, and the file is 8 bytes smaller. `STREHL_AVIF_EXIF=off`
writes the old layout (VERIFIED by an independent review;
[record](../experiments/frontier-impl-2026-12-10/avif-exif.md)).

An HDR AVIF preset can be marked **Both in one file** in the Export station's Range row: an
SDR picture equal to the SDR export, with an ISO 21496-1 gain map that an HDR viewer applies
to show the HDR rendition. One such file takes 1.6 to 1.8 times as long as one SDR export
(MEASURED). It takes 12 to 25 % less time than the SDR and HDR exports written one after the
other (DERIVED from separate runs). At full size it peaks 1.53 to 1.99 GB higher in memory
than either plain export (MEASURED). It is 1.2 to 1.7 times the size of the HDR file. Its
deepest shadows (under 1 nit) decode coarser than the HDR export's (MEASURED with libavif,
not on a screen) ([record](../experiments/frontier-impl-2026-12-10/d6-gainmap.md),
[timings](../experiments/frontier-impl-2026-12-10/d6-gainmap-timing.md)). The owner looked
once at the check page and said it looked good; a second look on a real HDR screen is owed.
The choice is on by default since 2026-12-16; a preset that does not choose it writes the
same file as before. `STREHL_GAIN_MAP=off` restores the build before: the choice is not shown, a marked
preset writes its HDR file and says so, and the marks are kept for a build that offers it
([record](../experiments/frontier-impl-2026-12-10/gain-map-on.md)).

Exports publish a complete, synced file under a new name. They never overwrite
an existing destination, including one created by another process during
encoding. Cancellation is checked during pixel preparation and before
publication; a running codec call finishes before its cancelled result is
discarded. PNG/JPEG/AVIF encoding runs in the export worker, not the UI thread.

CLI examples:

```text
strehl develop master.tiff --out photograph.avif --hdr --color-space rec2020 --quality 100
strehl develop master.tiff --out photograph-p3.avif --hdr --color-space display-p3
strehl develop result.tiff --out photograph.png --color-space srgb
strehl develop result.tiff --out photograph-p3.jpg --color-space display-p3 --quality 100
```

The command line can make the desktop's finished files (hunt log Q53). `--export-presets` with
`--preset NAME` takes the settings of one image preset from a copy of the desktop's
`export-presets.json` (resize, output sharpening, codec, colour space), and the preset's text
switches decide whether `--artist`, `--copyright` and `--description` are written, as in the
desktop's batch. `--date-time YYYY-MM-DDTHH:MM:SS` writes the file's date; without it no date is
written, where the desktop writes the time of its export. `--seed-ground-key` seeds the ground key as
Develop does when it opens a photograph (`--ground-largest-only` for the "ground pockets" switch
off), and `--side-files` reads the dust dots' and Relief's files beside `--recipe`. When such a file
exists and neither `--side-files` nor `--without-side-files` is given, the command stops instead of
leaving it out without a word (`--relief` counts as a choice about Relief's file). `--long-edge`,
`--resize-filter` and `--sharpen-amount`, `--sharpen-radius`, `--sharpen-threshold` set or replace
those steps with or without a preset. Without any of these options the command writes the bytes it
wrote before them, for a recipe with no side file beside it.

```text
strehl develop master.tiff --recipe result.strehl-edits.json --seed-ground-key --side-files \
  --export-presets export-presets.json --preset Web --artist "Name" --copyright "(c) 2026 Name" \
  --date-time 2026-12-20T10:37:25 --utc-offset-minutes -480 --out picture-Web.avif
```

Not followed from the desktop (also listed at the end of `strehl develop --help`): the one-file
gain-map marks (`export-presets.gain-map.json`) are not read, so a preset gives its plain file, and a
`gain_map` field written into the presets file is ignored, as the desktop ignores it; a coverage mask
beside the photograph is ignored (the desktop refuses AVIF and writes alpha into PNG and TIFF); without
an edits file the command uses the default recipe where the desktop uses the master's baked one, and
pending depth repairs are not baked; the zone of `--date-time` defaults to UTC, which PNG, TIFF and JPEG
carry in XMP `CreateDate` where the desktop writes its local zone (AVIF carries no zone).

## Verification and limits

**VERIFIED, October 21, 2026:** the editing crate's 52 tests cover format
validation, color conversion, profile round trips, cancellation and atomic
publication alongside development controls. An independent review decoded the
exports using FFmpeg and tifffile, with target matrices derived independently
from primary chromaticities. It re-chose the input patches and reference
luminance (110-nit white, 600-nit peak), including negative, colored and
above-white samples. Incorrect reference white and omitted wide-gamut
conversion were explicit failing alternatives. AV1 elementary-stream color
signaling was inspected separately from the AVIF container: both describe the
same primaries, PQ transfer, matrix, full range and 10-bit 4:4:4 samples.

The independent flat-patch check passed its three-code bound with less than
0.5 code of native YUV error. This establishes color/encoding behavior on that
fixture, not photographic losslessness or a universal error bound. An earlier
author check on a different, textured fixture **failed** its proposed 15-nit
maximum RGB-error bound (21.9 nits observed). Its subsequent inspection reported
up to two native YUV codes of error; inverse PQ and YUV mixing amplify bright
RGB errors. The failed bound was not reclassified as passed. Speed 6, 8 and 10
also changed decoded error and file size, supporting the exposed effort
tradeoff rather than a claim of quality-neutral maximum speed.
LittleCMS was also used for an author inspection of the SDR ICC outputs; that
inspection is separate from the independent color gate above.

Commands run for the local review:

```powershell
cargo test --locked -p strehl-edit
$env:CARGO_BUILD_JOBS = '4'
$env:CARGO_TARGET_DIR = 'target/progressive-photo'
cargo build --release -p strehl-edit --example export-review --example adaptive-review --offline
& 'target/progressive-photo/release/examples/export-review.exe' 'outputs/export-review/fixture-v1'
python outputs/export-review/check-decodes.py outputs/export-review/fixture-v1
python outputs/export-review/check-decodes.py outputs/export-review/fixture-v1 --inspect
python outputs/export-review/independent-color-review.py
```

The Python review tools and generated images/receipts are local investigation
artifacts under ignored `outputs/`; the Rust fixture generator and regression
tests are included in the repository. These checks do not calibrate a physical
HDR display or establish a subjective image-quality advantage.
