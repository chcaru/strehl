# Hunter 4: four-shot faults at fine lines. The measure, written before any picture was opened

**The class.** Zipper, checker, colours out of register and doubled lines, on hairs, scale edges and
glint rims.

**Why a lattice measure works on a finished picture.** The merge folds each colour's four sites as
four planes and lays them back on the same 2 x 2 lattice of the master (`Window.about['sites']`). So
a slip or a difference in light that survives the merge is locked to the even and odd px of the
master. The lens passes almost nothing at a period of 2 px at its working aperture (DERIVED: N about
13 and 3.76 um photosites put the cutoff near 1.9 px). A strong alternation at exactly 2 px, in one
phase over several cycles, is therefore noise or a fault, not the animal.

All three run on display values, 0 to 255 as float (sRGB curve on the linear light, `seen` and
`final` as they are), so that thresholds are what an eye gets.

## Z: alternation at 2 px (zipper, checker)

For each colour and for grey: `dx = (-1)^x (2v - left - right) / 4`, `dy` the same down, and `dc`,
the product of both, with `(-1)^(x+y)`. A pattern of plus and minus `a` reads `a`; any ramp reads 0.
Each is averaged over a straight run of 9 px. For `dx` the run may lie at -45, -22, 0, 22 or 45
degrees from x, for `dy` the same from y, for `dc` along x, y and both diagonals. A run must
therefore cross at least 6 px in the direction of the alternation, which is three cycles.

Flagged: the mean of the run is at least 4 codes (8 from dark to light), at least 0.75 of the mean
of the absolute values (one phase all along), and at least 5 times the local noise of the same
figure (median of the absolute value over 65 px, over 0.6745). Flagged px within 6 px of each other
make one place. Rank: the sum over the place of the excess over 4 codes.

- Threshold: 8 codes from dark to light on a line of 9 px is about 3 % of white; less is not seen at
  2 px at full size.
- Fooled upwards by: real texture of a period of 2.0 to 2.2 px, straight and in step (scale ridges);
  noise raised by restoration, in the darkest skin; a row of glints of one px.
- Fooled downwards by: an alternation that shows only across the two px of a hard edge (it cannot be
  told from a sharp edge, so it is not counted); a picture that was resampled (a finishing agent's
  turn or scale).

## R: colours out of register along a line

In a round window (Gaussian, sigma 3 px) the fine part of red and of blue (value minus its blur of 4
px) is fitted by least squares as `s G + tx dG/dx + ty dG/dy`, G the fine part of green. The shift
is `-(tx, ty) / s`, taken across the line only (the main direction of the structure tensor). It is
trusted where the fit explains 80 % of the colour's fine energy, `s` is over 0.2, the structure has
one direction (coherence over 0.6) and green's fine part is over 5 codes rms. From it the median
shift of trusted px within 256 px is taken off, as a vector (that is the lens and the light, which
change slowly).

Flagged: at least 0.75 px left over, over at least 12 connected px. Rank: the sum of the shift times
green's rms.

- Threshold: rims of colour of under 0.75 px on a line are the lens and the light in every picture
  here.
- Fooled upwards by: an edge where the animal's own colour changes; a glint that is clipped in one
  colour; a sharp line beside a blurred one of another colour. All of these are common, so R's hit
  rate is expected low.
- Fooled downwards by: slips under 0.75 px; lines whose colours have no common shape.

## D: doubled lines (windows only, since the single shot is needed)

Ridges of green (the largest negative second derivative at sigma 1.2 px). On every ridge px of the
merge that is over 6 codes, the ridge strength is read across the line at 3 to 8 px on both sides. A
twin is another local maximum, within 15 degrees of the same direction, at least half as strong. It
is flagged if the sharp single shot has the first line and has nothing over a quarter of it within
1.5 px of the twin, over a length of at least 10 px.

- Fooled upwards by: two real lines at two depths, each sharp in its own plane (common: hairs over
  skin). So a twin is a fault only if NO placed plane has it at that place; that second test is run
  on every place in the worst twenty.
- Fooled downwards by: doubles closer than 3 px, which Z and R must find.

## The controls that make them fail

- Z: windows blurred by 1 px (no lattice pattern can survive), with noise put back; patches of 15 x
  5 px with plus and minus 5 and 8 codes planted at 100 places in each of the three modes, at places
  with a line. Must be found. The same picture without the patches must give next to none. Drawn
  hard edges and lines of 1 to 3 px at 36 angles must give none.
- R: red moved by 1 px in 100 discs of 40 px, on lines; the same picture unmoved.
- D: 0.7 of the picture laid over itself 5 px away across the line, in 60 discs; the same without.

## Causes to be told apart, with what each predicts

Shots 1 to 4 each move the sensor by one site. Red and blue at a site come from one shot; green from
two.
- A **difference in light** between shots: a pattern on flat skin as well as on lines, proportional
  to the level, in the placed plane too; green only as a checker (`dc`), red and blue in all three
  modes.
- A **slip** between shots: a pattern only where there is a slope, changing sign from one side of a
  line to the other, in the placed plane too.
- The **merge** (weights shared by the four sites): none in any placed plane, some in the merge
  without the glint layer.
- The **glint layer**: absent in `today-no-layer`, present in `today`.
- **Restoration**: in the planes and the merge in small, multiplied in the finish.
- **The finishing hand**: absent in `linear`, present in `final`.

## Changed after the measure was committed, with the reasons

The text above is as it was committed. What was changed, in this order:

1. **Z, before any picture was opened.** The control with drawn edges flagged 144 of 144: two px of
   a hard edge are enough for the mean of a run. Now at least 7 of the 9 px of a run must also be
   over 2 codes with the same sign, and `dc` is run along x and y only (a thin line at 45 degrees
   keeps one sign along itself). Drawn edges and lines with a lens blur of 0.6 px: 1 of 144 flagged.
   With no lens blur, which no lens gives: 43 of 144.
2. **R, before any picture was opened.** The fit trusted too few planted places. It is now the
   shift, tried in steps of a quarter px across the line, with the best normalised correlation (0.85
   or more, direction 0.5 or more).
3. **D, before any picture was opened.** 25 degrees instead of 15, a third instead of a quarter. In
   the scan (`twinscan.py`) the twin is asked of the strongest line of ALL planes at once, not of
   the sharp shot first.
4. **K, a new measure, after the first look at Z's worst six places.** They were speckle, not
   zipper: noise of the weakest colour has power at 2 px too, and one run of 9 px finds a phase in
   it by chance. K (`lines.locked`) asks what only a pattern locked to the sites gives: the same
   phase again 7 to 9 px away. `d(p) d(p + lag)` is averaged over six lags and a round window of
   sigma 5 px; it must be at least 0.3 of the mean of `d d`; its root is the amplitude. The lags are
   odd in the direction of the alternation, so a line or an edge that keeps its shape gives a
   NEGATIVE figure and noise gives both signs alike. **The count of negative places is therefore the
   count of false ones to expect**, and stands beside every count. Threshold 2 codes. K is the
   measure that the results rest on. Fooled upwards by: real texture of exactly 2 px. Fooled
   downwards by: a net narrower than about 5 px, a net under about 7 codes on a strip of 5 px, one
   that turns its phase within 8 px (a slip along a wavy line).
