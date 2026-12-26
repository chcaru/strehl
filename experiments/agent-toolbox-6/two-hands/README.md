# Between its two hands

**What one sees.** One beetle on black, seen from above, at rest. A feeler sweeps, a foot turns in, the
body sways from the tail, light slides from one shoulder to the other. Half-way it stands still for a
second, and both sides are alike to the last hair. That animal never lived. It moves on, settles, and
shifts back. Under it a ruled line shows how far it is between the photograph and its mirror image.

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
4. Skin: broad light mixes. Fine grain never mixes: each grain changes hands at its own moment, and the
   borders of the grains run where both sides are alike. No pit is cut or doubled. On a limb the hands
   change along its length.

`--check` runs the check, `--look 0,a.5,.5` draws moments. A small copy: set `SS=.75`.

**Captured:** the photograph. **Computed:** all motion, and the animal half-way. **Chosen, not found:**
the speed, the rests, and the order: the head goes first and the last foot last.

## The check

MEASURED, author-run, share of the animal's pixels that differ by more than 2 of 255:

| | Rainbow beetle | Green scarab |
| --- | --- | --- |
| half-way against its own mirror image | 0.0 % | 0.0 % |
| control: the photograph against its mirror image | 98.4 % | 98.7 % |
| first frame against the photograph | 0.0 % | 0.0 % |
| last frame against the mirror image | 0.0 % | 0.0 % |
| control: a tenth of the way against the photograph | 94.0 % | 97.7 % |
| fine grain of the skin half-way, share of the photograph's | 92 % | 92 % |
| control: the same if the two were only mixed | 53 % | 50 % |

The last measure can be fooled: a hard border between two grains would count as detail. The crops were
looked at for that. This holds for the drawn frames. The film is compressed video, so it is only close.

## On the next beetle

It suits any beetle seen from above on black. Long feelers and carelessly set legs are the best of all.
A very well set one will hardly breathe. The green scarab ran with no number changed: it is calmer, and
its long hind claws trade places. A missing leg does not break it: the lone one draws back to its root
while it grows on the other side (seen only on a scarab with one leg painted out). Side
views and an animal set far askew should fail (not tried). If the frame cuts it, the cut shows.

**What the capture must record:** the whole animal from straight above, on true black. No depth.

**What is weak:** a foot that shows its sole on the left and its back on the right changes face as the
hands change along it, in about half a second. Two hairs that differ simply change places.
**Better:** a page where a finger holds the animal at any point between its two selves.
