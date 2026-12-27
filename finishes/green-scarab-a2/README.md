# The green scarab, A2

![the chosen picture](preview.jpg)

**It is for this one animal.** The programs hold its places. One call makes the chosen picture again
from its merge, every pixel the same:

```python
from bench import *
remake('green-scarab-a2', on=stack('PATH OF THE MERGE, master.tiff'), out='again.tif')
```

`python scripts/finishes.py green-scarab-a2` prints the rows, and each crumb and hair with its name. On
another merge of this animal it asks before it writes: [how to answer](../README.md).

## What a hand did

Ten crumbs are filled with light from beside them (marked drawn). Fifteen places that the finder also
took for crumbs were typed as the animal's own, `DUST_LEAVE` in `hands.py`. The wing cases, both eyes
and the fringe of the collar are closed to the finder. Four fine hairs are given back by their own
light, and one faint stain is dropped: a rule found those, and no hand. The tone is the finish's own
and not Develop's, so no settings file can say it.

## The programs

They are as they ran for the chosen picture, and they are not tidied. Four things differ, and no pixel:

- `place.py` takes the work folder from `remake`, where a path stood, and counts large arrays in pieces.
- `hairs.py` no longer loads a guard of memory from outside the repository. `remake` sets it for all.
- `dust.py` writes down where each fill came from, and takes the source of the chosen picture for it.
- Empty lines at the ends of files are gone.

`make.py`, `form.py`, `light.py` and `finals.py` also hold the versions A1, A3, B and C, which were not
chosen. Nothing calls them here.

The record of the work: `experiments/quality-fixes-2026-12-18/qf-curefinals.md`.
