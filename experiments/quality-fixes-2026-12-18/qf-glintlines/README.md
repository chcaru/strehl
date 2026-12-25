# The glint layer spares lit lines (lane qf-glintlines)

## Plan, written before any code (2026-12-25)

**Cause** (MEASURED on the kept windows, the layer replayed in luma, `cause.py`, `fig.py`, `through.py`).

- The core test admits the line itself. The ridge (3155,4707) and the hair (1820,5552) are over eight
  times the dark body beside them, so each is a full core (1.00) within two sites of the point.
- The layer then takes a shot by 8 px cells. A cell's weight sums 3 x 3 cells and is raised to the
  fourth power, and is read bilinearly. A bright glint in the next cell wins by many powers of ten.
  At the ridge the own cell asks for shot 108, where the ridge is sharp and holds 2092. The weight at
  the pixel is greatest at shot 77, the glint's: there the ridge holds 410, and the layer paints 425.
- At the hair the layer's shot is 45 and the hair's own is 53. At the beetle's place (5294,3247) the
  layer has the right shot, but its mean over many shots is softer than the merge.
- Footprint: today only the core (grown one site) is painted whole, so a disc. With the ring the whole
  mask is painted, and the layer changes shot along cell-centre lines, so the patch has straight sides.
- The merge under it holds the line: 1966 at the ridge, 2072 at the hair.
- So the root's guess holds, with one addition: the line is itself taken for a glint.

**Guard: a shot vouches for the line.** During the fold each site keeps two numbers: the most any one
shot shows of a thin lit thing (the luma less its 5 x 5 opening, less five noises of the injected
model, counted only when at least half the shot's light there), and that shot's light. At the write a
site is a line when (1) merge and shot both show it, by at least 0 to 20 % more than the layer shows
within two sites, and (2) the merge holds that shot's light within 12 % (none at 24 %). The site is
grown by two and softened by one, and the layer's mask is lowered by it. The merge is kept there.
No sharpness figure picks a pixel: the number is a witness, and the weights are ramps.

**Rejected: "keep the merge where it shows more fine structure than the layer"**, without a shot to
vouch. It passes H and G in the replay, but covers four times the area, and on the scarab two of the
twelve largest changes are crumbs of the merge. The shot's strength without its light: the same two.

**Made stack that must fail first (T).** A bright glint in one shot, a thin lit line eight shots away
crossing the glint's cell neighbourhood, a dark body, and a second glint whose merge holds a false
ring. Without the guard the line is lost; with it 0.80 stays, and the false ring stays painted over.

**Not independent:** the constants were picked in the replay on the windows that H and G use.

**Will not be done:** no whole render, no timings, no new weights for the layer itself, no change to
the core test, no default. The green-gold scarab's place is in no kept window: owed.

## Amendment to the plan (2026-12-25, before any finished window was seen)

A review found four more harms and added line H2. The cause covers them: what is sharp in another shot
than the brightest thing near by is lost, be it a line, a fold or a small glint (replay, `v3.py`,
`v4.py`, `own.py`; MEASURED). The guard changes in one point, and its switch is named for the wider aim,
`STREHL_GLINT_LAYER_SPARE=vouched`:

- **No glint grows from a spared site.** A core that a shot vouches for is refused before the mask grows
  from it. So the box round the small glint (dragonfly 2836,2718) goes, under today's layer.
- Both lost glints are thin lit things, and the guard as planned keeps them.
- **Tried and left out: a dark twin** (the closing in place of the opening) for the fold. It lifts the
  fold's share from 0.71 to 0.77 at best, doubles the area, and moves the scarab's light by up to 1.8 %.
- **Tried and left out: a ring that adds no light below a glint's level.** It takes the haze away, and
  breaks line G (0.947 to 0.988 of the light at the ten places).
- **Tried and left out: each site's own sharpest shot, relative to its light**, for smooth things too. It
  finds the ridge and the glints, not the fold and not the haze.

So the fold and the haze under the wider ring are expected to stay unmet.
