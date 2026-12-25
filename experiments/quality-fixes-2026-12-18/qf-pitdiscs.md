# The flat discs in pit floors: what makes them, and a cure as a replay

Lane `qf-pitdiscs`, 2026-12-24. Subject: the black jewel beetle. The question is the photographer's: the floor of
many pits is a flat green disc in the finished picture, though the sharp single frames have texture there.

Addresses are pixels of the full-size upright picture. DN are the sensor's steps above black, no white balance.
"Under the haze rule" is `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`, which the best masters of this beetle
carry; it is the baseline here. "Plain" is the engine's default.

The tool is new. The window's calls used here (`window`, `fold`, `along`, `written_by`, `w.why`) were built today and
were UNDER REVIEW when this was written. Whatever a conclusion rests on is checked in a second way.

## 1. My own diagnosis, before I read any earlier work on the pits

Written and committed before the earlier lanes' records, their review, the window lane's findings and the review of
the window's newer calls were opened. Three things reached me earlier all the same. The window lane's script
`beetle.py`, which I read to learn how to open the window, holds the addresses of the two pits, the planes 83 and 95
as the right ones, and how much grain an earlier lane found there. Its record says, among its checks, that the lower
clamp wrote 99.2 % of a pit on a beetle. And the shelf's card `pit-range` says that the floors stay flat to the eye.
So "the clamp" was a hint that I had. What I did was to test it, and to find why the clamp has work there.

The two places: the second pit at 4587, 3810 (`P2`), the upper half of the first round 4950, 3580 (`P1`).

**In two sentences.** Beside each pit is a very bright glint, and in the planes where that glint is out of focus the
rim of its light cone sweeps across the dark pit floor. The merge takes its smallest details from those bright rims
and its larger ones from the sharp planes, the sum comes out below black, and a last safety step then writes the
darkest value that any of the 131 planes has at each pixel: that is the flat green disc.

### What was seen, and with which call

1. **The disc is the darkest plane, pixel by pixel.** `w.planes` against `w.whole`, the kept whole render, with no fold:
   in the 36 pixels round `P1` 99.8 to 100 % of the values of each colour equal the least of the 131 planes to 0.001 DN; in the
   16 pixels round `P2` 97.7 to 100 %. MEASURED. `fold(w, {})` says the same within the discs' outlines: 99.0 to 100 %
   at `P1`, 93 to 98 % at `P2`. MEASURED. Under the haze rule it is 75 % (red), 97 % (green), 96 % (blue) at `P1` and 91
   to 97 % at `P2`. MEASURED on my replica of the fold, see below.
   A disc is not one plane but a patchwork of many: 45 planes hold the least green value somewhere in the 36 pixels
   round `P1`. The least of many blurred planes is smooth, so there is no grain in it. Each colour takes its own plane,
   so the colour is wrong too: the sharp plane has 0.55 of red to green at `P1`, the disc 0.40 (plain).
2. **Without that last step the merge is far below black there.** Mean green over the disc before the clamp: `P1` -1121 DN plain, -812
   under the haze rule; `P2` -112 and -101. The sharp planes have 256 and 284. MEASURED on the replica.
3. **Why it is below black: the sizes of detail come from different planes.** The replica splits the light at `P1`
   and `P2` by size of detail. From 16 px on the haze rule takes the right planes (82 to 85 at `P1`, 94 to 97 at `P2`). At 2,
   4 and 8 px it does not:

   | | planes with most weight at 2 px | 4 px | 8 px | 16 px |
   | --- | --- | --- | --- | --- |
   | `P1`, haze rule | 46, 47, 45 | 49, 48, 50 | 46, 47, 45 | 83, 84, 85 |
   | `P1`, plain | 46, 47, 45 | 49, 48, 50 | 51, 50, 52 | 46, 47, 45 |
   | `P2`, haze rule | 83, 82, 84 | 84, 85, 83 | 96, 95, 97 | 95, 94, 96 |
   | `P2`, plain | 83, 82, 84 | 84, 85, 83 | 88, 89, 90 | 101, 89, 97 |

   At `P1` under the haze rule the 2, 4 and 8 px parts carry -61, -254 and -642 DN of mean light where the sharp plane
   has -5, -8 and -8. The sum of all sizes is -919 DN, the sharp plane's 197. At `P2` the 4 px part has -359 for
   -258. The table with every size is in `qf-pitdiscs/by-size.txt`. MEASURED on the replica.
4. **What those wrong planes show.** `along(w.planes, ...)` cuts all planes open along a line through each pit
   (`qf-pitdiscs/cuts.png`, `P1` left, `P2` right, the first plane on top). The glint beside the pit is an hourglass of light. Its slanting rim
   crosses the pit at planes 45 to 60 (`P1`) and 80 to 90 (`P2`), far from the plane where the floor is sharp. At the middle of `P1`
   plane 48 has 1009 DN, plane 84 has 169. MEASURED.
5. **Why the merge prefers the rim.** The fine sizes rank planes by detail over noise. A rim of a thousand DN has more
   detail in DN than the grain of a floor of two hundred, though it is only a smooth ramp there. At 4 px and 8 px even detail over the plane's own light
   does not tell them apart: at `P1`, 4 px, the best rim plane has a contrast of 0.47, the sharp one 0.79, but at 8 px and in the upper half of the
   disc the rim wins by contrast as well (`scripts/contrast.py`). MEASURED. So a ranking by contrast is no cure by itself. DERIVED.

**Which two calls agree.** `fold` with the planes of `window` (the merge there equals the darkest plane) and `along`
(where the rim lies that the fine sizes were taken from).

**The second way.** Everything above that speaks of weights, sizes or the state before the clamp comes from my own fold in
Python (`scripts/replay.py`), written from the engine's source, not from the window's newer calls. It was held against
the engine's own fold of the same window, plain: half of all values differ by less than 0.0001 DN, 90 % by less than
0.002, 99 % by less than 0.9; the largest difference, 10.8 DN, lies in the brightest glint. MEASURED. The engine's fold itself is
within 0.125 DN of the kept whole render in the middle 800 pixels. MEASURED.

**How far it reaches.** Under the haze rule 32 % of the green values of the wide window lie below the darkest plane before
the clamp, 6 % by more than 50 DN; plain, 48 % and 18 %. MEASURED. So the discs are the place where the eye catches
it, not the only place where it happens.

**What this names as the step to blame.** Not the clamp: it only hides a sum that is wrong. The fault is that the sizes of 2, 4 and 8 px
choose their planes without asking which plane the larger sizes chose. ARGUED from points 3 and 5; the replay of the
cure is the test of it.

`written_by` and `w.why` were asked too and were waiting for the graphics card when this was committed. What they said
stands in section 2, whether it agrees or not.

## 2. What the bench said of its own, and what the earlier work adds or contradicts

The order was kept: section 1 was committed first, and read against the rest afterwards. Section 1 is as it was.

### `written_by` and `w.why`

Both agree with section 1 on the cause. Folds of the wide window on the processor, by the engine. MEASURED.

| Share that the lower clamp wrote | 16 px round it | 24 px | 36 px | whole wide window |
| --- | --- | --- | --- | --- |
| `P1`, haze rule | 1.00 | 0.99 | 0.94 | 0.23 |
| `P1`, plain | 1.00 | 1.00 | 1.00 | 0.39 |
| `P2`, haze rule | 0.98 | 0.90 | 0.76 | |
| `P2`, plain | 0.99 | 0.92 | 0.87 | |

`w.why(4950, 3580)` under the haze rule names plane 84 as the sharp one, plane 46 at 2 px, 50 at 4 px, 49 at 8 px and
83 at 16 px, and says that the lower clamp wrote a flat fill. That is section 1 in five lines, and right.

`w.why(4587, 3810)` names the weights rightly (83, 88, 87, then 94, 95) and **the sharp plane wrongly: 82**. The floor is sharp in 94
to 97. So its story is turned round: it calls the wrong planes near and the right ones "12 planes from the sharp one". The review of the
call had found the same. Had I started from this answer, I would have looked for the fault in the coarse sizes. My table has 94 to 97 at 8 px
there, a mean over the disc's middle; at this one pixel it is 87.

The replica under the haze rule, which section 1 leaned on, was then held against the engine's fold: in the middle 800
pixels 99.9 % of the values within 0.18 DN, the largest 0.22; over the whole wide window 0.45 and 1.5. The measure of section 3 gives the same figures on both.
MEASURED.

The engine's own sum before the clamp, asked by `fold(..., without='clamp')`: mean green over the disc -812 DN at `P1` and -101 at `P2`, the same as the
replica's; 99 % of the window within 0.09 DN, the largest difference 1.5. MEASURED. So the numbers "before the clamp" in section 1 no longer rest on my own code alone; the split by size still does.

### The earlier lanes (`qf-pitfloor.md`, its review, `qf-hazefine.md`)

- **They had it already** that 2 and 4 px take far planes and that the clamp writes the least of all planes. Section 1 found it again by
  another road. New here: at `P1` the 8 px size is wrong too, *under the haze rule*, and it carries the most of the missing light.
- **Their cures**: the haze rule from 4 px up, a floor on contrast at 2 and 4 px, a clamp that lifts the light and keeps the grain, a clamp by the planes near the coarse depth. All were
  refused, or left `P2` and the upper `P1` flat. That fits: the rim wins by contrast as well at 8 px.
- **Their "oracle"**, 2 and 4 px from the depth that the 32 px size names, kept 0.61 at `P1` and 0.86 at `P2` by their measure. It stopped at 4 px. Cure 2 below is
  its child, with the 8 and 16 px sizes in it, a group of planes for one plane, and a gate.

### The review of the window's calls

- Agreed: the clamp is the last hand and not the first cause; clamped is not flat; the label alone convicts nobody.
- **Where the two differ, first:** it says that in 65 % of its flat blocks the sum still held the grain and the clamp wiped it out. Section 1 says nothing of
  that and should have. Asked afterwards, the sum without the clamp in the two discs under the haze rule: `P1` strength 1.10 and alike 0.55, so part
  of the grain is there and the clamp does wipe it out; `P2` 0.57 and 0.26, so there the grain was lost before the clamp. MEASURED. Both are
  right, each at another pit. A cure that only lifts the light could at best mend `P1`.
- **Second:** the review gives the sum as 500 DN too low at `P1`. At 4950, 3580 the engine gives -43, -1054 and -358 in red, green and blue. Their mean is -485, so I take its
  figure for a mean of the colours and mine for green alone. DERIVED; its script was not opened.

## 3. The measure and the pass lines, fixed before any cured picture was looked at

Everything here is read on the merged planes in green light, DN, upright, before the glint layer, the restoration and Develop.

**Texture.** Fine detail is a blur of 0.8 px less a blur of 3 px, so about 2 to 10 px across. Both blurs see only the disc
(pixels beyond its edge have no weight), or the edge of the pit would count as texture. The disc is grown in the
baseline, not drawn by hand: connected values that the darkest plane wrote, lit, two pixels in from the edge
([first](qf-pitdiscs/disc-first.png), [second](qf-pitdiscs/disc-second.png): sharp plane, baseline, both with the outline). It
has 3,741 px in the first pit and 312 in the second. *Strength* is the spread of the fine detail over the sharp
plane's; *alike* is the correlation of the two. PASS: both 0.5 or more, at both places.

The sharp planes are 84 and 95. They are named by eye and by what the haze rule takes at 16 px. Two
automatic picks failed: "the most detail common to two neighbours" gave planes 66 and 103, the rim of the glint. The picker made the
merge's own mistake.

Inputs that must fail, and do (MEASURED): the baseline, 0.41 and 0.68 at the first pit, 0.24 and 0.60 at the second; the
plain default, 0.25 and 0.50, 0.23 and 0.58; planes five off the sharp one, alike -0.14 to 0.15; planes ten off, -0.10 to 0.03. The plane next to
the sharp one reads alike 0.97 to 0.98. An earlier form of the measure took a box round each pit; the baseline PASSED it at the second pit,
since the pit's edges carried it. It was thrown away before any cure was looked at.

| Line | How it is read | PASS |
| --- | --- | --- |
| Seam | round the half value of the mask, in arcs of 16 px: mean of the 3 px inside less the 3 px outside, less the same step in the sharp plane | mean at most 10 DN; no arc worse than 30 DN or than the baseline's worst, whichever is more |
| Calm skin | ten cells of 32 px by lot from the calmer third of the lit skin; the spread left over a blur of 1 px | each at most 1.15 times the baseline |
| Ground | the connected ground under 8 DN at a blur of 6 px; rings of 0 to 8, 8 to 16, 16 to 32, 32 to 64, 64 to 128 px and beyond from its edge | every ring and colour within 0.1 DN |
| Foreign light | the earlier review's count, written again: over the brightest of the 17 planes round the cell's sharp pair by 20 % and 3 DN | not over the baseline, 2.224 % of the skin and 2.071 % of the judged cells. 2 % of haze on purpose reads 2.347 and 2.192 |
| Reach | share of the values that change, and three places far from any pit | told, no line |

The cells, the discs and the twelve places of the blind sheet were drawn and kept first
([chosen-before.json](qf-pitdiscs/chosen-before.json), [places.json](qf-pitdiscs/places.json)). The four other pits were chosen by eye on a
small baseline; the skin and the glints by lot.

## 4. Three cures as replays

**No cure passes every line as they were fixed. Cure 2 brings the texture back at both pits and fails two lines.** The lines are not bent; section 6 says why I think that two of
them measured the wrong thing. That is for another reader to decide, not for me.

- **Cure 1.** Where the sum before the clamp falls out of the planes' range (by 2 to 4 noise spreads), the sizes 2, 4 and 8 px are summed again with every plane's
  weight times its share at 16 px.
- **Cure 2.** The 32 px size names a *group* of planes: all down to half of the greatest share, then falling by the 8th power. The sizes 2 to 16 px are summed
  again from that group only, ranked inside it by their own weights. Same gate, at 4 to 8 noise spreads. The gate is blended at each size's own scale. The final clamp stays.
- **Cure 3.** Cure 2 with no gate: everywhere.

Between 1 and 2 three things changed at once (the deciding size, the group, the gate), so what each is worth alone is not known.
Cure 1 failed since at 16 px the upper third of the first pit still takes planes 62 to 65, and since a small share times a very great fine weight still wins (`scripts/where.py`). MEASURED.

| Line | Baseline | Plain default | Cure 1 | Cure 2 | Cure 3 |
| --- | --- | --- | --- | --- | --- |
| Texture, first pit: strength, alike | 0.41, 0.68 FAIL | 0.25, 0.50 FAIL | 0.48, 0.65 **FAIL** | 0.98, 0.99 PASS | 0.98, 0.99 PASS |
| Texture, second pit | 0.24, 0.60 FAIL | 0.23, 0.58 FAIL | 0.88, 0.97 PASS | 0.96, 0.98 PASS | 0.96, 0.98 PASS |
| Mean light, first (sharp plane 256) and second (284) | 175, 194 | 171, 193 | 175, 251 | 252, 272 | 252, 272 |
| Seam, first pit: mean beyond the sharp plane, worst arc (DN) | 125, 5186 | | 104, 4126 **FAIL** | 131, 5610 **FAIL** | no edge |
| Seam, second pit | -24, 497 | | 6, 69 PASS | -2, 54 PASS | no edge |
| Calm skin, the worst of ten cells | 1 | 1.00 | 1.12 PASS | 5.65, 1.46, 1.24 **FAIL** | 5.65, 1.46, 1.29 **FAIL** |
| Ground, the worst ring (DN) | 0 | 0.148 FAIL | 0.101 **FAIL** | 0.041 PASS | 0.539 **FAIL** |
| Foreign light: skin, judged cells (%) | 2.224, 2.071 | 2.943, 2.776 FAIL | 1.903, 1.800 PASS | 2.098, 1.967 PASS | 0.147, 0.152 PASS |
| Reach: values changed at all, by over 0.5, by over 5 DN (%) | | 78, 49, 17 | 57, 25, 9 | 50, 23, 9 | 91, 49, 14 |
| Verdict | | | FAIL | **FAIL, two lines** | FAIL, two lines |

The baseline's seam figures are read along cure 2's edge (along cure 1's edge: 91 and 3468, -8 and 492). All MEASURED, green light, `scripts/measure.py`.

**A placebo.** Cure 2 with the group moved 24 planes on: alike 0.00 and -0.26, light 816 and 1007 DN, foreign light 14.6 %. Every line fails. So it is the
*right* planes that bring the texture, not any small group of planes. MEASURED.

Crops, from left: sharp plane, baseline, cure 2, cure 3; above at native pixels, below each pixel drawn 4 by 4:
[first pit](qf-pitdiscs/first-pit-cured.png), [second pit](qf-pitdiscs/second-pit-cured.png), [three places far from any pit](qf-pitdiscs/far.png).

## 5. The blind sheet

Twelve places, baseline against cure 2, left and right and the order of the rows by lot: [1](qf-pitdiscs/blind-1.png), [2](qf-pitdiscs/blind-2.png),
[3](qf-pitdiscs/blind-3.png). In each row the two at native size, then the same two at 4 by 4.
**The key is in `qf-pitdiscs/blind-key.json`. Judge before opening it.** My own choice is at the foot of this file, below the last heading, so that it does not give the key away here.

## 6. After the fact: what the two failed lines measured

None of this was fixed beforehand, and none of it turns a FAIL into a PASS.

**Calm skin.** The line takes more spread for more noise. Its cells were drawn from the calmer third of the *baseline*. The three failing cells are
calm there because the fault had wiped them: the darkest plane wrote 100, 94 and 87 % of them. A test that keeps the two apart: give every plane its own noise once more, make
everything again, and take the difference (`scripts/noisy.py`, `scripts/noise2.py`).

| Failing cell | Spread by the line | Added noise, cure 2 over baseline | Fine detail alike to its sharp plane, and to the next one: baseline | cure 2 |
| --- | --- | --- | --- | --- |
| 5104, 3504 | 5.65 | **1.42** | 0.47, 0.48 | 0.99, 0.93 |
| 3952, 3536 | 1.46 | 0.50 | 0.28, 0.29 | 0.98, 0.97 |
| 3824, 3600 | 1.24 | 0.98 | 0.89, 0.79 | 0.95, 0.82 |

So the extra spread is mostly detail that two exposures share. But one cell has 1.42 times the noise as well, and would fail a line of 1.15 for noise alone. There the baseline is a least of many
planes, which is smoother than any plane. Over all skin under 400 DN the added noise is 1.817 DN against 1.824. MEASURED.

**The seam at the first pit.** The mean of 131 DN comes from 4 of 37 arcs, which cross the glint; the baseline has 125 there. In the 33 arcs without a pixel over 3000 DN the mean is -13.5 DN (baseline
-14.7), the worst 208 (208). That is still over the line of 10. The step is there without the cure, so the line is not a test of the cure's edge at this place. Over the whole window, 3,546
arcs under 800 DN: beyond the sharp plane median 1.8 DN for the baseline's 2.4, 99 % under 62 for 68; the same contour laid 40 px aside gives 1.5 and 1.9. MEASURED.

**Is anything lost?** On 2,095 judged cells of 48 px, with the pitfloor review's measure (`scripts/cells.py`): cure 2 keeps more of the sharp planes' grain by over 0.1 in 243 cells
and less in 2, at 4056, 3640 and 3864, 3592. Of the 25,355 bright spots that baseline and sharp plane share it loses over half of the height in 0.08 %. Light off the sharp plane by over 10 %: 15 % of
the cells for 26 %. Cure 3: better in 367, worse in 5. MEASURED.

## 7. What the next attempt must know

No engine change is asked for: the condition was a cure that passes. This is what the next lane should start from.

1. **The idea holds at both pits; the lines need a second reader.** Before anything is built, somebody else sets the lines for noise and seam anew (noise by planes with noise added, the seam
   without glints and against the baseline's own step) and runs cure 2 unchanged on *another* subject's window. All here is one beetle, one window.
2. **32 px must decide, not 16,** and 16 px must be made again with the rest.
3. **The group needs a hard edge.** A share as a factor is not enough: fine weights differ by powers of ten.
4. **The gate is needed.** Without it the ground at the animal's outline rises by up to 0.54 DN, though the foreign light falls to a fifteenth. A gate by ground, for the gate by range, would keep both. ARGUED, not tried.
5. **It is not a full cure.** After cure 2, 5.7 % of the sites still lie outside the planes' range by over 2 noise spreads (20.3 % before), and the clamp still writes them.
6. **A blurred rim deceives every picker**, mine included: detail in DN, contrast, the common grain of two neighbours. What told the truth here was a larger size under the haze rule. Where 32 px
   itself takes the rim, this cure would paste the rim in. The two worse cells of section 6 may be that; not looked into.

If it is built one day, the shape would be this (DERIVED from the source, not tried):

- *Where.* `BandMerge` in `pyramid.rs`. `finish_with_report` sums each level from its own weights; for levels 0 to 3 it would, under the gate, take sums made from the group. `clamp_hull` stays as it is.
- *Switch.* `STREHL_PYRAMID_FINE_GROUP`, off by default. Unset, every byte as today, on the card and on the processor, and nothing allocated.
- *Cost.* The group is known only after the last plane. So either a second pass over the files, or the fine levels kept. Of all pairs of plane and place 2.2 % are needed, but every one of the 131
  planes is needed somewhere, so the second pass reads them all. The 32 px weights of all planes for a whole picture are about 31 MB. A second read is a cost that the photographer must accept
  himself. Not timed.
- A group holds 3 planes at the median, 5 at 90 %. A fold that keeps the best run of neighbours as it goes might do with one pass. ARGUED.

## 8. The toolbox on this job

The window and its calls were unreviewed when I used them.

**Used.** `window` and `w.wide` (the kept window; the first pit lies outside the middle place, so without `wide` half of the job was closed), `w.planes`, `w.whole`, `fold`, `along`, `written_by`, `w.why`, `render.held`, `detail.picture`.

**Good.** `along` is the best of them: one line through each pit showed the hourglass of light, and with it the cause. `w.planes` as an array made the first test one line of numpy. `written_by` was right.

**Written by hand, since no call gives it.**

| By hand | Because |
| --- | --- |
| The whole fold in Python, 160 lines (`replay.py`) | no call gives the sum before the clamp by size, the weights by plane, or a merge with one step changed. This was most of the work |
| `by_size.py` | which planes weigh at each size, over an area and not at one pixel |
| `eq.py` | which plane was the darkest, and how far the clamp moved the value |
| `measure.py`, `foreign.py`, `cells.py` | texture in an outline, seam, noise, ground, foreign light: every lane writes these again |
| `noisy.py` | planes with noise added, to tell noise from detail |
| `blind.py` | a blind sheet with its key |

**Missing or wrong.**

1. `python scripts/bench` fails in this worktree: there is no `__main__` yet. I worked from its README. In the help lane's copy, a search for my complaint named `window` and `fold`, not `lost` or `why`.
2. `w.why` names the wrong sharp plane at the second pit (section 2). It cannot be given a recipe or another build, so its folds had to be put in from outside by a private field.
3. `fold` does not take the PC's lock; only `render.held` does. The README does not say so. Each fold asked for alone waited a quarter of an hour in the queue, so four went into one hold.
4. `lost` wants the folder of the shots, which was closed to me, though the window holds the planes.
5. `without='clamp'` is there, but not that the engine's own switch for it takes `unclamped`; a first try with another word was stopped before it ran.

**What would have saved the day:** `a.sizes(place)`: for an area, each size's light, its planes and their weights, and the sum before the clamp. And a fold in Python that is held against the engine's, on the
shelf, so that a cure is ten lines. `scripts/replay.py` and `scripts/cure.py` are offered for that.

## 9. How to run it again

Scripts in `qf-pitdiscs/scripts/`; `replay.py` names the folder of the window's copy. In order: `run1.py` (first pass and two merges), `disc.py`, `measure.py choose`, `foreign.py`, `places.py`, `fix.py`, `try1.py`, `try2.py`, `try3.py`,
`placebo.py`, `measure.py <picture> <mask>`, `cells.py`, `noisy.py`, `noise2.py`, `seam2.py`, `seam3.py`, `after.py`, `calls.py`, `unclamped.py`, `sheets.py`, `blind.py`. Printed results: `results.txt`. The engine was `strehl-r5.exe` for the folds; the window was filled by an earlier build of the same day, so its folds are "for a look
only" by the tool's own word. Folds one at a time under the PC's lock, on the processor, `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`. No build, no whole render, no timing.

## 10. My own choice on the blind sheet

By eye before I opened the key: the cure in rows 1, 3, 4, 5, 9, 10, 11 on the left, in 7 on the right and, by little, in 2 and 12 on the right; no choice in 6 and 8. The key agrees with all ten. I was not blind
to the two pits and to the neighbourhood of rows 1 and 3, which I had seen before. So this is weak evidence, and the sheet needs another eye.

## 11. Round 2: a form for both windows

2026-12-24, after the independent review of round 1. The reviewer's five lines are fixed and not mine. Measured with the reviewer's scripts (`foreign.py`, `evaluate.py`, `planted2.py`, `comb2.py`), copied, only paths changed.
All figures are from replays in Python; no engine holds any of this. MEASURED unless marked. The replay is within 0.061 (beetle) and 0.143 DN (scarab) of the engine's fold at 99 % (the reviewer's figures).

**Why cure 2 failed on the scarab, and what follows.** Four things, each seen before the part that answers it was made:

1. A blurred glint wins at 32 px because its rim is a *large* bright shape. What gives it away is its light: at the next two larger sizes the plane is much lighter than the picture that is built from those
   sizes. The planes of a real hair or floor fit. So a plane is let in by its **light**, not only by its place in the row.
2. A dark hair fails that test, because the picture so far lies too low beside it. Foreign light only adds, so a plane whose own value at a pixel is *darker* than the picture so far is not suspected there.
   At 8 and 16 px this excuse lets the dark ring beside a glint in (a red patch at the right edge of pit 1, seen by eye, not by the lines); a hair needs it at 2 and 4 px only.
3. Evidence at 32 or 64 px kills hairs (kept 0.14 to 0.67 of today's). At 8 px a hair's own plane holds 0.64 to 1.0 of the greatest, the wrong planes of pit 2 hold 0.28 to 0.37. So the **key is held evidence at 8 px**.
4. The comb is not in the light. It sits in the nine channels that hold only the *difference between a colour's four sites*. From 4 px up nothing true is in them that the mean of all planes does not hold.

**The form (`U1`).** In the sizes 2 to 16 px every plane keeps the weight it has today, times

- `min(1, e / (h * greatest e)) ^ 16`, e the evidence that the haze rule holds. Size 2 px: e at 8 px, h 0.6. Size 4 px: e at 8 px, h 0.6, and at 16 px, h 0.2. Size 8 px: e at 16 px, h 0.5. Size 16 px: e at 32 px, h 0.5;
- `exp(-sum over the next two larger sizes of (max(0, a - 0.3) / 0.1)^2)`, a = ln((the plane's green + 20 DN) / (the picture built from the larger sizes + 20 DN)); a plane darker than the picture
  is let through. At 2 and 4 px the sum fades to nothing where the plane's own green lies 0 to 0.3 in the logarithm under the picture so far.

Then the averaging gate as it stands (the reviewer's idea c), the range gate from 4 to 8 noise spreads as in cure 2, and the nine difference channels: from 4 px up the mean of all planes, at 2 px without their smooth part.

**The five lines.** Cure 2 and seven of some 75 forms tried; all are in `round-2/tables/`. Foreign light: scarab, line 0.542 / 0.632. Hair: the least of nine over today, line 0.90. Comb: line 3.32.

| Form | 1 foreign | 2 pit 1, pit 2 | 3 hair | 4 comb | 5 ground, DN, beetle and scarab |
| --- | --- | --- | --- | --- | --- |
| cure 2 | 0.999 / 1.211 FAIL | 0.98/0.99, 0.96/0.98 PASS | 0.51 FAIL | 7.72 FAIL | 0.041, 0.063 PASS |
| E45g: 32 and 64 px agree (idea b) with idea a | 0.327 / 0.399 PASS | 0.96/0.95, 0.93/0.98 PASS | 0.55 FAIL | 8.76 FAIL | 0.001 on the scarab |
| D5: evidence at 8 px, no light term | 0.292 / 0.350 PASS | 0.81/0.81, 0.49/0.59 FAIL | 0.94 PASS | 1.48 PASS | 0.043, 0.589 FAIL |
| F2: light term, no excuse for dark planes | 0.362 / 0.426 PASS | 1.00/0.99, 0.92/0.98 PASS | 0.83 FAIL | 1.79 PASS | 0.038, 0.005 PASS |
| J1: excuse at all sizes | 0.311 / 0.369 PASS | 0.96/0.97, 0.92/0.98, a red patch left: FAIL by eye | 0.91 PASS | 1.85 PASS | 0.038, 0.005 PASS |
| **U1** | **0.320 / 0.380 PASS** | **1.00/0.99, 0.92/0.98 PASS** | **0.92 PASS** | **1.82 PASS** | **0.038, 0.005 PASS** |
| U3: light held against today's finished picture | 0.357 / 0.436 PASS | 0.99/0.99, 0.93/0.98 PASS | 0.91 PASS | 1.48 PASS | 0.040, 0.005 PASS |
| U5: against the darkest plane | 0.435 / 0.521 PASS | 0.98/0.97, 0.93/0.98, the red patch: FAIL by eye | 0.91 PASS | 1.87 PASS | 0.040, 0.005 PASS |

**Line 5 stays open.** The scarab's 348 px of ground are too few. It needs a window that has not been filled.

**Noise from the weights** (`noise2r.py`: the reviewer's way, weights held, two draws), U1 over today, median and 95 %:

| Area | Beetle | Scarab |
| --- | --- | --- |
| lit skin where cure 2 acts | 0.969, 1.03 | 0.966, 1.11 |
| dark ground where cure 2 acts | 0.939, 0.99 | 0.867, 0.99 (0.30 DN for today's 0.41) |
| dark ground where U1 acts | 0.939, 0.99 | 0.899, 0.99 |
| floors of pit 1, pit 2 | 0.833, 1.01; 0.990, 1.03 | |
| MUST FAIL, 2 and 4 px times 1.5, lit skin | 1.36 | 1.41 |

So the texture in the pits is not noise let through: the averaging gate stays in the group, where cure 2 had left it out. Part of the gain is the nine channels, which now carry the noise of all planes' mean. ARGUED.

**Other checks.** The placebo (keys and light taken from the plane 24 on) fails everything: pits 2.61/0.05 and 1.36/-0.03, hair 0.61, foreign light 18.5 / 21.8 %. Real thin things (`hairs.py`): of 269 on the scarab that today holds, 1.1 % lose over a tenth
(cure 2: 4.5 %); on the beetle 1 of 17, the same one as with cure 2. Seam: beetle 11.4 % at 90 % for today's 13.0, scarab 1.3 for 1.3. Of the blocks with texture today U1 breaks 4 of 4,260 on the beetle and 15 of 1,086 on the scarab.

**One step of each number.** Nine neighbours. Passing all: light allowance 0.2 or 0.4 for 0.3, 10 or 40 DN for 20, range gate 6 to 12 spreads for 4 to 8 (hair 0.94, ground 0.004: perhaps the better gate, seen last).
Failing one line by a little: light width 0.15 for 0.1 (pit 2 at 0.89), laxer keys (pit 2 at 0.85), stricter keys (hair 0.89), gate 3 to 6 (hair 0.89, ground 0.12).
The numbers were chosen on these very lines, pits and hairs. Lines 2 and 3 pull against each other, and the margins are thin: 0.92 for 0.90 on both. A third window must decide.

**By the window lane's `replay`, a second way** (04333034d merged for it, unread by a reviewer; `newway.py`: its lift, pyramid, weights, haze rule, gate and clamp, my factor). That merge is within 0.001 DN of the engine's fold at 99 %
on both windows. The first run did **not** agree: the scarab's ground rose by 0.457 DN, a FAIL of line 5. The reason is a part of the form that I had not named, and cure 2 has it too: **the floor**. Where all weights left after the factor sum to under 1e-30, my
replay keeps today's level; the new one takes the best of nothing. That is 16 to 25 % of the scarab's samples and 3 to 16 % of the beetle's. With the floor written in, both ways agree: where the form moves a value by over 0.5 DN, half are within 0.0001 and 0.015 DN and 99 %
within 0.19 and 0.41 (beetle, scarab), and lines 1, 2 and 5 read the same (scarab 0.320 / 0.379, ground 0.005; beetle pits 1.00/0.99 and 0.92/0.98, ground 0.038). Hairs and comb were not run the second way. The floor is a bare number in the engine's units: a builder must keep it, or put a better
rule in its place, such as today's level wherever the haze rule's greatest evidence is low.

**What it would cost in the engine** (DERIVED, not tried).

- The keys are evidence the haze rule holds already; it needs its slots at 2 to 8 px too. The nine channels cost nothing from 4 px up: their mean is summed today.
- The light term is dear. The picture so far is known only after the last plane, and each of the four sizes needs the one above it: **one read and four more** as it stands. U3 holds light against today's finished picture:
  **two reads**, passes all five lines, and leaves one pinkish patch of some 12 px (3960, 3608) that U1 does not. That is the form to build first, if a second read is accepted.
- One pass: slots kept apart by evidence *and* by light, the light judged at the finish. A slot is 15 numbers a site at 2 px and 6 at 4 to 16 px: 15.05 million sites x (15 + 6 x 0.328) x 4 bytes = 1.0 GB, five slots 5.1 GB a half stack. How many are enough
  is not known: slots by two keys may need more than five. Nobody has tried it.
- The form acts on 52 % of the beetle's and 81 % of the scarab's sites (fully on 13 and 45 %), so no tile is spared.

**What is still wrong.** Rims of the brightest glints on the scarab are more torn than today: green and red specks and short dark strokes at 4225, 4995 (`round-2/against-torn-glint.png`), 3700, 5385 and 4125, 4530. No line sees that. For the form:
`for-1-pit-1.png`, `for-2-pit-2.png`, `for-3-scarab.png`; in each, left to right: one sharp plane, today, cure 2, U1.

**Blind sheet.** `round-2/blind-1.png` to `blind-4.png`, sixteen places by lot, today against U1; key in `round-2/blind-key.json`. The scarab has no ground to draw, so it has a third glint instead. Not judged by me: I know the look of this form.

**The toolbox.** `replay` would have saved my own fold (160 lines), most of the work of round 1; `by_size` would have saved `lookin.py`, `ratio.py` and half of `lookform.py`. What they lack for this form: `vote` gets the weights but neither the **held evidence** nor each plane's
**light by size**; it cannot say the *difference channels* apart from the light; it cannot let a smaller size wait for the merged larger one; and it cannot tell *who won and why* at a pixel under a function of mine (`by_size` gives areas).

## 12. Round 3: the ground, the floor, the rims, and a subject nothing was tuned on

2026-12-24. Six fixed lines, the reviewer's scripts, the ground now bounded at 12 DN. With that bound **U1 and U3 of section 11 fail line 5** on both windows: 0.64 and 0.62 DN on the scarab, 0.15 and 0.15 on the beetle. MEASURED on replays unless marked; no engine holds any of this. The bench's `replay` is still unreviewed.

**Why blue rises.** On the scarab's ground within 64 px of the edge no plane is sharp. Today's sum there lies far under the darkest plane, and the last clamp writes that plane's value. Mean over 146,731 px, DN (`groundwhy.py`):
Darkest plane: red 1.93, green 10.50, blue 3.10. Today's sum: -18.96, -49.02, 0.48. U1's sum: -11.99, -29.69, 2.46. The clamp writes blue in 68 % of the px today and in 46 % under U1, green in 94 % under both.
The form lifts the sum of **all three** colours, most by its 16 px size (red 5.2, green 14.2, blue 1.5). Blue is only the colour that lies nearest to its darkest plane, so it alone comes out over it; the clamp hides the rest.
No single part does it. One part out at a time, worst ring: U1 0.64; no evidence keys 0.99; no light term 0.50; no excuse for dark planes 0.64; no change of the site differences 0.64; no averaging gate 0.64; no 16 px size 0.24;
floor at 1e-37 0.69, at 1e-10 0.16. The cause is that the form **acts at all where no plane has evidence**.

**The mends**, all in `fin.py`, none needs a further read:

1. **Ground rule.** The form acts only where the greatest held evidence at 8 px is over 2, wholly from 8 on. On the scarab's ground 75 % lie at the least value, 0.06; its flat blocks have 124 in the middle case, thin things 151. Without it Q1 still passes line 5, at 0.056 and 0.071: the rule buys margin, the other changes had brought it under.
2. **The floor has a name and a reason now: nobody is let in.** Where the best plane's factor is under 1/1000, today's level stays. It has no unit; the old floor had the engine's. Share of px where it writes, sizes 2, 4, 8, 16 px, among those out of the planes' range:
   scarab ground by the edge 0.98, 1.00, 0.95, 0.63 (95 % of it is kept out by rule 1 as well); pit 1 0.07, 0.06, 0, 0; pit 2 none; real thin things none on both; flat blocks 0.11, 0.11, 0, 0 (beetle), 0.24, 0.24, 0.08, 0.02 (scarab). Made hairs were not counted.
3. **Never worse.** Where the form's sum stays as far out of the planes' range as today's was (half as far: fading, as far: wholly), today stays. This is for the torn rims.

Two numbers also moved, on the evidence of section 11's thin plateau: keys at 8 px 0.7 for 0.6 and 0.25 for 0.2 at 16 px, range gate 6 to 12 spreads for 4 to 8. The result is **`Q1`**; **`Q3`** is the same with light held against today's picture (two reads).

| Line | Q1 | Q3 |
| --- | --- | --- |
| 1 foreign light, scarab, 0.542 / 0.632 | 0.356 / 0.427 PASS | 0.398 / 0.485 PASS |
| 2 pit 1, pit 2 | 0.99/0.98, 0.95/0.98, nothing flat left: PASS | 0.99/0.97, 0.96/0.98 PASS; a flat brown patch of 20 px is left at 3960,3608, outside the two pits |
| 3 least made hair | 0.94 PASS | 0.94 PASS |
| 4 comb, scarab, 3.32 | 1.35 PASS | 1.16 PASS |
| 5 ground, worst colour in the worst ring, beetle, scarab | 0.012, 0.002 PASS | 0.012, 0.001 PASS |
| 6 noise on dark parts over today, middle and 95 %, beetle, scarab | 0.93 and 0.98, 0.94 and 0.99 PASS | 0.93 and 0.98, 0.89 and 0.99 PASS |

Line 6 is weak. On the scarab Q1 acts on only 227 dark px, Q3 on 323 (over the 152,587 where cure 2 acts: 0.87 and 0.98 for both). The clamp writes 100 % of the scarab's, today and under both, and on the beetle 96 % today, 93 % under both:
the noise seen there is the darkest plane's. **My arm made to fail it (two finest sizes times 1.5) passes it** at 1.09 and 1.30 on the beetle, 1.04 and 1.12 on the scarab. So line 6 has not been shown to catch a bad form. In pit 1 that arm reads 1.34, Q1 0.91; in pit 2 1.52, Q1 1.02.
**What the ground rule leaves alone.** Beetle: 6 of 273 flat blocks, 2 of 34 thin things. Scarab: 39 of 547 flat blocks, 0 of 340 thin things. No pit. Seen in `left-alone-scarab.png` and `left-alone-beetle.png` (three places each; today, U1, Q1, Q3): ground, or a dark hole
with no plane sharp in it. U1 had painted patches and a blue band there. Flat blocks mended: beetle 0.80 and 0.79, scarab 0.65 and 0.57. Texture broken: 3 and 2 blocks on the beetle, 7 and 5 on the scarab.

**Torn rims, a number** (`rims.py`): of the px round glints over 6000 DN, the share under half or over twice the middle of their 5 x 5, in any colour. Scarab: today 4.95 %, U1 5.78, **Q1 4.64, Q3 4.46**; Q1 without mend 3 5.98. Beetle: 2.94, Q1 2.45, Q3 2.49.
So over all they are better than today. Single places are not: the worst three, 3697,4887, 3643,5812 and 3850,5541, are in `against-1-rims.png`. A sharp plane alone has up to 4.4 %, so part of it is in the shots.

**Neighbours.** Thirteen, one number moved at a time: keys laxer (section 11's) and stricter (0.8, 0.3), light width 0.15, allowance 0.2 and 0.4, 10 and 40 DN, gate 4 to 8 and 8 to 16, ground rule 1.4 to 2.8 and 4 to 16, mend 3 at 0.35 to 0.7 and 0.7 to 1.4.
**All thirteen pass lines 1 to 5**; the nearest are hairs at 0.90 with gate 4 to 8, pit 2 at 0.92 with the laxer keys. Line 6 was not run on them. The placebo (keys and light of the plane 24 on) fails lines 1 and 5 on both windows and line 2 on both pits.
Real thin things: scarab 0.7 % of 269 lose over a tenth (U1 1.1), beetle none of 17.
**Second way** (`newway3.py`, the bench's lift, weights, haze rule and clamp, my factor and finish): their merge is within 0.001 DN of the engine's fold at 99 % on both. Where Q1 moves a value by over 0.5 DN, both ways agree within 0.23 (beetle) and 0.50 DN (scarab) at 99 %, and lines 1, 2 and 5 read the same to the last digit given. Hairs, comb and line 6 were not run this way.

**The dragonfly** (two crossed wings, no number changed, 684 px from every cut edge; my replay is within 0.095 DN of the engine's fold at 99 %):

- Foreign light **rises: 0.960 / 1.043 today, Q1 1.032 / 1.134, Q3 1.049 / 1.154. A FAIL of line 1** if today is its bound. 63 % of the new px lie in five clumps. The largest (2956,3448, `for-2-dragonfly.png`, top) is a membrane that today fills flat and the form gives back,
  slightly too light, just over the count's 1.2 times. The middle row is a red reflection. Over 1.5 times the limit both have 0.12 %. That it is harmless is ARGUED, not shown.
- Comb: today 0.52 %, both 0.06. Flat blocks mended 0.53 and 0.52 of 171; 2 of 3,829 broken. Torn rims 1.35 %, 1.33, 1.28. Noise on lit skin 0.97 of today's. **No ground and no dark part** under 12 DN so far from the edges: lines 5 and 6 say nothing here.
- By eye: veins stay whole, membrane comes back where today is flat (`for-2-dragonfly.png`), but not everywhere (`against-2-dragonfly.png`: the sharp plane's grain is still missing in all three).

**Twelve faults that another lane found** in the scarab's kept window (`qf-scarabfaults`), `twelve-1.png` to `twelve-3.png`: the sharp plane, today, Q1, Q3. The plane was picked by eye before a form was seen (`planes-1.png`, `planes-2.png`; `twelve_pick.py`). Texture is strength/likeness against it over 48 px.

| Place | Kind | Today | Q1 | Q3 | By eye, Q1 (Q3 where it differs) |
| --- | --- | --- | --- | --- | --- |
| 4276,4444 | tile edge | 0.90/0.93 | 0.95/0.99 | 0.95/0.99 | **mended** |
| 4190,5240 | flat | 0.38/0.33 | 0.88/0.91 | 0.91/0.91 | **mended** |
| 4371,4937 | flat | 0.30/0.57 | 0.85/0.98 | 0.44/0.96 | partly: the crumb is back, a grey hole in it |
| 3990,4785 | colour | 0.36/0.82 | 0.84/0.95 | 0.56/0.88 | partly: the dark hole is gone, some violet stays |
| 3950,3940 | flat | 0.49/0.74 | 0.54/0.84 | 0.55/0.84 | partly: white grains back, the fine grain not (24 px from the cut edge) |
| 4484,5320 | flat | 0.40/0.62 | 0.46/0.62 | 0.46/0.62 | partly: the comb is gone, the olive patch stays |
| 4137,4517 | combed glint | 0.14/0.55 | 0.71/0.98 | 0.19/0.58 | partly: ring and maze gone, a fine weave round it (Q3: left) |
| 4290,4640 | flat | 0.96/0.94 | 0.95/0.97 | 0.95/0.95 | left: wedge smaller, tan smear larger |
| 3960,4561 | squared glint | 0.29/0.43 | 0.31/0.51 | 0.31/0.47 | left: narrower, still square, new faint rings |
| 3889,5698 | ringed glint | 0.24/0.40 | 0.35/0.69 | 0.28/0.71 | left: beads beside it back, a new weave at its rim |
| 4500,4720 | black px, from the joining | 0.19/0.79 | 0.75/0.99 | 0.19/0.80 | left: they are in the plane itself |
| 4866,4974 | ghost, made after the merge | 1.92/0.47 | 1.93/0.47 | 1.93/0.47 | left: no fault in the merge, nothing changed |

**By eye Q1 mends 2, mends 5 in part, leaves 5, makes none worse as a whole; Q3 2, 4, 6.** Of the eight that the merge alone made: Q1 2, 5, 1. By the script (both numbers 0.5 or more) 2 of 12 pass today, 8 under Q1, 5 under Q3; it is blind to the smear at 4290,4640 and to the black pixels.
The kinds it was not made for: the tile edge goes; glints get narrower but stay square and take on faint rings or a weave; the ghost is not the merge's.

**For a builder** (DERIVED): rule 1 reads the greatest evidence at 8 px, which the haze rule holds. Mend 3 needs today's sum and the form's at the finish, both at hand in Q3's second read. Q3 is still the one to build first; its price against Q1 is the brown patch at 3960,3608 and weaker glints.
**Blind sheet:** `blind-1.png` to `blind-4.png`, sixteen places by lot over all three windows, today against Q1; key in `blind-key.json`. Not judged by me; I saw the first page while checking that it was drawn rightly. All files: `round-3/`.

## 13. Round 4: the review's conditions, five flat places, and the builder's findings

Everything here is replay, MEASURED unless marked, made by me and **not reviewed**. Exact arithmetic: `qf-pitdiscs/q3-spec.md`, "Changed in round 4". Scripts, tables, crops: `qf-pitdiscs/round-4/`.
**A slip of mine:** a wrong delete pattern emptied two of my own working folders. The scarab's arrays were made again from its planes, or copied from the reviewer's folder; today came back equal to the last bit.

**The made hairs beside and over a glint** (`made-hairs.md`: case and line of 0.9 committed before a form was run; eighteen hairs in the scarab's window). Over today, least of those that today holds:

| Form | Beside (6 of 12 held) | Over (2 of 6 held) |
| --- | --- | --- |
| Q3 as reviewed | **0.66 FAIL** (0.67, 0.66) | 1.01 pass |
| 2 px differences from the mean of all planes near glints (the review's mend) | **0.63 FAIL**, and one that only Q3 holds falls from 0.94 to 0.64 | **0.84 FAIL** |
| the whole 2 px size from that mean (must fail) | FAIL | FAIL |
| **round 4** | **0.64 FAIL** (0.71, 0.64, 0.89) | 1.00 pass |

So **line 1 of the made hairs fails, before and after.** The two worst are 2 px wide, 3 and 6 px from a glint. The loss is in the 4 px size: the key of 8 px names the glint's plane. Six softer keys were tried: the best reach 0.72 and give two fifths of the foreign light's gain back. The first (3890,5001) looks no worse than today; the other (4611,5248) is poorer (`made-hairs-against.png`, `made-hairs-for.png`: sharp plane, today, the fade alone, the fade with the new 2 px rule, the review's mend). Of the six hairs that today loses, Q3 brings back three.
"Today stays" does **not** hold back a bright hair over a bright glint: 1.00 with the rule and without. The review's argued case is closed.
**Condition 2, the weave.** The review's mend cures it on the scarab but draws hairs ragged, and leaves it on 7.8 % of the beetle's glints. Taken instead: the smooth part of the differences is taken away twice over, but never more than is there, never against its sign. No map of glints, no new read.
**Condition 3, the floor.** The fade (1e-12 to 1/1000) rounds and softens the corner at 2910,3446, and does not cure it: today's flat patch beside it is smaller, a shorter, softer edge stays (2 px light: nobody let in there by 1e-5 to 1e-8). A lower fade moves the edge, no more. The brown patch at 3960,3608 is on the **beetle**: it halves, and does not go (`floor-corner.png`, `floor-brown.png`).
**Planes without weight** no longer count for the floor: 0.05 % of the scarab's values move by over 5 DN, none of the five places does.
**Noise** from the merge's own variance: 4.0 % of the scarab's values move by over 5 DN, nearly all in glints; no line changes its verdict there.

**The scarab's five places** (`five-places.png`; `five*.py`: the form again with one rule out at a time; strength/likeness against the sharp plane in a box on the flat part, bright px left out):

| Place | Today | Reviewed | Round 4 | What held today's value | Mended? |
| --- | --- | --- | --- | --- | --- |
| 4371,4937 | 0.36/0.54 | 0.77/0.67 | 0.86/0.95 | the 1/1000 floor at 2 and 4 px (best plane 4e-5) | **yes**, the grey disc is gone |
| 4290,4640 | 4.26/0.34 | 3.89/0.08 | 1.09/0.81 | the floor at 2 and 4 px | **yes**, wedge and sliver gone; an olive tint stays |
| 4500,4720 | 0.53/0.63 | 0.76/0.85 | 0.83/0.85 | the floor, in part | partly: the brown sheet has grain again. The dark px at the glint are in today's merge too |
| 4484,5320 | 1.67/0.07 | 1.64/0.10 | 1.63/0.10 | **the range rule**: today's sum lies inside the planes' range, so the form does not act | **no** |
| 3950,3940 | 0.80/0.88 | 0.69/0.90 | 0.69/0.90 | **none**: the form acts (mask 0.85) and is soft; "today stays" costs 0.08 of it | **no** |

- **4484,5320:** with the range rule out it is 0.87/0.86 and every line on the scarab passes, but one of the nine made hairs falls to **0.84**: line 3 fails. So the rule stays. A second trigger (act too where today is lighter than the form at 8 px) keeps the hairs and only brings the likeness to 0.36: not taken.
- **3950,3940:** the grain is real (the next planes share 0.98 of it). Sharper keys, narrower keys, no light test, no excuse: 0.67 to 0.73, none mends it. **By the figure it is softer than today** (0.69 for 0.80), a little closer in pattern. 24 px from the cut edge. The choice of planes is not the cause; what is, I did not find.
- **So the sentence of step S3 still fails on the scarab at two places, and by a little at a third.**

**All lines, the final form against today** (the reviewer's scripts; line 6 and the clump line as the review wrote them). In brackets the reviewed Q3.

| Line | Beetle | Scarab | Dragonfly |
| --- | --- | --- | --- |
| 1 foreign light, % (median, second count) | 2.21/2.05, today 2.22/2.07 | 0.40/0.49, today 0.54/0.63 **pass** | 1.07/1.18, today 0.96/1.04 **FAIL** (1.05/1.15) |
| 2 both pits, strength/likeness | 0.99/0.99, 0.94/0.98 **pass** | | |
| 3 nine made hairs, least over today | 0.94 **pass** | | |
| 4 comb, % | 0.04 (0.07), today 1.32 | 0.36 (1.16), today 3.32 **pass** | 0.03 (0.06), today 0.52 |
| 5 ground, worst ring, DN | 0.006 **pass** | 0.002 **pass** | none there |
| 6 grain of drawn noise over today, median, 1 in 20 | 0.88, 1.01 **pass** | 0.82, 1.05 **pass** | 0.92, 1.11 **pass** |
| clump line: confirmed too light, % of the skin (two draws differ by 0.01) | 1.96, today 1.99 **pass** | 0.04, today 0.10 **pass** | 0.32, today 0.27 **pass** |
| new weave, glints (line: 1 %) | 10 of 257 (63) **FAIL** | 1 of 672 (141) **pass** | 1 of 135 (12) **pass** |
| torn rims, % | 2.30 (2.49), today 2.94 | 3.93 (4.46), today 4.95 | 1.16 (1.28), today 1.35 |
| flat blocks mended; good ones broken | 0.81; 2 | 0.59; 6 | 0.53; 3 |

The beetle's leftover weave is 30 to 55 px a glint; in the five worst places I see none by eye (`left-weave-beetle.png`). The reviewer's mend leaves 20 there.
**Neighbours.** The thirteen of round 3 and four of the new parts, all on Q3, all lines, on every window, the nine hairs and the made hairs at glints: **every neighbour gives the form's own verdict at every line but one** (`tables/`): the smooth part taken away 3 times leaves new weave on 2 of the dragonfly's 135 glints, 1.5 %. The nearest to a bound: averaging range 4 to 8 at the nine hairs, 0.90.
The upper end of the evidence ramp, 8, is held by **no** line (2.8 to 16 all pass): said in the page.
**The page checked:** the form was written a second time from the page alone (`q3.py`, one read for four sizes): the reviewed Q3 comes back within 0.0001 DN at 99 %, farthest 0.16 (scarab). `make-ref.sh` as one command gives the same hashes.
**32-bit sums:** 32 against 64 bits: 99 % 0.0005, where it moves 99 % 0.0010, 1 in 100000 0.017, farthest 0.09; px over 0.5 DN 0 of 3607200; the same verdicts.
**No fresh window** of the scarab (`faults-1`, `ground`) had appeared at the end.

**My head** (ARGUED): round 4 is better than the reviewed Q3 at most places I looked at, and worse only by little (one made hair 0.89 for 0.93; foreign light on the dragonfly 1.07 for 1.05; one good block of the scarab more). Build the four changes. It does not finish the scarab: two floors stay, and thin hairs hard by a glint lose a third. Whether that is the owner's price is for an eye on a whole picture.
