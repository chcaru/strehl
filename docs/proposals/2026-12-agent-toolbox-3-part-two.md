# Agent toolbox 3, part two: the bench before Develop

> **Superseded on 2026-12-24.** The final design is [agent toolbox 4](2026-12-agent-toolbox-4.md); this text stays as history.

**Status:** Proposal, reviewed twice and revised. Nothing here is built as a tool.
**Date:** 2026-12-24.
**Belongs to:** [Part one](2026-12-agent-toolbox-3.md), which is mostly about what happens to a picture
after the merge. Both halves carry equal weight.
**Leans on:** a count of what 51 lanes and 36 reviews had to build for themselves,
[`bench/README.md`](../../experiments/agent-toolbox-3/bench/README.md).

Labels: MEASURED, VERIFIED (read in a record or in the code), DERIVED, ARGUED, UNVERIFIED. Nothing was
rendered or timed for this text. Every number comes from the record named beside it.

## 1. The claim

The owner said it on 2026-12-24:

> "I hear you, develop and editing are super important, and if anything we should go harder on it. but I
> view it as equally important to everything that comes before. so both need up leveling. consider all the
> bespoke experiments you've been doing per subject. I don't think that will ever stop -- the engine can
> never be perfect for every subject. there is no global minimum, it's all just a bunch of local minima and
> the tooling should support making those minima as deep as possible. and like I mentioned, the
> experimentation and subject specific fixes can accrue naturally to be promoted into core tools and engine
> features."

So this is the claim: **an animal may need its own best merge. Finding it must be quick, honest and kept,
and what wins on every animal must become the engine's.** Today it is honest. It is not quick, and it is
hardly kept.

**One mix, three animals.** The same three switches were tried on three beetles. The best result on all
three carries the same mix. So it is a candidate for everybody, and not three local minima. On the black
one, dozens of fine hairs came back from under a flat dark film. On the green scarab the legs lost their
holes and purple stains. On the Cyphogastra the skin's grain came back, but that picture is only for
looking: the check on the processor is still owed. (`qf-c27`; MEASURED, and seen on crops.)

**What did differ from animal to animal** (VERIFIED in the records named).

- *One rule, two animals.* A rule for the light of white flakes mended dark holes in the green scarab's
  brightest places: three of them held 65 to 88 % of the captured light, and 97 to 109 % with it. On the
  dragonfly it pushed 19 of the 23 brightest places under 90 %; without it none was. So it was refused
  for everybody, and the scarab lost it too. (`qf-flakeline`)
- *One cure, two results.* The haze rule brought the Cyphogastra's grain back. It left several of the
  black beetle's flat green patches. (`qf-c27`)
- *The capture.* The black beetle: 2.5 s, short exposures of 1/3 and 1/30 s. The Cyphogastra, in harsher
  light: 1.6 s, 0.4 and 1/15 s. (`qf-sternocera`, `qf-c27`)
- *The look.* The black beetle's look turned the Cyphogastra's rose mirrors to pale plaster. That animal
  needed a new rule for colour, and small grains at full strength. (its record, on its branch)

**So the evidence is uneven.** That each animal needs its own *development* is well shown. That it needs
its own *merge* rests mainly on one refused rule, and nobody has chosen between finished pictures of it.
What would show it: an animal whose best mix is not the others' mix, picked blind from finished pictures.

**The grain is in the frames.** Two of three agents, each developing an animal, ran into flat patches
with straight edges in the merge. A lane now asks where they come from. At twelve places out of twelve,
chosen for their faults on two animals, the single planes hold the fine grain and the merge loses part of
it. That is good news: a better merge might win it back without a new capture (ARGUED; none has yet).
(`qf-pitfloor`, its table `kept.txt`; MEASURED there, not reviewed.)

![The same glints in seven renders](../../experiments/agent-develop-2026-12-24/scarab/pictures/renders-3x.png)

*Four places of the green scarab in seven renders of one capture, three times enlarged. In the first and
third columns the glints are fat and soft, because the glint layer was off. An agent developed a whole
picture from the first column, and nothing in its folder said what it was.*

## 2. What the count says

MEASURED by a script that sorts files by their own words: sizes, not exact counts. About half of 1,626
script files were bench and not problem. Of 51 lanes, 41 had their own driver to run a render safely, 40
their own comparer, 37 their own crop sheet. About a dozen opened up the merge with patches of their own.

**Shared tools lay in the drawer, and nobody opened it.** The project has had a script that renders two
arms with a control, and one that cuts crops, for weeks and months. No lane of the round names either. A
new tool must be the shortest way to the answer, or it joins them. So each piece here takes over the job
of a file that a lane is using *that day* (ARGUED).

## 3. The pieces

Eight needs come back in the count ([which need, which
piece](../../experiments/agent-toolbox-3/bench/README.md)). **Three primitives and two instruments cover
them.** The primitives are `window`, `fold` and `look`; the instruments, `referee` and `made`, work on a
window. `fold` and `look` are Part one's own, grown a little. Numbers in the code are examples.

They are plain Python calls that hand back plain arrays, and an agent may use the arrays alone. **One
address for a place, everywhere:** `x, y` in pixels of the full-size picture, *upright*, as you see it.
The file on disk lies on its side, half of the merge works at half size, and the finished picture is
scaled by a hair (0.9905 in one case). One agent, converting by hand, typed an outline 250 pixels off.
Here `w.where(i, j)` gives the address back.

### `window`: open one place of a stack
```python
w = window('cyphogastra', at=(3168, 6575), size=800)
w.planes      # (plane, 12, h, w): light of each plane, laid in its place, in the sensor's units
w.noise       # how much of it may be noise
w.shots       # the untouched sensor points under this place, shot by shot
```
*Answers:* is this mark in the frames, or did the program make it? At least thirteen lanes asked that.
*Exists today:* the engine already merges a chosen rectangle of the full picture: `--cover crop` does it
on card and processor (`PyramidDomain`, VERIFIED), and both can merge planes handed to them.
`qf-pitfloor` has a script for one place; `w.shots` exists only as some ten lanes' own readers.
*Cost:* one whole render, about 50 s, to fill it. 28 MB a plane for 1,536 px square (MEASURED,
`engine-ports`), so 9 GB for 2,000 px and 181 planes (DERIVED). To show 800 px truly it must be about
2,000 wide, since the coarse scales look far to the side. It adds that border by itself, and puts its
corner on a multiple of 256 px, or even its middle is wrong.
*The engine must give:* its own cropped merge with a chosen rectangle, off unless asked for. Beside the
planes it must keep **six things of the whole render**: (1) the placement, with the scale of the finished
picture; (2) each plane's noise, for each size of detail; (3) what the averaging gate decided, since with
a gate of its own single places were up to 81 DN off (a DN is one step of the sensor); (4) that corner,
since 2 px of the merge beside it the middle was 21 DN off; (5) all eight sizes of detail, so a side of
at least about 1,800 px (DERIVED); (6) the same pieces and halves as the whole fold, and the plans for
the four shots and the short exposures.

A kept window is a cache, so its key holds the program's fingerprint (rule 52). *Later*, a fill without a
whole render: the restoration already gathers chosen rows and columns that way, and a switch compares
them bit for bit. It needs files read whole once before.

### `fold`: merge it again, by any recipe
```python
a = fold(w, 'installed')
b = fold(w, recipe)                       # a subject's own file, section 4
c = fold(w, recipe, without='clamp')      # one stage off
d = fold(w, recipe, on='both')            # card and processor, and are they equal?
e = fold(w, recipe, planes='even')        # planes left out, or one half
f = fold(w, [r1, r2, r3])                 # many arms, one sheet
b.light, b.winner, b.sure                 # the picture; which plane, scale by scale; how sure
fold('cyphogastra', recipe)               # no window: the whole stack, locked, named and kept
```
*Answers:* which stage makes it, which plane won, and what another rule would give.
*Exists:* the merge itself, and on main a switch for most stages that `without` would name. `winner`
exists on main as a dump of the processor's fold (`STREHL_PYRAMID_WEIGHT_DUMP`), for whole pictures only;
the card keeps none. At least six lanes wrote the merge again in Python, and each had to show first how
far its copy was off.
*Cost:* 0.18 s on the card and 1.3 s on the processor for a region of 1,024 px, a quarter of what a true
window needs (MEASURED, [first toolbox](2026-12-agent-toolbox.md)). A whole render: 46 to 57 s.
*The engine must give:* that merge, callable on a window, with the winner written down.

**How exact is a window?** Two answers (MEASURED, first toolbox).

- *Card against processor, on the same window:* **equal to the bit.** 0 of 3,145,728 values differ.
- *A window against the whole render:* **near, and never to the bit.** 384 to 512 px from its edge, 99 of
  100 values lay within 0.03 DN on a beetle, 0.14 on a weevil, 1.3 on the dragonfly and 5.1 on a
  close-up. Nearer the edge it is wrong.

So a window is for looking and comparing. It is no proof of the master's bytes. **It may stand in for a
whole render** where the question is the merge's own arithmetic on given planes: one rule against
another, card against processor. **It may never stand in for:** the join of the short exposures, the
placement, each plane's noise, the checks of the four shots, the depth measure, the glint layer, the
restoration, tone, memory or time. It proposes. A finished picture decides.

### `referee`: let the capture judge
```python
e = fold(w, recipe, planes='even')        # the picture never sees the odd planes
referee(e, w, by='odd')                   # prints kept, moved, and what all planes averaged would read (about 0.3)
```
*Answers:* how much of the captured fine grain is still there? Two neighbouring planes are two separate
exposures. What both show is mostly the animal; dust and the sensor's own pattern are in both too.
*Moved* is the control: the same reading with the plane shifted aside, which should be near 0 and strays
by about 0.2. **It judges by planes the picture did not see.** Otherwise noise it shares with its judge
counts as grain. That alone does not stop a copy: a copied neighbour still reads about 1. The second
number below must. This judges the *rule*, on half the planes, and not the finished file.
*Exists:* a first form in `qf-pitfloor`, which still judges by planes that are in the picture. **Its
honest state:** by its own author, not reviewed, and only `kept.txt` is committed. The rest is reported
by the lane:

| Known input | Reads | So |
| --- | --- | --- |
| A copy of one plane | 1.00 | a mere copy gets full marks |
| The same, sharpened | 1.24 to 1.28 | **sharpening flatters it** |
| A false step of 30 % added, or false noise | about 1.00 | **it does not see what was added** |
| Slipped by 1 px; blurred by 1 px | 0.80 to 0.83; 0.72 to 0.77 | it needs the picture's own placement |
| All planes averaged; a flat fill | 0.29 to 0.35; 0.00 | so 0.5 is a poor picture |

The lane also withdrew its first "best possible" arm: the referee's own measure had picked it, and then
scored it. **A judge must never choose what it judges.**
*Four things it still lacks.* (1) A second number, against copies and added detail: how much of what the
picture shows is the shared grain (the lane's working form prints it), and does any one plane show this
light and this detail? [`lab.md`](agent-toolbox-2/lab.md), section 5, has a map for it. (2) An entry
test: the panel of 14 pictures made to cheat (`lab.md`, 4), where a banned merge that copies the sharpest
plane beat every judge the lanes use. (3) The answer *cannot judge*: near black, where two depths meet,
or where the two planes do not agree. One early table read -27,565. (4) The halves of the call above. And
it compares only masters of the same finish.

### `made`: a stack whose answer you know
```python
s = made(w, plant=hair(width=3, light=0.02), planes=near(88))
look(fold(s, recipe), beside=s.truth)
```
*Answers:* would I have seen it, if it were there? 37 lanes built some form of this. It is an edit of
`w.planes`, so the engine need give nothing more. Best is a hair or a speck planted in a *real* window:
made animals hid the real faults (`lab.md`, 10). *Exists:* four generators at least, among them
`qf-haze`'s and `qf-specks`', which plants into real RAW files. *Cost:* that of a fold.

### `look`: two results, one place, one light, one number
```python
look(b, at=(3168, 6575), beside=a)        # crops at full size and at four times; what moved, and where most
look(master_new, beside=master_old)       # equal? else: how many pixels, the worst, the twelve worst places
```
Part one's `look`, with a number. `at` takes a list of places, `outside=mask` limits the number,
`blind=True` shuffles the sides. *Exists:* 120 crop scripts and 245 comparers. *Cost:* instant for a
place; seconds for two whole pictures (ARGUED). It names what each side was made from, always. Three
times an old picture passed for a new one.

### What these five do not cover

About half of all the scripts, and rightly so: the counter of square glints, the finder of hot sites, the
measure of a colour rim. **Those are the subject's own question, and no tool should pretend to know it.**
Also left out: breaking the code on purpose, driving the desktop. **The rig is not left out.** When no
plane holds the grain, no merge can: the agent then asks for frames at that place, by Part one's `ask`.
Base time and short exposures belong to the animal too, and its recipe should say which served it.

## 4. A subject's recipe

**One file beside the photograph in the library, never in the capture folder, that holds everything its
picture was made from.** Today that knowledge lies in a driver script, a log, a record and somebody's
memory. An example, with some values made up:
```toml
# cyphogastra.recipe.toml, version 4
[stack]    planes = "all 181"      placement = "map 5b1c..."      frame = "upright, x y, full size"
[engine]   program = "be80bd67..."
[merge]    glint_ring = "layer"    haze = "relative-contrast"     strikes = "reject"
[merge.why]
haze     = "the grain beside the wing seam, x 3168 y 6575"
strikes  = "coloured points on the ground"
[fold]     program = "none"        # "legs.wgsl" would run; not yet with the haze rule
           inside  = "legs.png"    # one part of the animal; without it, the whole
[develop]  program = "lacquer.py"  numbers = { colour = 1.75, haze_left = 0.3 }
[[hand]]   what = "fill"    at = [2862, 1285]  hangs_on = "master"   why = "a crumb"
[[hand]]   what = "outline" file = "claw.json" hangs_on = "animal"   why = "darker than the ground"
[made]     master = "278be3d6..."  picture = "..."  drawn = "0.14 %"
[owed]     haze = "not checked on the processor with short exposures"
```
**An agent may write its own rule here**, for the whole animal or inside a mask. "On the legs, only
planes near the true depth may draw" would be three lines (never run):
```wgsl
fn vote(h: Here, w: f32, detail: f32) -> f32 {      // Part one's fold program: how much this plane counts
    return w * step(abs(f32(h.plane) - field(DEPTH, 0u, 0u, h.x, h.y)), 4.0);
}
```
A rule that climbs is written again as engine code, and must give the program's picture. Four more things
in the file are new.

1. **It names the switches, and it travels.** The desktop removes every inherited engine switch before it
   renders (VERIFIED, `crates/strehl-ui/src/jobs.rs`). So your own animal's best mix cannot reach your
   own desktop today. A recipe would be handed to the engine as a file, checked, and written into what
   comes out. How far it may reach was the owner's decision, at the end of section 5.
2. **Every choice has a place and a reason.** "Why" is an address that anyone can open with `look`.
3. **Every hand says what it hangs on: the animal, or the master.** An outline round a dark claw holds
   while the placement is the same. A filled crumb must be looked at when the merge changes, since the
   crumb may be gone or a new one may show.
4. **It carries its debts.** *Not cleared* stands in the file, and so on the picture.

**Running it again when the engine changes.** Two animals were run again on a better master (VERIFIED,
the addenda of the two records, on their branches).

| | Green scarab | Black jewel beetle |
| --- | --- | --- |
| Places, outlines, spots moved by hand | none | none |
| Numbers changed because the merge changed | none | **one**: the cure of the green patches, from 0.5 to 0 in one of three pictures |
| Changed for other reasons in the same run | none | five hand changes, for the pictures' own weak points |
| Judgements | **one**: a loose piece of red ground now passed for animal | 24 filled places and the outline looked at; nothing to do |
| What the better master mended by itself | the tip of a hind claw, one false fill, a yellow haze in the hollows | crescents nearly gone, fine scratches back |
| What was only handling | recipe copied by hand; log overwritten; frame moved by 3 rows and 1 column | a cure that now made dark blots, found by eye |

A rerun should do four things unasked: make the new picture in **the old frame**; list the hands that
hang on the master, each as a small before and after; try each cure *switched off* first, since the fault
may be gone; and show the twelve places that moved most.

**Undo and compare.** A recipe is text. An old version is never overwritten, and `look(v3, beside=v4)`
shows two of them. By rule 56 it lies in a file of its own, and an older Strehl must be able to ignore
it. It must never touch your saved Develop.

## 5. The ladder

A fix is born on one animal. **It climbs when other animals need it, and each rung costs more proof than
the last.** This is the one ladder of both parts.

| Rung | What it is | What must be shown | Who checks | What the agent says to you |
| --- | --- | --- | --- | --- |
| **1. A hand** | A fill, an outline, a cure at one place | Before and after at full size; the word *toned* or *drawn* | the agent | nothing; it is in the recipe |
| **2. A recipe line** | A switch, a number or a few lines of program for one animal | The place and the reason; `referee`; the worst places looked at | the agent | nothing beforehand; the finished picture, with this line on and off |
| **3. A switch in main** | Engine code, off | **Before the code is written:** the gain in a finished picture at your settings (rule 57), made by the recipe line. Then: off gives the same bytes; card and processor agree; a known input that shows it can fail; other animals, one of them unseen | machine for the bytes; an agent that did not write it for the rest | "It helped on three animals and harmed one. Here is the harm." |
| **4. On for everybody**, or chosen by the engine | A default | Finished pictures of many animals; time and peak memory, both folds, on a typical and a worst stack (rules 51, 53); harms known | the above, on a quiet PC | one question, one yes |
| **Gone**, from any rung | The switch is taken out, or the idea is refused as a default. If it was the best for one animal, its code stays within reach of that animal's recipe, as a program or a switch marked *refused for everybody* | The record keeps why | the next lane | nothing, or "this is why your scarab looked worse" |

**The recipes do the counting.** When the same line stands in the third animal's recipe, the agent need
not argue. It can say: three of your five beetles carry this line. So fixes would accrue without a
campaign (ARGUED). The mix of section 1 would be there now.

**What the agent never does alone:** make something a default; send anything out of the house; overwrite
your saved Develop or a published file (it saves its own beside them); call a picture finished that
carries a debt; delete frames that a check still needs. **And it need not ask** to try anything on its
own bench, where no capture and no rig is touched.

**What the real ladder looked like.** 18 choices became switches in this round: 2 are defaults now, 7
wait on main switched off, 9 did not get in ([table](../../experiments/agent-toolbox-3/bench/README.md)).

- **All the way up.** A switch mended violet patches in the green-gold scarab's white stripes, but the
  desktop throws switches away. So the next lane let the engine decide for each frame. The owner said
  yes, and it is on for everybody. (`qf-pinned-auto`; VERIFIED)
- **Strike rejection** took 61 marks on two animals: 60 were strikes, and the last was a scale with a
  strike's dent, now whole. It owes its timings, the processor's check, and a file that says it was on.
- **The haze rule** is in its third form. The second put false green patches on the next beetle. The
  third has a floor: 59 of 59 small real things kept their light, and 11 of 83 false blocks stay.
- **The ring** took square glints from 375 to 16 on eight stacks (its review: too low for soft ones). It
  misses one of its own limits on four of them.
- **Refused, and useful.** A rule for dark skin failed on the first unseen picture. Its problem was then
  solved *by a hand*: a Keep area that you draw. **Not everything should climb.**

**Where it sticks.** The dear debt is nearly always the same: the processor's fold of a whole four-shot
stack. It held 33 GB where that was read, and the memory watch stopped it in six records. On a region of
1,024 px, a quarter of a true window, it took 1.3 s. But:

- A window checks the merge, not what comes before or after it. The placement, each plane's noise, the
  four-shot checks, the short exposures and the glint layer have their own code on card and processor,
  and each needs its own check. **So a window cannot pay the haze rule's debt.**
- A long stack is folded in pieces, and a fault once hid there (Part one, section 10). So the window must
  hold *all* planes, in the same pieces. And the whole picture once, before a default.

### Decided: a recipe may use a switch that nobody has timed, for its own photograph only

**Decided by the owner on 2026-12-24: yes, as recommended below.** The question and both sides stay
here as the record.

A recipe that the desktop obeys puts switches that are off within reach of your installed Strehl. Rule 51
counts that as shipping, and forbids it before the timings are done.

- **For yes.** The picture is yours, and so is the wait. Timings need a quiet PC, and until then the best
  mix of three animals cannot reach your own desktop.
- **For no.** Rule 51 came from a real case: a feature shipped with only its pixels checked, and one
  render took 46 s instead of 4. An untimed switch may also fill the memory and take other work down. And
  once the exception is easy, the timings may never be done. These switches owe more than timings: the
  haze rule's processor check with short exposures is open too. So the picture must say *not cleared*,
  and not only *not timed*.
- **Recommended: yes, for its own photograph only.** The desktop shows that a recipe is at work, and its
  measured cost, or *not timed* until the first run has measured it. It is never a default and never a
  control. Rule 51 goes on binding every default and every control.

## 6. How the two halves meet

**The eye and the fields are the same on both sides.** `look`, the address of a place, `depth`, `planes`:
one set. An agent that finds a flat patch while it develops should be able to open the stack at that very
place, with the same coordinate. The two agents who met one could only write the place down.

**One program over the stack.** The recipe of section 4 has a `[merge]` part and a `[develop]` part in
one file, and Part one's `fold(light, vote, share)` sits between them. Today that prototype refuses the
haze rule and the processor's fold, so a recipe with both must be refused, in plain words.

**And they climb the same ladder.** The developing agents asked for:

| Asked for | By | Today | Its next rung |
| --- | --- | --- | --- |
| Pure colour first: a metal keeps its hue as it gets brighter | Cyphogastra's agent; a few lines of Python | rung 2 on one animal | the same lines on the green scarab and the weevil, then a control in Develop |
| An outline of the animal, soft hairs kept, as a file with points that can be moved | all three; the worst trouble of two | rung 1, three times over | one tool; three finished outlines are its test |
| A dust list: a place and a size; filled by light *and* hue; the mask kept by itself | all three | rung 1, 53 places typed on one animal | Part one's step 8 |

## 7. Build order

By what a running lane needs next. Times are guesses (ARGUED).

| | Piece | For whom, now | Size | It is done when |
| --- | --- | --- | --- | --- |
| **1** | **`window` and `fold` on it, by the engine's own cropped merge**, card and processor, with the six things carried over, the stages by name, and `winner` on the processor | `qf-pitfloor`: its own copy of the merge knows only some switches | a week; `winner` on the card and the fill without a render, a second one | Off gives today's bytes. The middle of a window equals the whole render before its last stages to 1.3 DN on the dragonfly and 5.1 on the close-up, at 99 % of values, 384 px from the edge. Card and processor: 0 values differ. A fault put back on purpose is caught, the lost sums among them |
| **2** | **The recipe file, and `fold(stack, recipe)`**: one shared driver that locks, watches memory, names and keeps | `qf-c27`, whose mixes stand in a script; and the three developing agents, who run again on each new master | days for the file and the driver, a week with the desktop, which the answer in section 5 now allows | From its file alone the scarab's last master comes back, every decoded pixel of master and picture. A run on another master names the one judgement that was needed, and no more than a handful beside it |
| **3** | **`referee`, with `look` beside it**: one sheet with both results, the sharp plane, and the numbers | whoever tests `qf-pitfloor`'s cure on `qf-c27`'s animals | days; half of it exists | It passes `lab.md`'s panel: no copy, no sharpened copy and no added detail wins. It says *cannot judge* where two depths meet. An agent finds planted faults with it, and the count is written down |

Then: `made`, by plants in real windows. The recipe in the desktop, if step 2 did not bring it. Last, a
page of which line stands in which recipe, and what each owes.

**Are the two running lanes making the right pieces? Yes, both.** `qf-pitfloor` still needs the engine's
own `winner`, the halves and *cannot judge* in its referee, and stacks of one shot a plane. `qf-c27`
keeps its mixes in its driver. Ask it for three recipe files: they would be the test for piece 2.

## 8. What does not work, and what is not known

- **A window is not a picture.** One differed from the render by about 13 % (`engine-ports`). It had left
  out the noise floor and the glint layer, among other things. The haze rule was tuned on crops of one
  beetle, and its false patches showed on the next. So rung 3 can never be reached on windows alone.
- **A deep minimum can be a trap.** Tune long enough on one beetle and any rule fits it. A recipe may do
  that; a default may not. So the ladder asks for an animal nobody has looked at.
- **The referee can be wrong in ways nobody has found yet.** It has been tried on two animals for a day.
- **Recipes will rot.** An engine change can shift what a number means. The file names its program and
  cannot run one that was deleted. Which old ones to keep is not answered.
- **Waiting is not cured.** In five lanes 666 of 1,106 minutes were spent waiting for the card with
  nothing running (MEASURED, `lab.md`). How much of that windows give back is not known.
- **Not new:** the first toolbox described a region that is folded again. It was not built.
- **Not shown:** that a window can be filled in seconds, or that these five are enough for a fresh agent.
  One should get the first three pieces and the pit floors, with no other help, and be watched.
