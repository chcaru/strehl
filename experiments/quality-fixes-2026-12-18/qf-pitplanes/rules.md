# Pit floors from the planes near them: the rules, fixed before any fold of a chosen range

Read before this was written: the table and crops of the review of slice 2, so the eye's planes at the
six places were known. Looked at: single shots, the depth map, and the two whole masters. No fold of a
chosen range was made or seen.

**1. The plane** (`rule.py`, `evidence`). In each cell of 16 px, the plane whose shot is most like the
shots before and behind it, in detail of 0.8 to 2.5 px. Two shots share no noise. The rings of a blurred
glint grow from plane to plane and agree less. A cell is FLOOR where that likeness is 0.9 or more, where
the cell stands within a quarter of the darkest it ever is and over 20 DN, where a glint's light sweeps
over it (twice as light within 30 planes), and where its finest detail is 3 times the noise.

- A pit is a disc of 40 px radius with 8 floor cells or more. Its range: the planes of its floor cells
  from their 10th to their 90th hundredth, and 4 more to each side.
- Why 4: at 40 floor cells by lot, a shot 4 planes off has 0.87 to 0.91 of the likeness and 0.61 to 0.64
  of the drawing of the shot at the plane; at 6 it is 0.62 to 0.66 and 0.33. MEASURED, `explore2.py`.
- What could fool it: a real edge that is sharp and glint-lit in one cell with the floor; a surface in
  front that is dark as well; a floor without drawing, which has no plane and is left out.

**2. The judge.** Another measure names one shot: of the planes at which the floor px are under 1.25 times
their darkest, the one with the most of the finest detail (1 to 2 px) over the noise model, one shot at
a time. THE FOLD THAT IS JUDGED LEAVES THIS SHOT OUT. The chosen recipe and the cure keep it, so the odds
are against my arm. Two forms before it failed on rims and were dropped before any fold; they stand in
the script.

- Figures on the hard floor px alone, green, detail of 2 to 8 px (blur 0.8 less blur 3): LIKENESS, the
  correlation with the judge's shot; SHARE, the slope on it (1 all of its drawing, 0 none).
- Fooled: likeness is pulled down by grain, and up by a glint's rim that both hold, so the mask leaves
  glints out. Share is not moved by grain, but sharpening raises it, so it is taken on merges only,
  before the restoration. The spread alone takes grain for drawing and is not used.
- Its ceiling is the likeness of the judge's shot to the next one.
- MENDED: against the cure, likeness up by 0.10 or more AND share up by 0.15 or more, and by the placebo
  less than half of either gain. WORSE: likeness down by 0.05.
- Must fail: grain laid on the cure until its spread is the judge's must not be MENDED; the shot 12
  planes off in place of the fold must not be MENDED.

**3. Flat places first.** The noise of a fold is measured by folding its even and its odd planes apart:
the spread of half their difference in detail of 1 to 2 px, at the flattest floor cells inside the masks
(the tenth with the least finest detail) and at bare ground. Foretold: where nothing is sharp all planes
are averaged, so N planes give the noise of one over the root of N. Nine in place of 182 then have 4.5
times the noise. Where the merge already picks a few planes the rise is less. 4.5 is the most it may be.

**4. The placebo.** The same range 24 planes on, same mask, same mix. It must not be MENDED at more than
one pit in twenty.

**5. The finished picture.** Mix = cure x (1 - mask) + range fold x mask, at the merge; then the bench's
`finish` with the glint limit at 3, and the owner's Develop settings. MASK: px of the disc under 4 times
the floor's light in the mean of the three middle shots, 4 px off all that is brighter, not in cells that
name a plane over 6 off the range; softened by a blur of 5 px.

- Seam: the bench's `seam` at the mask's edge, and the same with a hard mask (must be larger); and by eye
  at 4 times.
- Columns: chosen recipe, cure with limit 3, mine on that cure, the judge's shot.
- Blind: cure against mine for every pit, the shot beside, sides by lot. Hidden among them: 6 repeated
  with the sides swapped, 4 of one picture twice, 8 of cure against placebo mix. The question: which side
  is nearer to the shot in form and light? The answers are hashed before the key is opened. The judge is
  the author, who knows the faults: a reader who did not make it has to redo it.

**6. The places.** The six of the review (picked, four of them because the cure does little there). By lot:
24 in the new window (seed 26122), 8 in each of the kept windows `left` and `top` (seed 26123), from all
floor cells, 520 px or more inside what was kept, 96 px apart. The lot is not told whether the cure
already mends a place. `places.json` holds them with their ranges and judges.

**The verdict** is "yes" only if in the lot (40) mine is nearer to the shot blind at 10 or more, farther
at 2 or fewer, no seam is seen at four times, and the placebo does not win.
