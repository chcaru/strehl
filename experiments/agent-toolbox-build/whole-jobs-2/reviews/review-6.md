# Review of whole jobs, round six

2026-12-29. Head b837d9109 of `impl/tb-wholejobs5`, base main 89b62193d. By the reader who read its pass
lines ([lines-6-read.md](lines-6-read.md), on `impl/tb-review-lines6`). The first head read was
6100d4c3e. What was found there and after it was told to the author, and he mended it before this record
was finished. Programs: [probes-6](probes-6). No real stack was opened and no whole render, fill or card
fold was run.

**Verdict: MERGE AFTER THESE MENDS**, the five under "For the merge". Each is small, and none of them is
in the code of the bench. **I found nothing against 35 GB for a stack that was measured at its own
pace**, beside the new harm that the record itself names: 7 or 8 of 360 starts, with a burst that nobody
saw.

## The start rule: 35 GB in the place of 37

**Carried for the one stack that was measured at the pace at which it runs. For no other, and the head
now says so in code.**

- For such a stack 35 is not a new kind of bar. Main starts a stack that it knows at its greatest peak
  and 5 GB: 35.8 for a peak of 30.8. This round does the same: 34.84 for the peak of 29.84, and the
  floor makes 35 of it. VERIFIED by reading and by `starts.py table`.
- For a stack that nobody measured the old head started at 35 too, though its record spoke of measured
  stacks alone. That was wrong. With an unseen burst of 4 GB each 45 minutes, starts ended by the guard,
  of 360, the first head at 35 to 36.5 GB against main at 37 to 38.5. MEASURED on played room:

| What the stack truly takes | 35 to 36.5 GB | main, 37 to 38.5 GB |
| --- | --- | --- |
| 29.8 GB | 8 | 0 |
| 31.8 | 8 | 8 |
| 32.5 | 96 | 8 |
| 33.5 | 272 | 8 |
| 34.5 | 360, 1 under 0 | 96 |
| 35.7 | 360, 6 under 0 | 360 |

- On the present head, the least room after half an hour of looking on, and at once. MEASURED:

| Who was measured before | This round | Main |
| --- | --- | --- |
| nobody | 37, sparing; 49 | 37, full; 45 |
| another stack, 29.8 at the sparing pace | 37, sparing; 49 | 37, full; 45 |
| this stack, 29.8 at the sparing pace | **35, sparing; 47** | 37, full; 45 |
| this stack, 30.8 at the full pace | 36, full; 48 | 36, full; 44 |
| this stack, 28 at the full pace | 33, full; 45 | 33, full; 41 |

  The last row holds without the keeper's floor. With 35 in `floor.txt` it is 35.
- **The rule can go in now. It need not wait for a second measured fill**, for it gives 35 to nobody who
  has no fill of his own. The second fill is wanted for another thing: the spread. One run says nothing
  of how far two runs of one stack lie apart, and the 2 GB for that come from six other stacks at the
  full pace.
- **What follows from it for this PC.** A row counts for one program only. So each new build needs 37 GB
  for the first job of each stack. At rest this PC can promise about 36. Then the first fill does not
  start by itself, and a person has to name the figure: `room_gb=35` is taken, for it holds the forecast
  of 32 and 3. DERIVED.

## "8 of 720 against 12 to 16 of 1080"

**It was no fair comparison, and it is gone.** The bursts, moments and looks were the same. The rooms
were not: 720 starts at 35 to 36.5 GB stood beside 1080 of main at 37 to 38.5. Where the 720 lie, main
starts nothing. So the 8 were new harm and not a smaller one. I counted both again with my own loop and
got the same figures: 720 starts, 16 ended, 8 under 0; main 1080, 24, 10; at main's rooms of 35 to 36.5:
0, 0, 0.

The table that stands there now sets each rule beside main at the same room, says "new harm", and plays
the 11.8 GB that this PC has shown. That is fair.

## Bursts that the half hour has seen

On the first head the full pace asked for 45 GB and forgot what others had taken. Main asks for the
burst. Now it counts at every pace, and a start at once keeps room for 12 GB. MEASURED, rooms of 40 to
60 GB, one burst each 7 minutes like a clock, the first perhaps after a start at once; starts, ended,
others under 0:

| Burst | First head | Final head, measured | Final head, not measured | Main |
| --- | --- | --- | --- | --- |
| 8 GB | 724, 0, 0 | 668, 0, 0 | 616, 0, 0 | 672, 0, 0 |
| 10 | 716, 10, 0 | 612, 0, 0 | 560, 0, 0 | 660, 6, 0 |
| 12 | 716, 24, 0 | 556, 0, 0 | 504, 0, 0 | 648, 16, 0 |
| 14 | 716, 38, 0 | 548, 10, 0 | 492, 6, 0 | 636, 28, 0 |
| 16 | 716, 52, 6 | 536, 24, 0 | 480, 16, 0 | 624, 40, 3 |

The final head does no harm up to 12 GB, and less than main from 10 GB up.

The bursts of the author come like a clock. I played 80 histories in which they come at any moment, each
one from 4 to 16 GB, five minutes apart on average. The final rule; starts, ended, others under 0. A
history counts once for each room and each true peak, so the figures are few and hang together:

| Room | This round, measured | This round, not measured | Main |
| --- | --- | --- | --- |
| 35 and 36.5 GB | 48, 4, 4 | no start | no start |
| 37 and 38.5 | 48, 4, 4 | 48, 4, 4 | 72, 6, 6 |
| 45 and 47 | 252, 13, 1 | 144, 6, 2 | 480, 31, 0 |
| 49 and 51 | 480, 11, 0 | 480, 11, 0 | 480, 11, 0 |

- At 35 to 38.5 GB one start in twelve leaves another program under 0, here as on main. So the price of
  35 is the one that the author names: a start where main has none.
- **A start at once keeps room for 12 GB now and not for 8**, by the word of the keeper of the PC. At 45
  to 47 GB that takes away most starts, and 31 that were ended become 13 and 6. One or two leave another
  under 0 there, where main leaves none. The one had seen no burst, and its first was over the 12. The
  two had looked on, and a later burst was larger than any before. These are too few to tell from
  chance, and no reason against the 12. ARGUED.
- At rest this PC has about 36 GB, so neither figure for a start at once is met there.

## The pace

- **It never rises during a job.** It is chosen once, at the start. The room was let rise from 38 to 200
  GB while a job ran: the engine got 3, 512 and 1 and kept them. VERIFIED, `doors.py`.
- **A named sparing pace stands**, also with 200 GB of room. One switch that is named stands, and the
  two others are the bench's.
- When the room falls from 49 or more to 36 during a job the engine keeps the full pace that it has. So
  the guard alone protects then, as on main.
- A stack that was measured at the full pace alone goes on at that, though the sparing one would take
  less. The record says so. It is main's way, and no harm beside main.

**What a refusal says.** It names what there is, what is needed now, what is enough after half an hour,
and the two names by which a person may say another figure. I read six of them. The one that was wrong,
"50 are needed now, or 37 when it has looked on" under a floor of 50, is right now. The one for other
work says that it has to rest for ten minutes.

## A stack that is known as heavy

The same fault lay on both sides, and the reader's own reading of line A4 had let it through ("leaves
the other paces alone").

1. **Heavy at the sparing pace, sent to the full one.** First head: 32.5 GB at the sparing pace gave a
   forecast of 34.5 there and 34 at the full one. Mended: what a leaner pace took counts for a fuller
   one.
2. **Heavy at the full pace, and the sparing one offered with the table's figure.** Head 836cea64f.
   MEASURED on made stacks, `doors.py test_a_heavy_stack_by_the_full_pace`; the same where another stack
   of the kind took it:

| Taken at the full pace | Forecasts, full and sparing | Starts from | Main |
| --- | --- | --- | --- |
| without shorter exposures, 26 GB | 28, 24 | 27, sparing | 31 |
| the same, 31 | 33, 24 | 27, sparing | 36 |
| the same, 36 | 38, 24 | 27, sparing | 41 |
| with shorter exposures, 34 | 36, 32 | 37, sparing | 39 |
| the same, 36 | 38, 32 | 37, sparing | 41 |

   By the first fills the sparing pace saves about 1 GB. So a stack that took 31 needs about 30 there,
   and began with 27. DERIVED. The keeper's floor of 35 hides the light ones on this PC, but not on
   another. Mended in b837d9109: a run at the full pace raises the sparing forecast to its peak and 2
   GB, less what the table puts between the two paces. Run again there: without shorter exposures each
   stack starts where main starts it, at 31, 36 and 41 GB. With them, 34 starts from 37 and 36 from 39,
   at the sparing pace. Both keep about 4 GB over what the job should take. A stack that took 30.8 at
   the full pace keeps its 32.

## `fills.fill` against the two scripts

- The switches, the limit of time, the stop file, the refusals and the words are those of
  `clean-fill.py` and `fills.py`. What a fill must not find left over in its surroundings is refused in
  both. By reading.
- One check was missing: that exactly one window was made. It is there now.
- The names of other work come from the keeper's file. None stands in the branch, neither in the files
  nor in its older commits. VERIFIED by a search of each commit's changes; two of the names are also
  common English words, and stand here as those alone.
- **Looking starts nothing.** I held every door that starts a program, makes a folder, writes or
  deletes, and called it with seven forms of "no" and five sets of arguments. Nothing was started, made,
  written or deleted. It lists the folder of the shots and reads the journal there, and opens no shot.
  VERIFIED.
- Its forecast is made for the stack now, and not for the older window's folder.

## Doors that I tried beside the author's

- **Rows of measured runs** that are cut in the middle, two in a line, a list, `null`, not a number,
  below zero, `true`, empty, from another program, of another job, with a pace in words or with no pace:
  none counts, and none stops a job. Figures written as text stopped every whole job of that stack on
  the first head, and on main too. They count now.
- **The lock folder by a junction**: the keeper's floor holds by either name. Two jobs by the two names
  never ran beside each other.
- **Two starts within one look**: 12 engines, begun in pairs at the same moment, half of them without a
  lock folder. None ran beside another.
- **`measured` as a junction to a folder of shots** is refused, and the shots stay as they were.

## Planted faults

Ten of the author's, picked by me, each against the tests that he names, and sixteen of my own against
his whole set `test-bench-fills.py`, or the test that he has written for them since. MEASURED. The ten
ran on 1359da3b5, m1 and m7 to m12 on the heads from there to 836cea64f, and m2 to m6 and m13 to m16 on
b837d9109:

| Fault | Caught |
| --- | --- |
| a4b, a5, b2b, b5b, b6b, d1, e1e, f12, k9, k10: the author's | each by the test that he names |
| m1 a half-written row is an error | yes |
| m2 a run of a stack with shorter exposures counts for one without | first head no; now yes |
| m3 the variables of the process stay when a fill fails | first head no; now yes |
| m4 a keeper's file that is a link is taken | first head no; now yes, played |
| m5 a command writes its row under the full pace | no at 1359da3b5; now yes |
| m6 a run at the full pace says nothing of the sparing one | yes |
| m7 the look asks for the full pace | yes |
| m8 the full pace is taken after looking on | yes |
| m9 the sparing pace is offered though it asks for more | yes |
| m10 two new windows are no fault | yes |
| m11 the keeper's `burst.txt` is not heard | yes |
| m12 a stack that nobody measured keeps the old 8 | yes |
| m13, m14 a fill, and a render, writes its row under the full pace | yes |
| m15 no gap between the paces for this stack's own runs | yes |
| m16 what a run at another pace had come to is no least | **no**, mend 3 below |

The one that mattered was m5. A run at the sparing pace, written down as one at the full pace, would
send its stack there the next time with too low a forecast. The author wrote the tests that were
missing. On the present head I ran his set `test-bench-fills.py` myself as well: 47 tests, all well.
MEASURED.

## Windows' error 53

**It does not bar this merge.** The branch does not touch `closed.py`, and main has the same hole today.
It belongs to the lane that brings every delete through one check (`agent-toolbox-closed-all-2026-12-29`
in the milestone ledger), whose row names it.

## For the merge

1. **Squash only.** The first head's trace of the room held a clock time in each row and `lines-6.md`
   one more. Both are gone from the files, but not from the older commits of the branch.
2. **The sets with main's programs run on the final head first**, and the light ones that have not run
   there (near, p1, withstack, asked, given, whole, guards, help). `run` and `render` hand the engine
   another pace than on main, and only those sets show it with a true program. The squash waits for
   them.
3. **One test row more** (m16). A run at another pace that was *ended* still counts for a stack that has
   a good run at this pace: 29.84 at the sparing pace, and one ended at 36 at the full one, gives 34.
   The code does it. No test asks for it.
4. **One sentence of the record goes.** "For a start at once the 7 and 8 of 360 become 0" sets unlike
   beside unlike: those 7 and 8 have looked on for half an hour, and stay. What fell to 0 are the 16
   starts at once that were ended at 45 to 48.5 GB.
5. **The record's list of checks names the final head**: its sets, the number of tests, and which
   planted faults were run again there.

Mends 3 to 5 change no code of the bench. If none is changed, the merge needs no further look of mine.

## What is not shown

- No real fill was run at any pace since the first one. That the sparing pace takes under 32 GB rests on
  one stack.
- The 2.3 seconds in which a fill of 30 GB would be ended are derived. If they are more, more goes under
  0.
- That the pace changes no pixel I did not run again. The author's check compares the merged picture and
  the master on a made stack, with a switch planted first that does change them. By reading it holds.
