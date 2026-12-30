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
loss may be told too high or too low, and nobody could say which. The reason given does not hold: the
merge need not be rid of all filled rows. It need only go through the same step as the shot.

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
rest on 324 to 582 tiles that scatter by .14 to .20 px, which leaves about .01 px on the shift (DERIVED,
if the tiles are free of each other). The .05 is my allowance on top of that, and not a measured number.
A doubt of .25 would lay rows straight that never read a filled one, and make the second telling of blue
poorer for nothing. With the number known, blue need not be told at both ends of a doubt: a row is
marked if it reads a filled one anywhere within the .05. As a check, the count of blue is told once more
with .25. If "alone" in blue changes its word between the two, blue has no word on that animal.

Not done: nothing run. Python by hand: none; calls of the bench: none.
