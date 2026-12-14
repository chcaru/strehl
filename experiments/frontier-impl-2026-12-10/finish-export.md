# Lane finish-export: D5 built behind a switch, D2 measured (2026-12-13)

Specification: `docs/proposals/2026-12-image-quality-frontier/finish.md`, D5 and D2 (plan rows 16 and
17). Brief: `briefs/finish-export.md`. Base `e460c0ab6` (main `be54380fd` with the brief), branch
`impl/finish-export`. Scripts, results and pictures: `finish-export/`. Evidence labels as in AGENTS.md.

## Closed on 2026-12-13: review and decision

The independent review (`reviews/finish-export.md`, branch `impl/review-finish`, e0ef1a822) found off
byte-identical and the code fit to sit behind its switch. It is not fit to offer the owner. There are two
failing cases:

- **The owner's own reduced preset.** The owner's only reduced preset is Web: HDR AVIF, 2546 px, with
  sharpening. On that file the new copy's glints are dimmer than today's, not brighter. Scarab: 476 nits
  new against 558 today and 506 for the reviewer's reference. Weevil: 161 against 183 and 168
  (MEASURED by the reviewer). This lane measured SDR copies and unsharpened HDR copies, not the
  owner's actual file.
- **The 3 x 3 hold cancels the sharpening at every local peak.** This includes the 0.1 compensation
  and the owner's 0.5. Measured through the product on a sinusoid, the chain's transfer with the default
  sharpening is 0.81 / 0.61 at 0.25 / 0.375 cycles per output pixel, against today's 0.96 / 0.78.

**Correction.** The acceptance line "transfer within 0.05 of Mitchell with default sharpening" below
is a **fail**, not a pass. This lane derived it on paper from linear transfer functions, which leave
out the hold. The claim "with 0.5 asked it matches Mitchell plus 0.5" is also not true through the
product. On D2 the reviewer finds that the existing Glints slider already grades glint cores; only white
cores would be new.

**Architect's decision (2026-12-13).** D5 is stopped. It stays on this branch and is not merged. At the
size the owner exports, today's copy already carries more glint than the reference, and a corrected D5
would at best look the same. D2 is not built: the owner wants no control for what an existing control
does. The sections below are the lane's measurements as handed back, unchanged.

## What the owner would see

With `STREHL_RESIZE_ORDER=linear-first` a web copy keeps the full-size picture's bright glints. On the
green scarab at 1188 px the median peak of the 200 brightest glints is 0.88 of display white against
0.55 today (0.96 in the full-size picture). The share of pixels over display 0.8 is the full picture's
again: 0.26 % against 0.01 % today (0.21 % at full size). Overall lightness is unchanged to 2 %, and
the ground stays black: no 8-bit code above 0 anywhere on the keyed ground. In the crops the yellow
ridges are thinner and brighter, closer to the full picture's beads, and the moth's scales stand apart
more. Default off; off is byte-identical.

## Part 1, D5: what was built

- `STREHL_RESIZE_ORDER` (`crates/strehl-edit/src/finish-switches.rs`, `resize_linear_first()`): unset,
  empty or `off` is today's order; `linear-first` or `on` is D5. Read once per process. Declared in
  `scripts/check-defaults.py` (the base already fails that script on 31 undeclared switches, 30 now).
- `Stages::linear_first` (`export-pipeline.rs`): true only when the export is resized and the switch is
  on. Full-size exports never take the new path.
- `develop_reduced` (`export-pipeline.rs`): the master's samples after the neighbourhood stage (heals,
  backdrop and glints, so the keyed ground is already black and the matte is applied) are gathered at
  the developed size (crop and straighten as today; for an uncropped picture the master is used in
  place), reduced with a tent two output pixels wide (`resample::Kernel::Tent`, `resize_tent`, no
  negative weight), and each output pixel is developed at its own centre (`Layout::uv_at`, which equals
  `Layout::sample`'s coordinate at pixel centres for all three geometries; unit test).
- `run_stages`: with the switch on the resize is skipped (done before development). Then an unsharp
  mask of 0.1 at 0.8 px, uncored (`TENT_COMPENSATION`), which brings the tent's transfer to Mitchell's,
  then the settings' own output sharpening as today, then every channel held inside the 3 x 3 range of
  the unsharpened picture (`sharpen::hold_local_range`).
- `ExportReport.resized_linear_first` (new, omitted when false): the reduced copy took the new order.
  `StageReport.linear_first` beside it. Additive; reports of today's order are unchanged (hashes below).
- Example `d5-export` (registered in `crates/strehl-edit/Cargo.toml`, source in `finish-export/`):
  exports one master with a list of settings; one process is one arm.
- Unit tests: `crates/strehl-edit/src/export-linear-first-tests.rs` (8 tests, listed under Controls).

**A design choice recorded (contract item 15).** The specification's step 3 is one fixed unsharp mask
of 0.6 at 0.8 px. DERIVED (`mtf.py`): that is exactly the tent plus 0.1 plus the default output
sharpening of 0.5. The Web preset as shipped has no output sharpening; the owner's 2546 px preset has
0.5. Splitting it keeps the setting meaningful: with no sharpening asked the new copy matches Mitchell
alone, with 0.5 asked it matches Mitchell plus 0.5. The hold applies to both. The plan (R1 to R3 of
restoration) says D5's output sharpening is to be set again after the restoration items; the constant is
one line.

**Where reduced pictures are written today (step 1, VERIFIED by reading).**

| Path | Order today | With the switch |
| --- | --- | --- |
| Desktop Export, any preset with a long edge (Web: JPEG 2560 Mitchell), through `export_image_with` -> `Job::staged_buffer` | neighbourhood stage on the master; develop at full size into display values; decode sRGB to display-linear; Mitchell (or Lanczos 3, clamped); optional sharpening; scale bar; encode | neighbourhood stage; tent in scene-linear; develop at output size; compensation, sharpening, hold; scale bar; encode |
| Desktop Export station's canvas (`render_export_preview`), the same staged buffer, sRGB 8 bit | as above | as above (it follows the switch) |
| Agent / control `export` command, CLI `strehl develop` | full size only: no resize field exists, so never reduced | unchanged |
| Engine photograph (`strehl-cli` `image_out.rs`) | no resize; uses no export code of strehl-edit (only `highlight_shoulder` and the gamut knee) | unreachable, so no stack render was needed |
| Desktop viewport zoomed out (`render_display_region`), library thumbnails (`LinearImage::preview`, `load_tiff_thumbnail`) | already averages the master in scene-linear light (a box over the bin) and develops after | unchanged; not exports. The spec's "zoomed-out view" is already linear-first; only its kernel (box) differs |

## Part 1: results

Material: the owner's three finished pictures, copied to scratch with their saved recipes (read only):
green scarab `strehl-1796501579584-8236-0` (stack `...23913`, ground key on), moth/butterfly bfly8
`strehl-1796662060204-26336-0` (stack `...2293`), striped scarab s650 `strehl-1796517716087-30520-0`
(stack `...650`). Masters 9504 x 6336, SHA-256 in `finish-export/results/masters.txt`.

### Off is byte-identical (MEASURED)

`d5-export` built at the base (`bin-before`) and with the change (`bin-after`), switch unset, eight
exports per master: reduced to 2546 px as AVIF SDR, AVIF HDR with sharpening, TIFF Display P3, JPEG,
TIFF with Lanczos 3; reduced to 1188 px as PNG with sharpening; full size as TIFF P3 and PNG with
sharpening. `python hashes.py out/id-before out/id-after`: **24 of 24 files equal**, exit 0
(`results/hash-before-after.json`). With the switch on (`id-on`): the six full-size files equal the
base, the 18 reduced files differ, exit 1 as expected (`results/hash-before-on.json`); every reduced
report carries `resized_linear_first: true`, every full-size report omits it.

### Controls (MEASURED, `cargo test --locked -p strehl-edit`, 230 passed, 0 failed, exit 0)

Each check is first run on an input or order that must fail it.

- *Planted glint, known energy.* A glint one output pixel wide, 300 times a dark body, reduced by 4:
  Mitchell in scene-linear light digs under half the body (control, the hole D5 warns of); the tent
  never goes under the body, and the reduced field carries the master's energy to 1 %. A one-pixel glint
  through the whole chain: the developed output at the glint equals the development of the tent's known
  response (share (0.875/4)^2 of the glint's light) to 1e-5; today's order gives under 0.6 of it.
- *Flat field.* Unchanged to 1 code of 65535 in both orders, sharpened; the measure sees a 1 % change
  (control).
- *Black ground beside a bright silhouette (3 times white).* Today's order pushes ground samples under
  zero before the encoder clips them (control). Linear-first: no sample under zero, and light only in
  the one output column the tent's support reaches from the silhouette.
- *Hold.* Sharpening at amount 2 leaves the 3 x 3 range without the hold (control); with it no sample of
  the chain leaves the range ("no sample under the local minimum").
- *Coordinates and crops.* `uv_at` equals the developed pixel's coordinate for no crop, a window and a
  7 degree straightened crop; a straightened, reduced export runs in both orders and agrees to under 2
  codes of 255 on a smooth ramp.
- Clippy (`--all-targets --no-deps -D warnings`) exit 0; `cargo fmt --check` exit 0.

### Three pictures, two reduced sizes, SDR and HDR (MEASURED, `measure.py`, `brightness.py`)

Exports of the owner's recipes: SDR as 16-bit sRGB PNG (lossless), HDR as Rec.2020 PQ AVIF at quality
100. "Full" is the full-size export of the same rendition. Glint peak: the 200 brightest local maxima of
the full-size luminance, each read as the largest reduced pixel in the 3 x 3 round its position (display
luminance, 1 = white; HDR in nits). The `-sh` rows carry the owner's sharpening (0.5 / 0.8 / 0.016).

| Picture | Copy | Mean light against full, today / new | Glint peak median, full / today / new | Over display 0.8, full / today / new |
| --- | --- | --- | --- | --- |
| scarab | 2546 | 1.000 / 1.048 | 0.962 / 0.751 / 0.923 | 0.21 / 0.05 / 0.23 % |
| scarab | 2546 sharpened | 1.074 / 1.087 | 0.962 / 0.879 / 0.929 | 0.21 / 0.15 / 0.29 % |
| scarab | 1188 | 1.000 / 1.081 | 0.962 / 0.555 / 0.882 | 0.21 / 0.01 / 0.26 % |
| scarab | HDR 2546 | 0.999 / 1.052 | 774 / 414 / 472 nits | - |
| scarab | HDR 1188 | 0.999 / 1.072 | 772 / 217 / 304 nits | - |
| bfly8 | 2546 | 1.000 / 1.069 | 0.968 / 0.836 / 0.885 | 0.57 / 0.15 / 0.71 % |
| bfly8 | 2546 sharpened | 1.064 / 1.098 | 0.968 / 0.878 / 0.888 | 0.57 / 0.43 / 0.89 % |
| bfly8 | 1188 | 1.000 / 1.135 | 0.968 / 0.662 / 0.835 | 0.57 / 0.01 / 0.69 % |
| bfly8 | HDR 2546 | 1.000 / 1.052 | 1003 / 602 / 588 nits | - |
| bfly8 | HDR 1188 | 1.000 / 1.069 | 1003 / 299 / 374 nits | - |
| s650 | 2546 | 1.000 / 1.001 | 1.000 / 0.969 / 0.991 | 0.30 / 0.25 / 0.32 % |
| s650 | 1188 | 1.000 / 1.005 | 1.000 / 1.000 / 1.000 | 0.30 / 0.21 / 0.34 % |
| s650 | HDR 2546 | 1.000 / 1.003 | 898 / 858 / 851 nits | - |
| s650 | HDR 1188 | 1.000 / 1.011 | 895 / 795 / 771 nits | - |

Mean lightness (mean of coded luma, nearer what the eye calls overall brightness), full / today / new:
scarab 0.0390 / 0.0404 / 0.0404 (2546) and 0.0427 / 0.0425 (1188); bfly8 0.152 / 0.158 / 0.158 and
0.166 / 0.166; s650 0.0532 / 0.0543 / 0.0538 and 0.0554 / 0.0544 (`results/brightness.txt`).

**A correction to the evidence the item rests on.** The plan says tone-then-resize "loses 6 to 8 % of
luminance". MEASURED here: today's reduced copy has the full-size picture's mean display light exactly
(ratio 1.000 on every SDR and HDR copy), because a normalised kernel in display-linear light keeps the
mean. The 6 to 8 % is the gap between the two orders, not a loss against the full picture: the new
order makes the copy 0 to 13.5 % brighter in mean light than the full-size picture, all of it in the
glints and highlights (a concave tone curve gives more for averaged light than averaged light for
it). Mean lightness is the same in both orders to 1.8 % (s650 at 1188 px, new 1.8 % darker than today)
and to 1 % elsewhere. So "the same overall brightness as the full-size picture" holds for the eye's
measure, and the glints are where the copies differ. On the same master and the round's own method
(`order_check.py`, box, twin of the default chain) the gap is 0.6 % and 4.6 % in the two regions.

**HDR.** The HDR rendition has no shoulder above white, so there is less to recover: the scarab gains
(472 against 414 nits at 2546, 304 against 217 at 1188), the moth at 1188 (374 against 299), but at 2546
the moth and s650 read 2 % and 1 % lower (588 against 602, 851 against 858 nits), where the tent's
slightly lower response at high frequency outweighs the order.

**The ground.** Keyed ground of the scarab (reduced pixels whose whole full-size footprint is exactly
black; 68 % of the frame): exactly black on 99.98 % (today) and 99.88 % (new) at 2546. In the 16 px band
beside the silhouette (279 304 px), 515 (today) and 3 471 (new) pixels hold light, all under half an
8-bit code (largest 8-bit code 0 in both, so a JPEG is black there); in HDR the ground's largest value is
0.0038 nits in both. Today's Mitchell takes light away beside the edge and the encoder clips it at
zero (the unit test's control); the tent leaves the subject's own light, 1 output px deep. The moth and
s650 recipes have no key; their dark ground (footprint under display 0.0005) reads the same in all
three: bfly8 1.067e-4 full, 1.060e-4 today, 1.062e-4 new.

**The spec's acceptance on the two scarab regions** (6600, 2200) and (4800, 2600), 1520 px at factor 4
(`s2376`): over display 0.8, full 0.29 % / 2.37 %, today 0.03 % / 0.57 %, new 0.25 % / 3.15 %. The
figures the line names (0.83 % / 4.9 %) were measured on a different render of the stack (white 1.315
against this master's 1.081) and do not transfer. Re-measured by the round's method on this master
(`order_check.py`): resize-then-tone 0.17 % / 2.17 %, which the product's new copy exceeds.

### Crops (native pixels of the copy, 400 px, one display transform: the sRGB codes as written)

`finish-export/pictures/`, from the 2546 px copies with the owner's sharpening; full-size crops are 400
native pixels centred on the same place (the middle 107 reduced px). The region is the 400 px window
holding most of the 2000 brightest glints.

- `d5-scarab-r2546-x1300-y650-s400-{today,new}.png`, full `...-full-x5399-y2973.png`. Look at the yellow
  ridges: today broad and dull, new thinner and brighter like the full picture's beads. The cyan
  granules are a little less saturated in the new copy.
- `d5-bfly8-r2546-x250-y0-s400-{today,new}.png`, full `...-full-x1480-y547.png`. Look at the cyan and
  orange scales: in the new copy each scale has a brighter core and the dark gaps between them read.
- `d5-s650-r2546-x1100-y850-s400-{today,new}.png`, full `...-full-x4653-y3720.png`. The lamp's
  reflection: nearly the same in both (the table's s650 rows).

### Cost (rough, not a rule 51 timing)

Export seconds per copy from the example's receipts, with three cargo builds (8 jobs each, two of other
lanes) and other lanes' renders running: s650 2546 PNG 1.04 today, 0.49 new; 1188 1.14, 0.20; bfly8
2546 0.88, 0.86; 1188 0.78, 0.35. The scarab (ground key on) read 1.4 to 2.9 s today and 3.0 to 5.0 s
new in the same noisy minutes; its neighbourhood stage runs at full size in both orders. ARGUED: the
develop runs on the output pixels only and the tent has half Mitchell's taps, so the new order should
not be slower; the scarab's spread needs an idle-machine repeat before anyone relies on it.

### The desktop (step 5)

Built from this tree (`cargo build --release --locked -p strehl-ui`, exit 0) and run offscreen twice
by `finish-export/desk.py` through `scripts/strehl-control.py screenshot`, under the GPU lock: a
fresh fixture copy of the scarab photograph, its own one-record catalog, `LOCALAPPDATA` in scratch (no
owner presets, history or settings), a scratch `--capture-settings` file with no camera host, every
other `STREHL_*` variable removed, `--route export`, 1680 x 1050. Both exit 0 (`screenshot_saved`,
`results/desk-result.json`); both processes (83876, 87624) exited by themselves, none left running
(VERIFIED with `Get-Process`).

The Export station opens on the default Web preset (JPEG, sRGB, 2560 px, Mitchell) and its canvas shows
"this file's pixels", the export's own staged buffer. MEASURED on the two screenshots: 141 166 canvas
pixels differ, 0 outside the canvas; the canvas's mean code is 9.80 off and 9.77 on, and its pixels at
code 200 or more go from 1 316 to 2 738. Pictures: `pictures/desk-export-station-web-off.jpg` and
`...-linear-first.jpg`: the elytra's glint field sparkles more with the switch on, the ground is black in
both.

Not exercised in the UI: writing a reduced file from the desktop. The control interface's `export`
command has no size field (full size only), and running a ticked preset is a click the contract does
not let a lane make. That file is written by the same library call the example drove
(`export_image_with`, VERIFIED by reading `development-job.rs`), so the hashes above cover it, but no
desktop-written reduced file was hashed.

## Part 2, D2: measured, nothing built

Method (`finish-export/d2.py`, MEASURED): the default recipe with the measured ground key (the scarab's
own key from the owner's recipe; the moth's measured by `ground-key-review`, threshold 0.00109, share
10.0 %), product exports as 16-bit sRGB TIFF at Exposure 0 (key off and on) and +3.4 stops (key on).
Twin control first: the round's Python twin of the SDR path (`rendering/rl.py`) did **not** match the
product (worst 65 535 codes) until its placement was brought to D1's rule (luminance floored at 0.0722
times the largest channel); with it, worst 31 and 34 codes of 65 535 on 2 and 424 pixels of 42 and 57
million. Roll-off arms: the twin with today's shoulder, and with the proposed logarithmic shoulder on
luminance (`pipe.log_shoulder`, display contrast per channel as today, so only the shoulder differs),
knee 0.8 and 0.5, T the brightest subject luminance after placement (34.7 scarab, 37.6 moth). Codes per
stop: slope of coded luma (0-255) against the pixel's own exposure, +-1/8 stop, on subject pixels
(matte over 0.5), zones by today's placement (dark < 0.02, mid < 0.25, bright < 1, glint). This is not
the round's planted-texture measure, so its numbers are not the spec's table's.

**The band beside the silhouette**, as `rim.py` defines it, read on the product's own key-on exports:

| | Exposure 0: median / p90 / over 4 codes | Exposure +3.4: median / p90 / over 4 codes | Round's prototype, A and B |
| --- | --- | --- | --- |
| scarab (2.16 M band px) | 0.17 / 0.29 / 0.04 % | 1.86 / 3.41 / 3.6 % | 1.65 / 3.1 / 2.7 % and 17.0 / 26.5 / 99.4 % |
| moth (0.29 M band px) | 0.06 / 0.09 / 0 % | 0.67 / 0.97 / 0.55 % | 0.74 / 1.1 / 0.6 % and 2.29 / 3.5 / 4.6 % |

This is D2 acceptance step 4's failing input, and it does not fail: under a 3.4 stop lift today's
product keeps the band at 1.9 codes on the scarab, about the level the spec requires (its unlifted
1.65 / 2.7 %), and the moth's lifted band (0.67 / 0.55 %) already meets its requirement (0.74 / 0.6 %).
The prototype's 16 to 17 codes are not what the product does. ARGUED: the product's key acts on the
master before development (the backdrop's pedestal is taken off the keyed region), while the prototype
multiplied a lifted rendering by a matte measured at Exposure 0. Crops: `pictures/d2-scarab-x2900-y1050-
s380-band-e0.png` and `...-band-e34.png` (the prototype's band place): at +3.4 a faint purple skirt of
the subject's own defocused light shows at the edge; the ground beyond stays black.

**The roll-off without a lift** (Exposure 0), against today's shoulder:

| | share of subject moved 1 code / 5 codes | dark | mid | bright | glint (codes per stop) |
| --- | --- | --- | --- | --- | --- |
| scarab today | - | 5.99 | 26.34 | 53.8 | 0.71 |
| scarab knee 0.8 | 0.85 % / 0.59 % | 5.99 | 26.41 | 56.6 | 4.11 |
| scarab knee 0.5 | 1.62 % / 1.08 % | 5.99 | 26.41 | 49.8 | 8.92 |
| moth today | - | 7.57 | 26.83 | 46.8 | 1.15 |
| moth knee 0.8 | 1.55 % / 1.10 % | 7.57 | 26.84 | 56.6 | 5.23 |
| moth knee 0.5 | 1.83 % / 1.36 % | 7.57 | 26.84 | 51.2 | 9.65 |

The glint zone is 0.4 % (scarab) of the subject. Crops of the glint field (`pictures/d2-scarab-x6000-
y3000-s380-today-e0.png` against `...-log08-e0.png`): today the beads are flat yellow; with the
roll-off at 0.8 each has a white-hot core inside its yellow rim. Pixels with all three channels at 255:
0 today, 0.05 % of the scarab's subject at knee 0.8, 0 at 0.5.

Under the lift (+3.4), for the record: today's bright and glint zones are flat (0.0 codes per stop; 11 %
and 17 % of the subject has a channel at 255). Knee 0.5 gives glint 4.8 and 5.4, dark +0.5 % and
+0.1 %, mid -6.6 % and -3.3 %; knee 0.8 mid +9.5 % and +19 %; all-white pixels 0.21 % and 0.02 % at
0.5 (the spec allows 0.01 %). Full figures: `results/d2-scarab.json`, `results/d2-bfly8.json`.

**Does D2 change a picture the owner makes today?** Yes, in the glints only. The owner's recipes are at
Exposure 0. At knee 0.8 about 1 % of the subject moves (0.6 to 1.1 % by 5 codes or more), dark and mid
tones are unchanged (under 0.3 %), and the moved pixels are the glint cores, which go from flat to
graded (0.7 to 4.1 codes per stop on the scarab). That is visible on the crop.

**Advice.** Build the roll-off (step 1) behind its switch with D3, as the spec orders, and put the two
glint crops before the owner with knee 0.8 as the candidate default. Leave step 3 (the band remedy):
the product's key already keeps the band dark under a 3.4 stop lift, and the arms it proposes need F1's
coverage flag, which does not exist. Expect the lifted case to need D3: at knee 0.5 and 0.8 the mid
zone moves by 3 to 19 % and more than 0.01 % of the subject reaches white.

## Acceptance lines

D5 (`finish.md` D5 "Acceptance", and the brief's steps):

| Line | Result |
| --- | --- |
| Full-size exports byte-identical to before | **Pass**, MEASURED: 6 of 6 full-size files equal with the switch on; with it off all 24 files (every format, reduced and full) equal the base |
| Off is byte-identical on three masters, each export format | **Pass**, MEASURED (24 of 24) |
| Transfer within 0.05 of Mitchell with default sharpening to 0.375 cycles | **Pass**, DERIVED (`mtf.py`; reduction 3.7: 1.052 / 1.085 / 0.937 against 1.051 / 1.076 / 0.902; reductions 2 and 4 within 0.03); not measured through the product |
| Pixels over display 0.8 in the two scarab regions at least the resize-then-tone figures | **Fail as written** (0.25 % / 3.15 % against the table's 0.83 % / 4.9 %, from another render of the stack); **pass** against the same figure re-measured on this master (0.17 % / 2.17 %) |
| No sample under the local minimum | **Pass**, MEASURED (unit test with its control) |
| Planted glint keeps its energy within the kernel's response | **Pass**, MEASURED (unit test with its control) |
| Flat field unchanged to one code | **Pass**, MEASURED (unit test with its control) |
| Black ground beside a bright silhouette: no ringing, no clipping | **Pass**, MEASURED (unit test; real scarab: no 8-bit code above 0 in the 16 px band) |
| Three pictures, two sizes, SDR and HDR: mean, glints, ground | Done, MEASURED (tables above) |
| Desktop exercised by the control helper | **Pass** for the Export station's preview; the desktop writing a reduced file **not run** (no control command for it) |
| Cost | Rough only, with the host loaded; no timing |

D2 (measure only, nothing built):

| Line | Result |
| --- | --- |
| Twin matches the product to 1 code | **Pass after a fix**: fails as published (D1 changed the placement); with D1's rule 2 and 424 pixels over 1 code, worst 31 and 34 |
| Step 4's failing input: today at +3.4 well above the unlifted band | **Does not fail**: 1.86 against 0.17 codes (scarab), 0.67 against 0.06 (moth), at or under the spec's own requirement; step 3 has nothing to fix |
| Step 2: at Exposure 0, knee 0.8, dark and mid within 2 % | **Pass** (under 0.3 %), scarab and moth; tonight's scarab not run (no master kept) |
| Step 1: under +3.4, glint at least 1.5x, other zones within 5 %, max under 0.01 % | **Not run as specified** (the planted-texture method was not reproduced); the slope figures above are recorded instead |
| Steps 3, 5, 6, 7 | Not run (nothing built) |

## Commands and files

All under `finish-export/` unless named. Builds with `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`,
line-tables-only debug and NASM from `%LOCALAPPDATA%\bin\NASM`; "Compiling strehl-edit" seen on each.

- `cargo build --release --locked -p strehl-edit --example d5-export`, once at the base (before any
  source change) and once after; `d5-export <master> <recipe> <jobs.json> <out>` (`jobs.py` writes the
  job lists `identity`, `measure`, `full`).
- `python hashes.py <run a> <run b> <out.json>`; `python measure.py <full> <today> <new> <out.json>`;
  `python brightness.py <full.png> <today.png> <new.png>`; `python table.py`; `python crops.py`;
  `python order_check.py <master>`; `python mtf.py` (DERIVED transfer).
- `python d2.py <name> <dir> <crops> <out.json> [glint x,y] [band x,y]` (imports `rl`, `pipe`, `matte`
  from `experiments/frontier-2026-12-10/rendering/`); the moth's key from
  `target/release/examples/ground-key-review.exe`.
- `python desk.py <strehl-ui.exe> <owner catalog> <saved run> <run copy> <out>` under the GPU lock.
- Results: `results/` (hashes, measurements, receipts with each export's seconds, D2 JSON, the desktop
  run). Pictures: `pictures/`.
- Kept for the review (rule 55), in `C:\strehl-scratch\impl\finish-export\`: `out/` (every export
  measured: `id-*`, `meas-today`, `meas-new`, `full`) and `d2/*/key-*.tiff`. The master copies were
  deleted; their SHA-256 are in `results/masters.txt` and the originals are in the owner's
  `Pictures\Strehl` folders named above.

## Not done, and why

- No change to the desktop's zoomed-out view: it already averages scene-linear light and develops
  after (box kernel). Changing its kernel to the tent is not in the brief.
- No rule 51 timing (the contract reserves timings for the `accept` lane on an idle machine).
- The tent compensation (0.1) was DERIVED, not measured through the product with a sinusoid.
- `scripts/check-defaults.py` still fails, as it did at the base (30 other undeclared switches).

## Risks

- The new copies are 0 to 13.5 % brighter in mean light than the full picture, concentrated in glints.
  If the owner judges brightness on bright fields, that is the change he will see.
- Small glints alias more (tent 0.087 against Mitchell 0.044 at 0.75 cycles, reduction 3.7, DERIVED).
- The cyan granules of the scarab lose a little saturation in the new copy (seen on the crop, not
  measured).
- HDR copies gain little and at 2546 px two of three pictures read 1 to 2 % lower at the glint peaks.
