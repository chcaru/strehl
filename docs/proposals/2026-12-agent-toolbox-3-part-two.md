# Agent toolbox 3, part two: the bench before Develop

**Status:** Proposal. Nothing here is built as a tool. Two lanes are making first pieces of it by hand.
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

So this is the claim: **each animal gets its own best merge, and finding it must be quick, honest and
kept.** Today it is honest. It is not quick, and it is hardly kept. Three stories.

**One night, three animals.** The same three switches were tried on three beetles. On the black one,
dozens of fine hairs came back where a flat dark film had lain. On the green scarab the legs lost their
holes and purple stains. On the Cyphogastra the skin's grain came back beside the wing seam, but that
picture is only for looking: the check on the processor is still owed. And some flat green patches of the
black beetle stayed, whatever was switched. (`qf-c27`; MEASURED, and seen on crops.)

**The grain is in the frames.** Three agents, developing three animals, each ran into flat patches with
straight edges in the merge. A lane now asks where they come from. Its first finding: at twelve places out
of twelve, on two animals, the single planes hold the fine grain and the merge loses part of it. That is
good news: what is lost can be won back without a new capture. (`qf-pitfloor`, running; MEASURED there,
not reviewed.)

**A fix that climbed all the way.** The green-gold scarab had violet patches inside its white stripes. A
switch mended them. But the desktop throws such switches away before it renders, so the owner could not
use it. The next lane let the engine decide for each frame, by counting burnt photosites. The owner said
yes, and it has been on for everybody since candidate 22. One animal's fix became the engine's.
(`qf-pinned`, `qf-pinned-auto`; VERIFIED.)

![The same glints in seven renders](../../experiments/agent-develop-2026-12-24/scarab/pictures/renders-3x.png)

*Four places of the green scarab in seven renders of one capture, three times enlarged. Look at the first
row: in the first and third columns the glints are fat and soft, because the glint layer was off. An agent
developed a whole picture from the first column, and nothing in its folder said what it was.*

## 2. What the count says

MEASURED by a script that sorts files by their own words: sizes, not exact counts.

- Of 1,626 script files, 834 were bench and not problem: drivers, crop sheets, comparers, dumps, plants.
- 41 lanes of 51 had their own driver to run a render safely. 40 had their own comparer, 37 their own crop
  sheet, 37 their own planted or known input, and 30 their own way to lay single captured planes beside
  the picture.
- 18,714 lines are close copies of an older file in another lane.
- 13 lanes and 12 reviews opened up the merge. Seven switches that dump its inside were written for one
  question each, and stayed behind.

And one finding against tools of any kind. **Shared ones lay in the drawer, and nobody opened it.** Since
November the project has had a script that renders two arms with separate caches and a control, and since
August one that cuts crops. No lane of the round names either. A new tool that merely exists will be the
next one in that drawer. It must be the shortest way to the answer.

## 3. The pieces

Eight needs come back in the count. **Five words cover them.** Two are Part one's own, `fold` and `look`,
grown a little. Three are new: `window`, `referee`, `made`. (Numbers in the code are examples.)

| What a lane needs | Covered by |
| --- | --- |
| A small piece of a stack, rendered with any recipe | `window`, then `fold` |
| The placed planes as the merge sees them | `window`, field `planes` |
| What the merge chose, and how sure it was | `fold`, fields `took` and `trust` |
| One stage off, to see which stage makes a mark | `fold(..., without=...)` |
| The capture as judge of a picture | `referee` |
| A made stack with a known answer | `made` |
| Two results at one place and scale, with a number | `look(..., beside=...)` |
| "The same bytes when off", "both folds agree" | `look(..., beside=...)`, `fold(..., on='both')` |

They are plain Python calls that hand back plain arrays. An agent may ignore any of them and use the
arrays. **One address for a place, everywhere:** `x, y` in pixels of the full-size picture, *upright*, as
you see it. The file on disk lies on its side, half of the merge works at half size, and the finished
picture is scaled by a hair (0.9905 in one case). Today each lane converts by hand, and lanes have been
wrong by 250 pixels. Here every array carries its own way back: `w.where(i, j)` gives the address.

### `window`: open one place of a stack

```python
w = window('cyphogastra', at=(3168, 6575), size=800)
w.planes      # (plane, 12, h, w): light of each placed plane, in the sensor's units
w.noise       # how much of it may be noise
w.shots       # the untouched photosites under this place, shot by shot
```

*Answers:* is this mark in the frames, or did the program make it? Thirty lanes asked that.
*Exists today:* `qf-pitfloor`'s `scripts/window.py`, on a dump taken from the haze lane; the tap of
`engine-ports`. `w.shots` exists only as some ten lanes' own readers, `qf-flakeline/raws2.py` among them.
*Cost today:* one whole render, about 50 s, for four-shot stacks only. *Cost it could have:* reading the
rows of one region from 952 files took 5.0 and 5.7 s (MEASURED, [first
toolbox](2026-12-agent-toolbox.md)); placing them was never timed.
*Size:* 28 MB a plane for 1,536 px square (MEASURED, `engine-ports`). To show 800 px truly the window must
be about 2,000 wide, since the coarse scales look far to the side. It adds that border by itself.
*The engine must give:* the hook for good, off unless asked for, with a test that off changes nothing.
Later, a way to fill it without a whole render.

### `fold`: merge it again, by any recipe

```python
a = fold(w, 'installed')
b = fold(w, recipe)                       # a subject's own file, section 4
c = fold(w, recipe, without='clamp')      # one stage off
d = fold(w, recipe, on='both')            # card and processor, and are they equal?
b.light, b.took, b.trust                  # the picture; which plane, scale by scale; how sure
fold('cyphogastra', recipe)               # no window: the whole stack, locked, named and kept
```

*Answers:* which stage makes it, which plane won, and what another rule would give.
*Exists:* the merge itself. For a stage off, main already has a switch for the clamp, the glint layer, the
restoration, the site lift, the short exposures, the averaging gate and the colour smoothing. `without` is
a short list of plain names for them. `took` exists only in replays: at least six lanes wrote the merge
again in Python, and each had to show first how far its copy was off.
*Cost:* 0.18 s on the card and 1.3 s on the processor for a region of 1,024 px, **with no value of
3,145,728 different between the two** (MEASURED, first toolbox). 0.4 to 0.65 s for 1,536 px and 131 planes
(`engine-ports`). A whole render: 46 to 57 s with the placement known.
*The engine must give:* its own merge, callable on a window, that also writes down which plane it took.
Not a second one in Python.
*Its limit:* a window leaves out the glint layer and the restoration, and near its border it is wrong. It
**proposes**. A finished picture decides.

### `referee`: let the capture judge

```python
referee(b, w)       # kept 0.61, moved 0.02, other depth 0.01, nothing false found; or: cannot judge
```

*Answers:* how much of the captured fine grain is still in this picture? Two neighbouring planes are two
separate exposures. What both show is the animal, and what only one shows is noise.
*Exists:* `qf-pitfloor`'s `scripts/referee.py`, 144 lines, tried on known inputs first. A blur of 1 px
reads 0.72 to 0.77 and a flat fill 0.00 (MEASURED there).
*Cost:* it reads a few planes; not timed.
*Three things it still lacks.* (1) **It can be flattered.** A sharpened copy reads 1.24 to 1.28. So a
second number must stand beside the first: is there detail that no plane shows? (2) It rewards whoever
copies the sharpest plane outright, noise and all. This project banned such a merge, and it beat every
judge the lanes use ([`lab.md`](agent-toolbox-2/lab.md), section 4). That copy must be tried first, and
must not win. (3) It must be able to say *cannot judge*. In one early table the same measure read -27,565.

### `made`: a stack whose answer you know

```python
s = made(w, plant=hair(width=3, light=0.02), planes=near(88))
referee(fold(s, recipe), s)               # s also knows the truth
```

*Answers:* would I have seen it, if it were there? 37 lanes built some form of this.
*Exists:* four generators at least, in `qf-haze`, `qf-veilseam`, `qf-unionnoise` and `qf-specks`, which
plants into real RAW files. Best is a plant in a *real* window: made animals hid the real faults
(`lab.md`, 10).
*Cost:* that of a fold. *The engine must give:* nothing more.

### `look`: two results, one place, one light, one number

```python
look(b, at=(3168, 6575), beside=a)        # crops at full size and at four times; what moved, and where most
look(master_new, beside=master_old)       # equal? else: how many pixels, the worst, the twelve worst places
```

Part one's `look`, with a number. *Exists:* 120 crop scripts and 245 comparers. *Cost:* instant for a
place; seconds for two whole pictures (ARGUED). It names what each side was made from, always. Three times
an old picture passed for a new one.

### What these five do not cover

About half of all the scripts, and rightly so: the counter of square glints, the finder of hot sites, the
measure of a colour rim. **Those are the subject's own question, and no tool should pretend to know it.**
Also left out: breaking the code on purpose to test the tests, driving the desktop, the rig.

## 4. A subject's recipe

**One file beside the stack that holds everything its picture was made from.** Today that knowledge lies
in a driver script, a log, a record and somebody's memory. An example, with some values made up:

```toml
# cyphogastra.recipe.toml, version 4
[stack]    planes = "all 181"      placement = "map 5b1c..."      frame = "upright, x y, full size"
[engine]   program = "be80bd67..."
[merge]    glint_ring = "layer"    haze = "relative-contrast"     strikes = "reject"
[merge.why]
haze     = "the grain beside the wing seam, x 3168 y 6575"
strikes  = "coloured points on the ground"
[fold]     program = "none"                    # Part one's light, vote, share go here
[develop]  program = "lacquer.py"  numbers = { colour = 1.75, haze_left = 0.3 }
[[hand]]   what = "fill"    at = [2862, 1285]  hangs_on = "master"   why = "a crumb"
[[hand]]   what = "outline" file = "claw.json" hangs_on = "animal"   why = "darker than the ground"
[made]     master = "278be3d6..."  picture = "..."  drawn = "0.14 %"
[owed]     haze = "not checked on the processor with short exposures"
```

Four things in it are new.



1. **It names the switches, and it travels.** The desktop removes every inherited engine switch before it
   renders (VERIFIED, `crates/strehl-ui/src/jobs.rs`). So your own animal's best mix cannot reach your own
   desktop today. A recipe would be handed to the engine as a file, checked, and written into what comes
   out.
2. **Every choice has a place and a reason.** "Why" is an address that anyone can open with `look`.
3. **Every hand says what it hangs on: the animal, or the master.** The scarab's agent wrote such a list
   for itself, and it was used the same night. An outline round a dark claw holds for ever. A filled crumb
   must be looked at when the merge changes, since the crumb may be gone or a new one may show.
4. **It carries its debts.** *Not cleared* stands in the file, and so on the picture. Today it stands in
   three records, in bold.

**Running it again when the engine changes.** Two animals were run again on a better master (VERIFIED, the
addenda of the two records, on their branches).

| | Green scarab | Black jewel beetle |
| --- | --- | --- |
| Places, outlines, spots moved by hand | none | none |
| Numbers changed because the merge changed | none | **one**: the cure of the green patches, from 0.5 to 0 in one of three pictures |
| Judgements | **one**: a loose piece of red ground now passed for animal | 24 filled places and the outline looked at; nothing to do |
| What the better master mended by itself | the tip of a hind claw, one false fill, a yellow haze in the hollows | crescents nearly gone, fine scratches back |
| What was only handling | recipe copied by hand; log overwritten; frame moved by 3 rows and 1 column, so a comparer had to be written | a cure that now made dark blots, found by eye |

A rerun should do four things unasked: make the new picture in **the old frame**; list the hands that hang
on the master, each as a small before and after; try each cure *switched off* first, since the fault may
be gone; and show the twelve places that moved most.

**Undo and compare.** A recipe is text. An old version is never overwritten, and `look(v3, beside=v4)`
shows two of them. If the program that made a version is gone, the file says so. By rule 56 it lies in a
file of its own, and an older Strehl must be able to ignore it. It must never touch your saved Develop.

## 5. The ladder

A fix is born on one animal. **It climbs when other animals need it, and each rung costs more proof than
the last.**

| Rung | What it is | What must be shown | Who checks | What the agent says to you |
| --- | --- | --- | --- | --- |
| **1. A hand** | A fill, an outline, a cure at one place | Before and after at full size; the word *toned* or *drawn* | the agent | nothing; it is in the recipe |
| **2. A recipe line** | A switch, a number or a few lines of program for one animal | The place and the reason; `referee`; the worst places looked at | the agent | "This brings the hairs back. Keep it?" |
| **3. A switch in main** | Engine code, off | Off gives the same bytes; card and processor agree; a known input that shows it can fail; other animals | machine for the bytes; an agent that did not write it for the rest | "It helped on three animals and harmed one. Here is the harm." |
| **4. On for everybody**, or chosen by the engine | A default | Finished pictures at your settings (rule 57); time and memory on a typical and a worst stack (rule 51); harms known | the above, on a quiet PC | one question, one yes |
| **Gone**, from any rung | The switch is taken out, or the idea is refused | The record keeps why | the next lane | nothing, or "this is why your scarab looked worse" |

**The recipes do the counting.** When the same line stands in the third animal's recipe, the agent need
not argue. It can say: three of your five beetles carry this line. So fixes would accrue without a
campaign (ARGUED). Three animals of one night carry the ring now.

**What the agent never does alone:** make something a default; send anything out of the house; change your
saved Develop or a published file; call a picture finished that carries a debt; delete frames that a check
still needs. **And it need not ask** to try anything on its own bench, where no capture and no rig is
touched.

**What the real ladder looked like.** 18 choices became switches in this round: 2 are defaults now, 7 wait
on main switched off, 9 did not get in ([the table](../../experiments/agent-toolbox-3/bench/README.md)).

- **Strike rejection** waited behind its switch with a good review. Two animals then needed it in one
  night. It took 61 marks: 60 were strikes, and the last was a scale with a strike's dent, now whole. It
  owes its timings and the processor's check, and nothing else.
- **The haze rule** needed three rounds. The first form was refused. The second worked, and put false
  green patches on the next beetle. The third has a floor under it, and 59 of 59 small real things kept
  their light.
- **The ring** took square glints from 375 to 16 on eight stacks. It misses one of its own limits on four
  of them.
- **Refused, and useful.** A rule for the brightness of white flakes helped one scarab and darkened the
  dragonfly's brightest places. A rule for dark skin fitted its own pictures and failed on the first
  unseen one. Its problem was then solved *by a hand*: a Keep area that you draw. **Not everything should
  climb.**

**Where it sticks.** Look at the debts of the seven that wait. The dear one is nearly always the same: the
processor's fold of a whole four-shot stack. It held 33 GB where that was read, and the memory watch
stopped it in six records. **On a region of 1,024 px it took 1.3 s.** Three warnings belong to that hope:

- A window checks the merge, not what comes before it. The short exposures are joined earlier, by separate
  code on card and processor, and need the same check on the same rows.
- A long stack is folded in pieces. A fault once hid exactly there, and a small window missed it (Part
  one, section 10). So the window must hold *all* planes and be cut into the same pieces.
- Whether such a check may stand in for the whole picture is for the owner to decide. I would ask for many
  windows, and the whole picture once before a default.

## 6. How the two halves meet

**The eye and the fields are the same on both sides.** `look`, the address of a place, `depth`, `planes`:
one set. An agent that finds a flat patch while it develops should be able to open the stack at that very
place, without a new tool and without a new coordinate. The three agents could only write the place down.

**One program over the stack.** The recipe of section 4 has a `[merge]` part and a `[develop]` part in one
file, and Part one's `fold(light, vote, share)` sits between them. The order matters: a fault mended in
the merge needs no cure in Develop.

**And they climb the same ladder.** The developing agents asked for things that are no merge switches.

| Asked for | By | Today | Its next rung |
| --- | --- | --- | --- |
| Pure colour first: a metal keeps its hue as it gets brighter | Cyphogastra's agent; a few lines of Python | rung 2 on one animal | the same lines on the green scarab and the weevil, then a control in Develop |
| An outline of the animal, soft hairs kept, as a file with points that can be moved | all three; the worst trouble of two | rung 1, three times over | one tool; three finished outlines are its test |
| A dust list: a place and a size; filled by light *and* hue; the mask kept by itself | all three | rung 1, 53 places typed on one animal | Part one's step 8 |
| Keep and Black areas; an upright plate | earlier lanes | **on main** | done: hands that became tools |

## 7. Build order

By what a running lane needs next. Times are guesses (ARGUED).

| | Piece | For whom, now | Size | It is done when |
| --- | --- | --- | --- | --- |
| **1** | **`window` and `fold` on it, by the engine's own merge**, card and processor, with `took` and the stages by name. The dump's hook goes in for good, off | `qf-pitfloor`: its own copy of the merge knows only some switches. Then `qf-c27`: it opens a way to the check that the haze rule owes on the Cyphogastra | a week | Off gives today's bytes. The middle of a window equals the whole render before its last stages, within the borders that the first toolbox measured. Card and processor: 0 values differ. A fault put back on purpose is caught, the lost sums among them |
| **2** | **The recipe file, and `fold(stack, recipe)`**: one shared driver that locks, watches memory, names and keeps | `qf-c27`, whose mixes stand in a script; and the three developing agents, who run again on each new master | days for the file and the driver, a week with the desktop | From its file alone the scarab's last master comes back, hash and all. A run on another master names the one judgement that was needed, and no more than a handful beside it |
| **3** | **`referee`, with `look` beside it**: one sheet with both results, the sharp plane, and the numbers | whoever tests `qf-pitfloor`'s cure on `qf-c27`'s animals | days; half of it exists | A copy of the sharpest plane, noise and all, does not win. A sharpened copy is named as such. It says *cannot judge* where two depths meet. An agent finds planted faults with it, and the count is written down |

Then: `made`, by plants in real windows. The recipe in the desktop, if step 2 did not bring it. A window
filled straight from the RAW files, once somebody has timed the placing. Last, a page of which line stands
in which recipe, and what each owes.

**Are the two running lanes making the right pieces? Yes, both.**

- **`qf-pitfloor`: the right pieces, in the right order.** It took a dump out of a closed lane's folder
  and wrote down how anybody can use it. Its seven suspects, listed before any test, are almost exactly
  the list that `without` needs. Four changes are wanted: the hook as a small patch that stays, and not
  one that a script writes in and takes out; `took` from the engine's merge; the copy trap and *cannot
  judge* in the referee; and stacks of one shot a plane, which it does not open.
- **`qf-c27`: right, and one step short.** It shows that the mixes are worth having. But they stand in its
  driver as Python, and the arms *all four switches* and *the haze rule alone* are missing. Ask it to
  leave three recipe files behind. They would be the test for piece 2.

**How a tool stays out of the drawer.** Three habits (ARGUED). A lane's brief begins with the call to try
first. A lane that must copy a shared script says in one line why; that line is the next change to the
script. And each piece takes over the job of a file that a lane is using *that day*.

## 8. What does not work, and what is not known

- **A window is not a picture.** One differed from the render by 13 % rms (`engine-ports`). It had left
  out the noise floor, the restoration and the glint layer. The haze rule was tuned on crops of one
  beetle, and its false patches showed on the next. So rung 3 can never be reached on windows alone.
- **A deep minimum can be a trap.** Tune long enough on one beetle and any rule fits it. The dark-skin
  rule was set with all its pictures in view, and failed on the next. A recipe may do that; a default may
  not. So the ladder asks for an animal nobody has looked at.
- **The referee can be wrong in ways nobody has found yet.** It has been tried on two animals for a day.
- **Recipes will rot.** An engine change can shift what a number means. The file knows its program's name
  and cannot run a program that was deleted. Which old ones to keep is not answered.
- **Waiting is not cured.** In five lanes 666 of 1,106 minutes were spent waiting for the card with
  nothing running (MEASURED, `lab.md`). Windows cut the need for whole renders. How much of that time
  comes back is not known. Part of it was the PC kept free for its owner.
- **Two earlier proposals had much of this.** The [first toolbox](2026-12-agent-toolbox.md) described a
  region that is folded again, with times and borders. It was not built, and lanes went on writing their
  own. New are the count, the recipe, and running lanes that need a piece.
- **Not shown:** that a window can be filled in seconds, or that five words are enough for a fresh agent.
  One should get the first three pieces and the pit floors, with no other help, and be watched.
