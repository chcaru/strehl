# Depth steps: the measure, written before any picture was looked at

Numbers of the fine structure over the planes were read first (widths of a peak in planes), no picture.

## Part 1, the kept windows: the merge against the plane that is sharp there

Everything is read as shown: linear light through one plain sRGB curve, 0 to 255 (`mat.show`).

- **Own plane.** For each pixel the plane k* with the most fine structure of green (what a blur of 2 px takes
  away, squared, over the plane's own noise, gathered with a blur of 5 px). A pixel is sure when that evidence is
  over 10. Noise alone gives about 1.
- **At a depth step.** In the 129 px square round the pixel at least 200 sure pixels have an own plane that lies
  three depths of field or more away. A depth of field is the middle width of the peaks at half height: 4
  planes for the beetle, 9 for the scarab, 7 for the dragonfly. So the step is 12, 27 and 21 planes.
- **L, lost.** Detail is the light between a blur of 1 px and one of 4 px. The merge's share g of the own
  plane's detail is its projection on it, gathered with a blur of 8 px. Flagged: the plane's detail is 6 of 255
  or more (rms, visible) and g is under 0.4.
- **V, veil.** The light in a blur of 6 px, mean of the three colours, minus the SMALLEST such light of the
  planes within one depth of field of k*. That takes the light that the near part's blur lays there in the shots
  too. Flagged: 25 of 255 or more, the limit that earlier reviews used for veils.
- **X, foreign or doubled drawing.** The merge's detail that the own plane does not have, 12 of 255 or more,
  while the merge's detail and the plane's are alike by less than 0.5.
- **A place** is a joined patch of 100 px or more with one flag. Rank: its px times the mean excess over the
  limit. Places under 300 px from the cut edge are dropped.
- **Step or no step.** A place counts for this class if half its px are at a step. The same rate is given for
  all other sure pixels: if it is no higher at steps, the depth step is not the cause.
- **Whose fault.** The same is read on the window without the glint layer. A place that is gone there is the
  layer's, which is known. The share of a place's px at the darkest value of all planes tells the clamp's fills,
  which are known too.

What fools it:

- A hair's blurred rim can carry more "fine structure" than the smooth skin behind. Then k* is a blurred plane
  and L is called falsely (too many L). The single shot beside the merge shows it.
- Glints that move from plane to plane, and the sharpening of the finish: too many X.
- A lamp that brightened between shots: a V all over, not at steps only.
- Next to a near edge the edge itself owns the pixels (5 to 10 px), so what is lost there is missed (too few).
- Two planes that each hold half of the detail are not seen: too few.

Controls. Clean: the picture put together from the planes k* + 1 stands in for the merge. It must give almost no
places. Made: twelve faults of each kind, laid on the merge at steps at places drawn by lot that are not flagged:
the detail wiped with a blur of 6 px, 40 of 255 laid on, a copy of the place moved by (7, 5) px at 0.7. They must
be found.

## Part 2, the whole masters: no planes there

The depth maps (cells of 16 px) give the steps of the whole picture, with the same three depths of field. For each
cell within 4 cells of a step: its detail against the middle detail of the cells of its own depth 5 to 12 cells
off that lie at no step. Flagged: that middle is 6 of 255 or more and the cell has under a third of it. Joined
cells make a place, two cells at least, ranked by cells times the detail missing. This cannot tell lost detail from an animal's smooth
part. So it is first read inside the windows, where part 1 holds the truth, and its hits there are given.
