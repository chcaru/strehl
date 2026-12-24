# The substrate: a stack that keeps its options open

**Status:** Investigation. Nothing here is built. Not reviewed.
**Date:** 2026-12-23. **Lane:** `tb2-substrate`, topic 1 of the second design round.
**Probes:** `experiments/agent-toolbox-2/substrate/` (programs, tables, commands).

Labels: MEASURED, VERIFIED (read in code or a source), DERIVED, ARGUED, UNVERIFIED. Each idea is NEW
(nothing found in the search of section 9), ADAPTED or KNOWN.

**px** is a pixel of the finished picture. A **merge px** is 2 px wide. **DN** is the sensor's own number.
A **plane** is one focus position. The **fold** is the merge: seven levels of detail and a base; at every
place of every level each plane gets a **weight** from its **evidence** (local detail over noise).
*Off* means: over 1 DN and over 1 % away from the truth it is compared with.

## 1. The idea in short

Today a render reads every plane, decides, and throws away what it decided from. Every later question then
costs a render. The first proposal keeps a region's planes instead. That is large, and only for a region.

The proposal here: **the fold keeps, at every place, every plane that some sensible rule could still
elect, and nothing else.** The finished picture is then one answer read from that file. Other answers are
read from the same file, for the whole picture, without the raws and without the engine.

What the probes say, on one stack of 131 planes with hard glints (MEASURED, four green sites, before
restoration):

- The kept part is about 10 entries for each merge px, where all planes over the gate are 45.
- A contrast floor moves 34 % of that picture. Decided from the kept part, 0.002 % is off.
- **The haze rule is reproduced as well.** Another lane built that rule into the engine, with three kernels on
  the device. It reads a number on which no plane was chosen for keeping. It moves 40 % of the picture; from
  the kept part 0.07 % is off.
- The obvious way, keeping the eight best planes, takes the same room and gets 18 % of the picture wrong
  for the contrast floor. That was the first design. The probe killed it.
- Packed, a whole picture is about 1.1 GB for the four green sites, and about 2 GB for all twelve
  (DERIVED).

So a question about a rule moves from "a lane, a build and a device lock" to "a script and about a second".

## 2. What was measured

Input: the per-plane dump which the review of the haze rule made. Two rectangles. **Hard** is 1,792 x 1,408
merge px with glints far out of focus. **Calm** is 1,024 x 1,024. The probe uses the engine's own pyramid
operators from `strehl-core`.

**Is the probe the engine?** Its default equals the device's own planes within 0.31 DN on 99 % of the hard
rectangle; 0.02 % is off. With the device's planes moved by one place 79 % is off, as it must be. At six
known places its default equals the review's figures to 0.1 DN, and its haze rule equals the review's exact
form to 0.1 DN at four of them and to 3 DN at the other two (MEASURED).

### The kept part

Plane *a* is dropped when another plane at that place has at least three times its evidence **and** at
least its contrast. Under any rule that never prefers less evidence or less contrast, *a* could then count
for at most 3 to the power -p of that plane, and p is 8 at the fine levels. From level 4 on every plane is
kept, since there are few places. In databases the set without a margin is called a skyline. The margin is
what makes it hold for sums, where many small weights count together.

Share of the picture that is off when a rule is decided from what was kept, as computed (MEASURED):

| Rule | It moves, hard | 8 best planes | Front, margin 3 | Margin 4 | It moves, calm | Front, margin 3 |
| --- | --- | --- | --- | --- | --- | --- |
| today's | | 0 % (a) | 0.004 % | 0.001 % | | 0.001 % |
| contrast floor of 4 to 8 % | 34 % | **18 %** | **0.002 %** | 0.001 % | 12 % | 0.002 % |
| haze rule of another lane (b) | 40 % | not run | **0.073 %** | 0.024 % | 9 % | 0.001 % |
| planes 0 to 62 count for nothing | 17 % | 6.3 % | 0.37 % | 0.22 % | 0.7 % | 0.003 % |
| exponent 10 at every level | 28 % | 2.5 % | 0.78 % | 0.52 % | 4 % | 0.04 % |
| exponent halved | 39 % | 14 % | 1.7 % | 0.19 % | 35 % | 0.23 % |
| dark planes preferred, a bad rule | 34 % | 11 % | 1.8 % | 0.97 % | 29 % | 1.3 % |
| entries for each merge px | 45 (all) | 11.3 | 10.1 | 11.9 | 36 (all) | 8.8 |

(a) By construction: the rest is kept as one sum. The same can be done for the front.
(b) It needs one more number a place, the greatest fine evidence of any plane. A fold can keep that.

**Where it must fail, it fails.** A rule that prefers dark planes breaks the promise, and is the worst row.
With light as a third axis that row falls to 0.05 %, at 15.5 entries. The largest single errors stay large:
208 DN at one place under the haze rule. At one of the known places the answer is 411 for 423.

### As a file

- **A byte is too little for evidence.** Its error, an eighth of an octave, is multiplied by the exponent. With
  the coarse coefficients of the next line, 99 % of the calm picture was within 6.3 DN; with two bytes for the
  evidence within 3.6 (MEASURED).
- **Coefficients in steps of half their noise are too coarse:** 7 to 12 % off. In steps of an eighth, today's
  rule is 0.03 % off, the haze rule 0.7 %, the contrast floor 0.5 %. Finer steps do not help those two: the
  rest comes from contrast in one byte (ARGUED; its two bytes are not tried).
- **Size at steps of an eighth:** hard 144 bytes a merge px plain and 71 packed; calm 128 and 61. For
  15 million merge px that is 0.9 to 1.1 GB, four sites (MEASURED on the rectangles, DERIVED for the whole).
  All twelve sites: about 2 GB (DERIVED). Zstandard level 3 in blocks of 4 MB; random bytes do not pack.
- The first proposal's region cache is 28 bytes for each merge px **and plane**: 3,700 bytes a merge px here.
  The front with all twelve sites is about 290 plain (DERIVED).

### Time

The PC was shared, so these are for orientation. One rule over 158,000 places of 131 planes took 84 ms on
8 threads, 245 million plane visits a second (MEASURED). A view of one million merge px has 10 million
entries: about 40 ms. The whole picture has 150 million: about 0.6 s, and then the levels are joined
(DERIVED). No device and no lock are needed. The cost of making the front **inside** the fold is unknown.

### Receipts

The finished value of a place is a sum over planes and levels. The transpose of the last step tells how much
each coefficient counts. So each plane's part can be given in DN, and the parts add up. At nine places they
did, to 0.001 DN (MEASURED). The transposes of seven places took 43 ms. The parts then need the planes'
coefficients: today a pass over the dump, with the front a read of a few thousand entries (DERIVED).

**The first receipts found something.** Seven places beside glints on the hard rectangle, mean of 9 x 9:

| Place, px | The fold's sum | After the clamp | Least captured | What it says |
| --- | --- | --- | --- | --- |
| 4431, 3248 | -106 | 24 | 24 | planes 50 to 79 give -380, planes 110 to 119 +193 |
| 4431, 3280 | -593 | 26 | 26 | planes 70 to 79 alone give -511 |
| 4655, 1776 | -24 | 15 | 15 | level 6 -630, base +676 |
| 6559, 3552 | -27 | 8 | 8 | planes 20 to 39 give -55 |
| 5775, 2576 | 27 | 67 | 25 | the clamp lifts part of the 81 merge px |
| 4239, 3088 | 15 | 22 | 18 | the same, less |
| 6350, 3750 | 131 | 131 | 27 | no clamp; planes 10 to 29 add +58 of false light |

At the first four places **today's picture is about right only because the clamp catches a sum below
zero**. The planes with a glint out of focus push the sum down, and the least captured value stops it. The
haze rule changes the weights on some levels, the sum rises (to 423 DN at the first place), and false
light shows. The lane wrote of its new patch that most of it is an older fault that the rule uncovers. The
receipt shows the fault, its planes, its levels and its size in DN (MEASURED; the reading of the cause is
ARGUED). The first proposal counts how often the clamp decides (17 to 54 % of green values). It does not
say how far the fold was off when it did. That distance is a free fault map, and no map in the product
shows it.

A second finding. At 6350, 3750 one plane has both the greatest evidence and the greatest contrast on
level 2, and that plane has the right light, 43 DN. The level's own weighted light is 332 DN. Plane 99 has
13 % of the weight. Planes 22 and 23 have a fiftieth of its fine evidence, but 10 and 11 % of the weight
each, and they have many neighbours (the review's table). **The best witness is outvoted by a crowd.** In
the hard rectangle 5.6 % of the places where evidence and contrast agree on the plane still finish over
half off in light (MEASURED on level 2; how much is the crowd, how much the other levels and how much the
clamp is not split). A receipt should therefore show the **number of votes**, not only the winner.

## 3. The ideas

### S1. The undecided master (NEW)

Beside each master lies its front: `<result>.undecided`. Contents for each level and place: which planes;
for each its evidence, contrast, light and fine evidence; its coefficients; and for each place today's
totals, the plain mean, the two clamp bounds, the greatest fine evidence, the noise.

Rules for using it:

- It answers for a **named family** of rules: evidence up is never worse, contrast up is never worse.
- Each answer carries what it cannot know. A dropped plane weighs at most 3 to the power -p of the plane that
  beat it. With the number of dropped planes, one more byte a place, that bounds everything missing. A place
  where the bound is too wide is marked and refolded from the planes. (Not tested in this form.)
- It is **never read by a render**. A picture that ships is folded by the engine. The front finds the rule;
  the engine makes the picture. So no error of the front can enter a master.

A strict reading of AGENTS.md ("never materialize an aligned-frame volume") forbids this file. It holds 6 %
of the volume's entries, and no stage of the merge consumes it. I think the rule's reasons do not reach it,
but the root must say so before anyone builds it.

Where it touches the engine: a new part of `BandMerge` beside `FoldTotalsMut` (`pyramid.rs`); one more
kernel after `accum` in `fold.wgsl`; `finish_plan` for the bounds. Adding planes one at a time gives the
same front as knowing them all, since the test for dropping is transitive (DERIVED).

### S2. The receipt that adds up (ADAPTED: attribution in neural networks; how-provenance in databases)

`explain(place)` returns rows that sum to the pixel: planes, levels, the plain mean's part, **what the
clamp added and which bound held**, what restoration added, what develop added. Each row can be opened.
The desktop has a provenance column already (`region-provenance.rs`). It says which records exist about a
region. It cannot say how much each plane gave.

New here is the use as a test. A row that is large and cancelled by another large row is a fault waiting for
a rule change. "Small result from large opposite parts" can be hunted over a whole picture without knowing
what is right.

### S3. The rule from one example, with its bill (ADAPTED: complaint-driven repair of queries; NEW here)

The human points at a place and at the plane that shows it right. The substrate looks for the smallest
change in a named family that gives the place to that plane. It answers with the change **and its bill**:
everything else in this picture, and in every other kept stack, that the same change would move.

Probe, contrast floors only, level 2 only: a floor was found at all seven places, from 1 % to 12 %. For
6350, 3750 a floor of 1.5 % is enough. Its bill: 22 % of all places move by over a tenth, 3,565 of them
firm, and 3,553 of those move towards their sharpest plane (MEASURED). *That last count flatters the floor:
both it and the judge like contrast.* A bill needs a judge that the rule does not feed.

What it changes: the first proposal repairs places. This turns a repair into a hypothesis about the engine,
tested in the same minute. If the bill is good, it is a candidate for the gates. If it is bad, it stays a
local repair. The human decided one thing, at one place, by eye.

### S4. Every past stack answers (NEW as a way of working)

Undecided masters of 50 stacks are about 100 GB (DERIVED). A candidate rule is then tried on **all** past
subjects in about a minute of computing, plus reading (DERIVED). Raws can stay on a cold disk.

With it go **standing questions**: a place, the plane or light that is right, the tolerance, who said so and
why. Each repair, each complaint and each accepted crop leaves one. A rule is asked all of them before a
lane is opened. Today these places live in the text of review notes: the seven places above were typed from
one. A lane would start from "this rule breaks 3 of 212 places, here they are".

This is also what a community can share without sharing a capture: a small undecided region and its
question. It is still part of someone's picture, so it leaves the PC only by its owner's act.

### S5. Votes, cancellation and distance to the clamp as hunting maps (NEW as measures; partly tested)

Three maps that cost nothing extra once S1 exists: how many planes share the weight, how large the
opposite parts are, and how far the sum was outside the clamp. Only a cousin of the first was tested. I
ranked level 2 places by the range of light on the front, the **fan**. Judge: finished light over half off
from the most contrasty plane.

| Ranked by | Hard: wrong in the first 1 % | Hard: area | Calm: wrong in the first 1 % | Calm: area |
| --- | --- | --- | --- | --- |
| the fan | **44 %** | 0.64 | **33 %** | 0.90 |
| brightest over darkest of all planes | 18 % | **0.76** | 20 % | **0.95** |
| the fan of another place (control) | 5.5 % | 0.50 | 0.4 % | 0.55 |
| wrong places among all | 5.6 % | | 0.6 % | |

So the fan is a good first page for a hunt and a poor full list; the plain ratio is the reverse. The judge
shares its contrast number with the fan, which favours it. **The fan is no error bar:** the finished light
lies outside it, a tenth allowed, at 45 % of the hard places. I had hoped it would be one.

### S6. Edit by writing memory (ADAPTED: copy-on-write maps; NEW as an edit format)

The picture, the front and the maps are open to any program as named, read-only memory. An agent asks for a
private view and writes into it with its own code: numpy, torch, Rust, anything. No tool has to exist first.
The substrate compares the view with the original. **The difference is the edit**: a mask and values, with
the receipt of what was there, shown for review and undone by leaving it out.

Probe with 1 GB: both views open in 0.1 ms; reading one value 1.7 us against 31 us for a question through a
pipe; the mean of 1,024 x 1,024 values 2.3 ms; an edit of 512 x 512 values 2.6 ms; finding it again in the
whole gigabyte 0.58 s, exactly the 1,024 pages written, and the holder's memory unchanged (MEASURED). The
search should be told the region or ask the system for written pages; 0.58 s is too slow for a brush.

Two conditions. The substrate never changes a published block; each revision is a new name, or an open view
would change under its user. And an edit of values has no reason attached: it repeats on this master only. A
rule (S3) survives a new render. The agent should be asked for a rule first and for values second.

### S7. What has never been looked at (ADAPTED: viewing trails in digital pathology; NEW for edits)

The viewer knows which part was on screen, at what zoom, for how long (`viewer.rs`, `display_mapping`). From
that comes one honest number for each change of the agent: **seen at native size, or not**. The review list
puts changes nobody has seen first. An export can say "3 changes not seen". It never blocks.

The same trace is an input. Where the human lingers, flips between two versions or returns, the agent asks
the substrate first, so the answer is there before the question. The agent in turn points with a **place**,
not a sentence: place, level, planes. The desktop goes there and holds the plane beside the photograph,
which `RowAction::HoldPlane` does already. The trace stays on the PC, in memory, and is off with one switch.

I would not track eyes. The screen says enough, and a camera on the owner is a cost.

### S8. Keys by what a stage was given, and a sample that checks them (ADAPTED: build systems; NEW the sample)

Rule 52 keys a cache on the hash of the running program. That is right for renders. For questions it makes
every front worthless at every build, and S4 impossible. Proposal: a front is keyed on what went in (raws,
map, settings, the version number of the fold's operators). When a new build opens it, the build refolds n
small tiles drawn by lot and compares them. If all n agree, then with 95 % confidence at most about 3/n of
the tiles differ: 1 % for 300 (DERIVED, the rule of three). One that differs makes it stale. The answer says
"made by an older build, 300 tiles checked". Renders keep rule 52.

### S9. A watch on a place while the fold runs (ADAPTED: watchpoints in debuggers)

An agent names up to some hundred places. The fold reports for them alone: "plane 23 took the lead on
level 3", "the sum went below the least captured value at plane 58". That is the history that no finished
file holds, at the cost of a few reads a plane (ARGUED). It is the one part of S1 that needs no new memory.

### S10. The question the stack cannot answer (ARGUED, KNOWN in parts)

Some places have no good plane: the front's best evidence is at the last plane, or between two planes, or
all planes are clipped. The substrate must say so and not return the least bad one. The answer is then a
**capture**: "two planes between 61 and 62", "one stop less for planes 40 to 47", "turn the subject; no
plane sees this side". On the owner's rig it becomes a retake plan. By hand it is a sentence with a focus
distance.

## 4. The levels of an answer

The substrate states which level an answer came from. A tool that pretends to be instant is a trap.

| Level | Question | Needs | Time |
| --- | --- | --- | --- |
| 0 | what is here, who made it, was it clamped | front, totals | milliseconds (DERIVED) |
| 1 | what would a rule of the family do, on screen | front | about 40 ms a view (DERIVED) |
| 2 | the same for the picture, or for all stacks | fronts | about 1 s in memory; about 1 min and the reading (DERIVED) |
| 3 | a rule outside the family; marked places | planes of a region | seconds (first proposal: 5 to 6 s to read, 1.4 s to fold) |
| 4 | other placement, other gather, other noise model | a render | 57 to 91 s (first proposal) |
| 5 | light that was not captured | the human or the rig | minutes |

What the front never answers: changes of placement, of the gather, of anything before the evidence is made.

## 5. The stack as a process

One small program, `strehl hold <stack>`, owns the open files, the front and the shared memory. The desktop
and agents are its clients, as equals. It answers levels 0 to 2 itself and starts the engine for the rest.

- **Data by memory, questions by messages.** The control mailbox (`agent-control.rs`) stays for commands.
- **Every answer has a name**, so a human and an agent can speak of the same one: `ask/0412`. An answer
  can be opened on the canvas, repeated, or turned into a standing question.
- **It never competes with a render.** It uses the processor, not the device, and stops while one runs.
- **Nothing slows down when it is off.** No front is written unless asked (rule 51).

For another rig nothing changes: the front knows planes, not motors. A stack from any camera which the
engine folds has one. A stack with 20 planes has a smaller front and gains less.

## 6. The two of them at work

| | The agent alone | The human alone | What passes, and where |
| --- | --- | --- | --- |
| Find | reads 15 million receipts; sees sums that cancel | sees at once that a patch is not shell | the agent's page of 20 places, on the canvas; the human's click |
| Judge | knows which plane, how many votes | knows what the animal looks like, has it on the desk | "this plane, not that one": one click on two held planes |
| Generalise | turns the click into a rule, tries it on every stack | says whether the bill is worth it | the bill as pictures: the best and worst 10 places it moves |
| Make | writes the rule or the values | flips, undoes, leaves out | the change list, with "not seen yet" first |
| Capture | knows which planes are missing | moves the subject, the light, the camera | a retake request with its reason |

**One round.** The human clicks the yellow patch and says "that is not there". The agent shows two planes
side by side: 99, which is dark and sharp, and 21, a blurred glint. The human clicks 99. In about a second
the agent answers: "Planes 10 to 29 put 58 DN there. A floor of 1.5 % gives the place to plane 99. It
would move 22 % of this picture. Here are the ten places it changes most, and ten it might harm." The
human rejects two. The agent narrows the rule to places where planes far apart disagree, asks again, and
keeps the two rejected places as standing questions. The engine then makes the picture once.

The human gave a few clicks. Each of them is data that no program could have made.

## 7. The hardest unknown, and the first experiment

**Can the device make the front while it folds, at a price the owner accepts?** Reading is settled enough;
writing is not. The front has no fixed length: 4 entries on average at level 0 and 18 at the 99th
percentile, 23 and 113 at level 2. For twelve sites the open part may need 5 GB of device memory
(DERIVED). The fold takes 8 to 11 ms a plane.

Experiment: one kernel on the recorded dump. Level 2 and up keep every plane. Levels 0 and 1 get 8 and 16
slots, and a place that overflows is marked. Measure the time a plane, the memory, the share marked, and
the haze rule's error. **It fails** if it costs over 2 ms a plane or if over 5 % of the places are marked.
Then the front is made in a second pass while the PC is idle, which costs one more read of the raws and
nothing in the render. The idea survives that; the comfort is less.

**Second unknown:** everything above ends at the fold. Restoration sharpens after it and can raise what was
small. Whether a rule chosen on the front is still the better one in the finished, restored picture must be
tested with the haze rule, for which finished masters with and without it exist.

**Third:** one stack. The front's size on a hairy or a matt subject is unknown.

## 8. A first step, in days

No product code and no device.

1. Turn the probe into `undecided`, a small program that writes a front for a region from the per-plane dump
   which the haze lanes already use, all twelve sites, contrast in two bytes.
2. A Python file of about 200 lines that opens it as arrays and has four calls: `explain`, `decide(rule)`,
   `bill(rule)`, `ask` for standing questions. A rule is a Python function of evidence, contrast, light and
   fine evidence.
3. The seven places above as the first standing questions, and those from past review notes.

What it gives at once: a lane with an idea for a merge rule tests it in seconds, without a build, a device
lock or a place in the queue. The check is severe and cheap: it must find the haze review's result again,
including its guard (a contrast floor of 4 %), **without being told**. If it cannot, stop.

Then the experiment of section 7, then `explain` in the desktop's provenance column.

## 9. Prior art searched

Web searches, 2026-12-23, one pass each. "Not found" means not in those results.

| Asked for | Found |
| --- | --- |
| Per-pixel sample lists kept for later compositing | KNOWN: deep images in film compositing; merging of samples by depth with a loss ([patent 9734624](https://patents.justia.com/patent/9734624), [overview](https://wikipedia.com/wiki/Deep_image_compositing)). They hold surfaces along depth, not candidates under a decision. |
| Explorable images from volumes | KNOWN: volumetric depth images ([Frey 2013](https://vcg.iwr.uni-heidelberg.de/publications/pubdetails/Frey2013vdi)): the view can change afterwards. |
| Sets holding the answer to every monotone question | KNOWN: skyline and k-skyband ([survey](https://arxiv.org/pdf/2202.09552), [Ciaccia and Martinenghi](https://www.vldb.org/pvldb/vol10/p1454-martinenghi.pdf)). They answer "which are the best k", not "what is the weighted sum"; the margin is my addition. |
| The same in focus stacking or fusion | Not found, in three searches. Products keep a map of the chosen source or retouch from single frames. |
| What-if questions from kept provenance | KNOWN in databases ([Deutch and others](https://arxiv.org/pdf/2007.05400)). |
| Parts that add up to the output | KNOWN: [layer-wise relevance](https://pmc.ncbi.nlm.nih.gov/articles/PMC4498753). Not found for a photograph's merge. |
| A repair from a user's complaint | KNOWN for queries and training data ([QFix](https://arxiv.org/html/1601.07539), [Rain](https://arxiv.org/pdf/2004.05722)). Not found: one marked place, a rule, and all else it moves. |
| What a viewer has not looked at | KNOWN in pathology ([patent 10878025](https://patents.google.com/patent/US10878025)). Not found for reviewing edits. **A patent: get advice before shipping S7 in that form.** |
| Caches checked across builds | KNOWN: verifying traces ([Build Systems a la Carte](https://www.microsoft.com/en-us/research/uploads/prod/2020/04/build-systems-jfp.pdf)). Checking by sample not found. |
| Copy-on-write arrays | KNOWN ([example](https://pythonspeed.com/articles/reduce-memory-array-copies)). The written pages as the edit: not found. |

## 10. Where I disagree

- **With the brief: "replay a region's planes".** It is the wrong thing to keep. It is about 13 times larger for
  each place (DERIVED), exists only where someone has already looked, and cannot say what a rule does elsewhere.
- **With the brief: milliseconds for everything.** Five levels, stated. The interesting trick is to make
  level 1 reach far, not to hide levels 3 and 4.
- **With the first proposal: the repair as the unit of work.** A repair fixes a place and teaches nothing. The
  unit should be a **question with its answer**; the repair is one thing that can be made from it.
- **With the first proposal: seeing as a list of measures.** The most useful numbers here (parts that cancel,
  votes, distance to the clamp) were already inside the fold. The engine should emit what it did before
  anyone invents measures of what came out.
- **With rule 52, for questions only** (S8). And AGENTS.md's rule on aligned volumes needs a ruling (S1).
- **With my own first design.** Short lists of the best planes, runs of neighbouring planes, evidence in a
  byte and the fan as an error bar all sounded right, and all failed on a real stack within a minute each.
  The certificates for short lists failed as well: with 8 planes kept, only about half of the level 2 places
  on the hard rectangle could be certified, for today's rule and for the contrast floor.
