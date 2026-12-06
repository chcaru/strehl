# AVIF encoder speed — investigation (2026-12-05)

Status: option 1 implemented (2026-12-05, see
[Implementation](#implementation-option-1)); option 2 documented as
[a proposal](../../docs/proposals/2026-12-avif-libaom-backend.md).

## Question

The owner's HDR export preset (Rec.2020 PQ, quality 100, effort 10 = rav1e
speed 0, full resolution, 10-bit 4:4:4) takes about 12 minutes. Is the time
inherent to using an off-the-shelf encoder, and would a purpose-built AVIF
encoder be the fix?

## Short answer

No. The 12 minutes come from **how rav1e is configured**, not from rav1e
being an off-the-shelf component. Another off-the-shelf encoder, libaom
3.13, encodes the same frame **bit-exactly lossless in 1.4 s**. A
purpose-built encoder would have to beat that.

Causes, in order of size (MEASURED, table below):

1. **Effort 10 buys almost nothing at quality 100.** rav1e speed 2 is 4x
   faster than speed 0 for a 0.4 % larger file at equal PSNR (73.20 vs
   73.16 dB).
2. **Half the machine idles.** `avif.rs` caps threads at 16 and uses one tile
   per thread. rav1e parallelises a still image only across tiles, and on a
   subject over a black ground the tiles carry very unequal work. With 64
   tiles and 32 threads, speed 0 drops from 557 s to 225 s (output +0.06 %);
   with 256 tiles, to 164 s (+0.3 %).
3. **rav1e's SIMD is compiled out.** `strehl-edit` sets
   `default-features = false, features = ["threading"]`, which drops rav1e's
   `asm` feature (NASM-built x86 kernels). Enabling it is byte-identical and
   1.3x faster (726 → 557 s at 16 tiles; 264 → 206 s at 64 tiles on the
   round-1 frame).

## Setup

- Input: the AV1 payload of `D:\edited\macro\insects\glitter-weevil-result-HDR (3).avif`
  (9504x6336, 10-bit 4:4:4, PQ, full range), extracted with `avif-extract.py`
  and decoded with dav1d (ffmpeg 8.1.1) to raw yuv444p10le.
  - Round 1 used that frame directly. It is itself a quantizer-1 decode, which
    flatters re-encoding at quantizer 1.
  - Rounds 2 and 3 use `src2`: the same frame cropped at offset (3, 5) to
    9496x6328, so the earlier transform grid no longer lines up.
- rav1e 0.8.1 through `crates/strehl-edit/examples/avif-encode-bench.rs`,
  which mirrors `export_avif_job`'s encoder configuration exactly. Builds:
  `rav1e-noasm` (as shipped) and `rav1e-asm` (`features = ["threading", "asm"]`,
  NASM 3.02). Release profile.
- libaom 3.13.3 through ffmpeg 8.1.1: `-usage allintra -row-mt 1 -tiles 4x4
  -threads 32 -still-picture 1`. libaom wall times include ffmpeg reading the
  360 MB raw input, so they are upper bounds.
- Quality: `psnr.py`, PSNR per plane against the reference (peak 1023), max
  absolute error, and the fraction of samples changed, on dav1d's native
  output.
- Host: Ryzen 9 9950X3D (16 cores / 32 threads), 61.5 GB. CPU load sampled
  before each arm: 0–9 %, one arm 21 %. Each configuration was run once.
- Runner: `run-arm.sh`; arms: `queue-1.sh` … `queue-4.sh`; raw rows in
  `results.tsv`. The first row's PSNR and the round-2 `r2-aom-*` rows are
  invalid (see Traps).

## Results (src2, rounds 2–3)

| Encoder, settings | Wall s | Bytes | PSNR all dB | Max err |
| --- | ---: | ---: | ---: | ---: |
| rav1e speed 0, q1, 16 tiles / 16 threads (shipped, asm build*) | 556.6 | 34,350,893 | 73.16 | 3 |
| rav1e speed 0, q1, 64 / 32 | 225.3 | 34,369,138 | 73.16 | 6 |
| rav1e speed 0, q1, 256 / 32 | 164.4 | 34,446,051 | 73.15 | 6 |
| rav1e speed 2, q1, 64 / 32 | 57.0 | 34,497,268 | 73.20 | 3 |
| rav1e speed 2, q1, 256 / 32 | 48.7 | 34,573,730 | 73.19 | 6 |
| rav1e speed 4, q1, 64 / 32 | 38.5 | 34,799,752 | 71.42 | 7 |
| rav1e speed 6, q1, 64 / 32 | 13.8 | 34,568,794 | 71.04 | 10 |
| rav1e speed 4, q4, 64 / 32 | 36.7 | 28,807,890 | 68.15 | 13 |
| rav1e speed 4, q8, 64 / 32 | 26.6 | 22,263,002 | 64.42 | 19 |
| libaom lossless, cpu-used 6 | 1.4 | 39,073,000 | exact | 0 |
| libaom lossless, cpu-used 0 | 34.0 | 38,128,587 | exact | 0 |
| libaom crf 1 (qindex 4), cpu-used 6 | 1.3 | 28,619,682 | 68.74 | 10 |
| libaom crf 1, cpu-used 0, delta-q/AQ off | 43.1 | 28,637,539 | 68.89 | 6 |
| libaom crf 2, cpu-used 4, delta-q/AQ off | 4.9 | 22,159,978 | 65.10 | 11 |
| libaom crf 4, cpu-used 4, delta-q/AQ off | 6.1 | 14,069,334 | 59.74 | 19 |

\* Round 1 showed the asm and no-asm builds write byte-identical files
(34,323,119 bytes at 16 tiles; 34,337,199 at 64), so the shipped no-asm
build's output equals this row; its time on the round-1 frame was 726.1 s
(12.1 min), matching the owner's report.

Round 1 (original frame) times: no-asm speed 0, 16/16: 726.1 s; asm 16/16:
555.9 s; asm 32/32: 299.4 s; asm 64/32: 206.1 s; no-asm 64/32: 263.9 s.
Core utilisation of the shipped configuration, sampled over its first 80 s:
10.8–13.1 cores busy of 32.

## Readings

- **DERIVED.** At equal size libaom leads rav1e speed 4 by about 0.6–0.7 dB
  (28.6 MB: 68.74 vs 68.15; 22.2 MB: 65.10 vs 64.42) at 7–28x less time.
  rav1e speed 0/2 at lower quantizers was not measured, so the comparison
  against rav1e's best effort is open below quantizer 1.
- **ARGUED.** libaom's public quantizer scale starts at qindex 4 (crf 1)
  above lossless, so it cannot reproduce rav1e's quantizer 1 (34.4 MB,
  73.2 dB). It does offer what quantizer 1 approximates: true lossless,
  14 % larger at cpu-used 6, 11 % at cpu-used 0.
- **ARGUED.** A custom AV1 encoder would compete with libaom, not with this
  rav1e configuration. Matching libaom's rate–distortion search and SIMD
  would be a multi-year project, and on these numbers it would not save
  meaningful time.
- **UNVERIFIED.** One frame, one subject, PSNR only. At these error levels
  (RMS well under one 10-bit code) perceptual metrics saturate. Not
  measured: the effect of 32 encoder threads on desktop responsiveness, and
  memory use.

## Options

1. **Configuration only (rav1e).** Tiles from image area (e.g. 64–256),
   threads = all cores, `asm` on. Effort 10: 12.1 min → about 2.7 min, file
   +0.3 %. Effort 8 at the same quality: under 1 min. Costs NASM as a build
   prerequisite on x86-64 (docs, CI, release workflow).
2. **libaom backend.** True lossless for the HDR master in about 1.5 s
   (+11–14 % size). For lossy, better rate–distortion at a fraction of the
   time. Costs a C dependency built with CMake + NASM.
   License: BSD-2-Clause plus the AOM patent license, which fits MIT OR
   Apache-2.0 distribution. It is not on the AGENTS prohibited list.
3. **Custom encoder.** Not recommended (above).

Any shipped change also needs the export time model in
`crates/strehl-ui/src/export-station.rs` (`AVIF_SECONDS_PER_MP`,
`AVIF_EFFORT_TIME`) re-measured, plus rule-51 before/after timings through
the real export path.

## Implementation (option 1)

The owner chose option 1 and asked for option 2 to be documented.

- `crates/strehl-edit/src/avif.rs`: rav1e gets every core
  (`available_parallelism`, previously capped at 16), and `avif_tiles`
  requests one tile per 512 x 512 pixels, at most 256. rav1e rounds the
  request up to a power-of-two grid, so a 60 MP master asks for 230 and gets
  16 x 16. The count depends only on the image. Before, it was the host's
  capped thread count, so output bytes could differ between machines.
- `crates/strehl-edit/Cargo.toml`: rav1e `asm` on. NASM became a build
  prerequisite on x86-64: `docs/desktop-build.md`, the release kit's
  instructions (`scripts/release-package.py`), and CI and release workflows
  (Chocolatey, apt, Homebrew on X64 runners). `scripts/rebuild-desktop.ps1`
  finds a winget or installer NASM when none is on PATH.
- `crates/strehl-ui/src/export-station.rs`: time model re-measured (below).
  The effort factor now has a quality-85 row and a quality-100 row,
  interpolated by quality. Effort 10 costs 7x effort 4 at quality 85 and 11x
  at quality 100, and one factor missed one or the other by 27 %.
  `fit-time-model.py` fits it; every measured point is within 15 %,
  held-out points included.

### Before and after through the export path (MEASURED)

`crates/strehl-edit/examples/export-timing.rs` loads the master once and
times `export_image` (development and encoding), the path the desktop
uses. Input: `C:\Users\chris\Pictures\Strehl\strehl-1796502948836-8236-1\master.tiff`
(9504 x 6336) with its own `result.strehl-edits.json`. Release builds of
`c3f7989fe` (before) and this change (after). Host idle: load 1 % before
the after-grid, 2 % after it. Each point was run once. Raw output:
`timing-before.txt`, `timing-after.txt`.

| Export | Before | After | Bytes before → after |
| --- | ---: | ---: | --- |
| HDR, quality 100, effort 10 (owner's preset) | 729.13 s | 166.80 s | 34,478,317 → 34,562,790 (+0.25 %) |
| HDR, quality 100, effort 4 (default effort) | 43.51 s | 14.95 s | 34,656,539 → 34,734,836 (+0.23 %) |

The before file is within 92 bytes of the owner's own export of this
version (34,478,409; the difference is the artist and copyright Exif).

- **Output pixels.** The asm build is byte-identical (round 1, and the
  `export-freeze` test passes unchanged). The tile change alters the bitstream:
  +0.25 % bytes. On the bench at quantizer 1, PSNR moved −0.01 dB (73.16 →
  73.15).
- **Not measured.** Desktop interaction smoothness while an export runs on
  every core. Exports already developed on the global Rayon pool. Before
  this change the encoder alone used up to 16 threads.

Checks (all on the after build, NASM via `NASM=`):
`cargo test --locked -p strehl-edit` (all pass, including `export-freeze`),
`cargo test --locked -p strehl-ui` (1635 pass, 57 ignored),
`cargo clippy --locked -p strehl-edit -p strehl-ui --all-targets --no-deps -- -D warnings`,
`cargo fmt -- --check`. `python scripts/test-release-package.py` has one
failure, `test_application_source_keeps_declared_workspace_targets`
(missing staged `experiments/desktop-studio-2-impl/p7-export-freeze.rs`).
It fails identically on clean `c3f7989fe`, so it predates this change.

## Traps hit

- **ffmpeg 8.1 converts untagged raw input.** When the output carries
  BT.2020 tags and the raw input is untagged, ffmpeg inserts a matrix
  conversion: libaom's "lossless" output came back at 55 dB. Tag the raw
  input (`-color_primaries/-color_trc/-colorspace/-color_range` before
  `-i`). The lossless arm is the control: it must decode with maxerr 0.
- **ffmpeg's `psnr` filter** compared converted frames, giving 34 dB for a
  near-lossless encode and 53 dB for an image against itself. Use `psnr.py`
  on native decoder output instead.
