# h1: false colour beside highlights and at thin bright things

Author-run on 2026-12-25 and 26. No render, no fold: arrays that exist. The measure is in
[measure.md](measure.md). It was written before any picture was seen; what was added later stands at its
end. Places are x, y in master px. Colour is OKLab a and b times 100, about 2 to a just noticeable
difference. "As chosen" is the owner's chosen picture.

**In short.** Coloured dots that no shot holds are rare in all three windows. But three things hold.
White, pink and grey things turn red in the merge of the dragonfly and the beetle. The chosen beetle has
cut-out pieces of a wrong colour, laid by hand. And bright edges carry violet on one side only, mostly
the left.

## The controls (MEASURED, `false.py`, `count.py`, `clean.py`)

Limits D 8 and F 8 unless said.

| | Scarab | Beetle | Dragonfly |
| --- | --- | --- | --- |
| Planted red or violet, 3 and 5 px, found | 85 of 89 | 89 of 89 | 77 of 89 |
| Planted green, 3 and 5 px, found | 10 of 44 | 8 of 44 | 31 of 44 |
| Planted, 1.5 px, all three | 12 of 67 | 11 of 67 | 7 of 67 |
| Clean control (a true shot), places | 0 | 0 | 0 |
| Merge with red moved 2 px, places | 471 | 101 | 156 |
| **Merge today, places** | **3** | **0** | **14** |
| Merge today, places at F 4 | 7 | 25 | 43 |
| Clean control at F 4, places | 0 | 0 | 1 |
| Lower limits (D 5, F 5, lightness .15), places | 45 | 153 | 59 |
| Clean control at the lower limits, places | not run | 33 | 0 |

The middle F over the odd px is 0.11, 0.06 and 0.39 in the merges and 0.14 or less in the clean controls.
So the table that turns a shot into the master's colours costs little.

At the lower limits the beetle and the scarab are judged at the light of the chosen picture. So the
measure is blind to green on green animals and to single px.

## Looked at, one by one (by the author, names in sight)

| List | Fault | The animal's own | Cannot tell |
| --- | --- | --- | --- |
| Dragonfly window, F 4, twenty worst | 16 | 0 | 4 |
| Beetle window, lower limits, red, twenty worst | 14 to 16 (7 to 9 of them also as chosen) | 2 | 2 to 4 |
| Beetle window, F 4, all four that lie inside | 0 | 0 | 4 |
| Scarab window, F 3, all six that lie inside | 2 | 2 | 2 |
| Beetle as chosen, cut-outs, twenty worst | 18 | 0 | 2 |
| Violet with its light to the right, as chosen: scarab, beetle, second | 20, 12, 15 | 0, 3, 1 | 0, 5, 4 |
| Second beetle, whole master, D alone, twenty worst | 0 | 20 | 0 |
| Scarab, whole master, D alone, twenty worst | 3 (find 3) | 15 | 2 |
| Dragonfly, whole master, D alone, twenty worst | 0 | 17 | 3 |

D alone says nothing of false or true on these animals. Its lists for whole masters are no finds.

## Find 1. White, pink and grey things turn red

![Beetle](find-2-red-beetle.jpg)

![Dragonfly](find-2-red-dragonfly.jpg)

- **What one sees.** Dragonfly: hairs and pale points in the dark bays beside the cyan cells are dim red
  dots and dashes of 2 to 7 px. Pink-white streaks beside the cells are red. As developed at full size
  the streaks are plain and the dots are faint. Beetle as chosen: crimson beside cyan glints where the
  shot is grey or tan (3603,3811; 4914,2962; 4904,3229).
- **The cause: green and blue lie on the floor, red does not. MEASURED** (`reddots.py`). On the
  dragonfly's false red px the merge has 5.1 times the least red of all planes, and 1.00 times the least
  green and the least blue (middle). 72 % and 66 % of them lie within 5 % of that floor, against 16 % of
  any px as light. Against the sharp shot the merge keeps 0.54 of red, 0.19 of green and 0.23 of blue.
  True red px of the dragonfly lie there in 18 % and 17 %.
- **On the beetle the cause is shown for green only.** Green lies on the floor in 48 % of the false red px,
  against 29 % of any px as light. Blue does not: 23 % against 27 %. Against the sharp shot the merge keeps
  0.78 of red, 0.41 of green and 0.53 of blue. So blue is lost there too, but the floor does not explain it.
  The first text of this file gave 48 % and 23 % without the figures to hold them against.
- **The stage: the fold and its clamp to the range of the shots.** It is there without the glint layer:
  69 one-coloured red points in the window with it and without. ARGUED: the cyan glow of other planes
  pulls green and blue under the true value, the clamp stops them at the least plane, and red has no
  such glow.
- **The test that would kill it:** green and blue well above the floor. Run; the cause stands. Not run,
  for it needs a fold: the same window with the clamp off.
- **The new merge rule does not cure it** on the dragonfly: 46 places of false red against 43 today.
- **How wide.** Dragonfly window: 512 false px of 6.96 million lit ones, 0.006 to 0.007 % after the hit
  rate. Beetle window: 1,207 of 5.25 million, 0.007 to 0.018 %. Small in area, but it sits on hairs and
  at glints. Points in red alone: 69 in the merge of the dragonfly's window, 13 in its sharp shots; 181
  in the whole picture. The other three: 2, 3, 8.
- **Nearest records.** Q51 (five red dots beside the glow, unverified: this answers what such dots can
  be, those five were not looked at) and `qf-pitfloor.md`, "The clamp also makes a false colour", for
  the floors of pits. New: hairs, points and the surroundings of glints; the count; the dragonfly; the
  chosen beetle.

## Find 2. Cut-out pieces in the chosen beetle

![Cut-outs](find-1-cut-outs.jpg)

- **What one sees.** Cyan, green or violet specks of 8 to 40 px with hard, ragged edges, where the merge
  has a tan or red grain or nothing. Some bright scales have a round bite out of them (5631,5695;
  4390,7919). At full size they read as bright odd specks. The cut edge shows when enlarged twice or
  more.
- **The cause: the finishing agent's hand. VERIFIED by reading** its `clean.py`, "fields of loose red
  and tan grains". In four fields every grain found by colour is replaced px by px from the first of
  eight fixed offsets that is clean. Nothing asks whether the piece fits, and light alone is matched. So
  a bright scale is carried in, cut by the mask. The program says of itself that these places are drawn.
  It does not say that they look cut out.
- **MEASURED** (`patches.py`): in the fill the chosen picture and the merge are unlike (0.08), outside
  it alike (0.93).
- **How wide.** 855 pieces, 177,922 px, 15 % of the four fields. Over the control's 95th part in both
  step and colour, and light enough to see: 131 pieces, 20,013 px, 1.7 % of the fields (8 by the same
  limits in the control). With the hit rate 1.5 to 1.7 %.
- **The test that would kill it:** such pieces outside the fill mask. By the measure of hue
  (`chosen.py`) the beetle has 45 places whose hue the master does not hold. The twenty worst were
  looked at: 13 lie in the four fields and two more under other hand fills. The other five look like
  light laid in from single shots (ARGUED).
- **Nearest record:** none for the look. The second beetle's own finish has no such fields.

## Find 3. Violet on one side of bright edges

![Violet edges](find-3-violet-edge.jpg)

- **What one sees.** A line of violet or violet-white, 1 to 2 px wide and 3 to 15 px long, on the left
  edge of yellow glints (scarab) and of white hairs, edges and dust (second beetle, beetle). Plain at
  three times, hardly seen at full size.
- **MEASURED** (`sides.py`, as chosen): violet px with their light to the right against to the left:
  scarab 2,604 to 196, second 894 to 200, beetle 1,721 to 355. Above and below are nearer to alike.
  Mirrored, the sides change places.
- **The stage: before the merge.** The sharp shots have it too, 780 to 87 in the scarab's window. Not
  the fold, not the layer, not the restoration. The lifting of the darks in the finish makes it seen.
- **The cause: UNVERIFIED.** Tests run:
  - An angle of light on the sensor or a scale error of the lens: it would change side across the frame.
    It does not, in any of the three. Killed.
  - Light spilling from full photosites (`shoulder.py`, single shots of the scarab): blue goes on past
    the left edge about twice as far as past the right, and far under full scale too. Killed. On the
    beetle the two edges are even, and on the dragonfly the right one has more. So it goes with the
    capture, not with the camera alone.
  - The offsets of all glints, moved back over the whole picture (`rimtest.py`): no change. Killed as
    the only cause.
  - Blue alone moved to the right (`sweep.py`): the sides are even at about 0.4 px in the merge of the
    scarab and under 0.1 px on the dragonfly. So blue does lie to the left at these edges. But the count
    of violet px falls by 7 to 10 % at best.
  - Not tested: the light coming from one side on a surface whose colour goes with the angle. The white
    hairs speak against it (ARGUED).
- **How wide.** 322, 109 and 182 places of 3 px or more (scarab, second, beetle), times the hit rates
  1.0, 0.75 and 0.6.
- **Nearest record:** `qf-fringes.md`. It found no displaced rims in the published pictures, on patches
  of ordinary skin and not at glints. New: at glints there is one, on one side.

## One line each

- Rainbow glints as in Q50 at two more places of the dragonfly, 2753,3726 and 2778,3730. The new rule
  makes the first one white.
- In the scarab's window the merge without the glint layer has 81 points that stand out in blue alone,
  with the new rule and no layer 151, with the layer 6, the shots none. They look white inside yellow
  glints. As developed nobody sees them.

## Not seen

Single px. Green on green animals. Everything outside the windows in the merge, but for points in one
colour. The second beetle against its shots: it has no window. An HDR display. All marks are the
author's own, names in sight.
