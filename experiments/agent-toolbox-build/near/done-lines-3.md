# The lines of the third round, with the failing input of each, set before anything was run

The three calls were used by a picture lane on the green scarab, and its reviewer found five faults in
them. This round mends those, and then builds the five calls whose lack cost that lane most of its lines
by hand. The lines A to F are the coordinator's and are not to be loosened.

Places are x, y of the upright merge. "The newer final" is the finished picture before that lane's mends,
"the candidate" its first mended picture. Both are read from copies, and so are the three kept windows.

**How high a point stands** is one measure for all lines, the reviewer's: in one colour, the mean within
1.3 px less the mean of the ring from 2.8 to 5.6 px, the best within 1 px. It fell where it keeps under four
fifths.

## The lines

| Line | Pass | The input that must fail |
| --- | --- | --- |
| **A** | each of the five faults has a test that fails on main 5d52d48dc and passes on the head | main itself: the tests are written first and run there |
| **B** | the mend at 3176,1508, made again from planes 78 to 81: the specks at 3184,1486 and 3166,1486 are not dimmer than in the newer final by over a tenth in any colour, or the answer names both with their figures | main's own answer to the same call, which says nothing of either |
| **C** | 3413,2201; 3411,2519; 3839,2653; 2289,2763; 2087,3180: `lost` gives each whole, or says "cut" with the side | main's answer, whose places end short of all five without a word. And a place whose edge lies in quiet skin must not be called cut: a call that says "cut" always passes the line and is worth nothing |
| **D** | `fallen`, the first candidate against the newer final, names 3184,1486, 3166,1486 and 3642,2225. The newer final against itself: nothing. A green speck of 3 px beside a red band, planted and taken out: it is named | the lane's own search of the brightest colour, which misses the planted speck |
| **E** | of the ten discs that the lane refused by hand at least 8 are told apart or named doubtful, and of 40 real places at most 2 | main's answer, which names all ten without a doubt; and a rule that doubts everything, which fails the second half |
| **F** | nothing that passed on main fails: every set without a program and with one, the search's figure not under .828, the first screen at most 45 lines with its names and held words | the same runs on main, for the counts |

## What is fixed beforehand

- The ten discs of line E are those that the lane's `choose.py` calls a blurred disc.
- The 40 real places are drawn from the 195 that it kept, in the order of its file, windows one, two, three,
  by `numpy.random.default_rng(20261228).choice(195, 40, replace=False)`. A rule may be made on the other
  155 and on the ten discs. So the ten are no fresh input, and the result says so.
- Line C is told with two more figures: how many of the 190 other places of that lane the call calls cut,
  and how many places that end in quiet skin on made light.
- `fallen` is told with two more inputs: the 31 specks that another lane held back by hand, asked of the
  older candidates that lacked them; and how many it names of lights of known height that are planted.
- Of `nearer`: the picture blurred by 2 px and a merge of planes twelve away are its controls, and it must
  refuse a plane that was chosen from the mend itself.

## Line G, which came later

It was set by the coordinator after lines A to F, with the order for `sharpest`.

| Line | Pass | The input that must fail |
| --- | --- | --- |
| **G** | on the outline review's own counts, of its 8 blurred things that lie whole in the kept windows at least 6 are named never sharp, and of its 180 real pieces at most 17. And at ten mended places by lot the sharpest shot is the picture lane's own or a sharper one | a rule that names everything never sharp, which fails the second half; a rule that names nothing, which fails the first; a plane 12 away, which must have less detail |

**What was not done in the right order.** This table was written down after the first run of line G. And the
bound of `sharpest`, .25, was chosen with the counts of a first form of it on these same 188 things in
sight. So they are no fresh input for it. No other labelled set was at hand: the beetle's kept window
holds none of the blurred things that were labelled there.

## Line H, which came last

A second review of the same beetle asked that `fallen` name what was added too, and say of each light which
picture the sharp planes are on, or that no shot is kept there.

| Line | Pass | The input that must fail |
| --- | --- | --- |
| **H** | the candidate without the grid against the newer final: 2566,2980 green "fell and is real"; 2606,2824 green "added and is false"; 3110,5583, 2496,4511, 2368,4507 and 3348,5711 "no shot is kept here, nobody can say". In the file with both changes the same first two. Told beside it: the nine other places that the review calls real, one by one | the call as it was: it has no word for what was added, and names the arm among those that no plane shows |

The two bounds, .85 alike and .06 more than with the other picture, were chosen on the first of these two
pairs. The 195 mends of line D are a pair that they were not chosen on.

## Line J: each judge is given its own reference

A second picture lane tried the calls, pinned before review, on the black jewel beetle, whose finish is
another one. With the finished sharp shot itself as the new picture `nearer` said farther at a third of the
places, and `fallen` called lights of that shot false. The first lane's review had asked for this test and it
was missing.

| Line | Pass | The input that must fail |
| --- | --- | --- |
| **J** | `python -B itself.py beetle`, `one`, `two`, `three`: the sharpest shots stand in the place of the mends. `nearer` refuses, or says farther at none and nearer at 95 of 100 or more of the places where it answers. `fallen` refuses, or calls nothing false that this shot adds where its own plane is among the sharp ones. A shot has one depth: the blur that it brings of another depth is false, and that is told apart by the drawing of its plane at the spot, under a tenth of the sharpest | the calls as that lane had them, 8f5dc1946, on the beetle |

This was written after the beetle's figures for `nearer` had been seen, and before any of the scarab's three
windows was run.
