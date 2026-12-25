# Black and coloured pixels at the edge of a glint (lane qf-joinblack)

## Plan (committed before any code)

**One joined plane.** `strehl shots` gets a new part, `--joined`: it prepares the named planes, one at a time, with the render's own functions (decode, group check, shorter exposure, gather, blend), reuses
the fill's placement map and its lateral colour measurement, and writes only the cut of the place. No fold, no render. Limit 8 GB. It is right only if its values are the kept window's to the bit.
It writes four things: the joined plane, the same plane without its shorter exposure (`base`), the shorter exposure alone at the same scale, and each site's weight. The sensor's own samples of all shots come beside them.

**Places.** Green scarab 4500,4720 (plane 126) and 3035,1772 (plane 95). The third: on the beetle's kept window, in the plane where it is sharpest in the middle, the 64 px box with the most pixels that fail line A; on the dragonfly if the beetle has none.

**What I have seen already.** At 4500,4720 the kept plane's values round the glint are whole steps of 81 DN (0, 81, 162, 243), and the log gives 78.6 to 82.3 as this stack's exposure ratio. So my first guess is not the four shots,
but the short exposure: one of its steps is 81 DN here, and it is taken for the dark skin beside the glint too. Two rivals: the compensation of the shots' small shifts, and the resampler's negative lobes. Each is to be left out by itself.

**Words.** *Clipped*: a base sample at the pin. *Near*: a photosite within 4 px of a clipped one. *Bounds* of a site in one colour: the least and the most of the base group's own samples of that colour in the 16 that the resampler reads there;
a clipped sample gives no upper bound. *Noise*: the engine's model at that light, base exposure.

**Lines, fixed now.** Each has an input that must fail it.
- A. Near a clipped glint no value lies under its lower bound by more than 4 noises, and none over its upper bound by more than 4: 0 at the three places (box of 64 px) and on the made plane. Must fail: today's plane; the made plane without the mend.
- B. Every glint (a connected patch of at least 4 clipped photosites): peak at least 0.99 of today's, area over half its peak within 2 %. Must fail: the plane without its shorter exposure.
- C. Farther than 4 px from a clipped photosite, 99.9 % of the values have the same bits. Must fail: the shorter exposure moved by one photosite, everywhere.
- D. A plane without a shorter exposure: the same bytes. Must fail: one value changed by hand.
- E. Placebo: the mend told to act where the weight is 0: the same bytes. Must fail: the mend itself.
- F. Counts for a whole plane of each of the three subjects, today and with the mend. No bound; if fewer than 90 % go, the mend is not done.
- Switch off: the same bytes as main's program, on planes with and without shorter exposures, both folds on made stacks.

**The made plane.** A dark ground of 60 DN with grain, a glint of 100,000 DN and 5 px, seen through a lens blur; four shots at 1 and four at 1/80, with the camera's noise and the sensor's whole steps. It must show the black and the one-coloured
pixels at the same share as the real ones within a factor of two; if not, the cause is not found.

**Mend.** Chosen after the cause is shown, not before. It must use the injected noise model only, and it is off by default.

**The picture.** A kept window's planes can be changed without a fill only near clipped glints, by joining each plane again with `--joined`: about 90 decodes of 8 to 12 shots, one plane at a time. I shall first time one plane, then ask the root whether that counts as a fill.
