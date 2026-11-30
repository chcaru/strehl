# Highlight fusion's cost (2026-11-29)

The owner asked for highlight fusion to be "lightning fast and highly efficient". On a stack
with a highlight group every second plane fusion was about 60 % of a GPU render
(`experiments/timings-2026-11-29`, P3b: 45.7 to 48.5 s against 17.5 to 18.4 s with
`STREHL_HIGHLIGHT_FUSION=off`). This round finds where the time went and removes the
redundant work. Arithmetic is unchanged: every change is scheduling, caching or the same
values computed with fewer reads, and the output pixels are identical (below).

Labels as in `AGENTS.md`. Author-run. Branch `perf-fusion` from `64f0d23e5`.

**State of the timings.** The before/after numbers below were taken under the shared bench
lock but **not on an idle machine**: other processes used 6 to 22 % of the CPU during the
arms (`host_other_mean_pct` in `arms.jsonl`), and the owner then started playing games, so
the final rule-51 arms are owed to the orchestrator ("Arms owed", at the end). Treat the
seconds as MEASURED under load and indicative; the trace *structure* (counts of decodes,
where the fold thread spends its time) does not depend on the load.

## Where the time went (MEASURED, `STREHL_FOLD_TRACE=1` plus temporary per-call logging)

s29 = `D:\StrehlCaptures\stack-1795947971615-23060` (216 four-shot planes, 108 highlight
groups, 120 planes fused, 96 refused, mostly "shift unmeasurable"), desktop-shaped render
(`time-arm.py`), warm cache, release build of `64f0d23e5` (`strehl-base`):

1. **Companions decoded twice.** The companion cache kept 8 companions first-in first-out,
   while 16 decoders ran 18 frames (9 companions) ahead of the fold and the preview's
   companions were still in it. The main pass decoded its 108 companions **209 times**
   (four RAW files each); 24 of those decodes ran on the fold's own thread, because a
   rayon worker that found a companion being decoded decoded its own copy.
2. **Ratio fits on the fold thread.** A decoder planned a frame's fusion only if the
   companion's shift was already measured; the second frame of each companion was usually
   decoded beside the first, so its Bright map and ratio fit fell to the fold thread:
   "highlight planning (fold thread)" 11.4 s of a 23.4 s main fold.
3. **The restoration's reference frames.** After the fold, 103 frames are gathered again on
   the CPU over a few bands for the optical restoration. With fusion each built the
   brightness map and both window-maxima maps over the **whole** frame, gathered the
   companion over all bright columns rather than the crops' columns, and adjacent frames
   prepared on different slots at once decoded second copies of the companion they shared:
   "reference tiles" 12.8 s against 2.6 s with fusion off.
4. **CPU per companion.** `strehl_raw::decode` with its internal parallelism costs about
   600 ms of CPU for a group's four files, against 4 x 94 ms decoded one file per thread
   (micro-benchmark `bench_planning_steps`, below). The companion shift's registration read
   twenty integral blocks per position per Gauss-Newton step (about 1 s of CPU per shift).
   Every companion decode faulted in fresh 480 MB.

## What changed

All in `crates/strehl-cli/src/highlight-fusion.rs` unless noted.

- **Companion cache by need (Belady).** During a pass the cache knows each companion's
  plan positions and how far the fold has planned (`FOLD_AT`): a companion no later frame
  uses is dropped, and beyond the pass's capacity the one needed furthest ahead goes. The
  capacity is the most distinct companions in any decode-window-plus-one stretch of the
  plan, plus two (12 on s29's main pass; outside a pass the old eight, oldest first).
  `begin_pass` takes the decode window (`merge_cmd.rs`).
- **Companion loaders.** Three threads per pass decode companions in order of first use,
  each no further ahead than the decode window reaches past the fold, so decoders find
  them decoded. They replace the pass's one-thread early loader; `load_next` runs only
  outside a pass, and never for a partial consumer.
- **Decoders wait for the shift.** A frame that is not its companion's first in the pass
  waits (condition variable, 20 s guard) for the shift the first frame's decoder
  measures, then fits its own ratio on its decoder. The first frame's decoder publishes
  "abandoned" if it returns without a shift, so waiting never changes who measures it.
- **Reference frames (partial consumers).** The brightness map is built only over the tile
  rows the wanted bands' pulls and the span test read (`partial_rows`, bounded by the
  pulls' values at each band's corners plus slack); the window maxima are built at the
  blend over only the rows the bright spans pull from (also for whole frames on the CPU
  fold); the blend visits only the bright spans' columns (outside them a site's weight is
  0); for a column-windowed consumer the companion is gathered and blended over the crops'
  columns only (`Inputs::columns`, `intersect_spans`). `gather_restoration_references`
  (`merge_cmd.rs`) hands frames that share a companion to one slot in turn.
- **Cheaper exact kernels.** `Bright::of` per row and member over the in-buffer column range
  (the same maxima as the per-sample test); `Dilated` row maxima from two overlapping
  power-of-two windows (a maximum is exact in any grouping).
- **Companion decode.** One file per thread, four side by side (`decode_serial`), into the
  sample buffers of companions no longer kept (`Loaded`'s `Drop` returns them to a pool of
  eight, emptied when the run ends). The borrowed-plane anchor decode is serial too.
- **Registration (`crates/strehl-core/src/pixel-shift.rs`).** `Reference` computes the
  reference's terms of the normal equations once (`Terms`: per position the luma and its
  central differences from twelve shared blocks summed in `Integral::luma`'s order, per row
  the reference-only sums in `normal`'s order) and each Gauss-Newton step reads only the
  member's luma. Bit for bit `normal` (test below). This also serves the group checks and
  N11's per-tile fits, which use the same `Reference`. The terms are built outside
  `OnceLock::get_or_init` and offered with `set`: built inside it (the first version), the
  CLI test `pixel_shift_cmd::tests::a_group_measures_the_same_bits_on_any_pool` hung (its
  one-thread pool registers three members side by side; MEASURED: still running after
  10 minutes, then 0.01 s once fixed). The journaled renders above never measured a group,
  so they could not show it; the fresh-cache renders below do.
- **`STREHL_HIGHLIGHT_WARM=one-thread`** (default `pool`; a typo is refused): each decoder
  plans on a one-thread pool of its own instead of the shared pool. Scheduling only;
  built for the owed timing, **not timed** (an arm that claimed to time it ran the previous
  binary; it is labelled in `arms.jsonl` as `s29-v8-one` and must be ignored).
- Tried and reverted: decoders starting their companion's decode at the start of their
  frame (more contention at the preview's start, no gain); a larger decode window
  (`STREHL_PYRAMID_LOOKAHEAD=14`, no gain).

## Before and after (s29, GPU fold, warm cache; MEASURED under host load, see above)

| Arm | Wall | Host load (others) | Preview pass total | Main pass total |
| --- | --- | --- | --- | --- |
| `64f0d23e5`, fusion on | 50.9 s | 12.0 % | 9.2 s | 40.5 s |
| `64f0d23e5`, fusion on (later, busier host) | 55.5 s | 21.6 % | | |
| `64f0d23e5`, `STREHL_HIGHLIGHT_FUSION=off` | 19.5, 19.6, 19.5 s | 12 to 13.5 % | 3.4 s | 14.7 s |
| this branch (v5, loaders, before the core change) | 34.3 s | 5.8 % | 6.0 s | 26.9 s |
| this branch (v6, with the core change) | 35.4 s | 6.3 % | 6.0 s | 27.5 s |
| this branch (v7 = committed code less the switch) | 35.5, 38.4 s | 12.1, 14.1 % | 5.9 s | 28.8 s |

Fusion's overhead on the GPU fold went from about +31 s to about +15 to +16 s under similar
load (MEASURED, not idle). Peak working set: 22.8 GB before, 22.5 to 23.3 GB after, 15.5 to
16.8 GB with fusion off (psutil `peak_wset`). Process CPU time (last sample before exit):
about 620 CPU-seconds with fusion against 204 without (the "v8" arms, i.e. the v7 binary).

Main-pass fold trace (s), before (`01-s29-base-gpu`) and after (`13-s29-v7-b`):

| Step | Before | After | Fusion off |
| --- | --- | --- | --- |
| fold | 23.39 | 18.28 | 8.72 |
| fold thread waiting for decodes | 4.05 | 7.78 | 2.50 |
| upload (stage) | 5.99 | 5.54 | 2.69 |
| highlight planning (fold thread) | 11.39 | 1.82 | - |
| decoder threads decoding | 215.7 | 215.1 | 81.2 |
| reference tiles (after the fold) | 12.8 | 6.9 | 2.6 |
| companion decodes in the main pass (count) | 209 | 106 | - |
| companion decodes in the reference stage (count) | 112 | 64 | - |

## Pixel identity (VERIFIED, decoded arrays: `tifffile` arrays hashed with shape and dtype)

- **Full s29, GPU fold:** every build of this round gave photograph `3dca353c00cbbc62` and
  master `19baf555004263e8`, the same as `64f0d23e5` (`arms.jsonl`, `*.pixels`). Also with
  `STREHL_CAPTURE_CHECK=1 STREHL_REFERENCE_CHECK=1` (v2): 143 reference frames' windowed crops
  equal their whole-band preparation bit for bit, and 223 crops captured on the GPU during
  the fold equal the CPU's gathered ones.
- **s29 and s28 (`stack-1795860804269-14989`) at `--limit 48`, final code**, `ident.py` at idle
  priority (`identity.jsonl`): base GPU = base CPU fold (`STREHL_GPU_FOLD=off`) = this branch
  GPU = this branch CPU fold, on both stacks (s29: `6ca056ea81dbf861` / `8ae655f487ed6226`,
  44 planes fused, 20 with a demoted base group, 22 with a demoted highlight group, 41
  reference frames gathered on the CPU fold; s28: `c737e57025e63d7a` / `42743911a6002efd`, 48
  planes fused). Site counts in the summary line are identical. With
  `STREHL_HIGHLIGHT_WARM=one-thread` and with both reference checks on: the same pixels, 41
  frames checked against whole bands and 338 captured crops equal to the gathered ones.
- **Fresh cache (every group measured, the core change exercised), s29 `--limit 16`, final
  code:** `64f0d23e5` GPU = this branch GPU = this branch CPU fold (`f5a2461b0310f024` /
  `be14d06483a62e99`); the 24 journaled group measurements are the same lines (sorted).
- Not run here (owed, below): full s28 and the full CPU folds of both stacks.

Tests (release): `highlight_fusion::tests` (new: the brightness is the per-sample maximum
for members shifted out of the buffer on every side and over chosen tile rows; window
maxima over chosen rows equal the whole map's where the source holds only the rows they
read; a partial consumer's rows cover every pull of every wanted site; span
intersection) and `pixel_shift::tests::cached_reference_terms_are_the_normal_equations_bit_for_bit`
(every read position, steps 1 to 4, two regions; whole fits equal) and
`a_shared_reference_registers_its_members_in_parallel_on_any_pool` (it did **not** hang with
the `get_or_init` version planted: too small a group to split; the CLI test above is the
control that fails). `cargo test --release -p strehl-core`: 838 + 218 passed. `strehl-cli`
lib: 414 passed, 13 failed, all in `experiments/native-green-probe` and
`experiments/m194f-production-bridge` research tests that want fresh output roots and
private files ("root provides a fresh output directory", `NotFound`); none touches fusion
or registration. Clippy on the touched
crates: no finding in the changed code (the crates' other findings predate this branch).
rustfmt applied to `highlight-fusion.rs` and `pixel-shift.rs` (clean before); `merge_cmd.rs`
was not clean before and was not reformatted, its changed lines match rustfmt.

Micro-benchmark (`STREHL_FUSION_BENCH=<stack> ... bench_planning_steps --ignored
--nocapture`, one plane of s29, best of 3, wall / process CPU; CPU at 15.6 ms resolution
and including the pool's spinning): base group decode 56 / 594 ms; companion decode 43 /
625 ms (before this round's serial decode); one file serial 108 / 94 ms; data ratio 2 ms;
shift 57 / 1016 ms (before the core change); Bright 12 ms; ratio cells 19 ms; hand-over
1 ms; window maxima 42 ms.

## What remains, and why

- **Companion decodes:** 108 groups x 4 RAW files on s29 (about 40 CPU-seconds at 94 ms a
  file) are irreducible while the blend reads assembled companions; plus the reference
  stage's 64, because the companions the restoration will need are not known until the fold
  has ended and cannot all be kept (480 MB each).
- **The shift and ratio per pair** (one registration per companion, refused ones included,
  and one fit per frame per pass: the preview's ratios use its own lateral-colour profile).
- **Contention, not idleness.** After the fold thread's planning went, the main fold is bound
  by its decoders (waiting 7.8 s against 2.5 s off) and by the upload of the companions
  (+2.9 s: 52 GB more through the mapped upload buffers, on the fold thread). The decoders'
  base decodes run slower beside the planning (member 1: 216 ms against 147 ms off).
- Not done: uploading only the companion rows near bright tiles; a planner that runs off the
  decoders' critical path; the preview pass's 27 distinct companions (it folds every eighth
  frame, so it shares none).

## Arms run (orchestrator, idle PC, 2026-11-29 evening; MEASURED)

`time-arm.py` under the bench lock after a quiet-CPU wait, a warm cache per stack and engine,
other processes 4.8 to 7.6 % of the CPU during the arms; engines: release builds of
`64f0d23e5` (ref) and `43b7dd12a` (new: this branch merged). Records:
`experiments/n11-perf-2026-11-29/arms.jsonl` (labels `s29gpu-*`, `s28gpu-*`, `zero-*`,
`s29cpu-*`, `s28cpu-*`).

| Stack, fold | ref, fusion on | new, fusion on | new, `STREHL_HIGHLIGHT_FUSION=off` |
| --- | --- | --- | --- |
| s29, GPU | 46.6, 47.3 s | 34.2, 34.3 s | 17.5, 17.7 s (ref 18.4 s) |
| s29, CPU | 244.6 s | 229.4 s | 184.8 s |
| s28, GPU | 52.7, 53.1 s | 39.6, 39.5 s | 19.5 s |
| s28, CPU | 263.7 s | 241.5 s | |
| s26 (88 highlight groups), GPU | 37.9 s | 30.1 s | |
| z (no highlight group), GPU | 14.3 s | 14.3 s | |

- Fusion's overhead on the GPU fold: s29 +29 s to +16.6 s, s28 +33 s to +20 s.
- `STREHL_HIGHLIGHT_WARM=one-thread`: 34.8, 33.9 s against 34.2, 34.3 s with the pool: no
  gain, the default stays `pool`.
- Zero cost where there is nothing to fuse (z: the same time and file on both engines).
- Pixels (decoded arrays): every new arm equals the ref arm of the same switches, GPU and CPU
  fold, full renders of s29, s28, s26 and z (hashes in the N11 record's pixel list). Item 6
  below is done.

The list as it was owed:

1. s29 GPU (`--gpu auto`): this branch, twice; `64f0d23e5`, twice; `STREHL_HIGHLIGHT_FUSION=off`
   on this branch, twice (off must equal the reference's off time and file).
2. s29 GPU with `STREHL_HIGHLIGHT_WARM=one-thread`, twice (keep it only if faster).
3. s29 CPU (`--gpu off`): this branch, `64f0d23e5`, and fusion off, once each.
4. s28 (`stack-1795860804269-14989`) GPU twice and CPU once, both engines, and fusion off.
5. s26 (`stack-1795713444768-14989`) GPU, both engines: it **has** highlight groups (88), so it
   is not the zero-cost stack. For zero cost use a four-shot stack without highlight groups,
   e.g. `stack-1795433406862-8651` (188 planes): both engines, GPU, same file expected.
6. Pixel identity of the full CPU folds (s29, s28) and full s28 GPU: compare decoded arrays
   (`ident.py` hashes them) with `64f0d23e5`'s.

## Files

- `bench.py` (an arm under the bench lock, decoded-array hashes, peak memory, CPU),
  `arms.py` (a list of arms), `ident.py` (identity renders at idle priority),
  `arms.jsonl`, `identity.jsonl`. Paths inside the scripts are this machine's scratch
  folders.
