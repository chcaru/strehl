# Plan lane: inside highlight planning, its speed-up, and the highlight-plan journal

Round of 2026-12-08 ([README](README.md)). Worktree `C:\strehl-wt\plan`, branch `sw/plan`, from
origin/main `d05aaee05`. Scripts in [plan/](plan/): the perf lane's driver and trace tools
(`prof.py`, `trace.py`, `stages.py`, `summarise.py`, `watch-host.py`, `with-render-lock.py`),
copied and pointed at `C:\strehl-scratch\sw\plan`, plus `companion-size.py`.

Host: the owner's workstation, 32 logical CPUs, RTX 5090, 62 GB, captures on D:.

| Capture | Path | Planes | Highlight companions | On disk |
| --- | --- | --- | --- | --- |
| butterfly | `D:\StrehlCaptures\stack-1796648455445-2293` | 99 four-shot | every 2nd plane, two-rung ladder 1/10 + 1/100 s: 50 companions, 99 base frames use them | 36 GB, 796 `.straw` |
| scarab | `D:\StrehlCaptures\stack-1796268703331-23913` | 182 four-shot | every 2nd plane, one exposure: 91 companions | 33 GB, 1124 `.straw` |

Every render below is the desktop's render (`prof.py`: `stack <dir> --merge pyramid --srgb`
with the desktop's environment, `STREHL_FOLD_TRACE=1`, a private `STREHL_CACHE_DIR` per capture;
cold empties it, warm keeps it). "First render" is cold, "later render" is warm.

## Binaries

| Label | Code | SHA-256 (first 16) | `--version` |
| --- | --- | --- | --- |
| base | origin/main `d05aaee05` | `917a99b13d4bf58f` | `d05aaee05` |
| instr | base + the trace steps only | `de481f53db48647e` | `d05aaee05-dirty` |
| n1 | `ac1a4355f` (pushed as `1fb0ae797` after a rebase over a docs-only commit) | `ae3bdce31ee744bf` | `ac1a4355f2f3` |

All `cargo build --release --locked -j 8 -p strehl-cli --bin strehl`, NASM from
`%LOCALAPPDATA%\bin\NASM`.

## 1. Inside highlight planning (MEASURED)

`STREHL_FOLD_TRACE=1` now splits highlight planning into its steps (`fold-trace.rs`, 12 new
rows, each the wall time on the thread that ran it, summed over calls):

| Row | What it covers | Thread |
| --- | --- | --- |
| `hl: companion get (load/wait)` | a decoder asking for its companion: waiting for a loader, or decoding it itself | decoder |
| `hl: companion decode+judge` | one companion made ready: the rows below | loader (or decoder) |
| `hl:   RAW files (comp+rungs)` | archive decode of the companion's four files, and each rung's four | loader |
| `hl:   group measurements` | `measure_cached` (the group journal; cold = measured) | loader |
| `hl:   rebuild (N11)` | `rebuild_companion` of a demoted group | loader |
| `hl:   ladder fuse (N13)` | `fuse_ladder`: per rung its data ratio, shift and pair fit, then the rewrite of every photosite | loader |
| `hl:     of which rung measure` | the rung's data ratio + shift + pair fit | loader |
| `hl: data ratio` | the base frame's data ratio | decoder |
| `hl: shift measured` / `shift awaited` | the companion's registration to the base (one frame measures, the pair's other waits) | decoder |
| `hl: brightness map` | the base frame's `Bright` (read by the fit) | decoder |
| `hl: ratio fit` | `fit_pair`: ratio cells + hand-over | decoder |

Run: `python prof.py --cli=C:/strehl-scratch/sw/plan/bin/strehl-instr.exe --tag-prefix=prof1
--no-lock --no-quiet bfly:gpu:cold bfly:gpu:warm scarab:gpu:cold scarab:gpu:warm` (untimed,
under render.lock; outputs hashed and equal to the base, section 4).

Main fold, GPU, later render (seconds summed over threads; walls are this untimed run's):

| Row | Butterfly (wall 59.5 s) | Scarab (wall 35.3 s) |
| --- | --- | --- |
| fold / fold thread waiting for decodes | 40.3 / 32.2 | 22.0 / 9.6 |
| companion get (load/wait) | 191.7 over 198 | 0.0 over 364 |
| companion decode+judge | 139.7 over 45 (3.10 s each) | 30.8 over 89 (0.35 s each) |
| of which RAW files | 31.2 over 90 | 30.1 over 89 |
| of which group measurements | 0.6 | 0.4 |
| of which rebuild (N11) | 13.9 over 11 | 0.4 over 39 |
| of which ladder fuse (N13) | 94.0 over 45 (2.09 s each) | none (no ladder) |
| of which rung measure | 45.9 | none |
| data ratio | 1.9 | 3.7 |
| shift measured | 24.9 over 37 | 20.0 over 68 |
| shift awaited | 27.5 over 41 | 19.9 over 51 |
| brightness map | 17.0 over 99 | 12.6 over 182 |
| ratio fit | 68.2 over 99 (0.69 s each) | 36.2 over 182 (0.20 s each) |

The preview fold (13 planes) adds 54 s (butterfly) and 21 s (scarab) of the same rows.

What the rows say (DERIVED from the table):

- **The butterfly is loader-bound.** Three loaders each spend 3.1 s per laddered companion:
  45 companions x 3.1 s / 3 = 46 s, more than the 40 s fold. The decoders' 192 s of
  "companion get" is waiting for those loaders, and the fold waits 32 s of 40 for decoders.
  Of a companion's 3.1 s, 2.1 s is the ladder fuse (half its rung measurement, half the
  rewrite of all 4 x 30 M photosites, because a ladder rescales every sample by its scale
  of about 2.46), 0.7 s its eight RAW files, 0.3 s an N11 rebuild on average.
- **The decoders' own share is the ratio fit, the shift and the brightness map:** 68 + 52 +
  17 s on the butterfly, 36 + 40 + 13 s on the scarab. Each is a pure function of the
  frames and settings, recomputed on every render.
- The scarab's companions are plain groups: their RAW decode is 30 of their 31 s.

CPU per step, one laddered companion (the ignored test `bench_ladder_steps`, butterfly
plane 0, best of 3, process CPU time at 15.6 ms granularity; the run overlapped a cargo
build, so the walls are not evidence, the CPU split is):

| Step | CPU s |
| --- | --- |
| loader: companion files + judge | 0.53 |
| loader: rung files + judge | 0.58 |
| loader: rung shift | 0.92 |
| loader: ladder fuse, all of it | 3.17 |
| decoder: shift | 1.16 |
| decoder: ratio cells (the fit) | 3.16 |

`fit_pair` is about 3.1 CPU-s per base frame, about 300 CPU-s a butterfly render: the largest
single item. Highlight planning totals about 600 CPU-s of the warm butterfly render's 1238
user-s (DERIVED: bench CPU per step times the trace's call counts).

## 2. The speed-up, output unchanged

Four changes, each bit-identical by construction (ARGUED per item, VERIFIED end to end in
section 4):

| # | Change | Why it cannot change a pixel |
| --- | --- | --- |
| S1 | A ladder's shortest rung no longer builds a brightness map. The map of rung *i* is built only when rung *i+1* is measured against it. | The map was read only by the next rung's fit (`prev_bright`) and by `value_from` for longer rungs; the shortest rung's map was never read. |
| S2 | `STREHL_HIGHLIGHT_LOADERS` (1-16, default 3) and `STREHL_HIGHLIGHT_LOAD_AHEAD` (0-64, default 0): how many companion loaders a fold pass starts and how far past the decoders' window they decode. | Scheduling only: which thread decodes a companion, never what it computes. Defaults unchanged. |
| S3 | `Assembled` finds a photosite's three other members from a four-entry parity table (`members_at`) instead of calling `site_members` per sample, and `ratio_cells` reads the base's three colours in one call (`sample3`). | `site_members` depends only on the parity of (x, y) (`rem_euclid`); each colour's sum keeps its order of addition. Test `sample3_is_three_samples` compares bits against `sample` and `site_members` on synthetic frames, three offset sets, with and without a group, every row and every fifth column including three outside each edge. |
| S4 | A ladder's tiles under the ramp (most of the frame) are rescaled by `rescale_run`, integer rounding in a loop the compiler vectorises, instead of the per-photosite blend path. | Test `rescale_run_is_the_per_sample_rescale`: for every u16 code, at eight scales from 1.0000001 to 101.3 and five blacks from 0 to 2048, `rescale_run` writes the same u16 as `((v - black) * inv + black).round().clamp(0, STORE_MAX) as u16`. The fast path runs only when `black >= 0` (the proof's condition); otherwise the old path runs. |

CPU per step after S1, S3, S4 (bench `bench_ladder_steps`, butterfly plane 0, same caveat
as section 1: process CPU, contaminated walls): decoder ratio cells 3.16 -> 2.02 CPU-s (S3,
-36 %); the rung brightness map no longer runs (S1: 17 ms wall, a few hundred CPU-ms, per ladder).
The ladder fuse's CPU figure is too noisy on that host to quote; the renders' traces
(section 5) carry S4's effect.

## 3. The owner's question: how much to save for the highlight plan between renders

"How much would be saved to disk for the highlight plan between renders?" Two kinds of thing
could be kept per capture:

### (a) The small decisions only (built, default off)

Highlight planning's measured numbers are pure results of the files and the settings, like
the group measurements the group journal already keeps:

- each companion's shift against the base group it is fused into (one per pair; the pair's
  other frame waits for it);
- each base frame's exposure-ratio fit to its companion (ratio, hand-over, its refusals);
- each ladder rung's pair measurement against the rung before it (ratio, shift, its refusal
  and the note the render prints).

With `STREHL_HIGHLIGHT_PLAN_JOURNAL=on` they go to
`<cache root>/highlight-plans/<capture leaf>-<digest16>.jsonl`, one JSON line per
measurement, exactly as the group journal is laid out: the same cache root
(`STREHL_CACHE_DIR`, else the user cache; never the capture folder), appended, a torn last
line skipped. A record's key is the SHA-256 of:

- each file's archive SHA-256 (`strehl_raw::archive_sha256`, the 48-byte header the full
  decode verifies; a file that is not an archive is never journaled), for the base group,
  the companion and every rung;
- the exact bits of every number the measurement is given (placements `t` and `t_c`, the
  start, the commanded ratios, the plant, the scale), and the lateral-colour profile;
- a fingerprint of the settings: the journal's version, the group check's version, the
  build's identity (`STREHL_BUILD_ID`) and every `STREHL_*` variable in the environment
  except nine that cannot change a measurement (cache dir, trace, report, the journal switch
  itself, the two loader knobs, `STREHL_HIGHLIGHT_WARM`, perf output, UI progress). So any
  highlight setting, any other `STREHL_*` setting and any new build re-measure.

The noise model is not a separate key part: both measurements derive it from the files'
metadata and the build's profiles (`noise_model_for(camera, iso, levels)`), both already in
the key (ARGUED from the code). `STREHL_GPU_FOLD` is in the fingerprint, so a GPU render and a
CPU render keep separate records (conservative; their measurements are identical).

Values are stored as exact bits (floats as hex of `to_bits`), so a read record is the
measurement: test `plan_values_round_trip_exactly`, and `a_journaled_ladder_is_the_measured_ladder`
fuses a ladder three times (no journal; measuring into one; reading it back from a reopened
file) and compares every sample and the outcome, then checks that another identity measures. A read shift that
had printed a fallback note prints the same note.

Size and effect, measured (the identity renders of section 4; untimed walls, the host
shared with other lanes, so the walls are orientation only; section 5 has the timings):

| | Butterfly | Scarab |
| --- | --- | --- |
| records a render keeps (preview + main fold, one fold kind) | 39 + 160 = 199 | 46 + 227 = 273 |
| bytes on disk, one fold kind (MEASURED) | 45 851 B (smoke1) | 75 729 B (half of 151 458 B for GPU + CPU) |
| both fold kinds (MEASURED) | 91 702 B | 151 458 B |
| against the capture (DERIVED) | 0.00013 % of 36 GB | 0.00023 % of 33 GB |
| decoder/loader thread time no longer spent, main fold (trace, n1 -> j) | shift 17.7 s, brightness 10.1 s, ratio fit 47.3 s, rung measure 29.1 s: about 104 s | shift 19.7 s, brightness 16.8 s, ratio fit 28.8 s: about 65 s |
| fold waiting for decodes, main fold (n1 -> j) | 25.4 -> 14.4 s | 11.5 -> 5.0 s |
| untimed later render, GPU (n1 -> j) | 51.0 -> 39.2 s | 36.2 -> 28.0 s |

A later render with the journal still waits for its companions on the butterfly (decoders'
companion get 81 s; the fold waits 14 s of 23): the loaders' own work (RAW decode, N11
rebuild, the ladder's rewrite at its scale) is what remains. The scarab no longer waits for
anything highlight-specific (companion get 0.0 s).

### (b) Larger intermediates

After (a), what a later render still recomputes for highlights is each companion: its RAW
decode (and every rung's), the N11 rebuild where a group is demoted, and for a ladder the
rewrite of all four members at the ladder's scale. Keeping the fused companion would remove
that. Measured on seven butterfly companions (bench `bench_ladder_steps` with
`STREHL_FUSION_BENCH_DUMP`, then `plan/companion-size.py`; dumps deleted after):

| Per companion (four members) | Mean of 7 | Range | x 50 companions | Against 36 GB |
| --- | --- | --- | --- | --- |
| whole active area, raw u16 | 481.7 MB | (fixed) | 24.1 GB | 67 % |
| whole, deflate | 214.8 MB | 210.5-218.3 | 10.7 GB | 30 % |
| whole, deflate after a same-colour delta | 168.7 MB | 159.4-180.3 | 8.4 GB | 23 % |
| tiles the blend can read: fraction | 10.3 % | 2.1-21.9 % | | |
| those tiles only, raw | 49.4 MB | 9.9-105.5 | 2.5 GB | 6.9 % |
| those tiles only, deflate after delta | 26.4 MB | 5.1-56.7 | 1.3 GB | 3.7 % |

(MEASURED, `companion-size.py` on dumps of the 1st, 6th, 13th, 21st, 31st, 41st and 49th
laddered companion; DERIVED for x 50. "Tiles the blend can read": 16-photosite tiles where a
base group using the companion is at or above the ramp's foot, dilated one tile.)

Seconds it could save (ARGUED, not built): with (a) on, what is left per butterfly companion
is about 1.5 s of loader time (RAW decode 0.36 s x 2, N11 rebuild where demoted, the rewrite
at the ladder's scale). Keeping the whole companion replaces that with reading and inflating
about 170 MB to 482 MB, which at zlib's single-thread rate (a few hundred MB/s) is of the
same order as the work it replaces, and writes 8.4 GB per capture. Keeping only the bright
tiles (1.3 GB) needs a sparse companion through the CPU blend and the GPU upload (which today
uploads whole companion frames keyed by `companion_key`), a substantial change in both folds.
Its ceiling on the butterfly is the fold's remaining wait for decoders: 14 s of the 23 s main
fold plus about 4 s of the preview, at most about 18 s of a 39 s later render. On the scarab
the ceiling is about zero: its decoders never wait for a companion (0.0 s over 364).

Recommendation: (a). It is 46-76 KB per capture, measured, keyed and tested; (b) costs 1.3 to
24 GB per capture for at most about 18 s on the butterfly and about nothing on the scarab.
More loaders were tried against the same wait and did not shorten it (section 5).

## 4. Identity (VERIFIED)

Master file SHA-256 and the photograph's decoded pixels' SHA-256 for every render (prof.py,
`runs.jsonl`; outputs deleted after hashing). Untimed renders, tag `id1`, each under
render.lock: `python prof.py --arm=base=... --arm=n1=... "--arm=j=...;STREHL_HIGHLIGHT_PLAN_JOURNAL=on"
--tag-prefix=id1 --no-lock --no-quiet` over both captures x {gpu, cpu} x {cold, warm} x {base,
n1}, plus the journal arm cold (writing) and warm (reading) on the GPU and warm on the CPU in
its own cache (`@j`).

| Capture | Master | Photograph pixels | Renders, all equal |
| --- | --- | --- | --- |
| butterfly | `3186746478f6` | `7e4f1b7150c2` | base and n1: GPU cold, GPU warm, CPU cold, CPU warm; j: GPU cold (writes), GPU warm (reads 39 + 192), CPU warm (writes its own fold's records); plus prof1 (instr) x 2 and smoke1 x 3 |
| scarab | `f60451b2f063` | `4c6f2efa1b20` | the same set; j GPU warm read 46 + 250 records |

The timed campaign (section 5) hashes every run again, including j reading on the CPU
fold. `cargo test --release --locked -j 8 -p strehl-cli --test byte-freeze` (under
render.lock, Rust code of `1fb0ae797`): 5 passed, `the_frozen_renders_still_produce_their_recorded_bytes`
ok in 75 s; nothing re-baselined (`git status` clean but this record).
`cargo test --release --locked -j 8 -p strehl-cli --lib highlight_`: 22 passed, 2 ignored
(the two benches). `cargo clippy --locked -j 8 -p strehl-cli --lib --tests --no-deps`: no
warning in the changed lines (one pre-existing `items after a test module` in
`fold-trace.rs` sits outside them). rustfmt clean on the three changed Rust files.

## 5. Timings (rule 51, MEASURED)

`plan/campaign.sh` (tag `t53`, run 15:20-19:51 on 2026-12-08). One driver ran 50 renders.

- **Holding the host:**
  - every render ran under host-quiet.lock (4 holds of 20.8 to 27.9 min, each followed by
    25 free minutes);
  - after another lane's hold the driver waited out its 25-minute gap, and it queued with
    next-slot.txt like the other lanes;
  - each render also ran under render.lock.
- **Quiet checks:** before each run the host was checked for no cargo, rustc, Wow or other
  strehl process, and for no python above 10 %.
- **What ran:** the order was interleaved by hand (A B C, C B A, A B C; cold A B C, C B A),
  with the desktop's render environment and `STREHL_FOLD_TRACE=1`. Outputs were hashed, then
  deleted.

Every run's master and photograph hashed equal to section 4's (butterfly `3186746478f6` /
`7e4f1b7150c2`, scarab `f60451b2f063` / `4c6f2efa1b20`); all exits were 0.

Host load is the CPU percentage over the 3 s before each run: 0.7 to 2.8 % for every run.

- **Discarded run:** one butterfly j GPU warm run (34.9 s). A glint-ship Python process at
  31 % overlapped it, and the driver recorded it as an intruder.
- **Hold 2:** it ended early when the same process reappeared between runs. Its last run
  shows no intruder, and its wall matches its pair (176.4 vs 177.8 s).
- **Earlier attempt:** a valid single run from an earlier attempt (t52: butterfly GPU warm
  base, 57.0 s) agrees with t53.

Arms:

- **base:** origin/main `d05aaee05`.
- **n1:** this lane's build with the journal off, the default.
- **j:** n1 with `STREHL_HIGHLIGHT_PLAN_JOURNAL=on`. It reads a journal that an earlier render
  of the same build wrote (cache `@j`). Cold j writes its journal into an emptied cache
  (`@jc`).

Warm is the later render: alignment, the group journal and the GPU self-test are cached.
Cold is the first render: the cache is emptied except for the GPU self-test record.

Medians, with the spread (min to max) in brackets:

| Render | Capture | base | n1 (journal off) | n1 vs base | j (journal on) | j vs n1 |
| --- | --- | --- | --- | --- | --- | --- |
| GPU, later | butterfly | 57.0 s [56.8-57.6], n=3 | 50.9 s [50.5-52.1], n=3 | -6.1 s (-10.7 %) | 36.1 s [35.6-36.6], n=2 | -14.8 s (-29 %) |
| GPU, later | scarab | 34.3 s [33.7-34.3], n=3 | 33.2 s [32.9-33.3], n=3 | -1.1 s (-3.2 %) | 22.3 s [22.3-22.6], n=3 | -10.9 s (-33 %) |
| GPU, first | butterfly | 79.2 s [78.3-80.0] | 73.8 s [73.6-73.9] | -5.4 s (-6.8 %) | 72.7 s [72.2-73.2] (writes) | -1.1 s |
| GPU, first | scarab | 57.5 s [57.2-57.9] | 56.5 s [56.4-56.5] | -1.0 s (-1.7 %) | 56.1 s [55.9-56.3] (writes) | -0.4 s |
| CPU, later | butterfly | 177.1 s [176.4-177.8] | 170.1 s [169.3-170.9] | -7.0 s (-4.0 %) | 154.6 s [154.5-154.7] | -15.5 s (-9.1 %) |
| CPU, later | scarab | 210.6 s [209.3-211.9] | 208.1 s [207.2-208.9] | -2.5 s (-1.2 %) | 200.2 s [199.3-201.2] | -7.9 s (-3.8 %) |
| CPU, first | butterfly | 215.1 s [215.1-215.2] | 207.8 s [207.6-208.1] | -7.3 s (-3.4 %) | | |
| CPU, first | scarab | 254.4 s [253.5-255.4] | 252.9 s [252.4-253.4] | -1.5 s (-0.6 %) | | |

n=2 unless marked. In every row the base and n1 ranges do not overlap.

Process user CPU time (medians) for the GPU later render:

| Capture | base | n1 | j |
| --- | --- | --- | --- |
| butterfly | 1242 s | 1066 s | 643 s |
| scarab | 670 s | 637 s | 349 s |

The main fold's trace on the GPU later render (one run per arm, the last of each label):

| Row | Butterfly base / n1 / j | Scarab base / n1 / j |
| --- | --- | --- |
| fold | 38.9 / 33.5 / 21.8 s | 21.4 / 20.2 / 11.8 s |
| fold thread waiting for decodes | 31.7 / 26.7 / 14.5 s | 10.5 / 9.8 / 2.2 s |
| companion get (load/wait) | - / 160.3 / 60.0 s | - / 0.5 / 0.2 s |
| companion decode+judge | - / 114.8 / 63.7 s | - / 28.3 / 23.3 s |
| of which RAW files | - / 30.6 / 27.9 s | - / 27.7 / 22.6 s |
| of which rebuild (N11) | - / 11.5 / 17.1 s | - / 0.2 / 0.2 s |
| of which ladder fuse (N13) | - / 72.2 / 18.1 s | none |
| of which rung measure | - / 37.5 / 0.0 s | none |
| shift measured + awaited | - / 41.3 / 8.2 s | - / 32.0 / 2.6 s |
| brightness map | - / 15.0 / not run | - / 15.3 / not run |
| ratio fit | - / 60.1 / not run | - / 25.2 / not run |

The base binary has no `hl:` rows; the trace steps are this lane's.

What it says:

- **The speed-up (n1, journal off) is the shipping change.** It shortens every render
  measured, with output unchanged:
  - butterfly: 4 to 11 %;
  - scarab: 0.6 to 3 %, a small cut but outside the spread in all four rows.
  - The butterfly gains more because S1 and S4 act on ladders and the scarab has none
    (DERIVED).
  - The laddered companion's fuse dropped from 2.09 s to 1.60 s each (section 1's untimed
    `prof1` against this timed n1, so this is orientation). Its rewrite part, fuse minus rung
    measure, dropped from 48.1 to 34.7 s summed (S4).
- **The journal (j) helps on later renders, when it can be read:**
  - GPU: -14.8 s butterfly, -10.9 s scarab;
  - CPU: -15.5 s and -7.9 s.
  - On the GPU, the fold's wait for decodes drops 26.7 -> 14.5 s (butterfly) and
    9.8 -> 2.2 s (scarab).
  - The CPU fold gains less because it is bound by its own per-pixel work. Its fold takes
    126-180 s whatever the decoders do (main-fold trace 139.1 -> 126.2 s butterfly,
    179.9 -> 175.1 s scarab).
  - Against origin/main, a later GPU render with the journal on is 37 % (butterfly) and 35 %
    (scarab) shorter.
- **First render with the journal on:** the cost of writing is within noise. Cold j against
  cold n1 is 72.7 vs 73.8 s and 56.1 vs 56.5 s.

Rule 51 accounting for the switch (`STREHL_HIGHLIGHT_PLAN_JOURNAL`, default off):

- **Off:** it costs nothing. `PlanJournal::open` returns `None` before touching the disk, and
  every n1 row above is that path.
- **On, first render:** no measurable cost (the rows above). It writes 46 KB (butterfly) and
  76 KB (scarab) per fold kind. Its keys hash each file's 48-byte archive header, which the
  decode reads anyway.
- **On, later render:**
  - It cannot remove the loaders' own work: RAW decode, N11 rebuild, and the ladder's rewrite
    at its scale.
  - On the butterfly the decoders still wait 60 s summed for companions, and the fold waits
    14.5 s of 21.8 s.
  - On the scarab nothing highlight-specific remains on the critical path.
- **Placement:** nothing is listed, sorted or uploaded per site or per frame. Records are
  read and written on the decoder and loader threads that did the measuring.

**Loader knobs** (untimed, under render.lock but not host-quiet; tags `ld1`/`ld2`, butterfly GPU
warm, one run each, hashes equal; baseline the untimed `id1` renders of the same build).
Against the default of 3 loaders and none ahead:

| Arm | Decoders' companion get, journal on / off | Fold waiting for decodes, on / off |
| --- | --- | --- |
| 3 loaders (id1) | 81.2 / 148.3 s | 14.4 / 25.4 s |
| 6 loaders (ld1) | 57.7 / 130.8 s | 15.4 / 27.3 s |
| 6 loaders, 4 ahead (ld2) | 36.6 / 80.6 s | 14.2 / 27.4 s |

More loaders cut the decoders' wait for companions but not the fold's wait for decoders, and
peak private memory in these runs was 40-44 GB. The fold is bound by the decoders as a whole
(RAW decode of base frames plus companions), not by the loader count, so the defaults stay at
3 and 0.

## 6. What is next

- **Owner decision:** whether `STREHL_HIGHLIGHT_PLAN_JOURNAL` goes on by default.
  - For: it is 46-76 KB per capture and every render with it hashed equal. A later GPU render
    is 15 s (butterfly) and 11 s (scarab) shorter.
  - Against: nothing measured. It is one more cache file, invalidated by any `STREHL_*`
    change and any new build.
  - Turning it on is a one-line default in `enabled()`. The desktop links `strehl-cli` and
    reads the same process environment, so it follows (ARGUED from the code; no desktop
    render was run).
- **Not built:** option (b), keeping fused companions. It costs 1.3 to 24 GB per capture for
  at most about 18 s on the butterfly and nothing on the scarab (section 3).
- **Remaining highlight cost on a later butterfly render:** the loaders' companion work.
  - Per laddered companion: RAW decode about 0.6 s, N11 rebuild where demoted, and the
    rescale of four 30 M-photosite planes.
  - The rescale could move to the device, where the fold already uploads the companion. The
    upload would carry the unscaled companion and its scale.
  - That is the next measurable target; untested.
- **Sharing records across fold kinds:** a GPU render and a CPU render keep separate records,
  because `STREHL_GPU_FOLD` is in the fingerprint. They could share, since the measurements
  run on the CPU in both. This was left conservative; the gain is one render's measurements
  when the owner switches fold kind.
