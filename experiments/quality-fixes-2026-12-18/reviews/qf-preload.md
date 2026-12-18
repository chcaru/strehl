# Review of qf-preload (Q12): the read-ahead shelf at the fold's end

Reviewer `qf-review-preload`, 2026-12-18. Branch `impl/qf-review-preload`, based on the lane's head
`2b74abb30` (lane base main `f145d884d`; controls `336dbc69d`; fix `ab594e8b1`). The code was read before
the lane's record.

Builds. Base for renders: candidate 19's `strehl-cli.exe` (`C:\strehl-scratch\impl\integration\c19\package`,
SHA-256 `461a76b2f302...`, read-only; its crates equal `f145d884d`'s: `git diff --stat e7a794dee f145d884d --
crates` prints nothing). This branch: `cargo build --locked --release -p strehl-cli --bin strehl --features
temporal-energy` (the package's feature set, which builds the CLI beside the desktop), exit 0, `Compiling
strehl-cli` seen; `strehl.exe` SHA-256 `87ff0d88a0bf...`, copied to `C:\strehl-scratch\impl\qf-review-preload\
bin\rev\`. Cargo through a lean wrapper (`CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`,
`CARGO_PROFILE_DEV_DEBUG=line-tables-only`, NASM on the path, exit code printed before any filter).

## Verdicts in one place

| # | Point | Verdict |
| --- | --- | --- |
| 1a | The deterministic test is the real order of events | **Confirmed**, with a note: it replays one order of a real kind |
| 1b | The placebo is causal | **Lowered**: it removes the leak and also the number of fetches left after `clear` |
| 1c | Every racing order is covered | **Confirmed** by reading and by a new 150-pass race test (fails on the old shelf) |
| 2 | The fix as concurrent code, and its other ends | **Confirmed**; no new wait, crash or lost wake-up found. Two pre-existing hangs outside the shelf noted |
| 3 | Bytes, GPU and CPU fold, default and small budget | **Confirmed** on two short stacks (12 and 16 frames), every arm byte-identical; the four-shot CPU fold **not run** (memory, see 3) |
| 4 | Speed by design | **Confirmed** for reads, copies and locks; **one scheduling change on the default path** (exact accounting) for the root to time |
| 5 | The ARW finding | **Corrected**: "never taken" confirmed; "would likely hang" lowered to "possible only in an improbable order"; fixed on this branch |
| 6 | The watchdog line | **Confirmed**: a line only; it cannot fire on a healthy render short of a very slow drive |
| 7 | The record's masters | **Confirmed**: 512 MiB, 3 decoders, 1 worker reproduces `9c4616c7...` |

## 1. The mechanism and its test

**1a. Confirmed.** `preload-fold-end.rs` replays fetch, take, fetch of two files (the second fetch comes
after the decode, so on the old shelf it is a fresh read nobody takes), then a prefetcher's four-file frame
while `clear` runs. I checked both interleavings on the old shelf (VERIFIED by reading): if `clear` comes
first, the frame's first three fetches fill two slots and the third waits forever; if the prefetcher waits
first (the two kept copies fill the shelf), `clear` wakes it, its fetch returns on the generation change, and
the rest of the frame (three files) again overfills a two-file shelf. Both hang, so the test does not depend
on timing. The pattern it replays (a reader arriving at a file after its decode) is what the real hand-off
does when it falls behind the four prefetchers; the lane's render evidence (6 of 6 hangs at 512 MiB with
the preview, none without it, the same capture finishing at 2048 MiB) fits it. Which files a real render
read twice remains unobservable; the test is a faithful order of the real kind, not a recording.

**1b. Lowered.** The placebo keeps "a prefetcher waits for room when the fold ends" and drops the leaked
files. It also changes a second thing: the prefetcher now waits at the third file of its frame (its own two
files fill the shelf), so only one fetch remains after `clear`, against three in the test. The old shelf
hangs without any leak whenever more files are fetched after `clear` than fit: the lane's own control 3
(`preload-after-clear.rs`: `clear`, then three fetches, no leak) fails on the old shelf. So the placebo shows
"one fetch after `clear` fits", not "the hang needs the leak". The causal claim rests on the code: without
a leak every file read in a pass is taken, so at the fold's end the shelf is empty and no prefetcher waits
there; that argument is sound (ARGUED), the placebo adds little to it.

**1c. Confirmed: every order, not only the replayed one.** After `clear` the shelf is `closed`. `fetch_in`
checks `closed` and the generation under the shelf's lock in the same loop that waits on `CHANGED`, and
`clear` sets both under that lock before `notify_all`. So a fetch that was waiting wakes, sees `closed`, and
returns; a fetch that starts later returns at its first check. No order of threads lets a fetch wait after
the end. New test `crates/strehl-raw-codec/tests/preload-review-race.rs`: 150 passes, each with a hand-off,
four prefetchers that also read frames already decoded, three decoders (some files taken twice), seeded
jitter (yields and sleeps up to 300 us), early ends on every fifth pass, and on every seventh a reader that
starts after `clear`; every byte a decode gets is checked against the file. Control first: on the old shelf
(`336dbc69d`'s `preload.rs` with an empty `open`), it FAILED in pass 0 on its 20 s time-out, exit 101. On the
fix it passes, exit 0, 7.96 s.

## 2. The fix read as concurrent code

Read line by line (VERIFIED by reading unless marked):

- **Waits and wakes.** `fetch_in` waits only for room; room returns through `take` (`notify_all` after a
  `Ready` take), a finished or failed read (`notify_all`), `clear` (`notify_all`). A take that finds nothing
  marks `Gone` and wakes waiters when `waiting > 0`; `waiting` is changed only under the lock around the
  wait, so the check cannot miss a waiter. `take` waits only on `Reading`, which every reader resolves
  (`Ready`, `Gone`, or dropped by `clear`); a reader that finishes after `clear` finds a new generation and
  keeps nothing. No lost wake-up found.
- **Generation hand-over.** The preview's fold ends with `clear` (closed); the scope then joins every
  prefetcher, so none of them can read into the next pass. The main thread then calls `open()` for the
  hand-off (generation G) and the hand-off reads with `fetch_for(G)`. The main fold's `open()` finds the
  shelf open and keeps G and its files. Its `clear` makes G stale; the detached hand-off then returns at its
  next check. Nothing else calls `clear` or `open` (`grep`: one fold site, `run_pyramid_prepared_with_sensor`).
- **The `Gone` mark.** A second `take` of a file in one pass returns `None` at once, with no wait; the
  caller then reads the file itself, as the old shelf's `None` path did. Who takes a file twice: the
  highlight fusion's base member 1 (`highlight-fusion.rs` 3545) and the pixel-shift member decodes on a
  re-prepare; all run on decoder threads, not on the thread that feeds the device. The old shelf would have
  served such a second take from memory only when a reader had re-read the file after the first take, which
  is the leak itself.
- **Budget after marks and after `clear`.** `bytes` counts `Reading` and `Ready` files at their admitted
  size; `Gone` counts nothing; `clear` and `open` on a closed shelf zero it. Test 3 of the new
  `preload-review-ends.rs` checks the count after a file read into a larger reused buffer; test 4 a read
  that ends in the next pass (it leaves the new pass's count alone).
- **A prefetcher that checks `stop` late.** Harmless: after `clear` every fetch returns at once, so a
  prefetcher finishes its frame without reading and then sees `stop`. Under the CPU fold its cache-warming
  read of the current frame finishes as before (pre-existing; bounded by one frame).
- **The ends.** A decode error mid-fold: the fold's closure returns `Err`, then `stop`, `clear`, watchdog,
  join; decoders return after their current decode (`catch_unwind` publishes a decode panic as an error).
  A panic in a prefetcher: its guard drops on unwind, the scope re-raises after the join; a panic inside
  `read_whole` while `Reading` would leave a decode waiting on it, on the old shelf too (pre-existing).
  A cancelled render in the desktop: the desktop runs the engine as a child process and cancels by killing
  it (`jobs.rs` `run_process`, `OwnedChild`), so no in-process path exists. A second pass in one process:
  covered above and by the lane's `preload-hand-off.rs`. Preview off: no hand-off; `open` and `clear` only.
  CPU fold: `decode_serially(false)`, so no decode takes and no reader keeps; it meets only `open`, `clear`
  and the counters.
- **Two pre-existing hangs outside the shelf (not this lane's, not changed by it).** A panic on the fold's
  own thread inside the scope skips `ahead.stop()` and `clear`; `std::thread::scope` then waits for the
  decoders, which wait for room in the decode window forever. A reader panicking while `Reading` (above).
  Neither is reachable from a decode error; both are worth a later look.
- **New test** `crates/strehl-raw-codec/tests/preload-review-ends.rs` (time-outs fail the test): a reader
  waiting for room for a file whose decode came first returns without reading it; a closed shelf reads and
  waits for nothing; the exact count with a reused larger buffer; a read finished in the next pass is not
  kept; a decode waiting on a read returns when the fold ends. Passes, exit 0, 2.22 s.

## 3. Bytes

**The four-shot CPU fold cannot be run on this machine under the round's rules.** Its memory plan says it
is "CONSTANT in the frame count" (the lane's log), and the lane measured 25.3 GB private on stack B with
available memory falling from 33.9 to 9.6 GB: a short stack or a parity half needs the same, so it cannot
end above the 10 GB floor from a 33 GB start. During this review available memory stayed at 27 to 33 GB
for over an hour (other work on the PC). So the CPU fold was proven on two short single-shot stacks
instead, where its memory is about 9 GB. Both are in the owner's library (read only; the render writes to
this review's scratch with a private `STREHL_CACHE_DIR`, and the folder's listing was unchanged after every
render). Neither records four-shot groups, so these renders drop `STREHL_PIXEL_SHIFT`,
`STREHL_PIXEL_SHIFT_ASSEMBLY`, and use `STREHL_ALIGN_TILES=ladder` (the in-focus solve is singular on
both; first attempts failed with exit 1 in 4 s and were rerun). Same settings in both arms of each pair.

| Render | Build | Stack, fold, budget | Outcome | Master SHA-256 |
| --- | --- | --- | --- | --- |
| arw2-base | base | A: 12 ARW frames, GPU, 3072 MiB | exit 0, 6.7 s; shelf read 9 + 12 files; process read 2.62 GB | `7b7cc1a78bea...` |
| arw2-rev | branch | A, GPU, 3072 MiB | exit 0, 6.8 s; no shelf read; process read 0.01 GB | `7b7cc1a78bea...` |
| arw2-base-gpu-ra250 | base | A, GPU, 250 MiB (two files) | exit 0, 6.9 s; shelf 2 + 2 files, 0.75 GB | `7b7cc1a78bea...` |
| arw2-rev-gpu-ra250 | branch | A, GPU, 250 MiB | exit 0, 6.8 s; 0.01 GB | `7b7cc1a78bea...` |
| arw2-base-cpu | base | A, CPU fold, 3072 MiB | exit 0, 41.2 s, 12 / 12 folded | `7b7cc1a78bea...` |
| arw2-rev-cpu | branch | A, CPU fold, 3072 MiB | exit 0, 41.2 s, 12 / 12 folded | `7b7cc1a78bea...` |
| lib16-base-cpu | base | B: 16 archive frames, CPU fold, 3072 MiB | exit 0, 9.9 s | `cc6e245ac5d9...` |
| lib16-rev-cpu | branch | B, CPU fold, 3072 MiB | exit 0, 9.0 s | `cc6e245ac5d9...` |
| lib16-rev-cpu-ra48 | branch | B, CPU fold, 48 MiB (two files) | exit 0, 8.9 s | `cc6e245ac5d9...` |
| lib16-base-gpu-ra48 | base | B, GPU, 48 MiB | exit 0, 5.9 s; shelf 11 + 15 files | `cc6e245ac5d9...` |
| lib16-rev-gpu-ra48 | branch | B, GPU, 48 MiB | exit 0, 5.9 s; shelf 13 + 15 files | `cc6e245ac5d9...` |
| n11-rev-ra512-lean | branch | night 11 product, four-shot, GPU, 512 MiB, 3 decoders, 1 worker | exit 0, 62.8 s | `9c4616c75715...` (the lane's) |

A = `D:\StrehlCaptures\stack-1794611747115-9758` (A7CR uncompressed ARW, 124.4 MB each, all 12 placed);
B = `D:\StrehlCaptures\stack-1794646224061-11226` (A7CR archives, 22 MB each). Full hashes: A
`7b7cc1a78bea904404a5b07fbd8c5362ced7c32cb839f4ee14acc276f97a9581`, B
`cc6e245ac5d9e73f0c7a8aa590a82a4571b309b66af61091346bdb57e65d9e2e`. Wall times are not timings. **Caveat
on B:** ladder alignment places 1 of its 16 frames, so only one frame is folded; its runs still pass the
whole engine path, including the shelf at a two-file budget (15 files read ahead in the main pass) and the
fold's end, but they prove little about the fold's arithmetic. Stack A folds all 12 frames on both folds.
Together with the lane's GPU proofs on two four-shot stacks (night 11 at 512 and 2048 MiB, stack B at the
default) and the rerun above, the bytes are equal on every arm run. The four-shot CPU fold remains ARGUED
(under it `decode_serially(false)`: no decode takes, no reader keeps, no hand-off).

## 4. Speed by design

VERIFIED by reading: no lock is held across a read (`fetch_in` drops the guard before `read_whole`); no
copy is added; the device-feeding thread gains one `open()` per fold, one counter step per decoder and
prefetch thread at spawn and one thread spawn after the fold (the watchdog); the hand-off's `open()` is once
per render. `take`'s `None` branch adds a `notify_all` only when readers wait. The mark can only stop a
reader from reading a file whose decode has already happened, so read-ahead never skips a file it used to
deliver to a first decode (MEASURED in the lane's logs: main-pass shelf reads on night 11 at 2048 MiB 254
fix against 256 base; at 512 MiB lean this branch 217).

**One scheduling change on the default path, for the root to time.** The old `take` subtracted the
buffer's capacity (`buf.capacity().min(bytes)`), and readers reuse handed-back buffers, which keep the
largest file's size. Each take of a smaller file therefore lowered the count by more than the file held, and
the drift accumulated over a pass: the old shelf held more than its budget late in a pass. The fix counts
exactly. Magnitude (DERIVED from file sizes, MEASURED with `ls`): night 11's product archives are 24.9 to
44.7 MiB (mean 36.7), so up to about 8 MiB per take and about 2 GiB over the main pass's ~250 shelf reads;
the frontier stack B is 34.6 to 46.7 MiB (mean 42.4), about 0.9 GiB. So at the default 3072 MiB the old
shelf could reach roughly 4 to 5 GiB ahead late in a pass, the fix 3 GiB: less memory, possibly less
read-ahead. The lane's own runs are not timings and are confounded by the file cache (night 11 at 2048 MiB:
fix 78.7 s, fold 40.95 s, 29 shelf reads from cache; base run 30 min later 57.0 s, fold 29.44 s, 111 from
cache; stack B at default: 50.5 against 50.4 s). The root should time night 11's product at 3072 and 2048
MiB, base against this branch, alternating the order so both meet the same cache state, and report peak
memory. If the fix is slower, restoring the old subtraction in `take` is a one-line change with no effect on
the hang fix (the closed shelf alone prevents the hang).

## 5. The lane's new finding: camera RAWs on the shelf

Step by step:

1. **"Camera RAWs read ahead are never taken": confirmed** (VERIFIED by reading). `preload::take` has one
   caller, `cfa::decode_archive_impl`, reached only from `strehl_raw::decode_with`'s `native && archived`
   branch with `serial`; an `.ARW` goes through `RawSource::new`. Under a GPU fold `RawPyramidSource::prefetch`
   fetched every file of a planned frame with no format check, and the hand-off every file of its list. The
   same holds for archives under `STREHL_RAW_DECODER=rawler`.
2. **"The desktop's 3072 MiB hangs today only on files over about 101 MiB": confirmed as a bound for
   archives** (the derivation's conditions hold); it is a necessary condition, not a sufficient one.
3. **"Uncompressed four-shot ARW stacks with the preview on would therefore likely hang": lowered.** For a
   124 MB ARW the shelf holds n = 26 files. With the preview on and at least 12 planes, the hand-off fills
   the shelf with 26 files that are never taken and waits; the four prefetchers wait from the start of the
   main pass to its end. After `clear` each prefetcher has at most three files of its frame left (12 in
   all) and the hand-off 22; they race for 26 slots. A prefetcher waits forever only if the single hand-off
   thread completes about 14 sequential reads before four prefetchers complete three each in parallel:
   possible in principle, improbable in practice (ARGUED). The plan must also be longer than the decode
   window (8 to 18 planes) or the prefetchers skip every plane. Nothing of this was rendered as four-shot:
   the library's only multi-plane ARW pixel-shift stack (`stack-1794611747115-9758`, 3 planes, 12 files of
   124.4 MB) was captured before groups were recorded, and the engine refuses it as four-shot (`no complete
   four-shot group is recorded`, exit 1 in 4 s, both builds). With 12 files under 3 GiB its shelf could never fill
   anyway, so it cannot hang with any build. The other ARW folders hold 2 to 4 files, or 31 single test
   frames (`opportunities-2026-11-28`).
4. **What it really costs today.** Every ARW render under the GPU fold reads up to the budget's worth of
   files onto the shelf, holds them until the pass ends, and the decoders read every one again. With the
   lane's fix it cannot hang, but the waste remains (the lane said so).

**Recommendation: yes, read ahead only files a decode will take.** Built on this branch (`e7eb48f52`):
`strehl_raw::takes_preloaded(path)` (native decoder on, archive extension) gates `prefetch`'s fetch and
filters the hand-off's list. For archives nothing changes but one extension check per file; for camera
RAWs the readers read nothing and the decoders read as they already did after the shelf filled. Unit test
`only_archives_this_crate_decodes_are_taken_from_the_read_ahead_shelf` (strehl-raw). Renders (table in 3):
on the 12-frame ARW stack at the desktop's 3072 MiB the base build read 21 ARW files through the shelf
(1.1 + 1.5 GB) and the process read 2.62 GB in all; this branch read none and the process read 0.01 GB
(MEASURED, `psutil` `io_counters`; the ARW decoder reads by mapping, which this counter does not see, so
the 2.6 GB is the shelf's reads alone). Masters equal at 3072 and 250 MiB and on the CPU fold. Both builds
finished, as predicted in writing before the first render: with 12 files under the budget, and as plain
frames, this stack cannot hang with either build. So the hang the lane described for camera RAWs was not
reproduced (no stack that could show it exists here); the lane's fix already makes it impossible, and this
change removes the wasted reads.

A decision for the root, not taken here: before the shelf existed, prefetchers warmed the file cache for
every file, which helped a fold bound by page faults (MEASURED in `decode-ahead.rs`'s notes on the 47 GB
stack bug-7, 33 MP frames: 17.6 to 14.5 s; whether bug-7 was camera RAWs is not checked here). Sending camera RAWs to that cache-warming path instead of skipping them would restore it, but for
four-shot 124 MB ARWs it means about 16 GB of cache ahead of the decoders (32 planes x 4 files), so it is
not certain and would need a timing.

## 6. The watchdog line

**Confirmed: a line only.** `Running::watch` only waits and prints; nothing reads its result, and the
counters change nothing the threads do. It is spawned after `stop` and `clear` and returns when every
decoder and prefetcher has returned. On a healthy render at the fold's end the decoders are idle and the
prefetchers return at once (GPU fold) or after one frame's cache-warming read (CPU fold), so 60 s cannot
pass short of a drive slower than about 10 MB/s; the line then says, truthfully, how many threads are still
running. The desktop does not parse it (`grep` of `strehl-ui`). No line appeared in any of this review's
renders.

## 7. The record's numbers

Rerun of the lane's hung configuration on this branch: night 11 product, `STREHL_READ_AHEAD_MB=512`,
3 decoders, 1 pyramid worker, GPU fold, preview on: exit 0, 62.8 s, master SHA-256
`9c4616c75715be063291387fa4efa0902afbe6ed2b63e70dce8fcbd4241a557b`, the lane's (and the hunt's) master. Main
pass: `file reads : 96 from the file cache, 121 from the drive unbuffered`. No watchdog line. Capture folder
unchanged. **Confirmed.**

## Commands and exit codes

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-raw-codec --test preload-review-race --test preload-review-ends` (fix) | exit 0; `Compiling strehl-raw-codec` |
| the same race test on the old shelf (`git show 336dbc69d:.../preload.rs` plus an empty `open`, restored after with `git checkout`) | exit 101: pass 0 timed out at 20 s |
| `cargo test --locked -p strehl-raw-codec` | exit 0: 22 unit tests, 7 integration tests |
| `cargo test --locked -p strehl-raw --lib` | exit 0: 56 passed, 2 ignored; `Compiling strehl-raw` |
| `cargo clippy --locked -p strehl-raw-codec -p strehl-raw --all-targets --no-deps -- -D warnings` | exit 0; `Checking` both |
| `rustfmt --edition 2024 --check` on the two new tests and `strehl-raw/src/lib.rs` | clean (exit 0); `cargo fmt --check` on the crates exits 1 only on `experiments/a7cr-calibration-2026-11-14/dark-analysis.rs` (pre-existing) |
| `cargo test --locked -p strehl-cli --lib decode_ahead` | exit 0, 5 passed; `Compiling strehl-cli` |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | exit 101 with 37 errors, all in files and lines neither the lane nor this review changed (`image_out.rs`, `measured-assembly.rs`, `merge_cmd.rs` 2367/3839/5140, `gatefloor.rs`, experiment sources), the lane's list |
| `cargo build --locked --release -p strehl-cli --bin strehl --features temporal-energy` | exit 0 |

Renders: `C:\strehl-scratch\impl\qf-review-preload\render.py`, adapted from the lane's (the desktop's
environment for a four-shot capture, the round's limits, `STREHL_FOLD_TRACE=1`, a private
`STREHL_CACHE_DIR`, the round's gate and stops, the capture folder's listing compared before and after, and
the process's bytes read). Predictions were written before the first render, from the code: the ARW stack
healthy on both builds (its shelf cannot fill), the branch reading no ARW through the shelf, masters equal;
night 11 at 512 MiB lean finishing with the lane's master; the CPU fold equal at any budget. All held. The
renders and their caches were deleted once their numbers were in this record; the logs stayed in scratch
until then. Failed attempts: the four-shot ARW render (`no complete four-shot group is recorded`, both
builds), and the 16-frame stack with the in-focus solve (`the in-focus solve is singular`), each exit 1 in
4 s before any decode.

## What changed on this branch

- `e50a19d3a`: tests `preload-review-race.rs` and `preload-review-ends.rs` (reason: point 1c and 2).
- `e7eb48f52`: `strehl_raw::takes_preloaded`; `prefetch` and the hand-off read only such files (reason:
  point 5; nothing takes any other file from the shelf).
- This record.

No change to the lane's shelf or fold code.

## What the root should time

- Night 11 product at the default 3072 MiB and at 2048 MiB, base against this branch, GPU fold and CPU
  fold, alternating order, with peak memory (point 4: exact accounting).
- A camera-RAW stack under the GPU fold, base against this branch, if one long enough exists (point 5).

## Ready or not

**Ready for integration**, with this branch's two commits, on two conditions for the root:

1. The rule 51 timing of point 4 (exact budget accounting) shows no loss at the default budget; if it does,
   restore the old subtraction in `take` (one line) and keep the rest.
2. The four-shot CPU fold's bytes stay ARGUED until a machine state with about 36 GB available lets it run
   above the 10 GB floor (or the root accepts the argument: the CPU fold never keeps or takes a file).

Nothing found makes a render hang, crash or change bytes: the old hang cannot be reached after `clear` in
any order (point 1c), every arm rendered is byte-identical to base, and no new wait was found. The root
decides whether camera RAWs should get the old cache-warming read instead of none (point 5).
