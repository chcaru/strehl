# The beetle, unstirred

**What one sees.** A beetle on black, sharp to the last hair. A finger draws a circle on it, and it is
a liquid: legs, eyes and bands wind up into marbled threads. The finger turns the other way, and the
animal comes back whole, not a pit missing. Stir in two places and the second has to be undone first.
Left alone for three seconds the page stirs itself into a small galaxy, holds, and takes it all back;
a finger may cut in at any moment. A ruin that somebody leaves lies there for 45 seconds and then
finds its own way home, backwards through what was done. Two fingers, or the wheel, come closer.

**How it is made.** `python make.py --master finished.tiff --outline outline.png --out folder` writes
one page. With `--what film,still` the same stirs become a film of 20 seconds and a still of 6,000 x
7,500. The picture is never moved: every pixel on the glass is run back through the list of stirs,
last first, and reads the untouched photograph once. A stir is a centre and one curve, the angle
turned at each distance. The curve is the law of slow flow in a thin layer of syrup between two walls,
driven by a ring at the finger's distance. So the fluid under the finger keeps to the finger, the far
parts and the centre lag, and threads are there from the first quarter turn. Light is added up in
linear light, with 3 to 8 samples a pixel while it moves (each filtered along the stretch) and
120 or more at rest.
A finger's circle is fitted from its own track. Near an old centre, turning back takes the old turns
off again, in order; elsewhere it is a new stir. Up to 24 stirs are kept. At home the finger slips for
a quarter of a turn, so that home is easy to hit.

**Captured and computed.** Every colour is the photograph's. The syrup is computed, and no real syrup
was filmed. A real one would blur a little on the way back; this one does not. It answers to one ring
at a time, not to a single fingertip: the whole ring at the finger's distance turns.

**The check, and its control** (author-run, both animals, in `made.json`).
- Stirred three times and stirred back, against never stirred: the largest difference is 1 step of 255
  on the rainbow beetle, 2 on the green scarab. Control: the same three undone in the wrong order
  leave a mean difference of 76 and 80 steps.
- The curve put into the equation of the syrup leaves 0.02 of the wall term. Control: a plain twirl
  filter of the same size leaves 1.2 and 1.9.
- Synthetic touches with a wobble, on a phone's screen size: two stirs of 1.5 and 1.2 turns, undone by
  hand with other circles, came home exactly.

**On the next beetle.** No number is set by hand. The body's middle and size are found from the
outline, and all else follows from them. It ran on the rainbow beetle, the green scarab and the black
jewel beetle, whose body is cut by the picture's edge. Best: bands or patches of several colours, long
legs, black ground. An animal with a fine net of two colours (the green scarab) mixes to one colour in
the finest threads. A dull or evenly coloured beetle will make dull threads. It fails on a ground that
is not black without an outline.

**What the capture must record.** Only the finished picture, the whole animal in it, on true black.

**What is weak.** On a narrow phone the outer threads leave the glass at the sides. The first tenth of
a turn is a guess, since a circle is not yet known. The film without a graphics card takes about an
hour. Speed on a real phone is not measured; the page lowers its samples, then its pixels, by itself
when frames come late.

**What would make it better.** A single fingertip with its own wake (the exact flow has no short
formula, so it needs many small steps for each pixel). The sound of nothing at all when it comes home.
