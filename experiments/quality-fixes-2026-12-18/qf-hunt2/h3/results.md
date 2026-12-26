# h3: steps, boxes and grids. What was found (author-run)

Measure: [measure.md](measure.md). Places are upright master px. Crops: `crops/`. Scripts write their
arrays to `G:\strehl-work\qf-hunt2\h3\`.

## Controls (MEASURED, `control.py`)

| | clean made picture | planted |
| --- | --- | --- |
| S, places (cornered) | 534 (1), no favourite position modulo 8 | 99 of 100 boxes found, 89 as cornered |
| W, period 2 px | 0 | 83 of 96 |
| L, seams | 1 at a real edge | the seam of 1 code found over 11 pieces |

A placed plane has no grid: 382 runs in three planes, 183 on even gaps and 199 on odd.

## What was flagged

| picture | S runs | even : odd gaps | share the grid explains | W places | share of lit px |
| --- | ---: | --- | ---: | ---: | ---: |
| green scarab, master | 4059 | 3509 : 550 | 73 % | 1092 | 0.28 % |
| green scarab, chosen | 4795 | 3323 : 1472 | 39 % | 1716 | 0.52 % |
| black jewel beetle, master | 3210 | 2379 : 831 | 48 % | 222 | 0.04 % |
| black jewel beetle, chosen | 4802 | 2807 : 1995 | 17 % | 148 | 0.02 % |
| dragonfly, master | 4007 | 2906 : 1101 | 45 % | 105 | 0.01 % |
| second beetle, chosen | 2088 | 1176 : 912 | 13 % | 30 | 0.01 % |

By eye, the worst of S: scarab (chosen) 9 faults, 5 own, 6 cannot tell of 20; beetle (chosen) 4, 14, 2;
dragonfly (master) 12, 5, 3; second beetle 0, 20, 0. W: scarab 16 faults and 4 cannot tell of the top
20, 11 of 20 drawn by lot (`draw.py`); of the top 7, beetle 2, dragonfly 1, second beetle 0.

## 1. A weave of 2 px round the glints of the green scarab

![five places, 4 times](crops/weave-chosen.jpg)

A mesh or stripes with a period of 2 px on the flank of bright glints and in the dim skin beside them,
16 to 30 px wide. At 1 : 1 it is a fine screen at the strongest places
([native](crops/weave-native.jpg)); doubled it is plain.

- **Stage: the fold, then strengthened by the restoration.** MEASURED in the window: share of lit px
  with the weave: a sharp plane 0.006 %, the fold 0.14 to 0.20 %, after the restoration without a glint
  layer 0.38 %, with it 0.33 %. [The steps](crops/weave-steps.jpg).
- **Cause: what the site lift leaves behind.** With `lift` off (a fold that qf-scarabfaults kept) the
  share is 2.96 %, with it 0.17 %. So the lift removes about 95 % and this is the rest.
- **Test 1 that would kill it: a plane holds the weave.** Twelve places, all 182 planes (`planes.py`):
  at ten places no plane reaches 2 codes, at the other two one or two planes do; the fold with the lift
  off has 2.9 to 6.7 codes at all twelve.
- **Test 2: tiles where the winner hardly changes hold the grid too.** They hardly do (`cause.py`): E /
  O is 1.04 where neighbouring blocks take planes less than 1 apart, 1.08 at 1 to 2, 1.17 at 2 to 4,
  1.28 at 4 to 7, 1.51 above. The 1.04 is not nothing: a small part has another source.
- **The clamp hides more of it**: without the clamp the fold's share is 1.20 %.
- **How wide:** 0.28 to 0.52 % of the scarab's lit px (0.52 % flagged, 11 of 20 seen). Below what the
  eye sees, every merge is built of 2 px blocks: E / O is 1.04 to 1.16 in all three windows, 1.000 in
  the planes.
- **Other stacks** (masters without the glint layer, share of lit px): green-gold scarab 0.041 %,
  another pass of the black jewel beetle 0.049 %, glitter weevil 0.001 %, weevil close-up 0.000 %. Of
  the six strongest places in the green-gold scarab three show the mesh when lightened (3490,4606;
  2214,4690; 2650,3554).
- **Nearest record:** `docs/proposals/2026-12-site-lift-fold-spec.md`, section 8: a faint grid at glint
  A, "neither is visible at a normal white", and "if W5's crops show it at a normal white on any stack,
  report it"; hunt log C13, "not visible at T1"; `qf-glintring.md`, "a faint weave of single pixels",
  there laid to rings of the glint layer. New: it shows in a chosen picture, it is there without the
  glint layer, how wide it is, and what drives it.

## 2. Scraps of the wrong skin with straight cuts in the chosen black jewel beetle

![the filled fields](crops/fields-chosen.jpg)

At the left edge of the wing case, x 560 to 640, y 5190 to 5500, orange scraps lie in the dark skin and
dark speckled scraps in the brown edge, cut along one upright line at x = 601. It is plain at 1 : 1
([native](crops/fields-native.jpg)). The master has none of it.

- **Stage: the finishing hand.** VERIFIED by reading `agent-develop-sternocera/code/clean.py`: in four
  fields (`F` in `hand.py`) red grains are found by colour and covered with skin moved by (41, 23) px,
  by `np.roll` over the field's box. That goes round the box: the first 41 columns and 23 rows take skin
  from the far side, up to 540 px away (the dark scraps, left of the line). Right of the line the skin
  comes from 41 px further left, which is orange there: the fill never asks whether the two skins match.
- **The test that would kill it: the cuts do not lie on box edge + shift.** They do. Steps in the chosen
  picture on x = 601 (560 + 41): 10, against 0.15 on each of the 40 lines round it, and 0 in the master;
  on y = 4923 (4900 + 23): 2 against 0.03 (MEASURED).
- **A second kind from the same hand:** the polygon `GP` that takes a curl off the ground ends at x =
  462 and cuts a glint in half with a straight upright wall 48 px high, at 463,8116.
- **How wide:** the fields changed 177,700 px by over half a stop, 0.5 % of the lit px. Most of that is
  honest filling. The wrong part is the strip of 41 px in the fourth field, about 50 x 310 px, and
  single blocks at 1095,4850 and 5727,4923.
- The second beetle's `clean.py` has the same line, but its list of fields is empty (VERIFIED), and no
  such cut was found there.
- **Nearest record:** none found for this picture. `qf-scarabfaults.md` names two faults of the hand in
  the green scarab, of another kind.

## Known faults seen again

- **Glint layer boxes on the dragonfly are far wider than recorded** (qf-glintsquares: 5). Twelve of the
  20 worst steps are bright slivers and facets turned into flat blocks of 10 to 45 px with straight
  ends: 2687,2744; 1356,2853; 5660,6996; 1158,2351. Cornered runs in the whole master: 100 with the
  layer, 6 without (MEASURED).
- **Square tile edges on the 8 px grid**, so far listed for the green scarab, are in the chosen black
  jewel beetle too: an orange disc cut in half at 2417,1896 and a flat block at 3312,1656.

## Nothing found

- **Tile seams:** none in four masters. No position modulo 64, 128 or 256 stands out at the borders of
  the restoration's tiles (256 px) or elsewhere; the long lines found are the animals' own (sutures,
  veins, ridges).
- **Periods 4 to 64 px:** the excess lies on all even gaps; 4 and 8 px add little (cornered runs in the
  scarab: 21 of 53 on the 8 px line). No weave of 4 px was looked at one by one.
- **The second beetle** is clean in this class.

## Limits

- Colours of planes and folds come through a fitted matrix: shape and period are what was judged, not
  strength to the last code.
- The chosen green scarab was made from a master of its own; the window's folds are of another build.
  Both hold the weave.
- W misses weaves under about 6 px and beside the brightest cores. The flagged share is smaller than
  what the crops show.
- One plane for each window served as the control of S, W and Q; `planes.py` read all planes at twelve
  places.
