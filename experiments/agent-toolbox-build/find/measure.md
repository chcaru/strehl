# How it is measured whether an everyday question finds its call

Lane `tb-find`. Written and committed before the search was changed. The pass lines are the root's.
Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

## The pass lines

On the second held-out set, opened once, at the end, after the last change of the search:

1. the right call is among the first three named for at least **8 of 10** questions that have a call;
2. for questions that have none the bench says so for at least **8 of 10**;
3. **no** question that found its call on main loses it: in the build set, in the questions that the
   tests keep, and in both held-out sets.

A line that fails is reported as failed, with the questions that failed.

## What counts

- **Found:** a right call is among the first three names AND the answer does not begin by saying that
  nothing fits. A right name under "nothing fits" is no find. Earlier lanes counted all of five names,
  so their figures are higher than these.
- **Told:** the answer to a question that no call answers says that nothing fits.
- **Named wrongly with confidence:** no right call among three, and the answer does not say that
  nothing fits. It is counted apart, because it is worse than silence.
- A page (`disk`, `queue`, `guards`, `render`, `switches`, `python`) counts as a call. So does one
  that is not built, for its page says how it goes by hand.
- A question whose only answer is a tool of the shelf is counted apart and enters no line.
- Several calls can be right. They are written down before the search is asked.

## The sets

| Set | Questions | Where from |
| --- | --- | --- |
| Build | `build-set.txt` | the records: readers, newcomers, lanes, missed calls, and some for nothing |
| Kept | `PHRASES` in `scripts/test-help.py` | what the tests held already; most were tuned on |
| Held out 1 | writers A and B, 80 | opened once, at the half-way point |
| Held out 2 | writers C and D, 80 | opened once, at the end |

**The writers** are four fresh agents. Each got 28 tasks in plain words, `tasks.txt`, and was told to
read nothing else. It wrote one question for each task and twelve of its own. It never saw a call's
name, a page, the code or this lane's work.

**The keys.** For a task the right calls were fixed before any question was written: the middle column
of `tasks.txt`. For the twelve of its own I write them after a set is opened and before the search is
asked.

**What is weak in this.** I wrote the tasks, so I know what the second set asks about, though not its
words. I shall not write words for a task. The twelve free questions of each writer are not touched by
that, so they are reported apart too. The writers are models, and so am I: people may ask otherwise.

**The seal.** The files lay finished before the search was touched. I had only the count of lines and
the SHA-256, and have not opened them:

| Writer | SHA-256 of its 40 lines |
| --- | --- |
| A | `0ee9989858aabe1a394df3fff481b176a9064ca4256dd4a2445eaeb210a5b9e5` |
| B | `ce0334dddce89d903c25e55b7ad2382e1834707c829614b668d1ab1120cf4de1` |
| C | `3f0445c6dfc2cf113deaf477e8de4c08f4dc6fa509662580507b8e774b978f53` |
| D | `3650a25c7f0555f0ca60b18056a5de3b43c02ac23ab66315ce8b9a33f8cbb7c9` |

Each set is asked of main and of the new search when it is opened. Main is a copy of `ff18abc6e` in my
scratch.

## Main as it is

    python ask.py --tree <copy of ff18abc6e> --misses build-set.txt kept

MEASURED on main `ff18abc6e`:

| Set | Call among three | Wrong, with confidence | Nothing fits, told | By the shelf alone |
| --- | --- | --- | --- | --- |
| Build | 83 of 106 (78 %) | 18 | 14 of 17 (82 %) | 3 of 3 |
| Kept | 158 of 167 (95 %) | 5 | 25 of 27 (93 %) | |

The build set flatters main. Twenty of its questions, the reader's, were mended in the pages' words
after they were known, and the lanes' own wishes use the bench's words. The ten everyday questions
that nobody mended: 2 of 10. One search takes 0.2 s, and the whole command 1.2 s on a busy PC, nearly
all of it the start of Python and of the bench.

## How a must-fail is shown

- A search that names the same three calls for everything, and one that always says "nothing fits", must
  fail lines 1 or 2.
- The gain must come from what was built: with the kept ways of asking taken out, the figures must fall.

Corrected after the first commit: it said "thirty of its questions". Twenty are certain.
