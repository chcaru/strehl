# AVIF: a libaom encoder backend with true lossless

**Status:** Proposal (2026-12-05). Nothing built. Option 1 of the same
investigation (configure rav1e for speed) is implemented; see
[the experiment record](../../experiments/avif-encoder-2026-12-05/README.md).
**Date:** 2026-12-05.
**Owner's question:** the HDR export at the owner's settings (Rec.2020 PQ,
quality 100, effort 10) took about 12 minutes on a 60 MP master. Is that
inherent to an off-the-shelf encoder? Would a purpose-built AVIF encoder fix it?
**Answer so far:** no. The time came from how rav1e was configured. libaom,
also off the shelf, encodes the same frame losslessly in 1.4 s. This document
records the second option the investigation found, to be built later: libaom
as Strehl's AVIF encoder, with a true lossless mode.

## Why

These are MEASURED on one 60 MP four-shot master (the glitter weevil,
9496 x 6328 offset crop, 10-bit 4:4:4 PQ). The host was a Ryzen 9 9950X3D
(32 threads) at idle. libaom 3.13.3 ran through ffmpeg 8.1.1 with
`-usage allintra -row-mt 1 -tiles 4x4 -threads 32`. Full table, method and
traps are in the experiment record.

| Encoder | Time | Size | PSNR |
| --- | ---: | ---: | ---: |
| rav1e effort 10, quality 100, as shipped before 2026-12-05 | 726 s | 34.35 MB | 73.16 dB |
| rav1e effort 10, 256 tiles, 32 threads, SIMD on (option 1) | 164 s | 34.45 MB | 73.15 dB |
| rav1e effort 8, same | 49 s | 34.57 MB | 73.19 dB |
| libaom lossless, cpu-used 6 | 1.4 s | 39.07 MB | exact |
| libaom lossless, cpu-used 0 | 34 s | 38.13 MB | exact |
| libaom crf 1 (qindex 4), cpu-used 6 | 1.3 s | 28.62 MB | 68.74 dB |
| rav1e effort 6, quantizer 4 | 37 s | 28.81 MB | 68.15 dB |

What this buys:

1. **A real lossless export.** Quality 100 is lossy: it is rav1e's lowest
   lossy quantizer (`docs/export-formats.md`). libaom's lossless mode keeps
   every 10-bit code, 11–14 % larger than quality 100, in 1.4–34 s. For an HDR
   master meant for archiving or later re-grading, that is the honest "best".
2. **Better lossy rate–distortion at a fraction of the time.** At equal size,
   libaom leads rav1e effort 6 by about 0.6–0.7 dB, 7–28x faster. This
   comparison is DERIVED from two size points. rav1e at effort 8–10 below
   quantizer 1 was not measured, so its best lossy curve is still open.

A purpose-built AV1 encoder is not proposed. It would compete with libaom,
which already encodes this frame losslessly in 1.4 s.

## Design

### Dependency

- libaom is BSD-2-Clause plus the Alliance for Open Media Patent License 1.0.
  Both fit Strehl's MIT OR Apache-2.0 distribution, and libaom is not on the
  AGENTS prohibited-source list. The release notices must carry both texts
  (`scripts/release-package.py` collects licence files per Cargo package; a
  C library vendored inside a crate needs its files named explicitly).
- Build from **pinned, vendored source**, never a system library, so every
  release target encodes identically and the source/relink kit stays complete.
  libaom builds with CMake and NASM (x86-64). NASM is already a prerequisite
  since option 1. CMake would be new on all four CI targets and in
  `docs/desktop-build.md`.
- Choose the Rust binding at build time; none was evaluated here
  (UNVERIFIED). Requirements: vendored libaom source at a pinned tag, a static
  link, an encoder API that exposes `AOM_USAGE_ALL_INTRA`, `cpu-used`, CQ
  level or direct quantizer, lossless, row-mt, tiles and threads, and
  high-bit-depth 4:4:4 images with CICP colour. A thin in-repo `-sys` crate
  over the C API, with a CMake build script, is the fallback.

### Encoder settings

- Usage `AOM_USAGE_ALL_INTRA`, one still frame, 10-bit 4:4:4 (AV1 High
  profile), full range. Set the CICP colour description to match the `nclx`
  that `avif.rs` already writes through `avif-serialize`. Keep that container
  code unchanged; it accepts any AV1 payload.
- Parallelism: row-mt on, tiles from image area as option 1 does (keep the
  count machine-independent so bytes do not depend on the host), threads =
  all cores.
- Effort maps to `cpu-used` (effort 10 → 0 … effort 0 → 9). The time model in
  `crates/strehl-ui/src/export-station.rs` must be re-measured.
- Quality → CQ level. libaom's 0–63 scale maps to qindex 4, 8, 12…, so
  crf 1 is qindex 4 (68.7 dB, −17 % size against rav1e quality 100). Whether
  a finer direct-qindex control exists in the C API is UNVERIFIED.
- Delta-q and AQ: all-intra defaults to perceptual delta-q. On this frame,
  turning delta-q and AQ off changed nothing at crf 1. Keep the library
  defaults unless a measurement says otherwise. `tune=iq` (libaom ≥ 3.12,
  for still images) is a candidate for lossy exports and must be measured
  with `ssimulacra2` and `butteraugli`, not PSNR alone.

### What the owner sees

- A **Lossless** switch for AVIF in the export preset and export pane. It
  disables quality and states the larger size. The HDR preset's default
  stays as the owner sets it; nothing changes silently.
- Quality and effort keep their meanings and ranges. The size and time
  estimates come from the new model.

### Owner decisions before building

1. Lossless as a switch (proposed), or quality 100 to mean lossless?
2. Replace rav1e entirely, or keep it as a fallback / for the byte-freeze
   tests? Proposed: replace it, and re-freeze deliberately in one commit.
3. Accept CMake as a new build prerequisite?

## Gates

- **Control:** lossless must decode bit-exact (max error 0) through dav1d
  and through libaom's own decoder, on the 60 MP master and on the
  `export-freeze` fixtures. Prove the gate can fail: a deliberately lossy
  export must fail it.
- **Rate–distortion:** at the owner's settings and at effort 4, compare with
  rav1e (option 1 build) at equal size on at least two masters (the weevil
  and one specular subject). Use PSNR, `ssimulacra2` and `butteraugli`.
  libaom must not be worse on any of them at equal size.
- **Interoperability:** a lossless and a lossy 10-bit 4:4:4 PQ file must open
  correctly in Chrome, Safari/macOS Preview and Windows Photos. libaom's
  lossless is standard AV1, but High-profile 4:4:4 support varies between
  viewers (UNVERIFIED).
- **Rule 51:** time the real export path (`crates/strehl-edit/examples/export-timing.rs`)
  before and after, at the owner's settings and the default, with host load
  recorded. Also measure desktop interaction while an export runs.
- **Byte freeze:** `crates/strehl-edit/tests/export-freeze.rs` pins rav1e's
  AVIF payload. Re-freeze explicitly, in the same commit as the switch, and
  state it.
- **Release kit:** `python scripts/test-release-package.py -v` and a release
  rebuild from the offline kit on all four targets.

## Steps

1. Pick or write the binding; build vendored libaom on Windows locally
   (CMake, NASM), then in CI on all four targets.
2. Encoder module beside `avif.rs` behind a default-off setting; same staged
   YUV input, same container.
3. Gates above; owner decisions 1–3.
4. Switch the default, re-freeze, re-measure the time and size models,
   update `docs/export-formats.md`, `docs/desktop-build.md` and the notices.
