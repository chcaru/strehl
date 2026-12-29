# The black jewel beetle's worst lost places mended, as a trial

2026-12-28. Lines first: [pass-lines.md](pass-lines.md). For this photograph only, not timed, not
cleared. **This is a trial and no candidate.** The one kept window of this animal was filled by an
older program whose version line ends in `-dirty`, and without `STREHL_SITE_HITS=reject`. On a clean
window of the same place [mends.py](mends.py) runs again with no step by hand, and only that result
may be shown as a picture.

## Which picture, and why this one

MEASURED, by reading `window.json`, `run.json` and `finish.json` of every kept store:

| Chosen picture | Kept windows | Of the animal in them | Of it searchable | Made its base merge |
| --- | --- | --- | --- | --- |
| Black jewel beetle | 1, of 131 planes | 17.1 % | 6.8 % | strehl d496e64911e1, a kept clean program |
| Rainbow beetle, the mix | 0 | 0 | 0 | two merges, mixed |
| Dragonfly | 1, of 151 planes | not asked: no chosen file | | |
| Green scarab, for comparison | 3 | 24 to 25 % | | two merges, mixed |

"Searchable" is 500 px and more from a cut edge, where `lost` judges.

## The place for a clean fill

- **Place**: round 4368, 3856, 2592 x 2592 px, from 3072, 2560 to 5664, 5152 of the upright merge
  (6336 x 9504). 131 planes, all that the merge used. It searches 3572 to 5164 by 3060 to 4652.
- **Switches that act when it is filled**: `STREHL_SITE_HITS=reject`. In the merge:
  `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`. After it: `STREHL_GLINT_LAYER_RING=layer`. These
  three are all that `run.json` of the chosen master names.
- **Needs**, by `real-fill.py --dry`, with the kept program de6b1b86df55: up to 34 GB of memory, 1.5
  to 3 minutes on the card. The older window of this size takes 6.5 GB of the disk (this said 27 GB,
  which is the memory that must be free). It starts at once with 45 GB of room, or at 37 GB after 30
  minutes of watching. UNVERIFIED: the dry run had a stand-in for the folder of shots, so it did not
  count the planes.
- **Ready to go**: `python -B clean-fill.py --go`, once and only once, on the coordinator's written
  word. It looks at the quiet flag, 45 GB of room, 45 GB of disk and the PC's other heavy work, and
  refuses. What counts as such work stands in a file outside the repository, which the variable
  `FILL_BESIDE` names; without it `--go` is refused. It makes the dry run first, fills into a new store,
  and stops when that store is there already. Without `--go` it looks and starts nothing. MEASURED: the
  look refused for the room and for other work that ran. With a stand-in for `real-fill.py` the whole
  way was walked, and a second call was refused.
- **Where the shots lie.** No kept window says it. The script reads the folder out of
  `result.four-shot-groups.json` beside the chosen render, and prints no name. It takes it when that
  record names one folder and as many groups as the window has planes, and when the placement has the
  fingerprint that the window wrote down. After the fill it holds the fingerprints of all shots
  against the older window's. The list that `real-fill.py` reads is removed at the end.

## What rests on the old window and would move

- **The hits that it kept.** A clean fill refuses hits on dark ground only. By the engine's own words
  it leaves one that stands on skin of over a tenth of its height. So the search for them is needed
  after a clean fill too.
- **The numbers of the finish.** The window has none of its own. They were rebuilt by another lane
  from the whole picture (`beetle-finish.json`). A clean fill writes them.
- **The noise.** The window has none in it, so the calls take the camera's from a table (`camera=`).
- **The planes that `lost` names**, and so each mend's share of sharpness, by the grain of the two
  fills.

Not at risk: the merge itself. The untouched window, folded and finished, gives the chosen merge back
in 575 of 576 cells of 64 px. Middle difference 1.0 of 65535, worst 173.6. Without the haze switch it
does not, as it must not. The one cell, at 4980, 3572, is left out of all mends.

Could the same mends be laid into the candidate of 2026-12-27? Not by this window. That file has a
newer merge under it, whose program is lost. ARGUED: a clean window with that merge's switches could
carry them.

The same question put to the green scarab's final, and what came of it: [scarab-discs.md](scarab-discs.md).

## The four whole runs

Each started in an empty folder, by the same call, with the window as its only input.

| Run | What the script did with a real light that a mend dims by over a fifth | Mends that stay | Real lights lower by over a fifth |
| --- | --- | --- | --- |
| First | Nothing | 95 | 34 |
| Second | Took the whole mend out | 68 | 25, all at .84 or more of their own shot |
| Third | Kept the old light in a disc as wide as the light, by a rule for its width that was wrong | 102 | 0 |
| Fourth | Keeps the old light in a disc that starts at 2 px and grows by 2 px while the light is still dim | 106 | 0 |

The third run's discs were too wide: 24 of 70 had 12 px, and eight of them kept a band of the smear
that the first run had cured. It was stopped after its loop. The first and the second run counted as
real a light under .8 of its own shot too, and the later ones hold to the strict words of the line.

## The mended picture

MEASURED, `python -B mends.py WINDOW OUT`, on the chosen file of 2026-12-26 (sha b8ac250fd52e). `lost`
named 1,043 places, 551 of them without a doubt. The worst 120 were taken, 4 touch the cell that is
not given back, and 116 were mended. 10 were taken out again, and **106 mends stay**, of 24 to 35 px
radius. The distance to the finished sharp shot falls to 0.47 of what it was, at the middle place. The
best is at 0.13, the worst at 0.89. This number leans to the mend, which was made of the planes next
to that shot.

The file is `trial-4/files/black-jewel-beetle-b-deep.tiff` in the lane's scratch, sha 581199fffd06.
The deck for a blind reader lies beside it in `deck`, 53 cards. Its sealed key, sha 9ad5a565c176, was
moved to `deck-key`, for it should not lie where the reader works. `judge(folder).read(...)` opens it
only when it lies in `deck` again. The reader called the mend nearer at 41 of 41 true pairs, some 20
separate places, and farther at none.

**The discs.** 81 lights keep the light from before, 39 red, 9 green and 33 blue. 53 of them needed 2
px, the smallest, and 2 needed 8 px or more. They stood 8 to 105 steps of 255 high. 7 came from
`fallen` and the others from the search by hand. Each has its place, its size, its colour and its
light before and after in [mends.json](mends.json). `trial-4/discs.png` in the scratch draws each four
times: the shot, the chosen file, the mend without the disc, the mend with it.

What the eye sees, by the author, who is not blind and looked at all 106: at 3 times, smears turn back
into the grain of the skin, and flat patches and red ones that no shot has are gone. The smear at 4200
to 4300, 3880 is mended again as in the first run, with the hair at 4284, 3872 whole. Two flat spots
of some 8 px are left in it, near 4210, 3858 and 4275, 3862, where discs lie. At full size, side by
side, the author sees that the smear is gone. The two spots need 3 times. At half size no difference
is seen. [smear.jpg](smear.jpg) shows the finished shot, the chosen file, this run and the first run.

**One place that a disc made worse.** At 4061, 3853 lies a violet light, 14 px long. The mend had it
whole. Three discs, at 4067, 3858, at 4068, 3854 and at 4073, 3852, put half of the old light back, so
it stands there half old and half new. It is seen at 3 times ([violet.jpg](violet.jpg): the shot, the
chosen file, this run, the first run). The author leaves it, for the rule was written first.

**Why, and a question.** The rule, like line 3, asks how high a light stands over the ring round it.
That height also falls when the ring gets brighter. MEASURED: of the 81 lights only 16 get darker
themselves by over a fifth (this said 13, counted in a file that held some discs already), and 33 do not get darker at all, among them the three on the violet light.
So most discs keep old light where the mend took nothing from the light itself. For the clean fill the
author would ask both: the height falls by over a fifth, and so does the light itself. That is looser
than the line, so it is not the author's to change.

**Three rules, and a blind reader decides.** The first reader measured that 71 of the 81 discs take their
place farther from the shot, and 4 nearer. So the coordinator set three rules against each other. A lays
a disc where the height falls, 81. B asks that the light itself falls too, 16. C is the reader's, and asks
that it falls under four fifths of the shot's level as well, 0. `mends.py WINDOW OUT A`, `B` or `C`.
[second-deck.py](second-deck.py) made one card for each of the 81 lights, with 16 hidden checks: 97
cards in `second-deck` in the scratch, the key in `second-deck-key`, sha b4d1db0c4767. The rule that lays
the farther side at the fewest lights is the rule for the clean run. The line was committed before a card
was drawn.

Every card comes from `discs.png`, which holds the four pictures px for px, so nothing was folded. A
light with other discs near it shows them all on the one side, and none on the other.

**Rule C stands. It was settled by a blind read, and not by the author or the coordinator.** A reader who
had never seen this work read all 97 cards. The answers were sealed before the count and lie here as they
are: [second-deck-answers.json](second-deck-answers.json), sha
4268ec7d8602b3044d461abace755b501dbd49898c093ad64bd58ecc0a219095. The coordinator counted them with
`second-deck.py count`. No slip in any check.

| MEASURED, 81 lights | |
| --- | --- |
| The mend nearer, alike, the disc nearer | 62, 16, 3 |
| Lights where the rule lays the farther one | A 62, B 14, C 3 |
| Its discs | A 81, B 16, C 0 |

The clean run is `mends.py WINDOW OUT C`.

*The 81 answers are not independent.* Several places come back on more than one card. Lights whose cards
overlap, under 33 px apart, join into **35 separate places**, one of them with 18 lights. At 25 of the 35
the mend is nearer at some light, at 3 the disc is, at one of these both, and at 8 all is alike. Joined
under 90 px, as the first review did, they are 14.

*What made cards hard*, by the reader: both sides often differ from the shot in the same way, some places
are very dark, and places come back.

*The three lights where the disc was nearer*, and why C lays none there:

- 4859, 4179 red: the level falls to .91 of the old and .92 of the shot's. Nothing to see: the two sides
  differ by 4 steps at most, and the reader was not sure.
- 4222, 4125 blue: the blue does not fall at all, it is full in every picture. The mend brings too much
  red into the rim of a glint, up to 143 steps in 16 px. At 3 times one sees a small white cap, larger
  and whiter than in the shot. A rule about darker lights cannot see that.
- 4027, 3264 red: the level falls to .83 of the old, just above four fifths, and to .61 of the shot's. The
  sides differ by 18 steps at most. The author sees no difference at 3 times. Both are much softer than the
  shot.

**Line 3 by C's measure, on the trial file as it lies (with the discs of A).** The author asks it of every
light, also where the height did not fall. MEASURED: it names 3 lights, none of them at a disc, so on this
file the line would not pass as it is worded:

- 3603, 3826 and 3606, 3832, red: the rim of one flat green patch that no shot has. The mend took it
  away, and the shot is dark there too. It ends some steps darker than the shot.
- 4336, 4079, red: 59.6 before, 42.3 now, 55.7 in the shot. It lies in a blue hollow between pale
  fields, and the form there is nearer to the shot than before. The red alone is lower.

Seen at 9 times, none is a light lost. Rule C laid no disc there, for it is asked only of lights whose
height fell too. The control: of 60 lights wiped in one colour, C's measure names 54 and the ring's all
60. So the ring's count beside it is needed: a small light on bright ground can go while the level falls
by less than a fifth.

**In the clean run nothing named stays unjudged.** `mends.py` gives each such light and each patch of the
9 px squares a card of its own in the blind deck. On the trial's file that would be 18 cards: 3 lights, 14
patches and the glint's rim at 4222, 4125. The lights that only the ring names get cards too, 60 at the
most. On the trial's file there are none, for its discs hold them; without the discs there will be some. A mend that the reader calls farther goes whole, by
`mends.py WINDOW NEW C after OUT`. Tried with a made-up reader on the kept record: three cards took out
two mends, and a deck with slips took out none. UNVERIFIED: the folds and the deck of that path, which
wait for the clean window.

Every mend stands in [mends.json](mends.json) with its place, size and planes, and in the `every-mend`
pages at 3 times: the shot through the finish, the chosen file, the mended file.

## The lines

| Line | Fourth run, 106 mends | What must fail or be found | |
| --- | --- | --- | --- |
| 0. The window gives the chosen merge back | 575 of 576 cells | Without the haze switch 99 of 576 | One cell left out |
| 1. Every mend listed, crops at 3 times | 106 of 106 | | PASSED |
| 2. No ground px lit | 0 lit, 0 gone black | not planted here | PASSED |
| 2. Every changed px within a mend and the finish's reach | reach 36 px to each side, by the finish's own definition. 0 of 321,364 changed px lie farther out, the farthest at 20 px | A spot 60 px off every mend: 284 px named | PASSED |
| 3. No real light dimmer by over a fifth | 0. 448 lights fell by over a fifth, and the finished shot has none of them at four fifths | 20 of 20 wiped in one colour named | PASSED by its old words, down to the floor. By C's measure 3 are named, see above |
| 4. Folds by the kept program only | de6b1b86df55 | | PASSED |
| 5. A blind reader | 41 of 41 pairs nearer, 0 farther | 12 of 12 checks read right | PASSED |
| 6. Nothing placed, one sheet | trial-4/for-the-owner.png, 3 times, marked as a trial | | PASSED |
| The author's: planes twelve away | nearer at 0 of 106 | | PASSED |
| The author's: hits of one site | 0 left | 15 of 20 planted ones found | **FAILED**: the search is blind where a hit sits on a real light |

**Line 2.** The reach is the widest step of the finish's last row, `look.py`, which alone runs again:
a blur of sigma 9, and OpenCV cuts it at 36 px. MEASURED on one bright px: 36 to each side. The second
run was held against 15 px, which came from a mend, and stays failed.

**Line 3's floor** is 8 steps of 255 over the ring round the light, each colour by itself. A broader
or fainter light is not asked. The ring is 5 x 5 to 11 x 11 px, and the 0 hangs on it. MEASURED over the
reader's narrower ring, 2.8 to 5.6 px, floor 6: 94 real lights stand lower by over a fifth, 41 red, 25
green, 28 blue. In 6 of them the brightest px falls by over a fifth too. The reader looked at the 24
largest, and none is a loss.

**Small faults.** `q` is one mean over a whole place and cannot see a fault of 5 to 12 px. So `mends.py`
now tells the same distance in squares of 9 px. MEASURED on this trial: 286 px in 14 patches lie farther
than before by 30 % and 4 steps, and 75,385 px nearer by as much. Both counts are the reader's own.
UNVERIFIED: rules B and C, and what is told beside the lines, have not gone through a whole run yet.
Their functions were tried on the kept files, and the end of the routine on the kept record. One run with an early form of B was stopped, unused.

**What `fallen` leaves unsettled**: 2,195 lights. 40 of them, by lot, were read by hand at 6 times by
the author, who saw the names. None is a real light lost and none a false light added. 27 are nearer
to the shot than before, at 11 no difference is seen, and two are doubtful: at 3982, 3287 the mended
light is pinker than the shot, and at 4318, 3325 a disc keeps a pink that the shot has not. That is
1.8 % of them. With none of 40 found, up to some 7 % of all could still be bad (DERIVED, the rule of
three).

**What the mends add.** 2,059 lights stand higher than before by over a fifth. 327 of them stand under
four fifths of their new height in the finished shot. The 36 largest were looked at. The shot has a
light at each, and the mend shows it stronger. The author sees no light that the shot lacks.

**The hits of one site.** 18 of 20 planted ones were found in the second run and 15 of 20 in the
fourth, by another lot. MEASURED: all seven that were missed sit on a light that is really there. At
six the neighbour planes hold .20 to .51 of it in the same colour, at the seventh another colour holds
.40. The search takes them for points of light, as its rule says. A clean fill does not make the line
needless. `STREHL_SITE_HITS=reject` takes a hit only where the ground round it is under a tenth of its
height in every colour, and in each lot one of the 20 stood on ground so dark. So a clean window can
hold such a speck on lit skin, and this search will miss some of them.

## How the ranking of the next fills was made

`python -B rank.py truth | signs | try | rank`. No window was filled for it.

`lost` was asked in the four windows that are kept, three of the scarab and one of the beetle. That is
the truth, 9,523 lost cells of 8 px. Four signs that need no shot were then held against it, in
squares of 256 px:

| Rank agreement with the lost cells | Beetle | Scarab one | two | three |
| --- | --- | --- | --- | --- |
| The rim of the glints, 1 to 6 px wide | 0.63 | 0.95 | 0.76 | 0.82 |
| Disorder of the render's depth map | 0.54 | 0.30 | -0.08 | -0.17 |
| Fine drawing | -0.52 | 0.27 | 0.01 | 0.50 |
| Cells of the fine grid, by `stripes` | -0.26 | none there | 0.35 | -0.04 |

All four together, fitted on the scarab, foretold the beetle the wrong way round (-0.24). So only the
rim is used. That was chosen after the numbers were seen. With a window left out it foretells the
scarab's three within a factor of 1.5 of the count, but the beetle at a third of it. So each animal is
scaled by its own windows, and the numbers of the two animals must not be held against each other.

`stripes` names 25 cells of the fine grid in the whole beetle and 3 in the scarab's final. There is
nothing to fill for.

**The black jewel beetle.** Windows of 2592 px, of which the middle 1592 px can be searched:

| | x, y | Lost cells foretold | What lies there, and how one would be fooled |
| --- | --- | --- | --- |
| 1 | 2296, 5864 | 7,900 | The broad mirror on the left wing case. Much of the rim is of one burnt area, and there may be little drawing to win |
| 2 | 4504, 5144 | 4,000 | The mirror on the right wing case, and a sixth of it is searched already. The same doubt |
| 3 | 2648, 4440 | 2,100 | The left rim of the neck shield, with pits and hairs, the mirror image of the place where this trial gained most. The author would fill this one first |
| 4 | 2088, 7448 | 1,700 | Many small glints on an even wing case. Many rims and perhaps nothing torn |
| 5 | 2680, 2808 | 900 | Pits on the neck shield. The depth map is in the greatest disorder here |
| 6 | 4536, 3192 | 500 | Half of it is searched already. Not worth a fill |
| 7 | 2904, 5672 | 400 | What is left beside the first |
| 8 | 936, 3368 | 300 | A leg's root. Only a third of it is animal |

**The green scarab's final.** x, y are px of the merge. The file's are x + 44, y - 181:

| | x, y | Lost cells foretold | What lies there |
| --- | --- | --- | --- |
| 1 | 3256, 4088 | 10,900 | The middle of the wing cases, all rough and full of glints |
| 2 | 2968, 5176 | 6,000 | The same skin, further back |
| 3 | 3288, 2504 | 4,600 | The small shield between the wing cases. Nearly half of it is searched already |
| 4 | 1672, 4696 | 1,700 | The left edge and a leg |
| 5 | 4840, 3640 | 1,600 | The right edge, with hairs |
| 6 | 4360, 5288 | 1,200 | The right edge further back. Three tenths searched already |
| 7 | 2504, 8104 | 300 | A foot. A fifth of it is animal |
| 8 | 4232, 6136 | 200 | The hind edge |

How the whole list would fool one: the number counts cells that `lost` would name, and not cells that
can be mended, or that anybody sees. Of the beetle's 1,043 places 492 were in doubt. A rim round a
burnt area counts as much as one round a pit. And the numbers rest on squares that overlap by half in
few windows.

## The bench

The calls came from the lane `tb-near2`, pinned at 8f5dc1946 and not reviewed: `lost` with its doubts,
`near`, `finish` with `measured=`, `through` with `.lay` on this finish, `nearer`, `fallen` with
shots.

**What worked.** `through` had never been tried on the beetle's finish. It gives the chosen file back
to the px. `lost` named the same 946 places and 2,607 cells in the scarab's second window as main's
did in the first lane, and 1,252 and 3,501 in the third. `fold` kept 52 small lights of another depth
by itself.

**Gaps and faults, the worst first**, each with an input that a reviewer can run again:

1. **`nearer` is blind on a finished file of this look, and an answer does not say so.** Give it the
   sharp shot itself, taken through the same finish, as the new picture. It says nearer at 16 of 116
   places, alike at 48, farther at 38. `python -B gaps.py WINDOW OUT`. Its print does warn, for the
   blurred control passes at 24 of 106. But `.places` and `.count` carry no warning, and a script
   reads those. It leads the shot to the picture's colours by one map fitted round the place, and this
   finish is not one map. In the light of the merge it told right at 111 of 116. Wanted: refuse when a
   control passes too often, or take the shot through the finish, as `judge` does.
2. **A light of one or two px can smear, and a mean does not see it.** The plainest case, on the green
   scarab: the blue light at 4068, 5271, two px wide, from `both-3` to `both-4` in the first lane's scratch. Its
   brightest px falls from 38 to 29 steps, where the shot has 43. The mean of 3 x 3 px does not fall, 21.7 to
   22.1: the same light lies on more px. So rule C and line 3 asked by it do not name it. The ring's
   measure, which takes the brightest px, does: 15 to 5, the shot 19. MEASURED: **`fallen` does not name it in
   blue either.** Its ruler is the mean within 1.3 px, and by that the light stands 4.7 steps high, under its
   floor of 6, so it is never asked. It names the place in green and in red. Wanted: ask a light's
   brightest px beside its mean, in `fallen` and in every call of its kind.
3. **`fallen` speaks against sound mends in the same way.** For the shot itself as the new picture, as in 1,
   it says 86 times "added and is false" and 211 times "fell and is real". On the first turn's mends
   32 of its 34 false lights are nearer the finished shot than before.
4. **`t.lay((w, fin, a.near))` cuts the rims of the mends.** `fold` lets a mend end up to 16 px past
   r, where it finds a quiet way. `lay` takes a disc of r. In the first run 46,669 of 224,353 mended
   px, 21 %, lay past r. The page's own example lays it so. Way round here: a mask made of `a.laid`.
   Wanted: `lay((w, fin, a))`.
5. **No call takes a sharp shot through a finish**, place by place. It is the one referee that told
   right here, and it took 25 lines by hand (`referee` in mends.py).
6. **No call opens all that `finish` may take.** `finish(window(F).wide, ...)` is refused for its
   outer 256 px, and there is no word for "the rest". The way round uses private names (`opened` in
   mends.py). Of these `w._rect` is as the picture lies and `w.where()` is upright, and that fooled
   the author once.
7. **`sheet` takes no picture that `through` gave**, nor its `.codes`, though `judge` does. It takes
   the file, and then prints "as Strehl develops it" over it, which is not so.
8. **`windows(S, stores)` without `animal=` starts a program** and waits behind the quiet flag without
   a word, though its page says no program and no card. With `animal=` it took seconds.
9. **`lost(w, at='grid')` keeps nothing.** The same window and merge are read anew each time, from 2
   to 15 minutes here, as busy as the disk was.
10. **`real-fill.py --dry`** prints a stack's label as "the folder above the placement of" it, and a
   kept window cannot say where its own shots lie, so the planes were not counted. The way round is in
   clean-fill.py.

**Seen in the picture, and not the bench's**: thin green bars inside bright violet lights, 1 px wide
and 3 to 4 high. The chosen file has one at 4658, 4214 to 4216, and a second at 4662, 4213 to 4215
([green-bars.jpg](green-bars.jpg), 49 px round 4659, 4209 at 9 times, on the right its green alone).
MEASURED in the chosen file: red falls from some 190 to 30 there, while green and blue stay at 240 and
200 to 255. So it is a hole in the red, and not green light. The finished shot has one at 4062, 3850
as well, where the chosen file has none, and the mend brings it in. Left as they are, for a lane of
its own.

**The two numbers.**

| | This lane | The first lane, first round |
| --- | --- | --- |
| Lines of Python by hand | 1,115, of which mends.py 546, checks of the judges 183, the ranking 156, the second deck 130, the call for the clean fill 100 | 908 |
| Bench calls used | 12: `stack`, `through`, `window`, `windows`, `lost`, `fold`, `finish`, `nearer`, `fallen`, `stripes`, `sheet`, `judge` | 10 |
| First result that a reviewer can repeat | 13 minutes: the account. 4 more to the chosen file from `through`, and 56 in all to 112 of 116 mends nearer by hand | 7 minutes: the cover of the windows |

The work that the first lane did by hand, choosing, mending, laying in, drawing and the deck, is one
script now. But much of the rest went into finding out which of the new calls can be believed.

**The author's slips.** The view of the specks showed a control in the place of the mended file, and
nothing was read from it. A fold of 2 places from an older run was taken up by a file name that told
only the turn; a check of the count stands there now. The ranking first took the searched part from
the wrong coordinates. A program of this lane was stopped by a number found after its start, not
written down at it; it had ended by itself. In the third run the discs were sized by a wrong rule, and
twice a control was drawn in the place of the mended file before the count of its px told so.
