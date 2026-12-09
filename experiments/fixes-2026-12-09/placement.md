# Fix round 2026-12-09, placement lane: a local placement correction before the fold

**Status: STOPPED under the lane's stop rule. Not a candidate default.** Built behind
`STREHL_PLACEMENT_FIELD` (default off), CPU and device bit-identical, every check passed; measured
on the close weevil, the scarab and the butterfly. Against the RAW reference it gains detail on the
weevil only (B2 +0.55 %); scarab and butterfly gain nothing measurable, smoothed or not. The code
is **not on main**: it stays on the local branch `fix/placement` (commit `11e539bf6`, rebased on
`bbf72a5c6`), because the switch-off cost of its change to the gather could not be timed tonight
(rig.lock held; rule 51). Lane `fix-placement-2026-12-09`.
Scripts: [placement/](placement/). Owner-facing crops: `C:\strehl-scratch\sw\shared\placement`.

Every claim is labelled MEASURED / VERIFIED / DERIVED / ARGUED / UNVERIFIED. All author-run;
nothing here is independently reviewed yet.

## Read first

- **The residual is real, local and smooth (MEASURED):** a field fitted on half the tiles predicts
  the other half's vertical residual, 19-29 % lower rms on all three subjects; a planted field is
  recovered (73 % of its variance) under the real noise. Confirms the review's row 3.
- **But it costs little detail where the reference can see (MEASURED / DERIVED):** reversing the
  field (doubling the error) costs B2 1.36 % (weevil), 1.1 % (scarab), 0.21 % (butterfly) against the
  RAW reference. If the loss grows with the square of the misplacement, removing the residual
  entirely can gain at most a third of that: about 0.45 / 0.37 / 0.07 % of B2. The weevil reaches
  it (+0.55 %); the scarab (+0.03 %, unsmoothed +0.42 % not significant) and the butterfly (null) do
  not. With the review's row 2 (no fold loss on depth-pure tiles), this closes the "fold loss from
  placement" item: it is under half a percent.
- **Seams: one bead, by eye, with a causal control (author-viewed);** no validated seam measure.
  On the close weevil's bead the arcs across the face fade with the field and grow with the
  reversed field. The localised seam measure written for this lane failed its planted control
  (section 7) and is not used.
- **Stop rule met:** no measurable gain on two subjects (scarab, butterfly) after a fair attempt
  (smoothed and unsmoothed fields). What would reopen it: a seam instrument that passes a planted
  control at depth transitions (where the fold blends planes and the RAW reference cannot see),
  showing the arcs on more than one bead and subject.

## Setup

- **Subjects** (read-only, `D:\StrehlCaptures`): close weevil `stack-1795476520452-8651` (153 frames),
  scarab `stack-1796268703331-23913`, butterfly `stack-1796648455445-2293`.
- **Render environment:** the desktop's (`placement/render.py`: GPU fold auto, temporal energy off,
  depth map on, `STREHL_ALIGN_TILES=infocus`, highlight shift fallback, tone ground key, pixel shift
  remosaic, assembly refused, glints carry), `--linear-master`, **restoration off**
  (`STREHL_OPTICAL_RESTORE=off`, fold only, as the audit's arm), private `STREHL_CACHE_DIR` per
  capture in `C:\strehl-scratch\sw\placement\cache`, render.lock held for every render. CA
  measurement reused from the baseline's log (`STREHL_REUSE_CA_FROM`; byte-identical, see controls).
- **Builds** (`cargo build --release -p strehl-cli --bin strehl`, `CARGO_TARGET_DIR` in scratch):
  baseline `strehl-placement-base.exe` = origin/main `dca4e743a` (sha256 `a83145cf...`);
  `f1` = CPU field only, field from a file; `f3` = this branch's code before the rebase (estimator in
  the solve, CPU and device field; sha256 `71d9417e122bcf8f...`); `f4` = the rebased commit
  `11e539bf6` (sha256 `d2a8b06fa3102b3c...`), used for the unsmoothed arms.

## 1. What the residual is (MEASURED, before building)

From the in-focus solve's own tile measurements (`STREHL_ALIGN_INFOCUS_REPORT`: per kept tile and
pair (i, j), the LK shift d against the map's prediction; `placement/resid-structure.py`):

| plane px, span 1 rms x / y | close weevil | scarab | butterfly |
| --- | --- | --- | --- |
| residual against the map | 0.067 / 0.177 | 0.119 / 0.197 | 0.074 / 0.097 |
| neighbour-tile correlation, y (x) | 0.71 (0.43) | 0.55 (0.14) | 0.65 (0.23) |
| closure r(i,i+2) against r(i,i+1)+r(i+1,i+2): slope, corr | ~1, 0.95-1.00 | ~1, 0.95-1.00 | ~1, 0.95-1.00 |
| persistence corr r(i,i+1) vs r(i+1,i+2), x / y | 0.46 / 0.26 | 0.70 / 0.86 | 0.27 / 0.60 |

The residual grows with span, is spatially coherent (vertical more than horizontal, as the review's
RAW-pair estimator found: row 3, vertical 1.4-2.7x), adds along paths and persists from one plane
to the next: a smooth per-frame, per-region displacement, not white per-pair noise. A pure
defocus law (mean offset as a function of defocus, `defocus-law.py`) explains almost none of it
near focus (weevil u rms y 0.259 -> 0.253): it is local, so a better global map cannot remove it
(the review's verdict too).

## 2. Mechanism check, before building (VERIFIED placebo; visual author-viewed)

A region-tuned map (`regionmap.py`): the weevil's frames 63-98 moved by the integrated field at
one bead (master (5390, 2310)), the rest of the map unchanged. Placebo (scale 0, the rewritten map
and CA reuse) renders **byte-identical** to the baseline (master `6ea59411...`). The tuned arm
(`cc5f7192...`) loses the arcs drawn across the bead's face; the reversed arm (`85afe588...`)
draws them more strongly (6x native crops, `wclose-bead3-x5390-y2310-z6-strip.png`: baseline,
tuned, reversed). The arcs follow the sign of the correction.

## 3. Design (built)

- **Estimator** (`crates/strehl-cli/src/align-infocus-field.rs`, run inside the in-focus solve
  only when the switch is on): per 192 px tile of the solve's grid, every kept measurement's
  residual against the chosen placements, `r_ij = d - pred_ij ~ u_j - u_i`, integrated into
  per-frame offsets by least squares over **all direct pairs of every span at once** (spans 1-32;
  no chain, no fixed reference). Gauge `u = 0` at the tile's own focus (median pair midpoint):
  the planes in focus there keep the map's placement and their neighbours move onto them. Frames
  outside a tile's measured range hold the nearest measured offset; tiles with fewer than 6
  measurements take the mean of their measured 4-neighbours, outward; then one `[1 2 1]/4` pass
  over the nodes (pooling, per the review's advice: a single tile's shift carries 0.2-0.3 px of
  noise). Weighted by in-focus evidence because the solve keeps only tiles in focus in both
  planes. The field is written beside the map (`<stem>.field.txt`, f32 bit patterns) and the
  solve's cache key gains the switch (off hashes nothing, so default maps keep their keys).
- **Application:** each frame's pull at reference point p becomes `t_k(p) + u_k(p)` (bilinear on
  the node grid, held beyond the outer nodes), **inside the one Catmull-Rom resample** (no second
  resampling). CPU: the banded gather (`align_cmd::warp_fullres_banded`, band and decode margins
  widened by the field's reach). Device: `fold.wgsl` `field_at` in `gather_value`, the field in the
  `xf` buffer per frame slot. The highlight companion and its brightness lookups keep the
  similarity alone (known approximation where companions replace glints).
- **Switch:** `STREHL_PLACEMENT_FIELD` = off (default) | on | zero (placebo) | reversed (control);
  `STREHL_PLACEMENT_FIELD_FILE` (research) renders a field estimated elsewhere. Declared in
  `scripts/check-defaults.py` (still 14 undeclared + 1 off quality switch, as before).

## 4. Does the field predict what it was not fitted on? (MEASURED)

`placement/fieldfile.py --fit=even` (the Python twin of the estimator) fits the field on the
census's even tiles only; `placement/heldout.py` scores the odd tiles' residuals, which the field
there predicts from neighbours alone. All spans, rms x / y, plane px:

| | close weevil | scarab | butterfly |
| --- | --- | --- | --- |
| held-out residual against the map | 0.140 / 0.337 | 0.262 / 0.534 | 0.277 / 0.419 |
| after the field (no smoothing) | 0.131 / 0.272 | 0.264 / 0.408 | 0.286 / 0.299 |
| after the field (one [1 2 1] pass, as built) | 0.130 / 0.274 | 0.261 / 0.414 | 0.282 / 0.300 |
| after the field (four passes) | 0.132 / 0.296 | 0.257 / 0.460 | 0.275 / 0.315 |

Vertical drops 19-29 % on tiles the field never saw, on all three; horizontal does not move
(it is mostly measurement noise). **Planted control** (`plant.py`: a field with measured-scale
frame-to-frame steps, `u_k(p) = 0.4 (cos 2pi(k/25 + px/1500), sin 2pi(k/25 + py/1100))`, added to
every measurement of the weevil): held-out x rms rises 0.140 -> 0.317; the refitted field brings it
to 0.197 (0.130 without a plant), so it recovers about 73 % of the planted variance on held-out
tiles; read through the unplanted field it stays 0.314. A planted field is found under the real
noise. (A plant read back by difference on the same tiles would prove nothing: the estimator is
linear.)

The Rust estimator against the Python twin on the weevil (same map, all tiles, one pass): equal at
measured nodes (max difference 0.000 over the interior), up to 0.16 px at filled nodes near the
grid's measured edge, where Rust's grid is wider (24 against 19 columns) and the fill reaches a
node by another path (DERIVED from the difference map).

## 5. Pixels: controls (VERIFIED)

| check | result |
| --- | --- |
| switch off, f3 build, GPU fold (weevil) | `6ea59411...` = baseline build |
| `zero` (placebo), f3, GPU fold (weevil) | `6ea59411...` = baseline |
| `zero`, f1, CPU fold (weevil) | `6ea59411...` |
| map written with the switch on | byte-identical to the baseline's in-focus map (own cache key) |
| `on`, GPU fold against CPU fold (weevil) | both `38eeceb6...` |
| switch off, f3, GPU fold: scarab / butterfly | `56b094fc...` / `eafc98aa...` = baseline |
| byte-freeze (`cargo test --release -p strehl-cli --test byte-freeze`, `STREHL_FREEZE_REQUIRE=1`) | 5/5, before and after the rebase (`11e539bf6`) |
| `cargo test` strehl-core, strehl-gpu (and `--ignored` device tests, one thread) | pass |
| `cargo test -p strehl-cli --lib --bins` | pass but 13 experiment-sourced tests that fail identically on the baseline (missing files, fresh output dirs) |
| clippy `-D warnings` | no reported site in changed lines (strehl-core and strehl-cli already fail on main: 26/44 and 8/34, the same on the baseline); strehl-gpu clean |
| rustfmt | clean on changed hunks (`fmt-mine.py`) and new files |
| `scripts/check-defaults.py` | 14 undeclared + 1 off quality switch, as on main (both new switches declared) |

The two device tests in `group-check-faults.rs` fail when run in parallel threads (shared global
slot state) and pass with `--test-threads=1`, on this branch; they do not touch the fold.

## 6. Detail against the RAW reference (MEASURED)

The review's estimator (`review/fold_rawref.py`: per in-focus tile the best RAW four-shot group's
noise-free green signal; the master's tile mapped through the render's map; contrast power), then
`placement/paired.py`: per-tile ratio sqrt(P_arm / P_off) on the same tiles, median and 90 %
bootstrap interval over tiles.

Per-tile ratio against off, median [90 % bootstrap]; B1 / B2 / B3 (B3 carries noise and the gather) (outputs and `results/paired.txt` in [placement/results/](placement/results/)):

| arm | close weevil (209 tiles) | scarab (133) | butterfly (193) |
| --- | --- | --- | --- |
| on (the built estimator, one smoothing pass) | **1.0024** [1.0014, 1.0040] / **1.0055** [1.0025, 1.0085] / 0.9995 | 0.9945 [0.9906, 0.9990] / 1.0003 [0.9925, 1.0040] / 0.9944 | 0.9991 [0.9988, 0.9993] / 0.9998 / 1.0001 |
| on, unsmoothed (Python twin, `STREHL_PLACEMENT_FIELD_FILE`) | 1.0035 [1.0025, 1.0048] / 1.0077 [1.0064, 1.0101] / 0.9980 (f1 build) | 0.9991 [0.9960, 1.0009] / 1.0042 [0.9974, 1.0071] / 0.9955 | 0.9992 / 0.9995 / 1.0015 |
| reversed, unsmoothed field (f1, weevil only) | 0.9910 / **0.9776** [0.9711, 0.9817] / 0.9976 | | |
| reversed (causal control) | 0.9937 / **0.9864** [0.9822, 0.9917] / 0.9969 | 0.9960 / **0.9891** [0.9810, 0.9961] / 0.9961 | 0.9999 / **0.9979** [0.9969, 0.9985] / 0.9991 |

Off itself reads T_c median 1.108 / 1.129 / 1.066 on the scarab, the review's figure to 1e-7
(`review/results/fold-rawref-scarab-noR.json`), so the instrument is the review's.

**Ceiling (DERIVED):** with the loss quadratic in the misplacement, the reversed arm (error r -> 2r)
costs 3 units and full correction gains 1; the B2 ceilings are 0.45 % (weevil), 0.37 % (scarab),
0.07 % (butterfly). The weevil's +0.55 % is at its ceiling (within the intervals), and its unsmoothed
pair agrees (reversed -2.24 %, ceiling 0.75 %, measured +0.77 %); the scarab's is not reached by
either field. On the scarab the field is large (node rms y 2.5 px, largest 17.8 px; the
unsmoothed twin's largest 35 px), mostly on frames defocused at their tile, which the integration
over long spans (span-32 residual rms y 1.8 px) drives; B1 loses 0.55 % with the smoothed field. A
robust (outlier-rejecting) per-tile fit or a cap would be the next thing to try there; not tried.

Crops (native, identical display; `C:\strehl-scratch\sw\shared\placement`):
`wclose-f3bead6-x5390-y2310-z6-strip.png` (off / on / reversed, 6x), `wclose-bead4-...` (off /
bead-tuned map / whole-frame unsmoothed field), `wclose-f3bead-x5300-y2220-z2-strip.png` (2x
overview), `scarab-f3-x5888-y2560-z3-strip.png` (no seams visible in any arm).

## 7. Seams (MEASURED / author-viewed)

`placement/seam.py` scored fine-band power on windows smooth in both bracketing single planes
(rendered through the stack's own map, `singles-run.sh`), against the planes' own. Its planted
control (half a disc of the off master moved 0.5 px) moves the pooled ratio 0.287 -> 0.294 on the
weevil (11 tiles of pairs 80/81 and 83/84, 473 smooth windows; tile-bootstrap interval
0.13-0.52): the instrument cannot see a planted seam, because on a truly smooth window a misregistration has nothing to displace. **Not used.** `bt.py`'s
U is refuted as a seam measure by the review (row 4). So the seam evidence is the weevil bead
alone, viewed by the author at 6x native with the reversed control (section 2 and the crops
above): with the whole-frame field (not tuned to the bead) the arcs fade, less completely with the
smoothed field than with the unsmoothed one; reversed, they grow. One bead, one subject:
UNVERIFIED as a general effect.

## 8. Cost (rule 51)

**Not measured.** rig.lock was held from 02:30 (the rig lane captures), and no host-quiet timing
may start while it exists. `placement/timing.py` is ready (interleaved, GPU and CPU fold,
`STREHL_FOLD_TRACE=1`, off against on, same build, warm caches, host load recorded). What is known
(ARGUED from the code, not timed): off adds one uniform branch per gathered pixel on the device
and one `Option` test per pixel on the CPU; on adds a bilinear lookup per pull, decode and band
margins of 2 x the field's largest value (rows), and one in-focus solve per stack under its own
cache key (the estimator itself printed 0.00 s). Off's cost must be timed against the baseline
build before this code can go to main.

## 9. Recommendation

- **Do not make it a default; do not merge it yet.** It works as designed (bit-identical CPU and
  device, placebo exact, reversed control harms on all three subjects) but buys at most about half a
  percent of B2 where the RAW reference can see, and nothing on two of three subjects.
- **Keep the branch** (`fix/placement`, `11e539bf6`) as the instrument for the open seam question
  (row 4): if a seam measure that passes a planted control at depth transitions shows the bead's
  arcs are general, the field is the ready fix; it then needs the off-cost timing, a robust per-tile
  fit for the scarab's large values, and the review's phase-2 check.
- **For the record:** placement residuals (row 3) are real and local, and cost under half a percent
  of B2 on depth-pure tiles. Do not spend more on placement for detail; spend it on seams only with
  an instrument that sees them.
