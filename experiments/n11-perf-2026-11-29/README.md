# N11 speed and its default (2026-11-29)

The owner asked for the assembly of slipped four-shot groups (survey N11,
`STREHL_PIXEL_SHIFT_ASSEMBLY=refused`) to be "lightning fast and highly efficient", and
said that once its cost came down it should be on by default. This round made it faster
without changing a pixel, timed it against the build before (rule 51) and switched the
default to `refused`. Labels as in `AGENTS.md`. Author-run, idle PC (other processes 4 to 9 %
of the CPU during every arm, `host_other_mean_pct`).

Stacks as in `experiments/timings-2026-11-29`: **s29** `stack-1795947971615-23060` (2026-11-29
wing, 216 planes, 106 groups refused, error correction off: the worst case), **s28**
`stack-1795860804269-14989` (2026-11-28 wing, 10 refused: typical), **s26**
`stack-1795713444768-14989` (dragonfly, none refused, 88 highlight groups), **z**
`stack-1795433406862-8651` (188 four-shot planes, no highlight group). Every arm is
`experiments/timings-2026-11-29/time-arm.py` (desktop-shaped render, warm cache per stack and
engine, the map reused) driven by `run-owed.py` under the bench lock after a quiet-CPU wait;
pixels are decoded-array hashes (`tifffile`, shape, dtype and bytes). All arms:
`arms.jsonl`.

Engines: **ref** = release build of `64f0d23e5` (before this round and the fusion round);
**new** = `43b7dd12a` (the first three N11 commits and the fusion round); **n2** to **n5** =
this round's builds in turn (below); **n5** is the committed code.

## What changed (all in `crates/strehl-cli/src/measured-assembly.rs` unless noted)

Committed before this record (`cbc14ce56`, `4cd0d6d0a`, `cad5d4a57`): the assembly in
parallel strips over a compact copy of the members, vectorized tap loops and encode; the
robustness check in runs; each group's member fields kept in the group journal (a later
render reads them instead of registering 12 tiles a member).

This round:

1. **The restoration's reference frames rebuilt over their rows only** (`RowPlan`,
   `row_plan`, `assemble_group_rows`; `StackGroups::assemble_measured_rows` in
   `pixel-shift-cmd.rs`; `RawPyramidSource::decode_rows` in `merge_cmd.rs`). After the fold
   about 116 frames are gathered again over a few bands; a refused group was decoded and
   rebuilt whole for each (17 s of the s29 render). Now its four files are decoded over the
   rows the plan reads and only the strips those rows need are rebuilt: the strips touching
   a wanted row or the row above it; the robustness weights for the rows of tiles those
   strips' bands read (bilinear, so two), dilated by one tile, the check's two passes run on
   those rows of tiles; the members' rows within `3 * shift + 16` of all of it. The frame
   and its virtual group hold the whole assembly's values at the rows the plan marks exact
   (virtual member 1 at its strips' rows, the members at row offset 1 one row lower); the
   gather reads no other row (`WarpScratch::valid_rows`) and falls back to a whole decode if
   it would. The plane's noise scale is the one the fold recorded (not recomputed from a
   part). Only for a group already assembled whole in this process.
2. **AVX-512 copies of the per-site loops** (`colour_region`, `green_region`, the check's
   runs, the colour-difference planes), chosen at run time by
   `strehl_core::align::wide_vectors` (now `pub`; `STREHL_NO_WIDE_VECTORS` keeps the baseline
   copies). Every site's arithmetic is the same operations in the same order (no lane
   combines with another; nothing fused), so both copies write the same bits.
3. **Encode without saturating conversions** (`round_clamp_fast`): the input held to
   `-1..=top + 1` first, then plain conversions. Equal to the earlier rounding bit for bit
   (`the_fast_round_is_the_reference_round`: special values, every 997th bit pattern, a
   quarter-step sweep over +-50,000). Encode 315 to 81 ms a group on one thread.
4. **Each block row's stencils built once** for all strips (`Ctx::block_rows`), not two to
   three times (150 to 50 ms a group).
5. **Strips as the only parallel unit**: the regions of a band, the members' colour
   differences and their rows run in turn inside a strip; green written straight into the
   strip's window; each member's colour-difference buffers reused band to band; the members'
   copy taken 64 rows a task. On 32 threads an assembly had cost 7.5 CPU-seconds against
   2.0 on one (MEASURED, `cpu-bench.ps1`): fine tasks and fresh buffers, in a render whose
   CPU is already near saturation (88 to 94 % through the main pass, `cpu-trace.py`).

Tried and dropped (MEASURED, s29 GPU `refused`): 1, 4 or 8 assemblies at once instead of 2
(68.1 to 69.0 s, no difference); each decoder assembling its own group on one thread (71.2 s
with 16 at once, 90.1 s with 4).

## Pixels (VERIFIED)

- **Whole assembly, two real groups** (s29 planes 104 and 32, `bench.rs`, one thread and 32,
  wide and baseline copies, every build of this round): checksums `12fe673848349eb0` and
  `efb498d1993bd4c1`, the values of the code before the round's first commit.
- **Partial against whole, real groups** (`N11_PARTIAL=1 bench.rs`): five pairs of row
  windows each (frame top and bottom, 20 to 300 rows); every row a partial assembly calls
  exact holds the whole assembly's samples in all four virtual members (0 rows differ, no
  wanted row inexact), every row its plan does not read overwritten first. A partial
  assembly reads 150 to 1,100 of 6,336 rows and takes 40 to 80 ms against 1.5 s.
- **Partial in a render**: s29 GPU and s28 CPU fold with `STREHL_REFERENCE_CHECK=1`: all 116
  (s29) and 137 (s28) reference frames' windowed crops equal a whole preparation (which
  decodes and assembles the frame whole) bit for bit; none fell back to a whole decode.
- **Full renders**: every arm of every engine gave the reference engine's photograph and
  master for the same switches: s29 `refused` `af90d620027ed005` / `4878a7352acb3f91` (GPU
  and CPU fold), s28 `refused` `a3dde0e6aedd17eb` / `ce26b71c74721ac2` (both folds), s29
  gated `3dca353c00cbbc62` / `19baf555004263e8`, s28 gated `85d1b0bd8cea8707` /
  `a46ba0a25175f2b5`, s26 `d1a8970554dfef5f` / `466830f3cf2644f5` (the same file with and
  without `refused`: no group refused), z `6a6c758bf4996fc4` / `16fad1550afba474`.
- Unit tests: `a_partial_assembly_writes_the_whole_ones_values_where_it_says` (synthetic
  swayed group with a moved patch and a field; rows outside each plan garbage) and the round
  test above; the module's other 21 tests and `pixel_shift_cmd`'s N11 tests pass.

## Times (MEASURED, wall seconds, warm cache, later render)

| Stack, fold | `gated` | `refused`, ref | `refused`, new | `refused`, n2 | `refused`, n4 |
| --- | --- | --- | --- | --- | --- |
| s29, GPU | 34.2, 34.3 | 162.1, 161.5 | 82.8, 82.5 | 70.3, 69.7 | 64.8, 65.5 |
| s29, CPU | 229.4 | 363.7 | 275.9 | | |
| s28, GPU | 39.6, 39.5 | 67.1, 68.2 | 44.9, 44.0 | 42.9 | |
| s28, CPU | 241.5 | 274.3 | 244.6 | | |
| s26, GPU | 30.1 | | 30.2 | | |

n2 = items 1 and 2; n3 = n2 plus 3 and 4 (68.1 s); n4 = n3 plus 5. The final engine's arms
(default `refused`) are in the next table.

| Final engine (n5), GPU, later render | default (`refused`) | `STREHL_PIXEL_SHIFT_ASSEMBLY=gated` |
| --- | --- | --- |
| s29 (106 refused) | 62.6, 66.6 s | 35.4 s |
| s28 (10 refused) | 43.4, 43.3 s | 40.7 s |
| s26 (none refused) | 30.4 s (gated file) | |
| s29, first render with it on (fields measured) | 87.6 s | |
| z, first render with it on (about 68 of 136 refused) | 48.8 s | 14.3 s (`new`, gated then) |

The z stack, picked as the fusion round's zero-cost control, has no highlight group but
about half its groups refused; the default changes its output (`c4830410bf8ccdff` /
`bd0f2c5537d81fac` against `6a6c758bf4996fc4` gated) and its first render with the option
took 48.8 s, fields measured. The owner began playing games during the next arm; that arm
was discarded and the rest run on 2026-11-30 on an idle PC (`owed2` in `arms.jsonl`, other
processes 7 to 9 % of the CPU, 0.8 to 4.4 % before each arm):

| Final engine (n5), later render | default (`refused`) | `gated` |
| --- | --- | --- |
| z, GPU (about 68 refused) | 36.7, 34.4 s | 15.4 s |
| s29, CPU fold (106 refused) | 259.7, 256.7 s | 227.2 s |
| s28, CPU fold (10 refused) | 246.2, 246.9 s | 242.6 s |

The cost is the same per group as on the GPU fold: z about 0.30 s a refused group, s29 on the
CPU fold about 0.29 s, s28 about 0.4 s (within its arms' spread). Every arm gave the file
listed above for its stack and switch (z `refused` `c4830410bf8ccdff` / `bd0f2c5537d81fac`,
gated `6a6c758bf4996fc4` / `16fad1550afba474`, the `new` engine's gated file). Against the
reference build's CPU folds: s29 `refused` 363.7 to about 258 s, s28 274.3 to about 246 s.

**Desktop option (VERIFIED, offscreen):** the installed `desktop-12d12ac35e727f88`, Stack
station opened on s28 (`strehl-control.py screenshot --route stack`), shows "Rebuild refused
four-shot groups" under Merge, ticked by default. Unit tests cover what it sends the engine.

- **First render with the option on** (fields measured, then journaled): s29 GPU 105.9 s
  (`new`) against 82.8 s later.
- **Where the rest goes** (s29 GPU, n4, fold trace): the main pass waits 27.7 s for decodes
  against 7.8 s gated; decoder threads 548 s busy (363 s of it members 2 to 4: three more
  decodes and the assembly per refused group) against 204 s. The CPU is near saturation
  through the main pass, so what remains is the assembly's arithmetic and the three member
  decodes a refused group now needs: about 2.0 CPU-seconds a group on one thread, 0.3 s wall
  on the whole machine. The reference stage takes 11.1 s against 6.3 s gated.
- Rule 51: switched off (`gated`) it costs nothing (s26 and every gated arm: the reference's
  time and file). Switched on its cost is the refused groups' own work, about 0.3 s each on
  the GPU fold, and nothing on a stack with none refused.

## Default

`STREHL_PIXEL_SHIFT_ASSEMBLY` unset is now `refused` (`Mode::parse`, `check-defaults.py`);
`gated` is the old behaviour. The desktop's Merge option "Rebuild refused four-shot groups"
is on by default and names the choice to the engine either way (`gated` when off); its saved
key is new (`rebuild_refused`), so stacks saved while it was off by default take the new
default. Multi-pass sessions stay gated (not exercised with N11).

## Files

- `bench.rs` (example `n11-bench`): one group's assembly, stage times, checksum, and with
  `N11_PARTIAL=1` the partial-against-whole check.
- `run-owed.py` (the arms), `cpu-trace.py` (CPU share and process CPU-seconds through a
  render), `cpu-bench.ps1` (CPU-seconds per assembly at a pool size), `arms.jsonl`. Paths
  inside the scripts are this machine's scratch folders.
