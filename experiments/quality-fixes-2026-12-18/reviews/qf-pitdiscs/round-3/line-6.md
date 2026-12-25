# Line 6, written anew and fixed before Q1 and Q3 were measured under it

**What was wrong with the old one.** It looked at parts under 12 DN, where the clamp writes nearly every pixel and the averaging gate
is nearly shut, and at noise of every size. A form that is too loud in its two finest sizes hides there.

**The line.** Noise of the window's own variance is drawn for every plane and site and sent through the merge, weights held, before the clamp
(`noise6.py`). Told is only its **grain of about 2 to 8 px**, green, over the same in today's merge, on **the darkest tenth of the px that
the form repairs** (its own mask over a half; darkness: today's green under a blur of 6 px; 300 px from the cut edges).
**At most 1.10 times today's at the median, and at most 1.50 times at 1 px in 20, on every window.** (`line6.py`)

A tenth, not a number of DN: so it means something on a subject with no black part, and there are always px enough.

**The inputs that must fail it, MEASURED before anything else was asked:**

| Input | Beetle | Scarab |
| --- | --- | --- |
| cure 2 (no averaging gate) | 1.110, 2.09 FAIL (under 14 DN) | 2.438, 7.56 FAIL (under 11 DN) |
| the lane's own arm: Q1 with its two finest sizes times 1.5 | 1.229, 1.48 FAIL (under 20 DN) | 1.293, 1.61 FAIL (under 75 DN) |

Two bounds are needed: cure 2 on the beetle is caught by the tail far more than by the middle, the loud arm there by the middle alone.
**Where it can be fooled:** the weights stand still, so a choice that jumps from px to px passes. And where the clamp writes a px, this
noise is not in the picture: on the scarab the clamp writes all of cure 2's.
The bounds were set after the four figures above were seen, and before Q1's or Q3's.
