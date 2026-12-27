# Whole jobs that start on this PC

The second round of the jobs that read a whole stack: a new window and a whole render. The first is in
[whole-jobs](../whole-jobs/README.md). Real use had shown three gaps. With the defaults such a job
never began on this PC. One variable set two things. And the keeper of the PC had to write a waiter of
his own. Python only, nothing in the engine.

## What it does now

| | Before | Now |
| --- | --- | --- |
| The forecast | A table for all stacks | What this very stack took before, where it did. Else the table |
| What must be left over | 8 GB always | 8 GB to start at once. Or 3 GB, after five minutes in which nothing else took much |
| To name the figures | `BENCH_NEED_GB`, for two things at once | `BENCH_ROOM_GB` and `BENCH_FREE_GB`, one each |
| What became of it | The log | One line: how it ended, minutes, wait, peak, least room, seconds with another program back |
| The wait | Without end | `attend(job, hours)` ends it, and hands out the figures of that line |

**No job needs `attend` to wait well.** The rule and the line are in every whole job.

## The forecast that learns

- A run that ends well leaves its peak and its minutes in the folder `measured`, in the lock folder of
  the PC. All lanes share it. Without a lock folder it lies in `BENCH_HOME`, else in `BENCH_STORE`. A
  file names its stack by a fingerprint of names and sizes, never by its folder.
- A run counts for the same stack and the same kind of job. The kind is: a fill or a render, the very
  program, a second read of every shot, card or processor, and how hard it works.
- **The program counts**, for a build once took 31.2 GB on the processor where the one before took 24.3
  for the same stack (tables of the integration rounds c22 and c23).
- **A fill is not a render.** It keeps a window as well, and nobody has seen a real one to its end. So a
  measured render is not taken for the forecast of a fill. ARGUED.
- Other switches do not count. Eight of them at once made 30.7 GB of the green scarab, and the default
  had made 30.7 to 31.2. A switch that takes more than 2 GB is not known, but for the second read.
- The forecast is the greatest peak and 2 GB. **The 2 GB** are the spread between runs of one stack:
  0.1, 0.1, 0.3, 0.3, 0.5 and 1.8 GB for six stacks, two to four runs each on the card, by two
  builds. MEASURED earlier, gathered here from the committed records. With so few runs the true
  spread may be larger.
- It is never more than the table's figure, unless the stack itself took more. One stack did: 34.6 GB,
  where the table says 34.
- A run that was ended is no measure of the whole, but had come so far at least. That counts.

## How much spare is right

**3 GB on a PC that is steady, and as much again as others take over 1.5 GB.**

- Under 3 GB the job is ended in any case. So less would be a job that begins to be ended.
- The table is of the greediest stack. Most took 2 to 4 GB less, so more than 3 is left as a rule.
- This PC moves by itself. In five minutes at rest what it could promise fell by 1.1 GB at the most.
  DERIVED from the keeper's log of the first start.
- 8 GB asked for 42, and this PC has 37 to 38 at rest. Nothing began. And 8 did not cover a build
  that takes 17 in a minute either. Only the end under 3 GB does.
- A job that begins wrongly costs two minutes. One that never begins costs the night.

**The rule for a quiet PC names no program.** While the job waits, it looks each second at what the PC
can promise, as if the bench's own small jobs were gone. The largest fall within five minutes counts,
less 1.5 GB. A program that lies still for days does not move it, however large. One that takes 4 GB
and gives it back does: the job then asks for 39.5 GB in place of 37. A single odd look counts for
nothing. Held against the keeper's log of the first start, with 36.9 to 38.1 GB, the rule asks for
37.0. DERIVED: that job would have begun after five minutes.

**What it cannot do.** The build came back 20 seconds after the real fill began, after ten quiet
minutes. No look at the past sees that. The job is ended then, and is not tried again by itself.

## The names

`BENCH_ROOM_GB`: what the PC must be able to promise. `BENCH_FREE_GB`: what must be free. Both are for
whole jobs. `BENCH_SPARE_GB` stays and takes the place of the 8 and the 3.

**`BENCH_NEED_GB` keeps working.** For a small job it always was the free memory, and lanes have it in
their scripts. To refuse it would stop jobs that run today. The harm was that nobody was told, so a
whole job now says that it asks for two things at once and names the two others.

## What a kept render is known by

It was reported that `render.fold` knows a kept render by paths. For the program that is not so: its
bytes were hashed at the start before this round too, and a new build at the same path rendered again.
A test holds it now. Three things beside it were wrong, and the tests failed on them first:

| what was changed | before | now |
| --- | --- | --- |
| a shot, with name and size as before, as a plane shot again has | the old render | refused in words |
| the contents of a file that a switch or the recipe names | the old render | renders again |
| the program, or a shot, while the call waits its turn | kept under the old name | refused, nothing runs |

The last was so for a new window too, and there it is mended in the same way; so is the second, for its
switches. A render from before this change has no times of its shots in `run.json`. There a shot that is
younger than the render counts as changed. A shot changed with its old time put back is not seen: to
read all shots for a hash would take as long as the render.

## Tests

Fifteen new ones in `scripts/test-bench-whole.py`, now 71 in all, with a made-up engine, made
folders and a name of their own for the turn. In two of them real programs are planted: one takes
memory and gives it back again and again, one takes it once the job runs. Their memory counts
twentyfold, so that the PC is not burdened.

- Before the change the one with an idle program failed as the real PC did: the job never began. The
  others failed because the names did not exist yet. So each is held by breakages as well.
- 32 changes to the bench, each of which must break one of the tests. 31 did. The one that was not
  caught took the count of the seconds with another program back out of the watch. A test was made
  sharper, and it is caught now. Seven more for the kept renders were all caught.
- Without the program all sets of the bench, the shelf and the studies pass, and both `--check`. The
  first screen has 45 lines. Many tests need the program and were skipped there: 35 of 69 in
  `test-bench-p1.py`, 21 of 43 in `test-bench-m1.py`, all of `-replay` and `-rule`, 63 of 64 in
  `test-help.py`, and a few elsewhere.
- With main's program of 6fb285dc6, in turns of the card: `test-bench-p1.py` 69, `test-bench-gaps.py`
  75, `test-bench-rule.py` 9, `test-bench-replay.py` 18, `test-bench-m1.py` 43, none skipped, and the
  examples of the four pages near this change. The rest of `test-help.py` was not run with it. After the
  change to the kept renders the four examples, `-gaps` and `-m1` were run with it again, and not `-p1`,
  `-rule` and `-replay`.
- `real-fill.py --trial` ran on the made stack. It is a small job there, so it shows the call alone.

## The one real fill

For the keeper, with no figure set by hand:

```
python -B real-fill.py --stacks FILE --label green-scarab --at 3913 1840 --store FOLDER --program EXE
```

`--dry` checks everything and says the forecast. `--trial` proves the call on the made stack and takes
a small turn on the card. The last lines say what the next forecast is, and what the fill took.
The keeper's own dry run is owed, for a lane does not open the folder of a capture.

## What is open

- **No real job has run on this code.** The learning, the rule and the line are proven on made stacks
  alone. UNVERIFIED on a real one.
- The first fill of a stack still uses the table, though a render of it was measured.
- What must be FREE is still the table's, for a whole job's use at once is not measured well enough. It
  is written down with each run.
- A job that was ended by its guard is not tried again. Whether it should be is for the keeper.
- A wait for a small job's turn has no end, `attend` or not.
- Elsewhere than on Windows nothing of this was run.
