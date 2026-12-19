# Review qf-review-hdrneg: the HDR curve's negative channels (lane qf-hdrneg, log entry Q20)

Independent review of lane `qf-hdrneg` (record `../qf-hdrneg.md`; code `fad53c4ab`, head `91d921b20`, base
main `06310a46f`). Worktree `C:\strehl-scratch\impl\wt\qf-review-hdrneg`, branch `impl/qf-review-hdrneg`.
Scratch `C:\strehl-scratch\impl\qf-review-hdrneg\`. Work from 08:45 to about 09:40 on 2026-12-19, the owner
away (`idle.ps1`: `idle_s` over 83 000, `wow=0` at every export; ledger `tables/exports-ledger.tsv`). No
render, no desktop, no rig. Nothing in the library or among the published files was changed; the
owner's masters were only read. Under `%LOCALAPPDATA%\strehl` only `export-presets.json` and
`projects.json` were copied to scratch and read there.

## Verdict

**(2) Correct as code, but `odd` is not the right form for the picture, and no form of this switch
gives the glints their true colour.** The switch does exactly what it says, off is free and
byte-identical, and the pair for the owner differs only by the switch. But against a reference that
keeps hue and chroma (the same curve on the luminance norm), `odd` is not nearer than today over the
picture: it is nearer in the darkest tones, farther in the mid-tones where most visible out-of-sRGB
colour lies (on all seven pictures measured), and it turns hue slightly more. In the dragonfly's glint
cores it whitens real colour (saturation 0.878 to 0.755 of the developed colour's) while turning the
hue a little less. Every arm turns those glints 8 to 14 degrees toward green: that comes from the
curve's shoulder on the positive channels, which Q20 does not touch.

**Expected preference:** today (`pass`), or neither clearly. Nothing measured here predicts that
the owner, who prefers today's hue and wants true colour in glints, will prefer `odd`.

Two small defects (section A): the learned-development snapshot's `developed_pixel` follows the switch
while `LinearImage::developed_pixel` does not, so a lib test fails with the switch on; and on keyed
grounds `odd` lifts a handful of pixels from exact black to at most 0.0025 nits.

The flaky test is not this change: it fails on main as often as on the lane's head (section B).

## Method

- **Builds (mine).** The lane's head with my research code only (`scripts/build2.ps1`): example
  `qrv-export` (public interfaces: `export_image`, `gain_map_renditions`) and the release lib tests,
  "Compiling strehl-edit" seen, exit 0. Main `06310a46f` from `git archive` into
  `scratch\base-src` with the same example, in its own target folder (a shared target folder served a
  stale binary once; caught by hash and by the test list, rebuilt in separate folders, all evidence
  below is from the separate builds). Hashes: head export `8dec15a6...`, base export `7f602030...`,
  head lib tests `37146e9a...` (flaky runs, switch-on run), head lib tests with the final harness
  `296be01b...` (`target-head`, every dump; built before `cargo fmt` touched my two files, layout
  only), base lib tests `d513c32b...`.
- **Harness (mine, own commit, patch beside this record).** `qrv_dump` in
  `crates/strehl-edit/src/qf-review-hdrneg-tests.rs` (ignored). For every pixel of the samples the
  export develops (`staged_for_finish`: neighbourhood stage and Relief), it forms `pre` (the developed
  value before the display curve), the product's `Pass` and `Odd` (`developed_sample`), and carries
  each to the export's light (`convert_from_linear_srgb`, x reference white, `hdr_gamut` at the
  1000-nit peak): exactly the values the HDR AVIF codes. It also forms
  - **refY**: the same curve applied to the luminance norm (the placement's own norm,
    `max(Y, 0.0722 max)`) as one gain `T(n)/n` on all three channels. It keeps the developed colour's
    hue and chroma exactly; it is today's curve, not a second tone curve.
  - **refM**: the same with the largest channel as the norm (brackets refY).
  - **gain**: a candidate form, a negative channel scaled by the pixel's own tone gain `T(n)/n`, the
    other channels as today.
  It writes every pixel with a negative channel in `pre`, one in 16 of the others as a control, and
  whole windows for the crops. Commands: `scripts/dump2.sh <name> <master> <recipe>`.
- **Pictures** (masters read only; recipes copied from the library): moth (owner's master), green
  scarab, glitter weevil and dragonfly (fresh re-stacks, the lane's recipes), dragonfly **published
  master**, and two pictures the lane did not use: **lycorma** (unkeyed) and **harlequin** (unkeyed),
  owner's masters and recipes.
- **Measures.** dE ITP (BT.2124) at absolute light; ITP chroma and hue; and, to take intensity out,
  CIE 1976 u'v' saturation (distance from D65) and hue angle against `pre`'s chromaticity
  (`scripts/analyse.py`, `uv.py`, `region.py`).

## A. Is it correct as code?

**Off is main, byte for byte; SDR is untouched; the gain map follows (MEASURED, my builds,
`scripts/exports.py`, owner's presets from a scratch copy).** On lycorma, a picture the lane did not
use:

| Export | main | head unset | head `pass` | head `odd` |
| --- | --- | --- | --- | --- |
| HDR preset (AVIF, Rec.2020 PQ, q100, speed 2, full size) | `a960f6b9...` | equal | equal | `770422d9...` |
| Web preset (HDR, 2546 px, Mitchell, sharpening) | `f4357bc3...` | equal | equal | `71f536c2...` |
| SDR sRGB AVIF at the Web size | `a92ec711...` | | | equal |
| SDR sRGB 16-bit TIFF, full size | `44d8d411...` | | | equal |
| SDR Display P3 16-bit TIFF, full size | `047d0395...` | | | equal |
| Web preset with `gain_map: true` | `f00752ea...` | | equal | `e8f5b09d...`; its primary (SDR) image decodes identical |

**Every pixel with no channel under zero is unchanged, bit for bit (MEASURED, `qrv_dump`, every pixel
of seven 60.2 MP masters, 421 M pixels):** 0 changed in the developed value and 0 in the export light
after `hdr_gamut`; my own copy of the curve equals the product's `Pass` and `Odd` on every pixel
(0 mismatches at a tolerance of 2e-5 relative). Pixels with a negative channel: dragonfly re-stack 1.01 %, published dragonfly 1.20 %,
moth 6.46 %, green scarab 4.73 %, weevil 4.27 %, lycorma 4.45 %, harlequin 8.34 %.

**The switch is read once (VERIFIED by reading).** `hdr_curve_negative_odd()` is a `OnceLock`;
`NegativeCurve::from_switch()` is called once per export (`avif.rs` `color_pass`, which the plain AVIF,
the Web preset and the gain map's HDR side share), once per display region (`display-region.rs`), and
once per learned region. Off, the only per-sample addition is a `match` inside the branch for a
negative channel that already existed (ARGUED; no timing taken, none allowed). One exception: the
learned-development snapshot's `developed_pixel` (`learned-development.rs:224`) reads it per call; only
tests call that function.

**The desktop's HDR view follows the switch through the same function (VERIFIED by reading):**
`render_display_region_mode` reads the mode once and passes it to `developed_sample` for the float
texture. **Other consumers:** the histogram (`Histogram::from_rgb8`), the clipping overlay, previews
and thumbnails read SDR codes and cannot move. The adaptive analysis, the effect preview and the
magic-area colour pick read `developed_pixel`, which stays `Pass` (section E); the colour pick clamps
negative channels to 0 first, so it would not move either way. The gain map's HDR side follows
(hash above); its SDR base does not.

**A defect, small: two `developed_pixel`s disagree with the switch on (MEASURED).** With
`STREHL_HDR_CURVE_NEGATIVE=odd` the lib test
`learned_development::tests::bypass_reuses_existing_nonzero_edit_paths_for_absent_disabled_and_zero_assets`
fails (`learned-development-tests.rs:220`, release lib binary and the debug suite): the snapshot's
`developed_pixel` follows the switch, `LinearImage::developed_pixel` does not, and the test pins them
equal. No product path calls the snapshot's function, so no picture moves; but the lane's statement
(and its `check-defaults.py` row) "developed_pixel never reads it" is true of one of the two only.
Fix: give the snapshot's `developed_pixel` `NegativeCurve::Pass` like the other (one line).

**The curve at zero (ARGUED from the formula, VERIFIED by the lane's unit test and my copy):** `odd`
is continuous, odd and monotone, with one slope `1 - contrast` (0.45) through zero, so it is C1;
its second derivative changes sign at zero (the S-curve's toe is mirrored). Today's `Pass` has a kink
(slope 1 below, 0.45 above). Neither shows a seam in the crops.

**Checks (MEASURED, `scripts/checks.sh`, own target folder, "Compiling strehl-edit" and "Checking
strehl-edit" seen):** `cargo test --locked -p strehl-edit` exit 0; with the switch `odd`, exit 101:
the learned-development test above and `export-freeze` (expected: the switch changes HDR bytes);
`cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings` exit 0;
`cargo fmt -p strehl-edit -- --check` exit 0 (the lane's files were clean; my two new files needed
formatting); `cargo check --locked -p strehl-ui --all-targets` exit 0. `scripts/check-defaults.py`
exits 1 at the head **and at main** ("the partition does not sum to the total found": 367 of 369 at
the head, 366 of 368 at main): a gap of two that predates the lane; the new switch is declared.

## B. The flaky test

`relief::tests::a_look_edit_keeps_the_field` (`relief-tests.rs:294`, "a look edit rebuilt the field").
MEASURED, `scripts/flaky.sh`, release lib binaries, the machine loaded by exports and analyses:

| Run | main | lane's head |
| --- | --- | --- |
| Full lib binary, parallel, 200 runs | 27 failed (13.5 %) | 19 failed (9.5 %) |
| Full lib binary, `--test-threads=1`, 100 runs | 0 (one run failed another test, below) | |
| The 13 `relief::` tests only, parallel, 300 runs | 16 failed (5.3 %) | 19 failed (6.3 %) |
| The test alone, `--exact`, 300 runs | 0 | |

Every parallel failure is this one test; no other test failed in 1 000 parallel runs. It fails
with only the relief tests running, never alone and never serially. 27 against 19 is not a
difference (Fisher's exact test p = 0.27, DERIVED).

**Cause (VERIFIED by reading, consistent with the counts):** the test calls `relief()` twice and
asserts the two results share one field (`Arc::ptr_eq`). Fields live in a process-wide cache that
keeps eight (`REMEMBERED = 8`, `relief.rs:88`, eviction in `slot()`). The thirteen relief tests run in
parallel in one process and make about twenty fields; when more than eight are made between the two
calls, the first field is evicted and the second call rebuilds it. A race between tests sharing a
global cache, on main since the relief lane; the lane's change touches no relief code and adds no
field-making test to the binary. A second timing-dependent test showed once in the serial runs, on
main: `display_region::tests::cancellation_during_development_publishes_no_partial_pixels`
(`display-region-tests.rs:236`), 1 of 100, the machine loaded; not investigated further. Fix (not made): key the test's image so its slot cannot be evicted
(for example hold the first `Arc` and assert on content, or run the relief tests serially).

## C. Is `odd` right for the picture, or only different?

**The reference.** refY (above) applies today's curve to the pixel's luminance norm and scales all
three channels by one gain: the hue and the chroma of the developed colour (master plus recipe) are
kept, the tone is today's. It takes no side between `pass` and `odd`: both act only on the negative
channel, refY treats every channel alike. Its limit: today's look itself is a per-channel curve that
makes in-gamut colours more saturated than refY (u'v' saturation x1.15 to x1.23 at 20 to 100 nits
on every picture); so I also compare with a **look-matched** reference: refY with its ITP chroma scaled
by the median today/refY chroma of in-gamut pixels at the same light.

**Controls first (MEASURED, `analyse.py`, on in-gamut pixels with refY as the input):** refY against
itself reads 0; refY with linear chroma x1.3 reads a chroma ratio 1.22 / 1.26 / 1.31 (p5/50/95); 30 %
toward grey reads 0.70 / 0.72 / 0.76; a 10-degree turn in the T-P plane reads 10.0 at p5, p50 and p95.
The metric sees saturation and hue. u'v': refY reads ratio 1.000, turn 0.00 against `pre` on every
band (where no arm reaches the peak), as it must.

**Whole pictures, negative pixels over 0.5 nit (MEASURED, dE ITP to refY p50 / p95; share where `odd`
is nearer than today):**

| Picture | today | odd | gain | odd nearer |
| --- | --- | --- | --- | --- |
| dragonfly (re-stack) | 12.2 / 53.7 | 11.5 / 37.0 | 10.9 / 34.2 | 60 % |
| dragonfly (published master) | 11.0 / 28.1 | 10.7 / 29.7 | 10.0 / 28.8 | 51 % |
| moth | 10.2 / 28.7 | 11.8 / 30.1 | 10.0 / 28.6 | 44 % |
| green scarab | 4.00 / 12.6 | 4.56 / 14.7 | 3.27 / 11.8 | 40 % |
| glitter weevil | 7.80 / 25.7 | 7.75 / 23.7 | 7.01 / 23.9 | 54 % |
| lycorma (not the lane's) | 13.5 / 23.4 | 13.3 / 25.7 | 13.3 / 24.0 | 76 % |
| harlequin (not the lane's) | 16.2 / 22.4 | 17.5 / 25.6 | 17.0 / 23.5 | 51 % |

**By light: the answer turns on the tone gain `T(n)/n` (MEASURED; `analyse.py` "by refY light").**
Share of negative pixels where `odd` is nearer refY than today:

| Picture | 0.5-5 nits | 5-20 | 20-50 | 50-100 | 100-203 | over 203 |
| --- | --- | --- | --- | --- | --- | --- |
| dragonfly (re-stack) | 95 % | 88 % | 21 % | 10 % | 32 % | 64 % |
| dragonfly (published) | 91 % | 75 % | 14 % | 19 % | 35 % | 17 % |
| moth | 77 % | 62 % | 15 % | 3 % | 23 % | 44 % |
| green scarab | 63 % | 29 % | 3 % | 3 % | 16 % | 32 % |
| glitter weevil | 90 % | 66 % | 8 % | 1 % | 27 % | 44 % |
| lycorma | 88 % | 66 % | 19 % | | | |
| harlequin | 62 % | 52 % | 39 % | 17 % | | |

DERIVED from the formula (contrast 0.55), and it explains the table: refY scales a negative channel
by `T(n)/n`; today scales it by 1, `odd` by about `1 - contrast` = 0.45 near zero. `T(n)/n` is 0.49 at
1 % of white, 0.64 at 5 %, 0.95 at 18 %, 1.00 at 21 %, 1.16 at 50 %, 1.00 at white and 0.58 at three
times white. So today is right
where the tone gain is near 1 (the mid-tones, where most visible out-of-sRGB colour sits) and `odd`
is right only in the deep shadows and in highlights well over white. Against the look-matched
reference today is nearer than `odd` in every band from 5 to 203 nits on all seven pictures (for
example moth 50-100 nits: 16.2 against 22.1; green scarab 20-50: 22.6 against 24.4).

**Intensity-free: saturation and hue in u'v' against the developed colour (MEASURED, `uv.py`, pixels
where no arm reaches the peak; saturation ratio arm / `pre`, median turn):**

| Picture, negative pixels | today | odd | in-gamut pixels, same light (today = odd) |
| --- | --- | --- | --- |
| moth, 20-100 nits | 1.032, 4.3 deg | 1.014, 5.1 deg | 1.168, 1.4 deg |
| green scarab, 20-100 | 0.988, 1.6 | 0.944, 1.9 | 1.150, 1.0 |
| weevil, 20-100 | 1.012, 2.8 | 0.991, 3.2 | 1.151, 1.1 |
| harlequin, 20-100 | 1.137, 7.5 | 1.123, 8.1 | 1.200, 0.6 |
| dragonfly re-stack, 20-100 | 1.012, 3.8 | 0.985, 4.3 | 1.226, 0.7 |

So in the mid-tones `odd` takes 1 to 4.5 % of saturation off colours that today already gives less of
the look's boost than in-gamut colours get, and turns hue 0.3 to 0.8 degrees more. That is the
"slight loss of saturation" the lane saw; by this reference it is a step away, not a correction.

**The dragonfly's cyan glints (MEASURED, `uv.py`, `region.py`, `glint-sign.py`; negative pixels over
203 nits, re-stack):**

| Glint pixels | n | today | odd | gain | refY |
| --- | --- | --- | --- | --- | --- |
| no arm at the 1000-nit peak: saturation / `pre` | 84 539 | 1.013 | 1.031 | 0.958 | 1.000 |
| same: hue turn (toward green) | | 12.1 deg | 11.5 deg | 10.5 deg | 0.0 |
| same: distance u'v' x1000 | | 25.5 | 23.0 | 18.6 | 0 |
| an arm at the peak (the cores): saturation / `pre` | 51 266 | **0.878** | **0.755** | 0.718 | 0.497 |
| same: hue turn (toward green) | | 13.8 deg | 9.4 deg | 8.2 deg | 0.0 |
| same: distance u'v' x1000 | | 38.5 | 41.9 | 44.7 | 60.7 |

- The master's colour there: the developed colour's hue lies between the BT.709 green and blue
  primaries (cyan); the master after placement, before the recipe, has R:G:B over Y about
  -0.29 : 1.30 : 1.79 (median of its negative glint pixels over 203 nits) in the window (6300, 1470, 360, 360) that the re-stack review measured from the
  RAWs (camera 0.22 : 1 : 1.30 white balanced; BT.709 0.32 : 0.93 : 3.39 over Y for the pinned quads).
  The master is already less blue than the RAWs say; neither arm changes that.
- **Does `odd` move the export toward the master's hue and saturation?** Below the peak, barely:
  saturation 1.013 to 1.031 (no whitening), hue turn 12.1 to 11.5 degrees, u'v' distance 25.5 to 23.0.
  **In the cores, it whitens real colour:** saturation 0.878 to 0.755 of the developed colour's, hue
  turn 13.8 to 9.4 degrees; the u'v' distance grows 38.5 to 41.9. The cores are whiter because `odd`
  lifts the negative red (more light) and the 1000-nit peak's gamut map then desaturates more pixels
  (21.9 % of glint pixels reach the peak with `odd`, 15.2 % today). refY is no guide in the cores: it
  is brighter still and the peak whitens it most (0.497).
- **What turns the glints:** every arm turns them 8 to 14 degrees toward green. In-gamut highlights
  turn and lose saturation the same way (over 203 nits, in-gamut: saturation x0.57 to x0.96, turn 3.6
  to 8 degrees, by picture). That is the per-channel shoulder above white (`1 + (x - 1)(1 - contrast)` compresses
  the larger channel, blue here, more than green), with the peak's gamut map. Q20 cannot fix it.
- On the **published** dragonfly master, whose glints are the clipped white plateaus, `odd` is nearer
  refY on only 17 % of glint pixels (dE p50 24.5 against 21.7 today), and no glint reaches the peak.
  The lane's headline glint effect belongs to the re-stack.

**The lane's argument that `odd` treats "a colour just outside sRGB like its neighbour just inside"
(ARGUED there) does not survive:** it holds for the slope at zero only. Away from zero the
neighbour-consistent treatment of a negative channel is the pixel's own tone gain, which is today's
slope 1 in the mid-tones, not `odd`'s.

**What would be the right form, if any:** the gain form (a negative channel x `T(n)/n`) is nearest
refY in most bands and pictures (table above), is equal to or nearer than today in the mid-tones, keeps
every in-sRGB pixel bit for bit, and is continuous at zero (with a smaller kink than today's). But its
gain is small except in the re-stacked dragonfly's glints, where it whitens the cores even more
(0.718). I would not build it for the glints. If the owner wants true colour in glints, the lever is
the shoulder (a hue-keeping treatment above white) and the peak, a separate item that would change
in-gamut highlights too.

## D. Whole-frame audit: lycorma and harlequin (unused by the lane), and the dragonfly again

- **Worse with `odd`, every picture (MEASURED above):** hue turns 0.5 to 1.8 degrees more at p50
  (ITP, against refY: lycorma 4.9 to 6.5, harlequin 5.7 to 7.5, moth 4.1 to 5.5); mid-tone
  saturation of out-of-sRGB colour 1 to 4.5 % lower. Harlequin's orange hair: dE to refY p50 16.2 to
  17.5, p95 22.4 to 25.6 (crop 3). Lycorma: little moves (negative pixels over 0.5 nit are 0.05 % of
  the frame); one orange patch (crop 6).
- **The ground (MEASURED, `blacks.py`, `blacks-decoded.py`, `decoded.py`).** `odd` never darkens a
  pixel to black. It **lifts** pixels that are exactly black today (negative-dominated noise that
  `hdr_gamut` maps to 0) to light: weevil 15 (dark key), green scarab 34 (ground key; 8 more than
  20 px from any lit pixel), moth 183, lycorma 75, harlequin 86 (unkeyed); at most 0.0025 nits, PQ
  code at most 11 (p50 1 to 3). They survive coding (green scarab: 30 of 34 non-black in the lane's
  decoded `odd` file, largest code 11; today's file 5, largest 2), inside the codec's own churn of black
  pixels (4 774 lost, 4 874 gained on that file). Invisible on any display, but the lane's "keyed
  grounds stay pure black" holds only to the codec's floor, not exactly. Unkeyed corners: lycorma +0.1
  to +0.2 codes (of about 45 to 54).
- **Seams, outlines, banding:** none seen in the crops; the third heat map shows rings where the
  difference from today peaks (negative magnitudes between about 0.01 and 0.2 of white), not edges in
  the picture. Decoded dragonfly pair (my exports): inside the mask 33.4 % of pixels move 16 codes or
  more (max 769), outside at most 9 codes: the lane's audit reproduces.
- **Dull rims:** the mid-tone saturation loss above is where rims sit; whether a rim reads duller on
  the HDR display is UNVERIFIED.

## E. The adaptive analysis left on `pass`

It feeds the adaptive suggestions (`adaptive.rs`: `luma(..).max(0)` quantiles of sampled pixels, a
chroma in which a negative channel is clamped to 0, the highlight diagnosis), the effect preview
(`adaptive-effect.rs`, a difference map of two `developed_pixel`s), the magic-area colour pick
(negatives clamped to 0) and the "any change" test. Chroma cannot differ by construction. Luma
quantiles of the whole frame, `pass` to `odd` (MEASURED, `analysis-luma.py`, in-gamut pixels weighted
16): p90 and p99 move by at most 0.27 % on seven pictures (dragonfly +0.06 / +0.27 %, moth +0.07 /
+0.05 %, green scarab +0.25 / +0.14 %); p10 moves up to 1.6 % only where it sits in the ground at
1e-4 of white. **Recommendation: keep `Pass`** while `odd` is a switch: the suggestions then cannot
change because a display switch is on, so an A/B of the switch is clean, and the numbers show it
would not matter to any picture. Make the learned snapshot's `developed_pixel` `Pass` too (section A).

## F. Are the three pairs in `for-owner\` a fair test?

- **They differ only by the switch (VERIFIED and MEASURED).** My own build, from the lane's master,
  recipe and the owner's HDR preset, reproduces `dragonfly-today.avif` (`659f576c...`) with `pass`
  and `dragonfly-odd.avif` (`1e03d011...`) with `odd`, and `moth-odd.avif` (`ed0623c5...`) byte for
  byte; `moth-today` and `green-gold-scarab-today` are the lane's main build's files, which equal its
  head unset and `pass` (its ledger) and candidate 20's command-line exports; `green-gold-scarab-odd`
  was not reproduced (UNVERIFIED by me, the lane's ledger only).
- **Masters:** moth, the owner's master (library); green-gold scarab and **dragonfly, the fresh
  re-stacks** (`C:\strehl-scratch\impl\restack\`), not the published masters. The read-me says so. The
  dragonfly's glint effect depends on that choice: on the published master there are no glints at the
  peak and `odd` moves away from refY there.
- **The read-me points to the right places** for the largest change (dragonfly glints at 98 %/30 %,
  63 %/42 %, 71 %/26 %; moth yellow scales at 61 %/14 %, near my worst tile (5440, 640)). It names
  the losses ("a shade paler", "more of its core turns white"). **Not neutral:** "colours ... go through
  the HDR display curve the same way as every other colour, instead of skipping it" presents `odd` as
  the consistent form, which section C does not support. Suggested wording: "with the test switch, the
  deepest colours outside sRGB come out slightly paler, and the brightest cyan glint cores whiter;
  which looks more like the insect to you?"
- The pair is fair as a taste test once the wording is neutral. It is not a test of correctness.

## G. Verdict and expectation

**(2) Correct but the wrong form.** The code is right and safe to keep behind its switch (off is
main's bytes; SDR untouched; two small defects to fix if it is kept: the snapshot's `developed_pixel`
and, if exact black matters, a floor for the handful of lifted ground pixels). `odd` should not become a
default: on a hue- and chroma-keeping reference it is a mild desaturation that is right only in the deep
shadows and the brightest highlights, and its visible change whitens real colour in the dragonfly's
glint cores. If anything is built for Q20 it is the gain form (negative channel x `T(n)/n`), whose
gain is small; for true colour in glints, the shoulder and the peak are the item to open.

**Expectation on my reference:** the owner prefers today (`pass`), or sees no clear difference
outside the dragonfly's glint cores, where today keeps more of the measured cyan.

## Not checked

- What the owner sees on an HDR display; every visibility statement is UNVERIFIED. The crops are SDR
  and clip the colours at issue; the heat maps are exact.
- The desktop was not started; the HDR view's behaviour is read from the code.
- `green-gold-scarab-odd.avif` was not reproduced; the green-gold scarab was not dumped.
- refY is one hue-keeping reference among several (the luminance norm; refM brackets it). A
  colour-appearance target or a measured colour chart was not used.
- No timing (none allowed).

## Files

- This record; `qf-hdrneg/captions.txt` and six crops (`*-today-odd-refY.png`).
- `qf-hdrneg/scripts/`: `analyse.py`, `uv.py`, `region.py`, `tiles.py`, `crops.py`, `blacks.py`,
  `blacks-decoded.py`, `decoded.py`, `analysis-luma.py`, `glint-sign.py`, `exports.py`, `dump.sh`,
  `dump2.sh`, `flaky.sh`, `checks.sh`, `build2.ps1`, `qrv-export.rs`.
- `qf-hdrneg/tables/`: the logs behind every number (analyses, u'v', ground, luma, flaky counts,
  checks, export ledger).
- `qf-hdrneg/qf-review-hdrneg-code.patch`: the harness and example, as committed.
- Kept in scratch until the root's word: `C:\strehl-scratch\impl\qf-review-hdrneg\` (dumps 3.7 GB,
  exports, target folders, binaries).
