# The glint layer spares what one shot vouches for (lane qf-glintlines)

`STREHL_GLINT_LAYER_SPARE=vouched`, off by default. Written 2026-12-25. The plan and its amendment stand
below, as they were written. All crops are previews of a place: kept windows, finished by
`strehl window --finish`. No whole render was made. "Pit cure" is two switches,
`STREHL_PYRAMID_PITS=two-reads` and `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`. "Ring 8" is
`STREHL_GLINT_LAYER_RING=layer` with `STREHL_GLINT_LAYER_RADIUS=8`.

## Round 2 (2026-12-25)

The reviewer found faults that the guard of round 1 gave back
(`../reviews/qf-glintlines.md`). Round 2 mends its points 2 to 5. Everything under "Round 1" below
speaks of the first guard. The switch and its default are the same.

### What changed in the picture

Today's layer, with the guard as it is now against the guard of round 1:

- **Dragonfly:** the hair, the ridge and the small glint stay. The false blob at 2398,4743 is gone.
- **Scarab:** the ten named glints and the small glint beside the bristle stay.
- **Beetle:** the line 5294,3247 keeps 0.85 of its fine structure. Round 1 kept 0.92, no guard 0.52.
- At 36 places nobody had used, the guard returned no fault. At four of them it took a fault of the
  layer's away: a glint drawn hollow, or with an outline.

All crops are previews of a place. No whole render was made.

### Guard, as it is now

During the fold each site keeps six numbers. Of the shot that shows the most of a thin lit thing right
there: how much, and its green. Of the shot that shows the most within two sites: how much, and its
red, green and blue at this site.

At the write a site on a line is spared as far as all of these hold:

- the merge holds the first shot's green within 16 % (none at 32 %), and is nearer to it than the
  layer is, by 20 % of that light or more;
- in no colour has the merge more than one and a half times the light of the second shot (none at
  twice);
- the layer has no top within two sites that is brighter than the line and that the merge lacks. Such
  a top is a glint, and the layer's work;
- the thing stands alone. Of what is too thin for a square of 9 by 9 sites, nearly all is too thin for
  one of 5 by 5 as well (all spared from 0.9, none up to 0.8, both meant over 3 by 3 sites, in the
  merge). A glint out of focus lies on a wide glow and fails this.

Two sites round a line are spared too, but only where the merge has no light that the second shot does
not show there (12 %, none at 24 %), or is nearer to that shot than the layer is. After the edges are
softened, whatever has over twice that shot's light goes again (none at three times).

If the guard was asked for and has nothing to go on, the log says "NOTHING IS SPARED" and why.

### The lines

MEASURED (`fin.py`, `judge3.py`, `s2draw.py`, `sheet2.py`), today's layer unless it says otherwise.

| Line | Asked | Found | |
| --- | --- | --- | --- |
| S2, dragonfly | at most 1 of 12 worse | 1 | met |
| S2, scarab | at most 1 of 12 worse | 1 | met |
| S2, beetle | at most 1 of 12 worse | 2, both slight | not met |
| H, hair 1820,5552 | 0.9 | 0.99 | met |
| H, ridge 3155,4707 | 0.9 | 1.00 | met |
| H, beetle 5294,3247 | 0.9 | 0.85 | not met |
| G, ten glints of the scarab | within 1 % | at most 0.2 % | met |
| R, false red | does not come through | 1.00 of green, 3.0 before | met |
| D, beetle 4925,3714 | cured, or why not | not cured, see below | met by the record |
| B, blob 2398,4743 | gone or smaller | gone (0.00 of round 1's) | met |
| O, off | main's bytes | the same but for the build's name | met |
| T | places named | see Limits | met |

O (`off.py`, `offpix.py`), on the made stack, card and processor, today's layer and ring 8: the master,
the depth map and the photograph's pixels are main's. In the photograph's file only the `Software` tag
differs. With `vouched` the comparison fails, as it should.

S2 is my own check. The line itself is the reviewer's to judge. "Worse" is any place where I liked the
picture with the guard less, however slightly. The rule was written before I looked (`s2-rule.txt`).

**The first draw failed.** The guard then had no stand-alone test. It was worse at 7 of 12 places on the
dragonfly, four of them plain faults, and at 2 on the scarab and none on the beetle. Those 36 places
were then used to find the cause. The figures above are from a second draw of 36 others. On that draw
the guard is better at 12 places, worse at 4 and alike at 20.

**Why H fell short.** The stand-alone test took the beetle from 0.92 to 0.85. The line there lies on
some glow of its own: its share is 0.74 to 0.83 over half its length. Gentler settings keep more of it,
but by the replay each brings a part of the first draw's faults back, up to 71 % of one (`r21.py`). I
kept the strict one.

Ring 8 with the guard, not a goal: hair 0.97, ridge 1.00, beetle 5294,3247 0.77. One of the ten glints
loses 6.6 % of its light, the others at most 0.2 %.

With the join rule (`STREHL_PYRAMID_ONE_EXPOSURE=on`) the scripts run. One look only, on the scarab: the
small glint 4869,4976 goes from 0.28 to 0.96, but three of the ten glints lose 1.1 to 1.7 % of their
light. The guard changes 2.3 % of the pixels by over 0.01 there, against 0.3 % without the rule. Nothing
of this was judged by eye.

### The mends, and the probes that failed first

All run on the made stack of the tests, in both forms of the layer. Each failed on the guard before it,
the doubled line in one form only (ring 8).

| Mend | Probe | Before | Now |
| --- | --- | --- | --- |
| 2, red and blue too | red on the line is 3 times any shot's | 3.0 comes back | 1.0, by the layer |
| 3, the grown sites | a crumb of 2500 beside the line | 2500 comes back | 409, as without the guard |
| 4, a doubled line | the layer's shot shows two lines | line 0.79 | 1.00 |
| 5, say it | what the shots showed is lost | silence | "NOTHING IS SPARED", and why |
| from the first draw | a wide glow that one shot shows | 2600 comes back | 233, as without the guard |

The doubled lines are 2400 bright in the "before" figure and 2700 now, against 3000 for the line. At
2900 the probe failed on the new guard too: see Limits.

### Why the beetle's line 4925,3714 is not cured

MEASURED (`dline.py`, `dline2.py`). In the finished picture today's layer draws this blue line double.
In the planes, where the guard works, there is no double line:

- Along the line the layer is 7 to 11 % from the merge in each colour, and it holds one line, as the
  merge does. Green lies 0.12 px from red in the layer, 0.04 px in the merge; blue 0.49 and 0.37 px.
- The layer is its shot (86): 0.14 to 0.18 from that shot's light. The merge is 0.20 to 0.24 from it.
  So the shot vouches for the layer rather than for the merge.
- The splitting comes later, from the restoration, which sharpens so small a shift of the colours.

It can be spared only at the price of line G. If a merge that holds the shot's light is enough, though
the layer holds it too, the line is spared to 0.92. But then one of the scarab's ten named glints falls
to 0.92 of its light, and 10 to 16 % of all glint tops lose over 1 %, against 2 to 6 % (replay,
`r18.py`). So it is left out.

### What the planes hold at the blob, dragonfly 2398,4743

MEASURED (`hair.py`). A glint near by moves over these sites as the focus moves: shots 43 to 55 show it
there one after another, out of focus, each a few sites on. The merge has kept a piece of that track,
9,490 where shot 46 has 11,496. Shot 63, the layer's, has the glint sharp and 5 sites away, and shows
2,650 here. By the light of shot 46 alone the merge is right. The strongest shot within two sites (55)
shows 2,703. The merge has 3.5 times that, so it is refused.

### Tried and left out

- Tolerance alone. The merge is 0.21 from its shot at the hair and 0.21 at the blob.
- To ask for several sites in a row. It parts the two no better (`r6.py`).
- To let the merge be darker beside a line without a look at the layer's tops. A glint's top beside a
  vouched line then fell to 0.46 of its light (`r12.py`). That is why the third point above is there.
- "The witness must be in focus". By the review it would keep a fault and lose half the hair. The
  stand-alone test looks at what the merge holds instead.

### Price

- Six f32 a site in place of two: 361 MB on this camera, 241 MB more than round 1.
- Card: eight passes a frame in place of five. Four are the opening, one is the strength, two spread
  it, one keeps the shots. Processor: the same on the preparation threads.
- At the write: three openings, five small filters, and the colours of the merge and the layer.
- Off, none of it runs. No timing was taken.

### Limits

- A double line in the layer that is BRIGHTER than the line itself passes for a glint, and hides it.
- Constants were picked in the replay at these places, which can judge nothing any more: dragonfly
  1820,5552, 3155,4707, 3274,3108, 2398,4743, 2778,3551; beetle 5294,3247, 4925,3714, 3957,3594,
  4504,4830; scarab 4869,4976, 4343,5208 and the ten glints of line G.
- The 36 places of the first blind draw are spent too (`blind2-key-today.json`).
- At scarab 4518,4580 a bead stays that is a little better without the guard (first draw).
- Tops nobody named: 1.5 % of them on the dragonfly, 1.4 % on the beetle and 3.6 % on the scarab lose
  over 1 % (replay). In round 1 it was 0.7, 0.4 and 0.8 %.
- Three windows of three stacks. No whole stack, no time.

## Round 1

From here on the record is as it was written for the first guard. Its line S and its review are why
there is a round 2.

### What changed in the picture

- **Dragonfly, today's layer with the guard:** the lit hair, the ridge and the lost small glint are
  back, as the layer-off picture has them. The grey patch on the ridge is gone. So is the blue box in
  the glint near 2836,2718.
- **Scarab:** the small glint beside the bristle is back. The two cured glints stay cured.
- **Dragonfly, ring 8 with the guard:** hair, ridge and small glint are back. The dark fold is still
  smeared, a faint pale haze stays beside the small glint, and a faint patch with a straight edge
  stays beside the ridge.
- **Price:** at a few places a bit of the merge's own glow comes back (line S).

Look at `pictures/dragonfly-for-a-phone.png` and `pictures/scarab-for-a-phone.png` together.

### Cause

The layer's weights choose the shot of the brightest thing within about a cell and a half, for
everything there. What is sharp in another shot is lost: a line, a fold, a small glint. A lit line is
also taken for a glint itself, so the layer draws right over it. MEASURED; the figures are in the plan.

### Guard

Each site keeps the shot that shows the most of a thin lit thing there, and that shot's light. Where the
merge holds that light and the layer does not show the thing, no glint grows, nothing is drawn, and the
merge stays. Code: `merge_cmd/glint-spare.rs`, and `gl_open` and `gl_line` in `strehl-gpu`.

### The lines

Shares are of the layer-off picture unless it says otherwise.

**H, passed** (MEASURED, `fin.py`, `judge.py`, `judge2.py`). At least 0.80 is asked.

| Place | today | with guard | ring 8 | with guard |
| --- | --- | --- | --- | --- |
| dragonfly 1820,5552, hair | 0.40 | 1.00 | 0.37 | 1.00 |
| dragonfly 3155,4707, ridge | 0.05 | 1.00 | 0.01 | 1.00 |
| beetle 5294,3247 | 0.51 | 0.92 | 0.50 | 0.88 |

By the reviewer's measure, the share of the sharp shot's fine structure (hair: shot 54, ridge: shot
108):

| Place | layer off | today | with guard | ring 8 | with guard |
| --- | --- | --- | --- | --- | --- |
| hair | 0.77 | 0.36 | 0.77 | 0.27 | 0.76 |
| ridge | 0.93 | 0.09 | 0.93 | 0.01 | 0.93 |

The green-gold scarab's place (5184,585) is in no kept window: owed, not passed.

**H2, partly met** (MEASURED, `judge2.py`; the measures were written before a finished arm was seen).

| Place | today | with guard | ring 8 | with guard | |
| --- | --- | --- | --- | --- | --- |
| scarab 4869,4976, glint's light | 0.28 | 1.00 | 0.33 | 1.00 | met |
| dragonfly 3274,3108, glint's light | 0.53 | 1.00 | 0.67 | 1.01 | met |
| dragonfly 2794,3190, fold, within 6 px | 1.00 | 1.00 | 0.35 | 0.50 | **not met under ring 8** |
| the same within 25 px | 0.67 | 0.79 | 0.66 | 0.74 | |
| dragonfly 2836,2718, pixels over 4 noises | 65 | 2 | 1499 | 675 | **not met** |

- The fold is dark. The guard asks for a thin LIT thing, so it does not see it. A dark twin was tried
  in the replay and gave too little for its area (`v4.py`).
- The haze lies on smooth ground, where there is no thin thing to vouch for. Under today's layer two
  single pixels are left, at 10 and 12 noises, on the rim of the glint's core. That is a miss by the
  letter. Under ring 8 the haze is weaker, not gone. Eight limits on the light that the ring may add
  were replayed (`v4.py`, `v5.py`). None took all the haze, and each cost some scarab glint 4 % of its
  light or more.

**G, passed** (MEASURED, `judge.py`). Light of the ten glints of the scarab over one sharp shot's.
"Pit cure + ring 8 + guard" is within 0.7 % of the same without guard at every place. "Today + guard"
is within 0.1 % of today. The broken glint 4137,4517: 0.16 today, 1.00 cured, 1.00 cured with guard.
The ringed one 3960,4561: 0.76, 1.02, 1.01.

**S, passed under today's layer, not met under ring 8 on the beetle** (MEASURED for the places, ARGUED
for the classes, which are my own eye: a reviewer must judge the blind sheets). At most one fault in
twelve.

| Window and arm | places | pixels | kept | fault returned | neither |
| --- | --- | --- | --- | --- | --- |
| dragonfly, today | 599 | 0.26 % | 6 | 1 (no. 12) | 5 |
| scarab, today | 270 | 0.32 % | 0 | 1 (no. 3, faint) | 11 |
| beetle, today | 545 | 0.31 % | 1 | 1 (no. 6) | 10, no. 1 in doubt |
| dragonfly, ring 8 | 1021 | 0.82 % | 6 | 1 (no. 7) | 5 |
| scarab, ring 8 | 481 | 0.79 % | 1 | 1 (no. 3, faint) | 10 |
| beetle, ring 8 | 818 | 0.83 % | 0 | **2 (nos. 1, 4)** | 10, no. 2 in doubt |
| scarab, pit cure + ring 8 | 776 | 1.11 % | 0 | 0 | 12 |

Most of the largest changes lie inside broad bright areas. There the guard is mostly neutral.

**Why the faults return, and a cure that is not built** (MEASURED in the replay, `sep.py`, `v6.py`).
At the H places and both lost glints the vouching shot is as sharp as the sharpest there (0.99 or
more). At five of six faults and doubts it is itself out of focus: its sharpness is 0.1 to 0.8 of the
best shot's, and its glow passes for a thin lit thing. At the sixth, dragonfly no. 7 under ring 8, it
is 0.92. If a witness counts only from 0.8 to 0.95 of the best sharpness, three faults lose most or
all of their guard (dragonfly no. 12: 0.46 to 0.00; scarab no. 3: 0.24 to 0.07; beetle 4504,4830: 0.89
to 0.21; beetle 5021,3558 only 0.82 to 0.68; the sixth 0.78 to 0.69). H, G and both lost glints stay.
It needs two more numbers a site and more passes. I found it on the sheets of line S, so those sheets
could no longer judge it.

**O, passed** (VERIFIED, `off.py`, `offpix.py`, and the test
`spared_lines_are_the_same_from_the_card_and_the_processor`). Made stack, base build of 0ea48fe01
against mine with the switch unset and `off`: master and depth files are the same bytes, the
photograph has the same pixels, card and processor, under today's layer and ring 8. The photograph
FILE differs in one tag, the build's name. Switched on, card and processor give the same files past
the window's edge.

**T, passed** (VERIFIED, `glint_spare::tests`). Made stack, share left without the guard and with it:
line 0.12 and 1.00, small glint 0.03 and 1.00, false ring 0.002 and 0.002. The test asserts both the
failure without the guard and the pass with it.

**Tests** (VERIFIED). `strehl-cli` library: 838 passed, the 13 known failures and no other.
`pits-whole`: 14 of 14, card tests included; one shows that a window finished with the switch is the
whole made render with it, to the bit. Clippy with `-D warnings` stops on older findings; none names a
line of this lane. `check-defaults.py` fails as it does on main. The shelf is sound.
`strehl-gpu`: 11 passed. Of its tests that need the card, those of the fold, the window and the self
test were run: 10 passed, 0 failed. Its other card tests were not run.

### Limits

- The guard's constants were picked in the replay on the H and G windows. H and G are not independent.
- If the glint's haze over the line in the line's own shot is more than about a quarter of the line, the
  merge no longer holds that shot's light, and the guard does not see the line (made stack, `made.py`).
- Only things up to about 4 sites (8 px) wide and lit are seen: no dark folds, no smooth ground.
- The scarab's places at x under 4084 or over 4860 lie nearer than 500 px to a cut edge. In the pit cure
  arms their smooth ground says nothing (4869,4976 is one; the glint itself was judged).
- S was judged by its author.

### Owed

- Rule 51 timings, and a whole render. No timing was taken.
- The extra work, only when switched on. Card: five passes a frame (four for the opening, one that
  keeps the best shot). Processor: the opening of every frame on the preparation threads. Both: two
  f32 a site, about 122 MB on this camera, and four small filters once at the write.
- The green-gold scarab's place. A blind reading of line S: the blind sheets and keys are in
  `G:\strehl-work\qf-glintlines\work\s-*-blind.png` and `s-*-key.json`.

### Plan, written before any code (2026-12-25)

**Cause** (MEASURED on the kept windows, the layer replayed in luma, `cause.py`, `fig.py`,
`through.py`).

- The core test admits the line itself. The ridge (3155,4707) and the hair (1820,5552) are over eight
  times the dark body beside them, so each is a full core (1.00) within two sites of the point.
- The layer then takes a shot by 8 px cells. A cell's weight sums 3 x 3 cells and is raised to the
  fourth power, and is read bilinearly. A bright glint in the next cell wins by many powers of ten.
  At the ridge the own cell asks for shot 108, where the ridge is sharp and holds 2092. The weight at
  the pixel is greatest at shot 77, the glint's: there the ridge holds 410, and the layer paints 425.
- At the hair the layer's shot is 45 and the hair's own is 53. At the beetle's place (5294,3247) the
  layer has the right shot, but its mean over many shots is softer than the merge.
- Footprint: today only the core (grown one site) is painted whole, so a disc. With the ring the whole
  mask is painted, and the layer changes shot along cell-centre lines, so the patch has straight sides.
- The merge under it holds the line: 1966 at the ridge, 2072 at the hair.
- So the root's guess holds, with one addition: the line is itself taken for a glint.

**Guard: a shot vouches for the line.** During the fold each site keeps two numbers: the most any one
shot shows of a thin lit thing (the luma less its 5 x 5 opening, less five noises of the injected
model, counted only when at least half the shot's light there), and that shot's light. At the write a
site is a line when (1) merge and shot both show it, by at least 0 to 20 % more than the layer shows
within two sites, and (2) the merge holds that shot's light within 12 % (none at 24 %). The site is
grown by two and softened by one, and the layer's mask is lowered by it. The merge is kept there.
No sharpness figure picks a pixel: the number is a witness, and the weights are ramps.

**Rejected: "keep the merge where it shows more fine structure than the layer"**, without a shot to
vouch. It passes H and G in the replay, but covers four times the area, and on the scarab two of the
twelve largest changes are crumbs of the merge. The shot's strength without its light: the same two.

**Made stack that must fail first (T).** A bright glint in one shot, a thin lit line eight shots away
crossing the glint's cell neighbourhood, a dark body, and a second glint whose merge holds a false
ring. Without the guard the line is lost; with it 0.80 stays, and the false ring stays painted over.

**Not independent:** the constants were picked in the replay on the windows that H and G use.

**Will not be done:** no whole render, no timings, no new weights for the layer itself, no change to
the core test, no default. The green-gold scarab's place is in no kept window: owed.

### Amendment to the plan (2026-12-25, before any finished window was seen)

A review found four more harms and added line H2. The cause covers them: what is sharp in another shot
than the brightest thing near by is lost, be it a line, a fold or a small glint (replay, `v3.py`,
`v4.py`, `own.py`; MEASURED). The guard changes in one point, and its switch is named for the wider aim,
`STREHL_GLINT_LAYER_SPARE=vouched`:

- **No glint grows from a spared site.** A core that a shot vouches for is refused before the mask
  grows from it. So the box round the small glint (dragonfly 2836,2718) goes, under today's layer.
- Both lost glints are thin lit things, and the guard as planned keeps them.
- **Tried and left out: a dark twin** (the closing in place of the opening) for the fold. It lifts the
  fold's share from 0.71 to 0.77 at best, doubles the area, and moves the scarab's light by up to 1.8
  %.
- **Tried and left out: a ring that adds no light below a glint's level.** It takes the haze away, and
  breaks line G (0.947 to 0.988 of the light at the ten places).
- **Tried and left out: each site's own sharpest shot, relative to its light**, for smooth things too.
  It finds the ridge and the glints, not the fold and not the haze.

So the fold and the haze under the wider ring are expected to stay unmet.
