# qf-hunt2: the verifier's page

By a reader who did not hunt. No render, no fold: arrays that exist. Places are upright master px. A
code is one step of 255. Every figure here is MEASURED by scripts in this folder unless a line says
otherwise; raw output: [tables.txt](tables.txt). Nobody has read the scripts yet.

**In short.** The sixteen numbers are thirteen faults. Ten stand, three stand in part (h1-3, h2-3, h4-2)
and none falls whole. The merge's own faults seem to have one root (not refuted by three tests, last
section): beside bright things at other depths, the sizes of detail come from different shots, and their
sum is too light (balls, fog) or too dark (holes, red, violet). Where it is too dark the clamp writes
the darkest shot's value. The clamp hides part of the fault. It is not the cause.

## Step 1, blind

65 places, looked at before the list was read ([blind-answers.csv](blind-answers.csv), `count.py`).

| | Places | Fault, seen at once | Fault, when looked for | The animal's own | Cannot tell |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hunters' places | 45 | 19 | 22 | 3 | 1 |
| Drawn by lot | 20 | 1 | 10 | 8 | 1 |

- "When looked for" says little: half of the places drawn by lot got it too. Only "at once" tells them
  apart (42 % against 5 %). All crops were doubled or tripled, which flatters small faults.
- Seen at once, of the places shown: h1-2 3 of 3, h2-2 3 of 3, h5-1 3 of 3, h5-2 3 of 3, h2-5 2 of 3;
  one of h1-1, h2-4, h3-2, h4-2 and h5-4. None of h1-3, h2-1, h2-3, h3-1, h4-1 and h5-3.

## Which finds are one fault

- **h1-2 and h3-2 are one**: one piece of the finishing hand's code, going wrong in two ways. The cut
  glint at 463,8116 is not part of it. It belongs to h2-5: the same polygon cuts 446,8156.
- **h3-1 and h4-1 are one**, the same places.
- **h2-1 and h5-3 are one**: the same matte. h5-3 only adds a hard grey step at other places.
- **h4-2 is mostly h5-1**: its veil at 1650,3896 is a ball of far light. The stripes on it are extra.

## Faults that the program makes

**h1-1, things turn red: STANDS. The cause holds, and on the beetle further than claimed.** `engine.py
red`: redder than any shot within a depth of field, 657 patches on the dragonfly and 247 on the beetle.
A blurred shot in the merge's place gives 0.6 % and 12 % as many px.

| On the least of all planes | red | green | blue |
| --- | ---: | ---: | ---: |
| Dragonfly, false red px / others as light | 21 / 17 % | 64 / 22 % | 64 / 19 % |
| Beetle, the same | 1 / 24 % | 54 / 33 % | 49 / 29 % |

The hunter found no blue on the beetle's floor; at two of its three places blue lies there in 70 and 86
% of the px. Record: `qf-pitfloor.md` has the false colour of the clamp in pits. New: hairs, points,
glints.

**h2-2, dark things at the scarab's outline turn violet: STANDS. The cause holds, for the odd hair
too.** `engine.py violet`: where the merge has under half of the shot's green, green lies on the floor
in 88 to 100 % of the px and red in 78 to 100 %; blue mostly stays above. At 4990,5857, the hair not
explained, it is 95 % of green (the hunter counted violet px only, not all lost ones). With the haze
rule green is back to 0.86 of the shot or more at three of six places and to 0.68 at 4992,5437; at
5021,5496 and 4990,5857 it stays at 0.35 and 0.42 by this measure, but at the first of them the eye sees
no violet left (last section). `qf-hazerule.md` has the cure in one line.

**h5-1, balls and slabs of blurred light: STANDS at four of five. The cause holds there.** `engine.py
veil`, `places.py`: 15 to 46 codes more than ANY shot within a depth of field. The nearest shot that
holds that light is 22 to 51 planes away (3 to 7 depths of field). By size, 2212,4552 and 3163,5371 take
detail of 8 px and more from planes further and further off; the other two are swamped by the flare in
the box. 2712,3636 is another thing: a soft glow made flat with a hard border, no extra light. By lot, 6
of 400 places have as much. Record: Q15 and Q59 of the hunt log argue this cause for a weevil's eye.
New: here, and measured.

**h5-2, bright facets hollowed: STANDS. The cause holds at four of five.** 55 to 97 codes darker than
any shot within a depth of field. Shots 60 to 130 all show the blue patch at 2843,3018; the merge has
none. In the holes green lies on the floor in 81 to 98 % of the px. At 2766,3722 only 40 %, less than
round it: the clamp does not explain that one. `qf-joinblack.md` says in one line that today loses the
glint at 2833,3014, which is this place. New: that it is a kind of fault, its size and its cause.

**h5-4, fog on black lacquer: STANDS, faint. The cause holds.** 18 and 20 codes where every near shot
has 3. The nearest shot with that light is 44 and 54 planes away. As chosen it is weaker than in the
merge.

**h3-1 and h4-1, the net of 2 px: STANDS.** `net.py`, `netcause.py`, `netrule.py`.
- Width, settled: 0.13 % of the chosen scarab's lit px at 2 codes each way, 0.24 % at 1.5, 0.04 % at 3,
  less what chance gives. So h4-1's 0.04 % is the plain part, and h3-1's 0.52 % is too much. In the
  plain linear master nothing is left over chance.
- Stage, both right: single shots 0.01 and 0.03 % of the window, the fold 0.23 to 0.27 %, after the
  finish without the glint layer 0.52 %, with it 0.42 % (window lightened by 2 stops).
- Cause: h4-1's holds better. Nets lie within 24 px of light that the sharp shot took from its shorter
  exposure, none past 48 px. The exposure rule takes them from 0.52 to 0.07 %. "Planes far apart" falls
  as a cause: with the winners' light jump held fixed, far planes give no more nets than near ones. What
  counts is that neighbours take planes whose light differs. Open: near filled light is also near a
  steep glow.
- My control is not pure: with the lift off the net turns its sign within a few px and my measure calls
  that chance. So I cannot confirm that the lift removes 95 %.

**h4-2, stripes in a veil: STANDS IN PART.** The veil is over the bar (33 codes, seen at once blind);
see h5-1. The stripes alone are below it, as said.

**h1-3, a violet line left of glints: STANDS IN PART, below the bar.** In single shots of the scarab
blue lies 0.18 px left of green at the sharp plane, 0.32 px 12 planes before it and 0.10 px 12 planes
after; up and down 0.00. Red lies right, 0.11 px, and grows the other way. On the beetle under 0.05 px.
So it is there before the program and moves with focus: ARGUED, light through one side of the lens, with
colours that focus apart. At full size I did not see it (0 of 3 named blind).

## Faults of the finishing hand

- **h1-2 and h3-2, wrong pieces: STAND, the cause is proved.** `filled.py`: at all nine places the odd
  px lie in the hand's kept fill. There the picture is like the filled array by 0.88 to 0.96 and like
  the unfilled master by 0.33 or less. `finish.py fill`: at the five places of h3-2 a free search finds
  the shift 41, 23 px that the code names; 100 % of the px of 560,5485 and 1095,4850 came round the edge
  of the box, 79 % at 601,5337. The pieces of h1-2 are too small for that search.
- **h2-1 and h5-3, the torn rim: STAND.** 25 px of width and 23,000 px of dark rim are gone, 5.5 DN
  against 2.2 on the ground, with six times the ground's specks: skin, not only glow. The outline is 3.3
  times as rough as on the right side. The 2 % rule explains where the cut lies (to 4 px). That the line
  would be smooth without it was NOT reproduced: my outline without the rule is as rough.
- **h2-3, fine hairs gone: STANDS IN PART: four of five places, and the cause given is WRONG.** Lines of
  65, 36, 16 and 19 px, 12 to 20 DN on 7 to 9, lie on pure black. At 2402,8178 is a string of beads that
  may be dust. `hairmatte.py` ran the hand's own matte on crops: leaving out the last step, which was
  blamed, brings back nothing. At 3694,6550 the step that keeps only what is joined to the body takes
  the hair (0.00 to 0.76 without it). At 4790,6806 and 3870,6390 both steps do. 3602,6634 comes back by
  neither.
- **h2-4, hard lobes: STANDS.** At all four the chosen picture goes from 15 to 19 codes to 0 within 4
  px. The master, 2 stops up, falls there by 2 to 5 codes and goes on falling. The tone lifts it about
  twice.
- **h2-5, half removed things: STANDS, the cause is proved for four of five.** `cutmask.py`: the lost px
  lie on what the hand marked as ground: 100, 100, 73 and 100 %. The hair at 918,3970 is not marked;
  there the matte takes it.

## What an engine round should know

`engine.py noclamp`, on the green scarab (haze rule): where the merge lies on the darkest shot, the free
sum lies 26 DN of red and 50 of green lower in the middle, and under nought in 46 %. That it is lower at
all is no finding: the clamp's own rule makes it so. Taking the clamp away makes holes, red and violet
worse, on all three subjects (last section). The cure must keep the sizes of one place in shots that
agree.

## By how much a person would mind them

1. h1-2 with h3-2 (chosen). 2. h5-1 (merge). 3. h5-2 (merge). 4. h2-5 (chosen). 5. h2-1 with h5-3
(chosen, long but at the dark rim). 6. h2-2 (merge; not in the chosen picture). 7. h1-1. 8. h2-4. 9.
h3-1 with h4-1. 10. h2-3 (few and faint, but he prizes hairs). 11. h5-4. 12. h4-2's stripes. 13. h1-3.
ARGUED, by one eye.

## Sheets and crops

For the owner: [sheet 1](sheet-1-finished-picture.jpg), [sheet 2](sheet-2-merged-dragonfly.jpg). Crop
rows, one for each find: `h1-1-red`, `h1-2-scraps`, `h1-2-bite`, `h2-1-torn`, `h2-2-violet`,
`h2-3-hair`, `h2-4-lobe`, `h2-5-half`, `h3-1-net`, `h4-2-stripes`, `h5-1-ball`, `h5-2-hollow`,
`h5-3-fringe`, `h5-4-fog`.

## Limits

- The kept windows do not cover the finishing faults, so those rows have no sharp shot.
- The first form of the net measure let edges in glints through; the share of one phase was added after
  that run and before the figures above. The box gap of 4 px was added after its noise control.
- "Within a depth of field" uses 4, 9 and 7 planes (hunter 5's widths), and cells of 16 px.
- The net's width was measured on the scarab only; the other pictures were stopped for time.

## The faults under the engine's other switches

Another lane's folds of the same windows, 256 px smaller on each side, which `armfit.py` proves (its
`today` is the kept merge, middle difference 0.00 DN). The rules, and what would refute the root, were
committed before the run (`arms.py`). *Pits* is `STREHL_PYRAMID_PITS=two-reads` with the haze rule.
Measured on the merge, the net on the finished picture. D dragonfly, B beetle, S scarab.

| % of today's px left / px in new places | haze | haze from 1 | pits | one exposure | per level |
| --- | --- | --- | --- | --- | --- |
| h1-1 red, D | 43 / 425 | 40 / 750 | **35** / 687 | 95 / 317 | 49 / 300 |
| h1-1 red, B | 48 / 95 | 41 / 102 | **7** / 6 | 82 / 117 | 69 / 9 |
| h5-1 extra light, D | 35 / 420 | 36 / 600 | **22** / 672 | 77 / 2,684 | 113 / 332 |
| h5-4 extra light, B | **11** / 28 | 12 / 52 | 13 / 0 | 105 / 0 | 101 / 0 |
| h5-2 holes, D | 38 / 24 | 38 / 124 | **27** / 152 | 47 / 212 | 84 / 0 |
| h5-2 holes, B | 13 / 0 | 13 / 0 | **10** / 0 | 12 / 0 | 90 / 0 |
| h3-1 net, S, % of lit px (today 0.43) | 0.23 | 0.19 | 0.03 | **-0.01** | 1.87 |

| Named places, in the order of the list | today | haze | haze from 1 | pits | one exposure |
| --- | --- | --- | --- | --- | --- |
| h1-1 D, red px | 344 64 146 124 | 236 70 351 8 | 235 110 158 10 | 161 0 31 5 | 326 68 161 126 |
| h1-1 B, red px | 298 339 368 | 177 243 229 | 156 221 128 | 28 24 0 | 182 326 357 |
| h2-2 S, px under half | 193 263 435 434 | 8 198 27 90 | 9 195 6 89 | 8 192 5 82 | 190 262 435 414 |
| h5-1 D, codes extra | 46 46 15 31 | 0 29 11 23 | 1 21 15 25 | 4 9 7 11 | 0 41 9 20 |
| h5-4 B, codes extra | 20 18 | 12 9 | 12 8 | 12 9 | 20 18 |
| h5-2 D, missing | 97 68 55 85 62 | 83 35 53 48 43 | 86 36 53 50 45 | 88 34 52 50 31 | 90 57 52 64 33 |

- **Pits is best or level on all but the net, where it is close.** No clamp: 5 times the red, 11 (D) and
  32 (B) times the holes, the balls as today. `lift` is not the fold without the site lift, as said, but
  that lane's numpy try: 9 times the extra light. Per level lays a net on D too (0.25 %).
- **One root: not refuted, not proved.** (1) The free sum is under every plane in a colour in 70 % (D)
  and 65 % (B) of the red px and 77 and 51 % of the holes; of others as light 19 to 33 %; of the balls 2
  to 3 %. (2) At 16 to 64 px the winner is over two depths of field off in 56 % of the red, 65 % of the
  holes and 65 % of the balls on D (others 10 to 14 %); on B in 17, 48 and 35 % (8 to 26 %). (3) The
  haze rule takes away both signs, 52 to 89 %. Weakest: B's red, where five in six px have near winners.
  One exposure alone takes 88 % of B's holes: there the exposure counts too.
- **Where the eye disagrees.** Pits "cures" 2212,4552; 3163,5371 and both fogs by the 12 codes, but a
  small pale leaf, a dim ball and half the fog are still seen. The facets of h5-2 look whole, though
  2828,3200 still reads 88. At 5021,5496 the violet is gone. New with haze and pits: a dull red stain at
  2797,3015; veins that come back red at 2874,3578 (pits). A black notch at 2836,3009 is in the finished
  pits picture and not in its merge.
- One exposure paints new cyan slabs on D (2819,3105; 2715,3508) and leaves the violet. Haze moves the
  net: 4486,5342 goes from 132 to 405 px.
- The violet rule over a whole window failed its check (a wrong plane reads more than today): not used.
  4990,5857; 5007,5785 and 1650,3896 lie outside. Crops: `arms-h1-1`, `-h2-2`, `-h5-1`, `-h5-2`,
  `-h5-4`, `-net`.
