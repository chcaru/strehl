# Fine detail in red or blue alone, asked of real animals: pass lines

Second form, as their reader asked (`reviews/lines-read.md` at f10baf755). Written before any window of a
real animal was read by this lane, but for its list of settings. The first form is f8d9a775b. A line that
fails stays failed in the record, and none is loosened after a number was seen. **The lines are closed.
Its second and third sections, 2840531f0 and 43b8ba49d, are in them.**

The question: does the merge lose fine detail that lies in red or in blue alone, on real animals, and
would a finished picture show the gain if it did not? "It hardly happens" is a whole answer. If the count
says so, part 4 is not taken to an animal.

## What there is to ask, and what there is not

Six kept windows, but **three animals**: the black jewel beetle, the green scarab (three places, added
into one) and the dragonfly. The ledger's row says four. The black jewel beetle has two windows of one
place. The clean one counts; the older one is told beside it and never added.

**A trap that is known before the start.** The 115 mended places were named by `lost`, and `lost` looks
for drawing in green alone (`scripts/bench/lost.py` 172 and 194). So they are places where GREEN was
lost, and a place with no green in it could hardly be among them. **Part 3 answers a narrower question:
how many of the places mended by hand ALSO hold red or blue detail that was lost. A small count in part
3 does not say "it hardly happens"; only part 2 can say that.**

## The words, fixed

**Light** is bent so that the noise of one shot is 1 everywhere: `detail.steady`, with the window's own
two numbers, dark and slope. Windows that keep no such numbers get them from their own `variance`, by a
straight line on light. No noise is estimated from the picture.

**Fine detail** is `detail.band`: what a blur of 1 px leaves and one of 2 px takes away. `lost` and
`why` use the same. It is blind to what is finer than about 3 px, and that is told with every number.

**The noise of a colour** in that band is the one model times the grain of a placed plane in that
colour, .8, .6 and .75 of one pixel's, soft by .35 px. The bench holds these numbers (`judge.GRAIN`);
none is made here.

**A cell** is 16 x 16 px. **The strength** `t` of a colour in a plane is the product of that plane's
fine detail with the next plane's, meaned over the cell, over the noise of that colour. Two shots do not
share their noise, so noise alone reads 0. That holds below .70 of full scale only (see "bright"). **The
sharpest shot of a colour** is the pair of neighbours with the greatest `t`; each colour has its own.

**Kept** is the slope of the merge's fine detail on that of the sharp shot, colour by colour: 1 is all
of it, 0 none. The sharp shot is the one of the pair that has more, and the model's noise is taken off
its energy below the line. A merge that takes that very shot whole reads up to 1 + 1/t, for it has the
shot's noise too. The control in the same bins of `t` bears the same error. The merge is `whole`, before
the glint layer and the restoration. Over many cells the sum is taken above and below the line, and the
median cell is told beside it.

**A cell is asked** in a colour when its `t` is 4 or more, when it lies 8 px or more from the edge of
what was kept, and when none of these three takes it out:

- **Bright.** A cell is not asked, in any colour, when in either plane of its sharp pair any colour of
  any px in it or within 10 px of it is over .70 of full scale. Nor is its green called weak when that
  is so in a plane within 8 of the pair. Such cells are counted apart as "bright", with their share of
  the cells with drawing. (From .75 on a plane holds a shorter exposure, of far less light, and two
  neighbours can share it. And green is the first to clip.) If "bright" is over a quarter of the cells
  with drawing on an animal, neither word of part 2 may be said of that animal.
- **Does not rise with focus.** Its best `t` is under 3 times the median of all planes more than 12 away.
- **The sensor's.** A cell that is asked is asked again at the same place of the SENSOR, by the window's
  own placements, in the planes more than 12 away: where the median there is over a third of its best
  `t`, it is the sensor's and is counted apart. Where the sensor's place moves by less than one cell
  over those planes, the test before does.

A cell with no colour at 4 has no sharp shot: "nothing to keep".

**Green is weak** when its `t` is under 1 in every plane within 8 of that colour's sharp one. The 1 is
the engine's own: its gate is 2, which is noise 1 and detail 1. The kinds:

| Kind | Green near that plane | Green in any plane |
| --- | --- | --- |
| **alone** | under 1 | under 4 |
| **another depth** | under 1 | 4 or more: green is sharp in a plane more than 8 away |
| **little green** | 1 to 4 | any |
| **with green** | 4 or more | any |

**The kind asked for is "alone" by itself.** "Another depth" has its own row and its own sentence, and is
never added: there two things lie in one cell, and no choice of one plane for all colours keeps both.
Beside "little green" stands what grey drawing would read: by the grains and the beetle's white balance
a red of 4 goes with a green of about 13, and a blue of 4 with about 16. So "little green" too is detail
with much more colour than light, and what was kept of it is told as plainly as of "alone".

**The control** is the green of cells where green's own `t` is 4 or more, in the same bins of `t`: 4 to
8, 8 to 16, 16 and over. As a ladder and no verdict all is told once more with 2 and with 8 in the place
of the 4, and once more with cells of 8 px, for a red hair beside a green scale in one cell of 16 px is
named "with green".

**The camera's filled blue rows.** About one blue row in six is not read but worked out by the camera
from the blue about it. They cannot be left out: nearly every cell has one, and the band carries each
some 4 px up and down. So blue is told twice: as it is, and with every filled row in every plane
replaced by the straight line between the blue rows that were read above and below it, before anything
else is done. A cell is "blue" in "it happens" only if it is asked in both.

- It is done on the laid rows: a laid row that reads a tenth or more of its blue from a filled one goes
  on the straight line between the nearest laid rows that do not. Where blue lies against green is what
  each animal's whole render measured on top of the lens profile. For the dragonfly that is
  `(205.6e-6 - 145.128e-6, .22418)`. The doubt is .05 of a row for all three animals: a row is marked if
  it reads a filled one anywhere within it. The .05 is the reader's allowance and not a measured number.
  As a check, the count of blue is told once more with .25. If "alone" in blue changes its word between
  the two, blue has no word on that animal.
- The rows that are laid straight in the sharp shot are laid straight in the merge too, the very same
  laid rows, plane by plane of the sharp shots, and then "kept" is taken. Green goes the same way.
  Proof: the sharp shot as it was written, put in the merge's place, reads in blue what it reads in
  green, 1 to 1 + 1/t, in both tellings. Must fail: with only the shot straightened the same input is
  told beside it, and its distance from 1 is the error that this line takes away.
- Which way the straight rows move `t` is read from green, with the same rows laid straight, and not
  assumed. The noise of a plane with straight rows is made noise put through the same step, not the old
  unit.
- In the blue cells that are asked, the shared energy of rows fed by a filled row is told against that
  of rows of the same rest of six that were read: if it is not .9 to 1.1, that is said beside every
  number of blue. "Kept" in blue is the blindest of all: a merge that takes over a shot's wrong row is
  praised for it. A merge that is a mean of many planes still holds a little of the other planes'
  filled rows. That is the merge's own doing, and is rightly counted.

## 1. The measure is proved first, on scenes whose truth is known

The scene is that of `tb-arrays` (`arrays/colours.py`, head b121455b0), seed 1. Its bench is taken out of
git into the lane's scratch. The branch is not checked out.

- a. Red alone and blue alone: kept is within .05 of what that scene's own truth gives for the same
  band. Green alone: .95 to 1.05. On the card's fold. Asked also at the strengths of part 4's scene, `t`
  of 6, 12, 24 and 100, with the grains .8, .6 and .75, and told by bin.
- b. The cells inside the tiles: at least 90 in 100 of the red and of the blue ones are named "alone",
  and **none** of the green ones.
- c. Flat ground with noise, three colours, 12 planes and 180: at most 1 cell in 1,000 has a `t` of 4,
  and at most 1 in 100 a green `t` of 1.
- d. A false light in one colour at one site of the sensor, in all planes, 20 of them, drawn twice: at
  rest, and moving by 2 px a plane. None is asked in either. With the old test alone, that of rising,
  the second must fail.
- e. **It must read otherwise when the merge is otherwise**: the sharp plane in the merge's place reads
  .95 to 1.10 in every tile; the average of all planes reads within .05 of the truth's figure for it,
  green too; the sharp plane blurred by 1.2 px is under .8.
- f. The scene's own ladder of green, 0 to 1, is run, and `t` of green is told beside what was kept. No
  line hangs on it.
- g. One patch where green alone is cut off at white, and one where two neighbours hold the same noise,
  20 times too strong in its variance. Without the line for bright cells both are named "alone"; with it
  neither is.

**On each real window, before its kinds are told:**

- h. **Its noise.** In cells with no colour at 4 the energy that two neighbours do not share, over the
  noise of the colour, is .8 to 1.25 at the median, in each colour, in three bands of light: the darkest
  third, the middle, and the brightest third below .70 of full scale. The failing input, the slope
  doubled, must fail in the brightest. A colour that fails is NOT MET there, and nothing is corrected in
  silence.
- i. **What "it hardly happens" must be able to miss.** A texture in red alone, and one in blue alone, is
  planted into the planes as they are read, in 200 cells by lot (seed 29) that have no drawing: sharp in
  a plane by lot, blurred by its distance in the others, in three strengths for the three bins. The plant
  is blurred by an even disc, 1.7 px of radius for each plane away on the black jewel beetle, .87 on the
  dragonfly, .75 on the green scarab. Its sharp depth is by lot and may lie between two planes. It is
  centred on its cell, so that the soft rim lies outside. `t` of 6, 12 and 24 is that of its best pair in
  the finished plant. At least 80 in 100 are named "alone" in the bins from 8, and the share for 4 to 8
  is told. Line i must be met at half, at once and at twice that blur, and in blue in both tellings. If
  not, "it hardly happens" may not be said of that window. Beside it: for how many planes the plant's
  `t` stays over half of its best, and the same for the window's own green control cells, at the median.
  If the two part by more than twice, the disc of that window is wrong, and is read from the green cells
  before line i is asked.
- j. And the other way: with the planes of the window in an order by lot, at most 1 cell in 1,000 is
  "alone".
- k. How far the sharp shot of red and of blue lies from green's in cells with green, at 5, 50 and 95 in
  100. If 5 or 95 is beyond 8 planes on an animal, the kinds are not told apart there, and no verdict is
  given on it.

## 2. Where it is, and what was kept

For each window: how many cells are asked, of each kind, their share of all cells and of all cells with
any colour at 4; how many are bright, do not rise, or are the sensor's; what was kept in the three bins,
beside the control and beside the average of all planes; a map. Red and blue apart, never added.

**"It happens"** is said when, on at least two of the three animals, "alone" is 1 in 100 or more of the
cells with drawing, AND the merge keeps under half of it there, AND the green control keeps .8 or more.
That must hold for red by itself, or for blue by itself in both tellings. Red has no filled rows and is
the cleaner witness. **"It hardly happens"** is said when "alone" is under 1 in 100 on at least two of
the three, in red and in blue, and line i was met there. In blue it asks the greater of the two counts.
It is said only if it holds with the cells called the sensor's put back. All else is told as it is,
without either word.

**Told beside it, for it is another loss and not this lane's question:** what is kept of red and of blue
in the cells "with green". The lens focuses the colours at different depths (facts 1413 to 1417 of the
decision record). It must not be counted as the fault asked for.

## 3. The 115 mended places

The question is the narrower one that stands at the head. Told for each place, on the merge as it was
before the mends: has it a cell with red or blue at 4 of which under half was kept, whatever green does;
and is it **of the kind asked for**, half or more of its cells with any colour at 4, the middle inside
its circle, or **partly**, a quarter or more.

**The twin**: 115 circles of the same sizes drawn by lot (seed 29) in the same window, none in a mended
one. The twin's circles are drawn among circles that hold as many cells with a colour at 4 as the mended
place does, by a fifth more or less. A mended place with no such cell is counted apart, not as a no.
"The cause may be at the source" is said only if 1 in 4 of the 115 is of the kind and that is twice the
twin's share.

## 4. The trial: planes chosen by all three colours

No engine is changed. The merge of `replay` is made in numpy over a cut of a kept window, and three
rules go into it, each with the engine's own numbers, sizes, gate and tests:

- **today**: green alone. Must give the whole render's merge back: 99 in 100 of the values within .02
  steps and none over .5, which is `replay`'s own line, 384 px or more from the edge of the cut.
- **strongest**: at each size the evidence is that of the colour that stands farthest over its own
  noise, and a size chooses planes when the tests let any one colour choose.
- **sum**: the evidence is the mean of the three, each over its own noise. The tests are the same as in
  "strongest".

Red and blue are read at the same two px of each four as green is. Their noise is green's times the
square of the grains above. The weights are one set for all three colours in each rule.

### The twin that decides: noise that elects itself

The engine's reason for green alone stands beside the line that does it: "Selecting on green only is
what keeps chroma noise out of the decision" (`merge_cmd.rs` 9334 to 9338). So this is built first,
counted first and told first, before any animal is counted.

- a. **The noise is made first and chosen by afterwards.** On the drawn scene it is the merge less the
  merge of the planes without noise by the same weights. On an animal: in cells with no colour at 2,
  every plane is replaced by its own light blurred at 8 px, plus made noise of the model and the grains;
  it is chosen and merged by the rule under test; the noise is that merge less the merge of the blurred
  light by the same weights. At most 1.10 of today's, in red, green and blue, and in red less green and
  blue less green after the white balance; in the fine band, and in a coarse one (a blur of 4 px less
  one of 16); at the median cell AND at the 99th of 100. **Must fail**: "strongest" with red's noise
  given to it as half of what it is. If that reads under 1.10, the line is blind and the trial has no
  verdict.
- b. Flat cells within 32 px of drawing are told apart from the rest. The rest is held against today's
  at the same place. Those beside red or blue drawing are held against today's noise beside GREEN
  drawing of the same `t`. At most 1.10 in both.
- Told: how many flat cells open the gate at each size, today's against the trial's.

### Which rule goes to an animal is settled on the drawn scene alone

The scene that chooses has the grains .8, .6, .75, soft by .35 px, and red alone, green alone and blue
alone at a `t` of 6, 12, 24 and 100. It is run at .37, .43 and .86 px a plane. A rule goes on only if it
meets every line at all three: noise a and b; what is kept, .90 of red and blue at 24 and 100 and .98 of
what today's keeps of green at all four; and the two hard tiles below. Of those that do, the one whose
worst step at `t` 6 and 12, over all three blurs together, keeps more. That one rule goes to every
animal, never one rule for each. If the order of the two differs between the blurs, that is told. If no
rule meets every line at all three, the trial ends there, and no cut of an animal is merged.

Two more tiles. Green at a `t` of 6 under red and blue with no detail and the light three times as
strong. And one drawing in all three colours whose red is sharp before its green: two planes before at
.37 and .43, and one plane at .86. In both, green keeps at least .98 of what today's rule keeps.

### On the animals

**The cuts.** Each window has two cuts of 1,792 px, of which the middle 1,024 px are judged, 384 px off
each cut edge: the one that holds the most cells of the kind asked for, and one by lot (seed 29) among
those that overlap it by under a half. The gain is told for the two kinds of cut apart, for the first was
picked where there is most to gain.

**The share that noise adds is taken off in every arm**: made noise is sent through that arm's weights,
and its product with the same made noise of the sharp shot, over the noise, is subtracted above the
line. The gain is told before and after, and the verdict is after, in the bins 8 to 16 and 16 and over
each by itself. If one of the two bins has under 30 cells, the other decides alone. If both have, that
animal has no verdict on the gain, which is told as such and never as "no gain". **Must fail**: a red
with nothing in it but noise, where one plane is taken by force, shows a gain before and none after.

**A gain** is: at the kind asked for, kept rises by .20 or more, on at least two animals, in the colour
that is claimed, with lines a and b met. Its other twins, on the same cuts, each a line of its own:

- c. The control: in cells with green at 4, kept falls by no more than .02 in any colour, asked in the
  three bins of `t` and not over all cells together.
- d. Places that get worse: cells where any asked colour falls by .20 or more are no more than 1 in 4 of
  those where one rises by as much. Both are told, with a map.
- e. Fringes at edges: in cells with green at 4, the fine detail of red less green and of blue less
  green, held against that of green's own sharp pair: what is left over is at most 1.05 of today's. Red
  is the verdict, and blue is told both ways, for its reference shot holds filled rows too.
- f. The filled rows. Both rules are run on the cut as it is and with the filled rows laid straight. The
  difference of the two merges in blue, in the fine band, is at most 1.10 of today's.

**Must fail**: the same trial with the planes shuffled by lot before they are chosen by must not show
the gain. **A second shuffle**: green's evidence in its true order, that of red and blue by lot. It must
show no gain, and its noise is told: it is what chance in two more colours costs.

## 5. What the finish costs

At the same cells, the same measure. Three things are told apart: the merge; the merge with its red and
blue rebuilt from green plus their difference smoothed at 1 px, the finish's own sentence
(`colour-carry.rs`, `smooth_chroma`) in numpy; and the finished place itself, `finish(w,
light=w.whole)`, with and without that step (`STREHL_CARRY_RGB=raw`). In the numpy step green must lose
nothing at all: that is its failing input. What the step is for, less colour noise on flat ground, is
told beside it as its twin. The finished place is read in light in proportion, before the tone curve,
and only as the finish with the step against the finish without it. Neither is held against the shot by
a number: the restoration raises detail, and "kept" would read over 1. If the engine's switch cannot be
used on a kept window, that is said. This is a price, not a fault: the step is the default.

## 6. The sheet, and a deck only if there is a gain

Rows of the sharp shot, the merge, the trial where there is one, 96 px a side, each px a square of 4 x
4, one display for a row. **By rank**: twelve places, four of each animal, by what was lost (the root of
`t`, times 1 less what was kept, the greater of red and blue), 48 px or more apart. **By lot**: twelve
more, four of each animal, seed 29, among all cells of the kind asked for. A bright cell and one of the
sensor's is in neither. The sheet names no verdict.

A deck is made only when part 4 shows a gain and its twins a to f are told. It holds the 24 places, the
sides by lot, 12 false cards (the same picture twice, a blurred side, a planted patch), and the sharp
shot with nothing held by a finish as the reference. First question: has a side a hard edge, a patch or
a step that the shot has not? Second: which side is nearer to the shot? The key lies outside the deck's
folder. This lane starts no reader.

## What is not asked

What is finer than 3 px. What a whole picture looks like: nothing whole is rendered. Each colour with a
choice of planes of its own: that is another cure, for another loss. No number is fitted on an animal.
Nothing is proposed for the engine.

## Where the lane filled in the reader's words

Its second section (2840531f0) ruled on six places. What it changed stands in the lines above. Two are
left as the lane's own choice, and stand:

- **The sensor's place.** A cell moved by the placements touches up to four cells of another plane. The
  greatest of them is taken. That takes out more cells, not fewer; how many is told.
- **The white balance.** The window's own gains where it keeps `finish.json`; else 1.78 and 2.57 for red
  and blue, the figures for the beetle, and that is said.
