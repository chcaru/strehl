# Independent review: tiled capture scoping (2026-12-16)

**Reviewed:** `docs/proposals/2026-12-tiled-capture-scoping.md` at `b89762d9e` (branch
`impl/tiled-scoping`), with `subject_extent.py`, `tile_budget.py` and their outputs. Reviewer did not
write it.
**Worktree:** `impl/review-tiled-scoping`. No rig, renders, builds or timings. The owner's picture was
read only. Labels: MEASURED / VERIFIED / DERIVED / ARGUED / UNVERIFIED.
**Scripts (this folder's `review/`):** `extent_check.py` (an independent extent and tile count: no
wrap-around, connected components, both grid orientations, corner and centred anchors) with output
`extent-check.txt`; `recheck.py` (every derived chain recomputed, with re-chosen inputs) with output
`recheck.txt`. Commands:

```
python -I review/extent_check.py <owner Pictures>/Strehl/strehl-1795462016034-76572-0/result.tiff <scratch>
python -I review/recheck.py
```

Both exited 0. The orientation preview went to scratch and was deleted.

## Verdict

**The answer stands, with corrections.** Whole-animal tiling waits, as the owner proposed: that holds on
every recalculation, and the stage does not change it. Step 0 (one f/8 tile at closest focus, no move)
is a clear, cheap step without the stage. The by-hand pilot is a fair experiment but is costed too
lightly, does not fit the disk named, has one gate that cannot be computed and one null that does not
test the move. The stage table has one wrong number. D4 is advice beyond the evidence.

What may be told to the owner (three sentences):
> Without the stage, one thing is cheap and clear: a single f/8 stack at the lens's closest focus, with
> no move, shows in your own crops whether the expected 1.7 to 1.9 times finer detail is there; it needs
> 1.5 to 2 hours of rig, 40 to 80 GB, and the shutter set by hand near 2.5 s rather than the
> calibration's (about 13 s at that magnification). If that convinces, a three-tile join moved by hand
> can follow, but it is an attended evening of 4.5 to 7 hours with four touches of the rig and up to
> 250 GB, an experiment rather than a way to make whole pictures. A whole weevil at closest focus is a
> day of capture and about a terabyte per picture with or without the stage, so it stays last.

## Errors, by weight

**E1. Step 0 runs the calibration, but its costs assume the owner's 1 s style.** Section 4.1 says "Run
the product's calibration at f/8 and an ordinary Start". On this weevil the calibration chose 5 s at
about 1x on night 7 and day 8 (MEASURED, rig-night7.md part 1, rig-day8.md part 1). Scaled by the
document's own x2.74 that is 13 s at 2.83x: 62.2 s a plane, so a 151 to 301-plane tile takes 2.6 to
5.2 hours and needs 3 to 5 holds (DERIVED, `recheck.py` 4 and 6; `tile-budget.txt` already prints
these rows). Thirteen-second four-shot groups also last about 55 s each, and the frontier found shots
land further from their places the longer a group lasts (summary item 2). Correction: state that step 0
sets the shutter by hand after the calibration, to about 2.5 s with a 1/8 s and 1/80 s ladder (the
owner's 1 s style scaled), or else budget the calibration's exposure honestly.

**E2. A hold does not cover 90 minutes of capture, and a kept hold does not reset it.** The cap is 90
minutes from the first hold-on, never reset by a stack, and the 15-minute settle sits inside it
(MEASURED by reading `frontier-impl-2026-12-10/session-hold.md`, risks and question 2; rig-day8.md: G1
held 13:36, cap 15:06). So one hold gives about 75 minutes of capture, shared by every tile that adopts
it. H6's "A tile of 45 to 90 minutes fits one hold" is wrong above 75 minutes: the middle 2.83x tile (89
minutes at 2.5 s) does not fit. Corrected text: "Up to about 75 minutes of capture fits one hold
(about 250 planes at 2.5 s); a longer tile is split across holds, with a furnace run and a new settle
between them." Section 1's "one hold covers 90 minutes" needs the same change.

**E3. The pilot and step 0 do not fit the disk.** Captures land on D:, which had 56 GB free (MEASURED,
rig-day8.md part 0). Step 0 is 40 to 80 GB; the pilot 130 to 250 GB, more than C:'s 145 GB at the upper
end. The document only asks for moving "before the next session". Correction: before step 0, free D:
or point the receiver at a drive with room; for the pilot, move each tile off D: before the next.

**E4. The pilot's rig and owner time are too low.** With managed power (the owner's setting) every Start
after a stack pays the camera's warm-up, 12 to 13 minutes (MEASURED, rig-day8.md, G2 and G3), and a tile
over the 75-minute window needs a fresh settle. Recomputed: 3 x (tile + 34 minutes) + 35 = **4.5 to 6.7
hours** for tiles of 151 to 301 planes (DERIVED, `recheck.py` 6), not 3 to 5.5. Step 0 is **1.3 to 2.1
hours**, not "about 1.2". The owner touches the rig four times, not three: A to B, B to C (a two-axis
move back to A's column), specimen out and card in at a new height (E7), card moved. Rig captures run
late, after the house is asleep, and the house is held at the low set-point for most of those hours.
Corrected owner line: "About an hour of hands-on work, spread over 5 to 7 hours of a late evening."

**E5. The weevil's stage travel is wrong.** Section 5 gives 18.3 x 12.2 mm, from 30.9 x 20.6 "mm" less
a tile; 30.9 x 20.6 are the mosaic's kilopixels (30,888 x 20,592 px). The 4 x 4 grid at 25 % overlap
spans 41.0 x 27.3 mm; travel is three steps, **28.4 x 18.9 mm** (DERIVED, `recheck.py` 8; the grid
VERIFIED by `extent_check.py`). The KR20's 130 mm still covers it many times; the conclusion stands.

**E6. The pilot's parallax-size gate cannot be computed, and its fail input does not trip.** k is in
pixels per depth index (plane or focus unit). Turning 1/k into D needs micrometres per focus unit, which
section 8 lists as unknown. The fail input (the ruler misread by 2 mm) does not apply: the step is read
from the images, and a 26 % error does not move D out of a 2.2-times-wide interval. D's interval itself
is an assumption: the October proposal says "D is not measured, so distances are given for D = 120, 200
and 260 mm", for another body (5.12 um pitch). Correction: (a) relabel 120 to 260 mm and the 27 to 59 px
per mm as ARGUED from an assumed D; (b) add a step target, two matte cards with a step of 1 to 2 mm
measured by calipers, shot at the tiles' height before and after the same move, giving D = s h / (shift
difference on the subject) with no focus units; (c) give k a size: from the restoration's defocus scale
(0.0106 waves per unit at the f/5.66 pupil, N_eff/N 2.2 to 2.3, restoration.md) the subject depth is
**0.88 to 0.96 um per focus unit at closest focus** (DERIVED, `recheck.py` 2), so k at a 7.6 mm move is
0.021 to 0.046 px per unit, about 0.3 to 0.65 px per plane at a step of 14 units; pass at k over 5
standard errors.

**E7. The flat control sits at the wrong height.** "A flat matte card on the base": the specimen stands
15 to 60 mm above the base on a stem (the owner's pedestal README, "useful elevation range"), so at a
fixed camera the card is far outside the tiles' focus and magnification, and the distortion it reads is
not the tiles'. Correction: raise the card (and the step target of E6) to the pronotum's height.

**E8. The null does not test the move.** A0 repeats A with no touch, so it cannot show what a hand slide
does. The pedestal's pads "provide a resting surface, not a clamp" (pedestal README). A tilt of the
specimen on its pin or stem shifts points in proportion to their height, exactly as parallax does: 0.5
degrees is 6.6 px per mm of depth at 2.83x, 11 to 24 % of the assumed parallax (DERIVED). Add a
move-and-return null (A, B, then A again): k within 2 standard errors of 0 and the returned translation
read against the ruler, which also measures hand repeatability.

**E9. Step 0's pass line uses an instrument that has never reached its own limit.** In the only
measurement the close tile's signal stayed above noise to the photosites' limit: "signal falls to one
half-stack's noise at 0.500 cycles/px" for both stacks (MEASURED, `object-detail.txt`); "12 to 16" is a
reading of where the table becomes small (15.7 at 12, 3.7 at 16), and the record warns that half-stack
signal counts sensor pattern and election-made detail. "Signal above noise" therefore passes almost any
tile. Correction: state a threshold (for example signal over noise power of 10: close tile about 13.5
cycles per scale spacing against about 6.9, a ratio of 1.96 at f/5.6, DERIVED from the table) and a
fail input that must trip it (the tile reduced 2.83 times and enlarged again with Lanczos). Close the
gap between pass (1.4) and fail (1.2).

**E10. The detail figure's error is in the other direction from the one stated.** Section 2.2 says the
cutoffs are "bounds within about 10 %" because "the engine's fits are about 10 % high". 0.382 is not an
engine fit: it is the optics lane's physical value, which the review reads as 0.38 to 0.40 ("may be up
to 5 % low", restoration.md). With a cascade of diffraction and photosite aperture to 0.1, the lens at
0.83 to 0.93 of diffraction, and 0.38 to 0.40, the gain is **1.74 to 1.88**; 1.9 to 2.0 if the 1x
engine cutoff is itself 10 % high (DERIVED, `recheck.py` 1). Write "about 1.7 to 1.9 times (DERIVED,
model not checked against a measurement at f/8)", not 1.73.

**E11. The single-shot row is not at equal noise.** At the same shutter a single shot gathers a quarter
of the light. At equal light it costs 14.8 s a plane against 17.7 s for four-shot (DERIVED, `recheck.py`
7): 16 % less time, not 60 %. Red and blue are also sampled at 0.25 cycles/px in one shot, below the
0.29 to 0.31 where detail ends at 2.83x, so fine scale colour aliases (ARGUED). Label the row "same
shutter, twice the noise" and add the equal-light figure.

**E12. Smaller points.**
- Tile counts are DERIVED from a MEASURED pixel extent; the millimetres rest on the 1.0x framing, itself
  DERIVED. The extent reproduces: 9048 x 6048 px, 34.0 x 22.7 mm, 14 tiles centred, 15 corner-anchored,
  16 with the grid turned (VERIFIED, `extent-check.txt`; the box is set by leg tips at every threshold
  from 0.001 to 0.004, and touches no frame edge).
- The planes base is the owner's old marks (171). On night 7 he said "i'd rather have the tool find the
  subject's ends"; the tool's range is 121 to 126 planes. Every plane, hour and terabyte falls to about
  0.72 of the table (middle 2.83x: 213 to 222 planes, 15 h, 0.8 TB; `recheck.py` 5). State the base.
- Render time scaled linearly from a 52-plane stack is an upper bound: the 196-plane scarab first
  rendered in 41 to 45 s (improvement-opportunities section 11).
- "2x is a third of the time of 2.83x": 8.2 against 20.8 h is 0.39, about two fifths.
- The only measured tile (the pronotum, 153 planes at f/5.6 and step 13, about 2 mm deep at 0.9 to 1.0
  um a unit) sits at or below the table's low end at f/8, not at it.

## Verified

- The time model: G1 gives 1.27 s a plane for move and settle; it predicts 32.7 s a plane for night 7's
  P against 33.8 s measured (VERIFIED, `recheck.py` 3).
- Close tile 2.83x, f/5.6 1/4 s, sway, +79 / +75 % at f/8, best focus 48 units, lattice 42.7 / 15.1 px,
  cutoffs G1 0.696 / G3 0.756 / F1 0.724 / F2 0.672, warm-up 12 to 13 min, calibration 414 to 455 s,
  C: 145 GB, D: 56 GB, 2,546 px web preset, the 40 Mi px preview limit (`photo-export.rs` line 23),
  KR20 figures from the owner's README: as cited.
- Parallax and glint arithmetic (9.45 mm step, 2.1 to 4.5 degrees, 50 um and 40 px), 1 degree is 124 px,
  90 um depth of field, 636 MP and 7.6 GB: correct given their inputs.

## What is missing

- **Render memory.** Peak private memory runs 29 to 43 GB from 16 to 196 planes (c4-pair.md,
  frontier-impl README, improvement-opportunities section 11), so frame count is not the main driver;
  but night 7's P (41 planes, three groups a plane) left 1.1 GB available. A 300-plane tile with
  highlight groups (about 1,200 to 2,400 frames) is untested on 61.6 GB. Name it as a step 0 risk.
- **Highlight groups per tile.** One calibration plans the ladder from one view; each tile sees different
  glints, larger in pixels at 2.83x. "One calibration serves all tiles" needs the brightest site across
  tiles.
- **Dust** settles on felt and subject each time the enclosure is opened, and shows more at 2.83x.
- **A better by-hand surface.** Stage 1, once built, puts the subject on an aluminium deck (14 mm above it
  at closest focus, frame README), better than sliding a printed base on a printed floor. A manual
  micrometer XY stage under the pedestal is another by-hand route (ARGUED; not priced).
- **Prior art.** Microscope vendors ship per-tile extended depth of focus followed by stitching (ZEISS
  ZEN, "Acquiring a tile image with extended depth of focus"); thin samples, so no answer to parallax.
- **Export at 636 MP.** AVIF at that size and the develop's float buffers (7.6 GB each) are UNVERIFIED.

## The six decisions

- **D1 Step0:** yes, with the shutter set by hand (E1) and D: freed (E3).
- **D2 Pilot:** yes, only if step 0 passes and after E4 and E6 to E8.
- **D3 Insets:** yes.
- **D4 Hold:** no. The owner's frame README already says not to order the stage plates until the KR20s
  arrive, and to redraw them. The pilot cannot answer the light question: with lamps 100 to 250 mm away
  and D 120 to 260 mm, carrying the lights removes 0.32 to 0.72 of the glint shift, never all of it
  (DERIVED, `recheck.py` 9), and the pilot has no arm with the lights moved. Ask for light-arm holes in
  the redrawn plate instead.
- **D5 Oneshot:** yes, but as a second arm of step 0 (no move needed), compared at equal light (E11).
- **D6 Storage:** no.

## Applied (second pass, `a8b863fd8`)

Read by diff `b89762d9e..a8b863fd8` (the document, `tile_budget.py`, `tile-budget.txt`).

**E1 to E12 and the missing parts: all applied as written** (VERIFIED by reading each place section 9
names). Arithmetic rechecked: step 0 13 + 15 + 7 + 33 to 66 min = 1.1 to 1.7 h and 29 to 57 GB; pilot 3 x
(33 to 66 + 34) + 57 + 35 min = 4.9 to 6.5 h, 100 to 190 GB; step-target shift 33 to 71 px for a 1.5 mm
step; single shot 6 h and 13 h; inset 1.1 to 7.3 h; the 126-plane base is 0.74 of 171 (all DERIVED,
agree). My 4.5 to 6.7 h used the older marks, so the lane's figures replace mine.

**(1) The new figures.** Right, with three cautions.
- Step 0's 1.1 to 1.7 h and 30 to 60 GB leave out the single-shot arm that D5 recommends. With it: **1.8
  to 2.8 h and 36 to 71 GB** (DERIVED: 111 to 222 planes at 14.8 s plus a 13-minute warm-up), and the two
  stacks together pass one hold's 75 minutes. Section 1 should give the figure with the arm.
- The whole weevil's 8 to 26 h and 0.4 to 1.3 TB are for 14 tiles, while the text says 14 to 16; 16 tiles
  give up to 29 h and 1.5 TB. They are capture only: with a 15-minute settle and about 10 minutes of
  furnace for every 75 minutes of capture, rig time is about **10 to 39 h** (DERIVED, x1.33), before any
  warm-ups.
- "Today's f/8 step of 14" at closest focus (2.3) is DERIVED from the depth of field, not measured.

**(2) Step 0's pass line** (1.4 times at signal over noise power 10, the reduced-and-enlarged tile as the
failing input) is sound, with two additions: apply the reduction to each half-stack render separately, as
the method needs halves; and first reproduce the f/5.6 reading (1.96 from the 2026-11-23 renders) with the
same script, as the known-real positive.

**(3) "Holes: yes".** A cheap, reversible option (this review suggested it), but not evidence: the 0.32
to 0.72 rests on an unrecorded lamp distance and an assumed D, and nothing yet shows glints at seams are a
problem. Label it ARGUED and say the pilot's glint count can overturn it. It is not advice beyond the
evidence in the way "Hold" was, because it gates nothing.

**Smaller.** The step target's "fail input" (two windows on one level) is a null, not a failing input; a
planted step of known size is the failing input. k's expected size is per focus unit; the depth map's index
may be a plane index, so say which.

**The first half page** answers the owner honestly: step 0 first, the pilot conditional and attended,
whole animals last; no gain is presented as measured (1.7 to 1.9 DERIVED; 1.96 DERIVED from the f/5.6
table, with its caveat). Only the step 0 cost and the whole-weevil range need the two corrections above.

**Figures for the owner:** step 0 about 2 to 3 h of rig with the single-shot arm (1.1 to 1.7 h without),
36 to 71 GB, 15 minutes of his time; pilot about 5 to 6.5 h of a late evening, about an hour hands-on, up
to 190 GB; a whole weevil 14 to 16 tiles, 8 to 29 h of capture (about 10 to 39 h of rig with the heating
holds) and 0.4 to 1.5 TB; expected gain 1.7 to 1.9 times finer detail, not yet measured.

## Not checked

- The Sony and B&H specifications, the PMC papers and PTGui or Helicon pages (not opened).
- The October proposal's derivations beyond its statement of D.
- Lamp distance and B10 floor flatness (not recorded in the notes read).
- Whether the calibration at 2.83x would really choose about 13 s; the x2.74 scaling is the document's.
