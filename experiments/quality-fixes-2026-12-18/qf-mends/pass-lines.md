# The green scarab's worst lost places mended: pass lines

Written and committed before the first run of this lane on any window or picture. A line that fails stays
failed in the record. No line is loosened after a number was seen. If a mend is taken out after a line
failed for it, that is said, and the first figure stays beside the second.

**The newer final** is the finished 16-bit file of 2026-12-27. **The candidate** is the same finish over
the same merge with the mends laid in. **A mend's part** is every px that its mask touches (over 0).
**Steps** are steps of 255 of the finished file.

## 0. Is there enough to work on

The three kept windows are asked by `lost` up to 500 px from a cut edge, and no nearer. If the px that it
judges are under 5 % of the animal, the lane stops there and hands back that figure.

## 1. Every mend is nearer the sharp shot

- **The sharp shot** of a mend is chosen without asking the mend: of all planes of the window, the pair
  of neighbours that shares the most finest detail (a blur of .5 px less one of 1 px, green, weighed by
  the light) inside the part; the first of the two. Not the plane that `lost` names, for beside a glint
  that may be the blurred one.
- **The figure**: that one shot is taken through the same finish. q is the root mean square distance of
  the candidate from it over the part, all three colours, in steps, over that of the newer final.
- **PASSED** when q is 0.90 or less at every mend in the candidate.
- **What must fail**, on the same parts and by the same figure: (a) a merge of three planes that lie
  twelve planes from the sharp ones; (b) the newer final blurred by 2 px. Each must give q over 0.90 at
  19 of 20 parts or more. (c) A blurred disc over a sharp glint: up to 12 places that `lost` itself calls
  soft are mended on purpose; those at which the author's eye sees a disc laid over sharp drawing are
  written down before any figure is asked. Every one of these must give q over 0.90. With fewer than 4
  such places (c) proves nothing, and that is said.
- **Grain cannot make the gain.** A mend of few planes shares its grain with the shot. In the merge, in
  the root of the light, the gain in mean squared distance must be over twice the variance that the
  noise model gives that shot there. A place that does not pass this is not mended.

## 2. Nothing else moves

In the finished 16-bit files, at px that no part touches: none moves by over 0.5 of a step. At px over
100 px from every part: none moves at all.

## 3. The ground stays black

Not one px that is 0 in all three colours of the newer final is over 0 in the candidate.

## 4. No light and no hair is lost

- Every px that moved by over 1 step is searched, by the search of the lane `qf-stripes`: a light is a px
  that is highest within 2 px and stands 6 steps or more over six of the eight places 3 px and 4 px round
  it. It fell if under four fifths of its height is left.
- A light that fell **is in the shots** if, through the same finish, the sharp shot of that very px (the
  pair that shares the most finest detail in 9 x 9 px about it, of all planes) holds half of its height
  or more within 1 px.
- **PASSED** when none is left that fell and is in the shots. What fell and is in no shot is listed.
- **Hairs**: no cell of 16 px in which the merge of today keeps a half or more of what the planes draw
  there keeps under a half after the mends (`lost(w, at='grid')` before and after).
- **What the search must find first**: 20 lights that the shots have, wiped by hand inside the parts.
  All 20 must be named.

## 5. Are the mends seen

Not the author's to say. The pairs are prepared so that a reader can be blind: the same crop and the same
display, the order by lot, twins and a planted fault among them, the key in another folder.

## Told besides, and no line

How much of the animal the windows cover; how many places were named, mended and refused, each with its
reason; the step along the edge of each part; the grain; the peak memory. No timing.

## Added after the first figures were seen

Line 1 failed by its first figure (README.md has it), and it stays failed. The figure held two unlike
things against each other: the candidate and the newer final go through the layer over the glints and the
restoration, and the shot, as this lane laid it in, went through neither. So a second figure is taken
beside the first, and it is written here before it is run: the same shots, the same parts, the same
distance and the same controls, but the shot goes through the layer and the restoration too. It is read
by the same 0.90, and it does not turn the line into a passed one.
