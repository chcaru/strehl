# Ratio lane: the butterfly's logged exposure ratio of 24

The gs4 lane ([gs4.md](gs4.md), Open) found the render log's highlight line reading
**ratio 24.231-24.987** on the owner's f/5.6 butterfly
(`D:\StrehlCaptures\stack-1796590004308-2293`), where raw medians give 10.1 against the 1/20 s
group and 100.9 against the 1/200 s group. Was it a log artefact or mis-scaled highlights?

**Verdict: (a), a log-only artefact.** The logged number was the fold's multiplier, *base units per
stored companion unit*. With an exposure ladder whose shortest rung does not fit a u16, the ladder
stores the companion divided by a scale (`fuse_ladder`: `scale = k_top x (16383 - black) / (65535 -
black)`, 2.40-2.47 here), and the fitted ratio carries that scale, as designed. The fused pixels are
right. The summary line and the highlight report's `ratio` now give the exposure ratio itself (base
over the companion's own exposure). The ladder note also gives the base's ratio to the shortest rung.
Scripts are in [ratio/](ratio/).

## Evidence

All renders: `python ratio/render.py <tag> <capture> [switches] --cli=<binary>`, which removes the
caller's `STREHL_*` and sets `STREHL_PIXEL_SHIFT=remosaic`, a private `STREHL_CACHE_DIR` under
`C:\strehl-scratch\day\ratio\cache`, `STREHL_HIGHLIGHT_REPORT` beside the log, and 32 workers. The
first arm of a capture solves into that cache. Later arms pin that solve with `STREHL_WARPMAP`. The
binaries are `c2f388723` (base) and the same tree with this change (fix). Nothing was written to D:.

1. **The capture is what it says.** MEASURED. Plan `shutter 65556` (0x10014, 1/20 s), `shorter
   65736` (0x100C8, 1/200 s), base `327690` (0x5000A, 0.5 s), every 2 planes, react on. The journal
   holds 207 groups: 99 base, 8 retakes, 50 at 1/20 s and 50 at 1/200 s. On every highlight plane
   the companion is a two-rung ladder. `strehl_capture::timing::shutter_seconds` maps `n << 16 | d`
   to n/d, which is right. EXIF ExposureTime of frames 1, 5 and 9 (plane 1) reads 0.5, 0.05 and 0.005.
   Raw green medians at plane 1 give base/1/20 s 9.995 and base/1/200 s 98.09 (base at 0.10-0.60 of
   the container, frame above 20 DN). Command: `python -X faulthandler ratio/exif-and-medians.py
   D:\StrehlCaptures\stack-1796590004308-2293 1 5 9` (restores the `.straw` frames into scratch).
2. **The 24 is the ratio times the ladder's scale.** MEASURED, from the base binary's report
   (`python ratio/report-ratios.py out/bfly-default/highlight-report.jsonl`):

   | quantity (99 planes) | value |
   | --- | --- |
   | logged ratio (stored units) | 24.231-24.987 (reproduces the gs4 lane's line) |
   | ladder scale | 2.4035-2.4715, equal to `k_top x 15871 / 65023` on every plane (largest difference 0) |
   | logged / scale | **10.006-10.164**, median 10.073 |
   | rung ratios (1/20 s over 1/200 s) | 9.847-10.126 |
   | base to the shortest rung (logged / scale x rung) | 99.273-102.371, median 100.733 |

   **Independent cross-check.** MEASURED. With `STREHL_HIGHLIGHT_LADDER=off` each plane fuses its
   1/200 s group alone, and its own fit reads 98.686-102.049 (median 100.501) against the base. That
   is a ratio measured directly, without the ladder or its scale. It agrees with the ladder's
   cumulative 100.733 to 0.2 %.
3. **The fused highlights are on one scale.** MEASURED. A real control that can fail. Linear masters
   of the default arm (A) and the ladder-off arm (B), same pinned alignment, luminance binned by B's
   level in multiples of the body (B's median). A mis-scaled ladder would read about 2.44 or 0.41 in
   the bright bins. Command: `python ratio/compare-masters.py <A master> <B master> <out> [plant]`.

   | Y / body | pixels | A / B median (IQR) | with A x 1.05 planted above 4 x B's p99 |
   | --- | --- | --- | --- |
   | 0.5-2 | 17,802,972 | 0.9983 (0.9493-1.0340) | 0.9983 |
   | 2-8 | 15,865,276 | 0.9790 (0.9382-1.0045) | 0.9790 |
   | 8-32 | 3,884,087 | 0.9585 (0.9127-1.0081) | 0.9585 |
   | 32-128 | 318,221 | 1.0111 (0.9732-1.0630) | 1.0187 |
   | 128-512 | 31,136 | 0.9989 (0.9693-1.0287) | **1.0489** |
   | 512-2048 | 542 | 0.9939 (0.9717-1.0172) | **1.0436** |

   The brightest glints (up to 1698 x body), which only the 1/200 s data can carry, agree within
   1 %. The planted 5 % mis-scaling reads 4.4-4.9 % in the same bins, so the measure resolves it.
   The engine's own hand-over gate agrees: the scaled companion over the base where the base is at
   0.50-0.75 of the pin has a median of 0.9962 (default) and 0.9939 (ladder off).
   Crop: `C:\strehl-scratch\day\shared\ratio\butterfly-glint-x6350-y1900-200px-ladder-on-off-ratio.png`.
   It is a native 200 px window at master (6350, 1900), the region richest in light above 32 x body.
   The panels are ladder on, ladder off and log2(A/B) (black -1, white +1 stop). Both arms use one
   display transform (linear / white, white = B's p99.9 in the crop, then the sRGB curve). The glints
   are equally bright: their peak Y is 29.63 against 28.84 at (6485, 1932), and the crop's light above
   32 x body reads A/B 1.012. The ratio panel's scatter is in the dark scale texture, where the
   pyramid's selection differs between arms.

   Not explained here: A/B reads 0.979 and 0.959 in the 2-8 and 8-32 x body bins. ARGUED: these are
   sites where one colour pins in the base. There the off arm multiplies the 1/200 s frame (tens of
   DN) by about 100, and the ladder uses the 1/20 s group, 10 times better exposed. A low-level
   offset in the 1/200 s frame lifts the off arm. Point 1's plain median of 98.09, below the fitted
   100.5, points the same way. UNVERIFIED: the binned raw check at plane 1 has too few 1/200 s
   samples above 100 DN to settle it. The ladder is the default, so this concerns the old path, not
   the ladder.
4. **Synthetic control and the failing test.** VERIFIED. New test
   `highlight_fusion::tests::a_ladders_logged_ratio_is_the_companions_own_exposure`. The base is
   twice the companion, and a rung 16 times shorter scales the stored companion by about 3.9. The
   fold's fitted ratio is about 7.8, in stored units. At the base's pinned sites, that ratio times the
   stored samples matches the truth (median error < 3 %). Applying the exposure ratio to the stored
   samples instead, a planted mis-scaling, is caught (median error > 50 %). The summary line must read
   `ratio 2.000-2.000` and `base to the shortest rung` 32. Before the fix it failed on the line,
   which read `ratio 7.802-7.802`. After the fix the 11 `highlight_fusion` tests pass. Commands:
   `cargo test --locked -p strehl-cli --lib -- highlight_fusion::tests` (Compiling strehl-cli seen
   in both runs).

## What changed

`crates/strehl-cli/src/highlight-fusion.rs`:

- `Record::ratio()`, which is `k` over the ladder's scale. `Record::k` is documented as the fold's
  multiplier (base per stored companion unit).
- The summary line's `ratio` uses `Record::ratio()`. The ladder note adds `base to the shortest rung
  a-b`. The line is built by a pure `summary_of(&Stats)` so the test can read it.
- The highlight report (`STREHL_HIGHLIGHT_REPORT`): `ratio` and `ratio_start` are in the companion's
  own exposure, and a new `ratio_stored` keeps the fold's multiplier. The desktop's region
  provenance shows the report's `ratio` (`strehl-ui/src/region-provenance.rs`), so it now shows 10.1
  on a ladder plane, not 24.5.

Before and after (MEASURED, fix binary):

| capture | before | after |
| --- | --- | --- |
| butterfly f/5.6 (0.5 s, 1/20 s + 1/200 s) | ratio 24.231-24.987 | ratio 10.006-10.164; rung ratios 9.847-10.126; base to the shortest rung 99.273-102.371 |
| butterfly f/8 `stack-1796648455445-2293` (1 s, 1/10 s + 1/100 s) | ratio 24.192-24.982 (from the report's stored values) | ratio 10.016-10.155; base to the shortest rung 99.114-102.349 (median 101.039) |
| green scarab `stack-1796268703331-23913` (2.5 s, 1/30 s, no ladder) | ratio 78.567-82.389 | unchanged |

**Pixels are unchanged.** VERIFIED. The butterfly master's SHA-256 is `048ADE8E...79F88` for both
binaries. The scarab master's is `9E6F95F5...4F46B186` for both. The scarab result TIFF's pixels are
equal (`numpy.array_equal`); its bytes differ only in the Software tag (`c2f388723d2b-dirty`). The
change touches only the summary and the report, once per render, so the byte-freeze has nothing to
move. The rule 51 timings do not apply, and none were run.

## Consequences for earlier records

- The glints and GS3 lanes scaled the butterfly's 1/200 s frames by 245 (the logged 24.5 x 10) for
  their witness strips. The right factor is about 101 (point 2), so those panels show the short
  frames about 2.4 times too bright, as gs4 said. Their size measurements are normalised (ARGUED,
  gs4).
- `fit_pair`'s refusal messages ("the measured ratio is k against a start of s", "after the ratio
  k") still print a ladder plane's ratio in stored units. Both numbers are in the same units, so the
  gate is right, but the words read 24 for 10. Not changed: `fit_pair` does not know the scale.

## Hygiene

- Checks: the `highlight_fusion` tests pass (11, 1 ignored). The rustfmt verdict on the changed hunks
  is clean (`experiments/opportunities-impl-2026-12-05/analysis/fmt-mine.py`), and the file stays
  CRLF. `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` exits 101 with
  8 lib and 34 lib-test findings, none in `highlight-fusion.rs` (they predate this change, in
  other files).
- Scratch `C:\strehl-scratch\day\ratio` deleted; the crop remains in
  `C:\strehl-scratch\day\shared\ratio`. Nothing written to D: or a capture folder. No rig contact.
- Author-run, not independently reviewed.
