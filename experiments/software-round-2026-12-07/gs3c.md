# gs3c lane: the glint layer restored with a split at its own peaks

gs3b ([gs3b.md](gs3b.md), sections 6 and 11) left the GS3 glint layer (`STREHL_GLINT_LAYER=depth`,
off by default) between two gates that no blending choice met:

| `STREHL_GLINT_LAYER_RESTORE` | Glint size over own focus, scarab S1 | Display fine band, wing core / ring |
| --- | --- | --- |
| `on` (the layer restored with the picture) | 1.23 | 0.963 / 0.985 |
| `ring` (cores carried unrestored) | 1.16 | 0.904 / 0.984 |
| `off` (blended after the restoration) | 1.06 | 0.913 / 0.933 |

This lane's brief was one bounded idea. Restore the layered picture with a split at the layer's
own peaks, GR1-style. Each layered sample becomes a body part, capped at k times the local body
level and restored with everything else, plus the excess above the cap, carried unrestored at the
layer's compact size. Build it as `STREHL_GLINT_LAYER_RESTORE=split`, keep `DEFAULT_ON = false`,
search k over a few values, and stop if no value passes both the glint-size gate on the scarab
and the fine-band gate on the wing and the scarab.

**Outcome: stopped by the stop rule.** No cap passes the fine-band gate. The scarab ring's
display fine band is at most 0.968 for every k tried (`on` reads 0.969). The wing core's best is
0.972, at k = 8. The glint-size gate (about 1.10 on the scarab) is met only at k = 2
(1.105), where the fine band collapses (scarab ring 0.871). At k = 4 to 16, `split` compacts the
scarab's glints from `on`'s 1.23 to 1.16-1.18 and keeps `on`'s fine band, but meets neither
gate. The switch is built,
gated and committed as an experiment arm, off by default; nothing further was built.

Worktree `C:\strehl-wt\gs3c` on `sw/gs3c` from `ea3c11b88`. Scratch `C:\strehl-scratch\sw\gs3c`.
Native crops are in `C:\strehl-scratch\sw\shared\gs3c\`. Scripts are in [gs3c/](gs3c/): gs3b's
`render.py`, `batch.sh`, `instrument.sh`, `measure.sh` and `quiet.sh`, with paths moved to this
lane and renders at BelowNormal priority, plus `gates.sh`, which runs gs3b's gate scripts for one
arm.

## 1. What `split` does

Code: `merge_cmd/glint-layer.rs` (`settings`, `layered`, `split_peaks`, `blend`). The GR1 helpers
`body_blocks`, `body_at`, `BODY_CAP` and `ROOT_OFFSET_DN` in `optical-restore.rs` are made
`pub(super)`, with no other change there.

- `STREHL_GLINT_LAYER_RESTORE=split` behaves as `on` (the layered rows are developed with the
  picture), with one difference. In `layered()`, after the target is blended in, each channel of
  the layered rows takes GR1's local body level. That is `body_blocks` on those rows: medians of
  32 master px blocks, the largest of each 3 x 3, read bilinearly, and never below the
  restoration's root offset (25 DN on the picture's scale).
- Every sample **under the mask** above `k x body` is set to `k x body`. The excess is kept aside.
- The restoration, with GR1's own square-root carry, and the chroma smoothing then develop the
  capped rows. `blend()` adds the excess back unfiltered before mixing by the mask.
- `STREHL_GLINT_LAYER_SPLIT_CAP=k` (1 to 64) sets the cap. The default is GR1's `BODY_CAP`, 4.
- The split is linear, not in GR1's square-root domain. DERIVED: GR1 writes
  `(y + s)^2`, where `y` is the filtered capped root and `s` is the carried root excess. A
  filter change `d` on the plateau therefore moves the output by `2 d (cap + s)`: it is
  amplified by the glint's own amplitude. The linear split adds the excess after squaring, so
  the plateau's change moves the output by `2 d cap` only. This was the mechanism the arm was
  meant to remove, by which restoring compact glints could widen them.
- The excess also bypasses the chroma smoothing, as in `RESTORE=off`.
- Off by default (`DEFAULT_ON = false`). The default layer (`on`) is unchanged: VERIFIED below,
  its masters reproduce gs3b's.
- `scripts/check-defaults.py` declares `STREHL_GLINT_LAYER_SPLIT_CAP` and the new `split` value.
- New unit test `the_split_cuts_the_peaks_under_the_mask_and_adds_the_excess_back`. Only samples
  above the cap and under the mask are cut, to exactly the cap. Undeveloped, the split picture
  equals the unsplit one after the excess is added back, and outside the mask nothing moves bit
  for bit. Failing input (ARGUED, not exercised): without the add-back in `blend`, the core
  stays 0.1 low and the comparison with the unsplit picture fails.

## 2. Controls

- VERIFIED: this build reproduces gs3b's masters bit for bit (`gs3c/render.py`, GPU fold, the
  same harness):
  - S1 `=off`: `f60451b2f063`.
  - S1 `=depth`: `1f5b2aefab62` (gs3b's `s1-def2`).
  - Wing `=off`: `10389f5ef050`.
  - Wing `=depth`: `1ec01d7f1217` (gs3b's `s26-def2`).
- VERIFIED: `fine-display.py` on this lane's S1 `on` reads 1.0886 / 0.9691 (gs3b: 1.089 / 0.969)
  and the wing's `on` 0.9629 / 0.9846 (gs3b: 0.963 / 0.985). The instrument is gs3b's.
- The masks of `on` and `split` are byte-identical (S1, `cmp` of the dumps). So the fine-band
  classes are the same samples in every arm.

## 3. Gates: the cap search

Renders: `gs3c/render.py` through `gs3c/batch.sh`, one per hold of `render.lock`, GPU fold,
build `ea3c11b88` plus this lane's diff (CLI `strehl-gs3c.exe`, sha256 `8d9b42f56b4a`). The deciding
fine band is `gs3b/fine-display.py <off> <arm> <arm dump> <off log>`: display green at the off
render's tone white, DoG 0.7-1.6 px, core (mask >= 0.99) and ring, arm over off.

MEASURED, display fine band, core / ring (median of 128 px blocks):

| Arm | Scarab S1 | Wing s26 | Samples carried, S1 / wing |
| --- | --- | --- | --- |
| `on` (reference) | 1.089 / 0.969 (1.000) | 0.963 / 0.985 (0.987) | 0 |
| `split`, k = 1 | 0.883 / 0.787 (0.805) | 0.878 / 0.906 (0.912) | 8.46 M / 9.91 M |
| `split`, k = 2 | 0.939 / 0.871 (0.876) | 0.890 / 0.940 (0.934) | 4.31 M / 4.05 M |
| `split`, k = 4 (default cap) | 1.089 / 0.962 (0.992) | 0.963 / 0.985 (0.993) | 2.14 M / 1.25 M |
| `split`, k = 8 | 1.084 / 0.967 (0.999) | **0.972** / 0.984 (0.994) | 0.98 M / 0.29 M |
| `split`, k = 16 | 1.084 / 0.968 (1.001) | 0.965 / 0.985 (0.990) | 0.40 M / 0.07 M |
| Gate | >= 0.98 / >= 0.98 | >= 0.98 / >= 0.98 | |

- **The scarab's ring fails at every cap.** It rises with k towards `on`'s 0.969 and never
  above it. ARGUED: as k grows the split cuts fewer samples, and the arm tends to `on`. `split`
  only withholds restoration from the excess, so it cannot raise the ring above `on`'s. A cap
  below 4 withholds it from body texture too, and the ring falls steeply (0.87 at k = 2).
- **The wing's core fails at every cap.** It is best at k = 8 (0.972, against `on`'s 0.963), still
  below 0.98.
- So the fine-band gate, which needs both, cannot be met by `split`. Under the stop rule the
  search ends here.

Other gates, MEASURED with `gs3c/gates.sh` (k = 4 and k = 8; the identities are
`gs3b/identity.py` and `gs3b/srgb-identity.py` against the arm's own mask):

| Gate | S1 k = 4 | S1 k = 8 | Wing k = 4 | Wing k = 8 |
| --- | --- | --- | --- | --- |
| `review/pasted.py` blocks over 10x off (failing input: legacy S1 229, wing 156) | **0** | **0** | **0** | **0** |
| Same, over 4x | 2 (as `on`: glint-adjacent, 5x) | 2 | 0 | 0 |
| Linear samples differing outside the mask | **0** | **0** | **0** | **0** |
| sRGB result pixels differing outside the mask | **0** of 50.4 M | **0** of 50.4 M | **0** of 50.6 M | **0** of 50.6 M |
| Tone white, off -> arm | 1.31467 -> 1.31467 | same | 0.72267 -> 0.72267 | same |
| New / cleared negative-channel samples (`gs3b/negatives.py`; `on`: S1 190 k / 279 k) | 198 k / 397 k | 196 k / 347 k | 9.4 k / 14.8 k | 8.7 k / 10.6 k |
| GS5 detail, whole frame (`review/region-stats.py`; `on` S1 0.897) | 0.906 | 0.902 | not read | 0.997 |

Ghosts and identity pass, as they do for `on`. The split moves nothing outside the mask.

Not run, because the stop rule ended the search before them: the butterflies
(`stack-1796590004308-2293`, `stack-1796648455445-2293`), the weevil, CPU = GPU fold, and the
rule 51 timings. ARGUED: the split is host-side after the fold (a per-channel block median and a
sparse add over the layered rows), so the fold, and therefore CPU = GPU, is untouched. Its log
line reads 0.1 s on both subjects (UNVERIFIED as a timing: the host was not quiet).

## 4. Glint size

gs3b's instrument, rebuilt in this lane's scratch (`gs3c/instrument.sh S1`, then `gs3c/measure.sh
S1 place` and `gs3c/measure.sh S1 arm <tags>`). It measures the render's glint size over the
single short frame's at the glint's own focus: medians over the placed glints, with the
25th-75th percentiles in brackets. There are 1,469 glints with both frames.

VERIFIED that the instrument is gs3b's: `s1-off` reads 1.921 (0-1 plane bin 2.118) and `s1-on`
reads 1.230, gs3b's figures exactly.

MEASURED:

| Arm | Placed | Render px^2 | Render over own focus | 0-1 / 1-2 / 2-4 / over 4 planes | Isolated | Planted 1 px^2 blur reads |
| --- | --- | --- | --- | --- | --- | --- |
| Off | 1,342 | 10.01 | 1.921 (0.93-3.96) | 2.118 / 1.758 / 1.968 / 1.724 | 1.608 | +1.62 |
| `on` | 1,428 | 6.41 | 1.230 (1.06-1.60) | 1.232 / 1.205 / 1.251 / 1.230 | 1.237 | +1.87 |
| `split`, k = 2 | 1,420 | 5.92 | **1.105** (0.98-1.46) | 1.099 / 1.092 / 1.140 / 1.118 | 1.132 | +1.97 |
| `split`, k = 4 | 1,430 | 6.21 | 1.164 (1.02-1.50) | 1.149 / 1.133 / 1.208 / 1.170 | 1.180 | +1.94 |
| `split`, k = 8 | 1,430 | 6.24 | 1.172 (1.02-1.51) | 1.160 / 1.149 / 1.213 / 1.182 | 1.189 | +1.94 |
| `split`, k = 16 | 1,430 | 6.25 | 1.180 (1.03-1.52) | 1.160 / 1.152 / 1.219 / 1.174 | 1.190 | +1.93 |
| Gate | | | <= about 1.10 | | | |

- **The linear split does compact the glints.** `on` 1.23 -> 1.16-1.18 for k = 4 to 16, in
  every plane bin, and the planted-blur control stays sensitive (+1.93 to +1.97). That supports
  the mechanism in section 1 (DERIVED there): GR1's square-root carry amplifies the
  restoration's change on a glint's plateau. Only part of the widening goes, though. At k >= 4,
  1.16-1.18 remains against the unrestored layer's 1.06.
- **Only k = 2 reaches the gate** (1.105, at "about 1.10"). At k = 2 the fine band collapses:
  scarab ring 0.871, wing core 0.890 (section 3).
- **Against gs3b's arms:** k = 4 equals `ring`'s glint size (1.164). It keeps `on`'s fine band
  (wing core 0.963 against `ring`'s 0.904; scarab 1.089 / 0.962 against `ring`'s 0.968 / 0.966).
  So `split` at k = 4 is strictly better than `ring`, and better than `on` on glint size at a
  0.7 % cost on the scarab's ring. It meets neither gate.

The trade-off over k, scarab glint size against the two failing fine-band figures:

| k | Glint size, S1 | Scarab ring | Wing core |
| --- | --- | --- | --- |
| 2 | 1.105 | 0.871 | 0.890 |
| 4 | 1.164 | 0.962 | 0.963 |
| 8 | 1.172 | 0.967 | 0.972 |
| 16 | 1.180 | 0.968 | 0.965 |
| `on` | 1.230 | 0.969 | 0.963 |

## 5. Native crops

In `C:\strehl-scratch\sw\shared\gs3c\`. Each is 1:1 with no resampling, one display transform per
image (`review/crops.py`, `--white` as named), and panels off / on / split arms / the mask:

- `s1-pronotum-x7350-y3050-200px-w1.3.png` (luminance: off, on, k = 2, 4, 8) and
  `s1-pronotum-x7400-y3100-160px-rgb-w1.3.png` (colour: off, on, k = 4, 8). Off's rimmed discs
  are gone in every layer arm. To the eye, k = 2 looks slightly softer between the glints.
  At 1:1, k = 4 and k = 8 are hard to tell from `on`.
- `s1-ground-x2660-y4340-260px-rgb-w1.2.png` and `s1-edge-x520-y2720-260px-rgb-w1.2.png`: the
  scarab's ground and silhouette, the review's ghost sites. All arms equal off; there is no
  pasted light.
- `s26-wing-x5880-y2780-260px-rgb-w07.png` and `s26-wing-x7620-y920-260px-rgb-w07.png`: dark wing
  membrane at the tone white. The membrane equals off in every arm. Only the masked glints
  differ.

## 6. Build and test checks

- `cargo test --release --locked -j 8 -p strehl-cli --lib glint_layer`: 12 passed, the new test
  included ("Compiling strehl-cli" seen; BelowNormal priority while the owner played).
- `cargo build --release --locked -j 8 -p strehl-cli`: "Compiling strehl-cli", exit 0.
- `cargo clippy --locked -j 8 -p strehl-cli --all-targets --no-deps -- -D warnings`: exit 101.
  There are no findings in `glint-layer.rs` or `optical-restore.rs`; every finding is in the
  files gs3b listed as pre-existing (`image_out.rs`, `merge_cmd.rs`, `gatefloor.rs`,
  `focus-step-cmd.rs`, the experiment sources and others).
- `rustfmt --edition 2024 --check` on `glint-layer.rs`: clean. `fmt-mine.py` on
  `optical-restore.rs`: 0 hunks in my changes.
- Byte-freeze: `cargo test --release --locked -j 8 -p strehl-cli --test byte-freeze` on the final
  tree, with "Compiling strehl-cli" seen and run under `render.lock`: 5 passed, including the render
  arm (66.9 s, no skip). Nothing moved and nothing was re-baselined. The layer is off by default.
- The renders above used the CLI built before two last edits: the banner's wording for `split`
  and the module documentation. Neither touches a pixel (ARGUED: both are text only). The final
  tree compiles (the byte-freeze build).

## 7. Recommendation

- **Keep `STREHL_GLINT_LAYER` off by default.** `split` does not rescue it: the fine-band gate
  fails at every cap, on the scarab's ring (at most 0.968, at or below `on`) and on the wing's
  core (at most 0.972).
- `STREHL_GLINT_LAYER_RESTORE=split` stays in the code as a declared experiment arm. It is gated
  clean on ghosts and on identity outside the mask. At its default cap (4) it beats gs3b's
  `ring` (the same glint size, 1.164, with `on`'s fine band), and it beats `on` on glint size
  (1.23 -> 1.16) at -0.7 % on the scarab's ring. If the layer is ever turned on, `split` at k = 4
  is the better restoration choice of the four. Its cost was not timed: the stop rule ended the
  search before rule 51.
- What remains is the gate itself. Every layer arm reads 0.96-0.97 on the scarab's ring, and gs3b
  argued that this is the disc rims going (its section 4: the band rises when rims are left
  behind). If the root wants to pursue the layer, the next step is not a fourth restoration
  choice. It is an independent check of whether that ring shortfall is detail or rims, for
  example the review's single-frame correlation (`review/vs-frame.py`) on a pronotum crop for
  `off` against `on`.
