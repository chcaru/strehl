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
could not give back must not stop everybody: then nobody works, and nobody gains. At first it held
the sign for twelve minutes all the same. The real PC showed that this is wrong, see "What the real PC
showed". Now the sign goes up only when the memory has been in reach for ten looks, a second apart,
and comes down after three looks without it. Line (c) holds for a job that waits for its turn.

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
still promise that and 8 GB more, and when as much is free as the job used at once, and 11 GB more.
`BENCH_SPARE_GB` names another figure for the 8. `BENCH_NEED_GB` takes the place of all of them.

| | Memory of its own | Waits for: promised, free | Minutes |
| --- | --- | --- | --- |
| No shorter exposures | 23.8 GB | 32, 19 | 1.3 |
| With shorter exposures (131 to 182 planes) | 30.1 to 33.5 | 42, 27 | 1.5 to 2.5 |
| None, every shot read twice | 29.4 | 38, 24 | 1.8 |
| With them, every shot read twice | 34.7 to 39.8 | 48, 32 | 2.2 to 3.5 |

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
| After the real PC | an instant of memory raises the sign; the sign stays when the memory is gone; 8 GB are counted for each running job; the memory is not asked again with the locks in hand; the caller's margin is not read |
| After the last look | who has not run hands the sign on; the pause is known to its own job alone; only the oldest in reach may count its looks; one that holds two locks counts twice |
| After the review | a parent that holds a lock is not seen, or not one that took it by hand; a row of whole jobs has no end; the promise is not watched in a fill, or in a render, or ends small jobs too; a fold or a look does not wait for the sign; the watcher reads a lock or a sign twice; a refused question counts as an end; `run` does not see a stack; the name in Windows keeps nobody out; a lock above the number is not looked at; one good look is enough |
| After the second read | the shell is not asked for its programs; a line that ends counts as nobody's; every line that ends counts as not known; without a lock folder no turn is written down; a set takes the real name |

Two of these tests were blind at first. The one for (c) passed by luck until small jobs were waiting
before the whole one came. The one for (b) passed because all small jobs ended within a second of
each other. Now one of them runs for long and has just begun when the whole job asks.

The keeper's own waiter was run too, unchanged but for its folder and its waits, against a made lock
folder. It waited until the bench's whole job was out, and a second whole job waited until his sign
was down.

## Results

VERIFIED on one PC with Windows 11, on the last code but where it says so.

- `test-bench-whole.py`: 56 tests pass. Of the 54 changes that must break one, the five new ones and
  the eight that touch the code changed after the second read were run on the last code. The other 41
  were run on 9ed8c66c0, by the reviewer. All 54 break their test.
- In the first run of the 49 changes of that time one test failed: a limit of two seconds, set by
  the test, ran out before three looks were done. One change was not caught, probably because the
  watcher needed longer than the test looked. Both tests were mended, the bench was not changed, and
  the tests were run again.
- Without the program all sets of the bench, the shelf and the studies pass, and both `--check`. The
  first screen has 45 lines.
- On 65dd0fcc2, before the second read, with main's program of 016109183, which main's head differs
  from by one row of a document, in turns of the card: `test-bench-p1.py` 69, `test-bench-gaps.py`
  75, `test-bench-rule.py` 9, `test-bench-replay.py` 18 and the whole of `test-help.py` 64 pass,
  none skipped.
- The keeper's own waiter, a copy in a lock folder of its own, still starts its job between two whole
  jobs. No ticket, lock or sign of them is left.
- The folder `whole` stays in the lock folder. Nothing takes it away and older code does not look
  there. When no whole job waits or runs, whoever keeps the PC may delete it, and the next one makes
  it again.

## What the real PC showed

**The one real fill was not run.** It was started twice, by the new `window` in the real lock folder,
for a new place of the green scarab with 182 planes. Another program on the PC, a large build that is
not part of this work, held about 45 GB and took and gave ten and more within a minute. The keeper
stopped the fill before it read a shot: had it begun in a gap, the two together could have run the
PC out of memory. It is owed, for a day when the PC is free. So the forecast of time and memory has
not been checked against a fill by this code. UNVERIFIED.

What the waiting showed, MEASURED by a recorder that looked five times a second:

- The first wait lasted 5.6 minutes. The room stood between 0.5 and 25 GB, and 35 were needed. No sign
  went up. Another lane's small jobs took their tickets and ran.
- In the second wait the room read 30.2 GB for an instant, 11 seconds after the start. The code
  added 8 GB that a running small job was guessed to give back, and raised the sign. Fifteen seconds
  later 0.5 GB were left, and the sign stayed. It would have stood for up to twelve minutes, and all
  other lanes with it. No test had memory that swings.
- Both times the job was ended by force from outside, the first time with all that it had started.
  Seconds later its ticket was gone, the second time its sign too. Another lane's small job took a
  lock then. The job's own watcher did that. It needs no other program on the new code.

The mend, with tests that were seen to fail on the old code: ten looks before the sign goes up,
three until it comes down, then a minute in which no whole job raises one. What the running jobs
give back is read from the programs that they started. The memory is asked once more when every lock
is in hand. **The longest time that a sign can stand at a stretch without a whole job that runs is
twelve minutes**: while small jobs that began before do not end, or while the memory comes and goes.
When the memory stays away it is three looks. After twelve minutes small jobs have a quarter of an
hour. That time lies in the lock folder, so it holds although the job that gave up is gone.

## What a reader found

Somebody who wrote none of it read the lock and the two pages, three times, with proofs of their own.
In no run was a whole job seen beside another job. They found twelve faults the first time, four the
second, and four more in the mend that the real PC had asked for. All are mended. The four proofs of
the last round were run again on the last code by its author, and pass. The heaviest faults:

- A whole job that waited for memory kept the small ones back by its place in the queue. Whole
  tickets now lie in a folder of their own.
- A window ended by force left its sign, and lanes on older code stopped for good. A watcher outside
  now clears up, also when the job was ended with all that it had started.
- Three whole jobs that waited for a lock which never came free handed the sign round, and no small
  job started again. Whoever gives up now takes the sign down for all of its kind, and only a job
  that has run hands its sign on.
- When memory swings, an older whole job that was in reach now and then kept a younger one back for
  good, though that one's memory was always there. Now each counts its own looks.

## What the review found

An independent reviewer read 920f7660f with probes of their own. The exclusion held in all of them:
never two whole jobs, never one beside a small job that takes a turn, in races of this code and
main's, with jobs ended by force. Four things round it had to be mended, and three smaller ones. For
each there is a test that was seen to fail on 920f7660f, but for the last two, which were missing tests.

| What was wrong | What it does now |
| --- | --- |
| A new place that was asked for under a wrapper which holds a lock never ran, and stopped all lanes for 12 of every 27 minutes | It refuses at once and says what to do. A wrapper's lock made by hand is known by the `pid` in its first line. The lanes' own scripts write that, and no line `born` |
| Two lanes that asked in turn shut the small jobs out: 24 whole jobs in a row, and no small start | After a quarter of an hour of whole jobs the small ones have five minutes |
| What the PC can promise was not watched during the run, and 1 GB over was too little | 8 GB over at the start. The job ends itself, in words, when less than 3 GB can be promised |
| `fold`, `lost`, `peek` and `look` at one place could begin beside a whole job | They wait while the sign stands. Not inside a turn of their own or of the program that started theirs, for the sign waits for that turn |
| The watcher of a dead job read a file twice, and could take away what a living one had put there | It reads once, and takes away only that text |
| One question that Windows refused made it end a living job's programs | Refused means not known, and that ends nothing |
| A `strehl stack` given to `render.run` was a small job, and without `BENCH_LOCKS` two fills could run at once | `run` sees the stack. A name in Windows keeps two such jobs apart, with a lock folder or without |
| A lock above the number in `slots.txt`, and three good looks before the start: right in the code, but no test held them | Two tests |

**Why a name in Windows and not a lock folder by default.** All lanes would have to agree on that
folder, and they move their own places for such things. It would write files where nobody asked. The
name (a mutex) is no file, and it is free again when its program ends, however that ends. It keeps
apart only the jobs that read a whole stack. The call says so when it finds no `BENCH_LOCKS`. On other
systems a locked file in the folder for temporary files does the same. UNVERIFIED there.

**What was taken from the reviewer's trial of the cures.** The row and its rest, the one read, the end
that is known, and the line of 3 GB. Other than there: the refusal knows locks made by hand too and
comes before any ticket, small jobs are not ended by the 3 GB line, and the 8 GB count for the promise
alone. With 8 more of FREE memory a job with a second read would have to wait for 39 GB of 64.

## What the second read found

The reviewer read the mends and found nothing against them. Three small things are mended all the
same. Each has a test that was seen to fail before.

- **A shell script between a wrapper that holds a lock and the call hid the wrapper.** When a script of
  Git Bash starts another script, the second takes the place of a program that ends, and for Windows
  the line of parents stops there. The shell's own list of programs still knows, so it is asked, once
  in each program. MEASURED: one question took 0.03 seconds.
- **Where a program between has truly ended nobody can say who started the call.** Then it refuses, but
  only for a lock whose program lives and that was taken before the last known one of the line began.
  A lock taken later is a stranger's and is waited for. It can refuse beside a stranger's small job,
  and says to ask again when that lock is free. `fold` and the others that take no turn wait then.
- **A whole render without `BENCH_LOCKS` was not ended under 3 GB**, though the page said so. Now it is.
- **`test-bench-guards.py` took the name that a real job waits for.** It has one of its own now. A test
  reads all sets: one that makes whole jobs must name another.

## What is open

- The real fill, and with it the forecast, see above.
- A program that takes memory by leaps can be quicker than the line of 3 GB, which is looked at
  twice a second.
- A wrapper whose lock names no program is not known. Then the twelve minutes and the quarter of an
  hour go on in turn, as before.
- The figures of memory come from one run of each kind, for 131 to 182 planes. ARGUED for others.
- If a third job takes a lock in the instant in which it lies aside to be compared, the living one's
  cannot be put back. Read in the code by the reader, and not brought about. The reviewer calls it rarer
  still than the two reads of the watcher, with one small job too many as its cost, and no bar.
- Elsewhere than on Windows a dead job's lock stays and is named, as before. The watcher is the only
  one that clears up there. UNVERIFIED: nothing of this was run on another system.
