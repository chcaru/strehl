# The light that falls through it

**What one sees.** The photograph of a beetle stands on a black table. From below it sinks into shadow,
and coloured light runs out over the table: stripes, pits in rings of light, each leg a bright thread,
until a second beetle made of light lies there. A lamp moves behind it, and the light swings like the
hand of a sundial. Then it goes home, and the photograph is bright again. A loop.

**The lens is invented**, from rough depth and brightness, not the real surface. This is not the light
that this animal would throw. The piece says so; without a depth map its line names brightness alone.

## How it is made

    python make.py --master P --outline M --depth D --out FOLDER

1. **The lens.** *The depth map* gives the great form of the back only, as a thin dome of chosen
   strength; it is too coarse for pits, and without it the dome is made from the outline. *Brightness*
   gives pits and ridges: its logarithm between two sizes, dark taken as hollow, so that a dark spot
   counts as relief too. *The outline* gives the legs, each a round rod that draws light to a thread.
2. **The light.** Rays leave each place in 12 colours, are bent by the slopes there, blue more than
   red, and fly on to the table. Each is added up in the pixel where it lands, divided by the piece of
   table in that pixel. The table is seen in true perspective.
3. **The colour** is the photograph's, without glints, deepened. Dark skin lets less through.
4. **The standing animal** is the photograph, sunk to a fifth, with the lamp coming through it by eye.
5. Size, height of the eye and exposure come from the animal. The view turns a little with the lamp.

`--check` runs the check, `--look 0,3.5,8` draws moments. It needs numpy, cv2, scipy, tifffile, PIL,
and ffmpeg for the film. **Numba** makes it quick; without it numpy sums, far slower.

**Captured:** the photograph and the depth map. **Computed:** the lens, the lamp, all its light. The
bends are set so that the net closes half way up the animal and legs come nearly to a focus. Blue is
bent 16 per cent more than red, twice what dense flint does. Light beside the animal is left out.

## The check

MEASURED, author-run, white light, the lamp straight behind:

| | Rainbow beetle | Green scarab |
| --- | --- | --- |
| light on the table, summed back from the pixels, over light sent | 1.000 | 1.000 |
| unevenness of the patch: the lens, and a flat pane as control | 150 and 0.37 % | 161 and 0.32 % |
| the flat pane's light over the sine of the lamp's height | 1.000 | 1.000 |
| light that moves elsewhere without the depth map (small copy) | 30 % | 30 % |
| the same without the fine relief from brightness | 10 % | 9 % |

**The control proves the sum of the rays and says nothing about the shape of the lens.** An outside
reader left the depth map out: the control passed the same, and the light had quite another form.

## On the next beetle

Rows of dark pits give ladders, scattered ones a net; legs give threads. It suits a beetle that is
whole in the frame, on black, with some colour. The green scarab ran with no number changed: its legs
stand on the table and its body falls as a gold net. Smooth skin gives an even glow.

**An animal cut by the frame** is not refused: a note is printed, and the cut shows as a straight edge.

**What the capture must record:** the whole animal on true black. An outline and a depth map help. A
true lens would need a measured fine relief, which no capture here holds.

**What is weak:** the invented lens. With the lamp straight behind, the light looks for a moment like a
mirror image. A faint line runs round the body's light, where its bend ends. Hairs throw no light.
