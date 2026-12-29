**MAY MERGE, after the delta of round five** (`fc18dc9cd`): its heading stands last. Round five itself
said NOT YET (`4997adae1`), for two roads that are shut now.

Round four said: a folder of shots can still be written into, and one road deletes them. Six short mends
are owed.

# Review of whole jobs, round four (`impl/tb-wholejobs4` at `87dcf5863`)

By the reader of the rounds before, who did not write it. Made stacks, made engines, made folders and
planted faults only. MEASURED here unless a line says otherwise. The probes lie in `round-4` beside this
file; `env.sh` says how they were started. No program was ended that the probes had not started
themselves.

| Pass line, fixed before | Result |
| --- | --- |
| A. No road among shots after at least twenty tried | **not met**: 147 tried, 12 lead there, in 8 ways |
| B. Each named test fails on a fault that the reader plants | met: 24 of 26 plants are caught, and the two that are not are small |
| C. p1 with a program, whole, twice | met: 70 ran, none failed or was skipped, both times |
| D. The class `Turns` 200 times beside a load | met: 200 of 200 |
| E. First screen 45 lines, no kept question answered worse | met |
| F. Nothing in the diff weakens a guard | met but for road 1, which is new in this branch |

## 1. The roads among shots

`roads.py`. A road is one way to name a place, or one thing that happens meanwhile. On each, up to six
calls were made: a window, a render, `run`, `attend`, a small hold and a whole turn. Before and after
each call all that lies among the made captures was compared by name, size, time and what it holds. That
is 708 calls.

**Shut, and well shut.** 22 spellings of each of the four names and of `out=`, `trace=` and `store=`: a
junction to the folder, above it, below it, and to another junction; a short 8.3 name; other capitals; a
dot or a space at the end; `\\?\`, `\\.\`, `\\?\UNC\`, the network by name and by number; a path that
climbs; doubled slashes; relative to the folder and to the drive. All were refused before anything was
written; for a folder that holds a capture folder see 5 and 7. So were junctions inside `BENCH_HOME`, `BENCH_LOCKS` and `BENCH_STORE`, for `apart` looks at
what those folders hold. So were a log whose name climbs, a stream behind a colon, and temporary files
that lie there. Not tried: a drive letter made by `subst`, for that would change this PC for everybody.

**Open.** The worst first.

1. **A render's own note can have a capture deleted. New in this branch.** `finish` reads `work` out of
   `ended.json` and `put` calls `shutil.rmtree` on it. With `work` set to a capture folder the same call
   deleted both shots and the folder, said nothing, and gave a good render. Nobody writes such a note by
   accident. But this is the one delete in the file whose target comes from a file, and what it takes
   cannot be had again. Mend: `work = home() / 'work' / part.name`, which is how it was made, and no
   such row in the note.
2. **`real-fill.py --store` makes a folder `home` in a capture folder, and then refuses.** So with
   `--trial`. Where the store holds a capture folder, `home` comes to lie beside it, and with `--trial`
   a whole made stack too. The script makes the folder before anything has asked `places`. Mend:
   `whole.places()` before that line. On main too.
3. **A label in `stacks.json` that is a path.** `render.fold` joins it: `out / label / name`. A full
   path takes the place of `out`, and one with `../` climbs. With the folder of the shots as its own
   label the whole render came to lie among the shots: master, log and record. The capture was then seen
   to have changed, so it was called failed, and it was left there. Such a label is an easy thing to
   type. Mend: refuse a label that is not one plain name, or ask `closed.refuse(place)`. On main too.
4. **`render.run` does not look at the command.** `strehl stack ... --out <a file among the shots>` was
   written there, and so was a settings folder named by `env=`. README-recipe says "It never writes into
   a capture folder", and `run` is one of its two calls. `options()` in the same file knows which
   options of `stack` name a file. Mend: for a command that `_stack_of` knows, refuse such a value and
   each path in `env`; or say in the manual that `run` looks at its own log alone. On main too.
5. **`window(store=...)` is judged once in a process.** `closed.folder` keeps its answer. A store that
   was good and became a capture folder afterwards had a whole window laid into it: 4 files. Only then
   was it refused. `places` looks at the four names afresh, and not at `store=`. One that holds a
   capture folder is taken as well. Mend: `_reads.apart(store, 'store=')` before a fill. On main too.
6. **The figures of a job are laid where `BENCH_MEASURED` says at its end.** Set to a capture folder
   while the engine ran, it had them laid among the shots: `learn` asks `_folders` again and looks at
   nothing. The same holds for a folder that becomes a capture in those hours. It is the road that this
   round set out to shut, at the other end of the job. Mend: `apart(folders[0], ...)` in `learn`, just
   before it makes the folder, and no line written where that refuses. On main too.
7. **A small hold asks `closed.folder` alone.** So a lock folder that became a capture has a `queue`
   made in it, also through a junction called `queue`. One that holds a capture folder has it beside
   that. The record says that small jobs do not look; README-recipe says that the four names "are
   refused", without that word. Mend: say it there.
8. **A hard link.** Where the file of the measured runs is a hard link to a shot, a line is added to the
   shot. No path tells. Nothing is asked for this one.

**The mends were tried** (`mended.py`), in a copy, a line or a few for each. All 147 roads were gone
again: only the hard link and the small holds still lead there. The whole set passed on the copy (100)
before the mend of road 6 was in it, and was not run again after. They are a sketch for the author, not
a text to take over.

The first run of `roads.py` did not see road 6: its made engine ended too soon to have figures. It takes
longer now.

## 2. The reader's own faults, and the tests

`plants.py`: 26 breakages, each in a copy, each with the one test that should see it.

- **A finished render is never deleted**: thrown away when it cannot be written up, kept only where the
  fault was no want of memory, its note taken away too early. All seen. So were "the shots are not asked
  for" and "no lock round the writing up", by the two tests beside it.
- **No memory to start a program**: the number 1455 not known, and the plain error let through. Both
  seen.
- **What is kept and cannot be read**: a denied record, a denied note. Both seen.
- **A name written by numbers**: no pairs of numbers, no capitals. Both seen.
- **No folder among shots**: folders below, only the first of four names, the look after the folder is
  made, no look in `run`. All seen.
- **The child of p1**: with a real child left alive, the test fails, for a stop and for an end, in each
  of its ways. So the new probe has not gone blind. That a number came back is a sound reading of the
  old failure, and stays ARGUED.
- **p1 on its planted clock**: a shortage not forgotten, sent back after 10 seconds, never sent back,
  one try for a new file. All seen. The tests that moved from real seconds still ask what they asked,
  now with the bench's own 90 seconds. None was emptied.
- **`with-a-program.py`**: starts after a minute all the same, looks at the room once. Both seen. **Two
  are not seen**: the flag looked at before the first set alone, and the promised memory not asked. The
  code does both rightly; a flag that comes between two sets, and a `room` that differs from
  `available`, would close that.

`quiet.py` runs the script itself with `--no-wait` against made lock folders. It ends with 3 for the
words of the room guard and for an empty flag, and leaves the flag. `sweep` takes no flag but one that a
dead job of the bench wrote. Within a set no flag is looked at, and the head of the script says so. The
two sets that put `BENCH_LOCKS` away go on to their end beside a new flag. That is a limit, and no
breach of what it says.

## 3. Squeezed

| Set | 5 GB said to be free |
| --- | --- |
| p1, no program | 70 pass, 35 of them skipped |
| m1, no program | passes |
| guards | **one test fails now and then** |

`Guards.test_a_stopped_export_leaves_no_file_under_its_name` failed in the set at 5 GB, and once in two
alone at 9. So 40 runs were made at 9 GB: 9 failed, and 21 of 40 on main. With the true memory none of
40 did, on either. Its child runs `develop`, and `pace.py` ends that engine when under 10 GB are free.
Whether the made engine has written `started` by then is a race. So "guards, 9 GB free: 64 pass" was
luck. It is no worse than on main. Mend: tell that child of 64 GB, as the set now does for the study.

p1 and m1 set the free memory to 64 for the whole set. With a real engine nothing then ends it for want
of memory. m1 looks once at the start. p1 looks nowhere, and only `with-a-program.py` does it for it.
ARGUED to be harmless, for p1's pictures are small.

## 4. The sets at the head

Without a program: whole 100, guards 64, p1 70, m1 43, env 18, given 6, bench 27, help 81. All pass. The
guards need the folder `finishes` in a sparse checkout.

`asked.py` on main and on the head: 572 kept questions, 531 answered well on both, and not one with
another first, second or third call. The first screen has 45 lines and is the same to the letter.

**With a program** (`f09ec43b3`, `de6b1b86df55`), by `with-a-program.py` of the head. Both runs of p1
ran beside the 200 of `Turns`. The second took six times as long as the first on a PC that others used,
and passed all the same:

    well    test-bench-p1.py: 70 ran, 0 failed, 0 skipped
    1 of 1 sets well
    well    test-bench-p1.py: 70 ran, 0 failed, 0 skipped
    1 of 1 sets well
    well    test-bench-m1.py: 43 ran, 0 failed, 0 skipped
    1 of 1 sets well

**`Turns`** (`turns.py`): 200 times, eight at once, beside four loops on the same eight cores. No
failure. One took from a minute and a half to nine minutes, so real seconds have gone from it.

## 5. Owed

Before the merge: 1 to 6 of section 1, each with its case in
`test_no_folder_of_a_whole_job_lies_among_shots`. Where 4 is only said in the manual, that is enough.
May follow: 7, the guards' race, the two tests of `with-a-program.py`. `pysets-program.sh` in the root's
folder goes into the root's checkout before it starts, so it asks main and never the head that is named
to it. The runs here called `with-a-program.py` of the head.

# Round five (`4997adae1`)

**NOT YET.** Two short mends are owed. All six roads of round four are closed.

The head read is `4997adae1`. The probes lie in `round-5/`. All ran on made stacks in a folder of the
reader's own, and what is said here ran on that commit unless a line says otherwise. The programs are
the pair built from `a188c6613` (`f8a038e73580`, `4e1f5a205bce`), whose `crates` are the head's.

## 6. The roads

**The 147 of round four** (`roads.py`): 708 calls, none wrote, changed or deleted among shots or beside
them. MEASURED. One probe read a row that `ended.json` no longer has; it builds the path itself now.

**65 new ones** (`roads5.py`). A shot was never changed or deleted by any. Three kinds wrote a new file
in a folder of shots or below it:

1. **`run`, `--out` behind an option whose value may be left out.** `strehl stack ... --photometric
   --out <in a folder of shots>` passes. `refuse_writes` takes `--out` for the value of `--photometric`,
   and then no longer sees the path. With the true strehl: `--out` alone is refused, `--photometric on
   --out` is refused, and `--photometric --out` is started. The engine reads it as "on" and as a place
   to write (VERIFIED by its log). It then stopped, for the made stack has no background to fit. That a
   real one ends with a picture among the shots is DERIVED. The manual says that `run` refuses this.
2. **A folder of shots that cannot be listed counts as none.** `is_capture` gives False for every
   `OSError`. The planted errors were "access denied" and Windows' 1450, no memory. Then a folder below
   the shots is taken for `BENCH_HOME`, `BENCH_MEASURED`, `out=` and `trace=`, and is written into: 10
   calls of each kind. `closed.discard` deletes such a folder too. It takes a person who names a place
   below shots, and a bad moment. This PC has had such moments.
3. **A settings folder in `env=` by a plain name**, with `cwd=` above the shots: `LOCALAPPDATA=<name>`.
   Without a slash it is not asked. Far-fetched, and the same line mends it.

Options that strehl does not know, or before the word `stack`, passed too. The true strehl refuses each
of them, so they are no roads.

**The mends were tried** in a copy (`mend5.py`). An option is not taken for a value. What is there and
cannot be listed is refused. A name in `env=` that is a folder is asked. All real roads above are shut
then. But mend 2 as tried is **not ready**. It breaks
`test_a_render_that_has_ended_well_is_never_deleted`: where memory is short at the end of a render, the
bench may then not write its own mark beside the master, nor give the lock back. A refusal that is also
an `OSError` cures the lock and not the mark. So the end of a job needs patience, or the judgement that
it made at the start. The other 114 tests and the 64 of the guards pass with the mends.

**The three open roads may stay.** `run` with another program: nobody can know its words, and the manual
says so. `run --out` beside shots: a person's own word, and no shot is hurt. A capture two levels below
a bench folder: names are the bench's own, and a delete looks at every depth. None must be shut for
fills.

## 7. `closed.discard`

20 cases (`discard.py`). It kept its hands off a link, a path that climbs out, `.`, a dot at the end,
other capitals, `\\?\`, and a file. Links and hard links inside went, and what they lead to stayed. A
folder that becomes a link after the look stays or loses the link alone.

Two things pass, and both may stay. If the folder **above** becomes a link to captures after the look, a
capture of the same name is deleted. If a shot arrives after the look, it goes with the folder. For 200
files the look took 2 ms and the delete 14 to 20. Both need somebody at work inside the bench's own
folder in that moment. The third is mend 2 above.

## 8. The engine that is left alive

The bench was ended by `TerminateProcess` and looked for ten seconds later (`kill.py` and its two
forms): from the call that makes the engine to 400 ms after it, in the very next line, and from outside.

| Engine | Moments | Left alive |
| --- | --- | --- |
| made, holds its stack for ever | 31 | **0** |
| the true strehl on the made stack | 15 | **0** |
| control: put into its job 20 ms late (on `fd4a0055c`) | 2 | 2 |

## 9. A set of main that failed once

`test_one_that_hangs_while_it_sweeps_ends_nobody`, last line: the dead one's sign still stood. The guess
was that the lock `.sweep` was not free yet. **It is not that** (`swept.py`). Let go and taken at once,
beside eight busy loops, it was free at the first try 5000 times of 5000.

The test failed for the reader once in 1900. There `_left` said "not left behind" at both sweeps, and
the lock was never asked. The test writes `born <number> 17.5`. So every program on the PC that began
after 1970 counts as its child if a long-dead parent of it had the same number. 43 such numbers were in
use. With one of them the sign stood after three sweeps; with a true time of birth it went at the first.
That the one failure had such a number is DERIVED: it was not written down in that run.

So it is a test by luck, and no matter of the wait. Mend: the true time of birth in the test, and a
second case with such a number. No made clock is needed.

For the product: a sweep that is refused waits ten seconds and not .2, and everyone who waits sweeps
again each second. The dead one's watcher takes the sign down by itself, without `_left`. Without a
watcher and with nobody waiting, a dead sign stands until the next job of the bench begins, and that one
sweeps first (all READ, not run). It can stand longer in one case: the dead one's number went to a second program, that one
started a third and ended, and the third lives on. DERIVED, very rare, no bar.

## 10. The rest

- **Tests** (`plants5.py`): 14 new breakages of the reader's own, 12 caught. **No test holds the second
  look at the store when the turn of a fill has come.** Without that line a folder `fill-...` is laid
  among shots that came meanwhile; with it nothing is (`late.py`). The other one not caught is the same
  line for a render, and there a second refusal stands behind it. Of the 26 of round four, 23 still fit
  and all were caught.
- **The stopped export** at 9 GB: 40 runs, none failed. Round four had 9.
- **`real-fill.py --dry`.** Its sum is right: 131 planes x (2592 / 2 + 1000)² x 29.5 bytes is 20.4 GB.
  Five kept windows of large stacks hold 28.8 to 29.7 bytes a sample and plane (MEASURED). The engine
  begins at a multiple of 128, so 18 to 19 GB is what will lie there. With `--window` it counted the
  planes of a made window well. That a place this wide takes no more memory than 34 GB is UNVERIFIED:
  the forecast does not ask for the size. The watch at 3 GB stands behind it.
- **A recipe beside a render**: a real folder `recipe` is left out, a file or a link counts. Caught when
  broken.
- **The merge with main** (`lostlines.py`, `names.py`, and `pace.py` read whole): no other lost line
  that matters. Of 3155 names that one file asks of another, 13 seem missing, and each is a local
  variable of the same name, or a property.
- **The stack recipe's guard.** On `fd4a0055c` a tool could start a program unheard, by the calls that
  `pace._job()` gives back. On `4997adae1` the hook hears it (`way10.py`). A tool that calls itself
  `bench.pace` still passes: ARGUED, and only on purpose.
- **Tests that were changed**: none asks less. Nothing in the diff weakens a guard.

## 11. The sets

Without a program: whole 115, guards 64, withstack 101 (1 skipped), help 97 (65 skipped), asked 31 (1
skipped), p1 70 (35 skipped), m1 43 (21 skipped), given 6. All pass.

With the pair, by the head's `with-a-program.py`: p1 70, twice; m1 43; withstack 101; help 97. None
failed, none was skipped.

`Turns` 200 times, eight at once beside four loops: no failure, one took 79 to 94 s. The first screen
has 45 lines and is main's to the letter. 572 kept questions: 542 answered well on main and on the head,
none answered otherwise. `asked.py taken`: "None lost". `with-a-program.py` starts nothing under a flag,
whatever the flag says.

## 12. Owed

Before the merge: mends 1 and 2 of section 6, each with its case; 3 goes with them. Mend 1 is short,
and the manual is untrue without it. Mend 2 needs thought, and takes a person and a bad moment to
matter: the root may put it off, and then the manual says so. May follow: the test of section 9, and a
test for the second look. Before places open: nothing more in code. The first fill is the attended one,
with 45 GB of room and 25 GB of disk, and its peak goes into the table for a place this wide.

Slips of the reader: some small helper scripts ran without the memory guard and one without a look at
the flag. No flag stood. Five queues of the reader's own were ended by their task number.

# Round five, the delta (`fc18dc9cd`)

**MAY MERGE.** Both owed roads are shut, and nothing new stands in the way. Read against `4997adae1`,
with main's part set aside. The programs are the pair built from `9deea64dc` (`601092e1eed1`,
`843d072783bd`). Made stacks and made folders alone.

## 13. `run`

With the true strehl `--photometric --out <among shots>` is refused now (MEASURED). `roads6.py` walks
the engine's own lists: `--out=` behind each option, under both names of the command; an option twice,
first mine and first theirs; an empty value; negative numbers; `@file`; a relative path; each switch of
the register that names a place, five ways each; `--set`. All were refused, or wrote where they may. The
engine has no response file and guesses no short form of an option (READ).

One call wrote there: a switch that nobody registered, with a plain file name, and `cwd=` in the folder
of shots. The switches with such names that the register lacks belong to tests, to the desktop or to the
capture program (READ). So `strehl stack` reads none, and it is no road.

## 14. Who cannot look

14 numbers of Windows, a `MemoryError`, and a folder that is listed while its names cannot be asked were
planted at a folder of shots, and a place below it was named. **13 of the 14 are refused, and both
others.** Number 53, "the network path was not found", is not: Python calls it `FileNotFoundError`, so
it means "nothing there". It takes a capture on another PC, a place named below it, and a network that
fails at the look and is back for the write. It may follow: `_look` should take 53, 67 and 15 for a
refused look.

Every `except OSError` of `closed.py` and of its callers was read:

| Where | On an error |
| --- | --- |
| `_look`, and so `is_capture`, `listed`, `refuse`, `safe`, `_by_another_road`, `apart` | refuses |
| `may`, `discard`, `_within` | does not delete |
| `_register` | raises; empty only where there is no file |
| `render.options` | no list; then each value that is not a folder counts for a place. `--out` and `--window-store` were still refused |
| `pace._gate` | does not sweep, and comes again |
| `pace._read`, `_since`, the trace, the figures, the ledger | writes nothing, or takes the file for unread |
| `fold`, `_fill` after the engine | keep what was made and name it |
| `os.path.islink` in `discard` | says "no link". `shutil.rmtree` asks once more and refuses a link |
| `withstack_make._shots_in` | **says "no shots"**, see 18 |

None is on the letting side but the last.

## 15. The one act where nobody can look

**It may stay.** `_mark` compares the number of the disk and the number of the file with what it noted
before the engine began. `marked.py`, with the look refused each time:

| What stands there | What happens |
| --- | --- |
| a link to shots, with another's file of that name | refused |
| a copy with the same words and times | refused |
| another's `ended.json` beside it | Windows refuses, nothing is written over |
| the folder is a link to shots, and the job's own file was moved or hard-linked there | that file gets its name there |
| the folder becomes a link to shots with another's file, between look and name | that file gets the name |

20000 files made one after another by one name had 20000 numbers. In no case was a shot touched, for the
one thing done is to call a `begun.json` `ended.json`. The next call believes it only where key and
shots agree. The last two rows need somebody who plants a `begun.json` among shots. The other choice
loses a render that ended well.

## 16. Shots that come during a job

The three lines of `roads5.py` are what the author says. In one the options stand before `stack`, which
the true engine refuses. In the trace's the only new file is the shot that the probe laid. In the fill's
the engine was already writing its window when the shot came: the window stays, the shot stays, and
nothing of the bench is written after that. **A shot that comes during the job may stay a road.** Nobody
can look at every moment, and no shot is lost. The delete of 2 to 20 ms stays as ruled in section 7.

## 17. The rest

- **The 147**: 708 calls, none among shots or beside them. The 65 of round five: 284 lines, three wrote
  there, see 16.
- **`discard.py`**: as in round five, but a folder below one that cannot be listed stays now.
- **Breakages** (`plants6.py`): 20 of the reader's own, 18 caught, the two free ones of round five among
  them. Two are not. A store that cannot be listed and counts as empty (`listed`): `refuse` looks at the
  same folder a moment before, so that is a second line of defence. And a register of switches that
  cannot be read and counts as empty: the code raises there, and **no test holds it**. A test may
  follow. A 21st, a mark that would write over another's `ended.json`, was not run, for the PC was
  needed.
- **Left alive**: 0 of 31 with the made engine, 0 of 15 with the true strehl.
- **The test of section 9** writes true births now. The author's own count, 11 of 8497 with a birth of
  1970 and none since, fits the cause named there. That it was the cause of the run on main stays
  ARGUED.
- **The merge.** `pace.py` was read whole again. What meets there is `Started`: main's watching thread
  and the birth in the job. The thread asks the job and is joined before the job is closed; without a
  thread the program still ends with its block. Of 3362 names that one file asks of another, the same 13
  seem missing, and none is.

## 18. The sets

Without a program: whole 127, guards 64, withstack 101 (1 skipped), help 97 (69 skipped), asked 31 (1
skipped), p1 70 (35 skipped), m1 43 (21 skipped), given 6, near 73, env 18, bench 27. All pass.

With the pair, by the head's `with-a-program.py`: p1 70, twice; m1 43; withstack 101; help 97. None
failed, none was skipped.

`Turns` at the same load as before: 160 runs, none failed. It was stopped there, short of 200, for the
PC was needed. On `4997adae1` it was 200 of 200. The first screen has 45 lines and is main's to the
letter. 586 kept questions: 555 answered well on main and on the head, none answered otherwise.
`asked.py taken`: "None lost".

`_shots_in` in `withstack_make.py` says "no shots" to every error. **It can wait** for its own lane.
Main has it already, this branch makes it no worse, and the calls of whole jobs ask `closed.py` first.
It should be the next thing there, for that recipe writes inside a stack.

## 19. Owed

Before the merge: nothing. May follow: number 53 and its like, a test for a register that cannot be
read, and `_shots_in`.
