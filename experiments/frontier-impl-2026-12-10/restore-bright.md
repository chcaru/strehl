# Lane restore-bright: restoration refused on a well-exposed stack

Worktree `C:\strehl-scratch\impl\wt\restore-bright`, branch `impl/restore-bright`, from e74f4a401. Brief:
`briefs/restore-bright.md` (on main). Scripts, logs, plan reports and pictures are in
[restore-bright/](restore-bright/). Round 1 was reviewed ACCEPT WITH FIXES (`reviews/restore-bright.md` on
`impl/review-restore`, ae68dee7b); round 2 (section R) answers the review and the root's ruling and is not
yet reviewed.

## The answer after round 2

- **The rule now.** Under `STREHL_RESTORE_REPLAN=on` the gate is no longer "8 tiles" but evidence: the
  confident mass of the tiles clear of clipping (each tile counts its share of cells with a confident
  focus peak) must reach **12.0**, whatever made the plan short. A first plan under 12 is widened with
  spare tiles clear of clipping; if the mass is still under 12, the restoration is refused and the log
  states the mass.
- **Where 12.0 comes from.** A thinning control on two rich stacks, fixed before any switch-on render of
  the pair was looked at (section R2). Below about 10, a thinned estimate of the designed gain departs
  from the full one by 1.0 to 1.4 times its own uncertainty; from 12 (product stack) and 8 (butterfly) up,
  by less. The larger was taken. MEASURED.
- **What that does on this subject: nothing is restored under the switch.** The pair's stacks carry 11.1
  to 11.4 (1 s) and 4.5 (3.2 s) even with every spare. So the 3.2 s arm stays as shipped (0.91 / 0.89 of
  the 1 s arm's detail as shipped, rings 2 and 3); with the switch on both arms, both are unrestored and
  the 3.2 s arm reads **1.02 / 1.03** (primary) and 0.96 / 0.97 (replicate) of the 1 s arm, noise power
  0.33 to 0.36. MEASURED.
- **Round 1's result does not stand as a default.** Its 0.99 / 1.02 came from a restoration measured on
  mass 4.5, a third of what the control asks for, mostly on spare tiles whose estimate is biased (R3).
- **Safe:** short unclipped stacks (B6 at 14 and 16 planes) and a stack clipped everywhere are refused,
  stating their mass; off is byte-identical; the three standing stacks are unchanged with the switch on.

## The answer in round 1 (superseded where section R says so)

- **Cause.** The restoration measures the lens on in-focus tiles: a tile is planned only when half its
  cells show a confident focus peak. On this subject (the green scarab's head, f/8, a short slab) only 5
  to 8 tiles qualify, at 1 s and at 3.2 s alike. Every 1 s render ran on exactly 8 tiles, the minimum.
  At 3.2 s the green glints on the body cross 0.8 of the range, so 4 to 6 of the 5 to 7 planned tiles
  are refused as near clipping, and the restoration is refused. MEASURED (plan reports).
- **The test does what it was written to do.** It keeps samples that may be clipped out of the
  spectra, with a margin. It is blunt for a plan this small: one sample at 0.92 of the range refuses a
  whole 144 px tile of twelve planes. ARGUED.
- **Change.** `STREHL_RESTORE_REPLAN=on` (default `off`). Only when fewer than 8 planned tiles are clear
  of clipping: add the spare tiles (at least a tenth of cells confident, two folded frames at focus)
  that are clear of clipping, most confident first. The clipping test is unchanged.
- **The pair with it on.** The 3.2 s arm is restored on 17 and 18 tiles. Its detail against the 1 s
  arm as shipped rises from 0.89 to 0.91 to **0.99 to 1.02** (primary pair, rings 2 and 3) and from
  0.84 to 0.87 to 0.96 to 1.02 (replicate). Its noise power on dark and smooth tiles is unchanged:
  0.33 to 0.36 of the 1 s arm's. MEASURED.
- **Off is byte-identical** on the three standing stacks, GPU and CPU fold. With it on, the standing
  stacks do not change: each first plan already leaves 8 or more clear tiles. VERIFIED (hashes).
- **A stack that clips its subject everywhere** is still refused, under both rules. MEASURED.

## 1. The refusal, reproduced and explained

Build: `bin/v1` from the worktree with the first version of the switch (`strehl 0.1.0-alpha.6
(e74f4a401665-dirty)`, `cargo build --release --locked -p strehl-cli`, exit 0, "Compiling strehl-cli").
Renders: `scripts/render.py` (the pair lane's environment, a fresh private cache per render, the GPU
queue) with `STREHL_RESTORE_PLAN_REPORT` set, a new hook that writes every grid tile's planning and
clipping and changes no pixel.

The masters equal the pair lane's, byte for byte: B7 `03505c09...`, B2 `112e0328...`, B5
`5b975253...`, B6 `4fda7045...`, B1 `90d97929...`. VERIFIED (`restore-bright/results/renders.txt`). So the
report hook changes no pixel on these, and the engine since 71a2ada52 renders this pair alike.

B7 (3.2 s, step 20) log: "1 usable in-focus tiles (7 planned, 0 missing a reference frame, 6 near
clipping); at least 8 are needed". B2: "1 usable (5 planned, 4 near clipping)". Reproduced. MEASURED.

What the plan reports show (`scripts/report.py`; `results/plan-reports/`):

| Render | Grid tiles | Half confident (planned) | Near clipping of those | A tenth confident | Clear of those |
| --- | --- | --- | --- | --- | --- |
| B5, 1 s | 770 | 8 | 0 | 33 | 33 |
| B6, 1 s | 770 | 8 | 0 | 32 | 32 |
| B1, 1 s | 770 | 8 | 0 | 31 | 31 |
| B7, 3.2 s | 770 | 7 | 6 | 32 | 18 |
| B2, 3.2 s | 770 | 5 | 4 | 33 | 17 |

All of these tiles pass the frame test (two folded frames within 2 and 3 frames of the focus).

- **How many are planned.** 5 to 8 on every render of this subject. The planner takes up to 200; what
  limits it is the share of cells with a confident peak in the finest band (contrast at least 5), which
  must be one half. The in-focus band of this short slab is narrow. MEASURED.
- **Where the refused tiles lie** (`restore-bright/pictures/tiles-B7-planned.png`): all on the scarab's body, none on
  the ground. Three hold isolated glints in the scale texture (1, 2 and 5 samples over the level; the
  hottest merged sample 0.92, 0.95 and 1.13 of the range). Three hold the bright specular ridge along
  the body's edge (10, 23 and 273 samples; up to 101 samples at the range itself). The samples are
  all in the four green planes (the two green sites and green carried to the red and blue sites).
  MEASURED (counts); ARGUED (the classes, by eye from the sheet).
- **What the test reads.** The final merged planes of the fold, on the restoration's analysis grid (12
  planes: the four CFA sites and eight carried colours), black-subtracted raw DN, before development.
  The base exposure only (no highlight groups in this pair). One render's whole stack, not one frame.
  The level is 0.8 of white minus black (11,878 of 14,848 DN). Any one sample over it, in any plane,
  in the tile's 128 px core plus a 4 px margin, refuses the tile. VERIFIED by reading
  `optical-restore.rs` (`refuse_hot_tiles`, `near_clip`, `clipped`).
- **Is it doing what it was written to do?** Yes. It was written to keep clipped samples out of the
  spectra, with a margin: a merged sample at 0.92 of the range may hide a reference frame that clipped
  there. The fix round of 2026-12-09 (`../fixes2-2026-12-09/highlights.md`, section B) changed only the
  level when highlight groups are fused; with no highlight groups it is the base level, as here. The
  defect is not in the test but in what follows it: a plan of 5 to 8 tiles has no room for any loss.
  At 1 s it has none (no glint reaches 0.8 of the range); at 3.2 s the glints do. ARGUED.

## 2. The change

All in `crates/strehl-cli/src/merge_cmd/optical-restore.rs`; switches declared in
`scripts/check-defaults.py`.

| Switch | Values | Default | What it does |
| --- | --- | --- | --- |
| `STREHL_RESTORE_REPLAN` | `off`, `on`, `spares` | `off` | `on`: when fewer than 8 planned tiles are clear of clipping, add every spare tile clear of clipping, best first, up to 200 tiles in all. `spares`: an experiment control; the first plan is set aside on every stack and the clear spares alone measure the system. |
| `STREHL_RESTORE_SPARE_SHARE` | 0.01 to 0.5 | 0.10 | Experiment knob: the spare tiles' least share of confident cells. |
| `STREHL_RESTORE_PLAN_REPORT` | a path | unset | Experiment hook: JSON of every grid tile (share, focus, frames, planned or spare rank, the crop's largest sample over the range, its count over the level, by plane). Changes no pixel. |

- `plan_tiles`: unchanged. Under the switch or the report, `grid_tiles` looks at every grid tile with
  the plan's own cells, focus and frame test, and `spares_of` keeps the tiles not planned with at least
  the floor's share, most confident first.
- `refuse_hot_tiles`: unchanged unless the switch is on and the first plan leaves fewer than 8 clear
  tiles. Then `widen_plan` finds the near-clip levels over the first plan and the spares together,
  keeps the spares clear of clipping, and returns the kept tiles' levels. With highlight groups (the
  `step` level), a spare dropped is near clipping at a level no higher than the one chosen, so dropping
  it cannot move the choice; `restore` finds the same levels again. ARGUED from `clip_level`.
- The added tiles' reference crops come from the fold's own capture or the existing gather after the
  fold. On B7 and B2 all were captured during the fold (38 and 34 crops); no frame was gathered again.
  MEASURED (logs).
- The pre-pass route (`STREHL_DEPTH_PASS` other than `fused`), `STREHL_RESTORE_TILES=capped`, the dump
  hook and the capture check do not call `refuse_hot_tiles` widening; there the switch does nothing.

**The floor.** It was first set at 0.25, before any data. On B7 that added 6 of 9 spares and left 7
clear tiles, one short; B2 the same (7). MEASURED (the v1 renders; their logs were overwritten by the
final renders, but the plan reports `B7.json` and `B2.json` give the same count: 16 and 17 tiles with
a quarter or more of their cells confident, 7 of each clear). So the floor was set again, by a
control that does not look at the pair's detail: on the three 1 s stacks, where the first plan
stands, `STREHL_RESTORE_REPLAN=spares` measured the system on the spares alone, at 0.25 and at 0.10.

| Stack | First plan (8 tiles): G cutoff, G blend at 0.3, target, restored G MTF at 0.3 | Spares, floor 0.25 | Spares, floor 0.10 |
| --- | --- | --- | --- |
| B5 | 0.572, 1.08, 0.66 px, 0.45 | 13 tiles: 0.480, 1.15, 0.70 px, 0.41 | 25 tiles: 0.484, 1.15, 0.70 px, 0.40 |
| B6 | 0.480, 1.10, 0.70 px, 0.41 | 13: 0.504, 1.15, 0.70 px, 0.41 | 24: 0.508, 1.15, 0.70 px, 0.40 |
| B1 | 0.512, 1.10, 0.70 px, 0.41 | 15: 0.480, 1.15, 0.70 px, 0.41 | 23: 0.492, 1.15, 0.70 px, 0.41 |

- The spares' green cutoff lies inside the first plans' own spread (0.480 to 0.572), and the floors
  agree within 0.012. The fits are tighter (relative residual 0.006 to 0.019 against 0.018 to 0.025).
- The spares' blend transfer runs to its ceiling (1.15) where the first plan reads 1.08 to 1.10.
  Partly defocused tiles make the fold look sharper than a single frame there. A higher blend transfer
  designs less gain, so the error is on the safe side; the restored green MTF at 0.3 cycles/px is
  0.40 to 0.41 either way, against 0.41 to 0.45 for the first plan. MEASURED (numbers); ARGUED (why).
- Verdict (round 1): 0.10 measures what 0.25 measures, and both measure what the first plan measures to
  within its own spread, except the blend transfer, which errs towards less sharpening. 0.10 is the
  default of the knob. The pair's detail was not looked at before this choice.
- **Corrected in round 2 (review D3).** That verdict holds for the fitted cutoffs only. In the output,
  on one capture, the spares-only restoration differs from the first plan's by up to 13 %: B6 0.951 /
  0.911 / 0.868 / 0.836 in the four rings, B5 0.972 / 1.000 / 1.045 / 1.006 (the reviewer's numbers,
  MEASURED there). The spare tiles' blend transfer sits on its 1.15 ceiling at every frequency, which
  means the measurement's premise (two single frames stand for the merge) fails on them. Section R3.

Build of the final code: `bin/v3`, `strehl.exe` SHA-256 `2e6b30cf42f4c094...`, from the source of
commit 30b8a935d less two line-wrapping changes made later inside the test module, which a release
build does not compile (`cargo build --release --locked -p strehl-cli`, exit 0, "Compiling
strehl-cli").

## 3. Off is byte-identical

The accept lane's environment (`render.py` kind `accept`: its `STREHL_TIFF_COMPRESS=deflate` and
four-shot keys) with no new switch set (`NOREPORT=1`), `bin/v3`, a fresh cache per render, through the
GPU queue. Master `master.tiff` SHA-256 against the masters the brief names (`accept.md`). Every
render's hash and arms: `restore-bright/results/renders.txt`.

| Stack | GPU fold (`auto`) | CPU fold (`STREHL_GPU_FOLD=off`) | Brief's master |
| --- | --- | --- | --- |
| product `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919` | `8a3fde3a14b047e7...` | `8a3fde3a14b047e7...` | `8a3fde3a` |
| butterfly `D:\StrehlCaptures\stack-1796648455445-2293` | `3b5c42fe67c6f4eb...` | `3b5c42fe67c6f4eb...` | `3b5c42fe` |
| scarab `D:\StrehlCaptures\stack-1796268703331-23913` | `7b7dcaf45b40036c...` | `7b7dcaf45b40036c...` | `7b7dcaf4` |

All exit 0; every capture folder's listing (names, sizes, modification times) the same before and after
each render. The CPU renders' logs say "gpu fold : off (CPU fold ...)". VERIFIED. The pair's five
shipped renders under the report hook also equal the pair lane's masters (section 1), so the hook
changes no pixel there. VERIFIED.

## 4. The pair with the switch on

The 3.2 s renders B7-rb and B2-rb (`STREHL_RESTORE_REPLAN=on`, everything else as the pair lane):

- B7-rb: "1 of 7 planned tiles clear of clipping (fewer than 8); 17 of 25 spare tiles ... added clear
  of clipping, 18 clear in all". Restored; cutoffs R/G/B 0.439/0.492/0.566, relative residual 0.0075,
  target 0.70 px. B2-rb: 17 clear; 0.414/0.464/0.534, residual 0.0091, target 0.70 px. The 1 s
  renders read 0.428 to 0.510 for red; these lie inside. MEASURED.
- B5 with the switch on: master `5b975253...`, the same bytes as off. Where the restoration already
  ran, nothing changes. VERIFIED.

Measured exactly as `pair.md` (`scripts/measure_rb.py`, which calls the pair lane's `masters.py`
unchanged but for its scratch path): the same 655 tiles (`pair/results/tiles.json`), the same rings,
the same geometry files for the shipped renders; new geometry fits for B7-rb and B2-rb (affine rms 0.29
and 0.45 px, the same as B7 and B2).

**Controls first** (`results/measure-controls.log`), each equal to the pair lane's to the third
decimal:

- noise plant on smooth tiles: read 1.120/1.272/1.500/2.046 against 1.120/1.270/1.500/2.053;
- blur plant on texture: 0.867/0.465/0.180/0.034, falling as it must;
- the render null (B6 against B5, each with B1): noise on dark tiles 1.025/1.028/1.031/1.077;
  amplitude on texture 0.969/1.002/1.044/1.177;
- the shipped pair reproduces: capture level B7 0.978/0.909/0.888/0.820; arm-level noise on dark tiles
  0.425/0.343/0.321/0.429.

MEASURED. So the instrument and the inputs are the pair lane's.

**Detail** (textured tiles, amplitude B over A, rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50
cycles/px; `results/measure-rb.log`):

| Pairing | Ring 1 | Ring 2 | Ring 3 | Ring 4 |
| --- | --- | --- | --- | --- |
| Primary, capture level, as shipped: B7 | 0.978 | 0.909 | 0.888 | 0.820 |
| Primary, capture level, switch on: B7-rb | 1.000 [0.987, 1.010] | **0.992** [0.982, 1.003] | **1.022** [1.000, 1.045] | 1.069 [1.045, 1.121] |
| Replicate, capture level, as shipped: B2 | 0.937 | 0.868 | 0.840 | 0.746 |
| Replicate, capture level, switch on: B2-rb | 0.986 [0.953, 1.004] | **0.959** [0.899, 1.000] | **1.017** [0.978, 1.056] | 1.140 [1.052, 1.224] |
| Arm level, A = (B1, B6), as shipped | 1.023 | 0.880 | 0.782 | 0.784 |
| Arm level, A = (B1, B6), switch on | 1.062 [1.020, 1.112] | 1.057 [1.012, 1.130] | 1.113 [1.024, 1.240] | 1.307 [1.146, 1.568] |
| The 3.2 s arm, switch on over as shipped | 1.036 | 1.165 | 1.334 | 1.588 |

- The 0.97 line passes on the primary pair in rings 2 and 3 (0.99 and 1.02, lower bounds 0.98 and
  1.00). The replicate reads 0.96 in ring 2 (bound 0.90), within the null's 4 to 5 %. MEASURED.
- The null allows about 4 % in rings 1 to 3 and nothing in ring 4 (pair.md); ring 4's 1.07 to 1.31
  is not a finding. The restoration on the 3.2 s arm is designed from its own measurement, not the 1
  s arm's, so the two arms are restored to their own targets. ARGUED.

**Noise** (dark and smooth tiles, noise power B over A):

| Pairing | Ring 1 | Ring 2 | Ring 3 | Ring 4 |
| --- | --- | --- | --- | --- |
| Arm level, A = (B1, B6), dark, as shipped | 0.425 | 0.343 | 0.321 | 0.429 |
| Arm level, A = (B1, B6), dark, switch on | 0.425 [0.414, 0.440] | 0.345 [0.335, 0.361] | 0.327 [0.320, 0.336] | 0.442 [0.433, 0.450] |
| the same, smooth, switch on | 0.451 | 0.353 | 0.326 | 0.440 |
| Primary, capture level, dark, switch on: B7-rb | 0.501 | 0.362 | 0.331 | 0.456 |
| The 3.2 s arm, switch on over as shipped, dark | 1.000 | 1.000 | 1.000 | 1.000 |

- The noise advantage stands: 0.33 to 0.36 of the 1 s arm's noise power in rings 2 and 3. The
  restoration does not open on flat tiles (its noise gate), so dark and smooth tiles keep their noise.
  On textured tiles the restored arm's noise rises with its detail, as on the 1 s arm. MEASURED.

## 5. The standing stacks with the switch on

GPU fold, `STREHL_RESTORE_REPLAN=on` plus the report hook:

| Stack | Master | Planned | Near clipping | Clear | The switch |
| --- | --- | --- | --- | --- | --- |
| product | `8a3fde3a...` (unchanged) | 40 | 7 | 33 | not triggered; restored on its own fit (G 0.464) |
| butterfly | `3b5c42fe...` (unchanged) | 200 | 147 | 53 | not triggered; restored on its own fit |
| scarab | `7b7dcaf4...` (unchanged) | 200 | 163 | 37 | not triggered; restored on another stack's stored fit, as before |

Each first plan already leaves 8 or more clear tiles, so the switch adds nothing and the restoration
runs exactly as shipped. Where the restoration already ran, nothing changed. VERIFIED (hashes).

The butterfly and the scarab each have more clear tiles than they use: their first plans stop at 200
tiles, of which 147 and 163 are refused, while 113 and 57 more clear tiles with half their cells
confident lie outside the 200 (166 and 94 clear in all; plan reports). That is a different matter
(the scarab borrows a stored fit it cannot make on its 37 tiles), not this lane's; recorded for the
next one. MEASURED.

## 6. The failing input

- **A real stack that clips its subject:** E1 arm B (`D:\StrehlCaptures\stack-1796817766087-6379`, a
  0.4 s base that clips the PLA print) rendered with `STREHL_HIGHLIGHT_FUSION=off`, so the master keeps
  the base's clipping. All 770 grid tiles hold a sample over the level, and all 770 a sample at the
  range itself. Old rule: "0 usable in-focus tiles (200 planned, 200 near clipping)", refused. New rule:
  "0 of 200 planned tiles clear of clipping; 0 of 496 spare tiles added", refused. Both masters
  `7bb33c62...`. MEASURED.
- **Planted** (test `a_short_plan_takes_only_spares_clear_of_clipping`): a stand-in for B7, 7 planned
  tiles with glints in 6, 10 spares with glints in 3. Old rule: 1 clear, refused. New rule: the 7 clear
  spares added in rank order, the 3 hot ones not, 8 clear. Then glints in every tile: both rules 0
  clear, nothing added, refused. And a plan of 195 tiles takes only 5 spares (the 200 cap). VERIFIED
  (the test passes). Had the spares skipped the clipping test, 10 would be added and the test's tile
  list would fail; DERIVED from its counts, not run as a mutation.

What the new rule cannot guard against: a subject whose in-focus part clips while a tenth of some
other tile's cells is in focus and clear. Those tiles then measure the system alone. The spares
control above says such tiles measure the same cutoff and err towards less gain. ARGUED.

## 7. Pictures for the owner

`restore-bright/pictures/`: `1-detail.png`, `2-dark.png`, `3-glints.png` and `overview.png`.

- Each side-by-side: "A" on the left is B6 (1 s, step 9, as shipped); "B" on the right is B7-rb (3.2 s,
  step 20, switch on). B6 and B7 are the primary pair, captured back to back. Native crops of 384 px,
  no resampling, a 4 px black gap, the letter in the top left corner of each side, no other text.
- One display transform for both sides of every picture: the linear master divided per channel by its
  exposure scale against B5 (`results/B7-rb.geom.json`: 3.168 / 3.173 / 3.187), times the gain, over
  0.12, clipped, gamma 1/2.2. The gain is 1 for detail and glints and 4 for the dark place (as the pair
  lane showed it).
- Places, centres in B5's grid, chosen before any switch-on render existed (`scripts/places_rb.py`,
  `results/places.json`):

| Picture | Place | Rule | A origin (y, x) | B origin (y, x) |
| --- | --- | --- | --- | --- |
| 1-detail | (1152, 6272) | the pair's `head`: the in-span tile with the most shared detail | (960, 6079) | (962, 6078) |
| 2-dark | (3968, 8576) | the pair's `dark`: a subject tile at level rank 5 % | (3777, 8383) | (3778, 8382) |
| 3-glints | (4992, 8064) | the textured tile with most B5 pixels over display white, away from the detail crop | (4801, 7871) | (4802, 7870) |

  The glints rule first chose the detail place's own tile; it was amended to exclude the detail crop
  before any switch-on render existed. Each crop is cut at its render's affine shift rounded to whole
  pixels; the sub-pixel remainders (up to 0.47 px) are in `pictures/*.json`.
- `overview.png`: B5 binned 8 by 8, the three places boxed and numbered 1, 2, 3 in that order.
- What I see (ARGUED; at native size): the two sides are hard to tell apart. A has a little more
  single-pixel grain on the dark ground and the smooth green; B's scale dots are as crisp as A's. The
  dark place is mostly defocused body: it shows noise, not detail.

## 8. Rule 51

Not timed: the machine is shared today (brief). The extra work, ARGUED from the code and the logs:

- Off: none. `plan_tiles` returns before the grid pass; `refuse_hot_tiles` reads one more switch.
- On, not triggered (the three standing stacks): one pass over the 770 grid tiles' cells (256 cells
  each), once per render, on the depth thread; nothing per frame.
- On, triggered: the clipping test on the spare tiles (up to about 700 crops of 144 by 144 by 12
  samples, once per render), and the restoration itself on 17 or 18 tiles, which is the work every 1 s
  render already does. No extra frames were read on the pair (all reference crops were captured during
  the fold). The render walls in the logs (B7 15.0 s off, B7-rb 17.6 s on; B2-rb 22.9 s) were taken
  beside other lanes' work and are not timings.
- Owed: rule 51's before and after, GPU and CPU fold, `STREHL_FOLD_TRACE=1`, on a typical stack and on
  one where the switch fires.

## 9. Checks

Environment for every cargo call: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only debug,
NASM on `PATH` (`scripts/cargo.sh`, `scripts/build.sh`). Logs: `restore-bright/results/logs/`.

| Check | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-cli --lib -- optical_restore` | 0 | 22 passed, including the three new tests ("Compiling strehl-cli") |
| `cargo test --locked -p strehl-cli --lib --bins --tests` (under the GPU lock) | 101 | lib: 604 passed, 13 failed, 29 ignored; the 13 are exactly the base line's private-corpus failures named in `integration.md` (`results/logs/failed.txt`), no other |
| the same with `--no-fail-fast` (under the GPU lock) | 101 | lib as above (604, the same 13); bins 0 tests; `tests/byte-freeze.rs` 5 passed (465 s) |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | 101 | fails on lints in files this lane did not touch (`image_out.rs`, `measured-assembly.rs`, `merge_cmd.rs`, experiment sources); none in `optical-restore.rs` |
| `cargo fmt -p strehl-cli -- --check` | 1 | diffs in nine files this lane did not touch (`results/logs/fmt-files.txt`); none in `optical-restore.rs` |
| `python scripts/check-defaults.py` | 1 | the three new switches declared; it fails on 27 undeclared switches and one dark quality switch, none of them this lane's |

The clippy, fmt and switch-audit failures are not this lane's: `git diff --stat e74f4a401` lists only
`optical-restore.rs` and `check-defaults.py` (VERIFIED). They were not fixed here (scope).

## 10. Acceptance lines (brief)

| Line | Result |
| --- | --- |
| 1. Reproduce the refusal on the 3.2 s stacks | pass (B7, B2; masters equal the pair lane's) |
| 2. Explain it with numbers | pass (section 1) |
| 3. Smallest correct change; a clipping stack still safe, old and new rule shown | pass (sections 2, 6) |
| 4. Default off; off byte-identical, three stacks, GPU and CPU fold | pass (section 3) |
| 5. Pair with the switch on, controls first, same tiles and bands; standing stacks | pass (sections 4, 5) |
| 6. Pictures: three native crops, A and B, one transform, an overview, origins recorded | pass (section 7) |
| Rule 51 timings | not run (owed) |
| Independent review | not run (owed) |

## 11. What is not proven

- **One subject.** The cause (a plan of 5 to 8 tiles) and the gain are measured on the green scarab
  only. On a matte subject the first plan may suffice at 3.2 s.
- The spares' blend transfer runs to its ceiling: on these stacks it designs a little less gain. On a
  subject with deeper relief the spares could hold more defocus, and the cutoff fit could then read
  low, which designs more gain. Not seen here (cutoffs inside the first plans' spread). UNVERIFIED
  elsewhere.
- The 1 s arm itself restores on exactly 8 tiles: one more glint and it is refused too. The switch
  would catch that case; not exercised here (no 1 s render was short).
- Whether a desktop's shared cutoff store changes any of this was not tested (fresh caches only).
- No rule 51 timings; no independent review.

## R. Round 2: the evidence gate (after review)

Root's ruling on the review's D1 to D3: under the switch, replace "at least 8 tiles" by a gate on
confident mass, whatever made the plan short; set its threshold from a thinning control before looking at
the pair; say what a spare tile is worth; correct the record; re-run. Evidence in
[restore-bright/round2/](restore-bright/round2/): `results/order.txt` (what was done when),
`results/renders.txt` (every render's master, exit, arms, build), `results/logs/*-lines.txt`.

### R1. The rule

Code (`optical-restore.rs`; switches in `scripts/check-defaults.py`):

- `Tile` keeps its share of confident cells (`share`); `clear_mass` sums the shares of the tiles clear of
  clipping. The shipped least plan, eight tiles at one half, carries 4.0.
- `STREHL_RESTORE_REPLAN=on`: `refuse_hot_tiles` widens the plan when the first plan's clear mass is
  under `MIN_MASS` (it was: fewer than 8 clear tiles), and `restore` refuses when the usable tiles' mass
  is under it (it was: fewer than 8 tiles), with the line "confident mass M in N usable in-focus tiles
  ...; at least 12.00 is needed". When it runs it logs the mass and the green blend ratio before its fit.
- `off`: unchanged. The 8-tile gate and the plan are as shipped.
- New: `STREHL_RESTORE_MIN_MASS` (experiment knob, default 12.0) and `STREHL_RESTORE_THIN` (experiment
  hook, the control below; no pixel change).
- So D1 is now stated behaviour: any plan short of mass 12, clipped or not, is widened and then measured
  or refused by its mass.

### R2. The threshold, from a thinning control (the order is in `results/order.txt`)

1. 12:35. Code with a placeholder threshold (4.0); build v4 (`51cb9c44...`); the criterion
   (`scripts/thin_curve.py`) written before any result was read.
2. 12:38 to 12:40. The control renders: the butterfly (`D:\StrehlCaptures\stack-1796648455445-2293`,
   53 usable tiles, mass 52.97) and the product stack (`C:\strehl-scratch\frontier\caps\
   stack-1796903300319-8919`, 33 tiles, mass 27.91), each with `STREHL_RESTORE_THIN`. Masters unchanged
   (`3b5c42fe...`, `8a3fde3a...`): the hook changes no pixel. VERIFIED.
3. 12:41. Curve read; threshold fixed at 12.0 and recorded.
4. 12:43 on. Build v5 (`b60d6b11...`) with 12.0; only then the pair, B6 short, B5 and the rest.

The control (`thin_experiment`): the restoration's own green estimate (cutoff as `choose_cutoffs` takes
it, blend transfer, target, designed gain and restored MTF at 0.3 cycles/px) from the full tile set, then
from 40 random subsets at each of a ladder of masses, each subset with its own 40-resample bootstrap over
its tiles. The quantity: the designed green gain at 0.3 cycles/px, what the picture receives. A level
passes when every subset's fit stands and the median of |subset - full| / (subset's own bootstrap SD) is at
most 1. The threshold is the lowest level from which every level passes.

| Mass | Butterfly: tiles, rms departure, own SD, median z [95 %] | Product: tiles, rms departure, own SD, median z [95 %] |
| --- | --- | --- |
| 2 | 2, 0.090, 0.016, 1.20 [0.67, 1.42] | 3, 0.278, 0.159, 0.78 [0.63, 1.62] |
| 4 | 5, 0.121, 0.014, 1.29 [0.73, 1.50] | 5, 0.245, 0.160, 1.01 [0.69, 1.27] |
| 6 | 7, 0.139, 0.013, 1.23 [0.84, 1.43] | 8, 0.204, 0.133, 1.04 [0.79, 1.52] |
| 8 | 9, 0.118, 0.014, 0.96 [0.75, 1.30] | 10, 0.209, 0.143, 1.03 [0.83, 1.39] |
| 10 | 11, 0.055, 0.015, 0.95 [0.74, 1.46] | 12, 0.176, 0.135, 1.02 [0.61, 1.47] |
| 12 | 13, 0.044, 0.013, 0.81 [0.60, 1.24] | 15, 0.128, 0.143, **0.61** [0.33, 0.92] |
| 16 | 17, 0.033, 0.015, 0.60 [0.38, 1.01] | 19, 0.101, 0.136, 0.58 [0.31, 0.86] |
| 20 | 21, 0.031, 0.015, 0.39 [0.29, 0.61] | 24, 0.100, 0.133, 0.51 [0.38, 0.77] |

Full estimate: butterfly gain 1.288 (bootstrap SD 0.020), product 1.877 (0.134). Thresholds by the rule:
butterfly 8, product 12; **12.0 taken** (the larger). MEASURED (`results/thin-curve.log`,
`results/medz-ci.log`). What the curve says and does not:

- Below about 10 the thinned estimate is off by more than it believes (median z 1.0 to 1.3), and its rms
  departure is 3 to 9 times its own SD on the butterfly: a few subsets land far off. From 12 up the
  product stack's interval lies wholly under 1.
- The threshold is not sharp: from 2 to 10 the intervals straddle 1 on both stacks. A third rich stack
  could move it by a few units. The subsets of a rich stack also share tiles with its full set, which
  shrinks the departures at the higher levels, so if anything 12 is low. ARGUED.
- The control thins full-plan tiles. Spare tiles are worse per unit of mass (R3), so the threshold is not
  conservative for them.

### R3. What a spare tile is worth (D3)

Same capture, B6: its first plan (8 tiles, mass 4.79) against its spares alone (24 tiles, mass 6.56),
from `STREHL_RESTORE_THIN` records (`scripts/blend_raw.py`, `results/blend-raw.log`):

| B6 | Tiles, mass | Green blend before its fit at 0.2 / 0.3 / 0.4 (pooled; per-tile median at 0.3, IQR) | After fit at 0.3 | Designed gain at 0.3 (bootstrap SD) |
| --- | --- | --- | --- | --- |
| first plan | 8, 4.79 | 1.15 / 1.12 / 1.61; 1.24 (1.10-1.50) | 1.10 | 1.69 (0.20) |
| spares alone | 24, 6.56 | 1.30 / 1.52 / 1.60; 1.77 (1.45-2.00) | 1.15 (ceiling) | 1.39 (0.10) |
| butterfly, for reference | 53, 52.97 | 0.98 / 0.96 / 0.96; 0.98 (0.93-1.01) | 0.96 | 1.29 (0.02) |

- **A spare tile's estimate is biased, not just noisier.** On B6 the spares design 18 % less gain at 0.3
  cycles/px than the first plan (1.39 against 1.69, 1.5 of the first plan's SDs). In the output the
  reviewer measured the same direction and size: spares only over first plan 0.951 / 0.911 / 0.868 /
  0.836 on B6, and 0.972 / 1.000 / 1.045 / 1.006 on B5. MEASURED.
- **The ceiling hides a larger wanted transfer.** The spares' blend ratio before the fit is 1.5 at 0.3
  cycles/px (per tile 1.45 to 2.0); the fit clips it to 1.15. A blend of frames cannot gain amplitude, so
  a ratio over 1 says the two reference frames do not stand for the merge there: most of a spare tile is
  in focus on other frames. Without the ceiling the model would read an even sharper merge and design
  even less gain. So for the picture, the ceiling makes a spare-measured restoration weaker than a
  full-plan one, and lifting it would make it weaker still; neither is the system's response. MEASURED
  (ratios); ARGUED (reading).
- The premise fails a little on full tiles too on this subject (B6 first plan 1.12 to 1.24; the product
  stack 1.36), and holds on the butterfly (0.96). On the scarab subjects the restoration measures a blend
  transfer it cannot have. A guard that treats a ceiling-bound blend as a failed fit is not built. ARGUED.

### R4. The cases, re-run with the final rule (build v5)

| Case | Master | Under `STREHL_RESTORE_REPLAN=on` |
| --- | --- | --- |
| Off, product stack, GPU fold | `8a3fde3a...` | (off) byte-identical. VERIFIED |
| Off, product stack, CPU fold | `8a3fde3a...` | (off) byte-identical. VERIFIED |
| Off, the pair's B5 / B6 / B1 | `5b975253...` / `4fda7045...` / `90d97929...` | (off) as the pair lane's. VERIFIED |
| B7, 3.2 s | `03505c09...` (as shipped) | 1 of 7 planned clear, mass 0.55; 17 spares added, mass 4.53: refused |
| B2, 3.2 s | `112e0328...` (as shipped) | mass 0.56, then 4.50: refused |
| B5 / B6 / B1, 1 s | `9dac7caa...` / `e0ef35ba...` / `cf7a467e...` | first plan 4.72 / 4.79 / 4.78; with spares 11.09 / 11.35 / 11.31: refused |
| B6 at 14 planes (`--limit 14`) | `279a0c5a...` | no planned tile; 8 spares, mass 1.21: refused (was restored in round 1) |
| B6 at 16 planes | `83e76e91...` | 13 spares, mass 2.42: refused (was restored in round 1) |
| E1 arm B, fusion off (clipped everywhere) | `7bb33c62...` | 0 of 200 clear, 0 of 496 spares: mass 0, refused |
| product stack | `8a3fde3a...` (unchanged) | first plan mass 27.91: restored as shipped |
| butterfly | `3b5c42fe...` (unchanged) | 52.97: restored as shipped |
| scarab | `7b7dcaf4...` (unchanged) | 34.15: restored as shipped (on its stored fit, as before) |

Every render exit 0, every capture folder's listing unchanged (`results/renders.txt`). MEASURED. The
"0 of 0 ... mass -0.00" in some lines is a cosmetic sign of an empty sum.

**B5 with `STREHL_PIXEL_SHIFT_OFFSETS=windows-first`** (lane gate-windows): rendered with that lane's own
build (`925a1d3ce` dirty, `strehl.exe` `f7ad3aba...`, which carries this lane's round-1 plan report):
7 planned tiles, all clear, mass 4.28; with the spares at a tenth or more, 11.22
(`results/B5-win-gw-plan-report.json`). As shipped it is refused (7 of 8). Under this rule it is refused
too (11.22 under 12): the rule does not rescue it, and neither the 1 s stacks it is compared with.
DERIVED from the masses (this lane's build cannot render that switch).

### R5. The pair under the rule

Same tiles, rings and scripts as `pair.md` (`scripts/measure_rb2.py`; `results/measure-rb2.log`). Controls
first, equal to the pair lane's: noise plant 1.120 / 1.272 / 1.500 / 2.046 against 1.120 / 1.270 / 1.500 /
2.053; blur plant 0.867 / 0.465 / 0.180 / 0.034; the render null (B6 over B5 with B1) dark noise 1.025 /
1.028 / 1.031 / 1.077. The null with both under the rule (B6-rb over B5-rb with B1-rb): dark noise 1.026 /
1.029 / 1.023 / 1.047, textured amplitude 0.962 / 0.972 / 0.963 / 0.952. MEASURED.

| Detail, textured tiles, amplitude B over A | Ring 1 | Ring 2 | Ring 3 | Ring 4 |
| --- | --- | --- | --- | --- |
| A as shipped, B under the rule (= B as shipped): capture level B7 | 0.978 | 0.909 | 0.888 | 0.820 |
| the same, replicate B2 | 0.937 | 0.868 | 0.840 | 0.746 |
| Both under the rule, capture level B7-rb against (B5-rb, B6-rb) | 1.013 [1.009, 1.018] | 1.016 [1.012, 1.025] | 1.028 [1.019, 1.064] | 1.026 [0.984, 1.054] |
| the same, replicate B2-rb | 0.996 [0.964, 1.018] | 0.956 [0.889, 0.997] | 0.970 [0.899, 1.004] | 0.949 [0.879, 0.986] |
| Both under the rule, arm level, A = (B1-rb, B6-rb) | 1.089 | 1.093 | 1.130 | 1.277 |

Noise power on dark tiles, both under the rule, arm level: 0.425 / 0.345 / 0.327 / 0.441; capture level
B7-rb 0.500 / 0.362 / 0.331 / 0.457. MEASURED.

- With one rule on both arms, neither is restored on this subject, and the 3.2 s arm is level with the 1 s
  arm in detail (primary 1.02 / 1.03, replicate 0.96 / 0.97, within the null's 4 %) at a third of its
  noise power. This is the pair lane's restoration-off result again, now as what the rule does.
- Under a mixed state (A restored as shipped, B under the rule) the 3.2 s arm is 0.91 / 0.89, as shipped.
- The pictures of section 7 show round 1's rule (B7-rb restored on mass 4.53); no new pictures were made.
  Under the final rule B is the shipped B7 bytes.

### R6. Checks (round 2)

- `cargo test --locked -p strehl-cli --lib -- optical_restore`: exit 0, 23 passed (the new
  `the_confident_mass_counts_clear_tiles_by_share` among them), "Compiling strehl-cli"
  (`results/test-unit3.log`).
- `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings`: exit 101 as before, on
  other files; none in `optical-restore.rs`. `cargo fmt -p strehl-cli -- --check`: no diff in
  `optical-restore.rs` (the file was formatted with rustfmt after the v5 build; whitespace only).
- `cargo check --locked -p strehl-cli --all-targets`: the lib and tests compile; the example
  `native-cfa-develop` fails as before (`image_out::Tone` has no `body`), not this lane's.
- Rule 51 timings: not run (owed). The hook costs nothing unset. The gate adds one sum over the tiles.

### R7. What round 2 does not settle

- One rich-stack control on two subjects; the threshold's interval spans roughly 8 to 12 and a third
  stack could move it. The thinning used full-plan tiles; spare tiles are biased (R3), so mass from spares
  is worth less than the same mass from full tiles, and the gate does not weigh that.
- Under this rule the scarab subjects of the pair are not restored at all, at 1 s or 3.2 s: if the
  owner wants restoration there, the measurement itself (plan, premise, ceiling) needs work, not the gate.
- The reviewer's minors: a spares-based fit is still written to the cutoff store (under the final rule no
  spares-based fit happened on any stack here); the dump hook still skips widening.

## Labels

| Claim | Label |
| --- | --- |
| The refusal reproduced; masters equal the pair lane's | VERIFIED |
| 5 to 8 planned tiles per render; 4 to 6 near clipping at 3.2 s; none at 1 s | MEASURED |
| The refused tiles are body glints and the edge's specular ridge, in the green planes | MEASURED (counts) / ARGUED (classes) |
| The test does what it was written to do | VERIFIED (code) / ARGUED (intent) |
| Spares at 0.10 and 0.25 fit the first plan's cutoff (round 1); in the output they differ by up to 13 % and design less gain (round 2) | MEASURED |
| Round 1 rule, pair: detail 0.99 / 1.02 (primary), 0.96 / 1.02 (replicate); superseded | MEASURED |
| Off byte-identical, standing stacks, both folds | VERIFIED |
| Standing stacks unchanged with the switch on | VERIFIED |
| The clipping stack refused under both rules | MEASURED |
| Extra work when on | ARGUED; timing owed |
| Threshold 12.0 from the thinning control (butterfly 8, product 12), fixed before the pair was looked at | MEASURED (curve) / VERIFIED (order, `order.txt`) |
| Under the final rule nothing of the pair is restored; B6 short stacks and the clipped stack refused | MEASURED |
| Both arms under the rule: detail 1.02 / 1.03 (primary), 0.96 / 0.97 (replicate); noise 0.33 to 0.36 | MEASURED |
| Off byte-identical with the final build, product stack, GPU and CPU fold | VERIFIED |
| A spare tile's estimate is biased toward less gain; the 1.15 ceiling hides a ratio of about 1.5 | MEASURED / ARGUED (reading) |
| B5 with windows-first refused under the rule (mass 11.22) | DERIVED |
