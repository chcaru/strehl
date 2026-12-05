# Cost of rebuilt highlight groups (2026-12-04)

The owner asked for "performance optimizations to bring down that addition added time":
rebuilding refused highlight groups (`experiments/exposure-ladder-2026-12-04`, l4) costs
about 16 s per GPU-fold render of s28 and s29.

This round made the measured assembly cheaper without changing a pixel. It recovers about 2
of those seconds on the GPU fold. It also measured where the rest goes and what does not bring
it down. Labels are as in `AGENTS.md`. Author-run; nothing here has had independent review.

Stacks are as in `experiments/timings-2026-11-29`: **s28** `stack-1795860804269-14989`, **s29**
`stack-1795947971615-23060`, **s26** `stack-1795713444768-14989`, **z**
`stack-1795433406862-8651`.

Engines (release builds; SHA-256 prefix of the executable):

- **base**: `f6e4b9eb4`, before refused highlight groups were rebuilt (`2fff1665f24249f6`).
- **ref**: `2c2638238`, l4, the engine this round replaces (`68902b57fd4569a6`).
- **new**: ref plus this round's change to `crates/strehl-cli/src/measured-assembly.rs`
  (`33c4b6375da0b5a9`).

## What changed (`measured-assembly.rs` only)

A highlight group is mostly dark. Its robustness weights fall under 1 over most tiles: 59 % of
the tiles of an s28 group, against 2 to 8 % of the s28 base groups the profile saw. A tile under weights other than
1 cannot share its block's cached stencils. It was solved and run alone, 16 columns at a time.

1. **Each strip remembers the tile stencils it has solved** (`StencilMemo`, `memo_key`).

   The key is everything `tile_stencils` reads that varies from tile to tile:
   - the colour and the members' weights;
   - per member, at its block centre: its gain, and at the tile's four parity sites the whole
     and fractional parts of `x + shift`, exactly as `stencil` computes them.

   Equal keys give equal stencils, so tiles share solves. The memo hands out shared references,
   not copies.

   On the s28 group of frames 913 to 916 it cut the solves from 270,000 to 86,000.

2. **A block of tiles each with its own stencils runs as one region** (`Lanes`).

   Per colour and parity it builds the union of the tiles' taps. Each tap carries one
   coefficient and one significance flag per site: those of the site's own tile, or 0 and "not
   significant" where that tile lacks the tap.

   - `stencil` makes taps in member, row, column order, so each tile's taps keep their order
     within the union.
   - A missing tap adds `0 * v`, a signed zero. That leaves a sum unchanged (no sum here is ever
     -0) and never marks a site pinned.

   Every site's value is therefore its own tile's stencil's, bit for bit. The tap loops then run
   128 columns wide instead of 16.

   `Params::lanes` turns it off for the test below. It is always on in renders.

## Pixels (VERIFIED)

- **Every arm below gives ref's decoded arrays** (photograph and master, `tifffile`
  shape|dtype|bytes), on the GPU fold and the CPU fold:

  | Stack | Photograph | Master |
  | --- | --- | --- |
  | s28 | `79082d2fc85a800d` | `1454921d0c6539e3` |
  | s29 | `51a559cf534a17a5` | `f1f941f72d579d9e` |
  | s26 | `a039215cc35b8988` | `e9c7eaef43c4dc9a` |
  | z | `c4830410bf8ccdff` | `bd0f2c5537d81fac` |

  base gives the N11 record's files: s28 `a3dde0e6aedd17eb` / `ce26b71c74721ac2`, s29
  `af90d620027ed005` / `4878a7352acb3f91`.

- **Unit tests:**
  - `tiles_sharing_a_memo_key_share_their_stencils`: over a 61 MP frame under two weight
    vectors, tiles with one key have bit-identical stencils, and more than 90 % of tiles share a
    key.
  - `tiles_side_by_side_write_what_they_write_one_at_a_time`: a 512 x 384 swayed group with a
    field and two members moved in patches, assembled with `lanes` on and off. The test asserts
    that lanes were built, that the patches refused tiles, and that both runs give the same
    bytes in all four virtual members and the same outcome.

    Exercised as a gate: with the missing taps' coefficient set to 1e-6 instead of 0, it fails.

  The module's other 18 tests pass.

- **One real group** (scratch, uncommitted copy of `n11-bench`; mimalloc; the s28 highlight
  group of frames 913 to 916 placed without fields, as `rebuild_companion` places it): the
  checksum is `eccc8bfdc4d4834a` before and after the change, on 1, 2, 4, 8, 16 and 32 threads.

## Times (MEASURED)

Conditions: wall seconds, idle PC, the desktop-shaped later render, warm cache. Other processes
used 5.7 to 9.3 % of the CPU during each arm and 0.7 to 4.2 % before it (`arms.jsonl`). 32
execution threads, 16 decoder threads, RTX 5090. Command: `python -I run-arms.py warm gpu cpu`.

| Stack, fold | base | ref | new |
| --- | --- | --- | --- |
| s28, GPU | 43.2, 43.0 | 58.9, 60.5 | 57.4, 59.3, 58.0 |
| s29, GPU | 62.6 | 79.7, 80.1 | 77.7, 78.5, 77.4 |
| s28, CPU | 248.1 (recorded) | 274.6 | 275.2 |
| s29, CPU | 257.0 (recorded) | 283.3 | 278.9 |
| s26, GPU | | 32.3 | 30.9, 31.1 |
| z, GPU | | 33.4 | 33.1, 32.5 |

Each first arm of an engine on a stack is its warm-up (`warm-*`). s29 base's warm-up (119.2 s)
measured its fields and is left out; ref's and new's warm-ups on s26 and z did the same and are
left out.

- **GPU fold:** new is about 1.5 to 2 s faster than ref on s28 and s29.
- **CPU fold:** new is level on s28 and 4.4 s faster on s29. One arm each, so that is within
  the spread.
- **Where both groups are rebuilt:** s26 and z gain about a second; z rebuilds about 68 refused
  base groups.
- **The added time over base remains:** s28 about 15 s, s29 about 15 s on the GPU fold; about
  27 and 22 s on the CPU fold.

### Fold trace, GPU arms (s)

| Arm | Main fold | Fold waiting for decodes | Upload | Decoders' highlight planning | Reference tiles |
| --- | --- | --- | --- | --- | --- |
| s28 base | 23.1 | 11.2 | 8.1 | 80.5 | 8.2 |
| s28 ref | 34.9 | 20.1 | 10.8 | 197.4 | 9.9 |
| s28 new | 34.2, 33.6 | 19.2, 20.1 | 11.3, 9.8 | 169.5, 162.4 | 9.6, 9.1 |
| s29 base | 38.9 | 25.7 | 9.7 | 115.8 | 10.0 |
| s29 ref | 50.3 | 34.5 | 12.3 | 224.8 | 12.9 |
| s29 new | 49.8, 48.7 | 32.8, 32.8 | 13.4, 12.3 | 204.9, 206.5 | 12.8, 12.4 |

## Where the rest goes (MEASURED on s28, GPU fold; profiling builds, not evidence for the times)

The profiling builds carried temporary counters and switches; none is in the committed code.

- **One rebuild alone.** On one thread: 2.93 s before this round, 2.01 s after (bench above).
  - The strips went from 2.45 to 1.54 s, against 0.96 s if every tile could share its block's
    stencils.
  - The robustness check takes 0.35 s, almost all of it the per-site loop (its stencil solves
    take under 0.01 s).
  - On the whole machine: 0.25 s wall for 5.5 CPU-seconds on 32 threads, 2.9 on 8 threads, 2.6
    on 4 threads.
- **Rebuilds in a render.** s28 rebuilds 69 times for 43 groups:
  - 12 in the preview pass (every eighth frame);
  - 43 in the main pass;
  - 14 in the restoration's reference tiles after the fold.
- **The rebuilding itself is most of the cost; using the result is little.** A build that
  rebuilt each refused group and then discarded it took 56.2 s against base's 43 s (its master
  was base's). The profiling build that used them took about 57 to 59 s. The engine used 1,230
  CPU-seconds against base's 854: about 5.4 CPU-seconds a rebuild inside the render (a
  saturated, hyperthreaded machine), against 2.0 alone on one thread.
- **What using the rebuilt group costs.** Upload on the fold's thread rises by about 2.7 s,
  because 76 more companions are uploaded as four members instead of one.
- **The main pass is CPU-bound.** Sampled CPU share: 85 to 94 % through the main pass.

  A timestamped trace showed each rebuilt companion decoded just as its first decoder asked for
  it (0.55 s late on average). Rebuilt groups bunch together late in the fold's order, where
  two slots cannot keep up.

## Tried and dropped

All are scheduling or copy changes that leave the pixels as ref's, MEASURED on s28 GPU with
profiling builds:

| Change | Wall (s) |
| --- | --- |
| 6 or 8 companion loaders instead of 3 | 55.8 to 57.8 (3 loaders: 56.1 to 57.3) |
| Loading 16 or 24 plan positions further ahead | 57.2 to 58.4 |
| 3 assembly slots instead of 2 | 56.2 |
| A rebuild pool of its own, 8 threads | 62.9 |
| A rebuild pool of its own, 16 or 24 threads | 57.1, 56.9 |
| Each loader rebuilding on one thread of its own | 60.2 to 67.1 (each rebuild then took 6.5 to 8.9 s under the render's load) |
| A global pool of 24 or 16 threads | 56.2, 58.1 |
| The fold's upload copied on a pool of its own, 4 or 8 threads | 56.1, 58.3 |

Two more did not survive:

- **A pool of its own for every assembly** (16 threads) deadlocked in the preview pass. The
  assembly slot was taken inside the pool: a worker waiting inside one assembly can start
  another and then wait for a slot it holds itself.
- **A partial rebuild for the main pass.** The companion's shift is registered on the central
  half of the rebuilt member 1 (`pixel_shift::register`). The rows the ratio fits read depend on
  base frames not yet decoded when the companion is rebuilt. Only the reference tiles could use
  a partial rebuild, and there the change leaves about 0.5 s (9.1 to 9.6 s against base's 8.2).

## Owner's decision

The owner accepted the remaining cost on 2026-12-04 ("it's OK. ship it."). The rebuild stays
on by default, and none of the options below is to be built for now.

## What could still bring it down (not done; owner decisions)

- **Keep the preview pass's rebuilt companions for the main pass.** That removes 12 of 69
  rebuilds (perhaps 1 to 2 s on s28) for about 6 GB more memory through the main pass.
- **Keep rebuilt groups across renders on disk.** Later renders of a stack would then skip
  every rebuild. The cost is about 480 MB a group (20 GB for s28's 43) before any compression.
- **Rebuild on the GPU,** where the fold already assembles four-shot groups. This is a large
  change.

## Checks

- `cargo test --locked -p strehl-cli --lib`: 428 passed, 8 failed. All 8 failures are the
  native-probe and m194g private-control harnesses: they need `STREHL_DEFECT=off` and fresh
  output roots, and they fail the same way without this change.
- `cargo fmt`: clean for `measured-assembly.rs`. Other files carry earlier drift.
- `cargo clippy --all-targets -D warnings` fails at HEAD on other files. Its three findings in
  this file (items after the test module, two in an older test) are older than this change.

## Files

- `run-arms.py`: the arms, under the bench lock after a quiet-CPU wait, with decoded-array
  hashes.
- `arms.jsonl`: every arm, warm-ups included.

Paths inside the script are this machine's scratch folders.
