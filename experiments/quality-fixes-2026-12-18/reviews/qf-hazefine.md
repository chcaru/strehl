# Independent review of lane `qf-hazefine`: the haze rule from size 1

Reviewer: `qf-review-hazefine`, 2026-12-24. I did not build what I review.

## Part one: the blind judgement (written at 15:49, before the key or any word of the lane's was read)

Opened so far: the four sheets and nothing else of the lane's. I cut them into native crops and
also looked at the two sides doubled by repeating pixels. Nothing was reduced. Each place shows
three pictures. I take the first two as the two sides (A left, B middle) and the third as one
captured plane, because it is out of focus at five places (ARGUED). Places count from the top.

| Sheet, place | Better | What differs | Sure? |
| --- | --- | --- | --- |
| beetle-1, 1 | B | A has a smooth green patch in the middle and a veil at the lower left; B keeps the grain | sure |
| beetle-1, 2 | alike | nothing I can name | fairly |
| beetle-1, 3 | B | A's green patch at the lower middle is a little smoother | weak |
| beetle-1, 4 | A | B has a green smear at the lower left over the dots, and a hair broken off at the top | fairly |
| beetle-1, 5 | alike | B a trace more grain | fairly |
| beetle-1, 6 | B | A has flat pale green patches with an edge beside the dark gap, and one at the lower left | sure |
| beetle-2, 1 | A | B has a hard-edged green patch at the right and a gap in the hair | weak |
| beetle-2, 2 | alike | the same smooth green spot in both | fairly |
| beetle-2, 3 | alike | the same smooth patch at the left in both | fairly |
| beetle-2, 4 | A | small bright hairs are a little brighter in A | weak |
| beetle-2, 5 | alike | nothing | fairly |
| beetle-2, 6 | alike | nothing | fairly |
| scarab-1, 1 | alike | flat ground with the same dark streaks | sure |
| scarab-1, 2 | A | B has dark specks inside the glint and a bright blob at the right edge | weak |
| scarab-1, 3 | B | A has green arcs under the long bright body, a halo | fairly |
| scarab-1, 4 | alike | nothing | fairly |
| scarab-1, 5 | alike | nothing | fairly |
| scarab-1, 6 | alike | one small orange glint has another shape | fairly |
| scarab-2, 1 | A | the glint at the right is swollen in B, with stripes above it; A's has the captured plane's shape | fairly |
| scarab-2, 2 | B | the glint at the left is swollen in A; B's is nearer to the captured plane | fairly |
| scarab-2, 3 | alike | nothing | fairly |
| scarab-2, 4 | alike | nothing | fairly |
| scarab-2, 5 | alike | the right glint is full in A, smaller and ragged in B; no sharp plane to tell which is true | unsure |
| scarab-2, 6 | alike | nothing | sure |

Count before the key: A 5, B 5, alike 14. Sure: B twice, A never.

## My pass lines for part two (fixed now, before the record is read)

1. **Bytes.** With the new switch unset, my own build of the lane's head and my own build of main
   give the same file, byte for byte, on one kept window in all three states of the rule on both
   folds. One differing byte fails. If no build is possible, the claim is not confirmed by me.
2. **Card and processor** give the same values with size 1 on the windows I fold. One differing
   value fails.
3. **Foreign light on a subject the lane did not fold.** Counted with the earlier review's scripts,
   the share at size 1 is not above the share at size 2, in the judged cells and over all skin. Any
   rise fails the line; a rise of more than a twentieth of the share is a harm.
4. **The count under another judge.** A count of my own, only where the captured plane is shown to
   be sharp and away from glints, points the same way on both of the lane's windows.
5. **The scarab's ground.** In an outline of my own the mean moves by 0.05 DN at most, and no
   patch of 8 by 8 pixels rises by more than three times the ground's own noise of such a patch.
6. **Noise by eye.** In the worst calm cell, at full size and with the same display for both, I
   cannot see more grain in the new side than in the captured plane itself.
7. **The switch.** Every value but 1 and 2 is refused, and so is any value while the rule is off.
8. **Memory.** The largest stack the owner makes still folds, or the program says why not. A silent
   wrong picture or a crash fails.
9. **The blind count.** The new side is preferred at least as often as the old.
