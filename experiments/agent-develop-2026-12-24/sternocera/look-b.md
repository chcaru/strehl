# B-deep as a program for another dark jewel beetle

**The look.** Black lacquer: the skin falls to near black, the colour that is left stands pure, the mirrors
keep their relief, the outline can be followed against a ground of exactly 0, the cut end sinks.

**Its difference from B.** B is the same program with the skin printed about two and a half times as light
(median L* 17.8 against 7.3), less colour at the same lightness, no light along the rim, a steeper sink at
the cut end, and the merge's faults left as they were. `SHOWPIECE` in `code/hand.py` is B, `SHOWPIECE_DEEP` is B-deep.

**Entry point.** Copy `code/` to a scratch folder, put that folder's path into `where.py`, `see.py` and
`hand_over.py`, then `python make.py MASTER.tiff NAME`. The pictures come to `out/NAME/`. It wants a linear float
master of 9504 x 6336, lying on its side as this one, with 1.0 = 14,848 DN. For B-deep alone run
`prepare.py MASTER.tiff NAME`, then with `MASTER=NAME` set `clean.py`, `mend.py`, `grade.py deep OUT.tiff`
and `hand_over.py`. To try places first: `grade.py deep OUT.png x,y+x,y 400`.

| Belongs to the look: keep | Value in B-deep (B) |
| --- | --- |
| `T`, level of a part to level shown, stops | 3 to 1.8, 7 to 5.45, 11 to 8.55, 14 to 10.55 (3.2, 6.7, 9.4, 11.1) |
| `tone`, stops to L* | the same in both |
| `sat`, `satlow`, `cnoise`: colour, colour in the dark, trust in a pixel's own colour | 1.75, .75, 20 (1.6, .5, 50) |
| `form`, `relief`, `spark`, `deep`: shapes, relief inside mirrors, bright and dark grains | 1.25, 1.3, .5, .45 (same) |
| `white`: how far the brightest light fades to white | 84 to 98, .75 (same) |
| `sink`, `quiet`, `calm`: stops, and how much of points and shapes goes along | 1.5, .9, .75 (2.6, .75, none) |
| `rim`: stops, reach in quarter-size pixels | .8, 14 (none) |

| Belongs to this animal: set again | Where |
| --- | --- |
| The outline: `ADD`, `CUT`, `GAP_*`, `AT_*`, `JOIN` | `hand.py`; look at `mask-proof.png` first |
| Every dust place: `S`, `C`, `G`, `GP`, `F`, `DEEP_*` | `hand.py`; start with empty lists |
| `SHIELD`, `SHIELD_ALL`, `HEAD`; the ovals of `dodge`; the rows of `sink`; `leg` | `hand.py` |
| Where legs may lie, and that they are orange | `limbs()` in `showpiece.py` |
| `mirror` (8.5, 11) and the left column of `T` | log2(DN + 3) of this exposure |
| The patch finder's levels in DN; use it only where the merge shows such patches | `mend.py` |

**First step on another animal.** Here the light on the animal has its median at 35 DN and its 99th percentile at
3,300 DN. If the other's lie elsewhere, move the left column of `T` and `mirror` by the difference in stops. Then
judge the mirrors, then the skin, then the outline. Empty the lists before the first run: an old place on a
new animal is a false repair. UNVERIFIED: the program has been run on this animal only.
