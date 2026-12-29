# An everyday question finds its call

**Three rounds.** The first is below as it was handed in. The [second](round-2.md) mends what a reader
found. The [third](round-3.md) weighs anew and brings a check for lanes; its figures are the present ones.

Lane `tb-find`. `python scripts/bench "<plain words>"` names the call that answers. The way of measuring
and the pass lines were written first: [measure.md](measure.md). Labels: MEASURED, VERIFIED, DERIVED,
ARGUED, UNVERIFIED.

## The method

`scripts/bench/asked.txt` keeps 2,802 ways in which people ask, in blocks: one for each call, page and
call not built, and four for what the bench does not do. `scripts/bench/asked.py` holds a question
against the words of each page, against the nearest two kept ways, and against all ways of a call
together. Then it multiplies by the share of the question's own words that the call meets. If the best
is too weak, or lies outside the bench, the answer says that nothing fits and names the way by hand.

A word also meets its near-synonyms (`same-words.txt`) and a slip of one letter. There is no model, no
network and no new package.

## The three lines

MEASURED on the second held-out set, which was opened once, after the search was frozen in `08f13b8b7`:

| Line | Needed | Main | Frozen search | |
| --- | --- | --- | --- | --- |
| 1. right call among the first three | 8 of 10 | 27 of 40 (68 %) | 35 of 40 (88 %) | PASSED |
| 2. nothing fits, and told so | 8 of 10 | 9 of 16 (56 %) | 14 of 16 (88 %) | PASSED |
| 3. questions that main found and this loses | 0 | | 13 of 394 | **FAILED** |

The writers' own questions of that set: 14 of 22 on main, 19 of 22 now; none fits, 1 of 2, then 2 of
2. Tasks and own together: 41 of 62 on main, 54 of 62 now (87 %); none fits, 10 of 18, then 16 of 18
(89 %).

**A change after the freeze.** Four of the 13 lost questions stood in the build set or in the tests,
and a test of `scripts/test-bench-masters.py` failed. I added 19 ways of asking for those, and none
for a held-out question. The four came back and the test passes. The second set was asked again: the
counts are the same, 35 of 40 and 14 of 16. **Line 3 still fails, with 9 of 394: six in the first
held-out set and three in the second.** They are listed below. I did not mend them, because that would
be tuning on a held-out set.

## Every set

MEASURED with `ask.py`. "Wrong" is a wrong call named with confidence, which is worse than silence.

| Set | Main: found | wrong | told | Frozen: found | wrong | told | Head: found | wrong | told |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Build, 126 | 83/106 | 18 | 14/17 | 93/106 | 11 | 17/17 | 97/106 | 9 | 17/17 |
| Kept by tests, 194 | 158/167 | 5 | 25/27 | 165/167 | 1 | 27/27 | 166/167 | 1 | 27/27 |
| Held out 1, tasks, 56 | 30/40 | 9 | 13/16 | 37/40 | 2 | 15/16 | 37/40 | 2 | 15/16 |
| Held out 1, own, 24 | 19/24 | 4 | | 19/24 | 4 | | 19/24 | 4 | |
| Held out 2, tasks, 56 | 27/40 | 11 | 9/16 | 35/40 | 2 | 14/16 | 35/40 | 2 | 14/16 |
| Held out 2, own, 24 | 14/22 | 5 | 1/2 | 19/22 | 3 | 2/2 | 19/22 | 3 | 2/2 |

At the half-way point (`9015c0f08`) the first set gave 37/40, 15/16 and, for its own questions, 17/24.
Three questions of the build set are answered by a tool of the shelf alone, 3 of 3 throughout.

To repeat it, from the root of the repository:

    git archive --prefix=main/ ff18abc6e scripts shelf studies finishes docs/proposals AGENTS.md \
        crates/strehl-cli/src/switches.toml | tar -x -C <a scratch folder>
    cd experiments/agent-toolbox-build/find
    python ask.py --tree <scratch>/main --out main.json build-set.txt held-*.txt kept
    python ask.py --misses --was main.json build-set.txt held-*.txt kept

## What still fails

| Question | It says | Why |
| --- | --- | --- |
| *how long will it take to put 180 photos together* (twice) | fold, compose | no call tells a time |
| *did the bug / the insect move while I was shooting* (three times) | stacks, ask, peek | no page says it |
| *bring out the detail in the dark underside ...* | nothing fits; layer, develop under it | too many words that no page has |
| *i made it worse, go back to how it was this morning* | nothing fits | "this morning" pulls it to everyday life |
| *why is my computer fan so noisy* | noise_in | "noisy" outweighs "computer fan" |
| *this bit looks completely flat, is that real or did the software make it up?* | nothing fits; written_by third | two questions in one |
| *I restacked the beetle and now my old edits won't load* | nothing fits | "restacked" is nowhere |
| *what bugs do i have here?* | nothing fits | "bugs" pulls it to the animal itself |
| *what settings can i even change when it combines the photos?* | layer, written_by | |
| *did anything go wrong with that spot i got ready earlier* | shelf, peek | |
| *how do i glue a leg back on a dried beetle* | retouch | a real leg reads as one in the picture |
| *camera says update available, how do I install it* | python | "install" is the page's word |
| *how will this redone patch look once it's brightened ...* | layer, fold | |
| *what can i break here for good?* | first_look | |
| *i think a few photos in the middle are missing* | peek, lies_on | |
| *why do the hairs have a double edge where they cross* | along, price | |

The first six lines are the nine losses against main. The rest main missed too.
ARGUED: the first two ask for something that no call gives, so more words are not the cure. A page that
says what a render costs, and a line on movement in the page of `lost` or `refused`, would be.

## What shows that it can fail

VERIFIED by `scripts/test-help.py Pages` and by hand, on the second set's tasks (found / told):

| Search | Found | Told |
| --- | --- | --- |
| as it is | 88 % | 88 % |
| the kept ways of asking taken out | 55 % | 94 % |
| the near-synonyms taken out | 78 % | 88 % |
| always *window, look, fold* | 12 % | 0 % |
| always "nothing fits" | 0 % | 100 % |

The gain comes from the kept ways. Nothing is a whole question learnt by heart: a test compares every
way with every question of every set. Leaving each way out of the file in turn and asking it found its
call for 1,986 of 2,440 (81 %), where main found 1,036 (42 %); 287 of 339 (85 %) of those outside were
told.

## What it costs

MEASURED on a busy PC, so rough. One search takes 0.3 s, on main 0.2 s; the scoring is 0.02 s of that
and most of the rest is the shelf. The whole command takes over a second, as on main: that is the
start of Python and of the bench.

## What is weak

- I wrote the tasks, so I knew what the second set asks about. The writers' own questions are free of
  that, and stand apart above.
- Before the freeze I took out 28 lines from the "outside" blocks because their topic came from a task
  of the second set. Some others may have stayed near one.
- The keys of the own questions are mine, written after a set was opened and before the search was
  asked.
- The writers were models. How people type is UNVERIFIED.
- After the first set was opened I wrote about 670 more ways, for every call, and named no failure of
  that set. I had seen them, so the first set is no longer clean. The second was not opened.
- The numbers in `asked.py` were chosen on the build set, the kept set and the ways left out in turn.
- A call without a block is found by its page alone. A test asks for at least 12 ways for each.

## For a newcomer

Nothing on the first screen changed: 45 lines, and it already says *in your own words*. An answer that
nothing fits now names the way by hand, or says what the bench does not do.

## Written by hand

No picture was touched, so no call of the bench was used but its own `help`: 0. By hand, for want of a
call:

| What | Lines |
| --- | --- |
| `scripts/bench/asked.py`, the weighing | 183 |
| `find/ask.py`, the measurement | 99 |
| changes to `help.py` and `test-help.py` | 100 |
| words, no program: `asked.txt`, `same-words.txt` | 3,207 |
| scratch, thrown away: trials, a second method (a ridge classifier, no better), patches | about 840 |
