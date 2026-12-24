# hand: work on one finished photograph

The photograph is a focus stack of an insect: over a hundred frames, joined into one sharp picture of
9504 x 6336 px in linear light, with far more range than a screen shows, and a depth map. You change it by
writing small Python programs. Nothing is computed until you look, and then only what you look at, so a
question costs a second or less. No call changes a file; each returns a new picture.

```python
import hand
p = hand.open_stack('stack')                      # the untouched picture
eyes = p.hue(30, 25) & p.ellipse(8000, 2600, 400)  # a mask: a soft field from 0 to 1
q = p.detail(60, 1.4).expose(1.5, eyes)            # two changes
q.look('a.png')                                    # writes a PNG with rulers: open it and see
q.look('b.png', at=(8000, 2600), zoom=4)           # each px as 4 x 4
```

**Places and sizes** are px of the full picture, x to the right, y down. **Light** is in stops: 0 is the
sensor's white, -10 a thousandth of it. **Code** is what the screen gets, 0 to 255.

## See

| Call | Gives |
| --- | --- |
| `p.look(out, at=None, zoom=None, size=(1400,1000), field=None)` | A PNG. `at`: nothing, `(x, y)` or `(x, y, w, h)`. `zoom` 1 is native; look for faults at 4. `field`: show a mask or field |
| `hand.sheet([(name, pic), ...], out, at=[None, (x, y)], zoom=1, size=(460,340))` | Variants side by side, one row a place (`None` is the whole) |
| `p.ask(at=None, mask=None)` | Numbers: codes, stops, share at exact black and at white, hue, colourfulness, depth, contrast by size. With nothing given: the animal |
| `p.places(mask, n=20)` | The separate pieces of a mask: place, size, light |
| `q.changed(p, out=None, n=8)` | Where two pictures differ most, with a sheet of those places |

## Select (masks: `&` and, `|` or, `~` not, `* 0.5` half; `.soften(px)`, `.grow(px)`)

`p.body` the animal, `p.ground` the rest. `p.light(lo, hi, size=0)` by light in stops. `p.planes(lo, hi)`
by depth (plane number; larger is nearer to you). `p.hue(deg, width)` by colour: 30 red, 70 orange, 110
yellow, 145 green, 195 cyan, 260 blue, 320 purple. `p.glints(size, over)` small places brighter than what
is round them. `p.ellipse(x, y, rx, ry)`, `p.shape([(x, y), ...], soft)` by hand.
Fields: `p.lum` (stops), `p.depth`, `p.facing(from_deg, height)` (how squarely the form faces a lamp).
`field.blur(px)`, `+ - * /`, and `field.point(fn, *fields)` for any numpy function of the values.

## Change (each takes `mask=` and returns a new picture)

| Call | Does |
| --- | --- |
| `expose(stops, mask)` | More or less light. `stops` may be a field |
| `detail(size, gain, mask)` | Contrast of structure about `size` px large: 2 doubles it, 0.5 halves it. 4 is texture, 60 is pits, 800 is form |
| `colour(sat, turn, mask)` | Colourfulness and hue, light unchanged |
| `lamp(from_deg, height, stops, mask)` | Dodge and burn along the form, as if a lamp stood there: 0 right, 90 top, 180 left |
| `glow(size, amount, over)` | Light spilling softly from what is brighter than `over` stops |
| `calm(amount, size, mask)` | Quietens fine noise, keeps structure |
| `heal(x, y, r, source=None)` | Covers a crumb from a place beside it |
| `mix(other, mask)` | Another picture (or program) where the mask is |
| `own(fn, reach, mask)` | Your own: `fn(rgb, k)` gets linear light `(h, w, 3)`; `k` is px a sample (looks at small zoom are computed coarsely); `reach` is how far it looks |
| `develop(exposure, contrast, white, glint_colour)` | How light meets the screen: stops, slope, stops over sensor white that become white, and how much colour the brightest light keeps (0 to 1) |

## Aim

State what must become true and let a solver find the settings:

```python
v = hand.aim(lambda e, c: p.develop(exposure=e, contrast=c), dict(e=(-1, 1, 4), c=(.8, 1.1, 2)),
             goals=[(p.body, 'code50', 60)], holds=[(p.body, 'white', 0.1)])
```

A goal or hold is `(mask, what, value)`; `what` is `code50` or any percentile, `chroma` (percent), `hue`,
`black` or `white` (percent of the mask). It prints what it reached and which handle stands at its limit.

## Finish

`q.plate(out, long_side=2400, turn=0, box=None, margin=0)` writes the finished picture: turned clockwise by
`turn` degrees, cut to `box`, with extra ground round it. The ground is exact black.

`hand.py` is short; read it when you need to know more, and use `own` or plain Python where it stops.
