# Review of lane restore-bright

Reviewer of `impl/restore-bright` at a1774976f (code commit 30b8a935d, `crates/strehl-cli/src/merge_cmd/optical-restore.rs`
and `scripts/check-defaults.py`). Worktree `C:\strehl-scratch\impl\wt\review-restore`, branch `impl/review-restore`.
Scripts, logs, measurement outputs and pictures are in [restore-bright/](restore-bright/). I did not write the work under
review.

## Verdict: ACCEPT WITH FIXES

The switch does what its record says on the pair, off is byte-identical, and the restored long arm is not over-sharpened.
It is fit to keep as a default-off experiment. Before anyone turns it on by default, three things need fixing or
deciding: the trigger reaches stacks that do not clip at all (D1); the count gate is passed by tiles that carry almost
no weight (D2); and the record overstates how closely the spare tiles reproduce the first plan (D3). The hair the root
saw is not softer by measurement (section 4). No measurement here can clear a coarser step for thin structures focused
midway between planes; none exists on this subject.

## 1. What was run, and its identity

- **Build.** My own release build of a1774976f in the review worktree, clean tree (`results/logs/build-release.head`):
  `cargo build --release --locked -p strehl-cli` with `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only
  debug and NASM on `PATH`. Exit 0; "Compiling strehl-cli" seen. `strehl 0.1.0-alpha.6 (a1774976fdf6)`,
  `strehl.exe` SHA-256 `6f535b98...` (`results/logs/strehl-exe.sha256`). The archive tool for single-frame decoding
  was built the same way from the same tree (`-p strehl-raw-codec`, exit 0). Nothing from the owner's install was run.
- **Renders.** `scripts/render.py` and `scripts/queue.sh`: the pair lane's environment (the accept lane's for the
  product stack), a fresh private cache per render, one GPU job at a time through the queue. 25 renders, all exit 0,
  every capture folder's listing unchanged (`results/renders.txt`, `results/queue.log`). Restoration lines of every
  render: `results/logs/<tag>-lines.txt`. Two of them (`B6-l32`, `B6-l32-rb`) are wasted controls: `--limit` counts
  planes, so 32 was the whole stack.
- **Reproduction.** My build gives the same master bytes as the earlier lanes for B5 `5b975253`, B6 `4fda7045`, B7
  `03505c09`, B6-nr `c1c660e7`, B1 `90d97929` (pair lane) and B7-rb `5a15a4a4`, B2-rb `9ce6f1b4`, e1b-nofuse-rb
  `7bb33c62` (this lane). VERIFIED. So my numbers below are on the lane's own pixels.
- No timings were taken.

## 2. Off is byte-identical (item 7)

Product stack `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919`, CPU fold (`STREHL_GPU_FOLD=off`, log "gpu fold :
off"), no new switch set: master SHA-256 `8a3fde3a14b047e7...`, the brief's master. Exit 0. VERIFIED (independent build).

## 3. The floor and the gate (item 1)

What B7-rb actually restored on (plan report, `scripts/shares.py`): 1 planned tile (share 0.55) and 17 spares with shares
0.12 to 0.39, median 0.20; 11 of the 17 are under 0.25. B2-rb: 1 planned and 16 spares, 0.11 to 0.41. MEASURED.

How much the floor matters to the result, on B7 itself (same capture, so the renders share every pixel; `scripts/same.py`,
textured tiles, amplitude ratio by ring 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px):

| Floor | Tiles | Confident mass | Green cutoff | Output over floor 0.10 |
| --- | --- | --- | --- | --- |
| 0.01 | 26 | 4.79 | 0.492 | 1.000 / 1.000 / 1.000 / 0.999 |
| 0.10 (the default) | 18 | 4.53 | 0.492 | 1 |
| 0.20 | 9 | 3.01 | 0.480 | 1.005 / 1.022 / 1.044 / 1.088 |
| 0.25 | 7 | - | - | refused (the lane's v1) |

"Confident mass" is the sum of the clear tiles' shares of confident cells. The 1 s first plans read 4.72 to 4.79 on 8
tiles; the old gate implies at least 4.0 (8 tiles at one half). MEASURED.

- The spectra are summed over tiles, so a tile weighs by its signal. Tiles under a tenth add nothing measurable (0.01
  against 0.10: identical to 0.1 %). Tiles between 0.10 and 0.20 move rings 2 and 3 by 2 to 4 %. MEASURED.
- So the floor was lowered until the count passed 8, and the tiles that pass it carry little of the measurement. In that
  sense the rule does find a way past the gate: the gate counts tiles, not evidence. ARGUED.
- But the evidence is there. By confident mass, the pair's widened plans (4.53, 4.50) hold about as many confident cells
  as the 1 s first plans (4.72 to 4.79) and more than the gate's implied 4.0. "Fewer tiles, wider uncertainty" and
  "weaker tiles" are nearly the same estimate here; the honest statement is the mass, not "18 tiles". DERIVED.

What the spares estimate against the first plan, on a stack where both exist (same capture, output compared, the
lane's B5-sp10 and B6-sp10 arms rendered again):

| Capture | Spares only over first plan, textured tiles |
| --- | --- |
| B5 | 0.972 [0.968, 0.987] / 1.000 / 1.045 [1.000, 1.081] / 1.006 |
| B6 | 0.951 [0.936, 0.992] / 0.911 [0.897, 0.983] / 0.868 [0.839, 0.981] / 0.836 |

Dark and smooth tiles: 1.000 in every ring (the noise gate). MEASURED.

- On one capture the two tile sets disagree in the output by up to 13 % (B6, ring 3), and in either direction (B5 +4.5
  %). The record's "0.10 measures what 0.25 measures, and both measure what the first plan measures to within its own
  spread" is true of the fitted cutoffs, but the spread itself is about ±10 % of output. MEASURED.
- In every spares-only fit the blend transfer sits on its 1.15 ceiling at every frequency (B7-rb, B2-rb, B5-sp10 R and G,
  B6-sp10 all three channels). The code's own comment says a blend of frames can only lose amplitude, so above 1 means
  the two reference frames do not stand for the merged image on those tiles: most of a spare tile is in focus on other
  frames. The cutoff fitted on the same reference spectra is then biased low. The two errors pull opposite ways (a low
  cutoff designs more gain, a high transfer less), and here they roughly cancel. That is luck of cancellation, not a
  sound estimate. ARGUED from the code and the logs.

## 4. The hair (item 4)

Places and method (`results/structures.json`, `windows.json`, `structures5.json`, `windows5.json`):

- Five thin structures: the root's hair (crop 1 of the lane), a thin spine beside it, two hairs of the fringe below the
  head (`fringe1`, `fringe2`), and a thin arc at the frame's top edge.
- Through-focus on single planes: the first shot of every plane of B6 (32 planes) and B7 (15 planes), decoded with
  rawpy, quarter-resolution green. Each plane is registered to its stack's master, and a Gaussian is fitted across the
  structure row by row (`scripts/decode_planes.py`, `tfq.py`).
- Masters: the width of the same Gaussian fit (`thin.py`), and a noise-free transfer per window
  T = sqrt(C(X, B5) / C(B6, B5)), against an independent capture, sub-pixel registered (`xs.py`).

**Where each structure is in focus** (sigma in quad px at its best plane; MEASURED, `results/tfq-B6-B7.log`,
`tfq-arc.log`):

| Structure | B6 best plane | B7 best plane | What that means |
| --- | --- | --- | --- |
| hair | flat (the hair is resolved, about 10 px wide) | flat | its width cannot locate focus; by eye sharpest on 56220 in both |
| spine | 56220 (1.25), falling to 1.39 at 56229 | 56220 (1.30) | at or before the slab's front: the first plane of both arms |
| fringe1 | 56481 (0.99) | 56480 (1.03) | the slab's back end |
| fringe2 | 56454 (0.88), flat 0.88-0.92 over 56454-56490 | 56480 (0.92) | broad minimum next to coarse planes |
| arc | 56418 (1.52), flat to 1.68 over 56400-56490 | 56420 (1.51) | broad minimum at a coarse plane |

**In the masters** (B = B7-rb, A = B6; rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35):

| Structure | FWHM B over A [95 % over rows] | Transfer B over A, switch on | Restoration off on both | Same-session null (B5 over B6, reference B7-nr) |
| --- | --- | --- | --- | --- |
| hair | 0.974 [0.942, 1.001] | 1.005 / 1.078 / 1.155 | 1.042 / 1.124 / 1.194 | 0.983 / 1.049 / 1.071 |
| spine | 1.005 [0.983, 1.041] | 0.976 / 0.951 / 0.905 | 1.006 / 1.007 / 0.979 | 0.996 / 1.011 / 0.987 |
| fringe1 | 0.965 [0.950, 0.981] | 0.977 / 0.986 / 1.039 | 0.997 / 0.996 / 1.041 | 1.000 / 1.002 / 1.011 |
| fringe2 | 1.039 [1.013, 1.076] | 0.934 / 0.959 / 1.111 | 0.963 / 1.011 / 1.242 | 0.984 / 0.984 / 1.052 |
| arc | 0.980 [0.960, 0.994] | 0.938 / 0.994 / 1.042 | 0.955 / 1.004 / 1.062 | 1.024 / 1.021 / 0.893 |

MEASURED (`results/thin-A-B.log`, `thin-nr.log`, `thin-arc.log`, `xs-1.log`, `xs-nr.log`, `xs-null2.log`, `xs-arc*.json`).
The cross-session null (B1 as X) fails on the hair and spine (0.62 to 0.84): the slab's front does not repeat between
sessions, so only session 2 captures are compared there.

The answer:

- **The hair is not softer or thicker on B.** Its width is 0.97 of A's. On what it shares with an independent capture
  it has 1.08 of A's amplitude in ring 2, against a null of 1.05. With the restoration off on both arms, B has more
  (1.12). MEASURED.
- **Why it looks softer: A's grain.** In the hair's window, A's own power over its shared power is 1.65 / 4.98 / 11.9 in
  rings 2 to 4; B's is 1.40 / 1.99 / 3.73. Most of A's fine-band energy at the hair is noise, which reads as crispness
  at phone size. ARGUED.
- **No structure is thicker on B by more than 4 %.** Only the spine loses amplitude, by 5 % in ring 2 and 9 % in ring 3,
  at the null's edge. That loss is the restoration's, not the step's and not placement: with the restoration off the
  spine is level (1.01 / 0.98). B's replanned restoration lifts less than A's (section 5). MEASURED.
- **Placement:** no sign of loss. Unrestored, B is level or better on every structure. MEASURED.
- **The depth gap is untested.** Every thin structure found lies at a slab end, where both arms have a plane, or has a
  focus minimum broad enough that the nearest coarse plane is on it. None is focused midway between coarse planes, so
  none can show a gap. The steepest through-focus here is the spine's: sigma 1.25 to 1.39 quad px over 9 units. A plane
  10 units off focus would then be about 11 % wider for such a structure. Whether the fold recovers that is not
  measured. DERIVED (the 11 %); UNVERIFIED (the fold).
- **The best single planes are 3 to 5 % wider on B7** than on B6 (spine 1.30 against 1.25, fringe1 1.03 against 0.99,
  fringe2 0.92 against 0.88; arc equal). Motion during 3.2 s or focus repeatability could do this; the masters do not
  show it. MEASURED (widths); UNVERIFIED (cause).

So this subject neither shows nor rules out a cost of the coarser step for isolated thin structures in mid-slab. The
pair's tile bound (far over near at least 0.98) is for textured tiles, not for such structures. A default needs a
subject with thin structures throughout the depth (a setose insect), or a planted thin target at a known mid-gap
depth.

Side-by-side native crops, one per structure, 192 px, A = B6 left, B = B7-rb right, letters top left, the lane's
transform at gain 1 (origins in the `.json` beside each):

- `C:\strehl-scratch\impl\wt\review-restore\experiments\frontier-impl-2026-12-10\reviews\restore-bright\pictures\thin-hair.png`
- `C:\strehl-scratch\impl\wt\review-restore\experiments\frontier-impl-2026-12-10\reviews\restore-bright\pictures\thin-spine.png`
- `C:\strehl-scratch\impl\wt\review-restore\experiments\frontier-impl-2026-12-10\reviews\restore-bright\pictures\thin-fringe1.png`
- `C:\strehl-scratch\impl\wt\review-restore\experiments\frontier-impl-2026-12-10\reviews\restore-bright\pictures\thin-fringe2.png`

The arc is measured but has no picture; it sits on the frame's edge.

## 5. Is it over-sharpened? (item 2)

No. B is sharpened less than A.

- **Designed gain at 0.3 cycles/px:** green 0.27 to 0.40 on B7-rb (x1.48) against 0.24 to 0.41 on B6 (x1.71); red x1.4
  against x2.4. MEASURED (logs).
- **Delivered lift on textured tiles** (same capture, restored over unrestored signal, `scripts/snr.py`): B 1.14 / 1.28
  / 1.61 in rings 2 to 4; A 1.19 / 1.36 / 1.71. MEASURED.
- **Halos round isolated glints** (`scripts/halo.py`, about 100 glints each):
  - B7-rb over B7: peak x1.13; darkest pixel at 2-5 px from -0.042 to -0.049 of the peak; dark-halo share 0.43 to 0.47.
  - B6 over B6-nr: peak x1.22; -0.034 to -0.050; dark-halo share 0.37 to 0.50.

  B adds a smaller halo than what ships. MEASURED.
- **Noise at matched transfer.** Signal from the triple product of three captures of session 2, so noise-free:
  S_X = C(X, r1) C(X, r2) / C(r1, r2), and N = own power minus S.
  - On textured tiles B7-rb's transfer over B6 is 0.991 [0.971, 1.014] / 0.957 [0.940, 0.985] / 1.006 [0.955, 1.067]
    in rings 1 to 3.
  - At that matched transfer, B's noise there is 0.597 [0.469, 0.710] of A's in ring 3 and 0.424 [0.327, 0.548] in
    ring 4. Its signal-to-noise is 1.9 and 2.9 times A's.
  - Rings 1 and 2 on texture cannot be decided this way: what is not shared between the arms counts as noise there.
  - On dark tiles: 0.55 / 0.32 / 0.32 / 0.44.

  MEASURED (`results/snr.log`).

## 6. The detail numbers (item 3)

- **Flat-ROI control.** The lane ran its noise plant on smooth tiles, the blur plant and the render null before the
  switch-on measure (its `measure-controls.log`). The switch's own flat control: dark and smooth tiles read 1.000 in
  every ring between switch arms on one capture (`results/same-*.log`). VERIFIED.
- **The gain is shared signal, not sharpened noise.** It is measured as cross power against independent captures (the
  lane) and as triple-product signal (mine). It is also a linear lift of signal: it matches B's amplitude to A's, and
  does not add information. Signal-to-noise is unchanged by it (B7 against B7-rb, ratio of S/N 0.99 / 0.97 / 0.93; the
  small rise is plausibly the local noise gate). The information gain is the exposure's (section 5). MEASURED (numbers);
  ARGUED (reading).
- **The 0.97 line is not decided by this pair.** Against B6 alone my per-tile transfer in ring 2 is 0.957 [0.940, 0.985].
  Against the mean of B5 and B6 the lane reads 0.992. The two 1 s captures' own restorations differ by about that much
  (the pair's null, 4 to 5 %). The replicate's ring 2 is 0.959 [0.899, 1.000]. Say "level with the 1 s arm within the
  null", not "passes". MEASURED (numbers); ARGUED (verdict).

## 7. The pictures (item 5)

- Recomputed from the geometry files: every origin and scale in `detail.json`, `dark.json` and `glints.json` follows
  from `pair/results/B6.geom.json` and `restore-bright/results/B7-rb.geom.json` at the recorded centres. A is B6 and B is
  B7-rb, as the record says. VERIFIED.
- Re-rendered all three pictures from my own masters (byte-identical to the lane's) through `sbs.py`'s transform: every
  pixel outside the letter boxes equals the PNG, all 290,304 pixels per picture (`scripts/pics.py`). Native pixels, one
  transform after per-channel exposure matching. VERIFIED.
- The two sides of the detail picture differ by a sub-pixel remainder of about 0.3 px (rounding of each side's affine
  shift; the JSON records both). Not visible at native size. DERIVED from the JSON.

## 8. Safety (item 6)

- **Clipped everywhere.** E1 arm B with `STREHL_HIGHLIGHT_FUSION=off` and the switch on: "0 of 200 planned tiles clear of
  clipping; 0 of 496 spare tiles added", refused. Master `7bb33c62`, the lane's. MEASURED (my build).
- **Only poor tiles clear: built.** B6 cut to its first 14 and 16 planes (`--limit`, which counts planes). Nothing clips.
  No tile has half its cells confident, so the first plan is empty.

  | Stack | Old rule | Switch on | Spare shares | Confident mass | Fitted G cutoff, blend at 0.3 |
  | --- | --- | --- | --- | --- | --- |
  | B6, 14 planes | refused (0 planned) | restored on 8 spares | 0.10-0.30 | 1.21 | 0.484, 1.04 |
  | B6, 16 planes | refused (0 planned) | restored on 13 spares | 0.11-0.34 | 2.42 | 0.480, 1.12 |
  | B6, all 32 (reference) | restored on 8 planned | not triggered | - | 4.79 | 0.480, 1.10 |

  On this subject the weak tiles fitted the full stack's system, so no harm is measured. MEASURED. 8, 10 and 12 planes
  give no tile over a tenth and are refused under both rules.
- **Floor at its knob's minimum (0.01) on B7:** 26 tiles, the same fit and the same output as 0.10 (section 3).

## Defects and fixes

- **D1. The trigger is any short plan, not a plan shortened by clipping.** Case: B6 cut to 14 or 16 planes (section 8).
  The old rule refuses; the new one restores on 8 or 13 tiles with a confident mass of 1.2 or 2.4, about a quarter to a
  half of the old gate's implied minimum. The record describes, tests and bounds the rule as a clipping fix. Its "what
  the new rule cannot guard against" does not mention unclipped stacks. Benign on this subject; unguarded elsewhere.
  Fix: the architect's choice of
  - widening only when clipping made the plan short (at least 8 planned, fewer than 8 clear), or
  - D2's gate.

  Either way the record should state the reach. ARGUED (risk); MEASURED (case).
- **D2. The gate counts tiles, not evidence.** Tiles under a tenth change nothing, yet each counts toward 8 (section 3).
  Suggested fix: in `widen_with`, add spares only if the clear tiles' confident mass reaches `MIN_TILES / 2` (4.0), else
  add none. The pair passes (4.53, 4.50) and the short stacks of D1 are refused (1.21, 2.42). It needs the share kept
  with each spare tile (`spares_of` drops it). Not written here: it changes behaviour on the pair's numbers (floor 0.10
  stays) and on D1's cases. The architect decides. ARGUED.
- **D3. The record overstates agreement.** "Spares ... measure what the first plan measures to within its own spread":
  in output terms on one capture they differ by up to 13 % (B6) and up to +4.5 % (B5), and the spares' blend transfer
  is on its ceiling in every fit (section 3). The record should give the same-capture output ratios and call the
  ceiling a sign that the measurement's premise fails on spare tiles. A guard worth considering: treat a blend
  transfer on its ceiling across the band as a failed fit. ARGUED.
- **Minor.**
  - Under `STREHL_RESTORE_REPLAN=spares` the widening line reads "0 of 0 planned tiles clear of clipping (fewer than 8)
    ... (STREHL_RESTORE_REPLAN=on)". Cosmetic.
  - A spares-based fit is written to the cutoff store "for stacks that cannot measure it". A desktop sharing its store
    would lend it to later stacks. Not tested.
  - Under the dump hook the widening is skipped, so the spare tiles' own spectra cannot be inspected with the existing
    hook. The lane says so.

No fix commit was made.

## What stays unproven

- One subject, one session pair. Every number above is the green scarab at f/8.
- Whether a coarser step costs thin isolated structures focused between planes (section 4).
- Whether spare tiles measure the system on a subject with deeper relief, where most of a spare tile is far from focus.
  The cancellation in D3 could then fail either way.
- Rule 51 timings (owed by the lane; none taken here).
- The lane's unit tests were not rerun here; my checks are renders and measurements.

## Labels

| Claim | Label |
| --- | --- |
| Off byte-identical on the product stack, CPU fold, independent build | VERIFIED |
| The lane's and pair's masters reproduce byte for byte | VERIFIED |
| Pictures: origins, scales, A/B identity, pixels | VERIFIED |
| Clipped-everywhere stack refused with the switch on | MEASURED |
| Short unclipped stacks restored by the switch where the old rule refused | MEASURED |
| Floor 0.01 = floor 0.10 in output; floor 0.20 moves rings 2-3 by 2-4 % | MEASURED |
| Spares-only against first plan, same capture: B5 within 5 %, B6 down to 0.87 | MEASURED |
| Blend transfer on its ceiling means the reference does not stand for the merge on spare tiles | ARGUED |
| B sharpened less than A; smaller glint halos | MEASURED |
| Noise at matched transfer: 0.60 (ring 3), 0.42 (ring 4) of A's on texture | MEASURED |
| The hair not softer or thicker on B; A's fine bands at the hair mostly noise | MEASURED / ARGUED (perception) |
| Spine deficit is the restoration's strength, not the step | MEASURED |
| No thin structure mid-slab on this subject; the depth gap untested; about 11 % width at 10 units off focus | MEASURED / DERIVED |
| The 0.97 line undecided at the null's resolution | ARGUED from MEASURED numbers |
| Confident-mass gate as the fix for D1 and D2 | ARGUED |
