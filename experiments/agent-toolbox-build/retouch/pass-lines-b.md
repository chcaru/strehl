# The first use on finished pictures: lines, fixed before a candidate exists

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
  4 px, with the same edge. Outside E and in A stands O, at full weight: O and the final are one where F ends.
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

## Lines for each candidate, by number

1. **Outside.** Outside A **0 px** differ from the final, in all three colours of 16 bits, counted from the
   two TIFFs. Size, depth and colour profile are the same. Must fail: one px outside A changed by 1 of 65535.
2. **The lights.** Scarab: each of the two lights stands at .8 or more of the lower shot in green, and in every
   other colour in which both shots stand 20 steps or more. Within 3 px of its middle the candidate is O, 0 off.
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
   itself; if it does not, the number goes back to the reader before a candidate exists.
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
   fill, and the rim of H) the light is averaged in bands of 3 px, four on each side, over each quarter of the
   border, without px within 6 px of a listed light. The value is the greatest step between two bands that
   touch, in the worst colour. The same borders laid at 20 clean places of the final (seed 44, 100 to 400 px
   away, off every fill, mend and off A) give the bar: the second highest of their 20 values. The candidate
   stands at the bar or under it. Must fail: 8 steps added in a ring of 4 px round K.
10. **Skin and no smear.** In the px that were drawn, 3 px in from their rim, the spread of the light less its
    blur of 2 px, in green, over the same in the ring of 10 to 30 px round A. It lies between .7 of the lowest
    and 1.4 of the highest of the same 20 places. Must fail: the calm light laid on K.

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

## How many tries

At most **three for each picture**, in this order. Each is counted and told, also the bad ones. The first
that meets lines 1 to 7, 9 and 10 goes to the readers, and no other. Its numbers go to the reader first.

- **Scarab.** S1: O's light comes back outside E, and the old fill stays on E. S2: the same, and E is filled
  anew from skin that is not in A. S3: S1 with the wide form of E.
- **Beetle.** O's light comes back outside E, which brings back the skin that the fill took with the fibre, and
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
