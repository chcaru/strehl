# Only there while it moves

**What one sees.** Black, evenly covered with fine sparks of gold and green, and nothing else. A few of
them stir, as if somebody felt about with a foreleg. Then a patch of sparks walks, and it is a whole
beetle with hooked legs. Touch the glass and it is gone: not faded, gone, though it has not left its
place. A screenshot shows only dust, even one taken while it walks. Lift the finger, keep still, and
it goes on from the same spot. Now and then it stops of its own accord.

**How it is made.** `python make.py --master finished.tiff --outline outline.png --out folder` writes
one page. With `--what film,seen` it also writes a film of 19 seconds and a still of the movement.
- About a thousand glints are cut out of the photograph along their own edges.
- The outline is parted by itself: what is thinner than a fifth of the body and sticks out is a limb.
- The ground is a field of sparks that never moves. Each limb and the body carry a field of their own,
  just as dense, and hide by its centre every grain that lies beneath them.
- Six legs step in two sets of three. A standing foot stays on its spot of the ground, and the leg
  follows it. The body rocks by 3 degrees. Feelers sway.
- Grains are thrown without regard to one another. Turning, sliding and the bending used here keep
  areas, so what is left is again such a field, of the same density, in every pose. A single frame
  therefore holds nothing of the animal. That is a theorem, not a trick of tuning.

**Captured and computed.** Shape, limbs, sparks and their colours are the photograph's. A spark is
darker towards its edge than it was, and its brightness and its place are thrown at random: it does not
lie where it lay on the animal. The walk is computed; nobody filmed this beetle walking. The still
shows the brightest less the darkest that each pixel was within a third of a second.

**The check, and its control** (author-run, in `made.json`). 200 frozen frames against 200 of dust with
no animal, asked by a program that knows where the outline would be. 0.5 is a guess, 1 is certain, and
chance alone goes up to 0.557.
- Green scarab: 0.50 to 0.54 over six questions (edges, an edge finder, light, grains inside and at
  the rim). Rainbow beetle: 0.51 to 0.55. Grains inside to outside: 1.000 and 0.999.
- Control one: ground grains kept 3 pixels off the outline. Four of the six questions find it
  (0.96 to 1.0).
- Control two: a tenth of the ground's grains taken away. Three of the six find it (0.93 to 1.0).
- The page itself, 100 frozen frames of each animal in a browser: 0.43 to 0.55, chance goes to 0.58.
- Control three: the same frame less the one a fifteenth of a second later. The change inside the
  outline is 58 and 54 times the change outside.

**On the next beetle.** No number is set by hand. It suits animals seen from above with legs or
feelers that stand clear of the body, and any skin with small glints. Claws that touch are parted at
the middle. It fails on an animal cut by the picture's edge: on the black jewel beetle stubs step, and
half of the head is taken for a leg. For a dragonfly it finds no legs, says so and stops. A dull skin
has no sparks.

**What the capture must record.** Only the finished picture, the whole animal on true black.

**What is weak.** Whether legs are as plain to an eye as to a program needs an eye. Limbs bend, but
have no true joints. Where legs start deep beside the body, their first piece stays with the body.
The film is packed: while it walks, the animal is about a tenth less sharp in it than the ground, so
one of its frames may betray what a frame of the page does not. Its stops are clean.

**What would make it better.** Joints from a map of parts, where one exists. A second animal of another
kind that meets the first. A page that knows when the telephone itself is moved.
