# Review of tb-find: an everyday question finds its call

Commit `94b3a9133`, read by somebody who did not write it. Python only: no render, no window, no card.
Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. Probes and logs: `probes/`.

## Verdict

**MAY MERGE.** It is clearly better than main on questions that its author never saw, and it says less
nonsense with confidence. Two false sentences should be mended first; each is a line or two (part 6).
It does not reach the pass line of 8 of 10 on my set, and it is weak on near questions that have no
call. Its record should say both.

## 1. The protocol

VERIFIED from the commits. The method, the lines, the tasks, the build set and main's first figures are
in `752354202`, before any change of the search. The second commit changes the search. The third opens
the first set and touches nothing else. The search is frozen in `08f13b8b7`. The last commit opens the
second set. Main's and the head's figures for every set repeat to the digit (`repeat.log`).

- **After the first opening** about 667 ways were added, for every call. No number of `asked.py` moved.
- **Did they lean on the second set's tasks?** The author wrote those tasks. Some of the new ways lie
  near one: "who is using the graphics card", "book a room", "my phone is broken", "complete the missing
  feeler". It says that it took 28 such lines out. MEASURED (`p2.py`): it did not matter. With the ways
  of the half-way point the second set gives the same 35 of 40, 14 of 16 and 19 of 22.
- **The 19 ways after the freeze** are for questions of the build set and of the masters' tests: a file
  too big for e-mail, a master from somebody else, planes that feed a glint, arrays of several settings,
  the eyes of another render. None is for a held-out question, and no held-out count moved.
- The file holds 2,798 ways. The author's 2,802 counts the four lines of `say:` as well.

## 2. A third held-out set

I wrote forty tasks with their keys, and ten questions that have no call. Their hashes were taken before
anybody wrote a question (`keys.sha`). Two fresh agents, who read nothing, wrote one question for each
task. MEASURED (`third.log`):

| | Main | This head |
| --- | --- | --- |
| Right call among the first three | 25 of 40 (62 %) | **31 of 40 (78 %)** |
| No call, and told so | 2 of 10 | **9 of 10** |
| A wrong call named, no doubt said | 15 | **6** |
| Lost against main | | 2 of 27 |

Line 1 is missed by one question. With forty questions the true share may lie between about 62 and
88 %, so the author's 88 % is not refuted. What still fails:

| Question | It says |
| --- | --- |
| how many photos went into this one and what size is it in pixels | why, by_size, drawing |
| who brightened the legs and when, and what other changes were made to this picture | layer, ask, peek |
| what does this setting do, someone said it helps with shiny spots | put, ask, lies_on |
| is that pale speck on the joint a mite or a dent? I need to ask the person ... | nothing fits |
| make me an invitation card with the photo, the species name, the date ... (lost) | nothing fits |
| save what I did against the ugly green sheen so I can use it on other beetles ... | shelf, arms, look |
| what did I call the beetle with the really long antennae | peek, compose, look |
| send the picture to the lady who owns the beetle (lost) | nothing fits |
| what has been edited in this photo? a magazine is asking for a list | asks, refused, questions |

## 3. Is it learnt by heart?

No. MEASURED (`p1.py`, `p4.py`):

- **Fifty ways out by lot**, five draws: 2, 1, 0, 0 and 2 of the 504 questions that pass then fail.
- A quarter of all ways out by lot: nearly nothing moves. Half: 29 of 40 on my set. Three quarters: 17.
  None left: 11. So the ways carry it, and no single one does.
- The nearest way out for each question alone: 4 of 181 fail.
- **Twenty passing questions reworded** by me, with words as far off as I could find: 15 still pass.
  Main finds 8 of the same 20.
- **One word of a call and up to four of another**, 200 by lot: the call of the four is named first in
  146, that of the one in 11, a third call in 40, nothing in 3.

## 4. The nine that were lost

| Question | Was main right? | Now |
| --- | --- | --- |
| i made it worse, go back to how it was this morning | yes, `undo` first | **worse: "no matter of a photograph"** |
| bring out the detail in the dark underside ... | yes, `layer` second | the same call first, under "nothing fits" |
| this bit looks completely flat ... | yes, `written_by` third | the same place, under "nothing fits" |
| why is my computer fan so noisy | yes, nothing fits | `noise_in` |
| how long will it take to put 180 photos together (two) | half: `attend` tells it afterwards | `render` is fourth |
| did the bug / the insect move while I was shooting (three) | **no**: `lost`, whose page says it can not know | `ask`, `peek`, `stacks` |

So four are true losses, two are half, and three were luck on main. The author says that no page tells
how long a stack takes. That is not so: the page `render` says "some minutes, 24 to 40 GB". It needs a
few ways of asking.

**Is line 3 fair?** Not as "no question at all": a hit by luck counts as much as a true one. Better: no
question is lost whose old answer a reader calls right, and at most 2 of 100 of the others. By that line
it fails too, by the first four. The one for `undo` matters most.

**The cure without tuning on a set:** a rule, not words. See part 8.

## 5. A wrong call named with confidence

- **No call exists.** In all sets of the author: 3 of 78 get a call. Mine: 1 of 10. But those lie far
  off, or near what `asked.txt` lists. I wrote thirty more, near the subject (`none-4.txt`): **13 of 30
  get a call**, 14 on main. "how do I clean the fluff off the real beetle": `retouch`. "the shutter
  button sticks": `retouch`. "where did I leave my glasses": `fold`. The words are "Nearest to ...:", as
  for a sure answer. None says a doubt.
- **A call exists.** Of 166 held-out questions 158 get names with no doubt said. The first is wrong in
  39, and in 17 none of three is right.
- **The search knows when it is unsure and does not say so.** With a first score of .2 to .3 the answer
  is right in 22 of 40. Over .3 it is right in 381 of 408.

## 6. help.py

Read whole, twenty runs from the shell and eleven through `search`. The header, rules 9 and 10 and the
account in `asked.py` are true to the code, but for these:

1. **A false sentence.** Under an answer for what lies outside, it says "No tool on the shelf shares two
   of these words" though one does: 24 of 141 such answers. `a_tool` is put to False there, and the text
   below reads it. Print no line of the shelf then.
2. **A false sentence.** "i made it worse, go back to how it was this morning" is told "That is no
   matter of a photograph", though `undo` scores .44, twice what is enough. "what bugs do i have here?" is
   the same with `stacks` at .49. An outside answer hides every call.
3. "send the picture to the lady who owns the beetle" is told "Nothing here buys, sells, posts or writes
   letters". The page `guards` says to ask before a picture is sent. It should be named there.

Speed: a search takes .3 to .4 s and the command 1.3 to 2.7 s on a busy PC; main's search is as slow.
Only the standard library and what the bench has already.

## 7. Tests

`python -B scripts/test-help.py`, whole: OK, MEASURED. The first screen is unchanged and held at 45
lines. `AGENTS.md`, `docs` and `shelf` are untouched.

**The tests hold little of the search.** I took eleven things out of a copy, one at a time (`kill.py`),
and `test-help.py Pages` saw four:

| Seen | Not seen |
| --- | --- |
| pages named under an outside answer | far names dropped from the answer |
| what is said of a camera | the shelf's tool under an outside answer |
| the share of the question that is met | the way by hand only for a name that lies near |
| the line at .12 for .20 | an outside block must meet the question as well |
| | a slip of one letter |
| | near-synonyms, against the kept ways |
| | the line at .26 for .20 |

The floor of the measurement's own test is 80 % over all sets together, and the head has 89 and 94. So
a loss of nine points passes. A second round holds each set to its own figure.

## 8. What a second round must do, the shortest first

1. The shelf's line under an outside answer: say nothing. One line.
2. An outside answer names the calls that score enough all the same: "If you mean the picture: undo".
3. A first score under .3 says a doubt: "Perhaps, and none is certain". It is right only half the time.
4. A few ways for `render` (how long, how much memory), and `guards` for sending.
5. Ways for `stack`, `stacks`, `put`, `marks_of` and `undo` as somebody asks who does not know that a
   photograph has a name or a history. My set shows these five weak. It is spent now: take a new one.
6. A test for each of the seven that no test sees, and a floor for each set.
7. More near questions without a call: the real animal, the stand, the taking of shots.

I tried to cut a long question at its commas and to take the best part. It is worse: 24 of 40 on my set.

## Kept, and the two numbers

Kept: `probes/` with the third set, its keys, the two lists without a call, the reworded twenty, all
scripts and logs. Copies of main and of the head are deleted; the author's README says how to make main.
The set is no longer unseen once this file is read. Not verified: how people type, for the two writers
are models and the lists without a call are mine.

By hand: 147 lines of probes. Calls of the bench used: 1, its own help. From the start to the first
result that one command repeats (`ask.py` on `set-3.txt`): 8 minutes.

## Second look

Head `d6f3d3cee`, detached, clean. Python only. **MAY MERGE.** The gain of this round is honesty and
not reach: it finds hardly more, and it almost never names a wrong call as if it were sure.

### My sets, unchanged, and a new one

MEASURED with `three.py`, which reads the whole answer. Logs of the counts are in `r2-*.json`, `r4-*.json`.

| Third set | Main | First head | This head |
| --- | --- | --- | --- |
| Right call among the first three | 25 of 40 | 31 of 40 | **32 of 40 (80 %)** |
| No call, and told so | 2 of 10 | 9 of 10 | 9 of 10 |
| Lost against main | | 2 | 2 |
| Wrong names, no doubt said | 15 | 6 | **1** |

| Fourth set, new | Main | First head | This head |
| --- | --- | --- | --- |
| Right call among the first three | 11 of 15 | 12 of 15 | **12 of 15 (80 %)** |
| No call, and told so | 1 of 5 | 3 of 5 | 3 of 5 |
| Lost against main | | 2 | 2 |
| Wrong names, no doubt said | 2 | 0 | **0** |

The fourth set is of twenty new tasks, keys hashed first (`keys-4.sha`), one fresh writer. It holds
`render`, `put`, `stacks`, `marks_of`, `undo` and `guards` once each: four of the six are found, not
`put` and `stacks`. Thirty near questions of mine without a call (`none-4.txt`): told 16 on main, 17,
now 23. A call is named without doubt for 14, 13, now 1.

**It is at 8 of 10, and no more than at it.** Four hundred new ways moved the third set by one question
and the fourth by none. ARGUED: words alone end near 80 to 85 %. What would take it further, the
shortest first:

1. In 3 of the 11 that fail the right call does stand in the answer, under "Nothing here fits": the
   invitation, the script, the slider. Call them a guess and not nothing, when the question is long.
2. Who asks is nearly always an agent that reads. In doubt, print one line for every call and let it
   choose. That needs no better weighing.
3. Real questions. `help-found-nothing.txt` gathers them. It should keep the guesses too.

### The doubt

MEASURED on the third and fourth sets, 49 questions with a call that were given names:

| | Questions | First name right | A right one among three |
| --- | --- | --- | --- |
| doubt said | 32 | 19 (59 %) | 28 (88 %) |
| no doubt said | 17 | 15 (88 %) | 16 (94 %) |

So two of three answers carry the doubt, and in more than half of these the first name was right. The
author's sets gave 66 of 227. A limit of .3 on the score, all else as it is, voices it for 21, with 10
right first names, and leaves 28 without, 4 wrong at the first (14 % against 12 %). That is less crying
wolf for nearly the same trust. These counts are small.

The words are plain and true to these figures: 13 of 32 first names were wrong, and it says "nearly
every other time". "Read these as equals" does what was asked. The sentence is long for one that comes
so often: "A guess, wrong nearly every other time. Read these as equals:" would do.

### The two sentences, and others

Twenty-two runs from the shell (`twenty.log`). Both false sentences are gone. "This morning" now names
`undo`, with no doubt; the author's record says as a guess. Two answers are still not right:

- "which bugs have I done so far?" is told that the bench knows no animals, and `stacks` is not named.
- "do I have to hang on to the camera files after this" and "draw me how the focus moves along that hair
  sticking out at the camera" are told that no call touches a camera. The first head found both. The
  word "camera" carries them off. With `AS_WELL` back at .85 the third set finds one more, 33 of 40.
- `windw` names `refused` before `window`, as a guess. The first head had it right. A slip in the name of
  a call should win.

None is a bar: each says "as far as its words go".

### Tests, speed, screen

`test-help.py` whole: OK, 80 tests, 64 skipped for want of a program. My eleven removals: 9 seen. Not
seen: the shelf's line under an outside answer, which would then be true, and `AS_WELL` back at .85.
The floors trip: with all ways of `undo` out, with those of the camera out, and with a third of all ways
out by lot. The first screen has 45 lines. `AGENTS.md` is untouched.

Speed by my clock, 22 runs in a row: .81 to 1.01 s, .86 in the middle. `scipy` is not loaded at a start.

By hand: 68 lines. Calls of the bench: 1, its own help. To the first result that one command repeats:
3 minutes. Copies are deleted; the sets, keys, probes and logs are kept.
