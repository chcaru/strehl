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

## R3. Round 3: R3's settling experiment, and a design note for the rule

The root's ruling on round 2: no product code; an independent review of round 2 runs in parallel. Part A
runs the specification's settling experiment (restoration.md R3 step 1) on kept data; part B is the
design note for the rule, to be built after the review. Evidence:
[restore-gear/results/round3/](restore-gear/results/round3/).

### Part A. The settling experiment

**Renders** (`scripts/round3.sh`, the final build of round 2, `strehl.exe` `751b5bcd...`, every exit 0,
capture listings unchanged, `results/round3/renders.txt`): the product stack default with
`STREHL_OPTICAL_RESTORE_DUMP` `8a3fde3a` and with the restoration off `83d39399`; E1 default with the
dump `d53c9a0f` and off `05a4ebb2`; round 2's B5 arms again: windows-first unrestored `ddec7534`, gear
pins `864e2332`, cutoff 15 % low `7fa14d21`. The first three equal the specification's masters and the
last three round 2's: the dump changes no pixel, and today's engine renders E1 as 3fa3a84c3 did.
VERIFIED.

**Script** `scripts/r3_settle.py`. It imports the optics lane's `design` and `score`
(`optics/target_e1.py`) and re-makes the engine's design from each render's dump and log. Responses:
today's (the engine's model and Gaussian, re-made) and the aperture family `MTF_diff(f / fc)^g` at g
0.72, 0.77 and 0.86 on the true model (the print sweeps' f/8 table x photosite x blend). E1: physical
cutoff 0.39, the table as measured, blend 0.89 (as the lane). Product stack: cutoff 0.42 (the
specification's DERIVED 0.41 to 0.43), the closest-focus table scaled in frequency by 0.42 / 0.39, blend
1.0 (round 2: the fold's own transfer reads 1.02 to 1.04 on shallow tiles). Each response is turned into
a spatial kernel truncated at radius 32 and applied to the unrestored master's green as a plain linear
filter (no carry, no gate); for the ring, also with glints capped at 4 x the local body (the carry).

**Controls first** (`results/round3/prod-design.txt`, `e1-design.txt`):

| Control | Product stack | E1 |
| --- | --- | --- |
| Today's design re-made: designed rise against the log | x4.77 against x4.84 | x5.51 against x5.57 |
| Today's truncated kernel: signal gain by band 0.1-0.2 / 0.2-0.3 / 0.3-0.4 / 0.4-0.5 against the engine's kernel | 1.28 / 1.57 / 2.23 / 3.48 against 1.29 / 1.58 / 2.25 / 3.53 (pass, 3 % bar) | 1.61 / 2.11 / 3.10 / 0.52 against 1.49 / 1.97 / 2.90 / 0.54 (**fails the 3 % bar**: 7 to 8 % strong) |
| A white-noise plane through each response returns its white-noise rise | equal to 1 % | equal to 1 % |
| Identity | 1.00 | 1.00 |

- On E1 the plain truncation lifts 7 to 8 % more than the engine's fitted kernel in 0.1 to 0.4
  cycles/px, so E1's "today" readings below run a little hotter than the engine's own filter. The E1
  design table itself reproduces the specification's (g 0.72: MTF 0.749 / 0.491 / 0.208, rise x2.11,
  lobe 2.66 %, against 0.75 / 0.49 / 0.21, x2.11, 2.7 %). MEASURED.

**Readings.** Reading 1 on ground tiles (256 px, level under 8 % of the 99th percentile; E1 has no
ground, as the specification says). Reading 2 on the annulus 3 to 8 px outside glint cores (green at
least 16 x the local body): the share of samples darkened below half the unrestored. Reading 3 on the
top tenth of textured tiles: amplitude against today's response, 0.15-0.30 / 0.30-0.38 cycles/px.
`results/round3/*-readings.json`, `engine-*.json`.

| Response | 1. Ground noise power, 0.30 to fc / fc to 0.50 (no glints; with glints) | 2. Ring, capped as the carry (uncapped) | 3. Given up against today |
| --- | --- | --- | --- |
| Product: today (Python) | x7.48 / x1.17; x7.59 / x1.23 | 9.6 % (17.8 %) | 1 / 1 |
| Product: g 0.72 | x4.76 / 0; x4.72 / 0 | 8.7 % (13.5 %) | 1.17 / 1.21 |
| Product: g 0.77 | x3.75 / 0; x3.72 / 0 | 7.3 % (11.7 %) | 1.12 / 1.09 |
| Product: g 0.86 | x2.46 / 0; x2.43 / 0 | 4.8 % (8.8 %) | 1.03 / 0.90 |
| Product: the engine's default render | x1.007 / x1.002; x1.12 / x1.02 | 4.1 % (gate and carry) | |
| E1: today (Python) | no ground | 8.1 % (12.7 %) | 1 / 1 |
| E1: g 0.72 | | **12.4 %** (23.8 %) | 1.02 / 0.68 |
| E1: g 0.77 | | **10.7 %** (21.3 %) | 0.98 / 0.60 |
| E1: g 0.86 | | 8.2 % (17.2 %) | 0.93 / 0.49 |
| E1: the engine's default render | | 2.5 % | |

Designed figures on the true system (`*-design.txt`): product today MTF 0.744 / 0.457 / 0.220 at a
designed rise x4.77; g 0.86 0.731 / 0.471 / 0.219 at x1.95; g 0.77 0.755 / 0.509 / 0.256 at x2.92. E1
today 0.783 / 0.477 / 0.210 at x5.51; g 0.86 0.708 / 0.428 / 0.156 at x1.05; g 0.77 0.734 / 0.467 /
0.188 at x1.64. MEASURED (on the masters) / DERIVED (designs on the tables).

**What it decides.**

- **The target: B at close focus.** The specification admits A (sharpness kept, g 0.77 at Safe) only if
  the ring beside real glints is no worse than today's. On E1, whose glints stand 40 to 50 times the
  body, g 0.77 and g 0.72 darken 10.7 and 12.4 % of the annulus against today's 8.1 %; g 0.86 darkens
  8.2 %. So A fails there and B (g about 0.86) is what the experiment admits: 0.90 / 0.90 / 0.74 of
  today's MTF at 0.1 / 0.2 / 0.3, a designed rise x1.05 against x5.51, and it gives up half of today's
  0.30-0.38 band. At focus 56 300 (the product stack) every g passes the ring condition and g 0.86
  matches today's MTF at 0.3 (0.219 against 0.220) at x1.95 against x4.77. So g 0.86 is safe at both; A
  at 56 300 is the owner's choice on the crops. MEASURED (readings); ARGUED (the reading of the
  specification's rule).
- **The overshoot threshold.** On this measure: no response may darken a larger share of the annulus
  than today's, capped as the carry (8 to 10 %). In the point spread that is a negative lobe of about
  1.2 to 1.4 % (g 0.86: 1.24 % product, 1.39 % E1), near the specification's B bound of 1.5 %. DERIVED.
- **The leak.** Today's response keeps noise past the physical cutoff (x1.17 to x1.23 on ground, because
  its cutoff 0.464 is above 0.42); the aperture family removes it by construction. In the engine's
  picture the noise gate already holds the ground: x1.007 below and x1.002 past the cutoff on clean
  ground, x1.12 and x1.02 on ground tiles with a glint. So the leak the specification asked about is not
  visible on this stack's ground. MEASURED.
- **R1's warning ("lower cutoffs under today's target double the noise") on round 2's pinned renders.**
  It holds in the design and on texture, not on flat ground. B5's designed green rise: x1.66 with its
  own cutoff 0.572, x5.47 at the gear's 0.469, x13.94 at 15 % below it (logs). On textured tiles, noise
  power over round 5 rings 1 to 3: x1.15 / x1.17 / x1.21 at the gear value, x1.24 / x1.42 / x2.47 at 15
  % low (round 2). On ground tiles: x1.000 and x1.025 (the noise gate). MEASURED.
- **Does the experiment's measure see the darkened halos at minus 15 %?** Yes. Reading 2 on the engine
  renders, B5 against its unrestored render: 0.15 % of the annulus darkened below half at the gear
  value, 3.9 % at 15 % low (26 times). Reading 1 barely moves (x1.025). So the ring reading is the one
  that notices a wrong cutoff. MEASURED.
- **Pictures** (reading 4, 400 px, one transform per picture, letters only; origin rule fixed before
  looking: the textured tile with the most glint-core samples, centred): `pictures/r3-prod.png` (x 6072,
  y 952) and `r3-e1.png` (x 5816, y 3000), each A today, B g 0.72, C g 0.77, D g 0.86, plain Python
  responses on the unrestored master; `-lifted` copies at x8 for the grain. Not yet shown to the owner.

**What the razor edge on the rig would add.** A known straight step at the stack's own lens state: the
system's edge spread measured, not modelled (the product stack's cutoff and lens table here are DERIVED
by scaling the closest-focus row), and each response's overshoot and ringing on a known edge rather than
on glints whose own profile is unknown. It would turn the "true model" into a measurement at 56 300 and
give the ring bound a ground truth. ARGUED.

**Not settled.** The engine's square-root domain, carry and gate on the new responses (Python applies
them plainly); red and blue; one f/8 stack at each focus; the E1 kernel control misses its bar by 4 to 5
%.

### Part B. A design note for the rule (to be built after the review)

Each choice cites round 2 (sections R1 to R5) or the round 3 evidence test (`scripts/evidence.py`,
`results/round3/evidence.txt`).

1. **What is stored.** Per stack: green's own cutoff fit, not the joint fit, with its evidence and its
   bootstrap spread. Green's own fit is the tighter one: across the family at 56 360 it spans 0.432 to
   0.472 against 0.452 to 0.572 for the joint fit, and its left-out errors are smaller (B5 +8.3 %
   against +23.4 %). Red and blue follow by wavelength, as today. Not stored: the blend transfer (a
   property of the tiles, R3) and the spectra (they move the design by 0.2 to 0.5 %, R1).
   - **Key**, read generically from what a capture records: the RAW's camera model, `LensType3` (lens
     with converter; the lens name for display only), the f-number, and the four-shot group size from
     the manifest; the system model (with or without the gather) and an estimator version. Nothing of
     any one set-up.
   - **Focus.** Interpolation, not a bin: the cutoff falls 8 % over 3 400 units (0.477 at 56 360, 0.438
     at 59 800). A value at focus z is the evidence-weighted local linear fit of stored records within 2
     000 units, used only when records lie within 500 units on at least one side (extrapolation at most
     500 units, about 1.2 % at that slope). Elsewhere there is no stored value. Today's 16 000-unit
     window would lend one family's value to the other.
2. **Admission.** The measure is the effective number of tiles of the reference's green power in the fit
   band (0.20 to 0.45 cycles/px): n_eff = (sum p)^2 / sum p^2, which reads 1 when one tile holds all the
   power. Tile count is not it: the three 8-tile stacks read n_eff 3.1 to 4.5 and the scarab's tile set
   is dominated by one tile. On round 2's 24 stack arms, green-own left-out errors are within 4.2 %
   wherever n_eff >= 8 (product 20, g 8.8, the close family 16 to 54) and up to 8.3 % below it. The
   stack's own bootstrap spread predicts too little (left-out error over bootstrap SD: median 1.7, 90th
   percentile 4.9), partly because the fit's grid step (0.004) quantises it. **Admit a fit when n_eff >=
   8**; weight it by n_eff when pooling. MEASURED (the figures); ARGUED (the threshold: one gear, two
   focus families).
3. **Use.**
   - Thin evidence (n_eff < 8): the stored value at the stack's focus. None stored: not restored (item
     7).
   - Strong evidence (n_eff >= 8): the evidence-weighted mean of the stack's own fit and the stored
     value, unless they disagree (item 5), and then the stack's own (glints may under-fill the pupil;
     the subject can matter).
   - The eight-tile limit is replaced per quantity: the **cutoff** by n_eff (own or stored, as above);
     the **blend transfer** by its own rule (item 4); the **spectra** need one usable tile (they barely
     move the design). B7 and B2 designed on 1 and 2 tiles in round 2 with flat tiles and the ground
     unchanged.
4. **The blend transfer.**
   - **Shallow, for any lens:** a tile whose confident cells' focus spread (10th to 90th percentile) is
     under the finest band's coherent through-focus width the depth guide already measures on the same
     stack (in frames). On this lens the break sits near 120 focus units (R3), about 0.6 waves of
     defocus at f/8 by the specification's defocus scale (DERIVED): the threshold in widths is to be set
     on round 2's probes with that width recorded, before the build.
   - **Estimator:** the median over shallow tiles of each tile's own ratio sqrt(S_out / S_ref), per
     frequency bin, then today's smoothing and monotone envelope; each tile weighs one, never its power
     (on the scarab one tile carries half the power and sets 0.50; the tile median at 8 tiles spreads
     0.10 where the pooled ratio spreads 0.33, DERIVED in round 2).
   - **Fallback:** no shallow tile, a transfer of 1.0 (shallow tiles read 1.02 to 1.04 on every stack,
     so 1.0 errs by 2 to 4 % towards more lift).
   - **What it changes in shipped stacks that pass today's limit** (so it sits behind the switch):
     stacks whose pooled transfer reads over 1 because their tiles are deep (product 1.07) get about 3
     to 4 % more lift; the standing green scarab, whose 0.50 comes from one bright tile, gets markedly
     less (the designed gain at 0.3 falls from x1.73 to about x1.24 in round 2's swap; its target 0.70
     to 0.53); the butterfly barely moves (0.97 to 0.99). DERIVED from round 2's swaps and per-tile
     ratios.
5. **Noticing a wrong stored value.** Whenever the stack has n_eff >= 2, compare its own green fit with
   the stored value. Trip when they differ by more than max(10 %, 2 s), s = 3.3 % x sqrt(8 / n_eff)
   (item 1's null at 8 tiles, scaled; conservative for green's own fit). Then the stack's own fit is
   used and the store's record is marked disputed, not overwritten. Failing input: the planted 15 % low
   on B5. In green-own terms the gear reads about 0.440, so the planted value is 0.374; B5's own green
   fit on its 7 member-1 tiles is 0.448 at n_eff 3.2: 20 % against a threshold of 10.4 %, so it trips. A
   10 % error would not, at that evidence. Told to the owner: "Sharpening: this stack's lens reading
   differs from the saved one by 20 %; this stack's own reading was used. Check that the lens, converter
   and aperture are as recorded." A second guard after the render: reading 2's ring share against the
   unrestored (3.9 % at 15 % low against 0.15 % at the gear value, part A). ARGUED (thresholds); the
   inputs are MEASURED.
6. **Reproducibility.** The value a render used (cutoff, its source records and their hashes, the blend
   transfer's source, the estimator version) is written beside the output in the render's own record,
   the sidecar that already travels with the stack's output, and also keyed in a journal under the cache
   root like the highlight-plan journal. A re-render of the same capture with the same recipe reads the
   value from the output's record first, then the journal; the shared store is read only when neither
   exists, or when the user asks to measure again. So a cleared cache, or other stacks rendered in
   between, cannot change a re-render. The store itself is append-only per capture (a later fit of the
   same capture replaces its own record only). ARGUED (the plan journal lives under the cache root,
   `highlight-plan-journal.rs:172`, so the cache alone would not survive a clear).
7. **The first stack of a gear, and what is said.**
   - Strong evidence, nothing stored: restored on its own fit; the fit is stored. Report: "Sharpening
     measured the lens on this stack (33 sharp areas). Saved for later stacks with this lens, converter
     and aperture near this focus." Checks line: "Sharpening: measured here, saved".
   - Thin evidence, nothing stored: not restored. Report: "Sharpening was skipped: this stack has too
     little in sharp focus to measure the lens, and no earlier stack with this lens and aperture near
     this focus has been measured. A stack of this set-up with more of the subject in focus will measure
     it." Checks line: "Sharpening: skipped, lens not yet measured here".
   - Thin evidence, stored: "Sharpening used the lens value saved from 6 earlier stacks (this stack has
     too little in focus to measure it)". Checks line: "Sharpening: saved lens value".
   - Disagreement: item 5's sentence. Checks line: "Sharpening: lens reading differs from saved, own
     used".
8. **A second subject.** None exists. `scripts/gear_census.py` read every kept capture's manifest (653):
   every capture at f/8 with this lens whose median focus lies within 3 400 units of 56 360 is of the
   green scarab (the frontier and rig sessions of 2026-12-10 and 11; `results/round3/gear-census.txt`);
   the owner's library has none in that range. **Capture request** (a later rig session; the owner's
   choice of specimen): one matte, textured specimen without hard glints, a different shape from the
   scarab, placed so that its in-focus span lies at the same focus positions; the same body, lens and
   converter, f/8, four-shot, 1 s at ISO 100; two stacks back to back at focus 56 220 to 56 500, step 9
   (32 planes, as B5 and B6), and one at 59 524 to 60 124, step 20; and, for accuracy rather than
   repeatability, R2's flat-target ladder at the same two focus positions. It tests "a gear property"
   across subjects (the same cutoff within the null) and the focus slope.

### Checks (round 3)

- `restore-gear-probe` gained a `boot` mode (resampling a probe's tiles with replacement): `cargo build
  --release --locked -p strehl-core --example restore-gear-probe`, exit 0, "Compiling" seen; `rustfmt
  --check` clean. No engine file changed in this round.

### Labels (round 3)

| Claim | Label |
| --- | --- |
| The six renders equal the specification's and round 2's masters | VERIFIED |
| Controls: product pass; E1 kernel control 7 to 8 % strong (fails 3 %) | MEASURED |
| E1: g 0.72 and 0.77 ring worse than today's, g 0.86 level; product: every g at or under today's | MEASURED |
| The experiment admits B at close focus; A at 56 300 is the owner's choice | ARGUED from MEASURED |
| The engine's gate holds the ground (x1.007 / x1.002) | MEASURED |
| R1's warning holds in the design and on texture, not on flat ground | MEASURED |
| The ring reading sees the planted 15 % (3.9 % against 0.15 %) | MEASURED |
| n_eff >= 8 keeps left-out errors within 4.2 % | MEASURED (24 arms, one gear) |
| The design note's choices | ARGUED, each citing its figure |
| No second subject in the kept captures | VERIFIED (manifests) |

## R4. Round 4: three switches, and measurements with them

The review of rounds 1 and 2 (`reviews/restore-gear.md`, branch `impl/review-gear` at f947f422d, merged
here as a9ccc63ff) says: measure first; do not build the recommendation as stated. The root accepted it:
items 1 to 3 of the design note are withdrawn; items 4 (as "blend 1"), 5 and 6 stand. This round builds
three default-off switches, measures with them, and writes the rig request. No store was built and no
default changed.

### Where I disagree with the review

On the verdict, nowhere: the families are one scene each, B5's 18 % is a contaminated reference, the
ceiling's joint-fit pins sit high, and a blind unsharp mask scores on round 2's detail measure as D did.
Three refinements, each measured below or in round 2:

1. **The grid floor bound red, not green, near 59 800.** With the floor lowered (item 4) green's own fit
   moves by at most 0.006 (0.400-0.408 to 0.394-0.410); red moves from 0.400 to 0.362-0.386. So the
   near-59 800 agreement of green's own fit is not the floor. It is still one scene. MEASURED
   (`results/round4/floor.txt`).
2. **"9 to 16 % above the physical cutoff" is the joint fit.** Green's own fit reads 1 to 11 % above the
   DERIVED physical cutoff near 56 360 and 0 to 4 % near 59 800 (item 4). The DERIVED value is itself
   the closest-focus joint fit divided by its over-read there, so "the plant is nearer the physics than
   D" rests on a derivation; only the sweep settles it. ARGUED from MEASURED and DERIVED.
3. **The headline "more detail than round 3" in round 2** reported a band gain; round 2's own
   detail-over-noise was 1.00 to 1.03, and I said so there. I accept that the headline overstated it.
   This round reports detail against a blind mask matched in noise (item 5).

### The three switches (each its own commit, failing test first, off byte-identical)

| Switch | Commit | Values, default | What it does |
| --- | --- | --- | --- |
| `STREHL_RESTORE_STORED_WHEN_SHORT` | aeeb7a766 | `on`, `off` (default) | A stack with 1 to 7 usable tiles is restored on the nearest stored cutoff of its gear (`cutoffs::nearest`, today's 16 000-unit window) instead of not at all. The blend transfer and the spectra come from the usable tiles (or the blend from switch 2). Its own fit is neither used nor stored. No stored fit, or no usable tile: not restored, and the log says why in plain words. |
| `STREHL_RESTORE_BLEND` | fc8b98a5f | `one`, `measured` (default) | The blend transfer is 1 at every frequency. The measured one is logged, unused: green's pooled value at 0.2 and 0.3, the median of the tiles' own ratios, and the shallower and deeper halves by depth extent. `STREHL_RESTORE_BLEND_PIN` keeps precedence. |
| `STREHL_RESTORE_CUTOFF_CHECK` | 0f7cb037a | `on`, `off` (default) | Check A: when the cutoff used is stored or given, green's own fit over it, flagged outside 0.90-1.10. Check B (the review's section 7, one-sided): green's pooled reference signal-to-noise from the cutoff used to 0.47 cycles/px, flagged over 1 (the cutoff looks too low). Log line `cutoff check`, and `check=` on the desktop's report: the Stack station's Checks line for the optical restoration appends a flagged check in words and is marked for a look. |

- Files: `crates/strehl-cli/src/merge_cmd/restore-gear.rs` (new: the rules, the checks, their tests),
  `optical-restore.rs` (`choose_cutoffs_short`; the tile limit through `gear_rules::short_rule`; the
  blend and check wiring), `crates/strehl-ui/src/pipeline.rs` (`restore_check`), `run-record.rs` (the
  Checks line), `scripts/check-defaults.py` (three declarations).
- Report wording, switch 1: "cutoffs R/G/B ...: STORED fit of <capture> (focus ..., this stack ...; N
  tiles, relative residual ...), because only N usable in-focus tiles, fewer than the 8 this stack needs
  to measure its own cutoff (STREHL_RESTORE_STORED_WHEN_SHORT=on; its own fit, green ..., is neither
  used nor stored)"; with no stored fit: "optical restoration: only N usable in-focus tiles, ..., and no
  stored fit can stand in: <why>", written unrestored when defaulted. The desktop's existing stored-fit
  line reads "Restored with a stored lens cutoff (...): this stack could not measure its own"; the event
  adds `why=too-few-tiles`.
- Failing tests first (logs kept in `results/round4/logs/`): `test-fail1.log` (switch 1: `short_rule`,
  `choose_cutoffs_short`, four FAILED), `test-fail2.log` (switch 2: `blend_for`, one FAILED),
  `test-fail3.log` (switch 3: `cutoff_check`, two FAILED); then `cargo test --locked -p strehl-cli --lib
  -- optical_restore`: 26, 28 and 30 passed at the three commits, exit 0, "Compiling strehl-cli".
  Desktop: `cargo test --locked -p strehl-ui --bins -- cutoff_check specular_subject` 3 passed; `--
  run_record region_provenance` 13 passed, 1 ignored. VERIFIED.
- Clippy on `strehl-cli` (`--lib --tests -D warnings`): exit 101 on earlier lints in other files; none
  in the changed files (the one this round introduced, the old `choose_cutoffs` unused in the library,
  was fixed in 0f7cb037a). `cargo fmt --check`: no diff in the changed files of either crate. VERIFIED.
- The merge commit a9ccc63ff carries git's own message without the session lines; it was not rewritten.

### Item 4. The grid floor lowered (an offline arm)

`scripts/floor.py` on round 2's probes: the review's numpy ports of the engine's fits (VERIFIED there),
with the floor as a parameter. **Control:** the `today` arm equals round 2's `own` rows on all 15 stacks
(joint and every channel). Arms: `low` (floor 0.15, today's window), `low+snr` (floor 0.15, the window
ending at the last bin with reference signal-to-noise at least 2: R1 step 7 in full). The `low` grid is
offset 0.002 from today's, so differences of 0.002 are the grid. DERIVED physical cutoff: R1's 0.41-0.43
at 56 300 and 0.38-0.40 at 62 700, linear between (`results/round4/floor.txt`).

| Stacks | DERIVED physical green (red) | Green own: today / low / low+snr | Red own: today / low / low+snr | Joint, low+snr |
| --- | --- | --- | --- | --- |
| near 59 800: held, furnace, dense 1-4 | 0.392-0.415 (0.350-0.370) | 0.400-0.408 / 0.402-0.410 / 0.394-0.406 | 0.400 (floor) / 0.378-0.386 / 0.362-0.370 | 0.426-0.434 |
| near 56 360: product, g, B1, B6 | 0.409-0.430 (0.365-0.383) | 0.432-0.440 / 0.434-0.438 / 0.438-0.450 | 0.412-0.520 / 0.414-0.522 / 0.430-0.486 | 0.466-0.514 |
| B5 today (contaminated) | as above | 0.472 / 0.470 / 0.442 | 0.612 / 0.614 / 0.578 | 0.494 |
| B5, B6, B7 windows-first | as above | 0.446-0.454 for all three arms | 0.418-0.468 | 0.478-0.494 |

- Near 59 800, off the floor, green reads 0.394 to 0.410: 0.95 to 1.04 of the DERIVED physical cutoff.
  Red reads 0.362 to 0.370 with R1 step 7's window: inside its DERIVED 0.350-0.370. Off the floor the
  channels follow the wavelength order (red / green 0.90-0.93 against 0.89 for diffraction). MEASURED
  (fits) against DERIVED (physics).
- Near 56 360 green reads 0.434 to 0.454: 1.01 to 1.11 of the DERIVED value; the joint fit 1.08 to 1.25.
- Step 7's window helps B5's contaminated today arm most (joint 0.572 to 0.494, green 0.472 to 0.442):
  the correlated floor above 0.40 is where its reference signal-to-noise falls under 2. MEASURED.
- So, on this lens: green's own fit with R1 step 7 tracks the DERIVED cutoff to about 5 % at both focus
  positions, the joint fit does not. Whether either is the physical cutoff needs the sweep (item 6).

### Item 5. The switches on real stacks

Build: `cargo build --release --locked -p strehl-cli --bin strehl` at 0f7cb037a, exit 0, "Compiling
strehl-cli", `strehl 0.1.0-alpha.6 (0f7cb037a927)` (a clean tree), `strehl.exe` SHA-256
`bbadcc80244b124e...`. Renders: `scripts/round4.sh` through `render.py` (as before: fresh cache per
render, GPU lock, below-normal priority, the quiet flag absent throughout, `Wow.exe` not running at any
start); measures `scripts/measure4.py`, tables `scripts/table4.py` (`results/round4/tables.txt`). 36
renders, every exit 0, every capture listing unchanged (`results/round4/renders.txt`). No timings.

**Off is today (VERIFIED, all three switches unset):** product `8a3fde3a` on the GPU and the CPU fold,
butterfly `3b5c42fe`, scarab `7b7dcaf4`, ladder `cb15f642`, g `327e359d`, B1 `90d97929`, B5 `5b975253`,
B6 `4fda7045`; under windows-first round 5's masters: B5 `ddec7534`, B6 `bb75ee66`, B7 `65991461`, g
`433ac528`, and B2 `9bca974d` (round 2's). Restoration off: product `83d39399` (the specification's), B5
`22ce54cb`, B6 `c1c660e7` (the review's and lane pair's).

**The check on real renders (the failing inputs).** B5 under windows-first with switches 1 to 3 and a
planted green cutoff: 0.399 (the lane's plant) reads "A: green's own fit 0.448 is 1.12 x the given
cutoff 0.399: OUTSIDE 0.90-1.10; B: ... pooled 0.33: at most 1", `check=own-fit-1.12-of-cutoff-used`;
0.371 (15 % under the green gear value) reads A 1.21 and B 2.12, both flagged. With the product's stored
0.464 the checks read 0.97 and 0.04 (B5) and 0.97 and 0.03 (B6): not flagged. MEASURED
(`results/round4/check-lines.txt`). Check B is blind when the cutoff used is near 0.47 (one bin): it
guards the harmful direction only, as the review says.

**Switch 2 alone on stacks that pass the tile limit today** (today's path; same capture, so the
textured-tile ratio is the filter's change on signal and noise together; the ring is R3's reading 2
against the same capture's unrestored render, today's value being the bound):

| Stack | Ring: today, switch 2 | Textured tiles over today, rings 1 to 4 | Smooth / ground tiles, ring 3 | Ground level, banding |
| --- | --- | --- | --- | --- |
| Product (head, 2 s) | 4.1 %, **4.6 %** | 1.058 / 1.053 / 1.055 / 1.057 | 1.000 / 1.004 | unchanged |
| g (1 s) | 2.9 %, **5.4 %** | 1.066 / 1.080 / 1.092 / 1.106 | 1.000 / 1.053 | unchanged |
| B1 (1 s) | 2.5 %, **3.2 %** | 1.049 / 1.069 / 1.076 / 1.089 | 1.000 / 1.033 | unchanged |
| B5 | 1.8 %, **2.6 %** | 1.043 / 1.031 / 1.017 / 1.001 | 1.000 / 1.002 | unchanged |
| B6 | 7.1 %, **7.5 %** | 1.048 / 1.081 / 1.083 / 1.034 | 1.000 / 1.034 | unchanged |
| Green scarab (f/5.6) | 19.3 %, 6.4 % | 0.987 / 1.000 / 0.999 / 0.999 | 0.941 / 0.909 | unchanged |
| Ladder scarab (f/5.6) | 27.9 %, 27.2 % | 0.991 / 0.997 / 0.996 / 1.001 | 0.970 / 0.969 | unchanged |
| Butterfly (f/8) | 0.2 %, 0.2 % | 0.999 / 1.000 / 1.000 / 1.000 | 0.996 / 0.994 | unchanged |

- On the deep f/8 scarab stacks switch 2 lifts 4 to 11 % more, as the review derived (6 to 10 % in
  gain), and every one of them **crosses today's ring bound** (by 0.4 to 2.5 points of the annulus). On
  the green scarab it does the opposite: its 0.50 transfer had the engine over-lift, and with 1 the ring
  falls from 19.3 to 6.4 % and the smooth and ground tiles lose 6 to 9 % of their ring-3 amplitude. The
  butterfly does not move. MEASURED.
- On B5 and B6 as a pair (the replicate, round 5's tiles), switch 2 over today: detail 1.04 / 1.07 /
  1.05 at noise power 1.10 / 1.15 / 1.17 in rings 1 to 3 (from `pair-b5b6.json`), so detail over noise
  0.95 / 0.93 / 0.90: on these stacks it adds more noise than detail on texture. MEASURED. Switch 2
  alone is not an improvement under today's target; it removes a bias and needs R3's target.

**Switches 1 and 2 together under windows-first** (with the product stack's own stored fit 0.464, the
only record in a scratch store; same capture against round 5's unrestored render):

| Stack (usable tiles) | Ring: round 5, switches 1+2 | Textured over the reference, rings 1 to 4 | Smooth, ground | Ground level |
| --- | --- | --- | --- | --- |
| B5 (7) | (unrestored), 0.4 % | over today 1.033 / 1.128 / 1.247 / 1.121 | 1.000 | unchanged |
| B6 (7) | (unrestored), 3.4 % | over today 1.086 / 1.128 / 1.154 / 1.043 | 1.000 | unchanged |
| B7, 3.2 s (2) | (unrestored), 0.2 % | over round 5 1.174 / 1.408 / 1.686 / 1.993 | 1.000 | unchanged |
| B2, 3.2 s (1) | (unrestored), 0.4 % | over round 5 1.184 / 1.402 / 1.653 / 2.093 | 1.000 | unchanged |
| g (13: switch 1 not used) | (unrestored), 0.2 % | over round 5 1.047 / 1.052 / 1.056 / 1.064 | 1.000 | unchanged |

- Every ring reading stays under today's on the same stacks (B5 1.8 %, B6 7.1 %, g 2.9 %). The 3.2 s
  stacks restore on 1 and 2 tiles. MEASURED.
- **Against a blind mask matched in noise** (B5 and B6 as a pair; `1 + k (1 - G(1 px))` on round 5's
  planes with k set so that its ring-3 noise power on textured tiles equals the arm's): switches 1+2
  give detail 1.135 / 1.345 / 1.619 / 2.379 over round 5 at noise 1.205 / 1.274 / 1.378 / 1.576; the
  matched mask (k 0.212) gives 1.029 / 1.109 / 1.167 / 1.198. **Detail over the matched mask: 1.10 /
  1.21 / 1.39 / 1.99.** MEASURED.
  - How it can be fooled: the restoration's noise gate keeps the lift off noise-like places inside
    textured tiles and a plain mask has no gate, so part or all of the margin may be the gate, not the
    optics model; a gated blind mask is the next control. And cross-power counts a deterministic halo
    both captures share as detail. ARGUED.
  - Today's default against the same mask cannot be read this way: its planes differ from round 5's
    (today's gate leaves 2 to 3.6 times the noise), so a mask of round 5's planes matched to today's
    noise is not like for like (the row is in `tables.txt` for completeness).
- **Pictures** (400 px, letters only, one transform per picture; origins in the JSON beside each):
  `pictures/r4-b5-place1-today-r5-s12.png` (x 7456, y 2544: A today, B round 5, C switches 1+2) and
  `pictures/r4-b7-place1-r5-s12.png` (same origin on B7: A round 5 unrestored, B switches 1+2). What I
  see (ARGUED): C is crisper than B in the scale texture, close to A, with no new artefact at this size;
  on B7, B is visibly crisper than A.
- What this does not show: that 0.464 is right (it is the joint fit, 1.08 to 1.13 of the DERIVED
  physical cutoff; item 4), and every design here is over the noise budget at the widest target (B5
  x6.91, B6 x6.81 designed), so the target, not the store, sets the lift. That is R3's.

### Item 6. The rig request

**For the owner, in three lines:**

1. Lay a flat matte sheet (plain paper or a printed fine noise pattern, no gloss) on the stage, square
   to the lens, once at each of two heights the rig shows; the rig sweeps focus through it at f/8 and
   f/11 by itself (about 30 minutes).
2. Put two other specimens on the stage in turn, one matte and finely textured, one flat print, where
   the rig shows; it takes two 32-plane stacks of each at f/8 by itself (about 35 minutes).
3. Optional, if R3 is to be checked on a known edge: a razor blade laid flat with its edge across the
   view, one 5-minute sweep.

**For the rig lane, unattended once a target is placed** (house asleep, heater held as the owner's
standing hold, lamp warm-up as the calibration asks, camera off at the end and on any failure):

| Run | Target and placement | Gear | Plan | Exposure | Duration | What it decides |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | Flat matte sheet, square to the lens, height set so that it is in focus near 56 360 (the rig finds focus by a coarse sweep, then centres the plan on the best plane) | the scarab stacks' body, lens, converter; four-shot | 30 planes, step 6, centred on best focus (about 56 270 to 56 450) | ISO 100; 1/2 s at f/8, 1 s at f/11 (the print sweeps' pair) | two sweeps, about 12 minutes | The lens's measured transfer and cutoff at 56 360 (R1 rows, R2's table, R4's zones), model-free: the cube-root zero and the ring of least through-focus width. Says whether green's own fit (0.434-0.454 here) or the DERIVED 0.41-0.43 is right, and so how far D and the review's arm G sit from the physics. Check B's threshold on a target with nothing past the cutoff. |
| S2 | The same sheet, moved so it is in focus near 59 800 | as S1 | 30 planes, step 6, about 59 710 to 59 890 | as S1 | about 12 minutes plus the move | The same at 59 800, and so the focus slope of the cutoff between the two positions (the store's focus key: bin or interpolate, and over what span). |
| S3 | Second subject: a matte, finely textured specimen (not glossy, no hard glints), its in-focus span set to cover 56 220 to 56 500 | as S1, f/8 | two stacks back to back, 32 planes, step 9 (as B5 and B6) | ISO 100, 1 s, no ladder | about 9 minutes each, 18 in all | Whether green's own fit at this gear and focus is the same on a different subject within the repeat noise (4.4 % per eight-tile stack, the review). If yes, a store per gear is admissible under the review's admission rule; if no, there is no store to build. Each stack needs at least 16 usable tiles and 8 power-effective ones. |
| S4 | Third subject: a flat print (fine text or a noise pattern) at the same span | as S3 | as S3 | as S3 | 18 minutes | As S3, on a subject whose spectrum is close to the power-law object model, and a second check of S1's flat-target value at an ordinary stack's settings. |
| S5 (optional) | A razor blade edge-on, flat, in focus near 56 360 | as S1, f/8 | 30 planes, step 6 | ISO 100, 1/2 s | about 6 minutes | The system's edge spread at the product stack's lens state, measured: R3's "true model" (today a closest-focus table scaled to 0.42) and its ring bound on a known edge, not on glints of unknown profile. |

- Total about 1 h 20 min of rig time plus the owner's four placements. The disk need is small (S1, S2
  and S5 at 30 planes; S3 and S4 at 32).
- After it: run R1 step 3 (the row's two estimators) on S1 and S2, R2's table and R4's zones on the same
  sweeps, and this lane's probe (`STREHL_RESTORE_GEAR_PROBE`) with the lowered floor on S3 and S4
  against S1. Only then can a store be designed again.

### Commits of round 4

- a9ccc63ff: the review merged (git's message).
- aeeb7a766: switch 1, `STREHL_RESTORE_STORED_WHEN_SHORT`.
- fc8b98a5f: switch 2, `STREHL_RESTORE_BLEND`.
- 0f7cb037a: switch 3, `STREHL_RESTORE_CUTOFF_CHECK`, with the desktop's Checks line.
- The record of this round, `scripts/floor.py`, `round4.sh`, `measure4.py`, `table4.py`,
  `results/round4/` and the pictures (record).

### Labels (round 4)

| Claim | Label |
| --- | --- |
| Three switches built behind default-off switches, tests seen failing first, then passing | VERIFIED |
| Off byte-identical on 13 masters, GPU and CPU fold on the product stack | VERIFIED |
| The check flags the plants (A 1.12 and 1.21; B 2.12 at 0.371) and passes the stored 0.464 | MEASURED |
| Off the grid floor, green near 59 800 reads 0.394-0.410, red 0.362-0.370 with step 7's window | MEASURED (offline, verified ports) |
| Green's own fit 0.95-1.04 (59 800) and 1.01-1.11 (56 360) of the DERIVED physical cutoff | MEASURED against DERIVED |
| Switch 2 alone lifts the deep f/8 stacks 4-11 % and crosses today's ring bound on each; eases the green scarab | MEASURED |
| Switch 2 alone on B5/B6: detail over noise 0.95 / 0.93 / 0.90 of today's | MEASURED |
| Switches 1+2 restore B5, B6, B7, B2 within today's ring; flat tiles and ground unchanged | MEASURED |
| Switches 1+2 beat a blind mask matched in noise (1.10 / 1.21 / 1.39) | MEASURED; the gate may explain it (ARGUED) |
| The rig request and what each run decides | ARGUED |

## R5. Round 5: the candidate for short stacks

The reviewer's second pass (`reviews/restore-gear.md`, "Second pass", branch `impl/review-gear` at
ad383c56f, merged here) found the three switches do what was asked and switches 1 and 2 on short stacks
an honest candidate to show, not yet a candidate default. The root's ruling: remove what stands in the
way, each piece its own commit with a failing test first, off byte-identical on the 13 masters.

### The candidate: one switch

`STREHL_RESTORE_STORED_WHEN_SHORT=on` (default off) is the candidate. A stack with 1 to 7 usable
in-focus tiles is restored on a screened stored cutoff of its gear with a blend transfer of 1; a stack
with 8 or more is today's, byte for byte (shown on the standing stacks below); with no usable tile, or
no screened stored fit, or no record, it is not restored and the log says why.
`STREHL_RESTORE_BLEND=one` and `=floor` are experiment arms only; `STREHL_RESTORE_CUTOFF_CHECK=on` stays
a separate diagnostic.

| Piece | Commit | What |
| --- | --- | --- |
| 1 | e4e2887d8 | The blend transfer of 1 on the short path only (`gear_rules::blend_is_one`). |
| 2 | e8434407a, corrected f1288bc53 | The screen, at write and at read; the candidate's focus window 1 000 units. |
| 3 | b492e7771 | The value a short stack used is recorded with the stack and read again on every later render. |
| 4 | 4044d051e | Check A exempt at the grid's ends; the Checks line in plain words. |
| 5 | 898bbb168, ddad2b2a1 | The experiment arm `STREHL_RESTORE_BLEND=floor` (the measured transfer held at no less than 0.95); a dead-code fix. |

Failing tests first, each seen failing then passing (`results/round5/logs/keep-r5-fail*.log`):
`blend_is_one`; `screen`, `effective_tiles`, `at_grid_end`, `nearest_screened`; a short stack reading
its record, not the store; check A at the grid's end and the desktop's plain words; the floor arm; green
near the floor kept. Final state: `cargo test --locked -p strehl-cli --lib -- optical_restore` 38
passed; `cargo test --locked -p strehl-ui --bins -- cutoff_check specular_subject run_record
region_provenance` 16 passed, 1 ignored; clippy (`-D warnings`) nothing in the changed files (earlier
findings elsewhere remain); `cargo fmt --check` clean on the changed files. VERIFIED.

### Where the value used is recorded, and what a cleared cache does

- **Where:** `optical-restore-choices.json` beside the store (`optical-cutoffs.json`) in the engine's
  cache folder: `STREHL_CACHE_DIR`, else `%LOCALAPPDATA%\strehl\warpmaps`, which the desktop shares with
  the CLI. One record per capture folder and system model: the green cutoff used, the stored fit it came
  from (capture and focus), the build and the time. Not in the capture folder (read-only) and not in the
  store's own file.
- **A later render** of the same stack finds its record and takes that value; it does not read the store
  at all. The log: "RECORDED for this stack by an earlier render (<path>): the STORED fit of <capture>
  (focus ..., this stack ...), because only N usable in-focus tiles ...; the store is not read again;
  blend transfer 1".
- **A cleared cache** (or the stack's first render): the value is taken afresh from the screened store
  and recorded. The log: "... taken afresh from the store (no record of an earlier render of this stack:
  its first render, or the cache was cleared), recorded for later renders of this stack (<path>)".
- **Not covered:** the desktop's library keeps a run's outputs, not the engine cache; clearing the cache
  loses the record. Keeping it with the library run (the run's own folder) is the desktop's step, not
  built here.

### The screen (`gear_rules::screen`)

A measured joint fit is stored under the switch only if it passes, with the screen recorded beside it;
the short path reads only records that passed the current screen (never a seed, never a record written
without one), within 1 000 focus units (today 16 000; the cutoff moves 1.4 to 2.6 % per 1 000 units on
this lens, review). Off, the store is written and read exactly as today.

| Rule | Threshold | The figure behind it |
| --- | --- | --- |
| Joint green fit at the grid's end | within two steps (0.008) of 0.400 or 0.900 | a value there is the grid, not a measurement (the review) |
| Green's own fit at the ceiling | within 0.008 of 0.900 | no roll-off measured (the green scarab and the ladder read 0.900); near the floor green can be interior (six stacks at 0.400-0.408 near 59 800, unchanged with the floor at 0.30: the review) |
| Red's own fit over green's | over 1.10 | diffraction gives 0.89; clean stacks 0.94-1.04; B5 today 1.30 and B1 1.18 (contaminated references) |
| Effective tiles by power, (sum p)^2 / sum p^2 of each tile's green reference power in 0.20-0.45 cycles/px | under 8 | round 3: green's left-out errors within 4.2 % from 8 up; the 8-tile stacks read 3.1-4.5 |
| Green reference signal-to-noise from the fitted cutoff to 0.47 cycles/px (check B) | over 1 | diffraction passes nothing above the true cutoff (the review); weak when the fit is near 0.47 (few bins) |

**False rejections on the rich stacks** (`scripts/screen_offline.py`, every round 2 probe;
`results/round5/ screen-offline.txt`): none. All 12 rich f/8 stack arms pass (product, g, butterfly,
held, furnace, dense 1 to 4; 13 to 65 tiles, 8.7 to 54 effective tiles). Every stack with 8 tiles or
fewer fails (3.1 to 4.5 effective tiles; B5 and B1 today also on red over green). The f/5.6 green scarab
and ladder fail as today (their fit runs to the ceiling; today does not store them either). MEASURED
(offline, the engine's fits); the engine's own verdicts on the renders below.

- **The store's file:** the screen is an optional field, absent and not written when there is none, so a
  record written without the switch is today's byte for byte; an older build reading a record with it
  ignores the field (`the_store_stays_readable_by_an_older_build`). An older build that rewrites the
  store drops the field; those records are then not read by the candidate until a render measures them
  again (the safe direction). VERIFIED (tests).

### The check

- **Check A** does not apply when green's own fit sits within two steps of the grid's floor or ceiling,
  and says why ("green's own fit 0.900 sits at its grid's end, so it measures no cutoff"). The false
  alarm the review found (the green scarab under windows-first, the ladder) cannot occur. VERIFIED
  (test).
- **The Checks line** is one plain line, for example: "Lens value: the saved value is 11 % below what
  this stack shows, so it may be over-sharpened. Look at edges and glints, and check that the lens,
  converter, aperture and focus are as recorded." or "Lens value: the saved value is 27 % above what
  this stack shows, so it was restored more gently than it could be. Check that the lens, converter,
  aperture and focus are as recorded." The line is marked for a look. VERIFIED (desktop test).

### Evidence (item 5)

Build `strehl 0.1.0-alpha.6 (ddad2b2a1e39)`, `cargo build --release --locked -p strehl-cli --bin
strehl`, exit 0, "Compiling strehl-cli", `strehl.exe` `d86247f68ddd8cde...`; renders `scripts/round5.sh`
through `render.py` (as before; the quiet flag absent throughout, `Wow.exe` not running at any start, a
store or a choices record only as a copy into each render's fresh cache); measures
`scripts/measure_r5.py` (`results/round5/evidence.txt`, `evidence.json`), log lines
`results/round5/lines.txt`. 49 renders and 4 with the final build, every exit 0, every capture listing
unchanged (`results/round5/renders.txt`). The final build after the screen's correction, `strehl
0.1.0-alpha.6 (f1288bc533d1)`, `11ef2bd02d455961...`, gives the same bytes on the four it was checked
on: product off and on `8a3fde3a`, B5 under windows-first off `ddec7534`, B6 on the product's store
`08dde7c0`. No timings.

**Off is today, and on is today for every stack that passes the tile limit (VERIFIED).** Off, the 13
masters: product `8a3fde3a` GPU and CPU fold, butterfly `3b5c42fe`, green scarab `7b7dcaf4`, ladder
`cb15f642`, g `327e359d`, B1 `90d97929`, B5 `5b975253`, B6 `4fda7045`; windows-first B5 `ddec7534`, B6
`bb75ee66`, B7 `65991461`, g `433ac528`. On (with the check), the standing and passing stacks: product,
butterfly, scarab, ladder, g, g windows-first, B5 and B6 today: the same bytes. At write time the
engine's screen kept the product (20.4 effective tiles, red 0.97 x green, signal past the cutoff -0.07)
and g (8.8, 0.95, -0.04), and refused B5 today ("red's own fit is 1.30 x green's; 4.5 effective tiles")
and B6 today ("3.7 effective tiles"): what the offline screen predicted.

**The record (item 2), B6 under windows-first (VERIFIED):**

| Render | Store copied in | Record copied in | Taken | Master |
| --- | --- | --- | --- | --- |
| first | the product's (screened) | none | 0.464 afresh, recorded | `08dde7c0` |
| again | today's own store (B5 0.572, B6 0.480, unscreened) | the first's | 0.464 RECORDED | `08dde7c0` |
| again | g's (screened, 0.452) | the first's | 0.464 RECORDED | `08dde7c0` |
| cache cleared | today's own store | none | none screened: not restored, said why | `bb75ee66` (round 5's) |
| cache cleared | g's | none | 0.452 afresh | `75ae4948` |

So once recorded, the store's content does not reach the picture; after a cleared cache the value is
taken afresh and the log says so. The review's x1.85 (B6 on B5's contaminated 0.572) can no longer
happen: that fit is not stored, and an unscreened one is not read.

**The short stacks** (the stored cutoff with the blend transfer at 1; against the same capture's
unrestored render under the same gate; ring = R3's reading 2; the review's ring bound is today's own
value):

| Stack (usable tiles) | Gate | Store P: green 0.464 (product) | Store G: green 0.452 (g) | Today |
| --- | --- | --- | --- | --- |
| B5 (7) | windows-first | rise x6.91; ring 0.35 %; textured 1.14 / 1.37 / 1.61 / 1.63 | x8.20; 0.71 %; 1.15 / 1.40 / 1.70 / 1.76 | restored on its own 8 tiles, ring 1.82 % |
| B6 (7) | windows-first | x6.81; 3.38 %; 1.14 / 1.37 / 1.61 / 1.74 | x8.02; 3.95 %; 1.15 / 1.40 / 1.72 / 1.93 | restored, ring 7.1 % (round 4) |
| B7 (2) | windows-first | x6.10; 0.16 %; 1.17 / 1.41 / 1.69 / 1.99 | x7.35; 0.21 %; 1.18 / 1.45 / 1.79 / 2.19 | not restored |
| B2 (1) | windows-first | x5.80; 0.39 %; 1.18 / 1.40 / 1.65 / 2.09 | x6.75; 0.48 %; 1.19 / 1.44 / 1.76 / 2.32 | not restored |
| B7 (1) | today's | x6.41; 0.21 %; 1.19 / 1.42 / 1.71 / 2.13 | x7.80; 0.31 %; 1.19 / 1.47 / 1.82 / 2.32 | not restored |
| B2 (1) | today's | x4.93; 0.39 %; 1.19 / 1.41 / 1.67 / 2.04 | x5.86; 0.49 %; 1.19 / 1.44 / 1.77 / 2.25 | not restored |
| B5, B6 (8) | today's | today's (passes the limit) | today's | today's |
| g (13) | both | today's | today's | today's |

- In every arm smooth tiles read 1.000 and ground tiles 1.000 to 1.016 at ring 3; the ground's mean,
  spread and row banding equal the unrestored render's (`results/round5/ground-*.json`). The ring stays
  under today's ring on the same stacks (B5 0.35-0.71 % against 1.82 %; B6 3.4-4.0 % against 7.1 %). The
  cutoff check reads 0.97 to 1.00 and nothing past the cutoff in every arm (`check=ok`). MEASURED.
- **The remaining uncertainty is the store:** the two plausible screened stores (the only screened fits
  of this gear within 1 000 units) give a designed green rise of x4.9 to x6.9 (P) and x5.9 to x8.2 (G),
  1.16 to 1.20 times higher on G for the same stack, and textured ring 3 up to 6 % higher. Before
  screening and recording the review measured x1.85 to x6.9 on one stack. Every design is over the Safe
  budget at the widest target, as today's passing stacks are: the target, not the store, sets the lift
  (R3). MEASURED (logs).
- **The worst places** (the review's windows; the rim measure of its `findplace.py`: pixels 1-6 px
  outside the subject mask darkened by more than 5 % of the local level, and the 1st percentile of the
  change):

| Place | Today (restored on today's plan) | Candidate, store P | Candidate, store G |
| --- | --- | --- | --- |
| B5 lamellae (y 5936, x 5463) | 117 of 16 855 band pixels, 1st percentile -0.038 | 338 of 17 128, -0.099 | 352, -0.109 |
| B7 head edge (y 4691, x 8210), windows-first | not restored (0) | 2 289 of 25 966, -0.096 | 2 762, -0.106 |
| B7 head edge, today's gate | not restored (0) | 2 335 of 25 963, -0.097 | |

  So at its worst places the candidate's dark rim is about three times today's in count and two and a
  half times as deep at B5's lamellae (where today's restoration is gentler, its own cutoff 0.572); at
  B7's head it is new, because today does not restore B7. MEASURED. Pictures (400 px, letters only):
  `pictures/r5-b5-lamellae-today-r5-P-G.png` (A today, B round 5 unrestored, C candidate on P, D on G)
  and `pictures/r5-b7-head-r5-shipped-P-G.png` (A round 5 unrestored, B as shipped, C candidate on P, D
  on G). What I see (ARGUED): at B5's lamellae C and D carry a thin dark line along each lamella edge
  that A shows faintly; the scale texture is crisper in C and D than in B.

### The floor arm (rendered once, as asked)

`STREHL_RESTORE_BLEND=floor` (the measured transfer held at no less than 0.95), against today and the
unrestored render of the same capture (`results/round5/floor-*.txt`):

- **Green scarab:** ring 19.3 % to 6.4 % (the same as `=one` in round 4); textured tiles 0.99 / 1.00 /
  1.00 / 1.00 of today; smooth 0.90 / 0.92 / 0.94 / 0.98 and ground 0.92 / 0.90 / 0.91 / 0.98 of today:
  the over-lift that the one bright tile caused is gone, the texture's lift kept. MEASURED.
- **Product stack (deep, measured 1.07):** the master is today's `8a3fde3a` byte for byte: the floor
  does nothing where the measured transfer is over 0.95. VERIFIED.
- So the floor takes the scarab's gain alone and leaves the deep stacks as today, as the review argued.
  It is an experiment arm here, not offered.

### The timing (prepared, not run)

`scripts/timing.py`, on the model of gate-windows' (`--repeats 3` by default; the GPU lock for the whole
run; it stops at any keyboard or mouse input or `Wow.exe`):

    python experiments/frontier-impl-2026-12-10/restore-gear/scripts/timing.py <strehl.exe> --store experiments/frontier-impl-2026-12-10/restore-gear/results/round5/store-product-screened.json

- Two stacks: the product stack (typical: passes the limit; on adds only the screen and the store write)
  and B7 (short: today not restored; on restores it on the stored cutoff). Both render passes (the whole
  `strehl stack` command with `STREHL_FOLD_TRACE=1`), GPU and CPU fold, switch off (A) and on (B),
  alternating, after one warm-up per cell. Each B cell's cache gets the screened product record before
  its warm-up, so later B renders of B7 read their record as the desktop's would.
- Duration on a quiet machine: about 35 minutes (an upper estimate from this round's renders under
  load).
- The added work, piece by piece (rule 51, DERIVED from the code): off, three environment reads per
  render. On, a passing stack: one radial sum of green's reference terms per usable tile, on the pool
  after the fold (as the probe's), the screen (a few sums) and one small JSON write; nothing per frame,
  nothing per site, nothing on the fold's thread. On, a short stack: the restoration itself, which today
  does not run (the feature's irreducible work), and two small JSON reads and a write.

### The rig request, corrected by the review

**For the owner, in three lines:**

1. Lay a flat matte sheet printed with a fine noise pattern (no gloss) on the stage, square to the lens,
   at each of two heights the rig shows; the rig sweeps focus through it at f/8 and f/11 by itself
   (about 30 minutes).
2. Put one other specimen on the stage, matte and finely textured, where the rig shows; the rig takes
   two 32-plane stacks of it at f/8 (about 20 minutes).
3. Then put the green scarab back as it was for the stacks of 11 December; the rig takes one 32-plane
   stack (about 10 minutes). Optional: a razor blade edge-on for one 5-minute sweep, if R3 is to be
   checked on a known edge.

**For the rig lane, unattended once a target is placed** (house asleep, the owner's heating hold, the
lamp warm-up as the calibration asks, camera off at the end and on any failure):

| Run | Target and placement | Gear | Plan | Exposure | Duration | What it decides |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | The noise-pattern sheet, square to the lens, height set so that it is in focus near 56 360 (a coarse sweep finds focus; the plan is centred on the best plane) | the scarab stacks' body, lens and converter; four-shot | 30 planes, step 6, about 56 270 to 56 450, as a plan-kind stack | ISO 100; 1/2 s at f/8, 1 s at f/11 | two sweeps, about 12 minutes | The lens's transfer and physical cutoff at 56 360, model-free (R1 step 3: the cube-root zero and the ring of least through-focus width; R2's table; R4's zones). Whether green's own fit (0.434-0.454 here) or the DERIVED 0.41-0.43 is right, and so how far the stored 0.464 sits from the physics. S1's f/8 planes are also an ordinary stack of a flat print at this gear: rendered through the probe, they stand for the former S4. |
| S2 | The same sheet at a second height, in focus near 59 800 | as S1 | 30 planes, step 6, about 59 710 to 59 890 | as S1 | about 12 minutes plus the move | The same at 59 800, and so the cutoff's focus slope (the store's focus key and window). One height cannot serve: a sheet is sharp at one lens position; a tilted sheet would tie focus to field position. |
| S3 | A second subject, matte and finely textured, its in-focus span set to cover 56 220 to 56 500 | as S1, f/8 | two stacks back to back, 32 planes, step 9 (as B5 and B6) | ISO 100, 1 s, no ladder | about 18 minutes | Whether the stored cutoff is a property of the gear: green's own fit (and the joint fit) on S3 against S1's sheet and against the scarab, within the repeat noise (4.4 % per eight-tile stack). Each stack needs 16 or more usable tiles and 8 or more effective tiles. |
| S3c | The green scarab, placed as on 11 December | as S3 | one stack, 32 planes, step 9 | as S3 | about 9 minutes | The same-session control the review asked for: without it a difference between S3 and the scarab is subject or session. |
| S5 (optional) | A razor blade edge-on, flat, in focus near 56 360 | as S1, f/8 | 30 planes, step 6 | ISO 100, 1/2 s | about 6 minutes | The system's edge spread at this lens state: R3's "true model" (today a closest-focus table scaled) and the ring bound on a known edge. R3's, not R1's. |

- About 1 h 10 min of rig time and four placements by the owner (two heights of the sheet, the specimen,
  the scarab). The former S4 (a flat print stack) is dropped: S1 is that stack.
- After it: R1 step 3 on S1 and S2; the probe (`STREHL_RESTORE_GEAR_PROBE`) and the screen on S1's f/8
  planes, S3 and S3c; only then a decision on whether stored fits from ordinary stacks may serve other
  subjects.

### What stands between the candidate and a default

- The rule 51 timing (prepared above, not run).
- The owner's look at the two worst places: a dark rim on B5's lamellae about three times today's.
- The store's spread: x4.9 to x8.2 designed rise across the two plausible screened fits; both are joint
  fits 5 to 13 % above the DERIVED physical cutoff. The flat-target sweep (S1) says which value is
  right.
- One gear, one subject: the screen's thresholds are set on one lens at f/8 and one specimen; S3 and S3c
  test the rest.
- The desktop: the record lives in the engine's cache; keeping it with the library run is not built.

### Commits of round 5

- ad383c56f: the review's second pass merged (fast-forward).
- e4e2887d8, e8434407a, b492e7771, 4044d051e, 898bbb168, ddad2b2a1, f1288bc53: the pieces above (code).
- The record of this round, `scripts/round5.sh`, `measure_r5.py`, `screen_offline.py`, `timing.py`, the
  render script's `CHOICES_IN`, `results/round5/` (with the screened stores and the record file) and the
  pictures (record).

### Labels (round 5)

| Claim | Label |
| --- | --- |
| One switch: stored cutoff and blend 1 on the short path only; passing stacks today's bytes (8 stacks) | VERIFIED |
| Off byte-identical on the 13 masters; the final build on four | VERIFIED |
| Tests seen failing first for every piece, then passing | VERIFIED |
| The record: B6 the same bytes on three stores once recorded; afresh and said when cleared | VERIFIED |
| The screen: no false rejection on the 12 rich f/8 stack arms; every thin or contaminated fit refused | MEASURED (offline) / VERIFIED (engine, 4 stacks) |
| Check A exempt at the grid's ends; the Checks line in plain words | VERIFIED (tests) |
| Short stacks: ring under today's, flat tiles and ground unchanged | MEASURED |
| Designed rise x4.9-x8.2 across the plausible screened stores | MEASURED (logs) |
| Rim at B5's lamellae about 3 x today's; new at B7's head | MEASURED |
| The floor arm: the scarab's ring 19.3 to 6.4 %, the product unchanged | MEASURED / VERIFIED |
| The added work for rule 51 | DERIVED (code); the timing not run |
| The rig request | ARGUED |

## R6. Round 6: before the timing

The reviewer's third pass (`reviews/restore-gear.md`, "Third pass", `impl/review-gear` at 02bca410b,
merged here): `STREHL_RESTORE_STORED_WHEN_SHORT` is fit for the rule 51 timing and then for the owner as
a candidate default. Two small things first, each its own commit; then the binary and the caveats.

### 1. Check A exempt at the grid's ceiling only (commit 5b14031b0)

Round 5 exempted check A within two steps of either grid end; near focus 59 800 green's own fit
(0.400-0.408) is interior, so A never applied to that family. A now stands aside only at the ceiling.
Test first, seen failing (`results/round6/logs/keep-r6-fail.log`: a stored 0.360 under an interior 0.404
must be flagged), then `cargo test --locked -p strehl-cli --lib -- optical_restore` 38 passed; clippy
nothing in the changed files; fmt clean. Renders with the switch and the check
(`results/round6/check-lines.txt`; every exit 0, capture listings unchanged):

| Case | What the check says | Master |
| --- | --- | --- |
| B5 under windows-first, the planted 0.399 | A: 0.448 is 1.12 x the given 0.399, OUTSIDE; `check=own-fit-1.12-of-cutoff-used` | `29c900be` (round 5's plant) |
| Held stack near 59 800, a planted 0.360 | A: 0.404 is 1.12 x, OUTSIDE (A applies again); B 1.40, OVER 1 | `681c6dc7` |
| Green scarab under windows-first | A not applicable: green's own fit 0.900 sits at its grid's ceiling; `check=ok` | `964ea7c6` (unchanged) |
| Ladder, today | A not applicable, the same; `check=ok` | `cb15f642` (unchanged) |

- VERIFIED. The check changes no pixel (the scarab and the ladder masters are today's).
- What it still cannot see: on that family a stored value 15 % under the joint fit (0.371) reads 0.404 /
  0.371 = 1.09, inside A's band, and B reads 0.72 (the review): a value low by up to about 10 % against
  green's own fit passes both. DERIVED.

### 2. Which render paths see the store and the record (from the code; no change made)

The store (`optical-cutoffs.json`) and the record (`optical-restore-choices.json`) live in the engine's
cache root, `STREHL_CACHE_DIR`, else `%LOCALAPPDATA%\strehl\warpmaps` (`align_cmd.rs:2410`).

| Path | Cache it uses | Sees the store and the record | The switch reaches it |
| --- | --- | --- | --- |
| CLI `strehl stack` (merge) | `STREHL_CACHE_DIR`, else the default root | yes | from its environment |
| Desktop render (`jobs.rs` `render_command`: `strehl stack`) | `STREHL_CACHE_DIR` set to the default root (`jobs.rs:707-726`) | yes, the shared one | **only as the engine's default**: the desktop removes every inherited `STREHL_*` variable (`remove_experimental_overrides`, `jobs.rs:1143`) and passes only its own settings |
| Desktop develop and export (`development-job.rs`, `strehl_edit`) | none: they work in process on the render's linear master | not needed: they inherit the restoration the render applied | not applicable |
| Capture-time stacking (`capture-follow.rs` `strehl follow`) | the default root (`capture-follow.rs:811`) | yes, the shared one | as the desktop render: overrides removed |
| `strehl session stack` (`session-cmd.rs:271`; the desktop's opt-in session worker, `jobs-session.rs`) | its own `<out-dir>/cache` | no: an empty store, so a short stack is not restored | from its environment |

- So the path the owner's photographs take (the desktop render, then develop and export of its master)
  sees the shared store and record. What it cannot do is turn the switch on: the desktop strips
  `STREHL_*`. The candidate therefore reaches the owner's photographs only when it becomes the engine's
  default (the root's step after the timing), or through a desktop setting; a setting is more than a few
  lines (a field in `RenderSettings`, its environment mapping and its tests), so it is not made here.
  VERIFIED (code).
- `strehl session` renders take a value afresh from an empty store, as the review found; the session
  worker is opt-in and not the owner's default path. Pointing it at the shared root would change where
  its warp map and journal live, so it is left.

### 3. The binary and the timing

- Binary: `C:\strehl-scratch\impl\wt\restore-gear\target\release\strehl.exe`, built at the final head
  (`cargo build --release --locked -p strehl-cli --bin strehl`, exit 0, "Compiling strehl-cli"); `strehl
  --version` prints the head's hash. The worktree's `target` is left for the root.
- `timing.py` still matches the switches: arm B sets `STREHL_RESTORE_STORED_WHEN_SHORT=on` and nothing
  else; the store it copies in (`results/round5/store-product-screened.json`) carries screen version 1,
  the version the build reads. The command (about 35 minutes, quiet machine; not run):

      python experiments/frontier-impl-2026-12-10/restore-gear/scripts/timing.py C:/strehl-scratch/impl/wt/restore-gear/target/release/strehl.exe --store experiments/frontier-impl-2026-12-10/restore-gear/results/round5/store-product-screened.json

### 4. The caveats to state with the candidate (as the review lists them)

- **The stored value is the joint fit, 5 to 13 % above the DERIVED physical cutoff** at this focus, as
  today's passing stacks' own values are; the flat-target sweep (S1) says which is right.
- **One subject, one lens:** every figure is the green scarab with the 100 mm macro and the 2x
  converter.
- **Two screen thresholds are fitted to that one subject:** red over green at 1.10 (clean 0.94-1.04,
  contaminated 1.18 and 1.30), and effective tiles at 8 (g passes at 8.8, by 0.8). The grid-end and
  signal-past-cutoff rules and the 1 000 unit focus window are earned.
- **Who can seed:** shown only for rich f/8 plan stacks (about 13 or more usable tiles of even power)
  within 1 000 focus units. f/5.6 has not been tested against the screen: the two f/5.6 stacks measured
  (scarab, ladder) fit at the ceiling and fail it, but the owner's store holds f/5.6 fits at 0.852 and
  0.876, inside the grid (corrected after the review's fourth read). A gear with no seed is never
  restored when short: it is written unrestored, as today, and the log says why. Each magnification the
  owner uses needs its own rich stack first.
- **The record lives in the engine cache:** a cache clear resets every short stack's value (the log says
  the value was taken afresh); `strehl session` renders use their own cache and are not restored when
  short; a recorded value is not retired when a better one exists (a version in the record is needed
  later).
- With the switch on, a measured fit that fails the screen is not stored, so a later stack whose own fit
  fails finds fewer records on today's stand-in path than today (the seeds still stand): the safe
  direction.

### Commits of round 6

- 02bca410b: the third pass merged (fast-forward). 5b14031b0: check A at the ceiling only (code). This
  record, `results/round6/` (record).

## R7. Rule 51: the root's timing of 2026-12-11

The root ran `scripts/timing.py` on an idle PC (no input for the whole run, no other build or render)
with `strehl 0.1.0-alpha.6 (2b3f35c1429a)` and `results/round5/store-product-screened.json`: three
alternating repeats per cell after one warm-up, A = off, B = `STREHL_RESTORE_STORED_WHEN_SHORT=on`, GPU
fold and CPU fold (`STREHL_GPU_FOLD=off`), `STREHL_FOLD_TRACE=1`. The root's summary is
`results/timing-root-2026-12-11.log`; the per-render logs and `timing.jsonl` were read with
`scripts/timing_read.py` (`results/timing-read.txt`). No new timing was taken. Every render exit 0;
masters: product `8a3fde3a` in both arms (today's); B7 `03505c09` off (today's, unrestored) and
`a13e6baf` on in every repeat.

| Stack, fold | A (off): mean [range] | B (on): mean [range] | B - A | The restoration's own time, `restore()`, mean |
| --- | --- | --- | --- | --- |
| Product (passes), GPU | 19.3 s [19.2-19.6] | 19.5 s [19.3-19.7] | +0.1 s | 1.93 s in A, 1.93 s in B |
| Product (passes), CPU | 67.2 s [67.1-67.3] | 67.0 s [66.4-67.4] | -0.3 s | 2.27 s in A, 2.17 s in B |
| B7 (short), GPU | 9.9 s [9.2-11.1] | 11.5 s [11.4-11.7] | +1.6 s (medians +2.0) | not run in A (refused); 1.93 s in B |
| B7 (short), CPU | 30.1 s [29.7-30.3] | 32.2 s [32.1-32.2] | +2.1 s (medians +2.0) | not run in A; 2.77 s in B |

(`restore()` is the engine's own elapsed time at the end of the restoration: from the tile spectra to
the last channel written, the chroma filter included; the sum of its traced phases agrees within 0.01
s.)

**Switched on and not triggered: no cost (MEASURED).** On the product stack the difference, +0.1 s on
the GPU fold and -0.3 s on the CPU fold, lies inside both arms' own ranges (0.4 s and 1.0 s wide), and
`restore()` takes the same time in both arms. The added work there (the screen: one radial sum per
usable tile and a few sums; one small store write) does not show.

**Triggered: the added time is the restoration the stack now gets (MEASURED on the GPU fold; explained
on the CPU fold).**

- GPU fold: B7 gains +1.6 s (mean; +2.0 s by medians, the A arm's one slow repeat at 11.1 s pulling its
  mean up), and its `restore()` takes 1.93 s: the same 1.93 s the product stack's restoration takes
  while passing the tile limit today. The short path's own steps (reading the record, about 1 KB) are
  not visible. So on the GPU fold the added seconds are the restoration's own work and nothing more.
  MEASURED.
- CPU fold: B7 gains +2.1 s and its `restore()` takes 2.77 s, 0.5 to 0.6 s more than the product's 2.17
  to 2.27 s. **Why:** the design, not the short path. Under the stored cutoff 0.464 with the blend
  transfer at 1, B7's three kernels come out at radius 32 / 32 / 32; the product's (its own fit, its
  measured blend 1.07) at 31 / 27 /
  8. The per-channel phase ("a channel's restoration, noise-gated, then the glint layer's tiles") is
     0.75 to 0.98 s for each of B7's channels and 0.33 to 0.34 s for the product's blue, whose kernel
     has a sixteenth of the taps. On the GPU fold the convolution's cost hides it. The review showed the
     short path's pixels equal the passing path's at the same cutoff and blend (B5: `0be77f7a` both
     ways), so the work is the same computation; a passing stack designed this strongly costs the same.
     MEASURED (phases, radii) / VERIFIED (equal pixels, review) / ARGUED (that a passing stack at the
     same design takes the same time).
- The added wall time is at most the restoration's time: +1.6 to +2.1 s against 1.93 to 2.77 s. The A
  arm already runs the fold's restoration work (half-stacks, depth, reference crops) and then refuses at
  the tile limit; B adds the restoration's write stage. Nothing per frame or per site changes: the fold
  traces of A and B carry the same steps.
- **What a further timing would need to show** to turn the CPU-fold point from argued to measured: a
  passing stack of the same frame size rendered with the same design (for example B6 today with
  `STREHL_OPTICAL_RESTORE_CUTOFF=0.4137,0.464,0.5338` and `STREHL_RESTORE_BLEND=one`), against B7 under
  the switch, `restore()` and per-channel phases equal within the scatter, CPU and GPU fold. About 10
  minutes.

**Verdict for rule 51: passes.** Off and on-not-triggered cost nothing measurable; triggered, the cost
is the restoration's write stage, 1.9 s on the GPU fold and 2.8 s on the CPU fold, which is what any
stack restored at that design pays today.

### What flipping the switch to on by default would involve (not done)

The owner's word is still to come, and this lane sits on gate-windows, which is not merged. In order:

1. **Merge order.** gate-windows to main first (its own default and timing), then this lane's code
   (e4e2887d8 to 5b14031b0), so the candidate lands on the gate it was measured with. Its evidence holds
   under both gates (round 5).
2. **The engine default.** In `merge_cmd/restore-gear.rs`, `stored_when_short()` returns on when
   `STREHL_RESTORE_STORED_WHEN_SHORT` is unset, `off` keeps today's; `scripts/check-defaults.py`
   declares the new default; the module's doc and `restoration.md` (R1, the day-2 note) say so. The
   desktop needs no change: it strips inherited `STREHL_*` and so takes the engine's default (round 6).
   A desktop setting to turn it off is a separate, optional item.
3. **Tests that change.** The switch's parse test (unset now means on); nothing else in the
   restoration's tests, which call `choose_cutoffs_short` with the short path and the screen given
   explicitly. Re-run all of `strehl-cli` (the known 13 private-corpus failures excepted), `strehl-ui`'s
   optical-restoration tests and the clippy and fmt checks.
4. **Masters and freezes.** A render re-baselines only if it is short of usable tiles and its cache
   holds a screened record of the same gear within 1 000 focus units. With a fresh cache (every test,
   every lane harness, the byte-freeze suite's scratch cache) a short stack still finds no seed, so the
   13 masters and round 5's windows-first masters stay byte for byte; to be shown by one render each of
   product, butterfly, scarab and B5/B6/B7 with the default on. The byte-freeze suite
   (`tests/byte-freeze.rs`, `byte-freezes.tsv`) shares one scratch cache across its rows: any row that
   is short and follows a rich row of the same gear and focus would change; run the suite and
   re-baseline such a row with its reason, or give each row its own cache.
5. **The store written differently.** With the default on, measured fits that fail the screen are not
   stored (B5 and B6 today are refused) and stored records carry `screen`. The owner's existing store
   keeps its records; unscreened ones are not read by the candidate, so the owner's short stacks are
   restored only after a rich f/8 plan stack of the same gear and magnification has been rendered with
   this build. State this to the owner.
6. **Install and rollback.** Install the desktop and receiver with the new default; a rollback to an
   older build ignores the record file and drops `screen` from records it rewrites (the safe direction:
   the candidate then waits for a new seed).
7. **The owner's look**, with the caveats of round 6 section 4 and the pictures of rounds 4 and 5,
   before the install.

## R8. The flip: on by default (the owner's yes of 2026-12-11)

`STREHL_RESTORE_STORED_WHEN_SHORT` is on unless set to `off` (e2598b0d2). The parser takes the
default as an argument (`switch`, `parse_switch` in `merge_cmd/restore-gear.rs`);
`STREHL_RESTORE_CUTOFF_CHECK` stays off. The new test `a_short_stack_takes_a_stored_fit_unless_set_off`
failed on the old default and passes on the new (VERIFIED). `scripts/check-defaults.py` declares the new
default; its output differs from the parent's only in that row (it exits 1 before and after on its own
bookkeeping line, not on this row). The log line on the short path now says why the blend transfer is
1 instead of naming `STREHL_RESTORE_BLEND=one`, which was not set (7d219d0ec; B7's master unchanged,
`a13e6baf`). Users read one paragraph in `docs/ARCHITECTURE.md`, under the optical restoration
(4077baf30).

Checks (VERIFIED, each showing **Compiling strehl-cli**): `cargo test --locked -p strehl-cli --lib`
623 passed, 13 failed, the known private-corpus set (gatefloor, m194f, m194g); `cargo fmt -p strehl-cli
-- --check` and `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` report
nothing in the three files touched; both fail on other files of this branch (36 clippy findings, fmt
diffs in `image_out.rs`, `session-*.rs` and others), as before the flip. `strehl-ui` not touched.

### What does not change

`scripts/flip.sh`, `results/flip/renders.txt`, `results/flip/b7-lines.txt`. Build e2598b0d2 (release),
`render.py` as before: a fresh private cache per render, today's gate, the desktop's defaults.

| Render | Switch | Fold | Store in the cache | Master | Expected |
| --- | --- | --- | --- | --- | --- |
| product | unset (on) | GPU, CPU | none | `8a3fde3a`, `8a3fde3a` | `8a3fde3a` |
| butterfly | unset (on) | GPU, CPU | none | `3b5c42fe`, `3b5c42fe` | `3b5c42fe` |
| scarab | unset (on) | GPU, CPU | none | `7b7dcaf4`, `7b7dcaf4` | `7b7dcaf4` |
| product, butterfly, scarab | `off` | GPU | none | `8a3fde3a`, `3b5c42fe`, `7b7dcaf4` | the same |
| B7 (1 usable tile), the build before the flip (2b3f35c14) | unset (then off) | GPU | the product's screened fit | `03505c09` | today's |
| B7 | `off` | GPU | the product's screened fit | `03505c09` | today's |
| B7 | unset (on) | GPU | the product's screened fit | `a13e6baf` | round 5's sP-b7-A |
| B7 | unset (on) | GPU | none (fresh) | `03505c09` | not restored: no seed |

MEASURED: the standing masters are unchanged on both folds with the new default; `off` is the build
before the flip byte for byte on the three and on the short stack with a seed present; on, the short
stack takes the seed exactly as the candidate did in round 5, and with no seed it is not restored and
the log says so ("no stored fit can stand in: none of 0 stored fits"). No capture listing changed.

**The byte-freeze suite** (`crates/strehl-cli/tests/byte-freeze.rs`, release, under the GPU lock,
build e2598b0d2): all five freezes HOLD, 5 tests passed (MEASURED; `results/flip/freeze.txt`). Its rows are the
coffee-bean corpus, not a pixel-shift stack, so the restoration is not on by default there; each row
and pass renders with its own scratch folder (`strehl-freeze-<pid>-<row>-p<pass>`, the cache under
it), so no row can read a fit another row stored. Round 7's worry, a cache shared across rows, does not
hold. Nothing re-baselines.

**What re-baselines elsewhere:** only a render that is short of usable tiles and whose cache holds a
screened fit of its gear within 1 000 focus units. With a fresh cache (tests, lane harnesses, the
suite) that is none of the masters above.

### The owner's store, read only

`%LOCALAPPDATA%\strehl\warpmaps\optical-cutoffs.json`, read on 2026-12-12 at about 00:10, last written
2026-12-11 14:08; not copied, written or rendered against. Five fits, all ILCE-7CR, LensType3 33094
(FE 100mm F2.8 Macro GM OSS + 2X Teleconverter), diffraction model:

| f-number | Focus | Green | Tiles | Capture | Written by | Screen (offline, round 5) |
| --- | --- | --- | --- | --- | --- | --- |
| 5.6 | 58 375 | 0.852 | 155 | stack-1795860804269-14989 | desktop-f88d128f907bcfba | not screened; f/5.6, not measured here |
| 5.6 | 22 667 | 0.876 | 63 | stack-1796590004308-2293 | desktop-a75b291a2402a487 | not screened; f/5.6, not measured here |
| 8.0 | 22 657 | 0.632 | 53 | stack-1796648455445-2293 (the butterfly) | desktop-6daa4aee588b7990 | not screened; passes offline (bf-A: 19.2 effective tiles) |
| 8.0 | 56 490 | 0.452 | 13 | stack-1797014497191-1156 (g) | desktop-a0bfbfdf3e1a67af | not screened; passes offline (8.8 effective tiles) |
| 8.0 | 56 490 | 0.476 | 10 | stack-1797025787609-3769 | desktop-aadab551aec3e408 | not screened; not measured offline (10 tiles: every stack measured with fewer than 13 failed on effective tiles) |

No record carries `screen`: every one was written by a build without the candidate, and the short path
reads only screened records. So today a short f/8 stack near 56 360 or 59 800 finds no seed and is not
restored, as before the flip (VERIFIED from the file and `nearest_screened`).

What would seed it, rendered once by the installed new build (the root's decision, not done here; the
render replaces that capture's record with a screened one, `cutoffs::record` keeps one per capture):

- **Near 56 360:** the product stack `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919` (focus
  56 270, 33 tiles, 20.4 effective tiles, red 0.97 x green; the seed of rounds 5 and 6), or g
  `C:\strehl-scratch\impl\rig\caps\day2\stack-1797014497191-1156` (focus 56 490, passes by 0.8
  effective tiles). The product is the safer seed. The value a short stack takes is then the product's
  0.464 (or g's 0.452).
- **Near 59 800:** the held stack `C:\strehl-scratch\impl\rig\caps\day2\stack-1797021511920-643` (planned
  focus median 59 814, 65 tiles, 54.4 effective tiles, joint 0.436, passes offline) or the furnace stack
  `stack-1797021674712-643` beside it (59 814, 64 tiles, 53.7). Dense 1 to 4 (59 598 to 60 052, 17 to 22
  tiles) also pass offline; the held stack is the strongest.

These are offline screens of round 5 (`results/round5/screen-offline.txt`) under today's gate; the
engine's own screen on the product and g agreed with them (round 5). MEASURED offline, the installed
build's verdict UNVERIFIED until the render.

### Commits of the flip

- e2598b0d2: the default flip and its tests; `check-defaults.py`.
- 4077baf30: the paragraph in `docs/ARCHITECTURE.md`.
- 7d219d0ec: the short path's blend log line.
- This record, `scripts/flip.sh`, `scripts/locked.py` (the byte-freeze suite under the GPU lock) and
  `results/flip/`.

## R9. A second subject: the harlequin beetle (rig night 3)

Rig night 3 (`impl/rig-day2:experiments/frontier-impl-2026-12-10/rig-night3.md`) captured Acrocinus longimanus,
the middle of one elytron (matte, finely haired, no glints): four f/8, ISO 100, four-shot stacks of 32 planes at
step 9 over focus 62 599 to 62 878 (median 62 739), heater held. n1 `stack-1797077710177-12054` 1 s, n2
`stack-1797078314399-12054` 3.2 s, n3 `stack-1797078967033-12054` 1 s, n4 `stack-1797079348439-12054` 3.2 s
(`C:\strehl-scratch\impl\rig\caps\night3\`, read only). The focus is 6 379 units from the scarab's 56 360 and
2 925 beyond its nearest stacks (59 814): a second subject at the same gear and aperture, not at the same focus.

Build `strehl 0.1.0-alpha.6 (883a319ed9b8)`, release, `strehl.exe` SHA-256 `591017cb6854c7d6...` (the head; code
as 7d219d0ec). Renders: `scripts/night3.sh` through `render.py` (fresh cache per render, GPU lock per render,
below-normal priority, quiet flag absent, `Wow.exe` not running at any start; every capture listing unchanged).
Arm 1: each stack under today's gate (A) and windows-first (C), product defaults (short-stack rule on), a copy of the
owner's store as installed (SHA-256 `e5fb8436...`: his five unscreened fits and the two screened seeds, product 56 270
and held 59 814), the gear probe and the cutoff check (neither changes a pixel). Arm 2: the same with the restoration
off. Fits: `scripts/beetle_fits.py` (`results/night3/fits.txt`, `fits.json`; probes `results/night3/probes/`, the
engine's own rows `own.jsonl`); report lines `results/night3/lines.txt`. No timings.

### 1. The restoration on a second subject

Control first: the ports' `today` arm equals the engine's own rows on all 16 probes (8 scarab, 8 beetle). VERIFIED.

| Stack | Shutter | Usable tiles A / C | Joint A / C | Own R / G / B (A) | Green own, low+snr (A) | Effective tiles A / C | Screen A / C |
| --- | --- | --- | --- | --- | --- | --- | --- |
| n1 | 1 s | 135 / 106 | 0.468 / 0.464 | 0.400 / 0.420 / 0.720 | 0.406 | 106.4 / 84.7 | pass / pass |
| n3 | 1 s | 113 / 120 | 0.504 / 0.552 | 0.532 / 0.412 / 0.752 | 0.394 | 82.7 / 87.7 | fail: red/green 1.29 / 1.32 |
| n2 | 3.2 s | 115 / 96 | 0.464 / 0.464 | 0.400 / 0.408 / 0.728 | 0.394 | 84.9 / 72.3 | pass / pass |
| n4 | 3.2 s | 99 / 62 | 0.472 / 0.480 | 0.412 / 0.404 / 0.756 | 0.394 | 67.1 / 45.5 | pass / pass |

- **Against the physics.** The DERIVED physical green cutoff at 62 739 is 0.380 to 0.400 (restoration.md R1, its
  62 700 value). Green's own fit reads 0.404 to 0.420: 1.01 to 1.11 of it (both gates); with the floor lowered and
  R1 step 7's window, 0.394 to 0.406: 0.98 to 1.07. The scarab read 1.01 to 1.11 near 56 360 and 0.95 to 1.04 near
  59 800 (R4 item 4). MEASURED against DERIVED.
- **Against the scarab family's trend** (a straight line in focus through its eight rich stacks, residual sd 0.002 to
  0.007, extrapolated 2 925 units past its nearest cluster): green's own fit is predicted 0.379 (today and low arms;
  the today arm's scarab values near 59 800 sit on the grid floor) and 0.368 (low+snr). The beetle reads 1.07 to 1.11
  and 1.07 to 1.10 of those. The scarab's fitted slope (-7 to -9 % per 3 400 units for green) is steeper than the
  DERIVED physics' (about -4 % from 59 800 to 62 700), so the straight line under-predicts here; the DERIVED value,
  not the line, is the better yardstick at this focus. MEASURED (fits), DERIVED (trend, physics).
- **Repeatability on one subject.** Green's own fit: n1 against n3 -1.9 % (A) and -2.9 % (C); n2 against n4 -1.0 %
  and 0.0 %; low+snr -3.0 / -2.0 % and 0 / 0 %. The joint fit: +7.7 % (A) and +19.0 % (C) on the 1 s pair, +1.7 and
  +3.4 % on the 3.2 s pair, because of n3's red. MEASURED.
- **The joint fit is pulled up by blue.** Blue's own fit reads 0.716 to 0.812 against 0.47 for diffraction from
  green's; the joint fit (0.464 to 0.480 where it fits) is 1.16 to 1.24 of the DERIVED physics and 1.09 to 1.13 of the
  joint trend (0.425). The scarab's joint fits sat 1.08 to 1.25 of the DERIVED value near 56 360. MEASURED.
- **What it supports:** green's own fit tracks the DERIVED physical cutoff on a second subject as it did on the first,
  and repeats within 3 % on this one. **What it cannot:** whether a stored value transfers across subjects at one
  focus (none of the beetle's stacks is within 1 000 units of a scarab stack), nor whether the straight-line focus
  dependence holds; and it is one place on one specimen. ARGUED.

### 2. What the installed default does with them

No seed lies within 1 000 units of 62 739 (the owner's screened seeds are at 56 270 and 59 814), but none is needed:
every beetle stack has 62 to 135 usable tiles and is restored on its own measurement.

- n1, n2, n4 (both gates): the joint fit, cutoffs R/G/B 0.414-0.428 / 0.464-0.480 / 0.534-0.552, relative residual
  0.024 to 0.038, then **stored** with the screen passed ("stored for stacks that cannot measure it ...; screened:
  106.4 effective tiles, red 0.95 x green ..."). Cutoff check: A not applicable (own fit); B no bin or pooled 0.00
  to -0.01, at most 1.
- n3 (both gates): the joint fit's residual is 0.069 / 0.075, over 0.05, so **green's own fit** is used, 0.412 (A) /
  0.408 (C) ("one aperture does not fit the three reference channels ... joint green 0.504; per channel
  0.532/0.412/0.752; not stored").
- **As a seed:** if the owner renders n1, n2 or n4, his store gains a screened fit of 0.464 to 0.480 at focus 62 738
  for this gear. That is the joint fit, 1.10 to 1.18 of the same stacks' green own fit and 1.16 to 1.24 of the
  DERIVED physics; a short stack restored on it would read check A at about 0.84 to 0.91, mostly outside its band. The
  scarab's product seed (0.464) sits at 1.05 to 1.07 of its green own fit. So it would pass the screen and seed, but
  as a cutoff it is about 10 % higher than the product's seed is on its own subject: a usable seed by today's rules,
  not a good one. ARGUED from MEASURED.

### 4. The four-shot gate on this subject

| Stack | Today's gate: assembled / rebuilt / one-shot | Windows-first: assembled / rebuilt / one-shot |
| --- | --- | --- |
| n1 1 s | 30 / 2 / 0 | 30 / 2 / 0 |
| n3 1 s | 32 / 0 / 0 | 32 / 0 / 0 |
| n2 3.2 s | 31 / 1 / 0 | 31 / 1 / 0 |
| n4 3.2 s | 28 / 4 / 0 | 29 / 3 / 0 |

Every rebuilt group was refused for "offsets do not cover the four CFA parities" (a shot slipped by a whole photosite)
and rebuilt from measured positions. No group falls back to one shot under either gate, against 7 to 10 of 32 on the
scarab's 1 s stacks under today's gate (pair.md). Under windows-first every group is placed from its own windows.
MEASURED (`four-shot groups` lines). What the picture gains is in item 3's table (C over A).

### 3. The exposure pair on a second subject

`scripts/beetle_pair.py` (lane pair's `masters.py`, unchanged but for its scratch path; `results/night3/pair.txt`,
`pair.json`; tiles `results/night3/tiles/`, chosen once on the four default renders under today's gate before any
ratio was read: 604 subject tiles, of which 201 dark, 201 smooth (the flat-ROI class) and 61 lit texture are kept).
Geometry against n1-A: affine rms 0.02 to 0.10 px, 150 of 150 points; exposure scales 0.99 to 1.01 (1 s) and 3.08 to
3.20 (3.2 s). Masters: `results/night3/renders.txt`.

**Controls, first** (all on today's 1 s pair):
- Noise plant on smooth tiles reads 1.037 / 1.185 / 1.489 / 1.804 against 1.037 / 1.181 / 1.497 / 1.799 expected;
  cross power unmoved (1.000 / 1.000 / 1.009 / 1.069). On texture 1.013 / 1.029 / 1.099 / 1.636 against 1.014 /
  1.035 / 1.093 / 1.646. The blur plant's cross power falls 0.896 / 0.505 / 0.188 / 0.038 (the scarab's instrument
  read 0.867 / 0.465 / 0.180 / 0.034). MEASURED.
- **The flat-ROI control:** on smooth tiles the restoration leaves detail at 1.000 / 1.008 / 1.003 and noise at 1.025
  / 1.015 / 0.995 (1 s, rings 1 to 3): its gate is closed there. At 3.2 s it opens a little: 1.036 / 1.062 / 1.056,
  noise 1.06 to 1.08. MEASURED.
- **The null fails in rings 1 and 2.** Arm (n1, n2) against arm (n3, n4), each one 1 s and one 3.2 s capture, should
  read 1: it reads noise 0.50 to 0.55 in rings 1 and 2 on dark tiles, 0.89 in ring 3, and 1.01 to 1.11 on smooth
  tiles; detail 0.93 to 0.99 on texture. Something other than noise differs between n1 and n2 more than between n3 and
  n4, at low frequencies. The depth maps show a steady focus creep of 5 to 7 lens units per stack (0.5 to 0.7 of a
  plane; sharp depth 136 units), and the members' stillness is 0.11 to 0.19 px rms in all four: neither explains it.
  So arm-level noise in rings 1 and 2 is not read below; ring 3 carries about 10 % either way. MEASURED; cause
  UNVERIFIED.

**Noise, 3.2 s over 1 s** (noise power, dark tiles, rings 1 to 3; matched tone):

| Measure | Today's gate (A) | Windows-first (C) | A, restoration off | C, restoration off |
| --- | --- | --- | --- | --- |
| Arm level (n2, n4) over (n1, n3) | 0.54 / 0.41 / 0.36 | 0.49 / 0.41 / 0.35 | 0.45 / 0.38 / 0.32 | 0.45 / 0.39 / 0.32 |
| Pair 1-2 alone (n2 over n1, against n3 and n4) | 0.36 / 0.37 / 0.36 | 0.39 / 0.37 / 0.35 | 0.45 / 0.38 / 0.31 | 0.45 / 0.38 / 0.28 |
| Pair 3-4 alone (n4 over n3, against n1 and n2) | 0.52 / 0.61 / 0.35 | 0.62 / 0.65 / 0.34 | 0.52 / 0.60 / 0.37 | 0.57 / 0.60 / 0.38 |
| Smooth tiles, arm level | 0.71 / 0.60 / 0.59 | 0.73 / 0.60 / 0.59 | 0.70 / 0.54 / 0.51 | 0.71 / 0.55 / 0.51 |

- In ring 3 both pairs agree: 0.28 to 0.38 on dark tiles (0.34 to 0.38 as installed), against 0.31 for the light alone (1 / 3.2) and the scarab
  pair's 0.32 to 0.36 (restore-bright.md section 4). Unlike the scarab, no 1 s group here falls back to one shot,
  so none of the advantage comes from fallbacks. MEASURED.

**Detail, 3.2 s over 1 s** (amplitude, textured tiles, rings 1 to 3; 95 % intervals in `pair.txt`):

| Measure | A (as installed) | C | A, off | C, off |
| --- | --- | --- | --- | --- |
| Arm level | 0.976 / 0.870 / 0.782 | 0.974 / 0.863 / 0.761 | 0.976 / 0.901 / 0.839 | 0.976 / 0.902 / 0.840 |
| Pair 1-2 alone | 0.961 / 0.817 / 0.751 | 0.953 / 0.804 / 0.732 | 0.943 / 0.794 / 0.687 | 0.944 / 0.795 / 0.688 |
| Pair 3-4 alone | 0.981 / 0.912 / 0.795 | 0.983 / 0.911 / 0.776 | **1.011 / 1.019 / 1.028** | **1.009 / 1.018 / 1.028** |
| Flat control (smooth tiles), arm level | 1.10 / 1.21 / 1.10 | 1.11 / 1.21 / 1.09 | 1.07 / 1.12 / 1.01 | 1.07 / 1.13 / 1.01 |

- **The pair is not repeatable for detail on this subject.** With the restoration off, pair 3-4 reads the 3.2 s
  capture equal to the 1 s (1.01 to 1.03, as the scarab's B7 did: 1.02 to 1.03), and pair 1-2 reads it 0.69 to 0.79
  in rings 2 and 3. The arm level averages the two. Whatever separates n1 from n2 is what the null sees. So this
  subject cannot say whether 3.2 s loses detail; pair 3-4 says it does not. MEASURED.
- **The restoration's decision and target in each:** every stack is restored on its own measurement, target Gaussian
  sigma 0.70 px; n1, n2, n4 on the joint fit (green 0.464 to 0.480), n3 on green's own fit (0.412 / 0.408). The lower
  cutoff gives n3 more gain, so with the restoration on, pair 3-4 drops from 1.02 / 1.03 to 0.91 / 0.80: the 1 s
  stack is lifted more because its cutoff is 13 % lower, not because it has more detail. MEASURED (the ratio) and
  ARGUED (the cause, from the designs in `lines.txt`).
- **At equal noise** (the 3.2 s arm through a blind unsharp mask until its ring-3 noise on texture equals the 1 s
  arm's): detail 1.12 / 1.41 / 1.57 (A), 1.12 / 1.41 / 1.56 (C), 1.14 / 1.59 / 1.89 (A off); pairs alone 1.08 to
  1.12 / 1.33 to 1.48 / 1.38 to 1.71. At the 1 s arm's noise on texture, the 3.2 s arm carries 1.3 to 1.9 times its
  detail in rings 2 and 3. Caveat: matched on texture, the masked 3.2 s arm is noisier on flat tiles (1.7 to 2.8
  times in rings 2 and 3), so "equal noise" holds where it was matched. MEASURED.
- **Clipping:** none. Every render reports 0.0000 % of sites clipped; 0 to 3 planned tiles near clipping (the 0.8
  test) at 3.2 s; samples over 4 x the local body level 0.18 / 0.37 / 0.37 % (R/G/B) at 3.2 s against 0.13 to 0.15 /
  0.31 to 0.35 / 0.22 to 0.26 % at 1 s. MEASURED.
- **The restoration against a plain mask** (each arm restored over the same captures unrestored, against the
  unrestored arm masked to the restored arm's ring-3 noise on texture): 1 s arm 1.065 / 1.041 / 1.109 (A) and 1.066 /
  1.042 / 1.115 (C): the restoration adds 4 to 11 % more detail than a plain sharpen at the same noise. 3.2 s arm
  1.043 / 0.947 / 0.949 (A), 1.046 / 0.956 / 0.956 (C): in rings 2 and 3, 5 % less than a plain sharpen. Ring 4 (1.6
  to 1.9) lies past the cutoff, where neither carries signal, and is not a finding. How it can be fooled: the
  restoration's noise gate keeps its lift off noise-like places, so part of the 1 s margin may be the gate. MEASURED.

**Against the scarab pair** (restore-bright.md section 4, pair.md): there the 3.2 s arm was refused the restoration
on clipped glints and read 0.89 to 0.91 of the 1 s arm's detail, and 1.02 to 1.03 with the restoration off on both;
its noise 0.33 to 0.36. Here, on a matte subject without glints, both arms are restored; the noise ratio is the same
(0.28 to 0.38 in ring 3); the detail ratio is 0.78 to 0.87 as installed but not repeatable between the two pairs, and
pair 3-4 with the restoration off reproduces the scarab's 1.02 to 1.03.

### 4. The gate: what the picture gains

Windows-first over today (`pair.txt`, rings 1 to 3): with the restoration off, detail 1.000 / 1.000 / 1.000 on
texture and noise 0.996 to 1.009 on every class, at both exposures: the gate changes nothing measurable on this
subject, as the group counts above say. With the restoration on, the 3.2 s arm reads 0.997 / 0.991 / 0.980 (n4-C's
cutoff 0.480 against n4-A's 0.472) and the 1 s arm's texture noise 1.12 / 1.03 / 1.00. MEASURED. So the second picture
is the installed default against the restoration off.

### 5. Pictures for the owner

Native pixels, 400 px, one display transform per picture, letters only, origins and shifts in the JSON beside each
(`scripts/crops_pair.py`: each capture placed by its fitted affine field to whole pixels, no resampling, and divided
by its exposure scale so every panel is in the 1 s render's units):

- `pictures/n3-1s-vs-3s.png` (x 5560, y 2744 on n1-A): A n1 at 1 s, B n2 at 3.2 s, C n4 at 3.2 s, all as installed
  (today's gate, restored). What I see (ARGUED): A is crisper in the hair edges than B and C, and B and C are cleaner
  in the dark ground between the hairs.
- `pictures/n3-default-vs-off.png` (same origin): A n1 as installed (restored), B n1 with the restoration off. What I
  see (ARGUED): A is crisper in the hairs and the fine debris, with no ring or halo at this size.

### Two things the figures raise

- **Blue's own fit (0.72 to 0.81) is not a measured cutoff.** Blue's pooled reference signal-to-noise is 0.09 to 0.24
  in 0.40-0.47 cycles/px and 0.02 to 0.12 past 0.47, and its spectrum has no cube-root zero: the fit runs up a noise
  floor. A joint fit of red and green alone reads 0.436 to 0.456 on n1, n2 and n4 (1.04 to 1.12 of green's own,
  1.09 to 1.20 of the DERIVED physics) against 0.464 to 0.480 with blue (`results/night3/channels.txt`). MEASURED.
- **n3's red is not a few tiles or a different plan.** On the 102 tiles n1 and n3 share, red's own fit reads 0.536
  on n3 and 0.400 on n1; without n3's five strongest red tiles it still reads 1.24 to 1.28 x green. n3's reference
  signal-to-noise is about half n1's in every channel (0.20-0.30 cycles/px: red 1.17 against 2.43, green 5.6 against
  12.0), so its red fit runs into the noise. Why n3's reference pairs are noisier is UNVERIFIED: its stillness (0.13
  px rms) is like n1's; the rig retook one of its groups.

## R10. Round 7: the shipped default through the owner's paths; the joint fit without a blind channel

The fifth review pass (`impl/review-gear` at 327727684, fast-forwarded here) corrects round 6: n1 is the only still
beetle stack; n2 to n4 are shaken along y in nearly every frame, so pair 1-2 compared a still stack with a shaken one
and the null check failed for that reason. The exposure result rests on n3 against n4. Green's own fit stands. Blue is
to be dropped from the joint fit only together with R3. No default changes in this round.

### A1. The desktop's own render of a short stack

A test desktop from the integration package `C:\strehl-scratch\impl\integration\c3\package\` (`desktop-5f7425b3e16f974a`,
candidate 3, the same engine as the installed `desktop-cff2da3d9855bc28`), headless, driven only by
`scripts/strehl-control.py` (`launch --wait`, `snapshot`, `call` with `start_stack`, `shutdown`, `screenshot`).
Isolation: the desktop finds its settings and the engine cache through `LOCALAPPDATA` (`strehl_cli::default_cache_root`,
`workspace-history.rs`, `capture-client.rs`), so the launch ran with `LOCALAPPDATA` set to
`C:\strehl-scratch\impl\restore-gear\desk\localappdata`, a separate catalog and output folder. That cache held a store
with exactly the two screened seeds, copied from this morning's read-only copy of the owner's store (product 56 270,
green 0.464; held 59 814, green 0.436). The owner's cache, settings and window were not opened or touched. B7's folder
listing was the same before and after. GPU lock held for the render (`scripts/gpulock.py`).

- The render's log: "Inherited STREHL_* overrides removed; STREHL_CACHE_DIR explicitly set to the shared engine cache
  C:\strehl-scratch\impl\restore-gear\desk\localappdata\strehl\warpmaps", then "cutoffs R/G/B 0.414/0.464/0.534: STORED
  fit of stack-1796903300319-8919 (focus 56270, this stack 56360; ...), because only 1 usable in-focus tiles, fewer
  than the 8 this stack needs ... (STREHL_RESTORE_STORED_WHEN_SHORT is on ...); blend transfer 1; taken afresh from the
  store". The record file gained B7's choice. VERIFIED.
- **Its master is `a13e6baf`, the CLI's** (round 5's sP-b7-A, the flip's f-b7-on, the rig's proof render). VERIFIED.
- **The Checks line on screen** (`pictures/r7-b7-desktop-checks.png`, the Stack tab of the reopened run, offscreen at
  1600 x 1000): "1 of 5 checks needs a look"; Optical restoration, marked for a look: "Restored with a stored lens
  cutoff (0.464 cycles/px from stack-1796903300319-8919, focus 56270; this stack 56360): this stack could not measure
  its own · 1 of 7 tiles measured (6 near clipping) · glints carried around the filter". The snapshot's
  `diagnostics.checks` carries the same row. VERIFIED.

### A2. Which store each render path reads

From the code (VERIFIED by reading) and the run above:

| Path | How it is started | Cache, and so the store and the record |
| --- | --- | --- |
| Desktop render (Stack tab, Render again, the queue) | `jobs::start_render` → `strehl stack` | `default_cache_root()` set as `STREHL_CACHE_DIR` (`jobs.rs:711`, `:726`): the shared one. Run above. |
| **Render after a capture** (stacking during capture) | `app-station-capture.rs:316` calls the same `start_render` | the same shared cache. The checker that runs while the capture is written (`strehl follow`, `capture-follow.rs:792`, `:811`) uses it too |
| CLI `strehl stack` | by hand | `STREHL_CACHE_DIR`, else the default root (`align_cmd.rs:2410`) |
| `strehl session stack` (the opt-in session worker, `jobs-session.rs:55`) | the Sessions view, never the capture | sets `STREHL_CACHE_DIR` to `<out-dir>/cache` before it stacks (`session-cmd.rs:271`): an empty store, so a short stack is not restored there |

- So **a short stack rendered during capture is restored exactly as when rendered later**: both are the desktop's
  `start_render` on the shared cache, and the first render records its value. The one difference is in time: if the
  stack's first render happens before any seed of its gear exists, it is written unrestored and nothing is recorded,
  and a render after a seed arrives is restored. ARGUED from the code; the desktop render above is that path.
- Round 6's table was right; the brief's "`strehl session` renders (the stacking during capture)" conflates the two:
  stacking during capture is not `strehl session`.
- **Proposal, not built** (it would change a default this round keeps): let `strehl session stack` read the restoration's
  store and record where the CLI would. In `session-cmd.rs`, before line 271 sets `STREHL_CACHE_DIR`, remember the
  root the session was started with, and let `cutoffs::store_path()` (`optical-cutoffs.rs:133`) read it:

  ```rust
  // session-cmd.rs, before the STREHL_CACHE_DIR override:
  std::env::set_var("STREHL_RESTORE_STORE_DIR", crate::align_cmd::cache_root());
  // optical-cutoffs.rs:
  pub(super) fn store_path() -> PathBuf {
      store_dir(std::env::var_os(STORE_DIR_ENV)).join(STORE_FILE)
  }
  fn store_dir(given: Option<std::ffi::OsString>) -> PathBuf {
      given.map(PathBuf::from).unwrap_or_else(crate::align_cmd::cache_root)
  }
  ```

  Its failing test (fails today because `store_dir` does not exist; then because a session ignores the variable):

  ```rust
  #[test]
  fn a_session_reads_the_store_where_it_was_started() {
      let given = std::path::PathBuf::from("C:/shared-cache");
      assert_eq!(store_dir(Some(given.clone().into_os_string())), given);
  }
  ```

  The record (`choices_path`) follows the store's folder, so it moves with it. About eight lines and a declaration in
  `check-defaults.py`. Gating it behind `STREHL_RESTORE_STORED_WHEN_SHORT` would still change session renders by
  default, since that switch is on, and a session's rich fits would then be written into the shared store. Both are
  the owner's call.

### B1. Each channel's signal, and the joint fit without a channel

`scripts/joint_channels.py` (`results/round7/joint-channels.txt`, `.json`), on the gear probes of every stack at hand
that measures its own cutoff today (round 2's today-gate probes; n1, n4 from night 3), with floor.py's ports of the
engine's fits. A channel left out enters the fit as an all-zero spectrum, as the experiment switch does.

**A signal floor does not single out blue.** On the beetle, blue's pooled reference signal-to-noise is 0.56 to 0.82
in 0.30-0.40 cycles/px and 0.15 to 0.23 in 0.40-0.47; green's is 0.48 to 0.53 and 0.00 to 0.01; red's 0.04 to 0.05
and 0.00 to 0.02. Blue carries more signal past 0.40 than green, as diffraction says it should (its cutoff is 1.15 x
green's, about 0.47 here). What blue lacks is a zero inside the fit window: its cube-root zero is absent on the beetle
and on the butterfly, and at 0.58 to 0.77 near 59 800 and 0.62 on the product. A floor of 0.25 on 0.30-0.47 (rule S)
leaves out red on the beetle and nothing elsewhere. The rule that removes blue's pull is **rule Z** (the switch's
`visible`): leave out a channel whose cube-root zero is absent or past the window's end (0.49), green always kept.
MEASURED.

| Stack (focus) | Joint as shipped (x DERIVED physics) | Without blue (RG) | Rule Z: channels, joint (change) |
| --- | --- | --- | --- |
| product (56 270) | 0.464 (1.08-1.13) | 0.464 | RG 0.464 (0) |
| g (56 490); B6 (56 360) | 0.452; 0.480 | 0.456; 0.488 | RGB, unchanged |
| B1; B5 (56 360, red contaminated) | 0.512; 0.572 | 0.528; 0.580 | GB 0.432 (-15.6 %); G 0.500 (-12.6 %) |
| held, furnace, dense 1-4 (59 598-60 052) | 0.436-0.448 (1.05-1.14) | 0.424-0.432 | RG 0.424-0.432 (-1.8 to -3.6 %) |
| butterfly (22 657) | 0.632 | 0.624 | G 0.600 (-5.1 %) |
| beetle n1; n4 (62 738) | 0.468; 0.472 (1.17-1.24) | 0.436; 0.448 | RG 0.436 (-6.8 %); G 0.420 (-11.0 %) |

- Green alone reads 0.412 to 0.440 on the f/8 scarab and beetle stacks except B5 (0.500): 1.00 to 1.11 of the
  DERIVED physics. The joint fit without blue reads 1.02 to 1.15 of it where red is clean, 1.23 to 1.42 on B1 and B5.
  MEASURED (fits), DERIVED (physics).

### B2. Rendered with the changed fit (experiment switch only)

`STREHL_RESTORE_JOINT_CHANNELS` (c184ffb1d; default `rgb`, the shipped fit; failing test first, then green; declared
in `check-defaults.py`; clippy and fmt report nothing in the two files touched). Build `327727684e16-dirty` (the same
code as c184ffb1d, built before its commit), SHA-256 `23c58475b0ab1d23...`. `scripts/round7.sh` through `render.py`:

| Render | Master | Restoration line |
| --- | --- | --- |
| n1, switch unset | `f1d03264` (equals round 6's n1-A: off is byte-identical) | joint 0.468 |
| n1, `visible` | `ed18cc69` | "the joint fit takes red, green (cube-root zeros R/G/B 0.406/0.419/-); joint green 0.436"; stored, screened |
| B1, switch unset | `90d97929` (equals the standing master) | joint 0.512, not stored (fails the screen) |
| B1, `visible` | `aa5b674e` | "takes green, blue (zeros 0.512/0.434/0.479); joint green 0.432"; not stored (fails the screen on red, as before) |
| B1, restoration off | `r7-b1-off` | for the ring and ground |

(The cutoffs line under the switch still says "one aperture fitted to all three reference channels"; only the
experiment line says which were taken.)

Measures (`scripts/single_mask.py`, `results/round7/n1-mask.txt`, `b1-mask.txt`; `measure4.py single` for the ring and
the ground, `n1-single.txt`, `b1-single.txt`). Two renders of one capture: the ratio per tile is the change to signal
and noise together. Noise for the mask: ring 4 (0.35-0.50) on textured tiles, mostly past the cutoff.

- **Flat-ROI control first:** smooth tiles read 1.000 in every ring on both stacks: the gate stays closed. On n1 the
  darkest third of the subject reads 1.01 / 1.05 / 1.13 (those tiles carry hair texture), on B1 1.000. MEASURED.
- **Detail, changed over shipped, textured tiles** (rings 1 to 3): n1 1.013 / 1.058 / 1.153; B1 1.037 / 1.118 /
  1.340. The lower cutoff gives more gain. MEASURED.
- **Against a blind unsharp mask matched in noise** (k 0.205 on n1, 0.435 on B1): changed over the mask n1 0.992 /
  0.963 / 0.993, B1 0.976 / 0.908 / 0.993. **The changed fit adds no more in rings 1 to 3 than a plain sharpen with
  the same high-band power**: by itself it is more lift, not a better model. That is why the review ties it to R3's
  target. MEASURED; how it can be fooled is in the script (ring 4 still holds some signal; the gate).
- **The ring at bright points** (R3's reading against the unrestored render; today's value is the bound): n1 0.11 %
  of the annulus darkened by half as shipped, 0.22 % changed (few cores); B1 2.5 % as shipped, **5.1 % changed: over
  today's bound**. MEASURED.
- **The ground:** n1's ground mean, spread, 99.9th percentile and row banding are the same to four figures (mean
  0.001459, sd 0.000826); B1's mean 0.000432 in all three, sd 0.0008766 → 0.0008772, samples below zero 1.74 % →
  1.92 %. It stays black. MEASURED.

### B3. What would change for the owner if rule Z shipped

- Every stack that measures its own cutoff and whose blue (or red) has no visible zero is restored on a lower cutoff:
  from the table, about -2 to -4 % near 59 800, -5 % on the butterfly, -7 to -11 % on the beetle, -13 to -16 % on the
  red-contaminated 8-tile scarab stacks (B1, B5), nothing on the product, g or B6. Its pictures gain mid-band lift (n1
  +6 / +15 % in rings 2 and 3, B1 +12 / +34 %) that a matched plain sharpen equals, and B1's ring at bright points
  doubles past today's bound. MEASURED on n1 and B1; the others DERIVED from the fits.
- **The seeds:** the product's 0.464 is unchanged (blue left out, red and green give the same value); the held stack's
  0.436 would become 0.428 (-1.8 %). A short stack already restored keeps its recorded value. Of the owner's five
  older unscreened fits, the butterfly's 0.632 would read 0.600 and g's 0.452 is unchanged; the f/5.6 ones were not
  probed. DERIVED.

### B4. Pictures for the owner

400 px native crops, one display transform per picture, letters only (`scripts/crops.py`, origins in the JSON):

- `pictures/r7-n1-shipped-vs-visible.png` (n1, x 5560, y 2744): A as shipped (joint 0.468), B with rule Z (0.436).
- `pictures/r7-b1-shipped-vs-visible.png` (B1, x 7552, y 2744): A as shipped (0.512), B with rule Z (0.432). What I
  see (ARGUED): B's scale texture has more contrast; at this size no new halo.

## R11. R3 built: the aperture-family target behind a switch (default off)

**2026-12-13, the owner's choice: R3 parked.** Shown `pictures/r8-c-n1-safe-crisp-today.png` and
`pictures/r8-b-prod-glints-today-safe-crisp.png`, the owner answered, word for word: "i prefer today's in both
crops." Today's restoration strength stays. R3 stays behind `STREHL_RESTORE_TARGET=aperture`, off, on
`impl/restore-gear`, unmerged and unreviewed.

- **So the Detail control still writes one file at safe and at crisp on the shipped path** wherever today's widest
  target (Gaussian 0.70 px) already exceeds both budgets: on every f/8 close-focus stack rendered here (designed rise
  x3.35 to x5.57 against 1.7 and 3.3), the product's safe and crisp masters are both `dbbd6f27`. VERIFIED.
- **Open design point, not a task: Detail with real steps and today's strength as the top step.** Today's
  candidates run from 0.70 px down to 0.35 px, so every budget the rise at 0.70 px already exceeds lands on 0.70 px.
  To keep today's picture as the strongest setting and give the words steps below it, the candidates would run the
  other way, from today's target toward softer ones: either Gaussians wider than 0.70 px (0.70 up to about 1.2 px),
  or the aperture family from the `g` whose designed rise equals today's up to `g` 1.0 (that `g` lies below crisp's
  0.59 to 0.67, which reached only x3.2 to x3.3; it was not computed). The
  strongest word would then be exactly today's file, and the softer words would choose the sharpest candidate inside
  their budget, as R11's safe did (rise x1.6 to x1.7). Which word is the default is the owner's call. Since he prefers
  today's, the default would stay at today's strength and the steps would sit below it. ARGUED; nothing built.
- **The R3 masters are rebuildable, not kept.** For each render the record holds the command (`scripts/r8.sh` and
  `scripts/r8b.sh`: tag, capture, environment; `render.py`'s fixed desktop arguments), the build (code 0feb039fe,
  `strehl 0.1.0-alpha.6 (0feb039fe685)`, SHA-256 `5f057827c56d00a5...`; main's arm the candidate 7 package
  `desktop-fcd97557e3ccd700`) and the master's SHA-256 (`results/round8/renders.txt`). The scratch masters (about 9 GB,
  `C:\strehl-scratch\impl\restore-gear\out\r8-*`) were deleted on 2026-12-13, one folder at a time. This departs from
  rule 55 (keep measurement frames until the review has re-measured them) on the coordinator's word, since no review of
  R3 is scheduled. Lane restore-plan's two E1 masters (`rp-e1-off`, `rp2-e1`) are kept for its review.

Plan rank 6 (restoration.md R1 to R3), the owner's request to return to what shows in the picture. Base: main
e460c0ab6 merged (d6d3748eb); round 7's joint-channels switch untouched and off. Code 0feb039fe; build
`strehl 0.1.0-alpha.6 (0feb039fe685)`, release, SHA-256 `5f057827c56d00a5...`.

**The switch.** `STREHL_RESTORE_TARGET=aperture` (unset or `gaussian`: today). Under a Detail budget (safe 1.7, the
default; crisp 3.3; or a number) the target becomes the aperture's own `MTF_diff(f / fc)^g`, `fc` the channel's
cutoff, and the budget chooses `g` from 1.00 (a perfect lens of the aperture) down to 0.50 in 0.01 steps: the
sharpest whose designed noise rise in 0.30-0.50 cycles/px is within the budget (core `Target`, `gain_at_target`,
`gain_grid_target`, `choose_aperture`). Natural and a given sigma keep the Gaussian. The design is otherwise
today's (Wiener against the measured noise, never below the system, cap 8, taper from 0.85 fc). The cutoff is still
the stack's own joint fit, about 10 % above the physics (R1 is not built). Failing tests first (core E0425/E0433,
then 17 `optical_restore` tests pass; CLI 14 `gear_rules` tests); clippy and fmt report nothing in the files touched
(36 earlier findings elsewhere in the CLI, 47 in core); declared in `check-defaults.py`.

Renders: `scripts/r8.sh`, `r8b.sh` through `render.py` (fresh private cache, deleted after; GPU lock per render;
`memwait.py` waited for 35 GB free; no CPU-fold render of a full stack). Lines: `results/round8/lines.txt`, masters
`results/round8/renders.txt`.

### Off is main

| Stack | Fold | Main (candidate 7 package, `desktop-fcd97557e3ccd700`) | This build, switch unset |
| --- | --- | --- | --- |
| Product | GPU | `dbbd6f27` | `dbbd6f27` |
| B7 (15 planes, the two screened seeds) | CPU | `58876af3` | `58876af3` |

VERIFIED. And today, safe and crisp write the same file: product crisp `dbbd6f27` too.

### On: the target chosen, the rise, and whether safe and crisp differ

| Stack | Today (safe = crisp) | Aperture, safe | Aperture, crisp |
| --- | --- | --- | --- |
| Product (56 270) | Gaussian 0.70 px, rise x5.27 over the budget; MTF at 0.2/0.3/0.4 0.68/0.41/0.18; `dbbd6f27` | g 0.82, x1.66; 0.53/0.30/0.08; `4696d22f` | g 0.67, x3.17; 0.59/0.36/0.12; `5932716d` |
| E1 (closest focus), witness gate | 0.70 px, x5.57; 0.67/-/-; `d53c9a0f` | g 0.76, x1.63; 0.52; `83e12773` | g 0.61, x3.19; 0.59; `abe9ef8b` |
| Beetle n1 (62 738, still) | 0.70 px, x3.35; 0.68; `ecd2a33a` | g 0.76, x1.67; 0.56; `6ef5b755` | g 0.59, x3.29; 0.64; `0474c8e6` |

- **Safe and crisp now write different files** on all three. MEASURED (hashes).
- **E1 is not restored on main at all**: under windows-first (main's default) the restoration plans from member 1
  and all 200 planned tiles are near clipping ("0 usable in-focus tiles ... writing the unrestored image"; `8cb6bcf1`
  in every arm). E1's rows are therefore rendered under the witness gate (`STREHL_PIXEL_SHIFT_OFFSETS=witness`, as
  round 3 rendered it) in every arm; its today render equals round 3's `d53c9a0f`. MEASURED.

### Controls first, then the readings

- **Flat-ROI control** (`scripts/matched.py`; `results/round8/matched-*.txt`): on the product and n1, smooth tiles
  read 1.000 / 1.000 / 1.000 / 1.000 (product) and 0.996 / 0.994 / 0.998 / 1.000 (n1), new over today, rings 1 to 4.
  Its failing input (today through an ungated unsharp mask, k 0.5) reads 1.04 to 1.48 there. E1 has no flat ground
  where the gate closes (its smooth third reads 0.86 / 0.79 / 0.70 in both directions of the comparison), so the
  control is not available on E1. MEASURED.
- **The ring beside glints** (round 3's reading 2 on engine renders, `scripts/ring8.py`, `results/round8/ring-*.txt`;
  share of the annulus 3 to 8 px outside glint cores darkened below half the unrestored):

  | Stack | Today | Aperture safe | Aperture crisp | Placebo (wrong aperture) |
  | --- | --- | --- | --- | --- |
  | Product (414 cores) | 4.4 % | **2.2 %** | 3.0 % | |
  | E1 (11 016 cores) | 2.45 % | **0.17 %** | 0.77 % | 1.08 % |
  | n1 (few glints) | 0.11 % | 0.01 % | 0.05 % | |

  Every arm stays within today's engine reading (and within round 3's plain-filter 8.1 %). Its failing input is round
  3's: B5 at a cutoff 15 % low read 3.9 % against 0.15 %. MEASURED.
- **The leak on ground tiles with glints** (reading 1): product today x1.155 below the cutoff, aperture safe x1.003,
  crisp x1.030; n1 today x1.73, safe x1.06, crisp x1.42. Clean ground x1.000 in every arm. MEASURED.
- **Fine grain at matched transfer** (textured tiles; the softer render lifted by a blind unsharp mask until its
  0.25-0.35 cycles/px amplitude equals the other's; then ring 4, 0.35-0.50, power, new over today):

  | Stack | Unmatched amplitude new/today, rings 1-4 | At matched ring 3: ring 2 amplitude, ring 4 power |
  | --- | --- | --- |
  | Product, safe | 0.85 / 0.77 / 0.71 / 0.55 | 0.98, **0.67** |
  | Product, crisp | 0.89 / 0.87 / 0.87 / 0.77 | 0.96, **0.82** |
  | n1, safe | 0.89 / 0.80 / 0.75 / 0.67 | 0.96, **0.87** |
  | E1, safe (witness gate) | 0.88 / 0.82 / 0.72 / 0.62 | 1.02, **0.84** |

  Failing input: white noise at the textured tiles' ring-4 level added to today reads 2.00 in ring 4 and 1.05 to
  1.12 in ring 3. MEASURED. How it can be fooled: ring 4 holds real signal from 0.35 to the cutoff, so a target that
  stops earlier reads as less grain (the placebo shows it, below); one capture has no repeat, so "grain" is ring-4
  power. Tomorrow's three still beetle stacks give the repeat for a noise measured as noise.
- **Placebo** (the aperture family designed on a wrong aperture: E1's cutoffs given 15 % low, 0.325/0.364/0.418):
  it chooses g 0.67, rings 1.08 % beside glints against 0.17 % for the right aperture (6 times), and at matched
  transfer gives 0.96 in ring 2; its ring-4 power reads 0.65 of the right aperture's, because it cuts at 0.364 what
  lies below the true cutoff: the grain reading alone cannot tell a wrong aperture, the ring reading does. MEASURED.

### What the owner would see

At safe (his usual setting) the new target is **visibly softer** on fine texture: the scarab's scales and the
beetle's hairs keep 0.71 to 0.80 of today's amplitude at 0.15-0.35 cycles/px, with less fine grain and a ring
beside glints half today's or less. Crisp is close to today's sharpness (0.87) with 18 % less grain in the finest
band at the same mid-band transfer and a smaller ring. Today safe and crisp are one file; now they are two.
ARGUED from MEASURED.

### Crops for the owner (400 px native, one display transform per picture, letters only; origins in the JSON)

- `pictures/r8-a-prod-texture-today-vs-aperture.png` (product, x 7352, y 1976): A today, B the new target at safe.
  Look at the scale texture: B is softer and cleaner.
- `pictures/r8-a-n1-texture-today-vs-aperture.png` (beetle n1, x 5560, y 2744): A today, B the new target at safe.
  Look at the hair edges and the dark ground between hairs.
- `pictures/r8-b-prod-glints-today-safe-crisp.png` (product, x 6072, y 952, round 3's glint place): A today, B new
  safe, C new crisp. Look beside the bright points for a dark ring: none of the three shows one at this size.
- `pictures/r8-c-n1-safe-crisp-today.png` (n1, x 5560, y 2744): A new safe, B new crisp, C today. The control now
  does something: B lies between A and C (green power in this crop at 0.15-0.25 cycles/px: 5.0, 6.1 and 7.5 x 10^4;
  at 0.25-0.35: 0.83, 1.08 and 1.26 x 10^4). At this size the difference is small; view at 100 %.

### The cost

Product, GPU fold, `STREHL_FOLD_TRACE=1`, one render each, not a rule 51 timing: switch off 43 s wall (fold traces
4.09 s and 22.01 s), on 44 s (4.62 s, 21.49 s); the restoration's "fits and kernel design" 237 ms off, 438 ms on
(51 candidates designed instead of 36; the Gaussian candidates are not designed when the switch is on); the three
channels' restoration passes 0.57-0.77 s off, 0.44-0.70 s on. Host load at the starts: CPU 46 % (off) and 4 % (on),
free memory 40 and 40 GB; two other lanes were rendering in turns on the GPU lock. MEASURED (rough).

### Would I make it the default

Not yet. At safe the owner loses visible crispness on fine texture for less grain he may not mind; at crisp the
trade is closer to even. The R1 cutoff is still about 10 % high, which this target inherits. Proposed: the owner
chooses on the crops; then either safe maps to today's crisp budget under the new target, or the target stays an
option. ARGUED.
