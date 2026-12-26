# The gold that runs and never leaves

**What one sees.** The green scarab stands still, legs, shield, seam and outline. The gold of its wing
cases pours. It comes out from under the shield, runs down the back in one sheet, every ridge and pit
sharp, and goes over the edge at the tail. It never runs out. The shine and the colours of the form do
not go with it: gold that comes to the red side turns red, and gold that comes under the lamp lights up.

**This is the second form of the study.** The first turned the light within each ridge and moved nothing
("Motion without movement", Freeman, Adelson and Heeger, 1991). A reader did not see it pour. All of the
picture grew sharp and soft together every 1.33 s, and the eye took that pulse for all there was. When
more of the grain was made to run in that way, the photograph became mush at half a turn. So here the
grain does travel.

## How it is made

    python make.py --master P --places J --outline M --out FOLDER

1. Three named places give the line under which the skin runs: `left_shoulder`, `shield_tip`,
   `right_shoulder`. The seam and the outline are found.
2. The logarithm of the light is split in two. What is wider than about 14 shown pixels, the shine and
   the colour, stands. The grain under it is evened to one strength.
3. The grain is one sheet, 720 pixels high. Top and bottom are joined along the line where they agree
   best. It slides down one whole pixel a frame, so it is never resampled, and closes after 24 s.
4. Each place gives the grain its strength and light back, and keeps its mean light and contrast.
5. Skin that is not there (under the seam, past the outline, in a burnt-out shine) is filled with skin
   from beside it or from above.

**Captured:** the photograph, every grain of it. **Computed:** the motion, and where each grain is at a
moment. Only what stands is where it was on the animal.

## The check

MEASURED, author-run, on the compressed films, in blocks of 90 pixels (`--check`). Swing is largest less
smallest through the film. What is left in one block is single pits that enter and leave it.

| First form -> this form | Green scarab | Black jewel beetle |
| --- | --- | --- |
| Contrast, swing in the middle block | 13.5 -> 6.6 % | 11.6 -> 11.8 % |
| Contrast, swing of all blocks together | 11.8 -> 1.2 % | 8.5 -> 1.4 % |
| Mean light, swing of all blocks together | 2.2 -> 0.4 % | 1.5 -> 0.7 % |
| Optical flow down the body, px a second | 2.8 -> 30.0 | 1.0 -> 30.0 |
| ... share of places within 30 degrees of down | 73 -> 100 % | 82 -> 100 % |
| Control: stopped; run backwards, px a second | 0.0; -30.0 | 0.0; -30.0 |
| What stands: bytes that change | 0 | 0 |
| Step where it closes, and the step before | 9.9, 8.9 | 4.5, 4.0 |

## On the next beetle

It suits any beetle seen from above, head up, with grain on its wing cases: pits, dots, ridges,
scratches. The black jewel beetle ran with no number changed: dots stream through a green and a blue
light that stay. It will fail on smooth wing cases, on ones with a pattern of large spots (they would
travel), on an animal that lies aslant, and where the wing cases show less than about 900 shown pixels
of height.

**What the capture must record:** one sharp photograph on black. Depth and scale are not needed.

**What is weak:** the sheet is shorter than the back, so a grain has a twin 720 pixels below it. The
skin runs straight down and does not follow the round of the sides. A swirl that sat under the lamp of
the black jewel beetle travels faintly. No person has judged it in motion. **Better:** a sheet that
slows and narrows where the back turns away.
