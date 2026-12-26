# Depth steps: the measure, written before any picture was looked at

Numbers of the fine structure over the planes were read first (widths of a peak in planes), no
picture.

## Part 1, the kept windows: the merge against the plane that is sharp there

Everything is read as shown: linear light through one plain sRGB curve, 0 to 255 (`mat.show`).

- **Own plane.** For each pixel the plane k* with the most fine structure of green (what a blur of 2
  px takes away, squared, over the plane's own noise, gathered with a blur of 5 px). A pixel is sure
  when that evidence is over 10. Noise alone gives about 1.
- **At a depth step.** In the 129 px square round the pixel at least 200 sure pixels have an own
  plane that lies three depths of field or more away. A depth of field is the middle width of the
  peaks at half height: 4 planes for the beetle, 9 for the scarab, 7 for the dragonfly. So the step
  is 12, 27 and 21 planes.
- **L, lost.** Detail is the light between a blur of 1 px and one of 4 px. The merge's share g of
  the own plane's detail is its projection on it, gathered with a blur of 8 px. Flagged: the plane's
  detail is 6 of 255 or more (rms, visible) and g is under 0.4.
- **V, veil.** The light in a blur of 6 px, mean of the three colours, minus the SMALLEST such light
  of the planes within one depth of field of k*. That takes the light that the near part's blur lays
  there in the shots too. Flagged: 25 of 255 or more, the limit that earlier reviews used for veils.
- **X, foreign or doubled drawing.** The merge's detail that the own plane does not have, 12 of 255
  or more, while the merge's detail and the plane's are alike by less than 0.5.
- **A place** is a joined patch of 100 px or more with one flag. Rank: its px times the mean excess
  over the limit. Places under 300 px from the cut edge are dropped.
- **Step or no step.** A place counts for this class if half its px are at a step. The same rate is
  given for all other sure pixels: if it is no higher at steps, the depth step is not the cause.
- **Whose fault.** The same is read on the window without the glint layer. A place that is gone
  there is the layer's, which is known. The share of a place's px at the darkest value of all planes
  tells the clamp's fills, which are known too.

What fools it:

- A hair's blurred rim can carry more "fine structure" than the smooth skin behind. Then k* is a
  blurred plane and L is called falsely (too many L). The single shot beside the merge shows it.
- Glints that move from plane to plane, and the sharpening of the finish: too many X.
- A lamp that brightened between shots: a V all over, not at steps only.
- Next to a near edge the edge itself owns the pixels (5 to 10 px), so what is lost there is missed
  (too few).
- Two planes that each hold half of the detail are not seen: too few.

Controls. Clean: the picture put together from the planes k* + 1 stands in for the merge. It must
give almost no places. Made: twelve faults of each kind, laid on the merge at steps at places drawn
by lot that are not flagged: the detail wiped with a blur of 6 px, 40 of 255 laid on, a copy of the
place moved by (7, 5) px at 0.7. They must be found.

## Part 2, the whole masters: no planes there

The depth maps (cells of 16 px) give the steps of the whole picture, with the same three depths of
field. For each cell within 4 cells of a step: its detail against the middle detail of the cells of
its own depth 5 to 12 cells off that lie at no step. Flagged: that middle is 6 of 255 or more and
the cell has under a third of it. Joined cells make a place, two cells at least, ranked by cells
times the detail missing. This cannot tell lost detail from an animal's smooth part. So it is first
read inside the windows, where part 1 holds the truth, and its hits there are given.

## Changes after the first run (the text above is kept as it was)

1. **Own plane.** The first run, on the scarab, failed in the way that the text warns of. Six of its
   six worst L places had a plane of blurred glint discs as "own plane": their rings hold more
   light, so more fine structure, than the skin holds in its sharp plane. Now the fine structure is
   divided by the local light (a blur of 4 px) before it is squared, and the noise is taken off.
   Sure: evidence over the noise of 3 while choosing, and over 10 as before for the flags.
2. **X.** Its control failed: 1 of 12 copies found, as a copy at 0.7 leaves the merge alike by 0.8.
   The limit of likeness is now 0.8, not 0.5. That still found 1 of 12, as the copies were fainter
   than 12 of 255. So X is now: the foreign part is 6 of 255 or more and 0.55 of the detail or more,
   both of the plane and of the merge.
3. **V.** The chosen pictures are lighter than the plain curve in the dark. So V is read a second
   time, as VC, in the chosen picture's tones: a curve fitted from the plain picture to the chosen
   one (middle value for each step of 255), the same 25 of 255.
4. **V10.** Looking at the L and X places of the dragonfly showed grey, red and purple patches on
   dark membrane that the sharp shot does not have, at 10 to 25 of 255. On near black that is seen.
   So V is read a third time with a limit of 10 of 255, only where the own plane's light is under 40
   of 255. This limit was set after looking. Its control is again the picture from the planes k* +
   1.
5. **V10 on smooth membrane.** The first V10 only read pixels whose own plane is sure. Now an unsure
   pixel takes the own plane of the nearest sure one within 60 px (`trace.py`). The clean control
   holds on sure pixels only and is read there. A far smooth part behind a near edge can be given
   the near plane: too many, so each is looked at.
6. **S, sunk light** (added after looking at the overlapping wings of the dragonfly). The reverse of
   V: the merge's light in a blur of 6 px lies 25 of 255 or more UNDER the smallest light of the
   planes within one depth of field of the own plane. Same places, ranks and clean control. Fooled
   by a wrong own plane that is a bright blur.
7. **The cut outline of the chosen pictures** (`cutedge.py`, `profile.py`; added last). A piece of
   outline counts when the light 2 to 4 px inside pure black is 20 of 255 or more. The first test
   for a glow, the master's light outside at 0.7 of that inside, found none on the second beetle. It
   was too strict, as a glow falls. The profile by distance decides instead, and eight pieces for
   each picture drawn by lot give the hit rate.
