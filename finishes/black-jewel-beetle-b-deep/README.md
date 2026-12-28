# The black jewel beetle, B-deep

![the chosen picture](preview.jpg)

**It is for this one animal.** The programs hold its places. One call makes the chosen picture again
from its merge, every pixel the same:

```python
from bench import *                # BENCH_STORE a folder with 17 GB of room
remake('black-jewel-beetle-b-deep', on=stack('PATH OF THE MERGE, master.tiff'), out='again.tif')
```

`python scripts/finishes.py black-jewel-beetle-b-deep` prints the rows. On another merge of this animal
it asks before it writes: [how to answer](../README.md).

## No light of the chosen picture is kept in it

It is a recipe and not a picture. Nothing in the finished file comes out of a kept picture: every pixel
is made from the light of the merge that you hand over. What is kept is of three kinds.

- **Places** that a hand typed: 31 strokes and crumbs, 8 cuts at the outline, 4 fields of loose grains,
  the shape of the shield, the shape of the animal where its rim is too dark to find, 7 spots of light.
- **Maps**, which say where and never what: the outline, what was filled or covered, where a green patch
  was toned, which parts are legs, and `unlike.png`, the covers of a first run that did not look like
  the skin round them.
- **Light to compare with**, in `chosen/round-the-fills.npz`: what lay under and round each fill, and
  what each fill copied. It is held against the new merge and never laid into a picture.

| Of the animal | share | |
| --- | --- | --- |
| filled by hand, 31 places | 0.36 % | drawn: light from beside each place |
| loose grains covered, by rule in 4 fields | 0.74 % | drawn: skin from beside each grain |
| green patches toned, by rule on the shield | 4.6 % | their own fine detail stays |
| the look | all | a tone and a colour of its own, not Develop's |

## On another merge

The first merge is held by the hand's own rules, as the picture was chosen. On another one the maps of
the chosen picture hold as well, because on the first other merge the rules did three things that
nobody wanted:

- A grain is covered only where the chosen picture covers one. A new grain stays, and nobody is asked.
- A patch that was toned before is toned again with less asked of it, and only ever made darker. Where
  this merge has a patch of its own the rule tones it too; the line of the row says how many.
- The legs are guessed from their colour, and the look lays them darker. The guess can flip for a whole
  piece. So `leg x,y` is asked for each piece where this merge's guess differs from the chosen map.
  `let`: this merge's own guess. `take`: the chosen map.

Further `cut x,y`: what lies where a hand cut the outline is not what lay there.

**Two rows are for another merge alone.** On the chosen one they are left out, and their line in the
record says so. Each looks first whether its fault is there, and changes nothing where it is not.

- `fill of a newer merge`: a ragged green patch about 16 px wide at 2590,4091. No source is kept for it,
  so the row looks for one by itself. On the newest merge that is skin 325 px away. It is made up, as
  every fill is, and no shot is kept there to judge it.
- `pink of a newer merge`: grains in a pit at 5272,3960 that came out pink. Their light and fine detail
  are the newer merge's, and their smooth colour comes from the pale grains near by. They are still
  greener than the shots: green 1.18, where the shots have 1.02 to 1.07 and 1 is grey.

**What it cannot do.** It mends no other fault that a newer merge brings, and it names none: what lies
inside the animal is asked about only at the fills, their sources, the cuts and the legs.

## The programs

They are as they ran for the chosen picture, but split along the rows, and no pixel differs:

- `shape.py` was `mask.py` and `mask2.py`; `fills.py` and `covers.py` were `clean.py`; `fills.py` and
  `patches.py` were `mend.py`; `legs.py` and `look.py` were `showpiece.py`, `deep.py` and
  `hand_over.py`.
- `pink.py`, and turn 3 of `fills.py`, are new: they are the two rows for another merge.
- `marks.py` turns the places of `hand.py` into masks and gives each its name.
- `grains.py` keeps less in memory, so that the row stays under 2.5 GB.
- `unlike.png` was made by a first run of older programs, which laid the covers, made the finished
  picture and measured each cover in it. That run is not among the rows. The map stands for it.
- `hand.py` has the numbers of this look only. The other looks were not chosen.

The records of the work: `experiments/quality-fixes-2026-12-18/qf-refinish.md`, and for the newer merge
`qf-curefinals.md` beside it.
