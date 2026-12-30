# The pass lines of `qf-k1`, part 1, read before anything is counted

Read at 89c5528d8: `pass-lines-1.md`, `floor.py`, `prior-work.md`. Beside them the finding under test
(`light-against-all-planes.md` and the table in `lines-d-read.md`), the clamp in `pyramid.rs`,
`fold.wgsl` and `pyramid-pit-floors.rs`, the bench's `written_by`, and the list that the kept window
has of its own planes. No program of the lane or the bench was run. The sums below were made with awk.

**In short:** not ready. The lines can be met or missed for reasons that they do not name, a direct
test exists and is not used, and the numbers that are known already speak against "all three met". Six
changes, then it may run.

## 1. The known numbers do not fit the story, and that must be written down first

`prior-work.md` says that chance allows 4 to 6 DN, that 2.7 to 3.6 are missing, and that chance is
therefore large enough. That is the wrong way round. If the px stand at the least, the missing light is
not *at most* what chance takes, it *is* what chance takes. It would have to be 4 to 6 DN.

DERIVED, from the lead's table, the window's model and 2.6 spreads for the least of 131:

| Middle, green | (ii) | lost |
| --- | --- | --- |
| Least of the blurred planes | 19.0 | 16.1 |
| The merge | 16.5 | 13.5 |
| Blurred least, if the placing leaves all of the variance | 13.3 | 10.7 |
| The same, if it leaves .7 (the share of the made stacks) | 14.2 | 11.6 |
| Share at which the merge would stand at the least | .19 | .23 |

Red and blue ask for .15 to .19. So one of three is true: the placing leaves only a fifth of the
variance; or the merge stands some 2 DN ABOVE the least, and line 1 is missed; or the model is not that
of these planes. Drawing makes it worse, for it takes the least lower still. With line 1 met, line 2
can be met only if the share lies between about .1 and .4.

> "Known beforehand, and against my expectation: with the model as it stands the blurred least would
> lie at 13 to 14 DN in green at (ii), and the merge has 16.5. Lines 1 and 2 can both be met only if
> the placing leaves .1 to .4 of the variance. The share, and the blurred least that follows from it,
> are told and committed before a fold is opened."

## 2. "The value is the darkest plane's own" is a good sign, and there is a direct test

*Is the sign good?* Yes, better than the author says. The planes of this window are kept as whole DN in
99 of 100 samples (its own list: some 19,000 of 1,679,616 a site are not whole). A weighted sum falls
on the least value to .001 DN by chance in fewer than 1 of 100. So the last step wrote it, or one plane
was taken whole. The second is not excluded by the sharp plane alone: a single dark or misplaced plane
that wins at all sizes would pass line 1 as well. What tells them apart is *which* planes hold the
least.

*But the clamp can be asked itself.* `fold(w, arm 1's recipe, without='clamp')` is one small fold.
Where its value lies under arm 1's, the lower clamp wrote. The bench has it ready: `written_by`,
`moved`, `clamped_to`. "No fold" saves some seconds and gives away the only causal test. For the second
read the bench refuses it, so there the sign must do.

> **Line 1, changed.** "At (ii) and at *lost*, in each colour, the lower clamp wrote 80 in 100 or more
> of the values of the middle in arm 1 (`written_by`, one more fold without the clamp), and there the
> value is the least of all planes to .001 DN. In arm 2, where the writer cannot be asked, the second
> half alone. In both the merge's blurred light lies within .5 DN of the blurred least. Told: how far
> under all planes the sum lay (`moved`, 10, 50 and 90 in 100), and which planes hold the least. If one
> plane holds over a quarter of them, or ten in a row over half, the word is 'a dark plane' and not
> 'the least of many'."

*The bars.* 80 in 100 and .5 DN stand; together they are strict enough. Between 30 and 80 the word is
"in part", which the table lacks.

*The controls.*
- `kept` cannot fail to fail. The merge has the pair's light there, which is known from the lead's
  table, so it cannot stand at a least that lies DN lower. It tests the program and no more. The fair
  control is all ten by lot, with this said beforehand:

> "Over the ten by lot, where the merge lacks 2 DN or more of green, 80 in 100 or more stand at the
> least; where it lacks under 1, under 50. Told place by place; one that breaks it is named in the
> first sentence of the result."

- *The least of the px beside*, and the sharp plane. With whole DN several planes can share a least,
  and so can neighbouring px. If the spread is as small as section 1 asks, that may be so at half of
  all px (ARGUED). So the px beside is told without a bar, and the sharp plane must stay under 20 in
  100, not at "about 1". Where planes share a least, each counts for its part.
- *The records say it*: plain dark places are at the least by nature, and three in four px of drawing
  at the least are not lost (`qf-lostdrawing`). So line 1 says who wrote the value. It does not say
  that this is why the drawing is lost.

## 3. Line 2 does not test the noise model

The share is measured on the same planes, at the same px, as measured spread over the model. Then share
times model is foretold with. **The model cancels.** Had the camera's noise been given ten times too
large, the share would come out ten times smaller and line 2 the same. So "the noise model foretells
the missing DN" may not be said, whatever comes out. What is tested is this: does the spread from plane
to plane, whatever makes it, explain how low the least lies. That is worth knowing. It must have its
own name, and the model gets a line of its own.

*Which planes?* All 131, each with its own broad light, as the author has it. That is right, for the
clamp runs over all. A plane that is brighter by glow drops out by itself. Three things more:
- **One share for all planes is too few.** The least is made by the planes that kept most of their
  noise. If the share differs from plane to plane, the middle one foretells too little. Each plane gets
  its own, from its difference with the two beside it.
- **The light and the spread are told apart.** Of 3.2 DN missing in green at (ii), .7 is there in the
  least of the BLURRED planes, so it is no matter of px. The ratio must be of the rest, or a third of
  the answer is put in by hand.
- **Drawing**: with all planes at their own focus, the sharp ones have dark lobes that no draw has. The
  author sees that. It leans one way only: foretold too little.

*Whole DN*: the draws and the made stacks are rounded to whole DN, like the planes, or the program is
tested on what it never meets.

*Green*: "half, for it is the mean of two" is DERIVED and not safe. A mean of two whole numbers is a
half in every second px, and the kept greens are whole as often as red. They may be rounded, or not be
such a mean. The share tells it: if green's comes out near twice red's, the half is wrong. And *"no
call of the bench hands it out" is not right*: `w.variance[k]` gives the variance that the merge
reckons with, for the green luma. By colour it gives none. Both are printed side by side.

> **Line 2, changed: the spread explains how low the least lies.** "For each place and colour: *found*
> is the least of the blurred planes less the blurred least. *Foretold* is the same from draws, each
> plane with its own broad light and its own measured spread, rounded to whole DN. Bar: foretold over
> found lies between .75 and 1.33 in 5 of the 6 values at (ii) and *lost*, and in 7 of 9 with *kept*. A
> quarter and four times the variance must miss. It says that the spread between planes explains the
> least to within a quarter. It does not say that the spread is noise."

> **Line 2b, new: the spread is the camera's noise.** "The share that the placing leaves, the middle
> over the planes, lies between .4 and 1.1 in each colour at all three places, and the three colours
> agree within 1.25. Under it, the model or the way these planes are made is not understood, and no
> sentence speaks of noise. Over it, something else than noise differs from plane to plane." (ARGUED: a
> linear placing by any part of a px leaves about .44 at the mean, and sharper ones leave more.)

By section 1, lines 1, 2 and 2b cannot all be met on the known numbers. That is a good thing: it can go
wrong.

*Can a wrong story pass .75 to 1.33?* Yes: a spread that is wrong by a third, or a quarter of the depth
made by drawing. So the words are "to within a quarter", and never "it is noise alone".

## 4. Line 3

The first half stands, for both arms; the second read clamps to the same range (read in the code). The
second half is arithmetic and is told as that. **Its heading is wrong and must go**: "the blur alone
makes 'darker than every plane'". Blurring a plane does not make it darker. Taking the least of 131 at
each px does.

## 5. What may be said of the reviewer's finding

**Not "an artefact of blurring", in no case.** The mean light of a patch is what an eye sees, and there
the merge has less than any shot. That stands whatever line 1 says. Line 1 only says how it comes
about: each px was some plane's darkest value, and a patch of darkest values is darker than every
plane. So the finding is explained and not refuted.

Nor may "the clamp makes it dark" be said. **The clamp lifts.** Without it the place would be darker
still. What makes it dark is the sum that falls under every plane; the clamp stops the fall at the
least. `moved` gives the depth of that fall.

The table, changed:

> | Line 1 | Line 2 | What is said |
> | --- | --- | --- |
> | met | met | "The finding stands and has a name: the merge is darker there than any shot, since the sum of its sizes falls under every plane and the last step stops it at the least of all planes. That least lies some DN under every plane's broad light, and the spread between planes explains this to within a quarter." With 2b met: "that spread is the camera's noise." Why the sum falls is not shown here |
> | met | missed, under | The same first sentence. "The least lies lower than the spread explains. Drawing of the sharp planes is one possible reason; it is not shown." |
> | met | missed, over | The same first sentence. "The spread foretells a lower least than there is, so the spread was measured wrongly." No sentence on noise |
> | in part, 30 to 80 | any | "The clamp wrote so many in 100. The rest was written by the weights, and is dark as well." It does not close; the light of the two groups is told apart |
> | missed, under 30 | any | "It is not the clamp." It does not close, and part 2 starts from the sum |

**If line 1 is met and line 2 missed**, then, who wrote the values is settled, and the missing DN are
measured all the same: pair less blurred least. Only the reason for their size is open. The author's
words for "missed, under" name drawing as the reason; line 2 cannot know that.

*One limit goes into the first sentence of any result*: (ii) and *lost* are two places on one animal,
and *lost* was picked from ten afterwards. How often it happens is not told.

## 6. Small things in `floor.py`

- `s.plane` holds the NUMBER of a plane and is used as an index. Assert that the window's numbers run
  from 0 to 130.
- `made` gets three cases more: whole DN; planes whose shares differ, half at .4 and half at 1; one
  plane 5 DN darker than all, which must be told as "a dark plane".
- Order: `made`, `read`, `sharp`, then the shares and the foretold least (committed), and only then the
  folds.

Python by hand: none; calls of the bench: none.

# Second section: the drafts of parts 2 and 3, read at 95ef3a01c

Read beside them: `pyramid-pit-floors.rs` (its numbers, `widen`, `picture`, `finish`), `places.py` and
the verdict of `qf-strayplanes`, `qf-pitfloor.md`, `qf-curefinals.md`, and the entries of the switches.
Reading only; nothing run.

**In short.** Part 3 goes first and is worth its folds, with the changes below. The gravest: as it is
written it cannot see the blot, and it can call a fault gone that has only turned into the chosen
picture's own. Part 2 is cut to its first two lines.

# Part 3

## 1. What the best result would be worth

Rows 2 and 4 lie outside the window. Row 2, at 3026, 1533, is the firmest of the five: two readers and
a third person, at full size, and by the ruling it "ends the matter by itself". So a setting that
clears all four rows still leaves a fault that is enough to fail the picture. This goes to the top of
the page:

> "The most that this part can give is one setting that is worth a render of the whole beetle. It
> cannot give a better picture, for the firmest of the five faults and one more lie outside the kept
> window, and the finish and the hand work of that file are not in a fold. Nothing goes to the owner
> from this part."

## 2. "Shown" and "gone" are blind where the chosen picture has a fault of its own

It has one at every one of these places. The records say of the blot: "a grey-green blot in a pit is a
pink one now, both wrong". At row 3 the chosen file has "a much larger smooth patch"; at rows 5 and 6
an even veil.

- *Shown* asks for a piece that arm 1 lacks, or has at under half the size. `tint` has no sign, so arm
  1 has a piece at row 1 too, and the pink one is not shown. At row 3 `flat` finds the larger patch in
  arm 1, and the same follows.
- *Gone* asks that the start's piece be away. A setting that brings the grey-green blot back would
  pass.

> "`tint` has a sign: green under the planes (pink), green over them (greenish). A piece is held only
> against pieces of its own kind and sign. Row 3 goes by `edge`; `flat` is told beside it. **Shown:**
> arm 1 has no piece of that kind and sign within 30 px, or one of under half the size."
>
> "**Gone:** within 30 px of the row no measure, of either sign, finds a piece of over a quarter of the
> start's fault, those of arm 1 among them. If the start's fault is away and arm 1's is back, the word
> is 'traded for the chosen picture's own fault', and that is not gone."

## 3. "Not found" must not mean "fell just under the limit"

A piece of 60 px at .021 is a fault and at .019 it is none. So:

> "At each row that is called gone, the start's own fault is laid into the setting's merge at that
> place at half its strength: the difference of the start from the pair's broad light, inside the
> piece, times a half. The measure must find it. If it does not, the row is 'weaker than the measure
> can tell' and not gone."

That is the planted fault that is like the real one, for it IS the real one. It answers for each place
and not for the average place.

## 4. The plants are not like the faults, and a better control lies on the disk

The faults are dim: a teal piece, two dim halos beside a glint, a blot in a pit. The plants lie at
*lit* places, *away from glints*, and are lighter than what is round them. A measure can pass all 60
and miss the four.

> "The plants are laid where the light is that of the four rows, within a third of it, half of them
> within 60 px of a glint, half lighter and half darker. The round piece is laid as a ring too, 6 px
> wide. The tint is laid with both signs."

**And the real faults come first.** Eyes confirmed them in the FINISHED file, not in a fold. The
finished file is there, and so are the two sharp shots through a finish. So each measure is first asked
there:

> "**Line 0.** Each measure is asked at the four rows in the finished second-read file, against the two
> finished shots, in steps of the picture. It must find the fault that eyes confirmed. At the ten
> places by lot, where nobody named a hard fault of this file, it may name 2 at most. A measure that
> misses a row there is blind for that row, and no fold is asked about it."

`edge` and `tint` need a form for finished px: the same rule, with the shots' own greatest slope and
hue for that of the ten planes. It is more lenient, and that is told. This needs four crops and ten of
one master and no fold.

*For the blot there is a head start*: `qf-curefinals` says that it is in the merge of that file and not
only in its finish. So if a fold of the kept window does not have it, the cause is a difference between
the two merges (another fill, or the haze rule from size 1), or the measure is blind. That is a thing
to say and no reason for silence.

## 5. "Fewer than two are shown" is the wrong stop

It counts all rows alike and stops without a word on why. Two of the four are seen at full size: rows 1
and 3. And with line 0 there is an answer to "why".

> | In the finished file | In arm 3 | Arm 3 through the finish, nothing held | What is said |
> | --- | --- | --- | --- |
> | found | found | | The merge makes it. Go on |
> | found | not | found | It is in the merge and the finish brings it out. Go on, with the measure on finished px |
> | found | not | not | It comes from the hand work, the glint layer's or restoration's own doing in that file, or from another fill. No switch of the merge is asked. **Stop for this row, and say that** |
> | not | any | | The measure is blind for this row |
>
> "Lines 2 and 3 are run if row 1 or row 3 is shown, or both of the other two. Else the part ends with
> this table."

Arm 3 goes through the finish in any case, since the measure of the gain asks for it.

## 6. One claim on colour is wrong, and two causes are missing

"One colour's planes cannot part from another's" is right (read in the code). What the draft draws from
it is not: "colours can part only where the last clamp holds one of them and not the others, or where a
plane has that colour itself".

- *Sizes from different planes.* Coarse light comes from one plane and fine detail from another, each
  with one weight for all colours. If the two planes differ in colour, their sum has a colour that no
  plane has. No clamp is needed.
- *All three colours held.* `qf-pitfloor` found it: "The clamp also makes a false colour. Each colour's
  least value comes from its own plane." Then green, red and blue all stand at the least. The draft's
  B2 asks for red or blue at 20 in 100 or fewer and would miss it.

> "**B2, one colour held:** green at the least at 80 in 100 or more, red or blue at 20 or fewer. **B3,
> all held:** all three at the least at 80 in 100 or more, and the hue of the least of all planes is
> that of the piece. **D, the sum itself:** in 60 in 100 px or more of the piece no colour stands at
> either end, and the tint is there. Then planes of different colour were added by size, and no clamp
> made it."

*Cause C* needs a copy in numpy that nobody has yet held against the engine. It is the dearest piece of
the page, and no setting waits for it. It is made only if A, B, B2, B3 and D all fail at a row that is
shown.

## 7. The gain

The measure is the one that gave the gain, `back` of `places.py`, with its bars: the share lost falls
to half or less, and .6 is kept. **That is right and stays.** Four things to add:

- It works on FINISHED px, against finished shots. The page says of all its measures that they are "on
  the merge's own light". Each setting goes through the finish, as arm 1 and 2 did, or it is another
  measure.
- *The start may be arm 3*, and the gain was measured on arm 2. So arm 3 is counted first by the same
  bars. If it does not hold the gain, there is nothing to keep, and that is the result.
- *The places by lot were left out.* 4801, 3186 came back there (.33 to .07) and none of the ten got
  worse by over .01.

> "The gain is kept if besides the five with their stump 4801, 3186 comes back by the same bars, and
> none of the other nine by lot loses over .02 more than in the start."

- *What readers found was nearer at every place compared.* No program measured that. "The gain is kept"
  may be said of these places only.

## 8. "Nothing new comes": three holes

- *New dark.* Line 4 of the lane before was NOT met: its dark plants were found at 17 of 20 and its
  silent control named two dark cells. So its dark count has no voice and cannot be a bar here. It is
  told.
- *Small lights.* The page never asks for them, and they are what the owner prizes most. The settings
  d, e and f act on the first read as well, so on the whole picture.
- *Grain.* The same settings decide where planes are averaged.

> "Held against the start over the whole part: small lights by line 5 of `cost.py` (`qf-colourplanes`),
> halved in at most 1 in 1,000 and fewer than are brought back; and the finest structure in the 20
> calmest lit cells is at most a tenth higher. Without both, no setting 'does it'."

**f is taken off the list.** `STREHL_NOISE_UNIT_MIN` stands in the switches as *refused*, with the
reason "lower values dimmed narrow bright detail". A value under 1 is that direction. It also saves a
fold.

## 9. Five settings, and no picking afterwards

Fixing them beforehand is right, and so is "no second value and no two together". What is not fixed is
what happens in between, and which places prove what.

> 1. "All settings are folded and counted before any is told. The table has all of them, also those
>    that fail."
> 2. "A setting *does it* only if every shown fault is gone, the gain is kept and nothing new comes.
>    One that clears three and brings a new one does NOT do it. It is told as: 'clears three, brings
>    one at x, y'. It goes to no eye, and it is not the start of a second round on this page."
> 3. "One that clears some, keeps the gain and brings nothing is 'in part'. It goes to no eye either,
>    unless it clears both rows that are seen at full size."
> 4. "If more than one does it, the one that changes least is taken: the fewest px that differ from the
>    start by over 2 DN. Not the one that scores best."
> 5. "The rows choose; other places prove. The part is cut into a chessboard of 256 px. The squares
>    with the rows are used for choosing. In the others, never looked at before, pieces with an edge or
>    a tint must fall by a third or more. Else: 'at these places only, which may be chance'."

Point 4 is there because five tries for the best score reward luck. The fall by a third is the author's
own; what is new is that it counts only where nothing was chosen.

## 10. The eye

The sheet is good in its parts: by lot, both shots beside, one display. Three things are missing.

- *It asks the wrong pair.* Start against setting tells whether the setting helped. The matter ended on
  something else: faults of its own that the CHOSEN picture has not. So arm 1 belongs there as a third
  side.
- *Side by side a reader is led to the fault.* The faults were found by people who saw one picture at a
  time, and so they must be looked for again.
- *One reader is one reader.*

> "Two readers who have seen no picture of this beetle. **First, single cards:** 24 places, one of arm
> 1, the start or the setting on each, by lot, no reader sees a place twice, the shot beside. 'Is
> anything here flat, stepped, ringed or wrong in colour, and is it seen at 1 time?' **Then, pairs:**
> arm 1 against the setting and the start against the setting, sides by lot, at 1 time and then at 3
> times: 'which is nearer the shots; has either a thing that no shot has?' *Bar:* at two rows or more a
> reader names the fault in the start, or the sheet cannot show it and nothing follows. No hard fault
> is named in the setting by both. At none of the six places of the gain is arm 1 or the start nearer.
> By lot the setting is farther at 1 of 14 at most."

To get two answers a card for three sides the single cards want more hands or fewer places. The author
fixes that before the lot. What is shown is a fold through the finish with nothing held, so *what
passes is worth a render, and is no picture yet*.

# Part 2

## 11. It may not promise a "because"

*What the code says is right*: 6 to 12 spreads, a mask from the worst of twelve samples, carried 4
cells. *What is drawn from it is not safe*: "the sum must lie under zero, so on dark skin it hardly
begins". The sum is no light. It is free to lie under zero, and beside a glint it does: at one place of
a beetle it lay 46 DN under every plane at the median (the bench's own page). Any one of twelve samples
is enough, of any colour, and it reaches 4 cells. And the draft says itself that the drawing lost at
(ii) falls from .54 to .23. So line 1 is open, and that is good.

**Even if line 1 is met, "it stays dark because the second read is not called in" does not follow.**
The second read makes the sizes 2 to 16 px anew and no others (`FINE` is 4). If the missing light lies
in sizes over that, it would stay dark with the mask at 1. The draft has this as property 5 of line 3,
where it can only "go with". It belongs in line 2.

> "Told at each of the eight places: the light missing in the middle, taken apart by size, as the share
> that lies in 2 to 16 px and the share over that. If over half lies over 16 px, the second read could
> not give it back even where it is called in, and the first sentence says so."
>
> "Line 1 met, and the range: 'The second read is not called in there: the sum lies too few spreads
> under the planes.' Whether it would help if it were is not shown."

## 12. Lines 1 and 2

- *The class of px does not keep black ground out.* "The pair is over the least by 2 DN" holds nearly
  everywhere, for noise alone lays the least of 131 planes that deep. That is what part 1 is about.
  Better: the px where both shots share drawing at twice their grain (`strong` in `places.py`). The
  count without that is told beside it.
- *The second half of line 1 is half built in.* A px that differs between the arms has a mask over 0 by
  the way it is made. So it proves little. The bar that counts is the one on the *left* px.
- *"The evidence" is two things.* The mask is also pulled down where the second read was tried and came
  no nearer. That is not "not called in". So: "for want of evidence, or since what it made was no
  nearer; which of the two is not told".
- *Fold S is part 1's fold.* My first section asks for arm 1 without its clamp. It is made once.

## 13. Lines 3 and 4 wait

They are a study of cells with two halves, 200 lots and five properties. The page itself says that no
outcome asks for an engine change, and no eye has yet named this darkness in a finished picture. **I
advise against them now.** Lines 1 and 2 answer the question at (ii). The rest is worth its hours when
somebody has seen those 3 DN. Line 4 has no bar and answers nothing that is asked.

# Order and price

1. Part 1, with its one fold (arm 1 without the clamp; it is fold S).
2. Part 3, line 0. No fold.
3. Arm 3 with its mask, and arm 4. The table of 5.
4. If it goes on: b, c, d, e. Then line 2 without C.
5. Part 2, lines 1 and 2, with fold M.

That is eight folds, within the nine.

Python by hand: none; calls of the bench: none.

# Third section: the record as a whole, read at 467edcc99, and the bars for the fall

Read: `results.md`, `clamp-and-fall.md`, the told figures of parts 1 and 2 and of the blot, `floor.py`,
`called.py`, the other reader's paper (3f7b57c4d), the bench's `replay` and `by_size`, and the older
records `qf-haze.md`, `qf-lostdrawing.md`, `qf-pitfloor.md`. One small program of my own read the
lane's kept arrays: [parts-1-and-2-again.py](probes/parts-1-and-2-again.py), [what it
said](probes/parts-1-and-2-again.txt). No fold. What it was to count was written in its head before it
ran.

**In short.** Parts 1 and 2 hold when they are counted again with other means. The record may go to
main after the changes of section 2. The gravest: it says that nobody has shown why the sum falls.
Three older records have shown most of it.

## 1. Parts 1 and 2, counted again

MEASURED by me, from the lane's own arrays, so this checks the counting and not the folds.

| | The record | Mine |
| --- | --- | --- |
| (ii), at the least, by colour | 100, 100, 100 in 100 | the same |
| (ii), the sum under the least, DN | 18, 198, 71 | 17.7, 198.2, 70.5 |
| (ii), the merge lacks, DN | 2.7, 3.0, 3.4 | 2.7, 3.0, 3.4 |
| *lost*, at the least | 79, 97, 91 | the same |
| (ii), of the missing green over 16 px | 75 in 100 | 65 to 76, by three plain blurs |
| The five that come back, the same | 69 to 113 in 100 | 60 to 116 by the blurs of 20 and 28 px; by 14 px one of the five, the strip, has 44 |

So "over half lies over 16 px" is safe at (ii) and at those five. "Three quarters" hangs on the way it
is split. The sizes have both signs there: at (ii) the green has 95 DN too much at 32 px and 110 too
little at 128. So this is a balance, and no share of a pile.

## 2. What must change before it goes to main

**May stand as it is:** apart from the changes below, the table of part 1, "The sum falls far", "Which
planes hold the least", "At *lost* it does not close", line 2 as missed with its note, all of part 3's
stops and "cannot tell", the cards, the halos, the blot with its settings, the third file, the finding
on the second read, the folds, the slips.

1. **The first sentence of part 1 hides how the control came out.** Only four of the ten by lot lack 2
   DN or more of green. Two of those four break the forecast. The five that lack under 1 are as said,
   and one was not asked. Add:

> "Of the four places by lot that lack 2 DN or more of green, two stand at the least as was said and
> two do not. So the clamp wrote the dark px at (ii) and at *lost*, and it may not be said of dark
> places in general."

2. **"To .01 DN" is true of arm 1.** In arm 2 the red lies .03 over it. Say "to .01 DN in arm 1 and .03
   in arm 2".

3. **Line 2b must not be read as "it is noise".** Those words were tied to line 2, which is missed. Add
   to its row: "No sentence speaks of noise, since line 2 is missed."

4. **Part 2, line 1 at (ii) is "cannot tell" by the letter,** and the program says so. The mask turned
   half round meets the bar at all three places. That control guards against a false pass, so the miss
   is still worth telling. For the row:

> "By the letter 'cannot tell' at all three places, for the mask turned half round meets the bar at
> each. At (ii) the figure itself lies far on the other side: the mask is under .1 on 1.4 in 100 of the
> 1,059 px and over .9 on 33."

5. **Part 2's heading and first sentence.**

> "## Part 2. At (ii) the second read is called in, in the middle only to a fifth, and the place stays
> dark"
>
> "**Over half of the light that the sum lacks at (ii) lies in sizes over 16 px, which the second read
> does not make: 65 to 88 in 100, by colour and by the way it is split.** That much it could not give
> back even with its mask at 1. At the five places that come back it is over half as well, so this does
> not tell the two kinds of place apart."

6. **The cards say "So the blot is the second read's own".** The section on the blot has it better. In
   its place:

> "So the pink is there only with the second read. The fault under it, a green that falls under every
> plane, is there without it."

7. **"The merge made them" is more than was shown.** VERIFIED from the two masters' own records: one
   program, and TWO switches part them, the second read and the haze rule from size 1. So neither can
   be blamed alone. The masters also carry the glint layer and the restoration, and the look came after
   a test that failed. Heading: "The two hard places outside the window. The newer master has them".
   And for "The finish shows what the merge with the second read made":

> "The finish shows what the newer master has. That master differs from the older in two switches, the
> second read and the haze rule from size 1, and which of them makes these pieces is not told."

8. **"Why green falls and red does not is not shown"** may stand for the colour alone. Add to it, and
   put it in the place of the first sentence of part B of `clamp-and-fall.md`:

> "Why a sum falls under every plane is known in the main, on beetles and on a dragonfly. Beside a bright
> thing at another depth the large sizes come from planes far out of focus, and what they add is dark.
> `qf-haze` showed it by forcing the choice (a beetle), `qf-lostdrawing` by leaving the far planes out
> (the dragonfly), `qf-pitfloor` 14 size by size. Three things are open: whether that is the cause
> here, with the haze rule on; why the rule leaves these places; and why green falls most."

The lane had this itself, in the fourth row of its `prior-work.md`.

9. **`clamp-and-fall.md`, on the sizes:** "At the dark places of part 2 it was 75 to 85 in 100" is true
   of (ii) alone. At *lost* it was 48 to 57. The colour of what is missing at the second spot hangs on
   which px are taken: .29 and .31 on its 21 px, .17 and .25 on a disc of 6 px (mine).

10. **How common it is stands in the lane's own counts and not in its results.** To be added:

> "Over the whole part 17, 32 and 22 in 100 of red, green and blue stand at the least of all planes in
> arm 1, and 10, 26 and 16 in arm 2. On lit px in arm 1 it is 15, 25 and 20 (a reader's count). There
> the sum of green lies under every plane by over 1 DN on 22 in 100, by over 10 on 15 and by over 100
> on 6."

*The older 40 to 54 in 100 must not be quoted for this.* It is of merges without the haze rule, and
plain dark px are counted in it (22 in 100 of those on the beetle).

11. The first paragraph: "wait for a reader" becomes "Read by two who did not make them: part 3 in
`k1-3b-read.md`, parts 1 and 2 and the whole in `k1-lines-read.md`." Both papers go to main with the
record.

Nothing needs a further measure before that. Part A of `clamp-and-fall.md` may stand. It waits, and
rightly, for part B.

## 3. The count of the haze rule's lines on the cured merge

**It waits. I see it as you do.** The measure of hard edges failed its null and its road is closed, so
it will not come back by itself. Two things can free the count. One is cards in the measure's place: by
lot, two readers a place, the shots beside. For readers did see the blot in a fold. The other is that
the fall is understood first. That is better, for what mends the fall would change the merge that is to
be counted.

## 4. The fall: what is already known, and what is asked

*A pilot of mine, on this beetle, and spent by that.* I took 650 pieces of 20 px or more where the sum
of any colour falls under every plane by over 10 DN and a quarter. The two spots were left out. Red
over green:

| The brightest of all planes there is | Pieces | Missing light | Brightest | The place | Missing light is nearer to the brightest than to the place | Greener than the place |
| --- | --- | --- | --- | --- | --- | --- |
| greener than the place | 461 | .20 | .21 | .37 | 90 in 100 | 95 in 100 |
| redder than the place | 11 | .36 | .39 | .30 | 64 in 100 | 18 in 100 |
| about the same | 178 | .25 | .29 | .31 | 71 in 100 | 81 in 100 |

So the lead **fits**, beyond the two places it was drawn from. It is not shown. Eleven pieces are few.
The brightest of another piece by lot does well too, 63 in 100 for 84 of its own. And where both have
one colour the missing light still leans to green. A second cause may help there, and the page does not
name it:

> "**The choice is made on green alone** (VERIFIED: the engine picks planes by the green light). So the
> plane that is taken is one with a great swing in green, and its red and blue come along. That may
> take green down furthest whatever the bright thing's colour is (ARGUED)."

**The three questions, then:** (1) Do the far planes make the fall here, with the haze rule on? (2) Why
does the rule leave them in? (3) Is the colour that of the bright thing, or of the choice by green?

## 5. The bars

**Step 0. Does the replay give the first sum back?**

- One call, arm 1's switches, both spots. It makes **two** folds, with the clamp and without, and only
  one of the nine is left. I advise to allow the second. The kept folds may not be put in by changing
  the bench: the call's own check would be gone.
- It wants 5.6 GB for this window and 10 GB left free, so the lane's guard of 2.5 GB must be raised for
  this job. Under 16 GB of room it does not start.
- *Bar:* the call accepts itself by its own line (.02 DN at 99 in 100 values and .5 at the most, for
  the light and for the sum). Its two folds are the kept arm 1 and the kept sum to the bit. In the disc
  of 25 px at both spots no value of the sum is off by over .1 DN. "Half a DN" is too soft.
- *Must fail:* the sum without the haze rule, held against the kept one, is off by over 10 DN of green
  in the middle of both spots. If it is not, the check does not see what it is asked for. (That is two
  folds more. If they are not allowed, the mean of all planes stands in, which the call gives with
  weights of 0.)
- Missed: stop. No other copy of the merge is made.

**Step 1. The far planes.** *Far* is over 8 planes from the sharp pair, as in `qf-lostdrawing`. **All
sizes, and not 8 to 64 px alone:** at the second spot some two fifths of the missing green lie at 2 and
4 px, so a taking out from 8 px on could not bring it back there.

- *The account first:* the missing green, by size and plane, from `by_size` and the weights. It must
  add up to the whole to 1 in 100. Told: what share the far planes bring, which they are, and in which
  of them the bright thing is sharp.
- *The taking out:* the far planes get no weight at any size, and where no near plane has any the sharp
  pair is taken. (The call by itself would take the mean of all planes there.) **Comes back** means:
  the middle lacks a fifth or less of what it lacked, in each colour, and no colour stands over 1.25 of
  the pair.
- *Must not bring it back:* the near planes out in their place; and the same taking out round a wrong
  depth, that of another place by lot, 20 planes or more away. **"As many others by lot" is no
  control.** Those planes have next to no weight there, so taking them out changes nothing by itself.
- *Told:* the same with the far planes out at 2 and 4 px only, at 8 to 64 only, and at 128 and up only.
  So it is seen which sizes carry it.
- *Must not move:* ten lit places by lot where the sum does not fall, by over 2 in 100.

**Step 2. Why the haze rule leaves them.** Told, with no bar: at both spots and the places by lot, the
greatest evidence of any plane at each size, and what the rule leaves of the far planes' weight. If the
evidence is too low for the rule to act, that is the word. It proposes no other number.

**Step 3. The colour.** Two tests, and the first alone never says "shown".

- *It fits.* Pieces chosen as in my pilot, by a fall in ANY colour. If they are chosen by green, green
  comes out. *Bar:* where the brightest is greener than the place by 1.25 or more, and also where it is
  redder, 80 in 100 of the pieces have the missing light on the brightest's side of the place. At least
  20 pieces of each sort on each animal, or "cannot tell". The brightest of another piece of like
  light, by lot, must stay 20 in 100 lower. And it must be nearer to the brightest than to the mean
  light round the place, at two in three of the pieces where those two differ.
- *It is shown.* At the places of step 1 the merge is made once more with the planes chosen by **red**
  in the place of green, with red's own noise. If the fall takes the colour of the bright thing, the
  ratio of the missing light stays within a fifth. If it is the choice by green, red now falls most and
  green comes back by half or more. Between the two: both, with the figures.

**Places and animals.** The two spots gave the lead. They are told apart and count for no bar. Ten
places by lot on the beetle and ten on one of the scarab's three windows, from the pieces that fall.
The lot is drawn, with its seed, and committed before a weight is looked at; five of each ten have a
redder brightest, if there are so many. The third animal, the dragonfly, only for "it fits": its window
is too large for the replay.

**Folds:** two for the beetle, two for the scarab, one for the dragonfly without its clamp. Each step
can end it, and the scarab is opened only when step 1 holds on the beetle.

**What may be said:**

| | |
| --- | --- |
| "It fits" | the colours agree, or the far planes hold the weight. No taking out was made, or it was made at the two spots alone |
| "The cause of the fall is shown" | step 0 holds; taking the far planes out brings back 8 of 10 by lot on BOTH animals; both controls bring back 2 of 10 at the most; the quiet places do not move |
| "The cause of its colour is shown" | that, and the choice by red gives one of its two answers at 8 of 10 on both animals |
| "Shown on the beetle" | the same on one animal. No sentence without the animal's name |
| "Another cause" | the far planes hold under half of the missing light at the places by lot, or taking them out brings back under 5 of 10. Then stop, and tell the account |

Between 5 and 8 of 10: "part of the cause".

**What it does not give.** Taking the far planes out uses the knowledge of which plane is sharp. That
is a test and no cure: a window of depth in the fold was refused before. No switch and no engine
follows from this. A cure would first need its own page, and then the fault and the gain at full size
in a finished picture, as rule 57 asks.

Python by hand: 86 lines; calls of the bench: none. The program ran for 7 seconds and gave its figures
at the first run; the reading before it was not timed.

## 6. Three readings of the author's, on `pass-lines-4.md` at 5ffcb16f8

Read only. The bars stand. The lot of step 1 may be drawn with the changes below.

**1. The averaging switched off is the right arm.** The engine's average holds every far plane, so with
it on the far planes are not out. *That change alone gets a bar, but not as a control of the first
question.* If it alone brings a place back, the far planes still made the fall. They came in by the
average and not by the choice. So:

> "The averaging off, with the engine's own weights: at 2 of 10 places by lot at the most it brings the
> light back. Then the word is 'the far planes, by the choice'. At 3 or more the word is 'the far
> planes, in part by the average', and at those places the choice by red is not asked. The first
> answer, that the far planes make the fall, does not hang on it."

The quiet places are held against today's sum in both arms, so that it is seen which of the two changes
moves them.

**2. Yes, passing places over leans the lot to the clean story,** and it leans it to small pieces too: a
large piece seldom has one depth, and the largest of my pilot had 19,478 px. The rule may stay, for
without one depth "far" has no meaning. But they are a group of their own:

> "Counted over ALL pieces and not only over those that were drawn: how many are passed over, how many
> of the falling px they hold, and how many of each colour sort. Five of them by lot are run in the
> same groups, each sample with the depth of its own px. They have no bar and are told apart. Every
> sentence of the result says 'at places with one sharp depth'."

Also, five and five is no picture of the pieces: my pilot had 11 redder ones in 650. So "8 of 10" is a
count of these ten and no rate.

*A worse fault stands beside it, and I had not seen it either.* **A wrong sharp plane can make a false
yes.** The page fears only a false "does not come back". But if `sharpest` names a glint's blurred disc,
then only the planes round that disc are left in, and the sum comes back to the disc's light. That is
the very light it is held against. At (ii) it named plane 12, with 1,602 DN for 20. The pieces lie
beside glints, so on the scarab this will happen. To be done before a weight is looked at:

> "For each place of the lot, on both animals, the sharp plane is shown beside the planes 8 and 20
> before and after it, 200 px round, at full size. Somebody other than the author says whether it is
> sharp there. Where it is not, or cannot be told, the place goes to a third group, is counted, and the
> next of the lot takes its seat."

**3. One small window is a part of an animal, and so is the beetle's.** It is enough for the bar and not
for the words "on both animals". In the tables, for "on both animals":

> "in one window on each of two animals"

That it was taken for its size is no fault, since nobody chose it by its falls. But by an older record
the scarab's loss is mostly another cause. So after the fold that draws the lot, and before a weight:
if it has under ten places with one depth, 100 px apart, the word is "cannot tell on the scarab", or
another of the three windows is taken, in the order of size. And since the beetle's pieces are spent
and the dragonfly is out, "it fits" can be said of this one scarab window only.

**The folds.** The check that must fail compares sums. So it needs one fold without the haze rule and
without the clamp, and not two. That leaves two over. The call looks at the room once, at its start. So
the room is looked at again before the second set of weights for the choice by red.

Python by hand: none; calls of the bench: none.

## 7. The void lot, read at cad7db510

Read only. **Step 0 is met, on the author's figures, and the lot is rightly void.** A rule that passes
all of 650 pieces, one of 13,393 px among them, tests nothing. It was seen before a card or a weight was
looked at. So a new lot by the same seed is no second try.

**1. The rule is right, with two additions.** One depth by `sharpest`, 9 in 10 px within 3 planes of its
median, and on the beetle that median within 3 planes of the kept map. The two fail in different ways:
the map smooths a step away, and `sharpest` can name a glint's disc. Both must agree, and then the eye.

> "The 9 in 10 are of ALL px of the piece. A px where `sharpest` has no word counts as not within. The
> ten quiet places go by the same rule. (Two of the ten drawn have a word on 21 and 39 px in 100 only.)
> On the scarab the depth map of its own whole render stands in for the kept map, if there is one and
> leave to read it. If not, the eye alone catches a wrong plane there, and the result says so."

**2. Where the two disagree, the place is a group of its own.** It is not in the lot and not silently
gone: these are the places beside steps and glints, where the story is hardest. So there are three
groups: *one depth*, *no one depth*, *two answers*. Each is counted over all pieces, by number, by
falling px and by colour sort.

**3. Half of the falling px lie outside the lot, and that changes the sentence:**

> "At places with one sharp depth, which hold about half of the falling px in this window, 8 of 10 by
> lot come back. Of the other half this says nothing."

The share is counted anew under the rule above and will be somewhat smaller. "The cause of the fall" is
not said without that half sentence. The other half can be asked with no fold more, if it is drawn by px
and not by piece. For a large piece may have many depths and still have one at each spot:

> "Five px by lot from all falling px of the other two groups, 100 px apart. The place is the disc of 8
> px round each, with the depth that `sharpest` gives in that disc by the same rule. A px without one is
> passed over and counted. They get cards and are run with the rest. They stand in the place of the
> five passed-over pieces of section 6. No bar. If 4 of 5 or more come back, it may be added: 'and at so
> many of five by lot in the other half'. If fewer, that is told in the same sentence as the 8 of 10."

**4. The cards serve, with three changes.**

- *The middle must not be told.* Seven planes in their order, with the one in question in the middle,
  ask for a yes. The planes are laid by lot under letters, and the holder says which is sharpest at the
  mark, or "none", or "cannot tell". The place stands if he names the plane itself or one of the three
  on either side of it.
- *The small row is 200 px round at full size,* with 20, 8 and 3 on each side. In a tighter cut a glint's
  disc looks like plain ground. It is laid by lot too. All planes of a card have one tone.
- *Three cards must be refused:* places where the plane in question is known to be a glint's disc, (ii)
  with plane 12 among them, laid among the others by lot. If the holder lets one stand, the eye check
  did not work and no weight is looked at.

Three reserves of each sort are enough. If the redder run out, the greener fill up, as the page has it.

Python by hand: none; calls of the bench: none.

## 8. The eye check that stopped, ruled on the coordinator's account of c4cd89f69

I opened neither the cards nor the key nor the answers, and ran nothing.

**1. New cards, and the 21 answers stay uncounted.** The line said that a trap which stands stops the
check. That the trap was perhaps no trap was seen afterwards, by the author. To count now would be to
choose the reading that lets the work go on. A new reader costs little. Part of the fault is mine: I
asked for places "known to be a glint's disc" and did not say who had to know it, nor how. The old
answers are opened after the new ones are counted, and then only to tell how often the two agree.

**2. Six traps, of two kinds, fixed before they are drawn.**

> "**Four hard ones.** The place has a depth of its own on which the map and `sharpest` agree. The plane
> in question is 8 or 20 off it, and a glint's soft disc or rim lies over the place in that plane. So the
> right plane is among the seven, and the answer is a letter and not 'none'. At least two of the four
> are 8 off. **Two easy ones,** like the two that worked: no plane of the seven is sharp.
>
> In all six the glint is found sharp at least 8 planes away from the plane in question. Their light at
> the mark is within the range of the other 21 places, so that no trap shows by its brightness. They lie
> 100 px or more from each of the 21.
>
> **Looked at first.** Twelve are drawn by the rule, eight hard and four easy, in an order by lot.
> Somebody who is neither the author nor the reader writes down for each whether the plane in question
> is out of focus at the mark, and for the hard ones which plane is sharp. The first four and the first
> two that pass are taken. How many failed is told.
>
> **Bar.** In none of the six does the reader name the plane in question or one of the three on either
> side. In three of the four hard ones or more he names the sharp plane. Else the eye check did not work.
>
> **No third deck.** If this one fails, the sharp planes cannot be vouched for here, and part 4 ends
> with step 0 and that sentence."

The 21 places are the same ones, with new letters, numbers and order. The reader is told that some cards
may have no sharp plane, and not how many, nor that there are traps. The lane knows of one reserve
that it stood. That is told and does no harm, as the new answer alone counts.

**3. The place of card-13 is a finding, and a small one.** If the second looker agrees that plane 17 is
sharp there:

> "At one place, 5247, 3063, the kept map passes over a near thing that `sharpest` finds. So where the two
> disagree `sharpest` is not always the one that is wrong. Seen after the fact, at one place that was
> picked by a sign."

It changes no group and no count. It bears out that *two answers* must be a group of its own, for true
near things are in it. It also touches the kept map: other lanes took their sharp shots from it. At such
a place their "sharp pair" shows what lies behind. That is a note for them, and nothing is counted anew
for one place.

**4. The program of step 1 may be tried on made stacks now.** No plane, weight or place of a real window
is read. Two made stacks, not one, for a program that always says yes would pass the first:

> "One where a bright thing far off in depth makes the fall: it must come back, and both controls must
> not bring it back. One where the fall is made by a plane within 8 of the sharp pair: the word must be
> 'another cause'. The same road with green in red's place gives the engine's own weights to the bit. The
> program is committed after that and before a real weight is read."

**5. The choice by red may run in the same process and be sealed.** A hash shows that a file was not
changed. It does not show that nobody read it. So:

> 1. "The program that counts step 3 is committed before the run.
> 2. Step 1's figures are written out in full before the choice by red begins. If that then stops, step 1
>    stands.
> 3. Of the red the run prints only this: written, so many bytes, its SHA-256, and whether the check to
>    the bit was met. No figure, no picture, no word of how it came out.
> 4. The hash is committed at once. The file goes to the coordinator, and the lane keeps no copy.
> 5. It is opened when the verdict on step 1 is committed, the hash is told again, and the committed
>    program counts it."

That the lane did not look remains its word, and the record says so. The harm would be small in any
case, since the bars of both steps are fixed and nothing in step 1 is left to choose.

Python by hand: none; calls of the bench: none.

## 9. The order of the words in step 1, read at 3d3da2eae

Read: the last part of `pass-lines-4.md`. The program itself is not committed yet, so I have not read
it. Nothing run. The second eye check holds, with its limits as the lane tells them.

**1. The new order is right for a plain no, and one thing must stand before it.** The controls guard a
yes. Where the far planes out bring back under 5 of 10, no control can turn that round. But if the tool
itself harms, no word holds, a no as little as a yes. In this order, the first that is met:

> | Met | Word |
> | --- | --- |
> | the account does not add up, green once more does not give the weights to the bit, or a quiet place moves | "cannot tell" |
> | far planes out bring back under 5 of 10 | "not the far planes" |
> | they bring back 5 or more, and the near planes out bring back 3 or more | "cannot tell" |
> | they bring back 5 or more, and the far planes hold under half of the missing light | "cannot tell": the two contradict each other |
> | they bring back 5 or more, and the wrong depth brings back 3 or more | "not told apart", see 2 |
> | 5 to 7 | "part of the cause" |
> | 8 or more | "holds" |

The fourth row changes my own table, which said "another cause" there. It is the case where that word
would have been wrong. Neither this nor any other row makes a "holds" that was none before.

*Place by place:* where a control brings the light back, that is told beside the place. The bars are
of the ten, as before.

**2. The control at a wrong depth is weaker than I made it, and that is my fault.** It leaves in one
stretch of planes, only the wrong one. Planes that lie close together in depth agree with each other,
and their sum may not fall at all. Where their light is not far from the pair's, it "comes back", though
the far planes ARE at fault in the full merge. (ARGUED.) The first stack does not show it, for there the
wrong planes hold the glint. So on the beetle this control may go over its bar for a harmless reason.
The bar is not moved. What is said then is fixed now:

> "Not told apart. The fall is away when the merge keeps to one stretch of depth, the right one or a
> wrong one. So it comes of joining planes that lie far apart. That it is the planes far from the SHARP
> one is not shown."

With far planes out at under 5 and the wrong depth at 8 or more, the word is "not the far planes", and
it may be added: "planes within 8 of the sharp one bear it".

**3. Eight is not the wrong distance, but it is only a distance.** It came from an older lane and was
fixed before any weight. It stays the one with the bar. Told beside it, with no bar, and never put in its
place afterwards: the same taking out with *far* as over 3 and as over 16. Then a no at 8 can be read. If
3 brings the light back and 8 does not, the planes 4 to 8 off bear it.

**4. What the no may be said to mean.** "Another cause" says too much, for the cause may be the same
one at a shorter distance. So the word is "not the far planes":

> "At these ten places the planes over 8 from the sharp one do not make the fall by themselves. That
> does not clear the glints. On a drawn stack a blurred glint makes such a fall from planes within 8 of
> the sharp one as well, since the edge of its disc stands at another px in each of them. Which of the
> near planes, and by what light, is not shown."

**5. Yes, the stacks must give their words on the final program, and there are three.** The drawing was
changed twice until the first stack said "holds". That is told, and it is right to tell it. But the
drawings that were left behind are the ones with the edge that true discs have. So one of them comes
back as the third:

> "On the program as committed, before a real weight: the far glint gives 'holds'; the glint 6 planes off
> gives 'not the far planes'; and the first drawing, with hard-edged discs, does not give 'holds', or the
> record says why it rightly does. The first two are asked. The third is told, and its word is written
> down before the beetle is run. If the program is changed after that, all three are run again."

With that the beetle may run. No further word of mine is needed if the three come out so.

Python by hand: none; calls of the bench: none.

## 10. Step 1 on the beetle, read at 8d5c82c59

Read: part 4 of `results.md`, `told/4-step1-beetle.txt`, `step1.py`. No fold. One more small look at
folds that the lane already has: [kept-arms-at-the-places.py](probes/kept-arms-at-the-places.py), [what
it said](probes/kept-arms-at-the-places.txt). Its first run took a wrong piece at 4754, 4866; that is
put right and marked in the program.

**1. Part 4 ends here, with "cannot tell".** The program does what the page says, and the row was fixed
before. The ten places are spent. "Not the far planes" is not said either.

**2. A sentence of mine must go, and the lane has pasted it.** In section 2, point 5, I let stand that
the second read could not give back what lies over 16 px, "even with its mask at 1". That does not
follow. The lane now has two splits of the same missing light at row 1, green, in DN:

| Size, px | 2 | 4 | 8 | 16 | 32 | 64 and up |
| --- | --- | --- | --- | --- | --- | --- |
| The missing light, split afterwards (`clamp-and-fall.md`) | 34 | 87 | 34 | 204 | 170 | 95 |
| The merge's own sizes that caused it (`step1`) | 150 | 302 | 84 | -5 | -1 | 1 |

One is a middle and the other a mean, and that explains little of it. A size that is put together from
several planes no longer adds up to nothing over its surroundings. So a fault made at 4 px leaves a dark
patch, and a patch splits as broad light (DERIVED). **The second read makes 2 to 16 px anew, and at row 1
that is where all of the fault is made.** For (ii) nobody has made the second kind of split. In the
place of the last sentences of part 2's opening, and of the like in `clamp-and-fall.md`:

> "Over half of the light that is missing at (ii) is broad, over 16 px. That tells how wide the dark
> patch is, and not at which of the merge's sizes the fault was made. At 5274, 3954 the missing light is
> as broad, and the merge made the fault at 2 to 8 px. So whether the second read could give it back at
> (ii) is not shown. An earlier form of this page said that it could not."

**3. What may be told of (a), (b) and (c).** To the record and to other lanes. Nothing to the owner, and
no line in the synthesis. Every one begins: "Seen after the word, at ten places on one animal, no bar."

> (a) "Neither of the two quiet places that moved ends farther from the sharp pair by over 1 in 100 in
> any colour."
>
> (b) "At four places the far planes hold 64 to 100 in 100 of the missing green, at six under 30." **Not
> to be said: "there planes some 2 to 9 off make it".** With all planes over 3 off taken out, those six
> get back 14 to 87 in 100 of the green, and five of them under half. When one such plane goes, the next
> one does the same. So it is not a matter of a certain distance.
>
> (c) "At eight of ten three quarters or more of the missing green is made at the merge's 2 and 4 px."

*Beside the older records* (c) is no surprise and no contradiction. "The old lead is not seen" would
read like one. In its place:

> "The older lanes showed the large sizes to be at fault in merges without the haze rule. `qf-pitfloor` 14
> says that the rule mends those and leaves 4 px. Here the rule is on, and at eight of ten places the
> fault is at 2 and 4 px. That fits. At one place, 3560, 3034, the large sizes still come from planes
> some 45 off, with the rule on: no plane there has enough evidence for it to act."

**4. The quiet bar was badly made, and it was mine.** It asked that nothing moves. But a quiet place was
only one where the sum does not run out of the range. The far planes may lay haze on it, and to take
them out is then right. It stays for this part. Next time:

> "A quiet place is harmed if in any colour it ends farther from the pair than before, by over 2 in 100
> of the pair's light. How far it moves from today's sum is told. The check must be able to fail: with
> the near planes out, at least five of ten are harmed. And since the pair is itself one of the near
> planes, this leans to them. So a place with one depth that an eye has vouched for is asked, as for the
> lot."

**5. No next look of that kind. Stop here.** Four reasons:

- *It is known.* `qf-pitfloor` 14 has the mechanism at these sizes: each size takes the plane with the
  deepest dark lobe, each lobe comes from another plane, and nothing brings the light back. It has a
  form against it as well.
- *The question is cut wrongly.* See (b): "3 to 10 off" is not where the fault ends.
- *The places are mostly not where the picture loses.* This is the second fault of mine: my pilot chose
  pieces where the SUM falls, and the clamp mends most of that. After the clamp seven of the ten lack 9
  to 13 in 100 of the pair's green, on 22 to 96 px. Of all 659 pieces 159 lack over a fifth. At the three
  of the ten that lack over a fifth the far planes hold 64, 97 and 100 in 100. (MEASURED by me, after the
  fact, three places.)
- *What it would change is already on the shelf.* The second read makes these sizes anew. Of the 159 it
  brings 23 back whole and leaves 74 still lacking over a fifth; with the haze rule from 4 px as well, 31
  and 66. At the pink blot it gives back 18 in 100 of the green. A cause would not make that better by
  itself, and no eye has asked for it.

**If anything goes on, it is a look and no cause, and it needs no fold.** The 66 pieces that still lack
over a fifth with everything on are in a fold that the lane has, and that fold has been through the
finish. Twenty of them by lot, the finished px beside the two sharp shots, with ten places where nothing
is lacking and two readers who know nothing. *Bar:* both name something darker or wrong in colour, at
one time, at 5 of the 20 or more, and at 1 of the ten others at the most. If not, the matter is closed
for the picture. If so, those places are the lot for any later work, and rule 57 has its first piece. I
do not press for it.

**6. The last sentence of the record:**

> "Why the sum of one colour falls under every plane is not told by this part. By its lines it cannot be
> told whether the planes over 8 from the sharp one make it: the check of the tool failed, on a bar that
> was badly made. What was seen afterwards agrees with what older lanes had shown. The question is laid
> down here. It is taken up again only if an eye finds such places in a finished picture."

The scarab stays unopened, the choice by red unmade, and three folds unused. The step 1 program and its
three drawn stacks are worth keeping: the split by the merge's own sizes and planes is the tool that part
2 lacked.

Python by hand: 63 lines; calls of the bench: none. The program ran for 2 seconds; its first run had one
wrong place, its second is the one told.

## 11. The last look: its lines, read at 67be207e6 before any answer is counted

I have seen no card, no key and no answer. The words of `pass-lines-5.md` at 1180ded4a and at 67be207e6
are the same, one by one, with the line ends left out of it (VERIFIED). Nothing else was run.

**1. The lines are my bar, with one reading that is the lane's, and it stands.** I wrote "both name
something at 5 of the 20". That can mean the same five, or five each. The lane took "each names 5", and
fixed it before the lot. My words allow it, so the word "it shows" goes by that. But five each at
different places would be no lot for later work. So this is fixed now, beside the bar and not in it:

> "It is told how many of the 20 both name. Rule 57 has its first piece, and later work has its places,
> only if both name three or more of the same ones. With fewer the sentence is: 'each reader names some,
> and not the same ones'."

What the lane has added is no change of the bar: the void rule, the 15 px, the place off the middle, and
the finished file in the place of the fold. The file is the better one, for rule 57 asks for a finished
picture.

**2. The check at 4539, 3147 stands, and the bar stays at three of four.** The question asks for "darker
OR of another colour", and readers named that place before for its teal, at full size. So a careful reader
can name it. Who passes it by must catch the other three. That is just what "three of the three others"
would ask of him, and who does name it may miss one. So the bar as it is, is nowhere the harder one. The
worst it can do is to make a reader void, which costs a fresh person and gives no false word. Told: which
of the four each reader missed.

**3. The chosen picture's squares.** The count may be told, and this with it:

> "Of the 20 places the readers name so many in the newer picture and so many in the chosen one. The
> places were picked because the newer one lacks light there. So this is no comparison of the two
> pictures, and no word for either."

Two pictures on a card may also draw the reader to the worse of the two, and he may then pass the other
by. That leans to "closed". It is told.

**4. Fifty-nine, not 66, changes one sentence and no bar.** The 66 lack over a fifth in the fold. In
the finished file's own master 59 of them do. So not "66 places of the finished picture", but:

> "The 20 were drawn from 66 pieces that lack over a fifth of the green in the fold. In the master under
> the finished file 59 of the 66 do, and of the 20 so many."

The count stays out of 20. Nobody is left out afterwards. It leans a little to "closed".

**5. What "closed" may say:** "Two readers did not name enough of these places at full size. It is for
small dark places of this kind, in one part of one animal." It does not say that the merge loses nothing
there, nor that no eye could see it. And a reader who has five or more of the 20 and two of the ten is
"closed" by the bar; that is told with it, for with three marks a picture one or two hits come by chance.

The key may be opened when both have handed in.

Python by hand: none; calls of the bench: none.

## 12. The last look counted again, and the record as a whole, read at 6ad59b908

By a few lines of my own, from the two readers' words and the key: [last-look-again.py](probes/last-look-again.py),
[what it said](probes/last-look-again.txt). No picture was opened.

**1. My count agrees: closed.** (MEASURED.) Of the 20 in the newer picture at full size 0 and 0; at 3
times too 1 and 2; of the ten 0 and 0; the checks 3 and 4 of four, at full size 2 and 3; the chosen
picture 1 and 1 of the 20, both 3671, 3786. The readers named 103 and 104 things.

*Chance:* the lane held the answers to the next card alone and got 0. Held to all 33 other cards in turn
they hit .4 and .3 of the 20 in the newer picture at full size. So 0 is no less than chance gives, and
no more.

**2. It is a firm nothing for one thing and a weak one for another.** Firm, for the readers were not
blind and did not name at random. In the newer picture they named 33 different things, and 23 of them
both named, neither knowing of the other. In the chosen one it is 52 of 74. They saw what there was to
see, and these places were not among it. Weak for plain darkness: a disc of 17 px with .3 of its green
was named by neither at full size, and most of what they named is flat, lighter or of another colour. So
the sentence stays at "not named at full size" and does not become "not there".

**3. "Void at full size alone" does not touch the verdict.** That 3 times is enough for a check was
fixed before. And "it shows" asks for both readers. With 0 of 20 from each, no rule for the checks could
have given it. At the worst the word would be "cannot tell".

**4. The things they did name are worth a list, and it is made.** It stands in the probe's output, in px
of the upright merge, good to some 10 px. By both readers at full size:

| | Things | Which |
| --- | --- | --- |
| The newer picture | 5 | the pink blot; the dark disc that was put in; and three that I do not find in the record of `qf-strayplanes`: **5075, 4414**, a teal streak; **3994, 2877**, a flat teal patch; **3548, 3876**, a dull green patch |
| The chosen picture | 27 | mostly flat teal, green and grey patches where grains were, and orange pieces turned red |

At the first and the third of the three the chosen picture has the like, so they are no work of the
second read alone.

> "Seen after the count, for no line: on these 34 squares both readers found the same fault at full size
> at 27 places in the chosen picture and at 5 in the newer one, one of them put in by the lane. The
> squares were not chosen to compare the two. It agrees with what readers of pairs found before, that
> the newer one is nearer to the shots. It says nothing of the hard places that lie outside these
> squares."

It is a list for a picture lane, with the shots to hand. It is no order to mend 27 places.

**5. For the owner of the pictures,** if anything is said at all:

> "Two people who knew nothing of it looked at twenty small spots where the numbers said that the newer
> beetle picture is too dark. At full size neither of them named one. There is nothing to decide."

"The newer" and not "your picture": I know of no word of his that chose it. The 27 and 5 are not for him
as a finding.

**6. The record may go to main with these sections as its review, after five small changes.** Two of
them mend words that came from me.

- *The heading of the last look says too much.* At 3 times three answers did hit. "Closed for the
  picture: **at full size** no reader named one of the twenty places in the newer picture". The same two
  words belong in "the readers name none in the newer picture and one in the chosen one".
- *Part 2: "At 5274, 3954 the missing light is as broad".* That was mine and is not right: two fifths of
  it lie over 16 px there, for 65 to 88 in 100 at (ii). "At 5274, 3954 the missing light is broad too,
  three quarters of it from 16 px on, and the merge made the fault at 2 to 8 px."
- *`clamp-and-fall.md`, "What would settle it", the four points.* They are overtaken, and "as many others
  by lot" is no control. In their place: "Part 4 asked this and could not tell; the last look then closed
  it for the picture ([results.md](results.md)). The split by the merge's own sizes and planes is in
  `step1.py`."
- *The row "By chance":* ".4 and .3 of the 20, over all 33 other cards (the reader's count); 0 and 0 on
  the next card".
- *The first paragraph:* the second reader read part 4 and the last look too.

Both papers of the readers and their probes go along, for the record names them. The lane's branch
touches no file outside its own folder. Nothing here asks for an engine change, a default, or a line in
the synthesis.

Python by hand: 56 lines; calls of the bench: none. It ran in under a second; the first start stopped at
a line of a reader's that was no answer, and gave no figure.
