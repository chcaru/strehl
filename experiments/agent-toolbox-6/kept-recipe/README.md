# The glint mix from data, by the engine alone

The prototype of [the kept recipe](../../../docs/proposals/2026-12-kept-recipe.md), 2026-12-27. The
question and the lines: [pass-lines.md](pass-lines.md), committed as `f485a4bea` before anything ran.

**Verdict.** Today's Strehl makes the mix from one data file with no Python and no build. By eye it is
the same picture. **Line 1 failed** (most 36, allowed 16, of 65,535). Line 2 failed as Strehl is, and
held once both sides had one colour limit.

## What ran

- Program: main `6fb285dc6`, SHA-256 `5ab563decc18…`. `strehl develop`, plain settings, 16-bit sRGB
  TIFF.
- Masters, only read: the pit cure `b0a11048…`, the one-exposure merge `5841a434…`, the trial's mix
  `39bf44c7…`. A cut of 2,048 x 2,048 px, rows from 2816, columns from 6528, in the file as it lies.
- `make.py` (Python, once) → `engine.sh` (an empty environment, no Python on the path) → `hold.py`.
  `why.py`, and its line in `engine.sh`, were
  written after the run, as a diagnosis. `look.py` cuts the picture below.
- `make.py` reads the lane's rule and hand list from branch `impl/qf-scarabglints`,
  `experiments/quality-fixes-2026-12-18/qf-scarabglints/mask.py` and `hand.py`, saved with `git show` as
  `mask_theirs.py` and `hand_theirs.py` in the scratch folder. All paths are this PC's.

## Results, all MEASURED

- **Line 0 holds.** The mask and mix made again equal the trial's cut: 0 of 12,582,912 values differ.
- Mask: 41,954 px, 1.00 % of the cut. The data file: 6,292,179 bytes.

Differences from Python's picture, largest of the three colours, in steps of 65,535:

| Arm | Limit | Most, mask | 99 %, mask | Px over 16 | Most, outside | Px that differ outside |
| --- | --- | --- | --- | --- | --- | --- |
| kept | each its own | 103 | 40.0 | 5,006 | 113 | 698,633 |
| no layer | each its own | 56,869 | 26,858.4 | 29,529 | 113 | 698,633 |
| moved 8 px | each its own | 64,332 | 55,831.6 | 34,882 | 47,385 | 700,854 |
| 1 % brighter | each its own | 239 | 235.0 | 24,424 | 113 | 698,633 |
| **kept** | **one for both** | **36** | **13.0** | **106** | **0** | **0** |
| no layer | one for both | 56,869 | 26,853.3 | 28,564 | 0 | 0 |
| moved 8 px | one for both | 64,332 | 55,831.6 | 34,266 | 47,385 | 6,660 |
| 1 % brighter | one for both | 239 | 235.0 | 22,967 | 0 | 0 |

One byte changed, file missing, made for another size: exit 1, a plain sentence, no picture, in both
runs. As 8 bits, the kept picture with one limit differs at 724 px, by one step.

**The limit.** Python's mix measures 1.5113523 (`3fc173fe`). The cure with the layer measures 1.50694
(`3fc0e369`), the same as the cure alone: Develop measures it before the layers are laid.

**The rounding** (after the run). Python's mix was made again with the file's own rounding in it:

| Rounded | Most from the engine's picture | Most from Python's |
| --- | --- | --- |
| light and mask | 1 | 36 |
| light only | 5 | 36 |
| mask only | 36 | **1** |

So the file's 16 bits for light are the whole cause. The 106 px are dark (the middle one 0.005 of
white in its darkest colour) and share a tile with a glint of 7.9 to 11.9 times white.

**For the whole mix** (DERIVED from the trial's mask): 143 of 950 tiles are touched, so such a layer
would hold 75 MB. A 16-bit mask alone would hold a quarter of that.

![The pit cure, Python's mix, the engine's, their difference](look.png)

Native, 300 px each, row 108, column 0 of the cut, where the two differ most. Left to right: the pit
cure alone; Python's mix; the engine's from data; the difference of the last two, enlarged 257 times.

## After an independent reading

An independent reader ran it again: line 0, the data file's hash and six pictures came out the same. Its
own runs, all MEASURED by it, with one colour limit for both sides:

- **Three layers in place of one**, sorted by brightness, meet line 1 with no build: most 15, none over
  16. Two layers: 18, 3 px. The splits were chosen after the failure, so the verdict above stands.
- **Near the look A2 the same file misses by more:** most 138, 4,689 px over 16.
- **Data made on one merge is laid on another**, exit 0, without a word.
- The developed picture's record does name the colour limit where the master has a record. The cut has
  none.

The run began from two finished merges, and the data file holds the finished light of the second one.

## Written by hand, because no bench call did it

1. Cutting one place out of a master and writing it as a master that `develop` accepts.
2. The mask's rule and hand list, fetched from another branch.
3. A layer's file and its settings outside a photograph's history: the bench's private `_write_layer`.
4. Starting the engine with an empty environment, and reading its limit out of the log.
5. Holding two developed pictures against each other by a line, inside and outside a mask.
6. Reading a layer's file back (`why.py`).
7. Waiting for a turn on the card for a plain `develop`.

Points 1 and 3 to 5 are what `settle` would do.

## Not shown

A whole picture, a run from the shots, A2's look, another animal, another card. Nothing was timed.
