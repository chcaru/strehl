# An agent develops one stack: Cyphogastra javanica, the whole animal

One finished stack, 181 planes with short exposures for the highlights, developed by programs written for
this picture. Nothing here is built into Strehl. No generative model was used. No choice is recorded here.

## The pictures

All four share one frame, 6444 x 8412 at full size: the whole animal, head up, margins of 447 px
(right) to 477 px.

| File (2,400 px here) | Aim | Honesty |
| --- | --- | --- |
| `bar-2400.jpg` | Strehl's own Develop: what has to be beaten | mixed, toned |
| `a-captured-2400.jpg` | the same depth as the bar, by one rule everywhere: relief in the mirrors, exact black round it. Nothing cleaned | mixed, toned |
| `b-lacquer-2400.jpg` | the look "B-deep" of the black jewel beetle on this animal: near-black skin, pure colour, dust off | mixed, toned, 1.21 % drawn |
| `c-two-halves-2400.jpg` | the two wing cases brought to equal light, so that the bands can be read on both; dust off | mixed, toned, 1.21 % drawn |

Every picture starts as *mixed*, because the master was restored for the lens's blur. Every pixel keeps its
place: the master was turned by a quarter, never resampled at full size. The master ends 239 px to the right
of the animal, so the last 208 columns are black that was added, in the bar too. No light was computed from
a lamp. The 16-bit TIFFs and full JPEGs are in the lane's work folder, `out/`.

## The master, and what it depends on

- **It depends on three switches that are off by default and not cleared for use:
  `STREHL_GLINT_LAYER_RING=layer STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast STREHL_SITE_HITS=reject`.
  The pictures are for looking, not for the library.** The bar is made from the same master and gains too.
- Chosen by eye at full size among three of the same stack on one map (`crops/three-masters-skin.jpg`, five
  stops up). Beside the seam (3168, 6575) and before the shield's flash (3000, 2000) the other two have flat
  patches with edges; this one has grain, scratches and a fibre there. In the mirrors the three are alike.
- At one pit the other two have a false violet crescent, and this one has none
  (`crops/three-masters-pit-x3960-y3960.jpg`). No new fault was seen in it. The check it still lacks was not
  made here.

Places in this section and in `code/hand.py` are x, y of the whole upright master. Places on the sheets of
bar and versions are x, y of the frame: master minus (100, 604).

## The bar

Exposure +3, Highlights -80, Whites -40, Shadows +20, contrast 20, vibrance 20, ground key seeded
(`bar-recipe.json`, `code/bars.py`, the packaged command line of candidate 26). Four other
recipes were rendered. MEASURED on the animal: median lightness L*, and pixels with one channel at its end:

| Recipe | median L* | one channel at its end |
| --- | --- | --- |
| untouched | 2.1 | 0.6 % |
| plain (+3, highlights and whites at -100) | 16.3 | 0.3 % |
| **the bar** | 17.5 | 2.2 % |
| the bar with the lights held harder | 17.4 | 0.9 % |
| **the bar, darker** (`develop-darker-2400.jpg`) | 10.0 | 1.5 % |

**The darker recipe matters.** It is Develop alone, and as a whole picture it already has most of the depth of B
(B: 8.8). It was compared late, after B was finished, and is therefore handed over beside the set, in the same
frame. Untouched and plain were not compared by eye with the versions.

The 2,400 px files of all four, the bar's too, have the same light output sharpening (0.4, sigma 0.6 px).
The full-size files have none.

## What was done, in order

1. `mask.py`, `matte.py`: the outline. Structure finds the animal; along rims and on legs each pixel counts by
   its own red, green or blue over the ground's. The glow that bright parts throw on the ground is taken off.
2. `clean.py` (B and C): 53 typed places (fibres, crumbs, deposits) covered, one hair cut off the rim.
   The covering piece is chosen near by for its light and its hue.
3. `grade.py`: light is split into the level of each part, its shapes and its small grains, with edges kept.
   One curve lays the levels, one goes from light to lightness.
4. New here, **pure colour first**: every hue is purest on a screen at one lightness (blue low, rose in the
   middle, yellow high). Above it the level of a part rises more slowly, and its relief goes along. So the
   mirrors stay rose and gold instead of fading to white.
5. C only: a wide map of light (`masks/c-light-between-halves.jpg`), computed from the difference between the
   two halves of the animal across its middle line. It moves 98 % of the body by 1.2 stops at most.
6. `hand_over.py`: the frame, the JPEGs.

`python make.py MASTER.tiff` does all of it, with a working set of 2.9 GB at most (MEASURED).
It was run once from the master to the end; the eyes were changed after that and the last two steps run
again. A repeated grade gave equal samples.

## The look B-deep on this animal

| | |
| --- | --- |
| **Carried over unchanged** | the curve from light to lightness; colour 1.75 and .75 in the dark; shapes 1.25; the light along the rim; the haze share; the split that keeps edges |
| **Changed** | the curve of levels, darker in the skin and lower in the mirrors; grains at full strength, not half; dark grains .8 for .45; relief 1.5 for 1.3; colour taken from fewer neighbours, because the glitter is coloured grain by grain |
| **Added** | pure colour first; eyes and limbs kept out of the colour gain; half a stop on the eyes |
| **Did not fit** | the fade to white: it made pale plaster of the rose mirrors. It is still in the rule, but pure colour first keeps most mirrors below it. The sinking lower end: this animal is whole. The mending of green patches: this master needs none. The outline by smooth curves |

The unchanged look can be run again: `python grade.py lacquer OUT.tiff`. Its skin came out at the bar's
lightness, with paler mirrors.

## The hands

- **All versions:** curves and gains chosen by eye; two shapes for the undersides of the hind femora; an oval on
  each eye, and all limbs, where colour is raised less; the thresholds of the outline; the frame.
- **B:** 53 filled places and one cut; half a stop of light on each eye.
- **C:** the same places; the middle line, two points; how far the halves are laid together.
- A has no filled place, no dodge and no burn.
- **Filled** (`masks/b-and-c-drawn.png`): 1.21 % of the animal. The largest is a grey deposit on the left
  wing case at (2343, 6146) with the films above it. It is *drawn*: skin from near by, not what lay under it.

## Numbers

MEASURED by `code/measure.py` on the finished files, opened again (`numbers.json`).

| | bar | A | B | C |
| --- | --- | --- | --- | --- |
| Ground exactly 0, more than 20 px from the outline | 99.44 % | 100 % | 100 % | 100 % |
| Largest value left there, of 255 | 59.6 | 0 | 0 | 0 |
| Median lightness of the animal, L* | 17.5 | 16.3 | 8.8 | 21.4 |
| Animal under L* 1 | 0.6 % | 2.2 % | 9.2 % | 1.7 % |
| All three channels burnt | 0 % | 0 % | 0 % | 0 % |
| Hottest 1.1 % of the animal: one channel at its end | 97.7 % | 22.3 % | 22.7 % | 27.4 % |
| The same place: fine relief, L* | 5.1 | 6.4 | 6.7 | 7.0 |
| All mirrors: L* from 5 % to 95 % | 40.2 | 40.7 | 44.3 | 46.5 |
| All mirrors: median chroma | 53.3 | 52.9 | 58.2 | 57.4 |
| Skin shown at L* 15 to 35: median chroma | 14.3 | 15.7 | 21.1 | 16.8 |
| Left wing case, right wing case: mean L* | 35.8, 21.9 | 33.2, 21.5 | 28.0, 15.5 | 32.2, 33.3 |

How each can be fooled:

- *Ground*: measured outside this program's own outline, so the versions pass by construction. It cannot say
  what the outline wrongly cut.
- *Median lightness*: any veil raises it. *Under L* 1*: lost skin and honest black count alike.
- *One channel at its end*: a pure colour at its purest also touches the end; dull colour scores best.
- *Fine relief*: noise and hard edges raise it. The gains of the versions enlarge what is there.
- *Chroma*: too much colour scores highest.

## Against the bar

ARGUED, one agent's eye on the files (`crops/five-places.jpg`, `more-places.jpg`, `four-times.jpg`):

- **A beats it at full size and hardly at all when small.** The left mirror has pits and ridges where the bar
  has a flat pink field, and the ground is black to the hairs. As a small picture the two are near twins.
- **B beats it** for depth: blacker skin, stronger colour, no dust. It is also the darkest. Against the *darker*
  recipe of Develop the lead is small: a whole picture of each looks alike in depth. What B still has over it is
  relief and purer rose in the left mirror, exact black ground and no dust (`crops/develop-recipes-against-b.jpg`,
  places of the whole master there).
- **C beats it** for reading the animal: the right wing case shows the bands that the bar leaves in shadow.
  It has less depth than B and is the furthest from the light as it fell.

## What is wrong in them

- All: the mirrors look slightly hammered at full size. The relief is captured, but raised above the bar's.
- All: at four times size the brightest single facets are flat pale spots, where the bar has some texture.
- All: eyes and foot pads are a little yellower than in the bar.
- All: the tip of the right middle claw is out of focus in the stack and shows as broken dots.
- All: straight block edges in the floors of deep pits, and small green and yellow points there. Both are in the
  master. Whether the points are real is not known.
- A: all the dust is there: the deposit and the long fibre on the left wing case, the flakes on the shield.
- B: the underside of the right hind femur, with its hairs, is lost in black; the bar shows it faintly.
  The outer right wing case is very dark. 9 % of the animal is black.
- C: the right wing case is lifted by up to about 1.2 stops, so it is flatter than the left, and its scratches
  and grain show more. The violet streak on the left case has no partner on the right.
- B and C: a stump of the hair in the seam stays at (3215, 7300). A faint lighter cloud stays where the deposit was.
  The grey film at the front of the shield (3304, 1978), the scratches and the fine grains were left.

## Friction

19 entries in `friction.md`: seeing 4, dust 4, animal 3, colour 3, look 3, master 1, shell 1. They were written
down at the end from the session's record, not while working, so small troubles are missing.

The three worst, and what would have removed them:

1. **Dust, typed place by place.** A tool that takes a point and a size, fills by light and hue, and shows the
   result at full size at once.
2. **Metal colour against lightness.** Develop has no control that keeps a hue pure as it gets brighter. The rule
   "pure colour first" did it here in a few lines, and is worth trying on other metallic animals.
3. **One scale for places.** Every typed point went through two or three scales by hand, and several were wrong the first time.

## Addendum: C finished

`c-finished-2400.jpg`, same master, same frame. Mixed, toned, 1.27 % drawn. **What it is: captured light with a
computed light map over it (`c-finished-light-map.png`), not a lamp and not a second capture.** The map takes the
left band down by up to 1.3 stops and lifts the right one by as much; 64 % of the body moves by less than a
quarter stop. Crops: `crops/finished-five-places.jpg` (bar, C, C finished), `crops/finished-before-after.jpg`.
To make it: `clean.py 2`, `grade.py finished OUT.tiff`, `hand_over.py`. The changed programs still give C, sample for sample.

| Fault of C | Cause | Now |
| --- | --- | --- |
| Right wing flat | The map moves broad light only and leaves relief alone in stops. But the skin beside the band was lifted to grey with it, and where the lift is large the tone and pure colour rules took relief back: 5.7 to 4.6 L* at (3830, 5400) | Skin that is dark by itself gets 45 % of the lift, shadows of shapes are deepened, colour raised by up to a quarter there |
| Right wing scratches | Real scratches, made visible by the lift | Finest grain held back by up to a third. The scratches are still there |
| Hair stump, faint cloud | Holes drawn too small | Filled; one crumb beside the cloud too |
| Mirrors hammered | Relief raised 1.5 times | 1.15 times, pits 1.05 |
| Facets flat and pale | Single facets up to 1.8 stops over their part | Held lower: rose, not pale. Still flat at four times |
| Eyes yellow | **Not a fault of the versions:** the master has hue 68 and 79 degrees at two places, C 68 and 80, the bar 61 and 75. The bar turns them redder | Hue kept, 0.4 stops darker |

MEASURED (`code/relief.py`, `code/measure.py`, `numbers-finished.json`):

| | bar | C | C finished |
| --- | --- | --- | --- |
| Lit skin, left and right wing: L* | 42.3, 25.5 | 38.7, 38.6 | 38.0, 36.3 |
| The same: size of shapes, L* | 4.6, 4.0 | 5.7, 4.7 | 4.8, 4.3 |
| The same: chroma | 27.0, 17.6 | 31.9, 29.8 | 32.3, 31.4 |
| Mirrors: L* from 5 % to 95 % | 40.2 | 46.5 | 36.6 |
| Mirrors: one channel at its end | 30.8 % | 20.3 % | 7.5 % |

**The right wing did not gain relief.** The left lost more, so the two match better; what the eye reads as less flat
is darker skin beside the band and purer colour. The light that fell on the right held less relief, and no map adds it.

Still wrong: the right band is softer than the left; its violet streak has no partner; the scratches, the grey film on
the shield and the block edges in the pits stay; the mirrors have less spread than the bar's, the price of calm.

**Closed, 2026-12-24: the owner chose "c finished"**, from the set of the bar, C and C finished in one frame. The final
files are `c-finished.jpg` (full size, SHA-256 `dcf1faae28317aec...`) and `c-finished.tiff` (16 bit, `4a169b3ae9b2229a...`)
in the lane's work folder, `G:\strehl-work\agent-develop-cyphogastra\out\`. The master still carries three switches that are
not cleared: the picture is for looking, not for the library. A crossed-light capture is still to be set beside it.

## Addendum: the crossed-light capture beside it

The same animal and lens places at 5 s under fully crossed light, no highlight groups. Master `ring-floor-hits`; its
switches are not cleared, so these are for looking. All at 2,400 px in the one frame: `crossed-beside-c-finished-2400.jpg`
(C finished, then Develop at +1.3), `crossed-bar`, `crossed` (mine), `crossed-mix`. Full size: `crops/crossed-five-places.jpg`.

| | C finished (harsh light, evened by computing) | Crossed light, Develop only |
| --- | --- | --- |
| Mirrors | Bright, grained, sparkling | Calm and matt; the relief reads as form, the sparkle is gone |
| Bands | Full rainbow, red to green; grey strip on the left wing | Rose, violet and blue at the left, bronze and rust at the right. The strip is blue |
| Lightest fifth: chroma | 55.5 | 27.4 (mine 34.8, mix 56.0) |
| Pits | Green and gold round dark floors | Olive and rust, floors easier to see, rims pale |
| Dark skin | Greyed by a film of glare | Deep pure blue and near black: the clear gain |
| Dust | Some | Much more: thousands of crumbs and fibres |
| Ground | Black | Grey glow at the right, halos at the claws; 93.6 % exactly black |
| Wings against each other | Evened by a map | Even in light, but **not** in colour: violet left, rust right |

**What ran again and what needed a hand** (`MASTER=crossed`). Mask, matte, light map, tone and colour ran as they were, and
the first unchanged run was usable. By hand: the matte's ground levels, held inside the harsh outline (this removes the
glow); a new tone curve; 0.55 stops off the eyes; 38 more fills (1.78 % of the animal filled in all, C's own included).
New is a rule for crumbs, `specks.py`: thin light things about a stop above a 21 px median, on dark skin of shield and wing
cases only. It changes 18 % of that skin by more than half. My first setting changed 54 % and gave watercolour; the second
ate hairs on a thigh. Some real pale grain goes with the dust. The ground key is not used, so no flecks: exactly black in
the middle of the wing cases 0.00 %, Develop 0.41 %.

**Registration** (MEASURED, `register.py`, 143 blocks of 512 px): shift (-5.8, +0.8) px at the middle with a slight stretch
and turn. For my version whole pixels, (+6, -1), no resampling; that leaves 0.8 px at the median, 1.9 at most. For the mix
the rest is taken out by one cubic resampling; what the fit leaves is 0.08 and 0.16 px rms.

**The mix** (`mix.py`, map in `masks/`). Harsh light keeps the lit bands, the shield, head and legs. Crossed light takes the
dark skin and places where the harsh picture is greyed: 45 % of shield and wing cases. The grey strip becomes blue and
violet, the middle a deep blue with less film and fewer scratches. No seam found at twice full size round (2640, 5910)
upright. Both lights were captured, but no single lamp gave this picture: it must be named a mix.

**Which is better:** harsh light for this animal, since its bands are its beauty and crossed light mutes them; crossed light
alone is the calmer record; the mix beats both. ARGUED, by one pair of eyes.

**Fault of both crossed masters** (`crops/crossed-dark-discs.png`): dark discs without texture, 90 to 120 px across, round
bright crumbs. The harsh master has none there. Three are filled; smaller ones and smooth patches in the blue may remain.

## Addendum: the mix mended

The owner chose the mix and found one fault: hairs and pits are weaker in it than in the crossed picture. He is right.
**Where it went** (MEASURED, `where_lost.py`; spread of the 1.5 to 6 px band, in stops in the masters, in L* in the pictures):

| Part | Harsh, crossed master | C finished | Crossed | Mix | Mended | Cause |
| --- | --- | --- | --- | --- | --- | --- |
| Head and feelers | 0.56, 0.61 | 6.2 | 7.7 | 6.2 | 7.3 | Present in both. The mix took these parts wholly from C, developed 11 to 15 L* darker |
| Legs, thighs, rims | 0.61, 0.69 | 6.7 | 8.6 | 6.7 | 8.4 | The same. This was the largest loss |
| Wing cases, crossed light taken | 0.35, 0.41 | 3.4 | 1.7 | 1.9 | 2.4 | My crumb rule: it halves the detail there, 0.41 to 0.21 stops |
| Lit bands | 0.48, 0.42 | 5.5 | 4.4 | 5.4 | 5.2 | No loss of detail as such, but harsh glitter covers the rims of the pits |

Not the cause: the resampling (0.08 and 0.16 px left), nor burnt light in the harsh master.
**The mend** (`mend.py`, `crossed2.py`), in three lines:
1. A gentler crumb rule: only grey crumbs far above the skin. It changes 7 % of shield and wing cases, not 18 %.
2. Broad light and colour of shield and wing cases stay the mix's. Head, legs and thighs take three quarters of the crossed light.
3. Detail under 12 px comes from whichever picture shows more of it round each place, in two layers (3 to 12 px, under 3 px).

**Pits** (MEASURED, `pits.py`; ring less middle, L*): the 6,306 found in the crossed master go from 7.1 to 8.5; the 6,064 found
in the harsh one fall from 9.1 to 8.4. A rule that kept the deeper pit of the two gave 8.6 and 8.2 and darker bands: dropped.
**What it costs.** Lightness detail is now moved from one capture to the other: crossed gives 78 % of the middle layer and 61 %
of the fine one on shield and wing cases, 92 and 85 % elsewhere (maps in `masks/mended-*`). A caption must say "mixed from
two captures, detail and light apart". Bands: chroma 53.1 against 54.2, L* 51.1 against 51.8. Legs lose some green sheen,
the white rim turns bluer, a little more dust shows, and the hairs' dust with it.

Files: `crossed-mix-mended-2400.jpg`; `crops/mended-seven-places.jpg` (harsh, crossed, mix, mended: the five places, then the
worst place on the head and one of the worst on the shield); full size in the lane's `out/`, SHA-256 of the JPEG
`54815a15c425f271...`, of the TIFF `824e4a4768b859d8...`. For looking: the masters' switches are not cleared.

## Addendum: five faults found at full size

Another agent walked "C finished" at full size and found five faults that this record did not name. All five were looked for
again in the mended mix, in both masters and at full size, before anything was changed (`crops/five-faults.jpg`).

| Fault, framed px | In the mended mix | Now |
| --- | --- | --- |
| 1 The seam at (3160, 3610) | Yes, and worse than in C: my cover over a crumb hid the seam under a violet blot | Covered again from 90 px straight above, moved by the seam's lean. The slot and beads there are DRAWN |
| 2 The right front knee, (4480, 1815) | Yes. My outline cut a bite of about 25 px out of skin that both masters hold | The skin is back, by a hand polygon |
| 3 The torn hem, x 1900 to 2100, y 4940 to 6000 | Yes, and on the right rim too, y 4910 to 5800 | The outline follows the skin's edge, read row by row in the crossed master, whose rim throws no haze |
| 4 The smooth strip, x 3067, y 5800 to 6250 | No. The grain of the crossed capture lies there | Untouched. The smooth strip is the harsh merge's |
| 5 The flat square, (3485, 3300) | No. Light and detail there are the crossed capture's | Untouched. The same kind |

The hem was not only haze: under it the old outline had also cut into true dark skin. MEASURED: 6,826 px taken off, 10,579 px
given back. Outside the four mended places only one pixel moved by more than one step of 255 (`masks/mended-2-changes.png`: red off, green
back, violet drawn). A search for other bites (`bites.py`, 68 notches, the 22 likeliest looked at) found none like the knee.
Left: the dark underside of the right hind thigh by the rim is still cut short, and one loose fibre off the left rim is gone.
C finished keeps all five faults: its file is as it was chosen. Files: `crossed-mix-mended-2-2400.jpg`, full size in the lane's
`out/`, SHA-256 of the JPEG `1793fe874b3cef25...`, of the TIFF `5b5cf1891c082ae9...`. For looking, not for the library.
