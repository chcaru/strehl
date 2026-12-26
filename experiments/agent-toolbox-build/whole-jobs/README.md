# Jobs that read a whole stack, one at a time

Lane `agent-toolbox-whole-jobs-2026-12-26`. A new window, and a whole render, have the program read
every shot of a stack once. That takes 24 to 40 GB of memory for about two minutes. Two at once run
a PC of 64 GB out of memory. Until now each lane carried a script of its own for this, and a person
started them. Labels: MEASURED, VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. Python
only: no code of the engine was changed.

## The lines, fixed before any code

Every line is tested on made shots, with a stand-in for the program that is made slow. "Must fail"
names what the test is shown to catch: it is run against that change too.

| | Line | Must fail when |
| --- | --- | --- |
| a | Two callers ask for a new place at one moment, twelve times. Never two whole jobs at once. Each gets its window. Of two that want the same place in the same words, the second renders nothing | the whole job takes one lock like a small one; the second does not look again after its wait |
| b | A whole job never starts while a small job holds a lock. It gets in within the length of one small job, though small jobs keep coming | it does not look at the other locks; it raises no sign when it comes |
| c | No small job starts while a whole job waits for its turn or runs. It starts after it | small jobs do not look at the sign |
| d | 24 jobs, six of them ended by force, a running whole job among the six. No lock, ticket or sign is left, and the next whole job starts | what a dead job left is only named, as before |
| e | With too little memory it waits, and says so. With more asked than the PC has it refuses | the memory is not looked at; the refusal is taken away |
| f | While the keeper's own `quiet.flag` stands, a whole job waits and leaves the flag alone. While the bench's stands, the keeper's waiter waits | the bench takes any flag for its own |
| g | Without `BENCH_LOCKS` no file is made in any lock folder, and the cost is printed before the start | the line is printed only where there is a lock |

One thing is decided here and not in the order. A whole job that waits for MEMORY which small jobs
could not give back must not stop everybody: then nobody works, and nobody gains. So it holds the
sign for twelve minutes at most. If the memory is not there by then, it takes the sign down, says
so, and tries again after a quarter of an hour. In that time small jobs start. Those are the numbers
of the script that the keeper of this PC has used. Line (c) holds for a job that waits for its turn.

## What is built

| Part | Where | What it does |
| --- | --- | --- |
| The turn | `pace.whole` | One whole job at a time. Its ticket lies in a folder of its own, `whole`. It raises the sign, waits until every lock is free, takes them all, runs, and hands the sign to the next of its kind |
| The sign | `quiet.flag` in the lock folder | The keeper's file of before. The bench's own says who holds it and when that program began. The keeper's is never touched |
| What it takes | `scripts/bench/whole.py` | Planes and shorter exposures from the capture's journal, the second read from the switches or the recipe, then a table of measured peaks |
| A new window | `window` | Says in one line what it will read, take and leave. Then it waits. Shots of less than 1 GB in all stay a small job |
| A whole render | `render.fold` | The same |
| A program of one's own | `render.whole(what, folder)` | The same turn for a hand-made job, or for a window and its folds together |
| What a dead job left | `pace.guard`, `pace.sweep` | A watcher outside takes ticket, locks and sign away within seconds. So does the next that waits, and says so |
| Who waits | `python scripts/bench queue` | Begins with what runs and waits now, and what each whole job expects |

Three things are other than they were:

- **A new window inside `render.held` refuses.** Before, it went on under one of three locks. Two
  that waited there for the whole PC would wait for each other for ever. The refusal names
  `render.whole`.
- **A dead job's lock is taken over** (Windows). Before, it was only named, for its program might
  still have run. All that a job of the bench starts ends with it there, and its lock now says that
  in a line. A lock without that line stays and is named, as before. So does one whose program left
  a child alive.
- **A fill ends under 10 GB of free memory**, as a whole render did. Its window is not kept.

## What it foretells

MEASURED by other lanes on 2026-12-24 and 26, one run each, on one PC: planes of four shots of 60
million pixels. The table holds the most that was seen of each kind. The job starts when the PC can
still promise that and 1 GB more, and when as much is free as the job used at once, and 11 GB more.

| | Memory of its own | Waits for: promised, free | Minutes |
| --- | --- | --- | --- |
| No shorter exposures | 23.8 GB | 25, 19 | 1.3 |
| With shorter exposures (131 to 182 planes) | 30.1 to 33.5 | 35, 27 | 1.5 to 2.5 |
| None, every shot read twice | 29.4 | 31, 24 | 1.8 |
| With them, every shot read twice | 34.7 to 39.8 | 41, 32 | 2.2 to 3.5 |

- The count of planes made no difference that could be seen between 131 and 182. Of fewer or of many
  more nobody knows. The figure is then more likely too high than too low for fewer, and too low for
  more. ARGUED.
- Where no journal tells whether there are shorter exposures, it takes the larger figure.
- Free memory is not enough to look at. A program may ask for far more than it uses. When all that
  the PC can promise is given away, every program fails and not that one alone. So both are looked
  at.
- **The window on the disk** takes 29.5 bytes, times the planes, times (size / 2 + 1000) squared.
  DERIVED from the rule in `window.rs`, and MEASURED against thirteen kept windows: 28.3 to 29.7
  bytes. For 2000 pixels and 182 planes it says 21.5 GB, and 21.6 lie there. A guess before had said
  13.

## What each test is shown to catch

`scripts/test-bench-whole.py` holds the lines on made shots, with a slowed stand-in for the program.
Each line was also run against code that was changed to break it. MEASURED: each change below made
its test fail.

| Line | The change |
| --- | --- |
| a | the whole job takes one lock like a small one; the second does not look again after its wait |
| b | the other locks are not looked at; no sign is raised |
| c | small jobs do not look at the sign; the sign is not handed on between two whole jobs |
| d | what a dead job left stays |
| e | the memory is not looked at; nothing is refused; it never lets the small jobs go |
| f | any sign is taken for its own; the sign is not looked at again after the locks; a read that keeps others from deleting |
| g | the cost is said only where there is a lock |
| After the reader | the ticket lies in `queue`; the first keeps back all of its kind; no watcher, or one that is a child of the job; a lock is not looked at again once it is aside; locks are told only at the end; no limit of time; half windows stay; the watcher ends what a done program started; the sign goes round among three; a sign without a job stays |

Two of these tests were blind at first. The one for (c) passed by luck until small jobs were waiting
before the whole one came. The one for (b) passed because all small jobs ended within a second of
each other. Now one of them runs for long and has just begun when the whole job asks.

The keeper's own waiter was run too, unchanged but for its folder and its waits, against a made lock
folder. It waited until the bench's whole job was out, and a second whole job waited until his sign
was down.

## What a reader found

Somebody who wrote none of it read the lock and the two pages, twice, with proofs of their own. In
no run was a whole job seen beside another job. They found twelve faults the first time and four the
second. All sixteen are mended, and the reader's three heaviest proofs of the second round were run
again on the last code. The heaviest faults:

- A whole job that waited for memory kept the small ones back by its place in the queue. Whole
  tickets now lie in a folder of their own.
- A window ended by force left its sign, and lanes on older code stopped for good. A watcher outside
  now clears up, also when the job was ended with all that it had started.
- Three whole jobs that waited for a lock which never came free handed the sign round, and no small
  job started again. Whoever gives up now takes the sign down for all of its kind.

## What is open

- Whole jobs that follow one another without a gap keep the small ones out for as long as they last.
- The figures of memory come from one run of each kind, for 131 to 182 planes. ARGUED for others.
- If a third job takes a lock in the instant in which it lies aside to be compared, the living one's
  cannot be put back. Read in the code by the reader, and not brought about.
- Elsewhere than on Windows a dead job's lock stays and is named, as before. The watcher is the only
  one that clears up there. UNVERIFIED: nothing of this was run on another system.
