# The cenotaph

In 1784 Boullée drew a tomb for Newton: a vast dome, pierced so that daylight makes stars inside. It was
never built. Here one beetle is that building.

**What one sees.** First the photograph, from above, on black. Its skin goes dark, its pits and the seam
of its wing cases begin to shine, and the eye comes down along the back and through it. Now the same
pits are the windows of a dark hall, 60 m wide, and the seam is a slit in the vault. On the black floor
stands one person, dark, lit softly from the side where the sun is. The sun crosses: shafts swing, pools
of light crawl over the floor, and at noon the slit lets down one blade of light that ends at the
person's feet. The great arch ahead is the edge of the beetle's shield. Towards evening the eye goes out
the way it came, and the photograph is whole again. 20 seconds, a loop.

**How it is made.** `make.py` finds the back without the legs, the pits, and the seam. A pit is a small
round place that differs from its surround, in light or in colour, whichever singles out few places
best. The depth map, much smoothed, becomes the vault. For each moment every point of the floor is
followed up along the sun's direction to the vault, and takes the light of the real pixel there. The sun
has its true width, so a wide pit throws a picture of itself and a narrow one a picture of the sun. The
same light, added up along each line of sight, makes the shafts in the air. A hole in a thick shell
shuts at a slant, so only the part of the vault that faces the sun is open. The floor throws a little
light back, and that alone shows the skin. On the way in, the photograph lies on the outside of the same
vault, legs and feelers on the ground beside it. High up the eye has a long lens, so the first picture
is the photograph as it is; coming down it changes to the wide one of the hall.

    python make.py --master picture.tiff --depth depth.npy --outline outline.png --out folder
    python check.py --master picture.tiff --depth depth.npy --outline outline.png

`--only look` draws eight small moments first. The film may be stopped and started again.

**Captured.** Each pit's place, form and colour, the seam's place, the skin, the plan of the hall, the
form of its vault. **Computed.** The height, the light, the air, the floor, the person and the soft
light on them, the slit's width, the shine of the pits seen from without. In the hall colours are a
third deeper than in the photograph. The broad shine of the lamp on the back is taken out.

**The check.** `check.py` follows the widest pits to the floor by plain arithmetic, without the
renderer, and reads the light there. The control reads at the places that a sun two degrees away would
give. Sum of the three colours, in the middle of all pits that face the sun, at three hours of the day:

| Animal | At the foretold places | Control |
| --- | --- | --- |
| the black jewel beetle | 0.33, 0.40, 0.41 | 0.000, 0.000, 0.001 |
| the green scarab | 0.20, 0.16, 0.18 | 0.008, 0.003, 0.008 |
| the rainbow beetle | 0.09, 0.09, 0.07 | 0.000, 0.000, 0.000 |

It checks the light, not the finder of pits: that was only looked at, on three animals.

**On the next beetle.** It suits any beetle with pits, bright points or scales on its back, seen from
above and sharp to the rim. A smooth back gives a black hall with one slit, and below 200 pits the
program says so and stops. An animal seen from the side, or with open wings, makes no building.

**What the capture must record.** The whole back from above, and its depth. No scale and no second
light.

**What is weak.** About a third of the noon picture is pure black and two thirds is below a tenth of
full value; on the green scarab, whose skin is lighter, a quarter and a little over a half. Low on the
walls the photograph saw the skin at a slant, so those pits are drawn long. The person is a plain figure
without a face. Wide masters of about 6,000 px were used: in a much smaller picture the finder would
miss the small pits. On the green scarab the windows nearest the eye are larger than in the photograph,
and at full size their edges show steps.

**What would make it better.** A second photograph from the front, for the low walls. The sun's path of
a real day and place, if its owner wanted one.
