# Review of the lane `qf-mends`: 197 places of the green scarab, mended

Read at commit cb20c6a34. Every figure here is the reviewer's own, by the programs in
[probes](probes), unless it says otherwise. x, y are px of the upright merge.

## Verdict

**PLACE AFTER A SMALL ROUND.** The mends are nearly all good. Two real specks are dimmer than
before, a third is so in two of its three colours, and at five places a mend stops in the middle of
what it mends.

The round, on the kept windows alone:

1. Hold back a disc of 4 to 5 px at **3184,1486**, **3166,1486** and **3642,2225**, so that these
   specks keep the newer final's light.
2. At **3413,2201**, **3411,2519**, **3839,2653**, **2289,2763** and **2087,3180** carry the part on
   to the end of the smear or the red patch, or take the mend back there.
3. Run the search for fallen lights again, colour by colour (below), and look at these eight places.

What the owner would see: with the whole beetle on a screen, nothing; at full size, 1 px to 1 px, a
little less yellow haze beside some glints on the outer parts of the wing cases, if both are laid
side by side; zoomed in 3 to 5 times, rings and smears gone and fine blue and red lines in their
place.

## 1. The blind reading, done first

MEASURED. 48 cards, answered before the README, the candidate, the sheet or the key was opened. The
answers are in [blind-answers.txt](blind-answers.txt), committed alone at 6b8ee8e5d, SHA-256
`dc6ac1baca82de94e0527c50c6deec62e33be3bf16d30fb340bbc97093bf0f4a`.

| 28 true cards | Candidate nearer | Alike | Newer final nearer |
| --- | --- | --- | --- |
| By lot, 14 | 5 | 9 | 0 |
| The largest, 8 | 8 | 0 | 0 |
| Flat and dark, 4 | 4 | 0 | 0 |
| Roots of hairs, 2 | 2 | 0 | 0 |
| **All** | **19** | **9** | **0** |

The other 20: twins called alike 4 of 4, blurred cards caught 4 of 4, planted detail caught 3 of 4
(missed at 4180,5060), repeats answered the same way 4 of 4, and grain taken for drawing 0 of 4. No
card gives its side away by name, size, border or order. Two limits. The cards by lot alone, 5 to 0,
come about by chance in 6 of 100. And the shot on a card is of the same planes that the mend was
made of, so the deck cannot find a thing that is sharp at another depth. That is what the dimmed
specks are.

## 2. The failed lines

### Line 1, nearer the sharp shot

**The failure is the measure's and not the mends'** (DERIVED). The first figure laid the shot in
without the glint layer and the restoration, and that lack is most of the distance on both sides.

The second figure is honest, but it is narrow. It was written down before it was run, and three
kinds of input make it fail: planes twelve away, a blur, and the five discs laid on purpose. A smear
does not pass it. But it asks whether the mend is like the planes that it was made of, and it asks
that of a whole mend at once. A sharp thing of another depth that the mend covers does not show. The
proof: the mend at 3176,1508, which dims two real specks, passes with 0.67 (the author's figure). So
the first line stays failed, the second is evidence and no pass, and line 4 has to carry what
neither can see.

The reviewer's own count (MEASURED, `r15`, `r16`, `r28`). The plane was chosen by another rule, the
finest detail of all planes in the part, and it was drawn to the finished colours by a map fitted on
px that did not change. No finish of the bench is in it.

| Off the glints, px that moved by over 2 steps | Nearer | More alike in the fine drawing |
| --- | --- | --- |
| Candidate | **182 of 197** | **193 of 197** |
| Planes twelve away | 0 | 0 |
| Newer final blurred by 2 px | 20 | 16 |

The first form of this measure had the glints in it: 170 nearer, 187 more alike, and the blurred
control nearer at 81. It could not tell, so it was made again without them. That was a change after
a result. The blurred control still passes at one in ten, so a single "not nearer" is weak.

NOT nearer, 15: 4188,4736; 4308,4536; 2148,3516; 1844,3440; 1916,3428; 2464,3432; 3284,2148;
3228,2056; 3796,2436; 3788,2516; 4056,2588; 3596,2812; 3128,2560; 3580,2228; 3912,2452. Not more
alike, 4: 4308,4536; 2464,3432; 2076,3816; 3192,2496. By eye none of the 17 is worse than the newer
final, and several are plainly better (4188,4736 brings a line back).

### Line 2, nothing else moves

MEASURED, `r1`, `r21`. The count is right: 5,044 px. 1,789 lie within 1 px of a part, 1,747 at 1 to
3, 1,098 at 3 to 6 and 410 at 6 to 12. 1,086 move by over 1 step, 163 by over 2, and the most is
6.4, at 3180,1493. Beyond 48 px one px moves, and beyond 100 px none.

The cause (DERIVED from `picture.py`): the mask is 0 outside a part, so neither a feather nor the
fold does it. The look runs last, over the mixed light, and reads round each px. The px that move
lie on bright glints: half of them are over 164 steps. By eye, at 6 times, nothing is seen at the
six worst places. The line was too tight for this finish.

### Line 4, no light and no hair is lost

**Two real specks are dimmer, and a third in part** (MEASURED, `r24`). Steps of 255 over the ring
round it, red, green, blue:

| Place | Newer final | Candidate | Shot through the finish | What it is |
| --- | --- | --- | --- | --- |
| **3184,1486** | 10, 39, 26 | 7, 27, 17 | 9, 34, 23 | A green speck over the red band, sharpest at planes 74 to 76 |
| **3166,1486** | 5, 15, 17 | 1, 11, 9 | 3, 13, 10 | A faint green speck on the same band, planes 70 to 76 |
| **3642,2225** | 14, 22, 36 | 10, 17, 37 | 14, 25, 38 | A pale speck on the very edge of a part. Blue holds, and all three together lose 12 % |

The first two lie in one mend, 3176,1508, which is of planes 78 to 81. All three are still there.
The first lies 2 px outside the disc that the author held back at 3176,1489.

How they were found, for the first search missed them. That one looked at the brightest of the three
colours, as the author's does: 3,574 lights, 209 fallen, 37 of the author's 50 among them. With the
13 others, 222 were looked at beside their planes, and none was a lost speck. A green speck beside a
red band is not the brightest colour, so neither search can see it. The second search asks each
colour by itself: 809 tops of 6 steps or more fell by over a fifth, and at 46 places a point stands
in the planes. That test is weak: of lights that both pictures hold alike it names 25 % at 10 to 20
steps and 50 % at 20 to 40 (`r25`, `known`). So 234 more places were looked at by eye, all of 8
steps or more where any plane near focus has a top (`r29`). The other 205 were not. So three is what
was found, and not a proof that there is no fourth. What is under 6 steps was not asked.

By eye everything else is the rim of a blurred glint, the grain of a glint, or a thing that the
candidate shows as well or better. Patches of real skin fall too, where the glow of another depth
went from over them, and there the candidate holds what the shot holds: 4035,2605 (41, 29, shot 29),
4332,5177 (20, 13, shot 14), 2114,3456 (19, 13, shot 10). Not decided, for no point stands over the
noise of the planes: 3576,2218 (12, 8, shot 12), 4110,5296 (10, 7, shot 9), 2374,2767 (14, 8, shot
12), 2030,3399 (14, 8, shot 11), 3325,1846 (15, 6, shot 7).

Hairs (MEASURED, `r13`, by eye on every crop). Of lines of 4 px or more (`r13-hairs.py 4`), 67 fell
by over three tenths, and in 0 of them does the shot hold four fifths of the line. All 67 are rings
or pieces of smears. **No hair is shorter, thinner or gone.** The two roots, 1767,3143 and
1734,3495, are longer by about 5 px each. The line filter names neither of them as gained, because
they are shorter than it: that is a weakness of the filter.

The grid (MEASURED, `r19`): first reader's rule 26 cells before and 24 after, each colour 48 and 46,
the call 9 and 9. No cell is new. The counts differ from those of the grid's review by where the
cells begin.

## 3. The picture as a whole

- **Ground** (MEASURED): 39,377,547 black px, 0 lit, 0 newly black. Both files equal the arrays that
  were measured.
- **At screen size** (MEASURED): 819 of 727,973 px part by over 5 steps, 35 at the most. By eye the
  two are the same picture. The edge of the animal is the same.
- **Twenty mends by lot** (by eye, `r17`): 12 better, 8 with no difference that counts, none worse
  at 5 times. Yet 3176,1508 is one of the 20 and holds two of the dimmed specks, and 2112,3196 has a
  cut border.
- **New, and not good: five cut borders** (MEASURED on the parts' edges, `r18`; by eye and through
  depth, `r20`). The part ends where `lost` ended its cells, not where the fault ends. 3413,2201: a
  dark patch with a ragged edge against the rest of a yellow smear. 3411,2519: half of a yellow
  streak is gone and half stands. 3839,2653, 2289,2763 and 2087,3180: a red patch of skin, which is
  real, stops dead at the part's edge. They are seen from about 3 times on.

## 4. The toolbox

**Faults in calls that are on main.**

1. `fold(w, inside=lost)` spares drawing that the merge had held, but only as cells of 16 px see it.
   A speck of 3 px is no cell. At 3184,1486 one was dimmed and nothing was said (VERIFIED in
   `grid.py`, `spared`).
2. `fold(w, inside=[...])` with a list of the same places does not spare at all, and does not say so
   (VERIFIED in `near.py`: it asks whether what it was given has `spared`).
3. `through(...).lay((w, plane))` takes a bare shot without a mark, while it refuses a bare merge
   for the very same lack (VERIFIED in `through.py`). That is what broke line 1. It should take the
   shot through the layer and the restoration, or put the lack in `.marks`.
4. `lost` ends a place at its cells. The mend then stops inside the smear: the five borders above.
5. `lost` calls the rim of a blurred disc drawing. The author refused ten of 210 places for it. Its
   help says so.

**The hand work, by how much of the 908 lines a call would have saved** (ARGUED, from the length of
the functions; hairs stand last because a call would find little).

| | Hand work | Lines | A call? |
| --- | --- | --- | --- |
| 1 | Fallen lights and hairs | 110 | Yes. `fallen(old, new, shots=w)`: two pictures and the windows in; each light or line that fell, **colour by colour**, with its best plane and a crop, out. Refuses pictures of different size, and says how much no window covers |
| 2 | Sheets for `lost` | 100 | Yes. `lost(...).sheet(file, after=merge)`: shot, before, after, the part's edge, one white a row. Refuses a name that is taken |
| 3 | Folding the mix again | 80 | Yes. `S.light(w)`: a photograph and a window in; the light that its finish read out. Refuses where it does not give the finished file again |
| 4 | Which shot is the sharp one, and nearer it or not | 75 | Yes. `nearer(old, new, inside=, shots=w)`: q for each place, with a plane far off and a blur beside it. Refuses a plane chosen from the mend |
| 5 | Files of `through` | 40 | Yes, small. `t.files(folder)`: the TIFF and JPG that the finish wrote. Refuses a folder that holds them |
| 6 | Kept windows and what they cover | 30 | Yes, and first in time. `windows(S)`: every kept window in the stores named, its place, the share of the animal that can be asked. Refuses to guess a store |
| 7 | Finding hairs | 94 | Not yet. 102 lines gave 2 real losses. Let `fallen` and `lost` mark what is long and thin, and leave the search by hand |

`choose.py`, 88 lines, is the eye's choice with its reasons and stays by hand. So do the words and
the layout of the sheet for the owner. If one is built first it should be `fallen`: it is the only
one whose absence let a fault through.

## 5. Faults in the author's record

- "Of the 50 that are left ... they are pieces of rings and smears" is true of the 50 (all looked at
  again). But the search could not see a speck whose colour is not the brightest at its place, and
  the record does not say so.
- "No seam is seen in the middle of them" is a mean over all edges. It hides the five cut borders.
- "The line was written too tight" for line 2 is right, but no eye had looked at the worst px. It
  has now.
- The counts of px, the ground and the files were measured again and found as written. The cover of
  the windows and the count of 64 were not measured again.

## What was not done

No new place was opened and nothing was folded. What lies outside the three windows was not mended
and not judged. The reviewer read the crops alone, and knew which side was which in all but the
blind deck. No timing was taken.

## Last look: the small round, at aac8340a2

**PLACE AS A CANDIDATE.** This look is at the round alone. The probes are the same, run with
`ROUND=2`, and `s1` to `s10` are new. What the owner would see is as written at the top, with one
thing more: the five places where a mend stopped short are whole now.

**The files** (MEASURED, `r1`, `s1`). The TIFF is the measured array to the px, and its record is
true. Against the first candidate only the eight new discs and the five carried parts moved. The
lane says that `parts()` did not know the carried parts, and it is right (VERIFIED: the reviewer
wrote the parts anew and counts the same 5,118 px beside them that move by over half a step, 6.2
steps at the most).

### The five lines

| Line | Result |
| --- | --- |
| 1, no real speck dimmer | Passed, with one close call that is told below |
| 2, no hair shorter, thinner or gone | Passed. 0 |
| 3, black ground | Passed. 0 of 39,377,547 px lit, 0 newly black |
| 4, the five borders | Passed. No new cut |
| 5, no mend farther than the newer final was | Passed. 0 of 197 |

**Line 1** (MEASURED by `r25`, `r29`, `s2`, `s3`, `s8` to `s10`; that a light is a rim or a haze is
judged by eye). In the second candidate 817 tops of one colour stand lower than in the newer final
by over a fifth. The search names 42 places among them where a point stands in some shot. 46 was the
count in the first candidate. All 42 were looked at, 21 of them through depth. So were the 225 tops
that the first look had not seen, the doubtful ones through depth. With the first look that is every
one of the 817. They are rims, smears and haze, grains of a glint that now stand apart, and points
that the candidate shows as well or better. The nine held specks have the newer final's light again.
The search has a floor: of lights wiped on purpose it names a quarter at 10 to 20 steps and half at
20 to 40. So 0 means none found, and not none there.

- **The three glints that lost red** (3931,2677; 4123,4511; 4294,4882). No real light is dimmer.
  Through the finish the shot's red over its ring is 5, 19 and 23 steps, the candidate's 6, 17 and
  22, the newer final's 13, 28 and 31. Without any finish, in the light itself, the red point is
  higher in the mend than in the merge at the first two (3.9 to 5.3 and 1.8 to 6.3) and the same at
  the third (1.6). What went is the red haze beside it.
- **The closest call: 4261,4881**, a faint greenish speck on brown skin. It is real. Its green over
  the ring is 20 in the newer final, 16 in both candidates and 18 in the shot. That is 22 % lower
  than before. In the light no shot holds what the newer final shows: the merge stands at 1.95, the
  best single plane at 1.6, the best mean of three at 1.43, and the mend at 1.47. At the three
  specks that were held for the first look the merge stands no higher than the shots (1.92 and 2.67,
  1.15 and 1.12, 2.25 and 2.26). So the candidate shows the speck as strong as the shots do, and
  this is not counted as a loss. This test was thought of after the figure was seen. By eye the
  speck is as plain at 14 times as before. If the line is to be read by the newer final alone, a
  disc of 5 px there ends it.
- 2396,2892 is the next: 45, 32, and 32 in the shot. In the planes there is only a glow under a
  glint.

**Line 2** (MEASURED by `r13`, in the brightest colour and then in red, green and blue each by
itself; by eye). 69 lines of 4 px or more fell, and 27 more in one colour alone. All were looked at.
In none does the shot hold the line, but for one of 7 px in blue at 2151,3349, which is a ring round
a glint. Three lines are new since the first look, all in the carried parts. The arc at 3447,2213,
the yellow line at 3834,2663 and the rest of the streak at 3411,2519 were followed through every
sixth plane of the window (`s7`): nothing comes into focus there, they are rims of blurred glints.
The two roots of hairs are the first candidate's to the px.

**Line 4** (MEASURED by `s4`; by eye at 5 times). The lane's distances use the lane's own finish and
planes. So the sharpest shot near, by the reviewer's own choice, was drawn to the finished colours
by a plain map, fitted on px that no part touches. Distance over the added px that moved and are no
glint:

| Border | Newer final | First | Second | Likeness of the fine drawing, newer to second |
| --- | --- | --- | --- | --- |
| 3413,2201 | 15.1 | 15.0 | 9.3 | 0.92 to 0.95 |
| 3411,2519 | 15.4 | 15.4 | 4.2 | 0.32 to 0.93 |
| 3839,2653 | 8.1 | 8.1 | 5.6 | 0.82 to 0.96 |
| 2289,2763 | 8.5 | 8.5 | 5.4 | 0.86 to 0.96 |
| 2087,3180 | 13.3 | 13.3 | 9.6 | 0.65 to 0.92 |

The map itself misses by 6.5 to 10.8 steps, so the lane's 2.4 to 4.2 cannot be reached here. The
order is the same at all five. Along the new outlines no run of 3 px climbs by over 4 steps a px
more than before. No light fell inside what was added. The row of green specks at 3420,2217 gained
instead, 11 to 17, with 21 in the shot.

**Line 5** (MEASURED by `s6`). Over its part as it was, each of the 197 is nearer to its shot than
the newer final was, 0.83 of the distance at the worst. Six are farther than in the first candidate,
the worst 3080,1896 with 1.10, then 1.50, against 2.65. That is the discs' doing alone: without the
px in and just beside them all six are at the first candidate's figure. None of it is seen at 5
times. A trap for whoever measures again: inside a disc the lane's `shots-whole` holds the newer
final and not the shot. There the first round's file was used.

**The nine discs** (MEASURED by `s5`; by eye at 5 times). No ring, no patch and no other grain. The
steepest step across each circle is within 4 steps of the newer final's, but for 3183,2134: 12.5
before, 19.6 now, 17.8 in the shot. That too is not seen.

### Worse than in the first candidate

Two specks among the nine give up something that the first candidate had, for the disc brings back
all of the newer final. At 3183,2134 the green was 35 and is 26, with 39 in the shot. At 3759,2569
the shot has 47, and the candidate has 37 as the newer final had, 36 in the first. Neither is below
the newer final in green. At 3183,2134 the blue is 21, where it was 26 before and 20 in the first
candidate. That is 18 % lower, inside the line.

### Words to put right, no picture work

- The READ-ME of the candidate and the README say that the reviewer has not seen it yet.
- Where the lane tells of 46 places that the reviewer's search still names, it is 42 in the second
  candidate.
- The READ-ME should name 4261,4881 beside the three glints, or hold it.

Nothing was opened anew and nothing was folded. What the first look left out is still left out.

## The file with both changes, at 9857662b4

**Verdict: A SMALL ROUND FIRST.** Four small discs, named below. The strict rule bars the file: real
things stand dimmer by over a fifth than in the newer final. The largest is a green arm at
2566,2980, 48 steps high in the newer final and 23 here. The author took it for blur. The shots show
it sharp, at the same place, in every plane from 126 to 134.

The placed candidate without the grid has the same fault there, and more of them.

In one sentence, once the discs are in: the fine square grid beside the bright scales of the wing
cases is gone, and small lights beside them that were blurred or false now stand as in the sharp
shots; it is seen from about 3 times enlargement, and at screen size the two pictures look the same.

### The blind cards

MEASURED (`u0`). Of 29 true cards 26 were nearer the shot or cleaner in the new file, 3 alike, 0
farther. By lot 7, 3 and 0; all 9 where the grid was and both where the changes meet were nearer.
Checks: twins 4 of 4 alike, blurred 4 of 4, planted 4 of 4, repeats 4 of 4, added grain taken for
drawing 0 of 4. No card gave its side away. The answers were committed (3df0b4f3b) before the key
was opened.

**The reader missed the green arm.** Card 17 shows the place. The shot and the newer final have the
arm sharp, and the new file has it blurred. The reader answered "nearer" for the new file, because
the grid beside it was gone. A card with a gain and a loss side by side is read by the larger one,
so 26 of 29 does not say that nothing was lost.

### How it was made

The author's way is the truer one (MEASURED, `u2`). Finishing the merge without the grid moves
2,716,383 px beyond the 48 px reach of the change. The most is 1.04 of 255; 12 px move by over a
quarter of a step and 6 by over a half. That is a shift of the finish's wide level and no gain that
an eye could see. Laying the px into the newer final's kept light leaves all of it alone and lights
no ground px, where the other way lights 2.

### The seven lines

1. **Nothing else moves: VERIFIED as the author states it, failed by 2 px.** Beyond 48 px 2 px
   differ, by one step of 65,535 each (4160,4274 and 2444,4449). Nothing differs beyond 60 px. This
   bars nothing.
2. **Each change alone: MEASURED.** Mends alone, 0 px differ from the third candidate. Grid alone,
   at most 0.82 of 255 off the discs; 1,014 px over one step, all in the 14 discs, by up to 46.8.
3. **The meeting places: VERIFIED by eye** at 6 times, 4420,4852 and 3666,2590. No grid, nothing
   false. The fine line over the glint at 4420,4852 is clearer than in either candidate and stands
   as in the shot.
4. **No light is lost: FAILED**, and not at the author's three places. See below.
5. **The ground: MEASURED.** 0 px lit, 0 newly black.
6. **Grid and hairs: MEASURED.** Cells by the call 9 before and 3 now; by the reviewer's own writing
   of the first reader's rule 26 and 17, in each colour 48 and 36. That count is not the author's,
   whose rule gives 9 now. No cell is new. The lines that fell and are not as in the third candidate
   are grid or glow, except the green arm (44 to 20), which this search finds as well.
7. **The mends: MEASURED.** 195 the same, 2 nearer, 0 farther.

The TIFF equals the array in every px, with the hash that the author gives (MEASURED, `u1`).

### The 14 discs

Six are over real things: a kept shot shows them (MEASURED in the light, `u4`; by eye, `u5`).

| Place | What it is | Height, newer final | Without the grid | New file |
| --- | --- | --- | --- | --- |
| 2915,2203 | orange point, red | 66 | 52 | 67 |
| 4204,4238 | pale stroke, green | 25 | 2 | 25 |
| 3922,5321 | lilac line, blue | 28 | 10 | 30 |
| 3918,5328 | the same line, blue | 34 | 28 | 36 |
| 2574,2991 | pale body, blue | 34 | 25 | 34 |
| 2572,2959 | foot of a scale, blue | 35 | 26 | 35 |

- 4063,5279 (blue 19, 9, 19) is probably real: a faint light at plane 143, near the scatter.
- The other seven lie in no kept window: 2478,4496; 3129,5588; 3159,5134; 3165,5138; 2760,5260;
  2503,4828; 1916,4362. By eye they look like things and not like grid. That is ARGUED.
- No disc brings a piece of grid back that is seen at 5 times, and no disc's edge is seen at 5
  times.

### What the search finds

The search asks colour by colour for every top that fell by over a fifth (`u3`). 209 tops in 76
places are not as in the third candidate. Of these, 87 lie in a kept window. There the sharp shot
was asked whether it stands with the newer merge or with the merge without the grid (`u10`): with
the merge without the grid, or with neither, at 61; with the newer merge at 26, in 14 places. Each
of the 14 was looked at beside its shot and in single planes (`u11`, `u12`).

| Place | What it is | Newer final | New file | In the light: newer merge, no grid, shot |
| --- | --- | --- | --- | --- |
| 2566,2980 | green arm of a scale | 48 | 23 | 5.4, 2.5, 6.9 |
| 3919,5506 | fringe under a glint, green | 30 | 20 | 2.4, 1.7, 3.4 |
| 4068,5270 | small faint point, green | 12 | 8 | 0.8, 0.3, 1.3 |

The arm is certain. The fringe is real and holds through eight planes. The small point stands in
five planes in a row but below the scatter of one plane, so it is probable and no more. The other
eleven are glow, the shoulder of a brighter light or grain. One of them is not settled: 2584,2985,
red 22 to 13, where a corner of the grid lies on the place.

**The other way round** (`u13`, `u14`): the new file adds 11 lights where the grid was.

- 2606,2824: a pale half ring, green 44 against 18. In the light it stands at 5.1; no sharp plane
  there holds more than 2.3, and the newer merge has 2.1. It is false. The candidate without the
  grid has it too.
- 3110,5583: a small green mark, 54 against 1. No shot is kept. It may be a thing that the glow had
  hidden. UNVERIFIED.
- The other nine are small, 10 to 23 steps, at the edges of glints.

**Three more fell where no shot is kept**, and the file cannot be shown right or wrong there:
2496,4511 (the pale skirt of a green glint, green 39 to 6), 2368,4507 (the edge of a pale body,
green 51 to 30), 3348,5711 (a pale blot, blue 23 to 8). The author named two of them. UNVERIFIED.

**The three places of line 4** do not bar the file.

- 3654,2594 is a real green point, green 74 to 84. Only its red fell, 7 to -1, and the merge holds
  no red point there.
- 3174,5143 fell from 9 to 7 in red and 72 to 67 in green; the point itself is held. No shot is
  kept.
- 3183,2134 is a faint real point, blue 26 to 21, a fall of 19 per cent, green 27 to 26.

**The limit.** The search names every light that is wiped whole in one colour (60 of 60). With the
planes asked as well it is sure of only a quarter to a half of the faint ones. Shots exist only in
the kept windows, 87 tops of 209. "None lost" is therefore not shown outside them.

### The small round

The newer final's light goes back in four discs, full to the radius and gone 4 px further. The
reviewer tried them in memory (`u15`).

| Disc | Radius | Now | With the disc | Newer final |
| --- | --- | --- | --- | --- |
| 2565,2978 | 6 | 19 | 46 | 46 |
| 3919,5506 | 4 | 20 | 31 | 30 |
| 4068,5270 | 3 | 8 | 15 | 13 |
| 2606,2824 | 6 | 44 | 18 | 18 |

By eye at 6 times no grid comes back, and no mend lies within 24 px. The grid count was not run on
the trial: the lane must run it.

For 2496,4511, 2368,4507 and 3348,5711 the lane should do as it did for its own seven without a
shot: hold the newer final's light, unless a disc brings grid back that is seen at 5 times. A kept
window over 3110,5583 and 2496,4511 would settle those two.

### What the placed candidate without the grid dims

It dims real things, and the earlier review passed it. That review asked only for lights of 10 steps
or more in the brightest colour, and so missed these. By the shots: the six discs of the table
above, the green arm at 2566,2980 and the fringe at 3919,5506; probably 4063,5279 and 4068,5270. It
also draws the false half ring at 2606,2824. The arm is seen at 3 times, the others at about 5. The
candidate should not become the final as it is.

### The whole picture

MEASURED and by eye (`u6`). Side by side at a ninth of full size the two files look the same. The
ground and the outline are the same. In 20 places by lot, 10 of the grid and 10 mends, nothing false
was seen; one of them showed the green arm blurred. Nothing odd meets the eye where two changes lie
close.

### Toolbox

- `through` should take several masks of px, from several merges, laid over one finish's kept light,
  and hold that finish's wide level. That is this whole job in one call.
- `lay` should take px from a second merge and not only light from a window. That would have carried
  the 17 cells that lie in no window.
- A call that holds two finished pictures against each other should name lights fallen and lights
  added, colour by colour, and ask the sharp planes which side is right. The arm was missed for want
  of the last step.

### What stays unsettled

The master under all these files was made by a program that is lost. A whole render by a kept
program settles that. No render was made here.

## Last look at the file with both changes, at b899c9695

**Verdict: ANOTHER SMALL ROUND.** One disc: the newer final's light at 3926,5507, radius 3, gone 4
px further. It moves 120 px by at most 8.9 of 255. Nothing else that was looked at bars the file.

The reason is the strict rule and no more. Under the glint a fringe has two teeth. The last round's
disc holds the first, at 3919,5506. The second lies just past the edge of that disc: green 18 in the
newer final, 13 here, a fall of 26 per cent. The sharp shots show it as a point of its own through
five planes, higher than either merge has it. No eye finds the difference, at 9 times either.

**The reviewer's own fault.** This tooth was in the list of the review before (18 to 14), and it was
set aside there with ten others as glow or shoulder. It should have been the fifth disc of that
round.

If the disc is laid as above, and nothing else moves, the file is **FIT TO BE THE FINAL** by these
measures, and no further look is needed. The trial below was made on the whole file in memory.

The sentence for the owner stands as it was.

### 1. The eight discs

VERIFIED by eye at 7 times, in the picture and in the fine step alone (`v2`); heights MEASURED
(`v1`).

- In all eight the light is back as in the newer final. The green arm is whole. The half ring at
  2606,2824 and the added mark at 3110,5583 are gone.
- No patch, ring, step or change of grain is seen.
- No piece of grid is seen inside a disc or at its edge.
- The five lights at disc edges are not seen as lights at 7 times. They are soft remains of the
  newer final's haze: at each place the light is no brighter than in the newer final, and only its
  surroundings are darker now.
- One of the five can be asked of a shot, and there it is false: 4068,5267, green 2 to 15, where no
  sharp plane holds anything. It is the edge of the disc at 4068,5270. Four other shapes of that
  disc were tried (`v8`), and each drew the point itself too high. Leave it as it is.
- The other four (2492,4504; 3115,5578; 3351,5704; 3356,5715) have no shot: that they are remains of
  haze is ARGUED.

### 2. The two places asked about

**2584,2985: it does not bar the file.** MEASURED (`v4`). There is a real faint stub above the
yellow glint, and the file holds it. Over its own sides it stands 3.2 high in the newer merge, 3.0
in this one and 3.0 in the shot. Across it this file lies nearer the shot than the newer final does:
0.21 against 0.54 in red, 0.44 against 0.71 in green. What fell from 22 to 13 is the corner of the
grid that lay on it. The same test on the green arm comes out for the newer final, as it must (0.57
against 2.05).

**2483,4504: cannot be said by a shot, for none is kept.** By the numbers it does not look like a
loss. It is a green point: green 67 to 61, blue 51 to 54. Only its weakest colour fell, red 10 to 8,
and no px of it moved in this round. It does not bar the file.

### 3. The search once more

MEASURED (`u3`, `u10`, `v5`, `v7`). 178 tops in 71 places are not as in the third candidate; there
were 209 in 76. 32 went and one came, 2483,4504. Of the 74 tops in a kept window the shot stands
with the newer merge at 16, and each of the 16 was looked at in single planes.

- **3926,5507 is real and not held.** It is the disc asked for.
- 4206,4224, red 18 to 13: the shots hold a small red speck there, but neither merge draws it as a
  point. What fell is haze. A disc would draw a light of 25, which is false: leave it.
- 1731,2614, green 14 to 8: a dot among grains, where the grid of the newer final lies on it. The
  patch round it is nearer the shot in this file. It cannot be said how much of the 14 was the dot,
  and a disc would bring grid back.
- 2893,2221 and 3925,5331 are faint and broad, below what an eye can see, with the patch round them
  nearer the shot in this file. 2565,2986 is a slope inside the edge of the arm's disc, 11 to 8. The
  rest are slopes or the inside of a glint.

Added lights: 10 places by this search, 11 before. Both bad ones are gone. None that is left is over
23 steps. In a window, 4068,5267 is held by no sharp plane, and 4060,5255 (blue, 3 to 17) hardly:
the newer merge has that light too (2.5 and 2.8 in the light, the shot 0.2).

**The limit** is as before. 60 of 60 points wiped in one colour are named, faint lights are surely
judged only where a shot is kept, and 104 of the 178 tops have none.

### 4. The grid

MEASURED (`r19`). The call 9 before the change and 3 now; the first reader's rule as written here 26
and 17, in each colour 48 and 36. No cell is new. With the new disc in, the counts are the same.

The author's reason for the two counts is right (VERIFIED, `v9`). The rule asks one px of each 8 px
cell. With the asked column moved by 4 px, this probe gives the author's 36 and 9. Asked of every px
and divided by 64 it gives 26.4 and 17.8. So by that rule a third of the grid's area is gone, not
three quarters. The call, which asks for grid that can be seen, gives 9 and 3.

### The rest

MEASURED (`u1`, `u2`). The TIFF equals the array, with the hash ec2208ccec5d. 0 ground px lit, 0
newly black. The mends alone still differ from the third candidate at 0 px, so line 7 stands
(DERIVED). What stays unsettled is the same: the master was made by a program that is lost.
