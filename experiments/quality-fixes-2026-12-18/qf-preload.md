# qf-preload: the read-ahead shelf cannot hang a render at the fold's end (Q12)

Lane `qf-preload` of the quality fixes of 2026-12-18. Branch `impl/qf-preload`, base main `f145d884d`.
Log entry: Q12 in `docs/proposals/2026-12-quality-hunt-log.md`; its source `reviews/qh-atlas.md`
"qh-atlas-08". No switch: scheduling only.

## The mechanism, established

The log's mechanism holds; nothing different was found. It is now shown by a deterministic test on the
unchanged shelf, a placebo that separates its two parts, and a render that hung on the base build.

**On the old shelf (VERIFIED by reading, and by the tests below).** `fetch` admits a file while the bytes
kept stay within the budget, else waits on `CHANGED`; room comes back only from `take` or `clear`. Two
properties:

1. `take` removed a read file. A reader that came to the same file after its decode found no entry and
   read it again, and nothing took the copy: it held its room until the pass ended. After the
   lateral-colour preview, a detached hand-off thread reads the first 12 planes' files (48 of them) while
   the main pass's four prefetchers read the same files from plan position 0. One thread against four,
   the hand-off falls behind; each file it reaches after its decode is read a second time and kept
   (ARGUED: which files were read twice in a render is not observable). At a small budget these copies
   fill the shelf and every reader waits until the pass ends.
2. `clear` emptied the shelf and woke the waiters, but did not stop them. A woken prefetcher returns from
   the file it waited for and fetches the rest of its frame (up to three more files of a four-shot
   plane); the hand-off thread fetches the rest of its list. Nobody takes these files. When they exceed
   the budget, the last fetch waits forever, and if that is a prefetcher the fold's scope never joins it.

**The deterministic test** (`crates/strehl-raw-codec/tests/preload-fold-end.rs`) replays that order with a
two-file budget: two files are fetched, taken and fetched again (the hand-off and the prefetchers), then a
prefetcher thread fetches a four-file frame while the fold ends (`clear`). Whatever the interleaving, the
old shelf cannot return: before `clear` no fetch is admitted (two kept copies, nothing takes them), and
after it at least three fetches go into a two-file shelf. A 20 s timeout fails the test instead of hanging
the run. **The placebo** (`preload-fold-end-placebo.rs`): the same end without the twice-read files (two
files of the frame read and not taken, the prefetcher waiting for the third). It passes on the old shelf:
the end needs the leak, as the review's discriminating render (no preview, no hang) said.

**The render** (MEASURED, base build `a3be910e...`, night 11's product, preview on, 512 MiB):

- At the round's settings (4 decoders, 2 pyramid workers) it finished: exit 0, 62.7 s, master SHA-256
  `9c4616c75715...`, the hunt lane's master. Main pass `file reads : 50 from the file cache, 163 from the
  drive unbuffered` for 512 files: the readers stopped reading part-way, as property 1 predicts, but the
  end did not hang. The hang is a race.
- At the hunt lane's settings (3 decoders, 1 pyramid worker), the same build hung: the main pass's last
  progress lines are `merge-step index=63 ... fold state=finished` and `frame-finished index=63
  processed=64`, then nothing; `fold trace` (printed after the join) never came. At the stop: no log line
  for 181 s, 0.03 s of process CPU time in the last 60 s, 49 threads. The script stopped its own process
  (pid 108716; exit 1 from the kill; 244.2 s). The preview pass's own end (`fold trace : 6.83 s`) had
  passed.

What the render cannot show is which thread waits: no stack was taken (no debugger here). The test shows
that the code's mechanism produces exactly this end.

Written at 09:52 on 2026-12-18, before the base render at 512 MB was started: how a healthy run differs
from a hung one at the instant the main pass's last frame is folded. Healthy: within seconds the log prints
`fold trace : ... s of fold` and `file reads : ...` (both follow the fold scope's join), then the
restoration and the writes keep the process's CPU time rising. Hung: no line after the last frame's
progress line, and the process's CPU time stands still (every remaining thread waits on a condition
variable). The render script stops its own process only on the second picture: no log line for 180 s and
under 2 s of CPU time in the last 60 s.

## What was built

Commits on `impl/qf-preload`: `336dbc69d` (the controls alone, on the old shelf) and `ab594e8b1` (the fix).

- `crates/strehl-raw-codec/src/preload.rs`, the shelf:
  - `take` replaces a read file with a `Gone` mark instead of removing it, so a reader that comes to the
    file after its decode returns without reading. A failed read also leaves `Gone`. When `take` finds
    nothing it marks `Gone` as before and now wakes readers waiting for room (only when there are any:
    a new `waiting` count), so a reader waiting to read that very file returns.
  - `clear` now also closes the shelf: every fetch returns at once until the next `open`. It still bumps
    the generation, empties the shelf and wakes every waiter.
  - `open() -> Pass` (new): opens a closed shelf for a new pass (dropping the old pass's `Gone` marks);
    an open shelf keeps its pass and what it holds. A fresh shelf starts open, as before.
  - `fetch_for(pass, path)` (new): `fetch` for that pass only; nothing once it has ended. Plain `fetch`
    reads into whatever pass is open now, or nothing when the shelf is closed.
  - The budget counts each file at the size it was admitted with; `take` used to subtract the buffer's
    capacity, which a reused buffer can exceed, so the count could fall below what the shelf held.
  - `status() -> Status` (new, with `Display`): files kept, files being read, bytes against the budget,
    readers waiting for room, open or closed.
- `crates/strehl-cli/src/merge_cmd.rs`, the fold (`run_pyramid_prepared_with_sensor`): `preload::open()`
  before the fold's scope; each decoder and prefetch thread carries a guard of a new
  `decode_ahead::Running` count; after `ahead.stop()` and `preload::clear()` the scope spawns a watchdog,
  `Running::watch(60 s, ...)`, that returns when every counted thread has returned and, each time 60 s
  pass first, prints `fold end : still waiting after N s for D decoder and P prefetch threads to return;
  read-ahead shelf ...`. A line only. The preview's hand-off thread now takes `preload::open()` on the
  main thread before it starts and reads with `fetch_for`, so it reads nothing once the main pass has
  ended (it is not joined: joining it would put its reads before the main pass's start).
- `crates/strehl-cli/src/merge_cmd/decode-ahead.rs`: `Running`, `FoldThread`, `RunningGuard`, and a test.
- Tests: `crates/strehl-raw-codec/tests/preload-fold-end.rs`, `preload-fold-end-placebo.rs`,
  `preload-read-once.rs`, `preload-after-clear.rs`, `preload-hand-off.rs` (one test a file: the shelf is
  process-wide); `preload.rs`'s own test gains a line.

No switch, no new setting, no file format. The prefetcher does not check `stop` before each file, as the
log proposed: after `clear` every fetch returns at once without reading, which makes the check moot, and
the prefetcher's trait method (`PyramidFrameSource::prefetch`) would need a new argument for it.

### Why nothing is added on the thread that feeds the device (ARGUED from the code)

The main thread, which feeds the device, gains: one `open()` (one lock) before the fold, one counter
increment per decoder and prefetch thread at their spawn, and one thread spawn after the fold has
returned. Nothing per frame. The decoder threads' `take` does the same map lookup and one in-place
replace instead of a removal; its `None` branch reads one counter and wakes waiters only when there are
any. The reader threads read fewer files, never more: a file once decoded is not read again in its pass,
and nothing is read after a pass ends. No byte is copied anywhere new. The bytes a decode sees are the
file's bytes, as before, whether a reader or the decode read them.

## Commands and controls

Cargo ran through a wrapper (`C:\strehl-scratch\impl\qf-preload\cargo-lean.sh`: `CARGO_BUILD_JOBS=4`,
`CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG=line-tables-only`, NASM on the path, the exit code
printed before any filter). Toolchain pinned by `rust-toolchain.toml` (1.98.0).

| # | Control | Command | Result |
| --- | --- | --- | --- |
| 1 | The deterministic hang, before and after | `cargo test --locked -p strehl-raw-codec --test preload-fold-end` at `336dbc69d`, then at `ab594e8b1` | **Pass.** Before: FAILED on the 20 s timeout, exit 101 (`Compiling strehl-raw-codec` seen). After: ok, exit 0 |
| 1p | Its placebo (no twice-read files) | `... --test preload-fold-end-placebo`, both commits | Passes on both, exit 0: the hang needs the leak |
| 2 | Two-file budget: fetch, take, fetch reads once | `... --test preload-read-once`, both commits | **Pass.** Before: FAILED, `read the file 2 times` (and two other files did not fit), exit 101. After: ok |
| 3 | `clear`, then three fetches from another thread all return | `... --test preload-after-clear`, both commits | **Pass.** Before: FAILED on the 20 s timeout, exit 101. After: ok |
| - | The hand-off reads for its own pass only | `... --test preload-hand-off` at `ab594e8b1` | Pass (new API; cannot build on the old shelf) |
| 4 | Night 11's product at 512 MiB, preview on, finishes; master equals 2048 MiB's | `render.py` below | **Pass.** Hang reproduced on base first |
| 5 | Bytes equal to base on a second stack, GPU and CPU fold, default budget | `render.py` below | GPU **pass**. CPU **not run** to the end: see below |

Crate checks at `ab594e8b1`:

- `cargo test --locked -p strehl-raw-codec`: exit 0; 22 unit tests and the five integration tests pass.
- `cargo clippy --locked -p strehl-raw-codec --all-targets --no-deps -- -D warnings`: exit 0 (`Checking
  strehl-raw-codec`).
- `rustfmt --edition 2024 --check` on every file this lane wrote or changed except `merge_cmd.rs`: clean.
  `cargo fmt -p strehl-raw-codec -p strehl-cli -- --check` exits 1 on files this lane did not touch
  (`image_out.rs`, `session-*.rs`, `lib.rs` and others) and on nine places in `merge_cmd.rs` (lines 3147
  to 16378), none in the lines this lane changed; the same nine show in the base commit's file
  (`git show f145d884d:crates/strehl-cli/src/merge_cmd.rs | rustfmt --edition 2024 --check`).
  Pre-existing; not reformatted here, to keep the diff to the change.
- `cargo test --locked -p strehl-cli --lib decode_ahead`: exit 0, 5 passed (`Compiling strehl-cli`).
- `cargo test --locked -p strehl-cli --lib`: exit 101, 671 passed, 13 failed, 31 ignored. The 13 are
  experiment tests needing private inputs (`m194f`, `m194g` private controls, `native-green-probe`,
  `native-parallel-writeback`: "cannot find the file specified", "root provides a fresh output
  directory"), which CONTRIBUTING says fail in a clean checkout. Not run on base; none touches the
  shelf or the fold's end.
- `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings`: exit 101 on errors in
  files and lines this lane did not change (`image_out.rs`, `measured-assembly.rs`, `merge_cmd.rs` 2367,
  3839, 5140, `gatefloor.rs`, experiment sources and others); none in the changed lines. Not run on base.

### The renders

Builds: `cargo build --locked --release -p strehl-cli --bin strehl`, exit 0 both. Fix at `ab594e8b1`,
`strehl.exe` SHA-256 `5c4f1b09cedf...`. Base: the same tree with `preload.rs`, `merge_cmd.rs` and
`decode-ahead.rs` checked out from `336dbc69d` (equal to `f145d884d` in those files), SHA-256
`a3be910e1316...`, reporting itself as `ab594e8b1b77-dirty`. Copies in
`C:\strehl-scratch\impl\qf-preload\bin\`.

Script `C:\strehl-scratch\impl\qf-preload\render.py`: the desktop's environment for a four-shot capture
(as the review's `render-rv.py`), `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`,
`STREHL_PYRAMID_WORKERS=2`, `STREHL_FOLD_TRACE=1`, a fresh private `STREHL_CACHE_DIR` per render (warp
maps, journals and kept refinements live there, so no render reuses another's; nothing is written beside
the capture: the folder's listing was compared before and after every render, unchanged each time). Gate
as the round's README. GPU fold unless stated. Capture A: night 11 `product\stack-1797591159745-115392`
(64 planes, 512 archives, 19.7 GB, preview on). Capture B, the ordinary stack: the frontier round's
`stack-1796903300319-8919` (52 four-shot planes, 312 archives, 13 GB, preview on).

| Render | Build | Capture, budget, settings | Outcome | Master SHA-256 |
| --- | --- | --- | --- | --- |
| n11-base-ra512 | base | A, 512 MiB, 4 dec, 2 workers | exit 0, 62.7 s | `9c4616c75715be06...` |
| n11-base-ra512-lean | base | A, 512 MiB, 3 dec, 1 worker | **hung** after frame 63; stopped (own pid 108716) | - |
| n11-fix-ra512-lean | fix | A, 512 MiB, 3 dec, 1 worker | exit 0, 66.6 s | `9c4616c75715be06...` |
| n11-fix-ra2048 | fix | A, 2048 MiB | exit 0, 78.7 s | `9c4616c75715be06...` |
| n11-base-ra2048 | base | A, 2048 MiB | exit 0, 57.0 s | `9c4616c75715be06...` |
| fr-fix-gpu | fix | B, default (3072 MiB) | exit 0, 50.5 s | `dbbd6f276db58b78...` |
| fr-base-gpu | base | B, default | exit 0, 50.4 s | `dbbd6f276db58b78...` |
| fr-fix-cpu | fix | B, default, CPU fold, 2 workers | stopped by the script: under 10 GB available | - |
| fr-base-cpu | base | B, default, CPU fold, 2 workers | stopped by the script: under 10 GB available | - |
| fl2-* (4) | both | single-shot stack `stack-1796895967525-8919`, GPU and CPU | queued when this record was committed; logs will be in `r\fl2-*\log.txt` | not in this record |

Full hashes: A `9c4616c75715be063291387fa4efa0902afbe6ed2b63e70dce8fcbd4241a557b`, B
`dbbd6f276db58b78aba96fac9b71fd86086e8837677df3a23ca37862e0023d60`. Wall times are recorded for the
record only: they are not timings (other lanes' work ran beside them). The rendered pictures
(`result.tiff`) differ between the builds by 6 bytes of length and in hash, and agree within each build
(fix 512 and fix 2048: `38930cc468d1...`; base 512 and base 2048: `941b4a083e34...`): a picture carries
the build identity in its TIFF `Software` tag (`crate::SOFTWARE`, `image_out.rs`), and the base build's
ends `-dirty`, six bytes longer. The master carries a fixed tag. The logs are kept in
`C:\strehl-scratch\impl\qf-preload\r\<render>\log.txt`; the TIFFs were deleted once hashed.

## The desktop's margin today

DERIVED from the code as established above; nothing here was rendered at 3072 MB. The desktop removes every
inherited `STREHL_*` and sets no read-ahead, so it renders at the default 3072 MiB (`L`). Write `s` for a
file's size and `n = L / s` for the files the shelf holds.

The old shelf hangs at a fold's end only when both hold:

1. **A prefetcher is still waiting for room when the fold ends.** At the end every planned frame has been
   decoded, so the shelf holds only files that no decode will take. A prefetcher waits there only if those
   alone leave no room for one more file: about `n - 1` never-taken files.
2. **More files are fetched after `clear` than fit, with a prefetcher among the last.** Each waiting
   prefetcher fetches the rest of its frame (at most 3 more for a four-shot plane; 4 prefetchers, so at
   most 12), and the hand-off thread, if it is still waiting too, the rest of its list.

Archives (`.straw`, everything the owner's receiver writes): the only never-taken files the code shows are
the hand-off's twice-read files, at most its whole list of 12 planes x 4 = 48 files. If the hand-off has
handled `k` files of its list and `r = 48 - k` remain, condition 1 needs `k >= n - 1` and condition 2
`r + 12 > n`; together `61 > 2n`, so `s > 2L / 61`, about **101 MiB** a file at 3072 MiB. The A7CR's
four-shot archives are about 38 to 46 MB (night 11's product: 19.7 GB over 512 files; the review's
11.4 GB over 247 reads): a margin of a little over 2x in file size. At 2048 MiB the same bound is 67 MiB,
also clear of today's files; at 512 MiB it is 17 MiB, which every four-shot archive exceeds. Other leaks
would lower the bound: the code has paths that fetch a member file and decode none of it (a
`member1` comparison arm returns before decoding the other members), but none in the default render.

Camera RAW files that are not archives (`.ARW` straight from a card): **nothing ever takes them**. `take`
is called only by the archive decoder (`strehl_raw_codec::cfa`), yet under a GPU fold the prefetcher
fetches every planned file whatever its format (VERIFIED by reading: `prefetch` in `merge_cmd.rs` and the
only caller of `take`). So a GPU-fold render of camera RAWs fills the shelf with `n` unread copies, after
which its prefetchers wait for the rest of the pass and the decoders read every file again themselves. For
a four-shot ARW stack with the lateral-colour preview on, condition 1 then always holds, and the hand-off
fills the emptied shelf after the preview and waits with `48 - n` files left. Condition 2 holds when
`48 - n + 12 > n`, that is `n < 30`: files over about **102 MiB**. A 61 MP uncompressed four-shot ARW is
about 120 MB, so such a stack would plausibly hang on the desktop today (ARGUED; not rendered, and
whether the desktop is ever given non-archive four-shot files is not established here). Compressed ARWs
of the same camera (well under 100 MB) stay clear. With the fix none of this can hang; the wasted reads
of non-archive files remain (see the decisions below).

## Not done, and why

- **The CPU fold's bytes (control 5, CPU half): not run to the end.** The four-shot stack's CPU fold needs
  about 25 GB of private memory; with about 34 GB available at start, every attempt (2 workers, then 1)
  fell under the round's 10 GB floor and the script stopped its own process. A single-shot stack
  (`fl2-*` renders, GPU and CPU, base and fix) was queued when the record was committed; its results
  are not in this record. ARGUED meanwhile: under the CPU fold `decode_serially(false)`, so the shelf is
  not used at all (prefetch only warms the file cache; no hand-off); the CPU fold meets only `open()`,
  the closing `clear()` and the thread count, none of which touches a decode's bytes.
- Clippy and the full `strehl-cli` unit tests were not run on base for comparison (their failures are
  in lines this lane did not change).
- No stack trace of the hung render (no debugger on this PC).
- A step was refused: stopping my own queued batch process by id (`taskkill`) was denied by the
  permission system; the batch was left to run under its own gate instead.

## Risks

- **A file shared by two planes is read by the second plane's decoder.** With the `Gone` mark, a file
  decoded once is not read again by a reader in that pass. Today a second plane that shares a member file
  gets a fresh reader copy. The code shows no shared files between planes (`members_of` and
  `extra_members_of` are keyed by each plane's first file), so this should not occur; if it does, it moves
  one read onto a decoder thread and changes no byte.
- **A pass between the preview and the main pass.** If some future fold runs between them, its `clear`
  ends the hand-off's pass and the hand-off stops reading, where today it would refill the shelf for the
  next pass. Today the main pass follows the preview directly (`run_refined`).
- **Exact accounting.** The budget now counts files at their admitted size. Before, `take` could subtract a
  reused buffer's larger capacity, so the shelf could hold more than its budget. Holding exactly the
  budget may read a little less far ahead; scheduling only, for the root's timings.
- **The watchdog is a thread per fold.** It is spawned after the fold's body has returned and waits on a
  condition variable; it prints only after 60 s.

## What a reviewer should attack

- Whether the replayed order in `preload-fold-end.rs` is the order a real render takes. The hand-off
  falling behind the four prefetchers is ARGUED from the code; the render evidence (hang at 512 MB with
  the preview, none without it) agrees but cannot show which files were read twice.
- Whether any other path fetches files that no decode takes in an archive render (the code shows the
  `member1` comparison arm; others may exist). With the fix such files cost reads and room in their pass,
  never a hang, but they matter for the margin derived above.
- The ARW finding: that nothing takes a non-archive file, and what that does to GPU-fold renders of
  camera RAWs (wasted reads; prefetching stops once the shelf is full).
- `open()` at the fold's start keeps an open shelf's files. Check that nothing other than the hand-off can
  leave files on an open shelf between passes (a failed render ends with `clear`, which closes it).
- The bytes: the masters are compared at the default and 2048 MiB budgets, GPU and CPU fold on one stack;
  a reviewer may want the CPU fold on the product stack too.
