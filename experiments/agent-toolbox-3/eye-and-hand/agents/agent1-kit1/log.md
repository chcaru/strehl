# Friction log

(written while working; numbers are the order in which I met them)

1. IN THE WAY. I wanted to see the beetle standing head-up from the first look, because that is the picture. `look` and
   `sheet` cannot turn; only `plate` can. I wrote `board()` (plates into a temp file, pasted side by side, some 20 lines).
   Every place I then see on a board has to be turned back in my head to master coordinates before I can use it. Cost:
   10 minutes in all, and a steady tax.
2. WRONG. In the sapphire of the feet and claws the kit draws black holes and black rings (1120,2250) at zoom 3. Not dirt:
   the light there is bluer than a screen can show, its luminance as computed is negative, and `display` turns that into
   exact black. A photographer sees burnt, broken blue in the most beautiful part of the legs. I wrote my own `gamut()`
   (ease the distance from grey into range before the tone curve). Cost: 15 minutes with measuring.
3. WRONG (same root). The gold net is neon yellow with its blue channel flat at 0: the texture of the gold is gone and
   the colour is highlighter pen, not metal. Same cure.
4. UNCLEAR. KIT.md says 0 stops is the sensor's white. The gold holds light up to +5 stops (32 x white). Nobody told me
   the glints reach that far; `develop(white=...)` default 1.0 throws four stops of glint shape away. Found by printing
   the maximum. `ask` gives 99.9 % of the light (1.3) and hides it. Cost: small, but I would have finished the whole
   picture without knowing.
5. MISSING. No word on what the animal is, how large, how it was lit (crossed polarisers? one lamp or all round?). I had to
   guess which of its colours are the animal and which the light.

6. MISSING. No way to say "the grey crumbs, but not the hairs, not the eyes, not the crusted joints". `glints` finds bright
   places of any colour, `hue` finds colours but there is no mask for *absence* of colour, nothing knows long from round.
   `heal` does one crumb at a time with 7000 of them on this animal. I wrote `clean.py` (grey and tan, brighter than the
   median round them, sorted by shape; crumbs filled, crusts only quietened, hairs left). The most expensive thing I
   did: about 100 lines and three attempts, the first of which melted the leg joints into plasticine.
7. MISSING. Anything that has to know the whole picture (connected pieces, medians, "how long is this") does not fit
   `own(fn, reach)`, which is handed tiles. And there is no way to put a whole-picture array back in as a field or
   picture. I wrote `baked()` and used private names (`Win`, `_fit`) to do it.
8. WRONG (in my own cure for 2 as much as in the kit). After easing blue into gamut it goes violet. `colour(1, -14, mask=hue(275,32))` put it back to azure. Kit was
   good here once I knew. Whoever fixes 2 must keep the hue as the eye sees it.
9. SLOW, badly. Lift, detail, a hue mask of that, a dome, glow: five ordinary steps, and a board of three variants did not
   finish in 120 s (single steps took a second). Every step asks its parent for two to four different windows, so work
   grows by a power with depth, and the cache is keyed by exact window. KIT.md promises "a second or less". I wrote
   `bake()`: work it out once at half size and go on. Cost: a killed run, 10 minutes.
10. MISSING. A pool of light with a soft fall-off (what any darkroom printer does first). `ellipse` is a flat plateau with
    a soft rim; `lamp` follows the depth map. Wrote `dome()` by hand with `np.mgrid` in a Field.
11. IN THE WAY. "That pink crumb on the plate" has a place in the plate, turned by 88.4 degrees, scaled, with a margin.
    Nothing tells me where it is in the master, so I could not heal it. Wrote `where()` (inverse of the plate's
    geometry). `plate` should print it or draw it at the rim, on request. Cost: 5 minutes, and a wrong guess before.
12. MISSING. "Make it gold": bring the yellow-greens and peaches of the net round ONE gold, orange in the deep, pale in
    the light. `colour(turn)` turns everything by the same angle, so peach goes pink while lemon goes gold. Wrote
    `one_gold()`. It changed the picture more than any other step: highlighter pen became metal.
13. IN THE WAY. The curve flattens all light over about one stop to one cream; the glitter in the gold becomes a plateau.
    `white=6` helps little because the curve is one shoulder for shadows and glints alike. I drew the glitter out by
    `detail(9, 1.9, mask=bright)` before it. I wanted: "roll the top five stops into the last 40 codes, keep their order".
14. UNCLEAR. `detail(size, gain)`: nothing says that the band is size/4 to size (sigma), so `detail(60)` also misses
    texture under 15 px; I read it in the source. Found good values by trying.
15. MISSING. `light()` masks change under my hands: after each change the mask made from the new picture is another one.
    It is logical, but every threshold has to be found again after a lift. A mask of the *master's* light, or in screen
    codes, would be steadier.
16. MISSING. The ground's edge. The `body` mask follows hairs with a cut-out margin of a few px, cuts faint edges of the
    feet raggedly (visible only when the shadows are lifted), and an out-of-focus ghost of a hair fan at (7690,4040)
    stands inside it as if it were animal. I had to blacken that by hand with a polygon.
17. SLOW. The heavy version (native, a crop) needed `bake` with a box; five bakes, 45 to 90 s. `plate` alone, after one
    bake, 5 to 20 s for 3000 px; without a bake it did not end within reason.
18. IN THE WAY (small). `sheet` puts variants side by side but shows neither the whole head-up nor a before that is as
    bright as the after; I had to add `expose(1.5)` to the "before" by hand to judge what the cleaning did.
19. WRONG (small). `heal` without a source, and with one, matches the light by ONE ring gain a channel: across a leg that is half
    red, half black it left a dark disc; choosing the source needs three looks.
20. MISSING. `help`: `hue` has `chroma=` and `size=`, `light` and `planes` have `soft=`, `glow` a mask, `lamp` a size; KIT.md does
    not say so. Read from the source.
21. UNCLEAR. `lamp`: from_deg is in the master's frame. With the animal turned head-up, "from the top left" must be turned in the
    head. On these wing cases the depth map is so level that the lamp hardly models; I gave it up for a drawn pool.
22. MISSING. `ask` has no question I needed most: "is anything flat here" (share of px without texture at the top, or with a channel
    at 0). I found flat gold, flat blue and the black holes by eye at zoom 3.
23. MISSING. Undoing or comparing with an earlier *state of my program* is left to me: I copied `final.png` to `old1.png`. A
    sheet of "this program with exposure .5 / -1 / -1.1" by name, kept with its settings, would have saved re-runs.

Count: IN THE WAY 4 (1, 11, 13, 18), MISSING 10 (5, 6, 7, 10, 12, 15, 16, 20, 22, 23), WRONG 4 (2, 3, 8, 19), UNCLEAR 3 (4, 14, 21),
SLOW 2 (9, 17).

## What helped most

- `look(at, zoom)` and `sheet` at three or four chosen places: nearly every decision was made there.
- `own` / `Field(lambda w: ...)`: when the kit stopped, I could go on in ten lines.
- `hue(deg, width) & shape`: "the reds of the wing cases only" is one line, and it is good.
- `detail(50, 1.5, E)` with the ground kept out of it: drew the net out of the pits with no halo at the rim.
- `plate(turn, box)`: exact, clean, no fuss.
- That a picture is a program and nothing is ever damaged: I threw work away without fear.

## The idea

The animal runs through the spectrum as it goes outward: gold at the heart, green in the blades of the hind legs, sapphire in the
feet; and those feet close a ring under it in which two claws almost touch. So: head up, black ground, one pool of light on the
wing cases, everything else lit only as far as its own metal speaks, and the eye led from the gold along the green to the gap.
`final-2` is the other half of the idea: close up, the back is enamel work, a net of gold round pools of turquoise.
`final-3` is the ring alone.

## Tried and thrown away

- Evening out the light of the whole animal (base light x .5): every part visible, no picture; the gold went khaki.
- `lamp` on the wing cases: the depth map is too level to model them. Replaced by a drawn pool of light.
- `glow` round the gold: at 30 px it filled the dark between the ridges with brown fog. The black between is what makes gold.
- "Night", contrast 2.4, only glints left: strong for a second, then it is a cut-out; the copper skin was missed.
- First dust removal (fill everything grey): clean, and the leg joints looked melted. Now crusts are only quietened.
- A turn of all yellows by -14 degrees: highlights went peach. Replaced by gathering the hues round one gold.
- Lifting the head as much as the legs: a grey plastic helmet. It is a black head; it stays dark, with its grain and some blue-green.

## The weakest place

The outer thorax and the head. There the dust was dense and the light thin, so what I filled is softer than what lies beside it
(at native size one sees soft round patches), and the head stays the quietest part of the picture although it is the face. Next:
the crusted joints of the hind feet, still grey; the cream plateaus in the brightest gold at zoom 3.

## Honesty

Every shape is captured. Moved: light (lifted in legs, head and tail; a drawn pool on the wing cases; darker flanks), contrast
of the net, hues of the gold gathered (lemon and peach towards gold, up to some 20 degrees), blue turned back by some 25
degrees in all after its gamut easing, turquoise partly raised in colour (x2 in the grey deposits of the pits, which I also darkened by .9 stop).
Replaced: about 10 % of the animal's surface, crumbs filled with the median of what lies round them. Painted out: one
out-of-focus ghost on the right edge of the thorax. Three spots healed by hand. No glow and no form was added; the pool of light
only multiplies what was captured.

## Five wishes

1. Colours out of the screen's range shown whole: eased inside with the hue the eye expects, no black holes, no flat channel, and
   the five stops of glint over white rolled in with their order kept. By default, before I touch anything.
2. A cleaning brush that knows crumb from hair from crust: `dust(size, colour, keep=hairs)`, over the whole animal, with a mask I
   can look at and correct, and a fill that carries texture.
3. "Keep this" (`bake`) done by the kit itself, so that the tenth step costs what the first does; and whole-picture arrays in and out
   as fields and pictures.
4. Work in the frame of the final picture: turn and crop once, then look, sheets, rulers, lamp directions and clicks all in that
   frame, with the way back to the master.
5. Light and colour as a printer thinks: a drawn pool or gradient of light with fall-off; "gather these hues round this one, deep
   ones towards orange"; masks that stay tied to the master's light or to a material (gold net, copper skin, turquoise pit).

Files: `final.py`, `final-2.py`, `final-3.py` choose the frame; `picture.py` is the picture; `ops.py` and `clean.py` are my own operations; `view.py` shrinks a plate for looking. `hand.py` is unchanged. Entries 11 to 22 were written in one sitting two thirds of the way through, not each at its moment.
