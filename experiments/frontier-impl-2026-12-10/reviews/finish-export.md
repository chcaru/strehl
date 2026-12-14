# Review of lane finish-export (D5 built behind a switch, D2 measured), 2026-12-13

Reviewer: independent; did not write the lane. Lane head `0c916b651`, base `e460c0ab6`. Worktree
`C:\strehl-scratch\impl\wt\review-finish`, branch `impl/review-finish`. Scripts, results and crops:
`reviews/finish-export/`. Labels as in `AGENTS.md`.

## Verdicts

**Fit to merge behind the switch: yes.** Off is byte-identical on two masters the lane did not use,
both crop geometries, every export format and three junk values (VERIFIED). The crate's tests,
clippy and fmt pass. Nothing reaches the engine. Three lines of the lane's record are wrong and are
corrected below (findings 2, 3 and 6); none blocks a merge with the switch off.

**Fit to offer the owner as the new behaviour: no, not yet.** Two failing cases:

1. *The owner's own Web preset.* `%LOCALAPPDATA%\Strehl\export-presets.json` (read only) holds one
   reduced preset: Web, AVIF Rec.2020 HDR, quality 100, speed 0, long edge 2546, Mitchell,
   sharpening 0.5 / 0.8 / 0.016. On that file the new copy's brightest glints are lower than
   today's, not higher. Scarab, the lane's own measure: today 558 nits, new 476, the scene
   reference 506. Weevil, the review's measure: today 183, new 161, reference 168 (MEASURED). The
   sparkle the plan promises shows in SDR copies, which the owner does not export.
2. *The specified hold cancels the sharpening at every local extreme.* Through the product, on a
   sinusoid above the sharpening's coring, the chain's transfer with the default sharpening is
   0.950 / 0.809 / 0.605 at 0.125 / 0.25 / 0.375 cycles per output pixel, against today's
   0.972 / 0.956 / 0.777. The specification asks for within 0.05; this fails at 0.25 and 0.375
   (MEASURED). On the owner's HDR copies the texture's high-pass falls from 1.15 / 1.21 / 1.07 of
   the reference to 1.05 / 1.01 / 1.04 (scarab, wing, weevil): a slightly softer web copy.

What is missing: an architect's decision on the hold (it is in the specification, step 3), then a
re-measure on the owner's preset, then the owner's look at the crops below. Without the hold the
transfer is 0.976 / 0.984 / 0.835 (MEASURED), and the black ground stays black anyway (finding 5).

## Findings, by weight

1. **Owner's preset: glint peaks lower than today's** (MEASURED, `peaks.py`, `analyse.py`). See
   verdict 1 and the table under question 4. Today's sharpening lifts peaks above the reference;
   the hold stops the new copy's sharpening at a peak, and the tent's peak response for a
   footprint-sized glint is lower than Mitchell's. Not a coding error: it follows from the
   specified tent and hold.
2. **The transfer acceptance line is a fail, not a pass** (MEASURED, `review-tests.rs`
   `review_transfer`, against the lane's DERIVED pass). The 0.1 compensation is cancelled too:
   unsharpened, the chain gives 0.953 / 0.814 / 0.615, the tent alone (sinc squared) 0.950 /
   0.811 / 0.613, not the lane's derived 0.966 / 0.852 / 0.662. Mitchell alone through the product
   gives 0.964 / 0.843 / 0.634, which matches the lane's derived Mitchell figures, so the method is
   calibrated. On real texture the loss is smaller than on a pure sinusoid (findings below).
   `export-pipeline.rs` `run_stages`, the `held` reference and `hold_local_range` after both
   sharpenings.
3. **"With 0.5 asked it matches Mitchell plus 0.5" is not true through the product** (MEASURED).
   On a sinusoid the owner's sharpening changes nothing in the new order (identical transfer with
   and without it). On the owner's real pictures in SDR it still adds high-pass (scarab 0.955 to
   1.103 of the reference, today 0.944 to 1.107); in HDR less (verdict 2).
4. **Off is identical** (VERIFIED). See question 1.
5. **The black ground is kept black by the tent and by the sharpener's own rule, not by the hold**
   (MEASURED by mutation). With the hold removed, the lane's black-ground test still passes: the
   sharpener leaves any pixel at luminance under 1e-6 alone (`sharpen.rs`). The hold matters for
   dark rims beside glints, which no test of the lane's checks.
6. **Saturation: the lane's risk line is not reproduced** (MEASURED). Against the scene reference
   today's SDR copy loses chroma (scarab -0.010 in mid and bright tones, wing -0.028 in texture);
   the new copy is within 0.001 to 0.011. The hold clamps each channel on its own and so can shift
   hue: on a synthetic cyan texture, 544 of 43 200 output pixels moved chroma by over 1 % (511 of
   them lower), against 26 in today's order (`review_hold_and_saturation`). Small on the owner's
   pictures.
7. **Region masks are point-sampled in the new order** (ARGUED, by reading `develop_reduced`: each
   output pixel is developed at its centre `uv`, so a hard-edged region weight is sampled once
   instead of averaged). None of the 18 saved recipes in the owner's Pictures folder has a region
   (VERIFIED), so no picture of today changes. A risk once regions are used.
8. **A Lanczos 3 preset silently gets the tent** when the switch is on (`Stages::filter` is unused
   on that path). The report says `resized_linear_first: true` but not that the preset's filter was
   replaced. Minor.
9. The lane's unit tests catch what they claim (VERIFIED by two mutations): with the hold removed
   `sharpening_is_held_inside_the_local_range` fails (exit 101); with Mitchell put in place of the
   tent, `the_tent_has_no_negative_weight...` and `a_glint_keeps_its_light...` fail (exit 101).
   `a_black_ground_beside_a_bright_silhouette...` passes with Mitchell: development clamps the
   negative light to black, so that test cannot see a negative lobe.

## The root's questions

### 1. Off is byte-identical

VERIFIED. The example `d5-export` built twice in the lane's target dir: once on the base's
`crates/strehl-edit/src` (with the lane's example file), once on the head
(`scripts/build-example.sh base|head`, both exit 0, "Compiling strehl-edit" seen, binaries differ).
Masters the lane did not use, read in place from the owner's Pictures folder: the blue weevil
`strehl-1795462016034-76572-0` (heals, backdrop, scale bar in the recipe) and the wing
`strehl-1795715293316-42828-0`; the weevil again with a window crop and a 3.5 degree straightened
crop. Seven reduced formats each: AVIF SDR sRGB, AVIF SDR Display P3 sharpened, AVIF HDR sharpened,
TIFF P3, TIFF Rec.2020 linear, PNG Lanczos 3 sharpened at 1188, JPEG sharpened; three full-size
(TIFF, PNG sharpened, JPEG P3) on the wing. Arms on the head: unset, `off`, junk `linear_first`,
`LINEAR-FIRST` and `yes`, then `on` and `linear-first`. `python hashes.py ident results/hashes.json`,
exit 0: every off and junk arm equals the base file for file (28 reduced files per arm, and the 3
full-size files for the unset arm); `on` equals
`linear-first`; with it on all 28 reduced files differ and the 3 full-size files equal the base.
Each junk value printed `expected linear-first or off; using the default`. Reports carry
`resized_linear_first` only in the on arms on reduced files. The lane's own kept files re-hashed:
24 of 24 before and after equal, the 6 full-size on-files equal (MEASURED).

### 2. The reference, and which copy is closer

Built in the crate (`review-tests.rs` `review_reference`, included for one run by a local,
uncommitted line, run in release, exit 0 on five masters): the master after the neighbourhood stage,
averaged over each 2546 px pixel's exact footprint (overlap weights), then developed at the centre
by the product's `develop_value` (the scene reference). Also the full-size developed picture
averaged over the same footprint in display light (the display reference: the full picture as it
looks when shown smaller), and the lane's `develop_reduced` alone. The desktop's own zoomed-out view
averages the master in scene-linear light and develops after (VERIFIED by reading
`display-region.rs`), so the scene reference is close to what the owner sees at Fit in Strehl.

Mean absolute error of coded luminance, today / new, against the scene reference (MEASURED,
`analyse.py`; SDR in 8-bit codes, HDR in 10-bit PQ codes):

| Picture, copy | dark | mid | texture | glint |
| --- | --- | --- | --- | --- |
| scarab, SDR 2546 | 0.5 / 0.3 | 5.2 / 2.5 | 7.3 / 3.9 | 10.3 / 5.9 |
| wing, SDR 2546 | 0.8 / 0.5 | 5.2 / 2.9 | 7.0 / 4.0 | 7.3 / 4.0 |
| weevil, SDR 2546 | 0.8 / 0.6 | 3.3 / 1.9 | 6.1 / 3.1 | 5.4 / 3.5 |
| bfly8, SDR 2546 (lane's files) | 0.8 / 0.4 | 4.5 / 2.6 | 9.1 / 5.2 | 14.1 / 7.1 |
| scarab, owner's Web (HDR, sharpened) | 2.8 / 1.8 | 15.3 / 7.1 | 20.7 / 10.8 | 12.4 / 16.0 |
| wing, owner's Web | 7.1 / 4.9 | 18.9 / 8.9 | 26.8 / 13.1 | 9.0 / 10.0 |
| weevil, owner's Web | 4.6 / 3.1 | 8.1 / 4.4 | 15.0 / 7.4 | 5.9 / 7.3 |

Against the scene reference the new copy is closer in dark tones, mid tones and texture everywhere,
and in glints when nothing is sharpened. With the owner's sharpening the glint zone is no closer:
the new copy's glint surroundings are brighter than the reference (scarab bias +12 PQ codes) while
its peaks are lower. Against the display reference today's copy is closer in glints by a wide margin
and the two are about even elsewhere (`results/*.json`). So the answer depends on the reference: the
root's reference favours the new copy, the full picture viewed smaller favours today's glints.

How a peak-only measure is fooled (MEASURED, `peaks.py`, the lane's exact measure): nearest-pixel
decimation of the full-size picture, which averages nothing and aliases, scores 0.905 on the scarab
and 1.000 on s650, level with or above the new copy (0.923, 0.991); the display reference sharpened
hard scores 1.27, above the full picture's 0.962. Any copy that skips averaging or overshoots wins.

### 3. Fine structure against the black ground

Where the sharpening sits (VERIFIED by reading): today develop at full size, Mitchell in display
light, the settings' sharpening, scale bar, encode. New: neighbourhood stage, tent in scene-linear
light, develop at output size, compensation 0.1 at 0.8 px (uncored), the settings' sharpening, the
3 x 3 hold of the unsharpened picture, scale bar, encode.

No ringing (MEASURED, `analyse.py` ground block; ground = footprint exactly black at full size).
In 16-bit PNG the new order lights ground pixels only at 1 px from the subject (today's Mitchell also
at 2 px): wing 75 486 against 15 173 lit pixels in the 16 px band, largest 2 515 against 2 730 of
65 535; reduced to 8 bits, 109 against 23 of 321 391 pixels at code 1 or more, 2 against 1 at code
3 or more. Scarab and weevil: no 8-bit code above 0 in the new copy. The JPEG's own ringing is the
same in both orders (wing band maximum 24 new, 33 today). HDR: the band's brightest pixel is under
0.05 nits in both. The tent leaves a skirt one pixel wide of the subject's own light, far under a
code in 8 bits. Edges are not thickened or thinned visibly: the rim's high-pass against the
reference, SDR unsharpened, is 0.98 / 0.99 (scarab), 1.07 / 0.96 (wing), 1.02 / 1.00 (weevil),
today / new; in the owner's HDR copies 0.85 / 0.82, 1.22 / 1.01, 1.07 / 0.98: today's edges are
crisper than the reference, the new ones match it or are a little softer.

### 4. The 1 to 2 % lower HDR peaks at 2546 px

Explained, not a coding defect (MEASURED, `peaks.py`, the lane's measure re-run on its own files;
the lane's numbers reproduce exactly). Unsharpened HDR, nits:

| Picture | today | new | scene ref | display ref | tent alone |
| --- | --- | --- | --- | --- | --- |
| bfly8 | 602 | 588 | 672 | 678 | 591 |
| s650 | 858 | 851 | 864 | 864 | 849 |
| scarab | 414 | 472 | 506 | 461 | 471 |
| scarab, owner's Web (sharpened) | 558 | 476 | 506 | 461 | - |

The HDR rendering has no shoulder, so the order gains little; the new copy equals the tent alone,
because the hold stops the compensation from raising any local maximum. Both copies sit below the
reference. With the owner's sharpening today's copy overshoots the reference and the new one stays
under it: the gap grows from 2 % to 15 %. That is verdict 1's failing case.

### 5. Brightness: the plan's 6 to 8 %, or the lane's reading

The lane is right (MEASURED). Today's reduced copy keeps the full picture's mean display light
exactly (1.000 on scarab, wing, weevil and bfly8). The plan's 6 to 8 % is the gap between two orders
on a box prototype. The new SDR copy is brighter in mean display light by 4.8 % (scarab), 0.7 %
(wing), -0.4 % (weevil) and 6.9 % (bfly8); the scene reference by 2.5, 0.05, -0.4 and 3.9 %. Mean
coded lightness differs by 1.1 % or less and mean CIE L* over the subject by 0.3 or less between
today and new: the owner would see no overall shift either way. In bright and glint areas the new SDR copy
is about 2.5 L* brighter than today's on the scarab and 4 on bfly8, matching the scene reference
(and Strehl's own Fit view) rather than the full picture viewed smaller. In the owner's HDR Web copies
mean light differs by +1.1 % (scarab), -1.7 % (wing) and -1.4 % (weevil), new against today.

### 6. The desktop

By reading (VERIFIED): the Export station's batch (`export-station.rs` `run_batch`) calls
`DevelopmentJob::export_with`, which passes its image and recipe unchanged to
`strehl_edit::export_image_with` (`development-job.rs`); the editor loads that image from the run's
`master.tiff` by `load_tiff`, as the example does (`edit-workspace.rs` `open`); the canvas calls
`render_export_preview`. Both reach `Job::staged_buffer`, and `Stages::new` reads the switch from the
process. The export runs in the desktop's own process; the desktop strips `STREHL_*` only from child
processes (`jobs.rs`), and no desktop code sets or clears this variable. The owner's installed
desktop would follow the switch only if started with it in its environment.

By a test at the shared boundary (VERIFIED, `review_boundary`, release, exit 0 with the switch on
and with it unset): `export_image` (the example's call) and `export_image_with` with the desktop's
extras write the same PNG pixels, both report the flag as read, and `render_export_preview`'s 8-bit
canvas equals the written file's 16-bit codes reduced as the preview reduces them.

UNVERIFIED: a reduced file written by the desktop (neither the lane nor this review ran one).
The two `desk-export-station-web-*.jpg`: screenshots of the lane's own release desktop, offscreen at
1680 x 1050, `LOCALAPPDATA` in scratch so the desktop's default presets were used (Web = JPEG sRGB
2560, sharpening off, not the owner's Web preset), the Export station at Fit (the 2560 px canvas
scaled into the window by the UI), saved as JPEG. They show that the canvas follows the switch; they
are not native pixels and not the owner's preset, and the lane's pixel counts are counts of
screenshots.

### 7. D2

Sound in part. The band reading uses the product's own exports (sound). The roll-off arms are the
Python twin only, on the default recipe plus the key, not on the owner's recipes, which carry the
adaptive spatial treatment (Soften highlights 0.25, local contrast 0.7); the `log08` crop is a twin
rendering. T is the single brightest subject luminance, so one pixel sets every glint's roll-off
(ARGUED: fragile to a hot pixel or a stray specular dot). The lane says acceptance step 1 was not
run as specified.

Would the owner see it: at full size, yes, whiter cores (the lane's two crops). At the web size, not
measured.

Does an existing control do it (MEASURED, `d2-controls.py`, the product's own full-resolution
exports of the scarab's glint field with the owner's recipe, one control changed, Exposure +-1/8
stop for slopes): the cores flat today (100 % at the shoulder, 0.03 codes per stop). Glints at 0
leaves 58 % of them flat and grades the rest (8.1 codes per stop) while the rest of the subject
moves 0.4 codes; Glints 0.25: 78 % flat, 1.9 codes per stop, 0.3 codes. Highlights and Whites at
-100 grade them (20 codes per stop) but darken the rest by 15.6 codes; Exposure -2 by 42. No arm
makes a white core (0 % in all): today's shoulder keeps hue (`image.rs` `highlight_shoulder`). So
the existing Glints slider already grades the cores without touching the rest; only the white-hot
core is new with D2. Crops: `pictures/d2-existing-scarab-x6000-y3000-s380-{owner,glints0,hlwh-100}-e0.png`,
the same place as the lane's `d2-...-today-e0.png` and `...-log08-e0.png`. Advice: put Glints 0
beside the lane's `log08` crop before building D2.

### 8. The owner's A/B

The owner's Web preset (above), today's file and the new file written by the lane's head build, and
the scene reference, crops of 400 x 400 native pixels of the 2546 px copy. One display transform for
all: Rec.2020 nits to Rec.709, divided by 203, extended Reinhard with white at 1000 nits, sRGB, 8
bits (`crops.py`). Regions found automatically (most glint footprints; most subject pixels within
2 px of the black ground). Files `pictures/d5-ab-<subject>-<region>-r2546-x<x>-y<y>-s400-{today,new,ref}.png`.
Mean absolute difference to the reference in display codes, today / new, in brackets.

- Scarab glints, x 1260, y 620 (4.9 / 4.0): the yellow ridges; today's are crisper and a little
  hotter at their brightest points, the new ones softer and closer to the reference.
- Scarab legs against the ground, x 1200, y 1280 (0.30 / 0.26): the leg edges and spines; the new
  edge is a touch softer, no light in the ground in either.
- Wing glints, x 1480, y 360 (2.0 / 1.6): the coloured interference bands; nearly the same, today's
  a little more contrasty.
- Wing veins against the ground, x 740, y 420 (1.7 / 1.3): the fine veins; today's crisper, the new
  ones match the reference's weight; the ground stays black in both.
- Weevil scales, x 1200, y 560 (4.1 / 3.5): the turquoise scales; the new copy slightly smoother.
- Weevil hairs against the ground, x 1780, y 400 (2.1 / 1.7): the leg hairs; the same thickness, the
  new ones a little softer, no halo.

The differences between today and new are small on the owner's preset (0.25 to 4.3 display codes on
average per crop, MEASURED, `results/crop-diffs.json`); expect the owner to need a side-by-side
viewer at 100 %.

## What was run (all in this worktree or its scratch; builds in the lane's target dir)

Environment for every build: `CARGO_TARGET_DIR=C:\strehl-scratch\impl\wt\finish-export\target`,
`CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only debug, NASM from
`%LOCALAPPDATA%\bin\NASM`. No quiet flag present at any start. No GPU used; the GPU lock was not
taken. No timings. Host shared with other lanes.

| Command (scripts in `reviews/finish-export/scripts/`) | Exit |
| --- | --- |
| `build-example.sh base` (cargo build --release --locked -p strehl-edit --example d5-export, base sources) | 0, "Compiling strehl-edit" |
| `build-example.sh head` | 0, "Compiling strehl-edit" |
| `run-ident.sh` (35 runs), then `python hashes.py ident results/hashes.json` | every run 0; 0 |
| `test-review.sh ... review_finish::review_transfer` (release test, review module included locally) | 0 |
| `... review_hold_and_saturation` | 0 |
| `STREHL_RESIZE_ORDER=linear-first ... review_boundary`, and unset | 0, 0 |
| `run-ref.sh` (`review_reference` on scarab, wing, weevil, bfly8, s650 at 2546) | 0 each |
| `run-review.sh` (today and new, three subjects, five settings each) | 0 each |
| `check-edit.sh`: `cargo test --locked -p strehl-edit` | 0, 230 passed (the lane's count) |
| `cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings` | 0, "Checking strehl-edit" |
| `cargo fmt -p strehl-edit -- --check` | 0 |
| `mutate.sh nohold`, `mutate.sh mitchell` (lane's linear-first tests on a mutated tree, restored after) | 101, 101 (as wanted) |
| `python scripts/check-defaults.py` | 1: 30 undeclared switches and a bookkeeping failure, as the lane recorded; `STREHL_RESIZE_ORDER` declared |
| `analyse.py`, `peaks.py`, `crops.py`, `d2-controls.py` (`run-d2.sh`: 15 exports, 0 each) | 0 |

The review module (`review-tests.rs`) is not part of the product. It was included by a local line at
the end of `export-pipeline.rs` (its header gives the line), and the file was restored with
`git checkout` before the lane's tests, clippy and fmt ran.

## Not checked, and why

- A reduced file written by the desktop: no control command writes one, and a click is not allowed.
- Rule 51 timings: reserved for the `accept` lane.
- D2's roll-off on the owner's recipes (the twin has no spatial treatment), and D2 at web size.
- The specification's step 4 (the desktop's zoomed-out view): not in the lane's brief.

## Evidence labels for the lane's headline claims

| Lane's claim | Label after review |
| --- | --- |
| Off byte-identical, every format | VERIFIED (two further masters, both crop geometries, junk values) |
| Scarab 1188 px glint peak 0.88 against 0.55 | MEASURED, reproduced; the measure can be fooled (question 2) |
| Overall lightness within 2 %, ground black | VERIFIED; a 1 px skirt under one 8-bit code |
| HDR peaks 1 to 2 % lower at 2546 | MEASURED, explained; 15 % lower on the owner's sharpened preset |
| The plan's 6 to 8 % loss is wrong | VERIFIED |
| Transfer within 0.05 of Mitchell with sharpening | Fails when measured through the product (finding 2) |
| Cyan granules less saturated in the new copy | Not reproduced; the new copy is closer to the reference's chroma |
| Desktop follows the switch | VERIFIED for the canvas and at the shared boundary; a desktop-written file UNVERIFIED |
| D2: build the roll-off at knee 0.8, leave the band arm | ARGUED; the Glints slider already grades cores; only white cores are new |
