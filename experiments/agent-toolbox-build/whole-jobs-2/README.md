# Whole jobs that start on this PC

The second round of the jobs that read a whole stack: a new window and a whole render. The first is in
[whole-jobs](../whole-jobs/README.md). Real use had shown three gaps. With the defaults such a job
never began on this PC. One variable set two things. And the keeper of the PC had to write a waiter of
his own. Python only, nothing in the engine.

The first version was read by somebody else and sent back for two faults: it learned from a run that
had read a part of a stack, and it forgot another program's burst after five minutes. This is the
version after that reading.

**The newest state is in [Round six](#round-six).** Where it changed something above it, the older section says so.

## What it does now

| | Before this round | Now |
| --- | --- | --- |
| The forecast | A table for all stacks | What this very stack took in the same kind of job, never under 24 GB. Else the table |
| What must be left over | 8 GB always | 15 GB to start at once, 11 until round six. Or 3 GB, after half an hour, and the whole largest burst within it. Since round six at a sparing pace then |
| To name the figures | `BENCH_NEED_GB`, for two things at once | `BENCH_ROOM_GB` and `BENCH_FREE_GB`, one each. Under the forecast only with `anyway` |
| What became of it | The log | One line: how it ended, minutes, wait, peak, least room, seconds with another program back |
| The wait | Without end | `attend(job, hours)` ends it, waits for a build to rest, obeys a stop file, keeps a trace |

**No job needs `attend` to wait well.** The rule and the line are in every whole job.

## The forecast that learns

- A run that ends well leaves its peak and its minutes in the folder `measured`, in the lock folder of
  the PC. All lanes share it. Without a lock folder it lies in `BENCH_HOME`, else in `BENCH_STORE`. A
  file names its stack by a fingerprint of names and sizes, never by its folder.
- A run counts for the same stack and the same kind of job. The kind is: a fill or a render, the very
  program, its arguments, a second read of every shot, card or processor, how hard it works, and for a
  fill the size of the place.
- **The arguments count.** A run with `--limit 8` reads eight shots. Its small peak was taken for the
  whole stack's, and the next whole render asked for 10 GB and began with 14. Found by the reader.
- **No forecast lies under 24 GB**, whatever was written down. That is the least that any whole stack
  took. The table's own figure, 34 for a capture with shorter exposures, would be safer still. But
  then a stack could never earn a lower one, and there would be no use in learning. ARGUED.
- **The program counts**, for a build once took 31.2 GB on the processor where the one before took
  24.3 for the same stack (tables of the integration rounds c22 and c23).
- **A fill is not a render.** It keeps a window as well. Until round six a measured render was not taken
  for the forecast of a fill. For a program with the memory cuts it is now, with the 2 GB. ARGUED.
- Other switches do not count. Eight of them at once made 30.7 GB of the green scarab, and the default
  had made 30.7 to 31.2. A switch that takes more than 2 GB is not known, but for the second read.
- The forecast is the greatest peak and 2 GB. **The 2 GB** are the spread between runs of one stack:
  0.1, 0.1, 0.3, 0.3, 0.5 and 1.8 GB for six stacks, two to four runs each on the card, by two builds.
  MEASURED earlier, gathered here from the committed records. With so few runs the true spread may be
  larger.
- It is never more than the table's figure, unless the stack itself took more. One stack did: 34.6 GB,
  where the table says 34.
- A run that was ended is no measure of the whole, but had come so far at least. That counts.

## How much spare is right

**3 GB, and as much again as others took and gave back at the most within the last half hour.** Before
it has looked on for half an hour it starts only with **11 GB** (15 since round six): the 3, and a leap of 8 that nobody
has seen.

- The guard looks twice a second. A program that takes memory at a leap is faster. So what it leaps by
  must lie there before. Under 0 every program that asks for memory fails, and not the job alone.
- Under 3 GB the job is ended in any case. So less would be a job that begins to be ended.
- Up to 1.5 GB is no burst. At rest this PC moves by 1.1 GB in five minutes. DERIVED from the keeper's
  log.
- The most less the least of the half hour counts, so a burst that was there when the wait began
  counts too. So does a large program that somebody ended: then it waits until half an hour after
  that.
- A program that lies still counts for nothing, however large it is. The rule names no program.
- Its looks belong to the program that waits. A second place that it opens within a minute needs no
  new half hour. A minute without a look, and it begins anew.

What another program was left with at the least, in GB. The bench's own rule on a planted clock, a
look a second, each phase between the wait and the bursts. The job has the shape of the one real
render, with its peak where the forecast says. The PC can promise just enough for the rule, or 38.1,
or 8 or 11 over. The worst of these stands here. DERIVED: no real job.

| Another program takes, for a minute | The version that was read | Now | Now it starts |
| --- | --- | --- | --- |
| 4 GB each 3 minutes | 4.1 | 4.1 | with 7 GB over the forecast, or 11 at once |
| 4 GB each 7 minutes | -0.9 | 4.1 | the same |
| 8 GB each 7 minutes | -4.9 | 3.1 | with 11 GB over |
| 4 GB once, after 20 minutes | 1.3 | 3.1 | half an hour after the burst, with 3 GB over |
| nothing | 3.1 | 3.1 | after half an hour with 3 GB over |

**What it costs.** On this PC, at 38 GB, a first fill of the green scarab starts after half an hour
with 37.0, and at once it would want 45. While another build takes 4 GB in each half hour it wants 41,
and does not start. That is meant.

**While others build here, it does not start at all.** MEASURED, a look a second for 45 minutes while
other lanes worked: what the PC could promise went from 36.9 GB down to 1.9, and in every half hour of
it others took and gave back 20 to 34 GB. So the green scarab wants a PC without builds for half an
hour, and 37.0 GB, which was not to be had at any look of those 45 minutes. UNVERIFIED: whether this
PC at rest stays within 1.5 GB for a whole half hour. If it moves by more, that counts as a burst and
the job goes on waiting. The trace of `attend` will show it.

**The same rule on those real bursts.** The bench's rule was asked at each half minute of the 45, with
the planted job. DERIVED. The first figure is the forecast, the second the most that the PC could
promise. That one was 36.9 in truth and is raised in the other rows.

| Forecast, PC | The version that was read: starts, ended, lowest | Now |
| --- | --- | --- |
| 24, 36.9 | 82, 31, 1.2 | 13, 0, 7.0 |
| 34, 36.9 | none | none |
| 34, 46.9 | 82, 31, 1.2 | 13, 0, 7.2 |
| 34, 51.9 | 84, 8, 1.4 | 55, 6, 1.4 |

No start left another program under 0, now or before. The most that others took within two seconds was
8.4 GB, so the leap of 8 is about what this PC does.

**What it cannot do.** The guard ends the job under 3 GB. A long burst comes in several leaps, and one
of more than 3 GB from just over that line would go under 0 until the job has ended, a second or so.
It did not come about on the real bursts. It is not ruled out. A burst that comes less often than each
half hour is not foreseen. Bursts of 8 GB each 45 minutes left -3.7 GB in the worst case, where one
falls into the two minutes of the job: 2 of 45 phases. With 11 GB over it is 3.1. Nor does it see one
that leaps higher than before. The other build came back 20 seconds after the real fill began, after
ten quiet minutes. `attend(job, beside=('its name',))` looks at the processor time of that build as
well, and not at its memory alone.

## The names

`BENCH_ROOM_GB`: what the PC must be able to promise. `BENCH_FREE_GB`: what must be free. Both are for
whole jobs. `BENCH_SPARE_GB` stays and takes the place of the 11 and the 3.

**`BENCH_NEED_GB` keeps working.** For a small job it always was the free memory, and lanes have it in
their scripts. To refuse it would stop jobs that run today. The harm was that nobody was told, so a
whole job now says that it asks for two things at once and names the two others.

**A figure under the forecast is refused**, for `BENCH_ROOM_GB=3` had started a job of 34 GB with 4 GB
promised, and nobody was warned. `BENCH_ROOM_GB='3 anyway'` starts it, and says aloud what it does.
The same holds for `BENCH_NEED_GB` where a whole job meets it, and for `BENCH_FREE_GB`. A spare under
3 is said aloud.

`BENCH_MEASURED` names another folder for what was measured. The script for the one real fill uses it.

## What `attend` has from the keeper's own waiter

- **Processor time.** `beside=` takes names of programs. They must have rested for ten minutes: none
  is new, none computed for half a second of thirty, their memory lies still. The bench knows no name
  itself.
- **A stop file**, `stop=`. While it waits, nothing is started. While the engine runs, that is ended.
- **A trace**: a line each ten seconds with room, free memory, the job's own and the processor's load.
- A job that starts its whole job in a thread of its own is under the same limit now. One that starts
  another program is not.
- Not taken over: three bad looks before the end in place of one, for a leap leaves no time for three.

## A lock of the program that started it

A whole job refuses where the program that started it holds a lock, for each would wait for the other.
It asked so at every look, and so ended when that program did one small job of its own. The fault was
there since the first round. Now it refuses at once only before it has its ticket. Later it waits,
raises no sign meanwhile, and refuses when the same lock has stayed for a quarter of an hour, as long
as a small job may last. This was also why `test_one_that_asks_too_much_keeps_none_of_its_kind_back`
failed now and then: its waiting job is a child of the test, and the test took a turn itself. 8 of 20
runs failed before the change, for the reader and here again, and 0 of 20 after it.

## What a kept render is known by

It was reported that `render.fold` knows a kept render by paths. For the program that is not so: its
bytes were hashed at the start before this round too, and a new build at the same path rendered again.
A test holds it now. Three things beside it were wrong, and the tests failed on them first:

| what was changed | before | now |
| --- | --- | --- |
| a shot, with name and size as before, as a plane shot again has | the old render | refused in words |
| the contents of a file that a switch or the recipe names | the old render | renders again |
| the program, or a shot, while the call waits its turn | kept under the old name | refused, nothing runs |

The last was so for a new window too, and there it is mended in the same way; so is the second, for
its switches. A render from before this change has no times of its shots in `run.json`. There a shot
that is younger than the render counts as changed. A shot changed with its old time put back is not
seen: to read all shots for a hash would take as long as the render.

## Tests

Twenty-five new ones in `scripts/test-bench-whole.py`, 81 in all at the time, with a made-up engine,
made folders and a name of their own for the turn. Ten of them came after the reading. In some of them
real programs are planted: one takes memory and gives it back again and again, one takes it once the job
runs. Their memory counts twentyfold, so that the PC is not burdened.

- **The ten failed first**, on the code that was read. Two of these failed only because a name did not
  exist yet, those of the processor time and of the trace. So every one is held by breakages as well.
- 60 changes to the bench and to the script, each of which must break the test that is named: 30 old
  ones and 30 for this version. All are caught. Two were not at first, `run` that passes no arguments
  and a burst that counts 1.5 GB too little. The tests were made sharper.
- Without the program every set of the bench, the shelf and the studies passes, and both `--check`.
  The first screen has 45 lines. Many tests need the program and were skipped there: 35 of 69 in
  `test-bench-p1.py`, 21 of 43 in `test-bench-m1.py`, all of `-replay` and `-rule`, 63 of 64 in
  `test-help.py`, and a few elsewhere.
- With main's program of 6fb285dc6, in turns of the card: `test-bench-p1.py` 69, `-gaps` 75, `-rule`
  9, `-replay` 18, `-m1` 43, none skipped, and the examples of the four pages near this change. The
  rest of `test-help.py` was not run with it.
- `real-fill.py` has run on made stacks with a made-up engine alone.

## The tests on a PC that is busy

Added after the merge. On main, with five to eight lanes building beside it, five tests failed that
pass alone. In the slowest of those runs the set took 1.7 times as long as on a calm PC. All five
measured real seconds:

- `test_two_lanes_that_ask_in_turn_do_not_shut_the_small_jobs_out` wanted no 15 seconds without a
  small job. On a slow PC a single whole job takes longer. Now it counts the whole jobs between two
  small ones: 7 of 14 at the most. Without the rule under test it is all of them.
- `test_who_leaves_without_having_run_hands_no_sign_on` gave each program a second at which to leave.
  On a slow PC the first had left before the last had begun. So the sign went up once, or never. Now a
  file tells each when to leave, and the time from there to the next sign must be long enough. It
  cannot be too long.
- `test_b_and_c_a_stream_of_small_jobs` wanted the whole job to begin within 9.5 seconds. Now it
  counts the small jobs that begin before it: two at the most. That it does not linger is asked on a
  planted clock.
- `test_attend_waits_for_programs_that_work` had a program that computes, and wanted half a second of
  processor time in each second. On a busy PC it did not get that, and counted as one that rests. Now
  half a second of nine is enough. In use it is half a second of thirty.
- `test_one_whose_parent_holds_a_lock_refuses_at_once` gave a program 20 seconds to begin and to end.

**The whole set was looked through for others.** No line says any more that something is over within
so many seconds. A rule about time runs on a planted clock, where a second is a look: seven tests.
Else a test waits until a thing is so, for ten minutes at the most, and asks for order, for number, or
that nothing came too early.

**Does it depend on another set beside it?** No. Each test has its own lock folder, its own name for
the turn, its own store and planted memory. What another set takes is processor time, disk and memory.
The first two make this one slower and change no answer. Where the PC can promise nothing at all any
program fails, and so does a test. The length of a run is no measure of the bench: 551 to 652 seconds
here with no load of mine.

**A fault of the bench came to light**, under a first made load that was too heavy by far: it left the
engine no processor at all, for the bench starts that below normal. A render that was ended after a
quarter of an hour ended in `PermissionError`, and its folder with the log was deleted. Windows had
not yet let go of the log. The call tries again for two seconds now, and waits for up to a minute, and
no longer ten seconds, until all that the job started is gone. The same for a window: its log stayed
as `fill-...log`, and `last-fill.log`, which the message names, was the one of an earlier fill. Both
tests failed first.

**A `MemoryError` in `render.sha`** ended `test_a_kept_render_is_known_by_what_the_files_hold` once on
main. It was no limit of another test: the one guard that the bench can lay on a program, in
`rows.py`, is called by that program alone, and no test calls it. So the PC had nothing to promise at
that moment. The same evening programs of the made load were refused 300 MB several times. ARGUED, for
nobody saw the room at that moment. The read asked for 16 MB, were the file ever so small, and a job
hashed its program by reading all of it at once. Now a file is read through a quarter of a MB, in all
four places of this path. Where even that is refused it tries again for half a minute, and then says
in words that the PC can promise no more. The test failed first: 16 MB for the hash, where 2 are
allowed.

**The proof.** MEASURED on the last code of the bench, one after the other, beside a made load: 86 of
86 in 996 seconds, 86 of 86 in 978, 86 of 86 in 972. Without it: 86 of 86 in 650. The load was four
programs of one thread and 300 MB each, one at normal and three below normal priority. It and the set
had the same two of the 32 threads of this PC. That made the set 1.5 times slower. The slowest run on
main was 1.7 times slower. Two tests were made sharper after that,
`test_three_that_wait_for_a_lock_...` and `test_the_script_for_the_one_real_fill`. They passed three
times more beside the same load. No whole run beside a load as heavy as that one was made: one, with
the set and the load on a single thread, was stopped after 23 tests, none of which had failed.

Under the first load, with the engine starved, the set took 9 and 11 times as long. It was an earlier
state of the tests, and some failed for the two faults above and for the limit of a quarter of an
hour. None of the five did.

- 23 more changes to the bench and the script, for the tests that were written anew. All are caught.
  Three were not at first: how long the small jobs may go, that a whole job does not linger, and a
  label within a label. The tests were made sharper, or the right one was named. The 60 from before
  were put to the new tests: all are caught.
- What `beside=` looks at has a test of its own, with planted programs: processor time, a new program,
  memory that moves. The last two had none. They worked, so the test was seen to fail on breakages
  alone.
- A stop file that does nothing ends its test now, after two minutes, and it fails. It hung for 8
  hours.
- `real-fill.py` left names of eight letters and fewer as they are. Now it makes a label of what the
  file of stacks names as a place of shots or of a placement: each path, the folder above it, and the
  name of either alone, whatever it looks like. The test failed on the script as it was.

## A render that has ended well is not lost

The reader of the third round found it: `render.fold` deleted a finished render whose master could not
be read at that moment. The next call rendered the whole stack again. Now:

- Before the engine starts, the folder says what it will hold: `begun.json`, with the stack, the
  settings and the shots. When the engine has ended well, that file gets the name `ended.json`. To give
  a name takes no room on the disk. From then on nothing deletes the folder.
- Whatever fails after that is told in words: that the render ended well, where it stands, why it could
  not be read or written up, and to type the same call again. That call finds the folder, holds it
  against what it would render, reads the master and writes the record. It starts no engine.
- So does another program, when the one that made it has gone. One that has its turn while the first
  still reads its master waits for that. It would have rendered the stack a second time.
- A finished render of shots that were changed since stays where it is, and a line says so.

**The test asks each file.** It lists every file and folder that is opened, named, listed or deleted
from the end of the engine to the record, 47 in a render of a made stack. Each fails in turn, from its
first use on: those of the render itself with all four errors (`MemoryError`, Windows' 12 and 1455,
access denied), those of the lock folder and the rest with one. 83 plants. Each time the master must
stand, no second start may come, and the next call must finish the work. It found three faults in the
first version of this cure: the row for the next forecast could still end a finished render, a list of
the capture did not equal itself once it had been written down, and a failure after the folder had its
name was told as if there were none.

**The same elsewhere.** What is kept and cannot be read now is no reason to make it again. A render's
`run.json`, a file that a switch names, and the note of a kept window were each taken for missing, or
ended in a traceback. All three are refused in words now, and nothing starts. Where a window is filled
and its note cannot be written, the call names the folder that opens it. Windows' numbers for "no
memory" (12, 1455 and two more) count as `MemoryError` does: tried again for half a minute, then said in
words. Also where the engine cannot be started for it.

**The wait at the end of a job** has a test: the block is not over while a program of the job lives,
and one that never goes is waited for a minute and no longer. It worked, so the test was seen to fail
on breakages alone.

**36 breakages**, each of one line in a copy of the bench or of the script, and each caught by the test
named for it. Two were not at first: that the folder says what it is before the start, and that a call
looks again when its turn has come. The two tests ask that now.

## No folder of a whole job lies among shots

`BENCH_MEASURED`, set to a capture folder, had the figures of a job laid into it. `BENCH_MEASURED`,
`BENCH_LOCKS`, `BENCH_HOME` and `BENCH_STORE` are now looked at before a whole job writes anything, and
the folders of `out=` and `trace=` with them. Refused is a folder with shots, one below it, and one that
holds it. `apart` in `whole.py` does it, with `closed.refuse` and `closed.is_capture`. It looks one
level down, not deeper: a made stack in the store lies two levels down, and the store is not to be
refused for that.

A reader then tried 147 roads into a made capture folder, and twelve led there (its record is
`reviews/review-wholejobs4.md`). Six of them were faults, the first one of this branch:

| The road | What happened | Now |
| --- | --- | --- |
| `ended.json` of an unread render says where it had worked | that folder was deleted, with the shots in it | the path is made of what the call knows; none is written down, and one that stands there is not read |
| `real-fill.py --store` | `home` was made there, then it refused | it asks before |
| a label in `stacks.json` that is a path, or climbs | the whole render lay among the shots | a label must be one plain name, and the folder that it names is asked too |
| `render.run`, with `--out` or with `env=` | the engine wrote there | each word and each setting that names a place to write is asked, in all the ways of writing an option |
| a folder was judged once in a process | shots came into it later, and a window was written there | it is judged in each call, and again when a whole job's turn has come |
| `BENCH_MEASURED` was set while the engine ran | the figures were written there | `learn` asks at the moment when it writes; the figures are lost then |

MEASURED: each has a test that fails on the code before, twelve tests in all with the two faults of
`real-fill.py`, the engine that was left alive, the recipe beside a render and the logs of
`with-a-program.py`. One look takes 1 to 2 thousandths of a second. The reader's 147 roads, run again on
this head: none leads among shots, of 707 calls, and none beside them; on the code before, 14 lines
wrote there and four beside. One of its probes reads a row of `ended.json` that is gone now, and ends
there; with the path made in its place it leads nowhere either (on the head before main came in a second
time).

What the reader left open, one by one:

- **A hard link.** No path tells of one, but the count of a file's names does. What is written where it
  lies, or added to, is asked by `closed.safe`: the measured figures, the log and the ledger of a lane,
  a trace, the log of a run, and the two notes of time in the lock folder. One with a second name is
  refused. A lock file of `closed.alone` is opened too, and nothing is written into it.
- **`subst`.** A letter was given to the folder of a made stack for some seconds and taken back. 32
  ways through it: none wrote among the shots, for Windows says where the letter leads.
- **The small holds.** The lock folder is asked at every call now, as the four are. That came into main
  with the stack recipe (`pace.locks`), and its two folders of tickets are looked at too. `run` asks,
  small or not.
Three roads stay open. The reader decides whether they may:

| The road | What a person must do to be hurt by it | What is hurt |
| --- | --- | --- |
| `run` with a program that is not `strehl stack`, another command of strehl among them | hand it a line of words of his own in which a file under a capture folder stands as the place to write. What such words mean nobody here can tell, so they are not asked; the settings in `env=` are | what that program writes: a new file among the shots, or a shot, if its very name is given and the program writes over it |
| `run`, with `--out` beside a folder of shots and not in it | name a file in the folder that holds his captures. It is let through on purpose, for a person may keep shots and pictures under one roof; the bench's own four folders are refused there | no shot. A picture lies beside the capture folders, and a file of that very name there may be written over |
| a capture two or more levels below a folder of the bench | set `BENCH_STORE` or another of the four to a folder with captures deep in it, as to the top of a disk | no shot. The bench's folders come to lie at the top of that place. Its names are its own, and a delete takes only what it made and looks for shots at every depth first |

**A recipe laid beside a render.** `listing` in `render.py` counted the folder `recipe`. So a render was
thrown away as "the capture changed" when a recipe was laid into that stack while the engine read. It is
left out now: the bench lays it itself, and the engine reads no folder. All else counts as before, also
a file or a link of that name.

### What is deleted, moved or renamed

Each such call in the files of whole jobs, with the line. None takes its path from a file, a setting or
a word without a look at the moment when it happens. A tree is deleted in one place alone,
`closed.discard`. It leaves a link, a closed place, a folder with shots at any depth, and one that
cannot be listed to the end, and says so. A test reads these five files and fails where another tree is
deleted. `may` and `refuse` are the one check: where a path truly leads, and whether shots lie there or
above. "The same" speaks of the row before.

Not looked at here, and the next lane's work. Fourteen other files in `scripts/bench` delete a whole
folder by `shutil.rmtree`: `arms.py`, `ask.py`, `develop.py`, `finish.py`, `help.py`, `history.py`,
`judge.py`, `lost.py`, `made.py`, `offer.py`, `remake.py`, `shelf.py`, `shots.py` and `studies.py`.
Eight more delete or rename single files, empty folders or a temporary folder of Python's:
`compose.py`, `look.py`, `mix.py`, `photograph.py`, `taken.py`, `through.py`, `withstack_lay.py` and
`withstack_make.py`. The last two have a guard and a review of their own.

| Line | What goes, or gets a name | Where its path comes from, and what asks |
| --- | --- | --- |
| closed.py 166 | the one delete of a tree | its caller, see the rows with `discard`; it asks `may` itself |
| closed.py 278 | `keep`: the part gets its name | the caller's file, asked by `folder` in the same call |
| closed.py 280 | `keep`: a part that is left | the same |
| closed.py 306 | `new`: each new file gets its name | the caller's `out`, refused at the head of `new` |
| closed.py 310 | `new`: what it has just named, if a later one fails | its own list |
| closed.py 313 | `new`: its room | `mkdtemp` beside `out`; `discard` |
| closed.py 320 | `named`: the two above | as they say |
| closed.py 325 | `named`, not on Windows | as they say |
| closed.py 328 | `named`, not on Windows | as they say |
| render.py 265 | the lock of a program that was killed | the lock folder, by `glob`; asks `may` |
| render.py 268 | its tickets | the same |
| render.py 270 | its sign | the same |
| render.py 660 | the picture, if only the master is kept | the folder of this render; refused at the head of `put` |
| render.py 662 | the folder gets its name | `out`, a plain label and hashes; the same |
| render.py 663 | its two notes, and its work folder | the same; `BENCH_HOME`, `work` and the folder's own name; `discard` |
| render.py 716 | the work folder that a killed program left | the same; `discard` |
| render.py 768 | the work folder, where the job failed | the same; `discard` |
| render.py 770 | its folder, where nothing came of it | `out`, label, hashes, the program's number; `discard` |
| render.py 791 | a note gets its name | the same; refused at the head of `_mark` |
| render.py 792 | a note gets another name | the same |
| render.py 783 | the same, where nobody can look now | the very file from before the start, by its number in Windows |
| pace.py 264 | `sweep`: what a dead program left | the lock folder, by `glob`; asks `may` |
| pace.py 277 | `turns`: half a ticket of a dead program | the same; asks `may` |
| pace.py 283 | `turns`: its ticket | the same; asks `may` |
| pace.py 443 | `take`: a ticket gets its name | the folder of tickets, refused at the head |
| pace.py 457 | `enter`: a lock gets its name | the lock folder, refused at the head |
| pace.py 459 | `enter`: what it made ready | the same; `discard` |
| pace.py 467 | `away` | its caller; asks `may` |
| pace.py 493 | `_take_away`: aside | its caller; asks `may` |
| pace.py 503 | `_take_away`: back again | the same |
| pace.py 505 | `_take_away`: back again, not on Windows | the same |
| pace.py 506 | `_take_away`: for good | the same; `discard`, or `away` |
| pace.py 514 | `give_back` | as above |
| pace.py 518 | `give_back`, where somebody reads in it | its caller; asks `may` |
| pace.py 520 | `give_back`: the empty folder | the same; asks `may` |
| pace.py 528 | `drop`: one's own lock | what `enter` gave; asks `may` |
| pace.py 530 | `drop`: one's own ticket | what `take` gave; asks `may` |
| pace.py 592 | to the back of the queue | the same |
| pace.py 751 | `_raise`: the sign gets its name | the lock folder; asks `may` |
| pace.py 754 | `_raise`: what it made ready | the same; asks `may` |
| pace.py 762 | the sign goes down | the same; asks `may` |
| pace.py 1044 | a whole job leaves | what `take` gave; asks `may` |
| __init__.py 358 | a fill: half a window of an engine that was ended | the store, by `glob`; `discard` |
| __init__.py 363 | a fill: its work folder | `mkdtemp` in the store; `discard` |
| __init__.py 366 | a fill: its log gets its name | the store and that folder's name; asks `may` |
| __init__.py 724 | the note of a damaged window | the store and a hash; asks `may` |
| __init__.py 1063 | a fold: its folder | `mkdtemp` in the store; `discard` |

## A name written by numbers

A program that writes JSON says `ä` as `\u00e4`. `real-fill.py` let such a name through. Each letter is
now known in either form, as JSON, Python and Rust write it, in capitals too. A `ß` is SS there.

## Tests on a PC that is short of room

| Set | What it read of the PC | Now |
| --- | --- | --- |
| guards | one test starts the studies' program, which keeps 8 GB for others | that Python is told that 64 are free |
| p1 | the bench ends a program under 10 GB; two holds of nine and four seconds; waits of 30; real seconds in twelve more tests | 64 are free; both hold until a file says go; it waits for 600; a planted clock |
| m1 | the same 10 GB, and it truly takes 3 | looks once before it begins, and skips in words what needs a strehl |

m1 asks Windows for the 3 GB and gives them back, so a limit on its own program counts too. And 6 must
be free. `with-a-program.py` says `SKIPPED` for such a set, counts it in its last line ("10 of 11 sets
well, 1 SKIPPED FOR WANT OF ROOM (bench-m1)") and ends with 1, for nothing is known of what was not
asked.

**No rule about real seconds in p1.** `Clock` stands in for the time of `pace.py` or `closed.py`: a
second is over when the bench has slept it, however slow the PC is, and what happens "after 60 seconds"
happens then. So the nine tests of who waits, and for how long, ask the bench's own 90 seconds now and
not a made one. The same clock closes the file that somebody reads in two more. What a set of its own
waits for has 600 seconds to come, and what has not come by then never will. One test still rests on
real seconds: `test_many_who_write_one_file_at_once`, eight threads and a hundred tries each, with 20
seconds for them where the bench gives two. Five tests look for a while that something does NOT happen.
A slow PC makes them ask less, and never makes them fail. Ten breakages of the bench, each caught.

MEASURED, on a PC that other lanes used: the classes `Turns` and `Written` 20 times without a failure,
ten of them five at a time, and the test of the second thread 120 times. A reader ran the class 200
times beside a load, and p1 with a strehl twice: no failure.

Before each set `with-a-program.py` now looks at `quiet.flag` and at the memory, and waits while the
flag stands or under 12 GB are left. It says why once a minute. With `--no-wait` it ends there, with 3.
It used to say in its head that it must not run beside the flag, and did not look.

The squeeze lay in the set's own programs, never on the PC: a made figure of the free memory, a limit on
the memory of the set and all that it starts, or each new Python ten seconds late. MEASURED:

| Set | Squeeze | Main | Now |
| --- | --- | --- | --- |
| guards | 9 GB free | the study's test fails | 64 pass |
| guards | may ask for 1.5 GB in all | not run | 64 pass |
| p1, the turns | each Python ten seconds late | 2 of 27 tests fail | 27 pass |
| p1, with a strehl | 9 GB free | not run | 70 pass |
| m1, with a strehl | 9 GB free | not run | 43 pass |
| m1, with a strehl | 4 GB free | not run | 22 pass, 21 skip in words |
| m1, with a strehl | may ask for 2.5 GB in all | not run | 22 pass, 21 skip in words |

**What the tests write** goes into a folder of their own, `STREHL_TEST_TMP` or `target/test-temp` of the
checkout, and not into the PC's TEMP: the set of the whole jobs, with all that its programs write, and
guards. The first also takes away what a run of its own that was killed has left. The sets p1 and m1
write GBs with a program, so they follow TEMP where `STREHL_TEST_TMP` says nothing.

**The 64 of guards at 9 GB were luck.** The test of a stopped export has a second program develop a
picture, and stops it. Under 10 GB the bench ends that engine itself, before the test does or after. The
reader saw 9 of 40 runs fail. MEASURED here with 9 GB planted: 10 of 40 before. That second program is
told of 64 GB now, as the one of the study is: 0 of 40.

## An engine that lived for a day

A stand-in engine of a fill was found alive a day after its test: a `cmd` without a child, whose parent
was gone. It was no fault of the stand-in. `Started` made each program standing still, put it into its
job, and then let it go. Whoever killed the bench between the first and the second left a program that
belonged to nobody, stood still for ever, and held its log.

| Asked | MEASURED |
| --- | --- |
| The bench is killed at that moment, a fill or `Started` alone | the engine lived after ten seconds, each time |
| The same with the real strehl | it lived, "stopped" |
| The bench is killed while the engine runs | nothing was left, before as now |
| From the call to the moment when it was let go, 200 starts of a small Python | 1.8 ms in the middle, 17 at the longest |
| The same kills now, with the stand-in and with the real strehl | nothing is left |

**What a person was left with.** One `strehl.exe` that stood still until the next log-off. MEASURED with
the stand-in: 2 MB of memory, no work, nothing on the card, and it held the small log of its fill, so
that file could not be deleted. No half window. The next `window` of that place was filled as ever. That
was so without `BENCH_LOCKS`, as on a PC with one person. With it a watcher outside the program ended
the engine too, unless the watcher was killed with the rest. The log of a fill that was killed still
stays in the store, some hundred bytes, and nothing holds it.

Now the program is born in the job: Windows takes the job in the one call that makes the program. Python
has no word for that, so `_make` in `pace.py` makes that call, and Python's own code does the rest. No
program stands still any more. Which test it was cannot be told
from what was left: its fill, at 8, 8, is the first of many tests, and a run that is stopped from
outside kills the bench at any moment. ARGUED: the last.

Not mended: the short check of a recipe before a render, and a question to the history, are plain
children. Where the bench is killed then, they run to their own end, some seconds later.

**For the reader of the stack recipe.** One line of its guard is changed: `_heard` in
`withstack_make.py` lets `CreateProcessW` through too, where `pace.py` asks for it.

1. `pace.py` must make its programs by that call itself, for only there can Windows be told the job in
   the moment of the birth, and Python's own way of starting a program has no word for a job.
2. Of such a program the guard still judges what it judged before, its words and the folder where it
   will stand, for `_make` tells of each one by the same event as Python's own call; every other call of
   Windows that changes a file, and this one from any other file, is still stopped.
3. `test_whoever_listens_for_programs_hears_of_ours` fails if `pace.py` starts one without telling, or
   if the guard no longer lets it through; a word that names a file in the stack is refused in it.

Two texts of `test-bench-withstack.py` follow: the line of `render.py` into which a harm is laid is
written otherwise now, and `render.watched` with a log among shots is on the list of what does no harm
without the guard, for it refuses that itself.

## A stranger with the number of the child

`test_a_program_that_ends_leaves_nothing_behind` failed once on main beside four busy lanes: a program
that should have ended was seen to live. Either the bench had left it, or the test took another program
for it. The test knew the child by its number, and by a birth before two seconds after the child's file.

| Asked | MEASURED |
| --- | --- |
| How soon a number comes again, 440 small Pythons a second | 2.9 s after the birth of the first |
| The same, 221 a second with 30 threads each | 0.9 s |
| The same, 23 a second with 30 threads each | 7.1 s |
| `Started` left a program, 200 runs of the class beside starting Pythons | 0 of 200 |
| Windows did not say how many of a job live | 0 of 2000 |
| Windows did not take the end of a job | 0 of 2000 |

So nothing was found against `Started`, and the test could be wrong: threads take their numbers from the
same store, and a PC that starts many gives a number out again within its two seconds. That this was it
on that day is ARGUED, for the failure did not come again. The test also gave the child five seconds to
be gone, and gives it 600 now. The child writes its birth beside its number now, and only a program with
both is the child. A planted stranger was taken for the child by the old probe, which would also have
ended it. The made engine of the whole jobs' tests asked by the number too, and is mended in the same
way: who was born after the file did not write it.

## The one real fill

For the keeper, with no figure set by hand. `--dry` first: it prints the program's hash and the
forecast, starts nothing and writes nothing.

```
python -B real-fill.py --stacks FILE --label green-scarab --at 3913 1840 --store FOLDER --program EXE --dry
python -B real-fill.py --stacks FILE --label green-scarab --at 3913 1840 --store FOLDER --program EXE \
    --sha256 HASH --beside NAME NAME --stop FILE
```

- Another program than the one of that hash is refused.
- Where a line would name the folder of the shots or the placement, also a line of the engine that
  failed, a label stands there. The store's own files do name it, as those of every window do.
- What the fill took is written into the store and, since round six, into the lock folder too, so that the
  next lane's forecast knows it. `--share` asked for that before and does nothing more. The
  ticket and the locks lie in the lock folder for as long as it waits and runs, as those of any job.

A lane that asked for a dry run found two faults, and both are mended with a test that failed before:

- The stack's label came out as "the folder above the placement of" it, for the placement lay in a
  folder of the same name. A folder that is called as a stack of the file is now said by that label.
- A kept window could not say where its shots lie, so the lane named another folder in their place.
  `--window FOLDER` takes the place of `--stacks` and `--label` now. A fill writes into the window where
  the shots lay; for an older window the store's note says it. It gives the place too. Where the shots
  are not at hand `--dry` counts the planes of the window, and says that it did. `w.stack` of a window
  that is opened by its folder says the same.

### The first real fill, and what is expected of it

It will be the black jewel beetle, round 4368, 3856, 2592 px wide, 131 planes. The lane's dry run said
34 GB of memory, 1.5 to 3 minutes, 27 GB of disk, and a start at 45 GB of room, or at 37 after half an
hour. Written before the fill:

| | The dry run said | Expected | Why |
| --- | --- | --- | --- |
| Disk | 27 GB | 18 to 19 GB; a new dry run says 20 | DERIVED. 27 is what 174 planes would take, so the stand-in held about so many files. 131 planes of 2256 x 2144 samples, at the 28.3 to 29.7 bytes that were MEASURED. The forecast leaves out that the picture's edge cuts the border off |
| Memory | up to 34 GB | 30 to 34 GB if some planes have a shorter exposure, about 24 if none has | the table, one run each. The stand-in had no journal, so the dry run took the greedier. ARGUED: the size of the place adds little, for a plane is written out as soon as it is cut |
| Minutes | 1.5 to 3 | the same, or 1 to 2 without shorter exposures; some seconds more for the disk | the table does not say how wide its places were. UNVERIFIED for one as wide as this |
| Start | 45, or 37 | the same, or 35 and 27 without shorter exposures | what it takes, and 11 or 3 GB for others |

So the figure of the disk was wrong and the others are what is to be expected, but for the exposures,
which only the journal tells. The dry run with the true folder comes first, and must say 131 planes.
It fails if the fill takes more than 34 GB, or more than the forecast says of the disk.

## The checks of the fifth round

The base is main 13036c7eb, merged in; the made-up engine and made stacks alone, but where a program is
named. All are the author's own.

- MEASURED on the head of that time, without a program: `test-bench-whole.py` 113, guards 64, withstack
  101 (1 skipped), help 97 (65), asked 31 (1), p1 70 (35), m1 43 (21), given 6. Both `--check` pass, and
  the first screen has 45 lines. `asked.py taken` says "None lost" against that main.
- The same with main's programs of a188c6613, by `with-a-program.py` of this branch: p1 70, m1 43, help
  97, withstack 101, none skipped. The set of the whole jobs beside it, with BENCH_PROGRAM set, 113; its
  engine is made up in both.
- On earlier heads of this round, and not again since main came in a second time: every other set
  without a program (at 14b970182), and with one (at 8394789f9) arms 78, compose 67, finish 15 (1
  skipped), gaps 75, judge 61, replay 18, rule 9 and history 76 (1 skipped). None failed. In the first
  run with a program five of m1 did: they had laid shots into `files` of the bench's own folder, where
  it keeps notes, and since each place is judged at every call nothing is written there any more. The
  test has a folder of its own now.
- 48 changes to the code for this round, each of which must break the test that is named: all are
  caught. Four were not at first (a link handed to `discard`, `store=` that holds a capture, a lock
  among shots, a lock folder that holds captures), and the tests were made sharper. Of the turns' ten
  all are caught.
- The stack recipe's set found what no test here had: its guard stopped every recipe, for the engine's
  new way of starting was not told. It is told now.

## After main c3e0fa1aa came in

The counts above are of the head before. Since then the stack recipe's reader asked for two mends of the
guard, and the near calls' third round came in from main. The merge met in `Started` alone, and both
sides stand: a program is born in its job, and one that stands still for a minute is spoken of. Where
the two met there was one more fault, and it is mended with a test that failed first: the thread that
watches a program could not be started on a PC without room, the call died of it, and the program ran on
unended. Now it runs unwatched and ends with its block.

**A test that failed once under load** was the test, not the bench, as far as could be measured.
`test_one_that_hangs_while_it_sweeps_ends_nobody` wrote a sign with a birth of 1970. `sweep` leaves a
sign while something that its program started lives, and Windows gives numbers out again: a living
program whose own dead parent once had that number was then taken for a child. MEASURED: 11 of 8497 dead
numbers with that birth, none with the true one. The failed run itself left nothing to look at, so that
it was this is ARGUED. Two tests have a true birth now, and a third plants the older stranger.

What stays: a job dies, a stranger gets its number, starts a program and ends too. Nothing in Windows
tells that program from one of the job's own, so the sign stands while it lives. MEASURED with such a
program made up: it is taken down at the next look after that program ends. Where the watcher of the
dead job still runs, it goes down at once, for the watcher does not ask for children a second time. A
stranger that never ends would hold the sign until the keeper of the PC takes it down. Not seen.

## Who cannot look refuses

`closed.is_capture` answered "no capture" to every error. A folder of shots that nobody could list at
that moment, denied or for want of memory, was no capture then: a place below it was written into, and
`discard` deleted there. The reader found it. Now a look that is refused says nothing about what lies
there. `closed._look` looks again: 100 times in two seconds, or 30 times in half a minute where Windows
has no memory to give. After that it refuses. Only "it is not there", "it is no folder" and "nothing can
have such a name" mean that there is nothing.

The same went for four more looks, and they are mended with it: the count of a file's names in `safe`,
the comparison of a road over the network, the list of what a folder of the bench holds (`apart`), and
the engine's register of switches.

**What a person sees.** `<folder> cannot be looked at now, so nobody can say whether shots lie there:
PermissionError: ... Nothing is written or deleted there. Call again; if it stays so, see who may list
that folder, or name another place`. It names the folder that could not be listed, which may lie above
the one that was named.

**What stays on disk**, by the moment at which nobody can look any more:

| When | What happens | What stays |
| --- | --- | --- |
| before the job starts | refused, and nothing was started | nothing new |
| while it waits its turn | the same, and the ticket is given back if one can look there | a ticket that cannot be; the next job that waits takes it away when this program is gone |
| a render has ended well | "ended well, and it could not be looked at or written up", with its folder. Nothing new is written there | the folder with its master. The same call takes it up when one can look, and no engine starts. Before that the call refuses, and starts none either |
| a window is filled | "the window is filled and lies whole in ...", and the call that opens it. No note is written | the window, whole, with the work folder of the fill. `window(its folder)` opens it, and fills nothing |
| a fill or a render failed | its error, and `stays where it is` with the reason | its work folder |
| a job was killed | its watcher ends what it had started, and tries for 30 rounds to give back | the lock and the ticket, if nobody can look for so long; the next job that waits takes them away |

One thing is done in a place that cannot be looked at. The file `begun.json` was written into the folder
of the render before the start, when that place was judged. It gets its other name, `ended.json`, if it
is still that very file. No new file and no byte is written. Without it no call would find the finished
render again, and hours of work would have to be found by hand.

MEASURED, with planted errors of four kinds: nine calls into a place below a folder of shots that cannot
be listed; twelve renders and four windows that cannot be looked at when they are done; the watcher of a
dead job. Each of these failed on the code before.

What it costs: a place below a folder that its owner may enter and never list is refused, though it was
taken before. So is a folder of the bench that holds one which nobody may list, as the top of a disk
does. The refusal names it. The person's own home and what lies above it are not asked, as before.

Not mended here: `_shots_in` in `withstack_make.py`, the stack recipe's own guard, says "no shots" to
every error in the same way. Its author chose it, and it says so.

## An option without its value

`run` with `--photometric --out <among shots>` started the engine, and it wrote there. `--photometric`
can do without its value, and `refuse_writes` took `--out` for it. The engine's own list was walked: of
the options of `strehl stack`, the ones with a `bool` have no value, `--photometric` may have none,
`--gate` has one or more, and all others have one. None takes a word that begins with a dash, but
`--exposure` a negative number. So no word that begins with a dash is a value here either, whatever
stands before it. A test walks that list, puts each option before `--out`, and fails when the engine
gets an option of another kind.

The walk found more roads of `run`, all shut, each with a test that failed first: `merge`, the engine's
second name for `stack`, was not asked at all, and was no whole job either; a plain folder name in
`env=`; a switch in small letters; a plain name behind an option that nobody knows.

Two tests were owed besides. When the turn of a fill or of a render has come, its place is judged a
second time. The code did it, and no test held it. Now shots come into the place during the wait, for a
small job and for a whole one, and nothing is made there.

## The checks after the merge

The base is main c3e0fa1aa, merged in; the code is that of 5ed013527. All are the author's own.

- MEASURED without a program: `test-bench-whole.py` 127, guards 64, p1 70 (35 skipped), withstack 101
  (1), near 73, help 97 (69), asked 31 (1), given 6. Both `--check` pass, and the first screen has 45
  lines. `asked.py taken` says "None lost" against that main.
- MEASURED with main's programs of 9deea64dc, by `with-a-program.py` of this branch: p1 70, m1 43, help
  97, withstack 101, none skipped. The set of the whole jobs beside it, with BENCH_PROGRAM set, 127; its
  engine is made up in both.
- The reader's 147 roads, run again: none of 708 calls leads among shots. Of its 65 new roads three
  lines out of 284 say so, and none is a road of the bench. In one, options stand before the word
  `stack`, which the true engine refuses and the made-up one does not. In two the probe lays the shot
  itself while the job runs: the engine is writing its window there already, and now nothing is
  deleted, no note is written, and the window is named; in the other the trace did not grow.
- 69 changes to the code, each of which must break the test that is named, 21 of them new: all are
  caught. Two of the new ones were not at first, and the tests were made sharper. Of the turns' ten all
  are caught. The two that the reader found free, the second look for a fill and for a render, are
  among them.

## What is open

- Where a ticket in the lock folder can be neither renamed nor deleted for five seconds, it stays, and
  the next whole job of the same program waits behind it. Seen under a planted error alone.
- **One real fill has run on the code of round five**, none on that of round six. See below.
- For a program without the memory cuts, the first fill of a stack still uses the table, though a render
  of it was measured. So does the first of another size.
- The half hour is a choice. A longer one would see rarer bursts, and begin later.
- What must be FREE is still the table's, for a whole job's use at once is not measured well enough.
  It is written down with each run.
- A job that was ended by its guard is not tried again. Whether it should be is for the keeper.
- A wait for a small job's turn has no end, `attend` or not.
- Elsewhere than on Windows nothing of this was run.

## Round six

2026-12-29, base main 22e5ab584. The pass lines are in [lines-6.md](lines-6.md). They were read by
somebody else and changed before anything ran. What they ask is shown on played room, a planted clock
and made stacks. **No real shot was opened.**
The programs are [bursts.py](bursts.py) and [roads-fill.py](roads-fill.py), the tests `scripts/test-bench-fills.py`.

### What is new

- **The forecast is one figure for each pace.** The first real fill (131 planes, sparing pace) took 29.8
  GB. So with the memory cuts of 2026-12-26 and shorter exposures: **full pace 34 GB, sparing pace
  32.** Every other kind, and every program without the cuts, has the table's figure as before.
- **Where memory is short the bench works at the sparing pace**, and says so with the minutes. Full only
  where it may start at once (49 GB). A pace is three switches that change no pixel: decoder threads,
  megabytes read ahead, workers of the merge.
- **A start at once keeps room for a burst of 12 GB that nobody saw, and not of 8.** So it asks for the
  forecast and 15 GB, where main asks for 11 more: 49 GB with shorter exposures and not 45. The 12 are the
  largest burst that this PC has shown, 11.8 GB within two seconds, rounded up. The keeper of a PC may
  name another figure. After the half hour nothing changes: 3 GB, and the whole burst that was seen.
- **A stack that was measured starts at 35 GB after the same half hour, and from 47 at once: only where this very
  stack was read by this very program at the pace at which it now runs.** Every other stack starts at 37 after the half
  hour, as on main, and at once from 49. Under 49 it works at the sparing pace. For one run of one stack says little of another. A stack that
  was measured at the full pace alone starts at that pace, as on main. A person may name less.
- **A pace that somebody names stands.** What he does not name may step.
- **What a job took lies in the lock folder too**, wherever else it goes. A measured render counts for a
  fill, and one stack that took more raises the forecast of all. None lowers another's.
- **The keeper of a PC says three things once**, by hand, in the lock folder. `floor.txt` holds the least
  room for any whole job. `beside.txt` holds what must rest first, one program a line. `burst.txt` holds
  the GB that a start at once keeps for a burst that nobody saw; without it 12. Every whole job heeds all
  three. A file that is broken refuses. No code writes them, and nothing prints a name.
- **One call fills one place once and attended**: `fills.fill(...)`. `real-fill.py` is its command line.
- **No cache for a stack and a program.** The gain is about 2 GB and some tens of seconds for a second
  fill. The proof of equal bytes needs two real fills, for a made stack restores nothing. The pass
  lines, section G, say what would have to be shown.

### Four things that change for who names no pace

1. Under 49 GB of room he gets the sparing pace, about a seventh slower. Only a stack that was measured at the full pace
   alone goes on at that.
2. `run` with `strehl stack` gets the bench's pace. Until now it got the engine's own, which took 41 GB
   and about 45, while the bench forecast 34.
3. A figure that a person names must hold the forecast and 3 GB. So 36 is refused where it was taken, and
   `36 anyway` or 37 is not.
4. With 45 to 48.5 GB of room, or 35 to 38.5 for a stack without shorter exposures, main starts at once. Here a job looks on for half an hour first, but for a
   measured stack from 47. An older program without the memory cuts too.

### What protects the others, and what does not

- After the looking on, **the room that is truly left falls from about 7 GB to about 5** at the first
  fill's peak. No room is kept for a burst that nobody saw within the half hour. That was so before.
- Then only two things protect: the room that is left (3.2 GB at the least by these figures), and the
  guard, which ends the job when less than 3 GB are left.
- **The guard, MEASURED** with the true program on the made stack, ten times: the engine is gone 0.07 to
  0.14 seconds after the look, with 0.7 to 1.7 GB in hand. Half a second lies between two looks. **A
  real fill holds 30 GB, and its end was never measured.** By how the time grew with the size it would
  take about 2.3 seconds. DERIVED.
- **The bursts**, at every phase in half minutes, with room from 34 to 50 GB, at three speeds: in one
  stroke, 11.8 GB in two seconds (the fastest that was seen), and slowly. What the job truly takes stands in the
  test and never comes from the code. Each rule stands beside main **at the same room, burst and moment**, and a start
  counts once, by the worst of what the job may take. (The first form of this table set 35 to 36.5 GB
  against main at 37 to 38.5. That was not like with like: at 35 to 36.5 main starts nothing.)
- **Bursts of 4 and 8 GB that come within the half hour, and a single one of 4:** no start is ended, none
  leaves another under 0, by any of the three.
- **Bursts that no half hour sees.** Starts, how many the guard ends, and how many leave another program under
  0 at the three speeds, with the guard as it was measured:

| Room | A stack measured at its pace | One that nobody measured | Main |
| --- | --- | --- | --- |
| **8 GB each 45 minutes**, 35 to 36.5 GB | 360 starts, 8 ended, **7, 7, 0** under 0 | no start | no start |
| 37 to 44.5 | 1440, 24 ended, 0, 0, 0 | 1440, 24 ended, 0, 0, 0 | 1440, 32 ended, 7, 7, 0 |
| 45 to 46.5 | 360, none | 360, none | 360, none; 356 of them at once |
| 47 to 48.5 | 360, none; 356 at once | 360, none | 360, none; 356 at once |
| 49 to 52 | 630, none; 623 at once | 630, none; 623 at once | 630, none; 623 at once |
| **11.8 GB each 45 minutes**, 35 to 36.5 GB | 360 starts, 8 ended, **8, 8, 0** under 0 | no start | no start |
| 37 to 44.5 | 1440, 32 ended, 15, 15, 4 | 1440, 32 ended, 15, 15, 4 | 1440, 32 ended, 22, 26, 0 |
| 45 to 46.5 | 360, 8 ended, 0, 0, 0 | 360, 8 ended, 0, 0, 0 | 360, 8 ended, 0, 0, 0; all 8 at once |
| 47 to 48.5 | 360, none; 356 at once | 360, none | 360, 8 ended, 0, 0, 0; all 8 at once |
| 49 to 52 | 630, none; 623 at once | 630, none; 623 at once | 630, none; 623 at once |

- **So the starts at 35 to 36.5 GB bring new harm: of 360, with such a burst, 7 or 8 leave another program
  under 0, where main leaves nobody under 0, for it does not start.** That is the price of 35 for a stack that was measured.
  The 12 GB change nothing there, for such a start has looked on. From 37 up this round does less harm than main at the
  fast speeds, for it works at the sparing pace there. In the slow speed with 11.8 GB it does more, 4 against 0.
- **What falls to 0 by the 12 GB are the starts at once that were ended**, 16 of them at 45 to 48.5 GB by a burst of
  11.8 GB, on main and in this round until then, and as many where that comes each 7 or 20 minutes. Now the guard ends none of the
  356 starts at once of a measured stack at 47 to 48.5 GB, nor of the 623 of each stack at 49 to 52, for each speed and also
  with a guard of 2.3 or of 5 seconds. **The 7 and 8 of 360 stay.** Those had looked on for half an hour.
- **With 2.3 seconds in place of 0.14 it is worse.** At 35 to 36.5 GB 7 and 8 at every speed. At 37 to
  44.5 with 8 GB none against main's 13, 13 and 10; with 11.8 GB 15, 15 and 19 against 26, 26 and 24. The pass line asks for
  the measured time. A guard that comes five seconds late leaves others under 0 at the slow speed too, as
  the plant must.
- **Why nobody else gets the 35 GB.** By the reader's own probes: nothing speaks against them for a stack measured at its
  pace. But one that nobody measured and that truly takes 33.5 GB, with an unseen burst of 4 GB, would be
  ended in **272 of 360 starts at 35 to 36.5 GB, against 8 of 360 on main at 37 to 38.5**. So the rule is the keeper's:
  35 only for a stack that was measured, by the program that runs it, at the pace at which it runs.

### Eight mends after the reader's second look

He read and probed the head 6100d4c3e. Each mend has a test that fails on the bench before it. The figures in this list
are of that head, where a start at once still kept room for 8 GB: 45 and 43, where 49 and 47 stand now.

1. **A burst that was seen counts at the full pace too.** That pace asked for 45 GB and forgot what others had taken.
   His example, 14 GB within the half hour and 46 GB of room: main waits for 51, and this round began at the full pace at once.
   His probes make it milder than it reads. With seen bursts of 12 GB and rooms of 40 to 60 the guard
   ended 24 of 716 starts, against 16 of 648 on main, and nobody went under 0. With 16 GB somebody did, 6 times against 3.
   These came like a clock; irregular ones he still runs. **The sparing pace never had this hole, nor has the least one**: whoever is
   asked last, or was named, adds the burst before the half hour and after it. The new test asks each of them, and they passed on the old head.
   What was wrong beside it is mend 6.
2. **35 GB only for a stack measured at its pace.** Above.
3. **The bursts at the same room as main, and up to 11.8 GB.** Above.
4. **The trace of the room counts its seconds from 0.** No other file of the round says when this PC worked,
   but for one line of the pass lines, which is mended.
5. **`fills.fill` looks at the stack that it would fill**, and not at the older window. That asked for 27 GB in the
   test where the stack needs 37. For this it now looks into the folder of the shots without `--go` too: names, sizes and
   the journal. It opens no shot. And after the fill there must be **exactly one new window** in the store, as the
   two older scripts wanted.
6. **A heavy stack was sent to the full pace.** One that took 32.5 GB at the sparing pace was forecast 34.5 there and 34 at
   the full one. So the sparing pace fell away, and it started full. What a leaner pace took now counts for the
   fuller one, with the 2 GB that the table puts between them. The sparing pace stays on offer. One case is left where it does not: the full pace was
   measured on this very stack and the sparing one was not. Then it starts as on main, at the full pace.
7. **A floor over all other figures is said alone.** "50 are needed now, or 35 when it has looked on" was wrong. And no figure under
   the floor is promised for later.
8. **A row whose figures are written as text is a row.** It stopped every whole job of that stack with a TypeError, on
   main too. `true`, a list and a word are none.

### A ninth, found in his third look

**What a stack took at the full pace said nothing of the sparing one**, and that was offered with the table's figure. It is
the mirror of mend 6. He measured it on made stacks, at the head 836cea64f:

- Without shorter exposures, a stack that took 31 GB at the full pace was forecast 33 there, and starts with 36 as on main.
  The sparing pace was forecast 24, and it started from 27. By the first fills that pace saves about 1 GB. So the job
  needs about 30, and the guard would end it, or another program go under 0. The same with 26, 28, 34 and 36 GB, and where
  another stack had taken them.
- With shorter exposures and 36 GB the sparing pace was forecast 32 and started from 37, where main asks for 41.
- The keeper's floor of 35 hid the light ones on this PC, and not those over 32 GB.

Now a run at any other pace counts, a fuller one with its peak and 2 GB, less what the table puts between the two paces. So
30.8 at the full pace leaves the 32 as they are, and 36 gives 36 and a start from 39. Without shorter exposures the table puts nothing
between the paces, so the sparing one is offered no more once a run at the full pace is known, as on main. **The pass line A4 said otherwise
and was met. It was changed after that**, and `lines-6.md` says so.

Two more changes to tests of this round came with them: a stack that nobody measured waits for 37 where these tests had 36,
and the played looks read the floor once and not a million times.

### On this PC's own room

The room was written down once a second for 3.2 hours, while lanes worked and none was paused
(R6 in the pass lines; the trace is [room-trace.txt.gz](room-trace.txt.gz), and its seconds count from 0). It went from 4.1 to 28.7 GB. The other heavy work was at work in 90 % of the
seconds, and came back 323 times after short rests.

- **It never rested for ten minutes.** So with `beside.txt` in place **no whole job would have started in
  those 3.2 hours**, whatever the room. That is what the list asks for. It has to be known by whoever waits
  for renders on such a day.
- No rule starts anything there, as measured or raised by 5, 10, 15 or 20 GB. Raised by 25 a measured stack starts at 9 of its
  half minutes, one that nobody measured at 2 and main at 18, and none is ended. So B3 holds on it and shows
  next to nothing: no harm, and here fewer starts than main has, for a start at once asks for 4 GB more.
- **The hours after it were harder still.** The keeper of the PC saw the room go from 3 to 22 GB and back
  within an hour, with the other work holding about 33 GB. The trace ends before that, so these are the
  keeper's figures. Of the 72.6 GB that this PC can promise in all, that work leaves under 40 even when
  nobody else holds anything, and other lanes and the system hold a good part of the rest. So on such a day the floor of 35
  is not a wait but a no: neither pace fits, and the least one is expected to take as much as the
  sparing one until somebody measures it. DERIVED. A fill has to wait until that work has ended and
  given its memory back, not only until it rests.
- **Others took 11.8 GB within two seconds**, where 8.4 was the most that anybody had seen. The bursts above
  are played with it. More than 3 GB went within one second in 157 of 11641 seconds.
- **The 45 minutes of an earlier round could not be replayed: that trace is gone**, and was never committed. In
  its place stands a real evening of 81 minutes, one look a minute, from `reviews/probes/evening.py`. As measured
  neither rule starts. Raised by 5, 10 and 15 GB a measured stack starts at 27, 72 and 99 of its half
  minutes, one that nobody measured at 18, 39 and 83, and main at 18, 73 and 99. No start of these is ended and none
  leaves another under 0. Raised by 25 each of the three has 2 starts that are ended. One look a
  minute sees few bursts, so this is weak.

### No pixel, no name

MEASURED with the program of 9deea64dc on the made stack, on the card, in one hold. Planted first: a
switch that changes pixels gives another merged picture and another master. Then at the full pace, at 3 / 512
/ 1, at 2 / 512 / 1, and at the pace that the bench chose for 36 GB: the same `planes.bin`, the same
merged picture, the same `master.tiff`, the same folder names and the same store's note, each the
same as main's bench made. The engine's own log names 4, 3 and 2 decoder threads, and 2 and 1
threads of the merge, so the pace did arrive.

`planes.bin` alone does not tell: it is the same under the planted switch too, for it holds the shots and not the merge.

### Two scripts of last night on the one call

`clean-fill.py` and `fills.py`, written by two lanes, had 125 and 144 lines of code. On `fills.fill` they have
9 and 17, with no figure of the PC's room, no pace and no name of other work. One figure of memory is
left in each, the script's own guard, for the sprint rules ask each Python for it. They were run without `--go` alone: both
counted this PC's other heavy work as at work (1 of 15 names), named the room that was short, and started
nothing. The second one needs the list of switches of its own lane, for `repair` is a value that main does not have.

### Two tests of main that were changed

- A named 36 was taken, and is refused now; 37 stands in its place. The third thing above.
- The script for the one real fill was to leave no file in the lock folder. The check that no ticket and
  no lock is left stands as it was. Beside it: one row lies in the store and in the lock folder, equal byte
  for byte, with no folder and no name, and `--trial` leaves none.

### The checks of this round

All are the author's own.

**On the final head, a5dac3873**, with main f8ad078a7 in it. After it only this record changed. Git joined
`scripts/bench/__init__.py` by itself; nothing was solved by hand.

- MEASURED without a program: `test-bench-fills.py` 47, `test-bench-whole.py` 127, near 129, guards 64, given 6, p1 70 (35 skipped),
  withstack 101 (1), asked 31 (1), help 97 (69). Both `--check` pass, the first screen has 45 lines, `asked.py taken` says "None lost".
- MEASURED with main's programs of 9deea64dc, by `with-a-program.py`: 12 of 12 sets well, 711 tests, 2 skipped. Those are help 97, m1 43, p1 70, arms 78,
  compose 67, finish 15 (1 skipped), gaps 75, judge 61, replay 18, rule 9, withstack 101 and history 77 (1). The same 12 were well at c4e6fa9d9, before main was taken.
- **Planted faults: there are 124.** The 21 on what the last mends changed were each run singly while those were made, before main
  was taken, and each is caught by the test that it names: `a2e a3 a4 a5 a7 a7b a7c a7d a7e a7f a7g a7h a7i a7k a7m a9 e7 e8 e9 f4b k17`.
  **All 124 in one run on this head: 124 caught, none missed.** It ended after the branch had been given over for the merge.

What makes the tests of the last mends go red:

| Test in `test-bench-fills.py` | The change that it notices |
| --- | --- |
| `test_e1_each_row_says_the_pace_at_which_its_job_ran` | the row of a fill, of a render or of a command is written under the full pace |
| `test_a4_shorter_exposures_say_nothing_of_a_stack_without` | a run counts for stacks with and without shorter exposures alike |
| `test_a4_a_stack_that_was_heavy_at_the_full_pace` | a run at a fuller pace says nothing of the leaner one; or it is not lowered by what the table puts between; or it counts for nothing beside a good run, ended or not; or the processor's run counts for the card |
| `test_f2_what_ends_a_fill_that_runs` | the variables of the process are not restored after a fill that failed |
| `test_a_file_of_the_keeper_that_is_broken_refuses` | a link is taken like a file |

**Earlier in the round:**

- MEASURED without a program, on the head with main 9bcd11c1f in it: `test-bench-fills.py` 36, `test-bench-whole.py` 127,
  guards 64, p1 70 (35 skipped), withstack 101 (1), near 73, help 97 (69), asked 31 (1), given 6. Both
  `--check` pass, and the first screen has 45 lines. `asked.py taken` says "None lost".
- MEASURED with main's programs of 9deea64dc, by `with-a-program.py`: 12 of 12 sets well, 711 tests,
  2 skipped for want of a joined window and of an older history program.
- **90 planted faults at that time, each in a copy of the bench, each to break the test that is named: all were caught.** Eleven were not
  at first. For eight a test was made sharper. One had been laid where it does nothing, and was moved. Two hit a
  protection that has a second one behind it, and faults that get past both stand in their place. One of
  those two, the engine that outlives a killed bench, had been caught once by chance and was found out
  when all were run again: the watcher ends such an engine too, a few seconds later.
- The reader's roads of round five, run again: 147 roads, 708 calls, none leads among shots. Of the 65, the
  same three lines as in round five. Of the 22, the one switch that nobody registered, and six calls under Windows'
  number 53, "the network path was not found": both as the reader found them. **53 is still open**, in
  `closed.py`, which another lane has in hand.
- 156 roads for `fills.fill`, its store, both folders of rows and the keeper's two files: 537 calls, none
  writes among shots or beside them. On the first run one did: a folder for the fill in which captures
  lie got a store beside them. It is refused now, with its test.
- The bench is killed while a fill waits, when it has just made its engine, while that runs and while the rows are
  written. No engine lives on, and the next job starts.
- **A slip:** two light checks, `shelf.py --check` and `studies.py --check`, were started once after the keeper's
  quiet flag had gone up. No whole job and no program ran. The script now looks at the flag before each start.

### For the merge

For whoever keeps the PC, by hand:

1. Write 35 into `floor.txt` and the names into `beside.txt` in the lock folder. Each under another name
   first, and then renamed, so that nobody reads half a file. `burst.txt` is needed only where another figure
   than 12 is to hold; `queue` says it then.
2. `python scripts/bench queue` is to say `the floor is 35 GB` and how many names the list has. It counts how many
   are at work. **Look once while that work truly runs: it must count at least one, or a name is misspelt.**
3. The sprint rule on fills stays until every lane has this main. An older bench reads none of the three files. Nor
   does one without `BENCH_LOCKS`.
4. **What the 35 mean on this PC.** They hold only for a stack that was measured at its own pace by the same program. Each new build
   needs 37 GB for the first job of each stack, and this PC has about 36 at rest. So for a first fill a person has to name
   `room_gb=35`, or it waits. The harm that is new is the 7 or 8 of 360 starts above, with a burst that nobody saw.

### Open after round six

- **The sparing pace rests on one run of one stack.** So the next real fill is a measurement. Its peak
  goes beside the 31.8 before that forecast is called proven.
- Nobody measured the least pace, a stack without shorter exposures at the lesser paces, a second read of
  every shot at them, or the full pace with the cuts on a stack with the haze rule.
- How long 30 GB take to come back when the guard ends a real fill. The trace of one that is ended tells.
- The half hour stays. Ten minutes were to stand only if the
  other work came back no more often after them. It never rested so long, so nothing is shown.

### For the next round of the whole jobs

**A flag that holds some and not all.** The bench knows `quiet.flag` alone, and that holds everybody. When memory was
short in this round the keeper let four lanes start and held the others. With the flag up no set with a program could start, not
even those of the four: `with-a-program.py` and the bench wait for the file, whatever its words say. So the keeper wrote another file, which the bench
does not look for, and the lanes were held by their own scripts and by a message. Nothing of this is built.

What it would need:

- A file of the keeper beside the other three, say `stretch.txt`: the names of the lanes that may start, one a line, and the room that
  each start needs. The bench compares them with `BENCH_LANE`. A broken one refuses, as with the others.
- One question, "may this start now?", in one place. Today five files ask for `quiet.flag` themselves: `pace.py` at several
  places, `render.py`, `fills.py`, `windows.py` and `with-a-program.py`.
- `queue` says that a stretch stands, for how many lanes, since when, and whether this one is among them.

What speaks against it:

- `quiet.flag` is also the sign of a whole job, which counts on all of the memory. No list may let anybody past that. So a stretch has
  to be a file of its own, and never an exception inside the flag.
- A lane says its name itself, and one that says none has none. So it is an agreement and no lock.
- An older bench, and every program that is not of the bench, does not read it. Those would go on, and the keeper would believe that they rest.
- A list that somebody forgot holds all others for ever. It would need an end, by the clock.
- For one evening the file by hand and a message did the same.
