# Review of `impl/tb-practice`, to its head 3681f09ef

*An independent read and run. The reader wrote nothing of the branch. Worked in unpacked copies;
Windows, Python 3.12. The programs, `strehl` and `strehl-history` of main at 3b8b01912, were built by
another lane.*

**May merge.** The branch at 3681f09ef and main at 9303ed947 join without a conflict into the tree
63a3cca02950. On that tree every suite passes, with the program where one is needed, and the new
words are as the code is. What an earlier read had asked for is done. Three trifles are left, below.

## The last read, 76af23cfe to 3681f09ef

Read: 5f4ee1e55 whole, the merge 3490c1f0d where it differs from both its parents, and 3681f09ef.

- **A file that somebody holds for a moment.** `photograph.read` and `write` go through main's
  `closed.patiently`, which tries again for two seconds. Six programs that asked for numbers without a
  pause, six times over, 900 in all: none twice, no error. Two callers within 20 ms of each other: 0
  of 120 refused, where it was 1 of 120 (MEASURED). A write that fails takes its half file away.
- **One way to a lock.** `look`, `develop`, `offer`, `window` and `render.held` all wait in `pace.turn`
  (VERIFIED by reading, and each asking was written down, see below). The trials of the lock were made
  again on the joint tree: with 3 slots never more than 3 at once, with 1 slot never more than 1 and in
  order, 24 jobs with 6 killed left nothing behind.
- **A job too big for the PC** is refused at once where a lock is taken, and `render.held` without
  `BENCH_LOCKS` goes on. So its advice, to take `BENCH_LOCKS` away, is true. A `window` that has to
  render gives other advice, `BENCH_NEED_GB`, and that is right too: without a lock it still looks at
  the memory once.
- **The pages.** `queue`, `disk`, `window`, `develop`, `look` and the two README files of the bench say
  what the code does: who waits, that a `window` that has to render is one of them, what a job ended by
  force leaves, `fill-` and `.lock`, and when `layers=False` is refused.

Trifles, none a reason to wait:

- `disk` says that all lies in the folder that `BENCH_STORE` names. Without that name it is
  `strehl-bench` in the PC's folder for temporary files, and the page does not say so.
- `test-bench-guards.py` and `test-shelf.py` need the folder `studies/`. A copy without it fails in 10
  and 17 places. Most name the cure, `git sparse-checkout add studies`. It is so on main too (ARGUED:
  the branch changes none of it).
- `practice/README.md` says that nobody else has read the last words. They have been read now.

## The suites on the joint tree 63a3cca02950

A fresh store for each. A test counts as skipped where it says so itself.

| Suite | Program | Ran | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- | --- |
| `test-help.py`, whole, one process | yes | 62 | 62 | 0 | 0 |
| `test-bench-p1.py`, in two parts | yes | 66 | 66 | 0 | 0 |
| `test-bench-m1.py` | yes | 41 | 41 | 0 | 0 |
| `test-bench-replay.py` | yes | 18 | 18 | 0 | 0 |
| `test-bench-finish.py` | yes | 11 | 10 | 0 | 1 |
| `test-bench-compose.py`, `Live` with it | in part | 67 | 67 | 0 | 0 |
| `test-studies.py` | yes | 55 | 54 | 0 | 1 |
| `test-history.py` | yes | 39 | 38 | 0 | 1 |
| `test-history-file.py` | yes | 8 | 7 | 0 | 1 |
| `test-bench-guards.py` | no | 64 | 64 | 0 | 0 |
| `test-shelf.py` | no | 65 | 64 | 0 | 1 |
| `test-bench.py`, `-lost`, `-measure` | no | 27, 19, 27 | all | 0 | 0 |

- `test-help.py` took one slot for seven and a half minutes. No other part took longer than eight.
- NOT CHECKED, for the reader had none of these: `test-bench-finish.py` skips one without a joined
  window (`BENCH_JOINED`), `test-history.py` and `test-history-file.py` one each without an older
  program (`BENCH_HISTORY_BEFORE`), and `test-studies.py` one, six studies of planes, without a kept
  window of a real stack (`STREHL_TEST_WINDOW`).
- `test-shelf.py` skips one, for the copy is no git repository. It passed in the lane's own worktree
  at c033bf27e.
- A first round ran on a copy that lacked `studies/`, by the reader's own mistake. Its failures all
  came from that. `test-help.py` was stopped there and begun anew on the whole copy. The parts of
  `test-bench-p1.py` and `test-bench-compose.py` that need no program were run on that first copy;
  its scripts are the same, file by file.

## The same on the main of the day, 44cb57f46

Main moved during the runs. The join has no conflict here either and gives the tree 158a8dca2735. Under
`scripts` main changed `loosen.py` (days in words), a passage of `README-recipe.md` and a test. What
touches them was run on that tree (MEASURED): `test-bench-m1.py` with the program 43 of 43, `Pages` of
`test-help.py` 26 of 26, `test-bench-guards.py` 64 of 64, `test-bench.py` 27 of 27, `test-shelf.py` 64
of 65 and one skipped, as above. The long suites were not run again there. Main's changes to the
engine since 9303ed947 were not read or built here.

## Which calls ask for a turn, on the joint tree

On the made photograph, counted as a large one (MEASURED). It is as `queue` says.

- Asked: a file, a whole, three places, `beside=`, 'grid', a preset, `offer`, `ask(shows=)`, the
  photograph beside a quick look, and a `window` that rendered. That one asked for 2 GB, for its
  shots are few; the others for 27.
- Started the engine and did not ask: one and two places, `fold`, `finish`, `why`, `replay`, `lost`,
  `written_by`, `peek`, and a file inside a hold.
- Started nothing: `lost(shots=False)`, `texture`, `along`, and `by_size` after `replay` had
  been asked the same.
- Only read, not tried here: `compose`, and `field(S, "picture")` where the whole is not kept yet.

---

What follows was written of c033bf27e and 76af23cfe, and stands as it was. What it names as wrong
is mended at 3681f09ef, or the pages say it now: a killed `look` or `develop` still leaves its lock.

# The first two reads: c033bf27e, and its mends at 76af23cfe

**May merge once main is merged into it and the suites with the program are green on that head.** At
c033bf27e it could not: a kept picture that a function made could no longer be offered, which works on
main. That and two smaller faults are mended at 76af23cfe, and the mends were read and tried. The lock
and the queue hold.

## What had to be mended first

1. **A kept picture that code made breaks `offer`, `ask` and `develop(version=, out=)`** (MEASURED,
   made photograph, both branches). All three end in `AttributeError: 'Kept' object has no attribute
   'settings'`. On main the first two work, and the third refuses in words. The file of `develop` is
   left on the disk without its note. The branch's new class `Kept` met main's 3610b015d, by which
   `Picture.write` reads `self.settings`; each was right alone. The branch's own test catches it.
   A cure that was tried: one line in `named` in `develop.py`, `p.settings = note['settings']`. With it
   the test passes, the offer works, and a mark of a layer under the code still reaches the file.
2. **`offer` changes a file that is there already**, and its line `Changes:` does not say so: since
   6995b987c the number of the question goes into `state.json` of the photograph. The test that holds
   each `Changes:` against the disk fails. Say it on the page and teach the test, or keep the number
   in a file of its own. `ask` numbers its requests by the same code.
3. **`test_the_first_call_runs_as_the_screen_and_the_paragraph_say`** knows two names, and the screen
   names a third now, `BENCH_SHELF` (f18eb799f). KeyError. The test only.

## The mends at 76af23cfe

One commit, read whole. The four tests that belong to it pass with the program, `Pages` and what of
`test-bench-m1.py` needs no program too (MEASURED).

1. **`.settings` of a kept picture.** Right. Offer, request and file work, and a mark of a layer under
   the code reaches the file of the offer. The refusal of `layers=False` is right: the layers are in the
   pixels, and only a new run of the function can leave them out. It is given only where the settings
   hold layers; without any the picture is returned. The page says "with False it is refused" and not
   when: a shade too short, not false.
2. **`last.json`.** Nothing else reads the number, neither in `scripts` nor in `crates`, and
   `state.json` is not touched any more. Six programs that asked for numbers without a pause, some 550
   in all: no number was given twice. But Windows refuses when two write or read the file at the same
   moment, and that offer ends in PermissionError with an empty numbered folder, which no list shows.
   Of two callers within 20 ms of each other it was 1 of 120. `state.json` had the same weakness. A
   second try, as `pace.away` makes, would end it. No reason to wait. If the slower of two writes the
   lower number last and the newest question is then deleted, its number could come again (ARGUED).
3. **The test of the first screen.** It holds the three names in one order in both places. True.

`experiments/agent-toolbox-build/practice/README.md` still says that a number is not given twice "while
the photograph's folder of notes stands". It is `last.json` in `offers` now.

## The lock and the queue

Made holds in a scratch folder named by `BENCH_LOCKS`, half through `pace.held` (what `look` and
`develop` take) and half through `render.held`. All MEASURED.

| What was tried | What came out |
| --- | --- |
| 3 slots, 18 jobs at once, twice | never more than 3 held; all 18 ran; nothing left behind |
| 1 slot or no `slots.txt`, 6 jobs at once | never more than 1 |
| 1 slot, 8 jobs 1.5 s apart | served in the order in which they came |
| 3 slots, 12 jobs 1.2 s apart | in order, but for neighbours whose slots came free together |
| 3 slots, 24 jobs, 6 killed at random | the other 18 ran, at most 3 together, nothing left behind |
| a waiting job killed | its ticket was gone within 4 s, and those who wait said so |
| a holder of `render.held` killed | its watcher gave the lock back after 9 to 10 s |
| a holder of `pace.held` killed | its ticket goes, its lock STAYS until a person removes it |

`slots.txt`: absent gives 1 and says nothing. Empty, `0`, `-1`, `3.5` and `three` give 1, `99`
gives 9, and each says "begins with no number from 1 to 9". `3 jobs` gives 3. With `99`, 9 of 12
jobs held together; with each of the others, 1.

Tickets are ordered by the second. Of two in the same second the lane's name decides.

The three tests of dc16f4093, as c033bf27e has them, fail on the code before (c31e5eac7) and pass now.

Without `BENCH_LOCKS` `render.held` says once that no lock is taken, and goes on, even with
`need=999`. No path of this PC is left in `scripts/bench` or `shelf/`. The guard fails on three
planted ones. It would not know a folder of a new name on this PC, such as `G:/work`: it is a list.

With `BENCH_LOCKS` unset, every path that `stack`, `develop` to a file, `look`, `offer` and both holds
open, list or ask about was written down: beside the store, Python and the program itself there was
none.

## The pages `queue` and `disk`

Every photograph was counted as a large one, and each asking for a turn was written down (MEASURED).
It is as `queue` says: a file, a whole, three places, `beside=`, 'grid', a preset, `offer` and
`ask(shows=)` wait; one or two places, `window`, `fold`, `finish`, `why`, `replay`, `written_by`,
`lost` and `peek` start the engine and do not; `lost(shots=False)`, `texture` and `along` start
nothing; inside a hold nobody asks again. Of `compose` and `field(S, "picture")` it was only read.

Three words that are not quite so, none of them a reason to wait:

- `look([S, f], quick=True)` waited, twice. The quick side does not, but the photograph beside it is a
  whole, and the first time it has to be made. `queue` and `look` say of `quick=True` that it does not.
- `queue` does not say that a `look` or `develop` which is killed leaves its lock for a person to
  remove. Only `render.held` has a watcher. With three such locks the queue stands. The waiting job
  says so in words, and the bench removes a dead program's ticket by itself: the lock has the same
  line `born`, so it could go the same way.
- `disk` does not say where all this lies. It is `BENCH_STORE`, and masters lie in `BENCH_HOME`.

The other sentences of the two pages were read against the code, and none was found false.

After the merge a program on this PC that names no `BENCH_LOCKS` takes no lock at all. Until now
`render.held` had the folder written in. Every lane's rules must name it.

## The first screen

A fresh `python scripts/bench` is as long as the page says, 45 lines at most, on both branches. In
one Python session it grows by three lines, to 48, once something loads `bench/history.py`: that file
lists `undo` and `keep` as calls. `compose` loads it as soon as a page shows the photograph itself
(`laid.now`), and `develop` when the settings hold layers (`develop._layers`). So a person sees the
longer screen from `help()` after `compose` in the same session, and no wrong sentence: the calls are
there. main does the same (MEASURED: 42 lines before `laid.now`, 45 after; here 43 and 46, with
`BENCH_PROGRAM` and `BENCH_STORE` set). In `test-help.py` the example of `compose` loads it while the
test walks through the list of calls. The branch `impl/tb-build-p2b` has a cure, 2e96e44e9: a call of
the history never joins the list.

One commit of that branch, 2e96e44e9, was read as a mend for main alone. It is at the root: the screen
stays the same whatever file is loaded, in any order. Its new test fails without it. Alone on
bf62ef19f that test fails all the same, for its last loop asks for `undo`, `keep` and `marks_of` as
aee2a1b90 has them. Without that loop it stands: class `Pages` 23 of 23.

## The suites of the first read

With the program unless it says otherwise, a fresh store for each. A test counts as skipped where it
says so itself.

| Suite | Head | Ran | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- | --- |
| `test-help.py`, whole, one process | c033bf27e with the mend of the first screen | 62 | 59 | 3 | 0 |
| `test-bench-p1.py`, in two parts | c033bf27e | 63 | 63 | 0 | 0 |
| `test-bench-m1.py` | c033bf27e | 41 | 41 | 0 | 0 |
| `test-bench-replay.py` | c033bf27e | 18 | 18 | 0 | 0 |
| `test-bench-finish.py` | c033bf27e | 11 | 10 | 0 | 1 |
| `test-bench-compose.py` | c033bf27e | 67 | 67 | 0 | 0 |
| `test-bench.py`, `-lost`, `-measure` | c033bf27e | 27, 19, 27 | all | 0 | 0 |
| `test-shelf.py` | c033bf27e | 65 | 65 | 0 | 0 |

- The three failures of `test-help.py` are the three at the top of this page. The first and the third
  failed again alone; the second was seen by hand. The three that fail on main pass here.
- `test-bench-finish.py` skips one, for `BENCH_JOINED` names no joined window.
- `test-bench-compose.py`: 64 ran without the program, and its three of `Live` with it.
- `test-bench.py`, `-lost`, `-measure` and `test-shelf.py` ask for no program. One test of the shelf
  needs a repository: it was run in the lane's own worktree.
- In a first run of `Turns` three tests failed while the PC was very busy: a child had printed nothing
  within its 30 seconds. They passed twice alone, and the whole class passed after.
- The whole `test-help.py` was not run on c033bf27e alone, without the mend. The long suites were not
  run on 76af23cfe.
