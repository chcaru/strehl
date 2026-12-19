# qf-hdrneg: the HDR display curve and colours outside sRGB (log entry Q20)

> Code `fad53c4ab` not on main (reviewed: wrong form); kept as [a patch](qf-hdrneg/curve-negative-odd.patch).

Lane `qf-hdrneg` of the quality fixes of 2026-12-18, ledger row `quality-fixes-qf-hdrneg-2026-12-19`.
Brief: the root's message of 2026-12-19. Worktree `C:\strehl-scratch\impl\wt\qf-hdrneg`, branch
`impl/qf-hdrneg`, base main `06310a46f`. Work run from 07:40 to about 09:00 on 2026-12-19, the owner
away throughout (`idle.ps1`: `idle_s` over 79 000 and `wow=0` at every export). No render, no desktop,
no rig. Nothing in the library or among the published files was changed.

## In short

- **What changes in the picture with `odd`:** only colours outside sRGB move, and every other pixel
  is today's bit for bit before encoding. Most of the change is a slight loss of saturation in the
  strongest yellows, greens and blues (the moth's yellow scales, the green scarab's blue rim, the
  weevil's blue scales): one to four steps a viewer could see on an HDR screen (dE ITP p50 2.3 to
  4.4 over the pixels that move). The largest change is in the dragonfly's brightest cyan glints:
  parts of their cores become whiter and brighter, less cyan (dE ITP p99 58, plainly visible even in
  an SDR crop). In the unkeyed green-gold scarab the deepest shadows gain a faint colour at about
  0.001 nits. Keyed grounds stay pure black. Visibility on the owner's display: UNVERIFIED.
- **The hunt's measure reproduces exactly** on the present build (moth 7.72 % of visible pixels with a
  negative channel, p95 4.86 today against 2.81 with `odd`; scarab 6.64 %, 15.68 against 3.38).
- **The claim "odd agrees with the SDR rendition" holds on three pictures of five and fails on two.**
  On the moth and both scarabs `odd` is much closer to the SDR Rec.2020 rendition (green scarab p95
  29.0 to 6.9). On the weevil and the bulk of the dragonfly it is farther (weevil p50 1.58 to 1.83,
  p95 3.35 to 3.65; dragonfly p50 1.74 to 2.43). `odd` is a desaturation of out-of-sRGB colour
  everywhere, which helps only where today's HDR is the more saturated of the two.
- **Off is free and identical:** unset and `pass` give the base build's bytes for the HDR and Web
  presets on two pictures, and the base's HDR files equal candidate 20's command-line exports. With
  `odd` the SDR exports are byte-identical.
- **For the owner:** three pairs in `C:\strehl-scratch\impl\qf-hdrneg\for-owner\` with a `read-me.txt`.

## Build, inputs and method

- Builds: the worktree at the base (06310a46f with only the lane's harness and example added) and at
  the lane's head, release, lean environment (`CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`,
  line-tables-only), NASM on the path (`scripts/build-base.ps1`, `build-head.ps1`; "Compiling
  strehl-edit" seen in each log, exit 0). The binaries were copied to
  `C:\strehl-scratch\impl\qf-hdrneg\bin\` (`base-export.exe`, `head-export.exe`, `base-tests.exe`, `head-tests.exe`).
- Exports: the example `qf-hdrneg-export` (new, public interfaces only) runs `export_image`, the path
  the desktop's Export uses, with an `ExportSettings` file. The owner's presets, read from a scratch
  copy of `export-presets.json`: **HDR** (AVIF, Rec.2020, HDR, quality 100, speed 2, full size) and
  **Web** (the same at speed 0, Mitchell to 2546 px, sharpening 0.5 / 0.8 px / 0.016). Two SDR
  settings for the SDR proof: sRGB AVIF at the Web size and sharpening (`sdr-web`), and a full-size
  16-bit sRGB TIFF (`sdr-full`). Settings files in `qf-hdrneg/scripts/*.json`. The artist and
  copyright tags the desktop adds are not written.
- Pictures (masters read only) and recipes (each photograph's `result.strehl-edits.json`, copied to
  scratch): **moth** (the butterfly; the owner's master `strehl-1796662060204-26336-0`, unkeyed);
  **green-gold scarab** (the hunt's measure on the owner's master `strehl-1796517716087-30520-0`; the
  exports from the fresh re-stack in `C:\strehl-scratch\impl\restack\green-gold-scarab\`; unkeyed);
  **green scarab** (fresh re-stack, ground key), **dragonfly** and **glitter weevil** (fresh
  re-stacks, dark key). The moth and the green-gold scarab are the hunt's two; the other three were
  measured only after the code was written.
- Decoding: libavif 1.4.0 through imagecodecs, which applies each file's nclx matrix and range.
- Ledger of every export (arm, picture, settings, exit code, SHA-256, probe line):
  `qf-hdrneg/tables/exports-ledger.tsv`.

## 1. The hunt's measure, reproduced before any change (MEASURED)

The hunt's harness (review qh-code, `qhr_hdr_negative_channels`) was rebuilt as `qfh_measure` in
`crates/strehl-edit/src/qf-hdrneg-tests.rs` (ignored, run by hand) and run on the **base** build:
every third pixel of the master, visible and under 0.6 of white; for pixels with a negative sRGB
channel, dE OKLab x100 against the SDR Rec.2020 rendition. Command: `base-tests.exe qfh_measure
--ignored --nocapture --test-threads=1` with `QFH_MASTER` and `QFH_RECIPE`
(`scripts/measure.ps1`), exit 0. Logs `tables/measure-base-*.txt`.

**Controls first, each an input that must fail or read a known value:**

| Control | Moth | Scarab | Expected |
| --- | --- | --- | --- |
| The reference against itself | 0.00 / 0.00 | 0.00 / 0.00 | 0 |
| The reference with OKLab chroma x1.3: chroma ratio | 1.300 | 1.300 | 1.300 |
| The same, dE p50 / p95 | 3.11 / 5.99 | 2.42 / 5.28 | 30 % of the chroma, so not 0 |
| Today with its negative channels doubled, dE p50 / p95 | 1.59 / 28.91 | 2.24 / 39.86 | farther than today |
| Pixels with no negative channel, today, dE p50 / p95 | 0.11 / 0.96 | 0.39 / 1.17 | the floor |
| The harness's own curve against `developed_sample`, mismatches | 0 | 0 | 0 |

**The measure** (negative pixels: chroma against the reference p5 / p50 / p95, dE p50 / p95):

| Arm | Moth | Scarab |
| --- | --- | --- |
| Share of visible pixels with a negative channel | 7.72 % | 6.64 % |
| today | 0.939 / 1.042 / 1.342; 0.75 / 4.86 | 0.914 / 1.102 / 2.582; 0.98 / 15.68 |
| odd (the harness's own) | 0.912 / 1.008 / 1.111; 0.70 / 2.81 | 0.895 / 1.028 / 1.352; 0.55 / 3.38 |

Every number equals the hunt's review (`reviews/qh-code/neg-moth.log`, `neg-scarab.log`).

## 2. The code

Commit fad53c4ab (code only). Files:

- `crates/strehl-edit/src/finish-switches.rs`: `HDR_CURVE_NEGATIVE` (`STREHL_HDR_CURVE_NEGATIVE`) and
  `hdr_curve_negative_odd()`: unset, empty, `pass` or `off` is false; `odd` or `on` is true; any other
  value is reported once and read as `pass`. Read once per process (`OnceLock`). Its own reader,
  because the shared one would report the off word `pass` as unknown.
- `crates/strehl-edit/src/image.rs`: `pub(crate) enum NegativeCurve { Pass (default), Odd }` with
  `from_switch()`; the curve's body moved unchanged into `hdr_display_curve(linear, contrast)`;
  `developed_sample` takes a `NegativeCurve`. Under zero: `Pass` returns the channel, `Odd` returns
  `-hdr_display_curve(-linear, contrast)`. At or over zero (and `-0.0`, and NaN) both run the same
  instructions.
- Callers: `export-pipeline.rs` `Domain::Hdr(space, white, negative)` and `develop_value`; `avif.rs`
  builds the domain once per export with `NegativeCurve::from_switch()` (the plain HDR AVIF and the
  gain map's HDR side both go through it); `display-region.rs` (the desktop's HDR view) reads it once
  per region, beside the dither switch; `learned-development.rs` once per region (and per call in its
  per-pixel `developed_pixel`); two test files pass it explicitly.
- **A design choice, recorded:** `developed_at`, behind the public `developed_pixel`, always uses
  `Pass`. Its readers are analysis (the adaptive suggestions in `adaptive.rs`, the desktop's effect
  preview, the magic-area colour pick, the "any change" check), so the suggestions a recipe is built
  from do not depend on a display switch, and the SDR path cannot move through them. The cost: with
  `odd` on, `developed_pixel` no longer equals the HDR view for a pixel with a negative channel.
- `scripts/check-defaults.py`: declared as `control`, default `pass`.
- Tests: `image.rs` `a_negative_channel_is_curved_by_its_magnitude_only_with_odd` (each channel:
  `Pass` returns the placed value; `Odd` is the curve of the magnitude with the sign; non-negative,
  `-0.0` and NaN channels the same bits; the analysis value is `Pass`; the hunt's failing input
  `[-0.02, 0.15, 0.03]` gives -0.0104; no baseline, no curve) and
  `the_odd_curve_is_smooth_through_zero_and_monotone` (for contrast 0, 0.3, 0.55, 0.9: odd, one
  slope `1 - contrast` either side of zero, monotone from -4 to 4). `tests/hdr-curve-negative-odd.rs`,
  a binary of its own with the switch set to `odd`: the desktop view's float texture curves each
  negative channel and keeps every other channel of the analysis value bit for bit; its SDR codes are
  `display_pixel`'s.

A fact the tests pin and the hunt did not state: the curve is an S-curve, so `odd` **shrinks** a
negative channel whose magnitude is under mid-grey (0.214 linear) or over white, and **grows** one in
between. `odd` is not a uniform desaturation of the channel.

## 3. Proofs

All MEASURED. Commands: `scripts/run-exports.ps1` (which calls `exports.py`), `identity.py`,
`qfh_invariants` through `measure.ps1`, `ground.py`. Tables: `tables/identity.txt`,
`tables/invariants-*.txt`, `tables/*-ground.txt`.

**Off is the base, byte for byte** (SHA-256 of the files):

| Picture | Preset | base | head, unset | head, `pass` |
| --- | --- | --- | --- | --- |
| moth | HDR | `b37a5c163d56a229...` | equal | equal |
| moth | Web | `34f3a13f13e584b3...` | equal | equal |
| green-gold scarab | HDR | `2db2400afdc76dc9...` | equal | equal |
| green-gold scarab | Web | `030bf55c83806fb7...` | equal | equal |

The base's two HDR files also equal candidate 20's command-line exports of the same masters at the
same preset (`b37a5c16...` and `2db2400a...` in `qf-restack.md` and the restack folders), so the
example's path is the product's.

**With `odd`, the SDR exports are byte-identical** to the base: moth `sdr-web` `fb78163a...` and
`sdr-full` `b04a5c4c...`; green-gold scarab `sdr-web` `3f731b9d...` and `sdr-full` `4cd2412d...`.

**With `odd`, every pixel with no channel under zero before the curve is unchanged, bit for bit**
(`qfh_invariants`, every pixel of the samples the export develops, the neighbourhood stage applied
where the recipe has one):

| Picture | Pixels with a negative channel | Changed with none negative (must be 0) | Black in `Pass` not black in `Odd` (must be 0) |
| --- | --- | --- | --- |
| moth | 6.46 % | 0 | 0 of 247 |
| green-gold scarab (fresh) | 10.21 % | 0 | 0 of 1 562 |
| green scarab | 4.73 % | 0 | 0 of 41 146 254 |
| dragonfly | 1.01 % | 0 | 0 of 43 516 715 |
| glitter weevil | 4.27 % | 0 | 0 of 40 771 107 |

The harness's own odd extension equals the product's `Odd` on every sampled pixel (0 mismatches,
`tables/measure-head-*.txt`).

**The ground stays pure black where it is keyed.** In the decoded HDR exports, the open ground
(black in today's file and more than 16 px, Euclidean, from any lit pixel) is black in the `odd` file
on all five pictures. The black pixels that differ lie at the subject's edge and move both ways in
equal numbers (green scarab 4 774 lost, 4 874 gained; dragonfly 40 922 and 41 137; weevil 11 948 and
12 082), 96 to 99.9 % of them outside the pixels the curve touches, codes 0 to 9: the encoder, not the
curve. Unkeyed grounds: the green-gold scarab's corners move from 0.00527 to 0.00532 nits (+0.9 %);
110 635 of its black pixels in the curve's mask, all in the dim ground near the body, take a faint
colour (largest code 12, about 0.001 nits); the moth's corners move by under 0.4 %.

**The derivative at zero** (ARGUED from the formula, VERIFIED by the unit test): just above zero the
curve is `x (1 - c)` in sRGB code, so its slope is `1 - contrast` (0.45 at the masters' 0.55);
today's slope under zero is 1, a kink; `odd`'s is `1 - contrast` on both sides.

## 4. Whole-frame audit of `odd` against today (MEASURED)

Decoded full-size HDR exports at the owner's HDR preset, every pixel (`scripts/audit.py`,
`tables/*-hdr.txt`). PQ codes are 10-bit. The encoder makes its own differences: outside the curve's
mask pixels move too, at most 8 or 9 codes, dE ITP p95 2.1 to 2.5 (the codec's floor, the last row).
So the perceptual rows are over moved pixels **inside the mask**. dE ITP (BT.2124) at absolute light;
about 1 is a step a viewer can see; checked: 100 to 101 nits of grey reads 0.72.

| | moth | green-gold scarab | green scarab | dragonfly | glitter weevil |
| --- | --- | --- | --- | --- | --- |
| Pixels in the mask | 6.46 % | 10.21 % | 4.73 % | 1.01 % | 4.27 % |
| In the mask, moved by 16 codes or more | 44.2 % | 6.4 % | 42.9 % | 33.4 % | 26.4 % |
| Largest change, codes | 706 | 351 | 640 | 769 | 321 |
| Mean signed change of the moved channel (codes) | B +30.3 | B +6.4 | B +27.9 | R +27.2 | R +15.7 |
| dE ITP p50 / p95 / p99 | 4.36 / 12.09 / 14.45 | 2.28 / 6.50 / 11.10 | 3.68 / 12.18 / 16.18 | 3.79 / 19.38 / 57.68 | 3.31 / 15.08 / 18.94 |
| Chroma odd / today, p5 / p50 / p95 | 0.889 / 0.968 / 1.035 | 0.884 / 1.217 / 1.975 | 0.879 / 0.972 / 1.022 | 0.853 / 0.972 / 1.054 | 0.837 / 0.960 / 1.020 |
| Hue turn, p50 and p99 of its size (degrees) | -1.2, 8.5 | -1.9, 84.9 | -0.6, 5.6 | +0.9, 23.6 | +0.9, 10.5 |
| Light odd / today, p1 / p50 / p99 | 0.973 / 1.004 / 1.178 | 0.937 / 1.048 / 2.735 | 0.982 / 1.007 / 1.215 | 0.964 / 1.014 / 1.485 | 0.977 / 1.017 / 1.272 |
| Light of the moved pixels today, p50 (nits) | 15.0 | 0.001 | 5.6 | 39.3 | 7.7 |
| Moved pixels on edges (top tenth of gradient) | 33 % | 35 % | 43 % | 8.5 % | 38 % |
| Laplacian rms over moved pixels, odd / today | 0.911 | 0.918 | 0.951 | 0.877 | 0.829 |
| Codec floor outside the mask, dE ITP p95 | 2.37 | 2.21 | 2.47 | 2.24 | 2.07 |

Where the 256 px tiles with the most change lie: the moth's yellow-orange scale bands (upper left and
upper right of the wings), the green-gold scarab's pronotum and the dim ground above it, the green
scarab's elytra glints and its deep blue rim, the dragonfly's cyan glints, the weevil's blue scales.

At the Web size (2546 px, decoded Web files, no mask, so the codec is mixed in;
`tables/*-web.txt`): moved by 16 codes or more moth 3.11 %, green-gold scarab 0.98 %, green scarab
3.23 %, dragonfly 0.29 %, weevil 0.61 % of the frame; dE ITP p95 over moved pixels 5.59, 3.92, 10.22,
3.07, 4.95. Keyed corners stay 0; the moth's and green-gold scarab's corners move under 3 %.

**Does anything get worse?**

- **A hue turn:** small in the light (p99 5.6 to 10.5 degrees on the moth, green scarab and weevil).
  Large on the green-gold scarab (p99 85 degrees), but there the moved pixels sit at 0.001 nits: the
  hue of near-black noise. On the dragonfly p99 23.6 degrees, in the glints (cyan toward white).
- **Dull rims or a bright outline:** 33 to 43 % of moved pixels lie on edges (8.5 % on the dragonfly,
  where the glints dominate). Light moves up at the median by 0.4 to 1.7 % and at p99 by 18 to 48 %
  (the dragonfly's glints); down at p1 by 2 to 6 %. No outline was seen in the crops; whether a rim
  reads duller on the HDR screen is UNVERIFIED.
- **Banding or a seam where a channel crosses zero:** the Laplacian over moved pixels falls 5 to 17 %
  with `odd`: no new edges. By the formula `odd` removes today's kink at zero rather than adding one.
- **The dragonfly's glints:** the plainest change. The cores of the brightest cyan glints (negative
  red down to -23 of white) become whiter and brighter. The re-stack review called these cyan glints
  "the colour the camera measured, the published white a clip". `odd` moves them partway back
  toward white. Crop `dragonfly-x9184-y1760-*` shows it even in an SDR transform.
- **Deep shadows of an unkeyed ground** take a faint colour (green-gold scarab, above).

## 5. Does `odd` agree with the SDR rendition, and is that the right reference? (MEASURED / ARGUED)

The same measure on the head build, all five pictures (`tables/measure-head-*.txt`; negative pixels;
chroma p50 against the reference, dE OKLab x100 p50 / p95):

| Picture | Share negative | today | odd | in2020 | in2020-odd | SDR sRGB view |
| --- | --- | --- | --- | --- | --- | --- |
| moth | 7.72 % | 1.042; 0.75 / 4.86 | 1.008; 0.70 / 2.81 | 1.039; 0.46 / 5.26 | 1.039; 0.46 / 3.37 | 0.895; 1.76 / 3.42 |
| green-gold scarab (owner's master) | 6.64 % | 1.102; 0.98 / 15.68 | 1.028; 0.55 / 3.38 | 1.067; 0.55 / 9.72 | 1.067; 0.55 / 3.90 | 0.872; 1.22 / 3.04 |
| green-gold scarab (fresh) | 6.39 % | 1.093; 0.92 / 9.40 | 1.023; 0.51 / 2.74 | 1.061; 0.50 / 7.05 | 1.061; 0.50 / 3.13 | 0.873; 1.21 / 2.95 |
| green scarab | 23.27 % | 1.176; 1.37 / 29.02 | 1.080; 0.64 / 6.93 | 1.109; 0.85 / 26.78 | 1.104; 0.82 / 7.58 | 0.878; 1.08 / 3.34 |
| dragonfly | 1.92 % | 0.936; 1.74 / 10.67 | 0.906; 2.43 / 9.43 | 1.000; 0.00 / 10.59 | 1.000; 0.00 / 9.44 | 0.781; 4.77 / 14.88 |
| glitter weevil | 13.81 % | 0.929; 1.58 / 3.35 | 0.878; 1.83 / 3.65 | 1.000; 0.00 / 1.62 | 1.000; 0.00 / 1.55 | 0.770; 3.90 / 8.01 |

- **As claimed, on three pictures:** where today's HDR is more saturated than the reference (moth,
  both scarabs: chroma 1.04 to 1.18), `odd` comes much closer.
- **Refuted on two:** where today's HDR is already *less* saturated than the reference (dragonfly
  0.936, weevil 0.929), `odd` desaturates further and moves away from it at the median (and on the
  weevil at p95 too). `odd` never adds saturation at small magnitudes; it cannot follow the reference
  in both directions.
- **The reference itself.** The SDR Rec.2020 rendition applies the same per-channel S-curve in
  Rec.2020 primaries; the HDR rendition applies it in sRGB primaries. A per-channel curve changes
  saturation by an amount that depends on the primaries, so the two disagree even inside sRGB (control
  p50 0.06 to 0.39, p95 0.48 to 1.61) and for out-of-sRGB colour they disagree in either direction by
  hue: dark greens and yellows (moth, scarabs) come out stronger in sRGB primaries, blues and cyans
  (dragonfly, weevil) weaker. The SDR view the owner actually sees in Develop (sRGB, gamut brought in
  by the knee) is 0.77 to 0.90 as chromatic as the reference: it cannot be the reference for colour it
  cannot show. So "agrees with the SDR rendition" names a choice of primaries, not a truth. The
  better reading of what `odd` is: the curve's own action carried across zero, so a colour just
  outside sRGB is treated like its neighbour just inside (ARGUED). On that reading `odd` is the
  consistent form; on the "match SDR Rec.2020" reading it is right for greens and yellows and wrong
  for blues and cyans.

## 6. The alternatives (ARGUED, with the measure above)

- **`in2020`** (the curve per channel in Rec.2020 primaries, the hunt reviewer's alternative): equals
  the reference wherever a colour is inside Rec.2020 (p50 0.00 on the dragonfly and weevil), but
  leaves the tail (green scarab p95 26.8) and, as it acts on every pixel, changes colours inside sRGB
  too (dE p50 0.06 to 0.39, p95 0.48 to 1.63, p99 up to 2.24 against today). It would change the look
  of every picture, in-gamut colour included, and break the HDR rendition's design that equals the
  SDR view inside sRGB. Not built.
- **`in2020-odd`** (the same, with `odd` for channels still negative in Rec.2020): the best agreement
  with the reference on every picture (dragonfly 0.00 / 9.44, weevil 0.00 / 1.55), a few lines. But it
  carries the same whole-picture change as `in2020`, which the owner, who prefers today's hue, did not
  ask for. Not built; named for the root as the form to try if the owner wants the HDR file to match
  an SDR Rec.2020 rendition rather than to keep today's look inside sRGB.
- **A gamut treatment before the curve** (the SDR knee and grey blend into sRGB): this is the SDR
  view (chroma 0.77 to 0.90): it would remove the wide gamut the HDR file exists to carry. Rejected.
- **The curve on a hue-keeping norm** (one ratio for all three channels, the hunt's second idea):
  removes the per-channel S-curve's saturation boost from every pixel, a change of the whole look.
  Rejected for the same reason.
- **Clamping a negative channel to 0**: turns the hue and adds a second kink. Rejected.
- **Slope `1 - contrast` under zero (the tangent alone)**: equals `odd` near zero, differs for large
  magnitudes, where it would keep today's glint colour (a cyan at -9 red stays near -4 instead of
  -3.1). A possible middle way if the owner likes `odd` except on the glints; not built.

`odd` is the right form **for what the switch is for**: it is the only one of these that changes
nothing inside sRGB, is smooth through zero and is two lines. It shows no plain fault (no seam, no
black ground lost, no new edges). Its one surprise is the glints: a change of look, not a fault.

## 7. The desktop (VERIFIED by reading; nothing run)

- The HDR view: `photo-viewport.rs` `prepare_covered` calls `render_display_region_mode(recipe,
  request, cancelled, hdr)`; with `hdr` the region's float texture comes from `developed_sample` with
  the mode read once at the top of `render_display_region_mode` (`display-region.rs`, beside
  `dither_on()`). So the view follows the switch; the integration test exercises that function with
  the switch on.
- Off: per region one `OnceLock` read; per pixel nothing new except a match inside the branch for a
  negative channel that existed already. Per export one read when the domain is built. No per-frame
  work. No timing was taken (ARGUED from the code).
- The SDR view codes do not read the switch (the test checks they equal `display_pixel`).

## 8. Checks run

`scripts/checks.ps1` (exit codes in `tables/checks-summary.txt`; "Compiling strehl-edit" and
"Checking strehl-edit / strehl-ui / strehl-cli" seen):

- `cargo test --locked -p strehl-edit`: exit 0, every binary passed (lib 141 passed, 6 ignored;
  `hdr-curve-negative-odd` 1 passed; `export-freeze` passed, so the frozen export bytes hold).
- `cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings`: exit 0.
- `cargo fmt -p strehl-edit -- --check`: exit 0.
- `cargo check --locked -p strehl-ui --all-targets`: exit 0; `-p strehl-cli --lib --bins --tests`:
  exit 0. (`--all-targets` on `strehl-cli` fails on the known broken example `native-cfa-develop`,
  "missing field body in image_out::Tone", small fault 17 of the frontier record; not this lane's.)
- A first full run failed `relief::tests::a_look_edit_keeps_the_field` once ("a look edit rebuilt
  the field"); it passed alone, in three runs of the relief tests on the base and head release
  builds, and in the second full run. It reads the relief field cache, which other tests share; the
  lane's change does not touch Relief (ARGUED). Reported as a flaky test.
- The exports above came from `head-export.exe`, built before two test-only edits and `cargo fmt`;
  the example was rebuilt at the commit ("Compiling strehl-edit", exit 0) and two `odd` Web files
  exported again: moth `55fd48be...` and dragonfly `7e43cd6a...`, equal to the earlier `odd` files
  (`odd-commit` rows in the ledger). So the exports are the committed code's.

## 9. Not checked

- **What the owner sees on the HDR display.** Every claim of visibility is UNVERIFIED; the crops are
  SDR and clip the colours at issue.
- The gain-map file ("Both in one file"): its HDR side goes through the same domain (DERIVED from the
  code), so `odd` moves it; no gain-map export was made.
- The Web files' dE is mixed with the encoder's own differences (no mask at that size).
- The desktop was not started; the view's behaviour is read from the code and the integration test.
- No rule 51 timing (none taken by lanes).
- The harlequin, lycorma and other library pictures; only five pictures were measured.
- Whether today's or `odd`'s glint colour is nearer the specimen (no reference measurement).

## 10. Three weak points for the reviewer to attack

1. **The reference.** The lane's case that SDR Rec.2020 is not the right reference rests on an
   argument about primaries and on two held-out pictures where `odd` moves away from it. A reviewer
   should test whether some other reference (a colour-appearance target, or the SDR rendition in
   Display P3) favours `odd` or `today` across the five pictures, and whether the weevil and dragonfly
   result is a property of blue and cyan hues or of these two recipes.
2. **The audit's separation of curve and codec.** Inside-the-mask statistics still carry the
   encoder's differences (floor dE p95 about 2.2); the dE p50 of 2.3 to 4.4 may be inflated by it,
   and the mask is computed on the master's pixel grid, which equals the export's only at full size.
   Re-measure on the uncoded HDR renditions (`export::gain_map_renditions`) instead of decoded files.
3. **The analysis value keeps `Pass`.** `developed_pixel` and the HDR view now disagree with `odd`
   on. Check that no desktop path compares the two (an "any change" check, a histogram or a clipping
   overlay drawn from `developed_pixel` while the HDR view shows `odd`), and whether the adaptive
   suggestions should follow the switch instead.

## Kept and deleted

- Kept in scratch until the root's word (a reviewer will re-measure): `C:\strehl-scratch\impl\qf-hdrneg\`
  with `exports\` (every export of the ledger but the four `sdr-full` TIFFs, deleted after their
  SHA-256 were recorded), `harness\` (the masks), `bin\`, `audit\`, `logs\`; 1.4 GB.
- For the owner: `C:\strehl-scratch\impl\qf-hdrneg\for-owner\` (six HDR files, `read-me.txt`).
- In git: this record; `qf-hdrneg/` with 13 crops and `captions.txt`, `scripts/` and `tables/`.
- Under `%LOCALAPPDATA%\strehl` only `export-presets.json` was copied to scratch and read there. No
  key-holding file was opened. No desktop was started.
