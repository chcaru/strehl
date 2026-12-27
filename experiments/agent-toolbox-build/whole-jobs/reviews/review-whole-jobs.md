**NOT AS IT STANDS.** The mutual exclusion holds; four things round it must be mended first, all small.

# Review of `impl/tb-whole-jobs` at 920f7660f

*An independent read and run. The reader wrote nothing of the branch. Windows 11, Python 3.12, one PC with
72.5 GB that it can promise to programs. Made lock folders and probes of the reader's own, but where it says so.*

**May lanes open new places themselves from now on? No, not on this head. Yes once points 1 to 4 are
mended, under these numbers:** `BENCH_LOCKS` set to the PC's lock folder; `BENCH_NEED_GB` not set; 8 GB
to leave over (`BENCH_SPARE_GB=8`, and that as the default), so 42 GB promised at the start of a plain
fill; a job that ends itself when less than 3 GB can still be promised; no slot held round the call.

## What must be mended

1. **A new place asked for by a program whose parent holds a slot stops every lane, again and again, and
   never runs** (MEASURED with shortened waits). Lanes run their work under a wrapper that takes a slot. If
   that work opens a new place, the whole job waits for all the locks, its parent's among them, and the
   parent waits for it. With the real numbers the sign stands for 12 of every 27 minutes for as long as
   the parent lives and the memory is there. On main the same call takes another of the three slots and
   runs (MEASURED). The code knows the case already: `_own` finds a lock of a parent, and only small jobs
   ask it. The page says that a lock held by hand makes the call wait for ever, and not that all others
   wait with it.
2. **Two lanes that ask in turn keep every small job out** (MEASURED). Two lanes, twelve whole jobs each:
   24 ran one after the other, and of two streams of small jobs none started in that time. At two to
   four minutes each that is over an hour. A lane that asks alone lets them in between: 174 starts beside
   five whole jobs. The record names it as open. With every lane allowed to ask, it will happen.
3. **The promised memory is not watched while the job runs, and 1 GB to leave over is too little.** A fill
   is ended under 10 GB of FREE memory. What ends programs here is the promise, and that can be gone while
   30 GB are free: the author's recorder saw 0.5 GB promised beside 32.7 GB free. Then the owner's build
   fails as likely as the fill. A whole job never runs beside a small one that takes a turn. But `fold`,
   `lost`, `peek` and `look` at one place take none, and a fold alone needs about 6 GB by the house's own
   figure (not measured here). The page says that they take none.
4. **The watcher of a dead job can take away what a living one holds.** `render._drop` asks whether a file
   is the dead one's, then reads it a second time and takes away what it says now. If another job has
   taken the dead one's place between the two, its lock goes. So does a sign, the keeper's own too
   (MEASURED, planted at that instant, all three). By itself it did not come in 1500 deaths, with the
   watcher and three waiters let loose together. The cost: one small job too many, or a pause of the
   keeper's that is over early. Never two whole jobs: they need every lock. The case is in the code of
   main too, but there the keeper's sign was out of its reach.
   Beside it, in the same function: if Windows refuses one question about the living job, `_watch` takes
   it for dead, ends all that it started and gives its lock away (MEASURED, planted). Main has that too.

**The author's rare case** is another one, in `_take_away`: a lock set aside to be compared, and a third
job takes its place before it is put back. One program at a time sweeps, so it needs a second hand at that
instant: point 4, or a person. ARGUED: rarer than point 4, the same cost. It need not hold the merge.

## Cures that were tried

In a copy, 47 changed lines: `cures.diff` beside this record. The author's 44 tests pass on it, when the new
marker file `.since` counts as `.pause` does. The probes of points 1, 2 and 4 pass too, and so do the race
and two storms. Point 3's floor was not tried on its own.

- Refuse at every look when a parent holds a lock.
- When whole jobs have followed one another for 15 minutes, the sign is not handed on, and the small ones
  have 5. With 20 s and 6 s in place of those, 462 small jobs started beside 20 whole ones.
- Read once, and take away only that text. Clear up only when the job is known to have ended.
- End a fill or a render when less than 3 GB can be promised.

## What held

All MEASURED, in made folders with three slots.

| What was tried | What came out |
| --- | --- |
| 6 whole jobs, 6 small of this code and 6 of main, all at once, 42 turns | never two whole, never one beside a small one, at most 3 small; nothing left |
| 7 whole and 12 small, old and new, 8 killed at random, two seeds | the same; all others ended; nothing left |
| a whole job killed with its ticket, with its sign, in its program | its program ended with it; old and new small jobs went on within 2 s |
| memory there for 1 of every 12 s, and for 1.2 of every 3 | no sign in 150 s; small jobs never stood |
| memory there for 20 of every 40 s | sign after 9 s, the job ran 4 s later |
| the clock put forward by an hour | the sign came down and the pause began, nothing worse |
| the clock put back by an hour | the sign stayed until the small job ended: the twelve minutes begin to count an hour late |
| what the watcher holds | 14 MB of its own, 4 threads, under 1 % of a core; ends 0.1 s after its job |

- **Old and new code.** Main's small jobs look at the sign before and after they take a slot, and a whole job
  needs every lock. So each pairing holds by the locks alone, also if the sign is gone.
- **The keeper's waiter.** Its sign has no line `born` and is never swept (but for point 4). It looks,
  then writes without looking again, so it may write over the bench's sign. The whole job sees that before
  it starts, and if later, the locks keep the two apart. VERIFIED by reading.
- **What running jobs give back** is what their programs hold: 1.01 GB for a program of 1.0. It is read too
  high where a hold's program takes a second hold: 2.03 for the same. The cost is a sign that comes down
  after three looks. Nothing starts on it: with every lock in hand the memory is asked again without it.
- **The forecast** agrees with the keeper's own logs of the day: 19 whole jobs, 23.8 to 39.8 GB, 77 to 208
  seconds; the three fills 30.6 to 32.3 GB, 115 to 150 seconds. One subject and one kind of shot weigh most.
- **The door.** Two places start the engine on a whole stack, `window` and `render.fold`, and both ask
  (VERIFIED by reading, MEASURED with a stand-in). `compose`, a study, a recipe and the folds on the processor
  read a kept window, a master or nothing. A place in a kept window, opened by its folder, still starts and
  waits for nothing. `render.run` and `pace.run` take any command as a small job: a `strehl stack` given to
  them is not seen. `lost` with the shots decodes one shot of every plane and takes no turn, as before.
- **Without `BENCH_LOCKS`** a new place looks at the memory once and starts. Two lanes that forget the name can
  run two fills at once. With `BENCH_NEED_GB=3`, which was harmless before, a fill starts at 3 GB.
- **Builds** look at neither lock nor sign by code. The lanes' rules forbid a new one under the sign. One
  that runs already is not waited for.

## Pages and tests

- First screen 45 lines, with and without a lock folder. `AGENTS.md` is not touched. The page `queue` was read
  against the code; what it leaves out is point 1.
- `test-bench-whole.py` 44 of 44, `test-bench-guards.py` 64, `Pages` of `test-help.py` 27, `Turns` of `test-bench-p1.py` 27.
- Of the author's 34 breakages ten were run: a1, b1, c2, d1, f2, h4, h9, j2, j4, k2. Each fails its test.
- Of the reader's own:
  - the watcher leaves a dead job's sign: caught
  - a living program of a dead job is not looked for: caught
  - no pause after the memory went away: caught by a hair, 6.10 s where 6 are allowed
  - a lock above the number in `slots.txt` is not looked at: NOT caught, all 44 pass
  - one good look is enough where three are asked: NOT caught, for the tests set that number to 1

## The lines (a) to (g)

They ask the right questions of one whole job among small ones. They do not ask what a whole job costs the
others when it never gets its turn (1), or when many follow (2). Line (d) kills jobs and counts what is
left, and not whether something living was taken.

## The real fill: NOT RUN

The order was to run it only if the read of the waiting code found nothing against it. It found points 1 to
4. The first term was not met either: another large build on the PC held 11 to 23 GB each time that it
was looked at. So the forecast is still not checked against a fill by this code. UNVERIFIED. The real
lock folder was only looked at, and nothing was written there.

---

# The second read: 9ed8c66c0, and its mends at 7c4590274

**MAY MERGE.**

**May lanes open new places themselves from now on? Yes, one at a time by the bench itself, under the default numbers (a
plain fill waits for 42 GB promised and 27 free), with `BENCH_LOCKS` set and neither `BENCH_NEED_GB` nor
`BENCH_SPARE_GB` lowered; not while a large build of something else runs, and somebody watches the first real one,
for none has run yet.**

Read: the changes from 920f7660f to 9ed8c66c0 under `scripts`, and the record. Main f215d6da5 is merged in.
The first read stands for the rest. MEASURED in made folders, but where it says so.
While this read ran the author mended its three findings. What is said of 7c4590274 was run there: the parents,
one storm, the race, the suites and the breakages. The rest was run at 9ed8c66c0.

## The points of the first read

| Point | Now |
| --- | --- |
| 1, a parent that holds a slot | Refuses at once, before any ticket, with what to do. Seen for a wrapper of the bench and one that made its lock by hand, each with the program started by Python and by `bash -c`. NOT seen where a Git Bash SCRIPT stands between: the line of parents breaks there. Then it is as before, 12 minutes of every 27 |
| 2, whole jobs in a row | With 20 s and 6 s for the 15 and 5 minutes: 472 small jobs started beside 20 whole ones. Before: none beside 24 |
| 3, the promise | 8 GB over at the start. A whole render and a fill end at 2.9 GB, a fill goes on at 3.1, and a small job is not ended |
| 4, the watcher | The three planted instants take nothing away. A refused question ends nobody |

**Its choice at point 1 is the better one.** The cure that the reader tried refused too, but only after a ticket
was taken, and did not know a lock made by hand.

**That the 8 GB do not count for free memory is right.** What makes the owner's programs fail is the promise. Of
free memory a job asks for what it uses and 11 more, and it is the job that ends when less than 10 are left.
A second 8 would keep no program alive and would keep many jobs waiting.

## The new code

- **The name in Windows** (the mutex) holds: five programs with two lock folders and with none, ten whole jobs,
  never two at once. It is free after a program was ended by force, and after a thread ended that had taken it.
  20000 looks leave no handle behind. If another user's program had made it, this one takes that for "taken"
  until the other closes it: it waits, and starts nothing. Two real sessions were not tried. UNVERIFIED.
- **`fold`, `lost`, `peek` and `look` wait for the sign,** the keeper's too, and leave it alone. Under a lock whose
  text has a ` pid ` they go on. Under one made by hand without it they wait, up to twelve minutes for a whole
  job and as long as the keeper's own pause.
- The two storms, the race of old and new code and the three kills were run again. All as at the first read.
  At 7c4590274 the race wrote down 41 of its 42 turns once, with every program ended well, and 42 when it was run again. The
  missing line was not looked into.

## The three findings at 9ed8c66c0, and what became of them

1. **A Git Bash script between the wrapper and the call hid the parent** (point 1). MENDED. Eleven ways to start the
   call were tried, each with a lock of its parent and with a stranger's. Eight know the parent and wait for the
   stranger: plain, one to three scripts deep, with a pipe, `timeout`, brackets, `&` with `wait`, and from PowerShell.
   Three do not know and refuse in both cases: `exec`, a program whose script has ended, and `nohup ... &`.
2. **A whole render without `BENCH_LOCKS` was not ended under 3 GB.** MENDED in the code. The author's test asks for it.
3. **`test-bench-guards.py` took the PC's own name.** MENDED, and a test looks at all sets.

## What is left, not a bar

**Can the refusal beside a stranger's small job keep a job from ever running? Yes, in one case.** A detached program
(one of the three above) refuses while any lock stands that is older than itself. Beside four busy small lanes a NEW
detached program was refused twelve times in twelve. The SAME program that asked again got its turn after two
refusals and 7 seconds, for locks taken after its start do not count. It holds nobody up, and it says so in
words. A lane's own call, also one in the background of its shell tool, has a whole line of parents and is not
touched. The cure: where nobody can say, wait before the ticket for the end of the locks that stood at the first
look, for some minutes, and refuse only then.

## Tests

- `test-bench-whole.py` 54 of 54 at 9ed8c66c0, 56 of 56 at 7c4590274. `Pages` of `test-help.py` 27. First screen 45 lines.
- `test-bench-guards.py` 64. The three sets were run at 7c4590274 too: 56, 64 and 27, all pass.
- At 9ed8c66c0 all 49 of the author's breakages were run by the reader: each fails its test, the three that its author ran again
  among them. At 7c4590274: all 54, each caught.
- **The two tests that were mended** still ask what they asked. In one the limit of time was moved out of the way, so
  that the loss of the memory lets the small jobs go and not the clock. In the other the look at the watcher
  lasts five seconds and not less: the breakage that it had missed (r6) is caught.

## The one real fill

**NOT RUN.** No shot was read, so there is no peak and no time to set against the forecast (34 GB, 1.5 to 3
minutes). That other lanes' small jobs stand still and come back was seen in made folders only.

- **First terms, for close on two hours:** the owner's programs under 3 GB for two minutes. The least at any look was 6.2.
- **The root's new terms after that, its own choice for one attended run:** those programs steady within 2 GB for ten
  minutes and under 12 GB, `BENCH_SPARE_GB=5` in place of the default of 8, and a watcher beside the run.
- **One start, 42 minutes into the new terms,** at 7c4590274, in the real lock folder. The ten minutes had been met. The call said its cost,
  took its ticket in `whole` and waited, for 30 to 38 GB could be promised and it asked for 39. It raised no
  sign and took no lock. There was no small job in the queue in that minute. A minute later the owner's programs
  had moved by 2.5 GB, so its own watcher ended it by its id. Its ticket was gone at the next look, and the folder
  was as before.
- **After that** the ten minutes were not met again before the term ran out.

**What the evening showed about the promise.** The owner's programs alone went from 6.2 GB to 43.7 in the nine minutes after that, and
the promise from 38 to 1.5 GB: as much as they took. The fill of this read had ended before. In one of those minutes it fell by 17 GB. A fill
that had begun seven minutes after this one would have been in the middle of that. The 8 GB would not have covered it, and all would
have hung on the 3 GB line, which was seen to work with a stand-in only. In 81 looks over eighty minutes the
promise never reached the 42 GB that the default asks for: beside those programs a new place simply waits.
