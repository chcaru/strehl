# The green scarab's worst lost places, mended by the bench's new calls

A candidate of the green scarab: the newer final with 195 places beside glints and the roots of 2
hairs merged anew, from the few shots that are sharp there, inside the three windows of its shots that
were kept. For this photograph only, not timed, not cleared. The pass lines were committed before any
run, in [pass-lines.md](pass-lines.md). Of the lines 0 to 4, which were measured, 1, 2 and 4 failed as
they are written. A reviewer looked at the first candidate and asked for [a small second
round](#the-second-round). The sections before that one tell of the first candidate, with what the
review put right in them. Where it says so a figure is the reviewer's, and the rest was run and read
by the author. The reviewer has looked at the second candidate too: place it as a candidate. [One disc
more](#the-third-candidate) makes the third. The last part lays these mends and the change without the
grid into [one file](#both-changes-in-one-file), and [a small
round](#the-small-round-on-the-file-with-both-changes) after its review puts eight places right. [The
last disc](#the-last-disc) makes nine.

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

### How it is made

`through` was run over the merge without the grid with the answers of the newer final. It gave the
candidate without the grid px for px: 0 of 57,930,048 differ (MEASURED, `both.py ground`).

There are two ways to put both changes together, and they are not the same.

- **Over the merge without the grid.** The finish measures a wide level of light and an outline over
  the whole picture. With the other merge they come out a little other. So that candidate differs from
  the newer final at 2,716,383 px farther than 48 px from its own change, by 1.04 of 255 at most. Most
  of it is one or two steps of 65,535. Line 1 could not hold, and two px of black ground are lit.
- **Over the newer final's light.** The px of the merge without the grid are laid into the light that
  the last row of the newer final's finish reads, and the mends over them. Outline and wide level then
  stay the newer final's. This is the way that was taken. At the grid's places it differs from the
  candidate without the grid by 0.82 of 255 at most, and no px of the ground is lit.

### What the search found in the change without the grid

That change had been searched for lost lights by the brightest colour alone. Asked colour by colour it
has 203 places where a light of one colour fell by over a fifth. The author looked at all of them. Most
are lines of the grid, its glow, and the rims of blurred discs. **Fourteen are real or cannot be shown
to be false, and there the newer final's light was kept**, in discs of 4 to 7 px. A kept shot shows
seven of them: 2915,2203; 4204,4238; 3922,5321 with 3918,5328, one fine line; 4063,5279; 2574,2991;
2572,2959. No shot is kept of the others: 2478,4496; 3129,5588; 3159,5134; 3165,5138; 2760,5260;
2503,4828; 1916,4362. No grid came back in them, by eye at 6 times and by both counts.

### The seven lines, asked of the new file

All MEASURED, by `both_check.py both one-two lights specks grid hairs nearer control` and `meet.py`.
x, y are px of the merge.

| Line | Result | What had to fail | |
| --- | --- | --- | --- |
| 1 | 2 of 55,586,377 px differ, by one step of 65,535, just past 48 px from the grid's px: the look's last trace. The two candidates' own way would give 2,716,383 | One planted px: the count goes from 2 to 3 | **FAILED by 2 px** |
| 2, mends alone | 0 of 1,963,709 px differ from the third candidate | The other candidate: 1,207,853, by 110 of 255 | PASSED |
| 2, grid alone | 329,365 of 335,745 px differ from the candidate without the grid. By 0.82 of 255 at most away from the fourteen discs, which is the newer final's wide level; by 46.8 in them: 1,014 px by over one step, none over 2 px from a disc | The third candidate: 329,301, by 100 | **FAILED**, on purpose |
| 3 | No line of the grid at either place, by eye at 5 times, by the fine step alone, and by both counts. The fine line over the glint of 4420,4852 stands clearer than in either candidate. Both mends are nearer to their shots than in the third candidate: 2.39 for 2.50, and 2.73 for 2.82 | The newer final shows the grid at both | PASSED |
| 4, the search | 191 places beside the mends judged before; all looked at, 0 real specks among them that the author sees. 1,078 in the mends are the third candidate's px for px | 20 of 20 points wiped in one colour named | PASSED by the author's eye; **FAILED by the review**, see [the small round](#the-small-round-on-the-file-with-both-changes) |
| 4, the list | 31 specks: 29 keep every colour. 3654,2594 loses a faint red, 7 to 0, and gains green, as in the third candidate. 3174,5143 goes from 9 to 7 in red, as in the candidate without the grid. Ten discs: nine keep every colour. In 3183,2134 blue goes from 26 to 21 over its ring; the px itself is the same and the ring is brighter, as in the third candidate | The older try without the grid: 18 of 31 fall | **FAILED at 3 of 41**, each in one faint colour |
| 5 | 0 px lit, 0 gone black; nothing was set by hand | The candidate without the grid: 2 | PASSED |
| 6, the grid | The call 3 cells, the first reader's rule 9: the same cells as in the candidate without the grid | The newer final: 10 and 36 | PASSED |
| 6, the hairs | 299 lines keep under seven tenths; 65 lie beside the mends judged before. By eye they are lines of the grid, glow and rims, and no hair | Five lines rubbed out: 4 named. The fifth is a line that only a mend has, and the search asks for the newer final's lines alone. Five more that both have: 5 named | PASSED; **its first control FAILED** |
| 7 | 195 of 197 mends stand as in the third candidate, 2 nearer, 0 farther | The newer final: farther at 197 | PASSED |

![the two meeting places: shot, newer final, no grid, mended, both; below each the fine step alone](both-meet.jpg)

What each line cannot see stands in the table above it. To that comes one thing found on the way: the
search for lines does not see it when a line is lost that only a mend had brought.

Of the green arm of a blurred disc at 2566,2980 half the height went (48 to 23). No plane shows a
sharp arm there, so it was taken for the rim of the blur. That was wrong, as the review showed. Next
to it come the pale blot at 3348,5711 and the green skirt at 2496,4511.

### The list, colour by colour

Height of red, green and blue over the ring, in steps of 255 (`both_check.py both specks`).

| | Place | Newer | No grid | Third | New |
| --- | --- | --- | --- | --- | --- |
| kept before | 3905,5501 | 60, 104, 132 | 65, 109, 126 | 60, 104, 132 | 65, 109, 126 |
| kept before | 3654,2594 | 7, 74, 64 | 17, 87, 59 | -1, 84, 68 | -1, 84, 68 |
| kept before | 3161,5129 | 27, 54, 54 | 29, 56, 57 | 27, 54, 54 | 29, 55, 55 |
| kept before | 4195,4228 | 11, 50, 40 | 11, 43, 36 | 11, 50, 40 | 11, 43, 36 |
| kept before | 2101,5484 | 33, 51, 63 | 44, 62, 72 | 33, 51, 63 | 44, 62, 72 |
| kept before | 2737,5260 | 33, 68, 91 | 42, 72, 91 | 33, 68, 91 | 41, 72, 91 |
| kept before | 3097,2631 | 48, 49, 28 | 51, 51, 28 | 48, 49, 28 | 51, 51, 28 |
| kept before | 4421,4820 | 37, 46, 45 | 41, 51, 46 | 44, 52, 47 | 44, 54, 49 |
| kept before | 4441,3313 | 18, 27, 32 | 19, 27, 34 | 18, 27, 32 | 18, 27, 34 |
| kept before | 3174,5144 | 25, 98, 75 | 22, 94, 76 | 25, 98, 75 | 22, 94, 76 |
| kept before | 2109,5492 | 73, 65, 83 | 76, 69, 85 | 73, 65, 83 | 76, 69, 85 |
| kept before | 2769,4712 | 61, 99, 105 | 62, 100, 105 | 61, 99, 105 | 62, 100, 105 |
| kept before | 2917,2211 | 22, 15, 10 | 34, 25, 13 | 22, 15, 10 | 32, 24, 12 |
| kept before | 4073,5272 | 42, 65, 53 | 48, 77, 53 | 42, 65, 53 | 48, 77, 53 |
| kept before | 2949,3047 | 18, 35, 14 | 17, 41, 20 | 18, 35, 14 | 17, 41, 20 |
| kept before | 3909,5512 | 22, 41, 60 | 25, 45, 60 | 22, 41, 60 | 25, 45, 60 |
| kept before | 3898,5502 | 22, 26, 9 | 25, 27, 10 | 22, 26, 9 | 25, 27, 10 |
| kept before | 3939,5315 | 15, 20, 17 | 18, 21, 17 | 15, 20, 17 | 18, 21, 17 |
| kept before | 2125,4675 | 27, 34, 28 | 28, 36, 31 | 27, 34, 28 | 28, 36, 31 |
| kept before | 2777,4707 | 25, 42, 50 | 34, 52, 49 | 25, 42, 50 | 34, 52, 49 |
| kept before | 3119,2646 | 55, 33, 16 | 61, 35, 16 | 55, 33, 16 | 61, 35, 16 |
| kept before | 2769,4705 | 25, 21, 34 | 28, 24, 34 | 25, 21, 34 | 28, 24, 34 |
| kept before | 3352,5730 | 11, 48, 42 | 13, 50, 43 | 11, 48, 42 | 13, 50, 43 |
| kept before | 3174,5143 | 9, 72, 45 | 7, 67, 45 | 9, 72, 45 | 7, 67, 44 |
| kept before | 2767,4695 | 12, 23, 24 | 15, 25, 25 | 12, 23, 24 | 15, 25, 25 |
| kept before | 3942,5329 | 24, 10, 0 | 31, 19, -1 | 24, 10, 0 | 31, 19, -1 |
| kept before | 4433,3315 | 9, 13, 18 | 9, 12, 21 | 9, 13, 18 | 9, 12, 21 |
| kept before | 2946,3011 | 8, 20, 24 | 7, 24, 42 | 8, 20, 24 | 7, 24, 42 |
| kept before | 4422,3330 | 21, 20, 13 | 34, 33, 17 | 21, 20, 13 | 34, 33, 17 |
| kept before | 2799,4705 | 11, 12, 31 | 20, 20, 32 | 11, 12, 31 | 20, 20, 32 |
| kept before | 3122,5583 | 4, 42, 52 | 13, 48, 56 | 4, 42, 52 | 13, 48, 56 |
| disc in a mend | 4242,5374 | 9, 17, 33 | 9, 17, 33 | 8, 15, 33 | 8, 15, 33 |
| disc in a mend | 3184,1486 | 10, 39, 26 | 10, 39, 26 | 12, 40, 26 | 12, 40, 26 |
| disc in a mend | 3166,1486 | 5, 15, 17 | 5, 15, 17 | 6, 15, 17 | 6, 15, 17 |
| disc in a mend | 3642,2225 | 14, 22, 36 | 14, 22, 36 | 13, 22, 36 | 13, 22, 36 |
| disc in a mend | 3518,2762 | 57, 55, 28 | 57, 55, 28 | 56, 55, 28 | 56, 55, 28 |
| disc in a mend | 3424,2183 | 16, 30, 28 | 16, 30, 28 | 16, 30, 27 | 16, 30, 27 |
| disc in a mend | 3183,2134 | 5, 27, 26 | 5, 27, 26 | 4, 26, 21 | 4, 26, 21 |
| disc in a mend | 3100,1875 | 94, 126, 52 | 94, 126, 52 | 94, 126, 52 | 94, 126, 52 |
| disc in a mend | 3759,2569 | 9, 37, 37 | 9, 37, 37 | 8, 37, 37 | 8, 37, 37 |
| disc in a mend | 4261,4881 | 8, 20, 16 | 8, 20, 16 | 9, 23, 22 | 9, 23, 22 |
| disc, new | 2915,2203 | 66, 52, 39 | 52, 39, 34 | 66, 52, 39 | 67, 53, 40 |
| disc, new | 4203,4239 | 10, 25, 24 | 0, 4, -1 | 10, 25, 24 | 10, 25, 24 |
| disc, new | 3923,5321 | -2, 9, 28 | 3, 1, 8 | -2, 9, 28 | -1, 9, 30 |
| disc, new | 3917,5331 | 3, 30, 63 | 4, 29, 58 | 3, 30, 63 | 5, 33, 65 |
| disc, new | 4060,5279 | 4, 10, 40 | 3, 10, 35 | 4, 10, 40 | 5, 11, 40 |
| disc, new | 2574,2991 | 17, 30, 34 | 16, 30, 25 | 17, 30, 34 | 17, 30, 34 |
| disc, new | 2572,2959 | 57, 69, 35 | 57, 63, 26 | 57, 69, 35 | 57, 70, 35 |
| disc, new | 2478,4496 | 6, 38, 67 | 4, 25, 46 | 6, 38, 67 | 7, 40, 68 |
| disc, new | 3129,5588 | 38, 41, 32 | 31, 27, 27 | 38, 41, 32 | 40, 41, 34 |
| disc, new | 3159,5134 | 27, 40, 42 | 18, 30, 30 | 27, 40, 42 | 27, 40, 43 |
| disc, new | 3164,5140 | 11, 19, 27 | 4, 8, 10 | 11, 19, 27 | 12, 21, 29 |
| disc, new | 2759,5259 | 57, 45, 26 | 53, 31, 29 | 57, 45, 26 | 57, 45, 25 |
| disc, new | 2500,4828 | 48, 38, 38 | 47, 34, 29 | 48, 38, 38 | 48, 37, 38 |
| disc, new | 1916,4362 | 7, 17, 24 | 1, 7, 14 | 7, 17, 24 | 8, 17, 25 |

### The bench and the hand

`through` gives the finish over **one** merge without help, px for px. Over a mix of two changes it does
not. What was missing:

- `lay` takes the light of a window and nothing else. 17 of the grid's places lie in no window, so
  `Through.run`, its inner step, was called with parts cut out of the other master by hand.
- Nothing says that a second merge moves the whole picture through the wide level of light. The two
  ways were found and compared by hand.
- `through` asks and does not take answers before it has asked; the first run is thrown away.
- `judge` takes no finished array beside what `through` gave. The new file was put into the folder of
  `through` by hand.
- No call holds two finished pictures against each other outside a mask, counts ground lit anew, or
  searches for lights and lines that fell. All that is `both_check.py`.

579 lines of Python by hand against eight calls: `stack`, `through`, `finish`, `window`, `stripes`,
`judge`, and `Through.run` and `render.held`. The first result that can be repeated, the candidate
without the grid px for px, stood 7 minutes after the start. The new file stood after 58, of which 32
were a wait for the card.

One slip: for some seconds two Python jobs of this lane ran at once, the pairs for the reader and the
list of specks, where one is allowed. Both ended well.

## The small round on the file with both changes

A reviewer looked at the file above and asked for this. The reviewer's figures: of 29 true blind pairs
26 nearer to the shot in the new file, 3 alike, 0 farther. But line 4 failed. A green arm of a scale at
2566,2980 had lost half its height. **The author had called it the rim of a blurred disc, and that was
wrong**: the shots show it sharp at the same place in every plane from 126 to 134. The
search looks for points, and for the arm it had named plane 178, where nothing sharp stands. The author
looked at that plane alone. The
blind reader missed the arm too, since the grid beside it was gone.

The newer final's light went back in eight discs, whole up to the radius and gone 4 px farther, into the
finished picture, so that nothing else moves (`again.py`). MEASURED: 2,476 px differ from the file of
9857662b4, and 0 of them lie farther than radius plus 4 px from a disc's middle.

| Place | Radius | What | Newer final | Before | Now |
| --- | --- | --- | --- | --- | --- |
| 2565,2978 | 6 | the green arm of a scale | 20, 46, 18 | 9, 19, 7 | 20, 46, 18 |
| 3919,5506 | 4 | a fringe under a glint | 20, 30, 13 | 12, 20, 21 | 20, 31, 13 |
| 4068,5270 | 3 | a small faint point, probable only | 10, 13, 5 | 5, 8, 3 | 12, 15, 5 |
| 2606,2824 | 6 | a pale half ring that no sharp plane holds | 14, 18, 7 | 31, 44, 21 | 14, 18, 7 |
| 2496,4511 | 8 | the pale skirt of a green glint; no shot | 7, 39, 21 | 8, 6, 5 | 7, 39, 21 |
| 2368,4507 | 6 | the edge of a pale body; no shot | 44, 51, 43 | 25, 30, 39 | 44, 51, 43 |
| 3348,5711 | 8 | a pale blot; no shot | 0, 11, 23 | -3, 6, 8 | 0, 11, 23 |
| 3110,5583 | 7 | a green mark that the file had added; no shot | -5, 1, 7 | 33, 54, 32 | -5, 1, 7 |

Heights are red, green, blue over the ring, steps of 255, the best within 1 px of the place. The first
four are the reviewer's, with the reviewer's radius. The radius of the others is the author's: as wide
as the thing. At 3110,5583 the mark itself needs 4 px. With 3 to 5 px a dark rim is drawn round the
disc, and with 7 px it goes over into the haze beside it. No grid came back in any of the eight, by
eye at 7 times and in the fine step alone, so none was left out.

![the arm and seven more: newer final, before, now; beside each the fine step alone](both-2-discs.jpg)

**The lines of this round were not committed before its first run**, and they should have been. They are
the root's, given in words before the round, and none was changed. The radii of the last three places
were tried by eye with the pictures in view: 9 and then 8 px at 3348,5711, and 7, 5 and again 7 px at
3110,5583.

| Asked | Result |
| --- | --- |
| The grid, by the call | newer final 10, before 3, now 3; none new |
| By the first reader's rule, in the file's frame | 36, 9, 9; none new |
| By the same rule as the reviewer wrote it | 26, 17, 17; none new. In each colour 48, 36, 36; none new |
| The search, colour by colour | 173 places beside the mends, 191 before: [the list](both-2-fell.txt). The author said that none was a real thing. **That was wrong by one**: 3926,5507, see [the last disc](#the-last-disc). Of 20 points wiped in one colour 20 named |
| Black ground lit; newly black | 0; 0 |
| Line 7 | 195 mends as in the third candidate, 2 nearer, 0 farther |
| Lines 1 and 2, mends alone | as before: 2 px by one step of 65,535; 0 px |

**Why the two counts of one rule differ.** The rule is the same. It asks one px in the middle of each
cell of 8 px. The file lies 44 px to the right of the array that the reviewer counts, and 44 is no
multiple of 8, so the two ask other px. The same code gives 36 and 9 in the one frame and 26 and 17 in
the other (MEASURED, `grid_again.py`).

**What 0 can hide.** One place is new in the list: 2483,4504, red 10 to 8. No px of it moved. It lies
beside the disc at 2496,4511, and the ring that it is measured against is brighter again. 73 of the
173 places lie in a window, and the reviewer asked the sharp planes about those. One is not settled:
2584,2985, red 22 to 13, where a corner of the grid lies on it. 100 lie where no shot is kept, and
there it is two pairs of eyes. The reviewer measured that the search is sure of only a quarter to a
half of the faint lights.

**The other way round**, lights that the file adds where the grid was: 48 places before and 46 now, over
10 steps and more than twice the newer final's (`both_check.py both-2 added`). The two false or doubtful
ones are gone. Five small ones are new or higher at the edges of discs, by up to 15 steps: 2492,4504;
3115,5578; 3351,5704; 4068,5267; 3356,5715. No eye found them at 7 times.

A slip: for a minute and a half two Python jobs of this lane ran at once again, since a search went on
in the background when the next was started. Both ended well.

## The last disc

The reviewer looked at the file with the eight discs, at b899c9695, and asked for one more, by the
strict rule alone. The fringe under a glint has two teeth. The disc at 3919,5506 holds the first, and
the second lies just past its edge.

**The lines, committed before the first run:**

1. The newer final's light goes back at 3926,5507, radius 3, gone 4 px farther. No px beyond that moves
   from the file in `both-2`.
2. The green of the tooth is back at the newer final's height, 18.
3. The grid: no count higher than before, and no cell new.
4. No px of the black ground is lit.
5. The places 4068,5270; 1731,2614; 4206,4224; 2584,2985 and 2483,4504 stay as they are.

| Line | Result, MEASURED | Judged |
| --- | --- | --- |
| 1 | 120 px differ from the file in `both-2`, 0 of them beyond radius plus 4 px, by at most 8.88 of 255 | PASSED |
| 2 | red, green, blue 11, 18, 5 in the newer final; 7, 13, 5 before; 11, 18, 5 now | PASSED |
| 3 | the call 9 in the newer final, 3 before, 3 now; the first reader's rule in the file's frame 36, 9, 9, in the reviewer's 26, 17, 17, in each colour 48, 36, 36; no cell new | PASSED |
| 4 | 0 px lit, 0 newly black | PASSED |
| 5 | follows from line 1: the nearest of the five is 276 px away (DERIVED) | PASSED |

Besides: the lights that the file adds are the same 46 places as before, and of the 197 mends 195 are
as in the third candidate, 2 nearer and 0 farther. By eye at 7 times no patch, edge or grid is seen.

![the tooth: newer final, before, now; beside it the fine step alone](both-3-tooth.jpg)

Commands: `again.py both-3 lay`, `look`, `files` and `owner`; `grid_again.py both-3`; `both_check.py
both-3 one-two nearer added`. The search colour by colour was not run again: the reviewer ran it on
the file before this disc, and only these 120 px have moved.

### The nine discs of the file

| Place | Radius | What |
| --- | --- | --- |
| 2565,2978 | 6 | the green arm of a scale |
| 3919,5506 | 4 | a fringe under a glint, its first tooth |
| 3926,5507 | 3 | its second tooth |
| 4068,5270 | 3 | a small faint point |
| 2606,2824 | 6 | a false half ring, gone |
| 2496,4511 | 8 | the pale skirt of a green glint; no shot |
| 2368,4507 | 6 | the edge of a pale body; no shot |
| 3348,5711 | 8 | a pale blot; no shot |
| 3110,5583 | 7 | a green mark that the file had added, gone; no shot |

### How to tell of the grid

In the reviewer's words and figures. By the call, which asks for grid that can be seen, the newer
final has 9 cells and the file 3. The first reader's rule asks one px in each cell of 8 px, so its
count hangs on where the cells begin. Asked of every px it gives 26.4 and 17.8: by that rule about a
third of the grid's area is gone, not three quarters as 36 and 9 would say.

### The reviewer's figures, and the limit

- First look, blind, the file of 9857662b4: of 29 true pairs 26 nearer to the shot in it, 3 alike,
  0 farther. Eight places to put right.
- Last look, the file of b899c9695: all eight hold, no patch, ring, step or grid seen at 7 times. A disc
  more, and then the file is fit to be the final by those measures, with no further look. The disc was
  tried in memory by the reviewer. Nobody but the author has looked at the file as it was written.
- Not settled, and no bar: 2584,2985, where the file is nearer the shot than the newer final is, and
  2483,4504, where no shot is kept.
- 104 of the 178 fallen tops lie where no shot is kept. Faint losses there cannot be ruled out.
- Only a quarter of the animal could be searched for mends.
- The master under all these files came from a program that is lost.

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
| [both.py](both.py) | one picture with both changes |
| [touched.py](touched.py) | which px each change touches |
| [stitch.py](stitch.py), [meet.py](meet.py) | a stand-in to try the checks on; the meeting places enlarged |
| [both_check.py](both_check.py) | its seven lines |
| [again.py](again.py), [grid_again.py](grid_again.py) | the eight discs after its review; the grid by three counts |
| [both_pack.py](both_pack.py), [both_show.py](both_show.py) | its folder; its blind pairs and its sheet |

The scripts need the kept windows and the files of the newer final, which are not in this
repository.
