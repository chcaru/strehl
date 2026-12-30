# The first use on finished pictures: lines, fixed before a candidate exists

Two places, candidates only. Nothing replaces a final, and nothing is written beside one. Somebody who did
not build the calls reads this page before a px of a candidate is made. A line that is missed stays missed;
a bar changes only by the reader's word, and the record keeps the old one.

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

- **O**, the open picture: the scarab's final made again without crumb 5, from the same kept files.
- **H**, the hole. Scarab: the px whose light, as the last row of the finish reads it, is not the merge's.
  Beetle: the piece of `chosen/filled.png` at that place.
- **A**, where a candidate may differ from the final. Scarab: H grown by 3 px. Beetle: H grown by 7 px,
  the reach of the old fill's own soft edge (DERIVED from `fills.py`: 1 px and a blur of 1.5).
- **K**, the thing that must stay gone. Scarab: px of H where O stands 25 steps or more over the final in
  all three colours, after a middle of 3 x 3, less 5 px round each of the two lights. Beetle: px of H where
  in both shots the lower of red and green stands 40 steps or more over blue.
- A **step** is one of 255. A **height** is the brightest px within 3 px over the middle one of the ring at 7
  to 11 px, in one colour (`high` in `finished.py`).
- The **calm light** at a px of K: the light round it, carried in from px of the final that are not in A, by
  a blur of 6 px that reads those alone.

## Lines for the scarab's control, before anything else counts

0. The last row run again with nothing changed gives the final, **0 px off**, in the kept array and in the
   TIFF. If not: how many px and where goes to the coordinator, and nothing after it counts. O then differs
   from the final in a set F. H grown by 3 must lie in F. Told: the size of F, how much of it is by over
   one step, and how far from H it reaches, for the last row looks about it.

## Lines for each candidate, by number

| | Line | Must fail, and is run |
| --- | --- | --- |
| 1 | Outside A **0 px** differ from the final, in all three colours of 16 bits, counted from the two TIFFs. Size, depth and colour profile are the same | one px outside A changed by 1 of 65535 |
| 2 | Scarab: each of the two lights stands at **.8 or more** of the lower shot, in green. The third, 1975,1867, and 1964,1890 stand at .9 or more of the final | the final itself: 30 and 21 steps are left |
| 3 | The thing is gone. Scarab: of the px of K at most **2 in 100** lie nearer to O than to the final. Beetle: of the px of K at most 2 in 100 have the lower of red and green 20 steps or more over blue | O itself; a shot laid into the hole |
| 4 | `new_edges(final, candidate, sharp=the sharper shot, planes=both)` names **0 made edges**. None is accepted, for the author is not the person who may. It must find four in five or more of its own hidden blocks, or the line is *not known*, which is not met | line 6 |
| 5 | The same call with the final alone as reference, for the shot steps at the rim of the crumb and of the fibre and so hides an edge there. **Each edge it names stands in both shots too, within 2 px, and lies 4 px or more from K**, or the line is missed | a candidate with K laid back from the shot, its rim cut hard |
| 6 | Three patches of the shape of H, by lot (seed 41) from skin 100 to 250 px away whose middle light is 12 steps or more off, laid hard into the final at H: line 4 names **3 of 3**, and so does line 5 | it is the must-fail of 4 and 5: if one is missed, neither is known |
| 7 | **Nothing of its own.** Final, candidate and shots are blurred by 1.5 px. An own thing is 12 px or more that touch, in A, each over 12 steps lighter than the reference has within 2 px, or darker, in one colour. The reference is both shots (scarab: O too); in K grown by 3 it is the calm light. **Beetle: 0. Scarab: no more than the final has in K, and 0 beside it** | the beetle's final must be named at the stem, the scarab's as darker at the two lights. If it is not, this line sees too little and goes back to the reader |

Told beside them, with no bar: the heights of all 16 lights that the colour lane listed at the crumb, and of
the blue one at 4513,3260; how many px are *moved*, *drawn* and *chosen*; what a shot laid in would have
given at the two lights where O was used.

## How many tries

At most **three for each picture**, in this order. Each is counted and told, also the bad ones. The first
that meets lines 1 to 7 goes to the readers, and no other.

- **Scarab.** S1: O's light comes back where the crumb is not, and the old fill stays on the crumb. S2: the
  same, and the crumb is filled anew from skin that is not in A. S3: S1 or S2 with another edge of the
  crumb.
- **Beetle.** B1: `retouch` covers H and finds its patch alone. B2: the patch is named by hand, or taken
  along a line. B3: smooth light and no patch.

All by calls of the bench. What a call cannot do is written by hand, and is an entry with its lines.

## Line 8, the eye

A folder for each animal, for two fresh readers who know neither the lane nor the question behind it. The
key stays in the lane's scratch, and its hash is told before they start.

- **A card:** the sharper shot on the left, named as the shot, and one picture on the right with no name.
  Above both at full size, 160 px a side; below the same at 3 times, px for px. Marks at the frame show the
  square that is asked about: A with 12 px round it.
- **12 cards**, by lot: the candidate twice; the final twice; the three patches of line 6, one card each; one
  patch more, whose rim is as hard and whose light is right within 6 steps; four places of the final with no
  fill, no mend and two sharp shots, one of them turned over for a second look.
- **The one question:** *Inside the marks, what does the picture on the right have that the shot has not, and
  what is missing? Name every edge, patch, line, spot or light, say where, and whether you see it at full
  size or only at 3 times.* The page says beside it that the shot is noisier, and that one loose thing (a
  cream crumb; a yellow fibre) was taken out on purpose and is no answer.

| The readers' line | |
| --- | --- |
| A reader counts | if he names something at 3 of the 4 patches or more, and at no more than 1 of the 4 clean places. Else he is void, and a new one is asked for |
| The candidate | **neither of the two names an edge, a patch, a cut or a line on it, on either card, at either size.** One such word ends it |
| The scarab's lights | neither calls a light missing on the candidate that both shots have on the skin |
| The beetle's fill | neither names a stem or another thing that the shot has not |
| The final, as must-fail | at least one of the two names the missing lights, or the stem, on one of its cards. If nobody does, the change is not seen by an eye: it is told so, and there is no candidate |

A candidate that fails at the readers is not mended and shown again in this round. What they saw goes into
the record in their words.

## What these lines do not ask

They do not say what lay under the crumb or the fibre: no shot shows it, so a fill there stays *drawn*. They
do not ask whether the change is worth a new final. That is for the person whose pictures they are.
