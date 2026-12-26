# Hunter 4: four-shot faults at fine lines. What was found

Author-run. No render, no fold, no build: only arrays that exist. The measures are in
[measure.md](measure.md); K is the one that the results rest on. Places are master px. For the
chosen green scarab its own px are x + 44, y - 181.

## In short

- **The capture and the four-shot assembly are clean** in all three subjects. No zipper, no checker
  and no slip of the four shots was found on hairs, scale edges or glint rims.
- **The merge makes a net of its own**: a pattern at exactly 2 px, locked to the four sites, in the
  dark or glowing skin just beside glints. The chosen green scarab has 47 such places (0 expected by
  chance). A person sees the worst of them at full size as a fine mesh. The dragonfly has a few
  faint ones. The two beetles, the green-gold scarab and the weevil have none that count.
- It is the fault that site lift was built to end (`docs/proposals/2026-12-site-lift-fold-spec.md`),
  so it was held to be gone. It is not.

## Controls

| Control | Result |
| --- | --- |
| Z: made patches of 15 x 5 px, plus and minus 5 and 8 codes, three modes, three subjects | 1800 of 1800 found |
| Z: the same windows blurred by 1 px with noise put back | 0 places |
| Z: drawn edges and lines at 36 angles, lens blur 0.6 px | 1 of 144 flagged |
| K: made patches of plus and minus 8 codes, columns / rows / checker, three subjects | 257 / 253 / 300 of 300 |
| K: the same at 5 codes | 2 / 5 / 299 of 300 (columns and rows are missed) |
| K: windows blurred with noise, and with noise of 8 codes added | 3 places in three subjects (scarab 2, dragonfly 1), 0 of the opposite sign; 0 with the noise |
| R: red moved by 1 px on lines | trusted 82 of 118, read over 0.75 px in about 41 |
| D: a line laid over itself 5 px away | 77 of 148 found; 0 without |

## K over whole pictures

Places at 2 codes and more; in brackets the count of the opposite sign, which is what chance gives.

| Picture | beetle | scarab | dragonfly | second beetle |
| --- | --- | --- | --- | --- |
| whole linear master, shown plainly | 1 (2) | 25 (0) | 0 (0) | 0 (1) |
| the owner's chosen picture | 0 (0) | **47 (0)**, 6,843 px | none exists | 0 (6) |
| window as developed | 0 (0) | 1 (0) | 1 (0) | |
| window lightened by 3 stops, today | 1 (0) | 67 (0), 21,124 px | 6 (0), 868 px | |
| the same without the glint layer | 1 (1) | 75 (0) | 5 (0) | |
| the same with `STREHL_PYRAMID_ONE_EXPOSURE=on` | 0 (0) | 4 (0), 958 px | 6 (0), 1,633 px | |
| the same, the fold alone before the finish | 4 (0) | 61 (0), 10,010 px | 1 (1) | |

Two more whole masters (both switches of `qf-glintring`), lightened by 3 stops: green-gold scarab 1
(1), glitter weevil 5 (19). I looked at the worst of them: real texture, no net. So of the pictures
searched only the green scarab has it badly.

## Find 1: the net beside glints of the green scarab

**What one sees.** A mesh, or a comb of upright or level lines, one px on and one px off, 20 to 40
px across, in the glow and the dark skin round a glint. Up to 7 codes each way in the chosen
picture. The single planes are smooth there. `crops/net-chosen-native.png` is the worst place at its
own size (the middle of the crop); `crops/net-chosen-scarab.jpg` shows four, doubled twice;
`crops/net-window-scarab.jpg` has the sharp shot beside the merge.

**Hit rate.** I looked at all 47. The 21 worst: 21 are a net or a comb, 5 of them faint. The other
26: 21 are, 5 cannot be told by eye. The ten worst of the linear master: 10 of 10. In the
as-developed windows K has 1 place each in the scarab (the net) and the dragonfly (2761,3909: cannot
tell).

**The stage: the fold.** MEASURED at three places of the window (`cause.py`, `cause2.py`):

- None of the 182 placed planes has any of the net there at the same lightening. The merge before
  the finish has it.
- The four sites of green stand 7 to 18 DN from what their mean's slope says. In the planes it is 3
  to 7 DN.
- The glint layer is not to blame: without it there are 75 places, with it 67.
- The finish makes it stronger. Places at 4 codes and more: 4 before the finish, 40 after it.
- The last clamp is not the whole of it: most of the net's quads have no site on the clamp's floor
  (192 of 287, 58 of 83, 12 of 21). At the rim of the net the clamp holds every second row, and that
  makes the combs.
- On the dragonfly the clamp plays no part: at 1660,3896 and 2397,4915 no px of the net is on the
  clamp's floor, and at 2397,4915 none of the 151 planes has the net and the fold has it.
- With the merge rule that keeps the exposures apart, 95 % of the net's px are gone in the scarab's
  window.

So the net grows where light of two exposures meets in the pyramid (MEASURED by that arm). That the
slope that site lift predicts goes wrong there, because the weights turn fast, is DERIVED from its
spec and not tested here.

**The test that would kill it.** A single plane with the net: run, none. The test for the inside of
the fold: one fold of the window at 4300,5314 with site lift left out and one with the clamp left
out. Not run: it needs the engine.

**How wide.** In the chosen picture 6,843 px at 2 codes and more, 0.04 % of the lit px. K misses
thin and weak ones, and at 2x I saw more combs than it flags. In the window at +3 stops it is 0.6 %.
So 0.04 to 0.2 % for what can be seen (ARGUED), and all of it stands beside glints, where the owner
looks.

**Nearest records.** The site-lift spec, section 8, foresaw "a faint grid" at a glint's foot,
"neither visible at a normal white", and asked for a report if it ever shows. The hunt log's C13 is
a residual grid "not visible at T1", open. `qf-scarabfaults` has a fault within 60 px of 9 of these
47 places, by eye, under names such as "dotted mesh", "dark grid pattern" and "combed glint", and
holds the glint layer for the likely cause (ARGUED there). New here: what it is, that the fold makes
it and not the layer, 38 places not listed, and that the rule removes it.

**A second source.** At 4213,4914 and 4076,4535 the chosen picture has the net and today's merge has
not, even at +3 stops. The chosen picture came from a merge with the haze rule. So that rule makes
nets of its own (ARGUED: its master was not at hand).

## Find 2: stripes in a false veil on the dragonfly (faint)

At 1645,3896 a tan veil about 56 x 22 px lies over dark skin that the sharp shot shows black. It
carries upright stripes at 2 px, 1.6 codes each way as developed: seen doubled, hardly at full size.
Level rows of the same kind stand left of the glint at 1719,4520 and at 2397,4915; those show only
when lightened. The rule leaves the stripes at 1645,3896, clears the other two, and adds nets of its
own at 2797,3106 and 2836,3551, inside its known veils. `crops/net-window-dragonfly.jpg`. The veil
itself is of the recorded kind; the stripes are new, and small.

## What is clean

- **Light between the four shots.** Over all lit px of a plane the alternation of each colour is at
  most 0.07 % of the level (scarab), 0.01 % (beetle) and 0.02 % (dragonfly). In the sharp cells
  alone at most 0.5 %. MEASURED, `allplanes.py`.
- **Doubled lines (D).** A second line that no placed plane has: 4 places in the scarab's window, 1
  in the beetle's, 5 in the dragonfly's. I looked at 8 of the 10: outlines and grain inside bright
  glints. None is a doubled hair.
- **Colours out of register (R).** 77, 106 and 416 places flagged in the beetle's, scarab's and
  dragonfly's windows. I looked at the 20 worst of each: none is a slip. They are the animal's own
  change of colour across an edge, clipped glints, and glow of the lens. So R is worth nothing as a
  count, and says only that no line stands out as slipped.
- **Z as first written** flagged 376, 798 and 1312 places. Of the 20 worst of each, 0, 1 and 0 were
  locked to the sites (the one is find 1's). The rest is grain of the weakest colour on glints of
  one strong colour: blue on yellow-green, red on cyan. The planes have it at a third of the
  strength; the finish raises it. It shows as white px on clipped glints in the linear master and
  hardly in the pictures as developed or chosen (I looked at three places of 150 px in all five
  stages). Not claimed as a find.

## What could not be seen

- A net under about 7 codes on a strip of 5 px, or narrower than 5 px; a slip that turns its sign
  along a wavy line.
- Slips of the colours under 0.75 px, and any on soft lines.
- R was run over the three windows and one whole master (the beetle, 959 places, not looked at), not
  over the chosen pictures.
- Hairs outside the three windows were searched in the finished pictures only, with no single shot
  to compare.
- The fold's inside: which of site lift, the clamp and the weights makes the net.
