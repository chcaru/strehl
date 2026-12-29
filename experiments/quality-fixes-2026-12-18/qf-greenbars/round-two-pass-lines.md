# Round two: the animal's colour, or movement between the four shots? The lines, before the first run

Written on 2026-12-28 before any movement was set beside any bar. Known at this time: round one, the form
of the engine's record of the groups, and its spread over all 131 groups of this stack (a shot lies 0.06
to 0.12 px from where it should, one standard deviation, 0.38 px at most; every group was put together
with that measured place put right to the first order). No single place was looked at.

Words. A **plane** is a group of four shots: at each px red comes from one shot, blue from another, green
is the mean of the two others, and which shot gives which goes by odd and even. So a shot that lies
elsewhere gives a wrong blue or green on every second column or row, and that can draw a bar.
**Standing out**, `s`: green over blue at the px, over the larger of the same at the two px beside it, in
the colours of the master. A px **has the bar** when `s` is 1.1 or more and green is over blue.

**What the bench and the window do not hold.** The window keeps planes that are already put together and
laid in place, not single shots. The captures are not opened. So the movement is read from the engine's
record, which was measured in the shots themselves (ten places of the frame a group), and what is left
of it at the place is measured in the plane by hand.

## Line 1. The failing input, both ways

By hand, marked: the plane's light at a violet light without a bar is taken as the scene. Four shots of
it are made, one shot is moved by 0.25, 0.5 and 1 px, along x and along y, and the four are put together
by the engine's own rule. Nothing moved must give no bar. The table says how many of the lights get a
bar, which way it lies and how strong, against the movement; once with the movement unknown to the
engine, once known and put right as the engine does.

## Line 2. The movement

The record's place for each shot, with its stated floor and its spread over the frame. And at the place:
the green of odd px against the green of even px (two shots each), fitted to the light's own slope. Its
floor is found by planting 0.05, 0.1, 0.25 and 0.5 px, and its chance by asking with odd and even
exchanged.

## Line 3. The test, for the 26 bars and at least 26 like lights without one

For each bar the sharpest plane that has it; for each like light (blue within a quarter of a bar's, blue
over green, no bar in the merge) its own sharpest plane. The recorded movement is laid on the light, and
what it does to `s` is worked out: **foretold**. The largest of the four ways that odd and even can fall
is taken for the first count, so that count favours movement.

| | Movement | The animal's colour (no movement) |
| --- | --- | --- |
| a. bars that go when the whole recorded movement is taken out, odd and even at their worst | 16 or more of 26 | 5 or fewer |
| b. the foretold sign is towards a bar, odd and even as the map says | 20 or more | 18 or fewer |
| c. rank agreement of foretold and measured strength | .5 or more | .3 or less |
| d. movement at the bars against the like lights, rank test | larger, p under .01 | p over .1 |
| e. like lights that get a bar from their recorded movement, not put right | 8 or more of 26 | 2 or fewer |

**Movement** is said when a and at least two of b to e say so. **Not movement** when a and at least three
of b to e say so and none says movement. All else: **cannot tell**.

## Line 4. The other planes

The five sharpest planes at each bar, of which one was chosen because it has the bar: the other four are
the test. They count only where the light there is at least half as sharp as in the best.

| | Movement | The animal's colour |
| --- | --- | --- |
| the other planes that count and have the bar at the same px | under half | three quarters or more |
| in the same place, foretold against measured `s` from plane to plane, rank agreement over all | .4 or more | .15 or less |

It can only tell the two apart if odd and even fall differently from plane to plane, or the movement
does. That is counted and said first.

## A third answer, which neither line can see

Blue laid beside green by the same part of a px in every plane (what is left of the lens's colour error)
looks like the animal's colour in line 4. So one more question: is there **one** shift of blue against
green, up to 1 px, the same for all bars, that takes away 16 or more of the 26? If so, the word "the
animal's colour" is not used.
