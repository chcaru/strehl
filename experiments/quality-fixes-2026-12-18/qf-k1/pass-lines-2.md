# Part 2: why the place at 4898, 3593 stays dark under both cures. Pass lines

Written before any px was counted for it, and cut to two lines by the words of a reader
(`reviews/k1-lines-read.md`, second section, on `impl/qf-review-colourplanes`). It runs after part 3.
If part 1 finds that the dark px do not stand at the least of all planes, this page falls.

**The question.** At (ii), 4898, 3593, the light in the middle is 5.1, 16.5 and 8.3 DN (red, green,
blue) without the haze rule, with it, and with the second read as well. The sharp pair has 7.8, 19.7
and 11.9. At four other places of the lead the second read brings the drawing back. What is different
here?

**No "because" is promised.** That the second read is not called in at a place does not show that it
would help if it were.

## What the code says already

VERIFIED by reading `pyramid-pit-floors.rs` and its page, `qf-pitdiscs/q3-spec.md`.

- The second read stands in the picture by a mask, 0 to 1. The mask begins where the sum of the first
  read, before the last clamp, lies **6 noise spreads** outside the planes' range, and is whole from
  12. Two more things can only lower it: too little evidence at 8 px, and "today stays", where what was
  made came no nearer.
- It takes the worst of the twelve samples of a cell of 2 px, and carries it 4 cells each way.
- It makes the sizes 2 to 16 px anew and no others. Light that is missing in larger sizes stays missing
  with the mask at 1.
- The numbers 6 and 12 are in the code, and no switch reaches them. 3 to 6 was tried when the form was
  made, and failed on hairs and on the ground (`q3-spec.md`, section 5).

The sum is no light and is free to lie under zero, which beside a glint it does. So whether the second
read is called in at (ii) is open. The drawing lost there falls from .541 to .226, so it acts in a part
of the disc.

## What is read

- The kept window, its two kept folds, the least and the greatest of all planes, and arm 1 without its
  last clamp, all as in part 1.
- **Fold M: arm 2 once more**, for its mask. The engine writes the mask beside the light
  (`pits-processor.f32`), and the bench's `fold` throws it away. So the engine's own command is called.
  Its light must be the kept arm 2 to the bit, or nothing is read from it.

**Classes of px**, by green, over the inner part of the window. *Left*: at the least in both arms.
*Lifted*: at the least in arm 1 and over it by 1 DN or more in arm 2. Only px where both shots share
drawing at twice their grain (`strong` of `places.py`), for noise alone lays the least of 131 planes
some DN deep, on black ground as well. The count without that is told beside it.

**Places.** Stay dark: (ii); *lost* 3639, 4559; 3430, 3051. Come back: haze 5041, 3535; strip 4294,
3641; sliver 3914, 3586; (i) 4045, 3560; 4801, 3186. Discs of 25 px.

## Line 1. The second read is not called in where it stays dark

**Bar:** at each of the three places that stay dark, the mask is under .1 on 80 in 100 or more of the
*left* px. A place with under 60 of them is "cannot tell".

**Must fail:** the same with the mask turned half round over the part, and with the mask moved by 64
px. If either meets the bar, a mask that is 0 nearly everywhere meets it by itself, and the line cannot
tell. The share of all judged px with a mask under .1 is told beside it.

**Told with no bar, for it is half built in:** at the five that come back, the share of the *lifted* px
with a mask over .5. A px that differs between the arms has a mask over 0 by the way it is made.

## Line 2. The range, or something else; and which sizes lack the light

The mask is worked out from the range alone: the sum, the least and the greatest, the noise of the
window's own record and of the darkest plane, then the growing and smoothing of the page.

**My arithmetic must be right first:** over the whole part the engine's mask is nowhere over the one
from the range alone by more than .02. **Must fail that:** the same with 8 and 16 in place of 6 and 12.

**Bar:** of the *left* px with a mask under .1, 80 in 100 or more have a mask from the range alone
under .1 too. Then the range keeps it out. If 20 in 100 or fewer have it: "for want of evidence, or
since what it made was no nearer; which of the two is not told". Between the two: both, with the
shares.

**Told at each of the eight places:** the light missing in the middle, taken apart by size, as the
share that lies in 2 to 16 px and the share over that. If over half lies over 16 px, the second read
could not give it back even where it is called in, and the first sentence says so. It is the sum less
the pair, parted with the bench's own `gaussian` and `differences`: close to the merge's own levels and
not the same. Told as well: by how many DN and spreads the sum lies under the least.

## What I will say

| Line 1 | Line 2 | |
| --- | --- | --- |
| met | the range | "The second read is not called in there: the sum lies too few spreads under the planes." Whether it would help if it were is not shown |
| met | something else | "It is not standing there, for want of evidence, or since what it made was no nearer" |
| missed | any | "It is called in there and leaves the place dark all the same." With the sizes that lack the light |
| cannot tell | any | Nothing but the figures |

No outcome asks for an engine change. What tells the two kinds of place apart over the whole part, and
what the haze rule does at (ii), are left alone until an eye has seen these 3 DN in a finished picture.
