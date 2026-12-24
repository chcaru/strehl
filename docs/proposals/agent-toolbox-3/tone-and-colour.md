# Tone and colour: say what must be true of the picture

Status: Investigation (round 3 of the agent toolbox, topic 5, 2026-12-23). Nothing here is in the
product. The pictures are numpy prototypes on finished masters. All measurements are the author's own;
no independent review has been done.

Pictures, scripts and numbers: `experiments/agent-toolbox-3/tone-and-colour/`. The three to open first:
`sternocera-today-byhand-solved.jpg`, `sternocera-four-aims.jpg`, `green-scarab-today-one-look.jpg`.

## 1. The short version

The Sternocera is a near-black beetle with two mirror patches. Today's develop shows two patches on
black. The light of the whole animal is in the master all the same: the skin's median is about 16 to 40
units of the sensor's 14,848 (MEASURED), which is dark but clean once shown at the size of a screen.

Three things hide it, and none of them is a missing slider:

1. **White is placed by the brightest thing.** The display baseline of this master puts white at 3.28
   times sensor white, because of the mirrors. On the Cyphogastra it is 0.30. The same skin would come
   out 3.5 stops darker beside a mirror than without one.
2. **The top of the tone curve has no room.** The brightest mirror light stands 13 stops over the skin.
   The highlights slider reaches its end long before that.
3. **The ground key works from brightness**, so it takes some of the animal's darkest skin with the
   ground, and any strong lift brings up what it left behind.

The proposal is one idea with four supports. **An agent or a person states what must be true of the
finished picture** ("the skin sits at lightness 12, the mirrors stay the brightest thing, at most half
a per cent burns out, the noise stays out of sight"). A small solver finds the handles in about a second
and reports what it could not meet. The supports are: light split by the size of what is lit, a tone
curve that never stops rising, the measured noise as a limit, and the medium (screen, HDR, paper) as an
input.

The same text of statements then works for another specimen, another screen or a sheet of paper, because
it speaks about the result and not about slider positions.

## 2. Primitives

Cost classes are ARGUED from the prototype unless a time is given. Honesty words follow from what the
primitive does to the light.

| Name | In -> out | What it does to a picture | Needs | Cost | Honesty |
| --- | --- | --- | --- | --- | --- |
| `sieve(light, sizes)` | Field -> Fields | splits the light by the size of what is lit: dust, glints, the rest; the parts are never negative and add up to the light | the master | picture in seconds | none by itself |
| `level(light, size, mask)` | Field, Mask -> Field | how bright a *part* of the animal is, following its edges | the master | under a second | none by itself |
| `gain(field)` | Field -> Layer | one gain a place, the same for all three channels; the only way the look moves light | a gain stage in Develop | instant | tone |
| `shoulder(peak, knee, reach, white)` | Op | brings any amount of light under the peak, always rising, so a brighter mirror always stays brighter; the hottest cores fade to white | replaces today's shoulder on this path | instant | tone |
| `latitude(medium)` | Fit, Medium -> Field | the lightness each place may be given before its own noise shows | noise model, frames averaged, output size | instant | none (a measurement) |
| `settle(field, noise)` | Field -> Field | keeps structure that is larger than its noise, averages the rest | noise model | region under a second | mixed |
| `aim(mask, measure, range)` | statement | "the skin's median lightness is 12 to 13.5" | a mask, a medium | instant | none |
| `solve(aims, first, free)` | statements -> Fit | the smallest change of the handles that makes the statements true; those in `first` win a conflict; tells what each one costs the others | the seven above | about 1 s, on a sample | as its parts |
| `medium(peak, black, size, gamut)` | description | what the picture is shown on | a paper or display profile | instant | none |
| `chroma(amount)` | Op | colourfulness (the handle `depth` in the prototype), along lines of equal lightness, inside the medium's gamut | wide-gamut path | instant | tone |

Seven notes on the choice.

- **A statement has three parts, and all three are open.** The mask may be anything another topic
  makes: a part, a material, "what faces the lamp", "what plane 98 won". The measure may be any number
  read from a picture: a percentile of lightness, the spread, the share burnt out, the noise. An agent
  can add a measure in one line of code.
- **`sieve` and `level` are fields, not effects.** They serve as masks (dust is what the first sieve
  holds), as something to steer (lower the dust, lift the glints), or as the signal for another op.
- **The solver writes numbers down.** Its result is a `Fit`: ten handles, which stay where they are
  until somebody asks again. A person can then drag any of them.
- **`first` matters.** Without it the solver split the difference between two statements that could not
  both hold: asked for skin at 12 with glints at 58 or more, it gave 17.6 and 55.6 (MEASURED in an earlier
  run of the prototype, not in `numbers.txt`). A
  stated aim must win or be reported as missed. It must never be averaged away.
- **`price`** drops each statement in turn and says what the others gain. That is the honest answer to
  "why is it not brighter?". On the solved beetle, only two statements bind: without the one on the mirror
  cores the mirrors would rise by 4.5, and without the one on the glints the skin would sink by 1.4
  (MEASURED, step `price`). When the noise is what binds, the answer becomes an `Ask`: four times the light
  halves the noise.
- **`latitude` has a simple form.** Noise of relative size r, shown at lightness L*, is about
  (L* + 16) r / 3 in lightness units (DERIVED from the L* formula). So one unit of visible noise puts a
  ceiling of 3/r - 16 on the lightness of a place.
- **What else could be built from these?** A day-to-night slider on one specimen. A dust remover that
  touches only what is small and not in a mirror. A test sheet that says which specimens need another
  capture before a long session. A picture that brightens only where a second capture lowered the noise.

## 3. Compositions

The names in the programs are those of `kit.py`; `seen`, `key` and masks from other topics are inputs.

### 3.1 "Show me the whole beetle, but it must stay a black beetle"

```
animal = seen * max(key, inside(seen))            # sharp somewhere, and over the ground near its rim
p      = parts(master, animal)                    # sieve and level
solve(p, WEB, first = skin.q50, aims = {
    skin.q50: 12..13.5,  skin.q90: 15..36,        # dark, but there
    mirrors.q50: 35..70, blaze.q50: 80..92,       # mirrors are bright, their cores nearly white
    animal.burnt: 0.05..0.45 %, glints.q50: >= 45 })
```

Picture: `sternocera-solved.jpg`. What goes wrong: a higher aim turns the skin to dusty grey-blue,
because the dust and scratches rise with it (see the third picture of 4.2).

### 3.2 "Give me the same beetle in four moods, and let me choose"

Four aims, one program: skin at 12, 18 and 25, and "sculpture": skin at 12, `form` 1.15, `contrast` 1.45,
`dust` 0.35. Picture: `sternocera-four-aims.jpg`. The sheet *is* the tool: a person points at one, or says
"between the first and the last". What goes wrong: the sheet needs one size and one background for all
arms, or the eye judges the frame.

### 3.3 "On my HDR screen the mirrors should blaze as they do on the table"

```
solve(p, HDR(peak = 1000 nit), start = the SDR answer, first = skin.q50,
      aims = { skin: as before, blaze.q50: 130..150, animal.burnt: <= 0.1 % })
export(base = SDR answer, gain map = HDR answer / SDR answer)
```

The skin is the same in both, and only the mirrors differ. Picture: `sternocera-hdr-against-sdr.jpg`; file for
an HDR screen: `sternocera-hdr-pq.avif`. What goes wrong: the true ratio cannot be shown at any price.
The hottest cores stand 13.2 stops over the skin; SDR gives them 5.9, this HDR version 8.0 (MEASURED).

### 3.4 "All my beetles on one wall, as one family"

```
family = { skin.q50: 13..45, skin.q90: 38..68, animal.burnt: <= 0.6 %, glints.q50: >= 48,
           skin.noise: <= 1.2 }                   # floors and ceilings, not targets
for s in specimens: solve(parts(s), WEB, family)
glass = family with skin.q50: 7..12               # a transparent wing is not a dark shell
```

Pictures: `collection-today-one-look.jpg`, `green-scarab-today-one-look.jpg`. What goes wrong: the first
attempt stated one lightness for all. It made the weevil dull and the dragonfly's wings milky
(`failed-collection-one-lightness.jpg`). A family shares limits. It does not share a level.

### 3.5 "Print it on matte paper without losing it in the black"

```
black = lightness the paper's own black reflects  # L* 16 at 2.2 % reflectance, an assumed paper
solve(p, MATTE, first = skin.q50, aims = { skin.q50: black+10 .. black+12, skin.q90: 30..48, ... })
```

Picture: `sternocera-on-matte-paper.jpg`. Printed as it is, the screen version leaves the skin 6.5 units
over the paper's black. The solve for paper gives 10. What goes wrong: the paper here is a number, not a
measured profile, and Strehl has no print path today.

### 3.6 "Tell me which specimens deserve another night under the lamp" (new)

```
for s in specimens:
    r = solve(parts(s), PRINT(60 cm), family, price = True)
    if skin.noise binds: ask(frames = 4 ** stops_missing, where = latitude < aim)
```

The picture program, the noise model and the capture meet here. The answer is a list of specimens, places
and exposures, computed from the pictures the owner says he wants. I know of no stacking program that
can ask this question, because none of those I know keeps the noise and the wanted picture in one place
(ARGUED). It is not built: only its two halves, `latitude` and `price`, ran.

### 3.7 "Quiet the dust, leave the sparkle"

`dust = 0.35` outside the mirrors; everything else stays. It is the "sculpture" arm of 3.2. What goes
wrong: size does not tell dust from a fine puncture. A mask from the material topic would.

## 4. What the probes showed

Commands: `python prep.py`, then `python pictures.py <step>`. Output: `numbers.txt`. Display transform for
every arm: sRGB, 8 bit, no further scaling except where the caption gives one.

### 4.1 The dark beetle

`sternocera-today-byhand-solved.jpg`, step `beetle`. Left: today's develop with the usual recipe. Middle:
the best develop made by hand so far (exposure +3, highlights and whites -100). Right: the solve.

- **Captured:** every shape, scratch, hair and colour. **Computed:** one gain a place; colourfulness 1.25;
  the fade to white in the cores; the cut-out of the ground. Nothing is drawn or moved.
- The solver changed almost nothing but exposure: `form` 0.94, `roof` 0.84, `contrast` 1.00 (MEASURED).
  **So the gain comes from three simple things: where white is placed, a shoulder with enough room, and
  an outline that does not depend on brightness.** Local tone mapping is not what this beetle lacked.
- The left and middle arms come from a numpy port of Develop (`today.py`), not from the product's export.
- **A product build would look the same in tone** (ARGUED): the program is arithmetic on the master.
- **Faults at 100 %** (crops of 380 px in `crops/`): the mirror cores hold less structure than in the
  by-hand arm (`green-mirror`, `blue-mirror`); small glints carry thin coloured outlines; the leg has a
  faint soft rim of out-of-focus light.
- **The ground is not yet all exact black.** Further than 48 px from the hand outline, 0.18 % of the ground
  is above zero, with a median of 13 of 255: soft patches beside the antennae and the legs (MEASURED). The
  rest is exactly zero. A product build must bring this to zero.

### 4.2 The aim is the handle

`sternocera-four-aims.jpg`, step `aims`. The three lightness aims gave a skin median of 12.5, 17.5 and
24.5, and the sculpture arm 12.8 (MEASURED). To my eye, 12 keeps the depth of a dark metal animal and 25
does not. That is a judgement for the owner, and the sheet exists so that he can make it.

### 4.3 Is the sparkle noise? No, but the fine grain between the sparks is

Step `noise`. Two neighbouring planes of the stack are independent exposures of nearly the same focus. What
appears in both is on the animal (MEASURED):

| Place | Light, DN | Fine structure of one plane, DN | Noise model, DN | Specks seen again in the next plane | By chance |
| --- | --- | --- | --- | --- | --- |
| wing, right | 18 | 3.06 | 2.36 | 81 % | 7 % |
| wing, low | 59 | 13.70 | 4.01 | 79 % | 14 % |
| thorax | 40 | 3.54 | 3.36 | 30 % | 1 % |
| flank | 36 | 2.97 | 3.18 | no specks | |
| ground (control) | 4 | 1.36 | 1.49 | 3 % | 0.4 % |

So the sparks on the wing cases are real: dust, scratches and punctures. On the thorax fewer return, which
fits a change of focus between the planes but does not prove it (ARGUED). Between the sparks, one plane's
fine structure is the noise the model predicts, within about 10 % on thorax, flank and ground.

**Latitude**, step `latitude`, picture `sternocera-latitude-web-and-full.jpg`: with one unit of L* as the
limit and a single plane's noise, the median ceiling on the skin is L* 82 at Web size and L* 10 at 100 %.
At Web size the solved picture stays under its ceiling on 99 % of the skin; at 100 % it passes it on
71 % (MEASURED against the model). The stack averages planes in places, so the second figure is
pessimistic. A look must know the size it will be seen at.

**Settle**, step `settle`, `crops/sternocera-settle-300px.png`; columns: as captured, settled, an eighth of
the light with its own simulated noise, that settled. In the flattest tenth of each crop:

| Crop | As captured | Settled | An eighth of the light | That, settled |
| --- | --- | --- | --- | --- |
| flank | 1.70 | 1.21 | 6.30 | 1.23 |
| wing, right | 1.07 | 0.61 | 7.46 | 1.00 |
| thorax | 1.58 | 0.77 | 7.68 | 1.06 |

The effect on this capture is small, because the capture is good. The control shows that the op works
when there is noise to remove, and what it costs: the faint scratches go with the noise.

### 4.4 HDR

Step `hdr`. The picture's rows are: both arms as an SDR screen shows them; both 2.3 stops darker, which shows
what lies above paper white; the gain map. In stops over the skin's median (MEASURED):

| | Captured | SDR | HDR, 1000 nit |
| --- | --- | --- | --- |
| mirrors, median | 3.8 | 3.4 | 3.4 |
| mirrors, 90th percentile | 7.4 | 5.3 | 6.7 |
| mirror cores, median | 8.6 | 5.6 | 7.0 |
| mirror cores, 99th percentile | 13.2 | 5.9 | 8.0 |

HDR gives the mirrors their structure back: in the SDR arm the cores are one flat white, in the HDR arm
the pits and folds inside them show. 1.2 % of the frame is brighter than paper white. I have not seen the
file on an HDR screen (UNVERIFIED), and it is a plain PQ file, not the product's gain-map file.

### 4.5 One look on six specimens

`collection-today-one-look.jpg`, step `collection`. The gain is largest where today's picture is darkest:
the Sternocera and the green scarab, whose head, legs and tail come out of the black. **On the green-gold
scarab, the weevil and the Cyphogastra, today's develop is as good or better**: it has more contrast and
richer colour, from its local contrast and vibrance, which the prototype does not have. The dragonfly
needed its own statement, and lifting it also brings up things on the ground behind the wings.

For three of the six (Cyphogastra, green scarab, weevil) the solver changed nothing but exposure: 3.0, 1.4
and 2.0 stops of gain on the master (the handle `lift`). For the green-gold scarab it flattened the form to 0.60, which is the dull
look in the sheet: its statement about the brightest skin does not fit a shell with silver stripes.

### 4.6 How much colour lies outside the screen's

Step `gamut`, on the master, before any look (MEASURED in the master's own numbers):

| Specimen | Animal outside sRGB | Outside Display P3 | Its brightest tenth: outside sRGB | Outside P3 |
| --- | --- | --- | --- | --- |
| green scarab | 14.7 % | 6.3 % | 65.3 % | 30.9 % |
| Sternocera | 4.0 % | 0.3 % | 22.7 % | 1.6 % |
| dragonfly | 1.4 % | 0.6 % | 12.2 % | 5.0 % |
| weevil | 5.0 % | 0.9 % | 5.9 % | 0.7 % |
| green-gold scarab | 1.6 % | 0.3 % | 3.6 % | 0.6 % |
| Cyphogastra | 1.5 % | 0.3 % | 1.4 % | 0.2 % |

On the green scarab the glints are where the colour does not fit. How true those colours are depends on
the camera matrix, which is least sure for narrow colours like these (ARGUED). The prototype itself
clips to sRGB, so all its pictures lose this colour, the HDR file included.

### 4.7 Would the language topic's selection serve? Yes, better than a hand outline

That lane finds the animal as "where some plane was sharp, not from brightness". Rebuilt here from the
depth file any device render can write (`STREHL_DEPTH_MAP=on`), against the hand outline (MEASURED):

| Selection | Misses of the hand outline | Adds to it |
| --- | --- | --- |
| ground key alone, from brightness | 2.97 % | 0.96 % |
| some plane was sharp | 0.64 % | 1.45 % |
| both, joined as in 3.1 | 1.09 % | 0.66 % |

By itself it kept soft patches beside the antennae, at about 10 of 255. The two together, sharpness
inside and brightness near the rim, are the outline used for every solved picture of the Sternocera here.

What the solve needs that a selection cannot give:

- **how bright** a place is among its neighbours (`level`), which is what separates mirror from skin;
- **how sure** the light is there (the noise model and the size on the page);
- **what it is shown on** (peak, black, gamut);
- **a rim that is right to the pixel.** The depth file has one cell for 16 master pixels.

### 4.8 What failed

- **The first tone curve kept the mirrors' colour and lost their metal.** With only a soft hyperbola, the
  mirrors became flat green and cyan plastic, though the numbers asked for were met or nearly met
  (`failed-first-curve-flat-mirrors.jpg`). The cure was a curve
  that is straight up to a knee, and a fade to white.
- **Holding burnt light too low** put the mirror's core darker than its own rim. The number improved and the
  blaze died. That is why "the cores' median is 80 to 92" is a statement of its own.
- **One lightness for all specimens**: 3.4.

These three have one lesson: a statement protects only what it names. An agent must look at the picture
after every solve.

## 5. What Strehl has today

Read in the code at `8ef00bada` (VERIFIED by reading, not by running):

- **Placement:** `DisplayBaseline::place` in `strehl-edit` puts black, white, contrast and exposure on the
  picture. Its white comes from the highlights.
- **Global tone:** `Adjustments::apply`: exposure, highlights, shadows, whites, blacks, vibrance.
- **Local tone:** `relief.rs`, a local Laplacian on the light, with a matte that leaves out what is
  darker than 0.001, so most of a black animal; `adaptive.rs`, local curves limited to one stop.
- **The end of the range:** `highlight_shoulder`, `GamutKnee::apply`, `gamut_map`.
- **HDR:** `avif-gainmap.rs` writes an SDR base and a gain map with an exact black ground. The export
  makes both from one develop. It has no way to state the SDR and the HDR picture separately.
- **Noise:** `strehl-core/src/noise.rs` holds the model that is right within about 10 % above. Nothing in Develop
  reads it.
- **Ground:** `ground-key.rs`, from brightness alone.
- **Print:** `icc.rs` writes display profiles. There is no paper profile and no proof.

## 6. What the engine would have to expose

In order of worth:

1. **A gain stage and an open shoulder in Develop.** After the ground key and before global tone: a gain
   field at a quarter of the size, read with the pixel's own light, and a shoulder with knee, reach and
   white. All of it is per-pixel work, so it fits where the device develops today.
2. **White placed by a named mask**, not by the brightest thing in the frame.
3. **The noise in the master**: gain, read noise, exposure and frames averaged, written beside
   `--linear-master`, so that Develop can compute latitude.
4. **The depth file by default**, for the outline. It costs a switch today.
5. **Two answers in one export**: an SDR and an HDR develop of the same parts, joined by the gain map writer.
6. **A paper**: a table-based ICC profile, its black and its white.
7. **`read(picture, mask, measure)` as a call**, so that a solver, a person and an agent use the same numbers.

## 7. Known and new

- **Stated adjustments spread along edges:** known. Lischinski and others, "Interactive local adjustment of
  tonal values", SIGGRAPH 2006. There the user sets the adjustment in marked regions, and here the result.
- **Solving for each region's lightness:** known. Yuan and Sun, "Automatic exposure correction of consumer
  photographs", ECCV 2012, choose a zone for every region by optimisation, then fit a curve.
- **Constraints on the lightness of regions:** known. Chao and others, "ColorfulCurves", SIGGRAPH 2023,
  solve curves from the user's constraints on palette and lightness.
- **Tone mapping that knows the noise:** known. Eilertsen, Mantiuk and Unger, "Real-time noise-aware tone
  mapping", SIGGRAPH Asia 2015, with a noise model of the input and a limit of visibility.
- **Tone mapping that knows the display:** known. Mantiuk, Daly and Kerofsky, "Display adaptive tone
  mapping", 2008, with black level and room light.
- **Splitting light by size:** known. Sieves, area openings (Vincent) and opening by reconstruction.
- **Local Laplacian filters:** known (Paris, Hasinoff, Kautz, 2011) and in Strehl as Relief.
- **One look over many pictures:** known. HaCohen and others, "Optimizing color consistency in photo
  collections", SIGGRAPH 2013, for pictures with shared content.
- **Tuning sliders towards a goal picture:** known, for example arXiv 2503.07300 (2025).

I read abstracts and search summaries, not the full papers, except for the project page of the first.

What may be new is the joining, and I claim no more than that: the statements are open to any mask and
measure, the noise is the stack's own and not a guess, one text serves screen, HDR and paper, and an aim
that fails turns into a request for a capture.

## 8. The hardest unknown

**Which statements make a picture beautiful?** The solver meets what it is told, and section 4.8 shows three
times how that goes wrong. The numbers in 3.1 were found by looking at one beetle, over about ten rounds.
They carried over to five others only after floors replaced targets. Whether a set of statements can be
learnt from the owner's own choices, on seventy specimens, is open. The cheapest test is the sheet of 3.2:
show four, record which one he takes, and see whether the next specimen can start there.

A second unknown: the coloured outlines around small glints at 100 %. They are in the master, and a strong
lift shows them. If they come from the resampling, no tone tool can mend them.

## 9. First step, visible within days

**Place white by the animal, and give the curve room.** On this evidence that is most of the gain for dark
specimens, and it needs no solver:

1. Add to Develop, switched off by default, a "whole animal" placement: an exposure measured on the median
   of the selected animal, and the shoulder of `kit.py` with fixed knee, reach and white.
2. Use the depth file and the ground key together as the selection.
3. Render the Sternocera and the green scarab at the owner's Web and HDR sizes, against today's develop.
4. Put the four aims before the owner as one sheet and let him pick.

The solver, the media and the noise ceiling follow once he has said which picture he wants.
