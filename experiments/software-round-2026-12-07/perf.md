# Perf lane: where a default render spends its time, and the reference-tile gather

Software round of 2026-12-07, evening. The task: profile the render the owner gets now
(origin/main) on two captures, first render and later render, GPU fold and CPU fold, and speed up
the largest items without changing a pixel (rule 50), timed per rule 51.

Worktree `C:\strehl-wt\perf`, branch `sw/perf`. Release CLI built there (`cargo build --release
--locked -p strehl-cli --bin strehl`, "Compiling strehl-cli" seen for every binary). Host: the
owner's workstation, 32 logical CPUs, RTX 5090, captures on D:. Every timed run held
`C:\strehl-scratch\sw\locks\host-quiet.lock` and started only on a quiet host. Quiet means no cargo,
rustc, other strehl or busy python, and no `Wow.exe`; the installed capture receiver is exempt.
Each run recorded the host load before it and any intruders after it.

The captures:

| Name | Folder | What |
| --- | --- | --- |
| butterfly | `D:\StrehlCaptures\stack-1796648455445-2293` | f/8, 99 four-shot planes, 1/10 + 1/100 s ladder |
| scarab | `D:\StrehlCaptures\stack-1796268703331-23913` | green scarab |

Scripts are in [perf/](perf/).

- [perf/prof.py](perf/prof.py) is the driver. It sets the desktop's exact render environment
  (`crates/strehl-ui/src/jobs.rs` `render_command`, default settings, no `RAYON_NUM_THREADS`), adds
  `STREHL_FOLD_TRACE=1` and a private `STREHL_CACHE_DIR` per capture, runs the render under
  [perf/trace.py](perf/trace.py), hashes the outputs, and deletes them.
- "Cold" means the private cache was emptied (except its `gpu/` self-test record) before the run,
  as for a first render. "Warm" means the cache was kept, as for a later render.
- [perf/stages.py](perf/stages.py) cuts a trace at the render's own stage lines.
- [perf/threads.py](perf/threads.py) gives per-thread CPU.
- All three trace tools are copies of the 2026-11-18 tools. They write to `STREHL_PERF_OUT`
  (scratch), never beside the scripts.

## Summary

- **Profile** (section 1). On the default GPU fold the later render's critical path is:
  - the lateral-colour preview;
  - the main fold, which is decoder-bound: on the butterfly the fold thread waits on decodes for
    28 of 37 s, and highlight planning is 65 % of the decoders' work;
  - the reference-tile gather;
  - the restoration.
  The gather was the second largest item on the butterfly: 10.5 s of 62.2 s.
- **Optimised: the reference-tile gather** (sections 2 and 3, default on, pixels unchanged).
  147 and 163 of the 200 planned tiles are refused by the restoration near clipping, yet the
  gather fetched their frames. The preview also predicted the wrong tiles for capture. Now the
  gather skips refused tiles, and the preview predicts the cool ones (`STREHL_REFERENCE_PREDICT`,
  default `cool`). Frames decoded again fall from 44 to 12 (butterfly) and from 59 to 11 (scarab).
- **Timings** (section 5, MEASURED, medians, interleaved, host-quiet lock):

  | Render | GPU fold | CPU fold |
  | --- | --- | --- |
  | Butterfly, later | 62.3 → **55.4 s (-11 %)** | 182.5 → 173.9 s (-5 %) |
  | Butterfly, first | 89.8 → **80.3 s (-11 %)** | 221.5 → 210.3 s (n = 1) |
  | Scarab, later | 36.1 → **33.7 s (-7 %)** | 211.8 → 207.2 s (-2 %) |
  | Scarab, first | 59.2 → **56.5 s (-5 %)** | 254.3 → 252.6 s (n = 1) |

- **Identity** (section 4, VERIFIED): masters and photograph pixels are bit-identical across
  every arm, both folds, first and later render, both subjects. The capture check matches every
  captured crop, and byte-freeze holds.
- **Q13** (`e052b34da` against `15754fa69`, as the root asked): no time difference is resolved on
  the first render, about ±2 %. The 2.4 GB of slots are verifiably released at the fold's end.
- **Next** (section 6): highlight planning on the decoder threads (butterfly 3.2 s a plane;
  about 8 to 12 s), keeping the highlight plan across renders (owner decision), and the preview
  pass.

## 1. The profile (origin/main `db05683f2`, the current default)

The base build is origin/main at `db05683f2`: the code of `e052b34da`, with the glint layer off
(`80fada102`). MEASURED, GPU fold (RTX 5090), from one run of each arm in the campaign of section 5.
The butterfly first render is the 20:39 run (86.5 s); the others are each arm's last run. The runs are `c3-<capture>-gpu-<cold|warm>-base`, cut by
[perf/stages.py](perf/stages.py).

- "cores" is the average of busy logical CPUs (user plus kernel) over the stage.
- "Wall" is in seconds.
- The preview is the lateral-colour preview: every 8th frame, folded and collapsed.
- The main fold runs on the device, fed by 16 decoder threads.

| Stage | Butterfly first render | Butterfly later render | Scarab first render | Scarab later render |
| --- | --- | --- | --- | --- |
| Alignment (in-focus survey and solve) | 11.6 (23.7 cores, 17.2 GB read) | 0.1 (journal) | 17.3 (23.0 cores, 18.2 GB) | 0.1 |
| Preview pass (13 / 23 frames) | 11.6 (22.9 cores) | 9.4 (22.8 cores) | 7.3 (18.7 cores) | 6.0 (21.4 cores) |
| Main fold | **46.9** (26.4 cores, GPU 31 %, 32.7 GB) | **37.3** (26.3 cores, GPU 16 %) | **25.4** (22.4 cores, GPU 83 %) | **21.1** (25.7 cores, GPU 45 %) |
| Half-stacks | 0.7 | 0.7 | 0.9 | 0.8 |
| Reference-tile gather | **11.7** (19.6 cores, 10.3 GB, 44 frames) | **10.5** (19.9 cores, 10.3 GB) | 3.9 (15.2 cores, 59 frames) | 4.0 (13.9 cores) |
| Optical restoration | 2.3 (8.4 cores) | 2.4 (8.2 cores) | 2.6 (6.9 cores) | 2.5 (6.9 cores) |
| Write (master, photograph, depth) | 0.9 | 0.9 | 1.0 | 0.9 |
| Exit (freeing memory, 98 % kernel) | 0.8 | 0.7 | 0.6 | 0.6 |
| **Total** | **86.5** | **62.2** | **58.9** | **36.0** |

**Inside the main fold** (`STREHL_FOLD_TRACE`, same runs). The fold thread waits for decoded
frames most of the time, so the decoders are the critical path:

| | Butterfly first | Butterfly later | Scarab first | Scarab later |
| --- | --- | --- | --- | --- |
| Fold thread waiting for decodes | 39.4 s of 46.7 | 28.1 s of 37.2 | 14.6 s of 25.2 | 9.5 s of 21.0 |
| Decoder threads busy / idle (16 threads) | 587 / 112 s | 496 / 66 s | 335 / 41 s | 273 / 41 s |
| ... highlight planning | 325 s (3.28 s a plane) | **321 s (3.24 s a plane)** | 108 s | 83 s |
| ... members 2-4 | 231 s | 148 s | 192 s | 143 s |
| ... Q13 group checks (first render only) | 36 s | — | 124 s | — |

**Critical path.**

- Later render (the owner's usual case):
  - preview pass, then main fold, then gather, then restoration.
  - On the butterfly the fold is 60 % of the wall, and within the fold the decoders' highlight
    planning is 65 % of their busy time.
  - Before this lane, the reference gather was the next largest item: 17 % of the butterfly's
    later render, on the critical path after the collapse.
- First render: alignment and the group checks come on top.
  - Alignment: 11.6 s butterfly, 17.3 s scarab, nearly all cores, then journalled.
  - Group checks: about 9.7 s (butterfly) and 4.3 s (scarab) more fold wall than the later
    render.
- The CPU stays near saturation (22 to 26 of 32 logical CPUs) through the alignment, the preview,
  the fold and the gather. The restoration, half-stacks, write and exit run at 1 to 17 cores.
- The device is far from saturated on the butterfly (16 % mean in the later fold) and busier on
  the scarab (45 %).

**CPU fold** (`STREHL_GPU_FOLD=off`, the base build). MEASURED, one run of each, wall seconds:

| Stage | Butterfly first | Butterfly later | Scarab first | Scarab later |
| --- | --- | --- | --- | --- |
| Alignment | 11.6 | 0.2 | 17.1 | 0.2 |
| Preview pass | 21.6 (26.7 cores) | 15.3 (27.5 cores) | 21.5 (27.1 cores) | 16.6 (26.5 cores) |
| Main fold | **164.9** (27.5 cores, 70 GB read) | **144.2** (27.0 cores) | **203.3** (27.5 cores) | **182.5** (27.4 cores) |
| Half-stacks | 2.6 | 2.6 | 2.3 | 1.8 |
| Reference-tile gather | 15.2 (64 frames) | 14.5 (64 frames) | 4.9 (88 frames) | 5.4 (88 frames) |
| Optical restoration | 3.6 | 3.6 | 3.6 | 3.5 |
| Write and exit | 1.8 | 1.9 | 1.7 | 1.7 |
| **Total** | **221.4** | **182.4** | **254.2** | **211.7** |

- On the CPU fold the fold itself is the critical path (79 to 86 % of the wall) and the machine is
  saturated (27.5 of 32 logical CPUs).
- Q18 capture is a GPU-fold feature, so the CPU fold gathers every reference frame again: 64 and
  88 frames. Change 1 still applies there. On the new build's later render the gather falls
  14.5 s to 0.45 + 9.1 s on the butterfly (42 frames), and 5.4 s to 0.47 + 2.4 s on the scarab
  (50 frames).

## 2. The reference-tile gather: why it was slow

The optical restoration plans 200 tiles (256 px) by their confident fraction. Each tile references
the two folded frames nearest its median focus (`optical_restore::plan_tiles`). Q18 (round 2)
captures a tile's reference crops during the main fold when the lateral-colour preview predicted
the tile. The preview predicts the tiles most of whose cells show a confident peak in its coarse
depth map, three frames either side of the predicted focus. After the collapse,
`gather_restoration_references` decodes again every frame that still owes a crop, and reads its
rows and columns.

The restoration then refuses any tile whose crop in the final merged planes has a sample above
`CLIP_FRACTION` (0.8) of the range (`restore`, unless `STREHL_RESTORE_TILES=capped`).
The gather did not know this. It fetched references for tiles the restoration would throw away.

MEASURED (diagnostic counters added to a scratch build only, not committed, GPU fold, warm cache):

| | Butterfly | Scarab |
| --- | --- | --- |
| Planned tiles refused near clipping in the merged planes | 147 of 200 | 163 of 200 |
| Crops captured during the fold (before) | 172 of 400 | 182 of 400 |
| Frames gathered again after the fold (before) | 44 | 59 |
| ... with refused tiles skipped (change 1 alone) | 31 | 32 |
| ... with change 1 and change 2 | 12 | 11 |

Every crop the fold missed belonged to a tile the preview did not predict. The restoration keeps
the cool tiles (not near clipping), and on the butterfly most cool tiles had no confident preview
peak. Only 44 of the 106 crops of kept tiles were captured. On the scarab the predicted focus was
also biased: the plan's reference frame minus the predicted focus had a median of +3 frames
(p95 +7). The butterfly's median was 0 (p5 -1, p95 +1).

On the butterfly the gather took 10.6 s of the later render's 62.7 s. It ran after the collapse
on the critical path, at 21 cores, reading 10 GB (old default, `ab-bfly-gpu-warm-base`).

## 3. The changes (default on, pixels unchanged)

**Change 1: gather only for tiles the restoration can use.** The gather moved from beside the
half-stacks to after the collapse, where the merged planes exist.

- `optical_restore::refuse_hot_tiles` marks each planned tile whose crop in those planes is near
  clipping. It uses the same test as `restore` (the new free function `clipped`, which `restore`
  now calls as well).
- `reference_windows`, `crops_of` and `observe` skip marked tiles. `restore` asserts that each
  marked tile is still near clipping in the planes it restores, and refuses it as before.
- Nothing is marked when the tiles are capped, when `STREHL_OPTICAL_RESTORE_DUMP` is set, or under
  `STREHL_CAPTURE_CHECK`, so the dump and the capture check see every tile.

The cost of the move is that the gather no longer overlaps the half-stacks. The half-stacks take
0.6 to 0.7 s on the butterfly.

**Change 2: predict the tiles the restoration keeps** (`STREHL_REFERENCE_PREDICT`, default
`cool`; `confident` restores the previous prediction exactly).

- `predict` takes every tile at the preview's filled depth, ranked by its count of confident
  cells.
- After the preview's own collapse, `keep_cool_predictions` drops the tiles near clipping in the
  preview's merged planes (the same test, on the analysis grid both passes share). It keeps at
  most 250.
- The capture window becomes 3 frames before to 6 after the predicted focus (was ±3), to absorb
  the scarab's bias.
- The cap exists because the uncapped prediction kept 567 scarab tiles: 5,670 crops, about 5 GB
  of host memory, and an 11.7 s `use_captured` under load. 250 tiles at ten crops of 888 KB
  is about 2.2 GB, about what the old butterfly prediction held.

**Why no pixel can change (ARGUED, then VERIFIED below).**

- A refused tile contributes nothing to the restoration: `restore` skips it before reading its
  references. Change 1 only avoids fetching references for those tiles. The assertion in
  `restore` guarantees that the tiles skipped are exactly the ones it would refuse.
- The prediction decides only where a crop comes from: captured during the fold, or gathered
  after it. Both come from the same samples through the same warp and kernel. Q18 established that
  they are bit-identical, and `STREHL_CAPTURE_CHECK=1` re-verifies it on every captured crop.
- A wrong prediction costs time or memory, never a pixel.

Unit tests (in `optical-restore.rs`):

- `a_tile_near_clipping_is_refused_and_not_gathered`
- `the_cool_prediction_takes_every_tile_but_the_hot_ones`

## 4. Identity (rule 50)

VERIFIED on every timed run. prof.py hashes the linear master file (SHA-256) and the decoded
pixels of the photograph TIFF (dtype, shape and bytes, read with tifffile) before it deletes them.
The comparison is against the build being replaced (`base`, origin/main `db05683f2`) and against
`15754fa69` (`q0`).

| Capture | Master | Photograph pixels | Builds and folds that wrote exactly these |
| --- | --- | --- | --- |
| Butterfly | `3186746478f6` | `7e4f1b7150c2` | q0, base, new, conf; GPU first and later render; CPU fold, first and later render, base and new |
| Scarab | `f60451b2f063` | `4c6f2efa1b20` | q0, base, new, conf; GPU first and later render; CPU fold, first and later render, base and new |

- The scarab master equals the review lane's glint-off hash for this capture (review.md 1.1).
- The default before `80fada102` (glint layer on) behaved the same. On b2b298353 and the change on
  top of it, all masters and pixels were identical:
  - butterfly `01f22a79fa22` / `93c3947de107` (GPU fold, and the CPU fold of both builds);
  - scarab `9e6f95f5cbe4` / `bb6a7dcf2704` (GPU fold).
- `STREHL_CAPTURE_CHECK=1` on the new build (untimed, BelowNormal priority, under
  `render.lock`): "89 captured crops equal the gathered ones bit for bit" on the butterfly and 64
  on the scarab. Both runs wrote the hashes above.
- `cargo test --release --locked -j 8 -p strehl-cli --test byte-freeze`, run under `render.lock`
  with [perf/with-render-lock.py](perf/with-render-lock.py): 5 passed (all five
  `coffee-bean-20-gate2-*` rows HOLD; "Finished", the test binary compiled from this change just
  before). The clippy follow-up (`sort_by_key`, the same stable order) came after it.
- `cargo test --release --locked -j 8 -p strehl-cli --lib optical_restore`: 13 passed, including the
  two new tests.
- `cargo clippy --locked -j 8 -p strehl-cli --lib --tests --no-deps`: no warning in my hunks; the 42
  remaining warnings are elsewhere and pre-existing.
  - `--all-targets` stops on a pre-existing error in the example
    `experiments/raw-quality-2026-10-27/native-spectral-fusion/pilot/native-cfa-develop.rs`
    (`image_out::Tone` has no `body`).
- rustfmt (`experiments/opportunities-impl-2026-12-05/analysis/fmt-mine.py`): 0 hunks in my
  changes.
- After rebasing onto `ea3c11b88` (the a23 and gs3b lanes' work, both default off; gs3b changed
  `restore`'s signature), the rebased build (executable `9613612726843331...`) passes the 13
  `optical_restore` tests. Untimed under `render.lock`, it writes the same hashes: scarab
  `f60451b2f063` / `4c6f2efa1b20`, butterfly `3186746478f6` / `7e4f1b7150c2` (GPU fold, later
  render).
- `scripts/check-defaults.py`: `STREHL_REFERENCE_PREDICT` is declared. 13 undeclared switches
  remain, as on origin/main.

## 5. Timings (rule 51)

**Arms** (executables in scratch, built in the worktree):

| Arm | Build | Executable |
| --- | --- | --- |
| `q0` | `15754fa69` | SHA-256 `40CA0666C8AD1767...` |
| `base` | origin/main `db05683f2` (the build being replaced) | `69550DD1618604FD...` |
| `new` | `base` plus this lane's two commits | `8B5993F056B38F63...` |
| `conf` | `new` with `STREHL_REFERENCE_PREDICT=confident` | change 1 alone |

**Method.**

- Desktop environment as in the header.
- Arms interleaved in rotating order within each capture.
- First render = cold cache; later render = warm cache.
- Every run waited for a quiet host and held `host-quiet.lock`. Holds were at most 27.5 minutes,
  each followed by 25 minutes free.
- A 2-second host watcher ([perf/watch-host.py](perf/watch-host.py)) logged foreign processes
  from 20:24 on. It logged nothing during any timed run.

**Discarded run.** `c3-bfly-gpu-cold-q0` started at 20:23:04, inside the a23 and gs3b lanes'
builds (20:22:30 to 20:24:10), which began under my lock. The before/after check missed them,
which is why the watcher was added. The run was discarded and its interleaved triple rerun at
23:34.

Host load before each run: 0.3 to 2.1 % CPU, 50 GB or more free. All runs exited 0.
[perf/summarise.py](perf/summarise.py) prints the table from `runs.jsonl`.

### GPU fold (the desktop's default)

MEASURED, wall seconds, median (min to max, n):

| Render | base (main) | new | change | conf (change 1 alone) |
| --- | --- | --- | --- | --- |
| Butterfly, later render | 62.3 (62.0 to 65.0, 3) | **55.4** (54.9 to 55.8, 3) | **-6.9 s, -11 %** | 59.0 (58.8 to 59.7, 3) |
| Butterfly, first render | 89.8 (86.6 to 93.0, 4) | **80.3** (78.3 to 81.7, 4) | **-9.5 s, -11 %** | — |
| Scarab, later render | 36.1 (35.5 to 36.4, 3) | **33.7** (33.3 to 33.8, 3) | **-2.4 s, -7 %** | 34.3 (33.9 to 34.3, 3) |
| Scarab, first render | 59.2 (59.0 to 60.0, 3) | **56.5** (56.3 to 56.8, 3) | **-2.7 s, -5 %** | — |

- Every range is disjoint from the base's.
- User CPU falls with the wall: butterfly later render 1388 to 1226 s (-12 %), scarab 713 to
  674 s.
- The saving is where section 2 put it. Butterfly later render, stage tables of the last runs:
  - reference gather 10.5 s becomes 0.24 + 2.96 s (12 frames, 2.7 GB read instead of 10.3);
  - half-stacks 0.73 s become 0.63 s;
  - the main fold, which now captures more crops, 37.2 s becomes 38.1 s (within the run spread:
    the old default's pair measured 36.9 and 36.75 s).

**Old default (glint layer on), the campaign before the root's `80fada102`** (MEASURED,
`ab-*` runs, 17:57 to 18:24, host-quiet.lock held, no intruders recorded):

- Butterfly later render, GPU: 62.8 (62.5 to 63.3) became 54.5 (54.3 to 54.5); confident 59.0.
- Scarab: 36.0 (35.7 to 36.0) became 33.3 (33.3 to 33.4).
- First render, n = 1: butterfly 85.9 became 77.4; scarab 59.0 became 56.6.
- CPU fold, butterfly later render, n = 1: 185.9 became 178.5.

### CPU fold (`STREHL_GPU_FOLD=off`)

MEASURED, wall seconds, median (min to max, n), same method and windows:

| Render | base (main) | new | Change |
| --- | --- | --- | --- |
| Butterfly, later render | 182.5 (182.0 to 183.1, 3) | **173.9** (173.4 to 176.1, 3) | **-8.6 s, -5 %** |
| Scarab, later render | 211.8 (210.5 to 211.8, 3) | **207.2** (205.7 to 209.7, 3) | **-4.6 s, -2 %** |
| Butterfly, first render | 221.5 (1) | 210.3 (1) | -11.2 s |
| Scarab, first render | 254.3 (1) | 252.6 (1) | -1.7 s |

- The later-render ranges are disjoint.
- The first render was measured once per arm, for the profile; its differences are indicative
  only.
- The CPU fold gains only from change 1, because Q18 capture is GPU-only. The gather falls 14.5 to
  9.6 s on the butterfly and 5.4 to 2.9 s on the scarab (section 1), and the fold is unchanged.
- MEASURED, the change costs nothing when its feature does no work:
  - `STREHL_REFERENCE_PREDICT=confident` keeps change 1 and drops change 2. It is faster than base
    on both subjects (GPU table).
  - On the CPU fold, where the prediction is idle, the new build is still faster.

### The fixes lane's Q13 change (`e052b34da` against `15754fa69`), as the root asked

What `e052b34da` changes:

- a device failure falls back to the CPU;
- it waits up to 2 s for `map_async` callbacks;
- the about 2.2 GB of group-check slots are released when the render's fold ends.

The comparison is the first render (cold, journal-less: `edges/`, `groups/`, warp maps and
cutoffs emptied), GPU fold, interleaved with this lane's arms. MEASURED, wall seconds, median
(min to max, n):

| Capture | `15754fa69` (q0) | `e052b34da` (base) | Difference |
| --- | --- | --- | --- |
| Butterfly | 88.2 (86.5 to 88.4, 3) | 89.8 (86.6 to 93.0, 4) | +1.6 s median; ranges overlap |
| Scarab | 59.6 (59.2 to 59.7, 3) | 59.2 (59.0 to 60.0, 3) | -0.4 s; ranges overlap |

- No change in time is resolved at this precision, about ±2 %.
- The butterfly's 93.0 s base run was the first run of its window (23:34), nearly three hours after
  the capture was last read. Without it the base median is 88.3 s.
- The masters and pixels are identical (section 4).
- MEASURED, the slots are released:
  - The traces' device memory after the fold drops from 18,335 MiB to 15,957 MiB in `e052b34da`'s
    first render, before the gather and restoration.
  - `15754fa69` holds 18,337 MiB through the restoration.
- The fallback never fired on these runs. No `group check :` line appeared in any first-render
  log, and every check ran on the device: "199 measured on the device" on the butterfly, 273 on
  the scarab.

## 6. Next opportunities

Ranked by the later render's wall on the GPU fold, with the new build's own figures.

1. **Highlight planning on the decoder threads.**
   - Butterfly: 321 of 496 decoder-busy seconds in the later render, 3.24 s a plane. The fold
     thread waits on the decoders for 28 of its 37 s.
   - Scarab: 83 of 273 s.
   - The planning prepares each plane's highlight companions: rebuilt highlight groups, the
     structure test and shift, and the ladder fuse of the 1/10 and 1/100 s groups.
   - DERIVED: halving it would take about 160 s of decoder work off 16 threads, about 10 s. The
     fold would then sit near its members-2-4 and device floor, so roughly 8 to 12 s off the
     butterfly's later render (of 55), and 2 to 4 s off the scarab's. It also speeds the preview
     pass, whose 13 frames spend 49 s of decoder time in the same planning.
   - Needs a profile inside the planning first. The owner has accepted its cost once
     (`30bf93f5e`); a speed-up must keep the pixels.
2. **Keep each plane's highlight plan across renders.** It is a pure result of the RAWs and the
   settings, like the alignment and group journals.
   - ARGUED: this would remove most of item 1 from every later render. Estimate 10 to 15 s on the
     butterfly, at the cost of a per-capture cache file.
   - The owner decides: disk, and invalidation when the highlight settings change.
3. **The preview pass:** 9.4 s butterfly and 6.0 s scarab on every render. It is decode-bound
   like the fold, so item 1 helps it. Caching the measured lateral-colour residual was considered
   and not recommended in plan Q10.
4. **What remains of the gather:** 3.0 s butterfly (12 frames) and 1.3 s scarab (11 frames).
   - These are crops the capture window missed: reference frames more than 3 before or 6 after
     the predicted focus, or tiles beyond the 250 kept.
   - A per-tile window from the preview's own depth spread could take most of it, for 1 to 3 s.
5. **Restoration, write and exit:** 2.0 to 2.4 s, 0.9 s and 0.6 to 0.7 s. They run at 6 to
   17 cores. The exit is the process freeing about 16 GB (98 % kernel). Small.
6. **First render only:**
   - Alignment takes 11.6 s (butterfly) and 17.3 s (scarab) at 23 cores.
   - The group checks add about 9.7 s and 4.3 s of fold wall; there are 199 and 273 device
     checks.
   - Both are journalled, so they are paid once per capture.

The fold itself is not the limit on the butterfly: the device averages 16 % during the later
render's fold. More decoder parallelism is not available either: 22 to 26 of 32 logical CPUs are
already busy. The lever is the decoders' work per plane.
