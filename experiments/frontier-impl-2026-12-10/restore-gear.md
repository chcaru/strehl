# Lane restore-gear: the restoration without a cliff (R1), Part 1

Worktree `C:\strehl-scratch\impl\wt\restore-gear`, branch `impl/restore-gear`, from 3ef3d7d31 (the head of
lane gate-windows, round 5). Brief: `briefs/restore-gear.md`. Scripts and evidence:
[restore-gear/](restore-gear/).

This round stops after Part 1, as the brief asks: the specification's R1 and the brief's requirements
disagree (section 3). Nothing was built. No engine file changed.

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
`crates/strehl-cli/src/merge_cmd/optical-restore.rs`; `optical-cutoffs.rs` is beside it. VERIFIED by reading.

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
follower (`capture-follow.rs:811`) and the capture tools (`capture-tools.rs:88`). So in the product one store is shared by every render of the CLI and the
desktop. Not opened in this lane (the owner's data).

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
