# The faults in the finished green scarab (lane qf-scarabfaults)

One finished picture of the green scarab, "A2", which its photographer chose. A fault hunt named 76 places. 9 were
planted, 67 were not (the brief says "about thirty"). This page says which of the 67 are faults, which are the
animal's own, where each fault comes from and what mends it.

- For the photographer: [the sheet of the eight worst](qf-scarabfaults/sheet.png).
- Every place: [places.csv](qf-scarabfaults/places.csv). What makes a fault was fixed first:
  [criteria.md](qf-scarabfaults/criteria.md), committed before a place was sorted.

## The count

| | hunter's 67 | mine, 16 | all |
| --- | ---: | ---: | ---: |
| real fault | 49 | 14 | 63 |
| the animal's own | 6 | 1 | 7 |
| cannot tell | 3 | 1 | 4 |
| not in his picture | 9 | 0 | 9 |

VERIFIED by eye at 4x, plain pixel doubling, beside the single shots. Only 5495,207 (black in A2) and 3215,3790
(mine) were judged without a shot.

**The hunted picture is not A2.** MEASURED: the hunt ran on Strehl's own Develop of the same master. A2 was made from
that master by an agent's own program. So nine calls, mostly haze on the ground, are not in A2. A2 is also brighter,
so a fault of the merge shows more in it. The list's x, y are the upright master's; an A2 pixel is (x + 44, y - 181),
settled on five places (0,0 off, likeness 0.93 to 0.95).

**The second sort.** 23 of the 67, drawn by lot, sorted again from numbered crops: the same answer in 21. The two that
differ were 862,3620 (cannot tell, then own) and 1227,5365 (real, then cannot tell); both now stand as "cannot
tell". The second sort came the same evening and most places are easy to know again, so it was not truly blind.

## The kinds, and where they come from

| kind | hunter's | mine | where, as seen in the kept window |
| --- | ---: | ---: | --- |
| glint: square, ringed, combed, black pixels at its edge | 19 | 4 | merge, and a step after it |
| flat fill where the shots show grain | 11 | 8 | merge |
| square tile edge, on an 8 px grid | 9 | 0 | merge |
| ghost: blurred light of another depth | 6 | 0 | one seen: a step after the merge; five not seen |
| wrong colour in a patch or a pixel | 3 | 1 | merge |
| the cut outline eats the animal | 1 | 1 | Develop and hand |

What was seen, and how far it carries:

- **The shots are clean.** At 60 of the 63 the single shots, or the planes of the kept window, do not hold the fault
  (VERIFIED). The other three: 945,3135 has a weak coloured fringe in the shots; at the two outline places the
  fault is not in the master either.
- **Black pixels at 4500,4720.** No single shot has them. The joined plane has them, before any merge. So they are made
  where one plane is joined out of its four shots and its short exposures; the merge spreads them. VERIFIED here,
  ARGUED for its like (3035,1772).
- **Develop and the hand** made two faults, 4060,6090 and 4720,4885. Everywhere else the master has the same mark.
- **Inside the kept window** 12 faults were traced with folds (9 called, 3 mine): 8 the merge, 2 a step after it, 1 both,
  1 the joining of a plane. **Outside it** 49 faults lie between the clean shot and the master: "merge or a step after
  it". Which of the two is not known there, and the table says so. Eight of them beside their shots:
  [shots-beside.png](qf-scarabfaults/shots-beside.png).

### How the merge makes them (MEASURED in the kept window, [winners.png](qf-scarabfaults/winners.png))

- Round a bright glint, the finest detail is not taken from the plane that is sharp there. It is taken from planes
  further and further off, in rings: the choice follows the edge of the glint's own disc of blur as it grows.
- In the window's 800 px the finest size takes a plane more than 10 away from the one the broad sizes take in 33 % of
  the pixels, more than 20 away in 20 %, more than 40 away in 9 %.
- The parts then do not belong together, and their sum falls below every plane. Without the last clamp those places
  are black holes. The clamp fills them with the darkest plane's value: a flat fill.
- The straight edges are where a coarser size changes plane from one of its cells to the next: DERIVED from the winner
  maps and the 8 px grid.
- It is local. In plain skin the fold keeps 0.95 of the sharp plane's fine texture in the middle case; 6.3 % of the
  tiles of 16 px keep under half ([grain.py](qf-scarabfaults/grain.py); the control, the plane blurred, gives 0.43
  and 75 %).

### What a step after the merge adds (MEASURED: the fold against the whole master)

- 4866,4974: a crumb is sharp in planes 90 to 94 and sharp in the window's own merge. Both whole masters show a
  blurred ball with a comb. Something after the merge replaced it. The glint layer is the likely one: ARGUED.
- 3889,5698: the dark notch and the ring are not in the fold. 3960,4561: the square is, the rings are not.
- The same steps also help: many glints that are ragged in the fold are whole in the master (4545,4805).

## What mends them

**No switch that a fold takes today mends these faults** (MEASURED, thirteen folds of the window; look:
[folds.png](qf-scarabfaults/folds.png)).

| fold | glint area at 3960,4561 / 4137,4517 / 3889,5698, px | plain-skin tiles under half |
| --- | --- | ---: |
| the sharp plane itself | 56 / 27 / 69 | |
| haze rule, as in A2's master | 154 / 121 / 290 | 0.063 |
| with `STREHL_PYRAMID_COARSE_EVIDENCE_FINEST=1` | 145 / 88 / 237 | 0.067 |
| that, contrast 0.0,0.02 | 145 / 88 / 237 | not measured |
| `STREHL_PYRAMID_POOLED_RATIO=8` | 144 / 95 / 254 | 0.065 |
| site lift left out | 151 / 126 / 289 | 0.059 |
| no switch at all | 144 / 123 / 288 | 0.064 |

- `FINEST=1` narrows glints by 6 to 27 %. Tile edges, flat fills and combs stay. It moves 5 % of the window by more
  than a quarter stop; I looked at the three places it moves most (4545,4805; 4386,5092; 4448,4610): narrower
  glints, no new mark. It is NOT CLEARED and NOT TIMED.
- Averaging off and the noise gate left out change nothing at these places. Per-level hull and no pooled evidence are
  refused with the haze rule. `STREHL_FUSION`, which weighs planes by a depth map, is refused on a kept
  window. It aims at this very cause (ARGUED), so it is worth one window filled under it.
- **Develop**: `ground: 'as shot'` at 4060,6090. In the hole that A2 cuts (8,116 px) 96 % of the pixels stand above 2 of 255,
  against 32 % with the black ground. The price: 61 % of the ground beside it also rises above 2 (5 % before). Far
  away, at 2150,1000, the ground goes from 0 to 2. Not a good trade; the outline should be redrawn at that place.
- **Laying the sharp plane over the fault** works. Shown on crops only, nothing written into A2:
  [mends.png](qf-scarabfaults/mends.png). Before, the fine marks in the brush agree with the sharp plane's by 0.04 to
  0.58 (1 is the same); afterwards 0.92 to 0.99, which is so by construction, so judge the crops. Skin, scales,
  crumbs and tile edges come out clean. Glints come out right in shape but grainy, with stray coloured pixels.

Two calls would be needed that are not built:

- `retouch`: takes a place, a soft brush and a plane number (or "the sharpest"); fits that plane's light and colour to the
  picture round the brush; gives a layer that can be taken off. It needs the planes without a window: `lost` already reads them.
- `layer`: takes a drawn outline and a value (black, or the master's own light); gives the ground mask of one picture,
  corrected at one place. It would end the streaks at 4060,1853 and 3975,1780 and both bites.

## Windows to fill at night

800 px each, two choices of plane rule if there is time: the switches of A2's master, and `STREHL_FUSION=depth`.

| corner | middle (`at=`) | real faults in it |
| --- | --- | ---: |
| 3513,1440 | 3913,1840 | 9: tiles, ghosts and patches at the shield's right shoulder |
| 2888,1440 | 3288,1840 | 7: combed and boxed beads, the seam |
| 3668,3070 | 4068,3470 | 5: flat fills on the right wing case |
| 1785,2783 | 2185,3183 | 5: the square lump, smears, the left wing case |

23 faults outside stay uncovered. Most are of the same kinds; not so the two blue blobs on the hind leg (2117,8378; 2360,8262).

## What I did not do, and what limits this

- No render, no window fill, no build. The window was filled by another build with no switch set; the folds say "for a
  look only".
- My walk was one pass at native pixels over the whole animal. It found marks of the same kinds nearly everywhere on
  the wing cases. The 14 are the plainest, not all: **the true number is higher than 63** (ARGUED).
- The colours of planes in the crops come from a fitted table and are only near. Shape and texture are what was judged.
- 5210,6447 in the master (not in A2) is a hot photosite that the placement drags along: the single shots show the green
  pixel. `STREHL_HOT_SITES=stack` is made for that; not tried.
