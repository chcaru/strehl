# The road it was made for

**What one sees.** Odd hills in one white line: a round one, a notch, a small step, a deep bay. A
beetle rolls over them, head over tail, like a wheel. It should jolt, and it does not. The tail drops
into a notch that is cut for it, the head into a bay with room for two eyes. A white point in its
middle runs along a ruled line and never leaves it. Then the next beetle comes, and lurches.

**Why it is so.** Every outline has one road. Turn the body by a little. Go on by the distance from its
middle to the edge below, times that little. The road lies that distance under the ruled line. Square
wheels on a road of arches, in museums of science, are the same rule. The road is a signature.

## How it is made

    python make.py --master P --outline M --other P2 --other-outline M2 --out FOLDER

1. Legs and feelers go: only what a disc fills is body, and at the flanks only what a rod fills. Where a
   leg sat, the edge is led smoothly from one side of the stub to the other, before the road is made.
2. The edge is measured in 3,600 directions from the middle, and the road follows by the rule above.
3. **A long thin tail would cut into the next hill.** So the program looks along the body for the point
   nearest to its middle at which nothing cuts the road. That point is the one that stays level.
4. The second animal is put on the same road and rolled by touch: turn by a tenth of a degree, let the
   touch run on by as much edge as road, look whether another place touches first.
5. The pace follows from the law of energy, without push or brake: slow over a long radius or up high,
   quick over a short one or low down. No squash, no bounce, no dust.

**Captured:** the photographs. **Computed:** the road and the rolling. The words in the picture say so,
and that the legs are left out and both beetles are drawn at one length, as their true sizes were not
at hand. Without another animal the film holds the first half.

## The check

MEASURED, author-run. The program that rolls by touch is told the two lines and not how the road was
made. In per cent of the length of the body (the slip: of the way):

| On its own road, one turn | Rainbow beetle | Green scarab |
| --- | --- | --- |
| the middle leaves the ruled line by | under 0.001 % | under 0.001 % |
| the touch lies beside the plumb line under it by at most | 0.05 % | 0.05 % |
| edge used up and road used up (a body is 770 long) | 1,743.50 and 1,743.50 | 1,914.10 and 1,914.10 |
| slip over one turn | 0.00 % | 0.00 % |
| **control: the other beetle on that road, up / down** | **34.8 % / 5.6 %** | **27.3 % / 23.1 %** |

On the wrong road the touch jumps, and the slip there adds up to 2.1 % and 0.7 % of the way. The point
of the rainbow beetle that stays level lies 14 % of its length behind the middle of its body, for its
tail's sake. The scarab's is the middle itself.

## On the next beetle

Any whole animal with a clear edge, whatever its skin. Long ones get mountain passes, round ones gentle
downs. The green scarab ran with no number changed. It ends with a plain word when no point is found
from which the road can be passed: a very thin body, a needle for a tail. **An animal that the frame
cuts** (the black jewel beetle) still runs, and the program says so as it starts and in `made.json`:
the wheel gets a flat side that is the frame's and not the animal's, and so does the road.

**What the capture must record:** the whole animal on true black, square from above. The scale in
micrometres to a pixel would let two animals meet in their true sizes.

**What is weak:** a beetle without legs is less of a beetle. The lurching animal jumps a little in
pace where it falls from one touch to the next, for the blow there is not computed. The packed film
still pulses: every 250 frames fine detail rises by 8 to 17 % for one frame, and by about 20 % where
it closes.
**What would make it better:** road and wheel cut from black acrylic, to roll by hand.
