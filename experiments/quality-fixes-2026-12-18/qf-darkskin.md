# Lane qf-darkskin: dark skin lost to the ground key

> **Status, 2026-12-23: the piece rule BROKE on unseen subjects in stage 2a (section 8). Work stopped there.
> Nothing is built, no product code changed, nothing reviewed.** The key does take skin. It shows on the
> Cyphogastra and on the dragonfly's wing, and it cannot be seen on the Sternocera. An outline from focus is
> worse than today's key. The rule on the shape of the black pieces helps those two subjects, but thickness
> does not tell skin from ground in general.

Branch `impl/qf-darkskin`, based on main bdac2c724. Scripts and crops are under [qf-darkskin/](qf-darkskin/).
Scratch is `C:\strehl-scratch\impl\qf-darkskin\`. "Looks" means my eye on native crops.

## 1. Inputs

Eight masters that already existed; no stack was rendered. VERIFIED, first 16 digits of the sha256:

| Short name | Picture | Master | Used for |
| --- | --- | --- | --- |
| stern | Sternocera, pass A | c4ca359d1c438c9f | finding the rule |
| jav | Cyphogastra, pass 1 | d8cc0d6c4dcadf16 | finding the rule |
| gs | green scarab | af2f8af5f5405132 | finding the rule |
| gw | weevil | 20206763fa66fb21 | finding the rule |
| dfly | dragonfly wings | 754588422a1482eb | finding the rule |
| ggs | green-gold scarab | 3e15e96f0d2c5e6d | looked at later |
| sternB | Sternocera, pass B | 166ad79d59dcb3c4 | looked at later |
| u3hs | Cyphogastra, three passes, hot sites corrected | 2bdc6d11a6f9cd11 | looked at later |

- **The key is a port in numpy** (`common.py`). MEASURED against candidate 25's program (af3018f914275439,
  `develop --seed-ground-key`): Sternocera pedestal 0.000292 and threshold 0.000252 in both, share 26.9 %
  against 27.0 %. Cyphogastra 0.000142, 0.000392 and 11.6 % in both.
- **The develop is a port too** (`look.py`). MEASURED on one 384 px crop of each beetle, with and
  without the key, at the recipe and at +3 stops: the mean difference from the program is 0.09 to 0.39
  of a code of 255, the 99 % difference 0.5 to 3.0 codes. The share of exact black agrees to 0.003.
  Single pixels differ by up to 168 codes, so the port is not used for single pixels. Where the glint
  layer acts it is not exact.

**What counts as skin.** I drew the outline of the two jewel beetles by hand (`hand.py`), from pictures
lifted far up. sternB and u3hs have the same framing and use the same outlines. The other subjects use an
outline from the depth map's contrast (`outline.py`), in which no brightness enters. Against the hand
outlines that one lies outside by 3.0 % (Sternocera) and 4.3 % (Cyphogastra) of the animal's area and
misses 0.2 % and 2.5 % (MEASURED). It closes over forks between legs, so on the scarabs and the weevil it
counts true ground as animal. All shares below are taken 48 px inside the outline. Four gaps of the weevil and
one of the dragonfly are left out by hand.

## 2. The loss today (MEASURED, `measure.py`, `arms-final-rule.txt`)

"Dimmed" is skin in the key's ramp, partly darkened. "Would show" is lost skin that would stand at 5 codes
of 255 or more without the key.

| Picture | Skin at exact black | Dimmed | Would show, owner's develop | Would show, +3 |
| --- | --- | --- | --- | --- |
| Sternocera A | 2.06 % | 2.0 % | 0.00 % | 0.002 % |
| Sternocera B | 2.49 % | 2.4 % | 0.00 % | 0.004 % |
| Cyphogastra, pass 1 | 0.76 % | 4.4 % | 0.51 % | 0.76 % |
| Cyphogastra, three passes | 2.01 % | 6.7 % | 1.57 % | 2.01 % |
| dragonfly | 1.97 % | 8.3 % | 1.90 % | 1.97 % |
| green scarab | about 0.03 % | | | |
| weevil | under 0.04 % | | | |

- The scarab and the weevil read 2.4 % and 1.6 % in the raw table. The overlay shows that nearly all of it
  is true ground in forks between legs. The figures above count only black pieces that do not join the
  open ground. In the weevil's the largest is a true gap.
- **Sternocera.** The loss is a net between the pits of the thorax under the head. Without the key it
  has a median of 0.08 code at the owner's develop and 0.75 code at +3; 1 % of it passes 2.7 codes at
  +3. No key can bring that skin out: the master holds almost nothing there. At crop 7340,2900 its
  median light is 0.00019, under the ground's own 0.00029.
- **Cyphogastra.** The loss is bare skin on the dark underside. It has a median of 5.4 codes at the owner's
  develop and 34 at +3. At +3 today's key shows as black patches with a bright round disc about every speck
  (picture 1). Without the key the same skin is an even dark blue with fine specks.
- **Dragonfly.** The key blackens the membrane inside wing cells and leaves discs about dust. This shows
  at the owner's own develop (picture 2).

## 3. The dots, and why no threshold works (MEASURED, `dots.py`)

Light is in units of the seeded threshold. A dot is a local maximum over the ground's own 99 % level.

| Picture | Dots per Mpx | Their peaks, 50 / 90 / 99 % | Over the threshold, per Mpx | Darkest skin, 0.5 / 1 / 2 % |
| --- | --- | --- | --- | --- |
| Sternocera A | 41 | 0.62 / 0.70 / 1.19 | 0.7 | 0.01 / 0.19 / 0.95 |
| Cyphogastra | 46 | 0.71 / 0.84 / 2.57 | 3.5 | 0.89 / 1.08 / 1.35 |
| green scarab | 16 | 1.06 / 8.35 / 52.9 | 15.8 | 0.00 / 0.11 / 0.70 |
| weevil | 162 | 0.36 / 0.49 / 0.71 | 0.5 | 0.07 / 0.15 / 0.41 |
| dragonfly | 4 | 1.87 / 1.93 / 2.05 | 3.9 | 0.51 / 0.77 / 0.96 |

The scarab's and the weevil's skin figures include forks of true ground.

**No threshold keeps skin and hides dots on every subject.** On the Sternocera 0.83 % of the skin still lies
under a tenth of the threshold. On the Cyphogastra half the threshold would nearly do for the skin (0.05 %
lost), but the ground at exact black falls from 99.8 % to 93.6 %, and 4.9 % of it reaches 5 codes at +3.
The green scarab's ground falls to 71 % black at half. The cause there is uneven ground more than dots.

## 4. The cures, by replay (MEASURED, `arms.py`, `arms-all.txt`)

Skin at exact black, and ground at exact black, in per cent:

| Cure | Sternocera A | Cyphogastra | dragonfly | What it does wrong |
| --- | --- | --- | --- | --- |
| today | 2.06 / 99.98 | 0.76 / 99.84 | 1.97 / 87.4 | |
| (a) black outside the focus outline, nothing keyed inside | 0.003 / 100 | **1.70** / 100 | (1) | cuts claws and skin, wide collar |
| (a) with the outline 64 px wider | 0.000 / 99.6 | 0.63 / 99.4 | (1) | wider collar still |
| (b) ground averaged, key seeded anew | 1.50 / 95.9 | 0.09 / 95.1 | 1.96 / 87.4 | ground less black, skin still lost |
| (c) both | 0.003 / 95.9 | 0.04 / 95.1 | (1) | both faults |
| (e) today's key, off inside the outline drawn in by 48 px | 0.04 / 99.98 | 0.001 / 99.84 | 0.15 / 87.4 | collars along legs and in every fork |
| (d) today's key only where it joins measured ground | 0.62 / 99.73 | 0.007 / **92.7** | 0.32 / 87.4 | true gaps between legs turn grey |
| **(f) the piece rule** | **0.62 / 99.98** | **0.008 / 99.84** | **0.32 / 87.4** | small true gaps turn dark grey |

(1) These arms use the same outline that counts as skin there, so their figure would be zero by construction.

**(a) An outline from focus is refused.**
- It cuts the green scarab's front claw clean off (picture 3) and takes more of the Cyphogastra's skin than
  today's key does (picture 1). Out-of-focus parts and bare skin have no evidence of focus.
- In the Cyphogastra's eight largest pieces of lost skin 0 to 4 % of the depth map's cells hold a clear
  peak. In its open ground 8 % do. The other evidence, `strehl subject`'s in units of the noise model,
  says the same: at the cut that leaves 1 % of the ground it sees 2 % of that skin and 27 % of the
  Sternocera's (`noisecheck.py`).
- It leaves a grey or green collar, up to about 250 px wide, where it stands off the animal (picture 4).
  No margin helps: a wider one spares more skin and widens the collar.
- The engine's own comment in `tone-ground.rs` had warned of this for the capture's outline.

**(b) Averaging on the ground is no cure for this.** My stand-in is a median and a wide blur, which removes
dots better than a fold could (ARGUED). The seeded threshold falls to 0.54 of today's on the Sternocera,
0.62 on the Cyphogastra, 0.93 on the green scarab and not at all on the dragonfly, where slow unevenness
sets it. The Sternocera still loses 1.5 %. It would also need a change in the fold and new stacks.

**(f) The piece rule.** A piece of exact black that holds no disc of 80 px radius is given back, and the
ramp round it with it, out to 64 px. All other pieces stay as they are.
- **Why it seemed to separate** (`thick.py`; refuted in section 8): skin goes black as thin nets between specks, true gaps are solid. Over
  the eight pictures the thickest skin piece holds a disc of 55 px radius and the thinnest true gap over
  5000 px one of 117 px. Every piece that joins the measured ground holds one of 80 px or more.
- **How it was found.** My first rule used size and focus evidence. It failed on u3hs, a picture kept back:
  three skin patches of 64,000 to 109,000 px stayed black, while the dragonfly's true gap is 90,000 px. So
  the thickness rule was set with all eight pictures in view. **It has had no picture of its own to fail
  on.** Stage 2 must try it on new subjects first.
- **Where it fails, shown.** A limit over 117 px would give back the gap between the dragonfly's wings. A
  limit under 55 px would leave the Sternocera's net black. Without the 64 px reach, the dimly lit ground
  above the dragonfly's wing was given back too: ground at 5 codes or more rose from 6.1 % to 11.4 % (seen
  with the first rule). With it, 6.2 %.
- **On the later pictures:** three-pass Cyphogastra 2.01 to 0.02 %, Sternocera B 2.49 to 1.02 %, green-gold
  scarab no visible change. Ground at exact black is unchanged to 0.001 on all eight, and so are the dots.
- **Looks.** On the Cyphogastra and the wing the result cannot be told from "no key" inside the animal and
  not from "today" at its edge. The claw, its hairs and the head's edge are as today. No collar.
- **Its cost.** True gaps too small for the disc turn from black to very dark green or grey: beside the
  weevil's eye it cannot be seen at the owner's develop and only faintly at +3 (picture 7). On the green
  scarab ground at 5 codes or more at +3 goes from 0.27 to 0.36 %.
- **What it leaves.** The Sternocera's 0.6 % that joins the open ground through narrow necks. It cannot be
  seen. On the Cyphogastra 1.2 % of the skin stays partly dimmed.

## 5. What exists and what to reuse

- **November's subject mask** (`strehl subject`) and the capture's saved outline: not for this. They are
  outlines from focus with the faults of cure (a).
- **The Plate tool** (`impl/qf-plate`) reads its outline from what the key keeps, on 4 px cells over the
  whole photograph. The piece rule needs the same pass and a distance measure that file already has.
  With skin given back Plate's outline has fewer holes (ARGUED).
- **Ground spots** already carry a mask over the whole photograph into the key's stage. The given-back
  pieces can travel the same way.
- On 4 px cells the rule agrees with full size to 0.01 % of the frame, except on the Sternocera, where the
  coarse cells cut narrow necks and give back 0.27 % and 0.45 % more skin (MEASURED, `grid.py`).

**Saving (rules 52 and 56).** Nothing needs saving. The mask follows from the master and the key's numbers,
so it can be worked out on opening and kept in memory. If it is ever cached on disk it must be keyed on
the running program's hash. A new field in the recipe is not possible: `Backdrop` and the recipe refuse
unknown fields (VERIFIED in `recipe.rs` and `recipe-finishing.rs`), so the installed build could not open
the edits. A switch per photograph would have to be a file of its own.

## 6. Plan for stage 2, as proposed after stage 1 (overtaken by section 8)

1. **Try to break the rule first**. New subjects: the butterfly, the razor, a close tile,
   and a hairy leg over open ground. The butterfly's master is no longer kept and needs a render. Stop
   if a true gap over 5000 px and a skin piece cross.
2. **Build** in `strehl-edit` beside `ground-key.rs`, default off: the pass on 4 px cells, the
   mask, its use in the key's stage, tests that a tile equals the whole and that off is identical.
3. **Desktop and `develop`**: the same switch in both, worked out once on opening and again
   when the key's slider comes to rest. Not on every step of a drag.
4. **Proof**: the eight pictures through the program, export against view, off against today.
5. **To be timed, nothing has been:** opening, the key's slider, export, and peak memory.

For an agent about half a day, most of it builds, renders and waiting for the lock (ARGUED), then a review. The engine's own `result.tiff` keys its ground separately and
would keep its loss until the same rule is added there.

**Not done.** No replay through the program itself; the arms are the port's. No subject with a hand
outline outside the two jewel beetles. No timing.

## 7. Stage 2a: what will count as a failure, written before the runs

The rule: a piece of exact black that holds no disc of 80 px radius is given back. The subjects below were
not looked at when this was written. Each piece over 5000 px that is not part of the open ground is called
skin or true gap by eye, on a lifted overview and on native crops, before its thickness is read.

| Subject | Master | Failure |
| --- | --- | --- |
| butterfly | kept by another lane | a true gap between wing and body, or between wing scales' cells, under 80 px that shows; a black wing patch over 80 px |
| night 11's close-up of the weevil, 2.83x | kept by another lane | skin between scales over 80 px; everything is larger here, so this is the likeliest break |
| survey tile of the weevil, near 2.8x | kept by another lane | the same |
| razor on black plastic | render, cancelled at the stop | plastic or steel over 80 px at exact black; or no key at all, which is no verdict |
| harlequin beetle, long hairy legs | render, cancelled at the stop | a gap between leg hairs that the eye takes for ground and that turns grey at the owner's develop |
| Sternocera's thorax front | already here | true ground joined to dark skin is given back; or a visible skin area stays black because it is joined |

**The rule is broken on a subject** if its thickest skin piece holds a larger disc than its thinnest true gap
over 5000 px. **It is broken as a whole** if any subject's skin piece is thicker than any other subject's
true gap, in the unit chosen, since one number must serve all.

## 8. Stage 2a: the rule breaks

Masters, first 16 digits of the sha256: butterfly b679146da82b26bb, night 11's close-up e38a123b944f92d3,
survey tile 8bfc410b934c3deb. All three were kept by other lanes. No render was made: the razor and the
harlequin waited for the lock when the rule broke, and I cancelled them.

`survey.py` numbers the pieces on a lifted picture without their thickness. I called each one skin or gap,
wrote the calls down for the two close-ups (`calls.json`), and read the thickness after that. The butterfly's
calls were not written down first. They are plain on native crops: hairs over empty ground.

**MEASURED** (`survey.py`, `cost.py`). Codes are the median of the piece without the key, of 255:

| Picture | Piece | Largest disc, radius | At the owner's develop | At +3 |
| --- | --- | --- | --- | --- |
| survey tile, 2.8x | **skin** of the snout, 286,000 px (picture 8) | **137 px** | 1.7 | 15 |
| survey tile | next thickest skin | 67, 60, 48 px | 1.0 | 10 |
| night 11's close-up, 2.8x | **ground** along the leg, 29,000 px (picture 9) | **24 px** | 1.5 | 14 |
| night 11's close-up | ground beside the inner leg, two pieces | 27, 21 px | 1.8 (the 21 px one) | 16 |
| butterfly | ground between leg, antenna and hairs, five pieces (picture 10) | 63, 48, 43, 34, 32 px | 0.4 to 0.6 | 4 to 6 |
| butterfly | gap beside the wing | 93 px | 0.5 | 5 |
| for comparison: the dragonfly's gap | ground | 117 px | | |
| for comparison: Sternocera's net | skin | 55 px | | |

Both tests of section 7 fail: skin is thicker than another subject's gap (137 against 117 px), and gaps are
thinner than skin (21 to 63 against 55 and 137 px).

**What the two errors do.**
- Skin thicker than the limit stays black, as today. Nothing gets worse.
- Ground thinner than the limit is given back, and that is worse than today. On the butterfly it is under
  one code at the owner's develop and a very dark green at +3. **Beside the close-up's leg a band of ground
  that today is exact black turns grey at +3** (picture 9), at 14 to 16 codes. No limit cures it: at 20 px,
  low enough to spare all of these gaps, most of the skin the rule was made for would stay black as well.
- The stage 1 check of the ground could not see this. It read the ground only 96 px clear of the animal, and
  these pieces lie closer. "Ground unchanged to 0.001" holds for the open ground only.

**No other unit helps.**
- The two close-ups show the same animal in nearly the same framing at the same magnification. One has skin
  at 137 px, the other ground at 21 to 27 px. Pixels, magnification and the subject's size are the same for
  both, so no unit built from them can part the two (DERIVED). The key's own disc is a fixed share of the
  long edge, so it is the same unit as pixels.
- In life-size pixels the snout's skin is 48 and the close-up's gaps are 7 to 10 (DERIVED from 2.83x).
- The level does not part them either: 1.7 codes for that skin, 1.5 for that ground.

**The border guard** (a black piece that reaches the photograph's border is ground): right on three pieces of
the butterfly, wrong on two of the survey tile, one of the Cyphogastra's single pass and six of its three
passes (109,000 px of skin). It fails wherever the animal runs out of the frame, and it does nothing for the
close-up's gaps, which do not touch the border.

**Sternocera's thorax front.** Ground joined to dark skin stays ground, because the joined piece is thick. The
joined skin stays black with it, 0.6 % of the animal, which cannot be seen (section 4).

**Not done, because of the stop:** the razor, the harlequin, one axis for all pictures, the count of small gaps
per picture, dots inside given-back gaps, the function in `strehl-edit`, and the proposal for wiring. A draft of
the function and its tests exists in scratch. It has never been compiled or run.
