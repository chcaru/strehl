# The green bars in the violet lights of the black jewel beetle

Lane `qf-greenbars`. Python only: no fold, no fill, no render, nothing on the card. All of it was run
by the author, and nobody else has read it yet. The pass lines were committed before the first count:
[pass-lines.md](pass-lines.md). Places are x, y of the finished file.

![the five strongest at 1, 2 and 3 times](five.jpg)

**Round two found the cause of most of them: [round-two.md](round-two.md).** The camera fills in one blue
row of its sensor in six, and at small lights those values are wrong. What this page says of movement and
of the animal's colour is what was thought before that, and is kept as it was written.

## In short

- **The bars are real px of the shots. The finish does not draw them, it makes them plain.** So by pass
  line 3 the lane stops here: no cure and no candidate were made (lines 4 and 5 were not begun).
- MEASURED: 465 places in the chosen black jewel beetle answer the measure. In **121** of them the px
  is green to the eye's reckoning (green 8 steps or more over both red and blue). The other 344 are
  steps from violet to light blue, which nobody would call a green bar.
- By eye (the author, not blind): one is found at **2 to 3 times**, if one looks there. At full size
  it is hardly to be found, even by somebody who knows the place.

| Chosen picture | Answer the measure | of them green | upright, level | longest green | green dots of 1 or 2 px |
| --- | --- | --- | --- | --- | --- |
| The black jewel beetle | 465 | 121 | 92, 29 | 9 px | 1,415 |
| The rainbow beetle | 234 | 73 | 59, 14 | 17 px | 778 |
| The green scarab, final of 2026-12-28 | 46 | 13 | 7, 6 | 4 px | 406 |

MEASURED with `count.py` and `green.py`. Every bar is in [bars-found.json](bars-found.json).
The green count was
added after the first count, because crops showed that the measure as fixed names too much. Both are
given, as the pass lines ask.

The five strongest green ones of the beetle: 4658,4214 (4 px, the one that was found first, there named
4659,4209); 5116,4212 (3); 3356,5204 (4); 4869,4378 (3); 3593,7272 (3). The third lies at the edge of
a green light and is no bar to the eye. Of the rainbow beetle: 4288,4345 with 4288,4341 (one line on
its rim, broken by the measure), 3499,4177, 2901,3640, 3010,4392.

## The cause

**1. The merge has them.** "The merge has nothing there" holds for brightness, not for colour. At
4658,4214 it holds 473, 11,671, 8,072 (red, green, blue, in steps of the sensor), between -494, 6,680,
16,712 on the left and 501, 4,614, 7,996 on the right. Shown plainly the px is not lighter than what is
round it, so it is easily missed.

**2. The finish, one step at a time** (`steps.py`, all 121, the last step equal to the picture in
every px at 121 of 121):

| The light of the merge, and then | Stands out by, middle of 121 | Green and stands out by 20 | Called a bar |
| --- | --- | --- | --- |
| nothing: the merge shown plainly | 23 | 67 | 27 |
| the finish's brightness, the merge's colour, cut off at white | 27 | 89 | 40 |
| led into the colours of a screen | 29 | 98 | 56 |
| the colour of dark px taken from beside | 28 | 95 | 55 |
| **colour stronger, 1.75 times** | **46** | **121** | **120** |
| light px paler: the picture | 46 | 121 | 121 |

The step that makes most of them plain is the stronger colour. At 4658,4214 leading the colours into
those of a screen does it already: the violet px beside go to near white, and the green px, which
fits into the screen's colours, keeps all its green.

**3. A made light of a few px** (`made.py`), violet as the px beside that bar, one column changed over
4 px. With nothing changed, with the column twice, half or a tenth as light in all colours, or with its
red below nothing, the finish shows no bar. It shows one when the blue of the column falls to .4 or
less at the same green, or with the figures of 4658,4214. At blue .5 it shows a pale one that the
measure does not name. Whenever the finish shows a bar, the same light shown plainly has one too.

**4. The shots have them**, before anything is merged. A window of the beetle's planes was kept, and
26 of the 121 lie in it. Asked was whether the px is greener against blue than both beside it by a
tenth, and greener than blue:

| Asked of | At the bars | 4 to 6 px beside them, 18 places each, mean (most) |
| --- | --- | --- |
| the sharpest plane there | 19 of 26 | 1.3 (4) |
| any of the five planes round it | 25 of 26 | 3.5 (6) |

MEASURED with `planes.py`. And through the finish (`shots.py`):
the sharpest plane was laid in the merge's stead at the
25 that lie far enough inside. The px stays green in 24 of 25; the measure calls 12 of the 25 a bar
again, the others lose an end or stand beside green grain. Above the picture, below the one plane:

![six bars, in the picture and in one plane through the finish](shot.jpg)

**So the merge does not write them.** Whether they are the beetle's own colour or come from how one
plane is taken is **not known**. For the beetle: thin layers do change colour from px to px in a glint,
and brightness goes with it. Against it: 92 stand upright and 29 lie level, and in the rainbow beetle
59 and 14. `ways.py` asked whether that is the light's own way: over all px that stand out in the
beetle, lighter ones are as many across as down (1.03), greener ones 1.15 to 1. So the long green ones
are more one-sided than anything else there, and in the scarab that is not so. ARGUED: a small
movement between the shots that make one plane would do that, as green and blue come from different
shots. Nobody has measured it.

**What the next lane should ask**, in this order: at the 26 places, green and blue of each single
shot of the group, before they are put together; whether the way of the bars goes with the way of the
sway of that group; and a second capture of the same animal, turned by a quarter. If the bars turn with
the animal, they are the animal's.

**What a cure in the finish would mean.** It would take green out of px where the shots hold green. By
pass line 4 that is a real light falling, so it would fail by its own rule, at least while the
question above is open. The honest choice in the finish is only how strong colour is made in lights
of 1 px, and that is a choice of taste for the owner, not a mend. It was not built.

## How the measure is fooled

`python test-bars.py` prints WELL: 960 of 960 planted bars found, none named in 160 clean pictures of
eight kinds.

- It names a hair of 1 px of which 3 to 40 px lie in light (20 of 20), and steps from violet to light
  blue (344 of the beetle's 465).
- It misses bars 2 px wide and bars beside skin darker than half (0 of 20 each), and slanting ones,
  which it calls dots. So 121 is no count of all green faults.
- It breaks one long line into several where a px of it fails.

## The bench

Calls used: `stack`, `through`, its `.lay` and `.at`, `window`: 5. Searches: 7, none of which named a
call for this. By hand: 209 lines here and about 150 in the scratch folder.
The first result that somebody could repeat (the three counts) came after 6 minutes.

1. **No call takes a finish apart by steps.** `through` gives the picture and the inputs of the last
   row, not what each step of that row does. `steps.py` had to change the finish's settings from
   outside. A way to ask "the picture without this step" at one place would have answered this lane.
   Failing input: `python scripts/bench "which step of the finish draws a fault"` names no such call.
2. **`through` stands still on a busy PC and does not say so.** It starts its rows below normal
   priority. With about fifty other Python jobs at normal priority, its first row had 0.1 s of the
   processor in 6 minutes, twice; the author took it for hung and ended it. At normal priority the same
   call took about ten minutes. It should say after a minute that its row gets no time.
3. **No call finds lines of one colour, 1 px wide.** `stripes` finds grids of 2 px only. Failing
   input: the chosen beetle at 4658,4214.
4. **No call puts one px of the picture, the merge and the sharpest plane side by side in numbers.**
   `why` tells which plane won, not the three colours of the px and its neighbours.

## Limits

- One plane stands for "the shots": a plane of this stack is already put together from its group.
- 26 of the 121 lie in the kept window. The other 95, and all of the other two animals, were not
  asked of the shots. For those the cause is ARGUED to be the same.
- The two other finishes were counted, not taken apart.
- No blind reader looked. All that is said of the eye is the author's.
