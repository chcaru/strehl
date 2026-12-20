# qf-huekeep: a hue-keeping shoulder above white in the HDR curve (log entry Q57)

> Code (`05df41f7d` to `0e4a76139`) not on main; kept as [a patch](qf-huekeep/hue-light-code.patch)
> against `2006aba73`. Closed: the owner keeps today's curve (2026-12-20).

Lane `qf-huekeep` of the quality fixes of 2026-12-18, ledger row allocated in `2006aba73`. Brief: the
root's message of 2026-12-19. Worktree `C:\strehl-scratch\impl\wt\qf-huekeep`, branch
`impl/qf-huekeep`, base main `2006aba73`. Scratch `C:\strehl-scratch\impl\qf-huekeep\`.

## In short

- **Picture.** With `STREHL_HDR_SHOULDER=hue` (off by default), HDR highlights above reference
  white keep the colour of the master and recipe. The dragonfly's cyan glints no longer turn
  13 degrees toward green (decoded 0.50 degrees against 13.24); in-gamut highlights keep their
  saturation instead of fading toward white. Nothing under white changes (0 of 301 M pixels), and
  no SDR file changes (nine of nine byte-identical). With the switch off, every file is today's.
- **Costs, each with an owner pair** (`qf-huekeep/owner-pairs/`, `captions.txt`):
  - Coloured highlights are dimmer, median 0.93 to 0.98 of today's light (pairs 2 and 7).
  - The brightest glint cores go whiter at the 1000-nit peak (pair 2).
  - The green scarab's yellow cores show their own orange flecks (pair 3).
  - The blend over the first stop above white makes fine hue grain at highlight edges: weevil 1.31
    times the master's steps, butterfly 1.17 (pairs 6 and 4).
  - `hue-lum` keeps today's light and raises the brightest channel instead (pair 8).
- **Lines:**
  - P1, P2, P3, P4 (`hue`), P7 and P9 pass.
  - P5, P6 and P8 fail as written. Section 11 sorts them:
    - P5 (a) was mis-set: `pre` itself fails it, by up to 5.95.
    - P6 was mis-set: only the six frozen HDR hashes of the baseline fixture differ.
    - P5 (c) and P8 are real properties of the form: more pixels at the peak, and a change of slope
      at white with no contour measured.
- **Not verified:** anything seen on an HDR display.

## Pass lines (written before the first dump or export of any candidate form)

Written at about 19:55 on 2026-12-19, after reading the code and the review of `qf-hdrneg`, before the
harness had run once. The first seven are the root's minimum, made concrete; P8 and P9 are mine.

Terms. `pre` is the developed colour before the HDR display curve (master, placement and recipe, the
neighbourhood stage and Relief applied as the export applies them), linear BT.709 with reference white
at 1. "Above white" means a channel of `pre` over 1. "Light" is what the HDR AVIF codes: Rec.2020 nits
after `hdr_gamut` at the recipe's peak. **Hue** is the angle about D65 in CIE 1976 u'v'
(intensity-free; a blend toward the grey of the same luminance, which `hdr_gamut` does, keeps it
exactly). A turn is the arm's hue minus `pre`'s hue.

- **P1, glint hue.** On the re-stacked dragonfly's cyan glint cores, the median |turn| of the light
  against `pre` is 2.0 degrees or less (today: 8 to 14 by the review). Cores, fixed now: every pixel
  of the frame whose `pre` has R < 0 < G and 0 < B (cyan outside sRGB) and luminance Y709 of 2 or more
  (a stop over reference white). Measured on the uncoded light of every such pixel, and again on the
  decoded full-size HDR export at the same pixels. The glints from Y 1 to 2 are reported beside it.
- **P2, under white.** Every pixel with every channel of `pre` at or under 1: the developed value and
  the light are today's bit for bit (a count over every pixel of five masters, which must be 0).
- **P3, ground.** Every pixel whose light is exactly black today is exactly black with the switch
  (every pixel, uncoded). In the decoded HDR exports of the keyed pictures (dragonfly, green scarab,
  glitter weevil) the open ground (black today, more than 16 px from any lit pixel) is black with the
  switch.
- **P4, peak.** No light value over the peak (uncoded, every pixel; decoded, no PQ code over the
  peak's). Each pixel's largest BT.709 channel after the curve is not raised over today's (checked on
  every pixel). The largest rise of any Rec.2020 channel against today, in nits and in share of
  pixels, is stated with its cause. A form that sends more above-white pixels into the peak's gamut
  map than today fails this line.
- **P5, no new contour, hue jump or clipped colour.** Whole-frame audits of the decoded full-size HDR
  exports, off against on, on the dragonfly (tuned on) and on the green scarab and the butterfly (not
  tuned on), also on the glitter weevil. At the white boundary (`pre`'s largest channel 1 to 1.5) and
  at the gamut boundary (pixels where `hdr_gamut` acts in either arm): (a) the share of neighbouring
  pixel pairs with a hue step over 10 degrees (both pixels over 20 nits) does not rise by more than a
  tenth of today's; (b) the rms of the Laplacian of PQ intensity over moved pixels, on against off,
  is 1.05 or less; (c) pixels with a Rec.2020 channel at 0 or at the peak after the gamut map are no
  more than today's. The 256 px tiles with the most change are looked at, with heat maps.
- **P6, the developed pixel and the export agree.** With the switch on, `developed_pixel` (both of
  them: the image's and the learned snapshot's) equals the value the HDR export develops, pinned by a
  test. `cargo test --locked -p strehl-edit` passes with the switch unset and with it on.
- **P7, untouched exports.** With the switch off (unset and `channel`), the HDR and the Web preset
  exports of three pictures equal the base build's byte for byte (and so in decoded pixels). With the
  switch on, the SDR exports equal the base build's byte for byte: sRGB AVIF at the Web size, a
  full-size sRGB TIFF and a full-size Display P3 TIFF, on three pictures. (The owner's Web preset is an
  HDR file: with the switch on it changes, as the HDR preset does.)
- **P8, continuity and order (mine).** Approaching white from above, the form's value tends to
  today's (difference under 1e-5 relative at 1 + 1e-4); for a fixed chromaticity, every output
  channel is non-decreasing in exposure; a pure grey above white is today's value.
- **P9, the metric (mine).** Before any number above is trusted: the hue measure reads a turn on a
  synthetic cyan above white where the per-channel shoulder provably turns it, reads 0 for a pure
  scaling of `pre`, reads exactly 0 change on patches under white, and reads a planted 10-degree
  rotation as 10 degrees.

## What was built

Commits on `impl/qf-huekeep`: `05df41f7d` (harness and export example, no product change), `c4d283466`
(the pass lines), `8ea96083d` (the switch), `4d4b9ff1b` (crop option of the example), `75b18ae07`
(the unit test's continuity check), `1786b0116` (the harness writes a whole frame), then the record.

- **`STREHL_HDR_SHOULDER`**, off by default (`crates/strehl-edit/src/finish-switches.rs`,
  `hdr_shoulder()`): unset, empty, `channel` or `off` is today's per-channel shoulder; `hue` or `on`
  is the form `Hue`; `hue-lum` is the form `HueLum`; any other word is reported once and read as
  `channel`. Read once per process. Declared in `scripts/check-defaults.py`.
- **`image.rs`**: today's curve moved unchanged into `hdr_curve_channel`. `developed_sample` sends a
  colour with a channel over 1 to `hdr_curve_hue` when the switch is not `channel`; every other colour,
  and every colour with the switch off, takes the per-channel curve as before. `hdr_curve_hue`: the
  shoulder acts on the largest channel `m` (`t = curve(m)`, today's value of that channel), and the
  colour keeps one set of ratios: the look's ratios at white (`curve(v / m)` per channel) blended by
  a smoothstep over the first stop above white (`HUE_SHOULDER_STOPS = 1`) to the colour's own
  (`v / m`), times `t`. So the value equals today's at white, and from one stop over white has the
  developed colour's hue and saturation exactly. `Hue` keeps today's largest channel bit for bit, so
  the other channels, and the luminance, are lower than today's where today's per-channel shoulder
  lifted them. `HueLum` scales the same colour to the BT.709 luminance today's curve gives, which
  raises the largest channel instead.
- **Who follows the switch** (all through `developed_sample`, VERIFIED by reading and by the test
  below): the HDR AVIF export, the Web preset (an HDR file), the gain map's HDR side, the desktop's
  HDR view, `LinearImage::developed_pixel` and the learned snapshot's `developed_pixel`. So the
  adaptive analysis that reads `developed_pixel` follows it too (unlike lane qf-hdrneg's choice; the
  brief asks the developed pixel and the export to agree). The SDR view and the SDR exports never
  call `developed_sample`.
- **Tests**: `image.rs` `the_hue_shoulder_keeps_the_ratios_and_meets_today_at_white` (no switch
  read: the gap to today's value at white closes in proportion to the distance; the ratios from one
  stop over; `Hue` keeps today's largest channel bit for bit; `HueLum` keeps today's luminance; every
  non-negative channel non-decreasing in exposure over 1 to 21 times white for both forms; a grey is
  today's value; the switch's words). `tests/hdr-shoulder-hue.rs`, its own binary with the switch
  `hue`: `developed_pixel`, the learned snapshot's `developed_pixel` and the HDR view's float texture
  agree bit for bit, the HDR export's uncoded light (`gain_map_renditions`, BT.709 primaries) equals
  the developed value times reference white where in range, every colour under white is today's bit
  for bit, the four colours over white that are not grey move, the grey does not, and from one stop
  over white the u'v' hue is the developed colour's to 0.001 degrees; the SDR view's codes are
  `display_pixel`'s.
- **Research code** (not product): `src/qf-huekeep-tests.rs` (`qfk_dump`, ignored) and
  `examples/qf-huekeep-export.rs` (an export through `export_image` with a settings file, optionally
  of a pixel rectangle through an unrotated recipe crop). The scripts are in
  [qf-huekeep/scripts/](qf-huekeep/scripts/).

## Method

- **Builds** (`scripts/build.ps1`): release example and lib test binary, lean environment, NASM on the
  path, own target folder per build. Base: `05df41f7d` (main plus the harness), "Compiling
  strehl-edit" twice, exit 0 and 0; `base-export.exe` `4e740646...`, `base-tests.exe` `53c14960...`.
  Head: `8ea96083d`'s content (built from the worktree before the commit, `cargo fmt` already run),
  exit 0 and 0; the example rebuilt at `4d4b9ff1b` ("Compiling strehl-edit", exit 0);
  `head-export.exe` `33f44039...`, `head-tests.exe` `d5ec8957...`. `75b18ae07` changes a unit test
  only.
- **Inputs** (read only): the re-stacked masters in `C:\strehl-scratch\impl\restack\` (dragonfly,
  green scarab, glitter weevil, green-gold scarab) and the owner's butterfly master
  (`strehl-1796662060204-26336-0`, not re-stacked); each photograph's recipe copied from the library
  (unchanged since before its published export). The owner's presets read from a scratch copy of
  `export-presets.json`: **HDR** (AVIF, Rec.2020, HDR, quality 100, speed 2, full size) and **Web**
  (the same at speed 0, Mitchell to 2546 px, sharpening 0.5 / 0.8 px / 0.016). SDR settings for P7:
  sRGB AVIF at the Web size with the same sharpening (`sdr-web`), full-size 16-bit sRGB TIFF
  (`sdr-full`), full-size Display P3 TIFF (`p3-full`). Settings files in `scripts/settings/`.
- **The dump** (`qfk_dump`; `scripts/dump.ps1`): for every pixel of the staged master, `pre`, today's
  curve and five candidate forms computed by the harness, and the product's `developed_sample`, each
  carried to the export's light (Rec.2020 nits after `hdr_gamut`); written for every above-white
  pixel and every 32nd other; counts over every pixel (`tables/dump-meta/*.json`).
- **Hue** in CIE 1976 u'v' about D65, every colour taken through one BT.709 matrix (Rec.2020 light
  carried back by the exact inverse of the product's matrix), so a pure scaling reads 0
  (`scripts/hk.py`). Saturation is the u'v' distance from D65.
- **Decoding**: libavif 1.4.0 through imagecodecs, which applies the file's matrix and range.
- **Exports** (`scripts/exports.py`): one at a time, each after the quiet flag was checked and the
  idle probe showed `idle_s` of 300 or more and `wow=0`, each holding a ticket in the shared queue and
  then `gpu.lock`. Ledger with exit code, SHA-256 and probe line: `tables/exports-ledger.tsv`.

## 1. The defect on the base build, and the metric's controls (MEASURED)

**Controls first** (P9; `qfk_dump` with `QFK_MASTER=synth`, `scripts/controls.py`,
`tables/controls-synth.txt`): a cyan in sRGB above white, `(0.08, 0.6, 1) x k`, reads today's turn
-6.6 to -17.8 degrees and saturation 0.70 to 0.86 of `pre` (the per-channel shoulder turns it, as it
must); the dragonfly's glint colour (R:G:B over Y -0.416 : 1.328 : 1.870, the review's region median)
reads -9.7 to -10.3 degrees at Y 1 to 6. The same colours through a pure scaling read a largest turn
of 6e-14 degrees; a planted 10-degree rotation in u'v' reads 10.0000 on every patch; the six patches
under white are equal to today in every candidate arm bit for bit. A first version of the metric
failed its own scaling control (greys read 157 degrees and every colour 0.01 degrees) because it took
D65 from rounded constants and Rec.2020 through a second matrix; fixed before any number below.

**The defect, reproduced** (`base-tests.exe qfk_dump` on the re-stacked dragonfly, exit 0;
`scripts/glint.py`): on the P1 cores (89 155 pixels) today's median |turn| is **13.2 degrees**
(signed -12.3, toward green; p5 / p95 2.3 / 26.1), saturation 1.02 of `pre`; on the cyan glints from
Y 1 to 2 (43 125 pixels) 14.6 degrees, saturation 0.96. The review's 8 to 14 degrees reproduce. On
the decoded base HDR export the same core pixels read **(filled from the audit, section 4)**.

Every dump on the base build: the harness's own copy of today's curve equals the product on every
pixel of five masters (`own_curve_mismatch` 0), and the candidate forms equal today bit for bit on
every pixel with no channel over 1 (`forms_changed_under_white` 0).

## 2. The forms tried, and the choice (MEASURED on the dumps; choice ARGUED)

Five forms were computed by the harness on every above-white pixel of five pictures, before any
product code (`tables/glint-*.txt`, `tables/forms-*.txt`): `max0` (the look's ratios at white kept
all the way up), `hue1` (the blend over one stop, built as `hue`), `hue2` (over two stops), `lum1`
(`hue1` at today's luminance, built as `hue-lum`) and the review's `refY` (today's curve on the
luminance norm, every pixel). Dragonfly, median |turn| against `pre` / saturation against `pre` /
luminance against today:

| Set | today | max0 | hue1 (`hue`) | hue2 | lum1 (`hue-lum`) | refY |
| --- | --- | --- | --- | --- | --- | --- |
| P1 cores, Y 2 or more | 13.2 / 1.02 / 1 | 6.3 / 0.90 / 1.11 | 0.00 / 1.00 / 1.01 | 0.00 / 1.00 / 1.01 | 0.00 / 1.00 / 1 | 0.00 / 0.87 / 1.29 |
| cyan glints, Y 1 to 2 | 14.6 / 0.96 / 1 | 6.0 / 0.91 / 0.96 | 0.00 / 1.00 / **0.84** | 0.63 / 0.99 / 0.86 | 0.00 / 1.00 / 1 | 0.00 / 1.00 / 1.22 |
| in-gamut, Y 1 or more | 3.6 / 0.65 / 1 | 5.3 / 0.90 / 0.97 | 0.00 / 1.00 / 0.94 | 1.6 / 0.97 / 0.95 | 0.00 / 1.00 / 1 | 0.00 / 1.00 / 1.02 |
| all above white | 10.2 / 0.85 / 1 | 5.7 / 0.91 / 0.97 | 0.00 / 1.00 / 0.93 | 1.5 / 0.96 / 0.94 | 0.00 / 1.00 / 1 | 0.00 / 1.00 / 1.11 |

- `max0` fails P1: the look's own S-curve at white turns cyan by 6 to 10 degrees (synthetic patches
  too). So the ratios must leave the look's as the colour brightens; a blend is needed for
  continuity at white (a jump to the colour's own ratios at white would be a contour).
- `hue2` turns 0.6 to 1.6 degrees at the median where `hue1` turns none, and darkens about as much:
  `hue1` was kept.
- `refY` is brighter than today (cores 1.29) and whitens most at the peak (below); it is a
  reference, not a form for the shoulder alone, and it is not continuous with today at white.
- `hue1` against `lum1`: the same colour; `hue1` keeps today's largest channel and so lowers the
  luminance of saturated highlights (above-white pixels p5 / p50: dragonfly 0.70 / 0.93, weevil
  0.69 / 0.96, butterfly 0.73 / 0.95, green scarab 0.86 / 0.98, green-gold scarab 0.88 / 0.97; the
  dragonfly's glints from Y 1 to 2 0.84); `lum1` keeps today's luminance exactly and raises the
  largest channel instead (82 % of the dragonfly's above-white pixels more than 1 %, median +9.5 %).
  `hue` is the one that meets P4 as written; `hue-lum` fails its second sentence by design. Both
  are built; the pairs show `hue`, with one `hue-lum` pair on the dragonfly.

## 3. What the 1000-nit peak's gamut map does (MEASURED; the alternative not built)

`hdr_gamut` blends a colour outside 0 to the peak toward the grey of its luminance: in u'v' that
keeps the hue exactly and takes saturation away; a colour brighter than the peak can show must go
white. Dragonfly cyan glints by brightness of `pre` (`scripts/peak.py`, `tables/peak-dragonfly.txt`;
the numpy copy of the curves agrees with the dump to 0.004 nits): share whitened (saturation under
half of `pre`'s) / median luminance of the light:

| Cyan glint pixels | n | today | `hue` | `hue-lum` | `hue`, scaled to the peak (not built) |
| --- | --- | --- | --- | --- | --- |
| Y 2 to 4 | 28 104 | 0.2 % / 263 nits | 0.0 % / 247 | 0.0 % / 263 | 0.0 % / 247 |
| Y 4 to 8 | 34 906 | 0.0 % / 387 | 0.0 % / 403 | 0.0 % / 387 | 0.0 % / 396 |
| Y 8 or more | 26 145 | **43.6 % / 722** | **65.5 % / 830** | 50.7 % / 722 | 0.3 % / 549 |
| all cores, Y 2 or more | 89 155 | 12.9 % / 381 | **19.2 % / 398** | 14.9 % / 381 | 0.1 % / 385 |

- **What gets worse:** the brightest cores (Y 8 to 24 times white before the curve, 26 145 pixels,
  0.04 % of the frame) are whiter with `hue` than today: two thirds against under half. Today keeps
  more of them cyan by accident: its turn toward green raises a colour's luminance per unit of its
  largest channel, and its negative red, passed linearly, pulls the luminance down, so more of the
  colour fits under the peak. With `hue` the colour keeps its true ratios and is brighter (830 against
  722 nits), so the blend whitens it.
- The pixels sent over the peak before the map are no more than today's (dragonfly 33 756 against
  33 880 above-white pixels; `hue-lum` 30 369), so P4's last sentence holds.
- **An alternative at the peak, not built:** scaling a colour over the peak down until its largest
  channel is the peak keeps every core cyan (0.1 % whitened) but darkens the brightest cores to 549
  nits against today's 722, and makes a flat plateau where the blend keeps a gradient. That is a
  change to `hdr_gamut` for every picture, with its own cost; it is named here for the root, not
  built.

## 4. Whole-frame audit without the codec (MEASURED)

The harness wrote the light of today and of `hue` for every pixel of four pictures (`QFK_FULL`,
`head2-tests.exe` `cae9c34d...` built at `1786b0116`, switch `hue`; `scripts/dump-full.ps1`), and
`scripts/audit.py` compared them whole (`tables/audit-uncoded-*.txt`). This separates the curve from
the encoder, the weak point lane qf-hdrneg named. The decoded exports follow in section 5.

| | dragonfly | green scarab | butterfly | glitter weevil |
| --- | --- | --- | --- | --- |
| Above-white pixels | 0.65 % | 0.50 % | 1.99 % | 0.22 % |
| Every other pixel changed | 0 | 0 | 0 | 0 |
| dE ITP over above-white p50 / p95 / p99 | 16.4 / 40.5 / 61.8 | 5.6 / 19.8 / 27.4 | 13.9 / 45.3 / 56.6 | 8.2 / 34.8 / 44.6 |
| P1 cores: \|turn\| p50 today / `hue` (n) | 13.17 / 0.00 (89 155) | 12.85 / 0.00 (1 528) | 13.31 / 0.00 (20 273) | 10.61 / 0.00 (1 710) |
| In-gamut over 203 nits: \|turn\| p50, saturation, today / `hue` | 3.64, 0.65 / 0.00, 1.00 | 4.22, 0.96 / 0.14, 1.00 | 6.13, 0.82 / 0.00, 1.00 | 7.90, 0.82 / 0.27, 1.00 |
| Largest light, today / `hue` (nits) | 1000 / 1000 | 1000 / 1000 | 1000 / 1000 | 569 / 566 |
| Gamut map acted (above-white), today / `hue` | 96 857 / 56 093 | 193 689 / 163 566 | 275 636 / 229 012 | 4 229 / 2 628 |
| A channel at the peak, today / `hue` | 24 123 / **33 313** | 103 / **126** | 1 859 / **1 893** | 0 / 0 |
| A channel at 0 while lit over 1 nit, today / `hue` | 69 832 / 22 309 | 224 525 / 196 117 | 285 565 / 240 761 | 7 901 / 6 399 |
| P5a ratio of hue-step shares, white boundary | 0.98 | **1.33** | 0.78 | 1.04 |
| P5a ratio, gamut boundary | **1.18** | **1.59** | 0.71 | 0.93 |
| P5b Laplacian rms ratio, moved / white boundary | 0.89 / 0.93 | 0.96 / 0.95 | 0.90 / 0.90 | 0.92 / 0.92 |

**Are the new hue steps made by the curve, or shown by it?** `scripts/steps.py` counts the same
neighbour pairs (both above white, so `pre` is known) for `pre` itself
(`tables/steps-*.txt`): share of pairs with a hue step over 10 degrees, `pre` / today / `hue`:

| Pairs | dragonfly | green scarab | butterfly | glitter weevil |
| --- | --- | --- | --- | --- |
| all above white | 11.5 / 11.5 / 11.8 | 13.1 / **3.2** / 12.2 | 13.9 / 19.1 / 14.8 | 16.1 / 14.7 / **19.1** |
| gamut boundary | 4.2 / 3.4 / 4.2 | 12.8 / **2.2** / 11.9 | 11.7 / 13.3 / 12.1 | 14.2 / 19.8 / 14.5 |
| white boundary | 15.7 / 17.3 / 16.5 | 14.6 / 5.1 / 12.3 | 11.7 / 19.3 / 13.7 | 15.2 / 13.9 / **19.9** |

So where `hue` has more steps than today (dragonfly at the gamut boundary, green scarab
everywhere), it has about as many as the developed colour itself: today's per-channel shoulder was
pulling every highlight toward one hue and so hid the colour's own variation; `hue` shows it. On the
green scarab's yellow ridges this reads, at 4x in an SDR preview, as small orange flecks inside the
yellow cores that today renders an even lemon yellow (`preview/green-scarab-zoom.png` in scratch;
the owner pair below). The one place `hue` makes steps the colour does not have is the glitter
weevil's white boundary (19.9 % against 15.2 % in `pre` and 13.9 % today): the blend's weight
follows each pixel's own largest channel, so two neighbours a little apart in brightness take a
little different mixtures of the look's ratios and their own (ARGUED from the form; the size is
under the line, ratio 1.04).

## 5. Whole-frame audit of the decoded exports (MEASURED)

Base build against `hue`, the owner's HDR preset, full size, decoded (`scripts/audit.py`,
`scripts/overpeak.py`; `tables/audit-decoded-*.txt`, `tables/overpeak-*.txt`). The codec moves pixels
on its own: outside the above-white pixels dE ITP p95 0.76 to 0.90, p99 1.8, at most 8 or 9 codes.

| | dragonfly | green scarab | butterfly | glitter weevil |
| --- | --- | --- | --- | --- |
| P1 cores: \|turn\| p50, base / `hue` | 13.24 / **0.50** | 12.82 / 0.21 | 13.26 / 0.20 | 10.71 / 0.30 |
| Glints Y 1 to 2: \|turn\| p50 | 14.57 / 0.38 | 9.91 / 0.31 | 11.47 / 0.34 | 11.70 / 0.49 |
| In-gamut over 203 nits: \|turn\| p50, saturation | 4.72, 0.65 / 0.85, 0.99 | 4.31, 0.96 / 0.74, 1.00 | 6.13, 0.82 / 0.38, 1.00 | 8.18, 0.82 / 0.92, 1.00 |
| dE ITP over above-white p50 / p95 / p99 | 16.4 / 40.6 / 61.7 | 5.7 / 19.8 / 27.4 | 14.0 / 45.3 / 56.6 | 8.3 / 34.8 / 44.6 |
| P5a ratio: white / gamut boundary | 0.98 / **1.18** | **1.33 / 1.58** | 0.78 / 0.70 | 1.05 / 0.92 |
| P5b Laplacian rms ratio: moved / white boundary | 0.98 / 0.96 | 0.99 / 0.97 | 0.98 / 0.94 | 1.00 / 0.96 |
| A channel at the peak code, base / `hue` | 19 971 / **28 029** | 91 / **120** | 1 736 / **1 747** | 0 / 0 |
| A channel at code 0 while lit, base / `hue` | 59 752 / 24 990 | 982 064 / 962 264 | 687 077 / 659 344 | 87 793 / 86 937 |
| Codes over the peak's (769.1), base / `hue`; largest | 3 197 / 3 376; 775 / 775 | 3 / 6; 771 / 772 | 99 / 77; 772 / 772 | 0 / 0; 706 / 706 |
| Open ground (black, over 16 px from lit), not black with `hue` | 0 of 31 157 175 | 0 of 39 972 429 | no keyed ground (0 px) | 0 of 39 399 186 |
| Black pixels lost / gained (all near lit, codes 5 or less) | 34 232 / 34 012 | 1 105 / 993 | 41 / 37 | 4 532 / 4 623 |

The decoded files agree with the uncoded audit in every row; the codec adds a turn of 0.2 to 0.9
degrees at the median. The butterfly and weevil columns were added after the restart (exports
`d9909526...` and `d84c6eef...` at 23:00 and 23:10 on 2026-12-19, head build `33f44039...`).

`hue-lum` on the dragonfly, decoded, against the base (`2c22fe3a...`,
`tables/audit-decoded-hue-lum-dragonfly.txt`): P1 cores 0.47 degrees, glints 0.37; dE ITP over
above-white p50 / p95 / p99 12.2 / 32.3 / 42.9 (`hue` 16.4 / 40.6 / 61.7: closer to today because
the light is today's); P5a 0.98 / 1.16; P5b 1.01 / 1.01 (`hue` 0.98 / 0.96, so `hue-lum` adds a
little edge energy where `hue` removes some, both under the line); a channel at the peak code 24 929
(base 19 971, `hue` 28 029); a Rec.2020 channel rises over 1 nit on 94 % of above-white pixels
(`hue` 33 %); open ground 0 not black.

## 6. Off is today's bytes; the SDR exports with the switch on (MEASURED)

`scripts/identity.py` on the ledger (`tables/exports-ledger.tsv`, SHA-256 of every file):

| Picture | Preset | base | unset | `channel` | `hue` |
| --- | --- | --- | --- | --- | --- |
| dragonfly | HDR | `659f576c74716a2c` | equal | equal | `7726642dc638b35e` |
| dragonfly | Web | `09b333bcf1fed523` | equal | | |
| green scarab | HDR | `bbdd41f3fa7c1d3a` | equal | | `a2d859c905024326` |
| green scarab | Web | `a7ac78bd9f30602a` | equal | | |
| butterfly | HDR | `b37a5c163d56a229` | equal | | |
| butterfly | Web | `34f3a13f13e584b3` | equal | | |

Equal bytes mean equal decoded pixels. The base files equal earlier lanes' files of the same masters
and presets (dragonfly HDR `659f576c...`, the review of qf-hdrneg; butterfly HDR `b37a5c16...`, the
re-stack's candidate 20 command-line export, and the butterfly's SDR files `fb78163a...` and
`b04a5c4c...`, lane qf-hdrneg), so the example's path is the product's.

SDR exports with the switch `hue`, against the base (run after the restart, 23:59 on 2026-12-19 to
00:13 on 2026-12-20, in one batch on the root's word, `scripts/batch.py`, `tables/batch-*.txt`;
`tables/identity.txt`): **all nine equal, byte for byte.**

| Picture | `sdr-web` (sRGB AVIF, Web size) | `sdr-full` (sRGB TIFF) | `p3-full` (Display P3 TIFF) |
| --- | --- | --- | --- |
| dragonfly | `2f5639ca841e0b1c` equal | `8157d6b50a263371` equal | `cb63aa8f25b7995b` equal |
| green scarab | `41ab05eaa124c0c3` equal | `e3ec416e23744750` equal | `3fe54ad55738f2c1` equal |
| butterfly | `fb78163a767e9cfe` equal | `b04a5c4cacf92469` equal | `a3c6fa6380af8bdb` equal |

The batch was interrupted once by the owner's return (idle 0 s at 23:59:55 after five exports; the
lock was released and the rest waited until the owner had been away again for 648 s).

## 7. Checks (MEASURED; `scripts/checks.ps1`, `tables/checks-summary*.txt`)

Own target folder, lean environment, "Compiling strehl-edit" or "Checking strehl-edit" seen in each.

- `cargo test --locked -p strehl-edit --no-fail-fast`, switch unset: **exit 0**, every binary passed
  (`tests/hdr-shoulder-hue.rs` and `export-freeze` included).
- The same with `STREHL_HDR_SHOULDER=hue`: exit 101. Two failures: `export-freeze`
  (`option_free_exports_are_byte_identical_to_the_pre_p7_build`, first case to differ
  `placed-neutral-Srgb-Avif-true`, an HDR case: the test freezes today's HDR bytes, so the switch
  must change it) and `relief::tests::a_look_edit_keeps_the_field`, the known race of the relief
  cache (log Q58, fixed on main `ddf0decfb` after this base). The lib tests run again with the
  switch on: exit 0, 140 passed (`logs/check-test-hue-lib-rerun.log`).
- With `STREHL_HDR_SHOULDER=hue-lum`: exit 101, `export-freeze` only.
- `cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings`: exit 0.
  `cargo fmt -p strehl-edit -- --check`: exit 0. `cargo check --locked -p strehl-ui --all-targets`:
  exit 0. `cargo check --locked -p strehl-cli --lib --bins --tests`: exit 0.
- A first run found my own unit test wrong (it asked the form to meet today's value within 1e-5 at
  1 + 1e-4 above white; the form is continuous with a change of slope, gap about 0.21 times the
  distance from white); the test now checks that the gap closes. P8 below records the line as
  failed as written.
- `export-freeze` stops at its first differing case. A temporary listing copy, run after the restart
  (section 11, P6), shows every case: with `hue` and `hue-lum` exactly the six HDR AVIFs of the
  `placed` fixture differ, and the other 80 of 86 cases (every SDR file) are byte-identical.

## 8. The pass lines

| Line | Verdict | Evidence |
| --- | --- | --- |
| P1 glint hue, median \|turn\| on the dragonfly's cores 2.0 degrees or less | **PASS** | uncoded 0.00 (today 13.17); decoded 0.50 (base 13.24); MEASURED |
| P2 under white unchanged exactly | **PASS** | 0 of 301 M pixels changed, five masters, developed value and light (`product_changed_under_white`); MEASURED |
| P3 ground black, keyed grounds zero | **PASS** | uncoded: every pixel not above white is today's bit for bit (P2), so no ground pixel moves; decoded: open ground 0 not black on the three keyed pictures (dragonfly, green scarab, glitter weevil; 110 M pixels); black pixels lost and gained in equal numbers within 9 px of the subject, codes 5 or less, the codec; MEASURED |
| P4 peak; largest BT.709 channel not raised; rise stated; no more pixels sent over the peak | **PASS for `hue`, with one note; `hue-lum` FAILS the second clause by design** | no uncoded light over 1000 nits; decoded files of both arms hold codes up to 775 (about 1030 nits) from the codec, base 3 197 pixels, `hue` 3 376 on the dragonfly; `hue`'s largest BT.709 channel over today's on 0 pixels of five masters, `hue-lum` on 332 561 of 393 003 above-white pixels; over the peak before the map 33 756 against 33 880; rises in section 9; MEASURED |
| P5 no new contour, hue jump or clipped colour | **FAIL as written** (section 11: (a) mis-set, shown with `pre`; (c) a real cost) | (a) hue steps rise over a tenth at the gamut boundary on the dragonfly (1.18) and everywhere on the green scarab (1.33 to 1.59); they match the developed colour's own steps (section 4), today hid them; (b) Laplacian ratio 0.89 to 0.99, no contour (PASS); (c) more pixels with a channel at the peak (dragonfly 28 029 against 19 971, green scarab 120 against 91), fewer at 0 while lit; MEASURED |
| P6 developed pixel and export agree; tests pass on and off | **PASS for the agreement; FAIL as written for the tests on** (section 11: mis-set, only the six frozen HDR hashes of the baseline fixture differ) | `tests/hdr-shoulder-hue.rs` passes (four readers bit for bit); off every test passes; on, `export-freeze` fails because it freezes today's HDR bytes, and the relief race once; MEASURED |
| P7 off byte-identical; SDR byte-identical on | **PASS** | off: HDR and Web of three pictures equal the base (unset), dragonfly HDR also with `channel`; on: nine SDR files of three pictures equal the base; section 6; MEASURED |
| P8 continuity and order | **FAIL as written for the continuity tolerance**, order and grey PASS (section 11: not mis-set; a real change of slope at white, no contour measured) | gap 0.21 times the distance from white (2.1e-5 at 1 + 1e-4 against a line of 1e-5); continuous, a change of slope; no contour found at the white boundary (P5b); order non-decreasing on 4 000 steps, five colours, both forms; a grey is today's bit for bit; MEASURED |
| P9 the metric's controls | **PASS** | section 1; MEASURED |

## 9. What got worse, where, and how much

- **The brightest glint cores go whiter** (dragonfly, `pre` Y 8 or more): two thirds whitened
  against under half today; 0.04 % of the frame. Cause: the peak's gamut map acting on a truer,
  brighter colour (section 3). Owner pair 2 (the dragonfly window with the most cores whitened by
  `hue` and not today, 3.7 % to 6.9 %) and pair 1 show it.
- **Saturated highlights are dimmer**: luminance of above-white pixels, median 0.93 to 0.98 of
  today, the dimmest twentieth 0.69 to 0.88 by picture; the dragonfly's glints from Y 1 to 2 at 0.84.
  `hue-lum` removes this and raises the largest channel instead (median +9.5 % on the dragonfly).
  Owner pairs 2 (the dragonfly's most dimmed window, median 0.87) and 7 (the butterfly's most dimmed
  window, median 0.80); pair 8 is pair 1's window with `hue-lum`.
- **The colour's own variation shows**: on the green scarab the highlight hue steps return to the
  developed colour's (12 % of pairs against today's 3 %); orange flecks in yellow cores. Owner pair 3.
- **The blend makes hue grain just above white** (section 11): glitter weevil 1.31 times `pre`'s
  steps at the white boundary, butterfly 1.17. Owner pairs 6 and 4 (each picture's window with the
  most such steps).
- **More pixels touch the peak** (a channel exactly at 1000 nits after the blend): dragonfly +40 %,
  green scarab +32 %, butterfly +2 %; and a channel of Rec.2020 light can rise a long way against
  today: largest rises 253 to 998 nits; a rise of more than 1 nit on 12 to 36 % of above-white
  pixels by picture. Cause, read on the dump: today passes a negative red linearly, and
  the peak's map then darkens or whitens the colour; `hue` scales the negative red with the other
  channels, so colours outside Rec.2020 that today came out at 55 to 150 nits come out at 350 to
  900 nits, and very bright ones that today kept a cyan cast at the peak go white. (Example pixels in
  `tables/audit-uncoded-dragonfly.txt`, "largest rise".)
- **In-gamut highlights are more saturated** than today everywhere (the green-gold scarab's
  highlights 0.63 of the master's saturation today, 1.00 with `hue`). Whether that is better is
  the owner's call; the review of qf-hdrneg found today's in-gamut look already boosts saturation in
  the mid-tones by 1.15 to 1.23, so `hue` gives highlights less boost than the mid-tones get, today
  gives them a loss.

## 10. Not checked

- What the owner sees on the HDR display: every visibility statement is UNVERIFIED. The previews I
  looked at are SDR, scaled so 600 or 1000 nits is white.
- The desktop: not started. That its HDR view follows the switch is read from the code and pinned by
  the integration test on `render_display_region_mode`.
- The gain-map file ("Both in one file"): its HDR side goes through `developed_sample` (DERIVED from
  the code); not exported.
- The adaptive suggestions read `developed_pixel`, so with the switch on they can shift a little
  where a picture has many above-white pixels; not measured.
- The green-gold scarab's ladder arm and the harlequin, lycorma and moth were not exported.
- No timings (none allowed). Off adds one comparison of three channels per pixel and, above
  white, one read of a `OnceLock` (ARGUED).
- Hue is judged against `pre`, the developed colour. Whether `pre` is the specimen's colour is not
  shown here (the re-stack review read the dragonfly's cyan from the RAWs).

## 11. P5, P6 and P8 after their results: mis-set line or real cost

Written after the results, on the root's question of 22:21. The lines above stand as written and
their verdicts in section 8 are not changed; this section says, for each failure, whether the line
was set wrong (shown with an input that makes it fail for a form it should pass) or whether the
result is a real cost of the change, and what the owner would see of it. Readings set here, after the
results, are marked as such and are not verdicts.

**P5 (a), hue steps against today: the line was mis-set (MEASURED, `scripts/p5pre.py`,
`tables/p5pre.txt`).** The input that shows it is `pre` itself. In neighbour pairs where both pixels
are a stop or more over white, the weight of `hue` is 1, and its light has `pre`'s hue angle to within
8e-5 degrees (the peak's map keeps the angle; measured on every such pixel of four pictures). So any
form that does what P1 asks scores `pre`'s share of steps there, whatever else it does, and the line
compares that with today's, which hides the colour's own variation:

| Pairs, both a stop over white | pre | today | `hue` | `pre` / today (what any hue-keeping form gets) |
| --- | --- | --- | --- | --- |
| dragonfly | 8.56 % | 7.32 % | 8.56 % | **1.17** |
| green scarab | 11.70 % | 1.97 % | 11.70 % | **5.95** |
| butterfly, gamut boundary | 11.49 % | 6.46 % | 11.49 % | **1.78** |
| glitter weevil | 18.03 % | 17.46 % | 18.03 % | 1.03 |

The line fails `pre` by 1.17 to 5.95 against a limit of 1.10, so it cannot tell a step the curve makes
from one it stops hiding. The measure itself works: today against itself reads 1.00, and a planted
15-degree turn on a random 5 % of above-white pixels reads 1.30 to 3.19 times `pre`'s share. (These
pairs are `steps.py`'s, both pixels above white, a subset of P5a's dilated masks.)

Read against `pre`'s own share instead (a reading set after the result, not a verdict), one **real
cost** is left: steps the blend makes over the first stop above white, where the weight follows each
pixel's own largest channel. White boundary, `hue` against `pre`: glitter weevil 19.92 % against
15.22 % (1.31), butterfly 13.68 against 11.71 (1.17), dragonfly 1.05, green scarab 0.85. The owner
would see it, if at all, as fine hue grain at the edge of a highlight. Pairs 4 (butterfly, the window
with the most such steps) and 6 (glitter weevil, likewise) show it. Whether it is visible: UNVERIFIED.

The green scarab's orange flecks are **a real result of the change**, not of the line: they are
`pre`'s own steps (11.70 % in `pre`, 1.97 % today). Whether they are the specimen's colour or noise the
curve no longer hides is not shown; pair 3 shows them.

**P5 (c), more pixels with a channel at the peak: a real cost** (not mis-set). A colour that keeps its
ratios is brighter at the peak than today's turned colour, so the peak's blend whitens more of the
brightest cores (section 3). The same pixels: dragonfly 19 971 to 28 029 decoded. A different peak map
(scale to the peak, section 3) would avoid it at a cost in light; not built. The owner would see the
brightest glint cores a little whiter: pair 2 (window with the most cores whitened by `hue` and not
today: 3.7 % to 6.9 % of its above-white pixels) and pair 1. Pixels with a channel at 0 while lit fall
(dragonfly 59 752 to 24 990).

**P6, "tests pass with the switch on": the line was mis-set (MEASURED).** Input: a temporary copy of
`tests/export-freeze.rs` that lists every case instead of stopping at the first
(`scripts/freeze-list.py`, `scripts/freeze-list.ps1`, copy kept as
`C:\strehl-scratch\impl\qf-huekeep\scripts\qf-huekeep-freeze-list.rs` in scratch, removed from the
tree after the run; "Compiling strehl-edit" seen;
`tables/freeze-list-*.txt`). Unset: 0 of 86 cases differ. With `hue` and with `hue-lum`: exactly 6
differ, the six HDR AVIFs of the `placed` fixture, the only fixture with a display baseline and so the
only one the shoulder acts on. The six HDR AVIFs without a baseline, all 72 SDR files and both
coverage files are byte-identical. A byte freeze of HDR files that pass through the shoulder must fail
for every form that changes the light above white, which P1 requires; the line asked for something no
passing form could give. What it should have said: every test passes except those six frozen hashes,
which must change; that holds. The owner sees nothing of it. If the switch ever becomes the default,
those six hashes are recorded again on purpose, as GT3 and the HDR gamut blend did.

**P8, the continuity tolerance: not mis-set; a real property of the form, small on screen (MEASURED
on the numpy copy, `scripts/p8.py`, `tables/p8.txt`).** The line could be met: a variant that blends
from today's per-channel value to the colour's own ratios (`c1`, numpy only, not built) closes the gap
as d squared (0.000 d at 1 + 1e-4, against 0.17 to 0.34 d for `hue` on five colours) with the same
P1 score (0.00 degrees) and the same luminance on the dragonfly's cores. But `c1` fails the same
line's order clause: channels fall with rising exposure on three of five colours (67 to 70 of 4 000
steps). So of the two forms tried, neither meets all of P8; `hue` keeps order and has a change of
slope at white. Its size in the export: along an exposure ramp through white, a weaker channel's PQ
code slope drops at white by up to 0.062 codes per 0.1 % of exposure (butterfly green, from 0.107),
a corner and no jump; elsewhere on the ramp the slope changes by under 0.001. In the pictures, P5 (b)
found the Laplacian at the white boundary 0.90 to 0.97 of today's, uncoded and decoded: no contour.
The owner would see, at most, a highlight's colour starting to hold its saturation at white more
abruptly than today's curve lets it fade; no pair isolates it, and its visibility is UNVERIFIED.

## 12. For a reviewer to attack

1. **The reference.** Every hue line is against `pre`. A form that keeps `pre`'s ratios scores 0 by
   construction. Is `pre`'s hue above white the right target, given that today's look turns hue
   1 to 5 degrees in the mid-tones on purpose (the in-gamut patches of the controls)?
2. **The blend over one stop.** It makes hue depend on brightness between 1 and 2 times white; the
   glitter weevil's white boundary has more hue steps than its colour. Is one stop right, and is a
   smoothstep on log2 of the largest channel the right weight?
3. **The peak.** The brightest cores whiten more. Is the blend toward grey the right map for a
   hue-kept colour, and would a mix of scaling and blending do better at the cost of light?
4. **P5's hue steps.** I read the extra steps as the colour's own (they match `pre`); check whether
   they are noise the curve now shows (the green scarab's flecks), and whether the owner sees them.
5. **`hue` against `hue-lum`.** `hue` dims; `hue-lum` raises channels. Which one is closer to what
   the owner wants, and should the luminance be today's at all, given today's luminance of an
   out-of-gamut cyan is pulled down by its linear negative red?
6. **Section 11's rulings are mine.** The `pre` input for P5 (a) and the freeze listing for P6 are
   evidence that those lines were mis-set; the reading against `pre`'s steps was set after the
   result. Check whether the steps P5 (a) counts against `pre` are what the owner would call a
   defect, and whether a form exists that meets all of P8 (the `c1` variant meets the continuity and
   fails the order on three of five colours; numpy only).

## State at the stop of 2026-12-19

Stopped at about 22:10 on the root's word (the owner is restarting the PC; quiet flag up). Nothing of
this lane is running; no render lock held; my queue tickets removed. No build or export was in flight
at the stop (none had started since 21:37: the owner was at the PC). Code compiles: head release
builds and the crate's debug tests built and ran at `75b18ae07`; `1786b0116` changed the ignored
harness only and its release lib test binary built (exit 0).

**Done and proven** (sections 1 to 8): the switch and both forms; P1, P2, P9 pass; P7 off proven on
three pictures (HDR and Web, unset; HDR `channel` on the dragonfly); uncoded whole-frame audits of
four pictures; decoded audits of the dragonfly and the green scarab; checks; four owner pairs with
`captions.txt` (dragonfly x2, green scarab, butterfly) in `qf-huekeep/owner-pairs/`.

**Not done** (the exports were queued and never ran):
- With the switch `hue`: HDR exports of the butterfly and the glitter weevil (their decoded audits,
  and P3's keyed-ground check on the weevil); `hue-lum` HDR of the dragonfly.
- P7's SDR half: `hue` exports `sdr-web`, `sdr-full`, `p3-full` of dragonfly, green scarab and
  butterfly, to compare with the base files already made (base `p3-full` of the butterfly also
  missing). Section 6's line "filled below when run" and P7's "pending" wait on these.
- Owner pairs still to make: green-gold scarab (4800, 4224, 384) today and `hue` (the in-gamut
  saturation case: 0.63 of the master's saturation today, 1.00 with `hue`), and the dragonfly
  (5952, 2496) with `hue-lum`.
- `hue` exports at the Web preset (optional: they only show the Web file changes with the switch).
- Not yet in the record: a top "In short" section, and the final hand-back.

**Next steps** (each export only with no quiet flag and the idle probe at `idle_s` 300 or more and
`wow=0`; `exports.py` waits for both and takes the queue and the lock itself; it skips files that
exist):

```
cd C:\strehl-scratch\impl\qf-huekeep
python scripts\exports.py hue:butterfly:hdr hue:glitter-weevil:hdr base:butterfly:p3-full hue:dragonfly:sdr-web hue:green-scarab:sdr-web hue:butterfly:sdr-web hue:dragonfly:sdr-full hue:green-scarab:sdr-full hue:butterfly:sdr-full hue:dragonfly:p3-full hue:green-scarab:p3-full hue:butterfly:p3-full
python scripts\exports.py unset:green-gold-scarab:hdr:4800,4224,384,384 hue:green-gold-scarab:hdr:4800,4224,384,384 hue-lum:dragonfly:hdr:5952,2496,384,384 hue-lum:dragonfly:hdr
python scripts\identity.py
python scripts\audit.py decoded-butterfly exports\base\butterfly-hdr.avif exports\hue\butterfly-hdr.avif full-butterfly > tables\audit-decoded-butterfly.txt
python scripts\audit.py decoded-glitter-weevil exports\base\glitter-weevil-hdr.avif exports\hue\glitter-weevil-hdr.avif full-glitter-weevil > tables\audit-decoded-glitter-weevil.txt
python scripts\overpeak.py exports\base\glitter-weevil-hdr.avif exports\hue\glitter-weevil-hdr.avif
```

Then copy the new pairs into `owner-pairs\` (names `<picture>-x<x>-y<y>-384-today.avif` and
`-hue.avif`, `-hue-lum.avif`), add their captions, run `scripts\sync.ps1`, fill sections 5, 6 and 8,
write "In short", commit with `git commit -F <file> -- <paths>` (`git add -f` for the PNG heat maps).

**Paths in scratch that matter** (`C:\strehl-scratch\impl\qf-huekeep\`): `bin\` (base, head and
head2 binaries), `target-base\`, `target-head\`, `target-test\` (build folders), `dump\` (the dumps,
with the whole-frame `full-*-full-*.f32` light, about 7 GB), `exports\base\`, `exports\unset\`,
`exports\channel\`, `exports\hue\` (full exports), `crops\` (the pair files), `recipes\`,
`settings\`, `presets\` (scratch copies of the owner's presets), `logs\` (ledger, build and check
logs), `tables\`, `heat\`, `preview\` (SDR previews for orientation), `owner-pairs\`.

## Resumed after the restart (22:21 on 2026-12-19 to about 00:20 on 2026-12-20)

On the root's word after the restart. Every item of the open list above is done:
- the `hue` HDR exports of the butterfly and the glitter weevil and their decoded audits (section 5;
  P3 on the weevil passes);
- the `hue-lum` HDR export of the dragonfly and its audit (section 5);
- the green-gold scarab pair and the `hue-lum` pair;
- the nine SDR byte proofs with the switch on (section 6; P7 passes).

Also added, on the root's question:
- section 11, which rules on whether P5, P6 and P8 were mis-set or are real costs;
- two more cost pairs, so that each cost named has a pair: glitter weevil hue grain (pair 6) and
  butterfly dimming (pair 7);
- captions 2 and 4 now name the costs those pairs show.

The SDR exports and the last four crops ran in one ticket and one hold of the render lock, on the
root's word ("at most 8 minutes"). The owner's return at 23:59:55 split the batch in two: holds of
29 s and 142 s, the lock released between them.

No build of product code was made after the restart. The one build was the temporary listing copy
of `export-freeze` (section 11, P6), in `target-test`. It was removed from the tree after the run.

Nothing of this lane is running, and it holds no lock and no ticket. Nothing outside the worktree
and scratch was changed, apart from my own queue tickets, which are gone.

Scratch keeps everything (about 7 GB of dumps, the full exports, the builds) until the root says.

## Round 2: a hue-keeping form at today's light (`hue-light`)

The root's brief of about 01:05 on 2026-12-20, after the review (`impl/qf-review-huekeep`, head
`6b1804fe3`, `reviews/qf-huekeep.md`). Build a further value of the same switch, off by default,
with the existing values unchanged. It combines the review's clamped luminance target (section 5
of the review) with its two-stop hand-over from today's own ratios (`r2`, review section 3), so that
the owner can judge the hue at today's light.

**The form, as specified** (taken from the review, not changed). `v` is the developed colour with a
channel over 1, `m` its largest channel, `curve` today's per-channel curve, and `Y` the BT.709
luminance.
- `tv = curve(v)` per channel (today's value, a negative channel passed linearly); `t = curve(m)`.
- `w = smoothstep(log2(m) / 2)`, so the hand-over takes two stops.
- `base = tv (1 - w) + (v / m) t w`: today's own ratios at white, the developed colour's from two
  stops over.
- `k = max(1, Y(max(tv, 0)) / Y(max(base, 0)))`: the light of today's value with negative channels
  clamped to 0, never below the colour's own.
- The output is `base k`.

### Pass lines for `hue-light`

Written at about 01:20 on 2026-12-20, before any number for this form (numpy or product). The
measures are my scripts and the review's (`rev.py`, `order.py`, `col.py`, copied read-only into
scratch).

- **H1, glint hue.** On the dragonfly's P1 cores (decoded, u'v'), the median |turn| against `pre` is
  2.0 degrees or less. The turn on the cores of the other four pictures is reported, as is what
  the form gives back against `hue`.
- **H2, light.** On each of five pictures (dragonfly, green scarab, glitter weevil, butterfly,
  green-gold scarab), in the decoded HDR export: no more than 2 % of above-white pixels have under
  0.8 of today's light, and the median is 0.98 or more.
- **H3, no specks.** Uncoded, every pixel of the five dumps: no above-white pixel has under 0.25 of
  today's light.
- **H4, order on real colours.** On 2 000 random above-white colours of each of the five pictures,
  ramped from white to 21 times white, no positive channel falls.
- **H5, continuity (P8 as written).** The gap to today at 1 + 1e-4 is under 1e-5 relative on the
  lane's and the review's synthetic colours and on the real ones of H4. A grey is today's bit for
  bit.
- **H6, under white.** 0 pixels changed, uncoded, five pictures.
- **H7, ground.** Open ground (black today, over 16 px from lit) stays black in the decoded exports
  of the keyed pictures.
- **H8, untouched files.**
  - Unset with the new build: the dragonfly's HDR and Web files are the base bytes.
  - With `hue-light`: the nine SDR files of section 6 are the base bytes.
  - With `hue-light`: the Web preset (an HDR file) changes, and that is stated.
- **H9, agreement.** With the switch on, `developed_pixel` (the image's and the learned snapshot's),
  the HDR view and the export's light agree bit for bit (a test). The decoded export equals the
  dump's product light to the codec. `cargo test` passes unset. With `hue-light`, only the six
  frozen HDR cases of `export-freeze` differ (listing copy).
- **H10, peak.** On the dragonfly, no more pixels with a channel at the peak code than `hue`'s
  (28 029), and the cores whitened (the review's Oklab measure) no more than `hue`'s (21.1 %).
- **H11, rim.** Cores against their own rim (the review's test): on the dragonfly, green scarab and
  butterfly, 15 degrees or less (today 20.1 to 22.3, `hue` 10.5 to 12.1). The weevil is reported
  and explained.
- **H12, hue grain.** First stop over white, the weevil's share of hue steps over 10 degrees (the
  review's measure) is no more than `hue`'s (16.1 %).

### What was built (round 2)

Commit `48fa3c21e`, on the pass lines' commit `0a79c7a22`.
- `STREHL_HDR_SHOULDER=hue-light` is read as `HdrShoulder::HueLight` and goes to
  `hdr_curve_hue_light` (`image.rs`), the form above. Two choices on how it is written, neither
  changing the value:
  - The hand-over is written `today + (v / m t - today) w`, so that a grey, and the largest
    channel, are today's value bit for bit.
  - The scale is applied only when today's clamped luminance is higher, which is the review's
    `max(1, ...)`.
- `unset`, `channel`, `hue` and `hue-lum` are unchanged.
- New tests:
  - the unit test `the_light_shoulder_keeps_today_s_light_and_meets_today_smoothly`: the gap under
    1e-5 at 1 + 1e-4 and 1 + 1e-3, never less clamped light than today, the colour's ratios from
    two stops, order over 4 000 steps on eight colours, greys bit for bit, the word;
  - `tests/hdr-shoulder-hue-light.rs`: every reader agrees bit for bit with the switch on, colours
    under white are unchanged, six colours move, greys do not, never less light, and the hue is
    kept from two stops.
- The harness maps the value to the product's arm. `check-defaults.py` notes the value.
- Builds (`scripts/build.ps1 head3`, worktree at this content before the commit): "Compiling
  strehl-edit" twice, exit 0 and 0. `head3-export.exe` `a92b6c3e...`, `head3-tests.exe`
  `0d37e017...`.

### Checks (round 2; `scripts/checks-r2.ps1`, `logs/checks-r2-*.log`)

- `cargo test --locked -p strehl-edit --no-fail-fast`, switch unset: exit 0, every binary passed,
  the two new tests included. The relief race did not fire.
- clippy `-D warnings`, `fmt --check`, check strehl-ui, check strehl-cli: exit 0 each.
- The listing copy of `export-freeze` (made, run, removed; "Compiling strehl-edit" seen):
  - unset: 0 of 86 cases differ;
  - `hue-light`: exactly the six HDR AVIFs of the `placed` fixture differ, as with `hue`.

### Uncoded, every pixel (the product's arm; `scripts/r2_uncoded.py`, `tables/r2-uncoded.txt`)

Dumps of the five pictures with the switch `hue-light` (`scripts/dump-r2.ps1`, `head3-tests.exe`,
exit 0 each). The numpy copy (`scripts/light_np.py`) agrees with the product's light to 0.004 nits.
So the numpy order test over ramps stands for the product (DERIVED).

| | dragonfly | green scarab | glitter weevil | butterfly | green-gold scarab |
| --- | --- | --- | --- | --- | --- |
| Pixels changed under white (every pixel) | 0 | 0 | 0 | 0 | 0 |
| Light / today above white, p0.1 / p5 / p50 | 0.995 / 1.000 / 1.000 | 1.000 / 1.000 / 1.001 | 0.997 / 0.999 / 1.000 | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |
| Share under 0.8 of today: `hue` / `hue-light` | 19.9 % / 0 | 1.2 % / 0 | 17.2 % / 0 | 14.6 % / 0 | 1.7 % / 0 |
| Under 0.25 of today (specks) | 0 | 0 | 0 | 0 | 0 |
| Order: real colours that fall over 1..21 times white (2 000 each) | 0 | 0 | 0 | 0 | 0 |
| Gap at 1 + 1e-4, worst real colour | 9.6e-10 | 9.0e-10 | 9.4e-10 | 9.2e-10 | 9.6e-10 |
| Cores Y 2 or more: \|turn\| today / `hue` / `hue-light` | 13.17 / 0.00 / 0.00 | 12.85 / 0.00 / 0.02 | 10.61 / 0.00 / 0.53 | 13.31 / 0.00 / 0.00 | 11.27 / 0.00 / 0.00 |
| Glints Y 1 to 2 | 14.62 / 0.00 / **1.29** | 9.95 / 0.00 / **4.11** | 11.69 / 0.00 / **3.01** | 11.50 / 0.00 / **4.32** | 10.45 / 0.00 / 1.67 |
| All above white | 10.20 / 0.00 / **2.48** | 3.85 / 0.00 / 1.20 | 9.39 / 1.78 / **6.35** | 6.61 / 0.10 / 2.28 | 2.26 / 0.00 / 0.45 |
| A channel at the peak: today / `hue` / `hue-light` | 24 079 / 33 241 / **44 056** | 103 / 122 / 153 | 0 / 0 / 4 | 1 854 / 1 886 / 2 363 | 112 / 89 / 501 |
| Cores Y 8 or more whitened: today / `hue` / `hue-light` | 43.6 / 65.5 / **76.8 %** | | | 25.7 / 27.6 / 29.4 % | |

On the synthetic colours, the lane's and the review's ten: the gap at 1 + 1e-4 is 9.3e-10 (line
1e-5), no colour falls, and greys are today's bit for bit.

**The hue gain given back, by brightness** (coloured above-white pixels, median \|turn\| against
`pre`, today / `hue` / `hue-light`, dragonfly):

| Stops over white | today | `hue` | `hue-light` |
| --- | --- | --- | --- |
| 0 to 0.5 | 7.62 | 4.22 | 7.26 |
| 0.5 to 1 | 10.34 | 0.66 | 6.90 |
| 1 to 1.5 | 12.13 | 0.00 | 3.49 |
| 1.5 to 2 | 12.93 | 0.00 | 0.38 |
| 2 and over | 12.2 to 13.8 | 0.00 | 0.00 |

The other pictures follow the same pattern.
- **What is given back:** most of the gain in the first stop and a half over white, where today's
  turn is handed over slowly. The two-stop hand-over starts from today's own ratios, so near white
  it is today's hue.
- **What is kept:** from about 1.5 stops over white, `hue-light` keeps the gain in full.
- **What it costs:** more pixels reach the peak, and more of the brightest cores are whitened than
  even with `hue`. Keeping today's light raises the largest channel (dragonfly median 1.05 times
  today's), and the peak's blend then whitens more.

### Decoded exports (round 2; the review's `rev.py`, my copy with `hue-light` as the "on" file)

The owner's HDR preset, full size. Off is the base file, except for the green-gold scarab, where it
is the new build's unset export (`2db2400a...`, equal to the review's unset file of that picture).
Five exports with `hue-light`: butterfly `bc02b6f6...`, green-gold scarab `e21e51ce...`, dragonfly
`2686a08a...`, green scarab `e14a8e2b...`, glitter weevil `4b46b02e...`
(`tables/r2-rev-*.txt`, `tables/exports-ledger.tsv`).

| Decoded, against `pre` (u'v'), today / `hue` / `hue-light` | dragonfly | green scarab | glitter weevil | butterfly | green-gold scarab |
| --- | --- | --- | --- | --- | --- |
| Cores Y 2 or more, \|turn\| p50 | 12.78 / 0.50 / **0.53** | 12.82 / 0.21 / 0.37 | 10.71 / 0.30 / 0.85 | 13.26 / 0.20 / 0.27 | 11.05 / - / 0.31 |
| Glints Y 1 to 2 | 14.57 / 0.38 / **1.34** | 9.91 / 0.31 / **4.19** | 11.70 / 0.49 / **3.06** | 11.48 / 0.34 / **4.34** | 10.63 / - / 1.69 |
| All coloured above white | 10.65 / 0.73 / 2.78 | 3.85 / 0.61 / 1.40 | 9.47 / 1.84 / **6.43** | 6.60 / 0.45 / 2.28 | 3.03 / - / 1.13 |
| Cores against their rim (Oklab), `pre` 11.5 / 10.5 / 15.6 / 11.9 / 33.0 | 22.33 / 11.33 / 11.72 | 20.12 / 10.54 / 10.77 | **11.17 / 15.55 / 15.09** | 20.95 / 12.06 / 12.25 | 42.17 / - / 33.48 (n 115) |
| Light / today, above white, p5 / p50: `hue`; `hue-light` | 0.70 / 0.93; **0.99 / 1.00** | 0.86 / 0.98; **0.99 / 1.00** | 0.69 / 0.96; **0.99 / 1.00** | 0.73 / 0.95; **0.99 / 1.00** | -; **0.99 / 1.00** |
| Share under 0.8 of today | 0 / 20.0 % / **0** | 0 / 1.2 % / **0** | 0 / 17.2 % / **0** | 0 / 14.6 % / **0** | 0 / - / **0** |
| A channel at the peak code | 19 971 / 28 029 / **36 820** | 91 / 120 / 147 | 0 / 0 / 5 | 1 736 / 1 747 / 2 186 | 98 / - / 374 |
| Cores whitened (Oklab C/L under half of `pre`'s) | 13.7 / 21.1 / **26.1 %** | 0 / 0 / 0 | 0 / 0 / 0 | 1.7 / 1.9 / 2.0 % | 0 / - / 0 |
| Hue steps over 10 degrees, first stop (Oklab), `pre` 12.4 / 10.3 / 13.7 / 11.4 / 14.4 | 12.0 / 11.7 / 11.9 | 3.1 / 8.2 / 5.4 | 10.7 / 16.1 / **14.7** | 18.4 / 12.5 / 15.1 | 15.5 / - / 16.1 |
| Open ground made non-black | 0 of 31.8 M | 0 of 40.1 M | 0 of 39.5 M | no keyed ground | 0 |

(No full `hue` export of the green-gold scarab was made in this lane, hence the dashes.)

- **The export is the developed pixel.** Decoded `hue-light` against the product's developed light
  on every above-white pixel: p50 1.04 PQ codes, max 6.2 on the dragonfly (base against today's:
  1.05 / 7.1); butterfly 1.03 / 6.2 (`scripts/export_vs_dev.py`,
  `tables/r2-export-vs-developed.txt`).
- **Untouched files.** With the new build, unset gives the base bytes:
  - dragonfly HDR `659f576c...` and Web `09b333bc...`;
  - green-gold scarab HDR `2db2400a...`, the review's file;
  - four unset crops equal the earlier unset crops byte for byte.

  With `hue-light`, the nine SDR files of section 6 are the base bytes. The Web preset, an HDR
  file, changes: `7c7ae258...` against `09b333bc...`.
- **Controls** (`rev.py`): under white, on against off, median turn 0.000 in all three spaces (the
  codec moves 23 % of lit codes). A planted 10-degree Oklab rotation reads 10.00. The uncoded
  difference under white is exactly 0.

**What `hue-light` gives back.** On the cores it keeps all of `hue`'s gain: 0.3 to 0.9 degrees
against `hue`'s 0.2 to 0.5, today 10.7 to 13.3. On the glints from 1 to 2 times white it keeps 60 to
93 % of the gain: 1.3 to 4.3 degrees against `hue`'s 0.3 to 0.5, today 9.9 to 14.6. Over all
coloured above-white pixels, measured as the share of today's turn that `hue` removes and
`hue-light` also removes:

| dragonfly | green scarab | butterfly | green-gold scarab (uncoded) | glitter weevil |
| --- | --- | --- | --- | --- |
| 79 % | 76 % | 70 % | 83 % | 40 % |

The given-back part is the first stop and a half over white (the table by brightness above). There
the two-stop hand-over still carries today's own turn. That is the price of meeting P8, and of
starting from today's ratios, not the look's at white.

**The glitter weevil and the rim test.** Today's cores sit 11.2 degrees from their rim, closer than
`pre` (15.6), `hue` (15.5) or `hue-light` (15.1). The signs show why:
- On the weevil, today turns the cores toward their rim: Oklab, `pre` -11.0 against the rim,
  today -4.8.
- On the other three pictures, today turns them away by about as much again: dragonfly -10.8 to
  -22.0, green scarab +10.2 to +20.1, butterfly +10.1 to +20.4.

So the rim test rewards today wherever today's turn happens to point at the rim. On the weevil it
does. On the weevil, `pre` itself sits far from its rim: 15.6 degrees for the cores and 22.1 for all
coloured above-white pixels, against 10 to 12 on the other pictures. Its scales' bright centres
differ in colour from their edges in the master itself (iridescent scales; ARGUED, not shown from
the RAWs). Any form that keeps the master's colour must lose this test there. `hue-light` loses it
by a little less than `hue`, because it keeps more of today's turn in the first stop and a half.
The rim is no better a reference than `pre` on this picture. Whether the weevil's cores should look
like their edges is the owner's call (UNVERIFIED on a display).

### Pass lines for `hue-light`

| Line | Verdict | Evidence |
| --- | --- | --- |
| H1 glint hue, dragonfly cores 2.0 degrees or less | **PASS** | 0.53 decoded u'v' (today 12.78, `hue` 0.50); other pictures 0.27 to 0.85; MEASURED |
| H2 light, under 0.8 at most 2 %, median 0.98 or more, five pictures | **PASS** | 0 % on five; median 1.00, p5 0.99; MEASURED |
| H3 no specks | **PASS** | no above-white pixel under 0.25 of today's light, uncoded, five pictures (least 0.995 at p0.1); MEASURED |
| H4 order on real colours | **PASS** | 0 of 10 000 real colours (2 000 per picture) fall over 1 to 21 times white; numpy copy, which agrees with the product to 0.004 nits; DERIVED for the product |
| H5 continuity and grey | **PASS** | gap at 1 + 1e-4 under 9.6e-10 on ten synthetic and 10 000 real colours (line 1e-5); greys bit for bit (unit test); MEASURED |
| H6 under white | **PASS** | 0 pixels changed of 301 M, five pictures, every pixel (`product_changed_under_white`); MEASURED |
| H7 ground | **PASS** | open ground made non-black: 0 on the dragonfly (31.8 M px), green scarab (40.1 M) and glitter weevil (39.5 M); MEASURED |
| H8 untouched files | **PASS** | unset with the new build: HDR and Web equal the base (dragonfly), green-gold equals the review's unset file; nine SDR files with `hue-light` equal the base; Web with `hue-light` changes, as an HDR file must; MEASURED |
| H9 agreement and tests | **PASS** | integration test bit for bit on four readers; decoded export within the codec of the developed light (p50 1.04, max 6.2 codes); tests unset pass; freeze listing: only the six baseline HDR cases differ; MEASURED |
| H10 peak no worse than `hue` | **FAIL** | dragonfly pixels at the peak code 36 820 against `hue` 28 029 (today 19 971); cores whitened 26.1 % against 21.1 % (today 13.7 %). A real cost, not a mis-set line: keeping today's light raises the largest channel (dragonfly median 1.05, cores 1.14 times today's light), and the peak's blend then whitens more. Owner pairs 1 and 2 show it; MEASURED |
| H11 rim, three pictures 15 degrees or less | **PASS** | 11.72, 10.77, 12.25 (today 20.1 to 22.3); weevil 15.09 (today 11.17), explained above; MEASURED |
| H12 weevil hue grain no more than `hue` | **PASS** | 14.7 % against `hue` 16.1 % (`pre` 13.7, today 10.7); MEASURED |

**In short, round 2.**
- **What it does:** `hue-light` keeps the colour of glint cores as `hue` does, at today's light.
  Nothing is dimmed, there are no specks, P8 holds, and every untouched file is untouched.
- **What it gives back:** part of the hue gain within the first 1.5 stops over white. Glints from
  1 to 2 times white still turn 1.3 to 4.3 degrees, against 0.3 to 0.5 with `hue` and 9.9 to 14.6
  today.
- **What it costs, more than `hue`:** whitening at the 1000-nit peak. On the dragonfly, 26 % of
  cores are whitened (21 % with `hue`, 14 % today).
- **What would address the whitening:** a change to the peak's map (section 3's scale-to-peak),
  which is outside this switch.
- **Not verified:** anything on an HDR display.

### Owner pairs, round 2

`qf-huekeep/owner-pairs-r2/` holds the five windows the root named: pairs 1, 2, 7 and 3 of round 1,
and the review's dragonfly (5376, 2176). Each is today against `hue-light`, with `captions.txt`.
`record-hue/` holds `hue` of the same windows, for the record and not for the owner. Pair 8 is
dropped.
- The two sides of each pair carry equal `colr`, `av1C`, `pixi` and `ispe` boxes
  (`scripts/pairs_r2.py`, `tables/r2-pairs.txt`).
- The `clli` box differs on pairs 1 to 3 and 5. MaxCLL differs on two of them: butterfly 810
  against 1000, and dragonfly (5376, 2176) 940 against 1000. The captions ask for a 1000-nit
  display, or a viewer that ignores the label.
- Window figures (`tables/r2-cropstats.txt`, uncoded, |turn| against `pre`, light against today):

| Pair | today | `hue` | `hue-light` |
| --- | --- | --- | --- |
| 1, dragonfly (5952, 2496) | 12.92 | 0.00, light 0.95 | 0.24, light 1.03; whitened 10.2 % (today 6.7, `hue` 8.5) |
| 2, dragonfly (9024, 1536) | 15.23 | 0.00, light 0.87 | 0.41, light 1.04; whitened 9.1 % (today 3.7, `hue` 6.9) |
| 3, butterfly (0, 1344) | 14.32 | 0.02, light 0.80 | **5.06**, light 1.00 |
| 4, green scarab (5760, 3072) | 3.47 | 0.00, light 0.97 | 0.58, light 1.00 |
| 5, dragonfly (5376, 2176) | 3.31, saturation 0.51 | 0.06, saturation 1.00, light 0.76 | 1.41, saturation 0.74, light 1.00 |

What failed this round:
- H10, a real cost.
- The first export batch was split by the quiet flag at 01:37. The flag was up until 04:04. The
  batches resumed then, in three holds of 282, 286 and 159 s.

No timings (none allowed).

## Round 3: `hue-light` capped at the peak

The root's brief of 2026-12-20, after the review's round 2 (`impl/qf-review-huekeep` at
`284a56e05`): build the review's peak cap into `hue-light`, re-measure every line, and rewrite the
pairs so that the two sides reach the display by the same path.

### The definition changed, and why

The review found that "at today's light" was not true of the dragonfly's glint cores. In round 2,
`k` scaled the colour to today's BT.709 luminance with negative channels clamped to 0. Today's own
light counts its negative red, which the clamp drops, so the target sat above today's light. The
cores came out brighter: median 1.14, p95 1.49, and 23 852 pixels over 1.25 times. The lift also
pushed colours over the 1000-nit peak that today keeps under it. Of the 11 788 such pixels on the
dragonfly, 11 711 came from the target and 77 from the hand-over. The export's peak map then
whitened them (H10).

`hue-light` now caps `k`: the largest Rec.2020 channel of the result never exceeds the larger of
the peak (the recipe's `peak_nits / reference_white_nits`) and today's own largest Rec.2020
channel. This is the review's form, `hl-cap1` in its `scripts/h10.py`. Its "k never under 1 where
the cap allows" changes nothing, since `k` is already at least 1 before the cap. Where the
hand-over alone goes over that limit (77 dragonfly pixels in round 2), the cap lowers `k` under 1.
The value is not shipped, so the definition changed in place, not as a new value. `hue` and
`hue-lum` are unchanged.

- Code commit `0e4a76139`:
  - `hdr_curve_hue_light(v, contrast, peak)`;
  - `hdr_curve_hue` takes `peak` and passes it on;
  - `developed_sample` reads the peak from the recipe through a new `PixelRecipe::hdr_peak_over_white`;
  - `developed_sample_with` takes the shoulder as an argument, for the pair test.
- The cap measures in Rec.2020, the owner's HDR space (both HDR presets are Rec.2020). An HDR export
  in P3 or sRGB would get the same values, capped in Rec.2020 (ARGUED, not exercised).
- Unset is unchanged: `developed_sample` calls `developed_sample_with` with the switch's shoulder,
  and `Channel` takes the per-channel curve as before.

### Checks (round 3)

- `scripts/checks-r3.ps1`, worktree with the change uncommitted on `735ad8adc`
  (`logs/checks-r3-summary.txt`):
  - `cargo test --locked -p strehl-edit --no-fail-fast`, unset: exit 0, "Compiling strehl-edit".
    Lib 141 passed. `the_light_shoulder_keeps_today_s_light_and_meets_today_smoothly` passed, and
    so did `tests/hdr-shoulder-hue-light.rs`, which now asserts the cap and has a sample that hits
    it, `[-1.2, 9, 14]` (7 colours move). The relief race did not fire.
  - clippy `-D warnings`, `fmt --check`, check strehl-ui, check strehl-cli: exit 0 each.
- With the pair test added: clippy `-D warnings` exit 0 ("Checking strehl-edit"), fmt exit 0
  (`logs/check-r3-clippy-pair.log`).
- Release build `head4` (`scripts/build.ps1 head4`, twice, the second for the pair test): exit 0,
  "Compiling strehl-edit" each time.
- Freeze listing (copy made, run, removed): unset 0 of 86 differ; `hue-light` exactly the six HDR
  cases (`logs/freeze-list-*-r3.log`).

### Uncoded, every pixel (the product's dumps with the capped form; `scripts/r3_uncoded.py`, `scripts/r3_mapped.py`, `scripts/light_np.py`)

Dumps of six pictures with the switch `hue-light` (`scripts/dump-r3.ps1`, `head4-tests.exe`, exit 0
each): the five of round 2 and the published green-gold scarab (`green-gold-pub`, below).
- On every picture:
  - 0 pixels changed under white;
  - the product equals its own form from `pre` on every pixel;
  - the numpy copy of the capped form agrees with the product to 0.006 nits.
- Order: 0 of 2 000 real colours per picture fall over 1 to 21 times white (numpy, DERIVED for the
  product). The worst gap at 1 + 1e-4 is 9.6e-10; greys are today's, bit for bit.

| Uncoded | dragonfly | green scarab | glitter weevil | butterfly | green-gold scarab | green-gold, published |
| --- | --- | --- | --- | --- | --- | --- |
| Over the peak before its map (a channel over 1000.1 nits): today / round 2 / capped | 33 873 / 45 658 / **33 870** | 131 / 163 / **131** | 0 / 25 / **0** | 1 948 / 2 502 / **1 947** | 112 / 503 / **112** | - |
| Pushed over it where today is not: round 2 / capped | 11 788 / **0** | 32 / 0 | 25 / 0 | 555 / 0 | 391 / 0 | - |
| Largest channel ending at the peak (within 0.1 nit, after the map): today / capped | 24 079 / 42 378 | 103 / 132 | 0 / 4 | 1 854 / 2 194 | 112 / 492 | 42 / 292 |
| Light / today above white, p0.1 / p50 / p95 | 0.881 / 1.000 / 1.202 | 1.000 / 1.001 / 1.018 | 0.997 / 1.000 / 1.019 | 0.998 / 1.000 / 1.010 | 0.883 / 1.000 / 1.002 | 0.968 / 1.000 / 1.003 |
| Under 0.8 of today; under 0.25 (specks) | 0.02 %; 0 | 0; 0 | 0; 0 | 0; 0 | 0.04 %; 0 | 0.01 %; 0 |
| Cores Y 2 or more, \|turn\| (u'v') | 0.00 | 0.02 | 0.53 | 0.00 | 0.00 | 0.00 |
| Glints Y 1 to 2, \|turn\| | 1.29 | 4.11 | 3.01 | 4.32 | 1.67 | 1.44 |

- **The over-peak count is today's.** No pixel goes over the peak that today keeps under it, on
  any picture. The totals differ from today's by at most 3 pixels (fewer), where the hand-over had
  lifted a colour over and the cap holds it at the limit.
- **More pixels sit at the peak than today.** The cap allows a colour that today keeps under the
  peak to rise up to it, not past it. Such a pixel needs no blend from the peak's map and is not
  whitened, but it is at the display's 1000 nits. On the dragonfly that is 42 378 pixels against
  today's 24 079 (round 2: 44 056). Decoded, a channel at the peak code is 35 100 against today's
  19 971.
- **A few pixels are dimmer than today's.** The cap can hold a pixel under today's light: a more
  saturated colour with today's largest channel has less luminance. That is 0.02 % of the
  dragonfly's above-white pixels, 0.04 % of the green-gold scarab's and 0.01 % of the published
  green-gold's under 0.8 (p0.1 0.88 at the lowest). On the other three pictures there are none. No
  specks anywhere.
- **The cap costs no hue.** It scales the colour, which keeps its ratios. Cores and glints turn by
  the same degrees as in round 2 (measured).

### Decoded exports (round 3; the review's `rev.py`, my copy, `tables/r3-rev-*.txt`)

Full HDR exports with the capped `hue-light` (`head4-export.exe`, the owner's HDR preset): dragonfly
`ed3adc56...`, green scarab `49827fc1...`, glitter weevil `863ffd65...`, butterfly `b9a29089...`,
green-gold scarab `081c4c17...` (`tables/exports-ledger.tsv`). Off is the base file (green-gold:
the unset file of round 2, `2db2400a...`), and the third column is `hue` (round 1's files; the
green-gold's is the review's).

| Decoded, u'v' against `pre` unless stated, today / `hue` / capped `hue-light` | dragonfly | green scarab | glitter weevil | butterfly | green-gold scarab |
| --- | --- | --- | --- | --- | --- |
| Cores Y 2 or more, \|turn\| p50 | 12.78 / 0.50 / **0.50** | 12.82 / 0.21 / 0.37 | 10.71 / 0.30 / 0.85 | 13.26 / 0.20 / 0.27 | 11.05 / 0.30 / 0.30 |
| Glints Y 1 to 2 | 14.57 / 0.38 / 1.34 | 9.91 / 0.31 / 4.20 | 11.70 / 0.49 / 3.07 | 11.48 / 0.34 / 4.34 | 10.63 / 0.31 / 1.69 |
| All coloured above white | 10.65 / 0.73 / 2.69 | 3.85 / 0.61 / 1.40 | 9.47 / 1.84 / 6.43 | 6.60 / 0.45 / 2.28 | 3.03 / 0.63 / 1.13 |
| Cores against their rim (Oklab); `pre` 11.5 / 10.5 / 15.6 / 11.9 / 33.0 | 22.33 / 11.34 / **11.33** | 20.12 / 10.54 / 10.76 | 11.18 / 15.55 / 15.09 | 20.95 / 12.06 / 12.23 | 42.17 / 32.92 / 33.48 (115 px) |
| Light against today above white, p5 / p50 / p95: capped | 0.99 / 1.00 / 1.20 | 0.99 / 1.00 / 1.02 | 0.99 / 1.00 / 1.02 | 0.99 / 1.00 / 1.02 | 0.99 / 1.00 / 1.01 |
| Share under 0.8 of today: `hue` / capped | 20.0 % / **0.0** | 1.2 % / 0.0 | 17.2 % / 0.0 | 14.6 % / 0.0 | 1.7 % / 0.0 |
| **Cores' light against today, p50 / p95 / p99: capped** (round 2: dragonfly 1.14 / 1.49) | **1.10 / 1.34 / 1.67** | 1.03 / 1.09 / 1.14 | 1.02 / 1.06 / 1.07 | 1.02 / 1.11 / 1.18 | 1.02 / 1.20 / 1.25 |
| Over 1.25 times today's light: all above white / cores (round 2, the review: 23 852 all) | **12 366 / 10 052** | 50 / 0 | 85 / 0 | 833 / 19 | 13 / 1 |
| A channel at the peak code (769), today / `hue` / capped (round 2: 36 820 / 147 / 5 / 2 186 / 374) | 19 971 / 28 029 / **35 100** | 91 / 120 / 136 | 0 / 0 / 4 | 1 736 / 1 747 / 2 030 | 98 / 77 / 377 |
| **Cores whitened** (Oklab C/L under half of `pre`'s), today / `hue` / capped (round 2: 26.1 % on the dragonfly) | 13.7 / 21.1 / **21.0 %** | 0 / 0 / 0 | 0 / 0 / 0 | 1.7 / 1.9 / 1.8 % | 0 / 0 / 0 |
| Hue steps over 10 degrees, first stop (Oklab); `pre` 12.4 / 10.3 / 13.7 / 11.4 / 14.4 | 12.0 / 11.7 / 11.9 | 3.1 / 8.2 / 5.4 | 10.7 / 16.1 / 14.7 | 18.4 / 12.5 / 15.1 | 15.5 / 15.5 / 16.1 |
| Open ground made non-black | 0 of 31.8 M | 0 of 40.1 M | 0 of 39.5 M | no keyed ground | 0 of 20 875 |

- **Cores are still brighter than today's on the dragonfly.** Decoded, their median light is 1.10
  of today's, the p95 1.34 and the p99 1.67, and 10 052 of 89 152 cores exceed 1.25 times. Round 2
  had 1.14 and 1.49. The cap removed the part above the peak, not the rest, which comes from the
  clamped target. On the other pictures the cores' p95 is 1.06 to 1.20.
- **What removing it would cost (numpy, a question, nothing built; `scripts/r3_signed.py`,
  `tables/r3-signed-question.txt`).** Variant: today's signed luminance as the target, keeping
  `k >= 1` and the cap.
  - Dragonfly cores: median light 1.01, p95 1.29, 6 149 over 1.25 times.
  - Hue: the turn is unchanged (cores 0.00 degrees, glints 1.29 on the dragonfly, 4.32 on the
    butterfly, 3.01 on the weevil).
  - No pixel is under 0.8 or under 0.25 on the dragonfly, butterfly or weevil.

  The `k >= 1` floor is what prevents `hue-lum`'s specks, not the clamp, so in numpy the signed
  target costs no hue and no specks. It is not built: the brief asks for it to be reported, not
  tuned away.
- **Whitened cores equal `hue`'s.** On the dragonfly 21.0 % against `hue` 21.1 % and today 13.7 %
  (round 2: 26.1 %). The cap cannot whiten fewer cores than today. Today's own over-peak cores stay
  over the peak, and the map whitens a saturated colour more than today's already paler one.
- **The rim and the weevil:** as in round 2. Cores sit 10.8 to 12.2 degrees from their rim on the
  dragonfly, green scarab and butterfly (today 20.1 to 22.3). The weevil's cores sit at 15.1 against
  today's 11.2, because on the weevil today's turn points toward the rim, and the master's cores sit
  15.6 from it.
- **Under white, the controls:** the uncoded difference is exactly 0 on all five pictures.

### Owner pairs, round 3 (`qf-huekeep/owner-pairs-r3/`, `captions.txt`; `scripts/pairs_r3.py`, `tables/r3-pairs.txt`)

The brief asked that the two sides reach the display by the same path. Same windows as before, plus
one, all 384 x 384 at native scale:
1. dragonfly (5952, 2496), the gain;
2. dragonfly (9024, 1536), the cost;
3. green scarab (5760, 3072);
4. butterfly (0, 1344);
5. green-gold scarab (4800, 4224), new: the picture as published.

Pair 5 of round 2 (5376, 2176) and pair 8 of round 1 are dropped.

- **Form A, `form-a/<window>-384-today-left-hue-light-right.avif`.** One HDR AVIF, 776 x 384:
  today on the left, the capped `hue-light` on the right, an 8 px black gap. It is written by
  the ignored test `qfk_pair` (`src/qf-huekeep-pair-tests.rs`), which follows the export's pixel
  path for each side with the shoulder given instead of read from the switch:
  - staging, the crop's layout and `developed_sample_with`;
  - Rec.2020 light at reference white, `hdr_gamut` and PQ;
  - the export's own coding loop and rav1e configuration, and its container boxes.

  Exif is not written. Checked:
  - each side coded alone by the same test is, byte for byte, the AV1 payload inside the
    product's own crop export of that window (unset for today, the switch for the new form), on
    all five windows;
  - the decoded halves are within 6 or 7 PQ codes of the decoded product crops (p99 3 or 4), the
    difference of a second encode;
  - the gap decodes to code 0.

  The `clli` box is the composite's, so both sides carry the same label.
- **Form B, `form-b/<window>-384-today.avif` and `-hue-light.avif`.** The product's crop exports.
  The four payload bytes of each file's `clli` box are set to the larger MaxCLL and the larger
  MaxFALL of the two; same box length, no re-encode. Read back:
  - both `clli` boxes are equal, and so are `colr`, `av1C`, `pixi` and `ispe`;
  - every other byte equals the source;
  - the decoded codes equal the source's.

  The patch moved at most one byte per file. For example, pair 4: today MaxCLL 810, `hue-light`
  994, both now 994/48.
- `record-hue/`: `hue` of the same five windows (unpatched), for the record only.
- Today's crops from `head4` equal round 2's unset crops byte for byte on the four old windows.
- The published green-gold scarab is library run `strehl-1797767951276-29528-0`, read only:
  - master copied to `published-green-gold/` in scratch (SHA-256 `3f079b9d...`, equal to the
    library's), read-only attribute set;
  - recipe from the run's `result.strehl-edits.json` (with its ground key);
  - the owner's HDR preset from the scratch copy;
  - dumped as `r3-green-gold-pub`.

Window figures (uncoded; `tables/r3-cropstats.txt`, `tables/r3-windows.txt`; turn against `pre`,
light against today):

| Pair | today: turn | capped `hue-light`: turn | over the peak before the map, today / round 2 / capped | whitened, today / capped | cores' light p50 / p95 |
| --- | --- | --- | --- | --- | --- |
| 1, dragonfly (5952, 2496) | 12.92 | 0.16 | 14.7 / 20.0 / 14.7 % | 6.7 / 8.5 % | 1.12 / 1.39 (1 801 over 1.25) |
| 2, dragonfly (9024, 1536) | 15.23 | 0.29 | 15.0 / 22.3 / 15.0 % | 3.7 / 6.9 % (round 2: 9.1) | 1.12 / 1.30 (777 over 1.25) |
| 3, green scarab (5760, 3072) | 3.47 | 0.58 | 0.1 / 0.1 / 0.1 % | 0.2 / 0.1 % | (13 cores) |
| 4, butterfly (0, 1344) | 14.32 | 5.06 | 0 / 0 / 0 | 0 / 0 | (no cores) |
| 5, green-gold scarab (4800, 4224) | 0.73, saturation 0.61 | 0.00, saturation 0.99 | 0.0 / 0.1 / 0.0 % | 6.6 / 0.6 % | (1 core) |

**The published green-gold scarab** (`r3-green-gold-pub`, `tables/r3-rev-green-gold-pub.txt`; full
HDR exports from `head4`: unset `d181b6b3...`, capped `hue-light` `b2144f66...`). Decoded, today
against capped:
- Cores (136 px): turn 9.67 against 0.48 degrees.
- Glints from 1 to 2 times white: 9.53 against 1.52.
- All coloured above-white pixels: 3.10 against 1.21, with saturation 0.70 against 0.96 of the
  developed colour's.
- Coloured highlights whitened: 2.4 against 0.3 %.
- Light: p5 / p50 0.99 / 1.00; cores' p95 1.22.
- A channel at the peak code: 48 against 221.
- Under white the uncoded difference is 0, and no open ground is made non-black (0 of 43.7 M).
- Its 83 cores with a rim sit about 49 degrees from it, today 50.7: rim colour unlike the core, so
  the test says nothing here.

### Untouched files and agreement (round 3)

- **Off is byte-identical.** With `head4` and the switch unset, the dragonfly's HDR file is
  `659f576c...` and its Web file `09b333bc...`, the base bytes. The five unset crops equal round 2's
  on the four old windows.
- **The developed pixel against the export.** On every above-white pixel, the decoded file against
  the dump's developed light, in PQ codes (`tables/r3-export-vs-developed.txt`):

  | File | p50 | max |
  | --- | --- | --- |
  | dragonfly, capped | 1.04 | 6.5 |
  | published green-gold, capped | 0.93 | 5.5 |
  | published green-gold, unset, against today's arm | 0.92 | 6.0 |

  The codec's own noise, as in round 2.
- **The Web file changes with the switch on** (`4527e33f...`), as an HDR file must.

### Pass lines, round 3 (the round-2 lines H1 to H12 on the capped form, plus the brief's)

| Line | Verdict | Evidence |
| --- | --- | --- |
| Brief: over-peak count equal to today's | **PASS** | Before the peak's map, over 1000.1 nits: dragonfly 33 870 against today's 33 873. On the other four pictures it equals today's or is 1 less. None pushed over that today keeps under (round 2: 11 788). Numpy copy agreeing with the product to 0.006 nits; MEASURED |
| H1 dragonfly cores 2.0 degrees or less | **PASS** | 0.50 decoded (today 12.78, `hue` 0.50) |
| H2 light: under 0.8 at most 2 %, median 0.98 or more | **PASS** | decoded 0.0 % on five, median 1.00; uncoded 0.02 % (dragonfly), 0.04 % (green-gold) |
| H3 no specks | **PASS** | 0 under 0.25 uncoded, six pictures |
| H4 order | **PASS** | 0 falls, 2 000 real colours per picture, six pictures (numpy, DERIVED for the product) |
| H5 continuity, greys | **PASS** | gap 9.6e-10 at worst; greys bit for bit (unit test) |
| H6 under white | **PASS** | 0 changed, every pixel, six pictures |
| H7 ground | **PASS** | 0 open-ground pixels made non-black on the four keyed pictures |
| H8 untouched files | **PASS** | off byte-identical (dragonfly HDR and Web); the nine SDR, P3 and sRGB files with the switch equal the base bytes (`tables/r3-sdr-identity.txt`); Web with the switch changes, as an HDR file must |
| H9 agreement and tests | **PASS** | tests and freeze listing as above; export within the codec of the developed light |
| H10 dragonfly: count at the peak code no more than `hue`'s 28 029; cores whitened no more than 21.1 % | **FAIL, one half** | Whitened cores **21.0 %** passes. A channel at the peak code is **35 100** (round 2: 36 820; today 19 971): the cap lets colours that today keeps under the peak rise to it, not past it. They are not whitened, but they reach the display's maximum |
| H11 rim | **PASS** | 11.33, 10.76, 12.23 (today 20.1 to 22.3); the weevil 15.09 against today 11.18, explained |
| H12 weevil's first-stop hue steps no more than `hue`'s 16.1 % | **PASS** | 14.66 % |

**In short, round 3.**
- **What the cap does:**
  - It holds the over-peak count at today's (the brief's line passes), and pushes nothing over that
    today keeps under.
  - The hue gain stays: cores 0.3 to 0.9 degrees, glints 1.3 to 4.3, as in round 2.
  - The cores whitened fall from 26.1 % to `hue`'s 21.0 %.
  - Under white, SDR files and off are untouched.
- **What remains:**
  - The dragonfly's glint cores are still brighter than today's: median 1.10, p95 1.34, with 10 052
    cores over 1.25 times. A signed light target would remove most of it at no measured hue cost
    (numpy; not built, by the brief).
  - More pixels reach the 1000-nit peak than today (35 100 against 19 971 at the peak code on the
    dragonfly), without whitening; so H10's count half fails.
- **The owner's pairs** are in two fair forms: one file side by side, and a flip pair with equal
  `clli`. The product's own payloads are proven inside both.
- **Not verified:**
  - anything on a display;
  - the owner's viewer's use of `clli`;
  - HDR exports in P3 or sRGB with the cap.

What failed or went wrong this round:
- H10's count half, a real cost as stated.
- My first freeze-listing call ran without the listing copy in `tests/` (exit 101, nothing run);
  rerun with the copy in place.
- My first dragonfly measure ran with a wrong dump path (traceback); rerun.
- The butterfly's full export took 139 s against about 50 s for the others, because my measure
  script ran alongside it. No timings are claimed.

## Round 4: the signed light target, checked and not built

The root's brief of 2026-12-20, after round 3 was accepted: build the signed light target, so that
the owner's pairs differ in colour only. Before building, check in numpy what `hue-lum` died of:
- near-black specks in deep blue and cyan highlights;
- a fall in order.

If the signed target brings either back on any picture, do not build it.

**The check** (`scripts/r4_check.py`, `tables/r4-check.txt`; numpy, float64, from `pre` of the
round-3 dumps).

Three forms:
- `capped`: round 3 as built.
- `signed`: the target from today's signed BT.709 luminance, `k = Y(today) / Y(base)` where both
  are positive and today's is higher, else 1, then the same peak cap.
- `lum`: round 1's `hue-lum`, for reference.

Specks are above-white pixels under 0.25 (and 0.5) of today's displayed light. They are counted
over all pixels and over deep blue (B largest, R and G under a quarter of it) and cyan (R under
0 < G, B) subsets of `pre`.

Order is checked on colours ramped over 1 to 21 times white (2 001 steps). A colour falls if any
channel with a positive developed value drops. The order sets per picture are 2 000 random colours
and up to 2 000 of each subset, plus twelve synthetic deep blues and cyans with negative channels.

| Falls in order (colours of the set) | dragonfly | green scarab | glitter weevil | butterfly | green-gold scarab | green-gold, published |
| --- | --- | --- | --- | --- | --- | --- |
| random: capped / signed / `lum` | 0 / 10 / 23 | 0 / 5 / 6 | 0 / 18 / 6 | 0 / 8 / 1 | 0 / 1 / 2 | 0 / 0 / 0 |
| deep blue | 0 / **212** / 362 | 0 / 13 / 324 | 0 / 15 / 111 | 0 / 38 / 621 | 0 / 4 / 41 (262) | 0 / 3 / 45 (304) |
| cyan | 0 / 21 / 54 | 0 / **212** / 59 | 0 / 35 / 5 | 0 / **222** / 7 | 0 / 31 / 17 (732) | 0 / 30 / 19 (678) |
| Specks under 0.25, all / deep blue / cyan: signed (`lum`) | 0 (81 / 75 / 67) | 0 (37 / 37 / 2) | 0 (13 / 13 / 2) | 0 (83 / 81 / 6) | 0 (1 / 1 / 0) | 0 (1 / 1 / 0) |

Synthetic set: capped 0 falls, signed 1, `lum` 4.

**Size of the falls** (`scripts/r4_fall_size.py`, `tables/r4-fall-size.txt`): the largest drop of a
positive channel between neighbouring exposures (steps of 0.01 times white), median and maximum.

| Picture | deep blue | cyan |
| --- | --- | --- |
| dragonfly | 0.02 % / 1.0 % (about 10 times white) | 0.03 % / 1.4 % (about 7) |
| butterfly | 0.01 % / 0.1 % | 0.1 % at most |
| green scarab | 0.1 % at most | 0.1 % at most |

**Verdict: not built** (MEASURED in numpy, DERIVED for the product).
- The signed target brings back no specks: the `k >= 1` floor holds the light at or above the base.
- It does bring back a fall in order, on every picture, in exactly the deep blue and cyan
  highlights where `hue-lum` fell. The falls are small, but real: up to 1.4 % per step on the
  dragonfly's cyans.

The cause: today's negative channel passes the curve linearly while the positive ones are
compressed, so today's signed luminance can grow more slowly than the base's over the hand-over.
`k` then shrinks faster than the base grows (ARGUED from the form). The clamped target of rounds 2
and 3 does not fall (0 on every set).

By the brief, round 3's build goes to the owner with the brightness stated: dragonfly cores median
1.10, p95 1.34, 10 052 over 1.25 times. Nothing in the code changed this round.
