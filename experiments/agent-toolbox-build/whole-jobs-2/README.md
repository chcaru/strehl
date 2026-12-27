# Whole jobs that start on this PC

The second round of the jobs that read a whole stack: a new window and a whole render. The first is in
[whole-jobs](../whole-jobs/README.md). Real use had shown three gaps. With the defaults such a job
never began on this PC. One variable set two things. And the keeper of the PC had to write a waiter of
his own. Python only, nothing in the engine.

The first version was read by somebody else and sent back for two faults: it learned from a run that
had read a part of a stack, and it forgot another program's burst after five minutes. This is the
version after that reading.

## What it does now

| | Before this round | Now |
| --- | --- | --- |
| The forecast | A table for all stacks | What this very stack took in the same kind of job, never under 24 GB. Else the table |
| What must be left over | 8 GB always | 11 GB to start at once. Or 3 GB, after half an hour, and the whole largest burst within it |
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
- **A fill is not a render.** It keeps a window as well, and nobody has seen a real one to its end. So
  a measured render is not taken for the forecast of a fill. ARGUED.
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
it has looked on for half an hour it starts only with **11 GB**: the 3, and a leap of 8 that nobody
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

Twenty-five new ones in `scripts/test-bench-whole.py`, now 81 in all, with a made-up engine, made
folders and a name of their own for the turn. Ten of them came after the reading. In some of them real
programs are planted: one takes memory and gives it back again and again, one takes it once the job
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
- What the fill took is written into the store and not into the lock folder, but with `--share`. The
  ticket and the locks lie in the lock folder for as long as it waits and runs, as those of any job.

The keeper's own dry run is owed, for a lane does not open the folder of a capture.

## What is open

- **No real job has run on this code.** The learning, the rule and the line are proven on made stacks
  alone. UNVERIFIED on a real one.
- The first fill of a stack still uses the table, though a render of it was measured. So does the
  first of another size.
- The half hour is a choice. A longer one would see rarer bursts, and begin later.
- What must be FREE is still the table's, for a whole job's use at once is not measured well enough.
  It is written down with each run.
- A job that was ended by its guard is not tried again. Whether it should be is for the keeper.
- A wait for a small job's turn has no end, `attend` or not.
- Elsewhere than on Windows nothing of this was run.
