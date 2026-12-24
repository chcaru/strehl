# Review of the pit-floor lane

> Independent review of `impl/qf-pitfloor` at 4e2af5acd, 2026-12-24. Record under review:
> [qf-pitfloor.md](../qf-pitfloor.md). Scripts, tables and crops: `reviews/qf-pitfloor/`.
> The lane's later proposal (its section 14, at 3399c032e) is judged in the last section.

1. The fault is the merge's. The captured planes hold the grain. That stands.
2. The cause is told too narrowly. In the named pit floors the two finest scales are wrong, as the lane
   says. In at least half of all places that lose grain they are not the main fault. There the coarser
   scales give far too little light, and the last clamp wipes out grain that the scales had kept.
3. The clamp's count is right to the bit, on my reader too. It is no proof of a fault by itself: 5 to
   15 % of the fine cells have half their px or more at the least value.
4. The made pit is not a fair picture of the pits shown. With their own numbers the candidate mends it.
5. The candidate is still not fit to build, for a better reason: on the beetle nine planes are too many.
6. The haze rule alone does more than the candidate on the beetle, about as much on the Cyphogastra. **It
   does not mend the pit floors**, as the lane says too. They stay flat to the eye.
7. The crossed skin's texture is real. The lane's null could not show it. Another capture does.
8. The hook changes no byte on three stacks. In the largest window of the grid the lane's replay is not
   the engine's picture in a quarter of the blocks.

All figures are MEASURED by the script named, unless marked. Nothing is timed, no whole stack was
rendered. Places are upright, as in the lane's record. *Lost cell*: 48 px, kept under 0.7 today.

## The measure of "grain kept"

`scripts/judge.py`, `scripts/zero.py`; every judged cell of four windows. The reference is a pair of
planes chosen from the planes alone, so it does not know the answer. Medians, Cyphogastra A and the
beetle's pits:

| Input | kept | alike |
| --- | --- | --- |
| Placebos: the next cell's fold; 20 % noise on a 6 px mean | 0.00; 0.02, 0.03 | 0.00; 0.04, 0.06 |
| A plane blurred by 1 px | 0.74, 0.78 | **0.96, 0.97** |
| By 2 px | 0.39, 0.43 | 0.79, 0.82 |
| By 3 px, so no fine grain is left | **0.18, 0.22** | 0.58, 0.62 |
| Four planes off | 0.81, **0.18** | 0.96, 0.43 |

- Kept is fair, but its zero is about 0.2 and not 0. The lane's 0.13 to 0.21 at the beetle's F1 to F3
  means none, and its 0.45 in the pits means a blur of 2 px.
- **Alike does not see blur.** The lane's grid counts by alike only, so its "better" means that foreign
  things went. It does not mean that fine detail came back.
- Both divide by the local light, so a veil lowers kept. I also give *DN*, the same band, not divided.

## Claim 1, the planes hold it and the merge loses it: HOLDS, with a small change

Pairs of placed planes agree at r 0.84 to 1.00 at the places I read again (`tables/least*.txt`). Not all
twelve are lost: the lane's own table has 0.90 kept at the Cyphogastra's F1 and 0.79 at the beetle's P2.

## Claim 2, the finest scales and the clamp: HOLDS WITH A CHANGE (true of the pits, not of half the lost cells or more)

**The count is right.** VERIFIED with my own reader (`scripts/least.py`), 48 px, every px, no mask. R1 to
R4 are mine, chosen by eye on the fold before any count.

| Place | at the least, green | kept | light over the plane's |
| --- | --- | --- | --- |
| Cyphogastra P1, P2 | 0.88, 0.92 | 0.63, 0.62 | 0.92, 0.91 |
| Beetle P1, P2 | 1.00, 0.81 | 0.37, 0.84 | 0.77, 0.86 |
| R1, a pit, Cyphogastra (3842, 4094) | 0.62 | **0.95** | 0.93 |
| R2, plain skin, Cyphogastra (3180, 4470) | 0.98 | 0.38 | 0.81 |
| R3, a pit, beetle (5276, 3958); R4, dark skin (4266, 4248) | 0.75, 0.91 | 0.83, 0.88 | 0.53, 0.85 |

**The control** (`scripts/control.py`). Over the whole window 25 % of the Cyphogastra's px and 44 % of
the beetle's stand at the least value. Of fine cells (kept 0.85 to 1.15, alike 0.95) 5 to 15 % have half
their px or more there, of lost cells 83 to 100 %. Kept falls steadily with the share: 0.99 under 0.1,
0.92 at 0.6, 0.5 to 0.6 over 0.9. So the count is a good sign, and no proof at one place.

**The clamp takes grain that the scales had kept** (`scripts/clampcause.py`). The lane's own replay arms,
all 553 lost cells of the four windows, calm px, grain in DN against a plane's, median:

| | today | the sum before the clamp | its light over the plane's |
| --- | --- | --- | --- |
| Cyphogastra A, B (16, 16) | 0.43, 0.32 | **0.84, 0.89** | 0.05, under 0 |
| Beetle, pits, patches (142, 379) | 0.23, 0.28 | **0.91, 0.82** | under 0 |

Placebo, the sum a cell to the side: 0.00. By a strict line (over 0.7, at r over 0.8) the sum holds the
grain in 276 of the 553, today's fold in 31. What is wrong there is the light, and light comes from
scales 2 and up. The lane missed it, since kept divides by a light that is under zero without the clamp
(its table shows values in the millions).

**The lane's own oracle says the same** (`tables/cyA-first.txt` of the lane). The right plane at scales 0
and 1 only: F2 0.48 to 0.48. The right plane at scales 2 and up only: F2 0.95, F3 0.73. At the pits P1
and P3 the finest count for more (0.70, 0.74 against 0.50, 0.65). P2 is even.

**"53 to 82 % of the weight" is not what the tables hold.** At scale 0 the share on far planes is 0.03 at
F2, 0.35 at P3 and 0.28 at the beetle's P2. In lost cells the engine's scale 0 is over 4 planes off at 12
to 17 % of the px, scale 1 at 50 to 63 % (`scripts/winners.py`). **Spread light wins:** holds. Where
scale 0 is off in a lost cell, the plane taken has over twice the light at 81 and 93 % of the px. A plane
as far off on the other side: 50 and 86 %. **False colour:** holds at the beetle's P1 (red over green
0.54 to 0.44) and the first disc (0.42 to 0.25). In the Cyphogastra's pits it moves by 0.04 at most.

## Claim 3, the edges: HOLDS WITH A CHANGE (not shown in one window)

`scripts/steps.py`, engine files only. Made edges near a change of plane at scale 0 or 1, against the
same map moved by 24 px: beetle's pits 0.81 and 0.59, Cyphogastra B 0.92 and 0.67 (few edges),
**Cyphogastra A 0.59 and 0.68, so nothing shown there**. The border of the clamped px draws edges too on
the beetle (0.73 against 0.47). I found no strong grid. The lane's arm with a smooth wrong depth, which
removes the edges, is better proof.

## Claim 4, the beetle's smooth patches are a second fault: HOLDS

At F1, F2 and F3 0.12, 0.00 and 0.00 of the px stand at the least value, and the fold has 5.2, 6.8 and
4.0 times the light of the skin's own plane. I would call it the same fault with the other sign: too much
light here, too little there. Only too little meets the clamp.

## Claim 5, the candidate is not fit to build: HOLDS, for another reason

**The replay** (`scripts/replay.py`). At all named places it is right: at most 1 px in 1,000 is off by
over 5 % of the light. The tails:

| Window | 99 %, worst, DN | px off by over 5 %, over 20 % of the light |
| --- | --- | --- |
| Cyphogastra A, B | 3.6, 14 and 4.2, 22 | 5.7, 1.6 % and 0.0, 0.0 % |
| Beetle, pits | 3.5, 54 | 2.2, 0.1 % |
| **Beetle, patches** | **326, 1142** | **18.6, 14.2 %** |

The patches were replayed on a cut of the dump, so the coarse scales lack their surround. On the full
dump the 99 % point was 3.2 DN. The lane gives the median only. That window has 263 of its 390 "better"
cells. I counted again on the 2,916 cells where the replay stands (`scripts/pooled.py`), against the
engine's fold:

| | alike, better / worse | kept, better / worse by 0.1 | missing grain given back in lost cells |
| --- | --- | --- | --- |
| Held | 533 / 4 | 256 / **32** | Cyphogastra 0.59, 0.66; beetle **0.14, 0.16** |
| Haze rule | 603 / 4 | 701 / 8 | 0.49, 0.69; 0.74, 0.53 |
| Haze rule, held | 761 / 4 | 759 / 19 | 0.81, 0.82; 0.75, 0.57 |

"Worse at none" is true of alike. By kept 32 cells lose over 0.1. I did not split these by depth. **The
better reason not to build it:** with a perfect depth in every cell, the least of the nine planes round
the pair keeps 0.80 on the Cyphogastra, but 0.40 on the beetle, and 0.19 in DN. The beetle's grain is
gone after four planes.

**The made pit** (`scripts/pits.py`, `scripts/rings2.py`). Real numbers, half-size px and planes:

| | planes from floor to rim, 10, 50, 90 % | rim's light, 50, 90 % | grain | coarse depth |
| --- | --- | --- | --- | --- |
| Lane's plant | -20 | 100 | 15 % | the rim's |
| Cyphogastra P1; P2; P3 | -2, 2, 5; -1, 3, 21; -2, 1, 5 | 27, 103; 30, 132; 24, 142 | 19 to 29 % | right |
| Beetle P1; P2; R3 | -52, -28, 4; -16, -1, 5; -13, 0, 11 | 24, 108; 14, 68; 15, 60 | 20, 37, 39 % | right |

Light and grain of the plant are near the real ones. **Its gap in depth is not:** the Cyphogastra's rims
lie at the floor's own depth. Run again, kept at 12 to 20 px, today and held: the lane's own 0.47 and
0.06 (as reported); Cyphogastra P1 0.59 and **0.92**, bright rim 0.51 and 0.90; beetle P1 0.56 and 0.08,
bright 0.44 and 0.01. But the real beetle P1 rises from 0.38 to 0.54 (the lane's figures), and its coarse
depth is right (82.9 for 83). So even the beetle's plant is too hard. The lane says itself that the
failure is seldom. On the real planes the candidate made 10 blocks of 16 px newly flat, against about
1,740 cured (`scripts/flat.py`).

## Claim 6, the crossed skin has texture and the clamp wrote the discs: HOLDS

**The clamp's count holds.** Every px of 48 px: 0.57 to 0.74 at the six disc spots, 0.01 and 0.04 at the
controls. **The lane's null is the wrong one** (`scripts/skin.py`). It asks a shot against one 24 planes
away. The right question is whether two neighbours agree where the skin is only a blur. At two spots they
do, up to r 0.92, sixty planes from focus. Nor does it rule out a pattern of the sensor: neighbours move
there by only 0.1 to 0.3 px.

**The test that separates them:** the same skin in the harsh pass, another capture under other light, 6
px away on the frame. Greatest r within 3 px at the eight spots that can be read: **0.58 to 0.77**. At
200 other places each: median 0.17 to 0.28, greatest 0.39 to 0.62, always under the spot's own. Blurred
planes of the crossed pass at the same spots: 0.06 to 0.43. So it is skin.

## Claim 7, the hook changes nothing: HOLDS, now on three stacks

VERIFIED by SHA-256, no new render. Masters made with the hook set equal masters of builds without the
hook on the black jewel beetle, the harsh pass and the crossed pass. Hook unset: the harsh pass only.
READ: unset, the code tests an empty option at a few points of a frame, and lays out, copies and reads
nothing. Fourteen device tests passed, by its log. Not run: the CPU fold, the hook set with the haze rule
compared by bytes.

**One thing or two?** One, `tb3-window`'s. It copies the same planes at the same line, by the same
kernel. It is asked for on the command line, counts its room and has tests. It folds the window again
with the engine, which would replace the Python replay; claim 5 shows why that matters. From here it
should take `dump_level` and `took`, the plane chosen at each scale. The rest should not go to main.

## Claim 8 and "the haze rule alone gives most of this gain": HOLDS WITH A CHANGE

**True of the grid, false of the pit floors.** The lane's record says "outside the pits"; the short form
in the brief lost those words. Lost cells: table above. Flat blocks of 16 px, share still flat: haze
0.49, 0.10, 0.31, 0.41 (Cyphogastra A, B, beetle's pits, patches), held 0.40, 0.00, 0.34, 0.33, both
0.40, 0.00, 0.18, 0.19. Placebos: a plane blurred by 1 px has no flat block, noise has nearly all.

By eye: in [pits-x4.png](qf-pitfloor/crops/pits-x4.png) the haze rule gives the plain skin back except by
the rim (row 3). **The floors of the Cyphogastra's P1 and of the beetle's P1 and R3 stay flat** (rows 1,
4, 5). Held, they gain soft shape and no fine grain. The haze column is the engine's own on the
Cyphogastra, the replay's on the beetle.

**Withdrawn: "the rule lifts the beetle's ground from 27 to 41 and from 29 to 45 DN".** I read these
figures in the lane's tables and passed them on without a mask of my own. They are dark skin and not
ground: see the last section.

1. What I would do. The same first step: the haze rule, in the form `relative-contrast` (last section).
   Nobody should be told that it mends pit floors.
2. Then the choice at scales 0 and 1, which the lane itself calls the better cure, before a depth for the
   clamp. In lost cells the rule with F5 gives back 0.83 to 0.98 of the grain and the rule held 0.57 to
   0.82. With scales 0 and 1 from the coarse depth the lane keeps 0.64 to 0.92 at the Cyphogastra's
   places. F5 loses three real things, so the work is a form that spares them.
3. Not a softer clamp. I tried to let it lift the light and leave the grain (`scripts/light.py`). Kept
   rises to 0.89 to 1.00, but black holes open in the pits
   ([light-x4.png](qf-pitfloor/crops/light-x4.png), fourth column). Refused.

## What the lane did well, and what it should not have said

Well: an oracle withdrawn as circular, suspects written before tests, placebos beside most arms, its own
candidate's failure shown, and the engine's files kept, so that all of this could be read again. Not: one
cause for all places; "within 0.03 DN (median)" without its 99 % point; neighbours' r as proof of texture.

## Limits

Two animals, three passes, green crops only, no render. The clamp test and the beetle's haze figures rest
on the replay. The count of 276 in 553 depends on its two limits; the medians do not.

## Commands and crops

`python -B scripts/<name>.py`. First `least.py <window> <name:x,y> ...` and `judge.py <window>`, for
`cy/w0`, `cy/w1`, `be/w0`, `beF` (and `least.py` for `cyR/w0`, `cx/w0` to `w2`). `rings2.py` ran under
the lock. The output is in `tables/`, under the script's name. Crops: green, (v / s) ^ (1 / 2.2), s = 5
times the median of the plane's middle 40 px, one s a row, origins in `tables/sheet.txt` and `light.txt`.
`pits-native.png` (200 px) and `pits-x4.png` (72 px, repeated): today, held, haze rule, both, captured
plane; rows Cyphogastra P1, R1, R2, beetle P1, R3.

## Added the same day: does the haze rule lift the ground?

Three whole renders by the lane: off, `relative`, `relative-contrast`. Scripts `ground1.py` to
`ground5.py`, run in that order, light. One subject.

**(a) The ground does not rise, the last 30 px included.** No light level can draw this outline: the
front of the thorax is darker than the ground. At 10 to 60 DN my own outlines leaked, and 8 to 58 % of
their "ground" was animal. So my outline reads fine grain and no light. It is made from today's render,
so that a halo of the rule cannot move it, and it is smoothed, so it lies some 10 to 20 px outside the
animal. Rings count from it, minus is inside:

| Ring, px | mean today, DN | change of the mean: `relative`, `-contrast` | up, down by over 1 DN, % of px (`relative`) | exactly black in the finished picture, %: off, `relative`, `-contrast` |
| --- | --- | --- | --- | --- |
| -20 to -10 | 10.86 | -0.02, -0.03 | 2.7, 4.1 | 14.36, 14.33, 14.31 |
| -10 to 0 | 7.54 | -0.05, -0.06 | 0.9, 1.9 | 59.31, 59.64, 59.60 |
| 0 to 10 | 6.22 | -0.03, -0.03 | 0.3, 1.2 | 81.48, 81.58, 81.56 |
| 10 to 30 | 5.06, 4.55 | -0.02, -0.02 | 0.1, 0.3 | 88.8 and 93.2, no change over 0.2 |
| 30 to 60 | 4.06 | -0.01, -0.01 | 0.0, 0.1 | 96.49, 96.53, 96.50 |
| 60 to 150 | 3.56 | -0.01, -0.01 | 0.0, 0.1 | 99.02, 99.04, 99.04 |

- Beyond 150 px nothing moves. The test can fail: 0.5 DN added on purpose reads as 0.5 in every ring.
- Of 18,589 squares of 32 px, 4 rise by over 1 DN under `relative` and 6 under `relative-contrast`; 11
  and 9 fall by as much. The risen ones sit at crumbs and knobs of the outline
  ([ground-most.png](qf-pitfloor/crops/ground-most.png), white at 20 DN).
- The lane's 0.1 to 0.2 points less black at 30 to 60 px is not ground. Its outline leaves some dark edge
  of the animal outside: 4.7 % of its ground lies inside mine.
- How my mask can be fooled: bare smooth skin at the edge would count as ground, and would then show a
  rise, not hide one. A halo with grain in today's render would count as animal; the minus rings are
  there for that, and show none down to -20. Further in it is the animal.

**(b) The old mask was the animal.** By my outline 98.3 and 94.3 % of its px lie inside, 97.8 and 92.1 %
deeper than 20 px (lane: 98 and 93). Its px outside do not rise: 99 % point 5.1, 5.1, 5.1 and 17.0, 16.9,
17.0 DN.

**(c) What the old figure means: on the skin it is both, and under `relative` mostly haze.** One tells
them apart by the light of the captured plane that is sharp there: a rise that stops at it is detail
coming back, a rise past it is foreign light. My line is strict: over the brightest of the 17 planes
round the sharp one by 20 % and 3 DN.

| Beetle's patches; pits | today | `relative` | `relative-contrast` |
| --- | --- | --- | --- |
| Old mask: px up by over 15 DN | | 4.9; 2.9 % | 1.5; 1.6 % |
| Of these, foreign light | | **79; 65 %** | 39; 40 % |
| All skin of the window: px with foreign light | 8.2; 2.7 % | **9.3; 2.9 %** | **6.7; 2.1 %** |

The old mask takes px that are dark today, so it can show little but rises. The last row has no such
bias. The crops agree ([ground-skin.png](qf-pitfloor/crops/ground-skin.png): off, `relative`,
`relative-contrast`, the plane; white at 80 DN; origins in `tables/ground5.txt`). Scratches come back
under both. `relative` also lays bright smooth patches on dark skin that no near plane has, and
`relative-contrast` lays fewer. So the lane's "scratches and grain coming back" is half the truth. For a
default the ground is no objection on this subject; the skin is one against `relative`, not against
`relative-contrast`.

## Review of the form of three parts (the lane's section 14, a proposal)

**Verdict: no engine prototype of the whole form. Part 1 alone earns a small one, behind a switch. The
flat discs in the pits want another idea: none of the three parts moves them.**

Parts: 1 = haze rule from scale 1; 2 = the planes' light range held at every scale, under the rule's
ramp; 3 = weight against foreign light, constant c. "Replay" = the lane's own code on the planes. Labels:
MEASURED unless said. New here: two windows that the engine itself can fold, the black jewel beetle (131
planes) and the green scarab (182), which the form had never seen. Both are cut windows, not whole renders.

**(a) Can the engine do it with today's switches? No.** VERIFIED in the source and by running it.

- Part 1: the finest scale of the rule is a constant in the source (2). Part 3 has no switch.
- Part 2: `STREHL_HULL=per-level` is not it. It runs on the processor only, turns the site lift off, has a
  margin of 2 sigma where the replay has none, and has no ramp. With the haze rule the engine refuses it
  (exit 101). So "this is the engine's per-level" is too strong.

**How far the replay can be trusted.** On these two windows it is much better than the 19 % says:

| Replay against the engine, 160 px in | beetle | scarab |
| --- | --- | --- |
| Today: px off by over 5 % of the light | 0.00 % | 0.00 % |
| Haze rule: the same; 99 % point; most | 1.5 %; 24 DN; 923 DN | 2.3 %; 86 DN; 2,066 DN |
| For scale, the form against the haze rule | 19.5 % | 17.6 % |
| Lost cells held, haze rule: engine, replay | 86, 84 of 204 | 58, 59 of 466 |
| Foreign light, haze rule: engine, replay | 1.36, 1.36 % | 0.70, 0.66 % |

- So its error cannot make the gain in held cells, nor the light change of calm cells. It can make or
  hide any claim about one place (the violet fringe, one disc, one streak): its worst px are 900 to 2,000
  DN off. The lane's largest window, where the 19 % arose, was not folded again here.
- Part 3 depends on where the window is cut. The same 1,056 x 1,074 px of the beetle from two cuts, over
  200 px from any edge: parts 1 and 2 agree within 8 DN everywhere. The form differs by up to 1,992 DN
  (c 0.03) and 4,977 DN (c 0.1), and by over 20 % at 2,896 px in 62 groups, the largest beside P1's glint.
  Why is not known. No engine fold of parts 2 and 3 exists to say which cut is right.

**(b) The ground: no objection.** By my grain outline, beetle's window, 24,604 px of ground:

| Mean, DN; px up by over 1 DN | 0 to 20 px out | 20 to 60 | 60 to 150 |
| --- | --- | --- | --- |
| Engine today | 6.80 | 4.24 | 3.34 |
| Engine haze rule | 6.91; 5.5 % | 4.26; 0.0 % | 3.34; 0.0 % |
| **Engine `per-level`** | 7.57; 30 % | 5.57; 65 % | **5.06; 88 %** |
| Replay, range held without a ramp | 8.49; 75 % | 6.18; 86 % | 5.59; 97 % |
| Replay, form c 0.03 | 6.83; 10 % | 4.31; 1.9 % | **3.43; 1.6 %** |

The refusal of `per-level` was right, and the ramp cures it. On smooth dark parts of six other windows the
form adds 0.00 to 0.16 DN to the haze rule (outline by the planes, `next-hold-ground.txt`). Weak points: the
piece of true ground is small, it lies at a cut edge, and the form's row is replay.

**(c) Held out: the count holds, the foreign light does not.** Cells and pairs are mine, by the planes
alone. The first five rows had no part in the form:

| Window | lost | today | haze rule | part 1 | parts 1, 2 | form .03 | form .1 | foreign px, %: haze, 1, .03 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Green scarab | 466 | 45 | 59 | 121 | 128 | 145 | 158 | 0.66, 0.56, **0.83** |
| Dragonfly, cost window | 744 | 7 | 273 | 312 | 373 | 403 | 416 | 0.70, 0.76, 0.67 |
| Dragonfly, small window | 104 | 0 | 18 | 24 | 23 | 25 | 27 | 0.47, 0.49, 0.37 |
| Weevil | 34 | 1 | 18 | 21 | 23 | 23 | 23 | 0.03, 0.03, 0.03 |
| Weevil, close | 8 | 0 | 0 | 1 | 1 | 1 | 1 | 0.06, 0.15, 0.16 |
| **Sum held out** | 1,356 | 53 | 368 | 479 | 548 | **597** | 625 | |
| Beetle, kept window | 204 | 1 | 84 | 132 | 127 | 146 | 148 | 1.36, 0.59, 0.34 |

- The form holds 27 % of the lost cells before it, 44 % after it. On the windows it was made on the lane has
  22 to 69 %. The fall of foreign light to a third is true on the beetle only: elsewhere it stays, and on
  the scarab and the close-up it rises.
- c matters little between 0.03 and 0.1 (597, 625). It was not fitted too closely; it is just not needed
  much. The contrast floor that the lane refused (F5) holds as many in the four of these windows where it
  was run: 479 against 452.
- Part 2 is the part that costs. Without it the form keeps 125 of its 145 cells on the scarab and 144 of 146
  on the beetle, with less foreign light (0.47 for 0.83 %; 0.29 for 0.34 %).
- My yardstick flatters nobody but is not clean on the scarab: one of eight places drawn by lot has a pair
  of planes out of focus, whose blur rings count as grain. It swells "lost", so the shares there are low.

**(d) The light of calm cells: the move is right.** In the lane's ten calm cells of the beetle's pits, 69
to 100 % of the px that move by over 5 % move towards the sharp plane's light. The mean error falls in all
ten (34 to 28, 28 to 17, 20 to 10, 13 to 5 %). Px outside the range of the 17 near planes fall, 48 to 9 %
at best. On the dragonfly nine of ten cells gain and one does not move. It was the haze rule's light that
was wrong. Bright px are not dimmed either: under
0.8 of the sharp plane at 29 % (haze rule) and 24 % (form) on the beetle, 50 and 47 % on the scarab.

**(e) What a person would see: little.** Fifteen pits of the beetle in the lane's own finished pictures
([next-eye.png](qf-pitfloor/crops/next-eye.png): today, haze rule, parts 1 and 2, form c 0.1; places in
`next-pits.json`).

- Today to haze rule is a plain gain, in about ten of the fifteen. Haze rule to form I see in three (P1, i
  and, as a cleaner dark wall, a), and only when I look for it. By number the form moves 1.9 % of the
  window's px by over 15 steps of 255, the haze rule 5.5 %.
- The flat green discs stay in every arm: P2, the upper half of P1, the right of pit i. The captured plane
  has texture there ([next-plane.png](qf-pitfloor/crops/next-plane.png): engine today, engine haze rule,
  form, plane). That is the fault the owner sees, and the form leaves it.
- Scarab, eight places by lot ([next-scarab.png](qf-pitfloor/crops/next-scarab.png): engine today, engine
  haze rule, part 1, form, plane): I cannot tell the form from the haze rule in seven. In the fifth row the
  form adds torn pale patches that the sharp plane does not have. They come from part 2
  ([next-parts.png](qf-pitfloor/crops/next-parts.png): haze rule, part 1, parts 1 and 2, parts 1 and 3,
  form; last row). So 59 to 145 held cells is a true count and hardly a visible one.

**What would have to be shown first.**

1. Part 1 alone: the rule's finest scale read from a switch, default 2. It brings 48 of the form's 62 extra
   cells on the beetle, 62 of 86 on the scarab, 39 of 130 on the dragonfly's large window, and no constant to
   fit. Then folds of the two kept windows by the engine, and places drawn by lot, judged by eye.
2. Part 3 only if two cuts of one stack give the same px. Part 2 not in this shape.
3. For the discs: an idea that is shown on P2 and on the upper half of P1 before anything is counted.

**Not judged:** whole pictures, the lane's six made discs, its noise of 1.39 in the close-up, cost in time.
On the beetle and scarab the 40 calmest lit cells gain no noise (most 1.18 and 1.52, the same in all arms).

Commands, all in `qf-pitfloor/scripts/`, tables `next-*.txt`: `keep-engine.py` and `keep-replay.py` (under the
lock), then `hold.py <tag>`, `calm.py`, `keep-true.py`, `keep-ground.py`, `keep-bright.py`, `keep-scarab.py`,
`keep-parts.py`, `hold-ground.py`, `eye.py`. Engine: the window tool's own build, exit 0 on every fold used.
