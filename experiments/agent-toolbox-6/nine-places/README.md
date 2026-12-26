# In nine places at once

**What one sees.** One beetle on black. Its hairs begin to glow and throw fine fringes. It flares and
melts into coloured glitter. Out of it, by a dissolve, come forty-nine of the same beetle, woven
through each other. They melt. Twenty-five. They melt. Nine, each whole and clear of the others. They
melt. One, and it is the photograph. The film closes on itself. The still is one instant, 2/7 of the
period: the copies lie on each other and interfere, and some heads come out bright and some dark. No
row was lightened by hand.

**Why it is so.** A wave in a box without walls forgets its form and then remembers it. At simple
fractions of its period it stands in several places at once: at 1/7 in 49, at 1/5 in 25, at 1/3 in 9.
At 1/2 it stands whole in one place, half a box away. Light does so behind a grating (Talbot).

## How it is made

    python make.py --master P --outline M --out FOLDER

1. The root of the photograph's linear light is the wave at the start, each colour by itself.
2. Each plane wave in it turns by `k * k * time`. That one line is all of the physics.
3. The square of the wave is the light that is shown.

Size, view and exposure come from the picture. The whole field is never built: the wave runs along the
rows, then strip by strip along the columns. `--check` runs the check, `--look 0,3.5,8` draws moments.

**Captured:** the photograph. **Computed:** all motion, all fringes, all copies. What the film does
with time and light:
- After each crowd time grows by ratio, before the next it shrinks by ratio.
- **The long storms between the crowds are left out.** The film follows the wave a short way from each
  stop, then dissolves into the storm before the next. In the last dissolve the view moves half a box.
- Each frame is the mean light over about three frames of film time. Storm grain is softened.
- In the storm a gentle curve lets the faint haze fall to black. At every stop it is off.
- Of nine copies each has a ninth of the light, so the exposure opens 9 times at nine, 49 at 49.
- The three colours share one clock. Real light would bring them to focus at three distances.

## The check

MEASURED, author-run, 1,260 cells, double precision, compared with the start in 8 bits:

| Moment | Rainbow beetle, pixels that differ | Green scarab |
| --- | --- | --- |
| whole period | 0 | 0 |
| half a period, half a box away | 0 | 0 |
| a third: one of the nine, times 9 | 0 | 0 |
| control: 1.0001 of a period | 11.9 % | 12.0 % |
| control: 0.34 for a third | 100.0 % | 100.0 % |

This holds for the wave. The film is compressed video, so its last frame is only close to it.

## On the next beetle

It suits any whole animal on black. Bands of colour, long legs and hairs make it rich. The green scarab
ran with no number changed: its weave is a golden armour, calmer than the rainbow. It will fail on an
animal cut off by the frame (the cut is copied too) and on a grey ground. Without an outline it takes
the largest bright thing.

**What the capture must record:** the whole animal on true black. Depth and scale are not needed.

**What a reader said:** the forty-nine and the twenty-five look like wallpaper, and each crowd comes by
a dissolve in which both pictures show. From the first melting straight to the nine would be better.

**What is weak:** at 25 and 49 each beetle is small on a phone. The video blurs the fastest glitter.
Without a graphics card a film should take hours (an estimate, not run). **Better:** a page where the
finger holds time, at the still's sharpness.
