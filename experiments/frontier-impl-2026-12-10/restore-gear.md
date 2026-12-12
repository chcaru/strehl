# Lane restore-gear: the restoration without a cliff (R1)

Worktree `C:\strehl-scratch\impl\wt\restore-gear`, branch `impl/restore-gear`, from 3ef3d7d31 (the head of
lane gate-windows, round 5). Brief: `briefs/restore-gear.md`. Scripts and evidence:
[restore-gear/](restore-gear/).

Part 1 (sections 1 to 3) stopped on a disagreement between the specification and the brief. The root
ruled option (c): a measurement round, section R below. Requirement 3 of the brief is withdrawn until
that round says what a store must hold. Nothing in this lane is a product switch.

## The answer to Part 1

- **The store was not empty in a way that mattered, and the product would not have used it.** The
  eight-tile test is an `ensure!` in `restore` that fails before `choose_cutoffs` is ever called, so
  the stored fits are consulted only when a stack has at least eight usable tiles and its own fit
  then fails (ran to its ceiling, or green's own fit did). A stack short of tiles is written
  unrestored whatever the store holds. VERIFIED in code; MEASURED by renders that read a store holding
  two fits of the same gear, the same f-number and the same focus position: B5 and B6 under
  windows-first and the 3.2 s stacks B7 and B2 came out not restored, with the round's masters byte
  for byte.
- **A stored cutoff would not have removed the cliff either.** On the green scarab the cutoff is
  already held by the store in both arms (the same seed, green 0.768), and the target still moves
  from 0.70 to 0.53 px when the tile choice changes, because the blend transfer measured on the tiles
  moves from 0.50 to 1.09. MEASURED.
- **Two stacks of one gear disagree by 19 %.** B5 and B6, captured back to back at f/8 and the same
  focus position, store green cutoffs of 0.572 and 0.480 from their own 8 tiles; their designed green
  noise rise is x1.66 and x4.10. MEASURED.

## 1. Every way a stack ends, from the code

File and line are at 3ef3d7d31. `optical-restore.rs` is
`crates/strehl-cli/src/merge_cmd/optical-restore.rs`; `optical-cutoffs.rs` is beside it. VERIFIED by
reading.

### Before the restoration runs: "not restored"

- **Not switched on** (`activate_if_requested`, `optical-restore.rs:1175`). By default only for a
  four-shot stack with colour carry, `--demosaic`, no region repair, no `STREHL_RESTORE`, no temporal
  energy (`:1186-1206`). Otherwise "off for this render", and nothing else below applies.
- **Depth measurement failed** (`merge_cmd.rs:11100-11143`, `depth-guide.rs:1299`, `:1333`): defaulted,
  the restoration is abandoned with the reason.
- **A half-stack folded no frames** (`merge_cmd.rs:11777-11787`): abandoned.

### The plan (which tiles may measure)

- **The tile test** (`plan_tiles`, `optical-restore.rs:1261`). A cell is confident when the finest
  band's focus fit has contrast at least 5 (`depth-guide.rs:671`). A 128 px tile is planned when at
  least half its 256 cells are confident (`:1290`) and the two folded frames nearest its median focus
  lie within 2 and 3 frames of it (`:1311`). The 200 most confident are kept (`MAX_TILES`, `:311`,
  `:1327`).
- Under windows-first the energies are member 1's (`depth-guide.rs:1324`, `finish_member`), so the
  test reads one shot's green luma, a few cells lower than the fold's (round 5).

### The near-clip test

- Today's path (`refuse_hot_tiles_in`, `:1687-1703`): a planned tile is refused when any sample of the
  final merged planes in its 128 px core plus a 4 px margin exceeds 0.8 (`CLIP_FRACTION`, `:163`) of
  the tile's level. The level is the base exposure's range unless highlight groups were fused; under
  `step` (the default, `clip_level`, `:280-297`) it rises to the next exposure's ceiling only while
  fewer than 8 tiles are clear at the lower one (the eight-tile number reaches here too).
- Windows-first (`:1669-1685`, `member_hot`, `:1141`): refused when member 1 of either reference frame
  exceeds 0.8 of the base's range in the tile's crop.
- In `restore` the refused tiles are counted `hot`; tiles without both reference crops `no_ref`
  (`:2191-2234`).

### The eight-tile limit: "not restored"

- `ensure!(used >= MIN_TILES, ...)` at `:2289-2294`, `MIN_TILES = 8` (`:312`), after the tile spectra
  are summed and **before** any cutoff is fitted or looked up. The message: "N usable in-focus tiles
  (P planned, X missing a reference frame, H near clipping); at least 8 are needed to measure the
  system".
- Defaulted, the error is caught in `merge_cmd.rs:14028-14034` ("NOT APPLIED -- on by default, but
  ...; writing the unrestored image"). Asked for (`STREHL_OPTICAL_RESTORE=on`), it fails the render.

### The cutoff (only reached with 8 or more usable tiles): `choose_cutoffs`, `:2853`

In order:

1. **Given** by `STREHL_OPTICAL_RESTORE_CUTOFF` (`:2869`): used, not stored.
2. **Restored on its own fit**: the joint fit's green below `JOINT_CEILING` 0.88 (`:131`) with relative
   residual at most `JOINT_RESIDUAL_LIMIT` 0.05 (`:142`) (`:2878`). It is **written to the store**
   (`store_fit`, `:2946`; `cutoffs::record`, `optical-cutoffs.rs:133`), replacing any earlier record of
   the same capture and model.
3. **Restored on green's own fit**: the joint fit below the ceiling but over the residual limit, and
   green's own fit below the ceiling (`:2894`). Not stored.
4. **Restored on a stored fit** (`stand_in`, `:2988`): the joint fit ran to its ceiling, or green's own
   fit did. The store is read (`cutoffs::load`), the four built-in seeds are added behind it
   (`candidates`, `optical-cutoffs.rs:193`; all f/5.6), fits over the residual limit are dropped
   (`:3005`), and `cutoffs::nearest` (`optical-cutoffs.rs:209`) takes the same camera, `LensType3`
   (which names the converter), f-number within 0.05 and system model (`Gear::matches`, `:67`), never
   the stack's own capture, within **16 000 focus units** (`MAX_FOCUS_DISTANCE`, `:38`) of the
   manifest's median planned focus, the nearest, the newest on a tie.
5. **Not restored**: no stored fit stands in (`:2934`): defaulted, written unrestored.

Only the cutoff comes from the store. The blend transfer (`core::blend_transfer`), the object and noise
spectra and so the target are always the stack's own tiles' (`:2362-2395`).

### The noise gate

`STREHL_RESTORE_NOISE_GATE` (default on, `:383`; applied at `:2492-2588`) weights each sample's
increment after the kernel is designed. It never decides restored or not. It reads the injected noise
model (`set_noise`, `:1030`), which lane matched-fusion found about twice too high on lifted planes;
that touches how much of the designed lift reaches the picture, not the decision. Left as the brief
says.

### Where the store lives

`store_path()` (`optical-cutoffs.rs:105`) is `cache_root()/optical-cutoffs.json`; `cache_root()`
(`align_cmd.rs:2410`) is `STREHL_CACHE_DIR`, else `%LOCALAPPDATA%\strehl\warpmaps`. The desktop sets
`STREHL_CACHE_DIR` to that same default (`strehl-ui/src/jobs.rs:707-726`), and so do the capture
follower (`capture-follow.rs:811`) and the capture tools (`capture-tools.rs:88`). So in the product one
store is shared by every render of the CLI and the desktop. Not opened in this lane (the owner's
data).

**How this lane isolates it.** Every render gets a fresh `STREHL_CACHE_DIR` under
`C:\strehl-scratch\impl\restore-gear\out\<tag>\cache` (the warp map, the group journal and the store
land there, so each arm solves its own map). Where a run must read a given store, the script copies a
prepared file into that fresh cache first (`STORE_IN`), and copies what the render left out again
(`store-after.json`). The cache is deleted after. The capture folders' listings (names, sizes,
modification times) are compared before and after every render: all unchanged.

## 2. Why these came out "not restored": the runs

Build: `cargo build --release --locked -p strehl-cli --bin strehl` in the worktree
(`restore-gear/scripts/cargo.sh`; `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only), exit 0,
"Compiling strehl-cli" seen (`results/part1/build-base.log`). `strehl 0.1.0-alpha.6 (3ef3d7d317b0)`,
`strehl.exe` SHA-256 `5585c8f260ec9801...`. Renders: `restore-gear/scripts/part1.sh` through
`scripts/render.py` (gate-windows' renderer: the desktop's defaults, GPU fold, below-normal priority,
the GPU lock, plus `STORE_IN`). `Wow.exe` was not running for any of them. Lines:
`results/part1/lines.txt` (`scripts/lines.py`); hashes: `results/part1/renders.txt`.

Order: today's B5 and B6 first, each writing its own fit into a chained scratch store; then the
windows-first and 3.2 s renders, each reading that store of two fits.

| Render | Store read | Usable tiles (planned, near clipping) | Outcome | Master (= earlier lane's) |
| --- | --- | --- | --- | --- |
| B5 today | seeds only | 8 (8, 0) | own fit, green 0.572, residual 0.024, stored | `5b975253` (pair) |
| B6 today | B5's fit | 8 (8, 0) | own fit, green 0.480, residual 0.018, stored | `4fda7045` (pair) |
| B5 windows-first | B5 + B6 | 7 (7, 0) | **not restored**: "at least 8 are needed" | `ddec7534` (round 5) |
| B6 windows-first | B5 + B6 | 7 (7, 0) | **not restored** | `bb75ee66` (round 5) |
| B7 3.2 s today | B5 + B6 | 1 (7, 6) | **not restored** | `03505c09` (pair) |
| B7 3.2 s windows-first | B5 + B6 | 2 (7, 5) | **not restored** | `65991461` (round 5) |
| B2 3.2 s today | B5 + B6 | 1 (5, 4) | **not restored** | `112e0328` (pair) |

- The two stored fits are of the same gear as all five later stacks: ILCE-7CR, `LensType3` 33094,
  f/8.0, model `diffraction`, focus 56 360 (`results/part1/store-after-b5-b6.json`). B7 and B2 have the
  same key; exposure is not in it. For B5 the candidate is B6's fit and for B6 it is B5's (a stack
  never takes its own). So `nearest` would have returned a fit at distance 0 in every row. VERIFIED
  (store file and `Gear::matches`).
- Every one of those renders wrote the same master as before with the store present, and left the
  store unchanged. So the fresh caches of earlier lanes hid nothing: with the product's shared store
  filled by earlier renders of the same gear, the outcome is the same. MEASURED.
- The cause is the order in `restore`: the eight-tile `ensure!` (`:2289`) precedes `choose_cutoffs`
  (`:2348`). The reviewer of gate-windows' round 5 said it: the store "is consulted only when a fit
  fails, not when tiles are short". VERIFIED.

### What a stored cutoff alone would and would not fix (the green scarab)

`D:\StrehlCaptures\stack-1796268703331-23913` (f/5.6, focus 20 108), seeds only, today and windows-first:

| | Usable tiles | Cutoff used, green | Green blend transfer at 0.2 / 0.3 / 0.4 | Green system MTF at 0.2 | Target | Designed G rise | Master |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Today | 37 of 200 | 0.768 STORED (seed of `stack-1795371396674-6430`, focus 16 120) | 0.50 / 0.50 / 0.50 | 0.32 | 0.70 px | x2.06, over budget | `7b7dcaf4` |
| Windows-first | 21 of 200 | 0.768 STORED, the same seed | 1.09 / 1.09 / 1.09 | 0.68 | **0.53 px** | x1.65 | `964ea7c6` |

- The cutoff is identical in both arms, held by the store, and the stack's own fit runs to its ceiling
  in both (green 0.816 and 0.900). The target moves by 24 % with the tile choice all the same. What
  moved is the blend transfer, which the restoration always measures on the stack's own tiles. On the
  21-tile arm it reads 1.09 flat, the regime lane restore-bright (R3) showed to mean that the two
  reference frames do not stand for the merge on those tiles. MEASURED (numbers); ARGUED (reading).
- So a stored cutoff, however good, does not meet requirement 1 ("must not move its target by tens of
  per cent") on the stack that showed the fragility. DERIVED.

### B5 against B6: what "the gear's value" is today

- One gear, one focus position, captured four minutes apart: green 0.572 against 0.480 (a 19 % spread);
  red 0.510 / 0.428; designed green noise rise x1.66 (within the Safe budget) against x4.10 (over it,
  the widest target forced). Their blend transfers differ less (1.08 against 1.10 at 0.2). MEASURED.
- Each is an 8-tile fit. The thinning control of restore-bright (R2) put the stable evidence at a mass
  of about 12; these carry about 4.7. A per-gear store filled from such fits would carry that spread.
  ARGUED.

## 3. The disagreement that stops this round

Part 2 says: build R1 as the specification has it, and stop where the specification and the
requirements disagree. They disagree on the item's core, so nothing was built.

1. **Where a stored value comes from.** The specification (restoration.md, R1 steps 3 and 4, and step
   11's third point) stores a lens-state row `r = N_eff / N` per lens and focus position, measured
   from a through-focus sweep with two model-free estimators agreeing within 10 %, and says that on
   the evidence "a row comes from a flat target (the ladder of R2), not from an ordinary stack". The
   brief (requirement 3) asks that the store fill from the user's own stacks, with no by-hand step.
2. **Away from a stored row.** Specification step 5: off the table nothing changes, `choose_cutoffs`
   runs exactly as today and the bytes are today's, so B5 and B6 under windows-first stay not
   restored (no row exists near 56 360). The brief asks that a short stack of a known gear be
   restored on its gear's fit.
3. **Weighting.** The specification makes the per-stack fit a logged check with a 10 % warning. The
   brief (requirement 2) asks that a stack's own evidence refine the gear's value in proportion to its
   weight.
4. **Requirement 1 is not reachable through the cutoff alone.** Section 2: on the scarab the target
   moved 0.70 to 0.53 px with the cutoff fixed by the store; the moving part is the blend transfer,
   which R1 does not touch and no item of the specification stores per gear. The eight-tile limit
   also guards the blend transfer and the spectra, not only the cutoff, so lifting it for a stored
   cutoff lets a thinner blend transfer through.
5. **The model of the gear.** The specification keys the row by lens and focus position, with the
   aperture entering through N (an f/7.1 stack needs no new row); the brief lists aperture and
   four-shot mode as part of the gear. Compatible in principle, but the store's key and what it holds
   differ (r against a fitted green cutoff).
6. **It must not ship alone.** The specification says R1 alone makes the picture worse (lower cutoffs
   under today's target double the noise) and is accepted only with R3. The brief keeps it behind a
   default-off switch, so this is not a conflict for this round, but it bounds what the end-to-end
   evidence of Part 3 could show.

What would let the lane go on (the root's choice, not made here):

- (a) build the brief's version as a separate item (a per-gear store filled from users' stacks, a
  stored fit used when tiles are short, the stack's evidence weighted in), and also store or bound the
  blend transfer per gear, since without that requirement 1 fails on the scarab; or
- (b) build R1 as specified (lens-state rows, rig-fed), which leaves B5, B6 and the 3.2 s stacks
  exactly as today until a ladder row exists near 56 360; or
- (c) first a measurement round: how much of the scarab's and B5/B6's spread is cutoff and how much
  blend transfer, by rendering with the cutoff given (`STREHL_OPTICAL_RESTORE_CUTOFF`) and the blend
  transfer pinned, before choosing what a per-gear store must hold.

## Labels

| Claim | Label |
| --- | --- |
| The eight-tile `ensure!` precedes `choose_cutoffs`; the store is read only when a fit fails | VERIFIED (code) |
| B5, B6 windows-first and B7, B2 not restored with a same-gear store of two fits; masters unchanged | MEASURED |
| The product's store is one shared file in the default cache; the tests' caches hid nothing | VERIFIED (code) / MEASURED (runs) |
| Scarab: cutoff fixed by the store in both arms, target 0.70 against 0.53 px, blend transfer 0.50 against 1.09 | MEASURED |
| A stored cutoff alone cannot meet requirement 1 on the scarab | DERIVED |
| B5 and B6 of one gear fit 0.572 and 0.480 | MEASURED |
| A store filled from 8-tile fits carries their spread | ARGUED |
| The specification and the brief disagree on source, fallback and weighting | VERIFIED (reading) |

## R. Round 2: what a store would have to hold (measurement only)

The root's ruling on Part 1: option (c). Six items; the experiment switches below are not product switches.
Evidence: [restore-gear/results/round2/](restore-gear/results/round2/), pictures in
[restore-gear/pictures/](restore-gear/pictures/).

### The answer in short

- **The cutoff is a property of the gear and the focus position, measured noisily.** Six stacks near focus
  59 800 agree within 2.7 % (left-out error 0.4 to 2.4 %). Nine stacks near 56 360 agree within about 7 %,
  except B5's 8-tile fit (18 % high). With 8 tiles the cutoff's spread is about 3 %. MEASURED.
- **The blend transfer is not a property of the gear.** On tiles that span less than about 120 focus
  units of depth, the merge-to-reference ratio reads 1.02 to 1.04 whatever the stack. On deeper tiles it
  reads 1.3 to 1.7, because two single frames cannot stand for a merge that is sharp over the whole
  depth. The engine sums tiles by power, so one bright tile can set it: on the scarab one tile holds half
  the reference power, reads 0.31 and sets the stack's 0.50. MEASURED.
- **Pinned to the gear's values (cutoff from other stacks, blend transfer about 1.08), B5 and B6 under
  windows-first restore in one render with more detail than round 3 at about round 3's noise.** B7 and B2
  (3.2 s) restore on 1 or 2 tiles. Flat tiles and the ground do not move. A wrong pin costs a lot in one
  direction: a cutoff 15 % low or a blend transfer halved over-restores (detail x2 at 0.25-0.35 cycles/px,
  a darker glint halo); a doubled blend transfer switches the restoration off. MEASURED.

### What was built for the round (experiment hooks; off byte-identical)

Commit (code): 974ab3c59. Files: `crates/strehl-cli/src/merge_cmd/restore-gear-probe.rs` (new),
`optical-restore.rs` (hooks), `scripts/check-defaults.py` (three declarations),
`crates/strehl-core/examples/restore-gear-probe.rs` (the offline tool).

| Switch | Values | Default | What it does |
| --- | --- | --- | --- |
| `STREHL_RESTORE_GEAR_PROBE` | a path | unset | Writes each usable tile's radial spectra (halves and reference, R, G, B), its share of confident cells and its cells' focus spread, the capture's gear, and the design. Changes no pixel. Written before the tile limit, so short stacks record too. |
| `STREHL_RESTORE_MIN_TILES` | 1 to 8 | 8 | `restore`'s least number of usable tiles. The near-clip `step` search keeps 8. |
| `STREHL_RESTORE_BLEND_PIN` | `r,g,b` or a JSON path | unset | Replaces the measured blend transfer, unclipped. |

The offline tool (`restore-gear-probe.exe`) re-makes the restoration's design on any subset of a probe's
tiles with strehl-core's own functions (`fit_cutoff`, `fit_cutoff_joint`, `blend_transfer`,
`ChannelModel`, `choose_sigma`, `gain_at`). A subset's spectra are the mean of its tiles' records, which is
what `SpectrumSum::radial` gives for their sum. Copied, not called: the cutoff choice without the store,
the halved noise, the Safe budget 1.7, gain cap 8. **Control:** on the full tile set of the product stack
it gives the engine's design to 1e-13 (cutoff 0.464, sigma 0.70, designed rise 4.841366519893…, blend
1.0679). VERIFIED (`results/round2/own.jsonl`, `engine` rows).

**Off is today.** Build `strehl 0.1.0-alpha.6 (dd904744a261-dirty)` = the hooks before formatting, release,
exit 0, "Compiling strehl-cli" (`results/round2/probe-renders.txt` for every hash): product `8a3fde3a` GPU
and CPU fold, butterfly `3b5c42fe`, scarab `7b7dcaf4`, round 5's B5 windows-first `ddec7534`. Every one
of the 35 probe renders writes the master of the same arm without the probe (product, butterfly, ladder
`cb15f642`, scarab `7b7dcaf4` / `964ea7c6`, B1 to B7, g `327e359d` / `433ac528`, product windows-first
`dbbd6f27`, butterfly `128a5203` and ladder `19c3ea3d` windows-first, as round 5). VERIFIED. The final
build after formatting was checked again on the product stack (section "Checks").

Unit tests: `cargo test --locked -p strehl-cli --lib -- optical_restore`, exit 0, 23 passed, three new
(`the_tile_limit_knob_takes_one_to_eight_only`, `a_blend_pin_reads_constants_or_a_file`,
`the_meta_takes_percentiles_of_the_sorted_depths`).

Renders: `restore-gear/scripts/render.py` (gate-windows' renderer: the desktop's defaults, a fresh
`STREHL_CACHE_DIR` per render so the warp map, journal and store are the render's own, below-normal
priority, the GPU lock, the quiet flag honoured, a `Wow.exe` check). `Wow.exe` was not running for any
render of the round. Every capture folder's listing was unchanged after every render. No timings.

### R1. Estimator noise against tile count (the null)

`scripts/analyse.py thin` and `split` (40 draws per size, seed 20261211), `scripts/item1.py`
(`results/round2/item1.txt`). Relative spread = half the 16-84 % range over the full set's value,
corrected for drawing without replacement, scaled as 1/sqrt(n) from the largest size at most half the set.

| Quantity | Product (33 tiles, f/8) | Butterfly (53, f/8) | Ladder (130, f/5.6) | Tiles for 5 % / 10 % |
| --- | --- | --- | --- | --- |
| Green cutoff, at 8 tiles | 3.3 % | 2.6 % | stored (fit at ceiling) | 2 to 4 / 1 |
| Green blend transfer at 0.2, at 8 tiles | 8.9 % | 5.7 % | 15.1 % | 14 to 85 / 4 to 21 |
| Object exponent (the spectra), at 8 tiles | 29 % | 11 % | 7 % | 32 to 261 / 8 to 65 |
| Designed green gain at 0.3 cycles/px, at 8 tiles | 13.2 % | 5.5 % | 6.6 % | 5 to 63 / 1 to 16 |
| Target sigma | pinned at 0.70 (over budget) | 3 % | 8 % | 8 to 27 / 2 to 7 |

- Which input moves the design (the designed gain at 0.3, one input thinned at a time, 16 tiles): product
  cutoff 4.7 %, blend 3.5 %, spectra 0.2 %; butterfly 0.8 / 2.6 / 0.2 %; ladder 0 / 2.0 / 0.3 %. The
  spectra matter little; the cutoff and the blend transfer set the design. MEASURED.
- The green scarab (37 tiles) breaks the 1/sqrt(n) law: its blend transfer at 8 or 16 tiles spreads from
  0.33 to 0.98 (relative spread 54 to 65 %). Section R2 says why. MEASURED.
- Limit of this null: subsets share tiles with the full set, so near N the spread is understated (the
  correction is applied); two subjects at f/8, one at f/5.6.

### R2. Where the spread comes from (scarab, B5, B6)

`scripts/analyse.py swap` (A = today's planes, B = member-1 planes; every combination of cutoff, blend
transfer and spectra from A or B; `results/round2/swap-*.jsonl`).

| Stack | Today | Member-1 plan | What moves it, one input from the member-1 arm at a time |
| --- | --- | --- | --- |
| Green scarab | 37 tiles, cutoff 0.768 stored, blend 0.50, sigma 0.70 | 21 tiles, 0.768 stored, blend 1.09, sigma 0.53 | blend alone: 0.49; spectra alone: 0.70; cutoff: none (both stored) |
| B5 | 8 tiles, cutoff 0.572, blend 1.08, gain at 0.3 x1.32, sigma 0.66 | 7, 0.484, 1.10, x1.65, 0.70 | cutoff alone: x1.66, 0.70; blend alone: x1.29; spectra alone: x1.21 |
| B6 | 8, 0.480, 1.10, x1.69 | 7, 0.508, 1.10, x1.48 | cutoff alone: x1.48; blend and spectra: within 0.5 % |

- On B5 and B6 the cutoff is the lever. On the scarab the blend transfer is, with the cutoff already held
  by the store. MEASURED.
- **Why the scarab's blend transfer jumps** (`scripts/robust.py`, emulation in numpy on the probes'
  per-tile spectra): tile (3712, 1664) carries 50 % of the 37 tiles' reference power at 0.10-0.20
  cycles/px and its own ratio is 0.31; (3584, 1920) carries 21 % at 0.32. Without the three brightest
  tiles the pooled ratio is 0.96. Member 1 refuses that tile near clipping, so the member-1 plan reads
  1.09. The engine's cubic and monotone envelope then hold the dip at every higher frequency. MEASURED
  (ratios); ARGUED (that the bright tile's merged and single-frame planes differ near a glint).
- A tile-weighted estimate is steadier: on the scarab at 8 tiles the pooled ratio spreads 0.33 (one sigma)
  and the median of tile ratios 0.10; on the butterfly 0.048 against 0.011. DERIVED (numpy emulation, not
  the engine's estimator; `results/round2/robust.txt`).

### R3. Gear or stack?

`scripts/family.py`, `scripts/pins.py` (`results/round2/family.txt`, `pins.txt`, `blend-by-depth.txt`).
Every stack's own measurement on all its usable tiles, the engine's functions.

**The cutoff.**

| Family (all f/8, ILCE-7CR, LensType3 33094) | Stacks (usable tiles, today) | Joint green cutoff | Green's own fit | Left-out gear value against the stack's own fit |
| --- | --- | --- | --- | --- |
| near 59 800 (held, furnace, dense 1 to 4) | 65, 64, 19, 17, 22, 20 | 0.436 to 0.448 | 0.400 to 0.408 | +0.8 to -2.4 %, z within 1.1 |
| near 56 360 (product, B1, B5, B6, g; B2, B3, B4, B7 on 1 tile) | 33, 8, 8, 8, 13; 1 each | 0.452 to 0.512, and B5 0.572 | 0.432 to 0.472 | product +5.4 % (z 2.4), g +6.9 % (2.4), B1 -7.5 % (-2.2), B6 -0.7 %, B5 -17.9 % (-5.2) |

- Near 59 800 the well-measured stacks agree inside item 1's null: a gear property. MEASURED.
- Near 56 360 the joint fits scatter more than the null (chi-square 37.5 on 8 degrees of freedom), most of
  it B5's 8-tile fit; under the member-1 plan B5 reads 0.484 and the rich stacks 0.460 to 0.464. Green's
  own fit is tighter in both families (the specification's reading that the joint constraint carries the
  error). Even 1-tile fits land within 3 % of the gear value. MEASURED.
- **It moves with the focus position:** 0.477 at 56 360 against 0.438 at 59 800, 8 % over 3 400 units.
  Today's stand-in window is 16 000 units, so the shipped store would lend one family's fit to the other.
  MEASURED (values); DERIVED (the consequence).
- Not tested: whether the repeatable value is the physical cutoff (accuracy, against a sweep), and any
  gear but this lens at f/8. At f/5.6 (scarab, ladder) the fit runs to its ceiling: no value at all.

**The blend transfer.** Physically it is meant to be what the fold costs at focus: the merged half-stack
against two single frames at the tile's focus. It should depend on how the fold mixes frames near focus
(its weights), the step against the depth of field, the registration, and nothing of the subject. What it
measures (per tile, green, 0.10-0.20 cycles/px, 15 stacks, both arms):

| Tile's depth extent (10th to 90th percentile of its cells' focus, focus units) | Tiles | Ratio, median [quartiles] |
| --- | --- | --- |
| under 40 | 9 | 1.017 [1.013, 1.034] |
| 40 to 80 | 68 | 1.041 [1.013, 1.077] |
| 80 to 120 | 130 | 1.030 [1.023, 1.041] |
| 120 to 200 | 79 | 1.378 [1.308, 1.535] |
| 200 to 400 | 62 | 1.328 [1.243, 1.418] |
| over 400 | 10 | 1.654 [1.596, 1.804] |

- Where a tile is shallow the ratio is 1.02 to 1.04 on every stack: the fold, a near-selector, costs
  almost nothing at focus. Above about 120 units it reads 1.3 to 1.7: the merge is sharp over a depth the
  two reference frames are not, so the measurement's premise fails (restore-bright R3). Within stacks
  the ratio rises with depth extent (Spearman 0.43, 0.61, 0.70 on product, butterfly, ladder). MEASURED.
- So the measured blend transfer is a property of the subject's relief against the step and of which
  tiles are chosen, not of the gear. Stacks of one gear read 0.98 to 1.10 pooled, the scarab 0.50 or 1.09.
- **Prediction from the fold itself.** The fold's per-tile weights are not exported, so a prediction from
  them was not built. The plain prediction a selecting fold gives, a transfer of 1, is within 4 % of the
  measurement on the 207 shallow tiles. DERIVED. A real prediction needs the fold's per-band weights per
  frame at each tile and the defocus transfer per focus unit (a ladder, R2).

### R4. The specification's claim

- It rested on (restoration.md R1 step 3 and 11): the ring of least through-focus width, one of the two
  model-free estimators a row needs, could not be read on the sloped scarab (optics 3.3); and the
  engine's joint fit reads 7 to 14 % high at close focus, trades its two shape parameters, and runs to its
  ceiling at f/5.6.
- Item 3 partly agrees. Ordinary f/8 stacks give a repeatable value at one focus position (2.7 % near
  59 800), so they can carry a store's precision. They cannot say whether it is the physical cutoff (the
  joint fit sits 8 to 10 % above green's own fit here, as the specification says), and at f/5.6 they
  give nothing. Accuracy still needs a flat-target sweep. ARGUED from MEASURED.

### R5. The ceiling: bypass and pinned values

Arms, all windows-first with the member-1 plan, `STREHL_RESTORE_MIN_TILES=1`, the cutoff
(`STREHL_OPTICAL_RESTORE_CUTOFF`) and blend transfer (`STREHL_RESTORE_BLEND_PIN`) pinned to the gear's
value without the rendered stack (`pins.py`, inverse-variance weights from item 1's null): green 0.469
(B5), 0.477 (B6, B7, B2); blend 1.07 to 1.08 green. Wrong: the cutoff 15 % low (`cl`) or high (`ch`),
the blend transfer halved (`bh`) or doubled (`bd`). `scripts/item5.sh`, `results/round2/` (`replicate5`,
`same-*`, `ground-*`, `halo-*`, `outline-*`, `pair5`; logs `item5-renders.txt`). Every render exit 0.

**Controls first** (`measure5.py replicate`, round 5's tiles on the same four masters): white noise
planted reads 1.117 / 1.272 / 1.501 / 2.045 on smooth tiles against 1.119 / 1.269 / 1.502 / 2.045
expected; the [1 2 1] blur reads 0.856 / 0.467 / 0.180; round 5 over today reproduces round 5's record
exactly (detail 0.925 / 0.835 / 0.827, noise 0.502 / 0.390 / 0.276). VERIFIED.

**B5 and B6 (1 s), textured tiles (66), over today, rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50:**

| Arm | Detail amplitude | Noise power | Detail over noise | Smooth tiles' noise |
| --- | --- | --- | --- | --- |
| Round 5 (unrestored) | 0.925 / 0.835 / 0.827 / 0.746 | 0.502 / 0.390 / 0.276 / 0.389 | 1.84 / 1.96 / 2.52 | 0.448 / 0.441 / 0.445 |
| Round 3 (record, restored on today's plan) | 1.020 / 1.059 / 1.124 / 1.368 | 0.569 / 0.522 / 0.394 / 0.554 | 1.84 / 2.07 / 2.70 | |
| **Gear pins (D)** | **1.042 / 1.111 / 1.219 / 1.548** | 0.569 / 0.553 / 0.449 / 0.606 | 1.88 / 2.13 / 2.73 | 0.448 / 0.442 / 0.446 |
| Cutoff 15 % low | 1.071 / 1.343 / 2.024 / 3.132 | 0.630 / 0.716 / 0.918 / 0.691 | 1.86 / 2.19 / 2.65 | 0.448 / 0.441 / 0.446 |
| Cutoff 15 % high | 1.007 / 0.996 / 0.979 / 1.005 | 0.545 / 0.467 / 0.328 / 0.428 | 1.90 / 2.12 / 2.79 | 0.447 / 0.442 / 0.445 |
| Blend halved | 1.095 / 1.217 / 1.355 / 1.720 | 0.618 / 0.601 / 0.505 / 0.618 | 1.93 / 2.20 / 2.79 | 0.448 / 0.442 / 0.445 |
| Blend doubled | 0.925 / 0.834 / 0.828 / 0.832 | 0.503 / 0.391 / 0.280 / 0.393 | 1.83 / 1.95 / 2.50 | 0.447 / 0.441 / 0.445 |

- D gives more detail than round 3 at round 3's noise in rings 1 and 2 and a little more in ring 3, in one
  render, on the member-1 plan. Against round 5, D's detail over noise is 1.00 / 1.03 / 1.02: the lift is
  linear, it adds no information (the restore-bright review's reading). MEASURED.
- Round 3's figures are from its record with the same instrument and tiles; round 3 was not rendered
  again. The flat (smooth) and dark tiles read 1.000 against round 5 in every arm: the noise gate.
- B5 today ran on its own 8-tile cutoff 0.572 (under-restored against its gear); D's B5 design is over the
  Safe budget (designed rise x5.47, widest target forced), like today's B6 (x4.10). MEASURED (logs).

**The harms** (same capture, restored over unrestored; today over today with the restoration off):

| | Glints: peak, dark-halo share (2-5 px under -5 % of peak) | Outline: share 1-6 px outside under -5 % of the local level; 99th percentile inside |
| --- | --- | --- |
| B5 today | x1.18; 0.40 -> 0.46 | 0.11 %; 0.16 |
| B5 D | x1.31; 0.43 -> 0.54 | 0.36 %; 0.26 |
| B6 today | x1.22; 0.37 -> 0.50 | 0.31 %; 0.22 |
| B6 D | x1.28; 0.45 -> 0.54 | 0.31 %; 0.25 |
| B7 D (3.2 s) | x1.27; 0.44 -> 0.51 | 0.50 %; 0.27 |
| B5 / B6 cutoff 15 % low | x1.67 / x1.61; -> 0.64 / 0.58 | 1.7 % / 1.5 %; 0.54 / 0.50 |
| B5 / B6 blend halved | x1.47 / x1.43; -> 0.55 / 0.54 | 1.4 % / 1.2 %; 0.38 / 0.36 |
| Blend doubled | x0.99; unchanged | 0; 0 |

- The ground (pixels under 8 % of the 99th percentile, 16 px from the outline): mean, spread, 99.9th
  percentile and row banding equal to the unrestored render's to four digits in every arm, wrong pins
  included (B5 mean 0.000420, banding 0.00037; B7 0.00139). The ground stays as black as round 5's.
  MEASURED.
- D's halos are those of a restoration as strong as today's B6, larger than today's B5. MEASURED.

**B7 and B2 (3.2 s), restored on 2 and 1 usable tiles.** Same capture, textured tiles, over its unrestored
render: B7 1.10 / 1.29 / 1.49, B2 1.12 / 1.28 / 1.46; smooth, dark and ground tiles 1.000. Against the 1 s
arm (lane pair's `capture_level`, round 5's tiles), amplitude transfer and own noise over the 1 s pair's:

| 3.2 s against 1 s | B7 detail rings 2 / 3 | B2 | Noise power, smooth, rings 2 / 3 |
| --- | --- | --- | --- |
| Both unrestored (round 5) | 1.00 / 1.00 | 0.95 / 0.94 | 0.71 / 0.68 (B7), 0.76 / 0.72 (B2) |
| Both on gear pins | 1.00 / 1.00 | 0.95 / 0.96 | 0.71 / 0.68, 0.76 / 0.72 |
| 3.2 s on gear pins against 1 s today | 1.06 / 1.11 | 1.00 / 1.05 | 0.31 / 0.30, 0.33 / 0.32 |
| 3.2 s as shipped against 1 s today | 0.91 / 0.89 | 0.87 / 0.84 | 0.31 / 0.31, 0.33 / 0.32 |

With one rule on both arms, the 3.2 s stack is level with the 1 s stack in detail at 0.68 to 0.76 of its
noise power, restored or not. MEASURED.

**Does anything notice a wrong value?** No. The log prints the given cutoff beside the stack's own fit
(cutoff 15 % low on B5: given 0.399, own 0.484) and the designed rise (x11.6, x17.1 for the blend halved on
B7), but nothing warns or refuses. A check "own fit against stored value over 10 %" would flag both wrong
cutoffs, since a 7-tile own fit spreads about 3 % (item 1). DERIVED. A doubled blend fails safe (nothing is
restored); a low cutoff or a low blend transfer fails loud in the picture.

**How good a stored value must be.** Ring 3 detail moves +66 % for a cutoff 15 % low and -20 % for 15 %
high; ring 3 noise doubles for 15 % low. To stay within 10 % of the gear arm's detail, a cutoff must be
within about 2 to 3 % low or 7 % high, and a blend transfer within about 20 % low. DERIVED (linear
interpolation of two points each; not measured between).

**Pictures** (native 400 px, origins in the JSON beside each, one display transform per picture: panel A's
green 99.5th percentile to white, sRGB curve; letters only):

- `pictures/b5-place1-today-r5-gear.png` (origin x 7456, y 2544): A today, B round 5, C gear pins.
- `pictures/b7-place1-shipped-r5-gear.png` (same origin on B7): A as shipped, B round 5, C gear pins.
- Also `b5-place2-today-r5-gear.png` (x 8080, y 3888) and `b5-place1-gear-wrong.png` (A gear pins, B cutoff
  15 % low, C 15 % high, D blend halved, E doubled).
- What I see (ARGUED): C is crisper than A and B in the scale texture on both stacks, with no new artefact
  at this size; B is softest. In the wrong-pin picture B is visibly over-sharpened and E is round 5.

### R6. What R3 needs

- Its settling experiment (restoration.md R3 step 1) can run now without the rig: the product stack is
  kept (`C:\strehl-scratch\frontier\caps\stack-1796903300319-8919`), E1 is on D:, and the lane's
  `optics/target_e1.py` and the print-sweep reductions (`C:\strehl-scratch\sw\rig\r1`) exist. Two renders
  per stack with the engine as it is, then Python. Not run.
- It would decide the target (A sharpness kept, B ring kept, or C not built) and whether the leak past
  the cutoff must be removed first. It does not need a store; it uses a DERIVED cutoff for the product
  stack (0.41 to 0.43), against this round's measured green own fit 0.436 and joint 0.464.

### Recommendation

- **What a store should hold:** the green cutoff only, from green's own fit, keyed by camera, LensType3
  (converter), f-number and focus position, pooled across stacks by evidence (tiles), with its spread.
  Not the blend transfer: it is not a gear property. Not the spectra: they barely move the design.
- **The focus window** must shrink: 8 % over 3 400 units here. A window of about 1 000 units, or
  interpolation between rows, instead of 16 000. ARGUED from MEASURED.
- **Where values come from:** ordinary f/8 stacks can fill it for precision (6 stacks agree within
  2.7 %); a flat-target sweep (R2's ladder) is needed for accuracy and for f/5.6, where ordinary stacks
  give nothing.
- **The blend transfer should not be measured as now.** Either take 1 (within 4 % on shallow tiles), or
  measure it only on tiles shallower than about 120 focus units, tile-weighted, never power-weighted.
  This alone removes the scarab's cliff (one tile set it).
- **The tile limit** becomes evidence for the cutoff only: own fit when it has enough tiles (3 % spread at
  8), else the gear's stored value; with the blend transfer fixed as above, one usable tile is enough to
  design, as B7 and B2 show. A warning when own and stored differ by more than 10 %.
- **What I would build, in order:** (1) the blend transfer from shallow tiles, tile-weighted (behind a
  switch), then measure the scarab and B5/B6 fragility again; (2) a store of green own-fit cutoffs per
  gear and focus bin, read when tiles are short; (3) the disagreement warning. Each behind a default-off
  switch; R3's experiment in parallel, because the target, not the cutoff, decides how much is lifted.

### What this round does not settle

- One lens, mostly f/8, one subject family (the scarab's head) for the family test; the butterfly and
  ladder for the null only. A second subject and another lens are owed.
- Accuracy of the cutoff (against a sweep); the fold-weight prediction of the blend transfer.
- Round 3 was not rendered again; its figures are its record's on the same instrument.
- The noise gate reads the injected model, which reads lifted planes about twice too high (lane
  matched-fusion): it limits how much of every arm's lift reaches the picture. Not changed.
- Only the "D" arm and its four wrong pins were rendered; no arm between.

### Rig requests (R2 to R4, not run)

- R2's transfer ladder near focus 56 360 and 59 800 at f/8, and at f/5.6: an accurate cutoff and transfer
  per lens state, so a store's value can be checked rather than only repeated.
- R3's settling experiment can run on kept data first (R6 above); the owner's crops follow.
- R4's zone map from the same ladder, before any zoned kernel.

### Checks

- `cargo test --locked -p strehl-cli --lib -- optical_restore`: exit 0, 23 passed, "Compiling strehl-cli".
- `cargo fmt -p strehl-cli -- --check`: no diff in the files this lane changed (earlier diffs in other
  files remain). `rustfmt --check` on the example: clean.
- `cargo clippy --locked -p strehl-cli --lib --tests --no-deps -- -D warnings`: exit 101 on earlier lints in
  other files, none in `optical-restore.rs` or `restore-gear-probe.rs`. `cargo clippy -p strehl-core
  --all-targets`: exit 101 on earlier lints in the library itself, so the example is not reached.
- Final build after formatting: `strehl.exe` SHA-256 `751b5bcd1619b51d...` (the code of 974ab3c59),
  `cargo build --release --locked -p strehl-cli --bin strehl`, exit 0, "Compiling strehl-cli". Off with it:
  product `8a3fde3a` on the GPU and the CPU fold, B5 windows-first `ddec7534`
  (`results/round2/final-off.txt`).
  VERIFIED.

### Commits

- 974ab3c59: the hooks, the offline tool, the switch declarations (code).
- The record of this round, `restore-gear/scripts/`, `results/round2/` (with the probes, gzipped) and
  `pictures/` (record).

### Labels (round 2)

| Claim | Label |
| --- | --- |
| The offline tool reproduces the engine's design on the full set | VERIFIED |
| Off byte-identical (product GPU and CPU, butterfly, scarab, B5 windows-first); probes change no pixel | VERIFIED |
| Item 1 spreads and tile counts | MEASURED |
| Scarab: blend transfer set by one tile with half the reference power | MEASURED |
| B5 and B6: the cutoff is the lever between today and the member-1 plan | MEASURED |
| Cutoff agrees within 2.7 % near 59 800; F1 scatter mostly B5's 8-tile fit | MEASURED |
| The cutoff moves 8 % over 3 400 focus units | MEASURED |
| Blend ratio 1.02-1.04 on shallow tiles, 1.3-1.7 on deep ones | MEASURED |
| A transfer of 1 predicts shallow tiles within 4 % | DERIVED |
| Tile-weighted blend estimate steadier | DERIVED (emulation) |
| Gear pins on B5/B6: more detail than round 3 at its noise; flat tiles and ground unchanged | MEASURED |
| Wrong pins: cost as tabled; nothing in the engine notices | MEASURED / VERIFIED (logs) |
| Required accuracy of a stored value | DERIVED |
| 3.2 s level with 1 s under one rule | MEASURED |
| R3's experiment can run on kept data | VERIFIED (files exist); not run |
| Recommendation | ARGUED |
