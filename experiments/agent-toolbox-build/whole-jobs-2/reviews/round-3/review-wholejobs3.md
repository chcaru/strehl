# Review of whole jobs, round three (`impl/tb-wholejobs3` at `805cf086e`)

By the reader of round two, who did not write it. Made stacks, made engines and planted programs only. MEASURED
here unless a line says otherwise. The scripts named lie in `probes` beside this file. A program was ended only
by the handle or the number that the script had when it started it.

**MAY MERGE.** The mends do what they say, and nothing that was sound before is broken. What is found below is on
main already, but for one test that became weaker. It may follow the merge.

## 1. The five tests

Each behaviour taken out in a copy, the one test run alone (`removals.py`, `stream.py`).

| The test | Taken out | Seen |
| --- | --- | --- |
| two lanes in turn | the small jobs get no time after a row of whole ones | fails: 14 whole jobs in a row, 7 allowed |
| | a row may last three times as long | **passes** |
| who leaves without having run | it hands its sign on all the same | fails: 0.004 seconds, 1.9 wanted |
| | the next needs one look and not three | fails: 0.8 seconds |
| a stream of small jobs | nobody looks at the sign | fails |
| | one that has its ticket already does not look at the sign | **fails twice of three times** |
| the parent holds a lock | no refusal before the ticket; no refusal at all | fails, both |
| `attend` and programs that work | `beside=` does nothing | fails |

All five still mean something. **One is weaker than it was.** In the stream two small jobs wait with a ticket.
They are the ones that would slip in, and two are now allowed. Main's test saw this breakage each time (2 of 2),
for it allowed none after three tenths of a second. A cure without a clock: note who has a lock at the moment
when the sign goes up, and allow those alone.

**The whole set beside a load of my own** (`loaded.py`): four Python loops, on the same four cores as the set.

| Run | Passed | Seconds |
| --- | --- | --- |
| 1, loops at normal priority, ended after 11 minutes | 86 of 86 | 1353 |
| 2, loops below normal, as the engine is | 86 of 86 | 697 |
| 3, the same | 86 of 86 | 854 |
| calm | 86 of 86 | 694 |

In run 1 the loops left the engine next to nothing: one made program took ten minutes to begin. The
test waited, and passed once the loops were gone. The author saw this too. In run 2 each loop had 516 seconds
of processor in 698. The second run beside a load was as quick as the calm one, so it was no heavy load.

## 2. `render.sha`, and what comes after it (`unreadable.py`)

**A kept render that cannot be read never starts a new one.** A read that fails was planted at the master, the
program and `run.json`, in four ways: no memory (`MemoryError`), Windows' two words for the same (`OSError` 12
and 1455), and access denied. 12 cases, 0 starts. The kept render is given back as soon as it can be read.

A person reads: "This PC can promise no more memory to any program, not even what it takes to read master.tiff.
End what nobody needs, and call again". This is so for `MemoryError` alone. `OSError` 12 and 1455 are neither
tried again nor put in words, and end in a traceback. `run.json` neither.

**A fault that this lane did not make, and does not mend.** Where a render has just ended well and its new master
cannot be read at that moment, `fold` refuses in the same words, and **deletes the whole finished render**. "Call
again" then costs a second whole render: 2 starts, nothing on the disk between them. The folder should stay, as
that of a failed one does.

**The same question of a window.** Where the note of a kept window cannot be read for an `OSError` (12, or access
denied), `window` takes it for none and starts a new fill (`_noted` in `__init__.py`). It is so on main. A
`MemoryError` starts nothing.

## 3. The leftovers

- **The dead stop file.** Its test ends after two minutes and fails. A stop file that is there already is seen too.
- **`beside=`** (`beside.py`, real programs under another name): beside one that lies still it starts. Beside one
  that computes a second of five, and one that takes and gives 700 MB, it waits and gives up. All three live on.
- **The recipe page** has the advice, in plain words, with a call that can be copied. It agrees with the code.
- **`real-fill.py`** (`masks.py`), a file that names three made places, two with a placement, one in the short form,
  one with slashes and a blank, one with an umlaut. `--dry` for each, a label that is not there, shots that are
  gone, and an engine that prints all three in nine ways and fails: **no name and no path came out.** `--dry` made
  no folder. One gap: a name with an umlaut in its escaped form (`K\u00e4fer`), as JSON writes it.
- **Ended jobs** (`lost.py`, a real reader on the log and no mock). Held for no time or for one second more: the
  folder with log and `run.json` stays, and `last-fill.log` is its own. Held for six seconds: a render ends in
  `PermissionError` and its folder is lost but for the log, and `last-fill.log` is the old one. Two seconds are
  the limit that the code names, so this is as it says.

## 4. The three sets that failed for want of room

The squeeze was planted in the process, never on the PC: a made figure for the free memory
(`squeeze/sitecustomize.py`), a limit on the memory of the set and all that it starts (`limited.py`), or a slow
begin of each Python. Main is main d3472f220.

| Set | Squeeze | Lane | Main |
| --- | --- | --- | --- |
| guards, no program | 9 GB free | 3 failures in one test | the same 3, and 1 error |
| guards, no program | 11 GB free | 64 pass | passes but for 1, which wants a folder that my copy of main lacks |
| guards, no program | may ask for 0.3 GB in all | 13 | not run |
| p1, no program needed | each Python begins 10 seconds late | its one test fails | fails too |
| m1, program | 9 GB free, two cores | 1 error | 2 errors |
| p1, program | 9 GB free, two cores | 1 error | 3 errors |
| m1, program | may ask for 1.5 GB in all | 17 of 38 | 17 of 38 |
| m1, program | 2.5 GB in all | 4 of 43 | not run |
| p1, program | 1.5 GB in all | 69 pass | 69 pass |

**They fail on main too.** There are three kinds, and none is a fault of this lane:

1. **The bench's own guard answers, and the test does not know it.** "develop: stopped: under 10 GB of memory were
   free" in m1 and p1. "it takes 2 GB of memory, 9.0 GB are free on this PC, and 8 stay free for the rest" in
   `test_a_study_from_the_command_line_or_by_hand`. It hits what lasts longer than a fifth of a second, so
   another test each time, and on a quick PC none: at 9 GB both sets also passed whole.
2. **A test that times something.** `test_a_child_is_told_that_its_parent_holds` gives a new Python nine seconds
   to begin. It needs no memory.
3. **The PC truly has nothing more to give.** m1 asks for about 3 GB. "Unable to allocate 5.38 MiB". Under such a
   limit `test_two_runs_of_a_study_do_not_share_a_folder` fails as well: its study cannot start Python. That is
   the failure that another lane saw in the last round and nobody could place. DERIVED, for its log is gone.

The words of the author's own failures are gone with their logs, so that they were of kinds 1 and 2 is DERIVED.

**What a test should do.** A test that is not about memory plants the figure of free memory, as the whole jobs'
set does: then kind 1 is over. One that times something holds until a file says go, and never for seconds. A set
that truly needs memory (m1) looks once before it begins, and skips in words, with both figures. It never
waits, for a set that waits looks like one that hangs. And it never fails, for a failure must mean a fault. A
skip for want of room must be counted aloud by `with-a-program.py`, else "11 of 11" would hide it.

## 5. Removals, pages, sets

Twelve removals beside the nine for the five tests (`removals.py`). Eleven are caught: a failed read not tried
again, a traceback in place of words, a file read whole for its hash, one try for the folder and one for the log,
the script that masks its own stack alone or not its errors, no trace while it runs, a stop file that was there,
a wait without end behind the parent, a dead stop file. **Not caught:** the end of a job that is not waited for
(`Started`, 1200 to 0). That wait was raised from ten seconds to a minute here, and no test asks for it.

**Sets without a program**, all on this commit: whole 86 (four times), guards 64, env 18, given 6, compose 67,
p1 69, m1 43, arms 78, finish 15, gaps 75, judge 61, lost 19, masters 99, measure 27, outline 28, remake 40,
replay 18, rule 9, help 81, shelf 66, studies 55, bench 27, history 76. All pass; what needs a program is skipped.
`test-history-file.py` cannot run without `BENCH_HISTORY` and ends in 8 errors; with it 8 pass, 1 skipped.

**With main's programs of c36fa4aae** (`with-a-program.py`), its last line: `11 of 11 sets well, 41 min.`

First screen 45 lines. The changed pages agree with the code. The record says that no line asks any more that
something be over within so many seconds: true for the whole set. Its three runs of 996, 978 and 972 seconds are the
author's; mine stand above.

## 6. What is left

After the merge, in this order:

1. `fold` keeps the folder of a render that ended well and whose master it cannot read at that moment. Before
   anybody makes whole renders beside other work.
2. `OSError` 12 and 1455 count as no memory in `closed.sha`. A note that cannot be read is not "no window".
3. The stream test: allow only those that had a lock when the sign went up.
4. The three kinds of part 4. A test for the wait at the end of a job.

**Before lanes may open places themselves**, the list of round two stands whole, and nothing of it was done here: one
real fill to its end, watched from outside; a second that starts from the learnt figure; a trace of half an hour at
rest that stays within 1.5 GB. Item 1 above joins it.

**The reader's two numbers:** about 290 lines written by hand against 9 calls of the bench. The first result that can be
repeated with one command, `python unreadable.py`, came about a minute after the start.

**What was ended by hand:** the shell of the reader's own first chain and its four loops, each by the number written
down as it began.
