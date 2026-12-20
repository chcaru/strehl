# Lane qf-depthwin2: the depth window's stage one

> Code (`de566182c` to `448b85e5b`) not on main; kept as
> [a patch](qf-depthwin2/depth-window-stage-one-code.patch) against `4f644638a`. Stopped on the owner's
> "agree." of 2026-12-20.

Branch `impl/qf-depthwin2`, worktree `C:\strehl-scratch\impl\wt\qf-depthwin2`, base main `4f644638a` (candidate
21). Ledger row `quality-fixes-qf-depthwin2-2026-12-19`. Scratch `C:\strehl-scratch\impl\qf-depthwin2\`. Scripts,
tables and crops under [qf-depthwin2/](qf-depthwin2/). The prototype and its record:
[qf-depthwin.md](qf-depthwin.md) (branch `impl/qf-depthwin`, `ca960d31d`, frozen for the reviewer). Labels:
MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. No timings. The owner's word: "depth window, go." (about 20:50 on
2026-12-19, relayed by the root).

## 1. The move onto candidate 21

`git cherry-pick ce0f24d1e 8c0201141 f6bc9aa75` onto `4f644638a`. Two conflicts, both lists that candidate 21 and
the prototype each extended by one entry at the same place: the `Kernel` enum (`HlPinMax`, `QfWindow`) and
`strict::ENTRY_POINTS` (`hl_pin_max`, `qf_window`); both entries kept, candidate 21's first. Nothing else
overlaps: candidate 21 does not touch `consts`, `record_fold`'s level loop, `tag_support` or `gl_cells`, and its
new switch `STREHL_HIGHLIGHT_PINNED_HUE` is off by default (VERIFIED by reading `git diff 173ea485b 4f644638a`).
Commits `de566182c`, `4ee1fe1fd`, `dba2683ca`. The proof renders are in section 4.

## 2. Design note for stage one (written before stage one's code)

For each failed line of the prototype: the cause with its label, the stage-one mechanism, and what could go
wrong.

### Line 2, the stripe's level

- **Cause** (MEASURED, prototype record section 5): the statistic. The box medians are the dim surround (0.12 to
  0.31 of white), which moved because the band is no longer held at the frames' floor; the stripe itself (p99,
  p90, share over 4 x white) moved 2 to 5 %.
- **Mechanism:** none in the picture. The line should read the stripe's own pixels (p99 and the share over 4 x
  white, or the median over pixels over white), as the review's original measure did.
- **What could go wrong:** the windowed ensemble mean (below) touches coarse coefficients beside the stripe and
  could move the stripe body; the stripe's cells are unknown (open) at fine levels, so the stripe's fine bands
  stay today's.

### Line 3, the pink patch; and the audit's deep-blue rims at saturated glints

- **Cause:** MEASURED that the window at the patch, at fine and coarse levels alike, brings the magenta back
  (fine open 21, coarse open 22, both 9 = today) and that the review's global window about the patch's own focus
  does too (39). ARGUED that a fused, clipped highlight's false colour is averaged away today by many frames and
  shows through when few are admitted. MEASURED (`pinprobe.py` on the prototype's masters) that the patch, the blue
  rims and the dragonfly's cluster all sit at 0.4 to 0.8 of the fusion ceiling: brightness does not tell them
  apart, and the cluster is the opposite case (the window cures it).
- **Mechanism, stage one:** a fused-highlight rule. Candidate 21 already carries a cure for false colour at sites
  clipped in every rung (`STREHL_HIGHLIGHT_PINNED_HUE=lift`, lane qf-pinned, off by default). Whether it also cures the patch and the blue rims under the window is the first development test (renders `Lonlift`, `Donlift` in batch `m1`, not yet run at the stop). If it does, the rule is: with the window, sites the companion pins take candidate 21's lift. If not, the fallback is the maker's option `fused` (open the fine levels at fused glints), which risks the cluster.
- **What could go wrong:** the rule is the cluster's enemy if it reopens fused glints; a rule tied to pinned
  sites leaves the cluster (not pinned in any frame, qf-restack) to the window.

### Line 4, the dragonfly's cluster

- **Cause** (MEASURED, prototype record): narrowing the window does not move it (0.641), the hull does not
  (0.633 unclamped), and a global window made through the prototype's mechanism, which windows the selection
  only, reads 0.864 against 0.28 for the review's global window, which also windows the ensemble's sums, its
  blend toward the plain mean, the mean fallback and the hull. ARGUED: the remainder is the ensemble's blend
  toward the plain mean of every frame and the mean fallback, which carry the far frames' fine coefficients at
  the glint, whose colour changes with focus.
- **Mechanism, stage one: a windowed ensemble mean.** Each frame's admission `g` (the same window, optionally
  widened for the mean) is kept beside the weights; `usum` sums `g * L` and a new per-level total `wsum` sums
  `g`; the finish's mean is `usum / wsum` (the base level too). The ensemble's test that decides the blend keeps
  every frame (a decision about signal, not a value). GPU fold and device finish only; a host finish of a
  windowed mean is refused.
- **What could go wrong:** noise. Where the blend leans on the mean (weak detail), the mean now averages the
  admitted frames only (tens instead of 135 to 199), so fine-band noise there can rise up to about the square root
  of that ratio; unknown (open) places are unchanged. A widening of the mean's window is the knob. Also: the
  half-stacks for the restoration's noise measurement are finished with the same mean, so the restoration's
  design can move.

### Line 5, the whole-frame audit

- **Softer thin structures across depth** (a vein over the wing membrane, a filament beside a glint). Cause
  ARGUED: one depth per 8 px cell follows the larger surface. **Mechanism: two depths per place.** The depth
  measurement already holds every cell's through-focus energy curve; a diagnostic output of the plain render
  (`STREHL_QF_DEPTH_PEAKS`, writes a file, changes no pixel) adds a second peak per cell: the same smoothed
  curve and peak test (`axial_colour::peak`) with the first peak's run masked, kept when its contrast is at least
  5 and its height at least a quarter of the first's. Regularised in `window.py`: a second depth counts only where
  at least two of its eight neighbours hold a first or second depth within `w0` of it. The kernel admits the
  union of the two intervals at fine levels; at coarse levels both depths vote in the footprint's distribution.
  **What could go wrong:** a glint's bokeh rim is a real second peak and reopens far frames there (back towards
  today, the safe direction); a vein that is a small share of its cell's energy may show no second peak.
- **Deep-blue rims at saturated glints:** as line 3.
- **Moved mid tones on the dragonfly's wing** (+6 to +8 codes over a quarter of the export). Cause: DERIVED in
  part. Over three 256 px wing tiles the window lifts the median luma 5 to 8 %; at the tile whose focus (84) lies
  inside the review's global window 73..83, that window reads +11 % too (registered per box; `boxlevel.py`). So
  frames near the wing's focus are lighter than today's all-frame fold there, as at the ladder's band edge.
  Single planes at the tiles' focus are being rendered to check (renders `DP84`, `DP70` in batch `m1`, not yet run at the stop). **Mechanism:** none; it is
  argued to be the in-focus level. **What could go wrong:** the windowed mean adds to it.
- **Voids that are glare removed:** not a fault; the audit's hole count (a void that is also a local hole) stays
  the measure.

### The reviewer's lines 5 and 11 (added after the lines arrived, 21:20)

- **Line 5, deep blue near glints.** The reviewer's class count finds 129 new components on the prototype's
  dragonfly where I had looked at two places (MEASURED by the reviewer, `pl.py classes`). The same mechanism as
  the patch is the first suspect (fewer frames at fused, saturated sites). Stage one's fused-highlight rule is
  judged on this count, not on my two crops.
- **Line 11, noise in the smooth tenth** (p90 2.35 dragonfly, 2.61 ladder, MEASURED by the reviewer). On the
  ladder the worst smooth tiles are the band beside the stripe that today holds at the frames' floor (5184, 4800:
  ratio 6.2), which plane 93 alone shows textured: texture by the witness, ARGUED until read. On the dragonfly the
  worst tiles are on the wing (8384, 1664: ratio 5.9): today is smooth and blotchy there, the window shows fine
  sparkle and streaks (crop seen at gain 8). Cause not settled; two candidates: (a) real wing structure today
  flattened (as the ladder's band), (b) **an inconsistency in the prototype**: the ensemble gate decides
  "signal or noise" from every frame's energy (where far frames hold defocused glints, it reads signal), while the
  selection it then trusts runs over the admitted frames only, which there hold noise; winner-take-all on noise
  is sparkle. (b) also explains part of line 7's moved pixels. **Mechanism added to stage one:** window the
  ensemble's decision as well as its mean (its sums `zmax`, `zsum`, `lsum`, `esum` over the admitted frames, and
  the frame count in its tests the per-place sum of admissions). This touches the host's blend computation
  (`strehl-core`), so it is the largest part of stage one. Single planes at the tiles' focus decide (a) against
  (b) (rendering).

### A line I think is mis-set: line 7

Line 7 asks that at most 5 % of the HDR export move by 4 codes or more. The window changes, by design, which frames
the fold takes over every windowed place (on the dragonfly about half the frame), and a different frame set gives a
different texture realisation pixel by pixel even where nothing is wrong; 4 PQ codes is a small step in the
mid tones. So the share measures how much area the idea touches, not a defect, and no form of the idea that acts
on its targets can meet it (ARGUED). The mid-tone mean (within 1 code) and the tile count against the in-focus
witness are the measures of a defect; I would keep those and drop the 5 % share, or read it only outside the
windowed area. Said to the root before any judged render.

### Not in stage one

The CPU fold's mirror, timings, a default. The window is still made outside the engine (`window.py`) from the
plain render's depth map and the new peaks file.

## 3. Stage one as built (commits `7d52141ae`, part 2 and tests after it)

Everything sits behind `STREHL_QF_DEPTH_WINDOW` (default unset) and a v2 window file; GPU fold and the device
finish only.

| Part | Where | What |
| --- | --- | --- |
| Two depths per place | `merge_cmd/depth-guide.rs` (`STREHL_QF_DEPTH_PEAKS`, a diagnostic of the plain render that writes a file and changes no pixel); `qf-depthwin2/scripts/window2.py` | Each cell's first and second through-focus peak of the finest band; the second is the depth map's own peak test (two 1-2-1 smoothings, a run over 30 % of the height, a log-parabola) on the curve with the first peak's run masked, kept at a quarter of the first's contrast or more. Regularised in the maker: contrast at least 5 and at least two of the eight neighbours holding a first or second peak within 4 frames. Fine levels admit the union of both intervals; coarse levels take both as votes in the footprint's distribution |
| Windowed ensemble mean | `fold.wgsl` (`qf_window`, `accum`, `resolve`), `lib.rs` | Each frame's admission (the intervals widened by `mean_widen`) is written to the scratch before the level kernel; `usum` sums admission x coefficient and a new per-level `wsum` the admissions; the finish's mean is `usum / wsum`, the base level too. The accumulator arena is made again with room for `wsum` before the fold; the half-stacks' absorb adds it; a host finish is refused |
| Windowed ensemble decision | `fold.wgsl` (`level`), `lib.rs` (`window_counts`), `strehl-core` `pyramid.rs` (`set_ensemble_counts`, `dominance_blend_n`), `merge_cmd.rs` | The ensemble's sums weigh each frame by its admission; before each finish plan the host reads `wsum` back and the dominance test counts the admitted frames per coefficient (thresholds as today: a decision made with today's thresholds and fewer frames leans to the mean, the noise-safe side) |
| Fused-highlight rule | `window2.py` (`fused`, `fused_levels`, `fused_grow`) | Option: cells whose plain render holds a pixel over `fused` x white, grown by a cell, open at the fine levels. Not settled (section 4) |

Checks so far (MEASURED): builds `s1` and `s2` exit 0 with no warning; `cargo test -p strehl-gpu` 9 passed
(the shader compiles: `the_shader_with_the_pinned_maximum_compiles_and_names_it`); `cargo test -p strehl-core --lib
windowed_dominance` 1 passed; `cargo test -p strehl-cli --lib qf_depth_window` 3 passed.

## 4. Proofs after the restart (the continuing agent, from 22:25 on 2026-12-19)

Batch `m1` (`python -I scripts/arms.py scripts/m1.txt`, build `m1` = `dba2683ca` exactly, every arm pinned to the
prototype's maps, the desktop's four-shot defaults, GPU fold, `STREHL_DECODE_THREADS=4`,
`STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`):

| Arm | Master SHA-256 | Against | Result |
| --- | --- | --- | --- |
| `Loff` (ladder, switch unset) | `6816d8d2b1a51015...` | main / candidate 21 `6816d8d2...` | VERIFIED equal |
| `Doff` (dragonfly) | `754588422a1482eb...` | `75458842...` | VERIFIED equal |
| `Woff` (glittering weevil) | `20206763fa66fb21...` | `20206763...` | VERIFIED equal |
| `Lon` (the prototype's ladder window) | `01ef5325e6483b37...` | the prototype's `01ef5325...` | VERIFIED equal |
| `Don` (dragonfly window) | `1c4ceb37c6c7a296...` | `1c4ceb37...` | VERIFIED equal |
| `Won` (weevil window) | `8e9eeadc32be9445...` | `8e9eeadc...` | VERIFIED equal |

So the move onto candidate 21 changes no pixel, off or on. Batch `m1` was stopped after `Won` (its driver waiting,
no render in flight, ticket removed): `Lmain` and the development arms (`Lonlift`, `Lofflift`, `Donlift`,
`Dofflift`, `DP84`, `DP70`) were not run; the bound leaves fused cells as today and the witness planes are the
reviewer's.

The reviewer's build reproduces the prototype's `01ef5325...` with the window (relayed by the root).

**A bug in stage one, found by a plumbing control.** `win/L-open` (`scripts/mkopen.py`) is a v2 window that
admits every frame everywhere with the windowed mean on; it must equal the switch-off render up to the rounding of
`usum / wsum` against `usum x 1/n`. Build `s2` refused it (`work/Lopen/stack.log`, exit 1): "the depth window must
be enabled before a second accumulator". The four-shot default keeps two half-stacks on the device
(`STREHL_OPTICAL_RESTORE`), and their second accumulator is made before the window is enabled, so **the windowed mean
as committed could not run on any default render**. Fixed in `ed60c6ace`: nothing is folded yet when the window
is enabled, so every arena already made is made again at the new length and reset before its first fold. The same
commit makes `strehl-gpu` clippy-clean (`window_counts` failed `needless_range_loop` under `-D warnings`), gives
`dominance_blend` back its doc comment and `#[inline]` (the stage-one insertion had moved them onto
`dominance_blend_n`), and formats the stage-one lines. Checks (MEASURED): build `s3` (the fix and rustfmt, before
the clippy and doc moves) exit 0, "Compiling strehl-gpu", no warning; `cargo clippy --locked -p strehl-gpu
--all-targets --no-deps -- -D warnings` exit 0 after the commit; `cargo test --locked -p strehl-gpu` 9 passed;
`cargo test --locked -p strehl-core --lib windowed_dominance` 1 passed. `strehl-core` and `strehl-cli` carry
clippy and rustfmt findings in files this lane never touched (newer toolchain); none is in a stage-one line.
Batch `s3a` on build `s3` (MEASURED, `scripts/cmpmaster.py`): `Ls3off` master `6816d8d2...`, equal to main
(VERIFIED). `Lopen` exit 0, master `f735b2a0...`: against `Loff`, 1.95 % of samples differ, the largest absolute
difference is 3.7e-9 and the largest relative one 9.8e-7 (p99.99 6.4e-7): rounding only (VERIFIED). The control
that makes the comparison fail, `Lon` against `Loff`: 57 % of samples differ, relative up to 2.0. So the admissions
in the scratch, the sums of admissions in both accumulators, the counts read back and the resolve work on this
device, including the two offsets passed as float bit patterns. A judged build must be rebuilt at the head.

## 5. A cold reading of stage one (the continuing agent)

What each mechanism does, and what stands behind it now that the reviewer's first cause tests are in.

| Mechanism | What the code does | Cause it was built for | Standing |
| --- | --- | --- | --- |
| Two depths per place | `STREHL_QF_DEPTH_PEAKS` finds a second through-focus peak per 8 px cell; `window2.py` admits `d2 +- w` at levels 0 and 1, votes it at coarser levels | Thin structures softened across a depth step (line 6), ARGUED | **Cause not shown where it was named** (below) |
| Windowed ensemble mean | Each frame's admission (widened by `mean_widen`) weights its coefficient in `usum`; `wsum` sums admissions; the mean is `usum / wsum`, base included | The cluster's remainder (line 4), ARGUED | **Refuted** for the cluster: window plus ensemble off reads 0.629, as the window alone (reviewer, MEASURED) |
| Windowed ensemble decision | `zmax`, `zsum`, `lsum`, `esum` weigh frames by admission; the host's dominance test counts `wsum` frames | Noise in the smooth tenth (line 11), cause (b): the gate decides from every frame | **Refuted**: ensemble off changes 0.0000 of the dragonfly frame; window with ensemble off equals the window on every audit line, noise p90 2.349 (reviewer, MEASURED). The subject is selected, not averaged |
| Fused-highlight rule | `window2.py` `fused`: cells with a pixel over `fused` x white, grown a cell, open at levels 0 and 1 | Pink patch and deep-blue rims (lines 3, 5), ARGUED | Untested; the only mechanism whose cause is still open |

**The "softer vein" is a dimmer glint** (MEASURED, `scripts/veinwin.py`, `veinband.py`, `veintop.py`,
`glinttiles.py` on the prototype's kept masters `Doff`/`Dwin3`, `Loff`/`Lwin2`):

- The window at the vein tile (7872, 1152) admits 49..65 or wider in every cell at every level 0 to 6; the depth map
  puts the tile at 58.4 to 61.3. The window does not exclude the vein's in-focus frames (confirms the reviewer).
- In that 64 px tile, 1 % of the pixels (about 41) carry 91 % of today's band-1 energy and 87 % of band 2, and the
  whole loss lies there; the other 99 % gain energy under the window. Those pixels are one 2 x 4 px glint: today
  RGB (-0.18, 1.95, 1.15), luma up to 1.44, with a negative red (an overshoot); the window (-0.04, 1.12, 0.66),
  luma 0.84. The filament tile (6784, 1664) is the same shape: a glint at luma 5.5 today, 2.5 under the window.
- Over all 15 failing dragonfly tiles of line 6, **10 pass both bands** once fused glints (luma over 1 in either
  render, grown 2 px) are masked on both sides; the vein tile reads 1.035 and 1.039 masked. On the ladder only 2 of
  9 pass masked, but 7 of 9 still hold over half of today's band energy in 1 % of their pixels
  (`judge/glinttiles-*.txt`).
- So line 6, as computed, mostly reads whether a small glint keeps its peak. Whether today's peak is true or an
  overshoot is for the in-focus witness (plane 61 at the vein): if plane 61 reads near 0.84 the window is right; near
  1.44, the window loses glint light at its own place. The second-peak mechanism answers neither reading.

**What raises the noise** (ARGUED from the code and the reviewer's MEASURED result that the subject is selected, not
averaged). The selection's weight is a power of each frame's noise-gated band energy. On a smooth surface the fine
bands of the frames within depth of field all carry similar energy, so today's soft selection spreads its weight
over many frames and averages their noise. The window keeps about 10 to 18 frames there, so the same selection
averages fewer frames; with weights spread evenly the noise would rise as the square root of the ratio of effective
frame counts. A p90 of 2.35 asks for an effective count about 5.5 times smaller, which fits a selection that today
spreads over some tens of frames on the wing. Two consequences: the windowed mean could not help (it is not used on
the subject), and widening the window on smooth places would trade the noise back only by readmitting frames.

**A window only where far frames carry false light** (ARGUED). The gain (line 10) lies around glints: the glare
set is light from frames far from the cells' focus. Elsewhere the far frames' fine bands hold noise or little energy,
and selection mostly ignores them, so a window there buys nothing and costs the averaging. A window confined to
places near a bright defocused source (a fused glint's neighbourhood, sized by the defocus blur of the frames
excluded) and to depth steps, with every frame elsewhere, should keep most of the gain and leave line 11, 7b and 7c
as today over most of the frame. Its risks: the defocus disc of a far glint can reach tens of pixels, so the
neighbourhood must be sized from depth distance, not a fixed grow; and inside that neighbourhood the noise still
rises. The reviewer's upper-bound test (window restricted to the glare neighbourhood) answers this; the fused-highlight
rule then decides what happens on the glint itself.

**What I would change in the design note.** Strike the windowed ensemble mean and decision as remedies (both
causes refuted); leave the code off and unused. Hold the second peak until the witness at plane 61 reads the vein
tile's glint. Restate the next stage as a confined window: windowed only near bright far sources and depth steps.
Two code points if the second peak is ever used: interval 2 is one cell's own interval, not spread over the 3 x 3
neighbourhood as interval 1 is, so a second-depth structure crossing into a cell without that peak gets half its
admission from the bilinear read; and its width uses the first peak's contrast. One convention point: `accum_mean`
passes two buffer offsets as `f32::from_bits` (no u32 slot is free), against the fold's stated rule that no payload
is a float bit pattern (`support_word`); `Lopen` shows it works on this device, which does not make it portable.

**What a confined window would need in the product** (after the reviewer's bound `CHF`, relayed by the root at
about 23:20: the window only within 128 px of glints, fused cells as today, passes lines 2, 3b, 5, 6 and 10; line 11
p90 1.755; with the fused cells included, 122 blue components and p90 2.14; the cluster stays 1.529). ARGUED unless
marked:

- **Where the mask and the depth come from.** The window needs both before the fold. Today they are made outside the
  engine from an earlier plain render (`window.py`). In the engine: the lateral-colour preview pass already folds
  every 8th frame before the main pass and already measures depth on the device when the render will restore
  (`merge_cmd.rs`, plan stage Q18, read in the code); its picture marks glints over white and its fused cells, and
  the glint layer's cells (GS3) sit on the same 8 px grid. A re-render reuses an earlier render's refinement and runs
  no preview, so that render's depth map and glint mask would be kept beside it, keyed on the binary's hash (rule
  52). A depth from every 8th frame is coarser than the window's median width of about 10 frames: whether its
  intervals are good enough is a measurement to make, not assumed.
- **The mask's size.** A fixed 128 px is the bound's choice. The false light is the defocus disc of a glint seen
  from frames far from it, so the needed radius grows with depth distance; a radius from the depth map would keep
  the masked area, and with it line 11's cost, smaller.
- **The seam.** The bound feathers its mask on two masters; in the fold the same blend is an admission
  `1 - m (1 - g)` with `m` the feathered mask read bilinearly per cell like `g`, so no pixel-domain seam exists, but
  coarse levels whose footprint crosses the mask edge mix windowed and unwindowed weights. Lines to read at the edge:
  a seam profile across the mask boundary and 7c restricted to a band along it.
- **The white point.** Fused cells as today keep today's glint values. The export's white and key are set by the
  develop recipe; whether any automatic step (exposure key, ground key) reads the glare that the window removes is
  to be checked on the exports (line 7, still pending in the bound).
- **Is the remaining noise inherent?** In part. Inside the mask the selection averages about 10 to 18 frames instead
  of the tens it spreads over today on smooth places, and for a smooth surface the far frames' light is still the
  same smooth light, so today's averaging there is real noise reduction that any frame-excluding window gives up.
  A tighter, depth-sized mask reduces the area paying it; excluding a far frame only where it carries more energy
  than the in-focus frames would keep the averaging but is a value-admission gate, which the ledger allows only with
  evidence of glare, not of speckle (rule 4). The witness reading of the p90 tiles decides how much of 1.755 is
  texture rather than noise.
- **Not covered:** the cluster (fused cells, needs another cure) and the veil at depth steps (no glint there; the
  reviewer's veil test is to come).

## 6. Round 2: a confined window (development; judged renders closed until the root releases them)

The root accepted section 5's design change on 2026-12-19 (about 23:35): a window confined to where far frames carry
false light, fused cells as today, the mask made from what the engine holds before the main fold. Section 3's
windowed mean and windowed decision are **out of the code path** (`6a9fd165e`: the reviewer measured that they
carry neither the cluster nor the noise; the veil arms later showed they do not carry the veil either). They can
be recovered with `git revert 6a9fd165e` (UNVERIFIED: not run). The second peak's diagnostic stays; the second
interval is out until plane 61 rules on today's peak.

### 6.1 What was built (all behind `STREHL_QF_DEPTH_WINDOW`, unset by default)

| Commit | What |
| --- | --- |
| `f1890e98a` | `STREHL_QF_PREVIEW_DUMP=<dir>` (`merge_cmd/depth-guide.rs`): the lateral-colour preview's depth map (every 8th frame, before the main fold, never windowed) and each preview frame's per-cell mean and largest green luma. A window file may name a mask (`mask`, each 8 plane px cell's `m` in [0, 1]) with its SHA-256; the reader refuses another mask (test `a_mask_reads_with_its_hash_and_another_mask_is_refused`) |
| `141958545` | The white: a confined window's render logs the diffuse top three ways (nothing set aside, acting cells set aside, whole cells set aside); `STREHL_QF_WINDOW_WHITE=asis|acts|core` picks one, unset is as today |
| scratch `scripts/window3.py` | The maker, from the dump only (plus the plain render's frame list as a header): intervals by window.py's rule on the preview's depth; false light per cell, q = largest far-frame cell mean over the near frames' mean and e = their difference over white; the core is the candidate components (q >= 2, e >= 0.015 of white) touching a source (a cell over the sensor's ceiling, 14 848 DN, in some preview frame); fused cells (a preview frame within 8 of the cell's focus over the ceiling, grown one cell) stay as today; `m` falls linearly over 4 cells outside the core and over 1 cell towards fused cells; inside, a cell's intervals widen by (1 - m) x the stack's length, so the admission runs smoothly from the window to every frame. Parameters: `grow` (the extent, cells around the core; -1 everywhere an interval exists), `inherit` (each level's own interval, level 0's, or level 0's or open: the reviewer's veil rule), `fill` (open levels inside the mask take the cell's finest interval) |

Every dump render left the picture unchanged (VERIFIED: `Ld5` master `6816d8d2...`, `Dd5` `754588422a14...`, equal
to the off masters). S2 (VERIFIED): the dumps are byte-identical with the window off and on, and the mask remade
from the windowed run hashes the same (ladder `2323a836...`, dragonfly `0e38416d...`).

The preview's depth against the plain render's (MEASURED, cells with a peak in both): ladder |difference| p50 0.65,
p90 3.43 frames; dragonfly p50 1.33, p90 3.82. The thresholds q0 and e0 were chosen by reading the dragonfly's
glare set (a tuning on that capture's answer; the ladder is held out, for harms only).

### 6.2 The mask's size from the optics

The focus positions are motor units, not metric, so the defocus disc was measured on the dump (`scripts/optics.py`):
around compact isolated sources, the excess light of each preview frame over the cell's least mean, its radius
from the energy and peak (R = 16 sqrt(sum / (pi max)) px), fitted R = R0 + beta |frame - source focus| (MEASURED):
dragonfly 59 sources, beta p50 0.60 px per frame, R0 41 px, R at the farthest frames p50 90 px (|dk| 88); ladder
20 sources, beta 0.26 to 0.36, R 92 to 119 px depending on the window read (the estimate saturates with the
window: coarse). The core's own extent is the measured false light, not a radius: dragonfly components p50 59 px,
p90 137, largest 464 (equivalent radius). A reason to grow it further came from the fold, not the optics: a
level-6 coefficient covers 64 px and its expansion reaches about 128 px, so coarse coefficients outside the core
(which admit every frame) spread the glare back in (ARGUED; tested in 6.4).

### 6.3 The white (S3)

Diffuse top against today's (MEASURED; the master's pixels do not depend on it: `Lc2` equals `Lc1` in every
sample):

| Capture | Today | As today | Acting cells set aside | Whole cells set aside |
| --- | --- | --- | --- | --- |
| Ladder (`Lc3`) | 0.35615 | 0.35658 (+0.12 %) | 0.31931 (-10.3 %) | 0.35928 (+0.88 %) |
| Dragonfly (`Dc3`) | 0.60227 | 0.60165 (-0.10 %) | 0.62359 (+3.5 %) | 0.61394 (+1.9 %) |

Setting the mask aside fails: the mask lies over a quarter of the subject (24.5 % of the ladder's quads, 26 % of
the dragonfly's), its brightest parts among them, so it changes the population the percentile reads. The
definition kept is today's (nothing set aside): a window at a few glints moves a p99.9 over millions of quads only
where its removed light was in the top 0.1 %, and on both captures it moves the white by at most 0.12 %.

### 6.4 Development numbers (MEASURED; build `s7` = `141958545` except `Dc1`/`Lc1` on `s6` = `f1890e98a`, the same fold)

The reviewer's scripts (`pl.py`, `peaks2.py`, `line6glint.py`, `inmask.py`, `seam.py`, `share.py`, `noisecorr.py`,
`scatter.py`, `audit.py`) through `scripts/judge2.sh`; tables in the scratch's `judge/`. Arms: `c1` the near-glints
mask; `c3` the same with open levels filled; `g4`, `g8` the mask grown by 4 and 8 cells (64, 128 px). Dragonfly
first; the bound `CHF` from the reviewer's record.

| Line | `CHF` | `Dc1` | `Dc3` | `Dg8` |
| --- | --- | --- | --- | --- |
| 10 glare / today (at most 0.60) | 0.561 | 0.885 | 0.940 | 0.859 (`Dg4` 0.859) |
| 2 fused glints, peak p5 | 1.001 (integrated p95) | 0.999 | 0.999 | 0.999 |
| 2b small glints, p5 / share under 0.8 | passes | 0.999 / 0 in every class | the same | |
| 3b strict magenta components | 0 | 0 | 0 | 0 |
| 5 deep-blue components (at most 3, none over 16 px) | 3 (13) | 1 (9) | 1 (9) | 4 (14): fails |
| 6 tiles under 0.85, unmasked / glints masked | 0 / 1 | 0 / 0 | 0 / 0 | 2 / 1 |
| 11 noise median / p90, whole frame | 1.000 / 1.755 | 1.001 / 1.118 | 1.000 / 1.255 | 0.999 / 1.539 |
| 11 inside the mask: p90, tiles over 2 | | 1.403, 5 | 1.911, 13 | 1.979, 19 |
| 11 outside the mask: p90, tiles over 2 | | 1.001, 0 | 1.000, 0 | 0.999, 0 |
| S1 seam at the acting edge, p90 (at most 1.5) | | 1.292 | 1.085 | 1.240 |
| S1 failing input on the same mask: hard / 8 px feather | | 1.996 / 1.360 | | 2.148 / 1.451 |
| S2 mask identical off and on | | yes | yes (same mask) | |
| S3 white, as today | | | -0.10 % | -0.09 % |
| holes (4 px or more) | 13 | 9 | 11 | 14 |
| 4 cluster (not claimed) | 1.529 | 1.524 | 1.527 | 1.522 |

Line 7 on `Dc3` against today's export (the restack's c20 HDR export; `pl.py expdiff`, `share.py decompose`): at
its own white 3.00 % moved, texture only 0.44 %, level area 2.39 %, mid-tone mean +0.48 codes, 32 tiles over 4
codes; at today's white (its pixels under today's tags) 2.91 %, level area 2.37 %, +0.29 codes, 31 tiles. Inside
the mask 16.5 % of its pixels moved, outside 0.50 to 0.58 %. `CHF`: 3.96 %, 0.26 %, 4.4 %, +1.95, 70.

Ladder (held out; harms only, the full window removes no glare there): `Lc1` and `Lc3` change nearly nothing:
glint peaks 1.000, no new magenta or deep blue, no detail tile under 0.85 (`Lc3`: 1 unmasked), noise p90 1.032 and
1.117, no holes; S1 at the acting edge p90 1.188; white +0.06 % and +0.12 %.

Line 11's tiles over 2 inside `Dc1`'s mask, against in-focus planes (the reviewer's `noisecorr.py`): (7232,1152)
against plane 61, arm 0.61, today 0.44, null -0.01, the arm's fine energy under the plane's; (6528,1664) plane 61
(4.8 frames off) 0.45 / 0.41 / 0.02; (7552,1728) and (7616,1728) plane 82 (5 frames off) 0.69 and 0.72 / 0.46 and
0.55 / 0.02 and 0.03. The added structure is in focus at all four: texture. At three the arm's fine energy exceeds
the off-depth plane's: undetermined. (6400,2880) has no plane near its depth (103).

What failed (MEASURED):
- **The glare.** No near-glints arm comes near `CHF`. Where `m = 1`, `Dc1` keeps 78 % of the glare's light, the
  prototype's full window 27 %. The preview finds a depth peak at 55 % of the glare cells, the full render's map at
  89 %; the maker then takes coarse-level intervals (p0: 36..59 against the prototype's 40..51), wide enough to
  admit the frames that carry the false light. Filling open levels made it worse (0.940; ARGUED: the gated weights
  inside the interval are zero on dark ground and `resolve` falls back to the all-frame mean). Growing the mask by
  the coarse footprint gained 0.026 and cost line 5 and line 11. The mask is not the limit; the intervals the
  preview can give there are.
- **The white set aside** (6.3).

The line-6 tile failing in both bounds, (6720,1216): the loss is in the cells focused 27 to 47 (a slope beside a
depth step whose far side is at 49 to 60): band-1 0.751 and luma 0.714 there under the prototype's window, while
the cells beyond 48 gain (1.523). The prototype's L2 interval there is 32..48. Whether the removed light was false
is undetermined: plane 47 does not register at the tile, plane 55's correlation is carried by its glint, and no
plane lies at 30 to 40. My arms leave the tile as today (`Dc1` 1.000 there).

The per-level interval (`inherit`) and the extent (`grow`) stay parameters of the maker; `inherit` is not chosen
(the reviewer measured that level 0's interval at every level does not change the veil). Masking depth steps from
the preview's depth would need the step's cells (a depth gradient over a few frames per cell) as mask sources
beside the glints; not built.

## 7. Round 3: the depth source (development)

The root's round 3 (about 01:30 on 2026-12-20): is the bound reachable with the full first pass's depth, what
closes the preview's gap, the far end once, and what would settle tile (6720,1216). The veil is out of the lane's
scope (the reviewer traced it to the pyramid blend across the depth step).

### 7.1 What the full map has that the preview lacks

From the code (`depth-guide.rs`, `begin_preview_tap` / `finish_preview_tap` against `finish_tap`): the same 8 plane
px cells, the same two band energies per frame from the same prepared luma, the same `analyse` peak test. The only
difference is the frames: the preview folds every 8th (`ca_refine::stride_for`, `(frames / 32).clamp(1, 8)`: 17 or
19 of 135 or 151) and interpolates the focus between them. On a glare cell (smooth, dark ground) the through-focus
curve is weak and broad, and 17 samples fail the peak test more often: 55 % of the glare set's cells hold a
preview peak against 89 % for the full map (MEASURED).

### 7.2 Reachability with the full first pass's depth

`window3.py depth=<plain render>` keeps the preview's mask (hash unchanged) and takes the intervals from the plain
render's depth map, as the prototype did. At the glare set's whole cells the intervals equal the prototype's at
every level (VERIFIED, D-full against D-q). The glare (MEASURED, `pl.py gain`): `Dfull` 0.942, worse than `Dc1`
(0.885). Where `m = 1` and over 48 px from any fused cell, `Dfull` keeps 0.844 of today's light and the
prototype's full window 0.282, with the same intervals there. So the depth source is not what holds the gain back
at the near-glints mask; light from outside the cells reaches the glare pixels. Of the light the full window
removes over the set, 10 % lies under a Gaussian low-pass of sigma 32 px, so the leak is through levels 4 and 5
(16 to 64 px coefficients, whose expansion reaches about 40 to 80 px) more than the base (ARGUED). The arms with
the mask grown by 8 cells (`Dfullg8`, `Dnb6g8`) test that.

### 7.2a The level arms (the root's design question after 7.2)

If the light that stays enters through cells outside the mask by the pyramid's reconstruction, the extent must
depend on the level. `window3.py split=1|2 csplit=4` (the published mask, its hash and the white's logs unchanged;
the default output unchanged, VERIFIED by `cmp` against `D-c1` and `D-full`):

- `split=1` (**lw**, wide): levels 0 to 3 inside the tight mask as in `Dc1`; levels 4 to 6 everywhere the depth
  gives an interval, fused cells as today (the same 1-cell profile towards them).
- `split=2` (**lr**, by reach): levels 4 to 6 inside the core grown by the level's reconstruction reach. The
  expand upsamples by 2 and filters with a 5-tap kernel, so a sample of level j reaches 2 px of level j - 1; from
  level k to the output that sums to 2^(k+1) - 2 px (DERIVED): 30 px at level 4, 62 at 5, 126 at 6, so 2, 4 and
  8 cells. The 4-cell feather lies beyond that.
- **The base**: the fold gives the base band the coarsest band's weight reduced once (`strehl-gpu` `lib.rs`, after
  the per-level loop), so it carries level 6's window in every arm. Separating it needs a code change; not run.

Whether the preview's depth will do at coarse levels (MEASURED, the 303 glare cells, preview against full-depth
intervals of the lr arms): windowed at level 0 and 1 by the full map 0.73 and by the preview 0.34; level 2 0.81
and 0.48; level 3 0.82 and 0.57; level 4 0.82 and 0.66; levels 5 and 6 0.82 and 0.82. Where both give an interval,
the ends differ by p50 1 to 3 frames, p90 2 to 6. So the preview is as complete as the full map at levels 5 and 6
and nearly at level 4: the gap is at the fine levels.

### 7.2b The level arms' results (development, MEASURED; dragonfly, full first-pass depth unless `pv`)

`window3.py` also gained `fineopen=1` (no window at levels under the split), `pad=F` (F frames more each side at
the coarse levels) and `fusedmax=K` (the fused-cell rule only at levels under K; default every level). Builds `s7`;
masters in `work/`, lines by `judge2.sh` and `lines3.py` (tables `tables/round3-lines.txt`).

| arm | levels windowed, extent | fused rule | glare | 5 blue (largest) | 5 magenta | noise p90 | in-mask p90 / over 2 | holes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `Dlwfull` | 0-3 mask, 4-6 everywhere | every level | 0.919 | 1 (9) | 0 | 1.563 | 2.03 / 18 | 8 |
| `Dlrfull` | 0-3 mask, 4-6 by reach | every level | 0.919 | 1 (9) | 0 | 1.467 | 2.00 / 17 | 10 |
| `Dw2ofull` | 0-1 open, 2-6 everywhere | every level | 0.927 | 4 (9) | 1 (6) | 1.690 | 2.23 / 22 | 8 |
| `Dr2ofull` | 0-1 open, 2-6 by reach | every level | 0.927 | 3 (9) | 0 | 1.613 | 2.13 / 21 | 9 |
| `Dw2opv` | as `Dw2ofull`, preview depth | every level | 0.860 | 3 (7) | 0 | 1.508 | 2.05 / 18 | 13 |
| `Dw2full` | 0-1 mask, 2-6 everywhere | every level | 0.927 | 4 (9) | 1 (4) | 1.714 | 2.23 / 23 | 10 |
| `Dw2of4full` | 0-1 open, 2-6 everywhere | levels 2-3 | 0.440 | 21 (88) | 15 (43) | 1.718 | 2.59 / 28 | 25 |
| `Dw2onffull` | 0-1 open, 2-6 everywhere | none | 0.315 | 96 (183) | 87 (299) | 2.143 | 2.87 / 36 | 59 |
| `Dall` | every level, everywhere (far end) | every level | 0.859 | 4 (14) | 0 | 1.542 | | 13 |

With the fused-cell rule at every level, no split and no extent gains: 0.919 to 0.927 with full depth (MEASURED).
Every glare pixel lies within 128 px of a fused cell, 95 % within 64 px of a grown one (MEASURED); levels 4 to 6
reach 30 to 126 px, so today's coefficients at the fused cells spread the glare back over it. Dropping the rule at
the coarse levels brings the gain (0.315, the reviewer's `Dcoarse` figure) and the glint harms with it.

Line 7 on the two arms with the rule at every level, at today's white (develop c20 with the dragonfly's recipe,
against the restack's c20 HDR export; `pl.py expdiff`, `levelwit.py`): `Dw2ofull` 7.9 % moved, 7b mid-tone mean
+2.61 codes, 72 tiles over +4 and 15 under -4; level-moved area 6.8 %, of it towards the registered in-focus plane
2.4 %, away 0.5 %, no witness 3.9 % (counted 4.3 %). `Dr2ofull`: 5.7 %, +1.82 codes, 61 and 13 tiles; level 5.0 %,
towards 1.7 %, away 0.5 %, no witness 2.8 % (counted 3.2 %). So bounding the coarse window by each level's reach
lowers the level move but does not hold 7b, and neither arm gains.

### 7.2c The two-fold blend in pixel space, with the pre-fold mask

`twofold.py`: today's master blended with a master windowed at levels 2 to 6 everywhere (no fused-cell rule in the
fold), by a mask made from the preview's dump only: every cell the preview's depth gives an interval, with the
preview's fused cells (as grown) and its source cells (a preview frame over the sensor ceiling) left as today, a
2 px Gaussian feather, bilinear between cell centres. The composite keeps today's tags (it develops at today's
white). MEASURED:

| composite (windowed master; exclusion) | glare | 3b magenta | 5 blue (largest) | 5 magenta | L6 / masked | noise p90 | in p90 / over 2 | holes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `Dw2onffull`; fused | 0.508 | 1 (9) | 13 (71) | 2 (11) | 1 / 0 | 2.000 | 2.10 / 33 | 23 |
| `Dw2onffull`; fused not grown | 0.340 | 4 (9) | 27 (74) | 15 (32) | 7 / 0 | 2.133 | 2.17 / 37 | 35 |
| `Dw2onffull`; fused + source | 0.515 | 0 (2) | 3 (29) | 0 (3) | 1 / 0 | 1.952 | 2.11 / 32 | 15 |
| `Dw2onfp4full` (4 frames wider); fused + source | 0.513 | 0 (1) | 2 (30) | 0 (3) | 1 / 0 | 1.850 | 2.00 / 30 | 11 |
| `Dw2onfp8full` (8 frames wider); fused + source | 0.512 | 0 (0) | 2 (9) | 0 (3) | 1 / 0 | 1.760 | 1.98 / 29 | 16 |
| `Dw2onfpv` (preview depth); fused + source | 0.608 | 0 (1) | 2 (6) | 0 (2) | 1 / 0 | 1.627 | 1.71 / 24 | 24 |
| `Dw2onffull`; the tight mask only | 0.621 | 1 (5) | 3 (45) | 2 (8) | 1 / 0 | 1.471 | 2.24 / 23 | 9 |

`CHF` (the reviewer's, mask from finished pictures): 0.561, 3 blue, 0 magenta. Glints 2 and 2b: peak ratio p5
1.000 in every composite; 2b small glints with a negative channel under 0.8: 0.018 (today's pixels kept at the
fused and source cells). S1 at the blend's edge: p90 0.51 to 0.59 (the edge sits at glints and the frame's dark
ground). The blue components the fused test alone left (13) lie 16 to 36 px from grown fused cells, at preview
source cells: glints the fused test misses; adding the source cells removes them.

Line 7 for the fused + source composite (full depth), at today's white: 9.2 % moved, 7b +2.99 codes, 81 tiles over
+4 and 27 under -4; level-moved area 8.4 %, towards the plane 3.3 %, away 0.5 %, no witness 4.7 %: counted 5.1 %.
Of the witnessed level moves, 87 % go towards the in-focus plane (MEASURED, weak registration: peaks 0.08 to 0.16).

Noise, line 11 per tile with the witness (`noisewit2.py`: today's depth names the nearest of planes 55, 61, 82
within 8 frames; `noisecorr.py` per tile; texture when the arm correlates with the plane 0.05 above today and 0.2
above the null, noise when no higher than today): fused + source composite, 32 smooth tiles over 2, 23 witnessed:
texture 14, noise 8, undetermined 1. With 8 frames more each side: 29 over 2, texture 14, noise 7, glare 0.512.
Widening the interval barely moves it, so the tiles read as noise are not mainly the cost of folding fewer frames
(ARGUED); in the windowed master they sit at depths 50 to 56 and 86 to 90, 4 to 8 frames from the nearest plane,
where the witness itself is defocused, so the reading there is weak.

With the preview's depth (`Dw2onfpv`, fused + source): glare 0.608, 2 blue (6 px), no magenta, noise p90 1.63
(1.71 inside, 24 tiles over 2; witnessed texture 11, noise 6, undetermined 1); line 7 at today's white 8.1 % moved,
7b +1.84 codes, 63 and 32 tiles; level-moved 6.8 %, towards the plane 2.6 %, away 0.5 %, no witness 3.7 %: counted
4.1 %. The preview's depth reaches 0.608 against the full map's 0.515 (section 7.2a: the preview names coarse
intervals as completely as the full map at levels 5 and 6, less at levels 2 to 4).

Ladder (held out): the in-fold arm without the coarse fused rule (`Lr2onfpv`) adds 5 strict magenta components
and 7 near glints (largest 26 px) and fails S1 at the acting edge (p90 2.55); its two-fold composite with the
pre-fold mask (fused + source) adds none, no blue, no hole, noise p90 1.32 (today's arms `Lc1` 1.03), S1 0.51.
`Lall` (the far end, fused rule at every level): no new colour, noise 1.43. `Lw2opv`: none, noise 1.39.

### 7.2d What round 3 settles

- **The in-fold window has no confined form on this evidence.** With the fused-cell rule at every level, no split
  (2 or 4), extent (mask, by reach, everywhere) or depth source moves the glare below 0.86; without the rule at the
  coarse levels it gains (0.31 to 0.44) with 18 to 96 blue components. The depth source was not the crux.
- **The two-fold blend in pixel space with the pre-fold mask holds the glare and the colour lines**: 0.515 (full
  depth) or 0.608 (preview depth), blue 2 to 3, magenta 0, on the dragonfly and the ladder. It does not pass 7b
  (+1.8 to +3.0 codes) unless the mid-tone lift is accepted as true (87 % of witnessed level moves go towards the
  in-focus plane; 7c counted 4.1 to 5.1 %), and its noise tail (p90 about 2 inside, a third of witnessed tiles read
  noise) is not cured by a wider window.
- **Cost (DERIVED):** a second GPU fold over all frames on stacks with glints (the window's fold, levels 2 to 6), one
  more master in memory (6336 x 9504 x 3 x 4 B = 723 MB) for the blend, and the full first-pass depth (a second
  prepare of every frame, section 7.3) if the 0.515 rather than the 0.608 is wanted.

### 7.3 What each depth source costs (DERIVED; no timing run)

- **The full first pass** (the prototype's source): every frame decoded and prepared a second time before the main
  fold (the depth energies need each frame's prepared luma; no pyramid fold is needed for them). That is the
  render's frame preparation once more, the larger part of a render's work for a 135 to 151 frame stack; held
  energies about frames x cells x 2 x 4 B = 151 x 235 224 x 8 = 284 MB of host memory. Keeping the prepared frames
  between passes instead would need frames x 60 MB, about 9 GB, which the read-ahead budget (2 GB) cannot hold.
- **A denser preview** (`STREHL_QF_PREVIEW_STRIDE`, `448b85e5b`, a diagnostic): every 4th frame instead of every
  8th doubles the preview's frames (an eighth of the stack read and prepared once more). It also changes the
  preview's lateral-colour fit.
- **Depth carried from neighbours** (`window3.py nbfill=R`): no frame read; cells of the mask without a preview
  peak take the depth of the nearest cell with one within R cells (`D-nb6`: 46 % of the dragonfly's mask cells).

### 7.4 What would settle tile (6720,1216)

The losing cells are focused at 27 to 47 on a slope beside a depth step. A single-plane witness at their own
depth, frames 30 to 45 (a plane window of a few frames there, rendered with the same maps), compared cell by cell
with today and the window on luma and band 1: if the plane's level at those cells is the window's (0.71 of
today's), the removed light was false; if it is today's, the window removed real light. Plane 47 does not register
there and plane 55 is carried by the tile's glint, so neither settles it.

## State at the hand-back of 2026-12-20 (about 05:45, round 3)

- Code head unchanged since `448b85e5b` (`STREHL_QF_PREVIEW_STRIDE`, a default-off diagnostic, build `s8`, not used
  in a reported arm); round 3's arms use build `s7`. Everything new in round 3 is in the scratch scripts copied to
  `qf-depthwin2/scripts/` (`window3.py` options `split`, `csplit`, `fineopen`, `pad`, `fusedmax`, default output
  unchanged, VERIFIED by `cmp`; `twofold.py`, `noisewit2.py`, `levelwit.py`, `lines3.py`) and the tables in
  `qf-depthwin2/tables/round3-*.txt`.
- Batches d12 and d13 stopped by me (held by quiet, superseded by the root's level arms), d14 stopped after two
  arms; d15 to d20 done. No ticket or driver of mine remains. No judged render; development only.
- Masters and composites of round 3 are in `C:\strehl-scratch\impl\qf-depthwin2\work` and `comp` (about 30 x
  0.72 GB); kept until the root's ruling, then to be deleted.

## State at the hand-back of 2026-12-20 (about 01:30, round 2)

- Code head `141958545` (builds `s5` dump, `s6` = `f1890e98a`, `s7` = `141958545`, each exactly its commit: empty
  uncommitted patch, no warning). `cargo test -p strehl-cli --lib qf_depth_window`: 3 passed. rustfmt: no diff in
  the lane's files. Clippy on strehl-cli fails on 35 findings, none in the lane's code (main's own).
- Not run: the far end (`Dall`, window everywhere with fused cells as today) and `Lg8`: the owner came back at
  01:24 and the watchdog stopped `Lg8` (no master); the far-end batch was stopped while waiting and its ticket
  removed. Nothing of mine is running; no lock, no ticket.
- Kept in the scratch for the reviewer: `work/Lc1`, `Dc1`, `Lc3`, `Dc3`, `Dg4`, `Dg8`, `Dc3x`, `Dc3tx` (exports),
  `comp/Dc3-today`, windows `win/L-c1`, `D-c1`, `L-c3`, `D-c3`, `D-g4`, `D-g8`, `L-g8`, `L-all`, `D-all`, dumps
  `preview/L-off`, `D-off`, `L-c1`, `D-c1`, tables `judge/`.

## State at the hand-back of 2026-12-19 (about 23:30, the continuing agent)

- Head of `impl/qf-depthwin2` after this block's commit; code head `ed60c6ace`. Proofs done (section 4). Builds
  in the scratch: `m1` (`dba2683ca`), `s2` (part 1 plus part 2), `s3` (`96368a236` plus the accumulator fix and
  rustfmt, before the clippy and doc moves of `ed60c6ace`, which change no arithmetic). A judged render needs a
  build at the head.
- Nothing of mine is running: every waiter has ended, the `m1` driver was stopped by its pid while waiting, its
  ticket removed; no lock held.
- Kept for the reviewer: `work/Loff`, `Doff`, `Woff`, `Lon`, `Don`, `Won`, `Lopen`, `Ls3off`; windows `win/L-open`,
  `D-open`, `L-mean`, `L-mean20` (the last two unrendered: dropped on the root's word).
- Waiting for the root: the reviewer's witness at plane 61 (the vein tile's glint), its veil test, and a decision
  on the next stage's shape (section 5: a confined window).

## State at the stop of 2026-12-19 (about 22:15, the root's stop for a restart)

**Done and proven**
- The move: `de566182c`, `4ee1fe1fd`, `dba2683ca` (cherry-picks onto `4f644638a`). Build `m1` (`builds/m1`,
  exe SHA-256 `6e538d9f...`) is exactly `dba2683ca` (VERIFIED: empty uncommitted patch). **No proof render ran**:
  the first (`Loff`, 21:15) was stopped when the owner came back; after that the owner was at the machine until the
  stop.
- Stage one code: part 1 `7d52141ae`, part 2 (windowed ensemble decision) and tests in the two commits after it;
  build `s2` (`builds/s2`, exe SHA-256 `45590971...`) is part 1 plus part 2 exactly (the build's uncommitted patch
  is part 2's commit); the tests commit changes tests only. Release builds exit 0 with no warning; tests pass
  (section 3). The code compiles.
- The reviewer's lines are in `C:\strehl-scratch\impl\wt\qf-review-depthwin`, `reviews/qf-depthwin.md` section 1
  (commit `449a97556`); line 7 is restated by the root's ruling (7a texture-only share at most 2 %, 7b mid-tone mean
  within 1 code, 7c level-moved area at most 5 % except tiles nearer the registered in-focus plane); read the
  reviewer's final wording before judging.
- `scripts/judge.sh` runs the reviewer's scripts on a pair of masters; on the prototype's dragonfly it reproduces
  the reviewer's numbers (`tables/judge-prototype-Dwin3.txt`: deep blue 129, strict magenta 27, glare 0.283,
  integrated p95 1.376; and line 1c: 587 tiles up by 40 or more, a fail the reviewer had not run).

**Half done**
- The fused-highlight rule is not settled: the lift test and the `fused` option are untested.
- Nothing of stage one has been rendered. No judged render has been made.

**Running at the stop:** nothing. Batch `m1` was waiting for the owner to leave (no render in flight); its driver
and every waiter were stopped by process id, the ticket removed, no lock held.

**Next steps, in order** (scratch `C:\strehl-scratch\impl\qf-depthwin2\`; check `quiet.flag` and the owner first)
1. `cd /c/strehl-scratch/impl/qf-depthwin2 && python -I scripts/arms.py scripts/m1.txt > scripts/m1.out 2>&1`
   (proof: `Loff`, `Doff`, `Woff` must give `6816d8d2...`, `75458842...`, `20206763...`; `Lon`, `Don`, `Won` must give
   the prototype's `01ef5325...`, `1c4ceb37...`, `8e9eeadc...`; `Lmain` with candidate 21's package `6816d8d2...`;
   then the lift and single-plane development arms). Record the results in section 4.
2. `python -I scripts/arms.py scripts/s2a.txt` (build `s2`: plain renders with `STREHL_QF_DEPTH_PEAKS`, which must
   equal the off masters, and the ladder unclamped).
3. Make windows: `python -I scripts/window2.py <work/Lp/result.depth.tif> win/L-s1 peaks=peaks/L` (and `D`), then
   development renders of stage one on the ladder and the dragonfly (clamped and, on the ladder, unclamped), judged
   with `bash scripts/judge.sh L work/Lp work/<arm> work/Lpu work/<arm>u` and `judge.sh D work/Dp work/<arm>`.
4. Settle the fused-highlight rule (lift, or `fused=2 master=work/Dp/master.tiff`), and `mean_widen` against
   line 11.
5. Off identity on four captures with the final build, including the green scarab (`stack-1796268703331-23913`,
   against candidate 21's package); held-out runs once each: the green scarab and the close-up
   (`C:\strehl-scratch\impl\rig\caps\night11\product`); exports at the published settings; then the report.

**Scratch paths that matter:** `builds/m1`, `builds/s2`, `builds/rv2` (the review's plane-window diagnostic build);
`win/L-q`, `win/D-q`, `win/W-q` (the prototype's windows); `maps/` (pinned maps); `recipes/`; `review/glare-set-dfly.npz`;
`judge/`; `scripts/`; `ledger.txt`.
