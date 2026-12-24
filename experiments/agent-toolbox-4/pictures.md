# Lens C: what the best pictures needed

Raw material for the final author. P1 and P2 are the design's two parts.

1. **Development decided what the owner chose; capture and merge set how good it could get.**
2. Of 24 faults left in the three chosen pictures, 15 were made before Develop, 8 of them on the stage.
3. **The design starts when the capture is over.** The best request of the round came before it.
4. A claw out of focus was reported while the animal still stood there. The next session's plan missed it.
5. The largest gain at full size came from the merge, by three switches. At phone size it hardly shows.
6. No rule of taste held: the chosen pictures lie at a median lightness of 7, 38 and 21.
7. No chosen picture used the depth file. The one finished picture lit through it was passed over.
8. None of the chosen pictures exists in HDR. Drawing is allowed by the owner and has no call.
9. First need: a true look with the agent's own code in it.
10. **Most missing: `peek` and `ask` as first-class calls, for as long as the animal stands there.**

## 1. What made the chosen ones better

Seen by this lens: each chosen picture beside its bar and a passed-over version, and native crops of each.

| Animal, chosen version | Against the bar (Strehl's own Develop) | Passed over |
| --- | --- | --- |
| Black jewel beetle, B-deep | The bar's depth kept; its burnt mirrors, 23.3 % of them, come alive | A and C, lighter; then B, still too light |
| Green scarab, A2 | All lifted by one curve without burning the gold; ten crumbs gone | B, a computed lamp; A3, the head lifted by hand |
| Cyphogastra, C finished | Both wing cases in equal light; purer colour; dust gone | A, the bar's light; B, the black beetle's look |

**Where the difference from the bar lies.** The change of L* on the animal at 2,400 px, split into what one
rising curve explains, what a broad map of light explains, and the rest.

| MEASURED | rms change, L* | one curve | broad light | the rest |
| --- | --- | --- | --- | --- |
| Black beetle, B-deep (chosen); B | 6.2; 15.4 | 23; 70 % | 28; 21 % | 49; 8 % |
| Scarab, A2 (chosen); B, a lamp | 16.4; 16.1 | 86; 49 % | 1; 37 % | 13; 14 % |
| Cyphogastra, C finished (chosen); B | 7.2; 7.6 | 38; 75 % | 32; 3 % | 30; 22 % |

[`parts.py`](parts.py), beside this note, on the records' JPEGs. Planted changes come back as they should
(a curve 100 %, a broad map 93 %, grain 100 % of the rest). With the blur halved or 2.5 times wider the chosen
rows move by 10 points at most. The curve is fitted, so its share is an upper figure. It sees lightness only.

- **No two pictures needed the same thing**: a curve, a map, mended mirrors under a kept darkness (ARGUED).
- **The plain picture held half of the first answer.** Its depth was missed until the owner named it
  (VERIFIED, that record's addendum 2). On the third animal a darker recipe of plain Develop reaches median L*
  10.0, the deep look 8.8 (its record). The agent found that last. It should be found first.
- **The agents' own taste can miss.** The scarab's agent wrote "A3 is the one to offer"; A2 was chosen
  (VERIFIED). P1's picture 3 sells "skin four times higher": that way was passed over.
- **Light moved so that the two sides match was welcome; a lamp laid over it was not** (ARGUED).

## 2. What limited them

`+` the design serves it, `o` in part, `-` not.

| Limit | Seen on | Find | Act | Show | In this round, by hand |
| --- | --- | --- | --- | --- | --- |
| **Stage.** Too little light, polarisers crossed | black beetle, first look | - | - | - | asked for and mended (section 3) |
| The frame cuts the animal | black beetle: legs, antennae, wing cases | - | o `ask`, too late | o | the cut end sinks into black |
| One side with less light and relief | Cyphogastra: 4.0 L* of shape against 4.6 | o | o a map only | + | evened; "no map adds" the relief |
| A part out of depth | Cyphogastra: a claw in broken dots | - | o a row in P1 | - | left; on the beetle, a flap cut away |
| Dust, films, crusts, scratches | all: 29 places and 4 fields, 10, 56 | o by eye | o `fill`, `ask` | o | typed one by one, up to 1.27 % drawn |
| 9.7 stops from skin to brightest core | Cyphogastra | + ladder | + short frames | + | **solved** by the capture plan |
| **Merge.** Square and toothed glints | black beetle, scarab | + | + | + | one switch |
| Hairs and grain under a flat film | black beetle, Cyphogastra | + `window` | + | o | one switch, **the largest gain** |
| Particle strikes | scarab, black beetle | + | + | + | one switch, 61 spots |
| Flat pits and patches, straight edges | black beetle, Cyphogastra | + `referee` | o own rule refused beside the haze rule | o | open; the planes hold the grain, 12 of 12 |
| Mesh and odd pixels beside glints | scarab | + | - | o | open |
| **Develop.** Depth against readable skin | all three | o | + own code | + | what was chosen by |
| Burnt or flat mirrors | all three | + | + | + | solved by all three agents |
| Metal turns pale or to plaster | Cyphogastra | o | - `hue` does not do it | + | a new rule, "pure colour first" |
| The outline: dark skin on black | all; the worst trouble of two | o | o | + | solved three times, three ways |
| **Finish.** The form it is published in | all | - | o `medium` | - | not done: ordinary screen only |

Sources: the records in `experiments/agent-develop-2026-12-24/` with their addenda (partly on their branches),
`qf-c27.md`, `qf-pitfloor.md` and its `kept.txt` (author-run), `qf-sternocera.md`.

**Still wrong in the chosen pictures** (the records' last lists, sorted by hand; DERIVED). It counts entries,
not how much each hurts. The green field's place is a guess.

| Made | Count | Which |
| --- | --- | --- |
| on the stage | 8 | black beetle: cut end, a blurred lobe at the frame's edge. Scarab: crusts at joints. Cyphogastra: softer band, a violet streak without a partner, the claw, scratches, a grey film |
| by the merge | 7 | black beetle: green patches, a smooth green field, flat blots in a pit, a small ladder. Scarab: a crumb's blue edge, the mesh. Cyphogastra: block edges in pits |
| by Develop | 7 | black beetle: near-black shield front, a violet smudge. Scarab: two bristles cut off, blotchy flash cores, a smooth fill. Cyphogastra: flat brightest facets, less spread in the mirrors |
| not known | 2 | the scarab's dim patches at the forelegs; the Cyphogastra's coloured points in pits |

## 3. The loop outside the program, as it went

1. **It worked before the capture** (`qf-sternocera.md`). Three frames showed the black beetle far too dark.
   The owner turned the polariser by about ten degrees and widened the view. Its middle tones went from 62 to
   317 electrons at 6 s (MEASURED).
2. **It worked for the frame.** 44 single frames of the Cyphogastra gave its margins, both ends of its depth,
   the clipped share and two crumbs before anything long ran.
3. **It failed after the picture.** That agent wrote that a claw "is out of focus in the stack and shows as
   broken dots" (seen here too). Another session was planned for the same animal, still standing, on the same
   planes. The plan holds no word of the claw (VERIFIED).
4. **Nobody asked for the cheap things.** 56 places were covered on one animal; a brush before the capture, or
   a white card on its dark side, is in none of these captures' records. The black beetle's agent, on asking
   for more frames: "never thought of it" (its replay).

P1's section 7 has the right idea: a hole becomes a request. But it waits for a *program* to miss something.
The dear misses are made earlier. **The two halves should be three stations: stage, stack, picture.**
"Everything that comes before" begins at the pin.

## 4. What the toolbox must have, ranked by what the pictures needed

1. **A true look with the agent's own code in it**: any place, any lift, several versions side by side, the
   bar among them; its function run at that place as it will run on the whole. One session opened 109
   pictures; in another 73 of about 140 calls opened one (MEASURED, their replays).
2. **`peek` and `ask`**, before the capture and while the animal stands. 8 of 24 faults.
3. **The planes behind a place, on the best recipe.** 7 of 24, and the largest gain so far. An own rule must
   first run beside the haze rule: the best master of all three animals has it.
4. **The light in parts, open in the middle**: level, shapes, grains, edges kept; a map or rule of the agent's
   own at any step, also after the curve; colour kept pure. All three choices were made of this.
5. **Hands as lists**: outline, dust, mend, cut. A place, a size, a direction, matched in light *and* hue;
   each row undone alone and carried to the next master. *Mend* changes the smooth light and keeps the detail.
6. **Show, and remember the answer**: one set in one frame, the bar in it, the choice written down.
7. **Draw**, with the source named (section 5).
8. **Looks that travel with a card** of what carried and what failed. Of the deep look's steps some carried to
   the second animal and some had to change. Its fade to white did not fit.
9. **The published form**: for an HDR screen and for paper, and looked at there.

**What they did not need** (VERIFIED by search of the programs behind the three chosen pictures):
- **The depth file**, so nothing of `form`, `reach`, `shine`; nor `aim`, `sums`, `sheet` or a clock. They are
  good inventions for plates, films and focus as a choice. Their place is the shelf, not the front page.
- **Steps 5 to 7 of P1's build order** (drawer, pearls, distance) before outline, dust and an open Develop.

## 5. Drawing, done with taste

The owner: "i'm also not totally against generative output, when done tastefully, especially at the Develop
stage, marked as such." P1 says of outside models "none is proposed", and neither part has a call for one.

**Where these pictures ask for it.** The Cyphogastra's claw: a front claw of the same animal is whole and can
lend its form. The black beetle's lower end, cut by the frame. The scarab's two bristles.

**Sources, best first:** another plane; a new frame, while the animal stands; the animal's other side; another
stack of it; skin from near by; a model for the *form* with the animal's own grain on it; a model for all of
it. Every one is allowed. From the third on it is *moved* or *drawn*, and says so.

**What makes it tasteful** (ARGUED). Outside its mask not a bit changes. It takes the blur, grain and light of
its place. It is a layer: one key shows it, one switch takes it off.

**Not shown:** no agent has yet drawn more into these pictures than skin over dust, and the one model tried
drew another dragonfly's wing (P1, section 10). The claw is the fair first trial: it has a twin, and a true
frame can judge it.

## 6. Exact changes for the final text

**Near the front, say:**

> A picture is decided at three stations: the stage, the stack and the picture. An agent is as free at each as
> at the others, and may go back at any time. A fault belongs where it was made: a claw out of focus goes back
> to the stage, a flat pit to the stack, a dull mirror to the curve. It has one address at every station.

**Add the first station:**

> ```python
> p = peek('new beetle')                 # a few single frames, through the depth, at three exposures
> p.edges, p.ends, p.light, p.clipped    # what nears the frame; first and last sharp plane; stops
> look(p.picture, stops=3)               # and the dust, while it can still be blown away
> ask('a white card at its right side', shows=p.at(right_wing), test='one plane, with and without',
>     buys='relief on the right wing case, which no map can add', costs='a minute of your hand')
> ```
> A request says what the hand shall do, with a picture; what it buys and costs; the smallest test that shows
> it; what the agent does if the answer is no. Cheap things first: a brush, a card, a turn of the polariser, a
> nudge in the frame. Then more planes, another exposure, a second light.
>
> **While the animal stands there**, the agent keeps one short list of what a frame could still mend. The
> first quick merge is developed at once for this. It is read before the next session is planned, and before
> the pin moves.

The guard stays: no long capture and no rig moved without a yes; `peek` keeps to the host's limits.

**Captured light before computed light:**

> Two captures of one animal on the same planes, one with glare and one without, are two fields. The agent
> mixes them by place, before the curve. It is light that fell on the animal; no lamp has to be guessed.

Such a pair is being captured. That it helps is UNVERIFIED.

**In place of picture 3 and build step 4 of P1**, show the black beetle's bar, B and B-deep, with:

> The agent thought the gain was lighter skin. The owner chose the darkest of its versions. What an agent
> measures as a gain is a proposal. Before you try to beat the plain picture, write down what it does better.

**Taste as choices, not rules:**

> One small file holds the choices: the animal, the versions offered, the one taken. An agent reads it before
> it starts and offers a set that could prove it wrong. Three choices are no rule.

**For `look` and the set:**

> `look([bar, b, c], at=[...], stops=5)`: any number of versions, one frame, one light, true pixels.
> `offer([bar, b, c], ask='Which would you keep?')`: whole pictures at phone size; then, for each gain that a
> phone cannot show, one crop at full size with one line. Another framing is another picture.

**For Develop.** Drop "always rising, never cut" as a law: the rule that kept rose mirrors rose changes the
order of lightness between hues, on purpose. First tools, with cards: `parts`, `pure`, `mend`. And:

> The light may be changed at any step, by any map or function. The step gets a name, a switch and a handle.

**For drawing:**

> `draw(picture, hole, like=..., form=..., model=...)` gives back a layer and its mask. `like` names a place
> of this animal, its other side or another stack; `model` is any program the agent has. It marks itself.

Leave behind, from the second round (`light-and-develop.md`, 6): "Never, in any plate" and "the patch is
refused". The test against the planes stays as a sentence on the layer: "agrees with the planes down to 40 px;
finer is drawn".

**Guards that should become marks:** "call a picture finished that carries a debt", since all three chosen
ones do; undeclared light "counts as *drawn*", since it would hide the true 0.14 to 1.27 % of the animal.

**Build order, by the pictures:** (1) the true look with own code, and `develop` as a call; (2) `peek`, `ask`
and the list: mostly scripts that exist; (3) `window` and `fold`, an own rule beside the haze rule; (4)
`parts`, `mend`, `fill` and the outline as lists; (5) `offer`, choices, HDR; (6) `draw`, the claw first.

## 7. Doubts

- Three choices, all of shiny beetles on black, are thin ground. A pale or hairy animal may turn the ranking.
- The count of 24 leans on what the developing agents noticed. Other lanes found the subtle ones of the merge.
- **Corrected later: the claw is not out of depth.** One frame holds it sharp, and shows the same dots: the claw
  is black and has no light on its edge. More planes would not mend it (`review-pictures.md`, finding 1).
- A white card may dull the mirrors: one plane first, with and without. `peek` must stay a few frames.
