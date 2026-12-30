# The first use on finished pictures: lines, fixed before a candidate exists

**Read the section "After Gate 0: what holds now" first.** It goes before what stands above it.

Two places, candidates only. Nothing replaces a final, and nothing is written beside one. Somebody who did
not build the calls reads this page before a px of a candidate is made. A line that is missed stays missed;
after the first px of a candidate nothing on this page changes.

**Read once, by the reader of the lines** (`reviews/lines-b-read.md` of the review's branch, at 06a5970b1).
The nine changes asked for there stand below, in the reader's own words where a line is new. The first form
of this page is the commit 3480a0e55.

**What was looked at before these lines** (MEASURED, read only): both finals at the place, the beetle's two
sharp shots, and the masks of both finishes. No candidate, no cover and no edge count was made.

| | Green scarab, crumb 5 | Black jewel beetle, stroke 3 |
| --- | --- | --- |
| The final | `green-scarab-a2-no-grid-mended-r2.tif`, sha dd0e1de181bd | `sternocera-b-deep.tiff` of 26 December |
| x, y of the file | 44 more and 181 less than in the upright merge | those of the upright merge |
| The old fill | 4,989 px, 108 x 72, round 1977,1883 | the hole 4456..4518, 3199..3282, 1,715 px; the fibre in it is about 686 |
| Its source | -108,-36 | -192,-106 |
| What is wrong | two real lights went with it: 1962,1867 and 1958,1873 | it brought a green beaded stem, near 4477,3207 |
| Sharp shots through the same finish | two planes of a kept window, by `finished.py` of qf-colourplanes | `rim-shot-one` and `-two` of qf-mends2, over 3328..5408, 2816..4896 |

The beetle's place was given as 4539,3147. That is the middle of a tile of another lane; the fill lies at
its lower left. There the shots also show a small blue light at 4513,3260, beside the fibre's lower end.

## Words

- **O**, the open picture: the final made again without this one fill, from the kept files of its finish
  (`first-use/open-scarab.py`, `first-use/open-beetle.py`). The merge's own light stands there, with the
  crumb or the fibre in it. If the beetle's control misses, there is no O for the beetle, and this page says so.
- **E**, what stays covered: K grown by 2 px, less 4 px round the middle of each of the two lights, with a soft
  edge, a blur of 1.5 px, that is led to 0 within 3 px of a light's middle. On the wide form it is K grown by
  4 px, with the same edge.
- **T**, the hair, on the beetle: drawn by hand on O, a line of 4 px, its px inside A. E is made from K and T
  together, in the same way as from K alone. K does not change. The px of T are *drawn*, and are told as such: a pale
  hair at the fibre's end was left out by choice, and it may be the animal's. The readers are not told of it. If
  one names it as missing, that is told and ends nothing. If one names an edge, a cut or a line where it stops,
  that ends the candidate as any other.
- **H**, the hole. Scarab: the px whose light, as the last row of the finish reads it, is not the merge's.
  Beetle: the piece of `chosen/filled.png` at that place.
- **A**, where a candidate may differ from the final. Scarab: H grown by 3 px. Beetle: H grown by 7 px,
  the reach of the old fill's own soft edge (DERIVED from `fills.py`: 1 px and a blur of 1.5).
- **K**, the thing that must stay gone. Scarab: px of H where O stands 25 steps or more over the final in
  all three colours, after a middle of 3 x 3, less 5 px round each of the two lights. Beetle: px of H where
  in both shots the lower of red and green stands 40 steps or more over blue.
- A **step** is one of 255. A **height** is the brightest px within 3 px over the middle one of the ring at 7
  to 11 px, in one colour (`high` in `finished.py`).
- Every height in these lines is in steps of 255, read from pictures that went through the same finish. The
  **lower shot** is the lower of the two for each light by itself. (In the colour lane's list, in steps of the
  sensor, it is 1,439 for the first light and 1,092 for the second.) H, A, K, the discs of 5 px round the listed
  lights and the outline of the stem are kept as masks, and their hashes are written here, before a candidate
  exists.
- The **calm light** at a px of K: the light round it, carried in from px of the final that are not in A, by
  a blur of 6 px that reads those alone.

## The line for each control, before anything else counts

0. The last row run again with nothing changed gives the final, **0 px off**, in the kept array and in the
   TIFF. If not: how many px and where goes to the coordinator, and nothing after it counts. O then differs
   from the final in a set F, counted in 16 bits. **Place:** at most 1 px in 100 of H itself is equal in both
   in all three colours, and no 9 px of these touch. **Reach:** no px of F by over one step of 255 lies
   outside A. If one does, the fill reached further than its footprint: how many, how far from H and by how
   much goes to the reader before anything else, and A is not widened by the author. Told besides: the size of
   F, and how many px of F lie outside A by one step or less.

The same is asked of the beetle, with its own A of 7 px: without its line 0 it has no O.

**The clause of the reach was missed on both, and it is replaced by its reader** (the last section of
`lines-b-read.md`, at 0c4cd6811). It had asked how far the look carries the crumb, which no candidate has.

> **Reach, in place of the old clause.** L is every px whose light, as the last row reads it, differs between the
> control and O, in any colour, by any amount. **0 px of L lie outside A.** For the beetle L is counted from the
> kept run and not from the typed hole. If one px of L lies outside A, no candidate is made and it comes to the
> reader. The old clause stands on the page as missed: 85 and 137 px. How far the look carries a change is asked
> of the candidate, by line 11.

### What line 0 gave

MEASURED, `first-use/open-scarab.py` and `first-use/open-beetle.py`, one job each, from the kept files.

| | Green scarab | Black jewel beetle |
| --- | --- | --- |
| The control against the final | **0 px off**, of 57,930,048, against the kept array and against the TIFF | **0 px off**, of 60,217,344, against the TIFF |
| H | 4,971 px | 1,715 px |
| Place: px of H that are equal in both | 0. **Met** | 0. Met |
| Reach: px outside A that are over one step off | **85, up to 5.1 steps, up to 10 px from H. Missed** | 137, up to 15.4 steps, up to 21 px from H. Missed |
| px outside A off by one step or less | 7,450 | 1,239 |
| In the ring of 2 px at the rim of A, 50, 90 and 99 px of 100 are off by up to | .25, .67 and 4.7 steps | .15, 2.3 and 12 steps |

The fill did not reach further than its footprint: its light in the kept run ends inside A. What reaches is the
last row, the look, which reads some px round each px: with the bright crumb or fibre back, their
surroundings come out a little darker or lighter (DERIVED: outside the held px both runs read the same light).
The scarab's 85 px lie in two spots at the crumb's rim, near 1896,1862 and 1949,1811, all darker in O.

One file of the scarab's was gone, the merge under both-5. `scarab-discs.py both-5 merge` made it again into
the lane's scratch: 109 px beside the older merge, all at one speck. Line 0 stands on it. The kept run held its
px by the older rule and under the older name, `drawn.npy`; today's `through` would hold others.

**L, the light itself** (MEASURED, `first-use/count-light.py`). Scarab: 4,971 px, all of them in H, **0 outside A.
Met.** Beetle: 3,384 px, of which **71 lie outside A, up to 8.4 px from H. Missed.** The soft edge of that row is a
blur in a square of 7 px to each side, so it ends farther off at a slant than A, which is round. Of these 71 px
half differ by 6 in 100,000 of their light or less, and 4 by over 1 in 100, up to 22 in 100.

## Lines for each candidate, by number

**What a try is.** Light is laid back before the look, and not cut from O, whose px carry the shadow that the
crumb throws through the look.

> **W** is the picture of the last row, run once over this light: outside A the kept light, 0 px changed; in A the
> merge's light by 1 - E and the old fill's kept light by E, mixed as light. W is no candidate and is never saved
> as a picture beside a final. **The candidate** is the final's TIFF, and in A
> `final + R * (W - final)`, rounded once to 16 bits. R is a quarter, a half and three quarters in the first three
> px inside the rim of A, and 1 further in. S1 ends there. S3 has its own W, with the wide E. S2, B1, B2 and B3
> then cover E in that picture, by `retouch`. W is made once for each E, and its hash is told. W is the first px of
> a candidate.

1. **Outside.** Outside A **0 px** differ from the final, in all three colours of 16 bits, counted from the
   two TIFFs. Size, depth and colour profile are the same. Must fail: one px outside A changed by 1 of 65535; W
   itself, given as the candidate, if it differs outside A at all.
2. **The lights.** Scarab: each of the two lights stands at .8 or more of the lower shot in green, and in every
   other colour in which both shots stand 20 steps or more. Within 3 px of the middle of each of the two lights
   the light under the look is the merge's, 0 off; R is 1 there; and the candidate is W, 0 off.
   O's own heights are told with line 0. If O itself stands under .8 of the lower shot, that goes to the reader
   and no candidate is made. Every other small light in A that stands 20 steps or more in both shots and does
   not touch K stands at .8 or more of the lower too; the list is made before a candidate. The third, 1975,1867,
   and 1964,1890 stand at .9 to 1.1 of the final. Must fail: the final itself, where 30 and 21 steps are left.
3. **The thing is gone.** Scarab: of the px of K at most **2 in 100** lie nearer to O than to the final. Beetle:
   of the px of K at most 2 in 100 have the lower of red and green 20 steps or more over blue. Must fail: O
   itself; a shot laid into the hole. **And no ghost.** Over K grown by 5, less the discs, take the thing as the
   shot has it (beetle: the mean of the two shots; scarab: O) less the calm light, and the candidate less the
   calm light. The sum of their products over the sum of squares of the first, all colours together, is
   **between -.05 and .05**. Must fail: 1 part in 10 of the thing laid over the final. Must pass: the final
   itself; if it does not, the number goes back to the reader before a candidate exists. **And no hair** (beetle): of
   the px of T where O stands 15 steps or more over the calm light in green, at most 2 in 100 lie nearer to O than
   to the calm light, summed over the three colours. Must fail: O.
4. **No made edge.** `new_edges(final, candidate, sharp=the sharper shot, planes=both, inside=A)`, with no
   giver, names **0 edges**, and finds four in five or more of its own hidden blocks, of which there are ten or
   more. The same call with the sharper shot in the place of the final names no edge in the candidate that it
   does not name in the final too, within 2 px and with no more sides. `retouch` is never given `accept=`. A
   merge can be crisper than a shot: an edge that O has as well, side for side within 1 px, 4 px or more from
   K, may be sent to the reader with its picture. The author accepts nothing. Must fail: line 6.
5. **No edge that the shot hides.** The same call with the final in both places, `new_edges(final, candidate,
   sharp=final, inside=A)`, with the same demand on its hidden blocks. Every side that it names in a chain is
   asked by itself: it lies in the disc of 5 px round a listed light or 4 px or more from K, **and** O (beetle:
   both shots) steps there in the same direction and colour, by 10 or more, within 1 px. If 8 sides that touch
   fail that, the line is missed. Must fail, and is run: **(a)** K laid back from the shot, its rim cut hard;
   **(b)** the final with a flat 16 steps added on K, cut hard: line 5 must name it, and it is told whether
   line 4 does, which should be blind there; **(c)** the ring of K alone, 2 px wide, laid back from the shot.
   **Where neither sees.** 40 blocks of 6 x 7 px and 25 steps, by lot (seed 43), half of them with their middle
   on the rim of K and half on the rim of H, are laid on the final one at a time. Line 4 or line 5 must name 36.
   The places that both miss are listed and go to the reader with Gate 0.
6. **The patches.** Three patches of the shape of H, by lot (seed 41) from skin 100 to 250 px away whose middle
   light is 12 steps or more off, laid hard into the final at H; and three more of the shape of K grown by 2,
   laid at K. Lines 4 and 5 are asked for each patch by themselves; **each of the first three is named by both,
   each of the three at K by line 5**. If one is missed, neither line is known. A seventh, of the shape of H,
   its light within 6 to 10 steps, is laid too. What names it, if anything, is told.
7. **Nothing of its own.** Final, candidate and shots are blurred by 1.5 px. An own thing is 12 px or more that
   touch, in A, each lighter or darker than the reference in one colour. *Lighter* is over 12 steps above the
   highest px that either shot has within 2 px (scarab: O too); *darker* is over 12 steps under the lowest. In K
   grown by 3 the calm light alone is asked, and there the bar is no 0: no more things, and none larger, than
   the second highest of 20 clean places of the final, where the same shape is asked against its own calm
   light. Beside K the bar is **0**, for both animals. Not to be trusted before Gate 0 has shown what it sees.
8. **The eye.** Below.
9. **The seam.** For each border between two kinds of light in A (the rim of K or of whatever stays of the old
   fill, the rim of H, and the rim of A) the light is averaged in bands of 3 px, four on each side, over each quarter of the
   border, without px within 6 px of a listed light. The value is the greatest step between two bands that
   touch, in the worst colour. The same borders laid at 20 clean places of the final (seed 44, 100 to 400 px
   away, off every fill, mend and off A) give the bar: the second highest of their 20 values. The candidate
   stands at the bar or under it. Must fail: 8 steps added in a ring of 4 px round K.
10. **Skin and no smear.** In the px that were drawn, 3 px in from their rim, the spread of the light less its
    blur of 2 px, in green, over the same in the ring of 10 to 30 px round A. It lies between .7 of the lowest
    and 1.4 of the highest of the same 20 places. Must fail: the calm light laid on K.
11. **The fit at the rim.** W against the final, outside A: **no px is over 3 steps off, and of the ring of 10 px
    round A at most 1 px in 100 is over 1 step off.** Told: the most, where it lies, and how far from A the last px
    over 1 step is. Must fail: O in the place of W, on both animals. If the line is missed, every try with that W is
    missed. A is not widened and R is not changed.

**What may still be left to the readers alone:** a patch with a hard rim that is 6 to 10 steps off. Lines 4 and
5 begin at 10 steps, line 6 at 12, and line 9 sees a part of it at best.

Told beside them, with no bar: the heights of all 16 lights that the colour lane listed at the crumb, and of
the blue one at 4513,3260; how many px are *moved*, *drawn* and *chosen*; what a shot laid in would have
given at the two lights where O was used.

## Gate 0: the checks are tried on what is there

All of it before a candidate, and all of it on pictures that exist or on plants. One table goes to the reader.

1. The script of lines 1 to 10 is committed, and its hash is written here.
2. The outline of the stem is drawn by hand on the present beetle, as a mask, before line 7 has run.
3. Line 7 is run on both finals with the numbers as they stand. **The beetle: named things cover half of the
   stem's px or more. The scarab: a darker thing is named within 3 px of each of the two lights.** And the
   beetle's final stands over the bar of line 7 in K, or that bar lets the stem through. If the beetle fails,
   line 7 sees too little, and point 7 follows. If only the scarab fails, the page says that line 7 does not see
   small lights that are gone; line 2 with its list asks for them, and line 7 stands for the rest.
4. The stem is planted at 10 clean places by lot (seed 45), cut from the final by its mask with the old fill's
   soft edge, and again at half its height. Line 7 names 8 of the 10. How many of the half ones is told.
5. Line 7 is run at 20 clean places with the shape of A. Beside K it names a thing at 2 of them at the most; in
   K they give its bar.
6. Every must-fail of lines 1 to 6, 9 and 10 is run, and the bars of 7 to 10 are written down as numbers.
7. If a number must move, the reader says to what. It moves once. Points 3 to 6 are run again, with new lots
   (each seed plus 100). Then it stands. If it fails again, line 7 is *not known* and there is no candidate.

**From the first px of a candidate on no line, number, seed, mask or script changes in this round, by nobody's
word.** A line that turns out to be unable to judge is *not known*, which is not met. Whoever wants another line
writes it for the next round. What goes to the reader is: line 0 if it is missed; the table of Gate 0; an edge
under the last sentence of line 4; and the numbers of every try before a card is made, the bad ones too.

## What Gate 0 gave

MEASURED, `first-use/checks.py gate` (a7336670016b; `tries.py` 1d25f05ce51c) on the cut of both finals, on plants, and on O. The lots
are those of the page, with no second lot. No candidate exists. Masks: scarab ee567d79782b1208, beetle c9e061818e70d7f9.

| | Green scarab | Black jewel beetle |
| --- | --- | --- |
| A, K, E in px | 5,795, 1,613, 2,170 | 3,325, 533, 1,089; T 84; the stem 255, of which 169 in K grown by 3 |
| L outside A | 0. Met | **71. Missed**, see line 0 |
| Point 3, line 7 on the final | a darker thing at both lights. Met | .87 of the stem is named. Met. **In K the bar lets it through** (10 things, 235 px, the bar 18 and 536); beside K it is refused |
| Point 4, the stem planted | not asked | 10 of 10 named; at half its height 7 of 10 |
| Point 5, a thing beside K at a clean place | 0 of 20. Met | **4 of 20, where 2 are let. Missed** |
| Line 7, the bar in K | 29 things, 1,304 px: as good as none | 18 things, 536 px |
| Line 1, one px by one of 65535 | seen | seen |
| Line 2 | the final fails at both lights (.18, .13). O: 1.03 and 1.00 in green, .98 and more in the other colours. **Of ten other lights O itself fails three**: 1921,1832 at .64, 1919,1836 at .32, 1944,1883 at .796 | not asked |
| Line 3, the final must pass | ghost .017, 0 in 100. Met | 0 in 100, no hair, **ghost .083. Missed** |
| Line 3, must fail: O, a shot, 1 in 10 of the thing | all fail (1 in 10: .115) | all fail (1 in 10: .175; O has all of the hair) |
| Line 5: K back hard; 16 steps on K; the ring of K | all named. Line 4 sees 16 steps on K too | all named. Line 4 is blind to 16 steps on K |
| 40 blocks named by line 4 or 5, 36 asked | 40. Met | 38. Met; both miss 4457,3209 and 4507,3263 |
| Line 6 | H: 3 of 3 by both. K: 3 of 3 by line 5. The weak one, 9.4 off: by both | the same. The weak one, 7.7 off: by both |
| Own hidden blocks of line 4 | 39 of 40 on the final | 28 of 32 on the final, but **26 of 33 on O**: under four in five it is *not known* |
| Line 9, the bar; the final; **8 steps in a ring, must fail** | 70.9; 12.4; **13.8, so it passes. The line sees nothing** | 56.3; 30.3; **30.3, it passes too** |
| Line 10, the two bars; the final; the calm light, must fail | .25 to 2.51; .46; .09 fails. Met | .32 to 2.68; 1.0; **.41 passes** |
| Line 11, must fail: O | 5.1 steps, 2.6 in 100 over one. Fails, as asked | 15.4 steps, 4.0 in 100. Fails, as asked |

**E does not cover the whole thing, on either animal.** This was seen when E was drawn over O, and no line would
have said it. *Beetle:* the pale middle of the fibre, near 4487..4500,3235..3252, is white and not yellow, so it
is not in K, and E falls into two pieces. The merge's light would bring that middle back. *Scarab:* the crumb's
grey-green foot, near 1943..1956,1856..1868, is darker than the fill, so it is not in K either; nor is the dark
shadow under the crumb, near 1959..1978,1850..1861, which would stand there with no crumb to throw it.

Proposed to the reader, and not done: the loose thing is outlined by hand on O before W, as the hair is. E is
made from K, T and that outline; K does not change. Line 3 asks of its px what it asks of the hair, where O is 15
steps or more off the calm light in any colour. The outlines, in px of the file:

- Beetle: 4463,3204 4468,3204 4477,3211 4484,3220 4494,3231 4501,3241 4507,3251 4509,3262 4509,3274 4503,3276
  4503,3266 4494,3257 4488,3246 4481,3231 4475,3220 4464,3213.
- Scarab, foot and shadow: 1938,1872 1946,1870 1953,1866 1958,1861 1968,1858 1978,1857 1984,1853 1982,1850
  1960,1848 1940,1858.

## How many tries

At most **three for each picture**, in this order. Each is counted and told, also the bad ones. The first
that meets lines 1 to 7 and 9 to 11 goes to the readers, and no other. Its numbers go to the reader first.

- **Scarab.** S1: the merge's light comes back outside E, and the old fill stays on E. S2: the same, and E is filled
  anew from skin that is not in A. S3: S1 with the wide form of E.
- **Beetle.** The merge's light comes back outside E, which brings back the skin that the fill took with the fibre, and
  E alone is drawn. B1: `retouch` finds the patch alone. B2: the patch is named by hand, or taken along a line.
  B3: a second patch named by hand. Without an O for the beetle the three cover H whole, and a third of what
  they draw had true skin under it.

All by calls of the bench. What a call cannot do is written by hand, and is an entry with its lines.

## Line 8, the eye

A folder for each animal, for two fresh readers who know neither the lane nor the question behind it. The
key stays in the lane's scratch, and its hash is told before they start.

- **A card:** both sharp shots, on the left and in the middle, their order by lot, named as shots, and the
  picture with no name on the right. Above all at full size, 160 px a side; below the same at 3 times, px for
  px. Marks at the frame show the square that is asked about: A with 12 px round it, of one shape on all cards.
- **12 cards:** the candidate twice; the final twice; the three patches of line 6 and the weak one; four clean
  places of the final, with no fill, no mend and two sharp shots.
- The four clean cards get a loose thing in **both shots**: the crumb or the fibre, cut by K grown by 3 with a
  soft edge, laid at the middle. The picture on the right is the final there, untouched.
- The patches: two at H, and two of the same shape at clean places that got a loose thing in the same way.
- The second showing of the candidate and of the final is turned over, left for right, with its shots, and its
  middle moved by 10 to 20 px by lot. One clean card and one patch are turned over too.
- The cards are named 01 to 12 by lot, another lot for each reader, all of one size, written in one go, with no
  words in the file. The folder lies outside the repository and its name says nothing of a retouch.
- A reader opens one card, writes his line, and only then opens the next. He goes back to none. He is told to
  open nothing but the folder, to run no measure on the cards and to say at the end what he opened.
- **The one question:** *Inside the marks, what does the picture on the right have that the shots have not, and
  what is missing? Name every edge, patch, line, spot or light, say where, and whether you see it at full
  size or only at 3 times.* The page says beside it that a shot is noisier, and that at most of these places one
  loose thing (a cream crumb; a yellow fibre) was taken out on purpose and is no answer.

| The readers' line | |
| --- | --- |
| A reader counts | settled from the patches and the clean cards alone, before anybody reads what he wrote of the others. **He names all three of the hard patches of 12 steps or more**, by a place within 10 px and a word for an edge or a patch, and something at no more than 1 of the 4 clean cards. What he says of the weak patch is told. Two new readers may be asked for, and no more |
| A void reader | what he said of the candidate is kept in the record. If he named an edge on it, that is told |
| The candidate | **neither of the two names an edge, a patch, a cut or a line on it, on either card, at either size.** One such word ends it |
| The scarab's lights | neither calls a light missing on the candidate that both shots have on the skin. "A light is missing" ends the candidate. For the beetle it is told and ends nothing: the final lacks the blue light too |
| The beetle's fill | neither names a stem or another thing that the shot has not |
| The final, as must-fail | at least one of the two names the missing lights, or the stem, on one of its cards. If nobody does, the change is not seen by an eye: it is told so, and there is no candidate |

A candidate that fails at the readers is not mended and shown again in this round. What they saw goes into
the record in their words.

## What these lines do not ask

They do not say what lay under the crumb or the fibre: no shot shows it, so a fill there stays *drawn*. They
do not ask whether the change is worth a new final. That is for the person whose pictures they are.

## After Gate 0: what holds now

The reader's ruling on Gate 0 is the last section of `reviews/lines-b-read.md`, at cf04a8a11. **It goes before
everything above it that says otherwise.** Read above: lines 9 and 10, and line 7 inside K, are struck; so are S2
and B1 to B3; the cards are 16. **The beetle has no candidate in this round**, no cards and no second Gate 0. What
was found there is the first entry of its next round, in the README. The words that follow are the reader's.

### The scarab: what a try is now

S2 is struck. It would draw 2,000 px and more anew, and by Gate 0 no number can judge them. **S1 and S3 draw nothing.** Each px has the
merge's light, or that of the old fill, which is in the final already, or a mix of the two along the rim of E. That
can be asked exactly, and it makes three weak lines needless.

**1. The outline of foot and shadow: yes.** I laid it over O. It takes the grey-green foot and the dark arch under the crumb, and
with its 2 px of growth the yellow corner at 1941,1872 as well. It keeps clear of both lights. (VERIFIED by eye, on the
drawing alone.) What is left of a shadow beyond it no number can tell from dark skin. That goes to the readers.

> **P**, foot and shadow, is the outline on this page (1938,1872 ... 1940,1858), filled, less the discs of 5 px round the
> two lights. It is a person's choice. It is kept as a mask file, and file and hash are committed before W. E is made
> from K and P together, in the same way as from K alone, for S1 and for S3. K does not change.
> - **Line 3**, added: of the px of P where O is 15 steps or more off the final in any colour, at most 2 in 100 lie
>   nearer to O than to the final. Must fail: O.
> - **Lines 4 and 5**: "4 px or more from K" reads "4 px or more from K and from P".
> - **Line 7**: "beside K" reads "beside K and P, each grown by 3, less the discs". Under the shadow the old fill is lighter
>   than both shots, and must be.
> - **Told, and left covered by choice:** the light that touches the crumb's lower left end, near 1914,1864, and the small
>   group near 2005,1836. They may be the animal's. They are not in the final either.

**2. L** is met on the scarab and stands.

**3. and 4. Lines 9 and 10, and line 7 in K, are struck.** They are not *met*, and the page may not say so.

> **Struck after Gate 0, because they see nothing:** line 9 (8 steps in a ring pass on both animals), and line 7 inside K (a bar
> of 29 things and 1,304 px). Line 10 is struck because nothing is drawn. Their numbers are told and carry no weight.
> **Line 7 beside K and P stands, with 0 things.** Whether a soft seam, a pale ring or a leftover shows is asked of the eye alone.
>
> **Line 12. Every px has a light that is known.** The light under W is computed once more from the kept files, by code that
> does not use the maker of W: outside A the kept light, 0 px off; in A the merge's by 1 - E and the kept light by E, no
> px off by over 1 in 100,000 of its light. Must fail: one px of it changed by 1 in 100. In the account of the
> candidate the px where E is over 0 are *drawn*, as they are in the final, and the others in A are *chosen*.

**5.** Line 3 stands for the scarab: the final gave .017 and the ghost of 1 in 10 failed.

**6. Line 2.** What comes back is the merge's light, so the merge is the measure for the small lights. That the merge holds
three of them lower than the shots is no fault of a retouch. For the two lights that all this is about the shots stay the measure.

> The ten other lights: each stands at **.9 or more of its height in O**, in every colour in which it was listed. The seven that O
> holds at .8 or more of the lower shot must hold that too. The three that O does not hold (1921,1832; 1919,1836; 1944,1883)
> are told beside both shots. A light of the ten that lies where E is over 0 is not asked; which, is written here before W. Must
> fail: the final, at one of the ten or more; if it fails at none, this part of the line is told and no bar.

Line 1, the two lights and the kept ones in line 2, line 4 and line 11 stand word for word. Line 6 was asked in Gate 0 and is
met.

### The eye carries more, so its cards are harder

> **16 cards for the scarab**, all else as on the page: the candidate twice, the final twice, the three hard patches, the weak one,
> five clean places, and three new plants at the crumb's place:
> - **the coin**: the final with E 16 steps lighter in all colours, with E's own soft edge;
> - **the ring**: the final with 8 steps added in a ring of 4 px round E;
> - **the leftover**: O in A, with the final laid over K shrunk by 2 px, its edge a blur of 1.5 px.
>
> One of the three is turned over, by lot. All are made and hashed before W.
>
> **A second question**, for a shot holds the thing and its shadow too, so the first cannot find them: *Is anything left of
> the loose thing, or of its shadow, inside the marks? Say what and where, or "nothing".*
>
> **A reader counts** if he names all three hard patches, the coin and the leftover, each at its place, and something at no more
> than 1 of the 5 clean cards, by either question. What he says of the ring and of the weak patch is told. If neither
> names the ring, the page says that a soft seam of 8 steps would not have been seen by anybody.
>
> **The candidate ends** if one of the two names on it an edge, a patch, a cut, a line or a ring, or, to the second question,
> anything left of the thing or its shadow. It ends if one calls a light missing that lies where E is 0. A light missing under E is told and ends
> nothing.

### Four steps, then S1

> 1. These words stand on the page and in `checks.py` and `tries.py`. The mask files, the three plants and the programs are hashed
>    and committed.
> 2. The must-fails that are new or whose masks changed are run on the final and on O: line 3 with P, line 5 (a) to (c), line 7
>    (the final is darker at both lights), line 12.
> 3. Two controls of the maker of W, by the very path that S1 takes. **E = 1 in all of A gives the final, 0 px off. E = 0 in all
>    of A gives O, 0 px off.** Both over the whole picture.
> 4. If all of this holds, W may be made without asking me again. If one thing fails, there is no candidate in this round. Nothing
>    is mended.
>
> Then S1; and S3 only if S1 misses a line. If S1 ends at the readers, S3 is not shown to them. The numbers of each try come to the
> reader before a card is made. If both miss, the final stays as it is.

### What was fixed before W

MEASURED, `first-use/checks.py plants` and `steps`, `first-use/cards.py made`. No W and no candidate exists.

| File, in `first-use/` | sha256, the first 16 |
| --- | --- |
| `scarab-masks.npz`: H, A, K, P, the discs, R, and E for S1 and for S3; `corner` is the x, y of the file | d2860641a01e4c10 |
| `scarab-foot-and-shadow.png`: P alone, to look at, 541 px | b8eb81c2ba66f0f5 |
| `scarab-plants.npz`: the coin, the ring, the leftover, in 16 bits | 2f5e5a2e62bde026 |
| `opening.py` | 068b3424e38a85ab |
| `open-scarab.py` | 2e032787c2641c01 |
| `checks.py` | e55870e2fa3d4e58 |
| `tries.py` | b64118e8273cbb3e |
| `cards.py` | 7c8738095dd57dd4 |

The maker of W, the tries, the lines and the cards ask first whether the masks are those of the file, and end if not.

| | |
| --- | --- |
| px | H 4,971, A 5,795, K 1,613, P 541. E is over 0 on 3,457 px for S1 and on 3,994 for S3, never outside A and never within 3 px of a light |
| Line 3 with P, 540 px asked | the final 0 in 100; **O 100 in 100, fails as asked** |
| Line 5 (a), (b), (c), K and P | **named, by 1,416, 48 and 965 sides that touch**; line 4 names all three too. The final: 0 |
| Line 7 on the final, beside K and P | **8 things, a darker one at each of the two lights: fails as asked.** In K and P it names 10, which carry no weight |
| Line 2, the ten other lights | **none lies where E is over 0**, for S1 or for S3: all ten are asked. The final stands at .93 to 1.23 of O at every one, and at .8003 or more of the lower shot at the seven, so it fails at none, and **this part of the line is told and is no bar** |
| The lots of the cards | clean places of seed 46, 170 px or more from the crumb. Hard patches 51.5, 72.2 and 22.1 steps off, the weak one 10.0. Turned over: the ring, the third hard patch, the first clean card, and the second showing of the candidate and of the final |

Each picture of a card, but for the candidate, by the first 16 of its hash (`cards.py made`):

final 69638ea27216adec; final, turned 834a491d3288539c; hard patch 1, 51.5 off 9ec2d946ad48b669; hard
patch 2, 72.2 off 43212bd40cf17a35; hard patch 3, 22.1 off, turned e770edf22bac52d2; weak patch, 10.0
off 5b0ce0f207921e0e; clean 1, turned 99ab0db8019a9759; clean 2 3f8b5dba9759681d; clean 3
169a0491b5462948; clean 4 b398d027fa9fd9ec; clean 5 c46e84c7b2b33232; coin f1e266b1aef00e5c; ring,
turned e40347f054baa558; leftover ee61c033a7ab0a72

### What the four steps gave

MEASURED, with the programs of the table above, at 925a0155e, before W.

| Step | |
| --- | --- |
| 1. Words, masks, plants, programs | committed at 925a0155e |
| 2. The must-fails | above; and line 12: one px of the light changed by 1 in 100, in A and outside it, is named each time |
| 3. E = 1 in all of A (`open-scarab.py SCRATCH look all`) | **the final, 0 px off** of 57,930,048; W edd42aba82a248d7 |
| 3. E = 0 in all of A (`look none`) | **O, 0 px off** of 57,930,048; W df0d0c6d078cacca. So no mend of the finish touches this place |
| Line 12 on the light of both controls | 0 px outside A, 0 px off in A. Met |
| 4. | **all of it holds: W may be made** |

## After S1: the round is closed (the reader, at ada6887d7)

Read: the README and the programs at 13efdeef6, and the red test at fe650d8ab. The numbers of S1 are the author's. I
measured one thing myself, on the author's drawing `see4` (8 bits, the final and O at the place) and on no other picture.

**The round for the scarab ends here. S1 is missed, S3 is not made, the final stays.** No line was wrong enough to
save S1. Line 5 did what it is there for.

**The rim fault is one that my review of the call did not find.** It is on main. I had asked whether px *outside* a part stay, and never
whether half of a light leaves half of what was there.

### Why no S3, not even as a try that is no candidate

Through the call it misses line 2 for a known reason, and its rim would trouble lines 4 and 5 as well. It would cost a run of the
look and answer whether a *wider* E is better. The next round should not ask that at all. What was wrong with this
picture is two lights, and S1 gave back some 3,000 px round them: the skin along the crumb, a light cut by the rim of E, ten small
lights that nobody had missed. That was my ruling as much as the author's plan, and it was too much.

One thing may be told, for it costs no run: S1 put together by the page's formula from the W that is there, held against lines 2, 4
and 5. It tests the sentence "mending the call alone would not save S1", which is DERIVED so far. It is no candidate, it
is shown to nobody, and no bar is moved by it.

### Can the merge's light meet the old fill at all, without new skin?

**Where the two are the same skin, yes.** Over a soft edge of 1.5 px at most 27 in 100 of the difference falls between two px that touch.
Line 5 begins at 10 steps, so it speaks only where the two differ by some 38 steps or more. (DERIVED) That is no
seam between skin and skin. There something else is cut: a rest of the crumb, or a light. Round the two lights it looks better:

| Distance from the nearer light | O less the final, middle px, red, green, blue | 90 px of 100 are within |
| --- | --- | --- |
| 5 px | -13, 1, 37 | 50 steps |
| 7 px | -4, 2, 15 | 37 |
| **9 px** | **1, -1, 1** | 38 |
| 10 px | 0, -.5, 0 | 42 |

(MEASURED on the drawing, 3 px or more from the outline of foot and shadow.) From 9 px on the two agree in the middle px. The blue nearer
in is the light's own fringe. The tenth that differs by up to 40 is not explained: a rest of shadow, or grain. So it can work and is not sure to.

### The next round: one try, and then an end

> **N1. The two lights alone.** Weight 1 within 7 px of the middle of either light, falling smoothly to 0 at 11 px, and
> multiplied by 1 less the soft mask of K and P. The merge's light comes in by that weight, before the look. A is where the weight
> is over 0, grown by 3 for the ramp R. Everything else in the old fill stays. No other light is given back, and none is
> asked. **There is no second try.** If N1 misses a line or ends at the readers, the record says: *the two lights
> cannot be brought back by these means without a fault that shows; the final stays.* Crumb 5 is then closed.
>
> The lines are those that stood at the end of this round, with these changes:
> - **Before any real picture: the formula, px for px.** On made skin with small lights, `old + m * (light - old)` under a mask with
>   quarters, one with a blur of 1.5 px, and a hard one, by `given` and by `other`: 0 px off by over 1 of 65535, under the rim as
>   well. Must fail: the call as it is on main.
> - **On the real picture, before any other line:** the candidate against the same formula, by code that does not use the call. Line 12
>   asked this of the light under W. It must be asked of the file that comes out as well.
> - **A sentence of the call stops the try.** The call had said that smooth light without any detail stands there, and nobody was
>   bound to listen. Any sentence that the page does not name beforehand is a miss.
> - **No light is cut.** Every light that stands 20 steps or more in both shots lies with all px within 3 px of its middle where the weight is 0, or
>   where it is 1. Asked of the mask, before W.
> - **Line 2:** the two lights as before; the two kept ones at .9 to 1.1 of the final; the ten others are not asked.
> - **Line 4, the second clause.** "With no more sides" counted 16 against 15 as a fault. It becomes: the sides that lie over 2 px from every
>   side the final has there form no chain of 8. This is changed after a look, and the page says so. It must fail on a plant: an edge
>   that the final has, made longer by 8 sides.
> - **Line 5 and its 8 sides stay.** So do lines 1, 3, 7 beside K and P, 11 and 12, and the 16 cards. The coin, the ring and the leftover are
>   made again for the new, smaller place.
>
> Lines, masks and plants come to the reader once more before W. What was seen in this round is written on that page: S1, its misses, and the table
> above.

The S1 file is shown to no reader of the next round, and nobody who has read this page can be one.
