# Review: recipes that are refused, and one restoration for two renders

Independent reading of `impl/tb-engine-recipe` at `0a1d03718` against its base `2821e1f69`. No line of
the engine lies between that base and main's program `6fb285dc6`, nor between it and main (VERIFIED,
`git diff`). My own release build of the commit is `bin/strehl-0a1d03718.exe`, sha256 `4835be38727d`.
Labels: MEASURED, VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. No timings.

## Verdict

**MAY MERGE**, as a switch that is off and not timed. No default sample moves. Two mends first, both in
words or files, none in code:

1. The record shows two crops that are not in the commit (`crops/scarab-3.png`, `crops/scarab-2.png`:
   `.gitignore` leaves out `*.png`). They need `git add -f`.
2. The register, the shelf and the record say that two renders that share one restoration "differ only
   near where their merges do". That holds in a window. It does not hold for two whole renders with the
   glint layer on (point 5).

Asked for next, not blocking, the first two above all:

- **Kernels are not judged.** A file whose kernels each sum to 5 is taken in silence. The sum of a real
  one is 1.0. One line would catch it.
- **The bench does not pass on the engine's NOTE.** For a window filled before this change (all that are
  kept now) the restoration of another stack is taken. The engine writes a NOTE. `finish` prints only
  WARNING lines, so the caller sees nothing; the line stands in `.said`.
- The refusal of another stack advises writing `files` into the file by hand. Done to a window's own
  `finish.json`, that window is refused from then on. Say: into a copy.
- `restoration_sha256` in `.made.toml` is hashed at the end from the path, not from what was taken.
- `strehl session` (feature `multi-stack`, not in a normal build) skips the check of the stack.

## 1. Off is main

    python -B win.py main off ; python -B win.py mine off ; (off2 for the second set)
    python -B last2.py

MEASURED, finished light and merge, the same bytes from main's program and from mine, on the card and on
the processor:

| Kept window | Set |
| --- | --- |
| scarab-3 | as filled; pits two-reads; without restoration; its own restoration designed anew |
| scarab-2 | one exposure with whole differences |
| beetle | with a lent record; its own restoration designed anew |
| dragonfly, single shots | with a lent record; designing anew is refused by both in the same words |

Whole renders of a small drawn stack: see "Whole drawn renders" below.

**Off is not wholly without a trace.** VERIFIED by reading, and seen:

- Every restored render that names `--linear-master` now leaves `<master>.finish.json` beside it.
- The `finish.json` of a fill gains the field `files`.
- An unrestored render takes an older record of that name away. A file of another make stays (MEASURED).

**Where it lands.** Beside the linear master and nowhere else. The desktop always names
`master.partial.tiff` (`jobs.rs`), and for that name none is written, so nothing new lands in the owner's
library. The other side of it: a desktop render leaves no restoration to take. A capture folder gets the
file only if somebody writes the master there, and then the next render of that folder runs as before
(MEASURED, `last.py`).

**Rule 51 by reading.** Nothing is added to the fold's path. Added are a clone of the kernels, one listing
of the folder with the size of each RAW, and one small file after the master. DERIVED: too little to see.
No timing was taken.

**Old and new beside each other.** The new field is optional and unknown ones are let pass, so either
program reads the other's record (VERIFIED). A window that mine filled is refused by main's program as any
other build's, and folds to the same bytes with `--filled-by` (MEASURED).

## 2. The refusal

    python -B refuse.py        (refuse.log)

MEASURED with `--recipe-check`, main's program and mine:

| Recipe | Main | Mine |
| --- | --- | --- |
| format 1; format -1; a reason for a word that is no switch | runs | refused, exit 1 |
| format as text; 0.0; none; an empty file; not TOML; not UTF-8 | refused | refused |
| unknown section, key or switch; a switch in the wrong section; a machine switch; another stack | refused | refused |
| good; a reason for a known switch that is not set; steps left to others; odd keys under `numbers` | runs | runs |

A real run of format 1 is refused too, before a shot is read, and no file is left. The words name the
format and what to do.

**Every recipe that exists still runs.** There are four in the repository, not one as the record says. All
four pass on both programs with this stack's identity put in. So does what the bench's `start_from` writes.
The desktop sends no `--recipe` and strips every `STREHL_` name from the engine's environment (VERIFIED).

**Rule 56.** `a_recipe_from_the_future_is_kept_and_reported` is unchanged and passes.

Small wart: a format 1 recipe in which a known section has another form is refused by the reader, with
words on that key. The format is not named.

## 3. The restoration in

    python -B on.py ; python -B whole.py ; python -B last.py ; python -B last2.py

- **Its own back, identical.** MEASURED in scarab-3 as filled, with pits two-reads and with the glint layer
  off, card and processor. MEASURED for a whole drawn render of 24 planes by the lane's own test, on the
  processor and on the card (`m5.log`, `m6.log`). Two kernels changed about give other bytes.
- **Card against processor:** the same bytes with a restoration handed in.
- **Refused in words:** torn, cut, empty, a folder, a missing file, no restoration in it, two kernels, a
  missing field, a number out of range, another stack that is named, a four-shot stack's file for single
  shots. An empty word leaves the switch off.
- **Taken, with a NOTE in the log only:** a file that does not name its stack, also from four shots to
  single shots.
- **Taken in silence:** kernels that each sum to 5.
- Glint layer off, pits, one exposure and noise gate off all run beside it.
  `STREHL_CHROMA_FILTER=measured` is refused. `STREHL_OPTICAL_RESTORE_DUMP` is passed over in silence.
- A folder that cannot take the record: the render still ends well, with a warning.
- `bench render` by hand writes its own `.made.toml` over the engine's, so `restoration_sha256` is lost
  there. The record beside the master still holds the hash.

### Whole drawn renders

    python -B last2.py        (last2.log; before it, whole.log)

MEASURED on a small drawn stack. The same master and the same photograph px on the card and on the processor:

| Render | Main | Mine |
| --- | --- | --- |
| switch off | `f7283726b744` | `f7283726b744`, and the same list of files |
| a restoration given | passed over in silence | `30ff36300fd3` |
| given, with pits two-reads | not asked | `ab990773e493` |

This stack is too small to have its restoration designed. A whole render that designs one, main against
mine, I did not repeat: the windows stand for it, and the lane's own `off.py` says the same bytes.

- A file of another make under the record's name stays when nothing is restored, and is written over when
  something is.
- **The hash in `.made.toml` can be wrong.** Master deleted, its own record named, the same output folder:
  taken `a2ee74891d10`, noted `d27f1521318a`, which is the file that the render wrote. Rare, for the engine
  refuses a master that exists.

## 4. The tests

902 pass, none fails, 45 are not asked, beside the old doc test. The folders of captures were set to
places that do not exist.

I put each cure behind a word (`mutate.py`) and took them out one at a time. MEASURED:

| Taken out | What fails |
| --- | --- |
| refusal of another format; refusal of a reason for no switch | `another_format_or_a_reason_for_no_switch_is_refused` |
| the line on steps left to others | `a_step_left_to_others_is_said` |
| **check of the stack** | `another_stack_is_refused_and_an_old_file_is_not`, and both whole-render tests |
| **no file for the unfinished master** | `the_desktops_unfinished_master_gets_no_file_beside_it` |
| the given kernels | both whole-render tests |
| writing the record; taking an old one away; the switch in a window; `files` in a fill | `a_restoration_is_taken_from_a_file_and_written_down` |
| refusal beside restoration off; refusal of switches of the design | `a_restoration_that_cannot_be_taken_is_refused` |
| the check before the first shot | both whole-render tests |
| the given kernels, in the big test on the processor | `a_render_given_its_own_restoration_writes_the_same_bytes` |

The two in bold are those that the record says were never shown failing. **Both do fail.**

`byte-freeze` changed in one way: the new switch is among the names cleared for every row. No row and no
hash changed (VERIFIED). With no captures here it rendered nothing, so its rows are not asked by me.

## 5. The reach, my own way, and the finished picture

    python -B reach.py ; python -B arr.py ; python -B finished.py ; python -B view.py ; python -B plain.py

My arrays of the author's two merges are the same bits as the author's (MEASURED).

**In a window.** A patch of one merge laid into the other, one restoration, scarab-3. MEASURED:

| Patch | Farthest px that differs in any bit | Farthest over a ten-thousandth of white |
| --- | --- | --- |
| 1 px, black | 18 px | 1 px |
| 64 px, black | 99 | 84 |
| 64 px, bright | 125 | 92 |
| 333 px | 141 | 101 |
| 333 px, bright | 135 | 101 |
| **control:** the same patches with a thousandth more lift in the kernels | 1152 to 1556, the window's edge | 773 to 1535 |

So the reach is local and the test can fail. The record's 104 px is what its patch gave, not a bound.

**In two whole renders** the claim is too strong. The glint layer measures the subject's level on each
whole render: 83.9 in the cure's, 80.0 in that of one exposure. The file does not carry it. One merge and
one restoration under those two levels: 1.9 % of px differ, all over the window, 715 px by over a
ten-thousandth of white, the most 0.0016 (MEASURED). Small, but not "only near where the merges do". The
window's proof cannot see it, for both its merges take the level of the window's record.

**"No visible gain" is right.** Own restoration against one for both, in the owner's finish, codes of 255
under the mask (MEASURED):

| | scarab-3 | scarab-2 |
| --- | --- | --- |
| middle, 99 %, most | 0, 2, 11 | 0, 2, 10 |
| over 2 codes | 0.31 % | 0.28 % |
| mean difference by colour, largest | 0.02 | 0.04 |

I cut my own places: where they part the most in one px and over 133 px, dense glints, and dark skin, at
1:1 and 3:1 (`crops/my-*.png`). I see no difference in any, neither gain nor harm. Fine detail in the
master is the same to four digits. In a hard display curve without the finish single glint px part by up to
113 codes, on 0.03 to 0.05 % of px over 8 codes.

The squares with hard edges in these crops are in both pictures alike. They come with the finish of a cut
place, not with this change (ARGUED: they stand still between the two).

## 6. Register and shelf

`test-shelf.py` passes. The shelf made anew has the same text. The switch is `not-cleared` and
`timed = false`, and the bench marks a render with it NOT CLEARED, NOT TIMED (MEASURED).
`check-defaults.py` finds nothing undeclared; its one complaint is an old entry. `test-bench-arms.py` and
`test-bench-finish.py` pass.

## 7. The old failures

    bash clip.sh 0a1d03718 head ; bash clip.sh 2821e1f69 base

MEASURED on both: clippy gives 8 and 34 errors in `strehl-cli` (42) and 25 and 3 in `strehl-core`. The
errors of `strehl-cli` are the same ones, by text and file. The doc test fails on the base as well, and
the format check complains of the same files. **None of them is this lane's.** The two counts that were
handed about are of two crates.

## 8. The script for the root

VERIFIED by reading only; not run in any form. It does what it says: it checks the program for the switch,
the restoration by hash, the cure's switches and the placement, and `--dry` returns before it writes. It
writes only under its own folder on G:. Two things to know:

- The restoration that it names does not say its stack, so the engine will write a NOTE and not check it.
- It sets no `LOCALAPPDATA` and no `TEMP`. Whoever starts it must.

Whether the new master passes that lane's gate is UNVERIFIED.

## 9. The three gaps

| Gap | True? | Whom it harms |
| --- | --- | --- |
| `render.fold` keys on the path, not on what is in the file | VERIFIED | whoever writes another file under an old name: the old render comes back as made before |
| an older program passes over the switch in silence | MEASURED | whoever sets `BENCH_PROGRAM` to an old build: the marks name the switch, the picture does not have it |
| a compacted stack is another stack to the file | VERIFIED | the owner's older stacks: a refusal, in words |

None harms a normal render. The first two should be mended before anybody works with it by the bench.

## 10. What I leave unverified

- Timing, and so whether it may ever ship on.
- The whole render of a real stack with the switch, and the root's gate.
- `byte-freeze` against real captures.
- The desktop by running it: read only.

## Slips of mine

- For a few minutes two of my jobs stood in the card's queue at once. I stopped my own outer script.
- My first run of the tests with cures taken out was too long for one turn at the card. I stopped it, my
  own programs only, and ran it in short parts.
- `whole.py` used one folder twice for the processor, so those rows are void; `last2.py` stands for them.
- One look over a shared folder of task output printed lines of other jobs. No transcript; nothing used.

## My two numbers

1. **508 lines by hand** (`wc -l` of my `.py` and `.sh`), 409 of them Python and 99 in the card's queue
   and the chains, against **21 places that call the bench**: 3 `finish`, 2 `made_stack`, 2 windows,
   8 `render.held`, 3 `render.identity`, 1 `start_from`, 2 of `closed` and `render.marks`.
2. **About 11 minutes** from the start to the first result that one command repeats: `refuse.py`.

## Second look

The branch at `c8fe5f8d3`, with the engine as of `10caf8005` (the two differ in the record alone, VERIFIED).
Main at `b7c4bd5f7` is merged in. Between main's program `6fb285dc6` and that main no line of the engine
changed (VERIFIED). My own release build is `bin/strehl-c8fe5f8d3.exe`, sha256 `2970ad459448`.

### Verdict

**MAY MERGE**, off and not timed as before. Every one of my first findings is mended, with a test that can
fail. Three small things are asked for next; none blocks:

1. `scripts/check-defaults.py` still says the sentence that was false (part 7). One line.
2. `given.asked` looks in every table of a recipe, so a note can cost a sound render (part 5).
3. No test holds the kernels' symmetry (part 2). The check itself works.

### 1. Off is main, again

    python -B win2.py off ; python -B last3.py ; python -B whole2.py

MEASURED. Finished light and merge, or master and photograph px, the same from main's program and from mine:

| Where | Settings | Card | Processor |
| --- | --- | --- | --- |
| scarab-3 | as filled; pits two-reads; without restoration; its own designed anew | the same | the same |
| scarab-2 | one exposure with whole differences | the same | the same |
| beetle | with a lent record; its own designed anew | the same | the same |
| dragonfly | with a lent record | the same | the same |
| drawn stack, whole | switch off | `f7283726b744` twice | `f7283726b744` twice |

Sixteen pictures in the windows, each with the bytes of the first look. Six more rows are refused by both programs in the same
words (`cmp.py`): the beetle and the dragonfly without a record, and the dragonfly designed anew. Card and
processor give the same bytes throughout. The files that a render leaves are the same as before.

A drawn stack large enough to have its restoration designed, the file of that render given back: the same master
and photograph on the card, by the lane's own test (MEASURED, `n4.log`). So a design of the real code passes the
bound in a whole render too.

With the switch on, the first look's bytes stand too: its own back, two kernels changed about, and the
drawn stack with a restoration given, plain and with pits (MEASURED, `win2.py on`, `last3.py`).

### 2. Each cure taken out

    python -B mutate2.py ; bash mutrun2.sh <name> ; python -B pymut.py

MEASURED on the drawn stacks of the tests. With nothing taken out all pass: 905, none fails, 45 are not
asked, beside the old doc test, which I did not run again.

| Taken out | What fails |
| --- | --- |
| 1. the whole bound; the sum alone; the radius alone; the lift alone | `a_restoration_that_cannot_be_taken_is_refused`, each at its own case |
| 1. **the symmetry alone** | **nothing** |
| 2. a file that names no stack | `a_file_that_names_no_stack_is_refused`, `a_restoration_that_cannot_be_taken_is_refused`, `a_window_takes_no_restoration_that_may_be_of_another_stack` |
| 2. a window that names no stack | `a_window_takes_no_restoration_that_may_be_of_another_stack` |
| 3. the hash of what was taken | `what_was_taken_is_noted_and_not_what_was_left` |
| 4. "in a copy" in the advice | `another_stack_is_refused_and_the_advice_harms_no_window`, and two more |
| 5. the engine's line with file and hash | `a_restoration_is_taken_from_a_file_and_written_down` |

In the bench, in a copy of `scripts/` (MEASURED). Every one makes `test-bench-given.py` fail: the refusal
itself; a line with any hash let pass; the lines not shown by `_run`, or by `render`; nothing asked in
`_run`, `render.fold` or `render.run`; the hash not noted by hand.

**The bound.** It lets every design pass that I could make, and it is not loose to no purpose.

- **Real ones:** seven sets in the kept windows' store, of radius 4 to 32. All pass. Sum off by 0.0000001 at
  the most, the same from both sides to the last bit, lift 3.28 at the most (MEASURED, `kern.py`, worked
  out apart from the engine).
- **Made by the engine's own design code:** 648 models, from a blunt lens to a sharp one, dim to bright, the
  narrowest target that the switch takes to the widest. All pass. The most lift is 8.11, over the cap of 8 in 12
  of them. So a bound of 8 would have refused real designs, and 10 has room (MEASURED, `sweep.log`).
- **Impossible ones are refused, each in its own words:** kernels that sum to 5, one lifting 14.5 times, one
  lopsided by a thousandth, and the torn, cut, empty and out-of-range files of the first look (MEASURED).
- **What it cannot see:** a flat blur of 9 by 9 px in place of the red kernel sums to 1 and passes. The
  record says that a wrong set within the bound passes.

### 3. The consequence

**Refusing is right.** The harm that it stops is a picture that looks restored and is not. What it costs is
one copy with one line. All windows kept today are of that older kind.

- **The words are plain where a user meets them:** what is wrong, why nobody can tell, and what to do. The
  window's refusal names `--measured`; in the bench the word is `measured=`, which the record says and the
  message does not.
- **The advice is safe and it works.** I followed it for scarab-2 with scarab-3's restoration: a copy of
  each, one name in both. The result has the bytes of the first look, card and processor. One copy alone is refused.
  The windows stood as they were, and finish as before (MEASURED).
- **A window's own record** is taken in its own window with no name needed (MEASURED).
- It rests on the user's word. A copy with a false name passes, as it must.
- One corner: a file that bears the window's own key and names another stack is taken in a window that
  names none (MEASURED). Only a hand can make such a file.

**With the switch off nothing on main changes or fails.** Part 1; 905 tests; `test-bench-arms.py` and
`test-bench-finish.py` pass (MEASURED), and gained this branch's own cases only. No page, example or script on main sets the
switch, for main does not have it (VERIFIED by search). The scarab's kept records are read as before.

### 4. Can a program pass that did not take the file?

The line stands after the filter has run with the kernels of that file, and holds the hash of the very bytes
that were parsed (VERIFIED). I found no way for this engine to say it without having taken the file.

MEASURED, main's program on a drawn stack: a fill under the switch is refused by the bench, and refused again
at the second call, so the window that it left is not picked up. By `--set` main's program stops by itself,
for it does not know the name. So it does by a recipe (first look).

**The roads round it** are all in `render.run`, the call for any heavy job (MEASURED with a made-up old
engine): it looks for the switch in `env` alone. The switch in the words of the command, or in a recipe
named there, is not asked about; an old engine refuses both by itself, so no harm today. A program whose file name
lacks "strehl" is not asked either, and there an old engine would pass in silence. `window`, `finish`,
`arms` and `render.fold` have no such hole.

### 5. `render.py`

Three places changed. `run` asks for the switch before the job and looks for the line after it. `fold` does
the same, and a render without the line is kept as `.failed-`, with no master named. `_made_by_hand`
writes `restoration_sha256`. The key of a render and the name of its folder did not change, so renders made
before are found as before (VERIFIED).

The rule on caches is not kept by this branch alone: `fold` still knows the file by its path. Another
content under the same name gives the old render back, and nothing is said, for the question is put only
to a render that is made now. The record says so. `impl/tb-wholejobs2` cures it: its key holds the hash of
every file that a switch or a recipe names (VERIFIED).

**Where the two meet.** Four places: the imports at the head; `run`, where that lane changes the two lines
between this lane's first and last; the head of `fold` and its key; the lines round `watched` in `fold`,
some twenty above this lane's `_took`. Git merges the two trees with no conflict, and in the merged tree
`test-bench-given.py` passes (MEASURED, at `5e00c12fb`). `test-bench-whole.py` and `test-bench-p1.py` of the
merged tree were cut off by my own limit of time with no failure up to there: UNVERIFIED.

**A false alarm.** `given.asked` looks for `restore_from` in every table of a recipe. A note under `[owed]`
with that key, or a reason in `[merge.why]` for the switch where it is not set, counts as a file. Then a
sound render is kept as one that failed (MEASURED on the function, not on a render). It should ask
`[merge]` and the engine's settings only. Rare, and it errs to the safe side, but the render is lost.

### 6. The sets

`test-bench-given.py`: 4 tests, none skipped, no program wanted; it makes its own. `test-shelf.py` passes, and
the shelf's copy of the register is the same file, byte for byte. MEASURED.

### 7. The sentences

- **Register and shelf:** true now. "A little everywhere" is meant as "all over the picture": 98 % of px do
  not differ at all. With the glint layer off they do not differ far from their merges.
- **Record:** true, with one reserve. The 1.9 % and the 0.0016 are my figures from one window (scarab-3) and
  one pair of levels. They are no bound for a whole picture or for another beetle.
- **Record, "nothing wrong passes in silence":** too strong. A wrong set within the bound passes, as the
  record itself says in part 2, and so does another content under an old name (part 5 above).
- **`scripts/check-defaults.py` still has the false sentence** in the note of the switch: "so that they
  differ only near where their merges do". One line to mend.

### 8. The script for the root

VERIFIED by reading; not run in any form. The copy that names the stack goes to
`G:/strehl-work/tb-engine-recipe-whole/restoration-<hash>-named.json`, inside the script's own folder and
under a name from the hash of its source. It is written only in a real run, after the locks are checked;
`--dry` writes none, and then the switch that it prints names a file that is not there yet. It names the stack
from the shots' names and sizes, which it lists and does not open. It still sets no `LOCALAPPDATA`,
`TEMP` or `TMP`; the record and the script's head now say so. With these set I find nothing that it writes
outside.

One thing to know: it says on its own word that the record is of that stack. The window lies in the same
store as the list, and the record's kernels give the cure's master in that window (the lane's figure).

### Left unverified

Timing. A real whole render with the switch, and the root's gate. `byte-freeze` on real captures. The
desktop, not run. The merged tree with `tb-wholejobs2` beyond `test-bench-given.py`.

### Slips of mine

- I put the cures behind a word while my release build was still at work, and took them out again at once.
  No crate of this repository had begun to compile then (`rel2.log`), so the build is of the clean source.
- Two builds of the tests failed for want of files in my sparse checkout. None is a finding.

### My two numbers, second look

1. **232 lines by hand** in the second look, 740 in all, against 9 more places that call the bench: 1
   `made_stack`, 1 `window`, 3 `finish`, 1 `identity`, 2 `render.run`, 1 `_run`.
2. **About 2 minutes** from the start to the first result that one command repeats: `test-bench-given.py`.

## Third look

`dd47e97d3`, with main `e5c4661d1` merged in.

### Verdict

**MAY MERGE `dd47e97d3`**, off and not timed. The engine source that I built and tested is that of the head, and
main's `e5c4661d1` is in it. I found nothing left to mend.

### 1. The source

VERIFIED with `git diff --stat`:

- `1ec69a7cf` to `dd47e97d3`, crates, `third-party`, `Cargo.lock` and `Cargo.toml`: empty. The record alone
  changed.
- `e5c4661d1` to `dd47e97d3`, the same places: 13 files, all in `crates/strehl-cli`, all this lane's.
- **No file was changed by both lanes**, in the whole tree. Main's round lies in `strehl-edit`, `strehl-ui` and
  `strehl-cli/src/develop_cmd.rs` (two lines on Relief), and this lane touches none of them. So there are no
  meeting lines to read.
- Against `c8fe5f8d3` this lane's engine source did not change. A test did, `tests/pits-whole.rs`.

### 2. The programs

    bash pair.sh e5c4661d1 ; bash pair.sh dd47e97d3

Each from a detached, clean checkout, through the builders' queue, release, one target folder. In `bin/`:

| Program | sha256, first twelve | It names |
| --- | --- | --- |
| `strehl-main-e5c4661d1-46d5f1ae342b.exe` | `46d5f1ae342b` | `e5c4661d171f` |
| `strehl-history-main-e5c4661d1-e6e6663141fa.exe` | `e6e6663141fa` | no commit |
| `strehl-dd47e97d3-dded9f58358b.exe` | `dded9f58358b` | `dd47e97d3710` |
| `strehl-history-dd47e97d3-e6e6663141fa.exe` | `e6e6663141fa` | no commit |

The two history programs are the same file, for nothing under it differs between the two commits.

### 3. Off is the new main

    python -B win3.py ; python -B drawn3.py

MEASURED, switch unset. The rows are those of the second look: the four kept windows, 22 rows, of which 16 are
pictures and 6 are refused.

- **The head is the new main:** the same bytes of light and merge in all 16, the same words in the 6.
- **The new main is the older main `6fb285dc6`** in the same rows, to the byte. So the history lane changed
  nothing that these windows show. They do not ask about Develop, the desktop or the history.
- Card and processor give the same bytes.
- **The drawn stack, whole:** older main, new main and head give master `f7283726b744` and photograph px
  `f2913c2f17f3`, card and processor. Its single shots: `a60024d1bb2d` and `fa09171264e7` from new main and head.
- With a restoration given, the head gives `30ff36300fd3`, as in both looks before.

### 4. The three leftovers

    bash sym3.sh ; python -B pymut3.py

MEASURED, each fails without its cure and passes with it:

| Taken out | What fails |
| --- | --- |
| the symmetry check in the engine | `a_restoration_that_cannot_be_taken_is_refused`, at "not the same from both sides" |
| every program is asked | `test_the_name_of_a_program_does_not_let_it_off`, by the environment and by `--set` |
| the words of the command are read | the same test, by `--set` |
| only `[merge]` and `[engine.settings]` count | `test_a_note_in_a_recipe_is_no_switch` |

### 5. The sets on the head

MEASURED, with both folders of captures set to a place that does not exist for the first:

| Set | Result |
| --- | --- |
| `cargo test -p strehl-cli` | 905 pass, 45 not asked; the old doc test of `Command::Stack` fails, as on main |
| `test-shelf.py` | 66 pass; the shelf's register is the engine's, byte for byte |
| `test-bench-given.py` | 6 pass, none skipped |
| `test-history.py`, `BENCH_HISTORY` my build of the head | 71 run, 1 skipped, none fails |
| `test-bench-finish.py`, `BENCH_PROGRAM` my build | 15 run, 1 skipped, none fails |

### 6. The sentences

Both true now (VERIFIED).

- `check-defaults.py`: "Two whole renders still differ a little all over the picture, for each measures the
  level of its own glint layer."
- The record names what is refused and, beside it, what is not checked: the lens, a name written by hand, and
  other content under an old name. It says too that the 1.9 % is of one window and one pair of levels.

### Left unverified

As in the second look: timing, a real whole render with the switch, `byte-freeze` on real captures, the desktop.
Of the history lane I read no more than where it meets this one.

### Slips of mine

- My first build script made an empty `build.rs` in `strehl-edit` by a careless `touch`, and that build failed.
  I took the file away and built anew from a clean checkout; the script now refuses one that is not clean.

### My two numbers, third look

1. **68 lines by hand** in the third look, 808 in all, against 2 more places that call the bench: 1
   `render.held`, 1 `render.identity`. The windows went through the script of the first look.
2. **About 2 minutes** from the start to the first result that one command repeats: `pymut3.py`.
