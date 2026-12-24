# Light and Develop: making the picture beautiful and true

**Status:** Investigation, not reviewed. Nothing here is built and nothing was captured.
**Date:** 2026-12-23. **Topic 5** of the design round `agent-toolbox-2-design-2026-12-23`.
**Probes:**
[experiments/agent-toolbox-2/light-and-develop/](../../../experiments/agent-toolbox-2/light-and-develop/),
numpy scripts on existing files. **Labels:** MEASURED, VERIFIED (read in code or a source), DERIVED,
ARGUED, UNVERIFIED. **NEW** means that my searches (section 11) found nothing like it. It is not a proof.

**Words.** *Wing cases*: the hard rear shell of the beetle. *Zenith*: degrees off the lens axis, straight
up from the subject. *Plane*: one focus position. *Stray*: shell that is out of focus and still mirrors a
lit lamp into the lens. *Lobe*: how wide the shell spreads a reflection.

## 1. In short
1. **This beetle is a mirror, and its depth map says what the mirror sees.** From the stack that exists,
   one can compute which lamp position would light which part of the shell. Today's two light guides
   reach about 2 % of the wing cases. The planned pair of panels at 35 degrees up would reach 58 % and
   leave a dark stripe down the back. The same panels at 55 degrees would reach about 70 % (MEASURED on
   the depth map, by a model that was tested against the two reflections that are there).
2. **The light can follow the focus** (NEW). On a dome, the parts that are sharp at one plane all face
   nearly the same way outwards. So each plane needs light from a few directions only. With 18 lamps that
   switch with the planes, the stray light falls to a third. By hand, one move of the two panels at one
   planned pause raises the wing cases shown from 58 to 80 %, with no extra frame.
3. **Glare is not the enemy here; it is the colour.** The seed "choose glare away" is wrong for this
   animal. The question is where to put the reflection, and at which angle, because the angle sets the
   colour.
4. **An agent's Develop is not more sliders.** It is goals with limits, edits over thousands of named
   parts, and repair from evidence. I tried the second. It was fast, its number improved, and **the
   picture got worse**. That failure is in section 5, and it sets the rule: no edit by a number alone.
5. **Generation has one honest place: where no plane shows detail.** That is at most 8.5 % of this body,
   and much of that is plain smooth shell with nothing to draw. What is drawn must agree with every
   captured frame, and must be visibly marked at close view, as painting restorers do.
6. **Taste is learned by called shots** (NEW use): the agent writes down what the human will choose
   before it asks. Where it keeps being right it stops asking.

**First step, days not weeks:** `strehl light-plan`, a command that reads a finished stack's depth map
and answers "where should the lamp stand, and when should it move". It needs no new hardware and no
change to the fold.

## 2. What was measured
All on pass A of the jewel beetle (131 planes, `qf-sternocera.md`), read only. The light probes run on
cells of 16 px.

### 2.1 The depth map becomes a shape
The map counts planes. To get slopes, one plane must have a length. `discs.py` measures it from single
planes: out-of-focus glints are even discs, and their radius grows by **1.75 px a plane** (59 glints).
The plane where the radius would be zero agrees with the depth map to 0.0 planes in the middle, with half
of the glints within -1.0 and +1.5, and the map was not used in that fit (MEASURED).

A plane is then about 30 px of height, or 1.85 cells (DERIVED, 10 to 15 % uncertain: it needs the lens's
aperture on the subject's side, 0.059, scaled from another magnification). The coverage and hand-move
figures below were run again at 0.85 and 1.15 times this length.

### 2.2 The shape explains the reflections
A mirror with a known slope sends one direction into the lens. `relight.py` reads the two lamp directions
from the two reflections, then asks how well "angle to the nearer lamp" finds the brightest 2 % of cells.
0.5 is chance (MEASURED):

| | All of the wing cases | Away from both reflections |
| --- | --- | --- |
| The shape as it is | **0.95** | **0.85** |
| Control: the shape turned head to tail | 0.45 | 0.37 |
| Control: the shape turned left to right | 0.90 | 0.76 |

The turn left to right is a weak control because beetles are nearly symmetric. The head-to-tail one
counts.

- The lamps stood at zenith 37 (left) and 58 (right). They were not even.
- The lobe is narrow: half the light at about 6 degrees. The shell is **more than 300 times (8 stops)
  darker** 50 degrees away. No tone tool can bring back 8 stops. A lamp can.
- The parts of one reflection give lamp directions that scatter by about 10 to 15 degrees. The shell
  tells where a lamp is to that accuracy, not better.

### 2.3 What each light would show
`coverage.py`. A cell counts as shown when its mirror direction lies on the source, widened by 7 degrees
(MEASURED on the map; low and high are the two other lengths):

| Source | Wing cases | Low, high | With the thorax |
| --- | --- | --- | --- |
| Today: two spots | 0.02 | 0.03, 0.01 | 0.02 |
| **The plan: two panels, 300 x 200 mm at 200 mm, 35 up** | **0.58** | 0.58, 0.56 | 0.53 |
| The same, 55 up | 0.73 | 0.80, 0.66 | 0.64 |
| A drum from the lens down to the bench | 0.88 | 0.90, 0.85 | 0.86 |
| The drum and a light bench | 0.97 | 0.96, 0.98 | 0.98 |

- 7.6 % of the wing cases mirror the lens itself. No lamp reaches them, only a half-mirror would. Taking
  these cells out, the 55 degree panels show 0.67.
- 12 % mirror something **below** the bench. A lamp there would light the ground, which must stay black.
- The [predicted pictures](../../../experiments/agent-toolbox-2/light-and-develop/crops/relight.jpg) show
  the dark stripe of the plan. They also show why a full drum is not the goal: the dome goes flat. A form
  needs dark places. These are predictions in one flat colour, not photographs.

**This bears on the panels before they are bought:** let their height be adjustable from 20 to 60
degrees. Whether 55 clears the lens and the frame's posts is UNVERIFIED.

### 2.4 The light that follows the focus
`sectors.py`. For each plane only the lamps needed by its sharp cells are on. Cells over 4 planes away
count as out of focus (MEASURED on the map):

| Fixed lamps round the subject | On at one plane | Stray left, of all lamps on | Sharp cells whose lamp stays off |
| --- | --- | --- | --- |
| 9 | 3.7 | 0.51 | 0.4 % |
| **18** | **4.7** | **0.32** | **2.3 %** |
| 18, control: slopes dealt out at random over the depths | 10.0 | 0.92 | 8.6 % |

With the control the gain is gone. So it comes from the dome's shape: height and slope go together.

`stages.py`, the same by hand, with the two planned panels:

| | Shown where sharp | Low, high | Stray |
| --- | --- | --- | --- |
| Fixed at 35 | 0.58 | 0.58, 0.56 | 0.58 |
| Fixed at the best height, 50 | 0.68 | 0.72, 0.62 | 0.68 |
| **One move: 20 degrees up to plane 100, then 60** | **0.80** | 0.79, 0.78 | 0.49 |
| Two moves: 20, 50, 60 | 0.83 | 0.85, 0.80 | 0.51 |
| Two moves in the wrong order | 0.43 | 0.42, 0.40 | 0.64 |

**The catch** (`seam.py`): near the cut, 37 to 50 % of the cells are lit under one setting and dark under
the other. That can show as a contour line. A gentler move, 25 then 50 degrees, still shows 0.79, and
19 % of the cells differ. A few planes shot under both settings would allow a soft join.

### 2.5 Other findings
| Question | Answer | Script |
| --- | --- | --- |
| Can the good half of an insect repair the bad one? | **Form yes, texture no.** The two halves' heights agree to 1 to 2 planes of 47. Features of 8 to 130 px agree no better than with a wrong place (correlation 0.06 to 0.13, wrong place 0.05 to 0.12; a planted twin 0.92) | `stages.py`, `symmetry.py` |
| Where does no plane show a peak of focus? | 8.5 % of the body; 6 % of the wing cases, 18 % of the thorax. An upper bound for "not measured": the hunt found that most such places are smooth, not out of range (qh-depth N3) | `seam.py` |
| Do the lamps differ in colour on the shell? | Blue over green is 0.38 where light arrives at 19 degrees and 1.06 at 29. Same bulb | `relight.py` |

**An earlier negative result, and why this differs.** The hunt shaded pictures from the depth map and
refused it: blotches where the map fails, mottled on scales (`qh-depth.md`, N2). That stands. Here the
shape **plans lamps** and is averaged over 0.4 mm. It never touches a pixel of the plate.

## 3. Ideas for the light
### L1. The light follows the focus (NEW)
**What.** The capture plan holds, for each plane, a focus position **and a light state**. The state is
chosen from the shape, so that light goes to what is sharp and not to what is blurred.

**Why it matters for the fold.** Several of this month's worst faults are light from another depth: glint
discs, false green patches, haze beside mirrors. The rules built against them choose better among bad
planes. This removes the bad light before the sensor. It is close in spirit to a confocal microscope,
with angle in place of a pinhole.

**What it does not do.** It shows no more of the shell than enough lamps all on at once. Its own gains
are less stray light, and the same coverage from fewer lamps. On a flat or hairy animal it gives nothing:
hairs and pits face every way. The program must compute the gain first and say so.

**Three ways to run it.**

| Way | Needs | State |
| --- | --- | --- |
| By hand | A pause at a named plane; the host says "move both panels to 60 degrees", then checks | The pause and the words are missing |
| Two or more lamps on plugs | One plug a lamp. Lamps must reach a steady light in seconds; halogen does not | LED only |
| 9 to 18 small lamps on the Pi | A switched constant current for each lamp (survey 2, L17) | To be built |

**In the code.** `strehl-capture/src/program.rs` already turns a plan into a list of entries and says
that new instruments become further entries (VERIFIED). A light state is such an entry. Each frame's
record then carries its state's name.

### L2. The lamp note: a prescription from the animal's own shape (ADAPTED)
Planning light for a known shape exists in factory inspection. Reading the lamp from a highlight on a
known shape exists too. New here: the shape comes free from the focus stack, and the reader is a person
with two lamps and ten minutes.

The agent hands over a drawing of the bench from above and the side, with two lamps in it, and one line:
"Left lamp: 20 degrees up. Pause at plane 100, then 60. You will see the dark stripe on the back close.
It shows about 80 % of the wing cases; today 2 %." After the first test frame it compares the new
reflections with the predicted ones, and says "the left lamp stands 15 degrees too high".

It needs a shape first. A quick pass at a coarse step gives one; how coarse is UNVERIFIED.

### L3. The light hunt: the human sweeps a small lamp, the shell keeps the score (ADAPTED)
Imaging of coins and inscriptions uses a lamp moved by hand and a black ball in the picture to tell where
it was. Here **the beetle is the ball**. The host shows live view. The human moves a hand lamp slowly
round the subject. For each view the reflections say where the lamp is (to 10 to 15 degrees, section
2.2). The desktop and the phone paint the shell as each part flashes, until the map is full. The agent
then picks the three or four positions worth a real pass, and the human puts the lamp on a stand there.

This needs no new hardware, works on anybody's rig and costs no shutter use. It only works on shiny
animals. Whether live view resolves enough of a reflection that is out of focus is UNVERIFIED.

### L4. Light states paid by spare focus steps (ADAPTED)
A pass at a step of 8 gave nothing visible over 24 on this beetle, by its lane and its review. So a pass
at 8 can carry **three light states in turn**, each at a step of 24.

| Plan | Time | Size |
| --- | --- | --- |
| Pass A, one state, step 24 | 46 min (MEASURED) | 31 GB |
| Three states in turn, step 8 | about 61 min and the lamps' settling (DERIVED from pass B) | about 40 GB |
| A second state for every plane, base frames only | about 26 min more (DERIVED, 12 s a plane) | about half as much again |
| L1 by hand | the pause only | none |

The states may interleave only where the step is known to be finer than needed.

### L5. The light mixer, with a rule about what is possible (ADAPTED)
With two or more states of one pass on one set of planes, Develop gets one fader per lamp. Light adds,
so:

| Mix | What the result is | Class |
| --- | --- | --- |
| One weight per lamp for the whole picture, none negative | A photograph that could have been taken, with the lamps dimmed so | **Measured** |
| Weights that vary over the picture | A composite of measured light. No single exposure shows it | **Composite light** |
| One state minus another | An instrument, never a plate | **Diagnostic** |
| Light from a direction never shot | A prediction from shape and lobe. For planning only; as a picture it was refused (N2) | **Relit** |

The rule is one line of arithmetic, so the program sets the class and nobody has to be trusted for it.

**What the fold must do.** If each state elects its own planes, edges in the states do not line up. The
choice must be made once and used for all. Survey 2 proposes this (its L1) and it stays right, with one
condition: the choice must use **the evidence of all states together**, since a scratch seen only by the
left lamp has no evidence in the right one.

### L6. Skin answers the lamp; empty ground does not (NEW for this fault, ADAPTED from flash matting)
`qf-darkskin.md` tried four signs to tell dark skin from ground in a finished master and refuted all
four. With a second light state there is a fifth: **skin changes when a lamp changes, empty ground does
not.** Methods that cut out a person with one flash frame rest on the same fact. It should work best
where the other signs fail, on dark shiny skin, where 300 to 1 lies between lamp and no lamp. It fails
where the light itself reaches the ground or the fog in the lens changes with the lamp. UNVERIFIED. The
beetle's lost net on the thorax would be the test.

### L7. Polarisers: an exposure for the colour, not a glare switch
On metal-like shells the coloured light and the glare leave by the same mirror. Crossed polarisers remove
most of both. The owner turned the polariser by about 10 degrees, and the body gained 2.3 stops (MEASURED
by the lane; the framing changed too). So the polariser's angle acts like a dimmer for the mirror alone.

**The test that is missing** costs four single frames at one focus and framing: crossed, 10, 45 and 90
degrees. It shows how much colour each angle keeps. With large panels the mirror is even, and the
polariser may not be wanted at all (ARGUED).

## 4. The colour of a shell
One lamp lights every sharp facet at **one** angle: half the angle between lamp and lens. So one lamp
shows one colour of a shell that has many. This beetle is green at 19 degrees and blue-green at 29, in
one picture, from one bulb (MEASURED). Neither is false.

**The colour rail (NEW as a control).** With three or more lamp angles the shell's own colour curve is
measured. Develop then offers one control, "angle", which moves the shell's colour along that curve and
nowhere else. An agent may use it freely, because no setting gives a colour this animal does not have.
With one lamp there is one point and no control. The curve is per part: the legs of this beetle are
orange by pigment and do not move.

**A plate should state its colour:** "shell lit at 19 and 29 degrees". A museum would want that line.

## 5. Develop for an agent
### 5.1 What exists, and what is missing
VERIFIED in `crates/strehl-edit` and on `impl/qf-plate`:

| Need | Today | Missing for an agent |
| --- | --- | --- |
| Tone | Eight global sliders; Relief, one strength; Adaptive, six fields with an intent | A **goal** to aim at. An answer to "what would this slider do here" before moving it |
| Regions | Ellipse, lasso, stroke; the same sliders inside | Shapes from the stack: this part, this depth, this slope, this lamp. At most 256 points to a shape |
| Small structure | None by size of detail. Relief works on large steps | Contrast by size band, held to the level of the noise |
| Colour | Temperature, tint, vibrance, saturation | The colour of one part; the colour rail |
| Glints | One strength, 0 to 1.5, over 4 times the body level | One glint at a time, with its own plane shown beside it |
| Cleaning | 256 heals, 256 ground spots | A **list** of candidates, each with evidence for dust or for animal |
| Ground | One key for the picture; keyed skin is exactly zero before any region acts | Keep and Black areas (proposed in `qf-darkskin.md` section 10) |
| Framing | Plate: turn, frame past the edge, margin, the outline's axis | A family of plates; which end is the head |

An agent can do three things that a hand on a slider cannot: look at **every one** of a thousand places;
look **behind** the pixel, at the planes; and try fifty settings without growing tired or fond of one.

### 5.2 Aim: an edit is a goal with limits (ADAPTED)
The agent does not set `shadows = 34`. It says what must become true:

```json
{ "goal": [ { "in": "thorax", "light_median": [20, 40], "unit": "code of 255, SDR" } ],
  "hold": [ { "in": "ground", "exact_black": true }, { "in": "glints", "peak_ratio": [0.95, 1.05] },
            { "in": "face", "change": 0 } ],
  "prefer": "least change" }
```

A solver finds the smallest recipe that does it, or says **which limit stops it**. On this thorax the
honest answer would be "not reachable: 2 % of it holds no light. Move the lamp." Editing with local goals
is old. The holds, and the refusal that points back to the capture, are the new part. The numbers come
from the same code as the picture: `PreparedRecipe` on about a million samples, as Relief's hold reads
today (ARGUED).

### 5.3 The census: edits over named parts (ADAPTED; the first try failed)
The agent makes a table of the animal's parts: pits, hairs, scales, seams, each with place, size, plane,
light and colour. Then an edit is a query: "every pit on the thorax whose light is under half of its
neighbours'". The recipe stores the query and its result, one line for a thousand small edits, one undo.

**Tried** (`census.py`,
[picture](../../../experiments/agent-toolbox-2/light-and-develop/crops/census.jpg)):

- 868 parts on the thorax in 2.4 s, 0 on the ground (the control). The edit took 0.4 s (rough, a shared
  PC).
- The query evened the pits: their spread fell from 2.2 to 1.3 stops.
- **The picture got worse.** The sparkle in the pits went dull. And 868 is not the number of pits: it
  counts single glints, several to a pit.

So a part must be known as what it is before it is edited, and **glint light and body light must be
separate columns**; the engine knows which is which when it splits the glint layer. Any system that lets
an agent keep an edit because its own number improved will do this all day.

### 5.4 Cleaning with a witness
| Tool | How | Class | Label |
| --- | --- | --- | --- |
| **Blow and compare** | The agent asks for one puff of air from a blower, then a second short pass over the planes that hold the suspects. What moved was dust. Its place is filled from the second pass | Measured | NEW, ARGUED |
| **Is it on the animal?** | The suspect's plane against the skin's plane. A fibre lies above, a hair starts at the skin | Evidence for the list | ADAPTED |
| **Behind the fibre** | Planes focused past a thin fibre see the skin round it. A region fold from those planes | Measured, softer | KNOWN (depth brush, `region-repair.rs`) |
| **Heal** | As today | Retouch | KNOWN |

The order is a rule: a witness first, a heal last. **Damage is not dust.** A broken antenna or a worn
wing stays unless the human asks. A collector's plate must not lie about the specimen.

After a puff the animal may have moved too, so the second pass needs its own alignment and a check that
the skin round the place agrees.

### 5.5 A family of plates
One stack gives more than one picture: the whole animal upright, the face, one texture at native scale, a
collection at one scale and one light. The Plate tool holds one frame per photograph. A plate should be a
**named entry**: frame, develop, and a sentence that says what it is meant to show. The critique is held
against that sentence.

## 6. Generation, done with taste
### 6.1 Where it may be used
| Place | May anything be drawn? | Bound |
| --- | --- | --- |
| A plane is sharp there | **Never** | The measured light stands |
| No plane shows a peak, and it is not plain smooth shell (under 8.5 % here) | Fine texture, if the human asks | The jury and the marking below |
| A missing leg or antenna | Not in a specimen plate. In an "artistic" plate, as its own named version | Form from the other side; marked |
| The rear end the frame cut off | No. Ask for a second framing | |

**Never, in any plate:** a feature that names or dates the animal or changes its identity (spots, teeth,
bristle counts, the pattern of veins, sex organs), glints, a scale bar, a label.

### 6.2 The jury: every captured frame must agree (ADAPTED)
Methods exist that let a model draw only what the measurement cannot see. A focus stack has an unusually
strong form of that measurement: each place was seen by over a hundred planes at known blur, with one
noise model.

**The rule.** Take the drawn patch, blur it to each plane by the measured disc law (1.75 px a plane
here), and compare with what each plane captured. If any plane disagrees by more than its noise allows,
the patch is refused. This cannot prove a patch right. It can prove it wrong, and it bounds the freedom:
where every plane is 20 px blurred, coarse form is fixed and only finer texture is free. The program can
print that size beside the patch: "measured down to 40 px, drawn below".

It needs a test that fails it: a patch taken from another place on the shell must be refused.

**What symmetry may give** (2.5): the form of a lost part from the other side, never its texture.

### 6.3 The marking: hatching for pixels (ADAPTED)
Painting restorers fill losses with fine parallel lines (*tratteggio*). From where one stands the picture
is whole; from close up the repair is plain. That is the right taste here too, and it survives a file
that lost its metadata.

- At plate size nothing is seen. At 100 % drawn areas carry a fine diagonal ruling, a few per cent of the
  local light, 4 px apart. ARGUED; strength and spacing need the owner's eye, and re-encoding may erase
  it.
- The desktop has one key that shows classes over the picture: measured, composite light, relit,
  retouched, drawn.
- The file says it as well. The IPTC term for a photograph with parts drawn by a trained model is
  `compositeWithTrainedAlgorithmicMedia`. Strehl writes none of this today (VERIFIED: no such term in the
  crates). Topic 3 owns the signing.
- A plate with drawn parts is a **version of its own name**, never the photograph itself.

## 7. Taste
### 7.1 Called shots (NEW use; learning from pairs is KNOWN)
Learning one person's retouching taste from pairs is active research, with about 70 pairs a person. The
owner will not answer 70 questions. He makes perhaps five choices a plate, in words (ARGUED).

1. **Before it asks, the agent writes down its guess and why.** The guess is stored where the agent
   cannot change it, and is shown to the human only after the choice.
2. **The score is kept per kind of question:** ground, glints, brightness, colour, framing. After 8 right
   of the last 10 in one kind, the agent stops asking and shows its choice in the review. One reversal by
   the human brings the questions back for that kind.
3. **Three answers, not two:** left, right, **"I see no difference"**. The third is the most useful. It
   says which work to stop. This month several lanes worked on differences that nobody could see.
4. **Undo is a sentence.** Every undone edit is stored with what it changed. "He undid three lifts of the
   shadows on black animals" is a better teacher than a score.
5. **What he says in words becomes a hold,** not a weight: "exact black ground" is never traded.

By chance, a coin passes 8 of 10 about one time in 18, and one of five kinds passes about one time in
four (DERIVED). So the review stays, and the first reversal counts.

This does not limit the agent, which may change what it likes. The score decides **how loudly it says
so**.

### 7.2 The rubric, checked on real plates
`rubric.py` on six finished plates and two of the beetle. "Broken by" names a made fault and what the
line then read (MEASURED):

| Line | Good plates read | Broken by | Beetle, as developed today |
| --- | --- | --- | --- |
| Ground: share of pixels at exact black | 0.98 to 1.00 | ground lifted by 2 codes: 0.00 | 0.35 |
| Whole: frame border touched by the animal | 0.00 | moved into the edge: 0.04 | 0.00 |
| Upright, degrees | -5 to 4 | turned by 12: 14 | -9 |
| A bright animal: median code | 20 to 76 | about 2.8 stops darker: 22, from 47 | 11 |
| Light all round: darkest over brightest of 8 edge parts | 0.43 to 0.63 | lit from one side: 0.36, from 0.63 | 0.33 |
| Nothing distracting: loose bright pieces | 4 to 117 | 40 dots: 67, from 39 | **3,280** |
| Glints kept, per 1,000 cells | 5 to 16 | cut at 150: 0 | 32 |
| Not blown: share at the top code | 0.02 to 0.13 | 0.37, from 0.02 | 0.07 |

- Each line moved for its own fault. But they are not independent: the darker copy also raised "loose
  pieces" from 39 to 69.
- **The beetle breaks the rubric, and that is the finding.** The outline was read from the picture's
  light. A black animal has no outline, so its glints were counted as 3,280 crumbs, and "whole" was
  passed although the frame cuts the body. **The outline must come from the stack**, from depth and the
  capture. A critique that sees only the finished picture cannot judge a dark animal.
- The head end has no line: the Plate tool leaves that click to the human. An agent can see it, should
  set it, and be told if wrong. "Honest detail" comes from the class map of 6.3.
- **No line says beautiful.** The rubric catches faults. It must not be a sum to be pushed up: the census
  of 5.3 shows what happens then.

## 8. The two of them, on which screen
| Moment | The agent | The human | What passes, where |
| --- | --- | --- | --- |
| Before the pass | Reads the shape from a coarse pass, writes the lamp note | Moves the lamp, sees what no program sees: the room, the pin, the risk | The drawing, on the phone at the rig |
| The hunt | Paints the map of what has flashed | Sweeps the hand lamp, sees by eye when the animal comes alive | Live map, phone and desktop |
| In the pass | Pauses at plane 100, checks the lamp against the prediction | One move, one tap | Phone |
| Develop | States a goal, solves it, shows what stops it | Says what the picture is about | One line and a pair, Develop |
| Cleaning | Lists suspects with their planes | "That is a hair." One puff of air | List beside the picture |
| Choice | Writes its guess, then asks | Left, right, no difference | Phone, two pictures |
| Review | Everything it did, largest change first | Undoes with one press | Develop |

What only the human has: hands, the animal itself under a turning light, and the right to say what it is
for. What only the agent has: the angle of every facet, and patience.

## 9. The hardest unknown, and the first experiment
**Can the fold choose planes when the light changes from plane to plane?** Today it assumes that it does
not. Steps of 4 to 10 % between planes already leave a veil at a depth step (`qf-lampsteps.md`). A light
that follows the focus changes a cell's light by up to 300 times between neighbouring planes. A cell that
flashes looks like a cell with detail. If the fold follows the flash and not the focus, L1 fails as a
per-plane idea and lives on only as separate runs with a join.

**The experiment** (one session on a rig, no new hardware, for the root to assign):

1. Subject: this beetle or another smooth shiny dome. Two lamps on stands. White cards will do.
2. Pass 1: lamps high, all planes. Pass 2: lamps low, all planes. Nothing else is moved.
3. From these two the scheduled pass can be **cut together afterwards**, at any plane, with any overlap.
   Both full passes stay as the truth.
4. Fold four ways: each pass alone; the cut pass as one stack; the cut pass as two runs joined on the
   depth map.
5. **Written before the run.** Fails if, over the cells within 5 planes of the cut, the joined picture is
   further from the better single pass than the two passes are from each other in cells far from any cut.
   Fails if the stray light beside a mirror is not at least a third lower than with both lamps on.
6. The same two passes test L5 (mix), L6 (skin against ground) and, with the prediction written first,
   L2.

**A cheaper test comes first: four single frames** at one plane with the lamps moved between them. The
reflections must appear where section 2 predicts, within 15 degrees. If they do not, all of section 3
waits.

## 10. The first step, in days
**`strehl light-plan RESULT.depth.tif`**, a command in `strehl-cli` with no part in the fold.

- **Reads** the depth map and its JSON, the finished picture, and the length of a plane (measured from
  glint discs, or typed).
- **Writes** the share of the animal shown by the present lamps, by a described pair of lamps, and by the
  best pair; the best pause plane; a predicted picture, marked "predicted"; and the lamp note as an image
  for a phone.
- **Refuses** when the shape does not explain the reflections that are there: the test of 2.2, with its
  head-to-tail control, on every run. On a matte or hairy animal it says "this animal is not a mirror;
  the plan does not apply".
- **Size:** the probe is about 300 lines of Python and runs in half a minute. ARGUED: two to four days
  for an agent with tests, then a review on three subjects it was not made on. The outline was drawn by
  hand in the probe. A product needs one from the stack, and that is the hardest part of this step.

**It already makes possible:** choosing the height of the panels before they are fixed; a better picture
of this beetle with the lamp that is here and one pause; and the first request from Strehl to its human
that is specific enough to act on.

**After it, in order:** a pause with words in the capture program; the two passes of section 9; the
outline from the stack, for the rubric; Aim (5.2), which every other Develop idea leans on; the class
map.

## 11. Prior art
Searches of 2026-12-23. None named the owner or the project; one named the family of jewel beetles. Read
as search extracts, not as full papers.

| Field | Found | What it leaves open |
| --- | --- | --- |
| Light per focus plane | Nothing in three searches. Guides to focus stacking treat a changing light as a fault. One patent couples a ring light's angle to its own focus ([US 4,706,168](https://uspto.report/patent/grant/4706168)) | L1 |
| Planning light for a known shape | [Solomon and Ikeuchi](https://www.ri.cmu.edu/publications/an-illumination-planner-for-lambertian-polyhedral-objects), matte objects; [Kammel](https://photonicsforenergy.spiedigitallibrary.org/conference-proceedings-of-spie/4567/0000/Automated-optimization-of-measurement-setups-for-the-inspection-of-specular/10.1117/12.455257.full), mirror-like parts from CAD | Shape from the stack itself, a note for a person |
| Lamp moved by hand | [Highlight RTI](https://www.crs4.it/vic/data/papers/cviu2017-hrti.pdf); [two smartphones and a marker](https://arxiv.org/pdf/2210.09821); [no ball, a flat matte surface](https://users.cs.northwestern.edu/~xhu414/papers/15NearLight_V10.pdf) | The subject as the ball; a live map of what is missing |
| Mixing lamps afterwards | [Boyadzhiev, Paris and Bala 2013](https://research.cs.cornell.edu/light_compositing) | The class rule; focus stacks |
| Matte from light and no light | [Flash matting](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/flashmatting_siggraph06.pdf) | Dark skin on black |
| Shell colours | [Buprestid multilayers](https://pmc.ncbi.nlm.nih.gov/articles/PMC3049007) | The colour rail as a control |
| Drawing only what was not measured | [Null-space diffusion](https://arxiv.org/pdf/2212.00490) | Many blurred planes as the jury |
| Visible repairs | [Conservation wiki, inpainting](https://www.conservation-wiki.com/wiki/Inpainting) (extract only; the page refused to open) | Nothing found on hatching for drawn pixels |
| Marking files | [IPTC's term](https://iptc.org/news/new-digital-source-type-term-added-to-support-inpainting-outpainting-in-generative-ai/) | |
| One person's taste | [CVPR 2026](https://cvpr.thecvf.com/virtual/2026/poster/38681), [PALATE](https://arxiv.org/pdf/2608.18622) | Sealed guesses that decide when to ask |

In this project, the two surveys already hold direction channels, one choice of planes for all lamps, a
lighting scout, screens as lamps, rim light and polariser banks (R5 to R10, L1 to L19). They are not
claimed here.

## 12. What I reject
**From the seeds**

- **"Glare can be chosen away."** Not on metal-like shells: the glare carries the colour (section 4).
  Right for wax, wet surfaces and pigment.
- **"The fold elects light as it elects focus."** An election takes the brightest or the sharpest lamp at
  each place. That is a composite which no lamp gives, with contour lines where the winner changes.
  Choose light **before** the frame by the shape (L1), or mix it afterwards by weights (L5).
- **"Specular light is separated by physics."** Only for two polariser states at equal light and an
  animal whose skin scatters. Neither holds here yet.
- **The rubric as a thing to maximise.** It catches faults and nothing more.

**From the first proposal**

- **"Anything generated? No."** Now: only where no plane is sharp, with the jury and the hatching.
- **Retouch as the class for every script's patch.** Too coarse. A mix of two lamps is measured light.
  The class should follow from the arithmetic, not from who ran it.
- **Kept:** a map hands over a choice, never pixels, and "re-shoot" is an answer. This note goes one
  further: often the answer is "move the lamp", and the program can say where to.

**From the light proposal:** the fixed 35 degrees. For this animal "from where" decides between
2 and 80 %.

**Of my own:** the other half as a donor for texture (refuted, 2.5); the census as it was first written
(5.3); a full drum as the ideal light (it flattens the dome).

## 13. Not checked
- One animal, one stack, and the most favourable shape there is: a smooth dome. The weevil, the hairy
  scarab and the dragonfly's wing were not tried. ARGUED: L1 to L3 give little on the first two.
- "Shown" means the lamp's image falls there. How bright and how even it is was not computed. The panels
  are taken as evenly bright, with no polariser.
- The shell was smoothed over 8 cells. Punctures, scratches and the thorax's relief are below that. The
  thorax figures are weak.
- With a lobe of 4 or 10 degrees the plan shows 0.53 or 0.62 and 55 degrees 0.66 or 0.78 (MEASURED). The
  assumed lens distance (180 mm) and magnification (1.35) were not varied.
- Stray light is counted by area of shell, not by how much it harms a finished picture.
- The outlines of body and thorax were drawn by hand. Timings are rough, on a shared PC. No fold, render
  or export was run. The rubric was not held against the owner's own ranking.
