# The country round one spark

**What one sees.** A landscape at night. Bands of red, gold, green and blue sweep over a pitted plain
and rise to a peak and to a head, and bare trees stand on the skyline. It is one photograph of one
beetle: the peak is the tip of its back, the trees are its legs, and on the black jewel beetle the
boulders at one's feet are pits in its neck shield. The film shows how the one becomes the other: one
comes down onto the back, it spreads and lies down as a plain, and one turns round once, past the peak.

**How it is made.** The picture is read as `w = log(z)`, with `z` measured from one spot on the animal:
turning round becomes left and right, going away becomes up. The film is the family `w = (z^s - 1) / s`,
from `s = 1` (the photograph) to `s = 0` (the country). The large file is one whole turn. It is cut
where the skyline is lowest, or where the photograph itself ends, so that the head stands whole.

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
feet. A plane that is unfolded must be cut, here behind one's back; the film never shows the cut. The
camera first comes down until the place where one stands is under the lower edge, and only then does the
unfolding start. MEASURED: its frames reach 98 degrees to the side at most; the cut lies at 180.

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
Feelers and legs that the photograph cut off end in the dark. The rule knows light, colour
and outline, not beauty: look at the sheet of ten. This film was made of the rainbow beetle only.

**Better with** that second stack, and a page on which a finger walks round and in and out.
