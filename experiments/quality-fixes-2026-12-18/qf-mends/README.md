# The green scarab's worst lost places, mended by the bench's new calls

A candidate of the green scarab: the newer final with 195 places beside glints and the roots of 2
hairs merged anew, from the few shots that are sharp there, inside the three windows of its shots
that were kept. For this photograph only, not timed, not cleared. The pass lines were committed
before any run, in [pass-lines.md](pass-lines.md). Of the lines 0 to 4, which were measured, 1, 2 and 4 failed
as they are written. Everything below was run and read by the author, and nobody has reviewed it.

![Three of the mends at three times: the sharp shot, the newer final, the candidate](three-mends.jpg)

## Which picture it is laid on

On the newer final, and not on the candidate without the grid. That candidate has costs of its own
and is not chosen yet, and on it nobody could tell what a mend did from what the other change did. 2
of the 197 mends touch px that the candidate without the grid changes too: 4420,4852 and 3668,2592
(MEASURED, `pack.py`). x, y here are px of the upright merge.

## What the windows cover

MEASURED, `python -B base.py`: they hold 54.7 % of the animal. `lost` judges nothing within 500 px
of a cut edge, so 23.7 % of the animal was searched. The merge that the newer final is a mix of was
folded again in each window and mixed by the same mask. It parts from the kept one by under 0.0018
of the root of the light at 99 px of 100. The finish over it gives the newer final's file to the
pixel: 0 px differ.

## The mends

MEASURED, `python -B mend.py <one|two|three> first|second|chosen`:

| Window | Places that `lost` names | Looked at | Refused | Mended | Lost cells before, after |
| --- | --- | --- | --- | --- | --- |
| one | 326 | 49 | 9 | 40 | 919, 510 |
| two | 946 | 80 | 2 | 78, and 2 roots of hairs | 2,607, 1,755 |
| three | 1,252 | 81 | 4 | 77 | 3,501, 2,622 |

The 15 that were refused, each with its reason, stand in [choose.py](choose.py). Ten were asked as
lines, and there the plane that `lost` names is a blurred disc. Three show next to no difference.
One gains no more than the grain gives. One lays a blur over the skin behind a glint. After the
mends `lost` still names 1,883 places, most of them weaker.

In the merge the glints themselves were torn. In the finished file the layer over the glints had put
most of them right already. So what the finished picture gains is mostly the skin beside the glints:
rings, smears and dull patches go, and fine lines come back.

Hairs: `lost` does not say which of its places is a hair. `hairs.py` asks for grey lines by itself.
Of the 102 lines that it drew in the three windows, the author's eye found two real losses, both the
last px of a hair before the flank.

## The pass lines

| Line | Result | Figure |
| --- | --- | --- |
| 0, enough to work on | PASSED | 23.7 % of the animal is judged, 5 % were asked |
| 1, every mend nearer the sharp shot | **FAILED** | q is 0.60 to 0.99, and 64 of 197 are at 0.90 or less |
| 2, nothing else moves | **FAILED** | 5,044 px beside the parts move by over half a step, 6.4 at the most. Over 100 px away none moves |
| 3, the ground stays black | PASSED | 0 px of 39,377,547 |
| 4, no light is lost | **FAILED** | 50 lights fell, and 31 of them are in the shots by the rule |
| 4, no hair is lost | **FAILED** | 11 cells keep under half of what they kept before |
| 5, the blind reading | not run | the pairs are made |

MEASURED, `python -B check.py nearer still lights cells`. What each failure is:

- **Line 1.** Its controls did fail, as they must: twelve planes away 197 of 197 over 0.90, blurred
  by 2 px 197 of 197, and the five places at which the author's eye had written down a disc over
  sharp drawing 1.04 to 3.29. But the shot was laid in without the layer over the glints and the
  restoration, which both pictures have. That lack is most of the distance on both sides. A second
  figure was written down before it was run, with the shot through those two steps as well: q is
  0.18 to 0.83, middle 0.43, 197 of 197 at 0.90 or less. The controls fail there too: 1.13 or more,
  1.19 or more, and 1.28 or more at the five discs. Two other blurred mends, over ground without
  drawing, are at 4.3 and 17. The line stays failed.
- **Line 2.** The look at the end of the finish reads round each px, so it moves px up to 48 px from
  a part. Nothing was done about it. The line was written too tight for this finish.
- **Line 4, lights.** The search found 20 of 20 lights that were wiped by hand. In the first
  candidate 55 had fallen, 36 of them in the shots. Five were real by the author's eye: sharp in a
  shot of another depth. Four small discs were taken out of the mends there, by hand, and the
  candidate was made again. Of the 50 that are left each was looked at beside its shot: they are
  pieces of rings and smears. The rule calls 31 of them real, for the shot that is sharpest at such
  a px is often one with a blurred disc over it, and its rim is a light too.
- **Line 4, hairs.** The author looked at all eleven cells. By that eye, in ten the drawing that is
  said to be lost is the rim of a disc in a plane where the glint is blurred. One went from just
  over a half to 0.498.

Told besides (MEASURED, `check.py seams`): along the edges of the parts the light climbs by 19.27
steps a px before and 19.45 after, and by 20.12 in the shots, so no seam is seen in the middle of
them; the worst part gains 1.46. In the merge the gain was at least 7.3 times the shot's grain at
every mend. The Python programs ran under a guard of 6 GB; the memory of the engine was not read. No
timing was taken.

## Where the bench did not carry the work

- No call says which windows of a stack are kept. They were found by hand, in the store of another
  lane, and the two stores named for it held none. No call tells how much of the animal they cover.
- A finished picture that is a mix of two merges: the mix was folded and mixed again by hand.
- `lost` gives no picture of its places. The sheets with shot, before and after were drawn by hand,
  and without them the mend that blurs the skin behind a glint would have gone into the picture.
- Nothing holds a mend against a sharp shot that is chosen without asking the mend. Nothing finds
  hairs among the lost places. Nothing searches two finished pictures for small lights that fell.
- `through` lays a single shot in without the layer over the glints and the restoration, and says so
  in its help. As the measure of a finished picture that misleads: see line 1. `finish(w,
  light=...)` over a merge with the shot laid in it does what was wanted.
- `through` throws away the TIFF and the two JPG files that the finish wrote. They were caught by
  hand.
- `lost` counts the rim of a blurred disc as drawing that a mend takes away.
- `judge` took the two finished pictures and the windows as they are, and made all the pairs.
- `fold(w, inside=lost)` spared what the merge had held only while it was given the answer itself; a
  list of its places loses that, without a word.

908 lines of Python were written by hand here, against ten bench calls: `window`, `lost`, `fold`,
`finish`, `stack`, `through`, `judge`, and `render.held`, `.only` and `.lay`. The first result that
a reviewer can repeat, the cover of the windows, stood 7 minutes after the start.

## Files

| File | What it does |
| --- | --- |
| [setup.py](setup.py) | the guard, the windows, the two merges and their mix |
| [base.py](base.py) | the cover, and the merge of the newer final in each window |
| [mend.py](mend.py) | names, mends, measures in the merge, draws the sheets |
| [hairs.py](hairs.py) | asks for grey lines that the merge lost |
| [choose.py](choose.py) | what was kept, refused and held back, and what the eye wrote down first |
| [picture.py](picture.py) | the candidate, the shots and the controls through the finish |
| [check.py](check.py) | the pass lines |
| [show.py](show.py) | the pairs for a blind reader, and the sheet |
| [pack.py](pack.py) | the candidate's folder and its record |

The scripts need the kept windows and the files of the newer final, which are not in this
repository.
