# The gold that runs and never leaves

**What one sees.** The back of the green scarab, close. For a second and a half it is a photograph. Then
its gold begins to run. It pours from the shield over both wing cases to the tail, and off at the sides,
for ever. Follow one spark: it has not gone anywhere. A thin ruled cross stands on one pit from the
first frame to the last. Then the pour stops dead, and what stands there is the same photograph. For a
moment it may seem to creep back upwards. That part is not in the film. It is in the viewer.

**Why it is so.** The eye takes the turning of light and dark within a ridge for a movement of the
ridge. So the light can stream for ever while every ridge stays. The trick is known: "Motion without
movement", Freeman, Adelson and Heeger, 1991. Here the way of the pour comes from this animal's relief.

## How it is made

    python make.py --master P --depth D --outline M --out FOLDER

1. The view is found: the body without its legs, and the part of it with most relief.
2. The depth map without its pits gives the form. Imagine the beetle stood up by 50 degrees and
   a heavy liquid poured on it: its pull, laid along the skin, is the way at each point.
3. The logarithm of the light is split into grain 32 and 16 shown pixels long, and by the way it lies.
4. In each frame the phase of that grain is turned a little. What lies across the pour is turned, what
   lies along it, as the seam does, stays. Both lengths are turned for one speed, 24 px a second.
5. The relief of each frame is brought back up to that of the photograph.
6. After whole turns the sum is the photograph again. So the film can stop dead there, and it closes.

The grain under about 11 px long stands like stone. This was changed on the way: with it running too,
the compressed film was a smear. The outline, legs and ground stand. The brightest sparks run at half.

**Captured:** the photograph and the depth. **Computed:** all motion. The steepness of the form is a
guess of the program (the steepest tenth lies at 45 degrees or more), since the maps carry no scale.

## The check

MEASURED, author-run, on the compressed films (`--check`). An optical flow program (Farneback) looked at
a whole turn. It sees less than 24 px a second, since most of what it sees stands still. The pits
sway a little, since at half a turn the light lies on their other side. They do not travel.

| What | Green scarab | Black jewel beetle |
| --- | --- | --- |
| Seeming motion with the pour, share of places | 2.0 px/s, 100 % | 0.6 px/s, 100 % |
| Control: the phases stopped | 0.0 px/s | 0.0 px/s |
| Control: the direction turned | -1.9 px/s, 0 % | -0.5 px/s, 0 % |
| 300 pits, first frame against 90 later ones: median distance | 0 px | 0 px |
| ... within 3 px of their place, at any moment | 97 % | 100 % |
| ... within 1 px after one whole turn and after eight | 100 % and 100 % | 100 % and 100 % |
| Control: one second of a true slide at 24 px a second | 24 px, 0 % within 3 | 24 px, 0 % within 3 |
| Outline, legs, ground: bytes that change, before compression | 0 | 0 |
| The photograph after the last turn: bytes that differ, same | 0 | 0 |

## On the next beetle

It suits any back with pits, ridges, scales or fine scratches. The black jewel beetle ran with no number
changed: there it is a slow green light under black lacquer. It will fail on a mirror-smooth back
(nothing to turn), on fur (hairs would seem to crawl), and on an animal that is not head up in the file.

**What the capture must record:** one sharp photograph on black and a depth map, even a coarse one.

**What is weak:** the video softens the finest gold while it runs, and it is sharp again when it stops.
On a small screen the pour is fainter. No person's eye has judged the speed. It may upset people who are
prone to motion sickness. **Better:** a page where a finger turns the pour.
