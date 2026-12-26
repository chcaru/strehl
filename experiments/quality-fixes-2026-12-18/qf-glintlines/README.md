# The glint layer spares what one shot vouches for (lane qf-glintlines)

`STREHL_GLINT_LAYER_SPARE=vouched`, off by default. Written 2026-12-25. The plan and its amendment stand
below, as they were written. All crops are previews of a place: kept windows, finished by
`strehl window --finish`. No whole render was made. "Pit cure" is two switches,
`STREHL_PYRAMID_PITS=two-reads` and `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`. "Ring 8" is
`STREHL_GLINT_LAYER_RING=layer` with `STREHL_GLINT_LAYER_RADIUS=8`.

## What changed in the picture

- **Dragonfly, today's layer with the guard:** the lit hair, the ridge and the lost small glint are
  back, as the layer-off picture has them. The grey patch on the ridge is gone. So is the blue box in
  the glint near 2836,2718.
- **Scarab:** the small glint beside the bristle is back. The two cured glints stay cured.
- **Dragonfly, ring 8 with the guard:** hair, ridge and small glint are back. The dark fold is still
  smeared, a faint pale haze stays beside the small glint, and a faint patch with a straight edge
  stays beside the ridge.
- **Price:** at a few places a bit of the merge's own glow comes back (line S).

Look at `pictures/dragonfly-for-a-phone.png` and `pictures/scarab-for-a-phone.png` together.

## Cause

The layer's weights choose the shot of the brightest thing within about a cell and a half, for
everything there. What is sharp in another shot is lost: a line, a fold, a small glint. A lit line is
also taken for a glint itself, so the layer draws right over it. MEASURED; the figures are in the plan.

## Guard

Each site keeps the shot that shows the most of a thin lit thing there, and that shot's light. Where the
merge holds that light and the layer does not show the thing, no glint grows, nothing is drawn, and the
merge stays. Code: `merge_cmd/glint-spare.rs`, and `gl_open` and `gl_line` in `strehl-gpu`.

## The lines

Shares are of the layer-off picture unless it says otherwise.

**H, passed** (MEASURED, `fin.py`, `judge.py`, `judge2.py`). At least 0.80 is asked.

| Place | today | with guard | ring 8 | with guard |
| --- | --- | --- | --- | --- |
| dragonfly 1820,5552, hair | 0.40 | 1.00 | 0.37 | 1.00 |
| dragonfly 3155,4707, ridge | 0.05 | 1.00 | 0.01 | 1.00 |
| beetle 5294,3247 | 0.51 | 0.92 | 0.50 | 0.88 |

By the reviewer's measure, the share of the sharp shot's fine structure (hair: shot 54, ridge: shot
108):

| Place | layer off | today | with guard | ring 8 | with guard |
| --- | --- | --- | --- | --- | --- |
| hair | 0.77 | 0.36 | 0.77 | 0.27 | 0.76 |
| ridge | 0.93 | 0.09 | 0.93 | 0.01 | 0.93 |

The green-gold scarab's place (5184,585) is in no kept window: owed, not passed.

**H2, partly met** (MEASURED, `judge2.py`; the measures were written before a finished arm was seen).

| Place | today | with guard | ring 8 | with guard | |
| --- | --- | --- | --- | --- | --- |
| scarab 4869,4976, glint's light | 0.28 | 1.00 | 0.33 | 1.00 | met |
| dragonfly 3274,3108, glint's light | 0.53 | 1.00 | 0.67 | 1.01 | met |
| dragonfly 2794,3190, fold, within 6 px | 1.00 | 1.00 | 0.35 | 0.50 | **not met under ring 8** |
| the same within 25 px | 0.67 | 0.79 | 0.66 | 0.74 | |
| dragonfly 2836,2718, pixels over 4 noises | 65 | 2 | 1499 | 675 | **not met** |

- The fold is dark. The guard asks for a thin LIT thing, so it does not see it. A dark twin was tried
  in the replay and gave too little for its area (`v4.py`).
- The haze lies on smooth ground, where there is no thin thing to vouch for. Under today's layer two
  single pixels are left, at 10 and 12 noises, on the rim of the glint's core. That is a miss by the
  letter. Under ring 8 the haze is weaker, not gone. Eight limits on the light that the ring may add
  were replayed (`v4.py`, `v5.py`). None took all the haze, and each cost some scarab glint 4 % of its
  light or more.

**G, passed** (MEASURED, `judge.py`). Light of the ten glints of the scarab over one sharp shot's.
"Pit cure + ring 8 + guard" is within 0.7 % of the same without guard at every place. "Today + guard"
is within 0.1 % of today. The broken glint 4137,4517: 0.16 today, 1.00 cured, 1.00 cured with guard.
The ringed one 3960,4561: 0.76, 1.02, 1.01.

**S, passed under today's layer, not met under ring 8 on the beetle** (MEASURED for the places, ARGUED
for the classes, which are my own eye: a reviewer must judge the blind sheets). At most one fault in
twelve.

| Window and arm | places | pixels | kept | fault returned | neither |
| --- | --- | --- | --- | --- | --- |
| dragonfly, today | 599 | 0.26 % | 6 | 1 (no. 12) | 5 |
| scarab, today | 270 | 0.32 % | 0 | 1 (no. 3, faint) | 11 |
| beetle, today | 545 | 0.31 % | 1 | 1 (no. 6) | 10, no. 1 in doubt |
| dragonfly, ring 8 | 1021 | 0.82 % | 6 | 1 (no. 7) | 5 |
| scarab, ring 8 | 481 | 0.79 % | 1 | 1 (no. 3, faint) | 10 |
| beetle, ring 8 | 818 | 0.83 % | 0 | **2 (nos. 1, 4)** | 10, no. 2 in doubt |
| scarab, pit cure + ring 8 | 776 | 1.11 % | 0 | 0 | 12 |

Most of the largest changes lie inside broad bright areas. There the guard is mostly neutral.

**Why the faults return, and a cure that is not built** (MEASURED in the replay, `sep.py`, `v6.py`).
At the H places and both lost glints the vouching shot is as sharp as the sharpest there (0.99 or
more). At five of six faults and doubts it is itself out of focus: its sharpness is 0.1 to 0.8 of the
best shot's, and its glow passes for a thin lit thing. At the sixth, dragonfly no. 7 under ring 8, it
is 0.92. If a witness counts only from 0.8 to 0.95 of the best sharpness, three faults lose most or
all of their guard (dragonfly no. 12: 0.46 to 0.00; scarab no. 3: 0.24 to 0.07; beetle 4504,4830: 0.89
to 0.21; beetle 5021,3558 only 0.82 to 0.68; the sixth 0.78 to 0.69). H, G and both lost glints stay.
It needs two more numbers a site and more passes. I found it on the sheets of line S, so those sheets
could no longer judge it.

**O, passed** (VERIFIED, `off.py`, `offpix.py`, and the test
`spared_lines_are_the_same_from_the_card_and_the_processor`). Made stack, base build of 0ea48fe01
against mine with the switch unset and `off`: master and depth files are the same bytes, the
photograph has the same pixels, card and processor, under today's layer and ring 8. The photograph
FILE differs in one tag, the build's name. Switched on, card and processor give the same files past
the window's edge.

**T, passed** (VERIFIED, `glint_spare::tests`). Made stack, share left without the guard and with it:
line 0.12 and 1.00, small glint 0.03 and 1.00, false ring 0.002 and 0.002. The test asserts both the
failure without the guard and the pass with it.

**Tests** (VERIFIED). `strehl-cli` library: 838 passed, the 13 known failures and no other.
`pits-whole`: 14 of 14, card tests included; one shows that a window finished with the switch is the
whole made render with it, to the bit. Clippy with `-D warnings` stops on older findings; none names a
line of this lane. `check-defaults.py` fails as it does on main. The shelf is sound.
`strehl-gpu`: 11 passed. Of its tests that need the card, those of the fold, the window and the self test were run:
10 passed, 0 failed. Its other card tests were not run.

## Limits

- The guard's constants were picked in the replay on the H and G windows. H and G are not independent.
- If the glint's haze over the line in the line's own shot is more than about a quarter of the line, the
  merge no longer holds that shot's light, and the guard does not see the line (made stack, `made.py`).
- Only things up to about 4 sites (8 px) wide and lit are seen: no dark folds, no smooth ground.
- The scarab's places at x under 4084 or over 4860 lie nearer than 500 px to a cut edge. In the pit cure
  arms their smooth ground says nothing (4869,4976 is one; the glint itself was judged).
- S was judged by its author.

## Owed

- Rule 51 timings, and a whole render. No timing was taken.
- The extra work, only when switched on. Card: five passes a frame (four for the opening, one that
  keeps the best shot). Processor: the opening of every frame on the preparation threads. Both: two
  f32 a site, about 122 MB on this camera, and four small filters once at the write.
- The green-gold scarab's place. A blind reading of line S: the blind sheets and keys are in
  `G:\strehl-work\qf-glintlines\work\s-*-blind.png` and `s-*-key.json`.

## Plan, written before any code (2026-12-25)

**Cause** (MEASURED on the kept windows, the layer replayed in luma, `cause.py`, `fig.py`,
`through.py`).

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

- **No glint grows from a spared site.** A core that a shot vouches for is refused before the mask
  grows from it. So the box round the small glint (dragonfly 2836,2718) goes, under today's layer.
- Both lost glints are thin lit things, and the guard as planned keeps them.
- **Tried and left out: a dark twin** (the closing in place of the opening) for the fold. It lifts the
  fold's share from 0.71 to 0.77 at best, doubles the area, and moves the scarab's light by up to 1.8
  %.
- **Tried and left out: a ring that adds no light below a glint's level.** It takes the haze away, and
  breaks line G (0.947 to 0.988 of the light at the ten places).
- **Tried and left out: each site's own sharpest shot, relative to its light**, for smooth things too.
  It finds the ridge and the glints, not the fold and not the haze.

So the fold and the haze under the wider ring are expected to stay unmet.
