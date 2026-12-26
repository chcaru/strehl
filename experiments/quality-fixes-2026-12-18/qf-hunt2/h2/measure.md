# Hunter h2: the black ground and the outline. The measure, written before any picture was looked at

Written from the records, from the code of the mattes, and from the loader alone. No crop had been opened.

## What is ground, and what is not

Light does not decide it. Two signs, both from the linear master:

- **Structure.** `r` = what a blur of 1.2 px keeps and one of 4 px does not, of luminance, over the noise that
  light of that level has. It is the ruler of `qf-groundkey/outline.py`. Root mean square in cells of 4 px.
  Open ground reads about 1 at any brightness. An edge, a hair or a crumb of dust reads 20 and more.
- **Joined.** A piece of structure belongs to the animal if it hangs together with the large piece, over gaps of
  12 px at most. Loose pieces are dust.

Where this cannot tell: smooth skin without grain, an unsharp limb, and glow on the ground all read 1. Those are
settled by eye with the picture lifted, and are marked "cannot tell" if the lift does not settle it.

"Black" is 2 of 255 or less in all three channels. "Would show" is 12 of 255 or more: on a black surround a
person sees it at full size. Between 5 and 12 it shows in a dark room only, and is said to be so.

## Four tests

Each works on a pair: the master, and the picture as chosen or as developed with the key. What a black px would
have been comes from the same picture developed without a key, where there is one. For the chosen pictures it is
the middle code that the picture itself gives to master light of the same amount, in 64 steps.

**A, eaten.** Cells with `r` of 12 or more, joined to the animal, that are black in the picture and would show.
Touching cells are one place. Its score is the sum of the codes lost. Places of under 6 cells (96 px) are dropped.
For Develop's key only what lies outside the line that qf-groundkey drew 12 px inside the animal is counted. That
lane left out hairs and thin edges, and it covered the rest.

- Why 12: half of what an edge reads, and twelve times ground.
- Fooled upward by dust joined to the animal, by true forks between hairs whose cells hold the hair's own flank,
  and by a rim's glow that reads as structure within 4 px of the rim. Fooled downward by faint hairs under 12.

**B, cut without an edge.** In a square of 9 px there is black (10 px or more) and there is picture that shows
(10 px or more at 16 of 255 or more), but the master's mean light on the lit side is under 1.5 times that on the
black side. So the picture has an edge where the animal has none. The black side would show. Touching px are one
place, its score is their number. Under 30 px it is dropped.

- Why 1.5: a true outline on this ground steps by 5 times and more. 1.5 leaves room for the slope of a round body.
- Fooled upward by holes that a deep pit makes, by a cut that runs in a limb's soft end where the shot has no
  edge either, and by an outline that is unsharp by capture. Fooled downward by a wrong cut that is feathered.

**C, light without structure beside black.** Px at 5 of 255 or more with no cell of `r` 6 or more within 6 px,
and black within 40 px. Touching px are one place, its score is the sum of codes. Under 400 px it is dropped.
This is glow left on the ground, a rim of ground kept along the outline, haze, and islands.

- Fooled upward by smooth skin and unsharp limbs at the outline: expected to be the most of it. By eye it is
  divided. Fooled downward by glow narrower than 6 px and by haze that has grain in it.

**D, the open ground.** Everything more than 100 px from structure that is joined to the animal: the share that is
not exactly 0, the highest code, and every piece over 0. In the linear master: means of 32 px blocks, and whether
they step along straight lines. A step is told by the mean difference across a line of 16 blocks (512 px), over
what the same difference reads at 200 places drawn by chance along the same ground. Over 6 it is flagged.

- Fooled upward by the slope of a glow. So the difference one block further out on both sides is taken off.

## The controls

- **Planted, A:** 30 pieces of real structure at the outline that show are set to 0 in the picture (a disc of
  12 px radius). **B:** 30 straight cuts through lit skin beside black (a half disc of 24 px radius). **C:** 30
  soft patches of glow on open ground beside the animal, 9 codes high, 40 px wide. **D:** 10 steps of 512 px, of
  1.5 times the spread of a block.
- **Clean:** the master through the picture's own tone, with a perfect cut: black further than 6 px from all
  joined structure and its holes. A, B and C must flag nothing there but what smooth skin gives C.
- **What makes it fail:** the same planted set with the discs put on ground instead of on structure (A must find
  none), and a cut that follows the true edge (B must find none).

## What is looked at, and the count

Whole pictures, in tiles: the three chosen pictures; the dragonfly, the lanternfly, the green scarab, the black
jewel beetle and the second beetle in crossed light with Develop's key. The twenty worst for each subject: seven
each of A and B and six of C by rank; if a test has fewer, the others fill up.

If time allows, **G**, on the windows alone: cells at the outline where the best single shot has structure and
the merge holds under a third of its amplitude.

## Changes, made after the first twenty places of the three chosen pictures had been looked at

The text above stands as it was; the first round's hits are counted in the results under "first round".

- **Test A has two more conditions.** It had flagged two things that are no faults. (1) The jewel beetle's picture
  fades out on purpose towards its lower edge, so its middle tone says nothing there. Now the expected code is
  multiplied by what the picture gives to the lit structure within 130 px over what the middle tone gives it.
  (2) The 4 px beside a bright rim: glow of the rim, not a thing of its own. Now a black cell counts only if it is
  at least half as light as the lightest cell within 14 px. A cut hair passes, for it is itself the lightest.
- What this can hide: a faint hair that lies within 14 px of a bright rim.
- **B and C are as they were.**
- **G was run late, and split in two.** The count of lost amplitude (`hairs.py`) also takes a rim that is blurred
  in the shot and thin in the merge, so its number is not used. Looking at its worst twelve showed hairs that
  had turned violet. They got a measure of their own, written after they were seen (`violet.py`, `pair.py`): a px
  is violet if its green is under half of the smaller of its red and blue. Its controls: a shot two planes on,
  against the sharp shot; and the same count the other way round between two masters.
