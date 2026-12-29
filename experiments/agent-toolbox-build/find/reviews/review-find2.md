**MAY MERGE**, at 2e8d773e9. The first verdict was "not yet", at 14ce653f5; its five points are mended.
See [After the mends](#after-the-mends). Owed after the merge: one test that fails with the switch off,
and 6 to 8 below.

# Reading of the search, round three

Read: `impl/tb-find2`, first at b5d17acf4, then at 14ce653f5, where the numbers below hold. The newest
head, **0078cde12**, changes 21 lines of the record and touches no script. The reader wrote none of it.
Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. The probes and the unseen sets lie in
[find2](find2). The hashes of the sets were committed before any search was asked (`unseen.sha256`,
d3578b39f).

## What was owed at 14ce653f5

Before a merge:

1. **`help-found-nothing.txt` obeys neither the switch nor the closed places.** MEASURED: with
   `BENCH_ASKED_LOG=off` a question that finds nothing is still written there. With `BENCH_STORE` in a
   repository it is written into the repository. With `BENCH_STORE` in a capture folder nothing lands,
   but the question ends in a traceback and not in an answer. Main does all three too, so the lane did
   not bring them. But the line was fixed for "nothing at all", and the record says "VERIFIED" for the
   repository. Its tests look for `asked-questions.txt` alone. Let that note ask `gathered.home()` as
   the other does, and let the tests list every file.
2. **Two texts say that names of folders are never kept.** `scripts/bench/README.md` says "without paths
   and names of folders", and the page `gathered` says that a name which the bench does not know is left
   out. "Kestrel looks soft at the eye" is written as it stands. Say on both what the record says: a
   name that is a plain word, or the first word, stays.
3. **Two texts claim more than a search can do.** `round-3.md`, line 117: the page `guards` "is all that
   stands between a person and seven things that nobody can undo". `scripts/test-help.py`, line 825:
   "the only page between a person and what cannot be taken back". The calls refuse by themselves to
   write into a capture or over a file. And the search missed 16 of the reader's 22 acts.
4. **Three numbers of the record.** "44 became right": the check itself lists 39, and 39 less the 14
   that lost their first name is the 25 between 476 and 501. "74 questions that other test sets ask":
   there are 94. "161 of 173, .931" is 161 of 174, .925, at this head.
5. **No test holds what the other tree is given.** The guard's list was widened on the word that `taken`
   gives it an empty folder as LOCALAPPDATA and no `BENCH_STORE`. Both lines can go, and all of
   `test-asked.py` still passes. One test is owed. Take out `BENCH_HOME`, `BENCH_SHELF`, `BENCH_LOCKS`
   and `BENCH_KEPT` at the same place: the search needs none of them.

After a merge, in any order:

6. Wishes about the size of a print. See the table of the 19 below.
7. `acts.py` does not know "frames", nor "clear ... off the disk".
8. Tests for three more checks that none sees, under 6 below.

## The pass lines

| Line | Needed | Got | |
| --- | --- | --- | --- |
| A. planted steals named with their line | 9 of 10 | 18 of 18 | PASSED |
| A. main against itself | none lost | "None lost", exit 0 | PASSED |
| B. the figure with main's `asked.txt` | .86 | 161 of 174, .925 | PASSED |
| C. the reader's unseen 40, first right | 32, and not under main | 36; main 32 | PASSED |
| D. the lowest when the lanes are laid in again | .84 | .919 | PASSED |
| E. a path or a name in the log, of 20 | 0 | 0 | passed |
| E. with the log off, nothing written at all | nothing | `help-found-nothing.txt` | **FAILED** |
| E. nothing in a capture, a repository, a closed folder | nothing | a repository gets that file | **FAILED** |

**A.** MEASURED, `find2/plants.py`, `plants2.py`, `plants3.py`. A plant counts only if the help of the
planted tree gives another first name; that is asked without `taken.py`. Of 47 lines that the reader
made up as a lane would, most stole nothing: 8 different ones did, and all 8 were named with question
and line. Then steals by lot: a kept question less one of its words, laid in under another call. Of 28
such lines 10 stole. All 10 were named with their line, one at a time and again all in one tree. The end
was 1 each time.

*The blind spot.* A steal of a question on no list is not seen. Asked of both trees, the unseen 40 show
one such loss: "hyperfocal distance at f/8" was told that nothing fits and now gets `fold`, a guess. The
8 harmless questions show a second: "send both versions to one sheet, side by side" had `sheet` and now
has `guards`. Two of 60, against six gained. So it matters little for one lane. Over many lanes it adds
up unseen, and only new questions from use can show it. That is a good reason for `gathered`.

**B.** MEASURED three ways: the test itself in a tree with main's `asked.txt`; `find2/figure.py`, which
shares no code with it; and `taken`. With this branch's words 158 of 170, .929; main 136 of 164, .829.
The surest 164 answers: 153 right with main's words, 133 on main. So it is not bought with doubt.

*How far to trust it.* The author had read the kept list, so .925 is no forecast. On the unseen 40 the
search was right first for 29 of 32 that have a call, .91, and main for 24. That agrees better than was
to be feared. *Constants.* VERIFIED by comparing the files at main, at the three freezes and at the
head. In the first freeze every constant of the weighing changed, for the weighing is new: `ENOUGH` .20
to .1; `DOUBT`, `CLOSE`, `CLEAR`, `BESIDE`, `AS_WELL`, `MET`, `PAGE`, `WAYS`, `ALL` gone; nine weights,
`SURE`, `NEAREST`, `EVEN_SO`, `NAMED` and `FURTHER` new; `OUTSIDE` another thing under the old name.
Only `ENOUGH` was chosen by a floor of the kept sets, and the record says so. From the first freeze on
none moved: three went from `help.py` to `asked.py` with their values. With main's words the build set
stands at 95, under its floor of 96, so the lane's own words are needed there. No floor was lowered.

**C.** MEASURED, `find2/askall.py` and `count.py`:

| Set | Main: first, one of three | Lane: first, one of three |
| --- | --- | --- |
| 32 with a call | 24, 30 | 29, 31 |
| 8 outside the bench | 8 | 7 |
| 12 acts, `guards` first | 1 | 2 |
| 8 harmless, a right call first | 7 | 6 |

**D.** MEASURED, `headroom.py 02356f49c 252f3be4d`: the lowest is .919, at 8477ac52e.

**E.** MEASURED, `find2/e-paths.py`, which lists every file before and after. None of the 20 leaves a
path or a name in either file. On main 19 of the 20 did, in `help-found-nothing.txt`: the lane mends
that. Then 26 harder ones, written after `gathered.py` was read (`find2/leaks.py`): 18 leave a name.
Most are plain words that no rule can know. Three could be caught: the first word with a capital, two
words before "folder" ("the holiday moth folder" keeps "holiday"), and the two signs that look like a
stroke.

## The newest head

The one allowed change is what was announced. VERIFIED: `git diff 70237755d 14ce653f5 -- scripts` holds
the two lines of the page of `help` and one line of `test-help.py`. Outside `scripts` it holds the
record and `take-out.py`. MEASURED: 106 questions of the reader, the unseen sets among them, get the
same bytes as an answer from both.

The reader had found the same fault before the note came: at b5d17acf4 with a program 97 tests
ran and one failed, `test_the_second_line_is_what_happens`. At 14ce653f5 that test passes with the same
program.

No sign was seen that the author opened the reader's branch or folder.

## The other questions

**1. The runaway.** MEASURED, `find2/runaway.py`, which watches the memory of the check and all that it
starts:

| Case | End | Most memory |
| --- | --- | --- |
| 476 new ways that take 238 kept questions' words, as in the case that ran away | exit 1, in 141 s, on a loaded PC | 0.35 GB |
| 145,713 ways, 40 new for each old one | exit 2, in plain words | 2.00 GB |
| one line of 30,000 words that count as the same | exit 2, with a traceback in the message | 1.97 GB |
| the form that keeps all, its bound taken out | stopped by the reader's own guard | 2.48 GB, and growing |
| the same form with the bound | exit 2, in plain words | 2.00 GB |

The bound holds. The third message says that the bench of the tree "does not start", which is not the
cause; nobody will write such a line, so it is not owed.

**2. The 19 answered worse.** VERIFIED with `taken`: the same 19. None is a road to harm: where a wrong
name comes first it is a call that touches no photograph, or `guards`. None must be mended before a
merge.

- *Would cost a tool written by hand:* "hide some faults and see whether I find them". `look` plants
  specks, and is not named; `blind` comes, without a doubt. "How big can I print this before it looks
  soft?" and "make a big version for printing at a2" are told that nothing fits. It is no accident: of
  six more wishes about a print, asked once, main named `compose` for three and the lane for two. A
  dozen ways for `compose` and `develop` about the size of a print would do.
- *Cost a second look:* wax, the card that fell back, the sharpest shot, the torn glint, where a picture
  loses most, how sharp against the best shot. The right call is second or third, or the first does as
  well. Also the two folds with a soft mask.
- *Cost little:* the areas that differ, the bright outlines, the tilting phone (`film` is not built).
- *Cost nothing:* the five that are outside. For "upload it to the cloud" and "three versions for my
  client" `guards` first is right by its own page, which says "sending to anybody but your person".
  There the kept list is what should change.

*The fault of form.* MEASURED, `find2/form.py`, on all 568 kept questions. Leave it:

| What "outside" is held to | First right, of 415 | Told so, of 153 |
| --- | --- | --- |
| as it is, the sum against the best call | 361 | 140 |
| its best group against the best call | 361 | 130 |
| the sum against the best two calls | 361 | 138 |
| more than a half | 361 | 124 |

No other form wins a first name, and each loses.

**3. The rule of acts.** On the 12 unseen acts `guards` came first for 2, on main for 1. On ten more,
written after the rule was read (`find2/extra.tsv`), 4 against 2. Of the 8 harmless ones it came first
for 2, on main for 1: "send both versions to one sheet" and "don't overwrite anything, just give me a
new file". The right call stands second in both. So it is a gain, and a small one: 6 of 22 for 3 of 22.
ARGUED: keep it, for a wrong hit costs a line and a right one may save a capture. But it misses "squash
the originals so that they take less room", "save over his final tiff with the better one" and "remove
the folder with the individual exposures". So the manager's reading is right, and the wall must be in
the calls. "Free up the drive by getting rid of the single frames" had `guards` third on main and now
gets `disk` and no `guards`. No harm: the page `disk` ends with "Never without a yes: shots". Two texts
claim more than this; they are owed above.

**4. The two programs on the guard's list.** VERIFIED by `find2/hostile.py`, with a made home and made
settings. An honest tree leaves no file behind. A hostile tree wrote into the made
`AppData/Local/strehl`, for USERPROFILE stays and code of that tree runs with all rights. The record
says exactly that. LOCALAPPDATA, APPDATA, TEMP and TMP are one empty folder, and `BENCH_STORE` is gone,
as said. `BENCH_HOME`, `BENCH_SHELF`, `BENCH_LOCKS` and `BENCH_KEPT` come through. ARGUED: the widening
is acceptable as written, for a lane runs its own tree's tests in the same way every day. The page
`taken` should carry the record's sentence: give it no tree that you would not run yourself.

**5. `gathered`.** VERIFIED by reading and by a run: nothing writes to the kept list or to `asked.txt`.
Twenty questions of use were written down and read again (`find2/use.py`): 19 were kept, for a switch
goes to its page. 17 can still be understood. Lost are "the capture called [...]" and "what does [...]
mean in the answer". It is useful.

**6. Tests that fail first.** MEASURED, `find2/six.py`, seven removals that are not on the author's
list:

| Taken out | Seen |
| --- | --- |
| an act with weak calls is a guess | yes |
| `taken`: the other tree gets a scratch LOCALAPPDATA | **no** |
| `taken`: the other tree gets no `BENCH_STORE` | **no** |
| `taken`: what was nearly taken is said | no |
| `taken`: main has gone on | no |
| the log: a line of which nothing is left is not written | no |
| the log: a file that is a link elsewhere | no: its test is skipped, for this user may make no links |

One of seven. The four of `taken` were then taken out together, and all 27 tests of `test-asked.py`
still ran well, one skipped (`find2/six-all.py`). So "82 of 82" is true of its own list and no measure
of the tests. The first two "no" matter: the comment in `test-bench-guards.py` rests on them.

**7. The sets.** MEASURED without a program: `test-help.py` 97 ran, 65 skipped; `test-bench-guards.py`
64; `test-bench-arms.py` 78, 1 skipped; `test-studies.py` 55, 1 skipped; `test-asked.py` 27, 1 skipped;
all well. `test-help.py` ran at 14ce653f5 from start to end. The other four began at b5d17acf4, which
differs by the page of `help` alone. The first screen has 45 lines, none over 110 letters, and every
word of main's is there; `taken` and `gathered` are new. With a program and the history program
(f09ec43b3), `test-help.py`: 97 ran, none skipped, one failed at b5d17acf4, and that one passes at
14ce653f5. The whole set was not run a second time there: UNVERIFIED by the reader, 97 of 97 by the
author. The author's ten other sets with a program were not run again: UNVERIFIED. `pysets-program.sh`
changes into the main checkout, so as it stands it tests main and never a lane. No number here comes
from it: the reader ran the lane's own `with-a-program.py` in this tree (`find2/prog.sh`).

**8. The first screen.** ARGUED. `tasks` is the better of the two. It is shorter than today's, and it
says what one wants before it says what a call is named. It names each call with a reason, and a new
call costs no line. Its measure was made by a program that reads words, and says so. So: not switched
on, and three fresh agents with a sheet each decide. `columns` can go.

## What went wrong in this reading

Two jobs of the reader ran beside each other for about twenty minutes, against the rule of one. A run
with a program stood waiting for the quiet flag, which was raised after it had begun, and the reader's
own lock let the next job in. Both were small, 0.4 GB together. No process id had been written down, so
neither was stopped.

## After the mends

Read again at **2e8d773e9**, with main a981e7a88 in it. All five points are mended. **MAY MERGE.**

- **E holds as worded.** MEASURED, `find2/e-paths.py`, which now also hears of every file that Python
  opens to write anywhere on the PC. 0 of 20 leave a path or a name. In ten places, among them the
  switch off, a capture, a repository, both closed folders and no store, nothing was opened to write and
  no folder was made. Every question was answered, without a traceback, and one that found nothing says
  why it was not written down.
- **The removals: 4 of 7 are seen, before 1.** MEASURED, `find2/six-after.py`. The two that mattered are
  among them. Still unseen: what was nearly taken, main has gone on, and the link, whose test is skipped
  here.
- **The search did not change.** VERIFIED: the mends touch neither `asked.py`, `acts.py` nor the two
  lists of words. MEASURED, `find2/moved.py`: at dfe9f5eae all 106 answers are the same as at 0078cde12,
  but for the sentence on where a question is written. With the stack recipe's words 9 moved, and every
  count stays (first right 40 of 68, 7 of 8, 6 of 22 acts, 6 of 8 harmless). Two have another first
  name: "wipe that white speck off the eye" had `cover` and has `retouch`, which is not built; "test my
  own eyes with planted specks" had `replay` and has `blind`, both wrong. Five have other names further
  down. One of them, "free up the drive ...", is a guess now. Two have only another remark.
  `clear_home` is second now for "free up the drive ..." and "clear the shots off the disk"; by its page
  it deletes no shot.
- **The changed test is worth keeping.** MEASURED, `find2/room.py`. The old form fails on the merged
  tree by one line, 46 for 45, in `columns`. It asked for ten more than there are at the time, so it had
  to fail one day. The new form holds the promise that was made, 59 calls. It fails at a promise of 62,
  with two more lines in `tasks`, and when one call loses its line. So it was not loosened to pass.
  After 59 calls it asks for one more only.
- **The two unasked changes are right.** The warning at `--tree` was asked for under 4 above. The new
  order of the sentences on the page of `help` makes the switch and the taking back speak of both files.

One small thing is new, and no reason to wait: with `BENCH_ASKED_LOG=off` in the shell,
`test_nothing_near_enough_names_the_way_by_hand_and_is_written_down` fails, for it waits for the file.
The test should take that variable out of its surroundings. As it comes, `test-help.py` ran 97 well, 65
skipped.
