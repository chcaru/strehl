# Fix round 2026-12-09, finish lane: black ground, 8-bit dither, HDR gamut, Lanczos rims

**Status:** reported (lane fix-finish-2026-12-09). Author-run; phase 2 (independent review of the
candidates) is owed by the review lane before any default flips. Four default-off switches are on
main; byte-freeze 5/5 with them off. Nothing deployed.
**Worktree:** `C:\strehl-wt\finish` on `fix/finish` from `dca4e743a`; scratch
`C:\strehl-scratch\sw\finish`; crops `C:\strehl-scratch\sw\shared\finish`.
**Instruments:** [finish/](finish/) (`finish-fix.rs` is a strehl-edit example, registered locally
in `crates/strehl-edit/Cargo.toml` only while measuring, as the audit did).

## Answers

| Item | Switch (default off) | Verdict | One-line flip |
| --- | --- | --- | --- |
| 1 Ground pure black | `STREHL_GROUND_REGION=robust` | **Requirement fix, evidence clean on 4 of 5 subjects**; the close tile has no backdrop to key (open, below) | `switch!(ground_region_robust, GROUND_REGION, "robust", false)` -> `true` in `crates/strehl-edit/src/finish-switches.rs` |
| 2 TPDF dither | `STREHL_DITHER=tpdf` | **Not established.** Treads fall 17-41 % -> 2-6 %, but on the review's low-frequency estimator the rounded view is already at the noise floor on these masters; dither adds 0.21 code rms | do not flip on this evidence |
| 3 HDR export gamut | `STREHL_HDR_GAMUT=blend` | Candidate default: hue error p95 halves, luminance kept exactly | `hdr_gamut_blend ... false` -> `true` |
| 4 Lanczos 3 rims | `STREHL_LANCZOS_CLAMP=on` | Candidate default for the optional filter: dark drops beside glints -97 to -99 % (scarab 23913 -84 %) | `lanczos_clamp ... false` -> `true` |

Mitchell stays the default filter. Each flip also changes the switch's declaration in
`scripts/check-defaults.py` (kind `control` -> `quality`) and, for item 1 only, re-baselines
byte-freeze (items 2-4 do not touch the engine photograph).

## 1. Ground pure black

**Mechanism (the review lane's row 7, accepted).** The toe never acts in the dark: `gain =
(soft / l).min(s)` makes placement linear there, black is at or below 0 on four of five masters,
and the ground is real backdrop light 0.0002-0.0008 of the range above it, tinted blue. A toe
reaching 0 below black changes no ground pixel, so this lane did not build one. The fix is the
other route the review names: **a key, seeded whenever its measurement succeeds.**

**Why the key was missing (VERIFIED, desktop `measure_ground_key` and engine `tone ground key`
log lines on the owner's masters and captures):**

| Subject | First rule's refusal | Cause |
| --- | --- | --- |
| Butterfly `stack-1796648455445-2293` | background 6.2 % < 10 % | the ground is four pockets (6.2 / 2.0 / 1.5 / 0.24 % of the frame) split by the wings and pins |
| Striped scarab `stack-1796516720085-650` | largest dark flat region 0.01 % | an under-black rim beside the subject (3.5 % of blocks with median <= 0) drags the p5 floor to about 0, so nothing is "dark" against it |
| Weevil life size `stack-1795460665629-8651` | darkest blocks at or under 0 | the same rim (5.4 % of blocks <= 0; 3.8 % of pixels exactly 0 beside the subject) |
| Weevil close tile `stack-1795476520452-8651` | darkest blocks at or under 0 | the same, and no backdrop in frame (below) |

**The robust region** (`ground-key.rs` `robust_region`, shared by the desktop seed and the engine's
`tone-subject.rs` `measure_ground_region`; `tone-ground.rs` takes its share bound): scan the floor
over block-median percentiles 5, 10, 15, 20, 25, skipping floors <= 0; candidate blocks are
positive, dark (2x floor) and flat as before; the ground is the union of 4-connected pockets of at
least 0.2 % of the frame, provided the largest is at least 4 % and the union at least 5 %. On the
desktop the absolute `DARK_GROUND` bound is read against the baseline's white - black. The
constants are the first rule's otherwise. A first draft scanned to p50 with a 2 % largest pocket:
it keyed the close tile's dim defocused discs (near-edge b0 kept 0.951, gain 0.917; witness
`wclose-ground-nokey-vs-fix-x1568-y2536.png`), so the scan stops at p25 and the largest pocket must
reach 4 %.

**Controls.** Planted (`crates/strehl-edit/tests/ground-robust.rs`, VERIFIED): a 2048 x 1536
master, ground at +0.0004 / 0.0005 / 0.001 of the range (blue 2x) with noise, an under-black rim
around a disc subject and a dark seta at 0.01: without a key over 90 % of the ground codes 1-2;
with the seeded robust key every ground pixel is 0, the seta and the subject are unchanged.
`no_dark_flat_region_is_still_no_region` keeps the refusal. The census's own controls are in
`ground_fix.py` (all-zero image 100 %, planted code-1 square 1 %, identical arms kept = gain = 1).

**Desktop view (MEASURED):** `finish-fix dump` of each owner master at stride 1 with the saved
recipe's key removed (the "before"), then the same with the seed under the switch; ground = the
audit's definition on the before view; detail = coded-luma DoG bands, zones from the before view.
`python finish/ground_fix.py ...`, results `finish/results/ground-desktop.json`.

| Subject | Seeded (share) | Ground at 0 before -> after | Codes 1-2 before -> after | Near-edge b0 kept / gain | Subject b0 kept |
| --- | --- | --- | --- | --- | --- |
| Butterfly | 10.0 % | 82.1 % -> 98.3 % | 16.9 % -> 0.8 % | 1.0000 / 1.0000 | 1.0000 |
| Striped scarab 650 | 61.2 % | 86.8 % -> 99.4 % | 12.8 % -> 0.2 % | 0.9994 / 0.9994 | 1.0000 |
| Weevil life size | 25.5 % | 22.7 % -> 99.8 % | 76.6 % -> 0.1 % | 0.9991 / 0.9991 | 1.0000 |
| Scarab 23913 (no key) | 47.7 % | 1.4 % -> 99.0 % | 81.1 % -> 0.4 % | 0.9999 / 0.9999 | 1.0000 |
| Scarab 23913 (owner's key) | first rule already keyed it | 99.0 % -> 99.0 % | | 1.0000 | 1.0000 |
| Weevil close tile | not seeded (largest pocket 2.2 %) | 40.9 % -> 40.9 % | 34.6 % -> 34.6 % | 1.0000 | 1.0000 |

The residual ~1 % of "ground" at 3 or more is the census's own definition picking up dust and the
pin tips. The near-edge cost is at most 0.09 % of b0 (the audit's budget: 2.5 %).

**Engine photograph `result.tiff` (MEASURED):** `python finish/render_arms.py` (desktop's
environment, render.lock per render, capture listing hash unchanged on every render, rc 0), arms
`STREHL_GROUND_REGION` off vs robust on the same build; `python finish/photo_ground.py`, results
`finish/results/ground-photo.json`.

| Subject | Engine key, off -> robust | Ground at 0 off -> robust | Near-edge b0 kept / gain | Pixels changed |
| --- | --- | --- | --- | --- |
| Butterfly | not applied (6.2 %) -> 10.0 % | 35.8 % -> 98.5 % | 1.0000 / 0.9999 | 11.1 % |
| Striped scarab 650 | not applied (0.12 %) -> 57.2 % | 29.3 % -> 99.5 % | 0.9987 / 0.9987 | 68.9 % |
| Weevil life size | not applied (floor <= 0) -> 25.1 % | 16.6 % -> 99.8 % | 0.9925 / 0.9927 | 56.7 % |
| Scarab 23913 | 37.7 % -> 49.4 % | 99.1 % -> 99.1 % | 1.0000 | 0.9 % |
| Weevil close tile | not applied -> not applied (2.6 % < 4 %) | 37.6 % -> 37.6 % | 1.0000 | 0 (byte-identical) |

Subject b0 kept 1.0000 on all five. The weevil's near-edge 0.75 % b0 loss is the key's feather
removing dim fringe light around the setae; the native crop
`wlife-photo-off-vs-robust-x5488-y1280.png` (256 px at the strongest near-edge change, both arms
then the same x8) shows the setae intact and the lifted green-grey ground gone.

**Open, for the root (and owner):** the close tile (2.83x at closest focus) has no measurable
backdrop: its dark field is defocused body and discs, so no key is seeded and 59 % of the census's
"ground" stays above 0. Keying it costs 5 % of near-edge b0 (above the audit's budget). Whether
that field must render black is an owner call. **Hand-off to the merge/placement owners:** the
under-black rim beside the subject in four of five masters (block medians <= 0, pixels exactly 0)
is what defeated the first rule; it is an engine artefact, not ground.

**Cost (rule 51):** the robust region works on block statistics (one pass over at most five floor
levels of a few thousand blocks), once per run, on the thread that already measures the key.
Timings: see [Timings](#timings).

## 2. TPDF dither

`crates/strehl-edit/src/dither.rs`: a lowbias32 hash of the pixel position gives a deterministic,
monochrome triangular value in (-1, 1) code; its amplitude tapers to 0 under half a code and over
254.5, so anything that rounds to 0 stays 0, nothing at or above 1 reaches 0, and 255 stays 255.
Applied in the desktop view (`display-region.rs`, `image.rs` `render_region_sdr8`), the JPEG export
and the export preview. Off is the old rounding exactly (unit tested).

**Measured on the product view** (`finish-fix dump` of each master with and without the switch;
`python finish/banding_fix.py`, results `finish/results/banding.json`; smooth mask as the audit's):

| Subject | Smooth share | Treads >= 8 px, rows (cols) off | tpdf | LF error rms sigma 4 off -> tpdf | sigma 8 | Total error rms |
| --- | --- | --- | --- | --- | --- | --- |
| Weevil close tile | 29.3 % | 41.4 % (41.3) | 6.2 % (6.2) | 0.034 -> 0.035 | 0.017 -> 0.018 | 0.29 -> 0.50 |
| Scarab 23913 | 2.2 % | 31.7 % (27.5) | 4.7 % (3.9) | 0.045 -> 0.035 | 0.021 -> 0.019 | 0.29 -> 0.50 |
| Butterfly | 0.8 % | 20.5 % (17.9) | 3.1 % (2.4) | 0.030 -> 0.036 | 0.016 -> 0.016 | 0.29 -> 0.50 |
| Weevil life size | 0.4 % | 17.1 % (11.4) | 3.1 % (2.2) | 0.025 -> 0.037 | 0.009 -> 0.016 | 0.29 -> 0.50 |
| Striped scarab 650 | 1.0 % | 24.4 % (27.8) | 4.7 % (5.1) | 0.034 -> 0.037 | 0.020 -> 0.017 | 0.29 -> 0.50 |

Black kept black and white kept white on every pixel of all five (1.000000); mean code shift
<= 0.002. Tread shares are now pixel-weighted over strips and counted along columns too (the
review's aggregation and direction points).

**Control for the low-frequency estimator** (`python finish/lf_control.py`,
`finish/results/lf-control.json`): a ramp of one code per 24 px. Clean, rounding reads 0.133
(sigma 4) against tpdf's 0.035, so the estimator does fail real banding. With 0.2 code of noise
already in the signal rounding reads 0.064; with 0.3 it reads 0.037, the same as tpdf (0.041).
The masters' smooth areas sit in that second regime: their own noise already decorrelates the
rounding at the scales the estimator sees. **So on these five subjects the dither does not reduce
low-frequency quantisation error** (scarab 23913 is the one gain, 0.045 -> 0.035 at sigma 4); it
breaks the runs and adds 0.21 code rms. The high-passed native crop
`wclose-dither-off-on-x9216-y4096-hp16.png` (256 px, (code - Gaussian 4 of the float) x16 + 128,
identical transforms) shows fine contour arcs without dither and none with it, at 16x contrast
only. JPEG export at q100 (close tile, 2048 px crop): treads 34 % (58 % along columns) -> 16 %
(25 %); file +36 %.

Verdict: the regime the dither fixes (clean gradients under 0.2 code of noise) is not shown on the
owner's current masters; keep the switch off unless the review's phase 2 finds a case it fixes.
Desktop smoothness: [Timings](#timings).

## 3. HDR export gamut

`avif.rs` `hdr_gamut`: light outside 0..peak in the output space is mapped by `gamut_map` (the
SDR path's blend toward grey of the same luminance) scaled to the peak, instead of clamping each
channel. In range it is the identity.

`python finish/exports_fix.py` (product export through the desktop's job, 2048 px crops at the
densest out-of-gamut window; decoded with avif-extract and ffmpeg) then `python
finish/hdr_gamut.py` (OKLab against the unclipped value; results `finish/results/hdr-gamut.json`):

| Subject | Out of range | Hue error p50 / p95, clamp -> blend (deg) | Lightness error p95 (x100) | Luminance error p95 |
| --- | --- | --- | --- | --- |
| Butterfly | 2.4 % | 2.5 / 16.6 -> 1.3 / 9.6 | 0.63 -> 0.23 | 2.8 % -> 0 |
| Scarab 23913 | 11.0 % | 1.9 / 25.7 -> 1.1 / 14.7 | 1.34 -> 0.37 | 9.1 % -> 0 |
| Striped scarab 650 | 3.1 % | 1.9 / 15.5 -> 0.7 / 7.5 | 0.57 -> 0.33 | 4.4 % -> 0 |
| Weevil close tile | 0.5 % | 4.7 / 45.3 -> 3.0 / 37.8 | 8.72 -> 4.81 | 33.6 % -> 0 |

Chroma kept falls slightly (0.82-0.92 -> 0.81-0.90 at p50): the blend gives up saturation to keep
hue and luminance, which is the intent. The decoded products follow their own twin (median
0.55-0.62 code) and not the other arm's (2.8-3.4 codes) where the two maps differ by more than 4
codes, so the switch reaches the file. Cost: one branch per out-of-range pixel in the export only.

## 4. Lanczos 3 rims beside glints

`resample.rs` `resize_clamped`: each output of a Lanczos 3 resize is held inside the per-channel
min/max of the source samples under the main lobe of both passes. Mitchell is untouched.

`python finish/lanczos_rims.py` on the web-size exports above (dark drop = more than 150/1023
under a box-filter reference; results `finish/results/lanczos.json`):

| Subject | Dark drops: Mitchell / Lanczos / Lanczos clamped | Holes | b0 gain vs box (Mitchell / Lanczos / clamped) |
| --- | --- | --- | --- |
| Butterfly | 2 592 / 96 901 / 787 | 2 460 / 80 674 / 80 | 0.84 / 1.11 / 1.08 |
| Scarab 23913 | 170 / 19 915 / 3 119 | 194 / 16 229 / 2 473 | 0.87 / 1.11 / 1.10 |
| Striped scarab 650 | 125 / 8 341 / 106 | 128 / 7 604 / 55 | 0.77 / 1.04 / 1.02 |
| Weevil close tile | 95 / 9 265 / 235 | 238 / 9 048 / 253 | 0.92 / 1.11 / 1.10 |

The clamped Lanczos keeps 94-98 % of Lanczos's b0 (0.945-0.975 against unclamped) and stays
sharper than Mitchell. Its dark drops are at or under Mitchell's on the butterfly and the striped
scarab, 2.5x Mitchell's on the close tile and 18x on scarab 23913 (still 84 % fewer than unclamped). Witness crops
`*-web-mitchell-lanczos-clamped-*-x4.png` (64 px output, x4 nearest).

## Timings

**OWED, not run.** The rig lane has held `rig.lock` since 02:30 for its night (warm-up idle arm
about 108 minutes, then R1, M1, R2/R3), and no host-quiet run may start while it exists; this
lane's slot (`python finish/quiet_slot.py <cli.exe> <ui.exe> <outroot>`) was withdrawn from the
queue rather than held for hours. One attempt at 02:29 took host-quiet.lock for 0 s and released
it without running anything (a helper failed; fixed). An earlier smoothness run had been started
without render.lock and was stopped and discarded; no number from it is used.

What the slot measures, for whoever runs it before a flip: s650 (the key acts on 61 % of the
frame), `STREHL_GROUND_REGION` off vs robust, GPU fold and CPU fold (`STREHL_GPU_FOLD=off`),
`STREHL_FOLD_TRACE=1`, interleaved medians of 3 after a warm-up render; then
`scripts/check-smoothness.py run --route develop --script finish/drag-script.json --env
STREHL_DITHER=off|tpdf` on the saved s650 render, interleaved 3 each.

Expected cost (DERIVED, not measured): the robust region rescans block statistics (a few thousand
blocks, at most five floors) once per run, off the fold's critical path; the dither is one integer
hash and a compare per 8-bit sample in the view; the HDR blend and the Lanczos clamp touch the
export only. The off arms are byte-identical (byte-freeze 5/5), so off costs nothing but one cached
environment read per switch.

## Checks

After rebasing on `58765bea8` (all VERIFIED, `CARGO_TARGET_DIR` in the lane's scratch):
`cargo test --locked -p strehl-edit` all pass (20 test binaries, including the new unit tests and
`tests/ground-robust.rs`); `cargo test --locked -p strehl-cli --lib` 501 pass, 13 fail, all in
`merge_cmd::gatefloor` / `known_scene_benchmark` experiment tests that panic on missing private
experiment files or output directories (none touches this lane's code; before the rebase the
`tone` subset passed 34/34); `cargo test --locked -p strehl-ui` 1699/1699 before the rebase, 1700
pass and 1 fail after it (`frame_trace::tests::a_run_injects_due_events...`, a timing test, failed
under host load and passes alone, 5/5); `cargo clippy -p strehl-edit --all-targets --no-deps -D
warnings` clean (strehl-cli's clippy failures are all in files this lane did not touch);
`cargo fmt -p strehl-edit --check` clean; `fmt-mine.py` on `tone-ground.rs` and `tone-subject.rs`:
0 hunks in my changes; byte-freeze `cargo test --release --locked -p strehl-cli --test byte-freeze`
5/5 with the switches off; `scripts/check-defaults.py` fails only on the 14 undeclared and 1 off
quality switch it failed on before (the four switches here are declared, kind `control`).
