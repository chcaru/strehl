# Review of qf-scarabglints: the dense glints laid over the pit cure

Independent read of `qf-scarabglints.md` at 0ab18b9e9, for one photograph, the green scarab. By an
agent that wrote none of it. Kept windows only: no whole render, no new place of the stack. Places are
x, y of the upright master. "Cure" is the newest merge, "on+whole" the merge with both switches, "mix"
the cure with on+whole under the mask. Light is linear, 1.0 is where the long exposure clips.

## Verdict: MAY GO ON TO THE WHOLE PICTURE

Nothing found bars the render or the mix. Three things must be known before `mix-whole.py` is run:

1. Its first check may refuse the RIGHT master, and it lets `on` alone through on two windows of
   three. If it refuses, do not loosen the line: read section 1 first.
2. Its second check does not ask whose record it reads. Compare the fingerprint by hand.
3. It never looks at what it wrote. The list in section 10 is the look that is still owed.

What the mix does not do: it mends about half of the glints that the cure smears, not all.

Every figure here is my own run and MEASURED unless a line says otherwise. All commands were run as
`python -B -u <script>` in the folder of this record; the script is named in each section.

## 1. Do the two renders lie on each other?

`p1-lie.py`, `p1-kernels.py`, `p1-alone.py`.

- **Yes, on the three windows.** My folds and finishes of both arms equal the author's arrays in every
  bit. My fold of the cure lies within 0.000008, 0.000003 and 0.000028 of its whole master at 99 % of
  the px (scarab-3, -2, -1); the most is 0.0031. The author's table holds.
- The new master does not exist yet, so nobody has shown that IT lies there. UNVERIFIED.

The line of `mix-whole.py`, 0.0005 at 99 %, given wrong inputs of mine:

| Input | scarab-3 | scarab-2 | scarab-1 | Refused? |
| --- | --- | --- | --- | --- |
| today's master, held against the cure | .0119 | .0164 | .0119 | yes |
| the cure given as on+whole | .0098 | .0153 | .0121 | yes |
| on+whole moved by 1 px | .138 | .133 | .241 | yes |
| moved by 0.1 px | .0138 | .0133 | .0241 | yes |
| 1 % brighter | .0036 | .0036 | .0063 | yes |
| **`on` alone, without `whole`** | **.00045** | .00072 | **.00036** | only by scarab-2 |
| **a square of 300 px of the cure in it** | **.00009** | **.000005** | .0019 | only by scarab-1 |

- So the line catches a wrong merge, a shift and a wrong light. It is **blind to a fault that covers
  less than 1 % of a window**.
- **The right master could be refused.** The windows were finished with the numbers of an older render.
  A whole render measures its own restoration kernels. If its target moves by one step of 0.01 px, the
  99 % figure is .00047 to .00077 (.54 for .53) or .00047 to .00078 (.52 for .53): refused. With the
  numbers of another real render it is .00019 to .00024: passes.
- `on` alone (.0007) and "right, one kernel step off" (.0008) cannot be told apart by this line. Only
  the record can. Whether the target will move is UNVERIFIED.
- The failure is safe: nothing is mixed. If it refuses, compare the restoration line in the log of the
  new render with that of the cure's. If they differ, finish the windows again with the new render's
  numbers, and ask again.

The second refusal, the record beside the master (`p7-mixer.py`): it refuses a master with no record
and one with `SITE_LIFT_DETAIL = sizes`. **It passes a record that belongs to another picture, and one
that names further switches such as `PITS = two-reads`.** It reads the names only, not the fingerprint
that stands in the same file. `remake` does compare it, later.

## 2. The mask

`p2-top.py`, `p2-mask.py`, `p2b.py`.

**Must-fail inputs of mine.** Of 679 squares of 96 px where no shot of the whole depth reaches 0.6,
the mask touches one, at its corner (1904,2448). Every piece of the mask (58, 86, 12) holds clipped
light in some shot. At most 0.11 % of its px lie over 12 px from light of 0.6 in a shot. The violet
hair 3185,2315, the false patch 3832,2517, five flat patches and the red px at 2154,3780 are outside;
the mask stands 29 px or more off each.

Made things on a flat dark ground, 200 px wide:

| Made thing | px in the mask |
| --- | --- |
| pale scale at .9, both alike | 0 |
| the same, a third darker in the cure | 0 |
| pale scale at .5, in the cure .2 | 0 |
| a dull hair turned violet | 0 |
| a false flat patch, also 4 px from a sound glint | 0 |
| **pale scale at .9, in the cure .4** | **3,081: taken** |
| **lit skin at .9, in the cure .45** | **all of it: taken** |
| **a violet hair whose tip is lit (.71)** | **831: taken** |
| a glint that the cure smears (must be taken) | 941 |

So the rule asks "bright, and the two part". It does not ask "is it a glint". A bright thing that is no
glint comes in when the merges part by much. The windows hold no such case. The rest of the animal may.

**What stays of the gain.** By the reviewed measure (`grid.py`, taken over from the qf-scarabfine
review), of the gain of on+whole in squared distance from two sharp shots:

| | scarab-3 | scarab-2 | scarab-1 |
| --- | --- | --- | --- |
| kept by the mix | 96 % | 87 % | 95 % |
| touched cells: cure / on+whole / mix | 28.8 / 11.3 / 12.0 | 21.1 / 10.4 / 11.1 | 28.7 / 11.7 / 12.0 |
| their strength at 3.3 to 4.5 px, cure / mix | .55 / .96 | .70 / .94 | .65 / 1.03 |

Within the touched cells the mask's edge costs 0.3 to 0.7 noises of 10 to 17. The author's figures are
confirmed by another grid.

**What is missed.** Pieces where the cure is off the shots and on+whole is under half as far off:

| | scarab-3 | scarab-2 | scarab-1 |
| --- | --- | --- | --- |
| cure off by over 25 noises: pieces, taken, missed | 22, 13, 9 | 62, 29, 33 | 3, 2, 1 |
| cure off by over 12 noises: pieces, taken, missed | 28, 10, 17 | 106, 29, 75 | 19, 2, 17 |

The missed ones are small or single glints: 2103,2454 2433,3660 2307,3536 2411,3085 2238,3327
3738,2541 3690,2787. By eye (`look/miss.png`) each is a little dull in the mix, as in the cure. None is
torn. A miss is no harm, but "the mix has the dense glints of the one-exposure merge" is too strong a
sentence: it has the worst smeared half.

## 3. The edge

`p3-edges.py`, `see.py`, `p5-sheet.py`.

- **The wide dark rims of `on` stay out.** I looked at ten of the places that the earlier review names,
  half of them 2 stops brighter: in all ten the mix is the cure (`look/rim-a.png`, `rim-b.png`).
- Places near a glint where on+whole is under 0.7 of the cure, on the three windows: 139 whole inside,
  301 whole outside, 45 cut by the edge. Inside they are mostly the cure's false disc going away.
- **Twenty edges by eye at 4 times**, ten chosen (the most cut, the most light left) and ten by lot:
  no step and no half ring. At 3217,2711, under the green rim of the shield, a faint green haze of the
  cure's smear is left just outside the mask. It is in the cure too, and wider there.
- The two merges part on the edge by .021 to .022 in the root of the light at the middle, .044 at 9 of
  10, .194 at the most.
- **The author's seam check** sees a planted step of 25 % (.19) and one of half that size (.10), against
  .03 to .05 with nothing planted. At 8 % it reads .06 to .07, at 4 % it reads hardly more than
  nothing. He says so himself, and it is right. A form that keeps the sign of the step sees 4 %.

## 4. The net of 2 px

`p4-net.py`, my own measure: the light's root folded by the three patterns of 2 px, smoothed over 2.5
px. Flat control .0007. Meshes planted beside a made glint, .005 to .04, are read at their size, and at
0 on the other side.

| Middle, dark px 2 to 9 px from the edge | scarab-3 | scarab-2 | scarab-1 |
| --- | --- | --- | --- |
| cure, inside | .0020 | .0020 | .0016 |
| mix, inside | .0026 | .0025 | .0028 |
| mix, outside | .0007 | .0006 | .0007 |
| step over the edge, mix | +.0018 | +.0022 | +.0023 |
| the same step in the cure alone | +.0014 | +.0015 | +.0014 |

- The mask brings in under .001, a quarter of a code of 255. **No patchwork.** Most of the step is that
  there is a glint inside.
- The greatest single places, .013 to .027 (2570,3502 2726,3808 2484,2749 3137,2640 3864,4259), I
  looked at 6 times enlarged, 1.5 stops brighter: drawing inside glints, no mesh.

## 5. Through the owner's finish

`p5-stand.py`, `p5-make.py`, `p5-compare.py`, `p5-shots.py`, `p5-sheet.py`, `p5-pink.py`. A stand-in
master was made: the cure's whole master with the mix laid into the three windows. Both went through
`remake('green-scarab-a2')`, with the answers that qf-curefinals gave. The single shots went through
the same arithmetic. My way gives `remake`'s file of the mix to within 1 code of 65,535 on scarab-1. On
the other two windows it differs at crumbs that `remake` fills and I do not (ARGUED, not traced px by
px).

- **The glints survive.** Distance from the shot under the mask, in codes of 255, middle of the cells:

| | scarab-3, 28 cells | scarab-2, 62 cells | scarab-1, 2 cells |
| --- | --- | --- | --- |
| full size: cure, mix | 25.0, 12.3 | 24.5, 13.9 | 25.8, 11.8 |
| 2,546 px: cure, mix | 18.2, 6.6 | 18.2, 7.7 | 20.3, 6.6 |
| 2,400 px: cure, mix | 17.9, 6.4 | 17.9, 7.4 | 20.0, 6.6 |
| mix nearer, farther | 28, 0 | 60, 2 | 2, 0 |

- The two farther ones are 2340,2540 and 1980,2460. The shot there is itself out of focus, and the mix
  is sharper than it. By eye the mix is right.
- **The ground stays pure black.** Of 42.7 million black px none is lit in the mix. 103 that were lit
  in the cure are black, at the outline. (My first run of the cure had one outline piece answered
  otherwise than in the mix, and showed 113 lit px. The cure was made again with the same answer.)
- Outside the mask nothing moves that can be seen: over 45 px off it the mean is 0.00 of 255, and within
  4 px at the most 4 codes. A few single px farther off move by up to 11. I did not trace them.
- **One fault that the mix brings: a pink spot at 3240,2706, about 10 px.** The shots show an ivory
  fold there. The cure shows it greenish, under the smear. The mask grew over the rim onto it, and
  on+whole has a false colour there. It is seen at 4 times, not at the Web size.
- Colour under the mask against the shots: 2,644 px mended and 46 spoilt on scarab-3, 3,130 and 288 on
  scarab-2, 251 and 0 on scarab-1. My measure did not find the pink spot by itself; my eye did.
- **At the Web size the gain is slight by eye** (`look/fin-web.png`): the front rim of the shield is a
  little crisper. It is a gain for large prints and for zooming in.

## 6. The blind read

`p6-deck.py`, `p6-count.py`. One deck by `judge`, 50 cards: the stand-in master against the cure's
master, both developed alike, beside the single shots. It is Develop's plain finish, not the owner's
A2, for `judge` cannot send a shot through A2. One fresh reader, told only how to read a deck. Counted
by the bench.

| The mix is | nearer | alike | farther | not shown, alike by numbers |
| --- | --- | --- | --- | --- |
| picked: 14 in the mask by lot, 6 named by me | 20 | 0 | 0 | 0 |
| largest differences | 8 | 0 | 0 | 0 |
| by lot over the windows | 1 | 1 | 0 | 10 |
| flat dark, the ground | 0 | 0 | 0 | 5 |

- Hidden checks: 16 of 16 right. At 1 of 4 cards the reader took added grain for drawing.
- Both sides are drawn 0.99 times as strongly as the shots, so the comparison is fair.
- By numbers, of 5,819 cells the mix is nearer at 290 and farther at 8.
- The line by lot says how much of the picture gains: little. Most of the animal is the cure.
- The reader called 3240,2706 nearer and did not name the pink spot.

## 7. `mix-whole.py`

By reading, and `p7-mixer.py` on a made pair of 1,400 x 900 px with glints on the strips' borders.

- **Memory:** files are mapped, strips of 512 rows, float32, never a whole master as float64. VERIFIED
  by reading. 0.44 GB for the made pair.
- **Strips:** 0 px differ from the mix in one piece, with ten glints on or beside the borders and with a
  smear 800 px long across one. 0 px outside the mask change. Even 12 px of reach would have been enough
  for this pair; the author's 4 px that must fail is the right control.
- **Unequal masters:** 4 rows short, turned, or 16 bits: refused, the copy untouched. A packed master
  stops with an error of the library, not in plain words.
- It checks the depth of the new master only, not of the cure. By reading.
- **A row of "not a number" in the new master goes into the mix, and nothing is said** (141 px).
- It writes to its own folder and never over a master that is there. If it dies half way, a half-mixed
  `master.tiff` stays there without a record. `remake` refuses that, and so does the next run: delete it
  by hand.
- **What it writes is fit for `remake`:** the fingerprint in its record is the file's, and `remake`
  reads the marks `EXPERIMENT, MIXED, NOT CLEARED, NOT TIMED`. The stand-in went the whole way.

## 8. `whole-on.py`

By reading only, VERIFIED. It takes the cure's five switches, takes `PITS` out, and puts
`ONE_EXPOSURE=on` and `SITE_LIFT_DETAIL=whole` in. The other settings, the arguments and the map (by its
fingerprint) are the cure's. The program is another one, and the record says so. **Not said there:**

- `STREHL_GPU_FOLD` is `auto`, where the cure had `on`. `auto` may fall back to the processor without
  stopping. Look in the log for which fold it was.
- The read-ahead is 2,048 MB, not 512. It moves no pixel (ARGUED).
- `TEMP` and `TMP` are not set to the lane's scratch.

## 9. The list of hand work

Searched in the bench by several phrasings each. Items 1, 2, 3, 4 and 8: no call was there. Three were
there in part: item 5, `sheet(..., w=w)` lays shots and merges in one framing, but draws no mask's
edge; the reading of a cut of a whole master, `look` and `field` do it; item 7, the list of stacks is
the bench's own form. Item 6 is as he says.

What I wrote by hand and a call should have done:

1. Does a whole master lie on a window's fold, with inputs that must fail beside it.
2. A stand-in master: windows laid into a copy of a whole master, with its record.
3. A single shot or a window through a kept finish such as A2, to hold it against `remake`'s file.
4. `judge` through such a finish.
5. Places by lot inside a mask, for `picked=`.
6. Which smeared glints a cure mends, and which it leaves.
7. One sheet of shot, two merges, their mix and the mask's edge.
8. The net of 2 px near glints, and the colour of a finished picture against its shots.

## 10. What to look for over the whole picture, before the owner sees it

1. The log of the render: which fold (card or processor), and the restoration's target and rise against
   the cure's.
2. The fingerprint in the new master's record against the file; its switches, by name, no others.
3. Px that are no number, in the new master and in the mix. Must be 0.
4. The share of the mask over the whole animal. The windows have 1.4 to 2.1 %. Much more, or a piece of
   over some 2,000 px, is to be looked at.
5. Every piece of the mask outside the three windows by eye, at native size, largest first, on a sheet
   with the mask's edge. First of all where the mask lies on what is no glint: **pale scales, lit skin,
   lit hair tips** (section 2).
6. Colour that comes in at the mask's margin, as at 3240,2706: pink, violet and red px on pale things.
   Take that piece out by hand or leave it knowingly.
7. The legs, the head's rim, the eyes and the outline: no window holds them. Mask pieces that touch the
   ground or the outline.
8. The two merges against each other far from the three windows: a shift, a flat patch, a tile's border.
   The three windows can not speak for the rest.
9. The net of 2 px in the mask's pieces, by eye, 1.5 stops brighter.
10. `remake`: the crumbs, the hairs and the outline are asked again. The stand-in gave the same
    questions as the cure, but for one outline piece less (1934,2418) and one whose name moves by 1 px
    (1887,2447 is 1886,2447 there). An answer goes by the name, so give it anew. The ground pure black.
11. Again a few of the missed glints: is the owner content with a mix that mends about half?

## Not shown

- The new whole master, and so everything about it.
- The three windows chose the mask's numbers, and I judged on the same three. scarab-1 has 2 cells.
- One reader, one deck, chosen places. No owner's look. No timing.
- The finish of both arms alone on a window was refused by the program on two windows (cutoff not
  measurable there), so nobody could try how the kernels move.

Probes, logs, the deck with its record, the sheets and the two finished JPGs lie beside this file. The
large arrays and the stand-in master are deleted; `p1-lie.py`, `p2-mask.py` and `p5-stand.py` make them
again.

## The refused master

`mix-whole.py` refused the new whole master: it carries a restoration that it measured for itself. The
root asks whether that master may be mixed all the same. A direct test: at the three windows the same
glints exist twice, from the window's own fold ("mix F") and from the new master ("mix N").

### The lines, fixed before anything was measured

I knew the author's figures as the root gave them to me (parts 8 to 10, in short). I had not read those
parts, and had measured nothing on the new master.

"Finished" is the owner's A2, in codes of 255. "Under the mask" is where the author's mask is over 0.
The mask of mix N is made anew from the new master, as `mix-whole.py` would.

1. **Edges.** The signed step at the mask's edge (`p3-edges.py`) in mix N lies within .015 of the one in
   mix F, each window. That is what a planted step of 4 % moves. Must fail: mix N with its glint pieces
   made 8 % and 12.5 % brighter.
2. **Inside.** Finished, mix N against mix F, px under the mask: 99 % within 6 codes, 99.9 % within 16,
   and no joined piece of 20 px or more that differs by over 12. Must fail: the cure in place of N, and N
   made 8 % brighter.
3. **Nearer the shots.** At the touched cells the middle distance of mix N from the shot is not over
   that of mix F by more than a tenth, and mix N is farther than the cure at no more than 2 cells more
   than mix F is.
4. **Colour.** Px whose colour is spoilt against the shot (`p5-pink.py`): not over 1.25 times those of
   mix F plus 20, each window.
5. **By eye** at 4:1, the ten largest pieces and ten by lot: no step, half ring, false colour or broken
   glint in mix N that mix F has not.
6. **Blind,** F against N: the hidden checks pass, and at the places by lot in the mask N is not farther
   more often than nearer by over 4 of the cards read. Being told apart is no failure by itself.
7. **The rest of the animal.** The cure and the new master, tile by tile over the whole animal: no shift
   over .05 px beyond that of the windows' tiles, and away from what the two switches change the two part
   outside the windows by no more than 1.5 times what they do inside, by ring of radius. Must fail: the new
   master moved by .1 px.

**MIX NOW** needs all seven. If 1 to 6 hold and 7 does not, the windows cannot speak for the rest, and
the ruling is WAIT or another way. If any of 1 to 5 fails, the master may not be mixed.
