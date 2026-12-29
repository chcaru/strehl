# The search, round three

Lane `tb-find2`. It adds a check that a lane runs before its hand-back, a new way of weighing in the
search, a file of the questions that people really ask, and two designs for the first screen. The
brief's pass lines were fixed before the work. Labels: MEASURED, VERIFIED, DERIVED, ARGUED,
UNVERIFIED.

## A fault first: the check ran away

MEASURED: the first form of `python scripts/asked.py taken`, on 450 new ways of asking, held 56.8 GB
after three minutes and still grew. It left the whole PC under 1 GB of room, and another lane had to
wait. It was stopped from outside.

The cause was found by reading. The check takes new lines out and makes the search anew, some
hundred times. It kept every search that it had made, each with a table of all ways by all words,
some 43 MB.

Now it keeps one search. A word has a list of the ways that hold it, and there is no table. The
lines are halved, not tried one by one. After 500 searches it says that it looked no further.
Windows gives it and the programs that it starts 2 GB and no more, and then it ends in words, with
2.

| Case, MEASURED | Memory | Time |
| --- | --- | --- |
| the first form, 450 new ways | 56.8 GB and growing | stopped after three minutes |
| the same input now | 0.26 GB | 33 s; on the last head, on a busy PC, 116 s |
| the test on the whole table, 487 new ways | 0.19 GB | 11 s |
| the test on ten times the table, 4,866 new ways | 0.54 GB | 52 s |

The form that keeps everything is itself a test, held to 1 GB: it ends in words.

## What a lane runs

    python scripts/asked.py taken

It compares the lane's tree with the commit where it left main. It gives the figure before and
after. It names each kept question that was lost, and each whose first name changed: the name it
had, the name it has, and the line that took it. A line is named because the question comes back
when that line alone is taken out. Where no line does it alone, it names the fewest that do it
together. It tries one or two more words, or one less, and says so where that would have kept the
question.

It also asks the 94 questions that other test sets ask, from `scripts/held-questions.txt`, and names
the set that asks a lost one. It reads the text of every test set, and names each question there
that stands on no list. It ends with 1 if a question is lost or stands on no list.

Its advice on wording is mechanical. "Say leave in it too" gives a sentence that nobody would type.
It shows that a narrower line can do, and a person has to write it.

## Why the figure was so tight

MEASURED on main, 252f3be4d: 136 of 164 answers without a doubt are right, .829, and the floor is
.82. Three causes, the first MEASURED, the other two ARGUED from the code:

1. **Many answers were near a tie.** In 70 of the 164 the second name had at least seven tenths of
   the first one's score. Of these 52 were right; of the other 94, 84 were. So every new way had
   many to tip.
2. **The sum rewarded size.** A call with more ways of asking gained on every question, whatever it
   was about.
3. **The order of the words did not count.** "A leg over the eye" and "an eye over the leg" were the
   same.

And one that is no fault of the search: four of main's 28 wrong first names are `cover` where only
`retouch` is kept as right. `cover` came later and does answer them. Whoever keeps the list should
add it. I did not.

## What the search does now

It takes nine signs of each call: how much of the question the call meets, neighbouring words, the
nearest ways, and so on. They are weighed and turned into chances that add up to one. "Sure" means a
chance of one half or more. A block's size is divided out.

The nine weights come from `weights.py`. It asks each way of asking with itself left out. It reads
no kept question.

**What did look at the kept questions.** The least chance for naming a call, `ENOUGH`, is .1.
Left-out ways did not part .1 from .15, 3,322 right with each, and only .1 held the floor of the
build set. The floors were watched all the way, so the choice among variants was not blind to them.
I also added about 450 ways of asking, written from what the calls do. I had read the kept questions
before I wrote them.

The search was frozen three times, see below. After the third, one line of small print changed, and no
answer with it.

## Three freezes

The first freeze was `cd0fa4b34`. Then every test set was run, and two questions were lost that main
answers:

- "mesh of one pixel on and one off", in `test-bench-arms.py`, wants `price`. `stripes` was the only
  name. Both are right: `stripes` counts a fine grid in a finished picture, `price` says whether an
  arm left one. `stripes` came later and has many ways with "pixel" and "mesh". The chances add up
  to one, so it left `price` .01, and a name is shown from .02 on.
- "a beetle as a night sky", in `test-studies.py`, wants the study `star-chart`. The search said
  that it lies outside the bench, and such an answer named no study.

**The check of this lane had not seen either.** It read the kept list and the sets of the
measurement, and these two stood in neither. That was mended first. MEASURED, the mended check on
the first freeze against main: it names both, each with its set, and no other of the questions that
the test sets ask.

What changed in the search between the first and the second, `5c21c4109`: one way of asking for
`price`, and one rule. No constant moved. The rule: an answer that says "outside" names a study all
the same if the study's own card has two of the question's words, and one of these stands in no way
of asking for what is outside.

MEASURED on the 155 kept questions without a call: 143 were told that nothing fits, and 143 were
after it. With the third freeze it is 142. A study was named under none of them, and is now under
one: "write the gps position into the file" gets `stack-of-lines`, wrongly. The rule was chosen with
these sets in sight. Three other rules were tried on them and dropped: they sent more of these
questions to a study, or did not find the star chart.

**Between the second and the third.** Against main, the second lost three questions about what
cannot be taken back: "put this online so anyone can see it" was told that nothing fits, with
`guards` under it; "can I throw away the original shots now or do I still need them" had `guards`
second; "write a nice caption for instagram" did not name it. That page names seven things that nobody
can undo. It is not the only protection: the calls refuse by themselves to write into a capture or over
a file. Two rules of form were added, and no constant moved. The rule for acts is a small gain: of the
reader's 22 unseen acts `guards` came first for 6, on main for 3, and of 8 harmless questions for 2, on
main for 1.

- **A question that names such an act is led to `guards` first, whatever the chances say.** An act
  is a verb and what it is done to: `scripts/bench/acts.py` has the forms, over all seven that
  `guards` names. The other calls stand under it with their own order and chance, and the answer
  says why `guards` comes first.
- **No answer says that nothing fits above the name of `guards`.** Where it would be named there, it
  stands first and the answer is a guess.

The page of `help` had said "Changes: nothing", and since this round a question is written down. It
now says so. MEASURED with `taken` for that sentence alone: no kept question gets another answer.

Missed acts, MEASURED: 0 of the 10 kept questions of `guards`, 0 of three new ones that the second
freeze had lost, 0 of ten that I worded unlike myself. The forms were made with all of these in
sight. **So twelve more acts were written before the third freeze and asked once after it, in
roundabout words: `guards` was first for 1 of 12**, and on main for 1 of 12, there under "nothing
fits". "update the finished picture in place" and "nudge the beetle a little to the left on its
stand" are among the missed. The rule knows words and no meaning. Of eight harmless ones asked with
them, one got `guards` first: "publish date of the newest render", with `renders` under it.

Harmless questions that now get `guards` first, MEASURED on all 572 kept ones: three. "send my
client three versions to choose from on their phone" has `offer` directly under it, with .99.
"upload it to the cloud as a backup" should be told that nothing fits. "can I use this photo in a
book without asking" is not of the rule, and stood so before. Of some 3,200 ways of asking for
something else, 25 name an act; most of them do send, delete or publish something. Of four made
ones, such as "take a crumb off the ground", none is led by the rule. "delete a mend from my list"
gets `guards` first by likeness, and `undo`, the right call, is not named: that is an open miss.

At none of the three freezes had a question of a reviewer been seen.

**One change after the third freeze, `76c3cb6fa`**, allowed as this one line. `test-help.py` with a
program asks of each call that writes how to take that back, and the page of `help` did not say it. It
says now: "To take that back, delete the file". The search reads that line as small print. MEASURED on
5,503 questions, the kept and held-out ones, every way of asking and the acts: the order of the names
differs for 0, the first name for 0. The largest change of a chance is 1e-15, as between two runs of
the unchanged file. No question of a reviewer had been seen then either.

## What the new search loses

MEASURED with the check itself, this branch against main: of 568 kept questions the first name is
right, or it is rightly told that nothing fits, for 501, on main for 476. One of three names is
right for 538, on main for 527. 39 became right by their first name and 14 lost it, which is the 25
between the two. With those that lost their place among three, **19 that main answered are answered
worse**, so the check ends with 1 on this branch. Two of the 19 are the price of the
first rule above. The other 17 stay as they are: I had read them all, and to win them back one by one
would be tuning on them. The most wrong first:

| Question | Right | Main said | Now it says |
| --- | --- | --- | --- |
| hide some faults and see whether I find them | `look` | `cover`, a guess, `look` among three | `blind`, sure; `look` not named |
| does the picture look good on an old television | nothing fits | nothing fits | `stripes`, sure |
| the legs look like wax | `window` | `window`, a guess | `texture`, sure; then `window` |
| the graphics card fell back to the processor | `refused` | `refused`, sure | `queue`, sure; then `refused` |
| sharpest single shot beside the picture | `lost` `sheet` | `lost`, sure | `through`, sure; then `sheet`, `lost` |
| send my client three versions to choose from on their phone | `offer` | `offer`, sure | `guards`, by the rule; then `offer` |
| how big can I print this before it looks soft? | `compose` `develop` | `compose`, a guess | nothing fits |
| make a big version for printing at a2 | `develop` | `compose`, a guess, `develop` among three | nothing fits |
| make the bug rotate when you tilt your phone | `film` | `stack`, a guess, `film` among three | nothing fits |
| walk me through each area that is different | `pieces` `look` | `window`, sure, a right one among three | `window`, a guess; none right among three |
| the hairs have bright outlines round them | `window` `price` | `outline`, sure, a right one among three | `outline`, a guess; none right among three |
| natural history museum opening hours | nothing fits | nothing fits | `marks_of`, a guess |
| can I use this photo in a book without asking | nothing fits | nothing fits | `guards`, a guess |
| stitch the left and the right half into one panorama | nothing fits | nothing fits | `mix`, a guess |
| upload it to the cloud as a backup | nothing fits | nothing fits | `guards`, by the rule |
| how sharp is this against the best shot | `texture` | `texture`, sure | `drawing`, a guess; then `texture` |
| find out why a glint is torn and mend it | `lost` `why` | `lost`, sure | `fold`, a guess; then `lost` |
| show where a picture loses most against its single shots, and why | `lost` | `lost`, sure | `drawing`, a guess; then `lost` |
| mix two folds with a soft mask at many places | `mix` `seam` | `mix`, a guess | `judge`, a guess; `mix` is third |

**A fault of form, not mended.** For the verdict "nothing fits", the chances of all groups of things
that are outside are added up, and the sum is held against the one best call. A question that lies
between several calls loses so. "How big can I print this before it looks soft?" has .37 outside in
all, and .17, .14 and .06 for `drawing`, `compose` and `develop`, which are .37 too. It is told that
nothing fits, with `drawing` alone under it. The other two that are wrongly told so are not of this
kind: outside has .66 and .60 there. It is left for the reviewer.

## The pass lines

**A. Nine of ten planted steals named, and "none lost" on main.** MEASURED by the
reader: 18 of 18 real steals named with their line, and "None lost" for main against itself. VERIFIED
by tests: a planted way that steals is named with its line and its question,
and main against itself says "None lost". Of 15 plants of my own, most stole nothing any more. The
check then says how far a question fell, or that a line is as like it as a kept way, and gives no
loss. *Fooled by:* a steal of a question that is not on the kept list. It is not seen.

**B. At least .86 with main's `asked.txt`.** MEASURED by the reader: 161 of 174, .925, no kept
question removed or reworded. With this branch's words 158 of 170, .929.
*Fooled by:* voicing more doubt, for doubtful answers are not counted. So the surest
164 answers were counted, as many as main gives: 153 right, on main 133. And by the kept
list itself, which I had read.

**C. The reviewer's unseen 40.** MEASURED by the reader: 36 right first, on main 32. A stand-in of my
own before it, MEASURED: 360 ways of asking that I wrote and asked before any was laid in. First name
right: main 261, new search 292.
*Fooled by:* one writer. The 360 are mine and so is the search, so expect less from a stranger's
questions.

**D. Never under .84 when the lanes are laid in again.** MEASURED with `headroom.py 02356f49c
252f3be4d`: each commit of the three lanes that touched the bench, in the words it then had, first
forms among them. The lowest is .919. Taken out and laid in again one lane at a time:
never under .924. The whole-jobs follow-up brought no ways of asking, so for that lane the line asks
nothing.
*Fooled by:* the same kept list, and by lanes that are over. The next lane may write worse ways.

**E. No path, no folder name; nothing outside the store.** The first half held: 0 of the reader's 20
planted questions and 0 of my 28 left a path or a name. **The second half FAILED at the reading.**
`help-found-nothing.txt` was written with the log switched off, without a store and into a repository,
and in a capture folder the question ended in a traceback. This record had called it VERIFIED, because
my tests looked for the other file alone. Now both files ask at one place whether they may be written.
Where they may not, the question is answered and the answer says why it was not written down. The tests
now watch every file that Python opens to write and every folder that it makes, wherever that is.
*Fooled by:* a name that is a plain word. Of 26 harder names that the reader tried, 18 stayed. The page
`gathered` and the README of the bench say so now.

## The two programs that the check starts

The guard in `test-bench-guards.py` lists every program that the bench starts, and `taken.py` is new
there with two. ARGUED, from its text:

- **git**, on the tree that is looked at: merge-base, rev-list, cat-file and archive. They read the
  repository, and the archive comes back through a pipe. It has the environment of whoever calls.
- **this Python**, with the bench of each of the two trees. LOCALAPPDATA, APPDATA, TEMP and TMP name
  one empty folder that goes again, and every BENCH_ variable is taken out. The rest of the environment
  stays. It only calls the help, which writes nothing without a store. A test lets such a tree say what
  it was given. But it is no cage: code of that tree runs with the rights of the user. So
  give it no tree that you would not run yourself.

Both stand under the 2 GB of the check.

## The questions of use

They stand in `asked-questions.txt` in the store of the lane: day, question, how sure, names.
"[...]" stands where something was left out. `python scripts/asked.py gathered STORE ...` prints
them, for a person to read. No program adds one to the kept list. Leaving out too much is the price:
a plain word before "folder" goes too.

Ten plain questions for each new page, written after the freeze, MEASURED: `taken` first for 8 of 10
and among three for 8; `gathered` first for 6 and among three for 7. The five that miss were left as
they are, for the search is frozen: "is my new vocabulary safe to merge", "what must I run before I
give back my work on the help", "who asked what so far", "which wishes went unanswered", "remove my
old queries".

## The first screen

See [first-screen.md](first-screen.md). Nothing is switched on.

## Which checks are seen by a test

`removals.py` takes one check or constant at a time out of a copy and runs the tests. MEASURED: 63
of 70 seen in the first run. Six of the seven were in the questions of use: three rules had no
planted question that needed them alone, two tests were too weak, and one check is a second guard
behind another. They were mended, and are seen now. The seventh is a short cut in `taken`: without
it the halving finds the same line, only later. No test can see it, so it was taken off the list,
which then held 69. On the third freeze it holds 82, with the later rules, and 82 are seen.

The reader took out seven checks that stand on no list of mine, and the tests saw one. So 82 of 82 says
something of that list and little of the tests. Two of the six have a test now, both on what the other
tree is given. Four are left for a later round: a file that is a link elsewhere, a line of which
nothing is left, what was nearly taken, and that main has gone on.

## After the reading

The reader's verdict was "not yet", with five things owed. They are mended in one commit after
`0078cde12`, and the places above say what they were. **Nothing in the search changed.** The page of
`help` has two sentences in another order. The page of `gathered` has a new row that the search does not
read, for it is held apart from the small print. MEASURED on 5,549 questions, the reader's unseen ones
among them, the search before and after: the same words of every card, and 0 other verdicts, 0 other
orders and 0 other first names.

And one that was no condition: where the other tree is the one that needs more than 2 GB, the check said
that its bench "does not start" and showed a traceback. It says now what it is.

## The check's first use on another lane's words

The stack recipe came to main with 38 ways of asking and 37 phrases for its three calls. MEASURED on
the merged tree, `python scripts/asked.py taken --against dfe9f5eae`, which leaves these words alone as
what is new: the figure stays at .929, and three kept questions of 568 are lost.

| Question | Right | Was | Is | Taken by |
| --- | --- | --- | --- | --- |
| put a merge next to the shots | `sheet` | `sheet` | `keep_recipe` | asked.txt:2456, "write down how this picture came about, next to the shots" |
| which of the photos did I like best last year | nothing fits | nothing fits | `renders` | asked.txt:2475, "reproduce last year's picture ...", with asked.txt:2452 and a phrase of the page, both "in ten years" |
| what bugs do i have here? | `stacks` | `stacks`, .45 | nothing fits | no line: 61 of them together, and it was a tie, .44 now |

"write down what I did to this picture so I can repeat it later" has `keep_recipe` first now and not
`put`; neither is on the list for it. And "delete the shots to free the disk" had `guards` at .31 and
has it at .01, by three lines for `clear_home`, "free the disk" among them. It still gets
`guards` first, by the rule for acts alone.

Main's own search loses one of 476 by the same words. No line was mended here: they are that lane's, and
the search stays as it was read. A few words less in the lines above would do.

Against main as it is now, a981e7a88: .829 to .929, right first or rightly told 475 to 498, one of three
526 to 536. 20 are answered worse, the 19 above and the first of these three.

## Every test set

MEASURED on `76c3cb6fa` without a program: asked 27, shelf 66, studies 55, bench 27, arms 78, env 18,
guards 64, help 97 (65 skipped), all well. MEASURED on the third freeze without a program, all well:
finish 15, gaps 75, given 6, judge 61, lost 19, measure 27, near 31, outline 28, stripes 22, compose
67, masters 99, p1 69, remake 40, whole 86, m1 43, history 76, and replay 18 and rule 9, which skip all.

With a program of main, one set at a time. MEASURED on `76c3cb6fa`: help, 97 of 97, none skipped,
2.9 GB. MEASURED on the third freeze: p1 69, arms 78, compose 67, finish 15, gaps 75, judge 61,
replay 18, rule 9, history 76 and m1 43, all well.

MEASURED after the reading, without a program: asked 31, help 97 (65 skipped), guards 64, env 18, bench
27, all well.

MEASURED on the tree with main a981e7a88 in it, `0c7e2074e`, without a program: guards 64, asked 31, help
97 (65 skipped), all well. With the program of f09ec43b3: help 97 of 97, none skipped, 2.8 GB.

**`test-history-file.py` fails now and then, and does so on main too.** It needs a history program.
With one, `test_both_at_once` failed in 1 of 5 runs here and in 1 of 18 on main's tree. The answer
that it did not expect, MEASURED on main's tree: "another program has held this photograph's history
for 20 seconds. Nothing was written; try again". The cause is ARGUED from the code: the program asks
for the lock every 5 ms and gives up after 20 s, while the Python writers of the test wait in the
system's own queue and take it again at once. On a quiet PC the test takes 1 to 3 s, on a busy one up
to 36 s. It is the history's code and test, and it was left as it is.
