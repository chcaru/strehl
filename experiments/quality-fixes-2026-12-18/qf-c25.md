# Candidate 25: the rule of relative evidence joined to main, off by default

> **Status: joined, proved, packaged as `desktop-525a1b1d3f5a7df5` and timed. With the switch off, later renders on the
> device are as fast as candidate 24's once the graphics driver has settled (section 9.2). On the CPU fold one stack was
> 3 % slower, unexplained, and is to be run again before any install. Not merged, not installed. One commit has not
> been read by an independent reviewer (section 2).**

Lane `impl/qf-c25`, from main `2115915b5`, row `quality-fixes-qf-c25-2026-12-22`. Main's code there is candidate
24's: no file under `crates` or `scripts` differs from `7c0ec48d5` (VERIFIED). So candidate 24's test, clippy and
fmt figures are main's.

The rule is `STREHL_PYRAMID_COARSE_EVIDENCE=relative`: [qf-hazerule.md](qf-hazerule.md) says what it does and shows
its gains and harms. **Nothing in this candidate is a new default.**

## 1. What was joined

| Commit | What |
| --- | --- |
| `c38414c87` | the merge of `impl/qf-hazerule` (`6b3e00869`). One guard on trial settings names all three switches |
| `c42680273` | the experiment's sweep variable is taken out |
| `1ce03ae43` | the reviewer's device test stands beside the lane's |
| `ac100b592` | the rule's slots count in the memory plan and in the device's room check |
| `c442cdbe5` | a repair without the rule, on a render made with it, is refused |
| `0cb5d5da6` | the device's self-test tries the rule |
| `62c6ba9b6` | a test that the kept files' keys name the switch |
| `5bbb74672` | rustfmt on the joined lines |
| `c6943fc54` | **changed after the review:** a desktop package can fold with the rule (section 2) |

- Ancestry (VERIFIED): `main..impl/qf-hazerule` holds only that lane's own 12 commits, and their base is on
  `origin/main`.
- The conflicts were the three the review expected: two in `optical-restore.rs`, one in `pixel-shift-report.rs`.
- **The joined guard.** A render under `STREHL_SITE_HITS`, `STREHL_HOT_SITES` or `STREHL_PYRAMID_COARSE_EVIDENCE`
  leaves no restoration cutoff for other renders. Each name has a test, and one test asks for all three.
- **The self-test** folds two made half-stacks with the rule on the device and on the CPU, finishes each and the
  two joined, and asks for equal bits. It has a verdict file of its own and runs only when a render asks for the
  rule. A render without the rule pays nothing for it, and a device that fails only the rule still folds without it.
- **The room check** asks for both half-stacks with their slots when the rule is on: 9,619 MB (it asked for
  5,566 MB). The log's memory plan gets a line: 441 MB more in each of two accumulators on the jewel beetle.
  - The memory plan stops no render, before or now. The slots count for the number of threads, not for the
    chunks: a chunk's bounds are arithmetic, and more chunks would change bytes.
  - **Still short with the rule off, as on main:** the check asks for 5,121 MB where two half-stacks take 8,734 MB.
- **Repairs across the setting.** The repair reads the original's `four-shot-groups.json` and, where it is given
  one, its log. Rule on for the repair was refused already. An original that kept neither file cannot be told
  apart. Repairs across the two switches of candidate 24 are not refused either; that was not asked for here.

## 2. Changed after the review: `c6943fc54`

**No independent review has seen this commit.**

- **The fault.** A package builds `strehl` and `strehl-ui` in one cargo call. Cargo then gives both the features
  `strehl-ui` asks for, among them `temporal-energy`. The rule refused every build with that feature ("a research
  feature is compiled into the fold"). So the packaged command line could not use the rule at all.
  (The desktop never asks for it: it has no control for it and clears every `STREHL_*` setting for its renders.)
- **Why nobody saw it.** The lane's and the review's renders came from `-p strehl-cli` builds, which lack the
  feature. The first package of this candidate (`desktop-fa655922c76d4b7b`, never installed, deleted) stopped at once.
- **The mend.** The refusal of the build is gone from `strehl-core`. The render's first check refuses the request
  instead. The fold itself now asserts that no frame comes with a temporal guide while the rule is on.
- **The diff's reach:** 5 files, 33 lines in, 4 out. Nothing in it runs in a render without the rule but one
  assertion a frame, true at once when the rule is off.

What a packaged build does with the rule on (MEASURED with the final package):

| `STREHL_TEMPORAL_ENERGY` | Result |
| --- | --- |
| `off` (what the desktop's settings and all renders here carry) | folds with the rule |
| not set | folds with the rule, `63b6f844a6dc0083`, the same bytes as with `off` |
| `on` | stops in the first second: "... is not possible here: temporal energy (STREHL_TEMPORAL_ENERGY) puts its own evidence in the fold". `shift` takes the same path (a unit test) |
| `onn` | stops in the first second: "invalid STREHL_TEMPORAL_ENERGY=Some("onn"); use off/on/shift" (main's own check, unchanged) |

- **Guard:** `strehl-ui/tests/packaged-features.rs`. That crate's tests are built with the package's features. With
  the old refusal put back it fails (MEASURED).
- **The rule's arithmetic with the feature compiled in** (MEASURED): the rule's tests in `strehl-core` and `strehl-cli`
  pass with it. So do
  the device's tests, the reviewer's fuzz test and the self-test (8 passed), and the final package's device and CPU folds
  agree (section 3).
- **With the rule off the pixels are untouched by the feature:** every unset master of section 3 was made by the final
  package, which has it compiled in.

**Other places in the tree that test a compiled feature** (VERIFIED by a search for `cfg!(` under `crates`; none
changed). A package has only `gpu` and `temporal-energy`, and none of these names either as a ground to refuse. So
none stops a package today.

| Place | What it refuses, by the build alone |
| --- | --- |
| `strehl-core/src/pyramid.rs`, `config_refusal` | the device fold and the rule, in a build with any of five research features |
| `strehl-cli/src/merge_cmd.rs`, the device's gather | that gather, in a build with any of seven |
| `strehl-cli/src/merge_cmd.rs`, `prepare_lookahead` | frames prepared ahead, with any of three. Its comment tells of the same fault: it once tested `temporal-energy` and slowed every desktop render |
| `strehl-cli/src/merge_cmd/temporal-cpu.rs` and `strehl-core/src/temporal-energy.rs` | the temporal experiment, with two or three others |
| `strehl-cli/src/lens-research.rs` | the lens research route, with two others |

The other hits are the right way round (a request that needs a feature the build lacks), only reports, or tests.

## 3. The proofs (MEASURED; `lane25.py`, `p1.txt` to `p3.txt`, `results/ledger.txt`)

**Every value here was made by the final package's own `strehl-cli.exe`** (`af3018f91427...`,
`desktop-525a1b1d3f5a7df5`, commit `c6943fc54`). Device fold unless said, the desktop's settings, the round's memory
limits. Each run had a fresh cache unless one is named. Every input was unchanged afterwards.

| Stack | Switches | `master.tiff` | Against |
| --- | --- | --- | --- |
| Close-up (night 11) | unset | `cc01f466981193a7` | main, equal |
| Jewel beetle, pass 1 | unset | `d8cc0d6c4dcadf16` | main, equal |
| Jewel beetle, pass 2 | unset | `66d7ee0917e0b69e` | main, equal |
| Green-gold scarab | unset | `704a43aa6ca53337` | main, equal |
| Dragonfly | unset | `754588422a1482eb` | main, equal |
| Green scarab | unset | `af2f8af5f5405132` | main, equal |
| Green weevil | unset | `20206763fa66fb21` | main, equal |
| Blue butterfly | unset | `542524b15043f69c` | main, equal |
| Close-up | rule, device fold | `044e8a2f989d6611` | first value |
| Close-up | rule, **CPU fold** | `044e8a2f989d6611` | the device fold, equal |
| Jewel beetle, pass 1 | rule | `63b6f844a6dc0083` | the review's, equal |
| the same | rule, `STREHL_TEMPORAL_ENERGY` not set | `63b6f844a6dc0083` | the line above, equal |
| Green-gold scarab | rule | `f701f9b6987ff075` | the lane's, equal |
| Dragonfly | rule | `7604644d4cfde9a6` | the lane's, equal |
| Green scarab | rule | `a56a529ffdb90b84` | the lane's, equal |
| Jewel beetle, pass 2 | rule | `0a444550fd9d9f4c` | first value |
| Jewel beetle, pass 2 | hot sites | `b3b9a48303f172d9` | candidate 24, equal |
| Jewel beetle, pass 2 | specks | `eb2a8066e3ad527e` | candidate 24, equal |
| Jewel beetle, pass 1 | specks | `904da938c2817263` | candidate 24, equal |
| Jewel beetle, pass 2 | specks and hot sites | `295402f0af107697` | candidate 24, equal |
| Jewel beetle, pass 2 | **all three**, twice over one cache | `e3b8fffc57b26915` | each other, equal |

- `relativ` and an empty value of the switch stop in the first second, exit code 1.
- One CPU fold only was allowed and made: 357 s, 14.0 GB of memory left at the lowest.

**What the three switches do together** (MEASURED; `compare3.py`, `results/compare3.json`; jewel beetle, pass 2). Each does
what it does alone.

- The rule's change to the picture, alone and beside the two repairs, correlates at 0.9999994. 2,067,617 pixels move by
  more than 0.001 of white alone and 2,067,612 beside them.
- The two repairs move their 1,000 most changed pixels by 0.01613 of white on average alone and by 0.01612 beside the
  rule.
- The same 125 speck samples are repaired, at the same places with the same values. The same 3,782 hot sites are found and
  2,389,022 samples repaired.
- What is left over between the two is small: 81 pixels of 60 million differ by more than 0.001, none by 0.004.
- The render's record names all three.
- The three together were not folded on the CPU.

## 4. What is kept between renders (rule 52)

**Four renders over one cache and one map path** (MEASURED; `p3.txt`; jewel beetle, pass 1): unset, rule, unset, rule.

- The masters are `d8cc0d6c`, `63b6f844`, `d8cc0d6c`, `63b6f844`: each arm's own value.
- Two colour refinements are kept, one an arm. The third and fourth render each read their own ("KEPT from an earlier
  windows-first render"). Nothing passes from one arm to the other.
- **What the arms share, and may:** the group measurements and the member-1 plan. Both are measured on the RAW files
  before the fold, so the rule cannot reach them. The second render used the first one's and still gave the rule's
  own bytes.
- The highlight plan's key names the switch too. A test asks for both names, and each key with the name taken out fails
  it (section 6).
- An earlier set of pairs (`p1.txt`, `p2.txt`) had a map path for each run. The path is part of the key, so
  those pairs show equal masters and are no proof of the keys.

## 5. What a PC pays once

MEASURED with `once.rs`, a small program that opens the device, runs the checks and leaves. Three new cache folders an
arm; the driver's own store was warm except where said.

| Program | Open the device | Self-test | The rule's self-test | Second time, all |
| --- | --- | --- | --- | --- |
| Candidate 24 | 2.62 to 2.94 s | 0.36 to 0.47 s | none | 0.29 to 0.44 s |
| Candidate 25 | 2.74 to 2.85 s | 0.37 to 0.40 s | 0.28 s | 0.31 s |
| Candidate 25, driver's store cold | 2.70 to 2.84 s | 0.36 to 0.38 s | 0.28 s | 0.31 s |

- **A render without the rule:** no difference shows beside the spread of the runs (means 2.76 and 2.78 s), though two more
  shader programs are built. The kept shader file grows from 5.9 to 7.0 MB.
- **A render with the rule:** 0.28 s more, once.
- The shader file changed, so every PC builds its shaders once again after an install, about 3 s. Every change of the shader
  does this.

## 6. Versions broken on purpose (MEASURED; `mutants25.py`, `results/mutants.txt`)

Each version was put into the source, built, tested and taken out. The sources were equal to the commit afterwards. The
unbroken versions passed.

| Broken version | Caught by |
| --- | --- |
| The cutoff guard without specks; without hot sites; without the rule | the guard's test for that name |
| The render record leaves out a repair switch; leaves out the rule | the record's tests |
| A repair does not ask its original; does not read the log | the repair's tests |
| The memory plan forgets the tail's slot; the room check counts one half | the plan's tests; the device's estimate test |
| The refinement key, and the highlight plan's key, leave the rule out | `the_kept_keys_name_relative_evidence` |
| **The reviewer's:** the blend map is ignored under the rule | the fuzz test, seed 1 |
| **The reviewer's:** the least evidence is not applied to a plane | the fuzz test, seed 1 |
| The scale leaves the tail out; only the first half shares; the join skips the last level | the self-test, naming the half that differs |

- **The self-test does not catch the reviewer's two.** Its made frames have no blend map, and no plane where the least
  evidence decides (DERIVED from the pass). The lane's own device test misses them too; only the fuzz test catches them. So a device
  with that kind of fault would pass the check a render makes. Owed.
- **The room check made to fail** (`roomtest.py`): another program held the card until 8,653 MB were free. The old demand,
  5,566 MB and the margin of 1,024, would have let the fold start. It now refuses: "the fold needs 10643 MB (waited 3 s)". Two
  first tries proved nothing. Their preview pass ran on the filled card, and Windows then moved the other program's
  memory out.

## 7. Tests, clippy and fmt against main (MEASURED; `suites.sh`, `cargo25.sh`)

On the final commit. Main's figures are candidate 24's own, its section 48 of [integration.md](integration.md); the code is
the same.

| Crate | Tests, this candidate | Tests, main | clippy | fmt |
| --- | --- | --- | --- | --- |
| strehl-cli | 771 passed, 13 failed | 760 passed, 13 failed | as main | 327 places, as main |
| strehl-core | 1,181 passed | 1,166 passed | one finding fewer | 81 places, as main |
| strehl-ui | 2,061 passed | 2,060 passed | clean | clean |
| strehl-gpu | 10 passed, and 8 on the device | 9 passed | clean | clean |
| strehl-capture | 309 passed | 308 passed, 1 failed | not run | not run |
| strehl-raw / edit / plugin / raw-codec | 58 / 256 / 36 / 30 passed | the same | raw clean | not run |

- **No new failure.** The 13 failures of `strehl-cli` are main's, name for name (`results/failed-c25.txt`).
- `strehl-capture`'s one failure on main is the unsteady test its record names; it passed here.

## 8. The package (MEASURED; `package25.ps1`, `pkgcheck.py`)

Built from the clean commit `c6943fc54` with `scripts/package-desktop.ps1`. **Identity `desktop-525a1b1d3f5a7df5`.**

| File | SHA-256 | Bytes |
| --- | --- | --- |
| `Strehl.exe` | `251d4e6f1fd2dc0c574a02b12ed815eee8db59f6664bc088e7c1bef75e5d1615` | 69,513,216 |
| `strehl-cli.exe` | `af3018f914275439274b28804ae2f4086526b4610974f23bb12ada5d7bb2f991` | 35,375,616 |
| `strehl-source.zip` | `4c583b05590e5e8f26c763d51aa8741d7f39b51c8a597a66481aa9c516da62b3` | 8,854,122 |

- The package equals its own receipt, 9 of 9 files. Its sources equal the worktree's. Against candidate 24's
  package 10 source files are new and 20 changed, all this candidate's own.

**The desktop** (MEASURED; `desk25.py`, `shots25.py`, `round25.py`). Every run had a scratch library, cache, settings and
`LOCALAPPDATA`, and no window. These are checks of results, not timings.

- **Exports:** the command line's Web and HDR exports of the green-gold scarab are byte-equal to the desktop's
  (1,963,193 and 23,211,161 bytes), and the sizes are candidate 24's.
- **A stack through the desktop:** the close-up gives `cc01f466981193a7`, the command line's master. All 14 Checks rows are there.
- **Catalogues, rule 56:** saved in turn by candidates 25, 24, 25 on one and 24, 25, 24 on another, each was written again
  byte for byte the same. The check can fail: candidate 25 refuses a file with another format number, says so and
  keeps it. As in candidate 24's round, that desktop then did not close and was stopped by its process id.
- **Not run:** a real window; smoothness of zoom, pan and scrub.

## 9. Timings (rule 51; MEASURED; `time25.py`, `timing-1.txt`, `timing-2.txt`, `results/timing-table.txt`)

57 renders, one at a time, on a quiet PC with nobody at it. All ran to the end, none was disturbed, every master has its
known value, no input changed. Fold trace on. Median wall seconds, lowest to highest in brackets.

| Fold | Stack | Pass | Runs an arm | Candidate 24 | This package, off | This package, on |
| --- | --- | --- | --- | --- | --- | --- |
| device | Close-up | first | 3 | 55.7 (55.4 to 59.3) | 56.1 (55.3 to 56.8) | 56.4 (55.8 to 56.8) |
| device | Close-up | later | 3 | 20.4 (20.3 to 20.7) | 20.9 (20.6 to 21.1) | 21.2 (20.7 to 21.2) |
| device | Dragonfly | first | 3 | 72.7 (72.2 to 75.8) | 72.4 (72.3 to 72.7) | 72.8 (72.6 to 73.0) |
| device | Dragonfly | later | 3 | 25.7 (25.6 to 25.8) | **26.7 (26.6 to 26.8)** | 26.6 (26.2 to 26.8) |
| device | Jewel beetle, pass 1 | first | 1 | 71.5 | 68.6 | 69.2 |
| device | Jewel beetle, pass 1 | later | 3 | 25.5 (25.2 to 25.5) | **26.2 (26.1 to 26.3)** | 26.2 (26.0 to 26.6) |
| CPU | Close-up | first | 1 | 512.4 | 515.6 | 513.9 |
| CPU | Close-up | later | 1 | 389.9 | 388.8 | 391.0 |
| CPU | Dragonfly | later | 1 | 924.3 | **953.5** | 952.3 |

- **Order:** batch 1 turned the arms round in each run (candidate 24 first, then last, then second).
- **On against off: no cost above the spread**, on either fold.
- **Off against candidate 24: it costs.** 0.4 to 1.0 s on a later device render (2 to 4 %), and 29 s of 924 (3 %) on the
  dragonfly's one CPU-fold run. The close-up's CPU folds show nothing. A first device render shows nothing either, but
  its spread would hide a second.
- **Memory:** peak working set 12 to 17 GB on the device, 26 to 33 GB on the CPU fold, alike in all arms. The rule adds
  about 1 GB of private memory on the device. The lowest free memory was 32.5 GB on the device and 17.1 GB on the CPU fold.
- **Host:** other programs took 39 to 150 % of one core on the device runs and 18 to 21 % on the CPU folds.
- **Not timed:** the jewel beetle on the CPU fold. The CPU fold has one run a cell.

### 9.1 Why "off" costs (MEASURED; `time25b.py`, `timing-3.txt`, `timing-4.txt`, `sumb.py`)

18 later device renders in a shuffled order (seed 25122301), then 6 of a new build of candidate 24's source.

| Program | Close-up, later | Dragonfly, later | CPU seconds in user code, dragonfly |
| --- | --- | --- | --- |
| Candidate 24's package | 19.6 (19.6 to 19.8) | 24.4 (24.3 to 24.7) | 233 to 242 |
| a byte copy of it at a new path | 20.0 (19.6 to 20.6) | 24.2 (24.1 to 24.4) | 233 to 235 |
| its source built again here | 19.8 (1 run) | 24.5 (24.2 to 24.9) | 231 to 237 |
| This package, off | 20.3 (20.2 to 20.6) | 25.0 (24.7 to 25.5) | **248 to 252** |

- **Not the order:** the difference stays in a shuffled order.
- **Not the file:** the copy is as fast on the dragonfly. On the close-up its runs spread as far as the effect.
- **Not how it was built:** toolchain, profile, features and scripts are the same (VERIFIED), and candidate 24's source
  built in this lane's folders is as fast. That build differs from the package in 130 bytes, so it has the same layout and
  cannot speak for or against the layout.
- **Not memory:** the peaks are alike. With the switch off the rule allocates two stand-in buffers of one word on the
  device and nothing else (VERIFIED by reading).
- **So it comes with this candidate's program.** The dragonfly took about 6 % more CPU time for the same picture.

### 9.2 The cause: the graphics driver compiles the new shader again in the background (MEASURED)

Four later dragonfly renders, two of each program, with a sampler beside them (`sample.py`, `prof25.py`,
`results/profile.txt`). Thousand million processor cycles:

| Where | Candidate 24 | This package, off |
| --- | --- | --- |
| Strehl's own code | 669, 681 | 668, 676 |
| of it, functions that differ between the two programs | 1.3, 2.5 | 1.4, 2.5 |
| NVIDIA's shader compiler (`nvgpucomp64.dll`) | 1.9, 2.0 | **50.7, 46.5** |
| NVIDIA's driver (`nvoglv64.dll`) | 6.8, 9.5 | 21.1, 20.8 |
| `ntdll.dll` | 248, 249 | 271, 260 |

- **The code of the rule costs nothing with the switch off.** Strehl's own code takes the same time. The functions that
  differ are 0.2 % of it, alike in both. `Cargo.lock` is the same in both sources (VERIFIED). So no build with symbols
  was made.
- **What takes the time:** some seconds into a render the driver starts to compile the fold's shader once more, on about
  one thread, though the render has loaded its kept shader file. A later render ended before the driver was done, and the
  next one began again.
- **It comes from the shader being new to this PC, not from what is in it.** A small program that only works the shader
  shows the same work for this shader, for candidate 24's, and for candidate 24's with one line added that does nothing
  (`loop.py`, `results/loop.txt`).
- **It has since stopped by itself** (`prof2.py`, `results/profile-later.txt`). Later dragonfly renders of this package, in
  order: 42 in the compiler; then, after a sampled first render in which the driver ran for 46 s and finished, and the small
  program's runs, **1.3 and 1.2**, as candidate 24 has it. Which of those runs settled it was not found out. The morning's
  48 device renders and the first of the extra ones had not.
- **What a PC would see:** after any change of the fold's shader, later renders are 0.4 to 1.0 s slower until the driver has
  finished. How many renders that takes was not measured. Candidates that leave the shader alone do not show it.

**Not explained by this: the dragonfly on the CPU fold.** 924 s for candidate 24, 953 with the rule off, 952 with it on.
That is one run an arm, but the two runs of this package agree. By the renders' own traces (MEASURED):

| Stage | Candidate 24 | Off | On |
| --- | --- | --- | --- |
| Preview pass, fold | 100.5 s | 100.3 s | 99.2 s |
| Final pass, fold | **796.0 s** | **825.2 s** | **825.5 s** |

- All of the difference is in the fold of the final pass. The close-up's CPU fold does not show it (section 9).
- **With `STREHL_GPU_FOLD=off` nothing of the device runs** (VERIFIED by reading; not by looking at a running process). The
  fold is not attached to the device, and its shader is not loaded. The group check and the restoration's convolution test
  the same switch. The gather, the finish and the highlight fusion on the device belong to the device fold. Both
  renders' logs say "gpu fold : off" and "convolved (CPU, its tiles)".
- So the driver's compile is not a likely cause here. If it were, samples of such a render would show `nvgpucomp64.dll` and
  `nvoglv64.dll` loaded and taking cycles. If the code is the cause, the extra cycles would be in `strehl-cli.exe`.

**What of this candidate runs in that fold with the rule off** (read from the change; nothing was built or run for it):

| Where | What is new | How often |
| --- | --- | --- |
| `BandMerge::add_frame…` | two asserts on "is the rule on" | once a frame |
| the same | one test at level 1 | once a frame |
| `accumulate_relative` | a call that returns at once | once a level, 8 a frame |
| `BandMerge`, `FrameWorkspace`, `MergeConfig` | one pointer; two empty lists; one optional setting | once a merge or thread |
| `absorb`, `reset`, `release…` | one test each | a few times a render |
| `finish` | the resolve of a coefficient became a closure that takes `num` and `den` | once a coefficient, at the end |

- No test was added inside a loop over pixels or planes while frames are folded, and no buffer is allocated or cleared.
  The two loops that do the work, `fused_pooled_level` and `accumulate_level`, have the same source.
- The one changed loop over coefficients is in `finish`. It belongs to "collapse+write": 21.2 s in both programs.
- **The size does not fit a cost of the change (DERIVED).** 29 s over 151 frames is 0.19 s a frame. Both stacks fold planes of
  4752 x 3168 at 8 levels. The same cost would add 12 s to the close-up's 64 frames, and the close-up's fold was 1.5 s
  faster. It would add 3.7 s to the dragonfly's preview of 19 frames, which was 0.2 s faster.
- **A step whose source did not change was slower as well (MEASURED):** adding the glint layer, 20.2 s against 21.2 and 21.2.
  That is 5 %, more than the fold's 3.7 %. On the close-up the same step was within 1.3 %.
- **The order was not balanced.** The three dragonfly folds ran one after the other: off, on, candidate 24 last. A slow
  change of the PC over that hour would look the same. The host's readings (load, other programs, free memory) show none.
- Still possible: the compiler laid out or inlined unchanged source in another way. The source cannot show that.

So no mend is proposed. `timing-6.txt` runs the two programs in the order 24, off, off, 24.

**With the driver settled the cost is gone (MEASURED; `timing-5.txt`, `results/timing-5-out.txt`).** 18 later renders on the
device in a shuffled order (seed 25122302), on a quiet PC, all undisturbed, masters equal. Median and range of 3, seconds:

| Stack | Candidate 24 | This package, off |
| --- | --- | --- |
| Close-up | 20.4 (20.1 to 21.0) | 20.3 (20.1 to 20.4) |
| Dragonfly | 24.7 (24.5 to 24.8) | 24.9 (24.7 to 25.1) |
| Jewel beetle, pass 1 | 24.9 (24.8 to 27.3) | 24.7 (24.7 to 24.8) |

- The arms overlap on every stack. The dragonfly's processor time is alike as well: 250 to 252 s against 247 to 256. In the
  morning it was 246 to 254 against 262 to 267.
- **What this rules out** (the independent reading's figures, DERIVED): over the three stacks together a cost over about 1 %.
  On one stack alone only a cost over 2 to 4 %.
- So on the device fold the switch at "off" shows no cost for later renders. First renders and the switch at "on" were not
  timed again.

**The rows** of the last two sessions, with processor seconds and the processor's clock, are in `results/timing-b.jsonl`. **The
pictures and masters of all timed renders were deleted** after their hashes were taken. The commands, hashes and logs' figures
are kept, and the three captures are still there.

**Not yet shown:** whether the dragonfly's 29 s on the CPU fold repeat. Candidate 25 is not installed: candidate 26 is this
candidate with the Plate tool, and the four renders run on its package. **How they are read was fixed before they run**, by the
independent reading. The means of the two runs of each program are compared:

- within 1 %: closed;
- off slower by more than 1 % in both halves of the order: a real cost, and one render of each program is sampled before an
  install;
- anything else: drift, and two more pairs.

### 9.3 For later candidates

- **What an install can bring.** After an install that changes a shader, the driver may compile in the background for some
  renders. On this PC later renders were 0.4 to 1.0 s slower until it settled. Nothing in Strehl's code needs mending for
  it. Whether the install's own check run could settle the driver is an open question, not a task.
- **A rule for the timing plan.** When a candidate changes a shader, settle the driver before timing: some renders, or the
  small program (`warm.rs`). Then sample one later render and see that the driver's compiler is as quiet as with the old
  program (about 1 to 2 thousand million cycles here). Only then time. How many renders it takes is not known, so the
  sample decides and not a count.

## 10. Owed

**For this candidate, with the rule off:** the dragonfly on the CPU fold again
(section 9.2); the independent reading of the join, the additions and `c6943fc54`; then the install.

### Owed before any default

| What | The input that would show it |
| --- | --- |
| **The self-test catches the review's two broken shaders** (blend map ignored; least evidence not applied to a plane) | `mutants25.py gpu` with those two: today the self-test passes both. Its made frames need a blend map, and a plane where the least evidence decides, as in the fuzz test's seed 1 |
| **The room check counts both half-stacks with the rule off.** It asks for 5,121 MB where 8,734 MB are taken | `roomtest.py` without the rule, with 6,200 to 8,700 MB left free: today the fold would start (DERIVED) |
| **The three switches together on the CPU fold** | Jewel beetle, pass 2, the three switches and `STREHL_GPU_FOLD=off`: the master must be `e3b8fffc57b26915` |
| **A real window** | The installed desktop opened by hand on the close-up: Checks, zoom, one export, a normal close |
| **Smoothness** of zoom, pan and scrub | The same window on the jewel beetle's pass 2, this candidate against candidate 24, frame times recorded |
| **The two bright discs on the dragonfly** | The dragonfly with the rule, 200 px round 6772,1247 and 7819,1412 (section "Harms" of [qf-hazerule.md](qf-hazerule.md)), unset beside it: a cure, or the owner's word |
| **The cost of the rule on the jewel beetle, CPU fold**, and more than one run on the CPU fold | `time25.py` with that stack added to `timing-2.txt` |

### Known limits, no change planned

- The memory plan stops no render. With the rule its slots change the number of threads and the printed line only.
- A repair cannot tell an original render that kept neither its record nor its log. Repairs across the two switches of
  candidate 24 are not refused.
