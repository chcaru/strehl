CHANGE THESE

# The pass lines of `qf-colourplanes`, read before anything is counted

Read at b29e7c89a: `pass-lines.md`, `measure.py`, `trial.py`, `scene.py`, `count.py`, and the places in
the engine that they name. Reading only: nothing was run, and no number of an animal was seen. The
question is a good one, the order of work is right, and most lines stand. Seven changes are needed
before the count (A), six before the trial (B). The words to paste are in quotes.

**The heart of it: four things besides an animal's colour can read as "red alone" or "blue alone", and
the lines as written shut out none of them for certain.** They are A1 to A4.

## A. Before a window is counted

**A1. Clipping in one colour.** The white line asks the colour that is counted, and only it
(`measure.py`, `_told`: `self.white[k, i, j, c]`; VERIFIED). Green is the first to clip under white
light, for red is raised by 1.78 and blue by 2.57 afterwards. Where green stands at its ceiling it has
no detail, and a red that is still drawn is named "alone". Must be of any colour.

**A2. The shorter exposures.** From three quarters of full scale in ANY colour, with a few px about it,
a plane holds light of a shorter exposure in all colours (`highlight-fusion.rs`, `RAMP_LO` .75;
VERIFIED). Two of the lane's assumptions end there. Its noise is that of far less light (on the black
jewel beetle about 20 times less), so the one model is wrong by as much. And one shorter exposure
serves two neighbouring planes (on the black jewel beetle 66 planes have their own and 65 borrow the
nearest one's; MEASURED, a render's log). **So two neighbours share that noise**, and the product of a
pair, which is to read 0 for noise, reads it as drawing.

> "A cell is not asked, in any colour, when in either plane of its sharp pair any colour of any px in
> it or within 10 px of it is over .70 of full scale. Nor is its green called weak when that is so in a
> plane within 8 of the pair. Such cells are counted apart as 'bright', with their share of the cells
> with drawing. Must fail: a drawn scene with one patch where green alone is cut off at white, and one
> where two neighbours hold the same noise, 20 times too strong in its variance. Without this line both
> are named 'alone'; with it neither is."

If "bright" is over a quarter of the cells with drawing on an animal, neither word may be said of that
animal.

**A3. What is fixed to the sensor.** "A hot site stands in every plane and so does not rise" is true
only if the picture does not move over the sensor. It does move, with focus: the engine's own search
for hot sites depends on it (`hot-sites.rs`, first lines; VERIFIED). In a laid cell a hot site is then
there for some planes and gone more than 12 away. It rises. Neighbours share it. And a site has one
colour. It is the perfect false "red alone". Their repair is off unless a switch asks for it. Test 1d
puts its false light at one laid place in all planes, and so proves only the easy case.

> "A cell that is asked is asked again at the same place of the SENSOR, by the window's own placements,
> in the planes more than 12 away: where the median there is over a third of its best `t`, it is the
> sensor's and is counted apart. Where the sensor's place moves by less than one cell over those
> planes, the old test does. Scene d is drawn twice: with the false light at rest, and moving by 2 px a
> plane. None is asked in either. With the old test alone the second must fail."

**A4. The camera's filled blue rows: they need not be left out, but blue may not carry the verdict
alone.** About one blue row in six is not read but worked out from the blue about it (the lane
`qf-filledrows`). In these windows it is uncured. What follows:

- They cannot be left out by cells: a filled row comes about every 12 rows, so nearly every cell of 16
  px has one. Nor by px: the band of 1 to 2 px carries each some 4 px up and down.
- The fill makes nothing out of nothing. Where blue has no detail about it, it has none (ARGUED). So it
  hardly makes "blue alone" by itself. But where there is detail it is wrong, the same in two
  neighbours, and it comes and goes with focus. The blue `t`, the sharp shot of blue and "kept" in blue
  all hold it. "Kept" is the blindest: a merge that takes over the shot's wrong row faithfully is
  praised for it.
- So yes, a second finding hides in the first. It is known, it has its own lane, and must not be
  counted here.

> "Blue is told twice: as it is, and with every filled row in every plane replaced by the straight line
> between the blue rows that were read above and below it, before anything else is done. A cell is
> 'blue' in the verdict only if it is asked in both. 'It happens' must hold for red by itself, or for
> blue by itself in both tellings. Red has no filled rows and is the cleaner witness. In the blue cells
> that are asked, the shared energy of rows fed by a filled row is told against that of rows of the
> same rest of six that were read: if it is not .9 to 1.1, that is said beside every number of blue."

The way from a laid row to the sensor's, blue's own shift in it, is in `probes/base.py` of
`impl/qf-review-filledrows` (`Place.rows`, `feeds`, `IS_FILLED`, `KIND`). Take it from there by its
commit.

**A5. "Another depth" is not the same fault, and the lines count it in.** There green is sharp, but in
another plane: two things in one cell, a hair before a plate. No choice of ONE plane for all colours
can keep both. And the words of part 2 themselves forbid counting the colours' focus as this fault. The
old record has red .67 to 1.07 frames and blue .36 to .75 before green (fact 1413), on other stacks
with other steps, so 8 planes should be ample; but that is to be seen.

> "The verdict hangs on 'alone' by itself. 'Another depth' has its own row and its own sentence, and is
> never added. Before the kinds are told: how far the sharp shot of red and of blue lies from green's
> in cells with green, at 5, 50 and 95 in 100. If 5 or 95 is beyond 8 planes on an animal, the kinds
> are not told apart there, and no verdict is given on it."

**A6. "It hardly happens" has no input that makes it fail.** It is a whole answer, so it needs one. The
drawn scene cannot serve: its textures have a `t` of about 100 in red, 190 in green and 130 in blue
(DERIVED by hand from its contrast of .12 and its noise). The bins 4 to 8 and 8 to 16, where an
animal's cells will mostly lie, are never tried.

> "In each window a texture in red alone, and one in blue alone, is planted into the planes as they are
> read, in 200 cells by lot (seed 29) that have no drawing: sharp in a plane by lot, blurred by its
> distance in the others, in three strengths for the three bins. At least 80 in 100 are named 'alone'
> in the bins from 8, and the share for 4 to 8 is told. If fewer, 'it hardly happens' may not be said
> of that window. And the other way: with the planes of the window in an order by lot, at most 1 cell
> in 1,000 is 'alone'."

**A7. Three smaller ones.**

> "The noise of each real window is asked in three bands of light, the darkest third, the middle and
> the brightest third below .70 of full scale, and not only over all quiet cells: dark ground cannot
> see a wrong slope. The failing input, the slope doubled, must fail in the brightest."

> "All of part 2 is told once more with cells of 8 px. A red hair beside a green scale in one cell of
> 16 px is named 'with green'. No line hangs on it."

> "Beside 'little green' stands what grey drawing would read: by the grains and the beetle's white
> balance a red of 4 goes with a green of about 13, and a blue of 4 with about 16. So 'little green'
> too is detail with much more colour than light, and what was kept of it is told as plainly as of
> 'alone'."

(DERIVED: 1.78 x (.8/.6)² = 3.2, and 2.57 x (.75/.6)² = 4.0.)

## B. Before the trial

**B1. The twin for noise is blind to the very fault that green alone guards against.** `Rule.drawn`
sends NEW noise through weights that were chosen by the planes' OWN noise (`trial.py`; VERIFIED). But
the harm of choosing by a noisy colour is that the plane is taken BECAUSE its noise stands high there,
and so that noise stays. New noise knows nothing of it, and the twin will read too low for "strongest"
above all. "At the median" hides the rest: false colour is a few specks, not a haze.

> "The noise is made first and chosen by afterwards. On the drawn scene it is the merge less the merge
> of the planes without noise by the same weights. On an animal: in cells with no colour at 2, every
> plane is replaced by its own light blurred at 8 px, plus made noise of the model and the grains; it
> is chosen and merged by the rule under test; the noise is that merge less the merge of the blurred
> light by the same weights. At most 1.10 of today's, in red, green and blue, and in red less green and
> blue less green after the white balance; in the fine band, and in a coarse one (a blur of 4 px less
> one of 16); at the median cell AND at the 99th of 100. Must fail: 'strongest' with red's noise given
> to it as half of what it is. If that reads under 1.10, the line is blind and the trial has no
> verdict."

**B2. Flat ground beside drawing is another thing than open ground.** The try-out has "strongest" at
1.7 times today's in the gaps. That may be no fault: beside a red drawing today's rule averages, for it
does not see it. A rule that sees it takes one plane there, as today's does beside a green one.

> "Flat cells within 32 px of drawing are told apart from the rest. The rest is held against today's at
> the same place. Those beside red or blue drawing are held against today's noise beside GREEN drawing
> of the same `t`. At most 1.10 in both."

**B3. The rule must be chosen where the two rules differ.** At a `t` of 100 both keep everything, as
the try-out shows, and the choice falls to noise alone. They part at the faint end: the mean of three
gives a red that stands alone a third of its evidence, and the gate asks for detail as strong as noise,
so near 4 "sum" may hardly open (ARGUED). The scene also has the same noise in each colour, where a
placed plane has .8, .6 and .75.

> "The scene that chooses has the grains .8, .6, .75, soft by .35 px, and red alone, green alone and
> blue alone at a `t` of 6, 12, 24 and 100. First, a rule that misses a noise line (B1, B2) on it does
> not go to an animal. Of those left, one that keeps .90 of red and blue at 24 and 100 and .98 of what
> today's keeps of green at all four. If both do, the one whose worst step at 6 and 12 keeps more. If
> none is left, the trial ends there, and no cut of an animal is merged."

This takes the place of "if neither, the one whose worst tile is best": a rule that has failed at home
should not go abroad.

**B4. The green that today's rule protects needs its own hard scene.**

> "Two more tiles. Green at a `t` of 6 under red and blue with no detail and the light three times as
> strong. And one drawing in all three colours whose red is sharp two planes before its green. In both,
> green keeps at least .98 of what today's rule keeps. On the animals twin b is asked in the three bins
> of `t` and not over all cells together, where the strong ones drown the faint."

**B5. A gain that is only the shot's noise.** The lines say it themselves: a merge that takes the very
shot reads 1 + 1/t. At a `t` of 4 that is .25 for nothing, and a gain is .20. In part 2 the green
control has the same error. In part 4 nothing takes it off, for the trial by its nature takes the shot
harder than today's rule does.

> "In part 4 the share that noise adds is taken off in every arm: made noise is sent through that arm's
> weights, and its product with the same made noise of the sharp shot, over the noise, is subtracted
> above the line. The gain is told before and after, and the verdict is after, in the bins 8 to 16 and
> 16 and over each by itself. Must fail: a red with nothing in it but noise, where one plane is taken
> by force, shows a gain before and none after."

**B6. Two more twins.**

> "e. The filled rows. Both rules are run on the cut as it is and with the filled rows laid straight
> (A4). The difference of the two merges in blue, in the fine band, is at most 1.10 of today's. In twin
> d red is the verdict, and blue is told both ways, for its reference shot holds filled rows too."

> "A second shuffle: green's evidence in its true order, that of red and blue by lot. It must show no
> gain, and its noise is told: it is what chance in two more colours costs. The shuffle of all planes
> alone is too easy to fail."

Also to be told: how many flat cells open the gate at each size, today's against the trial's. "When the
tests let any one colour choose" gives chance three tries for one.

## C. Line by line

| Line | Ruling |
| --- | --- |
| Three animals, not four; the older window told beside | stands |
| Light, fine detail, grain, cell | stand; A7 for 8 px |
| Strength `t`, a pair of neighbours | stands below .70 of full scale; A2 |
| Kept: the reference is the sharp shot, never the merge | stands in part 2; B5 in part 4 |
| Asked: 4, rises, white, edge | change: A1, A2, A3 |
| The kinds | the four stand; "the first two together" does not: A5 |
| The green control in the same bins | stands, and is the best line of the page |
| 1a, b, c, e, f | stand; 1a at the strengths of B3 as well, told by bin |
| 1d | change: A3 |
| The noise on each window | change: A7 |
| 2, "it happens" and "it hardly happens" | the numbers stand; what is counted changes: A4, A5, A6 |
| 3, the 115 places | stands, with the words below |
| 4, today's rule gives the merge back | stands |
| 4, the cuts, one by rank and one by lot, told apart | stands |
| 4, which rule goes on | change: B3 |
| 4, the gain | change: B5 |
| 4, twins a, b, d | change: B1 and B2, B4, B6 |
| 4, twin c | stands, after B5 |
| 4, must fail | stands, with the second shuffle: B6 |
| 5, the finish | stands, with the words below |
| 6, the sheet and the deck | stands; a place that A2 or A3 took out is in neither |

**For 3:** *"The twin's circles are drawn among circles that hold as many cells with a colour at 4 as
the mended place does, by a fifth more or less. A mended place with no such cell is counted apart, not
as a no."* Without it the lot falls on empty ground, and a share of nothing is compared.

**For 5:** *"The finished place is read in light in proportion, before the tone curve, and only as the
finish with the step against the finish without it. Neither is held against the shot by a number: the
restoration raises detail, and `kept` would read over 1."*

No constant is fitted on an animal, and the rule for picking places is fixed beforehand: both hold
(VERIFIED by reading). The thresholds .70, 10 px, a third, 80 in 100 and the strengths above are mine,
set with no number of an animal before me. If the drawn scenes show one to be wrong, it is changed
there and with a word in the record, before a window is counted.

## D. In which order

A1 to A3 with their failing inputs, on the drawn scene; A7's bands and A6's planting on each window;
then the count. If "alone" is "it hardly happens", part 4 need not be built up to B, and saying so is a
whole answer. What the engine's merge does to a drawn red alone stays true whatever the animals say.

Not done: nothing run, no picture looked at. Python by hand: none; calls of the bench: none. No result
to repeat.

# Second section: the six open places, read at a0f6e078d

Three stand (3, 5, 6; 3 and 6 with a sentence more). Three change (1 in what is claimed, 2, 4). Reading
only, nothing run.

**1. Laid straight on the laid rows: STANDS as a way, CHANGE the claim.** "Too low and never too high"
is not certain: detail finer than 3 px, and noise, can be folded into the band by a straight line over
some rows. Green says which way it goes. And too low is not the safe side for both words: a count that
is too low helps "it hardly happens".

> "Which way the straight rows move `t` is read from green, with the same rows laid straight, and not
> assumed. The noise of a plane with straight rows is made noise put through the same step, not the old
> unit. 'It happens' in blue asks both tellings. 'It hardly happens' in blue asks the greater of the
> two counts. Line i is met in blue in both tellings."

**2. Only the shot straightened: CHANGE.** It is not a fair bound in either direction. A merge that
took the very shot whole would be held against another picture than the one it took, and would not read
1. Where the shot's rows are wrong and the merge's are right, or the other way, the same happens. The
   loss may be told too high or too low, and nobody could say which. The reason given does not hold:
   the merge need not be rid of all filled rows. It need only go through the same step as the shot.

> "The rows that are laid straight in the sharp shot are laid straight in the merge too, the very same
> laid rows, plane by plane of the sharp shots, and then 'kept' is taken. Green goes the same way.
> Proof: the sharp shot as it was written, put in the merge's place, reads in blue what it reads in
> green, 1 to 1 + 1/t, in both tellings. Must fail: with only the shot straightened the same input is
> told beside it, and its distance from 1 is the error that this line takes away."

A merge that is a mean of many planes still holds a little of the other planes' filled rows. That is
the merge's own doing, and is rightly counted.

**3. The greatest of four cells: STANDS**, with one sentence, for taking out more cells also helps "it
hardly happens".

> "'It hardly happens' is said only if it holds with the cells called the sensor's put back."

**4. The planted texture: CHANGE the blur, the rest stands.** A blur of .2 px a plane is two to four
times gentler than this lens. The records have it, as the radius of the disc of blur; an even disc
spreads as a Gaussian of half its radius (DERIVED):

| Window | Radius of the disc, px a plane | As a Gaussian | From |
| --- | --- | --- | --- |
| black jewel beetle | 1.70 to 1.75 | .86 | MEASURED twice: `agent-toolbox-3/stack-space.md` (.851 at half size), `agent-toolbox-2/light-and-develop.md` |
| dragonfly | .87 | .43 | MEASURED: `agent-toolbox-3/stack-space.md` (.434 at half size) |
| green scarab | about .75 | about .37 | DERIVED: its drawing stays sharp for about 3.5 planes (`2026-12-specular-subject-quality-plan.md`), taken as the width at half of `t` for noise blurred by 1 px |

That the records' stacks and the kept windows are the same captures is ARGUED, from the animals and,
for two of them, the count of planes. So the number is checked on the window itself. A glint stays
small for 14 planes on that scarab: it is not drawing, and gives no number here.

> "The plant is blurred by an even disc, 1.7 px of radius for each plane away on the black jewel
> beetle, .87 on the dragonfly, .75 on the green scarab. Its sharp depth is by lot and may lie between
> two planes. It is centred on its cell, so that the soft rim lies outside. `t` of 6, 12 and 24 is that
> of its best pair in the finished plant. Line i must be met at half, at once and at twice that blur.
> Beside it: for how many planes the plant's `t` stays over half of its best, and the same for the
> window's own green control cells, at the median. If the two part by more than twice, the disc of that
> window is wrong, and is read from the green cells before line i is asked."

This is no constant carried from animal to animal: each has its own, and the window checks it.

**5. The white balance: STANDS.** Both arms are weighted alike, so a gain that is a little off hardly
moves a ratio.

**6. Under 30 cells no verdict: STANDS**, with the word for what follows.

> "If one of the two bins has under 30, the other decides alone. If both have, that animal has no
> verdict on the gain, which is told as such and never as 'no gain'."

Not done: nothing run. Python by hand: none; calls of the bench: none.

# Third section: two choices of the scripts, read at 19c1c98d6

Both change. Reading and arithmetic only, nothing run.

**1. The scene that chooses the rule, blurred by .43 px a plane: CHANGE to all three, .37, .43 and
.86.** The lens of the black jewel beetle blurs twice as fast as the middle figure, and a rule that
takes a wrong neighbour pays most there. But "the same rule must win at each" is not the right bar: two
good rules that change places by a hair would end the trial for nothing. What must hold at each blur is
the lines, not the order.

> "The scene is run at .37, .43 and .86 px a plane. A rule goes on only if it meets every line (noise a
> and b, what is kept, the two hard tiles) at all three. Of those that do, the one whose worst step at
> `t` 6 and 12, over all three blurs together, keeps more. That one rule goes to every animal, never
> one rule for each. If the order of the two differs between the blurs, that is told. If no rule meets
> every line at all three, the trial ends there."

One number of my own goes with it. I asked for a red that is sharp two planes before its green, without
a blur in mind. At .86 that is twice the distance in blur that it is at .43. The step is coarser there,
so the colours lie fewer planes apart (ARGUED).

> "In the tile whose red is sharp before its green it is two planes before at .37 and .43, and one
> plane at .86."

**2. The dragonfly's blue by the lens profile alone, with .25 of a row of doubt: CHANGE, the number is
known.** The log of its whole render has it (MEASURED by the engine, 499 of 505 tiles; it stands in
`probes/cause.py` and `third.py` of `impl/qf-review-filledrows`, though not in `base.py`, where the
lane looked): blue -145.128 ppm and a shift of +.22418 px down the rows, on top of the profile. And .25
would not have been enough. Over the rows of that window the profile alone is wrong by .46 at one end
and .10 at the other, and by more than .25 over some six tenths of it (DERIVED).

> "`BLUE['dragonfly'] = (205.6e-6 - 145.128e-6, .22418)`. The doubt is .05 of a row for all three
> animals."

The .05: the beetle's three figures (-.09 along, +.13 down, +.36 more at the side) are one fit of its
render's log and not three places that were tried. So they do not measure a doubt. What does: the fits
rest on 324 to 582 tiles that scatter by .14 to .20 px, which leaves about .01 px on the shift
(DERIVED, if the tiles are free of each other). The .05 is my allowance on top of that, and not a
measured number. A doubt of .25 would lay rows straight that never read a filled one, and make the
second telling of blue poorer for nothing. With the number known, blue need not be told at both ends of
a doubt: a row is marked if it reads a filled one anywhere within the .05. As a check, the count of
blue is told once more with .25. If "alone" in blue changes its word between the two, blue has no word
on that animal.

Not done: nothing run. Python by hand: none; calls of the bench: none.

# Fourth section: the count, and the lead in green, read at a88a6ccf5

Reading and arithmetic by hand; nothing run. The figures are the author's unless said.

## A. The count: neither word, but a plain sentence may stand

**Neither "it happens" nor "it hardly happens" is said of the three animals.** The lines were closed
before the count and I do not loosen them after it. One of the misses is my line's fault, not the
animal's: line i asked for plants "in cells that have no drawing", and should have asked for cells with
green under 1. On the beetle the plants fell on faint green and were rightly named "little green"; all
211 on ground without green were found.

What may be said, to paste:

> "The loss this lane asked about was not found. In the kept windows of three animals, in cells of 16
> px and detail of 3 to 8 px, none of 79,033 cells with fine red and none of 76,330 with fine blue had
> it without green at the same depth. Green stood under 4 beside it in 22 of them. This speaks for the
> cells that could be asked: 89 and 94 in 100 of those with drawing on the beetle and the dragonfly, 56
> on the scarab, where the rest was too bright. It does not speak for a red line beside a green one
> within 16 px, nor for animals coloured by pigment. By the lines fixed beforehand it is neither 'it
> happens' nor 'it hardly happens'. Nothing here asks for a change in how planes are chosen."

**The limit that weighs most is not the bright cells, but the size of the cell.** On these animals
nearly every cell with drawing has strong green somewhere in it (on the dragonfly 38,008 of the 40,888
cells are green controls). A red line of its own in such a cell is "with green", whatever the merge did
to it. So the zero is strong for patches of 16 px and weak for single lines.

**What would say more, in order of cost:**

1. *Ask the loss and not the kind.* From what is saved: cells where red keeps under .5 while green in
   the same cell keeps .8 or more, by the bins of `t`; the same for blue; and turned round (green under
   .5, red .8 or more) as the twin. At 16 px and at 8. That is the fault itself, and needs no word for
   green's strength.
2. *The 8 px ladder*, finished, with the same question.
3. *The part of red that green does not draw*: red's fine detail less its best multiple of green's in
   the cell, in both shots of the pair, and what the two share of it. It needs the planes read again.
   Only if 1 finds 1 in 100 or more.
4. *An animal coloured by pigment*, when a window of one is kept for another reason. No fill for this.

No more planting: on the dragonfly there is no ground for it, and that is an answer of its own.

**Two things to put right in the README.** Blue on the beetle has .818 for rows fed by a filled one
over read ones. The line asks .9 to 1.1, and else that it be said beside every number of blue; the
README does not say it. And "the older window of the beetle tells the same as the clean one" is true of
the kinds only. For green it is not: see B1.

## B. The lead: the loss is real in kind, its size on the animals is not known

**B1. The record holds a cause that the lead does not name, and it is already measured.** The two
windows of the beetle hold the same place, the same map, and the same cells to the last one (732, 1,255
and 19,419). Their merges differ:

| Green kept, beetle | `t` 4 to 8 | 8 to 16 | 16 and more |
| --- | --- | --- | --- |
| Older window, as the engine ships | .368 | .486 | .870 |
| Clean window, with the haze rule | .434 | .618 | .929 |

(MEASURED by the author, `count.txt`.) The clean window's recipe has
`STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`, the older one has nothing (VERIFIED, both
`window.json`). The program and the repair of struck sites differ too, so that the rule is the cause is
ARGUED; but it is the one switch of the merge that differs, and it acts on just these sizes. **So a
switch that exists gives back .07, .13 and .06, and on strong detail as well.** That is as much as or
more than the drawn stack promises from the noise figure (.02 to .07). The mechanism: beside something
strong, the coarser sizes of a faint place are taken from the strong thing's plane.

It follows that the lead's table mixes two merges. The beetle's column has the rule on, and so has one
of the scarab's three places; the dragonfly and the other two places have it off. ".43, .31, .32" is
not three animals under one merge.

**B2. What would a perfect merge keep on this measure?** Nobody has measured it at 131 planes. By hand
(DERIVED): about **.90 to .95 at 4 to 8, and .95 to .97 at 8 to 16**, if the shot is the right one. The
noise is taken off below the line, so it does not read as detail. What is left of it: it is taken off a
fifth too small (.2 of 6), and the best of many pairs, and the stronger of the two, picks shots whose
noise happens to help (.2 to .4 on both sides, twice below). So the floor explains .05 to .10 of a loss
of .57 to .69. An average that rightly removes noise does not explain it either.

There is a better witness in the same file. **Red and blue at a `t` of 4 to 8, where green beside them
is mostly strong**, have the same measure, noise and bins, and a plane chosen by strong evidence. They
keep .73 on the beetle, .55 and .59 on the dragonfly, .53 and .51 on the scarab. So of green's loss
some .2 to .3 goes with having only faint evidence to choose by. The rest, .27 to .49, is there even
when the choice is well founded, and no noise figure touches it. (The lens's shift between the colours
is in that rest, so it is an upper bound.)

**B3. Is the shot the right one? This is the hole in the lead.** A beetle cell whose BEST green in 131
planes is 4 to 8 is a rare cell: 3 in 100. It is where nothing is well drawn: voids, dark ground, the
rims of defocused glints. A rim is real light, neighbours share it, it is gone 12 planes on; so it
passes every test, and the merge is right to leave it out. Row 2 of the sheet is just that: `t` 6.1,
kept -.03, a cloud of blue, and the merge shows a hair. One in three on that sheet, picked for loss.
Its share among the 732 is not known, and until it is, .43 is a mean of two unlike things.

**B4. How sure is the noise figure?** What neighbours "do not share" also holds what truly changes
between them as the lens moves, and cells up to a `t` of 4 are let in. The beetle blurs fastest a plane
and reads highest (1.31). So "a fifth more noise" is an upper bound (ARGUED).

**B5. The drawn stack has the loss with the truth known**: .14 to .22 at 6 and .53 to .63 at 12. That
is why I call it real in kind. But "the animals keep about what the engine keeps of a drawing" does not
hold at 4 to 8: they keep 1.5 to 3 times as much. The drawn tile has one plane's texture on empty
ground.

**B6. How much of it can be seen?** By the model a green detail at a `t` of 6 has a contrast, root mean
square over its cell, of .6 in 100 on light of 1,000 steps, 1.1 at 300 and 1.9 at 100 (DERIVED: .118 of
a shot's noise in the band, times the root of `t`). What is LOST is 57 in 100 of that: .3, .6 and 1.1.
A thin line that fills a tenth of its cell stands about three times as high as that mean, so 1, 1.8 and
3.2. An eye needs about 1 in 100 for detail this fine (ARGUED). So on evenly lit skin, where the plan
sends the reader to look, a spread texture would not show even if all of it came back, and a line only
just. It shows most on dark ground, where grain is worst and the owner wants black.

## C. The causes, in my order

1. **The gate as designed**, for cells where the shot is right. The tests that let a size choose
   compare planes with one another, and two of the three ask for more the deeper the stack is
   (`_chosen`: times n/17, 7.7 at 131). On the drawn stack the true noise figure leaves .74 to .79 lost
   at 6; what is left is this and the averaging of near planes.
2. **The shot is wrong**, for a share that nobody knows. The cheapest to settle, so it comes first.
3. **Coarser sizes taken from a strong neighbour's plane** (B1): .06 to .13, MEASURED as a difference
   of two merges.
4. **The noise figure**: .02 to .07 on the drawn stack.
5. **The measure's floor**: .05 to .10. **Placement**: its softening cancels, as the author says; what
   is left must show at 16 and more as well.

## D. The planned test is not the right first one

Four folds on the processor ask one cause, the one that its author expects to be refuted. A "refuted"
leaves every other open, and its result would be read with the same shot in doubt. It is a good LAST
step, on the engine, if the noise figure ever wins in numpy. In its place, in this order, each step
with a stop:

**Step 0. No fold, no plane read: the saved counts of the beetle (both windows), a minute of light
Python.**

- For green at 4 to 8 and 8 to 16: the median of `kept`, and how many cells lie under .2, between, and
  over .8. Two heaps mean two kinds of cell; one heap means one loss.
- *In place or stray*: a cell is in place if its sharp shot lies within the range of planes of its
  eight neighbours with green at 16 or more, 2 planes more on each side; stray if outside; "no
  neighbour" if fewer than three have it. `Kept` and counts of each, and a sheet of 12 strays and 12 in
  place by lot (seed 29).
- The contrast that is lost in each cell, root mean square: (1 - kept) x root of `t` x .118 x root of
  (1.78 + .404 L) / L, L being the cell's light in green in its sharp shot. The limit is .33 in 100,
  which is 1 in 100 for a thin line.
- The scarab's three places apart, with the haze rule told beside each.
- **Stop, the lead ends**: if cells in place keep .75 or more at 4 to 8; or if cells in place that lose
  .33 in 100 of contrast or more are under 1 in 100 of the window's cells.

**Step 1. No fold: numpy, on one cut of the clean beetle window, with the lane's own `Cut`, `Rule` and
`Plant`.** A grey texture is planted at a `t` of 6, 12, 24 and 100, blurred by that animal's disc: half
of the places on open ground, half within 32 px of drawing of 16 or more. The weights are chosen from
the planes with the plant. Then, by the SAME weights, the merge with it less the merge without it,
against the plant as it is when sharp: **T, what gets through.** For given weights the merge is linear,
so T has no noise in it, no doubtful shot and no floor. On the same cells the lane's `kept` is read:
`kept` over T is the floor that nobody has.

| Arm | Confirms its cause | Refutes it |
| --- | --- | --- |
| Only the pair of sharp planes | the ceiling: T .90 or more, or the step is broken | |
| The tests forced open (`chosen` = 1) | T higher by .15 or more at 6 and at 12: the gate | under .05 |
| The noise figure of line h | higher by .15 or more at 6 | under .08 |
| Both, and T still under .80 | the averaging of near planes | T .80 or more |
| Haze rule off and on | T beside drawing lower than on open ground by .15, and the rule gives back half | under .05 apart |
| `Kept` over T | outside .90 to 1.10: the measure | within |
| Cells in place (step 0) against T at the same `t` | .15 lower: placement, or an animal's relief | within .10 |

Between the two columns a cause is told as open. Must fail: a noise figure four times today's keeps
less; a plant of nothing gives T of nothing. Each arm's noise is told by the twin that elects itself,
on lit and dark ground, median and 99th in 100.

**Step 2. A finished picture at native size is worth it only if one arm, that is a rule and not a
ceiling**, against the merge with the haze rule on, has

- T higher by .25 or more at 6 AND by .15 or more at 12, and no lower than .01 less at 24 and 100;
- noise at most 1.10 of today's, median and 99th, lit and dark, elected by itself;
- and step 0's cells in place that lose .33 in 100 of contrast are 1 in 100 of the window's or more.

The crop is then taken where step 0 says the lost contrast is greatest, which will be dark ground, with
one from lit skin beside it. If one of the three is missed, the lead rests and is written up as it
stands. **My expectation (ARGUED): the loss is real, and too small or too dark to reach step 2.** All
these numbers are mine, set with the author's table in sight but no number of steps 0 and 1.

**Apart from all this, B1 deserves its own question**: the haze rule gives green back at every strength
on this beetle, .06 even of the strong. It has its lane, its review and a list of what is owed before
it could be a default. This count is one more reason to finish that list, and it is nearer to a visible
gain than the lead is.

Not done: nothing run. Python by hand: none; calls of the bench: none.

# Fifth section: step 0 of the lead, read at 765ab6b22

Reading and arithmetic by hand; nothing run. **As written, both limits let the lead go on, and that
stays told.** What follows was said after the numbers were seen. It mends a limit of mine that was
wrong, and it leans towards ending the lead. So it is marked as such, and does not turn "goes on" into
"ended by the limits fixed beforehand".

## A. The second limit does not measure what it was meant to

It was to be contrast that a person could see lost. I set 1 in 100 for an eye that looks at lit skin,
and divided by the cell's own light. At 12 steps of 14,848 that is no measure of seeing: neither the
finish nor the screen nor the eye works in proportion down there. That 63 % of the strong cells pass it
as well shows the same. The fault is mine, not the author's.

**The finish's black cut is not the right floor, for two reasons.**

1. *It lies too low.* For this beetle the ground key takes off a pedestal of .000292 and has its level
   at .000252 of full scale (`qf-darkskin.md`, MEASURED on an earlier master of it): 4.3 and 3.7 steps.
   So all is black up to about 8 steps and nothing is dimmed from about 12 on (DERIVED). The cells have
   12 to 15 at the middle. At least half of them stay above it.
2. *These cells are mostly not ground.* "In place" asks for three neighbours with strong green at the
   same depth, and bare ground has none. The animal's own median light is 33 steps (`look-b-deep.md`).
   It is a black beetle: this is its skin in shadow (ARGUED; the outline drawn for the chosen picture
   can tell). That the ground is to be pure black says nothing about skin, and the key is on record for
   eating skin. So "black ground" should read "very dark places, probably skin".

**The right floor is the finished picture that was chosen for this animal** (rule 57 asks for just
that). Its curve from light to lightness was written down on 2026-12-24, before this lane, in
`agent-develop-2026-12-24/sternocera/code/hand.py` (`SHOWPIECE_DEEP`). One step of lightness, 1 L*, is
about the least that is seen side by side. With a thin line at three times the mean, as in B6, the
limit is .33 L*, root mean square.

> "Second limit, set after step 0's first numbers and told as such. For a cell of light L under 100
> steps: the loss in stops is D = .118 x root of `t` x (1 - kept) x root of (1.78 + .404 L) / ((L +
> 1.57) x .693). Its level is s = log2(L + 1.57). The loss seen is 1.25 x D x the slope of `tone` at
> `T`(s), both curves as they stand in `SHOWPIECE_DEEP`, 1.25 being the most that the look gives to
> relief on skin. The cell counts at .33 L* or more. From 100 steps on the old limit holds. The lead
> ends if under 1 in 100 of the window's cells count. Beside it, without a verdict: the same through
> the agent's plain Develop (exposure +4.5, ground key), and how many of the cells lie inside the
> outline."

**What it will say, by hand** (DERIVED, slopes read off the curve's points):

| Light | Lightness there | `t` 6, keeps .53 | `t` 12, keeps .68 | `t` 16, keeps .5 |
| --- | --- | --- | --- | --- |
| 12 | about 1 L* | .09 | .09 | .16 |
| 33 | about 5 | .15 | .14 | .26 |
| 100 | about 17 | .18 | .17 | .30 |

All are under .33. Only a cell near `t` 16 that keeps next to nothing would count. **So I expect far
less than 1 in 100, and the lead to end.** In the plain Develop, which lifts this animal by 4.5 stops,
a cell of 12 steps at `t` 6 loses about .4 L*, just over the limit. So the loss is not nothing: whoever
opens the shadows that far meets it, together with the grain. That picture was not the one chosen.

## B. The first number: .526 is a little low, not much

Dealt by lot 483 of 732 pass, so "in place" is weak, as the author says. But the size of the error can
be bounded. True strays keep about nothing: their median is .002. In all 732 cells 167 keep under .2,
and most of the 98 strays and about a third of the 100 without neighbours are among these. That leaves
some 40 of the 534 for shots that are wrong and passed. Without them .526 becomes about .57 (DERIVED).
**It does not reach .75.** The rest lies in one broad heap between .3 and .8. That is a merge that
averages, not a mixture of kept and lost. So the loss of faint green in place is real, on this animal
and by this measure: about four tenths.

## C. Step 1

**If the count of A gives under 1 in 100: do not run it, and the lead ends.** Its use would be to tell
causes apart for a cure that no chosen picture would show. The rule asked of step 2 is a hard one too,
a gain with noise at most 1.10 on dark ground, where two older trials paid in noise. To paste:

> "Faint green detail of 3 to 8 px is averaged down by the merge: in place, on the clean beetle, about
> four tenths of it is lost at a `t` of 4 to 8, and three tenths at 8 to 16. Nearly all of it lies on
> places under 100 steps of 14,848, probably the beetle's own dark skin. By the limits fixed beforehand
> the lead went on. Its second limit was wrong for so little light, and was set anew after the numbers
> were seen: in the picture chosen for this animal [x] in 100 of the cells lose what could be seen. The
> lead ends there. The cause is not known. It would matter for a picture that opens the shadows by four
> stops or more."

**If it gives 1 in 100 or more**, step 1 runs as it is written, on those cells and no others: skin
inside the outline at a light of 8 to 100 steps, with the plant at 12, 33 and 100 steps and a `t` of 6
and 12. The strengths 24 and 100 stay in as the guard that nothing strong is lost.

The numbers point elsewhere for a visible gain. By the limit as it was written ten times as many cells of
strong green pass (16,054 against 1,550), and there the haze rule gives .06 back. How many of those would
be seen by the measure of A is not counted; it is the more useful thing to count.

## D. The stray shots are a finding of their own

At a `t` of 4 to 8 a sixth to a half of the cells that have neighbours to ask have their "sharpest
shot" at a depth where nothing round them is sharp, and the merge keeps .06 or less of it, rightly.
**Any call that names the sharpest shot of a faint place can be fooled so** (`lost`, `sharpest`, `why`;
by their description, not tried). A word for the bench's list: say beside the plane whether the
neighbours agree with it.

## E. What this bears on: red or blue lost beside strong green

The faint green itself does not: there green is kept at .8 or more. The strays do. A red cell can have
its best pair on the rim of a red glint out of focus, while green in the same cell is well drawn and
kept. It would count as "red is lost". `lead.py loss` does not ask for the place. Before it is run, and
with limits, for I had set none:

> "Red or blue counts only when its own sharp shot is in place: within the planes of the neighbours
> with strong green, 2 more on each side. The strays are told beside it. Told by its own `t`, and by
> light under and over 100 steps. The loss is found on an animal when 1 in 100 or more of the cells
> with both asked and in place have it, AND that is twice the share turned round, at a `t` of 8 and
> more. At 4 to 8 one cell's `kept` is too loose to sort at .5 and .8; it is told and gives no verdict.
> It is said of the animals when two of the three have it. The same at 8 px. If it is found, twelve
> places by rank and twelve by lot are looked at before a word is said of a cure."

The haze rule is on in two of the six windows, so each window's merge is named beside its number.

Not done: nothing run. Python by hand: none; calls of the bench: none.

# Sixth section: the haze rule and strong green, read at 69dbd78d1, with the blind read of the second deck

Reading and arithmetic by hand; nothing run.

## A. What stands

**The haze rule is the cause of what parts the two windows.** One program, one switch, limits committed
beforehand, and the fold without the rule gives the older window's figures again to .001 in every bin.
I find nothing to set against that. It is a sentence about cause, not yet about better.

**The gain in strong green is drawing and not grain** (DERIVED). A merge that takes the very shot whole
gains 1/`t` by its noise and no more:

| `t` | Kept: the most that noise can add | Rise with the rule | In L*, the most that noise can add |
| --- | --- | --- | --- |
| 4 to 8 | .13 to .25 | .08 | |
| 8 to 16 | .06 to .13 | **.158** | |
| 16 and more | under .06, and far less where `t` is great | .061 over all | .04 at 16, .02 at 64, against a limit of .33 |

So at 4 to 8 the rise may be all noise and says nothing. From 8 on it is more than noise can give, and
for the 20.9 points of cells the noise is an eighth of the limit at most. That is a bound worked by
hand, on the measure's own terms. It leaves two things open: whether grain comes along WITH the
drawing, and what happens in the cells that were not asked. Only strong green in place was asked. The
rule's known harms lie elsewhere.

**One claim is loose**: that the red specks are red's fine drawing kept where green's is lost. All
colours have the same weights, so it needs a reason. Mine would be that the finest sizes, on which the
rule does not act, are left standing without the coarser part under them (ARGUED). It decides nothing
here.

## B. What the kept pair can still tell, without a fold

Two merges, the saved cells and one more reading of the planes. Limits fixed here, before any of it is
counted. "On" is with the rule.

> 1. **A second shot.** Every strong cell is held to the OTHER shot of its sharp pair, whose noise is
>    its own, over what the two share. The rule's gain in `kept`, from 16 up, is at least .7 of what
>    the first shot gave. Below that the gain hangs on one shot.
> 2. **Grain.** In cells with no colour at 4, those within 32 px of drawing apart from the rest, and
>    light under and over 100 steps apart: the energy of each colour in the fine band and in a coarse
>    one (a blur of 4 px less one of 16), on over off. At most 1.21 in energy, which is 1.10 in height,
>    at the median and at the 99th of 100.
> 3. **What gets worse.** Cells in place from `t` 8 up, by `kept`: better by .1 or more, worse by .1 or
>    more. Worse is at most 1 in 100 of those asked, and at most 1 in 4 of the better. At 8 to 16 half
>    of the .1 could be noise, so 16 and more is told by itself and decides.
> 4. **Faint texture beside a strong glint.** Cells within 32 px of light over .70 of full scale, `t`
>    of 8 or more, own light of 100 steps or more, detail under 4 in 100 of that light: worse by .1 in
>    at most 1 in 100, and no more often than better. Under 100 such cells: no verdict.
> 5. **Small lights.** Points that stand in both shots of the pair at twice the light round them:
>    halved by the rule in at most 1 in 1,000, and fewer than it brings back.
> 6. **Broad light.** The light of a cell, blurred by 8 px, is off the sharp shot's by 10 in 100 or
>    more with the rule and not without: at most 1 in 1,000 cells in place. This is where a rule that
>    acts on the coarser sizes would show a false patch.
>
> Must fail: the fold without the rule with a tenth of a shot's noise energy added fails 2; the fold
> with the rule blurred by 1.2 px fails 3.

Line 3 is ten times as wide as the .1 in 100 that the rule's own review allowed over whole masters, for
one place has few cells and one shot is a rough judge. The green scarab misses both (D). What the pair
can NOT tell: timings, the two folds of the engine, the ladder, the three switches together. Nor a real
smooth shell, if 4 finds under 100 cells.

**The better reference costs four folds, after the stretch, and I would ask for them before any
default**: even planes and odd planes of the clean window, each with the rule and without. What the two
halves of one arm share is drawing, for they have no shot in common; what they do not share is grain
and error. No shot is the judge, and gain and price come from one table. *Limits:* at the strong cells
the shared detail rises by .04 of the sharp pair's or more; on flat cells what is not shared is at most
1.21 of today's in energy. Each half has every second plane, so both arms are a little softer than the
whole, alike.

## C. What may be said of the blind read

> "At twelve places drawn by lot among cells with strong green, on one window of one beetle, one reader
> found the merge with the haze rule nearer to the sharp shot at eleven and could not tell at one. At
> native size the difference was plain at two, faint at four and not seen at six. At twelve places
> picked where the measure saw most, all twelve went to the rule, plain at eleven and faint at one. No
> fault was named on the rule's side alone."

- *The twelve that were picked* show what the measure means to an eye. They say nothing of how often,
  and are never added to the others: not "23 of 24".
- *"Nearer to the shot"* leans towards the merge that follows one plane, as the coordinator says. The
  reader names grain among the things lost on about half of the pages. What does not lean so is the
  second question: specks and flat patches that the shot has NOT, on the side without the rule alone on
  18 pages, and never on the other alone. Together with named things that came back (threads, hairs, a
  rod) that is the stronger half of this read.
- *The places by lot are fewer than twelve* (13 and 15 share one), and the four weak answers and the
  recognised look lie among them. Seven of the twelve were sure or fairly sure.
- *No page stands where the rule is known to do harm.* So "no fault on the rule's side" was not asked
  in earnest.

**A second deck**, if a default is to be asked for:

> Thirty pages, no two sharing a px: 10 strong cells by lot; 6 flat cells by lot, lit skin and ground;
> 6 beside strong glints by lot; 4 where line 3 says that the rule did most harm; 4 false ones (the
> same picture twice, two times; the side with the rule blurred by 1.2 px; the same side with grain
> added). First, without any shot: has one side a patch, a speck, grain or a smear of its own? Then
> with the shot: which is nearer? On half of the pages the shot is the other one of the pair. Native
> size is asked before 3 times. Two readers who saw neither deck, the sides turned round for the
> second, their sessions without this record's titles. *Limits:* the false pages are found; at the 10
> by lot the rule's side is nearer at 7 or more for both readers; on the 16 others it is called worse
> at 2 or fewer, and at none plainly at native size by both.

And the pages should have the glint layer and the restoration, for what the reader read is not yet a
finished picture (rule 57).

## D. The green scarab and the dragonfly

**Much of it is on record already**, on whole masters. The rule's review counted textured blocks better
and worse by .1, with the switch as it is now (`reviews/qf-hazefloor.md` of the folder above).
Dragonfly 2,093 and 61 of 28,164. Green scarab 1,151 and **222** of 16,937, 1.3 in 100, and 1,120 of
64,638 small lights halved, most of them false ones by the shots. Its reviewer wrote that the rule
should not be a default on such a subject without `STREHL_HIGHLIGHT_VARIANCE=rank` beside it. **So the
scarab is where it may fail. It should be folded first, and a third time with that second switch, if
the program has it.**

> "Two folds of each kept window, the rule off and on, one program, nothing else changed: all three
> places of the scarab and the dragonfly's, none left out afterwards. Asked are green cells in place,
> from `t` 16 up. **It helps on an animal** when 5 in 100 or more are better by .1 AND lines 2, 3, 5
> and 6 of B hold. **It harms** when any of those four is missed, whatever it gains. Anything else is
> 'no difference that counts'. The scarab's places are added, and each is told. The loss in L* is told
> beside it only through a curve that was written down for that animal before this."

The step is .1, for noise can give .06 at most there, and the old review used .1 too. The L* of the
beetle's picture must not judge another animal.

**Are the windows fair ground?** For "does it help or harm here", yes. For "in so many cells of an
animal", no, and that holds for the beetle first of all. Its window was kept for the faults that were
mended there, and the rule was made for such faults on dark beetles. So 37 and 16 in 100 are that
place's figures and not the beetle's. The whole masters are the fair ground for shares, and the
dragonfly's two, with the rule and without, are still kept (listed, not opened; an older program). Its
cells and its places by lot can come from them over the whole animal, with no fold. A window by lot
would need a fill, and is not worth one.

**What it is all worth**: the beetle's chosen picture has the rule on already. A default would help
pictures merged as the engine ships. It needs B, the four folds, D and the rule's own list; the pair
alone earns none of that.

Not done: nothing run; no page of the deck opened. Python by hand: none; calls of the bench: none.

# Seventh section: the six counts on the beetle's pair, read at eadaf5e39

Reading and arithmetic by hand; nothing run. The counts are the author's (`cost.py`, `cost.txt`).

## A. The two questions

**Line 6 does not weigh what is mended, and does not change.** A cell that is put off is not paid for
by another that is mended elsewhere. It was written as a line about harm, the limit was there before
the count, and it is **missed by twenty times**. The mended cells are told in the same breath, for they
are the other half of the truth: 4,854 against 298, sixteen to one, and cells off by a tenth fall from
7,325 to 3,536.

But the line is a poor one, and that is my fault in three ways. None of them saves it:

- *It counts who crosses a mark, not who moves.* A cell that goes from 9.9 to 10.1 in 100 counts whole.
  The author finds 43 that moved by under 2.
- *Any colour counts.* 191 of the 298 were off by a tenth in another colour already. By the colour that
  is most off, 107 are new, .77 in 100. At a mark of 20 in 100 it is 67 and at 50 in 100 it is 23, .17
  in 100. So the miss holds at every mark that was asked.
- *I set .1 in 100 without looking up what was known.* The rule's own review had counted blocks whose
  light goes further off by ten points, over whole masters: .74 in 100 on the dark beetle, .80 on the
  green scarab, .28 on the dragonfly (`tables/worse.txt`, with the floor; other blocks and another
  blur). A line at .1 was likely to be missed on all three.

**Line 2 was judged as I meant it.** The quantile of the energies with the rule over the same quantile
without it. A cell of 16 px holds one or two waves of the coarse band, so its own ratio is mostly
chance. Those ratios stay beside it and judge nothing.

## B. What the two misses mean

**Line 2: missed, and it cannot tell.** 1.22 against 1.21, with 1.09 to 1.34 by lot, and that is too
narrow, for neighbouring cells share their coarse waves. Two things more:

- *"Away from drawing 1.04 at most" is no comfort.* The rule acts only where another plane shows
  detail. Where there is none it hardly acts, so those cells do not test it. The 288 are the whole
  test.
- *It need not be grain* (ARGUED). Green reads .98 where no colour has a `t` of 1, 1.42 from 1 to 2,
  1.12 from 2 to 4. Grain should be there in the emptiest cells too. But 36 and 65 cells are few, and
  the order is not a clean one. **What would tell**, from the same files and one more reading: the
  coarse band that the two shots of the pair SHARE in these cells, as a product and not an energy, so
  that their noise falls out. A rise up to that is light which comes back; what goes past it is made by
  the merge.

**Line 6: missed, and nobody knows yet what it looks like.** In lightness of the chosen picture
(DERIVED, slopes of section five) the middle cell, 13 in 100 off at 19 steps of light, is .6 L* from
the shot. One of the worst tenth is 1.3 at that light, and 3 at 59 steps. One step can be seen on a
broad patch. So half of these cells may be nothing to an eye, and some tens may be a patch that shows.

> "On this window the haze rule brings back fine green drawing: 31 in 100 of the strong cells are
> better by .1 and .1 in 100 worse, and a second shot says the same. It misses two of six cost lines.
> Coarse grain beside drawing reads 1.22 against 1.21, and 288 cells cannot tell the two apart. Broad
> light is put off by a tenth or more in 2.2 in 100 of the cells, against .1 allowed. It is mended in
> 35 in 100. Whether an eye sees the first is not known. Faint texture beside a glint had too few cells
> for a verdict."

"Harm found and gain found" is the state, and by the rule of section six the word "default" stops
there. It is not "worse": the count does not say that.

## C. The 298 have to be looked at, and before anybody weighs them

Rule 57 asks it, and the count cannot tell a halo from a lifted shadow. **First by number, no picture**
(all from files that are kept; it judges nothing):

> For the 162 places: size; brighter or darker than the shot; the move in L* of the chosen picture; one
> colour alone or all three (a tint, or light); within 32 px of light over .70 of full scale or not;
> within 32 px of a step of three planes or more in the sharp shot's number or not. **And whether the
> judge is fit**: how far the pair's OTHER shot is from the sharp one in the same broad light. A blur
> of 8 px reaches over 20 px, into skin at other depths, which one shot has out of focus. Where the two
> shots differ by 5 in 100 or more, the cell is told apart. For all 13,832 as well, so that the mended
> ones are held to the same.

Brighter and close to a strong light is a glow; darker beside a step is a false shadow; one colour
alone is a tint; where the judge is unfit it may be the merge that is right.

**Then a sheet**: 16 places, no two within 400 px where that can be had, both folds in the chosen
finish and the sharp shot, 400 px at native size and then at 2 times, sides by lot.

> 8 by lot among the 162; the 4 that moved farthest from the shot in L*; 4 by lot among the mended. One
> reader who saw no deck. First without the shot: does one side have a glow, a dark patch, a tint or an
> edge of its own? Then with it: which is nearer in broad light? *Fixed now:* the rule's side worse at
> native size at 2 or more of the 8, or plainly at any of the 4: **it is a harm that is seen**.
> Otherwise: "line 6 is missed, and at these places it was not seen". The missed line stays missed
> either way.

The owner chose this beetle's picture with the rule on. That is a word for the whole look and none for
these places.

## D. The dragonfly

**The same six lines, unchanged, limits too.** A line that is eased after its first miss is no line.
Line 6 will probably be missed again, by the figure above, and that is to be said beforehand and not
explained afterwards. Beside it, and in place BEFORE its count is opened:

> "6b, told and judging nothing: the colour that is most off, by how much farther it is from the sharp
> shot with the rule than without. Farther by 10 points or more, and nearer by 10 points or more, each
> in 100 of the cells in place, and each again without the cells where the two shots of the pair differ
> by 5 in 100. The same for the beetle."

If its count is open already, 6b is marked as asked afterwards. More, before it is read:

1. *Shots are kept only inside the window.* **I said in section six that the masters give its cells
   over the whole animal with no fold. That was wrong**: every line but the grain needs the shots. The
   six are for the window's place. The whole masters give places by lot for an eye, and nothing more.
2. *The planes must be the master's own.* Same warp maps say that the two masters agree with each
   other, not with the kept window. The master without the rule, cut to the window, is held to the
   window's own merge, which has the rule off. They should agree but for what the older program did
   otherwise, and the difference is told: the median and the 99th, and any shift of place. A shift of
   .1 px or more, or broad light apart by 2 in 100 at the median: stop.
3. *Both inputs that must fail are run again there.*
4. *Lit flat ground* is what the beetle could not ask (2 cells). It counts with 100 cells or more.
   Nothing is added up over the two animals.

It then stands as two animals, each with its own six words. The scarab still comes first for a default,
for there harm is on record.

Not done: nothing run; no picture opened. Python by hand: none; calls of the bench: none.

# Eighth section: the 82 cells, the sheet, and a scan of the whole dragonfly, read at 3e8067219

Reading only; no program and no Python. The list of places of `broad.py` was sorted with awk.

## A. What the numbers change

The verdict does not change: two lines missed, harm found and gain found, no "default". One sentence of
the seventh section can now be better. In place of "Whether an eye sees the first is not known":

> "By number .6 in 100 of the cells in place (82) stand 1 L* or more from the shot and at least .5
> farther than without the rule. They are small places, the largest of 50 cells. Of all cells in place
> 40 in 100 stand 1 L* or more off without the rule and 17 in 100 with it. Whether an eye sees the 82
> is not known."

- *82 is a floor.* It was looked for among the 298 only. A cell that was off by a tenth already and
  goes further is not in them. **Ask the same of all 13,832**: judge fit, 1 L* or more off with the
  rule, farther by .5 or more. And the mirror of it: 1 L* or more off without the rule, and nearer by
  .5 or more with it. Those two belong side by side.
- *"1.66 to .30" against ".42 to .96" is not a fair pair.* Each group was picked by how it came out.
  The fair pair is the 40 and the 17 above.
- *"The judge is fit" says less than it seems.* The two shots of a pair are neighbours. Beside a step
  of depth both can hold the same light of another depth. In all cells in place, one in 100 stands over
  22 L* from the shot in BOTH merges. There the shot is the suspect. How many of these are called fit
  should be told.
- *Line 2 stays as it is.* An energy holds the merge's own noise and a shared product does not, so 1.72
  over 1.56 is no proof of something made. The mean energy is the same in both arms (3.17 and 3.18),
  and what agrees with the shots rises from .56 to .58. That leans towards light that comes back. It
  settles nothing.

## B. The sheet

**The 16 are still the right look, but the four "worst" are chosen by the wrong number.** I wrote "the
4 that moved farthest from the shot". `broad.py` takes those that LIE farthest with the rule. The third
of them stands 4.1 off with the rule and **5.2 without it**: the rule is the better side there. The
fifth is the same, 3.6 and 4.2. Change it before anybody sees a page:

> 1. *The four worst* go by the distance with the rule less the distance without, judge fit. In px of
>    the window: 1288,856 (2.3 to 5.6), 1240,664 (1.3 to 4.6), 520,376 (.2 to 3.3), 680,968 (.3 to 3.0;
>    nine cells). The first two are 200 px apart and may share a tile, each with its own mark. The next
>    in order then fills the place.
> 2. *Six more, by name of their kind*: the largest place (50 cells, at 1608,1960), and five by lot
>    among the places whose farthest cell has a fit judge, 1 L* or more and .5 farther. There are 29 of
>    these, 16 of a single cell.
> 3. *The 8 by lot among all 162 and the 4 mended stay.* The 8 say how often a place that was put off
>    shows. The six say whether those show that should.
>
> *Limits:* those of section seven for the 8 and the 4. For the six: the rule's side worse at native
> size at 2 or more is a harm that is seen. Each group is told by itself. The reader is told of no
> groups.

## C. The scan of the whole dragonfly: yes, for one question

**What I took back stays taken back for the six lines.** The scan keeps one picture, the winner at each
point, and not the planes (VERIFIED by reading `refscan.py`). So it has no second shot, no `t`, no "in
place" and no grain. At half size it has no small lights and no .33 L* of fine detail either.

**Much was counted with it already**, on these two masters or their like (`reviews/qf-hazerule.md`,
`reviews/qf-hazefloor.md`). Tell that first; it costs nothing:

| Whole dragonfly, 28,164 textured blocks of 32 px | Better | Worse |
| --- | --- | --- |
| Fine detail, by .1 (rule as it is now) | 2,093 | 61 |
| Light, by 5 points (the rule's first form) | 3,631 | 217 |
| Light, by 10 points (rule as it is now) | not told | 78 |

**And there the harm of line 6 may have been seen already.** The review of the first form names three
discs, light from planes far out of focus, that the rule makes brighter and that show in the export.
Held to the scan all three end up too bright. Held to the glint's own plane, with the rule as it is
now, two of them end NEARER (`qf-hazefloor.md`, F3):

| Disc | Light: without, with, the scan (first form) | Over the glint's own plane: without, with (as it is now) |
| --- | --- | --- |
| 6772,1247 | 638, 1,011, 736 | .73, .89 |
| 7819,1412 | 1,154, 1,986, 1,448 | .69, 1.01 |
| 2451,2035 | 120, 202, 148 | 1.15, 1.27 |

Only the third is put off by both judges. So the scan can be wrong about just this kind of place, and I
should have named the discs in section six.

So the scan may be used for **broad light over the whole animal**: how often it is put farther, how
often nearer, where, and how large. Half size does no harm to a blur of 8 px. Terms, in place before it
runs:

> 1. *Its place in the record*: beside the six lines, after them, judging none.
> 2. *Its own cells*: blocks of 16 x 16 half px, light blurred by 4 half px, both masters taken to half
>    size by the mean of 2 x 2. Told: farther and nearer by 10 points, and by 1 L* through the display
>    fixed in `dragonfly.py`; in places, with their sizes.
> 3. *Two judges.* `refc6` takes the plane with the most CONTRAST, and that is how the rule chooses
>    too, so it leans to the rule. `ref6` takes the most energy and leans to bright blur, so to the
>    other side. A block is asked where their light agrees within 5 in 100 and `idx` and `cidx` are 3
>    planes apart or less. How many are left out is told, with their light in both arms.
> 4. *Every second plane.* A block whose sharpest plane is missing is held to its neighbour. That is
>    little for broad light and much for fine detail. The blocks are split by the master's own depth
>    map: plane scanned, or not. If the two shares of "farther" part by more than a quarter, only the
>    scanned ones count.
> 5. *Fine detail is not counted again.* A merge that holds what a missing plane shows would be called
>    worse for it.
>
> *First, and it stops if one fails:* the scan and the master without the rule lie within .1 half px of
> each other, and a planted .1 is seen. One master given twice: none farther, none nearer. Light times
> 1.2: most blocks farther. **The disc at 2451,2035 is found as farther**; the other two are told, whatever
> they say. And inside the kept window, against the
> full count with all planes: of the blocks that the full count calls farther by 10 points the scan
> finds 7 in 10, and of those that the scan calls farther the full count confirms 7 in 10; the same for
> nearer. Under 30 such blocks: told, and the scan's share is then called unproved.

It gives a third thing that the window cannot: places by lot over the whole animal for an eye, the
three discs by name among them. That look says more of the rule on the dragonfly than any share.

Not done: no picture opened; the scan's files were not looked for. Python by hand: none; calls of the
bench: none.

# Ninth section: the 157 cells, the spoiled pages, and the dragonfly's stop, read at 01cea637d

Reading only; no program and no Python. The split of the pages is counted from the key and the reader's
answers by hand.

## A. The 150 and the 4,299

**They replace the 82 in the sentence.** They are asked of all cells and by one rule in both
directions, which the 82 were not:

> "Of the 13,431 cells in place whose two shots agree, 150 (1.1 in 100) stand 1 L* or more from the
> shot and at least .5 farther with the rule than without. The other way round it is 4,299 (32 in 100).
> The 150 lie in 59 places, and 125 of them are brighter than the shot. Whether an eye sees them is not
> known."

The verdict stays: line 6 is missed, harm found and gain found. Twenty-nine to one is told beside it
and pays for nothing. The 40 and 17 in 100 may follow.

**The 216 are told beside, and stay in both counts.** They were found by looking at the result, so
taking them out now would be a choice made afterwards. It would also change little: 40 and 17 in 100
become 40 and 16. Two things follow from them:

- *The suspicion does not end at 10 L\*.* A shot that holds light of another depth by a little gives a
  little of the same error, and there a merge that comes NEARER to the shot comes nearer to a wrong
  light. All 216 lie at a step of depth. So **tell the 150 and the 4,299 again, at a step and away from
  one**, by the same rule of 32 px. The claim rests on the cells away from steps, 10,555 of the 13,832.
- *"The merge is right to leave it out" is not shown.* The shot has 388 steps there and both merges 46.
  It may be blurred light of another depth. It may also be something real and bright that BOTH merges
  lose, and that would be a greater fault than anything the rule does. Four of the 62 places by lot,
  each with the merge, the sharp shot, and the shots 5 and 10 planes to either side: blurred light
  grows and spreads towards its own depth, a real thing is smallest and hardest at the sharp plane. Not
  urgent, and not to be forgotten.

## B. The blind read, told again

**Only the 16 clean pages are told as a result, in two groups that are never added.** The eight are
named as spoiled, with the reason. The fault is not neutral: the light that was kept in all three
pictures is of a merge WITH the rule. So it joins well on the rule's side, makes an edge on the other,
and stands in the shot too, which draws "nearer" to the rule. The reader's words show it. "Hard edge"
is said on two pages, 06 and 18, and both are among the eight.

| | Drawn by lot, clean: 05 07 13 15 16 20 22 23 | Picked by the measure, clean: 01 02 03 04 09 11 19 24 |
| --- | --- | --- |
| Nearer with the rule | 8 of 8, four of them weak (05 13 15 23) | 8 of 8 |
| At native size: plain, faint, not seen | **0**, 3, 5 | 7, 1, 0 |
| "Added" on the side without the rule alone | 3 (16 20 22) | 8 |
| "Lost" on the side without the rule alone | 7 | 8 |
| Pages that share a place | 13 and 15 | 02, 03, 09 and 11 |

Spoiled: by lot 06, 10, 18, 21; picked 08, 12, 14, 17. **Both pages by lot that were plain at native
size, 06 and 18, are spoiled.** So the read is weaker than I let it be told:

> "Eight of the 24 pages were spoiled: the display kept light of the finished picture, which was merged
> with the rule, in all three pictures. They are not counted. On the eight clean places drawn by lot
> one reader leaned to the rule at all eight, weakly at four; at native size the difference was faint
> at three and not seen at five, and plain at none. On the eight clean places that were picked where
> the measure saw most it went to the rule at all eight, plain at seven. No clean page has a fault on
> the rule's side alone. What the rule brings back can be seen where it is greatest; at strong green
> drawn by lot it is hardly seen at native size."

The older sentences of section six C are withdrawn with this one: "eleven of twelve", "plain at two"
and "18 pages". The coordinator's own look before the key was at page 14, which is spoiled too. *One
thing to check*: a page is clean only if no kept px lies within the reach of the look's relief round
it, for relief carries light outwards. A page that fails that goes to the spoiled ones, and the table
is told again.

**What else it touches: nothing that was counted** (VERIFIED by a search of the lane's scripts). Only
`deck.py` and the sheet of `broad.py` call the bench's `through`. `pair.py`, `cost.py`, `broad.py told`
and the L* of `lead.py` read the folds, the shots and the two curves. So the cause, the six lines, the
298 and the 150 stand. The lane's FIRST deck went the same way, and nothing may be told from it.
`dragonfly.py` has a display of its own.

It is a trap of the bench and not only of the lane: `lay` says how many px it kept, and nobody reads
that. A call that lays two merges or more to be compared should refuse, or mark the page, when it kept
any. That is a wish for the toolbox's list.

## C. The dragonfly: the stop is a stop

**It stands.** My words left the colours open, the author closed them before the run, and the limit was
reached. To read them now as single colours would be to choose after the number. And the .03 is not the
point. *My limit asked the median, and the harm is in the tail*: 8 in 100 apart at the 90th cell and 47
at the 99th. Line 6 asks who is off by 10 in 100, with 1 cell in 1,000 allowed. In a master whose own
light differs from the window's merge by nearly that much in one cell of ten, that line cannot be read.
That would have been so at 1.97 as well.

> "One program made the two masters of the dragonfly, and an older one filled its window. The masters
> carry glint layer and restoration. Master and window lie in one place to .004 px and not in one
> light: 2 in 100 apart at the median, 8 at the 90th cell and 47 at the 99th. The six lines are not
> counted on the masters."

**What makes it usable**: two folds of the kept window by one program, the rule off and on, as on the
beetle and as planned for the scarab. Same batch, same terms, the coordinator's word and the card.
*First:* the fold without the rule gives the window's own merge, `kept` to .001 in every bin and broad
light within 1 in 100 at the 99th cell, any colour. Else nothing is told. The six lines and their
limits stay, and so does what was said beforehand: line 6 will probably be missed.

What hangs on the stop and what does not:

- *The six lines on the masters*: do not run.
- *The deck of 30*: waits for the folds. Its places come from their count; its pictures stay the
  masters, for these are finished pictures. The shot in the middle has not their light to a hair, which
  the page's record should say.
- *The whole-animal count (`whole.py`)*: does not hang on it, for it holds the masters to the scan and
  not to the window's merge. It may run under its own stops. But the check inside the window, 7 in 10
  against the full count, needs that full count, and it waits for the folds. Until then its shares
  carry the word "unproved". The same tail is told first for master against scan: broad light apart at
  the 50th, 90th and 99th block, without the rule. That is told and stops nothing, for part of it is
  what the merge without the rule gets wrong.

Not done: no page opened. Python by hand: none; calls of the bench: none.

# Tenth section: the sheet of 22 and the four suspects

Reading only; no program and no Python. Five pages of the sheet (03, 04, 08, 14, 19) and one of the
suspects were opened, with the key known: my look is not blind and is told as that. The numbers of the
marked cells are from the key.

## A. The sheet: the limits are not reached, and "not seen" is not earned

**The sentence that I had prepared is withdrawn.** "At these places it was not seen" was to follow if
the rule's side was not called worse. But the reader was asked which SIDE is worse, and a side can win
a page with a fault on it. The fault is there, and the reader named it:

| Page, one of the four worst | L* from the shot at the marked cell: without, with | What the reader says of the rule's side |
| --- | --- | --- |
| 04 | -.2, 3.3 | "left has weak teal patches of its own" |
| 14 | -2.3, 5.6 | "left has a small green patch right of the ring" |
| 03 | .3, 3.0 | a fault of its own on both sides; here "brighter mottled green", which it finds in the shot too |
| 08 | 1.3, 4.6 | nothing |

On 04 and 14 those patches lie at the mark. I see them there at 2 times, soft and green, and the shot
is dark. On 03 I see a dim one at the mark. On 14 the other side has a dull red patch at the same spot.
On 08 both sides have it. So the harm of line 6 has a look: **a small soft green patch, light of
another depth.** It is the same kind of fault as on the side without the rule, where there are more of
them and larger ones.

**The eight by lot could not show it.** The mark was put on cells that crossed a tenth, and most of
them hardly moved in L*. Distance with the rule less distance without: .5, .0, .3, .7, .6, 1.3, .1 and
-.3 on pages 01 02 09 10 11 13 15 17. On 02 and 15 the reader says itself that nothing differs at the
mark. Only 11 and 13 meet the test of the 150. The mended have the same flaw: 05 and 20 did not move.
That is my choice of lot, and a poor one. So these pages were read as pages, just as the coordinator
fears.

> "On 22 places picked for what the rule puts off or mends, one reader called the side without the rule
> worse at 7 of 8, 4 of 4, 5 of 6 and 3 of 4, and the rule's side at none. The limits for a harm that
> is seen are not reached. The read is of pages of 400 px and not of the marked cells: most of the
> cells by lot hardly moved. At two of the four worst the reader named a small green patch on the
> rule's side, and it lies at the mark. So the harm of line 6 can be seen when it is looked for, and it
> never outweighed the page. Line 6 stays missed."

*What the sheet does show*, and it is worth having: at places picked AGAINST the rule the page as a
whole is still the better one with it. Groups are not added, places are shared and a side's look is
learned. This says it for one window of one beetle.

## B. A tighter page: yes, once, and not for the beetle alone

It cannot lift line 6, and the beetle's picture is chosen. By itself it is not worth a reader. It is
worth one when the folds are counted, for then it says how plain the harm is on three animals. Fixed
now:

> 1. *Places*: from the 150 and their like on each window, by lot over PLACES, the farthest cell of
>    each: eight an animal, or all if fewer. For each a partner from the mirror (nearer with the rule),
>    by lot among those whose move in L* is the same within a fifth. No two within 100 px.
> 2. *Page*: 100 px a side, the marked square of 32 px in the middle shown by ticks at the edge. Three
>    pictures: the two merges, and the shot on a second file. Native size first, then 4 times. Finish
>    without light of its own.
> 3. *Question, for the square alone*: is there a patch or a tint in it on one side that the other has
>    not? How plain at native size? Then with the shot: which side has the square's light and colour?
> 4. *Limits*: the reader names the right side with the shot at 3 of 4 of the partners, or the look is
>    too weak and says nothing. **The harm is seen on an animal** if on a quarter or more of its eight
>    the rule's side has a patch that is plain at native size. How often the partners are plain on the
>    other side is told beside it.

On the beetle twelve of its cells are on the sheet already. They are new pages for a new reader.

## C. The suspects

**Closed for these four.** The glints shrink to sharp things in later shots, and both merges hold them.
Nothing real and bright is lost there. The caveats of the reader do not touch that: the pattern is
described beforehand, but a disc that shrinks to a point over five shots is not a matter of taste.

**For the other 58, by number and with no reader**: the test that the author ran on the four, on every
one of the 62 places. A thing within 32 px that stands at least twice as high in another shot, 5 planes
or more away, and that both merges hold at half that height or more. *Those that fail it are looked
at.* If none fails, the ask is closed.

**What the pages show besides is the greater matter.** "Nothing is sharp in the middle shot." Three of
the four are discs with fine RINGS in them. Rings are fine detail, neighbouring shots share them, and
so `t` is high there: the measure took a blurred glint's rings for drawing and that shot for the
place's own depth. (Seen on one page, and in the reader's words "ringed" on 01, 02 and 04; that `t`
came from the rings is ARGUED.) A merge that leaves such rings out is right, and is counted as one that
loses drawing.

- *What stands*: the difference between the two arms, and the six lines as limits. Both arms are held
  to the same shots, and in the 216 they agree.
- *What is in doubt*: every share taken by itself, such as the 37 and 16 in 100 of strong green that is
  lost. Some of the 16 may be rings.
- *What must be done before the scarab is counted*: it is full of glints, and there it can matter far
  more. **Tell all six lines a second time without the ringed cells**, by one rule that is written down
  before the folds are counted: a cell is out if within 32 px something over .3 of full scale stands
  twice as high in a shot 5 planes or more away as in the cell's own. The first count judges, as fixed.
  If the second gives another verdict, both are said in one sentence and the word is "not settled". The
  rule is tried on the beetle first: it must take out most of the 216 and at most 1 in 10 of the others
  in place. Else it is not used.

The three places of the scarab laid together, each told beside, is as I meant it.

Not done: 17 pages of the sheet and three of the suspects not opened. Python by hand: none; calls of
the bench: none.

# Eleventh section: the check that stopped two places of the scarab, read at f75ecabb7

Reading only; nothing run. No count of the scarab is opened, by the author or by me.

**All cells, as coded. The stop is a stop.** I wrote "the 99th cell" beside "8 in 100 at the 90th cell
and 47 at the 99th" of the dragonfly, and those were over all cells. "In place" was not in my mind. I
know now that it would pass, so I cannot say that I meant it.

**But the check was badly aimed, and that is my fault.** It is there to show that the planes, their
placement, their noise and the recipe are read as they were. `kept` says that, to .0002, and both
planted faults are seen. The tail of broad light says something else: that an older program filled and
merged these windows. Half of the cells agree to .01 in 100, and most that part are dark, by .1 to .2
of a step. **That does not touch the comparison**, for both arms come from one program. It would touch
it only if a line were read between a fold and the window's own merge, and none is.

Two of my own terms now stand against each other: "else nothing is told", and "all three places, none
left out". A place left out for a reason that has nothing to do with the rule is still left out, and
the scarab is the animal where the rule may fail. So:

> 1. *By the terms as they were*, place 1 alone is judged. It is told first, under its own name, and
>    never as "the scarab".
> 2. *Places 2 and 3 are folded with the rule on under a changed check*, below. The three together are
>    then told with this sentence: "The check was changed after two places had missed it and before any
>    count was opened."
> 3. If the three together and place 1 give different verdicts, both are said in one sentence and the
>    word is "not settled".

**The changed check**, for places 2 and 3. Its first line is known to hold, and that is said. The
others are not known to me, and they can stop it:

> - `kept` to .001 in every bin; broad light within 1 in 100 at the 99th of the cells IN PLACE, any
>   colour (.60 and .78).
> - The same fold run a second time parts from the first by at most .1 in 100 at the 99th of ALL cells.
>   If one program does not agree with itself, the tail is not the older program's, and the place stays
>   out.
> - The cells of line 2 are not in place, so they need a check of their own. Line 2 read between the
>   fold and the window's own merge, as if they were the two arms: every quantile of a class that
>   judges lies between .95 and 1.05 in energy.
> - Line 5 read the same way: halved or brought back in at most 1 in 10,000.
>
> A place that misses one of these stays out for good. Then place 1 is told alone, and there is no
> verdict on the scarab.

**The dragonfly has the changed check from the start**, with all cells told beside it. No number of its
folds is known, so nothing is eased there. Place 1 is asked the last three as well; they are told and
do not undo its pass.

**The 8 cells of place 1.** Two programs with one recipe put .116 in 100 of the cells over line 6's
mark, and the line allows .1. So that line is as fine as the difference between two versions of the
program. It is not changed. If it is missed on an animal by less than .2 in 100, the words are:
"missed, and by no more than about what two versions of the program differ by".

Python by hand: none; calls of the bench: none.

# Twelfth section: the dragonfly stays out, read at ab0d982d1

Reading only; nothing run. No count of the scarab is opened.

**It stays out.** The changed check was written for it before any number of its folds was known, and it
says "out for good". It misses three lines, one of them by ten times. A check that is changed once is
an amendment; changed twice it is no check. So there is no fold with the rule on, with the patch or
without it. To cut the patch out would be to choose the ground after seeing it.

**And the reason is not yet known, which is the better argument.** "Two programs merge one patch
differently" is ARGUED. The repeat shows that today's program agrees with itself, and no more. The
window's own merge was cut from a render of the WHOLE stack, and the fold is made from the planes that
were kept. So the patch may also mean that the kept planes are not, there, what that render merged: a
shot left out, a filled site, another weight from outside the window. That is just what the check
guards. If it is so, the shots that judge both arms are in doubt in that patch as well. In the three
places of the scarab nothing of the kind is seen.

> *What would tell, when the card is free and not for this verdict:* one fold of the kept planes by the
> program that filled the window, if it is still kept. If it gives the window's own merge, the programs
> differ, and what changed is worth finding, for 423 strong cells gained by it and none lost. If it
> gives today's fold, the kept planes are not the render's. After that, and only then, terms for the
> dragonfly can be written anew, as a new round, with this one told.

**The older count on its whole masters stands beside, as what it is.** Both of its arms came from one
program, over the whole animal, by another lane. It has nothing to do with this window. It is told in
one sentence and never added:

> "An earlier lane counted the rule on the dragonfly's whole masters by another measure: of 28,164
> blocks 2,093 better in fine detail by .1 and 61 worse, and 78 with their light farther off by ten
> points. Its judge chooses shots by contrast, as the rule does. It is a witness for the direction of
> the gain. It says nothing of the six lines."

The same lane's figures for the scarab, 1,151 and 222, go beside it. One is not told without the other.

**What may be said today:**

> "On one window of the black jewel beetle the haze rule brings back fine green drawing. It also puts
> broad light farther from the shot in 1 in 100 of the cells and nearer in 32, and that harm can be
> seen when it is looked for. The dragonfly could not be asked: its kept window does not give its own
> merge again. The scarab is not counted yet."

I would leave out "real and small". Line 6 was missed by twenty times; the two numbers say how much it
is.

**A default does not hang on how many animals there are.** The beetle alone has stopped it already, by
the terms: a harm line is missed. The scarab can make that worse and cannot lift it. What could lift it
is a person who sees the pages and accepts the price, and with that the list that the rule's own record
still owes: the timings, the card against the processor on a ladder, the second switch on the scarab, a
real smooth shell. Until then it is a switch for one photograph's recipe, chosen by eye, as on the
beetle. That is a good use of it and needs no more animals.

Python by hand: none; calls of the bench: none.

# Thirteenth section: the scarab's count, read at 501151faa

Reading only; nothing run. I read the three places' files, the sum, and `folds.py`, `cost.py`,
`rings.py`. The sums were added again with awk.

## A. The count stands

- *The sums are right*: 1,084 and 198 of 15,147; 81 and 451 of 55,470; 487 and 1,669 of 15,623. Both
  failing inputs fail at each place. Order and terms were kept.
- **Another lane found the same with another measure over the whole animal**: 6.8 in 100 better and 1.3
  worse there, 7.2 and 1.3 here; small lights halved 1.7 in 1,000 there and 1.5 here. That is the best
  support that this count has. It says too that the three windows are fair ground for this animal.
- *Line 4 should be told as "could not be asked"*. Of its 187 cells three are left without the ringed
  ones. Its 11 and 11 are mostly cells where the shot is in doubt.
- *The ring rule takes 14 in 100 of the cells in place here*, against 4 on the beetle. The two counts
  agree, so nothing hangs on it.

## B. "Harms" is the word of the terms, and it is the beetle's word too

It means: one of four harm lines is missed. **By the same terms the beetle is "harms" as well**, in
both counts, with 31 in 100 better. The author's sentence uses the word for the scarab alone, and a
reader will think that the rule helps one animal and harms the other. What differs is the gain: large
there, small here.

**The shot's weakness is no way out.** "At a step" is 93 in 100 of this animal, so here it marks nearly
everything and tells little. What can be asked speaks against the excuse: away from a step it is 5.9 in
100 and not less; without the ringed cells 3.4 and not less; the pair's two shots agree in 98 or 99 of
100 cells. But it is not shown either that the shot is right.

**"Missed by thirty times" is true and says too much**, and that is the fault of my line, told in
section seven: it counts who crosses a mark. The middle one of the 487 goes from 8.4 to about 11.5 in
100 off, three points. 125 moved by under two. Farther by ten points or more are **28 cells, .2 in 100,
and nearer by as much 667**. Cells off by a tenth fall from 35 to 30 in 100. The line stays missed.
These numbers go into the same sentence.

**Line 5 is the one to take seriously.** It is missed narrowly, 81 with 55 allowed, and one place of
three holds it. But small lights are what the owner prizes most, and the older review saw the same
share, though by the raws it called most of those false points.

> "By the terms the haze rule 'harms' on both animals: on each it misses harm lines that were fixed
> beforehand. On the beetle's window it brings back much fine green drawing, 31 in 100 of the strong
> cells. On three places of the green scarab it brings back little, 7 in 100, and 1.3 in 100 get worse.
> There it halves 1.5 in 1,000 small lights, with 1 allowed, and brings back 8. It puts broad light
> past a tenth in 3 in 100 cells and mends it in 11; most of these moves are small, and by ten points
> or more .2 in 100 go farther and 4 nearer. The dragonfly could not be asked. No eye has judged the
> scarab."

## C. Darker here, brighter there: two things under one line

I think so (ARGUED, from the rule's own words and the numbers):

- *The beetle's kind*: small green patches, brighter than the shot, on near black. A plane that holds
  blurred light of another depth wins, for that blur has structure of its own. Few cells, large moves:
  the middle one goes from 6.6 to 13 in 100, and one in ten to 29 or more.
- *The scarab's kind*: a slight darkening of lit skin, 464 of 487, three points at the middle. The rule
  weighs detail OVER LIGHT. Of two planes with the same detail the darker one wins. So a small pull
  towards the dark belongs to the rule itself, wherever planes differ in haze. It is no patch and has
  no edge.

If that is so, the pull is in all cells and not in the 487. **One number tells it**, from files that
are kept: the merge's broad light over the shot's, signed, at 10, 50 and 90 of 100 cells in place, both
arms, both animals, lit and dark apart. *Said beforehand*: on the scarab the arm with the rule lies
lower at the median, by one point or so; on the beetle's dark cells not. If the median does not move, I
am wrong.

An eye should not be asked for the two kinds as one. A patch can be seen at once. Three points of light
on lit skin cannot be seen without the other picture beside it, and then hardly.

## D. What the tight pages must ask

The eight and eight an animal stand as they were fixed, and so do their limits. They ask for 1 L* or
more, so on the scarab they show the few that moved much. That is right, and it must be told: how many
of the 15,623 meet the test, and how many of its mirror. Two things more:

> 1. *One question is split.* For the square: is there a patch with a border, or a tint, or is it only
>    lighter or darker as a whole? The two kinds are counted apart. "Seen" as fixed is for the patch or
>    tint; "only lighter or darker" and plain at native size is told by itself.
> 2. *Small lights, the scarab alone*: eight by lot of the 81 that were halved, over the three places
>    laid together, and eight by lot of the 451 brought back, each partner of the same height in the
>    shot within a fifth. The light in the middle of the page, 100 px. First the two merges at native
>    size: is there a small light in the square that one side lacks or has dimmer, and how plainly?
>    Then BOTH shots of the pair: is the light in both, in one, in none? *Limits*: the reader names the
>    right side at 6 of the 8 partners, or the look is too weak. **The loss is seen** if at 2 or more
>    of the 8 the rule's side lacks, plainly at native size, a light that both shots have.

The second is the one that matters. A site that is stuck stands in both shots as well, and at places 2
and 3 such sites were not taken out. So the record tells for each of the 81 how many shots hold it: a
real glint is small in a few and broad in the others, a stuck site is one px in all.

If neither look finds anything plain, the honest end is: "it misses its lines, and at the places looked
at an eye did not see it". It stays off by default all the same, for on this animal there is little to
be gained.

*The dragonfly's old program*: one fold, some 16 s, whenever the card is free. It is for the bench,
which should know whether a kept window gives its own merge again. Nothing here waits for it.

Python by hand: none; calls of the bench: none.

# Fourteenth section: the 48 tight pages, read at 7cc606f55

Reading only; nothing run. I joined both readers' answers to the key with awk and opened thirteen of
the pages at 4 times, with the key beside me. So what I say of the pictures is SEEN by one who knew the
sides; what is said of the two readers is theirs, blind.

## A. The count stands, and one control more is missed

- *The coordinator's numbers are right*, each of them, for both readers (VERIFIED against the key).
- **The control for the places is missed too, on both animals.** The term is the right side "at 3 of 4
  of the partners". That is a share, so 6 of 8, and not four partners among the eight. The readers name
  it at 3 and 4 of 8 on the beetle and at 3 and 3 on the scarab. By the terms the look at places is
  "too weak and says nothing", as the one at small lights is.
- Why it was missed is no riddle. The middle partner moved by about one L*. My terms asked an eye to
  find that beside a shot, and an eye hardly can. That is a fault of the terms and not of the readers.
- *What a missed control forbids is "not seen".* It does not take away what was seen, on either side.

## B. The scarab

"Harms" stays as the word of the terms: lines 3, 5 and 6 are missed, and no look lifts a line. This
deck asked about 5 and 6 only. Nobody has looked at the drawing that gets worse (line 3).

But the eye does not go with the count here, it goes against it. At the eight places that the count
calls worse, both readers find the shots' light on the rule's side at six and on the other at none.
Counted afterwards, so no fixed term: over all 32 pages of this animal, half of them harmed by the
count, the readers name a side 17 and 18 times, at 19 pages together, and it is the rule's side every
time. (On page 02 reader 2 calls something on the rule's side plain; it is a rim and a group of points,
among them the light that came back, and that side is given the shots' light.)

*Why, I think* (SEEN on pages 43 and 45, ARGUED for the rest): beside a broad glint the merge without
the rule has a wide yellow or olive glow that stands in neither shot. Both merges have lost the blue
and grey light of the ridges round it. In the mean of a cell the false glow makes up for the light that
is lost, so the cell comes out near the shot for a wrong reason. The rule takes the glow away, the cell
gets darker, and line 6 calls that farther. So on this animal line 6 is a poor judge beside glints. It
stays missed; it is no ground to fear the rule there.

> "By the terms the haze rule 'harms' on the scarab, and that word stays. At eight of the places where
> the count finds the broad light worse, two readers who did not know the sides saw no patch or tint
> that the rule brings. At six of the eight they found the shots' light on the rule's side, and at none
> on the other. The look was too weak by its own control to say that no harm is there. The drawing that
> gets worse, 1.3 in 100 of the strong cells, was not looked at."

*The beetle*: the harm is there and it is faint.

> "On the beetle's harmed places the readers saw a patch or tint of the rule's own at three and four of
> eight, always faint at native size and never plain. The limit for 'seen', plain at two of eight, was
> not reached."

## C. The small lights stay open

"Faintly dimmer at one or two of eight, plainly at none" may be said, but only with the missed control
in the same breath. "Not seen" may not be said.

There is a better reason than the control why so little was seen. DERIVED from `tight-lights.txt`: of
the 65 lights that the rule halves, the merge WITHOUT the rule holds half of the shot's height or more
at 16. The middle one holds .36 there and .12 with the rule. So most were weak before the rule touched
them. In the deck two of the eight had more than half, pages 04 and 23, and just these two are the ones
called dimmer.

> "On three places of the scarab the rule halves 65 small lights and brings back 298. Most of the 65
> were already weak: without the rule 16 of them had half of their height in the shot or more, and 10
> of these fall under a quarter. Of eight drawn by lot, readers saw one or two faintly dimmer and none
> plainly. The same readers found only five of eight that came back, with six asked, so this does not
> say that nothing is lost. How many of the 65 are stuck sites is not known."

Two faults of my own question. It did not mark the light that was counted, so on page 03 both readers
judged an orange point at the corner of the square and not the one in the middle. And it asked
"dimmer", where the change on page 23 is one of colour: the light is whitish in the shots and without
the rule, and blue with it.

## D. The greater finding is on both sides

"Alike" on these pages often means alike and poor. In the readers' own words: "both nearly lack a white
point of the shots" (36), "two more bluish points that both sides lack" (03), "both lack the shots'
yellow thread" (25), "both dimmer than in the shots" (12). I see the same, and more: on page 43 a
bright blue ridge is dull grey in both merges, and on page 08 a yellow bar runs out of a glint, in
both, that stands in neither shot. Both shots of the pair have what is missing, so it is not the noise
of one.

This is a matter of the merge and not of the rule. The pages have no glint layer and no restoration, so
it is NOT SHOWN that the finished picture lacks these things. It can be asked without a fold, for the
key holds each page's place in the finished picture, and `tight-lights.txt` the place of each light in
its window:

> "One sheet, for an agent and not for the owner: the finished scarab at native size beside the sharp
> shot, at the 16 places of the small lights, at the 10 lights that fall from half to under a quarter,
> and at pages 08, 25, 43 and 45. Each light is marked. Asked: is the light there, has it its colour,
> is there a bar or glow that no shot has? It judges the finished picture, not the rule."

It answers the open question on small lights where it matters, and it may show a defect that is worth
more than the rule. I advise it before any further deck about the rule.

## E. I was wrong about the pull to the dark

I supposed in section thirteen that the rule pulls all lit skin a little to the dark, and said that I
am wrong if the median does not move. It does not move: -4.60 and -4.59 in 100. I am wrong, and that
explanation is withdrawn. The darker cells are a tail, and B gives what I now think it is, for the
cells beside glints.

## F. For the owner

No. Nothing here asks that he be shown his scarab without the rule. No reader saw a plain harm of it,
the side with it was preferred wherever a side was named, and he chose his picture by eye with the rule
in it. There is nothing for him to decide.

> "Your scarab and your beetle both carry the haze rule. At the places where a count spoke against it,
> two readers who did not know the sides found nothing plain against it, and on the scarab they
> preferred it. The one open point is a few very small lights on the scarab; that is being checked in
> your finished picture, and you need not do anything."

The last sentence is only true if the sheet of D is made. If it is not, it ends at "on the scarab".

*The rule itself* stays off by default. What it owes before that changes is as it was; this deck pays
none of it.

Python by hand: none; calls of the bench: none.

# Fifteenth section: the sheet of the finished scarab, read at 24a0e7189

Reading only; nothing run. I held the reader's 30 lines against the list and opened thirteen of the
files, with the list beside me. What I say of the pictures is SEEN by one who knew what each place is
about.

## A. The count stands

VERIFIED against the list: the four tests "gone" at 4 of 4, two of them faint. Of the 26 places 24
"there" (19 plain, 5 faint), one "gone", one "nothing". The limit, 3 of 4, is met.

Two things must be told with it.

- *"No light or glow that no shot has" is true of the squares alone.* They are 16 px wide, at four
  places 32. Outside them the same reader names, unasked, square yellow blocks (4026-4826), a ribbed
  yellowish patch (4114-4634) and a pale streak (1998-2245) that no shot has; a pale light turned into
  a dim violet spot (4449-4388); a thread dulled (4612-4639). I see the first four too. They are few
  and small, and faults of this kind are known in this picture (`qf-scarabfaults`). But the sheet may
  not be told as "no fault found".
- *"There" is said of the thing that the reader named.* At 2187-2594, 4244-4942 and 4396-5066 that is a
  ridge at the edge of the square, and not a light in its middle. Whether the counted light is there
  these three do not say.

## B. Does the loss of the tight pages reach the finished picture?

**Mostly not.** The blue ridge of page 43 is there in light blue, but for its upper right part. The
yellow thread of page 25 is there. The white point of page 36 is there, and the yellow bar of page 08
is gone. My "greater finding on both sides" was a finding on the pages, and for this picture it is
answered.

*The two finish steps, or a poorer merge?* The steps, I think (ARGUED, on good grounds). The picture's
merge has the haze rule, as the pages' one side has, and the kept windows give their own merge again.
The records say it of glints: "the bare merge is dull at such a glint in both; the glint layer, which
comes after it, puts the light in" (`qf-pitcard`). What stood on those pages and not here is just those
two steps. It is not shown, for no page has the same merge with and without them. `qf-scarabfaults`
names a master of this animal with the glint layer off; one crop of page 43 from it would show it. It
is worth that and no fold.

> "At 24 of 26 places of the finished scarab where small lights or fine drawing were in doubt, a reader
> found in the picture what both sharp shots have. The heavy loss seen on the earlier pages is a loss
> of the merge before its last two steps, and most of it does not reach the finished picture. At one
> place a thread is gone."

*What this says to other work*: a page without the glint layer and the restoration makes this animal
look much worse than it is. It may compare two merges. It may not say what a finished picture lacks.

## C. What 3246-2828 weighs

It is real, and it is the rule's. Both shots have the thread, some 20 px of yellow-green with a knot.
The merge without the rule holds the knot at 234 steps of 263, with the rule it is 38. The reader of
the tight pages who called the rule's side dimmer there was right. The two steps do not bring it back,
and at native size its loss is plain, side by side with a shot.

*How often?* Sixteen of the 26 are lights that the rule halves. One is gone, one shows nothing even in
the shots (2196-3558), and at two "there" is said of something else. So one in some thirteen. The ten
that fell from half to under a quarter are ALL of that kind at the three places, and one of the ten is
gone, with two not told. Of the six others, drawn by lot, five can be told and none is gone. For the 65
as a whole that means a few, and hardly more than some twenty-five (DERIVED: none of five leaves up to
45 in 100 open). The rule brings back 298.

> "In the finished scarab one small thing is known to be lost by the haze rule: a yellow-green thread
> of some 20 px at 3246, 2828. Of the ten worst cases at the three places looked at it is the only one
> found gone; two could not be told."

It is no ground to change the picture: it is one thread, and without the rule that spot has an olive
patch.

## D. May the small-lights question be closed?

**For this picture, yes**, with the thread named. **For the rule, no.** Line 5 stays missed, 81 with 55
allowed, and the sheet lifts no line. It has no finished picture without the rule beside it, so it
cannot say what the rule costs or gives there. And it is one animal with one finish, which has the
glint layer. If the rule is ever to be a default, the question is asked again on finished pictures,
with and without it.

*One thing costs no eye*: the maker's script already measures how high a light stands in the file and
in both shots; it did so for the tests. It tells this for all 26. That also answers the three places
where the reader named something else, and "dimmer", which he never said.

## E. Is one reader enough?

For "mostly there", yes. For "nothing else is lost", no.

- He found 4 of 4, two of them faint, and called only one of the 26 others gone. So he looks and does
  not guess.
- Four of four still leaves it open that he misses up to half of such losses (DERIVED: .47 to the
  fourth power is .05). And the tests were lights taken out whole. They prove his eye for "gone" and
  not for "dimmer".
- A second reader would add little. The heights of D add more.

> "One reader, who found all four lights that were painted out. The tests say that he sees a light that
> is gone; they do not say that he sees one that is only weaker."

## F. For the owner

No choice, and no picture needs to be shown.

> "Your scarab and your beetle both carry the haze rule. At the places where a count spoke against it,
> two readers who did not know the sides found nothing plain against it, and on the scarab they
> preferred it. The small lights were then checked in your finished scarab, at 26 of the most doubtful
> places, beside the single sharp shots. At 24 the picture has what the shots have. At one a thin
> yellow-green thread, about 20 pixels long, is missing. You need not do anything."

*A thing beside the matter, for whoever keeps his finish*: at 1977-1883 both shots have a large cream
patch and two small white lights at its lower edge, and the finished picture has clean skin there. That
is most likely one of the ten filled crumbs (ARGUED; the list of fills tells it). If so the fill took
two real small lights with it.

Python by hand: none; calls of the bench: none.

# Sixteenth section: what brought the lights back, read at 53c00139b

Read: the lane's last part of the record, `ending.py` and its five result files, and the kept records
of the two whole merges. Nothing was run on a picture. The counts under A are mine, from the printed
shares.

## A. The cure of pits: it stands at these 24 places

**My cause was wrong and is withdrawn.** Section 15 B named the last two steps of the finish, as
ARGUED, and offered a sentence for the record that said so. The glint layer brings back none of 11, by
a line said beforehand. I had also taken today's file for one made on a merge with the haze rule alone.
It is made on the cured merge. The lane was right to leave my sentence out.

VERIFIED from the two merges' own records: one program (`3b821beb8b27`), and one switch of the engine
differs, `STREHL_PYRAMID_PITS=two-reads`. So at these places the switch is the cause.

**Is "12 of 14" fair? As a count of these places, yes. As a rate, no.** Two things lean on it. It was
asked after looking. And the 14 are lights that stand low in the very merge that is replaced, so any
other merge would bring some of them back. How many can be read from the lane's own files:

| Lights under half in one whole merge | Number | At .8 or more in the merge without the rule | At .8 or more with rule and cure |
| --- | --- | --- | --- |
| In the merge with the rule | 14 | 5 | **12** |
| In the merge without the rule | 11 | | **11** |

DERIVED. The merge without the rule comes from an older program, so its column shows the size of the
lean and no more. The choice of places explains about 5 of the 14 and not 12. The cure also brings back
all 11 that the merge without the rule had lost; the rule alone brings back 4 of those. None of the 24
falls by more than .11 of the shot. So the finding is well above its lean.

**What it does not say.** Three lights stand over 1.2 of the shot in linear light: 4244-4942 at 1.21,
4449-4388 at 1.47 and 4268-5234 at 1.82. The last stands at 3.56 after the finish's tone. None of the
three was over 1.2 with the rule alone; 4268-5234 was at 1.74 in the merge without the rule. A light
that is too high is a fault too, and for this owner the worse one. The line asked only ".8 or more".

**What would make it firm:**

1. Lights by lot from all points of line 5 that stand in both shots, at the three places. None is
   chosen by what a merge did to it.
2. Both ways counted: under half that come back, and at .8 or more that fall under half. Also those
   that go over 1.2, and points that no shot has.
3. The bars said beforehand, and a control that must fail: the same count with the cured merge moved by
   some px.

The bar of the heights was not said beforehand either, and the lane says so. It hardly matters there:
22 of 24 stand at .85 or more, and the two others at .73 and .48.

3246-2828 is the one that the cure leaves at .35. The whole merge without the rule has it at 1.11. So
there the loss is the rule's, and it is in every finished form (.48).

The fill at 1977-1883 is settled as the lane has it, and belongs to the calls that retouch.

## B. The owner's sentence: not as drafted

- "Lost half of them" would be heard as half the lights of the animal. It is 12 of 24 places that were
  picked because the numbers doubted them, and "lost" means under half of the shot's height.
- "Today's file is the better one" goes past the evidence. It holds these lights better. The same cure
  had known prices on this animal: a few torn glints, mended since by the limit at 3, and a place of
  violet haze. Section 15 also found small blocks in today's file outside the lights.
- Say which file is meant. By the records that I read, the picture he chose is the first A2, and the
  newer ones were offered to him; I found no word of his on them. So "your scarab" in my sections 14 F
  and 15 F must name the file.

To paste:

> "At 24 small lights that the numbers doubted, today's scarab file holds 22 as high as the sharp shots
> do, one dimmer and one at half. The first picture you chose has 12 of those 24 under half their
> height. The step that makes the difference is the second read of the merge. It is a gain at these
> lights, not a verdict on the whole picture. Nothing to decide."

## C. The verdict on the haze rule: unchanged

"Harms" was given to the rule alone, and the rule alone still misses lines 3, 5 and 6 on the scarab. A
cure beside it does not alter that count, and 24 picked places cannot. What changes is the next
question. Nobody need use the rule alone here, so what matters now is rule and cure together against
neither. To paste:

> "By the six lines the haze rule alone harms at the scarab's three places, and that stands. The second
> read cannot run without the rule. At 24 picked lights the two together bring back what each merge
> without the second read had lost. Whether the two together pass the six lines is not counted, and is
> UNVERIFIED."

## D. The next count: yes, but small, and not yet a lane of its own

The switch does much at these lights and the lines were made for this question, so the count is worth
having. The beetle says why it must not be only the six lines. There blind readers found the cured
merge nearer to the shots, and it still brought hard-edged pieces of its own. The six lines do not see
those.

- *Arms*: neither, the rule alone, rule and cure. The verdict is for rule and cure against neither.
- *Places*: the scarab's three kept windows and the beetle's clean one. Kept planes only, no fill.
- *Terms*: the six lines and their words, unchanged.
- *Beside them*: the lot of section A, both ways, and the measure of hard edges that `qf-k1` is making
  in its Part 3. If that measure is not ready or fails its own controls, the count waits. It is not run
  with a gap.
- *What it may say*: whether the cure may be offered for a photograph. No default follows from it, on
  two animals and with no timings.

So give it to `qf-k1` as its next part, on the same folds, once Part 3 is read. If Part 3 finds that
existing switches clear the beetle's hard pieces, count that form of the cure and not today's.

Python by hand: none; calls of the bench: none.
