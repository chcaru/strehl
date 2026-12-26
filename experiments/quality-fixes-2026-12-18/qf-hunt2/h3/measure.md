# h3: steps, boxes and grids. The measure, written before any picture was looked at

All three counts run on each colour channel by itself, in codes of the 8 bit sRGB curve kept as
fractions (linear masters through the plain sRGB curve, chosen pictures and `seen` as they are). A code
is about what a person sees as one small step; 4 to 5 codes over 8 px is the least a person finds at
full size.

## S. Straight steps

A gap lies between two px of a row. In each row a gap passes when

- the three gaps round it together change by 5 codes or more;
- its own change is the largest of the five gaps round it, of the same sign, and at least half of those
  three;
- it is a step and not a line: the mean of px 2 to 4 beyond it on one side less that on the other keeps
  0.6 or more of the change.

A run is 8 or more rows one after another that pass at the same gap with the same sign. The same is done
along columns. A run is **cornered** when a run of the other direction has an end within 2 px of one of
its ends.

- **Rank:** length (at most 32) times mean change (at most 60 codes), doubled when cornered.
- **Why these:** 8 px is one cell of 8 px, the smallest box a person takes for one. An optical edge with
  a blur of 0.7 px or more (sigma) has at most 0.54 of the three gaps in one, and stays on one gap for 8
  rows only if it leans less than 1 in 8.
- **What fools it, upwards:** the animal's own straight upright or level edges (a leg, the edge of a
  scale), and hot px in a row. **Downwards:** steps softened over 4 px or more, steps under 5 codes,
  boxes with round corners.
- **The grid test, its own control:** the count of runs by position modulo 2, 4, 8, 16, 32 and 64. The
  animal knows no grid, so its runs fall on all positions alike. The excess on some positions over the
  median position is the share that the program made, with no eye needed. Pictures with their own frame
  (the chosen green scarab, the second beetle) are folded in master px and in their own px: a grid in
  the first is the engine's, in the second the finishing hand's. A grid counts when a position holds
  over 1.3 times the median position and over 5 times the root of that median more than it.
- **Second control:** one sharp single plane of a kept window, through the same count. It has no merge.

## W. Weave (patterns with a period of 2 or 4 px)

The channel is multiplied by the pattern (stripes across, stripes along, both ways) and blurred by a
Gaussian of 4 px: the strength A of that pattern at each place, in codes (half the swing). The same is
done at four frequencies 1/8 cycle beside it. A place counts when A is 2 codes or more and A squared is
over 25 times the mean of those four. Neighbouring places join into one.

- **Why:** a single px, noise and sharp edges hold all fine frequencies alike (ratio near 1); only a
  true period stands over its neighbours. For noise alone the ratio passes 25 about once in 1000 tries.
- **What fools it, upwards:** a comb of the animal's own at 2 or 4 px (facets, fine hair side by side).
  **Downwards:** a weave under 6 px wide, or beside a very bright glint.
- **Control:** the same at period 16/7 (2.29 px), which no part of the program makes.

## L. Long seams

At each gap the change less the mean of the changes beside it, each cut to 2 codes, is averaged over 64
rows: a border of a tile shows as a gap that stands out in several pieces of 64 rows one below another.
z is the average over its own error. A seam is a gap with z of the same sign over 4 in 4 or more pieces
in a row (256 px). Folded modulo 64, 128 and 256 as well. It sees seams far under one code, so what it
finds is only a find if S or an eye sees it too. Fooled upwards by rows of bad photosites that the
placing kept upright, and by the cut edge of a mask.

## Controls to be run before the pictures

1. Planted in a clean soft made picture (blurred noise, hairs and discs at many angles, edge blur 0.8
   px, noise 0.7 codes): 100 boxes of 8 to 24 px with 6 to 30 codes; 100 weaves of 2 to 6 codes, 16 px
   wide; one seam of 1 code. The places found are counted.
2. The same picture without them: nothing may be flagged but edges within 1 in 8 of upright, and those
   must not favour a position modulo 8.
3. Boxes planted into the real master away from the grid, to give the share found on real skin.

A place is judged only 300 px inside the edge of a window. Finds are ranked for each subject by S (its
rank), then W by A.

## Added after the first scans (the text above is unchanged)

- **Q, the blocks of 2 px** (`quad.py`). S showed a grid of 2 px in every merge, so its size was
  measured straight: in tiles of 16 px, the mean step at the gaps between blocks of 2 px over the mean
  step at the gaps inside them (E / O). Without a grid it is 1. Its control is a placed plane: 1.001,
  1.000 and 1.000. A tile counts as blocky when E is over 1.5 O; the other way round (O over 1.5 E) is
  chance and is printed beside it.
- **W** is computed at every fourth px and not at every px (`scan.py`), for speed. It finds 83 of 96
  planted weaves; the slow form found 88. The strongest places are the same kind in both.
- **The hand** (`hand.py`): steps of a chosen picture that its master does not hold. Its control reads
  the master 40 px aside.
- "Places judged 300 px inside" was kept for the windows' own arrays, not for the whole masters.
