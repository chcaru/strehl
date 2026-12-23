# Candidate 20: the integration of the quality fixes of 2026-12-18

Status: steps 1 to 4 done (the package made, its install written, nothing installed) (merges, checks, identity proofs, cross cells, rule 56, the aperture comparison
and the survey's lens-memory fix joined, step 2 made ready to be left alone). Frozen at step 1c's head. Steps 2 to 4 wait for the root's word. Ledger row `quality-fixes-candidate-20-2026-12-18`. PC only. Installed on the PC:
candidate 19 (`desktop-ba170de2daa14c26`).

- Branch `impl/integration` in the worktree `C:\strehl-scratch\impl\wt\integration`, from candidate 19's head
  `f6385231d`.
- Scratch: `C:\strehl-scratch\impl\integration\c20\`. Candidate 19's package (`c19\package`) is the reference.
  Its CLI was run from there; its desktop never was (a scratch copy, `c20\c19copy\Strehl.exe`, the same
  SHA-256 `795f8f95...d8699f8`, was started instead).
- Scripts and small results: [integration/c20/](integration/c20/).

## 1. What was merged

Each merge was tried first with `git merge-tree --write-tree --name-only` on a chain of trial commits
(every one exit 0, no conflicted file), then made with `git merge --no-ff -F <message file>`.

| Merge | Branch and head | What it brings |
| --- | --- | --- |
| `f2ea4307c` | main `302bcac34` | Records and the ledger only (the hunt's log, the round's brief); no crate, script or lock file |
| `2bd9764af` | `impl/qf-review-preload` `8771089c1` | Q12: the read-ahead shelf closes at the fold's end, counts its budget exactly, and reads ahead only files a decode takes. No switch |
| `1035997f3` | `impl/qf-review-gate` `b7d7a39f5` | Q13: the group check's gain term, engine and device, with the 1.15 bound, behind `STREHL_GROUP_CHECK_GAIN`, off |
| `e124f73fe` | `impl/qf-review-cutoff` `0b7406c97` | Q16: the steady restoration cutoff behind `STREHL_RESTORE_STEADY_CUTOFF`, off, not offered in the desktop |
| `2b62e9365` | `impl/qf-review-survey` `7258a2334` | Q7: the close-up calibration survey finishes; desktop and CLI only |
| `09d89e605` | `impl/qf-review-key` `7c11a9318` | The key renewal plan, its reviewed script and stand-in. Records and scripts only |
| `930e76490` | `impl/rig-day12` `560a0788d` | Rig day 12's record, driver and small results. Records and scripts only |

Main has moved on since (`0262689e6`, one ledger commit); it was not merged, as the brief named `302bcac34`.

**Records only, checked before merging** (VERIFIED, `git diff --stat <merge base> <branch> -- crates scripts docs
Cargo.lock Cargo.toml AGENTS.md`): `impl/qf-review-key` changes nothing there (9 files, all under
`experiments/`). `impl/rig-day12` contains qf-survey at `4e3e553f9` (an ancestor of `7258a2334`), so its diff
from main shows the survey's code. Since its merge base with `impl/qf-review-survey` it adds 31 files, all
under `experiments/` (`git diff --stat impl/qf-review-survey...impl/rig-day12 -- crates scripts docs ...`
prints nothing).

### Hunks resolved by hand

**None.** `git show --cc --format=` prints nothing for each of the seven merges.

### Files changed by more than one merged branch

Only qf-survey's files, which `impl/rig-day12` carries at the older `4e3e553f9`. Git took the newer side
everywhere. After the merges every lane's files equal its branch head (VERIFIED, `git diff --stat <head>
930e76490 -- <the lane's paths>` prints nothing for each of the four code branches).

No two lanes touched the same product file. `merge_cmd.rs` is changed by qf-preload only (the hand-off and
the fold's end); qf-cutoff's changes are in `merge_cmd/optical-restore.rs`, `restore-short.rs`,
`restore-steady.rs` and `ui-progress.rs`; qf-gate's in the pixel-shift files, `highlight-plan-journal.rs`,
`strehl-core` and `strehl-gpu`.

### The Pi payload (MEASURED)

`strehl-raw-codec` changed (qf-preload's `preload.rs` and its tests), and `strehl-capture` depends on it.
The capture crate never calls `preload` (`grep -rn preload crates/strehl-capture`: nothing). The deploy's
cross-build (`cross-pi.sh`, a copy of candidate 17's `cross17.sh`; WSL Debian, `cargo build --locked -p
strehl-capture --no-default-features --release --bin strehl-capture-headless --bin strehl-sony-ptp --target
aarch64-unknown-linux-gnu`, "Compiling strehl-capture", exit 0) gives:

| Program | SHA-256 | Against the installed Pi payload (candidate 16) |
| --- | --- | --- |
| `strehl-capture-headless` | `ed5946aafd4a43d46503a909f1b7a3a86a500ce016f779f86445caac726cf58f` | equal |
| `strehl-sony-ptp` | `fa00af42953cf4ee024e7fd434154712fb8ab5fa6056ea0b91b316a69b944501` | equal |

**No Pi payload.** The PC's `strehl-raw-archive` (in the receiver's folder) was not rebuilt: its `main.rs`
does not use `preload` (ARGUED from the code; not hashed).

### One change of this lane: the gain term's switch declared

`scripts/check-defaults.py` listed `STREHL_GROUP_CHECK_GAIN` as undeclared, a new failure against the base.
It is now declared (kind quality, default off, the code's values and the bound), after
`STREHL_PIXEL_SHIFT_RESIDUAL`. No other line changed. The default line will change if the root flips it.

## 2. Checks (MEASURED; `checks20.sh`, one target folder `c20\target`, `CARGO_BUILD_JOBS=8`, `--locked`, no `-q`)

The candidate at `930e76490` and the base, candidate 19's head `f6385231d`, in a detached scratch worktree
(`C:\strehl-scratch\impl\wt\c20-base`). Exit codes were written before any filter. "Compiling" or "Checking"
was seen for the crate in every log. The owner was away (idle 5.9 h at the start); other lanes were building.

| Check | Candidate: exit, result | Base: exit, result | New failure |
| --- | --- | --- | --- |
| `cargo test -p strehl-raw-codec` | 0: 29 passed | not run | none |
| `cargo test -p strehl-raw` | 0: 57 passed, 4 ignored | not run | none |
| `cargo test -p strehl-core` | 0: 1,120 passed, 13 ignored | not run | none |
| `cargo test -p strehl-gpu` (device tests, under the GPU lock) | 0: 7 passed, 30 ignored (the device ones); then `--test group-check -- --ignored` (skipping its timing): 0, **5 passed** on this PC's GPU, the gain term's mirror among them (`the_device_gain_term_group_check_is_the_cpus`) | not run | none |
| `cargo test -p strehl-cli --lib --bins --tests` | 101: 696 passed, **13 failed**, 37 ignored | 101: 677 passed, **13 failed**, 31 ignored | none: the same 13 names |
| `cargo test -p strehl-cli --no-run` (all targets) | 101: the example `native-cfa-develop` misses `Tone::body` | 101: the same error | none |
| `cargo test -p strehl-ui` | 101: 2,034 passed, **1 failed**, 65 ignored | not run | none (below) |
| the same, `--features multi-stack` | 0: 2,041 passed, 65 ignored | not run | none |
| clippy `--all-targets --no-deps -D warnings`: raw-codec, raw, gpu, ui, ui multi-stack | 0 each | 0 each | none |
| clippy, `strehl-cli` | 101: 37 errors | 101: 37 errors | none: the same files, the same count in each |
| clippy, `strehl-core` | 101: 48 errors | 101: 48 errors | none: the same files and counts |
| `cargo fmt --check`: raw-codec, gpu, ui | 0 each | 0 each | none |
| `cargo fmt --check`: cli, core, raw | 1, 1, 1 | 1, 1, 1 | none: the same 9, 11 and 1 files (`merge_cmd.rs` 9 hunks in both) |
| `python scripts/check-defaults.py` | 1: 14 undeclared; partition 366 of 368 found | 1: 14 undeclared; partition 364 of 366 found | none (after the declaration in section 1) |

- A first try of the device tests from the render batch ran WSL's `bash` (exit 127, nothing run); they were
  rerun with Git Bash under their own ticket and lock.
- **The 13 `strehl-cli` failures** are the base's: `merge_cmd`'s private controls (`native-green-probe`,
  `m194f`, `m194g`, `native-parallel-writeback`), which need private files or an output folder. The candidate
  adds 19 passing and 6 ignored tests (qf-preload's `decode_ahead`, qf-gate's pins and ignored `qr_*`,
  qf-cutoff's, qf-survey's).
- **The one `strehl-ui` failure** is `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once`
  ("the scrub is not due yet": left `[0, 1]`). The test sleeps 20 ms against a 30 ms settle, so a loaded PC
  can make the scrub due; no lane touched `frame-trace*.rs` (last change `34c3df1ca`). The same test binary
  then passed 20 of 20 runs of that test alone, and the whole binary once: **2,035 passed**, 65 ignored, exit
  0 (the survey review's count).
- **`check-defaults.py`**: before the declaration the candidate listed 15 undeclared, `STREHL_GROUP_CHECK_GAIN`
  the new one. The partition's gap of 2 is the base's own: `STREHL_RESTORE_MIN_TILES` and
  `STREHL_RESTORE_BLEND_PIN` are of kind `experiment`, which no bucket counts. The two new switches found
  (`STREHL_GROUP_CHECK_GAIN`, `STREHL_RESTORE_STEADY_CUTOFF`) are both declared.
- **With `STREHL_GROUP_CHECK_GAIN=on` in the environment** (`test-cli-gain`, for step 3): exit 101, 687
  passed, **15 failed**. The 13 above, and two of qf-gate's tests, which assume the switch unset:
  `measurement_bits_are_pinned_to_the_check_version` (the off digest; on gives `5c176a3c...` at version 4)
  and `the_gate_passes_a_dimmed_member_with_the_gain_term_only`, whose dimmed member reads 0.850 of member 1's
  and is refused by the 1.15 bound ("members differ in light ... (limit 0.870 to 1.150)"). Flipping the
  default must update both.

## 3. Identity proofs

`render20.py` with `batch-1.txt` (MEASURED). One ticket and the GPU lock for the batch; each render started
only with 33 GB available, idle_s 300 or more and wow 0; a watchdog for 10 GB and the owner; the identity
limits (`STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`) unless a row says
otherwise; a private cache in scratch, deleted after; the capture folder's listing equal before and after in
every row. Two environments, so that each review's recorded master can be reproduced: `preload` (the preload
review's: deflate TIFFs, fold trace) and `gate` (the gate review's). C19 is candidate 19's package CLI
(`461a76b2...`); C20 the test build (`caf5986c...`). Wall times are not timings. A first start of the batch
(15:24) was stopped by this lane before any render (it held the lock while waiting for memory its own checks
used); the lock and ticket were removed and the batch ran again after the checks (`results/renders.txt` keeps
both). Available memory stood at 29 to 32 GB most of the afternoon, so each render waited for the 33 GB mark.

| Render | Build, switches | Stack, fold | Master SHA-256 | Against | Peak private / working set, lowest available |
| --- | --- | --- | --- | --- | --- |
| arw-c19 | C19 | plain ARW stack A (12 frames), GPU | `7b7cc1a78bea904404a5b07fbd8c5362ced7c32cb839f4ee14acc276f97a9581` | the preload review's | 9.70 / 4.15 GB, 29.9 GB |
| arw-c20 | C20 | the same | `7b7cc1a7...` **equal** | C19 | 8.19 / 2.69 GB, 31.5 GB |
| arw-c19-cpu | C19 | the same, CPU fold | `7b7cc1a7...` | | 9.09 / 8.79 GB, 21.9 GB |
| arw-c20-cpu | C20 | the same, CPU fold | `7b7cc1a7...` **equal** | C19 | 9.06 / 8.77 GB, 18.4 GB |
| n11-c19 | C19 | night 11 `product` (four-shot), GPU | `9c4616c75715be063291387fa4efa0902afbe6ed2b63e70dce8fcbd4241a557b` | the preload lane's | 33.82 / 15.98 GB, 14.8 GB |
| n11-c20 | C20 | the same | `9c4616c7...` **equal** | C19 | 34.41 / 16.38 GB, 15.4 GB |
| n11-c20-lean | C20, read-ahead 512 MiB, 3 decoders, 1 worker (the configuration that hung on candidate 19) | the same | `9c4616c7...` **equal**, exit 0 in 59.7 s | the lane's | 31.36 / 14.07 GB, 17.8 GB |
| ladder-c19 | C19 | the green scarab ladder (135 planes, highlight rungs), GPU, `gate` environment | `19c3ea3d9743d640554f3c2531c5cb2a13428d9d738fce71e9f37af5f7690031` | the gate review's off (and the hunt's base) | 31.80 / 14.24 GB, 13.6 GB |
| ladder-c20-off | C20, every switch unset | the same | `19c3ea3d...` **equal** | C19 | 31.59 / 14.10 GB, 18.9 GB |
| ladder-c20-on | C20, `STREHL_GROUP_CHECK_GAIN=on` | the same | `6816d8d2b1a51015b9eeb83276962063adc306a6545692db6de5b915cd7e7a9e` **equal** | the gate review's on (bound 1.15, `ladder-on`) | 31.74 / 14.17 GB, 16.7 GB |

Stack A is `D:\StrehlCaptures\stack-1794611747115-9758` with the preload review's settings for plain frames
(no four-shot, `STREHL_ALIGN_TILES=ladder`); `product` is
`C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392`; the ladder is
`D:\StrehlCaptures\stack-1796555766941-2293`.

**On equals the review** (MEASURED): with `STREHL_GROUP_CHECK_GAIN=on` the merged build reproduces the gate
review's final ladder master, `6816d8d2...`, made with its own binary after the bound was set to 1.15
(`reviews/qf-gate/results/renders.txt`, `ladder-on`). The merge kept the gain term's behaviour, bound included.

- Off equals candidate 19 on the GPU fold on three stacks (a plain one, a four-shot one, a four-shot one with
  highlight groups) and on the CPU fold on the plain one. Every switch was unset in these rows, so the cutoff's
  off path was in each.
- On the plain ARW stack candidate 20's peak private memory is 1.5 GB lower (8.19 against 9.70 GB) and its
  working set 1.5 GB lower: candidate 19 read ARWs onto the shelf that no decode took (the preload review's
  point 5). One run each; not a timing.

## 4. The survey and Stop flows (cross cells)

`cross20.py` and `cross20.sh`. N is candidate 20's test build (`c20\build\Strehl.exe`, built as the
package builds it, `strehl 0.1.0-alpha.6 (930e764902a5)`); B is the scratch copy of candidate 19's desktop.
Every desktop had a Capture settings file this lane wrote, a scratch library, output and LOCALAPPDATA (no
seeding from the owner's cache), loopback ports only, and was stopped through `shutdown` (exit 0 every
time). Hosts, receivers and stand-ins were stopped by their own pids. The PC was busy with this lane's builds
(load 10 to 100 %): these cells check behaviour, not time.

**The real demo host cannot reach the survey** (MEASURED). The real `strehl-capture-headless --demo` (built
from this head, `c20\bins`), its transfer pointed at a scratch receiver, the desktop through a logging proxy.
The pass sweeps (34 lens moves), takes the test pair and then fails on both builds with the same words, "The
test pair: The survey's folder was not reported": the demo camera keeps its RAWs "on SD" and never sends a
run to the receiver. Candidate 19's cross cells ended the same way. So the survey itself was driven against
lane qf-survey's stand-in (`qf-survey/qfhost.py`, as its review drove it), which serves night 11's real test
pair (read only) and counts survey RAWs at one a second without writing them.

| Cell | N (candidate 20) | B (candidate 19) |
| --- | --- | --- |
| **Demo host, pass** | Sweep 22 s, then test, then failed as above. Its new field read on the real host's sweep: `sweep_curve_width` 293.2 over 251 tiles | The same stages and words; no such field |
| **Demo host, Stop in the sweep** | `stop_calibration` answered in 0.69 s; the pass read "Calibration stopped"; the host was `ready`, not busy, "Focus settled" (the move in flight finished, nothing after it) | The same, 1.0 s |
| **Stand-in, pass to the survey's end** | Sweep curve 992.6 (218 tiles); survey planned from the sweep: W0 149.0, cluster 55 RAWs at 33.1, grid 149.0, **110 RAWs, 292.2 s, deadline 498.3 s**. Survey from 20.2 s to 133.0 s; `survey_progress` counted 0 to 109 of 110 and its time left fell from 292 s to the measured pace (116 s after three RAWs). Ended "The survey: no timed single shots in this survey. Four-shot is set again" (the stand-in writes no RAWs), and the host was sent `pixel_shift 4` | The old plan: **182 RAWs** (the 45-unit grid). Survey from 23.8 s to 207.2 s; no plan or progress fields. The same end and the same `pixel_shift 4` |
| **Stand-in, the owner's Stop during the survey** | Stop at 5 of 110: the call answered in 0.52 s; the host received `stop` 0.40 s after the press, then `pixel_shift 4`; the run read `stopped` at 5 of 110; the pass "Calibration stopped" | Stop at 3 of 182: 0.46 s; `stop` at the host 0.39 s after; the same sequence |

- N's plan, its deadline and the RAW count equal the survey review's UI run (`reviews/qf-survey.md` section 8:
  110 RAWs, 292.2 s, deadline 498.3 s). The cluster's spacing is the follow-up's wider one (33.1, after
  `b1b1512d8`), not the review's first 19.9.
- The give-up words (stall, host silent, deadline) were not driven here. They are the lane's unit tests and the
  review's mutations, which pass in the suites above, and the rig pass of day 12.
- The Stop of a survey the host has not yet named was not driven (the stand-in names a run at once). It is
  `7258a2334`'s own change, after the rig pass; unit tests only.
- A first try of the four stand-in cells failed at once on both builds with "Live view is off: the sweep reads
  it": the stand-in serves no live view for its first 8 s. The wait before `calibrate` was raised from 6 to
  12 s and the cells were rerun; the first try's files are kept in `cross-results/first-try/`.

## 5. Rule 56: the owner's saved files

`r56_20.py` (MEASURED). The three files a desktop reads at start were copied once from the owner's folder
into `c20\r56\owner` (`develop-presets.json` 1,526 bytes, `export-presets.json` 2,314, `projects.json`
2,960,972); nothing else under `%LOCALAPPDATA%\strehl` was opened. In each state folder the library copy's
`selected` was cleared, so that no photograph opened (its edits live in the owner's run folder); every other
field is the owner's. Each desktop: headless, `--catalog` the copy (the presets beside it are the copies), a
dead-end Capture settings file, scratch LOCALAPPDATA and output.

| Step | Entries in the snapshot's `projects` | Export presets read | Files it changed | Shutdown |
| --- | --- | --- | --- | --- |
| Candidate 20 on the copies | 46 | the owner's (850 characters of `export_capabilities`) | `projects.json` (re-saved in its own form: the copy had been rewritten with an indent) | 0 |
| Candidate 19 on what candidate 20 left | 46 | the same, character for character | none | 0 |
| Candidate 20 on what candidate 19 left | 46 | the same | none | 0 |

- `develop-presets.json` and `export-presets.json` kept their SHA-256 throughout (`6f83d4b2...`,
  `6f547d35...`). After candidate 20's first save, `projects.json` read `c6a98d5e...` and stayed so through
  both later starts, so each build writes what the other reads, byte for byte.
- An offscreen Library screenshot (1680 by 1050) from each build, each on fresh copies: **identical, every
  pixel**.
- The 35 run folders the library names (194 files) had the same names, sizes and times before and after.
- No error or warning line in any desktop's log.
- No saved file, field or format changes in the merged code (VERIFIED from the diff): the survey's engine
  output gains an optional `fallback` field (absent unless used); the gain term's group measurements are
  journaled at a version of their own, which candidate 19 skips and measures again (the gate review's section
  5 checked both directions through renders sharing one cache).

## 6. Step 2, made ready to be left alone (run on the evening of 2026-12-18: section 11)

Only after the root says the quiet.flag is this lane's: `bash C:\strehl-scratch\impl\integration\c20\run-step2.sh`
(or a list of parts). It refuses to start without the flag, and so do `timing20.py` and `render20.py` without
`--flag-is-mine` (exercised for `timing20.py`: exit 1, "refused: rule 51 timings run only under the root's
quiet.flag"). The wrapper runs `step2.py`, which:

- **Waits before every part and every retry**, writing nothing to the part, until the root's quiet.flag
  exists, the idle probe reads idle_s 300 or more and wow=0, and 33 GB are available. A waiting line goes to
  `c20\step2.log` at most every 10 minutes.
- **Marks an interrupted part incomplete for that part only** (rules 54 and 55). Inside a part, any keyboard
  or mouse input, Wow.exe, the flag removed or available memory under 10 GB stops the render (killed by its
  pid) and the part's record says `complete` false. The runner then renames the part's folder
  `<part>-incomplete-<time>` with an `INCOMPLETE.json` (exit, idle probe and memory before and after), waits
  as above, and runs the part again from the start, at most three times. A part counts as done only when
  its own record says complete and the owner was not at the PC after it.
- **Resumes**: a done part has `DONE.json` (exit, idle probe with host load, available memory, before and
  after) and is skipped on the next run. If the flag is removed the runner stops; running it again resumes
  from the first part not done.
- **Records host load and peak memory in every part**: per render, the process's own peak working set and
  peak private bytes, the sampled tree's, the lowest available memory and the host's load every second with
  the top five other processes (`timing20.py`; `render20.py` for `cpu-identity`); per smoothness run, the
  desktop's peak memory and the idle probe per cell.
- **Times candidate 20 as it stands after step 1c**, frozen in `c20\build-1c` (see section 10), against
  candidate 19's package CLI and the scratch copy of its desktop. A later rebuild of `c20\build` cannot change what is timed.

Every engine render: the desktop's environment for a four-shot capture, `STREHL_FOLD_TRACE=1`, the product's
own defaults for decoders, read-ahead and pyramid workers (none of the identity limits), a private cache, arms
alternating A B then B A, the GPU lock.

| Part, in order | Brief item | Arms | Stacks, folds, cache | Renders | Expected |
| --- | --- | --- | --- | --- | --- |
| `cpu-identity` | not a timing | C19 against C20, identity limits | product, CPU fold (`batch-2.txt`): off = candidate 19 on the four-shot CPU fold; then step 1c's GPU tripwire | 3 | 12 min |
| `gain-gpu-warm` | (a) | C20 `STREHL_GROUP_CHECK_GAIN=off` (set) against `=on` | product and ladder, GPU, later render (one warm-up per arm) | 16 | 20 min |
| `gain-gpu-cold` | (a) | the same | product and ladder, GPU, first render (fresh cache each) | 8 | 15 min |
| `preload` | (b) | C19 against C20 (gain term unset) | product, read-ahead unset (3,072 MiB) and 2,048 MiB, GPU and CPU fold, later render | 32 | 45 min |
| `coldcheck` | (c) | none: the method's control | two fresh `robocopy /J` copies of the ARW stack, each read twice | 0 | 2 min |
| `arw-cold` | (c) | C19 against C20 | the plain ARW stack (12 frames, ladder alignment), GPU, a fresh unbuffered copy per render | 6 | 3 min |
| `arw-warm` | (c) | C19 against C20 | the same on one copy, after a warm-up per arm | 8 | 2 min |
| `smooth-capture`, `-develop`, `-ladder`, `-sweep` | (d) | the copy of C19's desktop against C20's | candidate 18's cells through candidate 19's driver, one part each: capture (flight fixture), develop (the harlequin), ladder (Depth step, `registry8`), sweep (stand-in, `wide`) | 7 pairs a cell, plus memory runs | 45 min |
| `gain-cpu-cold` | (a) | gain off against on | product only, CPU fold, first render | 4 | 10 min |
| `gain-cpu-warm` | (a) | the same | product and ladder, CPU fold, later render | 12 | 70 min (the ladder CPU fold is a guess) |

Product is night 11's close-up `product` (64 groups); ladder is the green scarab ladder
`stack-1796555766941-2293` (135 planes, 1/15 s and 1/125 s rungs), the gate review's two stacks. Every group
of both meets the gain term when it is on (it changes the fit of every member), and the ladder's highlight
rungs are where it changed verdicts. The long CPU-fold parts come last, so a short night still answers the
default questions.

- **A cold file cache for (c)**: Windows gives no plain way to drop a file from its cache. Each cold render
  therefore reads its own copy of the stack made with `robocopy /J` (unbuffered I/O, so the copy's pages are
  not cached), deleted after. `coldcheck` tests that first: a fresh copy read twice, the first read must be
  the slower. If it is not, the cold arm is not cold and `arw-cold` must be read as warm.
- (c) answers whether candidate 19's read-ahead of camera RAWs warmed the file cache to any effect: candidate
  19 reads every ARW onto the shelf and the decoders read it again; candidate 20 reads none ahead.
- The smoothness parts: the start cell and candidate 19's new cells are not run (they measured candidate 19's
  switches, which this candidate does not change). The sweep cell runs candidate 20's new desktop code (the
  sweep curve's width). The launcher's guard is given a scratch "owner" folder holding only a copy of the
  library, so no copy of the owner's restoration store is made (this round's rule). Candidate 18's old
  02:20 to 06:00 clock window is dropped in `smooth20.py`: tonight the root's flag decides.
- Memory: the four-shot CPU fold needed about 25 GB (the preload review); a render that brings available
  memory under 10 GB is stopped and its part retried as above.
- Expected lengths are DERIVED from step 1's GPU renders (product about 55 s, ladder 93 s at the identity
  limits) and the CPU fold's ratio on the ARW stack (7 times the GPU's); the ladder's CPU fold was never run
  here. About 4 hours in all, plus any waits.

## 7. Not checked in step 1

- The four-shot CPU fold's bytes (step 2's `cpu-identity`, about 25 GB). The plain ARW stack's CPU fold
  was checked.
- The survey on the real demo host (it cannot reach it; see section 4); the survey's give-up words and the
  Stop of a survey not yet named, outside unit tests; the rig (day 12 passed the survey at `4e3e553f9`; the
  last survey commit, `7258a2334`, came after it).
- The native window; the phone page.
- `strehl-raw-archive`'s bytes (ARGUED unchanged in behaviour).
- `STREHL_RESTORE_STEADY_CUTOFF=on` renders (it stays off and is not offered; its review rendered it).
- Speed and smoothness: step 2.
- The package: step 4.

## 8. For the root

- **Flipping the gain term on** (step 3) needs two of qf-gate's tests changed: the version pin's digest
  (`measurement_bits_are_pinned_to_the_check_version`) and the dimmed-member test, whose fixture (0.850 of
  member 1's light) lies outside the 1.15 bound the review added, so with the switch on it is refused (section
  2). The switch's off value stays `off`. The desktop removes every inherited `STREHL_*` before it starts the
  engine, so only a flip in code reaches the owner's renders and retakes.
- **The survey's last commit was not on the rig.** Rig day 12 passed Q7 at `4e3e553f9`; `7258a2334` (the
  owner's Stop of an unnamed survey no longer lapses at 60 s) came after and is in this candidate on unit
  tests only.
- **Step 2's ladder CPU-fold cells are the long ones** (section 6). If the evening is short, run
  `cpu-identity`, `gain-gpu-warm`, `gain-gpu-cold`, `preload` and the ARW parts first; the CPU-fold cells and
  `smooth` can follow.
- Main moved to `0262689e6` (a ledger row) after `302bcac34`; not merged.

## 9. Step 1b: the aperture comparison joins (the root's word, about 17:00)

**Merge `d1a1a59d5`**: `impl/qf-review-apcompare` `07974f8f9`, the calibration's aperture comparison made
repeatable (17 RAWs an arm, an error from the frames, a tie keeps the standing aperture). It contains the
survey branch already merged. Trial `git merge-tree --write-tree --name-only`: exit 0, no conflict. **No hunk
resolved by hand** (`git show --cc` empty). The lane's files equal its head after the merge. Since step 1 the
code changed in 7 files: `aperture-check-cmd.rs` and its tests, and five in `strehl-ui` (`capture-measure.rs`,
`capture-plan.rs`, `capture-workspace.rs`, `capture-fixture.rs`, `capture-aperture-pass-tests.rs`); plus
`docs/desktop-control.md`.

**Checks** (MEASURED, `checks20.sh` at `d1a1a59d5`, label `checks-1b`; the crates the merge touched, then
clippy, fmt and `check-defaults.py` as in section 2):

| Check | Exit, result | Against step 1 |
| --- | --- | --- |
| `cargo test -p strehl-cli --lib --bins --tests` | 101: 702 passed, 13 failed, 37 ignored; 18 `aperture_check_cmd` tests pass | the same 13 names; +6 passing |
| `cargo test -p strehl-ui` | **0**: 2,037 passed, 65 ignored (the review's count) | step 1's timing flake did not recur |
| the same, `--features multi-stack` | 0: 2,043 passed | +2 |
| clippy: raw-codec, raw, gpu, ui, ui multi-stack | 0 each | the same |
| clippy: cli, core | 101: 37 and 48 errors | the same files and counts |
| fmt: raw-codec, gpu, ui / cli, core, raw | 0 / 1 (9, 11 and 1 files) | the same |
| `check-defaults.py` | 1: 14 undeclared, 366 of 368 | the same |

**No Pi payload** (MEASURED): the cross-build at `d1a1a59d5` (as section 1) gives `strehl-capture-headless`
`ed5946aa...cf58f` and `strehl-sony-ptp` `fa00af42...4501`, candidate 16's.

**The tripwire: off equals candidate 19** (MEASURED; `render20.py`, `batch-1b.txt`, the identity limits): the
frozen step 1b build (`c20\build-1b\strehl-cli.exe`, `1ecc8a32...`, `strehl 0.1.0-alpha.6 (d1a1a59d5f85)`)
renders night 11's `product` on the GPU fold to **`9c4616c75715be063291387fa4efa0902afbe6ed2b63e70dce8fcbd4241a557b`**,
candidate 19's master (section 3). Peak private 33.39 GB, working set 15.42 GB, lowest available 18.1 GB.
Why the render path cannot reach the change (VERIFIED by reading): the changed functions are the aperture
comparison's own (`TileFit`, `gauss_fit`, `fit_arm`, `compare`, `analyse`, `reason`, the words); `strehl stack`
never calls them. `coherent-width.rs` and `stillness-cmd.rs` import only the module's FFT helpers (`C64`,
`fft2_any`, `freq`, `hann2`, `fft_any`), which no hunk touches.

**A calibration pass to the aperture pick** (MEASURED; the review's driver and stand-in,
`reviews/qf-apcompare/ui/apdrive.py` and `aphost.py`, copied into `c20\apdrive` with its scratch and repository
paths pointed at this lane's; rig day 12 pass 1's survey and its aperture series, read only; the step 1b
desktop; scratch settings, library, LOCALAPPDATA and loopback ports; shut down through `shutdown`):
- Stages: sweep, survey (71 RAWs), compare ("Comparing apertures: reading the sweeps on this PC, 13 s"), done
  ("Calibrated").
- The host was asked for **17 positions an arm** at f/5.6 and at f/11 (`capture_positions` 17 and 17; the
  plan 34 RAWs, 115.2 s, 30 units apart). The reading used 16 frames of each arm ("16 RAWs each at f/5.6 and
  f/11 against the survey's 33 at f/8; 109 tiles, 31 s"); why one frame an arm is not read was not looked
  into.
- **The pick kept f/8**: `before` 800, `left` 800, `choice` 800, verdict measured, `kept_within_error` false,
  the control passed (1.002 over 160 tiles). Readout: "f/8: finest detail x1.36 over f/5.6; finest detail
  x1.30 over f/11", the words of the review's run A.
- **The readout and the summary agree**: Sharp depth "120 units" and Plan "Step 17" in the readout; the
  summary "Detail stays sharp over about 120 focus units; a step of 17 suits it", `suggested_step` 17. Nothing
  restated.
- Compact result: `results/cross/ap-pass-1b-summary.json`.

Its rig pass is the rig lane's, on the same code. Not checked here: a pick other than f/8 in a pass (the
review's planted gains, unit tests only).

**Step 2 now times this build**: section 6 was rewritten for the runner that can be left alone (`step2.py`),
on the frozen `c20\build-1b`. Its completeness checks were exercised on planted records (both CPU renders
hashed after the start: complete; one before the start: not; a timing summary complete; a smoothness cell
complete and not). The runner itself was not started.

**For step 3 (prepared, not done)**: with the gain term's default flipped, the off value stays `off`; the
version pin `measurement_bits_are_pinned_to_the_check_version` takes the on digest; and
`the_gate_passes_a_dimmed_member_with_the_gain_term_only` becomes two tests, a member at 0.90 passing with four
members and a member at 0.85 refused by the bound as a change of light, retake true. Then the switch list,
"on equals the review" (the ladder, `6816d8d2...`) and "the off value equals candidate 19" again.

## 10. Step 1c: the survey's lens-memory fix joins (the root's word, about 19:00)

The story in three lines:
- **The rig found it**: on rig day 12 the lens-memory passes counted a cluster of 7, then 10, of 41 planned
  positions, fell back to the sparse grid, read 146 and then 167 against a true 114 to 124, and the lens
  memory carried each over-read into the next plan.
- **The cause**: the cluster finder cut a run at exactly twice its smallest gap; the lens-memory geometry asks
  for half-unit spacings (a remembered 114.1 gives 28.525), the lens moves in whole units (gaps of 28 and
  29), and a double gap of 57 is over 2 x 28.
- **The fix**: the finder grows a run by its own median gap until it is stable; a fall-back width from a
  grid under 2.5 frames a width is never remembered and never coarsens the step; with no planned width the
  cluster's own reading caps a sparse fall-back.

**Merge `eea923f33`**: `impl/qf-review-survey` `ed73f7d69` (it contains the apcompare commits through a merge
of its own). Trial `git merge-tree`: exit 0. **No hunk resolved by hand** (`git show --cc` empty). Since step
1b the code changed in `survey-cmd.rs` and its tests, and in `strehl-ui`'s `capture-measure.rs`,
`capture-tools.rs`, `capture-workspace.rs` and the survey fit tests. The lane's files equal its head.

**Checks** (MEASURED, `checks20.sh` at `eea923f33`, label `checks-1c`):

| Check | Exit, result | Against step 1b |
| --- | --- | --- |
| `cargo test -p strehl-cli --lib --bins --tests` | 101: 703 passed, **14 failed**, 37 ignored; 27 `survey_cmd` tests pass | the 13 plus one (below) |
| the same library binary, run again whole | 101: 697 passed, **13 failed**, 37 ignored (the same 13 names) | the same |
| `cargo test -p strehl-ui` | 0: **2,042 passed**, 65 ignored | +5 |
| the same, `--features multi-stack` | 0: 2,048 passed | +5 |
| clippy: raw-codec, raw, gpu, ui, ui multi-stack / cli, core | 0 each / 101: 37 and 48 errors | the same (cli: the same files and counts) |
| fmt: raw-codec, gpu, ui / cli, core, raw | 0 / 1 (9, 11 and 1 files) | the same |
| `check-defaults.py` | 1: 14 undeclared, 366 of 368 | the same |

- The fourteenth failure, `merge_cmd::gatefloor::m194c_independent_tests::independent_actual_writer_layout_and_power`
  ("glint layer: the glint layer is off"), is in code no lane touched and passed in step 1 and step 1b. The
  same binary passed it 10 of 10 times alone, and a whole rerun of the library gave the base's 13 only. It
  reads like an order-dependent test (another test's environment); not a failure of this merge.
- **No Pi payload** (MEASURED, the cross-build at `eea923f33`): `ed5946aa...cf58f` and `fa00af42...4501`,
  candidate 16's.

**The remembered-width pass, the failing geometry** (MEASURED; the step 1b driver `apdrive.py` with two
settings: `AP_SURVEY`, the survey the stand-in serves, here rig day 12's `ap-pass2` survey
`caps\day12\ap-pass2\stack-1797644122160-115392`, read only, the very run that failed; and
`AP_MEMORY_WIDTH` 114.1, written to the scratch lens memory at the 60,000 and 62,000 bins):

| Build | Survey planned | The reader's source | Width, step | Lens memory after |
| --- | --- | --- | --- | --- |
| step 1b (`d1a1a59d5`), the control | lens memory, w0 114.1, cluster 41 at **28.525**, 49 RAWs | "every long position (the dense cluster gave no width): 92 positions spaced 114 units"; fallback: cluster 7 positions, 1.28 grid frames a width | **146.3, step 20** (the rig's failure, reproduced) | not shown |
| step 1c (`eea923f33`) | the same plan | **"dense cluster: 37 positions spaced 29 units"**; no fallback, nothing held | **118.0, step 16** | 118.0 at bin 60,000 |

The fixed build counts the whole cluster and reads from it: 37 positions, 118.0, step 16, the values of the
review's replay of this survey (`reviews/qf-survey.md` section 14: ap-pass2 7 to 37, 118.0, step 16). The
summary says "about 118 focus units; a step of 16" and the readout "Sharp depth 118 units ... 37 RAWs 29
apart" and "Step 16": they agree. In both runs the aperture row read "none compared: ... 4 frames at one
shutter in the window": the stand-in's arms come from the series and this survey's frames near the window are
few; the same on both builds, not part of this fix. Compact results: `results/cross/mem114-1b-summary.json`,
`mem114-1c-summary.json`.

**The tripwire** (`batch-1c.txt`, the frozen step 1c build): **not yet run**. It waited 45 minutes in the queue behind
another lane, with available memory at 32.0 to 32.3 GB against the 33 GB mark, and was withdrawn before it
started (its process stopped by its pid, its ticket removed), so that it could not hold the queue once the
quiet.flag is set. It is now the third render of step 2's first part, `cpu-identity` (`batch-2.txt`:
`n11-c20-1c`, the identity limits, GPU fold; expected `9c4616c7...`), and `step2.py` counts that part done
only when all three renders are hashed. By reading, the merge cannot reach the render path: `survey-cmd.rs`
is the `survey` command's, and the `strehl-ui` files are the calibration pass's.

**Frozen**: `c20\build-1c`, `strehl-cli.exe` `1e4dcb5d...`, `Strehl.exe` `2bce6121...`, `strehl 0.1.0-alpha.6
(eea923f33f07)`. `step2.py` and `batch-2.txt` now time and check this build. It is what step 2 times and the
package is made from, unless the rig's re-pass fails.

## 11. Step 2: rule 51 timings (2026-12-18, 20:02 to 23:29, under the root's quiet.flag)

The root raised the flag at 20:05 and gave it to this lane, with conditions: start a cell at 27 GB available or
more (the PC idled at about 32 GB), stop a job under 5 GB, start regardless of other lanes' tickets but never
while a `gpu.lock` exists, the owner's gate unchanged. The scripts were changed for that before the run
(`render20.py`, `timing20.py`, `step2.py`). Builds: candidate 19's package CLI and a scratch copy of its
desktop (C19, B) against the frozen step 1c build `c20\build-1c` (C20, N). Every probe in the run read the
owner away (idle_s from 37,942 rising; wow 0). No page-file growth was seen in any part (`paged` false
throughout). At 21:35 the root stopped an 11.6 GB process of the owner's at his word; the cell in flight was
`gain-cpu-cold` (marked; see below).

### The identity proofs, first (MEASURED; `render/renders.txt`)

- **The four-shot CPU fold at the identity limits did not fit**: `n11-c19-cpu` took available memory to 4.3 GB
  in 61 s and was stopped by the watchdog; this lane stopped the runner's retry, which would have met the same
  limit, and reran the identity at the lean limits the preload lane used (read-ahead 512 MiB, 3 decoders, 1 pyramid
  worker), the same on both builds:
  - `n11-c19-cpu-lean` and `n11-c20-cpu-lean`: **both `9c4616c75715...557b`**, candidate 19's master, which is
    also the GPU fold's. Wall 590 and 577 s; peak private 27.6 GB; lowest available 6.4 and 6.6 GB.
- **The GPU tripwire** `n11-c20-1c` (identity limits): **`9c4616c7...`**; 51.8 s; peak private 33.0 GB.
- **Off equals candidate 19 on both folds; the identity holds.** The CPU-fold cells below run at the lean
  limits on both arms for the same reason.

### The engine cells (MEASURED; `timing20.py`, `summarise20.py`; medians, range in brackets; wall in s; peak
working set / peak private and lowest available in GB)

A = the gain term off (set), B = on (gain cells); A = candidate 19, B = candidate 20 (read-ahead and ARW cells).

| Cell | Stack, fold, render | A | B | Masters A / B |
| --- | --- | --- | --- | --- |
| gain, later | product, GPU | 23.7 (23.5..23.7); 24.3 / 40.1; 12.2 | **21.2 (21.0..21.4)**; 24.2 / 39.8; 11.6 | `9c4616c7` / `cc01f466` |
| gain, later | ladder, GPU | 25.6 (23.5..25.7); 24.2 / 39.8; 11.8 | 25.5 (25.4..25.5); 24.1 / 39.6; 10.0 | `19c3ea3d` / `6816d8d2` |
| gain, first | product, GPU | 52.1 (51.9..52.2); 28.0 / 46.1; 8.4 | 51.8 (51.5..52.0); 27.0 / 45.0; 10.1 | as above |
| gain, first | ladder, GPU, lean limits | 91.9 (91.8..92.0); 13.7 / 30.6; 21.2 | 91.9 (91.8..92.0); 13.2 / 30.7; 22.0 | as above |
| gain, first | product, CPU fold, lean | 603.5 (595.2..611.8); 27.0 / 27.9; 7.4 | 605.8 (594.2..617.3); 27.2 / 28.1; 7.6 | as above |
| gain, later | product, CPU fold, lean | 433.7 (433.7..433.8); 22.7 / 25.4; 11.9 | 435.3 (435.3..435.4); 22.8 / 25.5; 11.9 | as above |
| read-ahead, later | product, GPU, budget unset (3,072 MiB) | 24.9 (22.2..25.1); 24.7 / 40.3; 11.2 | 24.9 (21.9..25.0); 24.3 / 40.0; 10.2 | `9c4616c7`, both |
| read-ahead, later | product, GPU, 2,048 MiB | 24.7 (21.9..24.8); 24.3 / 40.0; 12.5 | 22.1 (22.0..25.1); 23.5 / 39.0; 12.5 | `9c4616c7`, both |
| ARW, cold file cache | plain ARW stack, GPU | 7.1 (7.0..7.2); 5.6 / 11.0; 31.1 | 7.0 (6.8..7.0); **4.4 / 9.8**; 31.1 | `7b7cc1a7`, both |
| ARW, warm | the same | 7.0 (6.9..7.0); 3.3 / 9.1; 31.9 | 6.9 (6.9..6.9); 3.2 / 9.0; 32.1 | `7b7cc1a7`, both |

n = 3 a cell (2 for the first renders and the CPU fold). Every render exited 0; every master equalled its arm's
identity master.

- **The gain term's cost (rule 51)**: on is not slower anywhere. Later render GPU: product 2.5 s faster, ladder
  equal; first render GPU: equal on both; CPU fold: within 1.6 s of 600 and 435 s (0.4 %). Peak memory equal
  within 1 GB. The product's faster later render is in the highlight planning (trace: "hl: shift awaited"
  7.9 s over 21 off against 3.7 s over 18 on; decoder idle 53.6 against 43.0 s): the gain term changes which
  highlight groups pass, so fewer shifts are waited for (ARGUED from the trace). The per-group gain fit itself
  is not visible in any trace line ("hl: group measurements" 0.23 against 0.29 s over 64).
- **The read-ahead's exact accounting**: no loss at the default budget (24.9 against 24.9 s) or at 2,048 MiB
  (22.1 against 24.7 s; both arms' ranges span 22 to 25 s); peak memory 0.4 to 1 GB lower on candidate 20.
  The line the review names need not be reverted.
- **Camera RAWs**: candidate 20 is no slower from a cold file cache (7.0 against 7.1 s) or warm (6.9 against
  7.0 s), and holds 1.2 GB less private and working-set memory from cold. **Candidate 19's read-ahead of ARWs
  did not warm the cache to any effect** on this stack. The cold arm is cold: the method's control
  (`coldcheck`) read a fresh `robocopy /J` copy (16 files, 1.49 GB) in 0.53 and 0.48 s the first time and 0.34
  and 0.33 s the second.
- Host load: the busiest other processes during the renders were `System` (about one core, the kernel's I/O)
  and the harness's own Python (under one core); nothing else above 20 % of a core.
- Memory: the product's GPU later render peaks at 40 GB private (commit) and took available memory to 10 to
  12 GB; at the product's limits the four-shot CPU fold and the ladder's first render do not fit this PC with
  32 GB available (both were stopped by the 5 GB watchdog: incomplete attempts kept as `*-incomplete-*`).
  The lean limits were used for those cells on both arms.
- 21:35: `gain-cpu-cold`'s second render (B0, 617 s) straddled it; its neighbours read 612, 594 and 595 s and
  its peak memory matched, so it is not out of line within the cell. The cell's first renders (about 600 s)
  are slower than the later renders after 21:35 (434 s); whether that is the warm cache or the freed memory is
  not separable from these figures, so the cell was rerun after 21:35 (`gain-cpu-cold-2`, below).

**The CPU fold's first render again, after 21:35** (`gain-cpu-cold-2`, 22:43 to 23:22): A 590.1 s (586.2..594.0),
B 583.4 s (579.1..587.8); peak 26.8 / 27.9 and 27.4 / 28.3 GB; lowest available 7.8 and 7.1 GB; masters as
above. So the first render is about 590 s with or without the freed memory, and the later render's 434 s is
the warm cache. Off and on stay within 1 %.

### The desktop (MEASURED; candidate 18's cells through candidate 19's driver; B = candidate 19, N = candidate 20)

Each cell: B B N N B N N B B N (seven compared pairs, two of them B against B as the A/A control); a memory
run per arm. Ladder and sweep as candidate 19's part 2. `smooth-capture` and `smooth-develop` were run twice
(the second after the CPU cells, 23:22 to 23:29). Figures: p99 in ms, median over the arm's runs (range).

| Cell | B (candidate 19) | N (candidate 20) | Pairs passing (B against N; the A/A pair) |
| --- | --- | --- | --- |
| Capture, run 1: scrub latency / zoom frame time / pan latency | 19.97 / 3.49 (2.98..5.64) / 17.96 | 19.48 / 4.02 (2.90..5.38) / 18.10 (17.68..20.95) | 3 of 5; A/A **fails** (zoom frame time 3.49 to 5.64) |
| Capture, run 2: the same | 19.40 / 3.12 (2.58..4.97) / 18.41 | 19.07 / 2.83 (2.29..3.37) / 19.01 | 4 of 5; A/A **fails** (scrub frame time 3.55 to 6.01) |
| Capture memory, peak working set / private (MB) | 871.1 / 1,291.7; 870.3 / 1,280.2 | 870.9 / 1,292.5; 870.5 / 1,282.9 | equal |
| Develop, run 1: scrub latency / zoom frame time / pan latency | 17.44 / 2.49 (1.95..7.22) / 17.60 | 18.19 / 3.45 / 18.23 | 2 of 5; A/A **fails** (zoom frame time 1.95 to 7.22) |
| Develop, run 2: the same | 18.04 / 2.81 (2.20..4.38) / 17.75 | 17.85 / 2.86 / 17.44 | **5 of 5**; A/A **fails** |
| Develop memory | 1,805.5 / 2,393.3; 1,806.5 / 2,394.8 | 1,807.2 / 2,393.1; 1,800.5 / 2,392.0 | equal |
| Ladder (Depth step): update p99 / frame cost p95 / interval p99 | 2.083 / 2.373 / 17.248 | 1.971 / 2.299 / 17.248 | equal (n = 5 each); memory 257.0 / 686.6 against 266.1 / 685.1 MB |
| Sweep (stand-in `wide`): desktop CPU per position | 10.72, 9.82 ms | 10.84, 11.88 ms | inside candidate 19's measured spread (9.7 to 12.8 ms); 121 positions and about 33 s on every run; memory 28.7 to 29.1 / 61.4 to 61.8 against 30.5 to 30.9 / 61.9 MB |

- Every failing pair fails on a single p99 by up to 1 ms over its limit; the A/A pair of candidate 19 against
  itself fails in every one of the four runs, by more (up to 5 ms). The develop failures of run 1 did not
  repeat (run 2: 5 of 5). Neither lane since candidate 19 changed develop or the capture view's drawing code.
  **No regression shown** (ARGUED from the figures: the failures sit inside candidate 19's own spread).
- The sweep cell is the one that runs candidate 20's new desktop code (the sweep curve's width, once per
  sweep): about +1 ms of CPU a position on the medians, n = 2, inside the noise candidate 19 measured with
  n = 3 (its owed runs: 9.7 to 12.8 ms on every arm). Not resolvable with these runs.

### Incomplete and owed

- Incomplete attempts, discarded and kept as `step2\*-incomplete-*`: `cpu-identity` at the identity limits
  (watchdog, 4.3 GB); `gain-gpu-cold` with the ladder at the product's limits (watchdog, under 5 GB; its product
  renders were redone in the completed part); one attempt stopped by this lane to split that part.
- **Not timed at the product's own limits**: the four-shot CPU fold and the ladder's first render, which do
  not fit this PC's free memory (both arms ran at the lean limits instead); the ladder's CPU fold (each render
  about 10 minutes; product only). The read-ahead cell on the CPU fold was dropped: the CPU fold does not use
  the read-ahead shelf (`decode_serially(false)`; the preload review's point 3), so its budget cannot reach it.
- Every part that counts is complete (`DONE.json` in each folder with the probes and memory before and after).

### Recommendations (ARGUED from the figures above)

- **The gain term: on by default.** It costs nothing measurable on either fold, first or later render
  (product's later GPU render 2.5 s faster through fewer highlight shifts waited for), and its masters equal
  the review's. Step 3 then updates the two tests as the root described.
- **The read-ahead's exact budget accounting: keep it.** No loss at the default 3,072 MiB or at 2,048 MiB, and
  0.4 to 1 GB less peak memory. The one line the review names need not be reverted.
- **Camera RAWs: keep the skip.** Candidate 19's early reads of ARWs gave no benefit from a cold cache
  (7.1 against 7.0 s) and cost 1.2 GB of memory.

## 12. Step 3: the gain term on by default (the root's decision of 23:30)

**The change** (`ad88fb841`, `crates/strehl-cli/src/pixel-shift-cmd.rs`): `GROUP_CHECK_GAIN_DEFAULT` (true);
`STREHL_GROUP_CHECK_GAIN` unset or empty now means on; `off` or `0` is the fit of before, bit for bit; `on` or `1`
on; anything else an error where the journal opens. Every process reads it through `group_check_gain_setting`:
the render, `follow`'s retake decision (the desktop's engine worker is this code, and it removes inherited
`STREHL_*`, so it always takes the default), `strehl pixel-shift`, and the flag passed to the device mirror. No
other process decides group verdicts: the Pi's programs contain no group check (their crate does not depend on
`strehl-cli` or `strehl-gpu`). The bound (1.15) is as built.

Tests: `measurement_bits_are_pinned_to_the_check_version` pins the default (gain term on: version
`4 | GAIN_TERM_VERSION_BIT`, digest `5c176a3c...`) and the off value (version 4, digest `cfb79cf1...`), whatever the
environment; `the_gain_term_switch_reads_on_and_off` reads unset and empty as on; the 0.85 fixture became
`a_member_at_ninety_percent_passes_with_four_members` (0.90: passes, offsets (0,0), (1,0), (1,1), (0,1); the same
member a photosite off is refused with the term and without) and
`a_member_at_eighty_five_percent_is_refused_as_a_change_of_light` (0.85: placed right, refused "members differ in
light ... the light changed", retake true; the off value refuses it too, its structure under 0.8). Documents:
`scripts/check-defaults.py` (default on), `docs/ARCHITECTURE.md` (a paragraph after the windows-first one),
`crates/strehl-ui/README.md` (one sentence).

**Checks** (MEASURED, `checks20.sh`, label `checks-3`, at the change):

| Check | Exit, result | Against step 1c |
| --- | --- | --- |
| `cargo test -p strehl-cli --lib --bins --tests`, switch unset | 101: 705 passed, 13 failed (the base's 13 names), 37 ignored | +1 (one test became two); step 1c's order-dependent fourteenth did not recur |
| the same, `STREHL_GROUP_CHECK_GAIN=off` | 101: 705 passed, the same 13, 37 ignored | the tests no longer depend on the environment |
| `cargo test -p strehl-core` / `-p strehl-gpu` | 0: 1,120 / 7 passed | the same |
| `cargo test -p strehl-ui`, and `--features multi-stack` | 0: 2,042 / 2,048 passed | the same |
| clippy: raw-codec, raw, gpu, ui, ui multi-stack / cli, core | 0 each / 101: 37 and 48 errors (the same files and counts) | the same |
| `cargo fmt --check` | cli 1 with the base's 9 files (after `rustfmt` of the changed file); core and raw as before; others 0 | the same |
| `check-defaults.py` | 1: 14 undeclared, 366 of 368 | the same |
| device tests on this PC's GPU, under the lock: `strehl-gpu --test group-check --ignored` and `strehl-cli --features gpu -- --ignored device_measurement_bits device_gain_term` | 0: 5 passed; 0: 2 passed (both device pins: off and gain term) | |

**The proofs on the package's own CLI** (MEASURED; `render20.py`, `batch-3.txt`; identity limits; ticket and lock,
27 GB to start, 10 GB stop; `strehl-cli.exe` `5083d503...`):

| Render | Switch | Master | Against |
| --- | --- | --- | --- |
| `s3-ladder-default` (the ladder, GPU) | unset | `6816d8d2b1a51015b9eeb83276962063adc306a6545692db6de5b915cd7e7a9e` | **the gate review's on master: equal**. On by default is the review's |
| `s3-n11-off` (night 11 product, GPU) | `off` | `9c4616c75715be063291387fa4efa0902afbe6ed2b63e70dce8fcbd4241a557b` | **candidate 19's: equal** |
| `s3-n11-off-cpu-lean` (CPU fold, lean limits) | `off` | none: stopped by the 10 GB watchdog (8.8 GB at 74 s) | rerun below under the root's flag with a 5 GB stop |
| `s4-n11-off-cpu-lean` (the same, 00:26 to 00:37 on 2026-12-19, the root's flag, 5 GB stop) | `off` | `9c4616c75715be063291387fa4efa0902afbe6ed2b63e70dce8fcbd4241a557b` | **candidate 19's: equal** (597.1 s; peak private 27.45 GB; lowest available 7.1 GB) |

**One cache shared between builds** (`x1` to `x5`, product, GPU, one `STREHL_CACHE_DIR`; the group journal's own line):

| Render | Journal | Master |
| --- | --- | --- |
| x1 candidate 20, default (on) | 0 reused, 32 measured and kept | `cc01f466...` |
| x2 **candidate 19 on that cache** | 0 reused, 32 measured and kept: the gain-term records were not read | `9c4616c7...`, exit 0 |
| x3 candidate 20, default | 192 reused, 0 measured | `cc01f466...` |
| x4 candidate 20, `off` | 24 reused (candidate 19's), 8 measured (the windows' records are keyed on the binary) | `9c4616c7...` |
| x5 **candidate 19 again** | 192 reused, 0 measured | `9c4616c7...`, exit 0 |

So candidate 19 neither fails on nor uses what candidate 20 writes with the term on, and the reverse: each reads
only its own form (the gate review's section 5, now with the default flipped and on the packaged build).

## 13. Step 4: the package (MEASURED)

- `C:\strehl-scratch\impl\integration\c20\package\`, from `package20.ps1` (candidate 19's `package19.ps1` with the
  folder changed: `scripts/package-desktop.ps1`, `--release --locked` inside) at `ad88fb841`; exit 0; the build
  printed "Compiling strehl-cli" and "Compiling strehl-ui".
- Build **`desktop-0af176782e80c7dc`**.
  - `Strehl.exe` `4c5f4fc622a8359367702429bda40bf37fcbdb0e4f720a81aaf912a507fe06b0` (68,647,424 bytes).
  - `strehl-cli.exe` `5083d503142c08eb898e1af9a6f4c9d2c5c9037a819d730aa70428850e12b794` (34,549,248 bytes).
- Receipt `desktop-package.json`: 9 files, 0 mismatches. `strehl-cli --version` prints the build; the packaging
  script checked `Strehl.exe --engine-worker --version` too. The source snapshot equals the head's `crates`
  (`git diff --no-index`, exit 0). 139 MB with the source folder and `strehl-source.zip` (8.7 MB).
- **Rule 56 once more on the package** (`r56_20.py`, the package's desktop against candidate 19's copy, fresh
  folders): the same as step 1 (section 5): the package re-saved the library copy once (`c6a98d5e...`), candidate 19
  then the package read it with nothing changed; presets the same 850 characters; Library screenshots equal pixel
  for pixel; the 35 run folders unchanged.
- **Smoke checks**: the remembered-width pass of section 10 on the package's desktop: "dense cluster: 37 positions
  spaced 29 units", 118.0, step 16, f/8 left, readout and summary agreeing; five Capture fixtures drawn offscreen
  (`plan`, `flight`, `glance`, `plan+calibrating-progress`, `plan+survey`), each exit 0, the progress line and the
  stage bar in place.
- **No Pi payload** (section 10): the Pi keeps candidate 16's programs.
- **The install steps for a rig agent**, PC only, with the key renewal in its place:
  [integration/c20/install-candidate-20.md](integration/c20/install-candidate-20.md). Not run.

## 14. What changes for the owner

- The four-shot check keeps four shots when the lamp flickers by a few per cent between the exposures, and
  asks for a retake when one shot's light is more than 15 % off.
- The close-up calibration finishes, and its survey suggests a step of about 15 to 17 (16 on rig day 12's
  failing survey).
- The aperture comparison keeps f/8 unless another aperture is clearly ahead.
- Stop during a calibration's survey stops the survey on the camera host.
- The read-ahead cannot hang at the end of a render.
- Nothing else: no setting, saved file or picture changes otherwise (the off value of every new switch gives
  candidate 19's pictures).

## 15. What is not proven

- The four-shot CPU fold at the product's own limits on this PC (it does not fit the free memory); its identity is
  proven at the lean limits, on the frozen step 1c build and on the package (`s4-n11-off-cpu-lean`).
- The ladder's CPU fold (not timed; product only).
- The survey on the real demo host (it cannot reach a survey) and on the rig for the last two survey commits:
  the rig re-pass of step 1c ran on the same survey code (the root's word); the gain term's default and the
  package as a whole have not met the rig.
- The key renewal on the real Pi (reviewed against a stand-in only); the install itself.
- The desktop's native window; the phone page.

# Candidate 21 (2026-12-19): candidate 20 plus lane qf-pinned

The root's brief of 2026-12-19, afternoon. Scratch `C:\strehl-scratch\impl\integration\c21\`; scripts and small results
in [integration/c21/](integration/c21/). Candidate 20 (`desktop-0af176782e80c7dc`) is installed on the PC since 01:51
on 12-19 and is the base. The binding rules are the root's sheet `lane-rules-2026-12-19.md`.

## 16. What was merged

| Merge | Branch and head | What it brings |
| --- | --- | --- |
| `bdd27de3d` | main `173ea485b` | Records and the ledger only: since candidate 20's head no crate, script or lock file changed |
| `6b7307e93` | `impl/qf-pinned` `de716bde1` | `STREHL_HIGHLIGHT_PINNED_HUE=lift` (off by default, not offered in the desktop): where every exposure rung pins a colour, the clipped colour is raised to the unclipped colours' level; the lateral-colour preview blends as off under the switch; a Checks sentence, on by default and report only, naming the planes still clipped in the shortest exposure. The lane's record `qf-pinned.md` |

- Trials with `git merge-tree --write-tree --name-only`: exit 0, no conflicted file. **No hunk resolved by hand**
  (`git show --cc` empty for both). The lane's files equal its head after the merge.
- Code changed since candidate 20: `highlight-fusion.rs`, `merge_cmd.rs`, `ui-progress.rs` (strehl-cli);
  `fold.wgsl`, `lib.rs`, `strict.rs` (strehl-gpu); `app-station-capture.rs`, `pipeline.rs` (strehl-ui); and the
  switch's declaration in `scripts/check-defaults.py`.
- **The review branch is not merged.** `impl/qf-review-pinned` carries a prototype commit `292dbfd3b` ("not for
  merging as is", code in `highlight-fusion.rs`, `merge_cmd.rs`, `fold.wgsl`, `lib.rs`). Its record
  (`reviews/qf-pinned.md` and its folder) is brought in as files only, when its last check ("After the lift fix")
  lands: done at `a23e076b7` (from `2ef215587`: the review's record through "After the lift fix", which says ready for integration with the switch off by default and the Checks sentence on, and its tables, scripts and crops). No code of the review branch is in the candidate.
- **No Pi payload** (VERIFIED by the dependency): `strehl-capture` depends on `strehl-raw-codec` alone, and neither
  changed since candidate 20, so the Pi keeps candidate 16's programs.

## 17. Checks (MEASURED; `checks21.sh` at `6b7307e93`; the one target folder of candidate 20; 8 jobs)

| Check | Exit, result | Against candidate 20 (section 12) |
| --- | --- | --- |
| `cargo test -p strehl-cli --lib --bins --tests` | 101: 709 passed, 13 failed (the base's 13 names), 37 ignored | +4 passing (the lane's tests) |
| `cargo test -p strehl-gpu` | 0: 9 passed, 30 ignored | +2 (the lane's) |
| `cargo test -p strehl-ui`, and `--features multi-stack` | 0: 2,042 / 2,048 passed | the same counts (the lane extended an existing test) |
| clippy: raw-codec, raw, gpu, ui, ui multi-stack / cli, core | 0 each / 101: 37 and 48 errors, the same files and counts | the same |
| `cargo fmt --check`: cli, core, raw / the rest | 1 (9, 11 and 1 files, the base's) / 0 | the same |
| `check-defaults.py` | 1: 14 undeclared; partition 367 of 369 | the same 14; the new switch declared |
| device tests on this PC's GPU, under the lock: `strehl-gpu -- --ignored --skip timing`; its `group-check-faults` again with `--test-threads=1`; `strehl-cli --features gpu` device pins | 101: 24 passed, 2 failed (`group-check-faults`, which share the device's slots and need one thread, as candidate 19's `gfaults-serial.sh` ran them); serially 0: 3 passed; 0: 2 passed | no lane test needs the device; the fold's lift on the device is shown by the renders (section 19) |

## 18. The package, first cut (MEASURED; superseded by the second cut, section 24)

- `C:\strehl-scratch\impl\integration\c21\package\`, from `package21.ps1` (candidate 20's, folder changed, the same
  target folder) at `6b7307e93`; exit 0; "Compiling strehl-cli", "strehl-gpu", "strehl-ui" seen.
- Build **`desktop-98884af0f3aab0a9`**: `Strehl.exe` `bb0ed0cacc727c216c229801f1d1cee51d6e73f5a82a6c35506560dd4a7439e9`
  (68,676,608 bytes); `strehl-cli.exe` `2d0f072a85109823375b32b4ee224290e429a8ce51d6e7857d9539fd07d0a668`
  (34,574,336 bytes). Receipt 9 of 9, no mismatch; `strehl-cli --version` prints the build; the source snapshot
  equals the head's `crates` (`git diff --no-index`, exit 0); 139 MB with its source.
- **Rule 56** (`r56_21.py`, candidate 21's desktop against candidate 20's, scratch copies of the owner's three
  files): candidate 21 re-saved the library copy once (`c6a98d5e...`, as candidate 20 did), candidate 20 then
  candidate 21 read it with nothing changed; the presets the same 850 characters; the Library screenshots equal
  pixel for pixel; the 35 run folders unchanged. No saved type, field or format changed in the diff; the engine's
  new progress fields (`clipped_planes`, `clipped_first`, `clipped_last`, `clipped_hue`) are only read.
- **Smoke checks**, scratch settings throughout: five Capture fixtures drawn offscreen by candidate 21 and by
  candidate 20: **equal pixel for pixel** (`plan`, `flight`, `glance`, `plan+calibrating-progress`, `plan+survey`);
  the remembered-width calibration pass on the stand-in (section 10): 37 positions, 118.0, step 16, f/8 left.
- **The install steps:** [integration/c21/install-candidate-21.md](integration/c21/install-candidate-21.md),
  PC only, not run.

## 19. Identity (MEASURED; `run21.py`, `b-ident.txt`; GPU fold; the round's render limits and the desktop's
environment; the alignment pinned to qf-restack's solved maps, as lane qf-pinned rendered them)

Each render: the queue, the lock, 27 GB to start, 10 GB stop, the owner away; the capture's listing unchanged
(every row `input-unchanged True`); the round's limits (4 decoders, 2,048 MiB, 2 workers). C20 and C21 are the two
packages' CLIs. The pinned maps are qf-restack's (`work\ggs\...2983e982cdb80a04.warpmap.txt`,
`work\gw\...9a29f3e201abfb2b...`, `work\dfly\...6ecc1f665f527de2...`), copied into each render's own folder.

| Render | Capture | Build, switch | Master SHA-256 | Against |
| --- | --- | --- | --- | --- |
| c20-ggs-off | green-gold scarab 12-05 (highlight frames; every plane pinned) | C20 | `3e15e96f0d2c5e6d79d5c07b36cfa605f80a7bec702decb789b8a73ba791643a` | the lane's and the review's candidate 20 master |
| c21-ggs-off | the same | C21, unset | `3e15e96f...` **equal** | C20 |
| c20-gw-off | glitter weevil (no highlight groups) | C20 | `20206763fa66fb21d84eb06bd781d75e99f85ab6de83ca27a2d3aa8a0341d506` | the lane's |
| c21-gw-off | the same | C21, unset | `20206763...` **equal** | C20 |
| c21-ggs-lift | 12-05 scarab | C21, `lift` | `704a43aa6ca5333775b399f5989e60e9fdccb371ff949db455d1c2cc7840c87f` | **the lane's master after the lift fix: equal** |
| c21-dfly-lift | dragonfly (fused, nothing pinned) | C21, `lift` | `754588422a1482eb3f37b637b36a77a9d8e791e3b22342b0ddbbfee2314fe308` | the review's off master `75458842`: **equal** |
| c21-dfly-off | dragonfly | C21, unset | `75458842...` **equal** | `lift` on the same capture: lift changes nothing where nothing is pinned |

Peak private 24.9 to 31.2 GB; lowest available 19.3 to 23.6 GB. Two renders were cut off when the owner came back
(`c21-ggs-off` at 15:26, `c21-dfly-off` at 15:38; watchdog by pid, no master) and run again by `ident-loop.py`.

## 20. The Checks sentence in a running desktop

`checksline21.py` (MEASURED): the identity renders' own output (`result.tiff` and the engine's log with its progress
lines) copied into a scratch run folder, a scratch catalog with one saved record, and the desktop opening it
headless (`launch --open-run`); the snapshot's `diagnostics.checks` read, and the Stack station drawn offscreen.
Crops of the Checks pane: `integration/c21/results/checks-line/` (with `captions.txt`).

| Desktop | Render | The Highlight groups row (`fact`; `mark`) |
| --- | --- | --- |
| candidate 21 | c21-ggs-off | "Used on 135 of 135 planes; highlights still clipped in the shortest exposure on 135 planes (1 to 135); colour there is not true"; `fine` |
| candidate 21 | c21-ggs-lift | the same, ending "... colour there is not true (clipped colours lifted)"; `fine` |
| candidate 20 | c21-ggs-off | "Used on 135 of 135 planes"; `fine`: the new fields are ignored, nothing fails |

- The sentence is shown in a running desktop, on a reopened render. On a live render it comes from the same
  progress line (ARGUED: one parser, `pipeline.rs`); not watched live.
- **On the first cut the row kept its green `fine` mark.** The lane's `clean()` was used only by the Capture
  station's panel for the stack it last ran (`app-station-capture.rs`). The root decided the row must read `look`:
  section 24 (the second cut).

## 21. The night session, made ready (not run)

One command, only after the root sets the quiet flag and gives the word:
`bash C:\strehl-scratch\impl\integration\c21\scripts\run-night21.sh` (on the final package, `c21b`; section 24) (or a list of parts). It refuses without the
flag (exercised: `night21.py` exit 3, `timing21.py` exit 1). `night21.py` is candidate 20's `step2.py` with these
parts; it keeps that runner's behaviour: before every part and retry it waits, writing nothing, for the flag, the
owner away (idle_s 300 or more, wow 0) and 27 GB; a part cut off is renamed `<part>-incomplete-<time>` and retried,
at most three times; `DONE.json` per part with the probes, the lowest available memory and whether the page file
grew; a second run resumes at the first part not done. The four-shot CPU-fold renders stop under 5 GB (the root's
line under the flag); every other render and the GPU timing parts stop under 10 GB (the root's lines of 16:54,
set before the run; section 25).

| Part, in order | What | Arms | Renders | Expected |
| --- | --- | --- | --- | --- |
| `gpu-identity` | the three GPU identities re-proved on the final package (the round's render limits, alignment pinned; `b-gpuident.txt`): 12-05 off `3e15e96f`, 12-05 `lift` `704a43aa`, dragonfly `lift` `75458842`; any other hash stops the runner (exit 5) | c21b | 3 | 4 min |
| `cpu-fold` | the four-shot CPU fold, the 12-05 scarab, lean limits (512 MiB, 2 decoders, 1 worker), restoration off, alignment pinned, `STREHL_FOLD_TRACE=1` (`run21.py b-cpufold21.txt`, from lane qf-pinned's batch) | the GPU reference for lift at the same settings; c20 off; c21 off; c21 lift; c21 lift; c21 off | 6 (1 GPU, 5 CPU) | 55 min |
| `typical-warm` | rule 51, typical stack (night 11 `product`), GPU, product limits, later render | c20 against c21, switch unset | 2 warm-ups + 6 | 4 min |
| `typical-cold` | the same, first render | the same | 4 | 4 min |
| `pinned-warm` | rule 51, the stack that triggers the feature everywhere (the 12-05 scarab: every plane pinned), GPU, product limits, later render | c21 off against c21 `lift` | 2 + 6 | 8 min |
| `pinned-cold` | the same, first render | the same | 4 | 6 min |
| `smooth-capture`, `smooth-develop`, `smooth-ladder` | the desktop, as for candidate 20 (section 11) | candidate 20's desktop against 21's (scratch copies) | 7 pairs a cell + memory runs | 30 min |

- **Identities checked by the runner** after `cpu-fold`, before any timing: c20 off = c21 off (twice) = the lane's
  GPU lean off `91beeb3103a076fb...`, and c21 lift on the CPU fold (twice) = c21 lift on the GPU fold at the same
  settings. If either fails it stops with exit 5 and starts no timing.
- **The off and lift CPU-fold times** come from the same part (n = 2 each, order off, lift, lift, off; wall and fold
  trace in each render's log).
- **Expected length about 2 hours** of owner-away time, plus waits (DERIVED from candidate 20's walls: product GPU
  21 to 52 s, CPU fold at lean limits about 10 minutes a render; the 12-05 scarab's GPU renders about a minute).
- **Left out, and why:** the ladder and the CPU fold at the product's limits (they do not fit this PC's free memory;
  section 11); the read-ahead and ARW cells (no read-ahead or decode code changed); the desktop's sweep and start
  cells (no calibration or start code changed: the strehl-ui change is the highlights check's words and its
  clean mark); a CPU-fold timing of c20 against c21 off (off's CPU path is the same code; its identity is checked
  and its wall is in the log of `c20-ggs-off-cpu`).

## 22. What changes for the owner, and what is not proven

- **For the owner:** when a capture's highlights stay clipped even in the shortest exposure, the Stack station's
  Highlight groups check says so, with the planes, and is marked for a look, as the Capture station's line is.
  Report only: no picture changes. The
  colour lift exists in the engine, off and not offered in the desktop. Nothing else.
- **Not proven:** the lift on a second capture with the defect (none in hand; the review's whole-frame audits are on the
  12-05 scarab and on captures with nothing pinned); with `lift`, a small green spot in a gap on the pronotum (about
  16 x 10 px near 4652, 2088) comes back at about half of off's strength, faint at 1:1 (the review; the switch is
  off); the Checks sentence on a live render in the desktop (shown on reopened renders only, section 20); the
  four-shot CPU fold and the timings (the night session); the rig (not involved: no capture code changed).

## 23. For the root

- Settled: the Checks row reads `look` with the sentence (section 24).

## 24. The second cut: the Checks row reads look (the root's decision, 2026-12-19 afternoon)

**The change** (`ad926a2c2`, `strehl-ui` only): the Highlight groups row takes the `look` mark whenever
`HighlightUse::clean()` is false: not every plane used (as before), or planes still clipped in the shortest exposure.
A render without the sentence keeps `fine`. No new colour or widget; the fact text is unchanged. The Capture
station's "Highlight groups:" line already takes the warning colour through the same `clean()`
(`capture-flight.rs`, `if *all { ink2 } else { warn }`, fed by `app-station-capture.rs`), so the row and the line now
agree (VERIFIED by reading; the line was not drawn here: it needs a stack run in the same desktop session).

**Test** `the_highlight_row_looks_when_highlights_stay_clipped` (run-record-tests.rs): a clean row `fine`; the
sentence `look`; the sentence with "(clipped colours lifted)" `look`; 120 of 135 planes used `look`. Control: with the
old rule (`complete()`) it fails (exit 101, MEASURED), and passes with the change.

**Checks** (MEASURED; `checks21.sh`, label `checks-look`, then a rerun after `rustfmt` of the test file):

| Check | Exit, result |
| --- | --- |
| `cargo test -p strehl-ui` | 0: **2,043 passed**, 65 ignored (+1). The first run, under load, failed `frame_trace...writes_once` (the known timing test) and `photo_viewport...export_shows_the_presets_own_pixels...` (a polling test); neither is in a touched file; the rerun passed both |
| `cargo test -p strehl-ui --features multi-stack` | 0: **2,049 passed** |
| clippy `strehl-ui` (and multi-stack) | 0, 0 |
| `cargo fmt -p strehl-ui -- --check` | 0 (after `rustfmt` of the new test) |
| clippy and fmt of the other crates | unchanged (cli 37 and core 48 clippy errors; cli, core, raw fmt the base's files) |

**The final package** `C:\strehl-scratch\impl\integration\c21b\package\` (MEASURED; `package21b.ps1` at
`ad926a2c2`, exit 0). The first cut stays in `c21\package\` for comparison and is not to be installed.
- Build **`desktop-b03534778d92b0f1`**: `Strehl.exe` `088348b7118d72fd963c4e1f70408da2b9b51f2c0c542a45e29c048f09dc4cd5`;
  `strehl-cli.exe` `6c7608ea35da9cb2e25d768b1897fce62aa201f6a28e40b1a57ca6e78b5452c8`. Receipt 9 of 9; the source
  snapshot equals the head's `crates`; 139 MB.
- **`strehl-cli.exe` is not bit-identical to the first cut's** (89 bytes differ, `cmp -l`): the build name is
  compiled in, and it is made from the whole source snapshot. So the night session's first part re-proves the three
  GPU identities on this package before the CPU arms (section 21). One is already shown: the final package's
  dragonfly with the switch unset, `b-dfly-off`, gives `75458842...` (MEASURED).
- **Rule 56** (`r56_21.py`, `r56b.json`): as on the first cut: the final package re-saved the library copy once
  (`c6a98d5e...`), candidate 20 then the final package read it with nothing changed; presets equal; Library
  screenshots equal pixel for pixel; the 35 run folders unchanged.
- **Smoke checks**: the five Capture fixtures equal candidate 20's pixel for pixel; the remembered-width calibration
  pass: 37 positions, 118.0, step 16, f/8 left.
- **The row in the running desktop** (`checksline21.py`, the final package's desktop, reopened renders, offscreen
  screenshots by the helper's `screenshot` command):
  - `C:\strehl-scratch\impl\integration\c21\checksline\c21-ggs-off-c21b-stack.png`: the 12-05 render, the sentence,
    mark `look` (the orange warning triangle);
  - `C:\strehl-scratch\impl\integration\c21\checksline\b-dfly-off-c21b-stack.png`: the dragonfly, "Used on 151 of
    151 planes", mark `fine` (green).
  - Crops of the row: `integration/c21/results/checks-line/*-c21b-*.png`, captions beside them.
- **The night session points at the final package** (`run21.py`, `timing21.py`, `night21.py`; the desktop copy for
  the smoothness cells is the final `Strehl.exe`), with the GPU identities first. Not started.

## 25. The night session, run (stopped at `cpu-fold`; 2026-12-19, 16:55 to 17:47)

Run under the root's quiet flag (up from 16:55), on the final package `c21b`, by
`run-night21.sh` with the stop lines of section 21 (5 GB for the four-shot CPU-fold renders, 10 GB for every
other render). A guard beside the runner, `guard21.py`, stopped the runner by its process id when the CPU-fold
part had used its three attempts, so that no timing part started (the root's rule). Logs and part records:
`integration/c21/results/night/` (`night21.log`, the part files) and `integration/c21/results/ledger.txt`.

**Stopped at `cpu-fold`.** The owner came back at the PC three times (17:00, 17:20, 17:46: idle under 300 s, wow 0)
while a render was running. Each time the watchdog stopped the render in hand by its process id (exit 15, no
master kept), the runner released the lock and marked the part incomplete. A cut part is redone whole, so no
partial number is kept. After the third attempt the guard stopped the runner (17:46:58). The lock was free and the
queue was empty afterwards; no process of the session was left running.

**Done: `gpu-identity`** (MEASURED; attempt 1, 16:55 to 16:58; probes idle 1,922 s then 2,137 s, wow 0, the probe's
`cpu_load` 5 then 3; lowest available 18.5 GB, no page-file growth). All three equal:

| Render | Build, switch | Master | Expected |
| --- | --- | --- | --- |
| `n-ggs-off` | c21b, unset | `3e15e96f0d2c5e6d...` | `3e15e96f` (candidate 20's): **equal** |
| `n-ggs-lift` | c21b, `lift` | `704a43aa6ca53337...` | `704a43aa` (the lane's after the lift fix): **equal** |
| `n-dfly-lift` | c21b, `lift` | `754588422a1482eb...` | `75458842` (off on the same capture): **equal** |

Peak private 30.6 to 31.3 GB.

**`cpu-fold`, the renders that finished** (MEASURED; the 12-05 scarab, lean limits, restoration off, alignment
pinned, `STREHL_FOLD_TRACE=1`; `cpuwalls21.py`, `results/night/cpu-fold-walls.txt`). They are listed as
evidence only: the part is incomplete, so the identity check after it was not reached.

| Render | Fold | Master | Wall | Fold traces (highlight pass + main) | Peak private | Lowest available |
| --- | --- | --- | --- | --- | --- | --- |
| `c21-ggs-lift-gpu-lean` (three times: attempts 1 cut, 2 and 3 whole) | GPU | `79f7d1b2d8fd5d54...` all whole runs | 79 s | 10.2 + 64.0 s | 25.8 GB | 23.0 / 24.7 GB |
| `c20-ggs-off-cpu` (attempt 3) | CPU | `91beeb3103a076fb...` = the lane's GPU lean off: **equal** | 981 s | 113.1 + 860.6 s | 24.3 GB | 11.3 GB |
| `c21-ggs-off-cpu` | CPU | cut at 17:46 (attempt 3), no master | | | 23.8 GB | 13.8 GB |
| `c21-ggs-lift-cpu`, `-2`; `c21-ggs-off-cpu-2` | CPU | not reached | | | | |

- `79f7d1b2...` is the new GPU lean reference for `lift` after the lane's lift fix (the lane's `4a3d19ce...` was
  from before the fix; the lane's record says the post-fix hash had not been rendered). It came out the same in
  both whole runs, so the GPU fold is repeatable at these settings. It is the hash the CPU-fold `lift` arms must
  equal.
- Candidate 20's CPU fold gives the GPU fold's lean `off` master: VERIFIED once more for candidate 20. For candidate
  21 the CPU fold is **not proven** either way: no c21 CPU render finished.
- Host load: the probe's `cpu_load` read 7 at 17:27 (attempt 3 start) and 9 at 17:46 (after the cut). The
  lowest available memory in the whole session was 11.3 GB (during `c20-ggs-off-cpu`); the page file did not grow.

**Left, not run:** the rest of `cpu-fold` (c21 off twice, c21 `lift` twice on the CPU fold, about 45 minutes of
owner-away time without a break; one candidate 20 CPU render took 16 minutes); `typical-warm`, `typical-cold`,
`pinned-warm`, `pinned-cold` (the rule 51 timings, about 22 minutes); `smooth-capture`, `smooth-develop`,
`smooth-ladder` (about 30 minutes). So there is **no timing table and no smoothness verdict** for candidate 21
yet. A later run of `run-night21.sh` resumes at `cpu-fold` (`gpu-identity` has its `DONE.json`); the guard has to be
started again beside it.

**What this means for installing candidate 21** (ARGUED): the GPU identities hold on the final package, so with the
switch unset it gives candidate 20's pictures on the GPU fold. What stays open is the rule 51 evidence: the CPU
fold of candidate 21, the timings against candidate 20, the cost of `lift`, and the desktop's smoothness.

## 26. The night session in units: complete (2026-12-19, 17:53 to 19:32)

**The runner** (`night21b.py`, `run-night21b.sh`; the root's change of the evening: short windows count). Each
identity render and each timing or smoothness cell is a unit with its own `DONE.json` (`c21\units\<unit>`); the
runner resumes at the first unit not done. An identity render that ran to its end and wrote its master is evidence
by itself; its hash is checked at once (off against `91beeb31...`, lift against the GPU lean lift reference). A
timing or smoothness cell is all or nothing and is redone whole. No attempt limit. Before each unit the runner waits,
without the lock and writing nothing to the unit, for the flag, the owner away 300 s with wow 0, and 27 GB. While a
unit runs, its own watchdog reads the last input and Wow.exe every 2 s and kills the unit's process tree by pid at the
owner's return, at 03:00 or if the flag goes, then removes this lane's lock and tickets. Exercised before the run with
a planted input at 4 s: the unit and its grandchild were killed at 4.0 s and the lock was released.
Stop lines: 5 GB for the four-shot CPU-fold renders; 10 GB for everything else, except the two typical-stack cells,
which ran under 5 GB on the root's word (a), placed last, after the proofs.

**Seeded as done** from their own `stack.json` (whole runs of section 25): `c21-ggs-lift-gpu-lean` (`79f7d1b2...`,
17:28) and `c20-ggs-off-cpu` (`91beeb31...`, 17:45).

**Two faults of the lane, fixed during the run** (both in `night21b.log`):
- At 17:53 the runner took the GPU lock itself for the smoothness cell, and the driver's `withlock18.sh` waited on it.
  I stopped the runner and its tree by pid, released the lock and the driver's ticket, and let every unit take the lock
  itself. That unit was redone whole (`smooth-capture-incomplete-20261219-175651`).
- At 18:03 `typical-cold` crossed the 10 GB line (lowest 8.0 GB). The runner held both typical cells for the root
  (the root answered "a": the 5 GB line, as candidate 20's same cells were timed) and went on with the others. One
  automatic restart step waited on itself (its own process check matched its command line); I stopped it and
  restarted the runner by hand at 19:25.

The owner did not come back during any unit after 17:53, so no unit was cut by the owner in this run.

### Identities (MEASURED; all hold)

| Render | Fold, limits | Master | Wall | Fold traces (highlight pass + main) | Peak private | Lowest available |
| --- | --- | --- | --- | --- | --- | --- |
| `c21-ggs-lift-gpu-lean` | GPU, lean | `79f7d1b2d8fd5d54...` (the lift reference) | 79 s | 10.2 + 64.0 s | 25.8 GB | 24.7 GB |
| `c20-ggs-off-cpu` | CPU, lean | `91beeb3103a076fb...` = the lean off reference | 981 s | 113.1 + 860.6 s | 24.3 GB | 11.3 GB |
| `c21-ggs-off-cpu` | CPU, lean | `91beeb31...` **equal** | 988 s | 113.5 + 868.5 s | 24.6 GB | 11.4 GB |
| `c21-ggs-lift-cpu` | CPU, lean | `79f7d1b2...` **equal to the GPU fold** | 967 s | 111.9 + 848.6 s | 24.6 GB | 11.9 GB |
| `c21-ggs-lift-cpu-2` | CPU, lean | `79f7d1b2...` **equal** | 990 s | 111.5 + 872.4 s | 24.5 GB | 12.0 GB |
| `c21-ggs-off-cpu-2` | CPU, lean | `91beeb31...` **equal** | 985 s | 111.8 + 866.5 s | 24.3 GB | 11.9 GB |

With section 25's three GPU identities, both switch settings give the same pixels on both folds:
- **off**: candidate 20 equals candidate 21, on the GPU fold and on the CPU fold;
- **lift**: the CPU fold equals the GPU fold (MEASURED).

**The CPU fold's cost of lift** (n = 2 each, order off, lift, lift, off; DERIVED from the walls):
- off 988 and 985 s, against lift 967 and 990 s;
- main fold trace: off 868.5 and 866.5 s, against lift 848.6 and 872.4 s.

No difference is resolvable at n = 2: the spread inside each arm (up to 24 s) is larger than any gap between them.
Candidate 20's 981 s sits inside both arms.

### Rule 51 timings (MEASURED; `timing21.py`, `summarise20.py`; GPU fold, product limits, alignment solved as the desktop; medians, range in brackets; warm-ups left out)

| Cell | Arm | n | Wall | Main fold trace | Peak working set / private | Lowest available | Other processes' CPU | Master |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| typical (night 11 product), first render, cold cache | candidate 20 | 2 | 49.9 s (49.8..50.0) | 24.2 s | 27.1 / 45.5 GB | 9.6 GB | 332 % of a core | `cc01f466` |
| | candidate 21, unset | 2 | 49.3 s (49.2..49.4) | 23.8 s | 27.2 / 45.3 GB | 9.9 GB | 367 % | `cc01f466` **equal** |
| typical, later render, warm | candidate 20 | 3 | 20.6 s (20.4..21.6) | 13.6 s | 25.9 / 41.5 GB | 11.6 GB | 382 % | `cc01f466` |
| | candidate 21, unset | 3 | 20.7 s (20.6..22.9) | 13.8 s | 24.5 / 40.3 GB | 13.1 GB | 386 % | `cc01f466` |
| pinned (12-05 scarab, every plane pinned), first render, cold | candidate 21, off | 2 | 57.8 s (57.2..58.4) | 25.9 s | 23.3 / 41.3 GB | 12.9 GB | 380 % | `3e15e96f` |
| | candidate 21, `lift` | 2 | 58.0 s (57.8..58.2) | 26.7 s | 23.9 / 42.2 GB | 12.8 GB | 362 % | `704a43aa` |
| pinned, later render, warm | candidate 21, off | 3 | 16.4 s (16.1..18.6) | 9.6 s | 19.0 / 34.4 GB | 17.8 GB | 337 % | `3e15e96f` |
| | candidate 21, `lift` | 3 | 18.7 s (17.8..18.8) | 10.3 s | 19.2 / 34.6 GB | 17.7 GB | 387 % | `704a43aa` |

What the table shows:
- **Candidate 20 against 21, switch unset:** equal within the noise, first render and later render. The pixels are
  equal too. Candidate 20's own figures for the same stack on the night of 12-18 were 51.8 s first and 21.2 s later.
  So the switch costs nothing when it is off.
- **Off against lift, on the stack that pins every plane:**
  - first render: +0.2 s on the medians (+0.3 %), inside the spread;
  - later render: +2.3 s on the medians (+14 %), with off's range (16.1 to 18.6 s) reaching lift's (17.8 to 18.8 s);
  - main fold: +0.6 s (+7 %).

  The fold gap is consistent in every run (off 9.4 to 9.7 s, lift 10.1 to 10.4 s), and it is the lift's per-pixel
  work on the device. Lift is off by default and not offered in the desktop, so this cost is not shipped (ARGUED).
- **Other processes' CPU** (machine CPU minus the render's tree, per cent of one core) was 330 to 390 %, the same as
  candidate 20's cells (370 to 465 %). Most of it is the kernel (`System`) and the timing script's own sampling.
- **Memory:**
  - every cell's page file was unchanged;
  - the typical cells' lowest available was 8.4 GB (cold) and 7.9 GB (warm), under the root's 5 GB line for those
    two cells only, and never under 5 GB;
  - the pinned cells kept 11.3 GB or more, inside the 10 GB line.

### Smoothness (MEASURED; candidate 18's cells through candidate 19's driver, `smooth21.py`; B = candidate 20's desktop, N = candidate 21's final desktop `desktop-b03534778d92b0f1`; order B B N N B N N B B N; p99 in ms, median over the arm's runs (range); `smoothsum21.py`)

| Cell | B (candidate 20) | N (candidate 21) | Pairs passing (B against N; the two A/A pairs) |
| --- | --- | --- | --- |
| Capture: scrub latency / zoom frame time / pan latency / scrub frame time | 19.34 / 2.76 / 18.18 / 3.69 | 19.01 / 2.25 / 18.43 / 3.85 (3.39..4.84) | 4 of 5; A/A 2 of 2 |
| Capture memory, peak working set / private (MB) | 870.9 / 1,291.7 | 871.2 / 1,291.1 | equal |
| Develop: the same | 17.78 (17.71..34.27) / 2.35 / 17.59 / 2.15 | 18.26 / 2.44 / 17.58 / 1.96 | **5 of 5**; A/A 2 of 2 |
| Develop memory | 1,806.1 / 2,391.4 | 1,797.0 / 2,395.9 | equal |
| Ladder (Depth step): update p99 / frame cost p95 / interval p99 | 1.836 / 1.855 / 17.269 | 1.887 / 1.894 / 17.175 | equal (n = 5 each); memory 262.1 / 692.5 against 258.8 / 686.5 MB |

- The one failing pair (capture, runs 07-B and 06-N) failed on a single p99: scrub frame time, 3.47 to 4.84 ms against
  a limit of 4.82 ms. On candidate 20's night the A/A pairs (candidate 19 against itself) failed by up to 5 ms
  (section 11).
- Candidate 21 changes no drawing code: the strehl-ui change is the Checks row's words and mark.
- **No regression shown** (ARGUED from the figures: the one failure is 0.02 ms over its limit, on one p99, inside the
  spread both builds have shown).

### Left out, and why

- The ladder and the CPU fold at the product's limits do not fit this PC's free memory (section 11). The CPU fold ran
  at the lean limits instead, as identities.
- The read-ahead and ARW cells: no read-ahead or decode code changed.
- The desktop's sweep and start cells: no calibration or start code changed.

### Lowest available memory in the session

- 7.9 GB, in `typical-warm`, under the root's 5 GB line for that cell. No page-file growth in any unit.
- The lowest under a 10 GB line was 11.3 GB (`pinned-cold`, `c20-ggs-off-cpu`).

Records: `integration/c21/results/night2/` (per unit: `DONE.json`, the summaries, `timing.jsonl`, the comparisons,
the renders' `stack.json`; `night21b.log`; `timing-tables.txt`, `smoothness.txt`, `cpu-fold-walls.txt`).

# Candidate 22 (2026-12-20): candidate 21 plus lane qf-pinned-auto

The root's brief of 2026-12-19, late evening, after the PC restarted at 22:21. Scratch
`C:\strehl-scratch\impl\integration\c22\`; scripts and small results in [integration/c22/](integration/c22/).
Candidate 21 (`desktop-b03534778d92b0f1`) is installed on the PC since 20:46 on 12-19 and is the base. Why: the
desktop removes every `STREHL_*` variable before a render, so `lift` could not be used from the desktop; the owner
said yes to the fix being automatic on such stacks.

## 27. What was merged

| Merge | Branch and head | What it brings |
| --- | --- | --- |
| fast-forward | main `4f644638a` | Candidate 21, its records, and the test-only fix of the flaky relief test (`ddf0decfb`) |
| `532011974` | `impl/qf-pinned-auto` `d26bc9e19` | `STREHL_HIGHLIGHT_PINNED_HUE=auto`, and its separate last commit making `auto` the default: a fused frame takes the lift path only when its companion holds 256 or more photosites at its own pin in its shortest fused rung; otherwise the off path exactly. The lane's record `qf-pinned-auto.md` |

- A clean merge: no file conflicted, no hunk resolved by hand.
- Code changed since candidate 21: `highlight-fusion.rs` and `merge_cmd.rs` (strehl-cli), `lib.rs` (strehl-gpu), and
  the setting's declaration in `scripts/check-defaults.py`.
- **No Pi payload** (VERIFIED by the dependency, as for candidate 21): no crate the Pi's programs are built from
  changed.

## 28. Checks (MEASURED; `checks22.sh` at `532011974`; candidate 20's target folder; 8 jobs)

| Check | Exit, result | Against candidate 21 (section 17) |
| --- | --- | --- |
| `cargo test -p strehl-cli --lib --bins --tests` | 101: 705 passed, 13 failed, 37 ignored | the same 13 names; the lane's tests pass (candidate 21's own log at that point: 702) |
| the same with the setting `off`, and with `lift` | 101: 705 passed, 13 failed each | the same 13 names |
| `cargo test -p strehl-gpu` | 0 | as before |
| `cargo test -p strehl-ui`, and `--features multi-stack` | 0: 2,043 / 2,049 passed | +1 each (the relief test fix on main) |
| clippy: raw-codec, raw, gpu, ui, ui multi-stack / cli, core | 0 each / 101: 8 + 33 and 26 + 44 errors | the same counts |
| `cargo fmt --check`: cli, core, raw / the rest | 1 (67, 81 and 4 places, the base's; the cli places 14 lines lower in `merge_cmd.rs`) / 0 | the same |
| `check-defaults.py` | 1: the same output but the one declaration, which now names `auto` as the default | the same |

The device tests (`strehl-gpu` `group-check` and `group-check-faults`, the CLI's device pins) wait in the GPU queue
(`devlock22.py`); the session's GPU identities exercise the device fold in any case.

## 29. The package (MEASURED)

- `C:\strehl-scratch\impl\integration\c22\package\`, from `package22.ps1` at `532011974`; exit 0; "Compiling
  strehl-cli", "strehl-gpu", "strehl-ui" seen.
- Build **`desktop-bf597180bd4abfbb`**: `Strehl.exe`
  `851eb9245b49d70fe4e75ae42cc02a33e291975fa76aa2af2110f367b501f3f2`; `strehl-cli.exe`
  `ecbf3615c3f02798bd05107f825ca496a978a317d818c04d3de42b4bc9ab08a1`. Receipt 9 of 9, no mismatch;
  `strehl-cli --version` prints the build; the source snapshot equals the head's `crates` (`git diff --no-index`,
  exit 0); 139 MB with its source.
- **Rule 56** (`r56_22.py`; candidate 22's desktop against candidate 21's, both scratch copies; fresh scratch copies
  of the owner's three files): candidate 22 re-saved the library copy once (its `selected` cleared), then candidate
  21 and candidate 22 read it with nothing changed; the presets the same 850 characters; the Library screenshots
  equal pixel for pixel; the 38 run folders unchanged. No saved type, field or format changed in the diff.
- **Smoke checks**, scratch settings throughout:
  - five Capture fixtures drawn offscreen by candidate 21 and candidate 22: **equal pixel for pixel** (`plan`,
    `flight`, `glance`, `plan+calibrating-progress`, `plan+survey`);
  - the remembered-width calibration pass on the stand-in (section 10): 37 RAWs 29 apart, 118 units, step 16, f/8
    left, as candidate 21's.

## 30. The session, made ready (not run)

One command, only under the root's quiet flag and on its word:
`bash C:\strehl-scratch\impl\integration\c22\scripts\run-night22.sh`. It refuses without the flag (exercised: exit
3). `night22.py` is candidate 21's unit runner (section 26) with candidate 22's units. Its watchdog was exercised
with a unit that has a grandchild: both killed at once, nothing left.

| Unit, in order | What | Expected master |
| --- | --- | --- |
| `c22-dfly-unset`, `c22-gw-unset`, `c22-gs-unset`, `c22-ladder-unset` | GPU, the round's limits, alignment pinned to qf-restack's maps; candidate 22, setting unset | `75458842`, `20206763`, `af2f8af5`, `6816d8d2`: candidate 21's |
| `c22-ggs-unset`, `c22-ggs-off` | the same, the 12-05 green-gold scarab | `704a43aa` (auto takes the lift path), `3e15e96f` |
| `desk-restack` | a scratch desktop of candidate 22 re-stacks the 12-05 scarab through the control interface (`desk22.py`) | `704a43aa` |
| `smooth-capture`, `smooth-develop` | the desktop, candidate 21 against 22 | no regression |
| `pinned-cold`, `pinned-warm` | rule 51, the 12-05 scarab, GPU, product limits, candidate 21 against 22, unset in both | A `3e15e96f`, B `704a43aa` |
| `c22-ggs-unset-cpu` (twice), `c22-ggs-off-cpu` | the four-shot CPU fold, lean limits | `79f7d1b2`, `91beeb31` |
| `typical-cold`, `typical-warm` | rule 51, night 11 product, GPU, product limits, candidate 21 against 22, unset; last, under the 5 GB line | both arms `cc01f466` |

- Every master is checked at once against the full SHA-256 in the records; a differing hash stops the runner
  (exit 5).
- The typical stack's identity is proved through its timing cells' masters, both arms (the root's answer of
  2026-12-20): its renders take available memory to about 8 GB, so it cannot run as a 10 GB identity unit.
- `desk-restack` runs under the 5 GB line (the root's answer of 2026-12-20; `run-night22.sh` sets
  `DESK_LINE_GB=5`): a desktop re-stack runs at the product's limits, and qf-restack's re-stacks went down to 9.4 GB.
- After a complete session: the install (`install22.py`), on the owner's standing word, only with no Strehl desktop
  open and the owner away.

## 31. The second cut: the per-frame threshold is one photosite (the review's ruling, 2026-12-20)

- **Merge `5bbe6e093`** of `impl/qf-pinned-auto` `7bf9dd1db`: the lane's code change `61de4d866` (a fused frame
  takes the lift path when its companion holds one or more photosites at its pin; the Checks sentence keeps its own
  256), its record `2aab7dfa4`, and the default commit last again. A clean merge. Code changed since the first cut:
  `highlight-fusion.rs` and the declaration in `scripts/check-defaults.py`.
- **The package** (MEASURED; `package22b.ps1`, `C:\strehl-scratch\impl\integration\c22b\package\`; exit 0):
  build **`desktop-524da95a7efa3939`**; `Strehl.exe`
  `79af90e00f27bec3c842e1a0fef31b1c975d1f1217a5a56a47c7c86fa9c34593`; `strehl-cli.exe`
  `e7049bc23f28778958391f7c37179673f7b90bb9f51cc0dbf15e436c0103fae4`. Receipt 9 of 9, no mismatch; the source
  snapshot equals the merge's `crates`. The first cut (`desktop-bf597180bd4abfbb`) is deleted and is not to be
  installed.
- **Checks** (MEASURED; `checks22.sh` at `5bbe6e093`): the command-line engine tests 705 passed, the same 13
  failing names, unset, `off` and `lift` alike (the freeze test 5 of 5); `strehl-gpu` 0; desktop 2,043 and
  2,049 passed; clippy and fmt the base's counts; check-defaults the same but the declaration (one photosite). The
  device tests (section 28's, run under the lock at 01:40 on the root's word) do not depend on the change.
- **Rule 56** (`r56_22.py`, the second cut against candidate 21): the same result as the first cut's (section 29).
- **Smoke:** the five Capture fixtures equal candidate 21's pixel for pixel; the remembered-width pass 37 RAWs 29
  apart, 118 units, step 16, f/8.
- **The session's change** (the root's word): the 12-06 ladder now lifts 8 planes, and its master must still be
  `6816d8d2`. `night22.py` reads the count from the render's highlights line and stops (exit 5) if it is not 8.

## 32. The session: complete (2026-12-20, 02:25 to 03:45), and the install

**The runner** (`night22.py`, section 30, on the second cut `desktop-524da95a7efa3939`) under the root's quiet
flag, the owner away throughout (idle 3,666 s at the start, 8,424 s at the end; wow 0). No unit was cut and none
was held. The clock limit was moved from 03:00 to the root's 07:00 before the start.

**One fault of the lane, fixed during the run:** at 02:30 the runner stopped at the ladder's lift check. The check
read the first of the render's two "lift path" lines (the first pass, 0 of 17 planes); the main pass's line, the
count the root states, reads 8 of 135. The master was already equal. I changed the check to read the last line,
corrected the four done units' counts (the first read kept beside it in their `DONE.json`), logged it, and
restarted the runner at 02:31; it resumed at the next unit.

### Identities (MEASURED; all hold)

| Unit | Fold, limits | Master | Lift path (main pass) | Lowest available |
| --- | --- | --- | --- | --- |
| `c22-dfly-unset` | GPU, the round's | `75458842...` equal to candidate 21 | 0 of 151 | 35.2 GB |
| `c22-gw-unset` | GPU | `20206763...` equal | no fused planes | 39.8 GB |
| `c22-gs-unset` | GPU | `af2f8af5...` equal | 0 of 182 | 35.5 GB |
| `c22-ladder-unset` (12-06) | GPU | `6816d8d2...` equal | **8 of 135** | 35.6 GB |
| `c22-ggs-unset` (12-05, auto) | GPU | `704a43aa...` = candidate 21's lift | 135 of 135 | 36.9 GB |
| `c22-ggs-off` (12-05, `off`) | GPU | `3e15e96f...` = candidate 21's off | (off) | 36.4 GB |
| `desk-restack` | a scratch desktop of candidate 22, `start_stack` at its defaults, the 5 GB line | **`704a43aa...` equal** | 135 of 135 | 26.8 GB (peak private 40.9 GB, 48 s) |
| `c22-ggs-unset-cpu`, `-cpu-2` | CPU, lean | `79f7d1b2...` twice, equal to the GPU lean lift reference | 135 of 135 | 27.0, 26.7 GB |
| `c22-ggs-off-cpu` | CPU, lean | `91beeb31...` equal | (off) | 26.7 GB |

- **The proof missing for candidate 21:** a render started from the desktop itself takes the lift path. The
  engine's log says "Inherited STREHL_* overrides removed" and "the lift path on 135 of 135 fused planes", with
  alignment from the pinned sidecar (135 placed). The capture's listing was unchanged in every unit.
- **CPU fold walls** (lean limits): auto 980 and 973 s, off 976 s; main fold trace 864.6 and 857.4 s against
  859.2 s. No cost resolvable at this n (candidate 21's night: 967 to 990 s).

### Rule 51 timings (MEASURED; `timing22.py`, `summarise20.py`; GPU fold, product limits, alignment solved as the desktop; A = candidate 21, B = candidate 22, the setting unset in both; medians, range in brackets; warm-ups left out)

| Cell | A wall | B wall | Main fold trace A / B | Lowest available | Masters |
| --- | --- | --- | --- | --- | --- |
| typical (night 11 product), first render, n = 2 | 45.8 s (44.8..46.8) | 45.5 s (45.3..45.8) | 22.2..23.4 / 22.8..23.0 s | 22.9 / 23.6 GB | `cc01f466` both |
| typical, later render, n = 3 | 18.8 s (18.4..19.0) | 19.4 s (19.3..19.8) | 12.6 / 12.9 s | 26.8 / 26.6 GB | `cc01f466` both |
| typical, later render, repeated, n = 3 | 18.8 s (18.6..19.4) | 18.9 s (18.8..19.4) | 12.8 / 12.8 s | 26.3 / 26.7 GB | `cc01f466` both |
| pinned (12-05 scarab), first render, n = 2 | 55.5 s (52.9..58.0) | 57.2 s (56.7..57.7) | 25.4 / 26.6 s | 27.1 / 26.2 GB | `3e15e96f` / `704a43aa` |
| pinned, later render, n = 3 | 16.1 s (15.6..16.1) | 16.9 s (16.6..16.9) | 9.0 / 9.9 s | 32.2 / 31.9 GB | `3e15e96f` / `704a43aa` |

- **Typical stack:** auto takes the off path on all of its 62 fused planes (0 lifted), and its only extra work is
  the count. The first warm cell showed B 0.6 s slower with ranges apart; I ran the warm cell once more at once
  (`typical-warm-2`, the same conditions): 18.8 against 18.9 s, overlapping. Equal within the noise (MEASURED);
  the first-render cell is equal too.
- **The 12-05 scarab:** candidate 22 pays the lift, +0.8 s later render (+5 %) and +0.9 s on the main fold, as
  candidate 21's `lift` did (16.4 against 18.7 s then, which the owner accepted).
- Other processes' CPU 127 to 262 % of a core; no page-file growth in any unit.

### Smoothness (MEASURED; `smooth22.py`, B = candidate 21's desktop, N = candidate 22's; p99 in ms, medians over 5 runs; `smoothsum22.py`)

| Cell | B | N | Pairs passing |
| --- | --- | --- | --- |
| Capture: scrub latency / zoom frame / pan latency / scrub frame | 19.50 / 1.86 / 17.88 / 3.65 | 19.51 / 1.90 / 18.00 / 3.69 | **5 of 5**; A/A 2 of 2 |
| Capture memory, peak working set / private (MB) | 811.8 / 1,274.6 | 808.6 / 1,214.8 | equal |
| Develop: the same | 17.75 / 2.61 / 17.45 / 1.13 | 17.48 / 2.24 / 17.37 / 1.14 | 4 of 5; A/A 2 of 2 |
| Develop memory | 1,801.7 / 2,400.0 | 1,801.4 / 2,373.6 | equal |

The one failing pair (develop, 04-B against 05-N) failed on one p99: zoom frame time 1.61 against 3.49 ms (limit
2.77); B's 1.61 is the lowest of its five runs and N's median is lower than B's. No drawing code changed. No
regression shown (ARGUED).

### Lowest available memory in the session

22.2 GB (`typical-warm`); never near any line. The desktop re-stack under its 5 GB line kept 26.8 GB.

### The install (MEASURED; `install22.py`, on the owner's standing word passed on by the root)

- **As found, 03:49:41:** idle 8,707 s, wow 0; no Strehl desktop window open; one receiver, from the install
  folder; the install folder equal to candidate 21's receipt, 9 of 9.
- **Roll-back copy:** `%LOCALAPPDATA%\Programs\Strehl-backup-20261220-c21-desktop-b03534778d92b0f1`, checked 9 of 9
  against candidate 21's receipt.
- **Receiver stopped at 03:49:43**, the package copied, **started again at 03:49:44** with its own command line and
  working folder (taken from the process table, not written anywhere).
- **As left, 03:49:45:** the install folder equal to `c22b`'s receipt, 9 of 9; `strehl-cli --version` prints
  `desktop-524da95a7efa3939`; the receiver runs from the install folder with the same command line, listening on
  the same port as before; no other Strehl process.
- **Roll-back to candidate 21:** stop the receiver, copy the backup folder over the install folder, start the
  receiver. Candidate 21 reads everything candidate 22 writes (rule 56, sections 29 and 31).

Records: `integration/c22/results/session/` (per unit `DONE.json`, the timing cells' `summary.json` and
`timing.jsonl`, the renders' `stack.json`, the desktop re-stack's `result.json`, the smoothness comparisons;
`night22.log`, `timing-tables.txt`, `smoothness.txt`, `cpu-fold-walls.txt`).

# Candidate 23 (2026-12-20 and 21): candidate 22 plus lanes qf-smallfixes and qf-clidevelop

Branch `impl/qf-c23`, made from main of 2026-12-20 (`a6fb311d9`). Built, checked, merged to main as `6bd8cc821`
and installed on the PC on 2026-12-21 at 15:51 (section 41).
**The picture does not change:** every reference master comes out equal.

## 33. What was taken

By cherry-pick, in lane order: `qf-clidevelop` (6 commits, the disc switch and its revert both kept) and
`qf-smallfixes` (10); the `qf-smallfixes` review by path; and three commits of this lane:

- `313d68278`: a panic in the fold also ends the highlight pass (the review's change to Q45). Its test, run alone
  three times each way (MEASURED): without the line it fails every time (5.3 s), with it it passes (0.30 s).
- `cf50f5039`: the 14 undeclared switches declared in `scripts/check-defaults.py`.
- this record.

The milestone ledger keeps main's rows; only the status cells of the two lanes' rows changed.

## 34. The package, and which build each check ran on

`desktop-86ea3d4578ae6eba`, built from `cf50f5039`. `Strehl.exe` `0594b762...`, `strehl-cli.exe` `54092a1e...`.
A first build (`desktop-ccd0f0bc73a95a6b`) had two source files with other line endings; it is superseded.

- **First build against the candidate** (MEASURED; `identity23.py`, `results/identity-first-vs-new.txt`): 117 bytes
  differ in `Strehl.exe` and 92 in `strehl-cli.exe`. Every one is the build id (its text, and its last eight
  characters where the compiler placed them inside instructions), the link time or the linker's debug GUID.
- **The candidate against a fresh build of the same commit on 12-21** (MEASURED; `results/identity-new-vs-fresh.txt`):
  28 bytes in each program, all link time or GUID. Every file inside the source archive is equal.

| Check | Ran on |
| --- | --- |
| All timings; the 11 masters of 12-20; the first Q53 pass | the first build |
| Relief smoothness; rule 56; Relief steps; the Q53 repeat; three GPU masters and the green scarab's CPU master of 12-21; Q58 | the candidate |
| Tests, clippy, fmt | the tree of `cf50f5039` |

## 35. Tests, clippy and fmt against main of 2026-12-20 (MEASURED; `checks23.sh`, `tests-lock23b.sh`)

| Crate | Tests, candidate | Tests, main | clippy | fmt |
| --- | --- | --- | --- | --- |
| strehl-cli | 719 passed, 14 failed | 704 passed, 14 failed | exit 101 both; the same 35 findings | 327 places both |
| strehl-core | 1,120 | 1,120 | exit 101 both; 26 and 44 errors both | 81 places both |
| strehl-ui | 2,046 | 2,043 | exit 0 | clean |
| strehl-edit | 256 | 255 | exit 0 | clean |
| strehl-raw-codec | 30 | 29 | exit 0 | clean |
| strehl-raw / plugin / gpu / capture | 57 / 36 / 9 / 309 | the same | not compared | 4 places both / clean / clean / clean |

- The 14 failures are m194 research tests on both sides, 13 of them the same. One differs each way
  (`independent_actual_writer_layout_and_power` failed on the candidate only,
  `independent_candidate_layout_and_source_power` on main only). Run alone, each passes 3 of 3 on both sides
  (`m194-23.sh`), so they depend on what runs beside them. The cause was not found.
- The strehl-cli tests ran without its examples: `build-demosaic-truth` does not compile, on main either.

## 36. Reference masters (MEASURED; `run23.py`, `results/renders.json`; all switches unset, round's limits)

| Picture | Master | GPU fold | CPU fold |
| --- | --- | --- | --- |
| close-up | `cc01f466` | equal | equal |
| 12-06 ladder | `6816d8d2` | equal | equal |
| green-gold scarab | `704a43aa` | equal | equal |
| dragonfly | `75458842` | equal | equal |
| glitter weevil | `20206763` | equal | equal |
| green scarab | `af2f8af5` | equal | equal |

The close-up, the ladder and the green-gold scarab were rendered again on the candidate itself (GPU): equal. Two CPU
renders were stopped by the 10 GB memory line and run again. The green scarab's CPU render was cut off three more
times, once by a machine stop; its full run is of 12-21 (1,216 s, lowest available memory 13.1 GB).

## 37. Rule 51 timings against candidate 22 (MEASURED; `results/timings.txt`; one run per cell, fresh cache, fold trace on)

| Cell | Wall, 22 / 23 | Main fold, 22 / 23 | Peak private memory | Host CPU |
| --- | --- | --- | --- | --- |
| close-up, GPU | 70.0 / 66.6 s | 35.02 / 34.15 s | 34.6 / 32.8 GB | 59 / 58 % |
| ladder, GPU | 68.0 / 69.0 s | 48.69 / 48.84 s | 32.1 / 32.2 GB | 42 / 43 % |
| close-up, CPU | 495.5 / 493.2 s | 421.84 / 421.53 s | 32.5 / 32.4 GB | 16 / 16 % |
| ladder, CPU | 1,014.3 / 1,007.6 s | 887.02 / 883.31 s | 32.0 / 32.1 GB | 24 / 13 % |

No cost is seen, but with one run per cell a difference of a few seconds could not be told from noise. Q63 shows in
the count of lifted planes: 12 of 135 on the ladder, 8 with candidate 22; its master is the same.

## 38. The desktop

- **Q53** (MEASURED; `desk23.py`, `results/q53.json`): the command line's Web and HDR exports of the green-gold scarab
  are byte-equal to the candidate desktop's (1,963,193 and 23,211,161 bytes).
- **Q58** (MEASURED): the test hook's text is in neither release program, and is in the test program.
- **Q65, zoom, pan and scrub with Relief held at 1.0** (MEASURED; `smooth23.py`, `results/relief-smoothness.txt`):
  both pairs pass. The widest figure is the scrub's p99 latency: 45.4 to 50.7 ms in one pair (limit 50.9), 51.7 to
  43.3 ms in the other, so it moves as much between runs as between builds.
- **Q65, Relief in 51 steps, 0 to 1.25 and back** (MEASURED; `slider23.py`, `results/relief-steps.json`): every picture
  is equal between the builds and the same on the way back. Median time to a settled picture 2.68 s with candidate
  22, 2.78 and 2.49 s with 23. The fourth arm was stopped, so this is not a balanced order. The control interface has
  no slider gesture: `set_relief` takes the slider's path in the program, but **frame times while a pointer drags the
  slider in a window are not shown**.
- **Q62** (MEASURED in Python only, on a copy of the catalogue): at most 117 comparisons and one file check per
  re-stack click, median 0.008 ms, at most 1.1 ms. **Not shown:** the time inside the program, and a click when the
  photograph's drive has to wake or answers slowly.

## 39. Rule 56: the render record between candidates 22 and 23 (MEASURED; real desktops with a window)

The only new saved fields are Q60's two (`restore_from`, `restore_fit`) in `depth-signatures.json`. The Library writes
that file when it paints a subject's card, so `--route library` is enough. The runs carried candidate 23's own logs.

- 23 writes the two fields. 22 reads that file, keeps the entry and adds its own. 23 reads 22's file and keeps
  both entries exactly (`r56c.py`, `results/r56-part2.json`).
- **The check can fail:** with another format number in the file, 22 refuses it and the entry is gone.
- Relief set by one build was found by the next, both ways, and the recipe was equal in all three sessions. The 13
  Checks were equal but for the restoration row, where 23 adds the reason (`r56b.py`, `results/r56-part1.json`).
- `r56b.py` could not show the file being kept: a card painted in the first frame is replayed whatever the file
  holds. Candidate 22 does the same with its own file, and that code is unchanged.

## 40. Open points

- **Rolling back from 23 to 22 loses two notes, not a picture.** When 22 rewrites `depth-signatures.json` it drops
  which stored lens fit each picture was restored with. Nothing needs saving first: the picture's own `render.log`
  keeps the line, and 23 reads it again when it replays that log. An entry 23 does not replay stays without them.
- **`check-defaults.py` still exits 1, on main too.** It objects that `STREHL_RESTORE` is declared a quality switch,
  is off when unset, and sits on the pyramid backend, which is the default: "dark", in its words. Main's crates
  with the 14 declarations fail the same way; before them, the undeclared switches hid it. In the engine the switch is
  the gain cap of the older per-band restoration (`restore.rs`); unset, that stage does not run. It is not the lens
  restoration, `STREHL_OPTICAL_RESTORE`, which is on by default for four-shot stacks. The row's own note says not to
  flip it to clear the check. Whether to retire the stage or file it as a control is a decision; no code was changed.
- Not checked: a planted fold panic in a real render (Q45 is shown by its test only).

The points above and in sections 35 and 38 are hunt log entries Q72 to Q75.

## 41. Merged and installed (2026-12-21)

- **Merged to main as `6bd8cc821`.** Its crates equal those of the package's build commit `cf50f5039` (VERIFIED: the
  diff of `crates`, `scripts`, `third-party` and the two Cargo files is empty). Identity `desktop-86ea3d4578ae6eba`.
- **Installed on the PC at 15:51** (MEASURED; `install23.py`, on the owner's standing word; log in
  `results/install.json`). Before: the install folder equal to candidate 22's receipt and the package to its own,
  9 of 9 files each; one receiver, no Strehl desktop open, no transfer.
  - The receiver was off for about 7 seconds (stopped 15:51:45, back by 15:51:52), on the same port and with the
    same command line.
  - After: `%LOCALAPPDATA%\Programs\Strehl` equal to candidate 23's receipt, 9 of 9; `strehl-cli --version` prints
    `desktop-86ea3d4578ae6eba`. The root checked the files again with its own script (the root's account).
- **Roll-back copies kept:** candidate 22 as `Strehl-backup-20261221-c22-desktop-524da95a7efa3939` (9 of 9 against its
  receipt) and candidate 21's of section 32, both beside the install. What a roll-back loses is in section 40.
- **The Pi is unchanged:** its host still runs candidate 16's programs.
- **Not exercised after the install:** the installed desktop was not opened, and no transfer went through the new
  receiver.

# Candidate 24 (2026-12-22): candidate 23 plus lanes qf-specks, qf-hotsites and qf-lightwarn

Branch `impl/qf-c24`, made from main of 2026-12-22 (`24641cb80`). All three lanes are off when their switches are
unset. Not part of it: `STREHL_HIGHLIGHT_VARIANCE` and `STREHL_PYRAMID_COARSE_LIMIT`.
**Installed on the PC on 2026-12-22** (section 51). What is owed before either switch is a default: section 52.

## 42. What was taken, and what was added

| Commit | What |
| --- | --- |
| `50ae2accc` | specks, `STREHL_SITE_HITS=reject`: the lane's `cef8a211c` against `5c2d1c9d2`, unchanged |
| `06280614c` | hot sites, `STREHL_HOT_SITES=stack`: `970a6e4e9` against `7707a158f`, unchanged |
| `4e30f2617` | the light warning: `a1475015a` against `343247a60`, unchanged |
| `7351f6aaa` | a test: hot sites are repaired before the speck test reads the samples |
| `0f474f2cd` | the speck switch named in the keys of two kept measurements |
| `0ef198b79` | stage 2b: harder keys and two unkept files under a trial switch (section 45), reviewed fit |

- One file conflicted: the module list of `strehl-core/src/lib.rs`. Both lanes' lines are kept.
- **Order test** (MEASURED): it passes as written. With the two repairs swapped it fails (a sample is left between
  202 DN too low and 1,001 DN too high). It proves the order of two core functions, not of the program (that is section 45, e).
- **Compile check** (MEASURED; `cargo check --locked`, core, raw, cli and ui, with `--lib --bins` and with
  `--tests`): exit 0. `cargo fmt --check` counts the same places as main: 81, 4, 327 and 0.
- `check-defaults.py` exits 1, as on main (section 40). The only new rows are the two switches.
- **Examples, listed and not mended:** `lightwarn-read` does not compile (4 errors; its `read-light.rs` is stale, and
  the same on main). `build-demosaic-truth` does not compile on main either. `build-gatefloor` was not checked.

## 43. The two kept measurements that did not name the speck switch

Both are written after the speck repair, and their keys did not say whether it had run: the member-1 plan
(`member-plans/`) and the placement fields of rebuilt groups (`groups/*.fields.jsonl`). A render without the switch
could read what a render with it had measured, and the other way round. `0f474f2cd` adds the switch and its limits to
both keys. With the switch unset the keys are the same bytes as before.

- **Tests** (MEASURED): without the change both new tests fail, with it both pass.
- **Finished pictures do not show the defect on pass 1 of the jewel beetle** (MEASURED; `defect-before.txt`, the lane's
  program `cef8a211c`, before the mend). The tests carry the proof.

| Render, two to a cache | Specks | Master | Expected |
| --- | --- | --- | --- |
| cache 1, first | on | `904da938c2817263` | `904da938c2817263` |
| cache 1, second | unset | `d8cc0d6c4dcadf16` | `d8cc0d6c4dcadf16` |
| cache 2, first | unset | `d8cc0d6c4dcadf16` | `d8cc0d6c4dcadf16` |
| cache 2, second | on | `904da938c2817263` | `904da938c2817263` |

- **Why it stays hidden there** (VERIFIED in the kept files):
  - The fields were reused. One plane's record is kept (103), no speck is repaired in that plane, and the two
    caches' files are byte equal.
  - The plan was not reused. Its key holds this render's colour refinement. Specks move that by less than one
    part in 10,000, so the two keys differed by luck. Where the refinement
    comes out equal, or there is none, they would not.
- **An independent read** of both commits is the addendum of 2026-12-22 to `reviews/qf-specks.md` (`1eb44faaa`, on the
  review's branch). Its verdict: fit for candidate 24 with the switch off by default; the defect is real for both stores
  on the default four-shot path; unset keys unchanged; both directions safe. What it still asked for is built in section 45.
- **What the group journal's own key holds** (VERIFIED by reading): hand-kept version numbers, the four archives'
  SHA-256 and the noise model's hash; neither the program's hash nor the `STREHL_*` settings. The windows record,
  the member-1 plan and the kept refinement do hold the program's hash.
- **Known point, left as it is: `optical-cutoffs.json`.** It is a calibration store that never feeds the capture that
  made it, and it does not say that a switch was on. The reader found a second file, `optical-restore-choices.json`: a
  short stack copies another capture's stored cutoff into it and uses it in every later render. Since 2b a render with
  either switch on writes neither. **The rule stays: every test render uses a scratch `STREHL_CACHE_DIR`.**

## 44. Check renders (MEASURED; `lane24.py`, `stage2-gpu.txt`, `results/ledger.txt`)

Program: a release build of `0f474f2cd` (`strehl.exe` `2022f8d9...`), GPU fold, the desktop's settings, the round's memory
limits, alignment solved in the run but for the two D: stacks, which had their maps given. One render at a time. Every
input was unchanged afterwards. The lowest available memory was 25.0 GB, over these and the four renders of section 43.

| Check | Render | Switches | Cache | Master | Expected |
| --- | --- | --- | --- | --- | --- |
| a | jewel beetle, pass 1 | unset | u1, empty | `d8cc0d6c4dcadf16` | equal |
| a | jewel beetle, pass 2 | unset | empty | `66d7ee0917e0b69e` | equal |
| a | green-gold scarab | unset | empty | `704a43aa6ca53337` | equal |
| a | dragonfly | unset | empty | `754588422a1482eb` | equal |
| b | pass 2, first and second | hot sites | h2 | `b3b9a48303f172d9` twice | equal |
| c | pass 1, first and second | specks | s1 | `904da938c2817263` twice | equal |
| i | pass 1 | unset, after specks | s1 | `d8cc0d6c4dcadf16` | equal |
| j | pass 1 | specks, after unset | u1 | `904da938c2817263` | equal |
| d | pass 2, first and second | both | b2 | `295402f0af107697` twice | none yet |
| e | pass 2 | unset, after both | b2 | `66d7ee0917e0b69e` | equal |
| for d | pass 2 | specks | empty | `eb2a8066e3ad527e` | none yet |
| f | pass 2 | `STREHL_HOT_SITES=stak` | empty | stops, exit 1, at once | stops |
| f | pass 2 | `STREHL_SITE_HITS=rejct` | empty | stops, exit 1, after about 11 s | stops |

- The references are the two reviews' values and candidate 23's (section 36).
- The messages of f are plain: `STREHL_HOT_SITES="stak" is not off or stack` and `STREHL_SITE_HITS="rejct" is not off or
  reject`. The speck switch is read only after the alignment, in the colour preview.
- **Checks i and j could not have failed on this pair before the mend either** (section 43). What they add is that the
  program now keeps two placement-field records for plane 103, one for each setting, where it kept one.
- With specks on, a frame that is needed again for a few rows is decoded whole (VERIFIED by reading,
  `RawPyramidSource::decode_rows`). That is a cost to measure in the timings.

**Check d, both switches together** (MEASURED on pass 2; `compare24.py`, `near24.py`, `results/compare-d.json`):

| Pixels of 60.2 million that differ by more than | 0.000001 | 0.0001 | 0.001 | 0.01 of white | Largest |
| --- | --- | --- | --- | --- | --- |
| both against hot sites alone | 766,699 | 15,040 | 1,459 | 157 | 0.120 |
| specks alone against unset | 763,168 | 15,224 | 1,470 | 156 | 0.120 |
| both against specks alone | 21,701,948 | 496,739 | 24,262 | 683 | 0.050 |
| hot sites alone against unset | 21,715,030 | 496,911 | 24,261 | 683 | 0.050 |

- Each repair does nearly the same with the other on. The ten largest changes of each are at the same places.
- **The same 125 specks are repaired with hot sites off and on**, with the same value before the repair. None is on one
  of the 3,782 mapped hot sites; the nearest is 4 photosites away. So this
  picture has no case for the value test of 2b (e); a test with planted strikes has (section 45).
- With hot sites on, the speck scan has 1,796 fewer candidates (647,089 against 648,885). It therefore reads samples
  whose hot sites are already out (ARGUED: the count is the same in repeated renders with equal settings).
- The ten largest changes from hot sites all lie on the paths where the alignment draws a mapped site. The change on
  those paths is 2.9 times that on the same paths moved aside (0.000333 against 0.000116 of white, rms).
- **Crops** (`results/crops`, 200 px, unresampled; left to right unset, hot sites, specks, both): the dotted trail goes
  with hot sites, the ringed dot goes with specks, and both go with both. One crop holds a trail and a dot together.
  No new mark was seen in the three.

## 45. Stage 2b, harder keys, on-path only (`0ef198b79`)

**Independently read: fit for the package as it is, with both switches off by default** (the addendum "Stage 2b" to
`reviews/qf-specks.md`, `2dd8daa42`, on the review's branch). With both unset no key, file or picture can move. What the
reader wants before a default is in section 52.

Asked for by the reader of section 43 and by the root. Every point acts **only when a switch is on**. With both unset
the kept keys are the same text as before: the added part is empty (tests; the plain key of the fields is checked).

| Point | What was built | Its test, without the point / with it |
| --- | --- | --- |
| (a) | The speck part of a kept key also names the running program's hash and the noise model's hash. The hot-site part names the program's hash too, also in the highlight plan journal. With no program hash, or no noise model for the speck part, nothing is kept | 2 tests: failed / ok |
| (b) | Samples that the exact assembly hands back were not tested for specks: their placement fields keep the plain key | failed / ok |
| (c) | With the speck switch on, the member-1 plan's key names the assembly and every file of each group; nothing is kept when one is not known | failed / ok |
| (d) | With either switch on, neither `optical-cutoffs.json` nor `optical-restore-choices.json` is written. The log says `not stored (skipped: a trial render with STREHL_SITE_HITS on, whose cutoff no other render may take)`, or `not recorded` | failed / ok |
| (e) | A test of the program's order (below) | cannot be taken out / ok |
| (f) | `<output>.four-shot-groups.json` gets `"site_hits": "reject"` and `"hot_sites": "stack"`, each only when that switch is on. It is the setting; whether a map was found is in the log | failed / ok |

- **Tests** (MEASURED; `tests2b.sh`, `cargo test --locked -p strehl-cli --lib` with the names of the new and touched
  tests, 34 in all): 34 passed. With points (a), (b), (c), (d) and (f) taken out by hand, their six tests
  failed and 28 passed. The whole suite was not run.
- **(e), the program's order** (MEASURED; `merge_cmd/repair-order-tests.rs`): four small synthetic archives go through
  `RawPyramidSource` with a map in force and the speck test on. Member 1 holds a strike on the mapped site and one
  beside it.
  - On the site the file holds 3,799 and the speck test sees 3,425, which is the decoded sample: the file's less 374
    DN. That is the most the map may take from a sample so far over its site (1.15 of the excess and three sigma).
  - Beside the site the test sees the file's 3,522. Both strikes end within 20 DN of the scene.
  - The same files with no map: the test sees 3,799. So the check can fail.
- `cargo fmt --check`: 327 places in `strehl-cli`, as on main. `clippy` was not run.
- **Not changed:** a render with a switch on still reads both cutoff files. The highlight plan journal names the speck
  switch through its list of settings, but the program by its build text, not its hash.

**The renders of Stage 2 again on this build** (MEASURED; `stage2b-gpu.txt`, `results/ledger.txt`):

| Check | Render | Switches | Master | Against Stage 2 |
| --- | --- | --- | --- | --- |
| c | pass 1, first and second | specks | `904da938c2817263` twice | equal |
| i | pass 1, after c on its cache | unset | `d8cc0d6c4dcadf16` | equal |
| d | pass 2, first and second | both | `295402f0af107697` twice | equal |
| b | pass 2, first and second | hot sites | `b3b9a48303f172d9` twice | equal |
| a | pass 1 | unset | `d8cc0d6c4dcadf16` | equal |
| j | pass 1, after a on its cache | specks | `904da938c2817263` | equal |
| e | pass 2, after d on its cache | unset | `66d7ee0917e0b69e` | equal |

- Program: a release build of `0ef198b79` (`strehl.exe` `b6617acf...`). Inputs unchanged; lowest available memory 24.2 GB.
- **Unset, the kept files' keys did not move** (VERIFIED in the caches): the noise part of the group records and the
  fields is `9efa024e33...` before and after. With a map in force it moved, as meant (`8ce7c358...` to `fb56d6d5...`),
  and the speck part now ends in the noise model's hash and the program's.
- The three unset renders' `four-shot-groups.json` files are byte equal to Stage 2's. In those of b, d and j the
  first difference is at the new fields, and each names the switches that were on.
- The second renders of b, c and d took the member-1 plan from the first (the log says so), so the new keys are found
  again by the same program.
- **Point (d) was not reached in these renders:** the lens fits of both passes fail their screen, so they are not
  stored with the switches unset either. Its proof is the unit test.

**Seen by the reader, not this candidate's:** with `exact`, or with `measured` for groups that pass, the member-1
plan is measured on the rebuilt frame under a key that does not name the assembly, with specks unset too. Both
settings are off by default.

## 46. Stage 4, timings (rule 51; MEASURED; `time24.py`, `timing-1.txt` to `timing-3.txt`, `results/timings.txt`)

Run on 2026-12-22 from 18:29 to 19:16 on the root's word, under its quiet flag. 33 device-fold renders, one `strehl
follow` and 4 CPU-fold renders, one at a time, with nothing else of the round running and no input at the PC.

- **Program:** the build of `0ef198b79` for every arm (`strehl.exe` `b6617acf...`). For the cost of off, candidate 23's
  package (`strehl-cli.exe` `54092a1e...`).
- **Settings:** those of section 44 with `STREHL_FOLD_TRACE=1`. A first render starts on an empty cache of its own, the
  second uses the same cache.
- **Stacks:** the jewel beetle's pass 2 (107 planes; 648,885 speck candidates; 3,782 hot sites) and night 11's close-up
  (64 planes; 955,507; 6,225).
- **The right thing was timed:** every master with a known value is equal. "Against unset" is against the mean of all
  unset runs of that stack and pass.

| Device fold | Beetle, first | Beetle, second | Close-up, first | Close-up, second |
| --- | --- | --- | --- | --- |
| candidate 23 | 70.8 s | 28.2 s | 50.3 s | 18.9 s |
| unset | 73.6, 70.0, 71.5 s | 29.0, 28.3, 28.6 s | 51.8, 50.1, 49.4 s | 19.1, 19.0 s |
| hot sites | 75.5 s (+3.8, +5 %) | 28.2, 29.0 s (0.0) | 54.0 s (+3.6, +7 %) | 19.1 s (0.0) |
| specks | 91.3 s (+19.6, +27 %) | 29.4, 30.3 s (+1.2, +4 %) | 53.0 s (+2.6, +5 %) | 20.3 s (+1.2, +7 %) |
| both | 96.6 s (+24.9, +35 %) | 30.3, 30.3 s (+1.7, +6 %) | 57.3 s (+6.9, +14 %) | 20.4 s (+1.4, +8 %) |

- **The spread:** the three unset first renders lie within 3.6 s (beetle) and 2.5 s (close-up), the second renders
  within 0.7 and 0.1 s. With one run per arm, the first-render cost of hot sites is only just outside that.
- **Off costs nothing that shows.** Candidate 24 unset less candidate 23: +0.9, +0.4, 0.0 and +0.1 s (first and second
  render of the beetle, then of the close-up). There is one run of candidate 23 a cell, so on a first render a cost under
  about 1 s could not be seen.
- **Memory:** peak working set 12.2 to 16.3 GB, private 27.7 to 34.2 GB, with no order between the arms. Lowest free
  memory 33.3 GB. The fold's device memory is 5,121 MB, as before.
- **Load of other processes:** median 34 to 223 % of one core.

**Specks, first render: not in proportion to the work.** 18 of the beetle's 20 s are in one stage, "reference tiles": the
lens restoration gathers frames again over the rows of its in-focus tiles.

| Reference tiles | Frames | Unset | Specks | Decoding, unset | Decoding, specks |
| --- | --- | --- | --- | --- | --- |
| beetle | 51 | 7.3 s | 25.2 s | 7.3 thread-seconds | 43.1 thread-seconds |
| close-up | 6 | 3.1 s | 5.2 s | 0.5 thread-seconds | 4.8 thread-seconds |

The cause (VERIFIED by reading): with the switch on, `RawPyramidSource::decode_rows` decodes and tests the whole group,
where an unset render decodes only the rows it needs. Two mends are open: test only the rows needed there, or keep the
repairs already found in the fold and apply them. No code was changed. A second render skips the stage (0 frames).
The test itself is about 10 s of decoder-thread work spread over the threads, on either render; that part is in proportion.

**Hot sites after another render** (beetle, one run each):

| Render | Wall | Group measurements in the main pass, reused / made |
| --- | --- | --- |
| hot sites, after an unset render, cache kept | 64.2 s | 0 / 267 |
| `strehl follow` on the whole capture | 40.0 s | |
| unset, after `follow` | 63.1 s | 133 / 93 |
| hot sites, after `follow` | 71.6 s (+8.5, +13 %) | 0 / 267 |

- Turning the switch on over an old cache costs one full measurement of the groups: 64 s where an unset second render
  takes 29 s.
- After `follow`, the usual path of a new capture, the switch costs more than on an empty cache, because the checker
  measures before a map exists and the main pass cannot take those records. `qf-hotsites.md`, section 9, says how
  the records could be shared.

**CPU fold, close-up, second renders** (on copies of the device renders' caches; one run each):

| Arm | Wall | Master | Device fold's master |
| --- | --- | --- | --- |
| unset | 292.2 s | `cc01f466981193a7` | equal |
| both | 291.6 s | `6f61e53f76266555` | equal |
| specks | 291.4 s | `1143ce81ee43486a` | equal |
| hot sites | 283.4 s | `b4032149b7172445` | equal |

- No cost shows. Hot sites cannot make a render faster, so the 9 s are spread, and a smaller cost would not be seen.
- Each switch, and both together, give the device fold's exact picture on the CPU fold.
- Peak working set 30.9 GB, private 31.8 GB, lowest free memory 19.0 GB.
- **Not timed:** a first render on the CPU fold, a single-shot stack, `follow` followed by specks, and the desktop's
  smoothness.

One entry of the log is not a result: `typ-cpu-unset-second` of 18:51, 0.2 s, exit 15. It was stopped by hand to put the
runs of candidate 23 first, and run again.

## 47. Check h, the CPU fold: met on the close-up, not run on the green-gold scarab

- **What it was for is shown by the CPU-fold renders of section 46.** With the switches unset the CPU fold gives `cc01f466`
  on night 11's close-up. That is the device fold's value, and the value candidate 23's own program gave on that stack
  the same day (on the device fold). Each switch, and both together, give the device fold's exact picture.
- **The green-gold scarab was not finished.** A first try (18:21, before the timings, with other work on the PC) was
  stopped by the 10 GB memory watchdog at plane 25 of 135, with 7.7 GB free. A second (19:16) was stopped in its first
  minute on the root's word. Neither wrote a master. Its 135 planes on the CPU fold are at the edge of this PC's memory
  beside any other work, and a second stack would add little.

## 48. Tests, clippy and fmt against main (MEASURED; `chain24.sh`, `clippy24.sh`, `tests24.sh`, `stage2-tests.txt`)

Main is `24641cb80`, unpacked into a tree and a target folder of its own. The candidate is the tree of `7c0ec48d5`.

| Crate | Tests, candidate | Tests, main | clippy, both sides | fmt, both sides |
| --- | --- | --- | --- | --- |
| strehl-cli | 760 passed, 13 failed | 726 passed, 14 failed | the same 32 places | 327 places |
| strehl-core | 1,166 passed | not run | the same 44 places | 81 places |
| strehl-raw | 58 passed | not run | clean | 4 places |
| strehl-ui | 2,060 passed | 2,046 passed | clean | clean |
| strehl-gpu / edit / plugin / raw-codec | 9 / 256 / 36 / 30 passed | not run | not run | not run |
| strehl-capture | 308 passed, 1 failed | see below | not run | not run |

- **The candidate adds no failure and no finding.** The 13 failures of `strehl-cli` are main's: 2 gatefloor, 5 m194f and
  6 m194g research tests, which need private files.
- **Unsteady on main, for a later hygiene pass:**
  - `independent_candidate_layout_and_source_power` (`strehl-cli`, m194d) failed on main and passed on the candidate.
    Section 35 saw the same.
  - `hold::tests::a_stalled_holder_is_told_truly` (`strehl-capture`) failed in the candidate's suite. The candidate does
    not touch that crate. Run alone it failed 1 of 3 times on the candidate and 1 of 8 on main.
- The three lanes had brought one clippy finding, a very complex type in a test of the light warning. `7c0ec48d5` names
  the type; it is test code only.
- `strehl-cli` and `strehl-raw` ran without their examples (section 42).
- **The older clippy findings are left as they are** (`results/clippy-older.txt` lists the 76 places). Many are
  mechanical, but not all: the negated comparisons decide what happens to a sample that is not a number, one asks for a
  smaller enum in the merge, and others are research code that is not called. The rule for this pass was to leave all if any needs
  thought.

## 49. The package (MEASURED; `package-gpu.txt`, `results/ledger.txt`)

Built from the clean commit `7c0ec48d5` with `scripts/package-desktop.ps1`. **Identity `desktop-f39d9882a937b313`.**

| File | SHA-256 | Bytes |
| --- | --- | --- |
| `Strehl.exe` | `9fc02e2ab66bd0044ac96a2279e99c2ca6e5d35f2534bd8cd70bd1e91557ea49` | 69,387,776 |
| `strehl-cli.exe` | `e5fea0399c65025fd9d51fc73b31140f007ab4512b8af25ec7f4938dabf84c64` | 35,249,664 |
| `strehl-source.zip` | `99adf66d3266846f4fff3abacd55cff8a81a8e23425bb0ce0c5d705d72f5192f` | not noted |

- The package equals its own receipt, 9 of 9 files. Its 1,319 source files equal the worktree's. Against candidate 23's
  package only the candidate's own source files differ (14 new, 31 changed).
- The identity is a hash of the source files as they lie on the disk, so line endings count. Six files of the worktree
  had LF endings and were written again with CRLF, as a checkout on this PC gives them. Their content did not change.
- Q58: the test hook's text is in neither release program, and is in the test program.

**The package's own pictures.** The packaged `strehl-cli.exe`, device fold, a fresh cache each, settings of section 44:

| Stack | Switches | `master.tiff` | Equal to |
| --- | --- | --- | --- |
| Beetle, pass 2 | unset | `66d7ee0917e0b69e` | candidate 23 |
| Close-up | unset | `cc01f466981193a7` | candidate 23 |
| Beetle, pass 2 | both | `295402f0af107697` | section 46's builds |
| Beetle, pass 2 | hot sites | `b3b9a48303f172d9` | section 46's builds |
| Beetle, pass 1 | specks | `904da938c2817263` | the earlier build's |

All five are equal and no input changed.

## 50. The desktop (MEASURED; `desk24.py`, `shots24.py`, `results/q53.json`, `results/shots.json`)

Every run had a scratch library, cache, settings and `LOCALAPPDATA`. The owner was using the PC, so these are checks of
results, not timings.

- **Q53:** the command line's Web and HDR exports of the green-gold scarab are byte-equal to the candidate desktop's
  (1,963,193 and 23,211,161 bytes).
- **A stack through the desktop:** the close-up, imported and stacked by the candidate desktop without a window, gives
  `cc01f466981193a7`, the command line's master. All 14 Checks rows are there. The Light row reads "Not measured
  (four-shot gains only)" on this stack.
- **The light warning:** the drawn capture fixture shows the header "Light changed" and the sentence with the planes and
  the amounts (`results/crops/light-warning-done.png`). It is a fixture; no real capture has raised it in the desktop.
- **Rule 56** (`round24.py`, `results/round.json`): headless desktops that save on closing, on scratch catalogues. In the
  order 24, 23, 24 on a catalogue candidate 24 wrote, and 23, 24, 23 on one candidate 23 wrote, every step wrote the file
  again byte for byte the same.
  - The check can fail: with another format number candidate 24 refuses the file, says so and keeps it. That desktop
    then did not close by itself and was stopped by its process id. Whether candidate 23 does the same was not tried.
  - Not in these catalogues: the kept restoration notes of section 39.
  - The `r56` block of `results/shots.json` compared nothing (an offscreen picture saves no file) and is not a result.
- **Not run:** smoothness of zoom, pan and scrub, before and after; a real window.

## 51. Installed (2026-12-22; MEASURED; `install24.py`, `results/install.json`)

**Installed on the PC at 21:16**, on the owner's word, which covers stopping his capture receiver for it. Before: the
install folder equal to candidate 23's receipt and the package to its own, 9 of 9 each.

- The receiver was off for about 6 seconds (stopped 21:16:21, back by 21:16:27), on the same port, with the same command
  line and no window.
- After: the install folder equals candidate 24's receipt, 9 of 9, checked twice; `strehl-cli --version` prints
  `desktop-f39d9882a937b313`. Neither switch is set for the user or the machine.
- **What holds an install** (new in `install24.py`; `split-test.py` tries it on planted lists): the quiet flag; a
  transfer; a game; not exactly one receiver of the install folder; any other Strehl program that runs from the install
  folder; a `Strehl.exe` from any folder that has a titled window. A lane's own `strehl.exe` from scratch, without a
  window, does not hold it. The script waits until all hold at once, and only then stops the receiver.
- **Roll-back copies kept:** candidate 23 as `Strehl-backup-20261222-c23-desktop-86ea3d4578ae6eba` (9 of 9 against its
  receipt) and candidate 22's of section 41. Candidate 21's is deleted.
- **To roll back:** with no desktop open, stop the receiver, copy the files of candidate 23's folder over the install
  folder, and start the receiver with its start script.
- **Not exercised after the install:** the installed desktop was not opened, and no transfer went through the new
  receiver.

The Pi is not part of this candidate: its host still runs candidate 16's programs.

## 52. Owed

- Smoothness of the desktop before and after; the installed desktop opened once (sections 50 and 51).
- Timings not made: section 46, "Not timed".

**Before either switch is on by default:**

1. **Specks: the stage "reference tiles"** decodes and tests whole groups on a first render (section 46: 7.3 s against
   25.2 s on the beetle, 7.3 against 43.1 thread-seconds of decoding). Test only the rows needed there, or keep the
   repairs already found in the fold.
2. **Hot sites: share the group measurements made before the repair**, so that a render after `strehl follow` or after an
   unset render can use them (section 46: +8.5 s after `follow`, and a full measurement when the switch is turned on).
3. The member-1 plan's key takes the settings that move the group check (every `STREHL_*` setting, as the kept
   refinement does) and the other files of incomplete or other-sized groups (the reader).
4. The highlight plan journal's key takes the program's hash. It changes every unset key once, so it is a change of its
   own, after the package (the reader).
5. Decide whether a fit made with a switch on may be kept; the files must then say so (`optical-cutoffs.json`,
   `optical-restore-choices.json`).
6. Until then every render with a switch on has a `STREHL_CACHE_DIR` of its own.
7. What the two lanes' own records and reviews ask for, the ground key's side effect of hot sites among it.
