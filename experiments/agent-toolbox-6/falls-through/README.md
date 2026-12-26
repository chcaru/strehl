# The light that falls through it

**What one sees.** The photograph of a beetle stands on a black table. From below it sinks into shadow,
and its light runs out over the table: the stripes, every pit in its ring of light, each leg a bright
thread, until a second beetle made of light lies there. A lamp moves behind it. The light swings round
like the hand of a sundial and stretches. Then it goes home, and the photograph is bright again. A loop.

## How it is made

    python make.py --master P --outline M --depth D --out FOLDER

1. **The shell is a lens.** The fine relief is the logarithm of brightness between two sizes: a dark
   pit is a hollow and spreads light. The great form is a thin dome from the depth map (without one,
   from the outline). A leg is a rod, round across, from its outline, and draws its light to a thread.
2. **The light.** Rays leave each place of the shell in 12 colours, are bent by the slopes there, blue
   more than red, and fly on to the table. Each is added up in the pixel where it lands, divided by the
   piece of table in that pixel. The table is seen in true perspective. Nothing is blurred or drawn.
3. **The colour** is the skin's own, without its glints, deepened. Dark skin lets less through.
4. The standing animal is the photograph itself, sunk to a fifth, with the lamp coming through it.
5. Size, height of the eye and exposure come from the animal: it and its light fill the picture, and
   the view turns a little with the lamp.

`--check` runs the check, `--look 0,3.5,8` draws moments. Without numba the sums run in numpy, slower.

**Captured:** the photograph, and the depth map. **Computed:** the lamp and all its light. Liberties:
- The fine relief is made, not measured. The film shows light that this picture's pattern would throw.
- The strength of the bends is chosen, so that the net closes about half way up the animal and
  each leg comes nearly to a focus on the table.
- Blue is bent 16 per cent more than red, about twice what dense flint does.
- What comes through the standing animal is shaded by eye. Only the light on the table is summed.
- The lamp's light beside the animal is left out, or the table would not be black.

## The check

MEASURED, author-run, white light, the lamp straight behind:

| | Rainbow beetle | Green scarab |
| --- | --- | --- |
| light on the table, summed back from the pixels, over light sent | 1.000 | 1.000 |
| unevenness of the patch under the shell | 150 % | 162 % |
| control, a flat pane: unevenness | 0.42 % | 0.36 % |
| control: its light over the sine of the lamp's height | 1.000 | 1.000 |

The last row does not use the program's own sum: a flat pane must give the sine law, and does.
Numpy and numba give the same picture to 0.5 per cent on a small copy.

## On the next beetle

Rows of pits give ladders, scattered pits a net, ribs bright rails; legs always give threads. It suits
any whole beetle on black with some colour. The green scarab ran with no number changed: its legs stand
on the table and its body falls as a gold net. On a small copy the black jewel beetle threw a blue and
green net; it is cut off by the frame, and the cut stands on the table. Smooth skin gives an even glow.

**What the capture must record:** the whole animal on true black. An outline and a depth map help.
A true fine relief (two or three lamp directions on a few planes) would make the light its own.

**What is weak:** when the lamp stands straight behind, the light looks for a moment like a mirror
image. A faint thin line runs round the body's light, where its bend ends. Hairs throw no light. On a
phone the finest net is small: the large still has it. **Better:** a page where the finger is the lamp.
