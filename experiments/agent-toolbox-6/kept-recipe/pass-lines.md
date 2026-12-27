# Pass lines of the prototype, written before anything was run

**The question.** Can the engine of today, with no Python and no build, lay the green scarab's glint mix
over the pit cure from a file of data, and give the picture that Python's mix gives?

**The place.** 2,048 x 2,048 px of the green scarab, inside the kept window scarab-3, away from its cut
edges. In the file as it lies: rows 2816 to 4863, columns 6528 to 8575. It is cut out of masters that
exist. No stack is read, no shot is opened, nothing is merged.

**Python's side.** The cut of the trial's mixed master, as lane `qf-scarabglints` left it. `strehl
develop` makes a 16-bit TIFF of it with Strehl's own first settings.

**The engine's side.** The cut of the pit cure's master, and beside it one file of data: the light of the
one-exposure master under the mask, and the mask, in the form of a Develop layer before the curve. The
same program, the same settings and that layer. The program is started by a shell with an empty
environment. No Python runs and no compiler is named.

## First: is the set-up right?

0. The mask made again here from the two masters, and the mix made with it, must give the trial's cut to
   the bit. If not, the layer is not the trial's mix and nothing below counts.

## What must hold

1. **The same picture:** no value of the 16-bit picture is more than 16 of 65,535 off (a sixteenth of one
   step of an 8-bit picture), anywhere in the cut.
2. **Outside the mask** no value is off at all.
3. Both hold when each picture measures its own edge of pure colour, which `develop` reads from the whole
   picture. If they fail there and hold with one limit given to both (`STREHL_COLOUR_LIMIT`), then the
   recipe has to carry that number, and the answer is "yes, with one number more".

## What must fail line 1

- F1. The settings without the layer: the pit cure alone.
- F2. The mask and its light moved by 8 px.
- F3. The light of the layer 1 % brighter.

## What the engine must refuse, with no picture written

- R1. One byte of the data changed.
- R2. The data file missing.
- R3. The data made for a picture of another size.

One run. The lines stay as they are, whatever comes out.
