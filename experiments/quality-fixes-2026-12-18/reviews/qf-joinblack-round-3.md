# Third review of qf-joinblack: the rule in finished previews, and the glint layer

**Verdict: yes, the code of round 3 may merge behind its off switches.** The five mends hold by my own
probes. Off gives main's bytes. The rule is a clear gain on the scarab and a gain with one real harm on
the dragonfly.

**The candidate for one photograph's recipe is the rule without the glint layer, on both subjects.** On
the scarab as it stands. On the dragonfly with a look at the ten places of part 2, because **the rule
lays blurred blue veils into dark gaps there. The record says "nothing broken": that does not hold.**

2026-12-25. Reviewed: `impl/qf-joinblack` at `312cc1f03`, built by me. The words of the brief: every
picture here is a preview of this place, from one kept window of each subject, never a whole render.
Labels: MEASURED (I ran it), READ, DERIVED, ARGUED. Scripts and logs are in
[`qf-joinblack/round3/`](qf-joinblack/round3/). The judged arrays are the author's. The head's own
finish gives the same bytes (part 8). "The rule" is `STREHL_PYRAMID_ONE_EXPOSURE=on` with today's join.
"The layer" is today's glint layer.

## The claims

| Claim | Word | My figure (MEASURED but where said) |
| --- | --- | --- |
| Q1, the rule helps on the scarab | holds | blind, 32 places: rule better at 19, today at 1, alike 12 |
| Q1, second half: `colour` adds little | not judged by me | 201 dark red px against 218, no more |
| Q2, two broken glints mended | holds | whole at both, layer on or off, seen on my sheet |
| Q3, scarab nearly as good, no layer | holds, too modest | without better at 13, with at 4, alike 15 |
| Q4, a little more on the best arm | not judged by me | READ: two folds, the engine refuses the pair |
| Q5, ridge | holds | detail 0.23 today, 0.24 rule, 0.91 rule without layer |
| Q5, hair | holds with other words | 0.24, 0.86, 0.99; the layer still cuts its end |
| Q5, glints as good by eye | holds | blind: today against no layer 22 alike, 6 to 4 |
| Q6, nothing broken | **not so**, dragonfly | 9 veils added (4,568 px), 15 taken away (6,060 px) |
| Tops against the shot | hold | the same figures on both subjects by my own script |
| 48 dimmer, 44 brighter (dragonfly) | holds | 47 and 45 |
| Every second plane borrows | holds | 91 of 182, 75 of 151, READ in the logs (part 3) |
| Borrowed scatter 1.59 and 1.34 | **does not hold as noise** | borrowed 0.43, own 0.43 (part 3) |
| No harm from the borrowing | holds | folds of disjoint planes: 2.287 against 2.291 |
| Dark red px 172, 201, 218 | holds as a count | as shown it falls, 24 to 12 (part 5) |
| The mends | all five hold | part 6 |

## 1. The blind second look

The places were fixed by a rule before any was looked at (`blind3.py`, seed 5512). For each subject: 12
drawn where today and the rule differ as shown, 12 where the rule with and without the layer differ, 8
drawn from all glints. Three pictures in a hidden order beside a sharp single shot. The judge was a
fresh agent that knew no arm names. The answers and the key are in the folder.

| 32 places each | first better | second better | alike |
| --- | --- | --- | --- |
| Scarab: today / rule | 1 | 19 | 12 |
| Scarab: rule / rule without layer | 4 | 13 | 15 |
| Scarab: today / rule without layer | 3 | 21 | 8 |
| Dragonfly: today / rule | 3 | 3 | 26 |
| Dragonfly: rule / rule without layer | 2 | 5 | 25 |
| Dragonfly: today / rule without layer | 4 | 6 | 22 |

What the losing arm loses. Today: glints torn by dark or odd pixels, dim cores, striped haze in the
ground. The rule with the layer: pink or violet pixels at an edge, fine sparkle, square edges. The rule
without the layer: at 4310,5042 the bright core shows a ring of dark and white pixels, at 4632,4541 a
chain of small glints is flatter, on the dragonfly red rims go flat pink (2046,4861). The places are
drawn from those that differ, so these are not shares of the whole picture.

## 2. Q6: the rule moves blurred light about

`patches.py` lists every patch of 25 px or more whose colour the rule changes by over 25 of 255.
`truth.py` judges each by the kept planes: the plane with the most fine detail there is the truth. Where
a single shot covers a patch, the two judges say the same at 39 of 50 (dragonfly) and 41 of 54 (scarab).
The rule without the layer against today:

| | nearer the sharp plane | farther | alike | veils added | veils taken away |
| --- | --- | --- | --- | --- | --- |
| Scarab | 65 | 2 | 17 | 0 | 25 |
| Dragonfly | 70 | 24 | 8 | 9 | 15 |

So the rule is a gain on both. But on the dragonfly it is not harmless. Beside the bright blue scales it
fills dark gaps with the blur of a plane far out of focus, 30 to 60 px wide, by 26 to 45 of 255. The
sharp planes are dark there. The largest: **2720,3514; 1670,1956; 2826,3564; 2824,3484; 2726,3584;
2722,2874**, then small ones at 1706,2590; 2690,2874 and 2814,3428. All but 1670,1956 and 1706,2590 lie
over 1,100 px from a cut side. At **2392,4741** grey-white scales turn into a flat purple patch, a tenth
place to look at. No plane has that purple. The rule with the layer and round 2's pair do the same. The
veils are seen at 100 %.

![The sharp plane, today, the rule, the rule without the layer](qf-joinblack/round3/veils.png)

ARGUED, not tested: the edge of a blurred bright scale has strong detail. Today it is held against the
shorter exposure's large noise and loses. With the rule it is held against the small noise and wins. Six
times the noise is taken off, but nothing for blur.

## 3. The borrowed exposures: the condition falls

The count is right. It comes from the render's own log, and the frame numbers of 12 planes agree.

The author's scatter compares the long with the shorter exposure at one site. That holds shift and level
as well as noise. It cannot tell them apart. My measure (`planenoise.py`): the difference of planes k
and k + 2, both with their own or both with a borrowed exposure, high-passed, at smooth places over
20,000 DN, over what the kept noise model says. Dragonfly, 15 pairs and 216,000 px each: **own 0.43,
borrowed 0.43**. Light under the ramp, where nothing is filled: 0.55 and 0.57. With 1.6 times the
model's noise added by hand it reads 2.09, so it would have seen it. The figure is under 1 because the
gather smooths. The scarab has too little such light (3,300 px: 0.74 and 0.76).

Folds of disjoint planes (`subset.py`, `subnoise.py`), every fourth plane, own against own and borrowed
against borrowed, in blown light: rule off 2.299 and 2.292 of one plane's noise, rule on 2.291 and
2.287. The rule does not make it noisier and borrowing does not either. These folds differ by focus too,
which could hide a small harm; the measure by planes could not.

Where harm would show is flat blown light. There is next to none: 0 px on the scarab and 13 px on the
dragonfly are over 16,000 DN and flat to 15 % over 7 px.

**So "the shorter exposure is the plane's own" falls as a condition.** What stays is a figure: the
filled light's noise under about 1.6 times the model's. Both subjects are far under it. A borrowed
exposure can still differ in level: the log shows 0.925 to 1.060 on the scarab. That is not noise.

## 4. The price of no layer, and the price of the layer

![Three places of the dragonfly at 100 %: today, the rule, the rule without the layer](qf-joinblack/round3/hundred.jpg)

- **The layer frames small glints in square boxes, seen at 100 %** (dragonfly, right side of the third
  row). Without it they are clean.
- **The layer takes the blue out of glint cores.** As shown, the core is off the single shot by 31 of
  255 at the middle on the scarab, all of it in blue, at 70 drawn glints. With the rule and the layer
  32. Without the layer 3. On the dragonfly 9, 9 and 5. In linear light 229 of 311 scarab cores are off
  in colour by over one stop with the layer, 12 without.
- The layer wipes out the real glint 4869,4976: green 3,467 in the shot, 566 with it, 3,407 without.
- What is lost without it, scarab: the tops are 0.91 in place of 1.01. Eight glints are under 0.7. The
  worst are 4316,5044 (0.35, a small striped pattern at 6 times size) and 4366,4817 (0.48).
- Dragonfly, the three worst: 1809,2686 falls from 0.87 to 0.44 and turns from white to red; 2661,3770
  from 0.83 to 0.56 and turns violet; 2906,3739 from 0.76 to 0.50 and turns a deeper blue. The single
  shot sides with today at all three, so the shift is a fault and not real light. "Today without the
  layer" has it too: it is the merge's, and the layer hid it. Each is under 10 px wide. At 100 % the
  white dot that turns red can be found, the other two hardly.
- The 47 dimmer ones stand at 0.80 of the shot in place of 0.94. The judge saw glints as alike at most
  places.

**The layer must not be switched off without the rule.** Then 214 of 311 scarab tops are under 0.7.

## 5. The dark red pixels

The count holds: 172 today, 218 with the rule, 259 with the rule and no layer, 201 for round 2. Of
today's, 64 stay, 108 go and 154 come. They are single dips of red in strong green light: green is 6 to
8 times red there, and red is under 0 at four in ten. Near the glints the single shot has more of them
than any arm: 373, against 207 today, 252 and 301. So they are grain that the sharp plane really has. As
shown, red lower than its neighbours by over 20 of 255 is at 24 px today, 12 with the rule, 14 without
the layer. I looked at six new ones: fine green grain, no dark dot. An eye does not see them.

## 6. The mends, by my probes

| Mend | My probe | At the head |
| --- | --- | --- |
| A blown ground puts the rule out | `made2.py ground`, 52 % blown | 0 of 983,040 apart, 12 of 12 tops kept |
| The same, in the core | `probe-one-exposure.rs`, bright ground | passes, failed in round 2 |
| No test holds the 6 | the 6 set to 0 and to 2 (`times.sh`) | two of the author's seven tests fail at each |
| The texts | `probe-texts.py` | sound |
| The join without the rule | `last.py`, a joined window | warns without the rule, silent with it |
| The admission maps' race | `probe-drain.rs`, failed 3 of 3 in round 2 | passes 3 of 3 |
| The race tests' shared device | their tests 40 times, the library 10 times | none failed |

`probe-one-exposure.rs` has a new test with every second plane borrowed (166 planes, flat light). Were
the author's 0.69 and 1.59 noise, the rule would leave 0.26 of a plane's noise and off 1.45. With 0.45
and 1.34: 0.11 and 1.61. The rule is better than off up to twice the model in every second plane, alike
at 2.5, worse at 3. With every plane noisy it is better at 1.6 and worse at 1.8.

A warning is enough for the join without the rule. It names the harm and the other switch, and a folding
of a joined window says it too. A refusal would stop the two from being told apart.

## 7. Off, card and processor

MEASURED on the made coloured glints (`made2.py bytes`), the head against main at `b24754065`: with both
switches unset picture, master and depth are equal, on the card and on the processor. Every one of the
six settings gives the same three files on card and processor. Main has moved since; the later main is
merged into the head and was not built apart.

`finmine.py`, the head's own finish of both windows: 0 values apart from the author's judged arrays for
today, the rule, and the rule without the layer, on both subjects. On the scarab the rule was also
finished on the processor, with the layer and without: 0 of 10,821,600 apart.

## 8. Build and tests

MEASURED. `cargo fmt --check` and clippy: nothing on the author's lines (`changed3.py`, by blame). The
rule's 7 tests pass. strehl-gpu, all under the card's lock: 11 library tests, the 5 marked for a card
with my probe among them, and every integration test with its card tests pass. strehl-cli library, 3
runs: 837 pass, the 13 known failures and no other. `test-shelf.py` passes and the shelf is sound.

## What a whole render must show before either is a default

1. The veils of part 2 counted over the whole picture (`truth.py`), on both subjects, and none added.
2. A third subject that nothing was tuned on, with hairs and with a wide blown area.
3. Smooth ground: no window can judge it near its cut edges, and none was judged here.
4. The two worst scarab glints and the three dragonfly ones looked at by the owner at 100 %.
5. The times and peak memory of rule 51, card and processor.

Against switching the layer off: the eight and the three glints above, a tenth of every scarab top, and
that it is only safe with the rule. For it: lines, square boxes, core colour and lost small glints.

## What must be mended

1. **The rule's text and the record are silent on the veils.** `shelf/switches.toml` must say that the
   blur of a bright area can be laid into a dark gap beside it. Probe: `probe-texts3.py`, fails today.
2. **The veils themselves, before a default and not before the merge.** Probe: `truth.py dragonfly`
   prints "veils ... rule, no layer added: 9". It must print none.
3. **The record's 1.59 and 1.34 are called scatter over the noise model.** They hold shift and level.
   The record should give the figures of part 3 beside them.

## Not checked

`colour` with the rule was not put before the judge. Q4 was not judged. The cause of the veils is
argued. No smooth ground, no whole render, no times. The judge was one agent, not a person. The truth by
the kept planes picks one plane for each patch and can pick a wrong one (it disagreed with the single
shot at 11 of 50 and 13 of 54; at four of these the shot says better and the planes worse).
