# Material: what the animal is made of

Status: Proposal (design round 3 of the agent toolbox, topic `material`). Prototypes only; nothing is in a
product crate. Pictures and scripts: `experiments/agent-toolbox-3/material/`, with `captions.txt`.

No learned model was tried. Everything here is plain arithmetic on the finished master, the depth map and
the RAW frames. No weights and no foreign code come with it.

## The idea in one paragraph

A picture of an insect is not made of pixels to its photographer. It is made of pits, scales, hairs, veins,
glints, dust, and the shell under them. There is an exact way to get from one to the other. Every picture is
the sum of nested bright **things**: each thing adds some light to what it sits on. The tree of all things
gives the picture back to the last bit when every thing keeps its light. So a glint can be asked how large,
how bright, how round and what colour it is, in micrometres and in light. It can then be raised, lowered,
moved, recoloured, spread or laid in a drawer. The same tree serves the glint, the scale and the dust.

## 1. Primitives

Seven. The honesty word follows from what the primitive does and cannot be set by hand.

| # | Name | In -> out | What it does to a picture | Needs | Cost | Honesty |
|---|---|---|---|---|---|---|
| 1 | `trait(kind, size)` | Stack or Look -> Field | Nothing by itself. Tells every place what it is like: light, purity, dominant wavelength, grain, vein-ness, slope | The master; depth for slope | seconds a picture | none (a measure) |
| 2 | `things(field)` | Field -> Things, a table with a mask for each row | Nothing by itself. Names every bright thing with its size, width, length, direction, height over its foot, colour, plane | The master and the noise model | seconds a picture, then instant | none (a measure) |
| 3 | `like(yes, no)` | touches -> Mask, or a pick of Things | Selects "places like these, not those", with its reasons in words | 1 or 2 | seconds a picture | none (a measure) |
| 4 | `regain(things, gain)` | Things, Along -> Look | Raises or lowers things and leaves the shell, or lifts the shell and leaves the glints | 2 | instant after 2 | tone |
| 5 | `along(surface + shift)` | Stack, Field -> Layer | Reads the stack on any surface: on the animal, or some planes in front, where every glint is a round pearl | The placed planes | seconds with planes at hand, else a render | chosen |
| 6 | `slide(mask, factor)` | Look, Mask, number -> Look | Slides the shell's own colours along the spectrum, as a tilt does | 1, 3 | seconds a picture | computed colour: `tone` until measured, see section 4 |
| 7 | `each(things, op)` | Things -> Plate or Layer | Does one thing to every thing in its own frame: recolour, sort, lay out, turn, take off and fill | 2 | seconds a picture | moved, or `added` where a hole is filled |

`fill(hole)` is the small helper under `each(take off)`. It writes light that the camera did not catch, so
every pixel it writes carries the word `added`.

**How a thing is named.** A thing is a patch of the tree. Its row holds: area and width in µm, length and
direction, light, the light it sits on, height in sigmas of the injected noise, colour, and **crispness**: over
how many stops of threshold does the outline stay the same? A flake, a scale and a pit rim have a wall, so
the outline stays. A sheen has a slope, so the outline swells. Crispness is the attribute that made the wing
work (section 3); size and height alone broke it.

**What is not here.** No primitive called "hair", "eye" or "dust". Those are picks by `like` or by rows of
the table. There is no promise that dark shell can be told from the ground: an earlier lane showed that no
single sign does it, and the exact black ground stays with the product's ground key.

## 2. Compositions

Pseudo-code. `S` is the stack, `L` the finished look. Sizes are real sizes on the animal.

**A. "Show me the pits as pearls."** Nobody can do this from a stacked picture, as far as the search in
section 6 shows; it needs the planes that stacking throws away. Picture: `pearls-row.jpg`.

    surface = smooth(S.depth, 0.2 mm)
    front   = along(S, surface - 12 planes)          # every glint is the lens's own disc; all captured
    pearls  = things(front).where(size 40..700 um, length < 3 x width, light > 1.3 x foot)
    out     = L + 1.5 x light(pearls)

Goes wrong: where the surface turns inside one disc, the disc becomes an egg. Scratches that shine also
become discs. The sharp picture under the discs loses contrast, so 1.5 is near the top of what looks good.

**B. "Clean the wing, but do not touch a vein or a colour."** Picture: `wing.jpg`.

    veins  = trait(vein, 3 px) > 0.75
    flakes = things(L).where(crisp > 0.9, area 60..20000 px, width > 3, colour near touch(4 flakes))
    specks = things(L).where(crisp > 0.7, area < 60, not on a line)
    out    = each(flakes + specks, take off to the foot, fill from the membrane beside it) except veins

Goes wrong: flakes that touch each other or a vein stay. The fill is a guess and has to be called one.

**C. "Turn the beetle in the light."** Picture: `turned-row.jpg`.

    shell = like(yes: 9 touches on shell, leg and rim; no: 8 touches on dust, eye and hair)
    out   = slide(L, shell, 0.95)                     # or slide(tilt: 30 deg) once the law is measured

Goes wrong: a purple has no single wavelength, so it stays. The law is assumed today (section 4).

**D. "Lay its scales in a drawer, by colour."** Picture: `drawer.jpg`.

    scales = things(L / light round about).where(size 26..58 um, round, sharp)
    plate  = each(scales.sort(dominant wavelength), place on a grid)

Goes wrong: two scales that touch are cut as one, and a scale half in shade is cut as a fragment.

**E. "Let me see the shell without losing the sparkle."** Picture: `form-row.jpg`.

    glints = things(L).where(size < 0.22 mm, width < 60 um, height > 6 sigma, light > 1.25 x foot)
    form   = regain(L, glints, 0)                     # the body light alone
    out    = curve(form, power 0.62) + 3 x light(glints)

A tone curve on the whole picture lifts shell and glint together and flattens both. Here they are separate.
Goes wrong: the lifted form shows its patches in the darkest shell and turns a little grey.

**F. "Every scale its own colour."** Picture: `opal-crops.jpg`.

    out = each(scales, colour x (own colour / the neighbours' mean colour) ^ 0.8, light kept)

Goes wrong: patches in the blurred part of the leg are taken for scales. A sharpness trait must exclude them.

**G. "Only what the lamp can move."** Not made; needs the capture of section 4.

    shell = places whose dominant wavelength moves between lamp 1 and lamp 3
    dust  = places whose colour does not move

This would select by physics and not by looks, and would replace the touches of C.

## 3. What the pictures show

All are author-run and MEASURED only in the sense that the counts below come from the scripts named. Judged by
one pair of eyes, at half size, on one picture each.

**Pearls** (`planes.py stern 2`, then `pearls.py`). 64 of the newest beetle's 131 planes, one shot each, were
decoded, placed by the capture's own warp map and read 12 planes in front of the surface.
- The 6,120 discs are round over most of the back, each with the thin ring that this lens draws.
- They keep the glint's true light, because the short exposures of the ladder were used (exposure ratios
  7.98 and 80.4, measured on each plane). A blur computed from a clipped highlight comes out grey.
- Captured: every photon. Computed: which plane is read where, which discs are picked, and the sum in "both".
  "Both" therefore holds a glint's light more than once. It is not a photograph of one moment.
- At the front edge of the neck the ground key cuts discs that hang over dark shell. The key was made for the
  sharp picture and must be made again for this one.
- A product build would look better: four shots a plane in place of one, and full size in place of half.

**Wing** (`wing.py`). 17,641 pieces on 6.7 % of the box went in one act. The interference colours, the veins
and the dark spot at the wing's edge stay.
- In the densest part several large flakes stay (`wing-crops.jpg`, last row), and two pale lumps near the tip.
- A few short cross veins under flakes are gone. Nothing in the picture can bring them back.
- FAILED first: `wing-failed.jpg`. Height and size alone took the membrane with the dust.

**Drawer and opal** (`scales.py`). 6,244 patches were taken for scales. 1,162 are round and between 26 and
58 µm; 800 were laid out. Half of the 800 lie between 487 and 498 nm (dominant wavelength). The few at the
yellow end are partly not scales. Micrometres rest on the recorded magnification of 2.83.

**Form and things** (`form.py`). 82,615 things on 23.4 % of the picture. Form plus things differs from the
capture by at most 1e-6 of sensor white. The form alone shows a shell that the finished picture hides: green
to the left, blue to the right, purple flanks, a brown field behind.

**Dust on the scarab, thing by thing: FAILED** (`dust.py`, `dust-failed.jpg`). From 11 touches on dust and 14
on other things the pick took 15,236 things: dust, but also the eye, hairs and pale pits. Dust, a hair's lit
flank and a pale pit are alike in every column of the table. More touches will not cure it. A trait that
differs is needed: the plane a thing lies in against the plane of the shell under it, or composition G.

**Controls** (`checks.py`, output in `checks.txt`), MEASURED:
- Gain one on every thing gives the input back within 6e-8, in a picture that reaches 11.6.
- A flat field of pure noise, 800 x 1000 px: no thing higher than 6 sigma at three light levels. At 3 sigma
  the darkest field gives 107 false things, so 3 sigma is not a safe limit. The beetle gives 7,161 at 6.
- 200 planted discs at +30 % and at +100 %: all 200 found, none invented.

## 4. The turned scarab: what is known, and how to make it measured

**Which panel is the capture.** The first (left) panel of `turned-row.jpg` is the capture. The angle at which
its light met the shell was **not** known and not measured. An earlier version of the crops called that panel
"0 deg", which was wrong. The other three are computed: each shell colour's dominant wavelength is multiplied
by 0.950, 0.897 and 0.841. Those are the factors of the law for layered shells,

    wavelength(a) = wavelength(square on) x sqrt(1 - (sin a / n)^2),

for a = 30, 45 and 60 degrees, with an ASSUMED index n = 1.6. So "30 degrees" is right only if the capture
was lit square on. It was not: the lamps stand to the side. Read the panels as "slid by 5, 10 and 16 %".

**What supports 1.6.** Published work on a jewel beetle models its layers with 1.6 to 1.7 and sees the green
band move to shorter wavelengths with the angle; for a second species 1.68 and 1.55 were fitted
([Stavenga and others 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3049007),
[Noyes and others](https://ore.exeter.ac.uk/repository/handle/10036/47262)). Read from search summaries, not
from the papers in full. Both are jewel beetles. The scarab is not one, and some scarabs have twisted layers.
So 1.6 for the scarab is ARGUED.

**What our own data says.** On the newest beetle round 2 read two mirrors at 18.5 and 29.2 degrees of
incidence, from the stack's own slopes. Blue over green goes from 0.38 to 1.06. In dominant wavelength that is
517 nm and 488 nm, a ratio of 0.945 (MEASURED, `checks.py`). The law at 1.6 says 0.972. The sign is right and
the size is about twice the law's. The two angles are uncertain by 10 to 15 degrees and the mirrors are two
different places, so this neither confirms nor refutes the law. It does say: do not call the slide a measurement.

**Why one capture cannot settle it** (`slope.py`, MEASURED). Over 22,898 cells of the scarab the colour does
not follow the slope of the depth map (rank correlation -0.03). ARGUED reason: a mirror facet is only seen when
it halves the angle between lamp and lens. With the lamps fixed, all bright facets have about the same few angles,
whatever the shell does at large. New angles need new lamp places.

**The smallest capture that fixes it.** One animal, one steel ball of 2 to 4 mm beside it at the height of the
back, the camera and the animal not moved, one lamp at three heights.

| Step | What | Why |
|---|---|---|
| 1 | Lamp about 20, 50 and 80 degrees off the lens axis, the same distance | Facets then lie near 10, 25 and 40 degrees |
| 2 | At each: one plane on the back, base exposure and the two short ones, four shots each: 12 frames, 36 in all | The glints must not clip; a colour read from a clipped glint is worthless |
| 3 | One plane on the ball at each lamp height, 12 frames, 36 in all, if the ball is not sharp in the first plane | The place of the reflection on a ball gives the lamp's angle to about a degree (DERIVED), and its colour is the lamp's own |

Law for a shell that is 570 nm square on (DERIVED):

| n | at 10 deg | at 25 deg | at 40 deg | 40 over 10 |
|---|---|---|---|---|
| 1.4 | 566 | 543 | 506 | 0.895 |
| 1.6 | 567 | 550 | 522 | 0.921 |
| 1.8 | 567 | 554 | 532 | 0.938 |

An error of 1 % in the ratio, about 5 nm, moves the index by about 0.1. The three heights give one effective
index. The thickness then follows: one pair of layers is about wavelength(square on) / (2 n), near 178 nm at
570 nm and 1.6 (DERIVED). It is the thickness of a pair, not of each layer. The camera sees three broad bands,
so the dominant wavelength stands in for the peak. The size of that bias is UNVERIFIED.

**What the first frames would have to show:**
1. The ball's reflection keeps its colour at all three heights. If it moves, the lamp changed: stop.
2. The shell's glints move to shorter wavelengths, step by step, each step larger than their scatter
   inside one frame. If the middle one is out of order, the law is the wrong one for this animal.
3. Dust, eye and hairs do **not** move. This is the prize: it selects the shell by physics (composition G).
4. The same index from the leg and from the back. If they differ, `slide` needs one factor for each part.

Until then the word in the picture's label is "colour computed, law assumed".

**How the shell was told from legs, dust, eye and hairs.** It was not told from the legs: the legs carry the
same layers, and their shine was meant to slide too. Dust, eye and hairs were told apart in two steps.
1. `like`, with 9 touches on shell and 8 on dust, eye and hair. It learns from nine named measures in a soft
   neighbourhood. Its reasons, as printed: purer colour round it (1.6), purer colour (1.3), brighter
   surroundings (0.7), hue (0.4). The numbers are medians apart, in spreads.
2. A guard on purity: a pale warm colour is dust or horn, a pure warm colour is gold shell.

**Where the selection fails** (`turned-selection.jpg`; crops in the third and fourth rows of
`turned-crops.jpg`):
- The dark flanks, the rear tip, the outer thorax and the upper legs are left out and keep their brown. They
  are too dark and too pale to pass as shell, though they are shell.
- Between the pits the mask is patchy, so brown shows between green pits at 30 degrees.
- A mask from step 1 alone keeps the eye and dust well but fades out over the thorax. A mask from step 2 alone
  turns the lit half of the eye green. Only the two together hold.

## 5. What Strehl has, and what the engine must expose

| Have today (read in the code) | What it lacks for this |
|---|---|
| `Glints` in `crates/strehl-edit/src/neighbourhood.rs`: one slider, 0 to 1.5, for light over 4 x a local body level | One number for all glints. No size, no place, no colour, no spreading |
| Glint layer, `crates/strehl-cli/src/merge_cmd/glint-layer.rs`: a second accumulator beside the fold | Its rule is fixed in the code. A caller cannot say which plane or which light |
| Ground spots, `ground-spots.rs`: up to 256 dots, up to 48 px, on the ground | Only on black, only dots, no fill on a membrane |
| Regions: ellipse, rectangle, polygon of at most 256 points, stroke | No per-pixel mask. A pick of 17,641 things cannot be said |
| Depth: `STREHL_DEPTH_MAP=on`, cells of 8 px | Good enough for `along` after smoothing; too coarse for a hair |
| `strehl-inference`: five planes in, tone fields out | Not a selector |

To expose, in order of worth:
1. **A mask of full size as a file**, soft, 8 bits, tied to the master it was drawn on, accepted wherever a
   region is. Without it none of this enters Develop.
2. **`things` as an engine routine** on a finished look: tree, table, mask of a pick, `regain`. It needs no
   render. ESTIMATE from the probe: 11.6 million px took 3.4 s for tree and crispness on one core on a shared
   PC, so a full picture is some 20 s before any speed work. Not a timing claim.
3. **The placed planes for a surface**: given a small field of plane numbers, give back the light there, with
   the ladder joined. After `record_fusion` every plane already lies placed on the device; the engine-ports
   note describes the tap. This turns `along` from a render and 6 GB of files into one pass over the stack.
4. **The noise model by place** (light to sigma), so that a height in sigmas means the same everywhere.
5. **The magnification of the capture**, so that sizes are micrometres without asking.

## 6. New and known

Searched once per line; one search is no proof of absence.

| Part | Known | Here |
|---|---|---|
| Tree of things | The max-tree and its attribute filters are standard; they make no new contours and move none ([overview in a Carlinet and Géraud paper](https://lre.epita.fr/dload/papers/carlinet.14.itip.pdf)) | ADAPTED: heights in sigmas of the capture's noise, gains in place of removal, crispness as the key attribute |
| Several planes in one picture | Focal stack compositing for freeform depth of field, Jacobs, Baek and Levoy 2012; they note that saturated places cannot be blurred by computing ([page](https://graphics.stanford.edu/papers/focalstack/)). Tools for "defocus stacking" exist | ADAPTED: a surface shifted along itself, glint discs picked as things, true light from an exposure ladder. No tool found that puts captured discs back on a sharp stack |
| Tilt law | Textbook optics; measured on jewel beetles (section 4) | ADAPTED: applied to a photograph through its dominant wavelength. No editor found that does it |
| Colour that moves with the lamp marks structure | ARGUED from the optics; not searched | Composition G |
| Glint against body light | Separation of shine by colour, polarisation or lighting is an old field ([example](https://vgl.ict.usc.edu/Research/FIBS)) | Not used: on this shell the shine has the shell's colour, so colour cannot separate them |

## 7. The hardest unknown

**Whether things can be named well enough without a person's eye.** The tree is exact, but what a row *is*
is a judgement. The wing worked after three failures and four touches. The scarab's dust did not work with 25.
On one subject a rule can be tuned; nothing here shows that a rule tuned on one wing works on the next. The two
ways out are better evidence (the thing's own plane; a second lamp) or a learned trait for selection only.
Neither was tried. For the agent this means: always show the pick before using it, as `opal-crops.jpg` does.

Smaller unknowns: `like` was given its touches by hand, not by an agent; everything ran at half size; no hair
against black was treated in this round, so "hair" as a pick is UNVERIFIED.

## 8. First step, within days

1. **Pearls, as a script beside the product.** It needs no engine change: the archive, the warp map and the
   depth map exist for each kept capture. Four shots a plane, full size, planes 6 to 16 in front, on the newest
   beetle. The owner chooses the shift and the strength by eye. It would be a picture no stacking program gives.
2. **`things` with `regain` in Develop**, in place of the one glint slider: "small", "large" and "the shell under
   them" as three gains, no mask file needed. Default 1, 1, 1 returns the picture to the bit.
3. **The three-lamp capture of section 4**, when the rig is free. It costs 36 to 72 frames.

The order is by what the owner would see soonest. The wing comes after them, because its fill adds light and
its rule has been seen to work on one animal only.
