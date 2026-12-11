# Lane restore-bright: restoration refused on a well-exposed stack

Worktree `C:\strehl-scratch\impl\wt\restore-bright`, branch `impl/restore-bright`, from e74f4a401. Brief:
`briefs/restore-bright.md` (on main). Scripts, logs, plan reports and pictures are in
[restore-bright/](restore-bright/). Not independently reviewed.

## The answer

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
- Verdict: 0.10 measures what 0.25 measures, and both measure what the first plan measures to within
  its own spread, except the blend transfer, which errs towards less sharpening. 0.10 is the default
  of the knob. The pair's detail was not looked at before this choice.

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

## Labels

| Claim | Label |
| --- | --- |
| The refusal reproduced; masters equal the pair lane's | VERIFIED |
| 5 to 8 planned tiles per render; 4 to 6 near clipping at 3.2 s; none at 1 s | MEASURED |
| The refused tiles are body glints and the edge's specular ridge, in the green planes | MEASURED (counts) / ARGUED (classes) |
| The test does what it was written to do | VERIFIED (code) / ARGUED (intent) |
| Spares at 0.10 and 0.25 measure the first plan's system, blend transfer aside | MEASURED |
| Pair with the switch on: detail 0.99 / 1.02 (primary), 0.96 / 1.02 (replicate), noise unchanged | MEASURED |
| Off byte-identical, standing stacks, both folds | VERIFIED |
| Standing stacks unchanged with the switch on | VERIFIED |
| The clipping stack refused under both rules | MEASURED |
| Extra work when on | ARGUED; timing owed |
