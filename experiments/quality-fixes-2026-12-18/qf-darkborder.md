# qf-darkborder: a border without light is not motion

> **Status, 2026-12-26: built, for review.** Branch `impl/qf-darkborder`. It changes no picture, only
> words and the advice to take a plane again. It takes the place of fault 3 of
> [qf-smallbugs.md](qf-smallbugs.md).

## The question, answered before the code

A group of four shots is read at places moved by one or two photosites. At the picture's edge the moved
shots read the border of the file. Where that border holds no light, they read nothing, and the witness
that compares the shots says "motion" if enough of its tiles are at the edge. The first mend refused
every such group. That was too much: a refused group is rebuilt, and then the picture changes.

What is wrong in such a group is one or two lines at the edge. The rest of it is as good as any other.
So:

| Case | The true word | The true action | Main says | From now on |
| --- | --- | --- | --- | --- |
| A large picture with one black side, group passes | nothing is wrong but the last line | pass, as before | passes | as before |
| A short exposure, under 1000 measured tiles | the same | pass, as before | passes | as before |
| A small picture with a black bottom, group passes | the same | pass, as before | passes | as before |
| Any of these three, group refused | the border holds no light | rebuild, no retake | "motion", retake | the true word, rebuilt as before |
| A side dark over a part of its length, refused | the same | rebuild, no retake | "motion", retake | the same |
| A real move behind a black border | motion | rebuild, and a retake | "motion", retake | as before |

Whether a group with a black side passes on main depends on the scene. The witness counts only tiles
with detail, and asks what one in a hundred of them says. With detail everywhere the edge is under one
in a hundred (the review's group). With the detail in the middle and dark ground round it the edge is
more, and main refuses (measured below).

The rule: **who passes and who is refused does not change. Only a group that main refuses already may
get another word**, and only where the shots agree once the edge is left out.

## How it is told apart

When the witness refuses a group, and a line that its shots read past the edge holds no light, the same
witness runs once more on the picture without its outermost two (or four) photosites. If it then finds
nothing, the border was the fault. If it still finds something, the shots moved.

A line without light is 64 samples in a row, **all of one value** at or under the black level. The first
form asked only for the level. The review showed why that is not enough: a dark ground may lie a little
under the nominal black of 512. In noise drawn as the A7CR's (1.334 DN), a ground 1 DN under black was
called "without light" in 40 of 40 groups, and one 0.75 DN under in 10 of 40. A group at the very limit
could then get the false word and lose its retake. It was still rebuilt. A padded or a written border
repeats one value, and in the same draws the longest run of one value was 13. The review advised this
cure. **Nobody but its author has read the cure as built.**

- A group that passes is not looked at. Nor is one whose border has light. Neither can change, nor cost
  more.
- The words are "shifted photosites leave the sensor buffer: its border holds no light". The desktop and
  the stack's line file them under the kind that they know already.
- A refused group is rebuilt by the same road under either word (READ: the assembly takes both kinds
  alike).
- A record in a group journal of an older build has no second measurement, and keeps its old word. The
  version of the check stays, for no number of it changes.

## Not mended

A group that passes with a dark side still gives its last line a value that is too dark. In the made
stack with one black side none of it is seen: the merge crops the edge that not every plane covers, and
the last lines of the picture differ from those of the stack with light by 0.1 %, as everywhere
(MEASURED). To fill that line from the first shot would change pictures, and is not done.

## What was run

All author-run and MEASURED, on made groups and stacks. No file of a real camera was read.

**Pictures.** Ten made stacks of 16 planes, with the desktop's settings, on the card and on the
processor, against main's program: in 20 of 20 renders the linear master has the same bytes and the
picture the same pixels. The three kinds of stack that the first mend changed are among them.

**Words.** The group check of the same stacks and of groups in the A7CR's shape: a buffer of 9600 x
6376, the picture of 9504 x 6336 at (32, 20), four shots at 1/15 s and four at 1/125 s with an eighth of
the light. Card and processor agree everywhere. Offsets, shifts and local measures are main's in every
group.

| Made groups | Main | This branch |
| --- | --- | --- |
| A7CR's shape, light to the edge as the camera has it, long and short | pass | pass |
| the same, right side black | motion | border |
| the same, right side black over 60 % | motion | border |
| the same, all sides black | motion | border |
| the same, a patch of shot 3 moved | motion | motion |
| the same, moved, and all sides black | motion | motion |
| small, bottom black | 8 pass, 8 "pairs misregistered" | 8 pass, 8 border |
| small, right side black over 60 %, or all sides | 16 refused by the witness | 16 border |
| small, moved, all sides black | 16 refused by the witness | 15 the same, 1 border |
| small, slipped by a photosite | slip | slip |

The one plane in the last row but one is the plane in which the moved patch cannot be seen: without the
border main passes it.

**The A7CR.** With light to the buffer's edge every number and word is main's. The first form of this
record said that the second look never runs on that camera. That was too strong, see above. Where a real
ground of it lies against the black level is UNVERIFIED: no real file was opened.

**The advice to retake** was not run through a capture. The test `a_dark_border_is_not_called_motion`
holds it: none for a border, one for a move behind a border, and the journal keeps the second look. Its
first form failed on the code before. `strehl follow` and the desktop ask the same function (READ).

**The cure of the line's rule.** The test `noise_a_little_under_black_is_no_dead_border` draws a ground
1 DN under black with the A7CR's read noise: the witness's words and the retake stay. With one value
everywhere in the same border the new word comes. With the first form of the rule it failed.

**Suites, first form.** `strehl-cli`, library: 849 passed, and the 13 failures that main then had.
`test-bench-m1.py` with this program: 42 passed, one ran by half for want of the history's program.

**On the memory cuts** (`a5a801b25` merged in, the cure included). The comparison is with a program
built from `a5a801b25` itself.

- Ten made stacks, card and processor: 20 of 20 have the same linear master and the same pixels. No
  render took more than 1.8 GB.
- `strehl-cli`, library: 866 passed, 0 failed, 39 ignored. `strehl-core`: 1017 passed, 0 failed.
  `strehl-gpu`: 11 passed without the card and 20 with it. The tests of a lost card, of faults and of
  time were left out.
- Group reports of 16 made sets, on the card and on the processor: no offset, shift or local measure
  differs. `test-bench-m1.py` with this program: 43 ran, one skipped, the rest passed.
- The words on these stacks are those of the table. With `--resampler lanczos3` the refusal comes, and
  no crash.

**On main with the mended wait on the card** (`9429f3160` merged in), against a program built from that
commit: 20 of 20 made stacks the same again. `strehl-cli` 866 passed, `strehl-core` 1017, `strehl-gpu`
12 without the card and 20 with it, 0 failed. The group reports and `test-bench-m1.py` were not run again.
