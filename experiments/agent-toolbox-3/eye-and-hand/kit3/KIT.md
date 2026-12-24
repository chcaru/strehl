# hand: work on one finished photograph

The photograph is a focus stack of an insect: over a hundred frames, joined into one sharp picture in linear
light, with far more range than a screen shows, and a depth map. You change it by writing small Python
programs. Nothing is computed until you look, and then only what you look at. No call changes a file; each
returns a new picture.

```python
import hand
p = hand.open_stack('stack', turn=270)            # untouched, stood upright; every coordinate is of the upright picture
eye = p.ellipse(2600, 1600, 200)                   # a mask: a soft field from 0 to 1
q = p.detail(60, 1.4).expose(1.5, eye)             # two changes
q.look('a.png')                                    # writes a PNG with rulers: open it and see
q.look('b.png', at=(2600, 1600), zoom=4)           # each px as 4 x 4
```

**Places and sizes** are px of the full picture, x to the right, y down. **Light** is in stops: 0 is the
sensor's white, -10 a thousandth of it; glints reach +3 to +5, so `develop(white=5)` keeps their shape.
**Code** is what the screen gets, 0 to 255. Colours no screen can show are eased inside at opening.

## See

| Call | Gives |
| --- | --- |
| `p.look(out, at=None, zoom=None, size=(1400,1000), field=None, over=None)` | A PNG. `at`: nothing, `(x, y)` or a box `(x, y, w, h)`. `zoom` 1 is native; look for faults at 4. `over`: a mask in red on the picture. `field`: a field alone. `proof=True`: slower, exactly what the plate will be; judge tone on that |
| `hand.sheet([(name, pic), ...], out, at=[None, (x, y)], zoom=1, size=(460,340))` | Variants and masks (in red) side by side, one row a place: `None` the whole, `(x, y)` at `zoom`, a box fitted into `size` |
| `p.ask(at=None, mask=None)` | Numbers: codes, stops, brightest, share at exact black, at white and with one channel stuck at 0, hue, colourfulness, depth, contrast by size. With nothing given: the animal |
| `p.places(mask, n=20)` | The separate pieces of a mask: place, size, light |
| `q.changed(p, out=None, n=8)` | Where two pictures differ most, with a sheet of those places |

## Select (masks: `&` and, `|` or, `~` not, `* 0.5` half; `.soften(px)`, `.grow(px)`)

**By pointing:** `p.like([(x, y, r), ...], no=[(x, y, r), ...])` marks what looks like the places you name and not
like the others, by light, colour, structure and depth. Look at the mask, add the places it got wrong, ask
again. Good at crumbs, stains, one kind of skin; poor on fine lines.
**The animal divided:** `p.materials({'gold': [(x, y, r), ...], 'skin': [...], ...})` gives one mask a name; together they
fill the animal, every place going to the material it looks most like. Ten places each do.
**By measure:** `p.light(lo, hi, size=0)` in stops; `p.planes(lo, hi)` by depth (plane number; larger is nearer to
you); `p.hue(deg, width)`: 30 red, 70 orange, 110 yellow, 145 green, 195 cyan, 260 blue, 320 purple;
`p.glints(size, over)` small places brighter than what is round them.
`p.pieces(mask, size=(4, 60), stretch=(1, 2.5))` keeps pieces of a mask by their form: a crumb is as long as wide, a
bristle four times longer and more. `p.inside()`: px inside the outline.
**By hand:** `p.ellipse(x, y, rx, ry, soft)` (`soft=1` is a pool that falls off from its centre),
`p.shape([(x, y), ...], soft)`, `p.fade((x, y), (x2, y2))` from 0 at the first point to 1 at the second. A mask made from the untouched `p` stays put however you change `q`.
**Given:** `p.body` the animal, `p.ground` the rest, exact black in the result; `p.with_body(mask)` if the
outline is wrong.
**Fields:** `p.lum` (stops), `p.depth`, `p.chroma()` (0 is grey), `p.facing(from_deg, height)` (how squarely the
form faces a lamp). `field.blur(px)`, `+ - * /`, `field.point(fn, *fields)` for any numpy function of the
values, `field.whole(k)` the whole as an array, one sample per `k` px, `hand.field(array, k)` the way back.

## Change (each takes `mask=` and returns a new picture)

| Call | Does |
| --- | --- |
| `expose(stops, mask)` | More or less light. `stops` may be a field |
| `even(amount, size, lift, drop)` | Dark parts (seen over `size` px) come up towards the animal's median light, by `amount` of the gap |
| `detail(size, gain, mask, limit)` | Contrast of structure about `size` px large (half to twice that): 2 doubles it, 0.5 halves it. 4 is texture, 60 is pits, 800 is form |
| `colour(sat, turn, mask)` | Colourfulness and hue, light unchanged |
| `gather(hue, pull, width)` | Draws neighbouring hues towards one: many yellows become one gold |
| `lamp(from_deg, height, stops, mask)` | Dodge and burn along the form, as if a lamp stood there: 0 right, 90 top, 180 left |
| `glow(size, amount, over)` | Light spilling softly from what is brighter than `over` stops |
| `calm(amount, size, mask)` | Quietens fine noise, keeps structure |
| `clean(mask, reach, rim)` | Covers what the mask marks with what lies round it: crumbs by the hundred |
| `heal(x, y, r, source=None)` | Covers one place with the surface beside it, texture too |
| `mix(other, mask)` | Another picture, program or field of three channels (`hand.field(array, k)`) where the mask is |
| `own(fn, reach, mask)` | Your own: `fn(rgb, k)` gets linear light `(h, w, 3)` of a piece; `k` is px a sample; `reach` is how far it looks. Medians, openings and counts need `sampling=2`, or every zoom shows another result |
| `develop(exposure, contrast, white, glints, glint_colour)` | How light meets the screen: stops, slope, stops over sensor white that become white, the share of the screen kept for the light over white (0 to 0.3; more keeps glitter apart), how much colour the brightest light keeps (0 to 1) |

## Aim

`p.want(mask, codes={5: 45, 50: 125, 95: 200, 99.9: 240}, hue=90)`: say how light a thing shall look on the screen, as
percentile and code, and the light is moved until it does; the order of light in it stays. One `want` a material is
a picture written as a table. Give the brightest light a row of its own, or glitter goes flat.

State what must become true and let a solver find the settings:

```python
v = hand.aim(lambda e, c: p.develop(exposure=e, contrast=c), dict(e=(-1, 1, 4), c=(.8, 1.1, 2)),
             goals=[(p.body, 'code50', 60)], holds=[(p.body, 'white', 0.1)])
```

A goal or hold is `(mask, what, value)`; `what` is `code50` or any percentile, `chroma` (percent), `hue`,
`black` or `white` (percent of the mask). It prints what it reached and which handle stands at its limit.

## Finish

`q.plate(out, long_side=2400, turn=0, box=None, margin=0)` writes the finished picture: turned clockwise by
`turn` more degrees, cut to `box`, with extra ground round it. The ground is exact black.
`at = q.plate(...)`; `at(u, v)` gives the place in the picture of the plate's px `(u, v)`.

Put several looks in one program: opening costs a second, and what was worked out once is remembered.
`hand.py` is short; read it when you need to know more, and use `own` where it stops.
