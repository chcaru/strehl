# Round two: neither the animal's colour nor movement. The camera fills in one blue row in six

Lane `qf-greenbars`, diagnosis only. Python only, no fold, nothing on the card, no capture opened. All
of it is author-run and unread by anybody else. The lines were committed before the first run:
[round-two-pass-lines.md](round-two-pass-lines.md). What was asked after they were read is marked so.

## In short

- **By the lines as they were fixed the answer is "cannot tell"**: the recorded movement cannot make
  the bars, but they are not in the other planes either, as a colour of the animal would be.
- **Asked further, the cause came out.** This camera writes about one blue row of its sensor in six
  with values worked out from the px round them. The project knows these rows and keeps their list
  (`filled_sites` in `crates/strehl-core/profiles/ilce-7cr.toml`). At a light one or two px wide such
  a value is wrong, blue drops in one row, and the px turns green.
- Of the 20 upright bars that a sharp plane holds, **17 have their blue from a filled row**; by lot it
  would be 3. In every second plane of the window, px that stand out by half or more: **346 of 414 lie
  on filled rows**. In a million lights that is 124 on a filled row, 1.4 on rows of the same kind that
  are not filled, and 5.7 on all others.
- So most upright bars are **a fault, not the beetle**. The 4 level ones and 3 upright ones here do
  not come from it, and what makes those is not known.

## The lines

**Line 1, a moved shot** (`movement.py`, `four.py`; put together by hand after the engine's own rule).
49 lights without a bar. Nothing moved: 0 get one.

| One of four shots moved by | Get a bar, movement not known | put right as the engine does |
| --- | --- | --- |
| 0.1 px | 1 to 2 % | 0 % |
| 0.25 px | 3 to 5 % | 0 to 1 % |
| 0.5 px | 11 to 12 % | 1 to 2 % |
| 1 px | 24 to 29 % | 9 to 13 % |

MEASURED. The way of the movement does not foretell the way of the bar: moved along x or along y,
upright and level bars come equally often.

**Line 2, the real movement.** The engine's record of the groups was measured in the shots: a shot
lies 0.06 to 0.12 px (one standard deviation) from where it should. Stated floor 0.003 px, spread over
ten places of the frame 0.008 px. It was read, not measured again. What is left at the place, green of
odd against even px (`place.py`): 0.044 px at the bars, 0.037 at the like lights, p .69. Its floor: a
planted difference of 0.25 px is told from the places' own scatter at 63 % of them, 0.5 px at all, 0.1
px at none to speak of. This difference is half of what one shot moves. Asking with odd and even
exchanged only turns the sign, so it was no control, though the lines had asked for it.

**Line 3**, the 24 of 26 bars that one of the five sharpest planes holds, and 52 like lights:

| | Found | Says |
| --- | --- | --- |
| a. go when the movement is taken out, at its worst | 3 (as the map says: 0) | not movement |
| b. foretold sign towards a bar | 10 of 24 | not movement |
| c. rank agreement with the strength | .39, p .06 | between the lines |
| d. more movement at the bars | 0.067 against 0.056 px, p .013 | between the lines |
| e. like lights that get a bar from their movement | 1 of 52 | not movement |

Two of b to e, and three were asked. So: **cannot tell**. Two weak points, seen afterwards: e could
hardly say "movement", because the 26 bars were picked out of 103,523 lights. And at 8 of the 24 bars
the light comes from a shorter group of shots, whose own movement no record at hand holds.

**Line 4.** 70 other planes are sharp enough; odd and even fall otherwise in 43. **22 of 70 (31 %)**
have the bar: by the line that is no colour of the animal. From plane to plane the foretold movement
does not follow the bar either (.06, p .55). The bar stands in one plane: `s` is 1.7 there, 1.1 in the
planes next to it, and nothing beyond.

**The third question.** Moving blue by 1 px along x takes 23 of 24 bars away. That is no answer: it
draws new ones at 23 of 40 clean lights. By the line, "the animal's colour" is not used.

## After the lines

1. **The lens** (`lens.py`). What is the nearest light that a lens as fine as this one could show? At
   like lights the plane agrees with it. At ten of the bars, blue misses it by 1.4 to 7.6 times the
   noise; red and green hardly do. So blue is wrong in the plane itself. At 22 of 24 a weaker bar
   would be allowed.
2. **The row.** The ten of those bars had their blue from sensor rows with the same rest of six. That
   led to the list of filled rows, which was made from flat fields in another round and knows nothing
   of bars.
3. **The count** (`rows.py`, every second plane, places within a quarter px of a sensor row):

| In a million lights | filled rows | same rest of six, not filled | all others |
| --- | --- | --- | --- |
| green, standing out by a tenth | 906 | 442 | 514 |
| by half | 124 | 1.4 | 5.7 |
| by double | 36 | 0.4 | 0.4 |
| the other way, too blue by half | 383 | 48 | 84 |

MEASURED. The rows between, of the same rest but not filled, are the control: they show nothing. It
also explains round one's 92 upright against 29 level bars: the sensor's rows stand upright in this
picture. Even light and soft edges are spared: blue in a row against its two neighbours is off by
0.001 in the middle there.

A made light with its middle row filled gets a bar at up to 24 of 45, but upright and level alike. The
rule the camera fills by is not known, and the one used there, the mean of the four nearest blue px,
is not it.

## What follows

- **For the picture.** Bars on filled rows are a fault and may go. The green in them is real; what is
  wrong is the blue, which reads too low. So a mend puts blue back and takes no green away. For the 95
  bars outside the window this is ARGUED, as their planes were not looked at.
- **Where to mend it.** Not in the finish: where a plane is put together. A blue px from a filled row
  should not count there, in the long and in the short groups, and blue should come from its
  neighbours or from the next plane. This is step 4 of item P6 in
  `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`; `STREHL_FILLED_SITES=assemble`
  refuses today. P6 asked first whether the rows show in a picture. At lights of one or two px they
  do.
- **A line for that lane.** `rows.py` gives 124 in a million on filled rows. After a mend it should
  give about 6, as elsewhere, with no light dimmer.
- **For the retake list, one line.** One group shot twice, the second with the animal moved by three
  sensor rows: bars from filled rows stay with the sensor, a colour of the animal goes with the
  animal.

## The bench

Bench calls used: 1 (`window`, with its `planes`, `whole` and `where`). Searches: 7. By hand: 260
lines. The first result that somebody could repeat (lines 1, 3 and 4) came 4 minutes after the lines
were committed. The work-round for `through` was not used in this round.

1. **No call knows the filled rows**, or says which sensor row or shot a px came from. Failing input:
   `python scripts/bench "blue rows that the camera fills in"`.
2. **No call gives a group's movement.** `refused` names groups that failed, and all 131 here passed.
   Failing input: `python scripts/bench "sway of a group of four shots"` answers with `refused`, as a
   guess.
3. **A window does not say which px come from a shorter group.** Two neighbouring planes then hold the
   same light, and count as two witnesses. Failing input: planes 100 and 101 at 4658,4214.
4. **No call puts a group together from four shots**, so line 1 was done by hand.
