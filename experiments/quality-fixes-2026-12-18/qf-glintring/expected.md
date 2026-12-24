# What would count as a failure, written before the renders

Written on 2026-12-23 before any arm of this lane was rendered. Known at that time: the review's figures for
the Sternocera's pass A, the earlier reviews' figures for `RIM=measured` alone, and `gs3b.md`'s glint size with
`RING=layer` on the green scarab (1.254 against 1.230). Nothing here was changed after a render; additions are
marked with their date.

"The plane" is a glint's own sharpest single plane, one shot, from the RAW files, never restored.

## On every subject

| | The ring switch fails on a subject if | |
| --- | --- | --- |
| F1 | filled squares do not fall to half or less of the default's (where the default has 10 or more), or a square appears by eye that the default does not have | |
| F2 | the median light within 8 px of the glints falls by more than 0.03 against the default, or leaves 0.90 to 1.15 of the plane's | |
| F3 | the ring 1 to 6 px outside the glint stands further from the plane's own ring than the default's does, or a glow is seen at native scale, at the owner's develop, that the plane does not have | |
| F4 | thin outlines rise by more than a tenth (10 or more in the default) | |
| F5 | a pixel changes outside the layer's mask | |
| F6 | dark or blurred patches appear beside glints that lie at a depth step: the layer draws the ring from the glint's own plane, so what stands behind or in front of it is out of focus there | |

## Subject by subject

| Subject | Looked for in particular |
| --- | --- |
| Sternocera, pass A | the review's result again (114 to 5), on the same masters: this lane's copy of the detectors must give the same counts |
| Sternocera, pass B | held out: 169 planes, a step of 8. Squares fall as in pass A, or F1 |
| Cyphogastra, pass 1 (and 2) | the flakes at (3280, 5095) and the rim at (2050, 1150): spill over the rim, the violet dots stronger, the antenna's glint at (8046, 784) worse |
| Dragonfly | the places where `rank` failed. Tail plate (9304, 1872): streaks turned into a smooth glow, dark blue hollows at the lower edge, glow past the rim. Body (6390, 1472): the white facet's lower half lost, a magenta patch, smears near (6365, 1625) and (6500, 1535). Triangle (7976, 1062): broken into patches. And the wing's dark membrane: light laid round glints on veins |
| Green-gold scarab | the pale knob at (5354, 4773), false light beside the bright band, the glint at (4570, 2456) |
| Green scarab | the most glints of all: ring glow that joins neighbouring glints into a haze; the pronotum's rimmed discs back |
| Weevil | no highlight groups: glints that clip in the base. The ring from one plane must not draw a flat white halo |
| Night 11 | glints of 3 to 25 times white on small scales: glow that covers the next scale |

## The measured rim

Fails if, with the switch unset, one byte differs from today's master on any of three stacks; or if on any
subject the outlines do not fall; or if purple or red edges are seen at native scale; or if the weak channel's
light within 15 px falls by more than a tenth.

## Both together

Fails if squares are more than with the ring alone, outlines more than with the rim alone, or a harm appears
that neither has alone.

## Inputs that must make the measures fail

- Squares and outlines: the detectors' own planted controls, and squares planted into a real master.
- Light: the layer switched off (0.68 on the Sternocera), and the next plane read as if it were the glint's.
- Ring: the default with light planted round the glints.

## Added on 2026-12-23, after the first renders

- **Pixel weave** (`grid.py`): seen by eye first, then counted. No limit was set beforehand, so it is reported,
  not judged by a limit.
- **Coloured edges** (`fringe.py`, `fringeplanes.py`): the limit "purple or red edges at native scale" had no
  figure. The first counts what an eye would meet on the display scale; the second asks whether the single
  planes have the same edge.
