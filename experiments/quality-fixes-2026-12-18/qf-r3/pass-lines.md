# The lines of the lane qf-r3, written before anything is counted

2026-12-30. One finished picture, the green scarab, `green-scarab-a2-no-grid-mended-r2.tif`, sha256
dd0e1de181bd. For this photograph only. x, y are px of that file. Nothing here has been run. The
author has seen the finished file at the six places of the sheets, and the sheets themselves.

A reader who is not the author read this page at a8b923dc6, before the first count. His paper is
`reviews/lines-read.md` on the branch `impl/qf-lines-E-read`, at b21ce8390 and, for 2.2 and 2.3, at
dfebb7a8d. **His changes are in the page as it stands now**, still before any count; what stood
before is in the history of this file. From here no bar moves. A line that nothing can meet goes to
the coordinator and is not mended by the author.

What was known when the bars were set again: the reader had looked at the shots and the file at the
six places, and at made hands. No state of the merge had been read by anybody in this lane.

## Words that are used below

- **The states.** The light of one square at each step, each laid through the finish's own last row,
  the *look*: the two sharp *shots*; the *bare* merge of the kept window; the *restored* merge, with
  the glint layer and the restoration; the *file* itself. `steps.py` of the closed lane `qf-n7`
  gives them, and is used as it stands, read only.
- **Two things that follow from this.** The look is in every state, so it can never be named as the
  step. Line 1.4 asks it by itself. And where no hand's work lies near (grid, fill, mend, disc),
  *restored* and *file* are the same picture. So the open question at most places is: the bare
  merge, or the glint layer with the restoration.
- **The bare merge is a mix.** It is a merge with the second read, and at glints a merge by the
  one-exposure rule, laid over it by a mask. The share of the second is told at every place.
- **Steps** are steps of 255 AFTER the look, unless the line says "before the look".
- **A speck** is a small light that is in BOTH shots at one place. Its height is the most, after a
  blur of .7 px, within 1.5 px of its middle, less the median of the ring 4 to 7 px off, in the
  colour where it stands highest. It must stand at 30 steps or more in both shots, at places not
  over 1.5 px apart, be at most 7 px wide at half its height, and stand at 10 or more in a second
  colour as well. The last asks that it is no single struck or hot site.
- **Grain** is what one shot has alone. The two planes next to the pair, one on each side, take no
  part in the finding. The nearer of the two at least must hold the speck at half its height or
  more. Without that it is "not sure" and leaves the lot.
- **Lost** by number: under half of the lower of the two shots' heights. **Held**: four fifths or
  more.

What can still pass for a speck: a fault of the sensor that lies on several px and is in all four
planes. That is told as a limit.

## Question 1. At which step are the specks lost?

**1.0 The states are the right ones.** At every square that goes on a card the last state is the
finished file px for px: 0 px off.
*Must fail*: the same square with its light moved by 1 px; and one square with a mend, the mend left
out.
*Met*: go on. *Missed at a square*: that square is not used, and it is told. Missed at place 4 or 6:
stop, and tell the coordinator.

Told for each card: how many px of the box differ between *restored* and *file*, and by how much. If
a hand names the *file* as the step, the kept states between the two (no grid, filled, mends, discs)
are walked by number afterwards. That number names the piece of work and not the step.

**1.0b The two folds agree.** *Bare* is a fold of the window, and *restored* is cut from the whole
render. The kept bare merge of each window is put once through the glint layer and the restoration by
the older lane's own call. In the box of every card this must be *restored* to within 1 step after
the look at every px.
*Must fail*: the same without the layer, at a glint.
*Missed at a card*: it can say "after the bare merge is not known", and no step.

**1.1 The finder finds specks and not grain.** Over all of windows one and two that the bare merge
reaches, off the black ground, 24 px or more from any hand's work:

| Input | Bar |
| --- | --- |
| Two neighbouring planes 30 off the pair, on the side where the skin is softer, at each square that goes on a card | at most 1 speck for 10 of the true count |
| The second shot moved by 9 px to each of the four sides, the mean of the four | told, no bar: it measures how densely the true drawing lies |
| Made grain, two draws on one calm light, by the camera's own noise figure for a shot | at most 1 for 20, for the same area |
| 60 specks of 30 to 60 steps laid into both shots at places by lot (seed 501) | 48 or more found |
| 20 laid into one shot alone (seed 502) | none found |

*Missed*: no speck is named by number and there is no lot. Then only places 4 and 6 are asked, by
eye, and the answer is told as two places.

> *After the first run, in the reader's words (2e55651cb), before a card was cut.* He had opened the
> logs, so this ruling is not blind, and he says so.
>
> **1.1 is missed**: 36 of the 56 specks that were truly laid were found (four of the 60 could not
> be laid), and the bar was 48 of 60. By this page there would be no lot. The reader of the lines
> opened it after the miss, before a card was cut: what failed is how many it finds, and a lot needs
> only that what it finds is true. The control 30 planes off must still be met; if it is missed, the
> lot falls after all.
>
> What the twelve may say begins with these words: "Of the lost specks that stand free of other
> drawing, which this finder finds, and it missed more than one in three of the planted ones, ...".
> Never how many specks the picture loses.
>
> **Four more cards**, by lot (seed 516): lights that the finder refuses for their width alone, 30
> steps or more in both shots, of which the file keeps under a quarter. If there are fewer than
> four, all of them. They are counted apart: how many were settled, and at which step. They enter no
> bar. If two or more of them settle on another step than the twelve, the sentence on the twelve is
> said "of free specks alone".

**1.2 The count by number: told, and it decides nothing.** Of all specks, how many are held and how
many lost in *bare*, in *restored* and in the *file*; within 20 px of a glint and farther off; by
the share of the one-exposure merge. Of those lost in the file, how many keep under a quarter and how
many between a quarter and a half.
*Must fail*: the mean of the two planes beside the pair, given as a state: at most 1 in 50 lost. The
mean of the two shots blurred by 2 px: 8 in 10 lost or more. If either misses, the count is not told
at all.
*Why it decides nothing*: the closed lane named a step by number at 32 of 46 places where nothing
was.

> *After the first run, in the reader's words.* **1.2 is missed and not told.** Shots blurred by 2 px
> lost .70 of the specks and not .8. The counts stand in the lane's log. They are no evidence, and
> no sentence of this record leans on them. One thing may be told, for it is a fact of the lot and
> not of the picture: the lot was drawn from 84 specks.

**1.3 By eye.** Two fresh readers, one deck for questions 1, 2 and 4, below. The specks on it:

- *Places 4 and 6*: the speck at 2211,3076 (35 and 37 steps in the shots, 4 in the file) and the one
  at 4405,4192 (63 and 60, and 8), found by the reader (MEASURED by his own finder). One floor of 30
  holds everywhere. So "the shots have grain there and no specks" is out for both.
- *Twelve by lot* (seed 503) from the specks of which the file keeps under a quarter, middles 120 px
  or more apart.

What is said of the twelve. Counted are the places at which both hands name one and the same step:
the *settled* ones. "Begun by the one, ended by the other" counts for neither.

| Settled places | A step was "mostly" where they were lost if it has |
| --- | --- |
| under 7 | the word is "not known" |
| 7 or 8 | 7 |
| 9 | 8 |
| 10 or 11 | 9 |
| 12 | 10 |

For a step named beforehand the chance of so many, if only half went there, is under 4 in 100. For
either of two steps it is twice that. The unsettled places are told beside it, with both hands'
words. Anything else is "mixed", and no step is named for the kind.

Places 4 and 6 are told each by itself. The twelve are "of the specks that the file has lost, in two
windows". They say at which step the lost ones went, and never how many specks this picture loses.
1.2 tells that.

**1.4 What the look itself hides.** The last row blurs by 1.1 px where light is near its noise. All
specks of 1.1 are read once more in the shots and in *restored*, with that blur off and all else as
it is. Told: the share that stands a quarter higher or more without it.
*Must fail*: at specks whose surroundings are brighter than the blur reaches, the change is under 1
step.
*What it may say*: "the look weakens specks on dark skin, in the shots and in the picture alike".
Never "the look lost them", for the shots on the sheets went through it as well.

> *After the first run.* The first form of this failing input was missed: a speck moved by 12.7
> steps. It read the light at the speck and not round it. The form since then asks that no px within
> 12 of the speck is reached by the blur. In it one speck of the second shot still moved by 12.5,
> for the program read that shot at the first one's place; that was put right and run again. The
> reader accepts the stricter form. That it came after a miss is told with the result.

## Question 2. Where do the olive marks come in?

**2.1 By eye, on the same deck.** Places 1, 2 and 3, and beside them the four of the closed lane's
19 that both its hands called olive or a block: 3879,5102; 3924,5024; 2653,1850; 4463,4194, as long
as the bare merge reaches them. All four were faint, so "not settled" is the likeliest word there,
and it is no failure. 2630,1715 is no olive mark and is not asked. The names on the cards are the
words of those first hands.

**A mark's height** is the closed lane's, after the look, by the strongest colour: the finished light
less the near pair, a blur of 6 px taken off, a blur of 1 px, the most in the box grown by 3 px. By
it the closed lane's five things stand at 42.1, 49.0, 35.6, 44.2 and 41.3. A speck's height is
another measure. The two are never set side by side.

A step *brings a mark in* if it is not in either shot, not in any state before, and there in that
state and in all after it. For each place by itself: both hands name the same step, or "not
settled".

**2.2 Does the split speak for the picture?** `by_size` knows the haze switch alone (VERIFIED in
`scripts/bench/replay.py`, `_haze_of`). So windows one and two are folded with it, two folds each,
four in all. Before anything is split, each mark that 2.1 gives to the bare merge is asked in the
haze merge and in the kept bare merge, both through the look. The mark's height is the one named for
the marks. The share of the one-exposure merge in the box is told from the kept mask.

| In the mark's box | What is said |
| --- | --- |
| **Same**: no px is off by over 1 step, and the mark's height by no more than a tenth | 2.3 is run, and speaks for the picture |
| **Without it**: the haze merge has under half of the mark's height | "The second read brings it in" if the one-exposure share is 0 in the box grown by 24 px; else "the second read or the one-exposure rule brings it in". 2.3 is not run |
| **Other**: anything between | 2.3 may be run and is told as "of the haze merge, not of the picture". From which planes: not known |

*Must hold*: at the six calm places of 2.3, the first row's bound at five or more. *Must fail it*:
six glints by lot (seed 515) where the one-exposure share is a half or more, at five or more.
*Missed*: 2.3 is not run, and no row of the table is used.

**The count comes first.** How many marks fall in each row is told to the coordinator before the
first split. A sentence about "the olive marks" as a kind needs three marks or more in one row, and
that row must hold more than half of all that 2.1 gave to the bare merge. With fewer, each place is
told by itself. The marks that fall out are named, with their heights.

*The lost specks* go through the same table, with "without it" turned round: the haze merge HOLDS
the speck (four fifths or more of its height in the lower shot) and the kept bare merge has lost it.
Then it is the second read or the one-exposure rule that loses it. "No other switch was asked" is
said with every result. Which of the two rules did it, where both had a part, stays not known.

**2.3 Which size and which planes make it.** Only at marks that 2.1 gives to the bare merge. "The
fold" is the haze merge here: in the exchange, in the clamp and at the calm places. In row *Same*
the exchange starts from it too, and not from the kept merge.
`by_size` takes the fold apart into its sizes, 2 px and up. Each time ONE size of the fold is
exchanged for the same size of the sharp pair, all others stay, the last clamp is laid on again, and
the sum goes through the look. This is a test of cause for the SIZE and none for the planes: the
pair's own light has no mark, so at the right size it always takes the mark away.

- *A size carries the mark* if its exchange takes the mark's height under half, and no other size's
  exchange alone does. Two sizes that do it only together are told as two.
- *The planes*: for that size, over the mark's px alone, every plane that gives a tenth or more.
  *Far* is over 8 planes from the pair.
- *Does the plane hold the mark?* Yes, if its own light at that size has the mark's form there
  (likeness .7 or more) at half the height or more. If far planes give most of that size and none
  holds the mark, the word is: "it is in no plane; it is where the merge goes from one plane to
  another".
- *The last clamp*: the share of the mark's px that it wrote.

*Must fail*, at six calm places by lot (seed 504) with a box of the same size: the exchange of any
size moves the light by under a third of the mark's height at five of the six or more. If not, no
size is named. And with the planes' numbers dealt by lot (seed 505) the share of far planes is told
beside the true one; if it is no lower, "far planes" is not said.
*The same is asked, with no word, of the lost specks that both hands give to the bare merge*: how
much of the speck's size the pair holds in weight, and how far the merge chose there and did not
average. That is the evidence for question 5.

## Question 3. Straight and hard sides from hand's work

**3.1 The ruler.** A side is followed row by row across its direction. In each row: where the light
has fallen half way, and how high the step is.

- **Straight**: 10 rows or more, one after the other, in which the place of the half fall stays
  within .4 px of one straight line of any slant, in green, after a blur over 3 rows.
- *Height*: the middle of the rows' highest step between two neighbours. **Hard** is 12 steps or
  more.

| Input | Must come out as |
| --- | --- |
| The slab at 2317,2384, the mend left out | straight. *Known when the rule was set: 14 rows* |
| The slab in the file | straight, 11 rows, and higher than without the mend by a tenth and 2 steps. *Known: 22.0 to 26.0* |
| The slab in the two shots | not straight, both. *Known: 8 and 9 rows* |
| 16 made sides (seed 506): straight or ragged, hard or soft, four of each, half of them slanting by 10 to 30 degrees, on the picture's own skin and with its own grain | 14 of 16 right in both words |
| 40 sides of true drawing in the shots, by lot (seed 507) | at most 4 straight |

The rule was set with the slab known, and by a narrow margin, 11 rows against 9. So the slab proves
nothing any more. The made sides and the true ones decide.
*Missed*: the ruler is closed and names nothing. `new_edges` alone is told, with its own limits.

> *After the first run.* **3.1 is missed, and the ruler is closed**: 7 of 16 made sides right, 11 of
> 40 true sides straight. The rule that failed was the reader's, and the program round it the
> author's. In the reader's words, before 3.2 was run:
>
> **Question 3, before it is run.** *Straight sides that are soft, and sides that a work made
> harder: not known by these means.* No ruler of this lane tells them. *New hard edges*, 8 sides or
> more and 10 steps or more: `new_edges` is asked of every work, if both failing inputs behave (8 of
> 10 laid rims named; at most 2 of 30 moved rims). It may say "these works laid a hard edge that
> neither the state before nor the shots have", with the list. It may never say that no side was
> laid by hand. If a failing input misses, the whole of question 3 is "not known by these means".
>
> The words "laid by hand" for a straight side and "no straight side was laid by hand" are struck
> from 3.2 below, and all that 3.2 says of the ruler falls away.

**3.2 The list.** Every mend, every fill, every disc and every piece of the grid's work in the file,
each with the state before it as the old picture. First `new_edges`, with the shots where a window
has them. Then the ruler, along the rim of the work and 6 px to each side of it. A place is named if

- the file has a straight side, by 3.1, that neither the state before nor either shot has within
  2 px: **"laid by hand"**; or
- it had the side before, and the work made it higher by a tenth and by 2 steps or more, and above
  both shots: **"made harder by hand"**.

*Harder by hand, but no harder than the shots*: counted apart, and no fault. The slab is one of
these, for the shots' own side is harder still. Where no window holds shots the word is "by its form
alone", and those are counted apart as well.
*Must fail*: the rims of thirty works by lot (seed 517), each moved to a place without any hand's
work, old picture *bare*, new picture *restored*. There the light does change, and no hand laid a
rim. At most 2 of 30 named. That share is told beside the list, for it says how many of the named
ones are chance. And ten straight hard rims laid round ten mends by lot (seed 508): 8 or more named.
*What it may say*: the list with crops, and how many of how many. "No straight side was laid by
hand" may be said only of works with shots, and only if both failing inputs behave. No reader has
judged the list, and that is said with it.

> *After the run.* **Question 3 is "not known by these means", all of it.** `new_edges` named each of
> the first 10 rims that were moved to places where no hand had worked; the bar was 2 of 30. The run
> was stopped there by the author, for twenty more could not mend it. So its count is incomplete, and
> the ten laid rims were never asked. The list of works stands (10 fills, 26 pieces of the grid's
> work, 198 mends, 7 discs), and none of them was asked. The likely reason (ARGUED): the restoration
> sharpens the drawing of glints, and the call names that as it would name a rim.

## Question 4. The unchecked things on the sheets

They are two. The rectangles on sheets 3 and 4 have one address: the squares overlap, and the corner
lies at some 2139,3067 on both. SEEN by the author in the file. The purple patch lies in the file as
well, at some 4008 to 4036 by 4629 to 4648.

**4.1 Which step.** Each has a card on the deck, "a violet patch" and "a straight side", and the
step comes from both hands as in 2.1. By number, beside it: for the patch, the middle of
(red + blue) / 2 less green over its px, in each state and each shot; for the rectangle, the ruler
of 3.1 on its top and its left side in each state.
*Must fail*: the same figure for violet at 20 calm places by lot (seed 509), on skin as dark as the
patch, for violet is strong where there is little light. If the patch does not stand over all
twenty, the number says nothing.
These two have no made twin on the deck. So the word from the hands is "SEEN by two hands", never
"the bars were met", and the number is needed beside it. Hands and number agree: the step is named.
They differ: "not settled", and both are told.

> *After the first run, in the reader's words.* With the ruler closed, hands alone are enough for the
> straight side: "SEEN by two hands to come in at ...", with no made twin and no number beside it.
> If the hands differ it is "not settled", and nothing else is tried.

**4.2 Against the masks.** How far the rectangle's two sides lie from the nearest rim of a mend, a
fill, a disc or a piece of the grid's work, in px. Within 2 px along 8 px or more: "it follows that
work's rim". Otherwise, if it is in the bare merge: "no hand's work made it". Whether the sides lie
on the merge's own grid of 8 px is told with the chance beside it, 1 in 8 for each side and 1 in 64
for both, and names nothing. The author has seen the corner's address on the file, in whole px.

> *After the run.* **4.1 says nothing**: the patch stands at 33 steps of violet in *bare*, *restored*
> and *file* and at 8 in both shots, but one of the twenty calm places stands higher (34 to 38), and
> the bar was all twenty. No hand saw it. The step is not known.
>
> **4.2**: the nearest rim of any work is a mend's, 22 px from the top side and 23 px from the left
> one. Neither side follows a rim. A mend's soft skirt does reach there, so *file* and *restored* were
> compared along both sides, 2 px to each side of them: they differ by .004 steps at the most, one
> level of 16 bits (`same.py`). So no hand's work made these sides. Whether the bare merge or the layer
> with the restoration did is not known. On the merge's grid of 8 px the top side lies on a line and
> the left side does not (row 3248, column 2093); that names nothing.

## The deck for questions 1, 2 and 4

*A card* has five pictures of one square of 100 px, at 4 times, under the letters A to E by lot: the
two shots, *bare*, *restored*, *file*. Ticks outside the pictures stand round one small box. Over
the pictures stands what is meant, in plain words: "a small pale light", "an olive patch", "a violet
patch". No word says which picture is what, and no word says that there are steps.

*The question*: "Is that thing there, between the ticks? For each letter say one: **there**,
**weaker**, **not there**, **cannot tell**. Some pictures have more grain than others. A single
bright px of grain is not the thing."

*The cards*, in an order by lot for each hand:

| Kind | Cards | What is right |
| --- | ---: | --- |
| Lost specks: places 4 and 6, and twelve by lot | 14 | not known |
| Olive marks: places 1, 2, 3 and the four of 2.1 | 7 | not known |
| The violet patch, the straight side | 2 | not known |
| *Unchanging*: held specks (seed 510) | 4 | there in all five |
| An olive patch laid into all five, shots too (seed 512) | 2 | there in all five |
| Bare skin, asked for "a small pale light" (seed 514) | 2 | not there in all five |
| Bare skin, asked for "an olive patch" (seed 514) | 2 | not there in all five |
| *Changing*: a speck lost from *bare* on (seed 511) | 2 | gone from there on |
| A speck lost **late**: from *restored* on, in the *file* alone (seed 511) | 3 and 3 | gone from there on |
| A mark laid in from *bare* on, from *restored* on (seed 512) | 2 and 2 | there from there on |

*After the first run*: the bare merge reaches one of the four of 2.1, so four olive marks are asked;
and four specks that run into other drawing (seed 516) are added, told apart. 46 cards. Seed 513
falls away with the cards of another depth: each has the same pattern as "a mark laid in from *bare*
on".

- *A speck is made to vanish* by laying the skin beside it over it, with a soft rim, in the light
  before the look, in that state and all after it. It leaves the share that the file leaves at one
  of the twelve, and not nothing. The state's own grain stays round it. Its height was, before,
  within a third of one of the fourteen's.
- *A mark is laid in* as the difference between file and shots at a real mark, cut with a soft rim
  and carried to calm skin of like light, at its own strength by the height of 2.1.
- *Before it goes out* the author, who knows the places, looks at the made cards alone: the twelve
  changing ones and the two with an olive patch in all five. If fewer than 11 of the 14 are plain,
  or if more than one looks set in, the deck does not go out, and the coordinator is told. The
  author does not look at the other cards.

> *The author's look, first deck.* **Missed, and that deck does not go out.** Plain: vanish 2, 6, 7
> and 8, marks 1 to 4, and mark 5 at the most: 9 of 14 at best, bar 11. Not plain: vanish 1, 3, 4
> and 5, mark 6. Set in: vanish 1 and 5, two, bar one. No key was made and no reader saw a card.
>
> The four that failed among the specks stand on the rim of a large glint or in its drawing. The
> finder calls such a rim a speck, and an eye does not. The finder that chose them also chose the
> twelve of the lot, so some of the twelve may be no specks to an eye either. NOT KNOWN how many: the
> author does not look at those cards.
>
> *What was changed before that look, by the made cards' numbers alone:*
>
> - Two ways of laying skin were tried first, and each left five of the eight specks above the share
>   asked (17 to 99 steps, then 26 to 58). Now the median of the ring 4 to 7 px off is laid over the
>   speck, in a disc of radius 3.5 px, or 4.5 or 5.5 px where the smaller one leaves too much. All
>   eight then came to the share asked.
> - *Bare skin* first meant no top of 15 steps within 14 px and a merge within 12 steps of the pair.
>   That gave one place of the four and none of the six. Now it means no light of 20 steps, of any
>   width, in the box of the ticks and 2 px round it, and no state with 17.8 steps or more by the
>   height of 2.1, half the weakest true mark.
> - For skin that a mark is laid on, only the last of these is asked, so lights of its own may stand
>   there.
> - A mark was for one run laid in as a share of the skin's light. It is laid in again as the plain
>   difference, as written above.
>
> The sixteen asked by lot (seeds 503 and 516) stayed the same through all of this.

> **The second draw, in the reader's words, written here before it is made.** The four held and the
> eight vanish cards are drawn anew by one rule, seed 518, the held ones first. *Alone* is: in both
> shots no other light of 20 steps, of any width, within 14 px, and the ring 4 to 7 px off spreads
> at most 15 steps, 10th to 90th in 100, in the colour in which the speck stands highest. The
> author's look covers all twelve and the six marks. The bars of the look are for the fourteen as
> before; of the four held ones at least three must be plain, or the deck does not go out.
>
> The six marks are drawn anew, seed 519, on skin of which each of the three colours, and not the
> mean alone, lies within a third of the skin at the mark's source. How many places were passed over
> is told.
>
> If the look misses again there is no third deck. What questions 1, 2 and 4 needed from hands is
> "not known", and no number takes its place.
>
> The asked cards stay as drawn. How many of the twelve stand alone by the same rule is made by
> program, with no picture looked at, and stands in this page before a key exists.
>
> **An asked light that is none to an eye.** If BOTH hands do not see it in both shots, the card is
> "no light to an eye". It is told by itself, as so many of the twelve. If only one hand misses it,
> the card is "not settled". Neither enters the settled places, and the bars for those stay as they
> are: under 7 settled is "not known".
>
> *With every step that is named*: "The hands were tried on specks that stand alone. Of the twelve
> asked, so many stand alone by the same rule, fixed before the deck went out. For the others it is
> not shown that the hands can tell the steps apart." The settled places are told in two rows, alone
> and not alone. The word "mostly" is given for both together, and only if the two rows do not name
> different steps. A row names the step that has more of its places than either other; with none or a
> tie it names no step (the author's addition, for the program).
>
> *"Alone" is not "true".* The rule is strict, and it turns away lights that an eye does see. By it
> neither the speck of place 4 nor that of place 6 stands alone: each has a larger light 11 to 12 px
> beside it (MEASURED by the reader). Neither is a rim. Each is a small light of its own at the same
> spot in both shots, with nothing there in the file, plain at place 6 and dim at place 4 (SEEN by
> the reader, not blind). So the count says how many are like the made ones, never how many are
> specks.

> **What the second draw gave: there are no fourteen cards, so there is no look, no deck and no key.**
> MEASURED, `deck.py lot`:
>
> - 1,822 held specks were asked and 4 stood alone. They would have been the four held cards. None
>   was left for the eight to vanish.
> - None of 331 calm places had the skin of place 1's mark, which is the first to be laid. The
>   draw takes the marks in turn, so the skin for the other two sources was never looked for.
> - Of the twelve asked, **none** stands alone, nor does any of the four further ones, nor the specks
>   of places 4 and 6.
>
> By the reader's rule there is no third draw. **What questions 1, 2 and 4 needed from hands is "not
> known", and no number takes its place.** The author did not look at the four held cards.
>
> *One word of the rule was read strictly*: a light beside the speck in EITHER shot refused it, in one
> colour or more. A light that must be in both shots at one spot would refuse fewer. That was seen
> after the draw, so it was not tried.

A card is right if all five words are, *there* and *weaker* counting alike. "Cannot tell" is never
right. **A hand counts** if 6 of the 10 unchanging and 7 of the 12 changing cards are right, if he
calls at most ONE of the six late losses gone from *bare* on, and if *restored* and *file*, where
they are the same px for px, get different words on at most 6 cards. *There* and *weaker* count
alike there too.

If a hand does not count, one third hand reads a new deck of the same cards. There is no fourth.
With fewer than two hands that count the word is **"not known by eye"** for questions 1 and 2, and
no number takes its place.

**How a step is named**, by a program committed before a key exists, for one hand and one card,
*bare*, *restored* and *file* in this order:

- *A lost thing*: there or weaker in both shots, and then "not there" from one state to the last.
  That state's step lost it. If the state before says "weaker" and the shots "there", "begun by the
  one, ended by the other" is added.
- *A thing that came in*: the same the other way round.
- *Weaker* from one state to the last and never gone: "weakened by" that step. It is counted apart.
- A shot that lacks a speck, or has a mark: "not in both shots" or "a shot has it", and no step.
- Anything else: "not settled".

**Hands that must fail**, run through the count before a key exists, 10,000 of each that draws by
lot:

| Hand | Must count |
| --- | --- |
| "there" everywhere; "not there" everywhere; "cannot tell" everywhere | never |
| "there" in the two pictures with the most grain and in no other. *He would give every speck to the merge* | never |
| "there" in the three smooth pictures and in no other. *He would give every mark to the merge* | never |
| "a light is in the shots alone, a mark in the others alone" | never |
| right on the shots, the step by lot; each word by lot | under 1 in 100 |
| calls every late loss early | never |
| calls half of the late losses early | told: 15 in 100 by the reader's reckoning, both hands together some 2. The price of six cards |
| a true reader who slips at 1 word in 20 | over 8 in 10. The reader's own reckoning gave 91.2 in 100 |

The tiles are at most 1,500 px a side. The decks go to `set-35`, one folder a hand. The keys stay in
this lane's scratch and their sha256 goes to the coordinator, who starts the readers.

## Question 5. What should change upstream

No number is made for it. What may be written:

- A step is called the cause of a kind only if 1.3 or 2.1 names it by the bars above. Otherwise the
  page says "not known" and stops.
- The *reason* inside the merge comes from 2.3. For marks it may be called shown, for the exchange
  of a size is a test of cause. For specks it is "goes with", never "because".
- Each proposal is held against what was refused before: a depth window in the fold (Q59), a noise
  floor for each band (facts 1809 and 1963), a raw choice of the best plane (rule 4).
- Beside it stands what a change would have to show in a finished picture before it goes into the
  engine (rule 57): which places, at which size, read by whom, and at what price elsewhere.

## The order, and what stops the lane

1. 1.0 and 1.1 with their failing inputs. Then 1.2 and 1.4. 1.0b before a card is cut: it needs the
   card once for each window.
2. The hands that must fail. Then the made cards for the author's look, the keys, the deck.
3. 3.1 and 3.2, and 4.2, while the deck is read. None of them needs a fold.
4. The folds of 2.2 and then 2.3, after the count of the deck.

Seeds 501 to 519 are fixed here; 510, 512 and 513 are of no use now, and 511 deals the shares alone.
The pair of a place is that of the closed lane's rule: both boxes, the one of 20 px and the one grown
by 24 px, name planes within 5 of each other, and the larger names the pair. How many places that
passes over is told. Nothing is asked twice in another form. Every start goes through the one
launcher, which starts nothing while a flag stands.

## What no line here can say

- How far any of it harms the picture. That is for its owner.
- Anything of the rest of the animal: two windows are asked.
- That a speck is the animal's own and no dust. Both shots would show either.
- Anything of specks under 30 steps.
