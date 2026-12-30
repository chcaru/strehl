# Part 1: the dark place at 4898, 3593 and the least of all planes. Pass lines

Written before any px was counted by this lane, and changed before any count by the words of somebody
who did not write them (`reviews/k1-lines-read.md`, on the branch `impl/qf-review-colourplanes`). A
line that is missed stays missed.

**The question.** Lead (A) found the merge darker than each of the 131 planes at (ii), 4898, 3593, and
at a place by lot where drawing is lost. The records say that the last step of the merge holds each px
between the least and the greatest of all planes ([prior-work.md](prior-work.md)). So: did that step
write those px, and what makes the least as dark as it is?

**The finding stands, whatever comes out.** The patch has less light than any shot. That is what an eye
sees, and no line here makes it an artefact of blurring. Nor does the clamp make it dark: it lifts.
What makes it dark is the sum that falls under every plane. Why the sum falls is part 2.

**Known beforehand, and against my expectation:** with the model as it stands the blurred least would
lie at 13 to 14 DN in green at (ii), and the merge has 16.5. Lines 1 and 2 can both be met only if the
placing leaves .1 to .4 of the variance. The share, and the blurred least that follows from it, are
told and committed before a fold is opened.

| Middle, green, DN | (ii) | lost |
| --- | --- | --- |
| The sharp pair | 19.7 | 16.7 |
| Least of the blurred planes | 19.0 | 16.1 |
| The merge | 16.5 | 13.5 |
| Blurred least, if the placing leaves all of the variance (DERIVED) | 13.3 | 10.7 |
| The same, if it leaves .7 (DERIVED) | 14.2 | 11.6 |

So one of three is true: the placing leaves only a fifth of the variance; or the merge stands above the
least, and line 1 is missed; or the model is not that of these planes. Lines 1, 2 and 2b cannot all be
met on these numbers.

## What is read

- The kept window of the black jewel beetle, 131 planes, the part of 2,080 px from 3328, 2816. The two
  folds of `qf-strayplanes`: arm 1 with the haze rule, arm 2 with the second read as well. Before the
  glint layer and the restoration.
- **One small fold more:** arm 1 without its last clamp. Held between the least and the greatest it
  must be arm 1, to .001 DN, or it is not used.
- **Three places**, all from the lead: **(ii)** 4898, 3593; **lost** 3639, 4559; **kept** 3670, 4760.
  *The middle* is 8 px round, as the lead read it. The two by lot were drawn by another lane, and by no
  measure of light. Which of its ten the lead showed was chosen afterwards, so all ten are told.
- **The noise model**, by colour, from the window's own `about['noise']`: 1.780 + .404 times the light,
  DN squared, for one sample. For green it is halved, as the mean of two samples. That is DERIVED and
  not safe: if green's share comes out near twice red's, the half is wrong. `w.variance[k]` of the
  bench hands out the variance that the merge reckons with, for the green luma only. Both are printed.
- **The share** is what the placing leaves of the model. Each plane has its own, from its differences
  with the two beside it, in the disc of 25 px, what is broader than 3 px taken away.
- **The sharp pair**: the plane that the bench's `sharpest` names most in the middle, and the next. The
  window's planes must be numbered 0 to 130, since the number is used as an index.

The program is [floor.py](floor.py). `made`, `read`, `sharp`, `share`, then a commit of what `share`
says, then `fold` and `count`.

## Line 1. The lower clamp wrote the px

**Bar:** at (ii) and at *lost*, in each colour, the lower clamp wrote 80 in 100 or more of the values
of the middle in arm 1 (the bench's `written`, against the fold without the clamp), and there the value
is the least of all planes to .001 DN. In arm 2, where the writer cannot be asked, the second half
alone. In both the merge's blurred light lies within .5 DN of the blurred least.

**Told:** how far under all planes the sum lay, at 10, 50 and 90 in 100, and which planes hold the
least. Where planes share a least, each counts for its part. If in a colour one plane holds over a
quarter of them, or ten in a row over half, the word is "a dark plane" and not "the least of many".

**Must fail:** the sharp plane itself, which must stand at the least at under 20 in 100.

**The fair control is all ten places by lot, said beforehand:** where the merge lacks 2 DN or more of
green against the pair, 80 in 100 or more stand at the least; where it lacks under 1, under 50. Told
place by place; one that breaks it is named in the first sentence of the result. The place *kept*
cannot help but fail line 1, by the lead's own table, so by itself it tests the program and no more.

Told without a bar: the merge held against the least of the px beside. In whole DN neighbours can share
a least.

Three in four px of drawing at the least are not lost (`qf-lostdrawing`). So this line says who wrote
the value. It does not say that this is why the drawing is lost.

## Line 2. The spread explains how low the least lies

For each place and colour: *found* is the least of the blurred planes less the blurred least.
*Foretold* is the same from 40 draws, each plane with its own broad light and its own measured spread,
rounded to whole DN.

**Bar:** foretold over found lies between .75 and 1.33 in 5 of the 6 values at (ii) and *lost*, and in
7 of 9 with *kept*.

**Must miss:** a quarter and four times the variance. A place where one of them meets the bar is
"cannot tell".

It says that the spread between planes explains the least **to within a quarter**. It does not say that
the spread is noise, for the share is measured on the same planes and the model cancels. Drawing that
only the sharp planes have makes the least darker and is not foretold, so it leans to "too little".

## Line 2b. The spread is the camera's noise

**Bar:** the share, the middle over the planes, lies between .4 and 1.1 in each colour at all three
places, and the three colours agree within 1.25. Under it, the model or the way these planes are made
is not understood, and no sentence speaks of noise. Over it, something else than noise differs from
plane to plane. (ARGUED: a linear placing by any part of a px leaves about .44 at the mean, and sharper
ones leave more.)

## Line 3. No px lies outside

**Bar:** in both arms, over the whole part, no value lies under the least or over the greatest of all
planes by over .001 DN.

Told, and true by arithmetic: at the three places the blurred least lies at or under the least of the
blurred planes at every px. Blurring makes no plane darker. Taking the least of 131 at each px does.

**Must be found:** a plain mean of made planes with 591 values laid 3 DN under the least. The count
must say 591 and 3.00. **Must stay silent:** that mean itself, and the least itself.

## The made stacks, before any real px

131 flat planes of the light of (ii), with .7 of the model's variance, **in whole DN**. A plain mean of
them must lie inside, with at most 2 in 100 at the least. Filled with the least, all is at the least.
The share put in must be read as .7 to within .05. Foretold over found must lie between .9 and 1.1,
about .5 with a quarter of the variance and about 2 with four times. A made sum that lies under all
planes on 591 values must be told as written by the lower clamp on just those.

**Unequal shares:** half the planes at .4 and half at 1, by lot. Foretold over found between .9 and
1.1, and the two kinds told apart: the middle share of each within .1 of what was put in. **One plane 5
DN darker than all** must be told as "a dark plane", and the even stacks must not.

If one of these goes wrong nothing real is counted.

## What I will say

| Line 1 | Line 2 | What is said |
| --- | --- | --- |
| met | met | "The finding stands and has a name: the merge is darker there than any shot, since the sum of its sizes falls under every plane and the last step stops it at the least of all planes. That least lies some DN under every plane's broad light, and the spread between planes explains this to within a quarter." With 2b met: "that spread is the camera's noise." Why the sum falls is not shown here |
| met | missed, under | The same first sentence. "The least lies lower than the spread explains. Drawing of the sharp planes is one possible reason; it is not shown." |
| met | missed, over | The same first sentence. "The spread foretells a lower least than there is, so the spread was measured wrongly." No sentence on noise |
| in part, 30 to 80 | any | "The clamp wrote so many in 100. The rest was written by the weights, and is dark as well." It does not close; the light of the two groups is told apart |
| missed, under 30 | any | "It is not the clamp." It does not close, and part 2 starts from the sum |

If line 1 is met and line 2 missed, who wrote the values is settled, and the missing DN are measured
all the same: the pair less the blurred least. Only the reason for their size is open.

If line 3 is missed, the records are wrong about the last step, and I stop.

**In the first sentence of any result:** these are two places on one animal, and *lost* was picked from
ten afterwards. How often it happens is not told.

**Told with no bar:** the same figures at the other five places of the lead.

## Changed after `share` and before the fold

- **The sharp pair** is the lead's own (`rim-depth.npy`), not the one that `sharpest` names. At (ii)
  `sharpest` names plane 12, where the green light is 1,602 DN: the blurred disc of a glint. The lead's
  pair has 19.7 there, and that is the light which this page's table and words are about. Lines 2 and 2b
  do not use the pair, but for one figure that is told. The bench's plane is told beside it.
- What `share` said is in [told/1-share.txt](told/1-share.txt), committed before the fold. Line 2 is
  missed: 3 of 6 and 5 of 9. Line 2b is met. A plane's own share came out as 0 where the planes beside it
  differ in more than noise, which no made stack had. So `middle` was added, which gives such planes the
  middle share. It is after the fact and stands for no line.
