# The country round one spark

**What one sees.** A landscape at night. At one's feet lies a boulder of green and orange crystal.
Behind it lie smaller ones, then a plain of them, and on the skyline stand bare trees. It is one
photograph of one beetle: the boulder is a pit in its neck shield, the trees are its feelers. The film
shows how the one becomes the other: the skyline stays, the back opens like a fan and lies down, and one
turns round once in the place.

**How it is made.** The picture is read as `w = log(z)`, with `z` measured from one spot on the animal:
turning round becomes left and right, going away becomes up. The film is the family `w = (z^s - 1) / s`,
from `s = 1` (the photograph) to `s = 0` (the country), held at the skyline. The large file is the turn
and a half.

**Where one stands: the rule.** The program finds up to 160 boulders: compact things of another colour
than their surroundings, and fuller of fine grain. Behind each it tries 90 views (30 bearings, 3 places
of the boulder in the frame). The angle of view is not chosen. It follows from two demands: the farthest
limb is in the picture, and nothing is enlarged more than 2.5 times. The worth of a view is a product:
the boulder, its size, the share of black sky (best 36 %), whole trees on the skyline (a tree cut by the
frame counts against it), a skyline that rises and falls, nothing that the photograph itself cut off,
ground without a hole, fine grain and colour below. The ten best that differ are turned and moved a
little, and the best is taken. `--sheet 1` shows the ten; `--nth 3` takes the fourth. The large file may
enlarge less (twice), so one stands farther off there, and only where the animal lies on every side. In
the film one turns round once if there is ground on every side, and otherwise looks to the left and to
the right as far as the ground goes.

**Captured and computed.** Every colour and every shape is the photograph's. The map, the choice of
place and the motion are computed. Two things are darkened: the photograph's own border (2 % of its
height), so that a limb which leaves it goes into the night, and the last tenth of the picture at one's
feet. In the film the cut behind one's back is dark too.

**The check.** No small shape is bent, only turned and scaled. The program takes small patches of the
finished land, fits to each by its pixels alone an affine map onto the photograph, and reads the longest
stretch over the shortest. The control is a map spoilt on purpose by 15 per cent, which the same fit
must find. Large shapes are bent. MEASURED (median, and the value that 95 % stay below):

| subject | patches | the land | spoilt by 15 % |
| --- | --- | --- | --- |
| the black jewel beetle | 178 | 1.018, 1.040 | 1.150, 1.190 |
| the green scarab | 246 | 1.014, 1.041 | 1.152, 1.185 |
| the rainbow beetle | 217 | 1.017, 1.043 | 1.152, 1.190 |
| the dragonfly's wings | 221 | 1.008, 1.016 | 1.151, 1.164 |
| the sunset moth | 212 | 1.012, 1.026 | 1.149, 1.171 |

**On the next beetle.** A new country each time. Best on pits, warts, ridges and scales, with legs and
feelers spread. The black jewel beetle gives a plain with boulders, the green scarab a golden mountain
behind a green river, the rainbow beetle a peak with coloured bands, two wings of a dragonfly blue
fields with stone walls, the moth a woven cloth. No number was changed between them. Wings give no
trees, so their skyline is bare. It should fail on smooth skin (an empty plain; not tried). Where black
does not lie round the animal it says so and stops.

**What the capture must record.** Only the finished picture: black ground, whole limbs, sharp at full
size. A second stack at higher enlargement of the chosen spot would give a sharper foreground.

**What is weak.** The nearest boulder is enlarged about twice and is a little soft when one comes close.
Feelers and legs that the photograph cut off end in the dark. In the film the cut behind one's back is
seen as a wedge. The rule knows light, colour and outline, not beauty: look at the sheet of ten. The
film was made of the two first beetles only.

**Better with** that second stack, and a page on which a finger walks round and in and out.
