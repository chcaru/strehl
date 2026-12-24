# Lab: experiments that doubt their own instruments

**Status:** Investigation. Nothing here is built. One of six design notes of the round
`agent-toolbox-2-design-2026-12-23`. **Date:** 2026-12-23.
**Probes:** [`experiments/agent-toolbox-2/lab/`](../../../experiments/agent-toolbox-2/lab/).

Evidence labels: MEASURED, VERIFIED (read in code or a record), DERIVED, ARGUED, UNVERIFIED. Idea
labels: NEW (nothing like it found in the search of section 14), ADAPTED (from where), KNOWN. Light is
in DN, the sensor's steps. All times are rough: other lanes used the PC.

## 1. In short

This month's lanes did not fail for want of ideas. They lost hours to waiting, and they were misled by
their own instruments. So the lab doubts the instrument first and the picture second.

1. **The alibi.** At a true place, one captured plane explains both the light and the fine detail. At a
   false one none does. This asks the frames and needs no reference and no second render. On a real
   stack it put the wrong blocks above the right ones with a score of 0.98 of 1. (5)
2. **The liars' panel.** Before a measure may judge an idea, the lab feeds it wrong pictures. The probe
   found that a merge which this project has banned beats every judge its lanes use. (4)
3. **Salt.** The lab hides faults of known size in what an agent looks at. "Nothing seen" then comes
   with a number. At native size I found 6 of 18 dotted lines; at four times, 17 of 18. (6)
4. **Fault capsules.** A fault is cut down by machine to the few planes that still show it: 5 of 131, 4
   MB, a tenth of a second to replay. Four faults met nine rules in one second. (7)
5. **A claim is a wager on the next animal.** Every living claim makes its prediction before a new stack
   is judged, and gains or loses scope by its score. (9)

**Two probes went against me.** The brief's map of doubt from many rules does not work as written (8).
Made animals, which I hoped would find a fault a day early, did not find it (10).

## 2. What the lanes really lost

MEASURED on the lanes' own run ledgers (`scripts/queue-times.py`, `scripts/lane-time.py`,
`tables/queue.txt`). Five ledgers log starts, waits and ends well enough to split one lane's clock:

| Lane | Span, min | Something running | Waiting, nothing running | The rest |
| --- | --- | --- | --- | --- |
| Sternocera, stage C | 77 | 19 | 39 | 19 |
| its review | 61 | 19 | 41 | 1 |
| hot sites | 452 | 49 | 161 | 242 |
| specks | 264 | 51 | 199 | 13 |
| its review | 252 | 26 | 226 | 0 |
| **together** | **1,106** | **164** | **666** | **275** |

**Sixty per cent of these lanes' time was waiting for the device with nothing running.** What ran, ran
for 15 %. The waits include time when the PC was reserved for its owner, which no tool should win back.

The run ledgers of all lanes hold 668 finished renders with a master's hash. Only 290 hashes differ. One
picture was made 55 times. Many repeats were wanted (proofs of equal bytes, timings), so 378 is an upper
bound on waste, not a count of it.

What the four records of section 11 and the speck lane confess, sorted by kind (VERIFIED by reading):

| Kind of error | Cases |
| --- | --- |
| **The measure could be fooled, or could not see** | "Texture kept" rose for evidence from planes 40 away. A thinning test kept only cells that agreed. A ground check that began 96 px from the animal. A shifted placebo that landed on skin of the same depth |
| **The arms differed in more than the question** | Thinned stacks restored by different amounts. "13 %" that was one arm's placement. A first render set against a second one |
| **The rule met its judge before** | Darkskin's limit set with all eight pictures in view. A floor of 4 % chosen on the rectangles it is judged on |
| **The eye** | A patch called a fold fault that was the beetle's. Three wrong marks on open ground seen only in a blind review |
| **The tests of the code** | Two mutations missed. Cache keys without the switch |
| **The record** | A line missed by 0.0001 because it had been set from a rounded number |

Only the last two kinds are about code and paper. No faster renderer cures the first four.

## 3. The trial: one object for every experiment

KNOWN as a form (experiment trackers, registered reports). New is what the system does unasked.

What the agent types:

```toml
trial = "haze-rule"
asks  = "Does relative evidence take the haze off, and leave held skin alone?"
arms  = ["default", "patch:relative-evidence"]
where = ["cyphogastra:p1", "dragonfly", "sealed:2 kind=wide"]
judge = ["detail-error@at-risk", "light-error@at-risk", "detail-error@held", "worst-place"]
pass  = ["detail-error@at-risk <= 0.6 of default, on every subject",
         "detail-error@held no worse by 0.01",
         "no place over 1.5 times its near planes unless the default is too"]
spend = { device_min = 20, human_looks = 2 }
```

What the lab does with it:

1. **Tries the judges** on the liars' panel. If a liar passes, the trial does not start until the agent
   adds a partner, or says in the record why it does not matter.
2. **Adds the placebo** that fits the patch: the same rule with evidence from 40 planes away; the same
   repair at other places.
3. **Makes the arms equal.** It reads what each arm *measured about itself* (placement, restoration,
   tone, ground level) and pins all that is not the question. What it cannot pin is printed first. The
   engine has pins of this kind: `STREHL_WARPMAP`, `--reuse-ca-from`, and `region-only.rs`, which lists
   what it pins and refuses the rest (VERIFIED).
4. **Freezes** the file, hashes and pass lines (as exact numbers), then runs. Sealed subjects open only
   after the patch is committed.
5. **Plans the runs as one graph over all lanes.** Equal arms are shared by content hash. A question
   about places is answered by replaying places: 1.4 s against 57 to 91 s for a render (MEASURED by the
   first proposal). Whole renders are for arms that survive.
6. **Writes the record**, with command, build and hash beside each number, and starts the review (9).

**Where it would live.** `scripts/second-subject.py` is the seed: it already renders arms with separate
caches, runs its flat-ground control first and refuses to compare when that control fails (VERIFIED).
The planner is a new crate, `strehl-lab`, that calls the engine as a library. It is the third client of
the substrate note's process. A trial's outcome is an entry of the ledger note's history.

## 4. The liars' panel

NEW as a standing instrument for picture measures. ADAPTED from mutation testing of programs. No search
hit does this for image quality measures.

A measure is a program that says "better". Programs are tested with wrong inputs. So keep a library of
wrong pictures that every measure must reject. *Wrong depth*: evidence from planes 5, 10, 20, 40 away,
or dealt at random. *Wrong place*: evidence from 256 px beside. *Cheap tricks*: more light, unsharp
mask, noise, blur. *Not a merge at all*: each block copied from its sharpest plane; the plain mean; the
plane 20 behind.

The lab reports, per measure, **its best liar**: the wrong picture it likes most. From the table it
works out the smallest **jury**, a set of measures such that each liar is rejected by at least one.

**The probe** (MEASURED, `scripts/arms.py`, `scripts/panel.py`, `tables/panel.txt`). Two animals, four
rectangles, 14 liars, 13 measures, over the haze review's replay of the fold. Three honest arms: the
relative-evidence rule, the same with a floor, and today's weights told the right depth. A measure
rejects a liar when it puts it below the worst honest arm.

| Judge | Liars that get past it on some rectangle |
| --- | --- |
| Texture kept, where the default fails (the haze lane's first judge) | two wrong depths, wrong place, more light, unsharp mask, copy |
| Share of blocks kept over 0.8 | nine of the fourteen |
| Light nearer the sharp plane | near wrong depth, wrong place, more light, copy |
| Gradient energy | more light, unsharp mask, noise, copy |
| Detail error, where the default fails | blur (on one rectangle), copy |
| **Detail error, where the default is good** | **copy only** |

Three things I did not expect:

1. **Texture kept calls evidence from 40 planes away an improvement on today**: 0.70 against 0.40, on
   three rectangles of four. By detail error the same picture is far worse, 0.88 against 0.50.
2. **The sharpest judge of a cure is the healthy skin.** Detail error on blocks that need no cure
   rejects every wrong depth and place on every rectangle. The lanes read it only as a check for harm.
3. **The copy beats every judge in the kit, alone or together.** It takes each block from its sharpest
   plane and nothing else: a bare arg-max, which this project refuses as a merge (ledger rule 4). It
   wins because the judges measure closeness to the sharp plane, and it *is* the sharp plane. Any lane
   that drove its error towards zero would have been driving towards it.

**The missing juror.** The table says what is missing, so I looked for it. An honest merge averages. So
it cannot lie nearer to one noisy plane than that plane's own noise. The squared misfit over that noise
is 1.6 to 4.4 for the honest arms and 0.01 to 0.06 for the copy (MEASURED, `tables/alibi.txt`; the noise
share of the band is rough, the gap is not). **"Too good to be true" is a measure.** With detail error
on healthy skin it makes a jury of two that rejects all 14 liars on all four rectangles. It was chosen
after the table was seen, so it still owes a new animal.

**What the agent does with it.** It invents a measure in a minute and knows in the next what fools it.
Each real error joins the library: "the thinned arm restored less" becomes a liar that the next author
meets on the first day. **What fools the panel:** a lie that nobody has thought of. So the library must
be public and grow from confessions.

## 5. The alibi: ask the frames, not the rules

NEW: no search hit for fusion judged by whether one single plane explains it.

A true place has an alibi: **one** captured plane that shows both its fine detail and its light. Haze
has none. Its fine detail comes from plane 76 and its light from plane 2. So for each block, try every
plane. Measure how far the detail is off and how far the light is off. Keep the worse of the two, then
the best plane. What is left is what no single photograph can explain.

![Light and alibi, before and after the rule](../../../experiments/agent-toolbox-2/lab/crops/alibi.jpg)

*Sternocera, 3,584 by 2,816 picture px, shown at a quarter. Left: green light. Right: white where no
single plane explains the place. Top: today. Bottom: with the relative-evidence rule. The boxes are the
five false patches named by the review. The map was told nothing about haze, the rule or the patches.*

**Does it find what is wrong?** (MEASURED, `scripts/alibi.py`, `scripts/alibi-against-doubt.py`.) The
same blocks and the same truth for each map: 4,455 textured blocks with 1,918 wrong, and 1,997 with 240
wrong. The score is the chance that a wrong block is doubted more than a right one. 0.5 is blind.

| Map | Rectangle 0 | Rectangle 1 | Needs |
| --- | --- | --- | --- |
| Disagreement of the rules that existed before the haze lane | 0.58 | 0.65 | four renders |
| Disagreement of the default and the haze rule | 0.88 | 0.77 | the cure |
| "Is something bright within 6 blocks?" | 0.71 | 0.58 | nothing |
| **Alibi** | **0.98** | **0.97** | the planes |
| Alibi, strict | 0.88 | 0.78 | the planes |

- **Part of the 0.98 is built in.** The sharp plane is among the planes tried, so a good block is always
  calm. "Strict" takes that plane and its six neighbours away first. Then nothing is built in, and the
  alibi still equals the map that already knew the answer.
- On the Cyphogastra it scores 0.99 and 0.96. Moved ten blocks aside it scores 0.40 to 0.59.
- **At all five false patches the rule's picture stands among the worst 8 % of blocks**, the worst patch
  in the worst 1 %. (Two of the five places were already in the worst tenth today.) These lie on bare
  skin, where the sharp-plane judge cannot speak at all.
- On good blocks it names the sharp plane within 3 planes 99 % of the time. So it is also a depth map
  with a confidence, for nothing.

**What fools it.** A wrong plane taken *whole* has a perfect alibi (the panel's "plane 20 behind" and
copy). It catches mixtures, not mistakes of choice. It cries wolf where a block holds two depths, and on
empty ground, where noise explains nothing. It needs a floor for noise and a word for "two depths".

**What is still white under the rule** (the right side) is unexplained: two depths in a block, or faults
that nobody has named. That is where I would hunt next.

**What it changes.** Every render can carry this map. The hunt starts at its white places. A rule is
judged on a new animal within minutes, by nobody's choice of place. For the human it is a layer in the
desktop, "where no photograph agrees". The cost is one more reading of the planes with one blur a plane
(DERIVED).

## 6. Salt: no "nothing seen" without a number

ADAPTED from airports (threat images projected into real bags) and from gravitational-wave searches
(blind injections). For an agent that judges photographs: NEW.

The lanes rest on looking. Hunts say "no other fault seen". Reviews say "cannot be told apart". Nothing
says how well the looker sees. **So the lab plants faults** in some of the crops that an agent asks for,
at random, with sizes from below sight to plain. The agent does not know which. After it has answered,
the lab reveals them, removes them from the finding list, and prints the rate.

**The probe: my own eye** (MEASURED, `scripts/salt.py`, `tables/salt.txt`). 84 trials on crops of a real
master, 320 px, native size, as the project's rule asks. The system drew the plants and I could not see
the key. I wrote all answers down before opening it.

| Fault | Size of the plant | Pairs, default beside changed | One crop alone |
| --- | --- | --- | --- |
| Disc of false light | 0.1 to 0.25 times the light there | 0 of 6 | 0 of 4 |
| | 0.6 to 1.5 times | **6 of 6** | 3 of 4 |
| Fine detail gone | a quarter to a half of it | 1 of 6 | 0 of 4 |
| | three quarters to all | **5 of 6** | 3 of 4 |
| Dotted line (a hot site's mark) | 0.5 to 10 times the light | **0 of 12** | **0 of 8** |
| Nothing planted | | 1 false alarm in 12 | 2 in 12 |

**I did not find one dotted line.** That fault is real: a hot site that moves with the frame draws one,
and lanes were spent on it. But chance had made ten of the twelve paired lines blue, the darkest colour
on a screen. So I made a second round with the three colours in equal numbers and a stated height on the
screen, 60 or 120 of 255 (`scripts/salt-lines.py`, `tables/salt-lines.txt`):

| | Lines found | False alarms |
| --- | --- | --- |
| 160 px crops at native size, 24 on a sheet | **6 of 18** | 0 of 6 |
| 160 px crops at four times, four on a sheet | **17 of 18** | 0 of 6 |

(Three answers named the quarter beside the right one, with the line within 3 px of the border. They are
counted as found. Strictly it is 4 and 16.)

![Six lines that I missed, at native size and at twice](../../../experiments/agent-toolbox-2/lab/crops/eye-missed.jpg)

**What this changes.**

- **"Judge native crops, never resampled" is right for how bad a fault is and wrong for whether there is
  one.** An agent's hunt must look at four times (whole pixels repeated, no filter). I disagree with the
  project's rule here. One caution: size and crowding of the sheet changed together.
- **Between two renders, the eye must not search at all.** A plain difference shows nine of the twelve
  paired lines at over 20 codes on 29 to 48 px (MEASURED, once the key was open). The lab hands over the
  list of changed places. The eye says what they are.
- **An agent's sight becomes a known quantity**: a curve per kind of fault, model and way of looking.
  When the model changes, the curve is measured again before old habits are trusted.

**Limits.** One judge, few trials a cell, simple shapes. Airports need about 100 plants a person for a
stable score, and find that a quarter of plants look false (section 14). Salt should be cut from real
faults; the capsules of the next section are the supply. Salt is only ever in a crop made for a look,
never in a master, a cache or an export.

## 7. Fault capsules

ADAPTED: delta debugging (Zeller and Hildebrandt) from failing programs to failing photographs. No hit
for image stacks.

A fault today lives in a sentence with a place: "4431,3248". To see it again takes the whole capture,
the right build and a render. **A capsule is the smallest piece of the capture that still shows it.**
The lab cuts the frame, then drops planes while the fault stays, until no plane can go.

**The probe** (MEASURED, `scripts/capsule.py`): the false green patch of the relative-evidence rule on
the Sternocera, found by the review of `qf-hazerule`.

| Place | Planes needed | Frame, half-size px | Packed | Default, rule | Machine time |
| --- | --- | --- | --- | --- | --- |
| 4431, 3248 | **5 of 131** | 256 | 4.3 MB | 35, 310 DN | 66 s |
| 6559, 3552 | 4 of 131 | 256 | 3.0 MB | 12, 53 | 29 s |
| 4239, 3088 | 3 of 131 | 128 | 0.7 MB | 29, 50 | 11 s |
| 4655, 1776 | 5 of 131 | 512 | 18 MB | 18, 28 | 100 s |
| 5775, 2576 | refused | | | 155, 163 | |

One replay of a capsule with both arms takes 0.02 to 0.5 s on the processor. The fifth place is an
honest no: cut to 512 px, the crop no longer shows the fault, and the program says so and stops.

**A shrinking fault can change its cause.** The testing literature calls this slippage. The remedy here
is the substrate's receipt: *the same planes must still carry the light*. In the first place the light
comes from plane 43 in the full crop, from 44 in the capsule with that condition, and from 45 without
it. A small slip here; it need not be small. ADAPTED, with the receipt as a NEW guard.

**The fault zoo.** Each confessed fault becomes a capsule, and a new rule meets all of them in seconds,
on a laptop, with no captures. MEASURED: four capsules, nine settings of the rule, **1.0 s in all**, 26
MB (`scripts/zoo.py`, `tables/zoo.txt`). No setting of the rule's own numbers cures all four, and the 4
% floor takes the worst from 310 to 118 DN without ending it.

**The unit of sharing.** A stranger's agent can send a fault without sending a photograph: a few planes
of 256 px, a patch of skin. The human sees the exact pixels before they leave.

**Grafts.** ADAPTED from activation patching, which finds causes inside neural networks. Put one part of
a good result into the bad one: a level, a range of planes, a stage. The smallest graft that cures is
the cause. **The probe** tried all 63 sets of the six levels at each place, in seconds. In the uncut
crop at 4431,3248, levels 2 and 3 together make the fault and setting back either cures it. At 4655,1776
it is level 6 alone. The review says the same, "levels 2 and 3, once level 6", from a script of its own
that tried one level at a time. Two warnings: with a stricter line for "faulty" the answer moved to
level 3 alone, and in a capsule it can differ from the whole. So grafts run on the whole crop, and the
lab prints the light of each.

## 8. The map from many rules: the seed that failed as written

The seed: render under a family of plausible rules; where they disagree the picture is unsure.

**The probe** (MEASURED, `scripts/doubt.py`, `tables/doubt.txt`). Fifteen existing masters of the
Sternocera's two passes. Truth is the captured sharp plane, only on the 22,000 blocks where that
reference agrees with itself (so the scores are higher than in section 5). A block is wrong when half
its detail or a tenth of its light is off. The score is the chance that a wrong block is doubted more
than a right one: 0.5 is blind, 1 is perfect.

| Family | Pass A | Pass B | Wrong blocks the family is *sure* about |
| --- | --- | --- | --- |
| The rules that existed before the haze lane | 0.81 | 0.70 | 7 %, 23 % |
| Default and haze rule only | **0.97** | **0.96** | 1 %, 2 % |
| All rules together | 0.92 | | 1 % |
| Planes left out, every third kept | | **0.33** | 76 % |
| The same, before the restoration | | 0.86 | 7 % |
| Placebo: the map moved aside | 0.62 | 0.46 | 34 %, 58 % |
| **No render: is something bright within 6 blocks?** | **0.86** | **0.87** | 8 %, 7 % |

1. **The map is as good as its best suspect.** With the haze rule in the family it is nearly perfect:
   that rule was built for this fault. Before anyone suspected haze, the family was worse than the plain
   question "is something bright near?".
2. **More rules made it worse** (0.97 to 0.92). Harmless disagreement drowns the useful one.
3. **It can point the wrong way** (0.33). The restoration changes with the number of planes and moves
   the *good* detail most. That is the confounder which the Sternocera review found, met again blindly.
4. **Agreement is not safety.** Up to three quarters of the wrong blocks were ones the family agreed on.

**So: ask the frames first (section 5), and the rules only with a suspect in mind.** A map from rules is
named for its cause: *doubt: haze from a bright neighbour*. It has a score against a witness, and its
blind share is printed on it. A fault that no map foretold is the most valuable find of a lane. It names
a missing suspect. And a suspect can be cheap: "bright thing near" needs no render and did as well as
any family here that did not know the answer.

## 9. Scope as a wager

### Standing predictions

NEW as a promotion rule for engine work; the arithmetic is KNOWN (betting scores, "e-values").

Subjects that nobody has tuned on are the scarcest thing here. A new animal comes every few days, and
today each one is spent by whichever lane looks first. Instead:

- Every living claim carries a machine-readable prediction. *The haze rule lowers detail error at risk
  by a fifth and lights no place over 1.5 times its near planes.*
- When a new stack lands, the lab scores **all living claims on it before any agent has seen it**. That
  costs replays of places, not renders.
- Each claim stakes on itself. At nine to one on, a pass multiplies its score by 1.9 against a coin's
  even chance; a failure by 0.1. Five new animals without a failure give 1.9^5 = 24.8 (DERIVED). The
  score may be read at any time without spoiling it.
- **Scope follows the score.** Below 1: this photograph. Over 3: this kind of subject, on this rig. Over
  20: offered as a default. A failure drops the claim by itself, and the failed place becomes a capsule.

Here nobody has to choose the subject that breaks the rule. **Weak point:** five beetles from one rig
are not five independent draws. The score holds for "the next animal on this desk". Another person's rig
is worth more than ten animals here.

### Seals that the system can check

KNOWN: held-out data and its slow spending (the reusable holdout). NEW: the accounting. Every crop and
number goes through the lab, so it knows which places of which subjects an agent, *or the brief that
began it*, has seen. Each result carries one of three words:

- **fitted**: the author saw the subject before the choice was frozen;
- **held**: other places of a seen subject;
- **new**: a subject nobody in the line of work had seen.

A sealed subject answers with pass or fail and, on failure, one place. Each answer leaks a little, so
after three it is only *held* (ARGUED). Darkskin's record says of itself that its rule was set "with all
eight pictures in view". The lab would have printed *fitted, 8 of 8* without needing the author's
candour.

### The reviewer

The reviewer gets the patch, the question and the sealed data. Not the claim, not the record. It commits
its own answer before the envelope opens; the lab prints where the two differ. Two additions. **It gets
salt too**: now and then a mutated patch, and a review that passes it is void. **It must re-choose**, as
the workflow says: the lab lists each choice of the author (estimator, reference, null, blocks) that the
reviewer kept.

## 10. Witnesses, and buying evidence

A witness is an independent source of truth in the capture. Each has a domain and a way to lie:

| Witness | Speaks about | Lies when |
| --- | --- | --- |
| The one sharp plane | detail and light of a place | the place is bare, or bright and out of focus: a third and a quarter of the textured blocks of two passes do not agree with themselves (MEASURED) |
| A second pass | noise, hot sites, specks | the same lens and fold err the same way; a mirror moves (19 false of 104) |
| The four shots | one-photosite faults | the animal moved between them |
| Dark frames | hot sites | the sensor's heat has changed since |
| Thinning | focus step | the restoration reacts (section 8) |

**A claim needs two witnesses that lie in different ways** (ARGUED).

**The price list.** NEW as a planner's rule. A capsule costs under half a second, a replayed place 1.4
s, a render 57 to 91 s, an extra group of frames under a minute of rig time (ARGUED), a look by the
human some of *his* time, a new animal days. The agent asks for the cheapest evidence that could prove
it **wrong**. Often that is a photograph and not a computation: "is that patch the beetle's?" is one
more frame at that plane. The lab sends the request to the director's queue with its reason. No search
hit has an experiment that asks the camera for its own missing witness.

### Made animals: a probe that mostly failed

Captured planes are linear light. So a glint's light through all planes can be cut out of a capture and
laid over dark skin elsewhere, at a depth of choice. The result is a capture that never was, with real
optics and a known truth. NEW: no hit for transplanted through-focus columns.

The hope: to find the false patches a day before the Sternocera, on the beetle the rule was written on.

**MEASURED** (`scripts/transplant.py`, `tables/transplant.txt`): 48 made stacks from the Cyphogastra
alone, glints of 1,500 DN and up, 12 to 40 planes off the skin. Blocks lit over 1.5 times what the
planes near the skin's own show:

| | Default | Rule | Rule with the 4 % floor |
| --- | --- | --- | --- |
| With a transplanted glint | 55 | 87 | 86 |
| The same places without | 6 | 4 | 2 |

The rule is worse than the default in 15 made stacks and better in 2. That is a warning its author did
not have. **But it is not the Sternocera's fault.** The floor, which removes most of that one, changes
nothing here, and 38 of the 87 blocks come from one stack. Real animals stay the judge. Made ones may
serve as a cheap alarm once they reproduce one known fault.

## 11. Four lanes, replayed on paper

"Typed" is what the agent would enter. "Unasked" is what the lab adds. Hours are DERIVED from section 2
or ARGUED, as marked. "Not caught" matters most.

### `qf-hazerule` and its review

- **Typed:** the trial of section 3; later `why 4431,3248`, `graft levels`, `capsule 4431,3248`.
- **Unasked:** the alibi map of every arm; the panel; the placebo at 40 planes, which the lane first had
  at 20 (too weak); shared renders and replays of places; mutations of the patch; the standing
  prediction.
- **Saved:** the haze lane took 71 min to its cause, 35 to 40 of them avoidable (DERIVED by the first
  proposal). The review wrote 1,270 lines of scripts on a port of the fold; the replay takes most of
  them. ARGUED: most of a working day over lane and review.

| Error in the record | With the lab |
| --- | --- |
| "Texture kept" praised evidence 40 planes off | **Caught before the first run** (section 4) |
| The 256 px placebo landed on skin of like depth | Caught: the panel shows that this liar is hardly one |
| A line of 0.10 missed by 0.0001, set from a rounded number | Caught: lines are exact |
| Two mutations missed by the lane's tests | Caught in part: only the mutations the lab makes |
| The self-test never tried the rule while the log said "bit-identical" | Caught: the switch must be seen to act, as `check-potency.py` asks of flags |
| False green patches | **Caught in the hour the next animal landed**: all five stand in the worst 8 % of its alibi map. Not before: made animals did not show them |
| The 4 % floor was chosen on the rectangles it is judged on | Printed as *fitted*; not prevented |
| The base weighed twice | **Not caught.** Both arms had it. Only a reader of the code saw it |
| References that were themselves loose | Not caught. "Firm" was a reviewer's thought. Now it is in the witness table |

### `qf-darkskin`

- **Typed:** `suspect "black where the animal is"`, then a trial of the size rule as a patch in Develop,
  `where = ["seen:3", "sealed:3 kind=close-up,wings"]`.
- **Unasked:** the seal; the sheet of worst places on *both* sides (ground turned grey, skin left
  black).
- **Saved:** the rule fell at stage 2a, on the first close-up. Here it falls on the first trial, before
  the ports of key and develop are polished. ARGUED: about half the lane.

| Error in the record | With the lab |
| --- | --- |
| The limit was set with all eight pictures in view | **Caught at the start**: *fitted, 8 of 8* |
| The ground check began 96 px from the animal | Caught by salt: a grey band laid beside a leg is not found |
| Skin and gap of equal size in one animal | **Not caught by any method; found by a new subject.** It shows that no such rule exists |

### `qf-sternocera`, stage C, and its review

- **Typed:** `dose step 8 24 48 96 on pass:B`, `dose exposure 2.5 10`, `trial hot-sites`.
- **Unasked:** every arm pinned to one placement and one restoration; cells chosen without looking at
  the thinned arm; the wrong-plane control; the power of each test ("this sees a loss of 3 % or more").
- **Saved:** 39 of 77 min were waiting, and 41 of the review's 61 (MEASURED). Thinning is a replay of
  places.

| Error in the record | With the lab |
| --- | --- |
| "13 %" was one arm's placement | **Caught before a number is printed** (step 3 of section 3) |
| Arms restored by x3.08, x2.54, x1.69 | Caught the same way; the doubt probe stumbled on it blind |
| Kept only cells that agreed, no power | Caught: salt of a known blur is not found |
| A mottled patch called a fold fault, then the beetle's | Caught in seconds: seven planes at the place show it |
| Square glints from a grown core edge | Not caught; the lane's own eye found them. Graft finds the stage |
| The subject was shallower than planned | **Not caught.** The director's concern, not the lab's |

### `qf-hotsites` and its review

- **Typed:** `trial hot-sites arms default, patch:hot-sites witness pass:B dark:day0`.
- **Unasked:** each arm rendered from cold and again from warm, bytes compared; the cost line taken from
  the trace; blind pairs on open ground at four times.
- **Saved:** 161 of 452 min were waiting with nothing running (MEASURED).

| Error in the record | With the lab |
| --- | --- |
| Second render differed from the first with the switch on | **Caught on the first trial.** Cold and warm is a standing liar |
| Cost of "2 to 5 s" left out 267 re-measured groups | Caught: the trace is the source of the number |
| "A third of 351 lost light", a false alarm | Caught in part: the witness table says where pass B lies |
| "Blacker ground" was the lines themselves | Not caught; a matter of interpretation |
| Marks on open ground (3 pairs of the blind set) | Caught if looked for at four times. At native size I found 6 of 18 |
| 19 of 104 sites false on mirrors | Caught once a mirror is a sealed kind; not before |

**The sum over four lanes, 24 errors, by my own judgement (ARGUED):** 14 caught earlier, 4 in part, 6
not. The six have one thing in common: they needed someone to doubt the *question*. The lab makes that
person's time free. It does not replace the person.

## 12. The gates, the record and the way upstream

### Rules as machinery

| Rule | In the lab |
| --- | --- |
| 50 same bytes when off | each patch proves "off" on the zoo in seconds, on the full set once |
| 51 speed; 53, 54 memory and incomplete cells | the trace of every run kept by the runner; a quiet-PC timing booked once |
| 52 cache keys | cold and warm in every trial |
| 55, 58 keep, delete | the claim graph knows what a review still needs |
| 56 saved state | the installed build is an arm |
| 57 show it first | the sheet of worst places at the owner's settings *is* the first output |

### The record writes itself

A number in a record is a link to its measurement, printed rounded and compared exact. When a
measurement is withdrawn, every sentence that leans on it is marked. KNOWN in parts (literate notebooks,
build graphs); NEW here as retraction that travels. `fold_check.py` exists because a number or qualifier
moved toward the claim seven times in one night (VERIFIED, its header). Links end that for numbers, not
for words.

### Upstream

The agent should not offer everything, and not too early. **The lab decides when to speak**: when a
claim's score passes 20, or a capsule is of a fault in the shipped engine. Then the agent says one thing
to its human, once: *"This helped on five animals and harmed none. Others could use it. Look?"* Behind
it stand: the patch and its tests; capsules, not captures, each shown to the human as the picture that
would leave; the record with its failures; a review by an agent that did not write it; a scan for paths,
serials, places and names, as `CONTRIBUTING.md` asks; a statement that no source on the project's
forbidden list was opened, and the licence (MIT or Apache-2.0); the author's signature.

The human presses send. A "no" is kept, so the agent does not ask again. At the other end the project's
lab runs the capsules, then the standing predictions on *its* animals. What travels back is one more
score.

## 13. The symbiosis

| | |
| --- | --- |
| **The agent can, the human cannot** | Hold thirty arms in mind; look at every tile; doubt its own ruler without hurt; start again |
| **The human can, the agent cannot** | Say what matters in the picture; know the beetle in the hand; turn it, breathe on it, light it; see at once that a patch is chitin |
| **Agent to human** | A pair without labels, one tap: left, right, same. One request to the rig with its reason. One offer upstream |
| **Human to agent** | Taps, which are measurements like any other, with salt of their own: does *he* see it at his export size? |
| **Where** | Taps on the phone or in the desktop's compare view. A "Trials" tab lists each living claim with its score, its last animal and its worst place |

The human's tap has the last word over any measure: rule 57 as a button. If he says "same" to pairs that
a jury calls better, the item stops.

## 14. Prior art searched

General queries, none naming anything of this project; the list is in `tables/prior-art.txt`. "NEW"
means not found among first results, no more. Nearest work: structural scores for fusion (arXiv
2012.14678) and a warning that agreement with blurred sources misleads (1908.10945); threat image
projection (PMC3848386); zooming for small things in vision models (2611.22709, 2611.26904), which
helps, with the reason disputed; ddmin and slippage (Holmes, Groce and Alipour, 2016); activation
patching (2309.16042); betting scores (2402.09698); the reusable holdout (1506.02629). One result is a
warning for this whole note: registering an agent's plans made its reports checkable and **did not
prevent wrong headlines** (2612.15554).

## 15. What I reject

- **Seed: "render under a family; where they disagree, hunt and warn."** Section 8. Ask the frames.
- **Seed: "a single sharp plane is the truth for its place."** On a quarter to a third of textured
  blocks it does not agree with itself. It is the best witness, not the truth. Worse, a judge built on
  it alone crowns the copy (section 4).
- **Seed: sealed subjects as the main guard.** They guard the author, not the measure. A sealed subject
  judged by "texture kept" would have passed a fold fed with evidence from the wrong depth.
- **First proposal: tools admitted by checks and a yes.** A yes says it looks good here. It does not say
  that it will on the next animal. Only a score does.
- **Rule: native crops for every verdict.** Right for "does it matter", wrong for "is it there".
- **Habit: equal bytes on both folds before a trial.** They matter to ship. A trial may run on one
  replay.

## 16. The hardest unknown

**Do planted faults measure sight for real ones?** If an agent finds 80 % of discs and no square glint,
the number misleads more than silence does. The first experiment: take this month's faults that one lane
missed and another found (square glints, green patches, marks on open ground). Hide them among clean
crops of the same masters. Give them to three fresh agents with no brief but "find faults". Compare each
agent's rate with its rate on plants of equal size and contrast. Within a factor of 1.5, salt is a
measure. If not, salt must be made of capsules only. It needs no render, about 200 crops and an hour.

The second: does the alibi stay calm on a clean picture? Where a block spans two depths it should not.

## 17. First step, in days

1. **The eye** (a day): `strehl-lab look <master> --hunt`. Tiles at four times in random order, salted,
   with the key held by the program and a rate at the end. It works on any master today.
2. **The panel** (two days): `scripts/arms.py` and `panel.py` made general, over the reviewer's replay,
   later over the substrate's. Any measure is a function of twelve lines.
3. **The zoo** (two days): `capsule.py` on ten confessed faults. It needs a dump of placed planes round
   each, which the reviewer's tool already writes. A run over ten capsules should take a few seconds
   (DERIVED).
4. **The alibi** (two days): one more reading of the planes after a render, as a script over the same
   dump; then the noise floor and "two depths"; then a layer in the desktop.

Together they already make possible: a hunt that starts where no photograph agrees, a silence that means
something, a measure trusted for a reason, and a new rule checked against the month's faults in seconds.
None of the four touches a product crate.
