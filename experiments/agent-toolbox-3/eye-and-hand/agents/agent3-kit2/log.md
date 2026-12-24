# Friction log, agent 3

Written while working. Costs are counted in rounds: one round is a program written or changed, run, and its pictures looked at.
(The first entries carried costs in minutes that I had not measured; they were replaced by rounds at the end.)

1. WRONG. I wanted to see the depth map to understand the form. `look(field=p.depth)` prints "field shown from .. to .." twelve
   times and shows a patchwork: every tile is stretched by its own percentiles, so the map has steps that are not there and the
   printed range belongs to no picture. (The stretching happens inside the tile function.) A field between 0 and 1 is right only
   by luck. Went on with my own viewer (`field.whole(k)`, one stretch, saved with PIL). Cost: one wrong first impression, one round.
2. WRONG. The animal has holes in it: `p.body` as given has five black holes in the front shield, up to 250 px (2300,2550;
   2900,1760; 3680,2000; 4180,2020; 1840,3280). In the untouched picture you do not notice, because the shield is dark there; the
   moment light comes up they are perfectly flat black blobs with clean edges, like burns. KIT.md says "if the outline is wrong"
   but does not say that it IS wrong. Have to fill the holes myself. Cost: one spoilt round of looks, 12 lines of code.
3. MISSING. The one thing this picture needs most: take the film of fibres, grains and dust off the wing cases without losing the
   pits' own glints and without a smooth, painted skin. `calm` is for noise, `detail(4, .5)` flattens glints and dirt alike, `clean`
   replaces everything it marks by a blur, and KIT.md itself says `like` is poor on fine lines. There is no call that separates
   "small bright thing" from "the surface it lies on". Wrote it myself: a median surface 46 px wide, the excess over it, a
   morphological opening (thick as a glint = keep, thin as a fibre = dim), colour as second witness (dust is grey). Cost: two rounds, some 25 lines; worked
   at the first try and changed the picture more than everything else together.
4. MISSING. Dusty places are grey-brown where clean metal beside them is green or blue. I wanted the haze to take the hue of the
   metal round it. `gather` turns only hues that exist, `colour` scales what is there: 1.5 x grey is grey. Wrote it myself
   (colour of the truly coloured places, spread 300 px, laid into the grey ones). Cost: ten lines, tuned in three rounds.
5. IN THE WAY. `own(fn, reach)` hands me a tile at whatever sampling the look happens to use. A median, an opening or a connected
   component does not give the same answer at k = 1, 2, 4 and 8, so my cleaning would look different in the overview, at 1:1 and in
   the plate. The kit's own blurs solve that inside (`_coarse`), `own` does not, and KIT.md does not warn. Way round: work the whole
   picture as one array at k = 2 (`p.rgb.whole(2)`) and come back through `hand.field`. Then the kit is only my door and my viewer.
6. MISSING. The way back from an array to a picture. `hand.field(array, 2)` gives a Field, but making that a Pic needs `mix` (found by
   reading the source: a 3-channel Field is accepted) or the constructor `hand.Pic(stack, field, tone, [])`. Not in KIT.md.
7. MISSING. No plain fade: a light that falls along the frame (top, bottom, side), a gradient mask with two places and two values. Used numpy.
8. MISSING. No mask "near the outline": how far inside the edge of the animal a place lies. A rim light needs exactly that.
9. WRONG (or at least misleading). `clean` on single crumbs. The fill is one averaged tone from everything round it, bright glints and
   the neighbour across an edge included. On the wing case a 60 px crumb became a smooth coin, lighter than its surroundings; on the eye
   (amber against black) it became three grey-green smears; on the rim of the wing case a grey thumbprint. At 100 % one sees it at once,
   and later contrast steps make it louder. Went back and used `heal` with a source I chose myself. Cost: three rounds of look and repair.
10. IN THE WAY. `heal` covers one round place. A thread, a hair, a bent fibre needs a stroke: the same brush pulled along a line with the
   source moving along. I set three overlapping discs by hand on the eye and guessed the direction of the crescent.
11. MISSING. `heal` without a source tries 16 neighbours at one distance (2.6 r) and compares only the ring's mean: across an outline or a
   curved eye it can take ground or shield. No way to say "take it from along the eye". Always gave the source by hand.
12. MISSING. `like` and the measured masks know light, colour and depth, but not SHAPE: "round and as thick as a glint" against "long and
   thin". That is what tells a pit from a fibre here. Written as an opening (entry 3).
13. IN THE WAY. The developing curve hides how hot a light is. The two lit pools stood 1 to 4 stops over white and showed as
   milky mint at code 216 to 235; nothing in the pictures says "you are on the shoulder", only `ask` did (stops_10_50_90). I had pushed
   three versions before I asked. Wanted: a warning in the look, or a call "bring this area's light into the range where the screen
   still shows relief". Found another way: a mask by light over 60 px, expose down, colour up, detail 50.
14. UNCLEAR. `develop` belongs to the whole picture and the last one wins, while `light(lo, hi)` masks read scene light before it. So the
   numbers I see (codes) and the numbers I mask by (stops) have no visible relation. I needed a look with stops written on it.
15. WRONG. `plate` with a turn cuts nothing for you: the empty wedge at the frame edge must be avoided by choosing the box by hand, or
   the legs at the frame edge end in a slanted black cut. Not mentioned in KIT.md.
16. MISSING. `look` cannot show the plate's frame: composing (box, turn) means writing a full plate each time, or drawing in my head.
17. SLOW. The plate through a long program at k = 1 (picture 2, 4760 px wide) took 85 s in its first form, without a word on the way.
18. MISSING. No memory figure and no switch for it. The store is a constant in the source (1.4 GB); with my own arrays beside it the
   process reached 4.4 GB of committed memory. Set `hand.CACHE = 5e8` after reading the source: 3.5 GB.
19. MISSING. `hand.field(array, k)` only for a whole picture. For a worked window at full resolution I had to write my own Field with offset
   and black outside.
20. IN THE WAY. Any mask by place needs numbers read off rulers. The rulers are good, but I typed some 90 coordinates (outline of the
   metal, collar, eyes, crumbs) that a "follow this edge from here to there" would have given exactly.
21. MISSING. Flat green patches with sharp edges lie beside many pits on the shield (far out of focus light, or the join of the planes).
   They look like cut paper once the shield is lifted. No mask by TEXTURE (smooth against rough) to catch them. I measured it: patches
   0.09 to 0.13 stops of fine texture, true glints and pits 0.37 to 0.71, so one threshold parts them. Cost: two rounds.
22. MISSING. No way to see two versions of the PLATE side by side at 100 % of the plate. `sheet` shows the picture at its own zooms with
   other sampling, `plate` writes one file. Wrote a small cropper.
23. UNCLEAR. `heal(x, y, r)` fades from .8 r to 1.2 r, `clean(mask)` grows the mask by `rim` and blurs it: neither says how large a mark
   must be drawn to cover a crumb of a given size. Both needed a second try.

## The calls that helped most

- `hand.open_stack(..., turn=270)`: one line and the animal stands upright with one set of coordinates everywhere.
- `look` with rulers: every coordinate in my program was read off it. The best thing in the kit.
- `sheet` with several places: the choice between four treatments of the lights was one look.
- `ask`: the stops told me what the picture hid (entry 13).
- `heal` with a source: invisible repairs on the eye, on the bristles of the head, on the rim of the wing case.
- `p.rgb.whole(k)` / `field.at(window)`: the door out to numpy; without it this picture would not exist.
- `light(lo, hi, size=60)` as a mask with `expose`, `colour`, `detail`: the relief in the two lights, one line.
- `plate`: turn, box and long side in one call, right at the first try.

## Account

**The idea.** The untouched picture already holds a night sky: a black shield full of pits, and in each pit a crescent of green light. So the
picture is about night over a beetle. The dark is left dark, the pits are its stars, the edge of the shield is a line of dawn, and
under it two lights stand on the wing cases, one green and one blue, with the fine scratches ringing them like star trails. The amber
eyes and antennae are the only warm things. Everything in the program serves that: take away what is neither star nor light nor form,
and let the frame's edges go into the night.

**Tried and thrown away.**
- Evening the light over the whole animal (`even` .65). It shows everything and says nothing: dust, stains and the joins of the planes
  come up first, and the lights lose their place. Opposite of the idea.
- More form by `detail(1000, 1.6)`: hardly to be seen, the form is too dark to carry it. Replaced by a rim light and a wide dodge.
- Strong tint of the hazy places (.85): the wing cases turned into green fog. Down to .7 with less colour.
- Strong bloom (.05 at two sizes): splendid at the size of a thumb, but the beetle became a lamp and the metal turned to milk. Down to .022
  and .013.
- Lights held in over 24 px, then over 110 px: the first flattened the relief it should have saved.
- Detail 1.4 in the lights: enamel, with dark outlines. Down to 1.2.
- `clean` on the eye and on the head (entry 9).
- The legs as bright as the first version had them: they pulled the eye out of the frame. They, and the antennae, now fade towards the edges.

**The weakest place.** The wing cases between and below the two lights, at 100 %. Real dirt, fibres and grease lie there. I dimmed the film
and gave it the colour of the metal, but I did not remove it, and at full size it reads as a hazy, spotted surface, not as clean metal;
beside the right tuft there is a small patch with a jigsaw pattern from the join. Second: the antennae and legs were cut by the
camera's frame; the fade hides that at the top, not wholly at the sides.

**The five things I would most want the kit to do.**
1. Part what lies ON a surface from the surface, by size and shape (dot, thread, film), and give me a handle for each: dim, remove, tint.
2. Masks by shape and texture (round / long, smooth / rough) and by distance from the outline, beside those by light and colour.
3. Repair with real texture along a stroke, with the source following the form; and automatic repair that never leaves a smooth coin.
4. A look that warns: what stands on the shoulder of the curve, what is black, where the given outline has holes, in the frame of the plate.
5. `own` on a fixed sampling with a whole window (and back into a picture in one documented call), so that medians, openings and
   distances mean the same at every zoom, with the memory it takes said beforehand.
