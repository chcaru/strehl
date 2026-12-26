# Between its two hands

**What one sees.** A beetle on black, near, seen from above. It shifts its weight: long hind legs swing
like oars and a claw crosses over, or a feeler uncurls and a foreleg reaches in. Light slides over the
back. Half-way it stands still for a second, and is even. That animal never lived. It goes on, settles,
and shifts back. The still is that moment, the whole animal at the photograph's own size.

**Why it moves so.** The film only runs from the photograph to its own mirror image and back. What is
the same on both sides cannot move. All that moves is where its left is not its right: how it grew, how
it was set, where the lamp stood. So each beetle has its own gesture, and nobody drew it.

## How it is made

    python make.py --master P --outline M --out FOLDER

1. The body is what a disc of a fifth of its half width can reach. The rest are limbs. The axis is the
   line in which the body best covers its own mirror image.
2. The body: the seam is found row by row, the two edges are laid on each other, broad colour follows by
   optical flow. All of this is smooth.
3. Limbs: each has a middle line, root to tip. Left and right lines are laid joint to joint by width and
   colour. Angles and lengths move, so a leg swings and bends and never shrinks across.
4. Skin: broad light mixes. Fine grain does not mix, but changes hands grain by grain, each at its own
   moment, along borders where both sides are alike. In a band at the seam all grain is from one side:
   there an exact mirror image looks like a blot of ink. On a limb the hands change along its length.
5. The film stands 1.75 times nearer than the whole animal, at the height where most motion is in sight.
   The same rule chose the scarab's hind legs and the rainbow beetle's head.
   An edge of the frame that cuts the body lets it go into black over a tenth of the height. The fade
   is the same at every moment and on both sides.

`--check` runs the check, `--look 0,a.5,.5` draws moments. A small copy: set `SS=.75`.

**Captured:** the photograph. **Invented:** all motion, and the animal half-way. **Chosen, not found:**
the speed, the rests, and the order: the head goes first and the last foot last.

## The check

MEASURED, author-run, on the whole animal, share of its pixels that differ by more than 2 of 255:

| | Green scarab | Rainbow beetle |
| --- | --- | --- |
| half-way against its own mirror image, beside the seam | 0.0 % | 0.0 % |
| the same, with the band at the seam | 16.3 % | 18.0 % |
| control: the photograph against its mirror image | 99.0 % | 98.6 % |
| first moment against the photograph | 0.0 % | 0.0 % |
| last moment against the mirror image | 0.0 % | 0.0 % |
| control: a tenth of the way against the photograph | 97.3 % | 92.2 % |
| fine grain of the skin half-way, share of the photograph's | 95 % | 93 % |
| control: the same if the two were only mixed | 50 % | 52 % |

The grain measure can be fooled by hard borders between grains. The crops were looked at for that.
Films as packed, fine detail from one frame to the next. By a gentle measure (the mean difference from
a copy blurred by 1.2 px) it changes by at most 3.1 %, and by 1.2 % where the film closes. By a
stricter one (the mean Laplacian, a second agent's) it jumps twice, where a whole picture stands in
the stream: 7.0 % at 8.3 s and 9.0 % at 15.4 s on the rainbow beetle, 6.6 and 7.0 % on the scarab.

## On the next beetle

Any beetle from above on black; long limbs, carelessly set, are best. A very well set one hardly
moves. A lone leg draws back while it grows on the other side (tried on a painted-out leg). Side views:
not tried. **What the capture must record:** the whole animal from straight above, on true black.

**What is weak:** half-way every pit beside the seam has its twin, as it must. Feet near the edge of the
frame are cut. Where two claws touch, a speck of one goes with the other.
