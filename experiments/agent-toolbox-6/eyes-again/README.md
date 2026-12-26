# It has eyes again

**What one sees.** One amber eye as wide as the telephone, every facet clean, blank as in all dead
insects, and round it a head that is only just out of the dark. A finger comes near, and a dark spot is
there, looking at it. It does not glide: facets fill and empty one by one, and it grows narrow as it
nears the rim. Then the view draws back, the head comes up into the light, and there are two eyes, both
on the finger. Lift the finger and it goes on looking at where the finger was. Left alone for three
seconds, it follows somebody who walks past. Two fingers, or the wheel, come closer: the close view
holds on to the nearer eye, and goes back by itself after six seconds without a finger.

**How it is made.** `python make.py --master m.tiff --places places.json --depth d.tiff --out folder`
writes one page. The spot is what biologists call the pseudopupil: in a living eye with pale walls, the
facets that point at you swallow the light and look black. So the page needs to know where each facet
points. First the eye's outline is grown from the given place. Its dome is half an egg: the edge comes
from the outline on black, the height from the depth file, and both are corrected by the facets, which
are even-sided on the eye and look squeezed where it turns away. Then one six-sided net is pulled onto
the rows that can be seen (lock-in, from every clear place outwards) and carried over the rest. The page
asks each facet for the angle between its own direction and the finger. Within 3 degrees it is dark; at
the border it is half full. Dust and shine on the eye stay lit, for they lie on top.

**Captured and computed.** The picture is captured. The dark spot is computed, and so are the thin seams
between facets, which show only close up; the line on the page names the spot alone. At the start the
head has a twentieth of its light at most. Two things are chosen, not measured: the 3 degrees, and where
a facet's sight goes: straight out of the dome. One liberty: from above, both eyes face away to the
sides, and a true viewer over the head would meet few of these facets. So the finger's direction is
counted from the way each eye's visible middle faces. When a finger is too far aside, the spot waits at
the rim.

**The check, and its control** (author-run, in `made.json`). The net has to keep step with the grain of
the photographed eye better than the same net turned by 17, 30 and 43 degrees. The same search on a
skin with equal grain but no order in it says what luck gives (1.5 each time in three tries).

| Eye | Times the turned net | On skin without order | On a flat eye |
| --- | --- | --- | --- |
| rainbow beetle, left | 4.3 | 1.4 | 1.7 |
| rainbow beetle, right | 2.9 | 1.4 | 1.2 |
| green scarab, left | 2.0 | 1.9 | 1.4 |

A net on a flat eye fits worse than one on the dome: the facets themselves say that the eye is round.

**On the next beetle.** It suits pale eyes: amber, copper, grey, green, white. On a black eye the spot
cannot be seen, and the page is not worth making. It also needs an eye that is not hidden, and facets of
four pixels or more. Jewel beetles, longhorns, mantids and grasshoppers should be good. The green scarab
was tried. It has one pale eye that can be used, half under dust, and the page looks alive on it. But
its net does no better than luck, so its facets are a guess, and the page says so in its line: dark spot
a guess. Its second eye is a narrow strip that is not found and stays blank. No number is set by hand;
the places are given.

**What the capture must record.** The finished picture at full size, the whole head on true black, and
the depth. Without the depth the eye is taken to be as deep as it is wide.

**What is weak.** One smooth net cannot follow every fault in the real rows: it is right where rows are
clear and a good guess between. The right eye's net is weaker than the left eye's. The
living spot of this species was not looked up, nor its size. Speed on a real phone is not measured; the
page lowers its pixels by itself when frames come late.

**What would make it better.** A living beetle of the same kind, photographed once from the front: it
would give the true size of the spot and the six faint ones that some insects show round it.
