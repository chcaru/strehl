p='G:/strehl-work/tb-review-wholejobs3/review-wholejobs3.md'; t=open(p,encoding='utf-8').read()
t=t.replace('@@VERDICT@@','''**MAY MERGE.** The mends do what they say, and nothing that was sound before is broken. What is found below is on
main already, but for one test that became weaker. It may follow the merge.''')
t=t.replace('@@ROOM@@','''## 4. The three sets that failed for want of room

The squeeze was planted in the process, never on the PC: a made figure for the free memory
(`squeeze/sitecustomize.py`), a limit on the memory of the set and all that it starts (`limited.py`), or a slow
begin of each Python. Main is main d3472f220.

| Set | Squeeze | Lane | Main |
| --- | --- | --- | --- |
| guards, no program | 9 GB free | 3 failures in one test | the same 3, and 1 error |
| guards, no program | 11 GB free | 64 pass | none of these (its copy lacked a folder: 1 failure) |
| guards, no program | may ask for 0.3 GB in all | 13 | not run |
| p1, no program needed | each Python begins 10 seconds late | its one test fails | fails too |
| m1, program | 9 GB free, two cores | 1 error | 2 errors |
| p1, program | 9 GB free, two cores | @@P1@@ | 3 errors |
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
skip for want of room must be counted aloud by `with-a-program.py`, else "11 of 11" would hide it.''')
t=t.replace('@@SETS@@','''**Sets without a program**, all on this commit: whole 86 (four times), guards 64, env 18, given 6, compose 67,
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
down as it began.''')
open(p,'w',encoding='utf-8',newline='\n').write(t)
