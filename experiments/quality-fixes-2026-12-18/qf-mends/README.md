# The green scarab's worst lost places, mended by the bench's new calls

A candidate of the green scarab: the newer final with 195 places beside glints and the roots of 2
hairs merged anew, from the few shots that are sharp there, inside the three windows of its shots
that were kept. For this photograph only, not timed, not cleared. The pass lines were committed
before any run, in [pass-lines.md](pass-lines.md). Of the lines 0 to 4, which were measured,
1, 2 and 4 failed as they are written. A reviewer looked at the first candidate and asked for
[a small second round](#the-second-round). The sections before that one tell of the first candidate,
with what the review put right in them. Where it says so a figure is the reviewer's, and the rest
was run and read by the author. The reviewer has looked at the second candidate too: place it as a
candidate. [One disc more](#the-third-candidate) makes the third, which is the one that stands.

![Three of the mends at three times: the sharp shot, the newer final, the candidate](three-mends.jpg)

## Which picture it is laid on

On the newer final, and not on the candidate without the grid. That candidate has costs of its own
and is not chosen yet, and on it nobody could tell what a mend did from what the other change did. 2
of the 197 mends touch px that the candidate without the grid changes too: 4420,4852 and 3668,2592
(MEASURED, `pack.py`). x, y here are px of the upright merge.

## What the windows cover

MEASURED, `python -B base.py`: they hold 54.7 % of the animal. `lost` judges nothing within 500 px
of a cut edge, so 23.7 % of the animal was searched. The merge that the newer final is a mix of was
folded again in each window and mixed by the same mask. It parts from the kept one by under 0.0018
of the root of the light at 99 px of 100. The finish over it gives the newer final's file to the
pixel: 0 px differ.

## The mends

MEASURED, `python -B mend.py <one|two|three> first|second|chosen`:

| Window | Places that `lost` names | Looked at | Refused | Mended | Lost cells before, after |
| --- | --- | --- | --- | --- | --- |
| one | 326 | 49 | 9 | 40 | 919, 510 |
| two | 946 | 80 | 2 | 78, and 2 roots of hairs | 2,607, 1,755 |
| three | 1,252 | 81 | 4 | 77 | 3,501, 2,622 |

The 15 that were refused, each with its reason, stand in [choose.py](choose.py). Ten were asked as
lines, and there the plane that `lost` names is a blurred disc. Three show next to no difference.
One gains no more than the grain gives. One lays a blur over the skin behind a glint. After the
mends `lost` still names 1,883 places, most of them weaker.

In the merge the glints themselves were torn. In the finished file the layer over the glints had put
most of them right already. So what the finished picture gains is mostly the skin beside the glints:
rings, smears and dull patches go, and fine lines come back.

Hairs: `lost` does not say which of its places is a hair. `hairs.py` asks for grey lines by itself.
Of the 102 lines that it drew in the three windows, the author's eye found two real losses, both the
last px of a hair before the flank.

## The pass lines

| Line | Result | Figure |
| --- | --- | --- |
| 0, enough to work on | PASSED | 23.7 % of the animal is judged, 5 % were asked |
| 1, every mend nearer the sharp shot | **FAILED** | q is 0.60 to 0.99, and 64 of 197 are at 0.90 or less |
| 2, nothing else moves | **FAILED** | 5,044 px beside the parts move by over half a step, 6.4 at the most. Over 100 px away none moves |
| 3, the ground stays black | PASSED | 0 px of 39,377,547 |
| 4, no light is lost | **FAILED** | 50 lights fell, and 31 of them are in the shots by the rule |
| 4, no hair is lost | **FAILED** | 11 cells keep under half of what they kept before |
| 5, the blind reading | read by the reviewer | 28 true pairs: the candidate nearer at 19, alike at 9, the newer final nearer at 0 |

MEASURED, `python -B check.py nearer still lights cells`. What each failure is:

- **Line 1.** Its controls did fail, as they must: twelve planes away 197 of 197 over 0.90, blurred
  by 2 px 197 of 197, and the five places at which the author's eye had written down a disc over
  sharp drawing 1.04 to 3.29. But the shot was laid in without the layer over the glints and the
  restoration, which both pictures have. That lack is most of the distance on both sides. A second
  figure was written down before it was run, with the shot through those two steps as well: q is
  0.18 to 0.83, middle 0.43, 197 of 197 at 0.90 or less. The controls fail there too: 1.13 or more,
  1.19 or more, and 1.28 or more at the five discs. Two other blurred mends, over ground without
  drawing, are at 4.3 and 17. The line stays failed. The review's count, by a measure of its own
  without any finish of the bench: 182 of 197 nearer and 193 of 197 more alike in the fine drawing.
  It lays the failure to the measure, and calls the second figure evidence and no pass.
- **Line 2.** The look at the end of the finish reads round each px, so it moves px up to 48 px from
  a part. Nothing was done about it, and the author had not looked at the worst px when this was
  written first. The reviewer did: the most, 6.4 steps, is at 3180,1493, and at 6 times nothing is
  seen at the six worst places. That look, and not the author's word, is why the line is taken as
  too tight for this finish.
- **Line 4, lights.** **This search was blind to all but the brightest colour at a px.** A green
  speck beside a red band is not the brightest there, and the review found three real specks that
  had dimmed so. The second round searches each colour. What this one gave: it found 20 of 20 lights
  that were wiped by hand, in all three colours at once. In the first
  candidate 55 had fallen, 36 of them in the shots. Five were real by the author's eye: sharp in a
  shot of another depth. Four small discs were taken out of the mends there, by hand, and the
  candidate was made again. Of the 50 that are left each was looked at beside its shot: they are
  pieces of rings and smears. The rule calls 31 of them real, for the shot that is sharpest at such
  a px is often one with a blurred disc over it, and its rim is a light too.
- **Line 4, hairs.** The author looked at all eleven cells. By that eye, in ten the drawing that is
  said to be lost is the rim of a disc in a plane where the glint is blurred. One went from just
  over a half to 0.498.

Told besides (MEASURED, `check.py seams`): along the edges of the parts the light climbs by 19.27
steps a px before and 19.45 after, and by 20.12 in the shots; the worst part gains 1.46. That is a
mean over whole edges, and it hid five places at which a mend stopped in the middle of a smear or of
a red patch, with a border that is seen from 3 times on. The review found them, and the second round
carried them on. In the merge the gain was at least 7.3 times the shot's grain at
every mend. The Python programs ran under a guard of 6 GB; the memory of the engine was not read. No
timing was taken.

## The second round

The review asked for three things and no more. Its lines and what the author runs for them were
committed before the round's first figure, at the end of [pass-lines.md](pass-lines.md). The second
candidate is a folder of its own, and the first one is left as it was.

![The five borders at five times: the newer final, the first candidate, the second, the sharp shot](five-borders.jpg)

### Five cut borders: all five carried on

None was taken back. At each the planes that the mend was made of were merged once more over a wider
place (`carry.py fold`). There they are clean and sharp up to the end of the fault, and the new part
joins what lies round it without a step. MEASURED, `python -B colours.py same`: root mean square
distance over the added px from the shot through the whole finish, in steps of 255.

| Border | What went on to its end | Added px | Newer final | First candidate | Second |
| --- | --- | --- | --- | --- | --- |
| 3413,2201 | dark skin with its specks, to past a faint arc at 3447,2213 | 1,460 | 14.98 | 12.80 | 3.44 |
| 3411,2519 | dark skin, where half of a yellow streak still stood | 347 | 15.30 | 13.13 | 4.23 |
| 3839,2653 | the red band, and the end of a yellow line went | 869 | 9.21 | 6.22 | 2.91 |
| 2289,2763 | the red arc | 561 | 8.13 | 7.43 | 3.66 |
| 2087,3180 | the red patch with its specks | 902 | 13.61 | 12.72 | 2.37 |

The cuts came from `lost`, which ends a place at its cells of 16 px. How far each part goes on was
drawn by the author's eye beside the planes, and stands in [choose.py](choose.py). The first drawing
at 3413,2201 stopped across the arc and was widened once.

### The search, colour by colour

MEASURED, `python -B colours.py control | search`. Its first form failed its own control: it named
the three specks of the review in the first candidate, but only 18 of 20 points that were wiped in
one colour. On a slope the flank beside a lost light had stood in for it. The search now asks the
very px as well. After that it named 20 of 20 with the same lot, and 20 of 20 with another.

With the parts carried on and the three discs of the review it named 1,089 places in 24,034 lights of
one colour. The author looked at all of them beside the shot and the planes of every depth, and at
169 places once more, larger. Six more discs came of it. After them it names 1,085, and those near a
disc or the widened part were looked at again. The reviewer's own search (`r25`), run by the author
on the new pictures, names 42 places, and those were looked at too. (46 was the count in the first
candidate, and this record gave it here by mistake.) What is left is the rims and rings of blurred
glints, their grain, and haze that went, but for the three told below and for 4261,4881, which the
author had passed over.

**Held back, nine discs of 4 or 5 px**, three by the review's word and six from the search. Steps of
255 over the ring round the place, red, green, blue (MEASURED). "Second" is after the disc.

| Place | Newer final | First candidate | Shot | Second |
| --- | --- | --- | --- | --- |
| 3184,1486 | 10, 39, 26 | 7, 27, 17 | 9, 34, 23 | 12, 40, 26 |
| 3166,1486 | 5, 15, 17 | 1, 11, 9 | 3, 13, 10 | 6, 15, 17 |
| 3642,2225 | 14, 22, 36 | 10, 17, 37 | 14, 25, 38 | 13, 22, 36 |
| 3518,2762 | 57, 55, 28 | 55, 57, 22 | 56, 63, 25 | 56, 55, 28 |
| 3183,2134 | 5, 27, 26 | 10, 35, 20 | 15, 39, 28 | 4, 26, 21 |
| 4242,5374, a fine blue line | 9, 17, 33 | 7, 12, 30 | 10, 17, 32 | 8, 15, 33 |
| 3100,1875 | 94, 126, 52 | 85, 126, 41 | 82, 127, 42 | 94, 126, 52 |
| 3759,2569 | 9, 37, 37 | 7, 36, 36 | 20, 47, 45 | 8, 37, 37 |
| 3424,2183 | 16, 30, 28 | not in a part | 14, 28, 26 | 16, 30, 27 |

The last lies in a part that was carried on. There the new part alone had it at 12, 25, 24. At
3183,2134 red and green lose by the disc what the mend had won, since the order is to hold a light
back when one of its colours fell.

**Named, real, and not held back, three.** Each is a bright green or blue glint whose red alone is
less, and the shot has as little of it. The reviewer's figures for the red over the ring: 5, 19 and
23 in the shot through the same finish, 6, 17 and 22 in the candidate, 13, 28 and 31 in the newer
final. In the light itself, before any finish, the reviewer found the red point as high in the mend
as in the merge or higher. What went is red haze.

| Place | Newer final | Second candidate | Shot |
| --- | --- | --- | --- |
| 3931,2677 | 13, 117, 93 | 6, 119, 85 | 5, 120, 94 |
| 4123,4511 | 28, 87, 95 | 17, 92, 100 | 19, 91, 101 |
| 4294,4882 | 31, 60, 73 | 22, 52, 77 | 23, 52, 78 |

**The five that the review could not decide: none is held back.** By the author's eye none has a
point in the planes.

| Place | Newer final | Second candidate | Shot | What is there |
| --- | --- | --- | --- | --- |
| 3576,2218 | 8, 14, 10 | 5, 12, 10 | 7, 13, 9 | the end of a ring in dark skin |
| 4110,5296 | 1, 24, 38 | 0, 27, 44 | -1, 29, 42 | a pale fleck, not less |
| 2374,2767 | 12, 12, 11 | 7, -7, -1 | 9, -7, -1 | a red smear |
| 2030,3399 | 13, 15, 10 | 6, 8, 8 | 8, 9, 9 | a piece of a ring |
| 3325,1846 | 9, 9, 20 | -2, 5, 17 | -1, 5, 17 | haze between two specks |

### The lines of the round

| Line | Result by the author's run | Figure |
| --- | --- | --- |
| No real speck dimmer by over a fifth | PASSED by eye, with the three glints above told | 42 places named by `r25`, 1,085 by `colours.py` |
| No hair shorter, thinner or gone | PASSED by eye | 238 lines of 4 px or more hold under seven tenths, all rings, smears or rims; the two roots are the same px as before |
| The ground stays black | PASSED | 0 of 39,377,547 px lit |
| No cut border at the five places, at 5 times | PASSED by eye | the picture above |
| No mend that was nearer is farther | PASSED against the newer final | 197 of 197 nearer before and after, and all at 0.90 or less |

MEASURED, `python -B check.py still nearer-whole` and `python -B colours.py same lines`, one at a
time. On the last line there is a cost to tell. Six mends that got a disc are a little farther from
their shot than in the first candidate, for a disc is the newer final's light. Over all that a mend
covered, disc and all, the most is 1.09 to 1.49 steps at 3080,1896, where the newer final stands at
2.64. The lines 1 and 2 of the first round were not opened again. For the record: q through the whole
finish is 0.18 to 0.83, middle 0.43, and 5,118 px beside the parts move by over half a step, 6.2 at
the most.

The deck for a blind reader was not made again, and what it found is of the first candidate.

### The reviewer's last look at the second candidate

These are the reviewer's figures and not the author's. All five lines passed. 0 of 197 mends are
farther from their shot than the newer final was. 0 px of the ground are lit. No hair is lost. The nine
discs are not seen at 5 times. The search has a floor: of faint lights that the reviewer wiped on
purpose it names a quarter at 10 to 20 steps and a half at 20 to 40. So 0 means that none was found,
and only a quarter of the animal could be searched at all.

## The third candidate

The last look told of one close call, a faint greenish speck at 4261,4881. The reviewer does not count
it as a loss, for no single shot holds the light that the merge shows there. Its green over the ring,
by the reviewer: 20 in the newer final, 16 in both candidates, 18 in the shot. The root session reads
its own line strictly, by the newer final alone, and so the speck got the tenth disc.

The disc was laid into the finished picture and not into the merge, because the look at the end of the
finish would have moved px up to 48 px away. MEASURED, `python -B disc.py`: 69 px differ from the
second candidate, 0 of them 5 px or more from the middle, by 25 steps at the most. The green over the
ring is 22.6 now, against 20.4 and 15.9 by the author's measure. 0 px of the ground are lit against
the newer final. The three files were written by the finish's own function, which gave the second
candidate's three files again byte for byte first. By the author's eye the disc is not seen at 5
times, and at 14 times it is a faintly lighter patch. The reviewer has not looked at it.

The ten discs: 3184,1486; 3166,1486; 3642,2225; 3518,2762; 3424,2183; 3183,2134; 4242,5374;
3100,1875; 3759,2569; 4261,4881. Four more are of the first round: 1855,3476; 1952,3434; 3176,1489;
3792,2660.

325 lines of Python were written by hand in this round, against five bench calls: `window`, `fold`
with its planes named, `finish`, `through` with `.lay`, and `render.held`. Another 100 or so, which
drew crops, were not kept. The first result that can be repeated, the five wider merges, stood within
a minute of the start.

## Both changes in one file

The owner has two candidates beside the newer final: the one without the grid
([qf-stripes](../qf-stripes/README.md)) and the third one of this lane. This part lays the mends into
the merge without the grid, takes that through the same kept finish, and makes one file.

### The lines, written and committed before the first run

Set by the root session. **Touched** means: by the first change, a px at which the merge without the
grid differs from the newer merge by a bit; by the second, a px at which a mend's mask is not 0. The
**reach** is 48 px, the finish's. Each line has an input that must fail it, and that is run too.

| Line | What must hold | What must fail it | How it can be fooled |
| --- | --- | --- | --- |
| 1 | Farther than the reach from both changes, the new file is the newer final px for px. The count that is not, and why | One px planted there, by one code of 65,535: the count must be 1 | It is blind to nothing there. But a wide "touched" makes it easy, so the px that are asked are counted |
| 2 | Within the reach of one change alone, the new file is that change's candidate. The count that is not, and the largest step | The other candidate in the place of the right one: thousands must differ. And one planted px | A fault that a candidate has already is taken over unseen. The px within the reach of both are not asked here and are counted |
| 3 | At the two places where both changes meet, 4420,4852 and 3668,2592 in px of the merge: no grid line comes back, and no light is lost against either candidate. Shown at 5 times | The newer final in the place of the new file, for the grid. A light wiped by hand, for the search | An eye that knows what it looks for. The grid count sees no grid narrower than 8 px |
| 4 | Colour by colour against the newer final: 0 real specks dimmer by over a fifth. The 31 specks kept by hand in the candidate without the grid, and the ten discs, keep their light | 20 points wiped in one colour: all must be named. And the older try without the grid from before its specks were put back: the list of 31 must fail there | The search finds a quarter to a half of faint lights (the reviewer's figure). Outside the three windows no shot says what is real, and there it is the eye alone |
| 5 | 0 px lit that are black in the newer final | The candidate without the grid: its 2 px must be named | If the two px are set to black by hand, the line is met by that hand and not by the finish: it is said how many |
| 6 | Cells of the grid, by the call and by the first reader's rule, not more than in the candidate without the grid. No hair shorter, thinner or gone against the newer final | The newer final: it must have more cells by both. Five pieces of lines rubbed out by hand: all must be named | The call finds no small patch and no grid under 2 %. A line filter names no hair that is shorter than itself |
| 7 | No mend farther from its sharp shot than in the third candidate, by more than its disc explains | The newer final in the place of the new file: it must be farther at every mend | The shot is of the planes that the mend is made of. A mend that covers a thing of another depth is not seen |

## Where the bench did not carry the work

- `lost` ends a place at its cells of 16 px and not where the fault ends. That made the five borders.
- `fold(w, inside=lost)` spares what the merge held, as cells of 16 px see it. A speck of 3 px is no
  cell, and nothing was said when one was dimmed.
- `through(...).lay` takes a bare shot without a mark, though it lacks the last two steps.
- Nothing searches two pictures for lights that fell, colour by colour. That lack let three through.

- No call says which windows of a stack are kept. They were found by hand, in the store of another
  lane, and the two stores named for it held none. No call tells how much of the animal they cover.
- A finished picture that is a mix of two merges: the mix was folded and mixed again by hand.
- `lost` gives no picture of its places. The sheets with shot, before and after were drawn by hand,
  and without them the mend that blurs the skin behind a glint would have gone into the picture.
- Nothing holds a mend against a sharp shot that is chosen without asking the mend. Nothing finds
  hairs among the lost places.
- `through` lays a single shot in without the layer over the glints and the restoration, and says so
  in its help. As the measure of a finished picture that misleads: see line 1. `finish(w,
  light=...)` over a merge with the shot laid in it does what was wanted.
- `through` throws away the TIFF and the two JPG files that the finish wrote. They were caught by
  hand.
- `lost` counts the rim of a blurred disc as drawing that a mend takes away.
- `judge` took the two finished pictures and the windows as they are, and made all the pairs.
- `fold(w, inside=lost)` spared what the merge had held only while it was given the answer itself; a
  list of its places loses that, without a word.

In the first round 908 lines of Python were written by hand, against ten bench calls: `window`,
`lost`, `fold`, `finish`, `stack`, `through`, `judge`, and `render.held`, `.only` and `.lay`. The
first result that a reviewer can repeat, the cover of the windows, stood 7 minutes after the start.

## Files

| File | What it does |
| --- | --- |
| [setup.py](setup.py) | the guard, the windows, the two merges and their mix |
| [base.py](base.py) | the cover, and the merge of the newer final in each window |
| [mend.py](mend.py) | names, mends, measures in the merge, draws the sheets |
| [hairs.py](hairs.py) | asks for grey lines that the merge lost |
| [choose.py](choose.py) | what was kept, refused and held back, and what the eye wrote down first |
| [picture.py](picture.py) | the candidate, the shots and the controls through the finish |
| [check.py](check.py) | the pass lines |
| [carry.py](carry.py) | the five mends that were carried on |
| [colours.py](colours.py) | the search colour by colour, the lines, and each mend before and after the second round |
| [show.py](show.py) | the pairs for a blind reader, and the sheet |
| [pack.py](pack.py) | the second candidate's folder and its record |
| [disc.py](disc.py) | the third candidate: one more disc, laid into the finished picture |

The scripts need the kept windows and the files of the newer final, which are not in this
repository.
